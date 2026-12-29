---
title: A Kubernetes cluster that sleeps, with Lambda as the safety net
date: 2026-11-10
moved_from: 2026-12-22
tags: kubernetes, aws, serverless, reliability, cost
---

Two weeks ago I [moved an internal dashboard from Lambda to Kubernetes](/index.php/2026/10/27/moving-a-serverless-dashboard-to-kubernetes/) and admitted that serverless was still cheaper. So I kept both. The cluster only runs while someone is using the dashboard, and Lambda answers the rest of the time. Users never see the difference.

Here's how the hand-over works, and what I'd check when it goes wrong.

## One front door, two engines

There's one API Gateway URL with a Cognito login in front. Every route can point at one of two places:

- **The original Lambda function** for that route. It never goes away, so it's the safe default.
- **The cluster**, through a VPC link and Cloud Map to the worker nodes, then a Kubernetes Service and two pods.

A small router Lambda decides which one each route points at. It has a handful of modes:

- **wake:** start the servers, wait until a pod actually answers, then move the routes to the cluster.
- **sync** (every 5 minutes): if the cluster is down or unhealthy, move the routes back to Lambda. If nobody has called the API for 60 minutes, move them back and stop the servers.
- **to-lambda:** move everything to Lambda now. This is my emergency button.
- **status:** just report.

![The browser always calls one API Gateway address. A router moves the routes between the cluster, when it is awake, and Lambda, which is always ready. Sign-in wakes the cluster, a check every five minutes watches its health, and 7 pm or the budget moves traffic away and stops it.](/images/sleeping-cluster.svg)

## Waking up when someone signs in

I didn't want a "start the cluster" button. Sign-in already happens, so I used it. CloudTrail records the Cognito sign-in call, an EventBridge rule matches it and runs the router in wake mode. About 80 seconds later the cluster is serving.

The first person in that window doesn't wait for anything. They're on Lambda, and their next click may already land on Kubernetes.

## Guards, so a cluster can't become a surprise bill

Anything tagged for this project gets shut down by a stopper Lambda:

- every night at 7 pm
- if any server has been up more than 10 hours
- when the monthly budget hits 100%

The stopper moves the routes to Lambda *first*, then stops the servers, then emails me. On a budget stop it also sets a `Hold` tag, so signing in doesn't wake the cluster again until I've looked at the bill. A `KeepAwake=true` tag does the opposite when I'm working on the cluster itself. The 10-hour rule still applies, so I can't forget it overnight.

It runs at around US$10–20 a month.

## Proving it, not hoping

Before the cutover I stopped a worker node on purpose. The first try failed. Both pods sat on the dead node for five minutes, which is Kubernetes' default. Two fixes:

- **Topology spread** with `whenUnsatisfiable: DoNotSchedule`, so the two pods always land on different nodes.
- **Tolerations of 30 seconds** for `not-ready` and `unreachable`, so pods leave a dead node after 30 seconds instead of 5 minutes.

On the second test the health check stayed at 200 the whole time, and the pod was rescheduled in about 90 seconds.

## If you see this, check that

The checks I actually reach for:

- **"Dashboard down" alert:** `kubectl -n <ns> get pods`, then `describe pod` and read the Events. If users are affected, run the router in to-lambda mode first and fix it calmly.
- **ImagePullBackOff:** is the tag in `values.yaml` really in the registry? It's usually a typo, or a build that never finished.
- **CrashLoopBackOff:** `kubectl logs <pod> --previous`. It's usually an env var or a missing IAM permission.
- **Pending:** read the Events. "Didn't match pod topology spread" means only one node is ready.
- **Signed in, but the cluster never woke:** is the EventBridge rule enabled? Is there a `Hold` tag?
- **Awake at midnight:** someone left `KeepAwake` on. Probably me.

## What I'd tell someone copying this

- **Keep the fallback boring.** The Lambda path is the version that already worked. Don't "improve" it while you build the new one.
- **Move traffic before you stop things.** Every stop path does routes first, servers second.
- **Data lives outside the cluster.** Everything important is in DynamoDB and S3, so rebuilding the cluster from zero (about 3 hours) loses nothing.
- **Write the "if you see this" list while it's fresh.** Future you won't remember why a pod sat Pending at 9 pm.

Next up: putting Grafana behind the same sign-in, so I can stop port-forwarding to see my own graphs.
