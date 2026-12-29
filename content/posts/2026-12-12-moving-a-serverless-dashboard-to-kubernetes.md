---
title: Moving a serverless dashboard to Kubernetes (and why serverless was still cheaper)
date: 2026-10-27
moved_from: 2026-12-12
tags: kubernetes, aws, serverless, iam
---

I've been moving an internal reporting dashboard from AWS Lambda to a Kubernetes cluster I built myself with kubeadm on EC2. I wanted a reason I could defend, so here's the honest version.

## Serverless was the better fit for this app

Let's get this out of the way. The dashboard is used in business hours and sits idle the rest of the day. On Lambda it costs almost nothing when nobody is using it, and there are no servers to patch. If the only question is "what's the cheapest way to run this one app?", the answer is serverless.

## So why move it?

These are the reasons that actually held up:

- **Lambda limits were getting close.** One endpoint already returns about 2 MB, and Lambda caps a response at 6 MB. The code also had a response-time budget built in to stay inside the timeout. A container has neither limit.
- **One app instead of seven.** The dashboard was seven functions with five IAM roles and separate deploys. Now it's one image, one Helm chart, one role and one deploy. I didn't rewrite the handlers; a small adapter maps HTTP routes onto the existing Lambda code.
- **Portability.** A Helm chart runs on any Kubernetes. Lambda code only runs on AWS.
- **The platform, not the app.** This is the real one. GitOps, monitoring and pod identity get built once, and the next app gets them for free.

## The interesting part: pod identity without EKS

On EKS, giving a pod its own IAM role (IRSA) is a checkbox. On kubeadm you build it yourself, and you learn what's actually happening:

![Kubernetes signs a token for the pod and publishes its public key through CloudFront and S3. The pod sends the token to AWS STS, which checks it against the public key and an IAM role that trusts only that app, then returns temporary access to DynamoDB and S3.](/images/pod-identity.svg)

1. **Publish the cluster's public signing key.** AWS needs to read it over HTTPS. I put the two OIDC discovery files in a private S3 bucket with CloudFront in front, so the bucket never goes public.
2. **Tell the API server its new issuer name.** Add the CloudFront address as the first `--service-account-issuer`, keep the old one second so existing tokens still work.
3. **Create an IAM OIDC provider** that trusts that issuer, for `sts.amazonaws.com` only.
4. **Create a role that trusts exactly one service account.** The trust policy checks `sub = system:serviceaccount:<namespace>:<name>` and `aud = sts.amazonaws.com`. Any other pod gets Access Denied.
5. **Mount a projected token** in the pod (audience `sts.amazonaws.com`, one hour, renewed by the kubelet) and set `AWS_ROLE_ARN` and `AWS_WEB_IDENTITY_TOKEN_FILE`. boto3 does the rest. No app changes.

Then the step people skip: **set the EC2 metadata hop limit to 1.** With hop limit 2, any pod can borrow the node's role. I tested it with a throwaway aws-cli pod. Before the change it came back as the node role. After, "Unable to locate credentials". The dashboard pod still got its own role.

## Two mistakes worth sharing

- **Order matters.** AWS reads the discovery file while it creates the OIDC provider. I created the provider before uploading the file, and the apply failed halfway.
- **Copying from a terminal.** My public key file ended with `$ ` from the shell prompt. That made it invalid JSON, and AWS said "Couldn't retrieve verification key". The fix was a re-upload and a CloudFront invalidation.

## Not switching off the old one

The serverless version is still running. When I cut over, only the API path behind the same URL changes, and users keep their existing logins. If anything goes wrong, I switch it back. For a low-traffic app, serverless is cheaper. The value here is the platform, and being able to say exactly why.
