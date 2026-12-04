# Pods are Running, but users get 503 errors

> **Level:** Intermediate · **Topic:** Kubernetes networking

---

## 🧩 Scenario

> `kubectl get pods` shows every pod as `Running`. But users hitting the website through the load balancer get **503 Service Unavailable**. Where do you look?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **503 Service Unavailable** | A server or proxy is saying *"I have nowhere healthy to send this request."* |
| **Service** | A stable name and IP in front of a group of pods. It finds pods using **labels**. |
| **Endpoints** | The list of pod IPs a Service currently sends traffic to. Only **Ready** pods are included. |
| **Ingress / Ingress controller** | Routes outside traffic (by host and path) to Services. NGINX, AWS ALB and Traefik are common controllers. |
| **Readiness probe** | A check that decides if a pod should receive traffic. If it fails, the pod is removed from Endpoints. |

> 💡 **Running ≠ Ready.** A pod can be `Running` but not `Ready`. Then it gets no traffic, and if *all* pods are not Ready, users get 503.

---

## 🧭 How traffic flows

```
User → Load balancer → Ingress controller → Service → Endpoints → Pod
```

A 503 can come from **any** layer. The trick is finding **which one** is producing it, then working backwards.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Are the pods actually Ready?

```bash
kubectl get pods -l app=web
```

```
NAME                   READY   STATUS    RESTARTS   AGE
web-5d8f7c9b6-a1b2c    0/1     Running   0          5m
web-5d8f7c9b6-d3e4f    0/1     Running   0          5m
```

`0/1` means **not ready**. Check why:

```bash
kubectl describe pod web-5d8f7c9b6-a1b2c | grep -A3 Readiness
```

```
Warning  Unhealthy  kubelet  Readiness probe failed: HTTP probe failed with statuscode: 500
```

The app is running but its health check fails. Often a dependency (database, cache) is down, or the probe path is wrong.

### Step 2 — Does the Service have Endpoints?

```bash
kubectl get endpoints web-svc
```

```
NAME      ENDPOINTS   AGE
web-svc   <none>      2d
```

`<none>` means the Service has **no pods to send traffic to**. Two usual reasons:

1. Pods aren't Ready (Step 1).
2. The Service **selector doesn't match** the pod labels:

```bash
kubectl get svc web-svc -o jsonpath='{.spec.selector}'
# {"app":"web-frontend"}
kubectl get pods --show-labels
# app=web   ← mismatch! "web" vs "web-frontend"
```

### Step 3 — Test the Service from inside the cluster

This skips the Ingress and load balancer, so you can tell which layer is broken:

```bash
kubectl run curltest --rm -it --image=curlimages/curl -- \
  curl -v http://web-svc.default.svc.cluster.local:80/
```

- ✅ **Works here** → the problem is in the **Ingress or load balancer** layer.
- ❌ **Fails here** → the problem is the **Service, the ports, or the app**.

Also check that the ports line up:

```yaml
# Service
ports:
  - port: 80
    targetPort: 8080   # must match the port the container listens on
```

### Step 4 — Check the Ingress / load balancer

```bash
kubectl describe ingress web-ingress
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller | grep 503
```

Look for:
- The backend **service name or port** in the Ingress is wrong.
- The cloud load balancer's **target group health checks** fail (AWS console → Target groups → Health status). The health check path might return 404 in the new version.
- A **NetworkPolicy** blocks traffic from the ingress controller's namespace to your app.

### Step 5 — Did it start right after a deployment?

If yes, **roll back first**, then compare the old and new versions (probe paths, ports, labels, config):

```bash
kubectl rollout undo deployment/web
```

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Readiness probe failing | Fix the probe path/port, or the dependency the app checks |
| Selector doesn't match pod labels | Make the Service `selector` match the pod `labels` |
| Wrong `targetPort` | Set it to the container's real listening port |
| Ingress points to wrong service/port | Correct the backend in the Ingress |
| Load balancer health check path wrong | Update the health check path/port |
| NetworkPolicy blocks the ingress controller | Allow traffic from the ingress namespace |
| App returns 503 itself (overloaded, DB pool exhausted) | Check app logs; scale out or fix the dependency |

---

## 🛡️ Prevention

- Keep a **dedicated `/health` endpoint** that the probes and load balancer both use.
- Validate manifests in CI (labels, selectors, ports) with tools like `kubeconform`, and test in staging.
- Monitor **endpoint count** and alert when a Service has zero ready endpoints.
- Use rolling updates with `maxUnavailable: 0`, so a broken release never replaces all healthy pods.

---

### 🔗 Related
- [Service has no endpoints / not reachable](06-service-not-reachable.md)
- [Rolling updates still drop requests](07-rolling-update-drops-requests.md)
- [Pods are healthy, but users get 504 Gateway Timeout](28-pods-healthy-but-504.md)
