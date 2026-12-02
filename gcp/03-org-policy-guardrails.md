# Setting organisation-wide guardrails in Google Cloud

> **Level:** Intermediate · **Topic:** GCP governance

---

## 🧩 Scenario

> Your company is growing on Google Cloud: dozens of projects, created by different teams. A security review found **public buckets**, **VMs with external IPs**, resources in **unapproved regions**, and **service account keys** everywhere. How do you put guardrails in place for the whole organisation?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Resource hierarchy** | Organization → Folders → Projects → Resources. Policies are **inherited** downwards. |
| **Organization Policy Service** | Sets **constraints** (rules) on what can be configured, e.g., "no external IPs". |
| **Constraint** | One rule. Some are **boolean** (on/off), some are **lists** (allowed/denied values). |
| **IAM** | Who can do what. Separate from org policies, which restrict **how** things can be configured. |
| **VPC Service Controls** | A security perimeter around services (e.g., BigQuery, Storage) to stop data being copied out. |

---

## 🧭 Structure first

```
Organization (acme.com)
├── Folder: Shared         (networking host project, logging, security)
├── Folder: Production
│   ├── orders-prod
│   └── payments-prod
├── Folder: Non-production
│   ├── orders-dev
│   └── orders-staging
└── Folder: Sandbox        (looser rules, strict budget)
```

Apply guardrails at the **organisation** or **folder** level, so every new project inherits them automatically.

---

## 🛠️ Step-by-step: key guardrails

### 1. Block public access to Cloud Storage

```bash
gcloud resource-manager org-policies enable-enforce \
  constraints/storage.publicAccessPrevention --organization=123456789012

gcloud resource-manager org-policies enable-enforce \
  constraints/storage.uniformBucketLevelAccess --organization=123456789012
```

### 2. No external IPs on VMs (except approved ones)

```yaml
# policy.yaml
name: organizations/123456789012/policies/compute.vmExternalIpAccess
spec:
  rules:
    - denyAll: true
```

```bash
gcloud org-policies set-policy policy.yaml
```

VMs reach the internet through **Cloud NAT** instead, and admins connect with **IAP**.

### 3. Allow only approved regions

```yaml
name: organizations/123456789012/policies/gcp.resourceLocations
spec:
  rules:
    - values:
        allowedValues:
          - in:australia-locations
```

### 4. Stop service account keys being created

```bash
gcloud resource-manager org-policies enable-enforce \
  constraints/iam.disableServiceAccountKeyCreation --organization=123456789012
```

Workloads use **Workload Identity** instead (see the related scenarios).

### 5. Restrict who can be granted access (domain-restricted sharing)

```yaml
name: organizations/123456789012/policies/iam.allowedPolicyMemberDomains
spec:
  rules:
    - values:
        allowedValues:
          - C0abc123      # your Google Workspace/Cloud Identity customer ID
```

This stops people from sharing resources with personal Gmail accounts.

### 6. Exceptions at a lower level

A folder or project can **override** a policy when there's an approved reason (e.g., a public website bucket in one project). Keep these exceptions few and documented.

---

## 🛠️ Other layers to add

| Layer | Purpose |
|---|---|
| **IAM via groups at folder level** | Teams get access to their folder's projects |
| **Centralised logging** (aggregated log sinks) | All audit logs in a secure logging project |
| **Security Command Center** | Finds misconfigurations and threats across the org |
| **VPC Service Controls** | Protects sensitive data services from exfiltration |
| **Budgets and alerts** per project | Cost control |
| **Project factory** (Terraform) | Every new project is created with the right settings |

---

## 🛡️ Rollout tips

- Use **dry-run** mode for org policies (where supported) and check what would be blocked.
- Communicate before enforcing, and give teams time to fix existing resources.
- Manage org policies in **Terraform** (`google_org_policy_policy`) with code review.

---

### 🔗 Related
- [GKE: giving pods access to Google Cloud without keys](01-gke-workload-identity.md)
- [Enforcing standards across subscriptions with Azure Policy](../azure/06-enforce-standards-azure-policy.md)
