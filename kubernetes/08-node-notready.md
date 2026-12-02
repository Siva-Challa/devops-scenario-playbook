# A node shows NotReady

> **Level:** Intermediate · **Topic:** Kubernetes nodes

---

## 🧩 Scenario

> One worker node suddenly shows `NotReady`. Pods on it are stuck in `Terminating` or `Unknown`. What do you check, and how do you recover?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Node** | A machine (VM or physical) that runs pods. |
| **kubelet** | The agent on every node. It starts containers and reports the node's health to the control plane every few seconds. |
| **Container runtime** | The software that actually runs containers (usually `containerd`). |
| **NotReady** | The control plane hasn't heard a healthy report from the kubelet, or the kubelet reported a problem. |
| **cordon / drain** | `cordon` = no new pods here. `drain` = move existing pods away safely. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the node's conditions

```bash
kubectl get nodes
kubectl describe node ip-10-0-3-17
```

```
Conditions:
  Type             Status    Reason
  MemoryPressure   False     KubeletHasSufficientMemory
  DiskPressure     True      KubeletHasDiskPressure
  PIDPressure      False     KubeletHasSufficientPID
  Ready            Unknown   NodeStatusUnknown   Kubelet stopped posting node status.
```

| Condition | What it means |
|---|---|
| `MemoryPressure=True` | The node is running out of memory |
| `DiskPressure=True` | The node disk (or image storage) is almost full |
| `PIDPressure=True` | Too many processes |
| `Ready=Unknown` + "stopped posting status" | The kubelet is **down** or **can't reach** the API server (or the whole node is down) |

### Step 2 — Log in to the node

Use SSH, or **AWS SSM Session Manager**, or for AKS: `kubectl debug node/<name> -it --image=busybox`.

```bash
systemctl status kubelet
systemctl status containerd
journalctl -u kubelet --since "30 min ago" | tail -50
```

Look for errors such as `PLEG is not healthy`, certificate errors, or `failed to connect to API server`.

### Step 3 — Check resources on the node

```bash
df -h                 # disk full? check / and /var/lib/containerd
df -i                 # out of inodes?
free -m               # memory
dmesg -T | tail -30   # kernel OOM kills, disk errors, network card issues
```

A very common cause is a **full disk**: container logs or images fill `/var`, and the kubelet starts failing.

### Step 4 — Fix the cause

| Cause | Fix |
|---|---|
| Disk full | Remove unused images (`crictl rmi --prune`), clean logs, increase the disk size |
| kubelet crashed | `systemctl restart kubelet`, then read its logs for the root cause |
| containerd hung | `systemctl restart containerd` |
| Memory exhausted | Find the pods without limits; reserve memory for the system (see Prevention) |
| Network / security group change | Make sure the node can reach the API server (port 443) |
| Expired kubelet certificate | Rotate the certificates / rejoin the node |
| The VM itself is dead | Replace the node (see Step 5) |

### Step 5 — Move workloads safely, or replace the node

```bash
kubectl cordon ip-10-0-3-17
kubectl drain ip-10-0-3-17 --ignore-daemonsets --delete-emptydir-data
```

In the cloud, it's usually faster and cleaner to **replace** the node than to repair it. Terminate the instance and the node group or autoscaler creates a fresh one.

> 💡 **What happens to the pods automatically?** After about **5 minutes** of NotReady, Kubernetes evicts the pods and recreates them on healthy nodes (Deployments). **StatefulSet** pods are *not* moved automatically, because Kubernetes can't be sure the old copy has really stopped. Confirm the node is gone, then delete the pod or the node object.

---

## 🛡️ Prevention

- **Reserve resources** for the system and kubelet so pods can't starve them:

```yaml
# kubelet configuration
systemReserved:
  memory: "500Mi"
  cpu: "200m"
kubeReserved:
  memory: "500Mi"
evictionHard:
  memory.available: "200Mi"
  nodefs.available: "10%"
```

- Set **memory limits** on all pods.
- **Rotate container logs** and size the disks properly.
- Run **node-problem-detector**, and use managed **node auto-repair** (EKS, AKS and GKE all offer it).
- Alert on `DiskPressure`, `MemoryPressure` and NotReady nodes.

---

### 🔗 Related
- [Container keeps getting OOMKilled](04-oomkilled.md)
- [Upgrading a production cluster](14-cluster-upgrade.md)
