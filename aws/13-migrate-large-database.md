# Migrating a 30 TB database to AWS with minimal downtime

> **Level:** Advanced · **Topic:** AWS migration

---

## 🧩 Scenario

> A 30 TB on-premises Oracle/PostgreSQL/MySQL database must move to AWS (RDS or Aurora). The business allows **less than 30 minutes of downtime**. Copying 30 TB takes days. How do you plan the migration?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Full load** | Copy all the existing data once. |
| **CDC (Change Data Capture)** | After the full load, keep copying **every new change** continuously, so the target stays in sync. |
| **AWS DMS** | Database Migration Service: does full load + CDC between many database types. |
| **AWS SCT** | Schema Conversion Tool: converts schema/code between **different** engines (e.g., Oracle → PostgreSQL). |
| **Cutover** | The short moment you switch the application from the old database to the new one. |
| **Homogeneous / heterogeneous** | Same engine (Postgres → Postgres) vs different engines (Oracle → Aurora PostgreSQL). |

---

## 🧭 The big idea

```
Days 1–N:  full load (bulk copy) ─────────────────────►  target
           + CDC keeps replicating new changes ───────►  target (in sync)
Cutover:   stop writes → let CDC catch up (minutes) → switch the app → done
```

Downtime = only the **cutover**, not the copy.

---

## 🛠️ Step-by-step plan

### Step 1 — Assess

- Engine and version, size per table, change rate (GB/hour), largest tables, LOBs/blobs.
- Same engine or different? (Different engines need schema and code conversion: SCT / DMS Schema Conversion.)
- Network: bandwidth between the data centre and AWS (**Direct Connect** or VPN).

```
30 TB over a 1 Gbps link ≈ 3 days at full speed (in practice 4–6 days)
```

### Step 2 — Choose the bulk-copy method

| Method | When |
|---|---|
| **Native backup/restore** (e.g., `pg_basebackup`, RMAN, mysqldump/XtraBackup → S3 → restore) | Same engine; fastest for huge data |
| **AWS DMS full load** | Simple setup; heterogeneous migrations |
| **AWS Snowball** (physical device) | Network too slow for the data size |

### Step 3 — Set up continuous replication (CDC)

- **Same engine:** native replication is usually best (PostgreSQL logical replication, MySQL binlog replication, Oracle GoldenGate/Data Guard).
- **Different engines:** **AWS DMS** with CDC (needs supplemental logging / binlog / logical decoding enabled on the source).

Monitor the **replication lag**. It must stay low and stable before cutover.

### Step 4 — Validate the data

- **DMS data validation**, row counts, checksums on important tables.
- Run the application's test suite and important reports against the new database.
- Performance test: same queries, check execution plans (indexes, statistics).

### Step 5 — Rehearse the cutover

Do a **full dress rehearsal** in a non-prod environment, with a stopwatch. Write a step-by-step **runbook** with owners and a rollback point.

### Step 6 — Cutover (the actual downtime)

```
T-7 days  Lower DNS TTL for the database hostname (e.g., to 60s)
T-0       1. Put the app in maintenance mode / stop writes
          2. Wait for CDC lag = 0
          3. Final validation (row counts on key tables)
          4. Reset sequences / identity columns on the target
          5. Point the app to the new database (DNS/config change)
          6. Smoke tests → open traffic
T+        Keep REVERSE replication (new → old) running for a while, if possible
```

### Step 7 — Keep a rollback path

If something serious appears after cutover, you need to go back **without losing new data**. Reverse replication (new → old) for a few days makes that possible.

---

## ⚠️ Common pitfalls

| Pitfall | Avoid it by |
|---|---|
| Large objects (LOBs) slow DMS massively | Use the "limited LOB" mode or migrate them separately |
| Sequences not updated on the target → duplicate key errors | Reset sequences in the cutover runbook |
| Triggers/foreign keys firing during load | Disable during full load, re-enable before cutover |
| Character set / collation differences | Test with real data early |
| Forgetting jobs, users, grants, scheduled tasks | Inventory them in the assessment |

---

### 🔗 Related
- [Disaster recovery: choosing a strategy](20-disaster-recovery-strategy.md)
- [RDS: storage running out and replica lag](14-rds-storage-and-replica-lag.md)
