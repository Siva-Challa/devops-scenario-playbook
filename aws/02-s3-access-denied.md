# AccessDenied when reading from or writing to S3

> **Level:** Beginner → Intermediate · **Topic:** AWS IAM and S3

---

## 🧩 Scenario

> An application running on EC2 (or a Lambda, or a new IAM user) gets `AccessDenied` when it tries to read files from an S3 bucket. The IAM policy *looks* correct. How do you find what's blocking it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **IAM policy** | Permissions attached to a user or role: *"this identity may do X on Y"*. |
| **Bucket policy** | Permissions attached to the **bucket itself**: *"these identities may do X on this bucket"*. |
| **Explicit Deny** | A `"Effect": "Deny"` statement **anywhere** wins over every Allow. |
| **SSE-KMS** | Objects encrypted with a KMS key. To read them you also need permission on **that key**. |
| **Block Public Access** | Account/bucket settings that stop anything from being made public. |
| **SCP** | Service Control Policy: an organisation-wide rule that can block actions in an entire account. |

---

## 🧠 How AWS decides (simplified)

```
Is there an explicit DENY anywhere?  ──► yes → ❌ DENIED
             │ no
Is there an ALLOW (identity policy OR bucket policy)? ──► no → ❌ DENIED (default)
             │ yes
Do SCPs / permission boundaries / VPC endpoint policies also allow it? ──► no → ❌
             │ yes
✅ ALLOWED
```

So you need **an Allow**, and **no Deny on any layer**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Confirm WHO is making the request

The app may not be using the identity you think it is.

```bash
aws sts get-caller-identity
```

```json
{ "Arn": "arn:aws:sts::123456789012:assumed-role/web-app-role/i-0abc123" }
```

Check that this is the role you gave permissions to.

### Step 2 — Check the exact action and resource

Common mistakes in the IAM policy:

```json
{
  "Effect": "Allow",
  "Action": ["s3:GetObject", "s3:ListBucket"],
  "Resource": [
    "arn:aws:s3:::acme-reports",        ← needed for ListBucket (the bucket)
    "arn:aws:s3:::acme-reports/*"       ← needed for GetObject (the objects inside)
  ]
}
```

| Mistake | Result |
|---|---|
| Only `arn:aws:s3:::acme-reports` | `GetObject` denied (needs `/*`) |
| Only `.../*` | `ListBucket` denied |
| Wrong bucket name / typo | Everything denied |

### Step 3 — Check the bucket policy

S3 console → bucket → **Permissions → Bucket policy**. Look for:
- A **Deny** with conditions (e.g., deny unless the request comes from a specific VPC endpoint, or unless `aws:SecureTransport` is true).
- For **cross-account** access: the bucket policy must **also allow** the other account's role.

### Step 4 — Check KMS encryption

If objects use **SSE-KMS**, the role also needs `kms:Decrypt` on that key, **and** the **key policy** must allow it.

```bash
aws s3api head-object --bucket acme-reports --key 2026/report.csv
# "ServerSideEncryption": "aws:kms", "SSEKMSKeyId": "arn:aws:kms:...:key/abcd..."
```

This is one of the most commonly missed causes.

### Step 5 — Check other layers

| Layer | Where to look |
|---|---|
| **SCPs** (AWS Organizations) | Ask your cloud/platform team, or check the Organizations console |
| **Permission boundary** on the role | IAM → role → Permissions boundary |
| **VPC endpoint policy** | VPC → Endpoints → the S3 endpoint → Policy |
| **Object ownership / ACLs** (older buckets) | Objects uploaded by another account may be owned by it |

### Step 6 — Let AWS tell you

- **CloudTrail:** find the denied event (`errorCode: AccessDenied`). Newer error messages often say **which policy type** denied the request.
- **IAM Policy Simulator:** test the role against `s3:GetObject` on the exact ARN.
- **IAM Access Analyzer:** checks policies and shows external access.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| App uses a different role than expected | Fix the instance profile / task role / credentials chain |
| Missing `/*` on object ARNs | Add both bucket and object ARNs |
| KMS key permissions missing | Add `kms:Decrypt` (and `kms:GenerateDataKey` for uploads) + key policy |
| Bucket policy Deny condition | Meet the condition (VPC endpoint, HTTPS) or adjust the policy |
| Cross-account without bucket policy | Allow the other account's role in the bucket policy |
| SCP blocks S3 in that region/account | Ask the platform team to adjust the SCP |

---

## 🛡️ Good habits

- Use **IAM roles** for apps (instance profiles, task roles, IRSA/Pod Identity), never access keys in code.
- Keep **least privilege**, scoped to specific buckets and prefixes.
- Keep **Block Public Access** on.
- Write policies with **Terraform** and test them in a non-prod account.

---

### 🔗 Related
- [An IAM access key was leaked](05-leaked-access-key.md)
- [Private instances need internet access](06-private-subnet-internet-access.md)
