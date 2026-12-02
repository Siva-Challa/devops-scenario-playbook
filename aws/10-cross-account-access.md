# Giving one AWS account access to another (cross-account roles)

> **Level:** Intermediate · **Topic:** AWS IAM

---

## 🧩 Scenario

> Your company uses separate AWS accounts: **tooling** (CI/CD), **dev**, and **prod**. The CI/CD pipeline in the tooling account must deploy into prod. Someone suggests *"just create an IAM user in prod and store its keys in CI"*. What's the right way?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **IAM role** | An identity with permissions that can be **assumed** temporarily. No password or long-lived keys. |
| **Trust policy** | Says **who** may assume the role (which account, role or service). |
| **Permissions policy** | Says **what** the role can do once assumed. |
| **`sts:AssumeRole`** | The API call that swaps your identity for temporary role credentials. |
| **External ID** | An extra shared value, used mainly when a **third-party** company assumes a role in your account. |

---

## 🧭 How it works

```
Tooling account (111111111111)          Prod account (222222222222)
┌────────────────────────────┐          ┌──────────────────────────────┐
│ CI role: ci-deployer        │──AssumeRole──►│ Role: prod-deployer          │
│ (via OIDC from the pipeline)│          │ Trust: tooling CI role only  │
└────────────────────────────┘          │ Permissions: deploy only     │
                                         └──────────────────────────────┘
```

Temporary credentials (e.g., valid for 1 hour). Nothing long-lived to leak.

---

## 🛠️ Step-by-step setup

### Step 1 — In the PROD account: create the role and trust policy

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "AWS": "arn:aws:iam::111111111111:role/ci-deployer"
    },
    "Action": "sts:AssumeRole",
    "Condition": {
      "StringEquals": { "aws:PrincipalOrgID": "o-abc123xyz" }
    }
  }]
}
```

> Trust the **specific role**, not the whole account (`arn:aws:iam::111111111111:root`). Trusting `root` means **any** identity in that account that's allowed to call AssumeRole can use it.

Attach a **permissions policy** with only what deployments need (e.g., ECS update, ECR read, specific S3 buckets).

### Step 2 — In the TOOLING account: allow the CI role to assume it

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "sts:AssumeRole",
    "Resource": "arn:aws:iam::222222222222:role/prod-deployer"
  }]
}
```

**Both sides** must allow it: the trust policy (prod) **and** the caller's permissions (tooling).

### Step 3 — Use it

**CLI profile:**

```ini
# ~/.aws/config
[profile prod-deploy]
role_arn       = arn:aws:iam::222222222222:role/prod-deployer
source_profile = tooling
```

**In a pipeline (GitHub Actions):**

```yaml
- uses: aws-actions/configure-aws-credentials@v4
  with:
    role-to-assume: arn:aws:iam::111111111111:role/ci-deployer      # via OIDC
    aws-region: ap-southeast-2
- uses: aws-actions/configure-aws-credentials@v4
  with:
    role-to-assume: arn:aws:iam::222222222222:role/prod-deployer    # role chaining
    role-chaining: true
    aws-region: ap-southeast-2
```

**Terraform provider:**

```hcl
provider "aws" {
  region = "ap-southeast-2"
  assume_role {
    role_arn     = "arn:aws:iam::222222222222:role/prod-deployer"
    session_name = "terraform-ci"
  }
}
```

### Step 4 — Verify

```bash
aws sts get-caller-identity --profile prod-deploy
# "Arn": "arn:aws:sts::222222222222:assumed-role/prod-deployer/..."
```

---

## 🔍 Troubleshooting `AccessDenied` on AssumeRole

| Check | Common mistake |
|---|---|
| Trust policy principal | Typo in the account ID or role name |
| Caller's IAM policy | Missing `sts:AssumeRole` for that role ARN |
| Conditions | `aws:PrincipalOrgID`, External ID or source IP don't match |
| SCPs | An organisation policy blocks `sts:AssumeRole` |
| Session duration | Asking for longer than the role's `MaxSessionDuration` |

**CloudTrail** in the **target** account shows the `AssumeRole` event and the error.

---

## 🧭 For people (not pipelines)

Use **IAM Identity Center** (AWS SSO): users log in once and pick an account + permission set. No IAM users or access keys in each account.

---

### 🔗 Related
- [Giving a pipeline cloud access without secret keys](../cicd/05-cloud-credentials-oidc.md)
- [Design a multi-account landing zone](17-multi-account-landing-zone.md)
