# One team's workload starves everyone else in a shared cluster

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes multi-tenancy

---

## 🧩 Scenario

> Ten teams share one Kubernetes cluster. One team launched a big batch job that took most of the CPU and memory. Other teams' pods were slowed down, evicted, or couldn't be scheduled. How do you make the cluster fair and safe to share?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Multi-tenancy** | Several teams or apps sharing the same cluster. |
| **Noisy neighbour** | A workload that uses so many shared resources that others suffer. |
| **ResourceQuota** | A **total** limit per namespace (e.g., max 40 CPUs, 100 pods). |
| **LimitRange** | **Default** and min/max requests/limits for each container in a namespace. |
| **PriorityClass** | Tells the scheduler which pods matter more. Higher priority can **preempt** (evict) lower priority pods. |
| **Taints/tolerations** | Keep certain pods on dedicated nodes. |

---

## 🛠️ Step-by-step: make the cluster fair

### Step 1 — One namespace per team (or per app)

Namespaces are where quotas, RBAC and network policies apply.

### Step 2 — Set quotas per namespace

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: team-analytics-quota
  namespace: analytics
spec:
  hard:
    requests.cpu: "40"
    requests.memory: 160Gi
    limits.memory: 200Gi
    pods: "150"
    persistentvolumeclaims: "20"
```

Now the analytics team can't request more than its share.

### Step 3 — Default requests/limits for every container

Without requests, pods are **BestEffort**: they're scheduled anywhere and can grab everything. A LimitRange fills in defaults:

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: defaults
  namespace: analytics
spec:
  limits:
    - type: Container
      defaultRequest:
        cpu: 250m
        memory: 256Mi
      default:
        memory: 512Mi
      max:
        cpu: "8"
        memory: 32Gi
```

### Step 4 — Priorities: production first, batch last

```yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: batch-low
value: 1000
preemptionPolicy: Never      # batch never evicts others to get space
description: "Batch and best-effort jobs"
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: prod-high
value: 100000
description: "Customer-facing production services"
```

Production pods use `priorityClassName: prod-high`; batch jobs use `batch-low`.

### Step 5 — Dedicated node pools for heavy or special workloads

Put batch/ML jobs on their own nodes (often **Spot** instances, cheaper):

```bash
kubectl taint nodes -l pool=batch workload=batch:NoSchedule
```

```yaml
# in the batch job's pod spec
tolerations:
  - key: workload
    value: batch
    effect: NoSchedule
nodeSelector:
  pool: batch
```

### Step 6 — Isolate the rest

- **RBAC:** each team can only manage its own namespace.
- **NetworkPolicies:** default-deny between namespaces.
- **Pod Security Admission:** `restricted` for tenant namespaces.

### Step 7 — Make usage visible

Show each team what it uses and costs (**Kubecost** / **OpenCost**, Grafana dashboards per namespace). Visibility alone changes behaviour.

---

## 🧭 When is one shared cluster not enough?

If teams need **strong isolation** (different security levels, compliance boundaries, noisy workloads that still hurt the shared control plane), use **separate clusters** or virtual clusters (vcluster). Shared clusters are cheaper; separate clusters isolate better.

---

### 🔗 Related
- [Evicted pods keep piling up](15-evicted-pods.md)
- [Hardening a Kubernetes cluster](../devsecops/05-kubernetes-hardening.md)
