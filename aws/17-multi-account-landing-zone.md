# Designing a multi-account AWS setup (landing zone)

> **Level:** Intermediate → Advanced · **Topic:** AWS architecture / governance

---

## 🧩 Scenario

> Your company runs **everything in one AWS account**: dev, test and production, every team, plus the CI/CD tools. A developer's test script once deleted a production resource. You're asked to design a proper **multi-account** structure. What does it look like?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **AWS Organizations** | Groups many AWS accounts under one management account, with central billing and policies. |
| **OU (Organizational Unit)** | A folder of accounts (e.g., "Prod", "Non-prod"). Policies can be applied per OU. |
| **SCP (Service Control Policy)** | A guardrail on an OU/account: the **maximum** anyone there can do (even admins). |
| **Landing zone** | A ready-made, secure multi-account baseline. |
| **AWS Control Tower** | AWS's service for setting up and governing a landing zone. |
| **IAM Identity Center** | Single sign-on for people across all accounts. |

> 💡 An **AWS account is the strongest isolation boundary** in AWS. Separate accounts mean a mistake in one can't touch another.

---

## 🧭 A typical structure

```
Root (management account: billing + Organizations only, no workloads)
├── Security OU
│   ├── log-archive       (all CloudTrail/Config logs, write-once)
│   └── security-tooling  (GuardDuty, Security Hub delegated admin)
├── Infrastructure OU
│   ├── network           (Transit Gateway, shared VPCs, DNS, egress)
│   └── shared-services   (CI/CD, artifact registry, monitoring)
├── Workloads OU
│   ├── Prod OU
│   │   ├── orders-prod
│   │   └── payments-prod
│   └── Non-prod OU
│       ├── orders-dev
│       └── orders-staging
├── Sandbox OU            (experiments, strict budget limits)
└── Suspended OU          (closed accounts)
```

---

## 🛠️ Step-by-step build

### Step 1 — Set up the foundation

Use **AWS Control Tower** (or Landing Zone Accelerator / Terraform AFT). It creates the management, log-archive and audit accounts, a baseline of guardrails, and **Account Factory** to create new accounts consistently.

### Step 2 — People log in through SSO

**IAM Identity Center** connected to your identity provider (Entra ID, Okta, Google). Create **permission sets** (ReadOnly, Developer, Admin) and assign them per account/group.

> No IAM users with passwords or access keys in workload accounts.

### Step 3 — Central logging and security

- **Organization CloudTrail** → logs to the **log-archive** account (S3 with Object Lock).
- **AWS Config** aggregator; **GuardDuty** and **Security Hub** with delegated admin in the security account.

### Step 4 — Guardrails with SCPs

**Deny leaving the organisation and disabling logging:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyLeaveOrg",
      "Effect": "Deny",
      "Action": "organizations:LeaveOrganization",
      "Resource": "*"
    },
    {
      "Sid": "ProtectCloudTrail",
      "Effect": "Deny",
      "Action": ["cloudtrail:StopLogging", "cloudtrail:DeleteTrail"],
      "Resource": "*"
    }
  ]
}
```

**Allow only approved regions** (with exceptions for global services):

```json
{
  "Effect": "Deny",
  "NotAction": ["iam:*", "organizations:*", "route53:*", "cloudfront:*", "support:*", "sts:*"],
  "Resource": "*",
  "Condition": {
    "StringNotEquals": { "aws:RequestedRegion": ["ap-southeast-2", "ap-southeast-4"] }
  }
}
```

### Step 5 — Networking

A **network account** with a **Transit Gateway** (or shared VPCs via AWS RAM) connecting workload VPCs and on-premises; central egress and inspection if required.

### Step 6 — CI/CD across accounts

The pipeline lives in the **shared-services** account and **assumes deploy roles** in each workload account (see [Cross-account access](10-cross-account-access.md)).

### Step 7 — Billing and ownership

Tag policies, **budgets per account**, and cost allocation by account = clear cost per team and environment.

---

## ✅ Benefits

| Before (one account) | After (multi-account) |
|---|---|
| A dev mistake can break prod | Prod is a separate account |
| Hard to see cost per team | Cost per account is automatic |
| Permissions are complex and risky | Simple: access is per account |
| One compromised key affects everything | Blast radius limited to one account |

---

### 🔗 Related
- [Giving one AWS account access to another](10-cross-account-access.md)
- [IAM role vs permission boundary vs SCP](19-iam-role-boundary-scp.md)
