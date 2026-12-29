---
title: Kubernetes troubleshooting: follow the request
date: 2026-12-30
tags: kubernetes, troubleshooting, aws, ingress, storage
---

These are my notes on finding out why something in Kubernetes isn't working. The trick is to stop guessing and follow the request, one hop at a time.

Here's the setup I'll use: a web app with a database, a cache and a queue, running on EKS, with Grafana next to it.

![A request goes from the browser through DNS and the load balancer to the Ingress, then to a Service and its pods. The app talks to queue, cache and database Services. The database pod uses a PersistentVolumeClaim, which gets an EBS volume through a StorageClass. The numbers show the order to check things in.](/images/kubernetes-request-path.svg)

The numbers are the order I check things in. Start at the pod and work outwards. If the pod is broken, nothing in front of it can work.

## The four commands to start with

```bash
kubectl get pod,deploy,svc
kubectl describe pod web-7c9d8b6f5-x2k4q
kubectl logs web-7c9d8b6f5-x2k4q
kubectl get events --sort-by=.lastTimestamp
```

With `describe`, go straight to **Events** at the bottom. The reason is usually there in plain words.

| Pod status | What it usually means | Look at |
|---|---|---|
| `Pending` | No node has room, or a volume isn't ready | Events in `describe` |
| `ImagePullBackOff` | Wrong image name or tag, or no permission to pull | Events in `describe` |
| `CrashLoopBackOff` | The app starts, then exits | `kubectl logs --previous` |
| `CreateContainerConfigError` | A Secret or ConfigMap is missing | Events in `describe` |
| `Running`, but `0/1` ready | The readiness probe is failing | Events, then the app's logs |

`--previous` matters. After a restart, the plain `logs` command shows the new container, not the one that crashed.

## No endpoints? Check the labels first

A Service doesn't know about your Deployment. It looks for pods with matching labels and sends traffic to those. The pods it finds are its **endpoints**.

```bash
kubectl describe svc web
```

If the `Endpoints` line is empty, the Service has found nothing to send traffic to. Most of the time, the label and the selector don't match:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web          # the pod's label
    spec:
      containers:
        - name: web
          image: example/web:1.0
          ports:
            - containerPort: 8080
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web              # must match the pod's label exactly
  ports:
    - port: 80
      targetPort: 8080    # must match the port the app listens on
```

Compare the two sides:

```bash
kubectl get svc web -o jsonpath='{.spec.selector}'
kubectl get pods --show-labels
kubectl get pods -l app=web
```

If the last command finds nothing, neither will the Service. Fix the selector in the file and run `kubectl apply -f service.yaml`. You don't need to delete the Service first.

Two things catch people out:

- **Labels match, but there are still no endpoints.** The pods aren't ready. A pod that fails its readiness probe is left out on purpose.
- **There are endpoints, but the connection is refused.** Check `targetPort`. The Service will happily list a pod on a port nobody is listening on.

On newer clusters, `kubectl get endpoints` prints a deprecation warning. Use this instead:

```bash
kubectl get endpointslice -l kubernetes.io/service-name=web
```

## Ingress: a rule needs a controller

An Ingress is only a rule: "send this hostname to this Service". Something has to read the rule and act on it. That's the **ingress controller**, and Kubernetes doesn't come with one.

On EKS I'd use the AWS Load Balancer Controller. It reads the Ingress and creates an Application Load Balancer. It needs an IAM role first, then:

```bash
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=my-cluster \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller
```

Many tutorials still install ingress-nginx. That project was retired in March 2026 and gets no more security fixes, so don't start with it now.

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
spec:
  ingressClassName: alb
  rules:
    - host: shop.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: web
                port:
                  number: 80
```

Now check it:

```bash
kubectl get ingress web
```

You want to see a load balancer name under `ADDRESS`. **If it's still empty after a few minutes, your ingress isn't working.** Look here:

```bash
kubectl describe ingress web
kubectl get ingressclass
kubectl logs -n kube-system deploy/aws-load-balancer-controller
```

It's usually one of three things: the controller isn't installed, `ingressClassName` is wrong, or the controller doesn't have the IAM permissions or subnet tags it needs.

## DNS: point the name at the load balancer

The last hop is a CNAME record:

```text
shop.example.com  CNAME  k8s-default-web-abc123.ap-southeast-2.elb.amazonaws.com
```

People type `shop.example.com`, DNS sends them to the load balancer, and the Ingress rule matches the hostname and picks the Service.

This is why opening the load balancer's own address gives you a **404**. That's correct. The rule is for `shop.example.com`, and you asked for something else.

So you can test the Ingress before DNS is ready, by sending the hostname yourself:

```bash
curl -H "Host: shop.example.com" http://k8s-default-web-abc123.ap-southeast-2.elb.amazonaws.com
```

If that works and the real name doesn't, the problem is DNS. One catch: a bare domain like `example.com` can't be a CNAME. In Route 53, use an alias record.

## Storage: the claim doesn't create the disk

A PersistentVolumeClaim (PVC) is a request: "I need 10 GB". It doesn't create an EBS volume. The **StorageClass** says what kind of disk to make and which driver makes it. On EKS that's the EBS CSI driver.

```bash
kubectl get sc
kubectl get pvc
kubectl describe pvc db-data
```

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp3
provisioner: ebs.csi.aws.com
parameters:
  type: gp3
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: db-data
spec:
  accessModes: ["ReadWriteOnce"]
  storageClassName: gp3
  resources:
    requests:
      storage: 10Gi
```

If the PVC is stuck on `Pending`, check these in order:

1. **Is a pod using it?** With `WaitForFirstConsumer`, no disk is made until a pod needs it. `Pending` is normal until then.
2. **Does the StorageClass exist?** New EKS clusters since 1.30 don't have a default one, so name it in the PVC.
3. **Is the EBS CSI driver installed, and does it have an IAM role?** It's an add-on, not built in.

An EBS volume lives in one availability zone and attaches to one node at a time. So for a database in a Deployment, set the strategy to `Recreate`. Otherwise a new pod on another node waits for a disk the old pod is still holding.

### The MySQL one

MySQL keeps its data in `/var/lib/mysql`. A new EBS volume isn't quite empty: it has a `lost+found` folder. MySQL sees it, decides the directory is already in use and won't start. Mount a subfolder instead:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: db
spec:
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
    spec:
      containers:
        - name: mysql
          image: mysql:8.4
          env:
            - name: MYSQL_ROOT_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: db-secret
                  key: password
          volumeMounts:
            - name: data
              mountPath: /var/lib/mysql
              subPath: mysql
      volumes:
        - name: data
          persistentVolumeClaim:
            claimName: db-data
```

If the password is refused, check for a hidden line break. `echo "pass" | base64` adds one. `echo -n` doesn't.

## Be careful with delete -f

```bash
kubectl delete -f deploy.yaml
```

This deletes everything in the file, not only the Deployment. If the PVC is in there too, it goes, and with the usual `Delete` reclaim policy **the EBS volume and your data go with it**. Keep storage in its own file.

Before you change anything, ask what would happen:

```bash
kubectl diff -f deploy.yaml
```

You rarely need to delete at all. `kubectl apply` handles most changes. One exception is a Deployment's own selector, which can't be changed once it's created. That one does need a delete and a new apply.

## Put it in Grafana

Once it works, I want to see it break before someone tells me. This installs Prometheus and Grafana together, with a good set of Kubernetes dashboards:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install monitoring prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace
```

If it's only for you, don't put it on the internet:

```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
```

If the team needs it, give it its own Ingress, as in the diagram. **The Ingress has to be in the same namespace as the Service**, so this one goes in `monitoring`, not next to your app. Put a proper login and HTTPS in front of it.

These are the panels I'd add first:

```text
# Pods that keep restarting
increase(kube_pod_container_status_restarts_total[1h]) > 3

# Claims still waiting for a disk
kube_persistentvolumeclaim_status_phase{phase="Pending"} == 1

# Disks more than 80% full
kubelet_volume_stats_used_bytes / kubelet_volume_stats_capacity_bytes > 0.8

# Deployments with pods missing
kube_deployment_status_replicas_unavailable > 0
```

## A few more tricks

- **Skip layers to find the broken one.** `kubectl port-forward pod/NAME 8080:8080` goes straight to the pod. `kubectl port-forward svc/web 8080:80` uses the Service to find a pod. If the first works and the second doesn't, look at the Service.
- **Test from inside the cluster.** `kubectl run tmp --rm -it --image=busybox --restart=Never -- wget -qO- http://web` shows whether pods can reach the Service by name.
- **No shell in the container?** `kubectl debug -it POD --image=busybox --target=CONTAINER` adds a temporary one beside it.
- **Forgot a field?** `kubectl explain ingress.spec.rules` is faster than searching.
- **Don't write YAML from memory.** `kubectl create deploy web --image=nginx --dry-run=client -o yaml` gives you a starting file.
- **Check permissions.** `kubectl auth can-i create pods` answers yes or no.
- **Nothing there?** Check the namespace. Add `-A` to look in all of them.

## The short version

1. **Pod:** is it running and ready? `describe`, then `logs --previous`.
2. **Service:** does it have endpoints? If not, compare the selector and the labels.
3. **Ingress:** does it have an address? If not, check the controller.
4. **Load balancer:** does it answer when you send the right hostname?
5. **DNS:** does the name point at the load balancer?
6. **Storage:** is the PVC bound? If not, `kubectl get sc`.

Go in order and stop at the first "no". That's where the problem is.
