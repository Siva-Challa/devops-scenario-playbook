# Pod stuck in Pending

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes scheduling

---

## 🧩 Scenario

> You created a new Deployment, but one or more pods have been in `Pending` for 15 minutes. They never start. What's going on, and how do you fix it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Pending** | Kubernetes accepted the pod but hasn't been able to **place it on a node** (or the node can't start it yet). |
| **Scheduler** | The Kubernetes component that decides which node each pod runs on. |
| **Requests** | The CPU/memory a pod *asks for*. The scheduler only places a pod on a node with that much free capacity. |
| **Taint / Toleration** | A taint on a node says *"keep pods away"*. Only pods with a matching toleration can run there. |
| **Node affinity / nodeSelector** | Rules in the pod that say *"only run me on nodes with this label"*. |

> 💡 A `Pending` pod almost always has the answer in its **Events**. The scheduler writes down exactly why it couldn't place the pod.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the Events

```bash
kubectl describe pod my-app-6c8d9f7b4-abcde
```

Scroll to the bottom:

```
Events:
  Type     Reason            From               Message
  Warning  FailedScheduling  default-scheduler  0/3 nodes are available:
           3 Insufficient cpu. preemption: 0/3 nodes are available.
```

Read the message carefully. It tells you how many nodes were checked and why each one was rejected.

### Step 2 — Match the message to the cause

| Event message contains | Meaning |
|---|---|
| `Insufficient cpu` / `Insufficient memory` | No node has enough **free requested** capacity |
| `had untolerated taint` | The nodes are tainted and the pod has no matching toleration |
| `didn't match Pod's node affinity/selector` | The pod wants a node label that no node has |
| `pod has unbound immediate PersistentVolumeClaims` | The pod's storage volume isn't ready |
| `Too many pods` | The node hit its maximum pod count (on EKS, often an IP limit) |
| *No events at all* | Check if a ResourceQuota blocked the pod, or the scheduler itself is unhealthy |

### Step 3 — Check node capacity (for "Insufficient" errors)

```bash
kubectl describe nodes | grep -A 6 "Allocated resources"
```

```
Allocated resources:
  Resource           Requests      Limits
  cpu                3800m (95%)   6 (150%)
  memory             6Gi (80%)     10Gi (130%)
```

Then check what your pod is asking for:

```bash
kubectl get pod my-app-6c8d9f7b4-abcde -o jsonpath='{.spec.containers[*].resources}'
```

If the pod asks for `4` CPUs and every node has 4 CPUs in total, it can **never** fit.

> 💡 The scheduler looks at **requests**, not real usage. A node can show 20% CPU usage in monitoring and still be "full" because other pods *requested* most of it.

### Step 4 — Check the cluster autoscaler (if you use one)

If the cluster should add nodes automatically, see why it didn't:

```bash
kubectl -n kube-system logs deployment/cluster-autoscaler | tail -50
```

Common reasons: the node group is already at its **max size**, the instance type is out of capacity in that zone, or the pod's requirements (labels, taints, zone) don't match any node group.

### Step 5 — Check taints, labels and quotas

```bash
kubectl describe node <node-name> | grep -i taint
kubectl get nodes --show-labels
kubectl describe resourcequota -n my-namespace
```

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| **Requests too high** | Lower `requests` to realistic values (look at real usage in monitoring first) |
| **Cluster is full** | Add nodes, or raise the autoscaler's max size |
| **Taint without toleration** | Add a toleration, or schedule the pod onto the right node pool |
| **Wrong nodeSelector / affinity** | Fix the label in the pod spec, or label the node |
| **PVC not bound** | Fix the StorageClass/volume (see [PVC stuck in Pending](10-pvc-pending.md)) |
| **ResourceQuota exceeded** | Increase the namespace quota or clean up unused pods |
| **EKS pod/IP limit** | Use bigger instances or enable VPC CNI prefix delegation |

**Example — adding a toleration** for a node pool tainted `dedicated=gpu:NoSchedule`:

```yaml
tolerations:
  - key: "dedicated"
    operator: "Equal"
    value: "gpu"
    effect: "NoSchedule"
nodeSelector:
  pool: gpu
```

**Example — realistic requests:**

```yaml
resources:
  requests:
    cpu: "250m"      # a quarter of one CPU
    memory: "256Mi"
  limits:
    memory: "512Mi"
```

---

## 🛡️ Prevention

- Set requests based on **measured usage**, not guesses (tools: VPA in recommend mode, Goldilocks).
- Use a **cluster autoscaler** (Cluster Autoscaler or Karpenter) with sensible max limits.
- Alert when pods stay `Pending` for more than a few minutes.
- Keep a little spare capacity in the cluster for sudden scale-ups.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](01-pod-crashloopbackoff.md)
- [PVC stuck in Pending](10-pvc-pending.md)
- [HPA isn't scaling](09-hpa-not-scaling.md)
