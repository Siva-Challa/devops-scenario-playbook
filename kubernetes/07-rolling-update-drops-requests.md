# Rolling updates still cause a few seconds of errors

> **Level:** Intermediate · **Topic:** Kubernetes deployments

---

## 🧩 Scenario

> You use rolling updates, which are supposed to give zero downtime. Yet every deployment causes a few seconds of **502/503 errors** for users. Why, and how do you get true zero-downtime deployments?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Rolling update** | Kubernetes replaces old pods with new ones a few at a time, instead of all at once. |
| **maxSurge / maxUnavailable** | How many *extra* pods can be created, and how many can be *missing*, during the rollout. |
| **SIGTERM** | The "please stop" signal Kubernetes sends a container before killing it. |
| **Graceful shutdown** | The app finishes the requests it's already handling before exiting. |
| **terminationGracePeriodSeconds** | How long Kubernetes waits after SIGTERM before force-killing the container (default 30s). |

---

## 🧠 Why it happens

When Kubernetes removes an old pod, **two things happen at the same time**:

```
            ┌──► 1. Container receives SIGTERM → app shuts down immediately
Pod deleted ┤
            └──► 2. Pod removed from Endpoints → kube-proxy / Ingress / load balancer
                     are updated (this takes a few seconds to spread everywhere)
```

Step 2 is **slower** than step 1. For a few seconds, load balancers still send requests to a pod that has already stopped, so users see errors.

There's a similar problem at the **start**: if a new pod is marked Ready before the app can really serve traffic, requests fail.

---

## 🛠️ Step-by-step fix

### Step 1 — Add a `preStop` sleep

Make the pod **wait** a few seconds before shutting down, so the rest of the system has time to stop sending it traffic:

```yaml
lifecycle:
  preStop:
    exec:
      command: ["sh", "-c", "sleep 15"]
```

During those 15 seconds the pod keeps serving while the Endpoints update everywhere.

### Step 2 — Handle SIGTERM gracefully in the app

After the preStop hook, the app gets SIGTERM. It should:
1. Stop accepting **new** connections.
2. Finish the **in-flight** requests.
3. Exit.

Most frameworks support this (Spring Boot: `server.shutdown=graceful`; Node.js: listen for `process.on('SIGTERM')` and call `server.close()`).

> ⚠️ If your container starts with a shell script (`CMD ./start.sh`), the **script** receives SIGTERM, not your app. Use `exec` inside the script (`exec java -jar app.jar`) or the exec-form `CMD ["java","-jar","app.jar"]`.

### Step 3 — Give enough total time

```yaml
terminationGracePeriodSeconds: 45   # must be longer than preStop (15s) + drain time
```

### Step 4 — Use an honest readiness probe

The new pod should only receive traffic when it can **really** serve requests (DB connected, caches warmed):

```yaml
readinessProbe:
  httpGet:
    path: /ready
    port: 8080
  initialDelaySeconds: 5
  periodSeconds: 5
```

### Step 5 — Safe rollout settings

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxUnavailable: 0   # never go below the desired count of healthy pods
    maxSurge: 25%       # add new pods first, then remove old ones
minReadySeconds: 10     # a new pod must stay Ready 10s before it counts as available
```

### Step 6 — Cloud load balancer settings (if used)

- **AWS ALB (via AWS Load Balancer Controller):** enable **pod readiness gates**, and set the target group's **deregistration delay** to match your drain time.
- **Azure / GCP:** align the health check interval and connection draining with your preStop time.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Pod stops before the load balancer notices | `preStop` sleep |
| App exits immediately on SIGTERM | Implement graceful shutdown |
| Shell script swallows SIGTERM | Use `exec` / exec-form CMD |
| Grace period too short | Increase `terminationGracePeriodSeconds` |
| New pods get traffic too early | Proper readiness probe + `minReadySeconds` |
| Too many pods replaced at once | `maxUnavailable: 0` |

---

## 🛡️ Prevention

- Add a **PodDisruptionBudget** so node maintenance never removes too many pods at once:

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: web-pdb
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: web
```

- Run a simple load test (e.g., `hey` or `k6`) **during** a deployment in staging and check for any errors.

---

### 🔗 Related
- [Pods are Running, but users get 503](05-pods-running-but-503.md)
- [Upgrading a production cluster](14-cluster-upgrade.md)
