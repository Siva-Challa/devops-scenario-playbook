# Evicted pods keep piling up

> **Level:** Intermediate · **Topic:** Kubernetes resources

---

## 🧩 Scenario

> `kubectl get pods` shows dozens of pods with status `Evicted`. New pods start on other nodes, but the evicted ones keep accumulating and some apps briefly go down. What's happening?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Eviction** | The kubelet **removes pods from a node** to protect the node when it's running out of a resource. |
| **Node pressure** | `MemoryPressure`, `DiskPressure` or `PIDPressure`: the node is close to running out. |
| **Ephemeral storage** | Temporary disk space a pod uses: container logs, writable layer, `emptyDir` volumes. |
| **QoS class** | Kubernetes ranks pods for eviction: **BestEffort** (no requests) goes first, then **Burstable**, then **Guaranteed** (requests = limits). |

> 💡 An `Evicted` pod is **not running** and doesn't use CPU or memory. It's just a record left behind so you can see what happened.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Find out why the pods were evicted

```bash
kubectl get pods -A | grep Evicted | head
kubectl describe pod web-6d8f7c9b5-zx9k2 -n shop
```

```
Status:   Failed
Reason:   Evicted
Message:  The node was low on resource: ephemeral-storage.
          Container web was using 9Gi, which exceeds its request of 0.
```

| Message says | Meaning |
|---|---|
| `low on resource: memory` | The node ran out of memory |
| `low on resource: ephemeral-storage` / `nodefs` | The node's **disk** filled up (logs, temp files, images) |
| `low on resource: pids` | Too many processes |

### Step 2 — Check the nodes

```bash
kubectl describe nodes | grep -E "Name:|Pressure"
kubectl get events -A --field-selector reason=Evicted --sort-by=.lastTimestamp | tail
```

### Step 3 — Find the pod that's causing the pressure

**Disk:** usually one pod writing huge logs or files to its local filesystem or `emptyDir`.

```bash
# on the node
sudo du -sh /var/log/pods/* | sort -h | tail
sudo du -sh /var/lib/kubelet/pods/*/volumes/kubernetes.io~empty-dir/* | sort -h | tail
```

**Memory:** pods using far more than their **requests** (Burstable/BestEffort pods).

```bash
kubectl top pods -A --sort-by=memory | head
```

---

## ✅ Fix

### 1. Set requests and limits (including disk)

```yaml
resources:
  requests:
    memory: "512Mi"
    cpu: "250m"
    ephemeral-storage: "1Gi"
  limits:
    memory: "512Mi"
    ephemeral-storage: "2Gi"   # this pod gets evicted alone, before it fills the node
```

### 2. Stop apps writing big files locally

- Send logs to **stdout** at a sensible log level, not to huge files inside the container.
- Put large temporary data on a proper **volume**, not the container's writable layer.

### 3. Give nodes enough disk and reserved resources

- Bigger node disks (container images take a lot of space).
- Reserve resources for the system (`kube-reserved`, `system-reserved`) and set eviction thresholds.

### 4. Clean up the old Evicted pod records

```bash
kubectl delete pods -A --field-selector=status.phase=Failed
```

> Kubernetes also cleans up failed pods automatically once there are too many (controlled by the control plane's terminated-pod garbage collection threshold).

---

## 🛡️ Prevention

- Use a **LimitRange** per namespace so pods without requests get sensible defaults.
- Alert on node `DiskPressure`/`MemoryPressure` and on eviction events.
- Run critical apps as **Guaranteed** QoS (requests = limits) so they're evicted last, and protect them with PodDisruptionBudgets.

---

### 🔗 Related
- [Container keeps getting OOMKilled](04-oomkilled.md)
- [A node shows NotReady](08-node-notready.md)
