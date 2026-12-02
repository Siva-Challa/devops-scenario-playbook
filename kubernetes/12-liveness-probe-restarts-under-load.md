# Pods restart in waves during peak traffic (liveness probe problem)

> **Level:** Intermediate · **Topic:** Kubernetes health checks

---

## 🧩 Scenario

> During peak hours, pods start restarting one after another, even though the app "works". The more pods restart, the worse it gets. Logs show no crash. What's happening?

---

## 📖 Key terms

| Term | In simple words | What happens if it fails |
|---|---|---|
| **Liveness probe** | *"Is the app stuck or dead?"* | Kubernetes **restarts** the container |
| **Readiness probe** | *"Can the app take traffic right now?"* | Pod is **removed from the Service** (not restarted) |
| **Startup probe** | *"Has the app finished starting?"* | Other probes wait until it succeeds |

---

## 🧠 Why it happens (the cascade)

```
Peak traffic → app becomes slow → liveness check takes > 1s (timeout)
→ probe fails 3 times → Kubernetes RESTARTS the pod
→ remaining pods get even more traffic → they slow down too
→ their liveness probes fail → more restarts → outage 💥
```

The liveness probe was meant to catch a **stuck** app, but under load it can't tell **slow** from **dead**. It kills healthy-but-busy pods.

A second common mistake: the liveness endpoint checks the **database**. When the database has a hiccup, **every** pod fails liveness and **every** pod restarts at once, which fixes nothing and makes recovery slower.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Confirm the restarts come from the probe

```bash
kubectl get pods -l app=api
kubectl describe pod api-7c9d8f6b5-qwert
```

```
Last State:  Terminated
  Reason:    Error
  Exit Code: 137
Events:
  Warning  Unhealthy  kubelet  Liveness probe failed: Get "http://10.0.2.15:8080/health":
           context deadline exceeded (Client.Timeout exceeded while awaiting headers)
  Normal   Killing    kubelet  Container api failed liveness probe, will be restarted
```

`context deadline exceeded` = the probe **timed out**. The app was too slow to answer, not dead.

### Step 2 — Look at the probe configuration

```bash
kubectl get deployment api -o yaml | grep -A10 livenessProbe
```

```yaml
livenessProbe:
  httpGet:
    path: /health      # does this call the database?
    port: 8080
  timeoutSeconds: 1    # very short
  periodSeconds: 5
  failureThreshold: 3  # 3 × 5s = killed after ~15 seconds of slowness
```

### Step 3 — Correlate with load

In your monitoring, check whether the restarts line up with high **request rates, CPU throttling, or GC pauses** (Java). If they do, the probe is too strict for real-world load.

---

## ✅ The fix

### 1. Separate liveness and readiness endpoints

| Endpoint | Should check | Should NOT check |
|---|---|---|
| `/livez` (liveness) | The process is alive and not deadlocked (simple, fast, no I/O) | Database, other services |
| `/readyz` (readiness) | Can it serve traffic? (DB connection OK, warmed up) | — |

### 2. Make the liveness probe more tolerant

```yaml
livenessProbe:
  httpGet:
    path: /livez
    port: 8080
  timeoutSeconds: 5
  periodSeconds: 10
  failureThreshold: 6        # ~60s of continuous failure before a restart
readinessProbe:
  httpGet:
    path: /readyz
    port: 8080
  timeoutSeconds: 3
  periodSeconds: 5
  failureThreshold: 3
startupProbe:
  httpGet:
    path: /livez
    port: 8080
  periodSeconds: 5
  failureThreshold: 30       # up to 150s to start
```

### 3. Fix the capacity problem underneath

- Give the pods enough **CPU** (CPU throttling makes everything slow, including health checks).
- Make sure the **HPA** scales out before pods get overloaded.
- Serve health endpoints from a lightweight path or thread pool, so they still answer when the app is busy.

---

## 🛡️ Prevention

- Rule of thumb: **liveness = "am I stuck?"**, never **"are my dependencies OK?"**
- Load test with probes enabled, and watch for probe failures.
- Alert on **restart count spikes**, not just on pods being down.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](01-pod-crashloopbackoff.md)
- [HPA isn't scaling](09-hpa-not-scaling.md)
