# You rolled back, but the errors continue

> **Level:** Intermediate → Advanced · **Topic:** SRE / incident response

---

## 🧩 Scenario

> Right after a deployment, the application started returning **HTTP 500 errors**. You rolled back to the previous version, but the errors **didn't go away**. What could be happening, and how do you investigate?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Stateful change** | A change that stays even after the code is rolled back: database schema, data, cache, queue messages. |
| **Config drift** | A setting changed outside the normal release (feature flag, secret, environment variable). |
| **Correlation vs causation** | The errors started **at the same time** as the deploy, but the deploy may not be the **cause**. |
| **Poison message** | A message in a queue that crashes every consumer that tries to process it. |

---

## 🛠️ Step-by-step investigation

### Step 1 — Confirm the rollback really happened

```bash
kubectl get pods -l app=orders -o jsonpath='{range .items[*]}{.metadata.name}{"  "}{.spec.containers[0].image}{"\n"}{end}'
kubectl rollout status deployment/orders
curl -s https://orders.example.com/version
```

Common surprises:
- Some pods still run the new version (stuck rollout).
- The rollback reused a tag that now points to the **new** image (another reason not to use `latest`).
- Only **one** of several services was rolled back.

### Step 2 — List *everything* that changed in that window, not just the code

| What else changed | Why the rollback doesn't undo it |
|---|---|
| **Database migration** | The schema stays changed. The old code may expect a column that no longer exists |
| **Data written by the new version** | Rows in a new format that the old code can't read |
| **Feature flags / config / secrets** | Changed separately from the deployment |
| **Cache** | Bad values cached by the new version are still being served |
| **Queue messages** | Messages in a new format, or a poison message, keep crashing the consumers |
| **Infrastructure** | A Terraform change, security group, DNS, certificate in the same window |
| **External dependency** | A third-party API changed or went down at the same time, a coincidence |

### Step 3 — Read the actual errors

The stack trace tells you a lot:

```
ERROR  org.postgresql.util.PSQLException: ERROR: column "fullname" does not exist
```

→ The database migration removed a column the old code needs.

```
ERROR  JsonParseException: Unrecognized field "discountV2" (class Order)
```

→ The new version wrote data (or queue messages) the old version can't understand.

```
ERROR  Connection refused: payments-api:8443
```

→ A dependency is down; this may not be related to your deploy at all.

### Step 4 — Fix based on the cause

| Cause | Fix |
|---|---|
| Schema change broke old code | **Roll forward** with a fix, or carefully restore the column (a backward-compatible migration) |
| New-format data | Make the old code tolerant (ignore unknown fields), or clean/convert the data |
| Bad cache entries | **Flush** the affected keys or the cache |
| Poison message in queue | Move it to a **dead-letter queue**; fix the consumer |
| Feature flag / config | Revert the flag or config |
| Dependency outage | Mitigate (fallback, cached response, disable the feature) and contact the owner |

> Sometimes the **fastest** safe path is to **roll forward**: go back to the new version and quickly fix the specific bug, because the system's data has already moved on.

---

## 🛡️ Prevention

- **Backward-compatible database migrations** (expand → migrate → contract), so rollback is always safe. See [Database migrations](../cicd/06-database-migrations.md).
- Make apps **tolerant readers**: ignore unknown fields in data and messages.
- **Version** message formats and cache keys (e.g., `order:v2:123`).
- Keep a **change log** for flags, config and infrastructure changes, so you can see *everything* that changed in a time window.
- Practise rollbacks in staging, **including data**.

---

### 🔗 Related
- [A bad release reached production](../cicd/01-bad-release-rollback.md)
- [Running database migrations safely](../cicd/06-database-migrations.md)
- [The rollback script fails mid-outage](18-rollback-script-fails-sla-clock.md)
