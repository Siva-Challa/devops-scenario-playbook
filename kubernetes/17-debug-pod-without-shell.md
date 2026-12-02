# Debugging a pod that has no shell or debugging tools

> **Level:** Intermediate · **Topic:** Kubernetes troubleshooting

---

## 🧩 Scenario

> An app in a **distroless** image misbehaves. `kubectl exec -it app -- sh` fails with `executable file not found`, because the image has no shell, no `curl`, no `ps`. How do you debug it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Distroless / minimal image** | An image with only the app and its runtime: no shell or tools. Smaller and more secure, but harder to debug. |
| **Ephemeral container** | A temporary debug container you **add to a running pod**. It can share the app's processes and network. |
| **`kubectl debug`** | The command that creates ephemeral containers, debug copies of pods, or debug pods on nodes. |

---

## 🛠️ Ways to debug

### Option 1 — Attach an ephemeral debug container (best)

```bash
kubectl debug -it payments-7c9d8f6b5-qwert \
  --image=nicolaka/netshoot \
  --target=payments
```

- `--image` is a toolbox image (netshoot has `curl`, `dig`, `tcpdump`, `ss`…; `busybox` is smaller).
- `--target` shares the **process namespace** with the app container, so you can see its processes.

Inside the debug container:

```bash
ps aux                          # see the app's processes
ss -tlnp                        # which ports are open
curl -s localhost:8080/health   # same network as the app
dig payments-db.data.svc.cluster.local
ls /proc/1/root/app/            # browse the APP container's files through /proc
cat /proc/1/root/app/config.yaml
```

> 💡 The pod network is shared by all containers in a pod, so `localhost` in the debug container is the app's `localhost`.

### Option 2 — Debug a copy of the pod

If the app keeps crashing, a live pod is hard to inspect. Create a **copy** with a different image or command:

```bash
kubectl debug payments-7c9d8f6b5-qwert -it \
  --copy-to=payments-debug \
  --container=payments \
  --image=busybox:1.36 -- sh
```

Or keep the same image but override the command, so it doesn't start the app:

```bash
kubectl debug payments-7c9d8f6b5-qwert -it --copy-to=payments-debug \
  --container=payments -- sleep 3600
```

Delete the copy when finished: `kubectl delete pod payments-debug`.

### Option 3 — Debug the node

To look at the node itself (disk, kubelet logs, network):

```bash
kubectl debug node/ip-10-0-3-17 -it --image=ubuntu
chroot /host          # now you're in the node's filesystem
journalctl -u kubelet | tail
```

### Option 4 — Use what's available without a shell

```bash
kubectl logs payments-7c9d8f6b5-qwert --previous
kubectl describe pod payments-7c9d8f6b5-qwert
kubectl port-forward pod/payments-7c9d8f6b5-qwert 8080:8080   # then test from your laptop
kubectl cp payments-7c9d8f6b5-qwert:/tmp/heap.hprof ./heap.hprof   # needs tar in the image
```

---

## ⚠️ Things to know

- Ephemeral containers **can't be removed** from a pod once added. They disappear when the pod is replaced.
- Your RBAC role needs permission for `pods/ephemeralcontainers`.
- Pod Security `restricted` may block some debug images (e.g., ones that run as root). Use a non-root toolbox image or the `--profile` option (`--profile=restricted` / `general` / `netadmin`).

---

## 🛡️ Good habits

- Keep minimal images in production (more secure), and rely on `kubectl debug` instead of adding tools to the app image.
- Expose **health, metrics and debug endpoints** in the app (e.g., `/health`, `/metrics`, a profiling endpoint protected by auth).
- Good **structured logs** often make interactive debugging unnecessary.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](01-pod-crashloopbackoff.md)
- [One app can't reach another app's Service](06-service-not-reachable.md)
