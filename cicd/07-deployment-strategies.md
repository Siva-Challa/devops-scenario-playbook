# Choosing a deployment strategy: rolling vs blue/green vs canary

> **Level:** Beginner → Intermediate · **Topic:** Release strategies

---

## 🧩 Scenario

> You're deploying a critical payment service. The business wants **zero downtime** and the ability to **undo a bad release quickly**. Which deployment strategy do you choose, and why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Rolling update** | Replace old instances with new ones **a few at a time**. |
| **Blue/green** | Run two full environments. **Blue** = current, **green** = new. Switch all traffic at once. |
| **Canary** | Send a **small percentage** of users to the new version first, watch the metrics, then increase gradually. |
| **Feature flag** | Deploy the code switched **off**, then turn it on for chosen users without a new deployment. |

---

## 🔄 1. Rolling update

```
v1 v1 v1 v1   →   v2 v1 v1 v1   →   v2 v2 v1 v1   →   v2 v2 v2 v2
```

| ✅ Pros | ❌ Cons |
|---|---|
| Default in Kubernetes, simple | Old and new versions serve users **at the same time** |
| No extra infrastructure cost | Rollback is another rolling update (takes minutes) |
| | A bad version reaches **all** users before you notice |

**Kubernetes:**
```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxUnavailable: 0
    maxSurge: 25%
```

---

## 🔵🟢 2. Blue/green

```
                ┌──► BLUE  (v1)  ← 100% traffic today
Load balancer ──┤
                └──► GREEN (v2)  ← deployed and tested, 0% traffic
                         ↓ switch
                ┌──► BLUE  (v1)  ← kept running for quick rollback
Load balancer ──┤
                └──► GREEN (v2)  ← 100% traffic
```

| ✅ Pros | ❌ Cons |
|---|---|
| **Instant switch** and **instant rollback** (switch back) | **Double** the infrastructure during the release |
| You can test green fully before users see it | All users move at once, so a hidden bug hits everyone |
| No mixed versions serving users | The database must work with **both** versions |

**Common ways to do it:** AWS CodeDeploy blue/green for ECS, switching ALB target groups, Azure App Service **deployment slots** (swap), or switching a Kubernetes Service selector from `version: blue` to `version: green`.

---

## 🐤 3. Canary

```
v2 → 5% of users   → watch error rate & latency for 10 min ✅
v2 → 25% of users  → watch ✅
v2 → 50% of users  → watch ✅
v2 → 100%
        (if any step looks bad ❌ → automatic rollback to v1)
```

| ✅ Pros | ❌ Cons |
|---|---|
| A bad release only affects a **small group** | More complex: needs traffic splitting and good metrics |
| Can **roll back automatically** based on metrics | Slower full rollout |
| Tests with **real production traffic** | Needs enough traffic to make the metrics meaningful |

**Tools:** Argo Rollouts, Flagger, Istio/Linkerd traffic splitting, AWS ALB weighted target groups, AWS CodeDeploy canary.

**Argo Rollouts example:**
```yaml
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: payments
spec:
  strategy:
    canary:
      steps:
        - setWeight: 5
        - pause: {duration: 10m}
        - analysis:
            templates:
              - templateName: error-rate-check
        - setWeight: 25
        - pause: {duration: 10m}
        - setWeight: 100
```

---

## 🧭 Which one should you choose?

| Situation | Good choice |
|---|---|
| Internal tool, low risk | **Rolling** |
| Need instant rollback, can afford double capacity for a short time | **Blue/green** |
| Critical, high-traffic service (payments, checkout) with good monitoring | **Canary** (+ automatic rollback) |
| Want to release a feature to some users only | **Feature flags** (with any of the above) |

**For the payment service in our scenario:** **canary** with automatic metric checks (error rate, latency, payment success rate), plus **feature flags** for big new features. If the team doesn't have good metrics yet, **blue/green** is a solid simpler option.

---

## ⚠️ Applies to every strategy

- **Database changes must be backward compatible** (see [Database migrations](06-database-migrations.md)), because old and new code will both talk to the database at some point.
- You need **good monitoring**. You can't judge a canary without metrics.
- Practise the **rollback** regularly, not just the deployment.

---

### 🔗 Related
- [A bad release reached production](01-bad-release-rollback.md)
- [Rolling updates still cause a few seconds of errors](../kubernetes/07-rolling-update-drops-requests.md)
