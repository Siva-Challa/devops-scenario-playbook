# Design a highly available web application on AWS

> **Level:** Intermediate · **Topic:** AWS architecture

---

## 🧩 Scenario

> Your company's web application runs on a **single EC2 instance** with a database on the same server. Last month the instance failed and the site was down for 3 hours. Design an architecture that keeps running when a server, or a whole availability zone, fails.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Region** | A geographic area (e.g., `ap-southeast-2` Sydney). |
| **Availability Zone (AZ)** | One or more separate data centres inside a region, with independent power and networking. Regions have 3+ AZs. |
| **High availability (HA)** | The app keeps working when parts of it fail. |
| **Single point of failure (SPOF)** | One component whose failure takes everything down. |
| **Stateless** | The server keeps no user data locally, so any server can handle any request. |
| **RTO / RPO** | **RTO** = how quickly you must recover. **RPO** = how much data you can afford to lose. |

---

## 🧱 The target architecture

```
                    Route 53 (DNS + health checks)
                               │
                     CloudFront (CDN) + WAF
                               │
             Application Load Balancer (spans 3 AZs)
          ┌────────────────────┼────────────────────┐
        AZ-a                 AZ-b                 AZ-c
   ┌──────────┐         ┌──────────┐         ┌──────────┐
   │ App (ASG)│         │ App (ASG)│         │ App (ASG)│   ← private subnets
   └────┬─────┘         └────┬─────┘         └────┬─────┘
        │                    │                    │
   ┌────┴─────┐         ┌────┴─────┐              │
   │ RDS      │◄──sync──│ RDS      │              │
   │ Primary  │  repl.  │ Standby  │              │
   └──────────┘         └──────────┘              │
          ElastiCache (sessions/cache, Multi-AZ) ─┘
          S3 (static files, uploads)
```

---

## 🛠️ Building it step by step

### 1️⃣ Spread the app servers across AZs

- An **Auto Scaling Group (ASG)** with instances in **at least 2–3 AZs** (or ECS/EKS spread across AZs).
- **Minimum capacity** big enough that losing one AZ still leaves enough servers (e.g., 3 AZs × 2 instances; losing one AZ leaves 4).
- The ASG **replaces unhealthy instances automatically**.

### 2️⃣ Put a load balancer in front

- An **ALB** across all AZs, with **health checks** on `/health`.
- Unhealthy instances stop getting traffic within seconds.

### 3️⃣ Make the app stateless

If user sessions or uploads are stored **on the server's disk**, users lose them when that server dies.

| State | Move it to |
|---|---|
| User sessions | **ElastiCache (Redis)** or DynamoDB |
| Uploaded files | **S3** |
| Static assets (images, JS, CSS) | **S3 + CloudFront** |

### 4️⃣ Make the database highly available

- **RDS Multi-AZ:** a standby copy in another AZ, kept in sync. If the primary fails, RDS **fails over automatically** (usually 1–2 minutes) and the DNS endpoint points to the new primary.
- Or **Aurora**: storage replicated across 3 AZs, faster failover, up to 15 read replicas.
- Turn on **automated backups** and **point-in-time recovery**.

> 💡 **Multi-AZ ≠ read replica.** Multi-AZ is for **failover** (the standby isn't readable in the classic setup). Read replicas are for **spreading read load** (asynchronous, can lag behind).

### 5️⃣ Remove remaining single points of failure

| Hidden SPOF | Fix |
|---|---|
| One **NAT gateway** | One NAT gateway per AZ |
| Cron jobs on "server 1" only | EventBridge Scheduler + Lambda/ECS tasks, or a leader election |
| Hard-coded IP of one server | Use the ALB or DNS names |
| App doesn't **reconnect** after DB failover | Use the RDS endpoint (not an IP), set a low DNS TTL in the app, add retry logic |

### 6️⃣ Security

- App and database in **private subnets**; only the ALB is public.
- Security groups: ALB → app port; app → database port. Nothing else.
- **WAF** on the ALB/CloudFront for common attacks.

---

## ✅ Test it (most teams skip this!)

- **Terminate** an app instance → does the ASG replace it, with no user errors?
- **Reboot RDS with failover** (`aws rds reboot-db-instance --force-failover`) → does the app recover by itself?
- Simulate an **AZ failure** with **AWS Fault Injection Service (FIS)**.

---

## 🌍 Need to survive a whole region failing?

Multi-AZ protects against server and AZ failures. For **region** failures, choose a DR strategy based on RTO/RPO and budget:

| Strategy | Recovery time | Cost |
|---|---|---|
| **Backup & restore** (backups copied to another region) | Hours | 💲 |
| **Pilot light** (database replicated, servers off) | ~10s of minutes | 💲💲 |
| **Warm standby** (small copy always running) | Minutes | 💲💲💲 |
| **Active-active** (full traffic in both regions) | Seconds | 💲💲💲💲 |

---

### 🔗 Related
- [The website returns 502, 503 or 504 errors](03-alb-502-503-504.md)
- [RDS database at 95% CPU](07-rds-high-cpu-connections.md)
