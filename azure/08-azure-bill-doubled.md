# The Azure bill doubled in a month

> **Level:** Intermediate · **Topic:** Azure cost management

---

## 🧩 Scenario

> Finance flags that last month's Azure bill was **twice** the usual amount. No big project launched. How do you find the cause and reduce the cost?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Cost Management + Billing** | Azure's tool for analysing spend by service, resource group, tag, meter and time. |
| **Meter** | The specific thing you pay for (e.g., "D4s v5 hours", "LRS data stored", "Log Analytics data ingestion"). |
| **Reservations / Savings plan** | Discounts for committing to 1 or 3 years of usage. |
| **Azure Advisor** | Gives cost (and other) recommendations, e.g., idle or oversized resources. |
| **Anomaly alerts** | Notifications when spend suddenly changes. |

---

## 🛠️ Step-by-step investigation

### Step 1 — Find which service grew

**Cost Management → Cost analysis** → *Daily costs*, group by **Service name**, compare with the previous month.

```
Service                Last month   This month
Virtual Machines       $8,000       $8,400
Log Analytics          $600         $5,200   ⚠️
Azure Kubernetes       $3,000       $6,100   ⚠️
Bandwidth              $300         $1,900   ⚠️
```

### Step 2 — Drill down

Group by **Resource group**, **Resource**, **Meter**, and **Tag** (team/environment). Look at the **daily** chart: a sudden step on one day points to a change on that day.

### Step 3 — Match to the usual suspects

| Culprit | Why it costs a lot | Fix |
|---|---|---|
| **Log Analytics ingestion** | Debug logging or verbose diagnostics sent to the workspace (charged per GB) | Lower log levels; filter with data collection rules; use **Basic/Auxiliary logs** tables for noisy data; set retention |
| **AKS node pools scaled up** and never down | Autoscaler max too high; a pool left at a big size | Check autoscaler settings; use spot node pools for batch; stop dev clusters at night |
| **VMs left running** (test, POC) | Paying 24/7 | Auto-shutdown for dev/test; delete unused VMs |
| **Premium disks / unattached disks** | Disks keep costing after VMs are deleted | Delete orphaned disks; right-size disk tiers |
| **Egress bandwidth** | Data leaving Azure or crossing regions | Cache with CDN/Front Door; keep chatty services in the same region |
| **Oversized SKUs** (App Service plans, SQL tiers) | Paying for capacity never used | Use Advisor's right-size recommendations |
| **Forgotten resources** (public IPs, gateways, App Gateways, Firewall) | Hourly charges even when idle | Clean up; tag everything with an owner |
| **Compromised subscription** | Unknown VMs/GPU usage in odd regions | Check Activity Log; Defender for Cloud alerts |

**Find unattached managed disks:**

```bash
az disk list --query "[?diskState=='Unattached'].{name:name, rg:resourceGroup, sizeGb:diskSizeGb, sku:sku.name}" -o table
```

**Top Log Analytics tables by ingestion (KQL):**

```kusto
Usage
| where TimeGenerated > ago(30d)
| where IsBillable == true
| summarize GB = sum(Quantity) / 1000 by DataType
| order by GB desc
```

---

## 🛠️ Step 4 — Reduce cost for the long term

| Action | Typical saving |
|---|---|
| **Reservations / Savings plan** for steady VMs/AKS nodes | Up to ~60–70% |
| **Azure Hybrid Benefit** (existing Windows Server/SQL licences) | Significant for Windows/SQL |
| **Spot VMs** for batch/fault-tolerant work | Up to ~90% |
| **Autoscaling** + schedules for non-prod | Pay only when used |
| **Storage lifecycle** (Hot → Cool → Archive) | Large for old data |

---

## 🛡️ Prevention

- **Budgets** with alerts per subscription/resource group, and **cost anomaly alerts**.
- Required **tags** (owner, environment, cost centre) enforced by **Azure Policy**.
- Monthly **FinOps review** of the top costs with each team.
- Show cost impact in PRs with **Infracost** (supports Azure Terraform).

---

### 🔗 Related
- [The AWS bill suddenly jumped by 40%](../aws/04-bill-spike.md)
- [Enforcing standards with Azure Policy](06-enforce-standards-azure-policy.md)
