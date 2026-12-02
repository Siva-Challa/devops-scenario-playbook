# RDS: free storage dropping fast and read replica lag growing

> **Level:** Intermediate · **Topic:** AWS RDS operations

---

## 🧩 Scenario

> Two alarms on your RDS PostgreSQL database: **FreeStorageSpace** is dropping quickly (if it reaches zero the database stops accepting writes), and the **read replica lag** keeps growing, so the reporting app shows old data. What's going on?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **WAL / binlog** | The database's log of every change (PostgreSQL: WAL; MySQL: binlog). Used for recovery and replication. |
| **Replication slot** (PostgreSQL) | Makes the primary **keep WAL** until a consumer (replica, DMS, CDC tool) has read it. |
| **Replica lag** | How far behind the primary a read replica is (seconds). |
| **Storage autoscaling** | RDS grows the disk automatically when it gets nearly full. |
| **Bloat** | Wasted space from dead rows/old versions that haven't been cleaned up (PostgreSQL `VACUUM`). |

---

## 🛠️ Part 1 — Storage dropping fast

### Step 1 — How fast, and since when?

CloudWatch → **FreeStorageSpace**. A steady slope means growth; a sudden cliff means something started recently (a job, a stuck replication slot, a bulk import).

### Step 2 — Check the usual causes

**PostgreSQL: inactive replication slots holding WAL**

```sql
SELECT slot_name, active,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal
FROM pg_replication_slots;
```

```
   slot_name    | active | retained_wal
----------------+--------+--------------
 dms_migration  | f      | 412 GB        ← old DMS task, nobody reads it any more
```

A forgotten slot (an old DMS task, a CDC tool, a deleted replica) makes the primary keep **all** WAL forever.

✅ If it's truly unused:

```sql
SELECT pg_drop_replication_slot('dms_migration');
```

**Large tables / bloat:**

```sql
SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) AS size
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC LIMIT 10;
```

| Other cause | Fix |
|---|---|
| Temp files from huge sorts/joins | Fix the query; check `temp_bytes` in `pg_stat_database` |
| Table bloat (no vacuum) | Tune autovacuum; `VACUUM`/`pg_repack` on bloated tables |
| Logs stored on the instance (`log_statement = 'all'`) | Lower logging; send logs to CloudWatch |
| **MySQL** binlog retention too long | `CALL mysql.rds_set_configuration('binlog retention hours', 24);` |

### Step 3 — Buy time safely

- Turn on **storage autoscaling** with a sensible maximum.
- Or increase allocated storage manually (online, but you can only do it again after ~6 hours).

---

## 🛠️ Part 2 — Replica lag growing

### Step 1 — Measure

CloudWatch **ReplicaLag** on the replica. In PostgreSQL:

```sql
-- on the replica
SELECT now() - pg_last_xact_replay_timestamp() AS replay_delay;
```

### Step 2 — Find the cause

| Cause | How to spot it | Fix |
|---|---|---|
| **Replica too small** | Replica CPU/IOPS maxed out | Same or bigger class than the primary |
| **Heavy write burst** on the primary | `WriteIOPS` spike on the primary | Batch big updates; schedule them off-peak |
| **Long queries on the replica** block replay (PostgreSQL conflicts) | Long-running reports on the replica | Tune `max_standby_streaming_delay`; move heavy reports to a dedicated replica or a warehouse |
| **Single-threaded replication** (older MySQL) | Lag grows during multi-table writes | Enable parallel replication |
| **Storage throughput** limit (gp2 burst exhausted) | `BurstBalance` = 0 | Move to gp3/io2 with enough IOPS |

---

## 🛡️ Prevention

- Alarms: **FreeStorageSpace < 20%**, **ReplicaLag > X seconds**, **oldest replication slot age** (custom metric).
- Clean up replication slots when retiring DMS tasks or replicas, as part of the runbook.
- Turn on **storage autoscaling** for production.
- Watch autovacuum health and table bloat regularly.

---

### 🔗 Related
- [RDS database at 95% CPU and "too many connections"](07-rds-high-cpu-connections.md)
- [Restore a table deleted by mistake](15-restore-deleted-table.md)
