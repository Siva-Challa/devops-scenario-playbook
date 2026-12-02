# Restoring a table that was deleted by mistake (without touching production)

> **Level:** Intermediate · **Topic:** AWS RDS backup and recovery

---

## 🧩 Scenario

> At 14:05 someone ran `DROP TABLE customer_addresses;` (or a `DELETE` without a `WHERE`) on the **production** RDS database. The rest of the database is fine and still taking new orders. How do you get the table back **without** rolling the whole database back in time?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Automated backups** | Daily snapshots plus transaction logs, kept for the retention period (1–35 days). |
| **Point-in-time restore (PITR)** | Create a **new** database as it was at any second within the retention period. |
| **Snapshot** | A full copy of the database at one moment. |
| **Restore to a new instance** | RDS restores never overwrite the existing database. They always create a new one. |

> 💡 Don't restore the **whole** production database to 14:04. You'd lose every order placed after that. Restore a **copy**, then bring back **only** the missing table.

---

## 🛠️ Step-by-step

### Step 1 — Find the exact time of the mistake

- Database logs (if statement logging is on), the person who ran it, the application logs.
- **Database Activity Streams** or audit logs if enabled.

Pick a time **just before** it: e.g., `14:04:30`.

### Step 2 — Restore a copy of the database to that time

```bash
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier prod-db \
  --target-db-instance-identifier prod-db-restore-1404 \
  --restore-time 2026-12-03T03:04:30Z \
  --db-instance-class db.r6g.large \
  --db-subnet-group-name prod-db-subnets \
  --vpc-security-group-ids sg-0abc123 \
  --no-multi-az
```

> Times are in **UTC**. Restoring takes a while (minutes to hours, depending on size).

For **Aurora**, use `restore-db-cluster-to-point-in-time`, or **Aurora Backtrack** (MySQL-compatible) for very fast rewinds of the **whole** cluster. Backtrack affects all data, so it's not right for this case.

### Step 3 — Export only the missing table from the copy

**PostgreSQL:**

```bash
pg_dump -h prod-db-restore-1404.xxxx.rds.amazonaws.com -U admin -d shop \
  -t public.customer_addresses -Fc -f customer_addresses.dump
```

**MySQL:**

```bash
mysqldump -h prod-db-restore-1404.xxxx.rds.amazonaws.com -u admin -p shop customer_addresses > customer_addresses.sql
```

### Step 4 — Import it into production carefully

**If the table was dropped:** restore the table definition and data:

```bash
pg_restore -h prod-db.xxxx.rds.amazonaws.com -U admin -d shop customer_addresses.dump
```

**If rows were deleted** (table still exists, maybe with new rows since): import into a **temporary table**, then copy back only the missing rows:

```sql
INSERT INTO customer_addresses
SELECT r.* FROM customer_addresses_restored r
LEFT JOIN customer_addresses c ON c.id = r.id
WHERE c.id IS NULL;
```

Check foreign keys, sequences and triggers. Test with the application.

### Step 5 — Clean up

Delete the temporary restored instance (it costs money), and hold a postmortem.

---

## 🛡️ Prevention

| Practice | Why |
|---|---|
| **No direct write access** to production databases for people | Changes go through reviewed migrations |
| Read-only accounts for investigations; **break-glass** for emergencies | Fewer accidents |
| **Backup retention** long enough (e.g., 14–35 days) plus regular **manual snapshots** before risky changes | More restore points |
| **AWS Backup** with cross-account/cross-region copies | Protects against account-level mistakes too |
| **Practise restores** regularly | You find out how long it really takes before you need it |
| SQL tools with **safe-update mode** (`--safe-updates` in MySQL) | Blocks `DELETE`/`UPDATE` without `WHERE` |

---

### 🔗 Related
- [RDS: storage dropping fast and replica lag](14-rds-storage-and-replica-lag.md)
- [Disaster recovery: choosing a strategy](20-disaster-recovery-strategy.md)
