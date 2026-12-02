# Container keeps getting OOMKilled

> **Level:** Intermediate · **Topic:** Kubernetes resources

---

## 🧩 Scenario

> A Java service restarts every few hours. `kubectl describe pod` shows `OOMKilled`. Someone raised the memory limit, but that only delayed the problem. How do you fix it properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **OOM** | "Out Of Memory": the container tried to use more memory than it's allowed. |
| **OOMKilled** | The Linux kernel killed the container because it went over its **memory limit**. Exit code `137`. |
| **Request** | Memory the pod *reserves* when it's scheduled. |
| **Limit** | The *maximum* memory the container may use. Going over it means it gets killed. |
| **Working set** | The memory actually counted against the limit (what Kubernetes watches). |

> 💡 CPU and memory behave differently. Going over the **CPU** limit only **slows** the container down (throttling). Going over the **memory** limit **kills** it.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Confirm it's really OOM

```bash
kubectl describe pod payments-7b8c9d-xk2lp
```

```
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
    Restart Count:  14
    Limits:
      memory:  1Gi
```

> ⚠️ Exit code `137` **without** `OOMKilled` usually means the container was killed for another reason, such as a failing liveness probe.

### Step 2 — Look at the memory pattern over time

`kubectl top` only shows the current value:

```bash
kubectl top pod payments-7b8c9d-xk2lp
```

The **pattern over hours** is what matters, so check your monitoring (Prometheus/Grafana, CloudWatch Container Insights, Azure Monitor) for `container_memory_working_set_bytes`:

| Pattern | Likely meaning |
|---|---|
| 📈 **Slow, steady climb** until it hits the limit | **Memory leak**: something keeps growing and is never freed |
| ⚡ **Sudden spikes** | A big request, batch job, file upload or report loads too much into memory at once |
| 📊 **Always close to the limit** | The limit is simply too small for this app |

### Step 3 — For Java (and other runtimes), check the settings

Older JVMs don't respect container limits and size the heap from the **node's** memory, not the container's. Also, the heap isn't the only thing using memory: threads, metaspace and native buffers add more.

Use container-aware settings:

```yaml
env:
  - name: JAVA_TOOL_OPTIONS
    value: "-XX:MaxRAMPercentage=75.0"
```

This lets the heap use 75% of the container limit and leaves 25% for everything else.

Similar settings for other runtimes:
- **Node.js:** `--max-old-space-size=<MB>`
- **Python:** no heap setting; look for large in-memory data structures
- **Go:** `GOMEMLIMIT`

### Step 4 — Find a leak (if memory keeps climbing)

- **Java:** take a heap dump (`jcmd <pid> GC.heap_dump /tmp/heap.hprof`) and open it in Eclipse MAT or VisualVM.
- **Node.js:** use `--inspect` and Chrome DevTools heap snapshots.
- Common culprits: caches without a size limit, static lists that keep growing, unclosed connections or streams.

### Step 5 — Check whether the *node* ran out of memory

Sometimes the node itself runs out, and the kernel kills processes to save it:

```bash
kubectl describe node <node-name> | grep -i -A5 conditions
kubectl get events --field-selector reason=Evicted -A
```

This happens when pods use far more than their **requests** (memory limit is much higher than the request).

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Limit genuinely too low | Raise the limit based on the observed peak + ~25% headroom |
| JVM not container-aware / heap too big | `-XX:MaxRAMPercentage=75` |
| Memory leak | Profile with heap dumps and fix the code |
| Unbounded cache | Add a max size or eviction policy |
| Big batch/report loads everything into memory | Process in chunks or stream the data |
| Node overcommitted | Set memory `requests` closer to the real usage |

**Good resource settings for a critical service:**

```yaml
resources:
  requests:
    memory: "1Gi"
    cpu: "500m"
  limits:
    memory: "1Gi"   # request == limit means the pod is "Guaranteed" and gets evicted last
```

---

## 🛡️ Prevention

- Alert when memory usage stays above **85–90%** of the limit.
- Use **VPA in recommendation mode** to suggest right-sized values.
- **Load test** with realistic data sizes before production.
- Review memory graphs after each release to catch new leaks early.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](01-pod-crashloopbackoff.md)
- [Node NotReady](08-node-notready.md)
