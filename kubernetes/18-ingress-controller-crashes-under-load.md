# Ingress controller crashes under heavy traffic

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes networking

---

## 🧩 Scenario

> During a big sale, the NGINX ingress controller pods restart again and again. Every restart drops connections, and users see 502/503 errors, even though the application pods behind it are healthy. How do you stabilise it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Ingress controller** | A reverse proxy (NGINX, Traefik, HAProxy, Envoy) running as pods. **All** outside HTTP traffic goes through it. |
| **Config reload** | When Ingress objects change, NGINX reloads its configuration. Reloads use extra memory and can drop long connections. |
| **Worker connections** | How many connections each NGINX worker process can hold at once. |
| **Gateway API** | The newer Kubernetes standard for traffic routing (successor to Ingress). |

> 💡 The ingress controller is a **shared single entry point**. If it isn't sized and protected like a critical service, every app goes down with it.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Why are the pods restarting?

```bash
kubectl get pods -n ingress-nginx
kubectl describe pod -n ingress-nginx ingress-nginx-controller-7d9f8-abc12
```

```
Last State:  Terminated
  Reason:    OOMKilled
  Exit Code: 137
```

| Reason | Meaning |
|---|---|
| `OOMKilled` | Memory limit too low for the traffic / number of connections / reloads |
| Liveness probe failed | The controller is too **busy** (or CPU-throttled) to answer its health check |
| Evicted | The node ran out of resources |

### Step 2 — Check resource usage and throttling

```bash
kubectl top pods -n ingress-nginx
```

In Prometheus/Grafana check CPU throttling (`container_cpu_cfs_throttled_periods_total`) and memory against the limits. A throttled proxy becomes slow, and slow means failed health checks.

### Step 3 — Check how often it reloads

```bash
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller | grep -c "Backend successfully reloaded"
```

Hundreds of reloads per hour (e.g., because a tool keeps changing Ingress annotations or endpoints) add a lot of memory churn.

---

## ✅ Fix

### 1. Give it real resources and more replicas

```yaml
controller:
  replicaCount: 4
  resources:
    requests:
      cpu: "1"
      memory: "1Gi"
    limits:
      memory: "2Gi"        # no CPU limit avoids throttling; keep a memory limit
  autoscaling:
    enabled: true
    minReplicas: 4
    maxReplicas: 20
    targetCPUUtilizationPercentage: 60
```

### 2. Spread it out and protect it

```yaml
  topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: topology.kubernetes.io/zone
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          app.kubernetes.io/name: ingress-nginx
  podDisruptionBudget:
    minAvailable: 2
  priorityClassName: system-cluster-critical
```

Consider **dedicated nodes** for ingress (taints + tolerations), so app pods can't starve it.

### 3. Make health checks tolerant

Increase the liveness probe `timeoutSeconds`/`failureThreshold`, so a busy controller isn't killed in the middle of a spike.

### 4. Tune connections

Set `worker-processes`, `max-worker-connections` and keep-alive settings in the controller ConfigMap to match your traffic. Make sure upstream keep-alive is on, so NGINX reuses connections to the app pods.

### 5. Reduce reload churn

Find what keeps changing Ingress objects and stop unnecessary updates.

### 6. Protect it from abuse

Rate limiting at the **cloud load balancer / WAF** in front of the cluster blocks bots and floods before they reach the controller.

---

## 🛡️ Prevention

- **Load test** the ingress layer at 2–3× expected peak before big events.
- Alert on controller restarts, CPU throttling, and 5xx rates **at the ingress** level.
- For very high traffic, consider a cloud-native L7 load balancer (AWS ALB via the Load Balancer Controller, Azure Application Gateway for Containers) or a **Gateway API** implementation built on Envoy.

---

### 🔗 Related
- [Pods are Running, but users get 503](05-pods-running-but-503.md)
- [HPA can't scale fast enough for a sudden surge](20-hpa-too-slow-for-surge.md)
