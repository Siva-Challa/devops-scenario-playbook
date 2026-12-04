# The AWS bill suddenly jumped by 40%

> **Level:** Intermediate · **Topic:** AWS cost optimisation (FinOps)

---

## 🧩 Scenario

> Finance asks why this month's AWS bill is **40% higher** than last month. Nobody remembers launching anything big. How do you find the cause and bring the cost down?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Cost Explorer** | The AWS tool that shows spending by service, account, region, tag and usage type. |
| **Usage type** | The detailed line item, e.g., `NatGateway-Bytes` or `DataTransfer-Out-Bytes`. |
| **Cost allocation tags** | Tags like `team` or `project` that let you split the bill by owner. |
| **Savings Plans / Reserved Instances** | Discounts (up to ~70%) in exchange for committing to a level of usage for 1–3 years. |
| **Spot instances** | Spare AWS capacity at big discounts, but AWS can take it back with 2 minutes' notice. |

---

## 🛠️ Step-by-step investigation

### Step 1 — Find WHICH service grew

**Cost Explorer** → group by **Service**, compare this month with last month (daily granularity).

```
Service                 Last month   This month   Change
Amazon EC2 - Other      $3,100       $6,900       +$3,800  ⚠️
Amazon EC2 - Compute    $8,200       $8,400       +$200
Amazon RDS              $2,900       $3,000       +$100
CloudWatch              $400         $1,600       +$1,200  ⚠️
```

### Step 2 — Drill into the usage type

Group by **Usage type** for the services that jumped. **"EC2 - Other"** hides several things:

| Usage type | What it is |
|---|---|
| `NatGateway-Bytes` | Data processed by NAT gateways |
| `DataTransfer-Regional-Bytes` | Traffic **between availability zones** |
| `EBS:VolumeUsage` | Disk storage (including **unattached** volumes) |
| `EBS:SnapshotUsage` | Old snapshots piling up |

### Step 3 — Narrow down to the owner

Group by **linked account**, **region**, and **tags** (`team`, `environment`). A spike in a region you don't normally use can be a sign of **compromised credentials** (crypto-mining).

### Step 4 — When did it start?

Look at the **daily** chart. A sudden step up on a specific day points to a deployment or change on that day; check what was released.

---

## 🔍 The usual suspects

| Culprit | Why it costs a lot | Fix |
|---|---|---|
| **NAT gateway data processing** | ~$0.045–0.059 per GB through the NAT. Pulling container images or S3 data through it adds up fast. | **VPC endpoints**: free gateway endpoints for S3/DynamoDB; interface endpoints for ECR, etc. |
| **Cross-AZ traffic** | Charged in both directions between AZs | Keep chatty services in the same AZ where sensible; use topology-aware routing |
| **CloudWatch Logs ingestion** | Debug logging left on, or a noisy app | Lower the log level; set retention; filter what's shipped |
| **Forgotten resources** | Test environments, old load balancers, idle RDS | Tag everything; clean up; auto-stop dev |
| **Unattached EBS volumes & old snapshots** | Paying for storage nobody uses | Delete them; lifecycle policies (Data Lifecycle Manager) |
| **Oversized instances** | Running at 5% CPU | Rightsize using **Compute Optimizer** |
| **gp2 volumes** | gp3 is ~20% cheaper with better baseline performance | Migrate gp2 → gp3 (online, no downtime) |
| **No discounts on steady usage** | On-demand price for 24/7 workloads | **Savings Plans** for the steady baseline |
| **Compromised account** | Unknown instances in unusual regions | Investigate immediately (see [Leaked access key](05-leaked-access-key.md)) |

**Find unattached volumes:**

```bash
aws ec2 describe-volumes --filters Name=status,Values=available \
  --query 'Volumes[].{ID:VolumeId,Size:Size,Created:CreateTime}' --output table
```

---

## 🛡️ Prevention

| Practice | Tool |
|---|---|
| **Alerts on unusual spend** | AWS **Cost Anomaly Detection** + **AWS Budgets** alerts |
| **Every resource tagged with an owner** | Tag policies, enforced in Terraform / SCPs |
| **Show each team its own costs** | Cost allocation tags, dashboards per team |
| **Turn off non-prod at night/weekends** | Instance Scheduler, scheduled scaling to 0 |
| **Review monthly** | A short FinOps review of the top costs |
| **Check cost in pull requests** | `infracost` shows the cost change of a Terraform PR |

---

### 🔗 Related
- [Private instances need internet access (NAT vs endpoints)](06-private-subnet-internet-access.md)
- [An IAM access key was leaked](05-leaked-access-key.md)
- [The AWS bill tripled overnight, and nobody deployed anything](21-bill-tripled-overnight.md)
