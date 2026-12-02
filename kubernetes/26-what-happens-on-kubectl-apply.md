# What happens between `kubectl apply` and a running pod?

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes internals

---

## 🧩 Scenario

> A new team member asks: *"When I run `kubectl apply -f deployment.yaml`, what actually happens inside Kubernetes until my container is running and receiving traffic?"* Explain it step by step. Understanding this flow makes every other troubleshooting scenario easier.

---

## 📖 Key components

| Component | Where it runs | Job |
|---|---|---|
| **kubectl** | Your laptop / CI | Sends your YAML to the API server |
| **API server** | Control plane | The front door. Checks who you are, what you're allowed to do, and validates the object |
| **etcd** | Control plane | The database where the cluster's desired state is stored |
| **Controllers** | Control plane | Loops that make reality match the desired state (Deployment → ReplicaSet → Pods) |
| **Scheduler** | Control plane | Picks a node for each new pod |
| **kubelet** | Every node | Starts and watches the containers on its node |
| **Container runtime** (containerd) | Every node | Pulls images and runs containers |
| **CNI plugin** | Every node | Gives the pod its network/IP |
| **kube-proxy / eBPF** | Every node | Programs the routing for Services |

---

## 🛠️ The flow, step by step

```
kubectl apply
   │
   ▼
① API server: authentication → authorisation (RBAC) → admission → validation
   │
   ▼
② Stored in etcd (desired state: "Deployment web, 3 replicas")
   │
   ▼
③ Deployment controller → creates a ReplicaSet
④ ReplicaSet controller → creates 3 Pod objects (no node assigned yet = Pending)
   │
   ▼
⑤ Scheduler → chooses a node for each pod → "binds" the pod to that node
   │
   ▼
⑥ kubelet on that node sees the new pod
   → container runtime pulls the image
   → CNI assigns an IP
   → CSI mounts volumes
   → init containers run → app containers start
   │
   ▼
⑦ Probes: startup → readiness → pod becomes Ready
   │
   ▼
⑧ EndpointSlice controller adds the pod IP to the Service
   → kube-proxy/eBPF updates routing on every node → traffic flows 🎉
```

### ① API server checks

| Check | What it does | If it fails |
|---|---|---|
| **Authentication** | Who are you? (certificate, token, cloud IAM) | `Unauthorized` |
| **Authorisation (RBAC)** | May you create Deployments in this namespace? | `Forbidden` |
| **Mutating admission** | Webhooks can **change** the object (add sidecars, default labels) | Webhook errors |
| **Validation** | Is the YAML valid for this API version? | `error validating data` |
| **Validating admission** | Policies (Pod Security, Kyverno, Gatekeeper) can **reject** it | `admission webhook denied the request` |

### ⑤ How the scheduler chooses

1. **Filter:** remove nodes that can't run the pod (not enough **requested** CPU/memory, taints, node selectors/affinity, volume zone).
2. **Score:** rank the remaining nodes (spread replicas, balance resources, image already present).
3. **Bind:** assign the pod to the best node.

### ⑥ On the node

The kubelet asks containerd to pull the image and start the container. Problems here show up as `ImagePullBackOff`, `ContainerCreating` (volume/CNI issues), or `CrashLoopBackOff` (app fails after starting).

### ⑧ Getting traffic

Only **Ready** pods are added to the Service's endpoints. kube-proxy (iptables/IPVS) or an eBPF data plane (Cilium) then routes Service traffic to them.

---

## 🔍 Where common problems appear in this flow

| Symptom | Step |
|---|---|
| `Forbidden`, `denied the request` | ① API server / admission |
| Pod stuck `Pending` | ⑤ Scheduler (resources, taints, affinity, volumes) |
| `ImagePullBackOff` | ⑥ Runtime pulling the image |
| `ContainerCreating` for a long time | ⑥ Volume mount or network (CNI) setup |
| `CrashLoopBackOff` | ⑥ App starts and crashes |
| Running but `0/1 Ready` | ⑦ Readiness probe |
| Ready but no traffic | ⑧ Service selector / endpoints / network policy |

You can watch the flow live:

```bash
kubectl apply -f deployment.yaml
kubectl get events --watch
kubectl get pods -w
```

---

### 🔗 Related
- [Pod stuck in Pending](02-pod-pending.md)
- [Pods are Running, but users get 503](05-pods-running-but-503.md)
