# The pipeline is green, but the application is broken after deployment

> **Level:** Intermediate · **Topic:** CI/CD verification

---

## 🧩 Scenario

> The deployment pipeline finished successfully ✅. Ten minutes later, users report the app is down. The pipeline only checked that `kubectl apply` (or the deploy command) worked. How do you investigate, and how do you make the pipeline catch this itself?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Deploy succeeded ≠ app works** | "Deploy succeeded" often only means *"the platform accepted the new config"*, not *"the new version is healthy"*. |
| **Smoke test** | A quick check after deploying that the most important things work (home page loads, login works, `/health` is OK). |
| **Rollout status** | Waiting until the new pods/instances are actually running and ready. |
| **Post-deploy verification** | Automated checks (tests + metrics) after a deploy, with automatic rollback if they fail. |

---

## 🛠️ Step-by-step investigation

### Step 1 — What's actually running?

```bash
kubectl rollout status deployment/web --timeout=60s
kubectl get pods -l app=web
kubectl get deploy web -o jsonpath='{.spec.template.spec.containers[0].image}'
curl -s https://web.example.com/version
```

Common findings:
- New pods are **crashing** (CrashLoopBackOff), but the pipeline didn't wait to see it.
- The rollout is **stuck halfway**.
- The **old** version is still running (wrong tag, GitOps not synced).

### Step 2 — Look at errors since the deploy

```bash
kubectl logs deploy/web --since=15m | grep -i -E "error|exception" | head -30
```

Check dashboards for error rate and latency jumps that line up with the deploy time.

### Step 3 — Usual causes

| Cause | Example |
|---|---|
| Missing/wrong **config or secret** in this environment | New env variable added in dev but not prod |
| **Database migration** not run, or incompatible | New code expects a column that doesn't exist |
| **Dependency** not reachable from this environment | New service URL blocked by a firewall/NetworkPolicy |
| **Feature only tested with test data** | Breaks with real production data |
| **Health check passes, app broken** | `/health` returns 200 even when the DB connection fails |

### Step 4 — Roll back, then fix

Restore service first (`kubectl rollout undo`, Helm rollback, revert in GitOps), then fix the cause.

---

## ✅ Make the pipeline verify the deployment

### 1. Wait for the rollout and fail if it doesn't complete

```yaml
- name: Deploy
  run: |
    kubectl set image deployment/web web=myrepo/web:${GITHUB_SHA}
    kubectl rollout status deployment/web --timeout=180s
```

`helm upgrade --install web ./chart --wait --timeout 5m --atomic` waits **and rolls back automatically** if the release doesn't become healthy.

### 2. Run smoke tests against the deployed environment

```yaml
- name: Smoke tests
  run: |
    curl -fsS https://web.example.com/health
    curl -fsS https://web.example.com/version | grep "${GITHUB_SHA}"
    npx playwright test tests/smoke --project=chromium
```

Cover the **critical journeys**: load the home page, log in, search, add to cart.

### 3. Check metrics for a few minutes

Compare the error rate and latency **after** the deploy with **before**. Tools: Argo Rollouts analysis, Flagger, Datadog/New Relic deployment gates, or a simple script querying Prometheus.

### 4. Roll back automatically when checks fail

```yaml
- name: Roll back on failure
  if: failure()
  run: kubectl rollout undo deployment/web
```

### 5. Make health checks honest

`/ready` should check the things the app **really needs** to serve traffic (DB connection, required config), not just return `200 OK`.

---

## 🛡️ Prevention

- Staging that mirrors production **config** (same variables and secret names, just different values).
- Contract tests for dependencies between services.
- Progressive delivery (canary), so a broken version only reaches a few users.

---

### 🔗 Related
- [A bad release reached production](01-bad-release-rollback.md)
- [Choosing a deployment strategy](07-deployment-strategies.md)
