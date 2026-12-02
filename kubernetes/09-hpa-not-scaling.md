# HPA isn't scaling during high traffic

> **Level:** Intermediate · **Topic:** Kubernetes autoscaling

---

## 🧩 Scenario

> Traffic is high and the pods' CPU is at 90%, but the Horizontal Pod Autoscaler (HPA) stays at its minimum replica count. Why isn't it scaling, and how do you fix it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **HPA** | Adds or removes pod **replicas** based on a metric (CPU, memory, or custom). |
| **metrics-server** | A small add-on that collects CPU/memory usage from nodes. The HPA reads its numbers from here. |
| **Target utilization** | E.g., `averageUtilization: 70` means *"keep average CPU around 70% of the **requested** CPU"*. |
| **Cluster Autoscaler / Karpenter** | Adds **nodes** when new pods can't fit. Different from the HPA, which adds **pods**. |

> 💡 The HPA measures utilization **as a percentage of the pod's CPU request**. With no CPU request, it can't calculate a percentage and won't scale.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Look at the HPA status

```bash
kubectl get hpa web-hpa
```

```
NAME      REFERENCE        TARGETS         MINPODS   MAXPODS   REPLICAS
web-hpa   Deployment/web   <unknown>/70%   2         10        2
```

`<unknown>` means the HPA **can't read the metric**. Get the details:

```bash
kubectl describe hpa web-hpa
```

```
Conditions:
  AbleToScale     True
  ScalingActive   False  FailedGetResourceMetric
      the HPA was unable to compute the replica count:
      failed to get cpu utilization: missing request for cpu
```

### Step 2 — Match the message to the cause

| Message / symptom | Cause |
|---|---|
| `missing request for cpu` | The Deployment has **no CPU request** |
| `unable to get metrics` / `metrics not available` | **metrics-server** isn't installed or isn't healthy |
| Target shows real values, `REPLICAS == MAXPODS` | Already at the **maximum**, so raise `maxReplicas` |
| HPA scaled up, but new pods are `Pending` | The **cluster is full**: a node autoscaler problem, not an HPA problem |
| Scales up slowly / too late | Default scaling behavior is conservative; metrics arrive with a delay |
| Wrong metric chosen | e.g., the app is I/O- or queue-bound, so CPU never gets high |

### Step 3 — Check metrics-server

```bash
kubectl get deployment metrics-server -n kube-system
kubectl top pods
```

If `kubectl top` fails with `Metrics API not available`, install or fix metrics-server.

### Step 4 — Add CPU requests

```yaml
resources:
  requests:
    cpu: "250m"
    memory: "256Mi"
```

### Step 5 — Review the HPA definition

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: web-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web
  minReplicas: 2
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 0     # react immediately to increases
      policies:
        - type: Percent
          value: 100                    # can double the pods every 15s
          periodSeconds: 15
    scaleDown:
      stabilizationWindowSeconds: 300   # wait 5 min before scaling down
```

### Step 6 — If pods are Pending after scaling up

The HPA did its job; there's no room for the new pods. Check the node autoscaler's logs and its maximum size (see [Pod stuck in Pending](02-pod-pending.md)).

---

## 🧮 How the HPA decides (simple formula)

```
desired replicas = current replicas × (current metric ÷ target metric)

Example: 4 pods × (90% ÷ 70%) = 5.14 → rounds up to 6 pods
```

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| No CPU requests | Add `resources.requests.cpu` |
| metrics-server missing | Install/fix metrics-server |
| Already at `maxReplicas` | Raise the maximum |
| Cluster has no room | Fix Cluster Autoscaler/Karpenter limits |
| Scaling too slow for spikes | Tune `behavior.scaleUp`, keep a higher `minReplicas`, scale ahead of known events |
| CPU is the wrong signal | Scale on requests-per-second or queue length using **KEDA** or custom metrics |

---

## 🛡️ Prevention

- Always set **CPU requests** on Deployments that use an HPA.
- **Load test** to confirm scaling works before a big event.
- Alert when the HPA sits at `maxReplicas` for a long time.
- For queue workers, use **KEDA** to scale on queue length instead of CPU.

---

### 🔗 Related
- [Pod stuck in Pending](02-pod-pending.md)
- [Container keeps getting OOMKilled](04-oomkilled.md)
