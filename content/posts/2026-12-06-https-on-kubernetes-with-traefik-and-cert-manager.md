---
title: HTTPS on Kubernetes with Traefik and cert-manager
date: 2026-12-06
tags: kubernetes, azure, tls, gitops
---

This week my app on the Azure cluster got a real address and a real certificate. The goal was simple: `https://` works, `http://` redirects to it, and nobody renews a certificate by hand. Getting there took three parts and two surprises.

## The three parts

**Traefik** is the front door. It runs behind one Azure load balancer with one public IP, reads the cluster's Ingress rules, and sends each request to the right app. I picked it because ingress-nginx, the old default, has been retired.

**cert-manager** gets certificates from Let's Encrypt. You describe the issuer once, add one annotation to an Ingress, and it does the rest: proves you own the domain, stores the certificate as a Secret, and renews it before it expires.

**Argo CD** installs both from Git. The Helm values and the issuer live in my platform repo, so the whole setup is a few files I can read, review and roll back.

The issuer is short:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
      - http01:
          ingress:
            ingressClassName: traefik
```

With HTTP-01, Let's Encrypt asks for a file on port 80. cert-manager serves it for a few seconds, Let's Encrypt checks it, and the certificate is issued. Then I pointed a DNS record at the load balancer's IP and waited.

## Surprise 1: the site that couldn't be reached

Everything showed Running, but the browser timed out. Inside the cluster Traefik answered fine, so the problem was in front of it.

Azure's load balancer checks each backend before it sends traffic there. By default it sent an HTTP health probe to Traefik's ports, Traefik didn't answer it the way Azure expected, and so Azure marked every backend unhealthy and dropped the traffic. Two annotations on the Service switched the probes to plain TCP:

```yaml
service.beta.kubernetes.io/port_80_health-probe_protocol: tcp
service.beta.kubernetes.io/port_443_health-probe_protocol: tcp
```

The site came up straight away. Lesson: when "everything is running" but nothing reaches it, check the health probe before anything else.

## Surprise 2: OutOfSync forever

cert-manager installed and worked, but Argo CD kept marking it OutOfSync. The diff was on cert-manager's webhook configuration, and it was two fields I never set.

The first was expected: cert-manager writes its own CA into the webhook after install. The second came from AKS. Its admissions enforcer quietly adds a rule to every webhook so it can never block the system namespace. Git said one thing, the cluster said another, and Argo CD kept trying to put it back.

The fix is to tell Argo CD those two fields aren't mine to manage:

```yaml
ignoreDifferences:
  - group: admissionregistration.k8s.io
    kind: ValidatingWebhookConfiguration
    name: cert-manager-webhook
    jqPathExpressions:
      - .webhooks[].clientConfig.caBundle
      - .webhooks[].namespaceSelector
```

Same again for the Mutating one, plus `RespectIgnoreDifferences=true` in the sync options. It went green and stayed green. Lesson: an app that's OutOfSync forever usually isn't broken. Something else owns a field, and you need to find out what.

## Where it ended up

- `https://` returns 200 with a Let's Encrypt certificate that renews by itself.
- `http://` returns a 301 to `https://`.
- Traefik, cert-manager and the issuer are all files in Git, deployed by Argo CD.

Next up is tracing, so I can follow one request through the whole system instead of guessing from logs.
