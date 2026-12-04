# The rollback script fails mid-outage, with 5 minutes until SLA breach

> **Level:** Advanced · **Topic:** Incident response under pressure

---

## 🧩 Scenario

> A bad release is causing errors in production. You run the rollback script, and **it fails**. The status page shows you have about **5 minutes** before you breach the SLA. Walk through your decisions.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **SLA** | A promise to customers (e.g., 99.9% uptime per month), often with financial penalties. |
| **Mitigate vs fix** | Mitigate = stop the user impact **now** (even in an ugly way). Fix = find and repair the real cause, later. |
| **Incident commander (IC)** | The one person who coordinates the incident and makes decisions. |
| **Feature flag / kill switch** | A setting you can flip to turn a feature off without a deploy. |
| **Break-glass access** | Emergency access used only during incidents, and audited. |

> 💡 **In 5 minutes you won't debug the script.** You pick the **fastest safe way** to stop user impact, and you make that decision out loud.

---

## 🛠️ The first 5 minutes

### Minute 0–1 — Say it and get help

Post in the incident channel:

```
Rollback script FAILED (error: <first line>). Switching to manual mitigation.
Need: 1 person on the deploy platform, 1 person on the database. I'm IC.
```

Don't stay silent while you try things. Others may already know a faster way.

### Minute 1–2 — Read the error once, then choose a path

Spend **30 seconds** on the error. It often tells you which path is blocked:

| Error | What it tells you |
|---|---|
| `image not found` / tag deleted | The previous version's artifact is gone; you need another route back |
| Permission / token expired | The script's credentials failed; a human with access can do it by hand |
| `migration` / schema error | The DB was changed by the release; rolling back the code alone may break things more |
| Timeout / API unavailable | The deploy tool is the problem; go around it |

### Minute 2–4 — Pick the fastest safe mitigation

Go down this list and take the **first one that works for your situation**:

1. **Turn off the feature flag** for the new feature. No deploy needed, takes seconds.
2. **Shift traffic, don't redeploy.** If the old version is still running (blue-green or canary), point traffic back to it:
   ```bash
   kubectl argo rollouts abort shop        # Argo Rollouts: back to stable
   # or switch the Service selector / ALB target group weights back
   ```
3. **Roll back by hand**, skipping the script:
   ```bash
   kubectl rollout undo deployment/shop
   kubectl rollout status deployment/shop --timeout=120s
   ```
   or redeploy the **last known-good image by its exact SHA/tag**.
4. **Reduce the blast radius**: take the broken endpoint out of the load balancer, return a friendly "temporarily unavailable" for one feature, or scale up healthy capacity.
5. **Fail over** to another region or cluster if you have one and it's healthy.

> ⚠️ **Database caution:** if the release ran a migration, check whether the old code works with the **new** schema before rolling the code back. If it doesn't, a feature flag or a forward fix may be the safer path.

### Minute 4–5 — Confirm and communicate

- Watch the **error rate and latency** on the dashboard, not just "pods are running".
- Update the status page: *"Mitigation applied, monitoring recovery."*
- If you **will** breach the SLA, say so early to the account/customer team. A breach you report honestly is far better than one customers discover.

---

## 🛠️ After the incident

1. **Fix forward or finish the rollback properly**, calmly, with a reviewed change.
2. **Blameless postmortem**: why did the rollback script fail, and why didn't anyone know?
3. **Typical actions:**
   - Test rollback **regularly**, e.g., roll back in staging on every release.
   - Keep previous images for at least N releases; never delete the last known-good version.
   - Make migrations **backward-compatible** (expand → migrate → contract), so code rollback is always safe.
   - Put **feature flags** around risky changes.
   - Write a **manual rollback runbook** for when automation fails.

---

## 🛡️ Prevention

- A rollback you've never tested is just a hope. **Exercise it**, like a fire drill.
- Prefer **traffic-based rollback** (blue-green, canary) over redeploying, because the old version is already running.
- Keep deploy credentials and tooling healthy, with alerts on expiring tokens.
- Agree in advance **who** the IC is and **who** can approve emergency actions.

---

### 🔗 Related
- [Rolled back, but errors continue](03-rollback-didnt-fix.md)
- [Running a P1 incident](14-p1-incident-process.md)
- [Roll back a bad release quickly](../cicd/01-bad-release-rollback.md)
- [Database migrations in CI/CD](../cicd/06-database-migrations.md)
