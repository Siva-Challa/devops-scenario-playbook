# The AWS bill tripled overnight, and nobody deployed anything

> **Level:** Intermediate → Advanced · **Topic:** AWS cost and security incident response

---

## 🧩 Scenario

> A cost anomaly alert fires: yesterday's AWS spend was **3x** the normal daily amount. There were no deployments and no planned changes. What's your step-by-step response?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Cost Anomaly Detection** | An AWS feature that learns your normal spend and alerts when it jumps. |
| **Cost Explorer** | Shows spend by service, account, region and usage type, down to daily (or hourly) detail. |
| **CloudTrail** | A log of every API call: who did what, when, from where. |
| **Compromised credentials** | Leaked access keys used by an attacker, often to launch expensive instances for crypto-mining. |
| **Runaway resource** | Something that keeps growing on its own: a retry loop, a log flood, autoscaling that never scales back. |

> 💡 **"No deployments" is the important clue.** Spend that jumps 3x overnight with no changes is either **something running away on its own** or **someone who shouldn't be in your account**. Treat it as a possible security incident until you've ruled that out.

---

## 🛠️ Step-by-step response

### Step 1 — Is it still growing? (first 10 minutes)

Look at **hourly** spend, not just daily:

**Cost Explorer** → Granularity: **Hourly** (or Daily for the last 7 days) → Group by **Service**.

- Still rising? Act fast. Every hour costs money.
- Flat again? You have a little more time to investigate.

### Step 2 — Find which service, region and usage type

Group by **Service**, then by **Region**, then by **Usage type**:

```
Service: EC2-Instances   Region: ap-south-1 (Mumbai)   Usage: BoxUsage:p4d.24xlarge   +$4,800
```

Red flags that point to an attacker:
- Spend in a **region you never use**.
- **GPU or very large instances** (`p3`, `p4d`, `g5`, `x2`) that nobody launched.
- Many instances launched at an odd hour.

### Step 3 — Who created it? (CloudTrail)

```bash
aws cloudtrail lookup-events --region ap-south-1 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=RunInstances \
  --start-time 2026-12-03T00:00:00Z \
  --query 'Events[].{time:EventTime,user:Username,event:EventName}' --output table
```

```
| 2026-12-03T02:14:07Z | ci-deploy-user | RunInstances |
```

- **A real person or pipeline you know** → it's a runaway or a mistake. Go to Step 5.
- **A user or key you don't recognise, an unusual source IP, or an old CI key** → treat it as a **security incident**. Go to Step 4.

### Step 4 — If it looks like compromise: contain first

1. **Disable the access key** (don't delete it yet; you need it for the investigation):
   ```bash
   aws iam update-access-key --user-name ci-deploy-user \
     --access-key-id AKIA... --status Inactive
   ```
2. **Stop or terminate the unknown resources** in every region. Check all regions, because attackers spread out:
   ```bash
   for r in $(aws ec2 describe-regions --query 'Regions[].RegionName' --output text); do
     echo "== $r"; aws ec2 describe-instances --region $r \
       --filters Name=instance-state-name,Values=running \
       --query 'Reservations[].Instances[].[InstanceId,InstanceType,LaunchTime]' --output text
   done
   ```
3. Look for **persistence**: new IAM users, new access keys, new roles, Lambda functions, changed security groups.
4. Follow your incident process and **open an AWS Support case**. AWS can sometimes credit charges caused by compromise if you act quickly.

See also [A cloud access key was leaked](05-leaked-access-key.md).

### Step 5 — If it's a runaway: find and stop the loop

| Usage type that jumped | Typical runaway |
|---|---|
| `NatGateway-Bytes` | A job pulling large data through NAT, e.g., from S3 without a VPC endpoint |
| `DataTransfer-Out-Bytes` | Something serving or copying lots of data out to the internet |
| `CloudWatch` `DataProcessing-Bytes` | A debug log level left on, or a crash loop writing huge logs |
| `Lambda` `Request`/`Duration` | A function triggering itself (e.g., writes to the same S3 bucket that triggers it) |
| `EC2` `BoxUsage` (normal regions) | Autoscaling stuck at max; scale-in broken or a bad metric |
| `S3` `Requests-Tier1` | A misbehaving client doing millions of PUT/LIST calls |

Stop the cause (fix the trigger, lower the log level, cap the autoscaling group), then confirm the hourly spend falls.

### Step 6 — Communicate

Send a short update to your manager and finance: what happened, the estimated cost, what you stopped, and whether it was a security incident. Afterwards, run a blameless postmortem.

---

## 🛡️ Prevention

- Turn on **Cost Anomaly Detection** and **AWS Budgets** with alerts to a channel people watch.
- Use **SCPs** to deny unused regions and block expensive instance families you never use.
- Remove long-lived access keys; use **OIDC roles** for CI and **SSO** for people.
- Turn on **GuardDuty**; it detects crypto-mining and unusual API calls.
- Use **VPC endpoints** for S3 and DynamoDB to avoid NAT charges.
- Set **maximum sizes** on autoscaling groups and **reserved concurrency** on Lambda.

---

### 🔗 Related
- [The AWS bill suddenly jumped by 40%](04-bill-spike.md)
- [A cloud access key was leaked](05-leaked-access-key.md)
- [IAM permission boundaries and SCPs](19-iam-role-boundary-scp.md)
