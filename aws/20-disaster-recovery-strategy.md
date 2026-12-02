# Disaster recovery: choosing a strategy (RTO and RPO)

> **Level:** Intermediate → Advanced · **Topic:** AWS resilience / DR

---

## 🧩 Scenario

> Your production workload runs in a **single AWS region**. Management asks: *"What happens if the whole region goes down? Design a disaster recovery plan."* The business says it can accept **at most 1 hour** of downtime and **15 minutes** of lost data. What do you propose?

---

## 📖 Key terms

| Term | In simple words | Example |
|---|---|---|
| **RTO** (Recovery Time Objective) | How quickly you must be **running again** | "Back within 1 hour" |
| **RPO** (Recovery Point Objective) | How much **data** you can afford to lose | "At most the last 15 minutes" |
| **DR region** | A second region where you recover | Sydney → Melbourne |
| **Failover / failback** | Switching to the DR region / switching back later | |

> 💡 RTO and RPO are **business decisions**. Faster recovery costs more. Ask the business for these numbers first, per application.

---

## 🧭 The four standard strategies

| Strategy | How it works | RTO | RPO | Cost |
|---|---|---|---|---|
| **Backup & restore** | Backups copied to the DR region; rebuild everything when needed | Hours–day | Hours | 💲 |
| **Pilot light** | Data **replicated** continuously; infrastructure defined but mostly **off**; scale up on failover | 10s of minutes–1 hour | Seconds–minutes | 💲💲 |
| **Warm standby** | A **smaller, running copy** of everything in the DR region; scale up on failover | Minutes | Seconds | 💲💲💲 |
| **Active-active (multi-site)** | Full capacity in **both** regions, serving traffic all the time | Near zero | Near zero | 💲💲💲💲 |

**For RTO 1 hour / RPO 15 minutes:** **Pilot light** fits well (warm standby if you want more margin).

---

## 🛠️ Designing a pilot light setup

### 1. Data: replicate continuously (this drives your RPO)

| Data store | Cross-region option |
|---|---|
| Aurora | **Aurora Global Database** (replication lag usually < 1s; promote in about a minute) |
| RDS | **Cross-region read replica** (promote on failover) or automated backup replication |
| DynamoDB | **Global tables** |
| S3 | **Cross-Region Replication (CRR)** |
| EBS / EC2 | **AWS Backup** copies, or **AWS Elastic Disaster Recovery (DRS)** |
| Secrets | Secrets Manager **replica secrets** |

### 2. Infrastructure: ready to create quickly (this drives your RTO)

- All infrastructure in **Terraform/CloudFormation**, with the DR region as a variable.
- **Container images** replicated (ECR cross-region replication).
- **AMIs** copied to the DR region.
- Core networking (VPC, subnets) already created; compute at **zero or minimal** size.

### 3. Traffic: switch with DNS

**Route 53 failover** (see [Route 53 routing](18-route53-routing-and-failover.md)) or Application Recovery Controller.

---

## 🛠️ The failover runbook (simplified)

```
1. Declare a disaster (who decides? write it down!)
2. Promote the DR database (Aurora Global: "failover" / detach and promote)
3. Scale up compute in the DR region (ASG desired capacity, EKS node groups, ECS services)
4. Check config points to the DR resources (endpoints, queues, buckets)
5. Smoke test the application in the DR region
6. Switch DNS / traffic to the DR region
7. Communicate status to customers and stakeholders
```

**Automate as much as possible** (scripts, Step Functions, SSM Automation runbooks). A manual 40-step runbook at 3 a.m. won't meet a 1-hour RTO.

---

## ✅ Test it (the part most companies skip)

- Run a **DR drill** at least once or twice a year: actually fail over to the DR region (staging first).
- Measure the **real** RTO and RPO achieved, and fix whatever was slow.
- Test **failback** too: getting back to the primary region is often harder.

---

## 🛡️ Common gaps

| Gap | Fix |
|---|---|
| Something only exists in the primary region (a secret, a parameter, a certificate, a third-party allowlist with the primary IPs) | Inventory dependencies; replicate everything |
| Service quotas in the DR region are lower | Request quota increases **in advance** |
| Nobody knows who can declare a disaster | Clear decision process and contacts |
| DR plan document is out of date | Treat DR config as code and test it |

---

### 🔗 Related
- [Route 53: routing users and failing over between regions](18-route53-routing-and-failover.md)
- [The app runs in multiple AZs, yet one AZ failure caused an outage](12-multi-az-still-down.md)
