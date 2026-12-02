# Running database migrations safely in a pipeline

> **Level:** Intermediate · **Topic:** CI/CD and databases

---

## 🧩 Scenario

> A release renamed a database column. During the rolling deployment, the **old** pods still running crashed because the column they expected was gone. Rolling back the code didn't help either. How should database changes be handled in CI/CD?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Migration** | A versioned script that changes the database structure (add a table, add a column…). |
| **Migration tool** | Flyway, Liquibase, Alembic, Prisma, Rails/Django migrations: they track which scripts have already run. |
| **Backward compatible** | The **old** version of the app still works after the database change. |
| **Expand and contract** | A pattern: first **add** new things, move the code over, and only **remove** the old things in a later release. |

---

## 🧠 Why it breaks

During a rolling update, **old and new versions of the app run at the same time**, against **one** database.

```
Time ──────────────────────────────────────────────►
Old pods (expect column "fullname")  ████████░░░░
New pods (expect column "display_name")    ░░░░████████
Migration: RENAME fullname → display_name  ▲
                                           │ old pods break here 💥
```

And a rollback brings back the old code, which **still** expects `fullname`. The database has already changed, so rollback doesn't fix anything.

---

## ✅ The solution: expand → migrate → contract

Split one risky change into **safe, small releases**:

| Release | Database change | Code change | Safe? |
|---|---|---|---|
| **1. Expand** | **Add** `display_name` (nullable). Keep `fullname`. | Write to **both** columns, read from `fullname` | ✅ Old code still works |
| **2. Migrate** | Backfill: copy `fullname` → `display_name` for old rows | Read from `display_name` | ✅ Both columns have the data |
| **3. Contract** | **Drop** `fullname` | Stop writing `fullname` | ✅ Nothing uses it any more |

At **every step**, the previous version of the app still works, so **rollback is always possible**.

**Example (release 1, Flyway):**

```sql
-- V12__add_display_name.sql
ALTER TABLE users ADD COLUMN display_name VARCHAR(255) NULL;
```

**Example (release 3, weeks later):**

```sql
-- V15__drop_fullname.sql
ALTER TABLE users DROP COLUMN fullname;
```

---

## 🛠️ Where migrations run in the pipeline

```
build → test → [run migration] → deploy app → smoke tests
                     ▲
          separate step, runs once, with a lock
```

Options:
- A **dedicated pipeline step** before the deploy (`flyway migrate`).
- A **Kubernetes Job** or Helm `pre-upgrade` hook.
- **Not** inside every app pod at startup with many replicas. Ten pods trying to migrate at once can conflict (most tools have a lock, but it slows startup and couples the deploy to the migration).

**Kubernetes Job example:**

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migrate-v12
spec:
  backoffLimit: 1
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: myrepo/shop-migrations:3f9a2c1
          command: ["flyway", "migrate"]
          envFrom:
            - secretRef:
                name: db-credentials
```

---

## ⚠️ Dangerous changes to watch for

| Change | Risk | Safer approach |
|---|---|---|
| Rename/drop a column or table | Breaks old code | Expand & contract |
| Add a `NOT NULL` column with no default | Fails on existing rows / old code inserts | Add as nullable → backfill → add the constraint later |
| Add an index on a huge table | Locks the table for a long time | `CREATE INDEX CONCURRENTLY` (PostgreSQL), online DDL (MySQL) |
| Big data update in one transaction | Long locks, replication lag | Update in small batches |

---

## 🛡️ Good habits

- **Back up** (or snapshot) the database before production migrations.
- Run migrations against a **copy of production data** in staging to check how long they take.
- Have a reviewer check every migration script in the PR.
- Never edit a migration that has already run. Create a new one instead.

---

### 🔗 Related
- [A bad release reached production](01-bad-release-rollback.md)
- [Blue/green vs canary vs rolling](07-deployment-strategies.md)
