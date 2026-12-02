# Pod stuck in CrashLoopBackOff after a deployment

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes troubleshooting

---

## 🧩 Scenario

> You deployed a new version of an application 10 minutes ago. All the new pods show `CrashLoopBackOff`, and users are starting to see errors. What do you do?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Pod** | The smallest unit Kubernetes runs. It wraps your container(s). |
| **Deployment** | Says *"run 3 copies of this image"*, and Kubernetes keeps it that way. |
| **ReplicaSet** | Created by the Deployment for each version. Rollback works by switching back to the old ReplicaSet. |
| **CrashLoopBackOff** | The container starts → crashes → restarts → crashes again. Kubernetes waits longer between each restart (10s, 20s, 40s… up to 5 min). That wait is the "back-off". |

> 💡 `CrashLoopBackOff` is **not** the error itself. It only tells you the container keeps dying. The real reason is in the **logs** and the **exit code**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Restore service first (rollback)

Users are affected, so go back to the version that worked, then investigate calmly:

```bash
kubectl rollout undo deployment/my-app
kubectl rollout status deployment/my-app
```

To go to a specific older version:

```bash
kubectl rollout history deployment/my-app
kubectl rollout undo deployment/my-app --to-revision=3
```

### Step 2 — Check the status, exit code and events

```bash
kubectl get pods
```

```
NAME                      READY   STATUS             RESTARTS   AGE
my-app-7d9f8b6c5d-x2k4p   0/1     CrashLoopBackOff   6          8m
```

```bash
kubectl describe pod my-app-7d9f8b6c5d-x2k4p
```

```
    Last State:     Terminated
      Reason:       Error
      Exit Code:    1
Events:
  Warning  BackOff  kubelet  Back-off restarting failed container
```

The **exit code** points you in the right direction:

| Exit code | Meaning | Typical cause |
|---|---|---|
| `0` | Process finished and exited | Container has no long-running process (e.g., a script that ends) |
| `1` | Application error | Missing config/env variable, exception at startup |
| `126` | Can't execute the command | File not executable, permission issue |
| `127` | Command not found | Wrong `command`/`ENTRYPOINT`, typo |
| `137` | Killed (SIGKILL) | **OOMKilled** or killed by a failing liveness probe |
| `143` | Stopped (SIGTERM) | Normal shutdown signal |

### Step 3 — Read the logs of the *crashed* container

A common beginner mistake is reading the logs of the **new** container, which has only just started. Use `--previous`:

```bash
kubectl logs my-app-7d9f8b6c5d-x2k4p --previous
```

```
Error: environment variable DATABASE_URL is not set
    at /app/server.js:12:9
```

Now we know the real problem.

### Step 4 — Debug interactively if the logs aren't enough

The container dies too quickly to `exec` into it. Two tricks:

- **Keep it alive:** temporarily set `command: ["sleep", "3600"]` in the Deployment, then `kubectl exec -it <pod> -- sh` and run the start command by hand.
- **Attach a debug container** (works even when the image has no shell):

```bash
kubectl debug -it my-app-7d9f8b6c5d-x2k4p --image=busybox --target=my-app
```

---

## 🔍 Common causes and fixes

| Cause | How to confirm | Fix |
|---|---|---|
| **Missing ConfigMap / Secret / env variable** | Logs say a variable or file is missing; `kubectl get configmap,secret` | Create it, or fix its name in the Deployment |
| **Can't reach a dependency at startup** (DB, API) | Logs show connection refused/timeout | Fix the hostname/network rule; make the app retry instead of exiting |
| **Out of memory** | `Reason: OOMKilled`, exit code `137` | Raise the memory limit, or fix the leak |
| **Liveness probe too aggressive** | Events show `Liveness probe failed` before the app is ready | Add a `startupProbe` or increase `initialDelaySeconds` |
| **Wrong command or CPU architecture** | Exit `127`, or logs show `exec format error` | Fix `command`/`ENTRYPOINT`; build for the right platform (`--platform linux/amd64`) |

**Example fix for our case** (the missing variable):

```yaml
env:
  - name: DATABASE_URL
    valueFrom:
      secretKeyRef:
        name: db-credentials
        key: url
```

```bash
kubectl apply -f deployment.yaml
kubectl rollout status deployment/my-app
```

**Example startup probe** for a slow-starting app:

```yaml
startupProbe:
  httpGet:
    path: /health
    port: 8080
  failureThreshold: 30
  periodSeconds: 5     # allows up to 150 seconds to start
```

---

## 🛡️ Prevention

- Test in **staging with the same config** as production, so missing variables are caught early.
- Use `maxUnavailable: 0`, so old pods keep serving until the new ones are healthy:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxUnavailable: 0
    maxSurge: 1
progressDeadlineSeconds: 300
```

- Use **Argo Rollouts** or **Flagger** for automatic rollback when a new version is unhealthy.
- Make the app **check its config at startup** and log a clear message about what's missing.

---

### 🔗 Related
- [Pod stuck in Pending](02-pod-pending.md)
- [OOMKilled keeps happening](04-oomkilled.md)
