# RDS database at 95% CPU and "too many connections"

> **Level:** Intermediate · **Topic:** AWS RDS

---

## 🧩 Scenario

> After a release, the RDS PostgreSQL database CPU jumps to 95%. The application starts throwing `FATAL: too many connections for role` and pages load slowly. How do you find and fix the cause?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Performance Insights** | An RDS feature that shows **which SQL queries** use the most database time. |
| **max_connections** | The maximum number of connections the database accepts. It depends on the instance size. |
| **Connection pool** | The app keeps a set of open connections and reuses them, instead of opening a new one per request. |
| **RDS Proxy** | An AWS-managed connection pooler that sits between the app and the database. |
| **Read replica** | A read-only copy of the database for spreading read traffic. |
| **Index** | Like a book index: lets the database find rows without reading the whole table. |

---

## 🛠️ Part 1: High CPU

### Step 1 — Did a release just happen?

If CPU jumped **right after** a deploy, the new code probably added a slow query. Rolling back is often the fastest fix while you investigate.

### Step 2 — Find the expensive queries

**Performance Insights** → **Top SQL** (sorted by load):

```
Load   SQL
62%    SELECT * FROM orders WHERE customer_email = $1 ORDER BY created_at DESC
11%    UPDATE inventory SET ...
```

One query is using most of the database's time.

### Step 3 — Look at the query plan

```sql
EXPLAIN ANALYZE
SELECT * FROM orders WHERE customer_email = 'a@b.com' ORDER BY created_at DESC;
```

```
Seq Scan on orders  (cost=0.00..412345.00 rows=12 width=230) (actual time=0.03..1840.22 ...)
  Filter: (customer_email = 'a@b.com')
  Rows Removed by Filter: 9874523
```

`Seq Scan` + millions of `Rows Removed` = the database reads the **whole table** for every request. **No index** on `customer_email`.

### Step 4 — Fix the query

```sql
CREATE INDEX CONCURRENTLY idx_orders_customer_email_created
  ON orders (customer_email, created_at DESC);
```

> `CONCURRENTLY` builds the index **without locking** the table for writes (PostgreSQL). Important in production.

Other common query fixes:
- Select only the columns you need (not `SELECT *`).
- Fix **N+1 queries** (the ORM runs one query per row in a loop).
- Add **pagination** (`LIMIT`) to big result sets.
- **Cache** results that don't change often (ElastiCache/Redis).

---

## 🛠️ Part 2: Too many connections

### Step 1 — See who's connected

```sql
SELECT usename, application_name, state, count(*)
FROM pg_stat_activity
GROUP BY 1, 2, 3
ORDER BY 4 DESC;
```

```
 usename | application_name |        state        | count
---------+------------------+---------------------+-------
 app     | orders-api       | idle                |   380
 app     | orders-api       | active              |    25
```

Hundreds of **idle** connections means the app opens too many and doesn't share them.

### Step 2 — Do the maths

```
App pods: 40   ×   connection pool size per pod: 10   =   400 connections
RDS max_connections (db.t3.medium): ~400  →  full
```

Autoscaling made it worse: more pods → more connections.

### Step 3 — Fix it

| Fix | How |
|---|---|
| **Right-size the pool per pod** | e.g., pool size 5 instead of 20 (HikariCP `maximumPoolSize`) |
| **RDS Proxy** | Pools and shares connections across all app instances; also speeds up failover |
| **PgBouncer** | Same idea, self-managed |
| **Close leaked connections** | Make sure the code returns connections to the pool |
| **Bigger instance** | Raises `max_connections`, but only after fixing the above |

---

## 🧭 When to scale the database

Only **after** fixing queries and connections:
- **Read-heavy?** Add **read replicas** and send reads there.
- **Still CPU-bound?** Move to a larger instance class (short downtime with Multi-AZ failover).
- **Unpredictable load?** Consider **Aurora Serverless v2**.

---

## 🛡️ Prevention

- CloudWatch alarms: `CPUUtilization > 80%`, `DatabaseConnections` near the max, `FreeableMemory`, `ReadLatency`/`WriteLatency`.
- Turn on **Performance Insights** and the **slow query log** (`log_min_duration_statement`).
- Review the query plan of new queries in code review, and load test with **production-sized data**.

---

### 🔗 Related
- [The website returns 502, 503 or 504 errors](03-alb-502-503-504.md)
- [Design a highly available application on AWS](08-high-availability-design.md)
