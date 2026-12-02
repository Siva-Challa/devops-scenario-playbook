# Pod stuck in Terminating for a long time

> **Level:** Intermediate · **Topic:** Kubernetes troubleshooting

---

## 🧩 Scenario

> You deleted a pod (or a deployment rolled out) 20 minutes ago, but the pod still shows `Terminating`. It never goes away. Why, and how do you fix it safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Graceful termination** | Kubernetes sends **SIGTERM**, waits `terminationGracePeriodSeconds` (default 30s), then sends **SIGKILL**. |
| **Finalizer** | A "don't delete me yet" marker. The object is only removed once a controller finishes its cleanup and removes the finalizer. |
| **Force delete** | Removes the pod from the API **without** confirming the container actually stopped. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Look at the pod details

```bash
kubectl get pod payments-0 -o yaml | grep -A5 -E "finalizers|deletionTimestamp|terminationGracePeriodSeconds"
kubectl describe pod payments-0
```

### Step 2 — Match the cause

| What you find | Cause |
|---|---|
| `finalizers:` list is not empty | A controller hasn't finished its cleanup (or the controller is gone) |
| Pod is on a node that's `NotReady` | The kubelet is down, so nobody can confirm the container stopped |
| `terminationGracePeriodSeconds: 3600` | The pod is allowed to take up to an hour to stop |
| Events show volume unmount/detach errors | Storage can't be released |
| App ignores SIGTERM | It only stops after the grace period, at SIGKILL |

### Step 3 — Fix based on the cause

**🔹 The node is down**

```bash
kubectl get node <node-name>
```

If the node is really gone (instance terminated), delete the **node object**. Its pods are then cleaned up:

```bash
kubectl delete node <node-name>
```

**🔹 A finalizer is stuck**

Find out which controller owns it (e.g., a storage or service-mesh controller). If that controller is healthy, its logs will show why it's blocked. If it was uninstalled, you can remove the finalizer, **as long as** you're sure the cleanup isn't needed:

```bash
kubectl patch pod payments-0 -p '{"metadata":{"finalizers":null}}' --type=merge
```

**🔹 Volume won't unmount/detach**

Check the CSI driver logs and the cloud console (is the disk still attached?). Fix the storage issue first.

**🔹 Last resort: force delete**

```bash
kubectl delete pod payments-0 --grace-period=0 --force
```

> ⚠️ **Be very careful with StatefulSets.** Force-deleting a StatefulSet pod while its container may **still be running** on an unreachable node can lead to **two copies** writing to the same data (e.g., two database primaries). Only force-delete when you're sure the old container is dead (the node is terminated).

---

## 🛡️ Prevention

- Make apps handle **SIGTERM** properly and stop within the grace period.
- Keep `terminationGracePeriodSeconds` realistic (e.g., 30–60s for web apps).
- When uninstalling operators/controllers, delete their custom resources **first**, so finalizers are cleaned up properly.
- Use node auto-repair, so dead nodes are replaced quickly.

---

### 🔗 Related
- [A node shows NotReady](08-node-notready.md)
- [Rolling updates still cause a few seconds of errors](07-rolling-update-drops-requests.md)
