# A bad release reached production — roll back safely

> **Level:** Beginner → Intermediate · **Topic:** CI/CD and release management

---

## 🧩 Scenario

> A new release went to production 20 minutes ago. Error rates are rising and customers are complaining. The tests didn't catch the bug. What do you do, in what order?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Rollback** | Go back to the previous version that worked. |
| **Roll forward / fix forward** | Fix the bug quickly and deploy a *new* version instead of going back. |
| **Immutable artifact** | A build (e.g., a Docker image with a unique tag) that never changes once created, so you can redeploy *exactly* the old version. |
| **Feature flag** | A switch that turns a feature on or off **without** deploying new code. |
| **Blast radius** | How many users or systems are affected. |

---

## 🧠 The golden rule

> **Restore service first, find the root cause later.**

Users don't care *why* it's broken; they need it working. Debugging comes after the fire is out.

---

## 🛠️ Step-by-step

### Step 1 — Confirm the release is the cause

Look at your dashboards: did the errors start **right after** the deployment?

```
Errors ─────────────────────────╱╲╱╲╱╲
                                ↑
                         Deployment v2.8.0 at 10:42
```

If the timing lines up, assume the release is guilty until proven otherwise.

### Step 2 — Tell people

Post in the incident/team channel: *"Errors rising after v2.8.0 deploy. Rolling back now."* Update the status page if customers are affected.

### Step 3 — Choose the fastest safe way back

| Option | When to use | How |
|---|---|---|
| **Turn off the feature flag** | The bug is in a flagged feature | Flip the flag in LaunchDarkly / Unleash / your config, which takes seconds |
| **Redeploy the previous version** | Most cases | Deploy the last good image tag |
| **Switch traffic back** (blue/green) | You still have the old environment running | Point the load balancer back to "blue" |
| **Fix forward** | Rollback is impossible (e.g., a database change that can't be undone) and the fix is tiny and certain | Hotfix through the normal pipeline |

**Kubernetes:**
```bash
kubectl rollout undo deployment/checkout
kubectl rollout status deployment/checkout
```

**Helm:**
```bash
helm history checkout
helm rollback checkout 41
```

**Argo CD / GitOps:** revert the commit in the config repo (`git revert <sha>`), and Argo CD syncs the old version back.

**AWS ECS:**
```bash
aws ecs update-service --cluster prod --service checkout --task-definition checkout:41
```

### Step 4 — Verify that it's really fixed

- Error rate and latency back to normal on the dashboards.
- Check the version endpoint shows the old version.
- Test the key user journeys (login, checkout).

### Step 5 — Find the root cause and learn from it (after the incident)

Run a **blameless postmortem**:
- What was the bug?
- **Why didn't the tests catch it?** Add the missing test.
- How long did it take to notice, and how can we detect it faster next time?

---

## ⚠️ The database trap

Rolling back code is easy. Rolling back a **database change** is not. If v2.8.0 dropped a column, the old version may crash when it can't find it.

✅ Use **backward-compatible migrations** (the "expand and contract" pattern), so the old and new code both work with the database during a release. See [Database migrations in a pipeline](06-database-migrations.md).

---

## 🛡️ Prevention

| Practice | How it helps |
|---|---|
| **Immutable, versioned artifacts** (no `latest`) | You can always redeploy the exact previous version |
| **Canary releases** (1% → 10% → 100%) | Only a few users see a bad release |
| **Automated rollback** on error-rate increase (Argo Rollouts, Flagger, AWS CodeDeploy) | Rolls back before a human even notices |
| **Feature flags** | Turn off risky features instantly |
| **One-click rollback job** in the pipeline | Anyone on call can roll back quickly and safely |

---

### 🔗 Related
- [Blue/green vs canary vs rolling](07-deployment-strategies.md)
- [Database migrations in a pipeline](06-database-migrations.md)
