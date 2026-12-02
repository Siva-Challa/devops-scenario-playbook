# Apply fails randomly because of hidden dependencies (`depends_on`)

> **Level:** Intermediate · **Topic:** Terraform dependencies

---

## 🧩 Scenario

> `terraform apply` sometimes fails with errors like *"The role defined for the function cannot be assumed by Lambda"* or *"AccessDenied"*, and running it again a minute later works. Other times the app starts before its permissions exist. Why does the order seem random, and how do you fix it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Dependency graph** | Terraform works out **what must be created first** from the references in your code. |
| **Implicit dependency** | Created automatically when one resource **references** another (`role = aws_iam_role.lambda.arn`). |
| **Explicit dependency** | `depends_on = [...]`: you tell Terraform about an ordering it can't see. |
| **Eventual consistency** | Some cloud APIs (especially IAM) take a few seconds before a new resource is usable everywhere. |

---

## 🧠 Why it happens

Terraform runs everything it can **in parallel**. It only waits when it sees a reference.

```hcl
resource "aws_iam_role" "lambda" { ... }

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_lambda_function" "worker" {
  role = aws_iam_role.lambda.arn     # waits for the ROLE…
  # …but NOT for the policy attachment (no reference to it!)
}
```

Terraform may create the Lambda **before** the policy is attached. The function starts with no permissions, and the first invocations fail. The Lambda doesn't reference the attachment, so Terraform can't know it matters.

---

## 🛠️ Fixes

### Fix 1 — Prefer a real reference (best)

If an attribute of the other resource can be used, reference it:

```hcl
resource "aws_lambda_function" "worker" {
  role = aws_iam_role.lambda.arn
  # Reference something from the attachment so Terraform waits for it
  environment {
    variables = {
      POLICY_ATTACHED = aws_iam_role_policy_attachment.lambda_logs.id
    }
  }
}
```

That's sometimes awkward, which is when `depends_on` makes sense.

### Fix 2 — Add `depends_on` for truly hidden dependencies

```hcl
resource "aws_lambda_function" "worker" {
  function_name = "worker"
  role          = aws_iam_role.lambda.arn
  # ...
  depends_on = [
    aws_iam_role_policy_attachment.lambda_logs,
    aws_cloudwatch_log_group.worker,
  ]
}
```

Common real cases for `depends_on`:

| Resource | Hidden dependency |
|---|---|
| Lambda / ECS service / EC2 | IAM **policy attachments** on its role |
| EC2 instance needing internet at boot | The **NAT gateway route** in its subnet |
| API Gateway deployment | The routes/integrations it should include |
| Kubernetes resources (Helm/K8s provider) | The **cluster and node group** being ready |
| S3 bucket policy | **Block Public Access** settings (ordering conflicts) |

### Fix 3 — Handle eventual consistency

IAM changes can take a few seconds to spread. Most providers retry automatically. If not, a short wait is a pragmatic last resort:

```hcl
resource "time_sleep" "wait_for_iam" {
  depends_on      = [aws_iam_role_policy_attachment.lambda_logs]
  create_duration = "15s"
}

resource "aws_lambda_function" "worker" {
  # ...
  depends_on = [time_sleep.wait_for_iam]
}
```

---

## ⚠️ Don't overuse `depends_on`

- `depends_on` on a **whole module** makes **everything** in it wait, and can make data sources inside it "known after apply". That causes slower plans and **unnecessary changes or replacements**.
- Put `depends_on` on the **specific resource** that needs it, not on whole modules, when possible.

---

## 🔍 How to see the graph

```bash
terraform graph | dot -Tsvg > graph.svg     # needs Graphviz
```

Look for resources with no line between them that you know must be ordered.

---

### 🔗 Related
- [terraform apply failed halfway through](04-apply-failed-halfway.md)
- [Running Terraform securely in a CI/CD pipeline](16-terraform-securely-in-cicd.md)
