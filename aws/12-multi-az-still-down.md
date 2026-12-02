# The app runs in multiple AZs, yet one AZ failure caused an outage

> **Level:** Advanced · **Topic:** AWS resilience

---

## 🧩 Scenario

> Your architecture diagram shows everything spread across **three Availability Zones**. Then AWS has a problem in **one AZ**, and your application goes down for 40 minutes anyway. How is that possible, and how do you find and fix the hidden weak points?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Availability Zone (AZ)** | One or more separate data centres in a region. AZ failures do happen. |
| **Zonal resource** | Lives in **one** AZ (EC2 instance, EBS volume, NAT gateway, a subnet). |
| **Regional resource** | Spread across AZs by AWS (S3, DynamoDB, SQS, ALB when enabled in several AZs). |
| **Static stability** | The system keeps working during a failure **without** needing to create new resources. |
| **N+1 capacity** | Enough spare capacity to lose one AZ and still handle full traffic. |

---

## 🛠️ The usual hidden single points of failure

| Hidden weakness | Why it breaks | Fix |
|---|---|---|
| **One NAT gateway** for all private subnets | That AZ fails → every AZ loses internet/AWS API access | One NAT gateway **per AZ**, each subnet routed to its own |
| **Not enough capacity in the remaining AZs** | Losing 1 of 3 AZs removes 33% of servers; the rest overload | **Over-provision** so 2 AZs can carry 100% (static stability) |
| **ASG relies on launching new instances** during the outage | Capacity in other AZs may be short; launching takes minutes | Keep capacity running in advance; use several instance types |
| **Pods packed into one AZ** | The scheduler put most replicas in the same zone | **Topology spread constraints** across zones |
| **Database failover not handled by the app** | RDS fails over (~60–120s), but the app caches the old IP or never reconnects | Use the RDS endpoint, short DNS TTL, connection retry; or RDS Proxy |
| **Single-AZ resources** (one EC2 "jump"/cron server, Redis without replicas, EBS-backed singletons) | Simply gone with the AZ | Make them multi-AZ or replaceable |
| **Load balancer only in some AZs** | Traffic can't reach the healthy AZs | Enable the ALB/NLB in all AZs (and cross-zone load balancing) |
| **Health checks too slow** | Traffic keeps going to the dead AZ for minutes | Tune health check intervals/thresholds |

---

## 🛠️ Step-by-step review of your setup

### Step 1 — List every component and where it runs

| Component | Zonal or regional? | In how many AZs? | What happens if AZ-a fails? |
|---|---|---|---|
| ALB | Regional | 3 | ✅ |
| App (EKS pods) | Zonal | **mostly AZ-a** ⚠️ | ❌ |
| NAT gateway | Zonal | **1 (AZ-a)** ⚠️ | ❌ |
| RDS | Multi-AZ | 2 | ⚠️ 1–2 min failover |
| ElastiCache | Zonal | **1 node** ⚠️ | ❌ |

### Step 2 — Fix the gaps

**Spread pods evenly across zones:**

```yaml
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: DoNotSchedule
    labelSelector:
      matchLabels:
        app: checkout
```

**Capacity maths for static stability (3 AZs):**

```
Peak needs 12 instances.
If 1 AZ is lost, the other 2 must still run 12 → 6 per AZ → 18 total.
```

**Make the app survive DB failover:** connection pools that validate connections, retries with backoff, and no long-lived DNS caching (e.g., Java `networkaddress.cache.ttl=30`).

### Step 3 — Test it

- **AWS Fault Injection Service (FIS)** has scenarios to simulate an **AZ power interruption**.
- At least: block one AZ's subnets with a NACL in staging, and watch what happens.
- **Route 53 Application Recovery Controller zonal shift** (or ALB zonal shift) lets you **move traffic away** from a bad AZ quickly.

---

## 🛡️ Good habits

- Include "**what happens if AZ-x fails?**" in every architecture review.
- Run **game days** a few times a year.
- Alarm on capacity per AZ, not just in total.

---

### 🔗 Related
- [Design a highly available web application on AWS](08-high-availability-design.md)
- [Disaster recovery: choosing a strategy](20-disaster-recovery-strategy.md)
