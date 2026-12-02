# An AWS access key was leaked publicly

> **Level:** Intermediate · **Topic:** AWS security incident

---

## 🧩 Scenario

> You get an email from AWS (or GitHub) saying an **AWS access key** was found in a **public GitHub repository**. It belongs to an IAM user with broad permissions. What do you do, step by step?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Access key** | A long-lived username/password pair for programs: `AKIA…` (ID) + a secret key. |
| **CloudTrail** | The AWS log of **every API call**: who did what, when, and from where. |
| **GuardDuty** | An AWS service that detects suspicious activity (e.g., crypto-mining, unusual API calls). |
| **Persistence** | Backdoors an attacker creates (new users, keys, roles) so they keep access even after you remove the leaked key. |

> ⏱️ Automated bots scan GitHub for keys **within minutes** of a push. Assume the key has already been used.

---

## 🛠️ Step-by-step response

### Step 1 — Disable the key immediately

```bash
aws iam update-access-key \
  --user-name deploy-bot \
  --access-key-id AKIAIOSFODNN7EXAMPLE \
  --status Inactive
```

**Deactivate first** (it can be reactivated if something critical breaks), then **delete** once you're sure.

> If the key may have created other keys, also attach a **deny-all policy** to the user for now.

### Step 2 — Find out what the key did

CloudTrail → **Event history** → filter by **Access key ID**:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=AKIAIOSFODNN7EXAMPLE \
  --max-results 50
```

Look for suspicious activity:

| Event | Why it's suspicious |
|---|---|
| `CreateUser`, `CreateAccessKey`, `CreateLoginProfile` | Creating backdoor users/keys |
| `AttachUserPolicy`, `PutRolePolicy` | Giving itself more power |
| `RunInstances` in **unusual regions**, large GPU instance types | **Crypto-mining** |
| `GetObject` / `ListBuckets` on many buckets | **Data theft** |
| `StopLogging`, `DeleteTrail` | Trying to hide |

Check **all regions**; attackers often use regions you don't normally watch.

### Step 3 — Remove anything the attacker created

- Delete unknown IAM users, access keys, roles and policies.
- Terminate unknown EC2 instances, Lambda functions, etc.
- Check for new **SSH keys**, security group changes and resource policies that open access.

### Step 4 — Rotate and fix the source

- Give the systems that legitimately used the key a **new** credential (ideally an **IAM role**, not another key).
- **Remove the key from the Git repository history** (see [Secret committed to Git](../devsecops/02-secret-committed-to-git.md)), and make the repo private if it shouldn't be public.

### Step 5 — Contact AWS and assess the damage

- Open an **AWS Support** case (especially if there are big unexpected charges).
- If data was accessed, follow your company's **security incident process** (it may require notifying customers or regulators).

### Step 6 — Write a postmortem

How did the key end up in the code? Why did the user have so many permissions? What will stop it happening again?

---

## 🛡️ Prevention

| Practice | How |
|---|---|
| **No long-lived keys at all** | IAM roles for EC2/ECS/Lambda, **OIDC** for CI/CD, **IAM Identity Center** (SSO) for people |
| **Scan before code is pushed** | `gitleaks` / `git-secrets` pre-commit hooks |
| **Block pushes with secrets** | GitHub **push protection** / secret scanning |
| **Least privilege** | Users and roles only get the permissions they need |
| **Detect quickly** | **GuardDuty** on in every region; alerts on root usage and `CreateAccessKey` |
| **Find old keys** | IAM credential report; alert on keys older than 90 days |

```bash
aws iam generate-credential-report
aws iam get-credential-report --query Content --output text | base64 -d | cut -d, -f1,9,10,11
```

---

### 🔗 Related
- [Giving a pipeline cloud access without keys (OIDC)](../cicd/05-cloud-credentials-oidc.md)
- [Secret committed to Git](../devsecops/02-secret-committed-to-git.md)
