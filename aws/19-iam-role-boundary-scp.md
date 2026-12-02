# IAM policies vs permission boundaries vs SCPs

> **Level:** Intermediate · **Topic:** AWS IAM

---

## 🧩 Scenario

> A developer has an IAM role with `AdministratorAccess`, yet gets `AccessDenied` when creating resources in the `us-east-1` region. Meanwhile, the security team wants developers to **create their own IAM roles** for Lambda functions, without being able to give themselves more power. How do IAM policies, permission boundaries and SCPs work together?

---

## 📖 Key terms

| Policy type | Attached to | What it does |
|---|---|---|
| **Identity policy** | A user, group or role | **Grants** permissions ("may do X") |
| **Resource policy** | A resource (S3 bucket, KMS key, SQS queue) | Grants access **to that resource**, including across accounts |
| **Permission boundary** | A user or role | Sets the **maximum** that identity can ever have. Grants nothing by itself |
| **SCP** (Service Control Policy) | An AWS account or OU | Sets the **maximum** for **everyone** in the account (even admins). Grants nothing |
| **Session policy** | A temporary session | Further limits one assumed-role session |

---

## 🧠 How they combine

For a request **inside one account**, it's allowed only if:

```
   SCP allows it
AND permission boundary allows it (if one is set)
AND identity policy OR resource policy allows it
AND there is NO explicit Deny anywhere
```

Picture it as **overlapping circles**: only the area inside **all** the limits is allowed.

```
┌───────────── SCP (account maximum) ─────────────┐
│   ┌──────── Permission boundary ────────┐      │
│   │   ┌──── Identity policy ────┐       │      │
│   │   │  ✅ effective permissions │       │      │
│   │   └───────────────────────────┘       │      │
│   └─────────────────────────────────────┘      │
└────────────────────────────────────────────────┘
```

---

## 🛠️ Case 1 — Admin gets AccessDenied in us-east-1

The account is in an OU with a **region-restriction SCP**:

```json
{
  "Effect": "Deny",
  "NotAction": ["iam:*", "sts:*", "organizations:*", "support:*", "route53:*", "cloudfront:*"],
  "Resource": "*",
  "Condition": {
    "StringNotEquals": { "aws:RequestedRegion": ["ap-southeast-2"] }
  }
}
```

`AdministratorAccess` **grants** everything, but the SCP **denies** other regions, and **Deny always wins**.

How to see it: CloudTrail shows the denied call, and newer error messages often say *"…with an explicit deny in a service control policy"*.

---

## 🛠️ Case 2 — Let developers create roles safely (permission boundary)

**Problem:** if developers can create IAM roles with any policy, they could create an admin role and use it. That's **privilege escalation**.

**Solution:** they may create roles **only if** they attach a specific **permission boundary**.

### Step 1 — The boundary (maximum power for any role developers create)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:*", "dynamodb:*", "sqs:*", "logs:*", "lambda:*"],
      "Resource": "*"
    },
    {
      "Effect": "Deny",
      "Action": ["iam:*", "organizations:*"],
      "Resource": "*"
    }
  ]
}
```

Saved as `arn:aws:iam::222222222222:policy/dev-boundary`.

### Step 2 — Developers may create roles only with that boundary

```json
{
  "Effect": "Allow",
  "Action": ["iam:CreateRole", "iam:AttachRolePolicy", "iam:PutRolePolicy"],
  "Resource": "arn:aws:iam::222222222222:role/app-*",
  "Condition": {
    "StringEquals": {
      "iam:PermissionsBoundary": "arn:aws:iam::222222222222:policy/dev-boundary"
    }
  }
}
```

Plus a **Deny** on changing or removing boundaries (`iam:DeleteRolePermissionsBoundary`, `iam:PutRolePermissionsBoundary` for other policies).

Now, even if a developer attaches `AdministratorAccess` to a role they created, that role can **never** do more than the boundary allows.

---

## 🧭 When to use which

| Goal | Use |
|---|---|
| Give a user/app permissions | **Identity policy** |
| Allow another account to use a bucket/key | **Resource policy** |
| Safely delegate IAM creation to teams | **Permission boundary** |
| Organisation-wide rules (regions, no disabling CloudTrail, no leaving the org) | **SCP** |

---

## 🔍 Debugging tools

- **IAM Policy Simulator**: test an action against a role (includes boundaries; SCPs partially).
- **CloudTrail**: the actual denied event.
- **IAM Access Analyzer**: validates policies and finds external access.

---

### 🔗 Related
- [AccessDenied when reading from or writing to S3](02-s3-access-denied.md)
- [Designing a multi-account AWS setup](17-multi-account-landing-zone.md)
