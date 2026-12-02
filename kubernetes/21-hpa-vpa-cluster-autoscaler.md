# HPA vs VPA vs Cluster Autoscaler — which one, and when?

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes autoscaling

---

## 🧩 Scenario

> Your team is new to Kubernetes autoscaling. Some people want the HPA, some want the VPA, and someone says *"just turn on the Cluster Autoscaler"*. What does each one do, and how do they work together?

---

## 📖 The three autoscalers at a glance

| | **HPA** (Horizontal Pod Autoscaler) | **VPA** (Vertical Pod Autoscaler) | **Cluster Autoscaler / Karpenter** |
|---|---|---|---|
| **What it changes** | Number of **pods** | **CPU/memory requests** of each pod | Number of **nodes** |
| **Direction** | Out/in (more or fewer copies) | Up/down (bigger or smaller pods) | More or fewer machines |
| **Triggered by** | CPU, memory, custom metrics | Observed usage over time | Pending pods / underused nodes |
| **Good for** | Stateless web apps, APIs, workers | Right-sizing; apps that can't scale out | Making room for pods |
| **Built in?** | Yes | Add-on | Add-on (managed on EKS/AKS/GKE) |

---

## 🧠 Simple analogy

A restaurant:
- **HPA** = hire **more waiters** when it gets busy.
- **VPA** = give each waiter a **bigger tray** that suits how much they actually carry.
- **Cluster Autoscaler** = open **more rooms** in the restaurant when there's no space for more tables.

---

## 🛠️ How they work together

```
Traffic up
  → HPA adds pods
  → not enough room → pods Pending
  → Cluster Autoscaler / Karpenter adds nodes
  → pods scheduled → serving

Traffic down
  → HPA removes pods
  → nodes under-used
  → node autoscaler removes nodes (cost savings)
```

**HPA + node autoscaler** is the most common production setup.

---

## ⚠️ HPA and VPA on the same metric = conflict

If both act on **CPU** for the same Deployment:
- The VPA raises the CPU request → the utilisation % drops → the HPA removes pods → utilisation rises → the VPA raises requests again…

They fight each other. Safe combinations:

| Combination | OK? |
|---|---|
| HPA on CPU + VPA in **recommendation-only** mode (`updateMode: "Off"`) | ✅ Use the VPA's suggestions to set requests manually |
| HPA on **custom metrics** (requests/sec, queue length) + VPA managing CPU/memory | ✅ |
| HPA and VPA both on CPU/memory | ❌ |

**VPA in recommendation mode:**

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: orders-api
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: orders-api
  updatePolicy:
    updateMode: "Off"        # only recommend; don't restart pods
```

```bash
kubectl describe vpa orders-api
# Target:  cpu: 350m   memory: 610Mi
```

---

## 🧭 What to use when

| Workload | Recommended |
|---|---|
| Stateless web/API with variable traffic | **HPA** (CPU or requests/sec) + node autoscaler |
| Queue/event consumers | **KEDA** (scales on queue length, even to zero) + node autoscaler |
| A single-instance app that can't run multiple copies | **VPA** (Auto mode) |
| Any workload where requests are a guess | **VPA recommendation mode** to right-size |
| Batch jobs | Node autoscaler (Karpenter is great for this, with Spot instances) |

---

## 🧰 Cluster Autoscaler vs Karpenter (quick)

| Cluster Autoscaler | Karpenter |
|---|---|
| Scales **existing node groups** up/down | Launches **right-sized instances directly**, picking types to fit the pending pods |
| Works on all major clouds | AWS (mature), Azure (via AKS Node Auto Provisioning) |
| Slower, more rigid | Faster, better bin-packing, consolidates nodes to save cost |

---

## 🛡️ Good habits

- **Always set requests**. Every autoscaler depends on them.
- Set sensible `minReplicas`/`maxReplicas` and node group limits (protects both availability and your budget).
- Use **PodDisruptionBudgets**, so scale-down and node consolidation never remove too many pods at once.

---

### 🔗 Related
- [HPA isn't scaling during high traffic](09-hpa-not-scaling.md)
- [HPA can't scale fast enough for a sudden surge](20-hpa-too-slow-for-surge.md)
