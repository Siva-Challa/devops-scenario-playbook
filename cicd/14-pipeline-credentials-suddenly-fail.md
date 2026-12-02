# Pipeline credentials suddenly stop working

> **Level:** Beginner → Intermediate · **Topic:** CI/CD troubleshooting

---

## 🧩 Scenario

> The deploy stage has worked for months. Today it fails with `401 Unauthorized`, `403 Forbidden`, `ExpiredToken` or `AADSTS700024`. Nobody changed the pipeline. How do you find out what broke?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **401 Unauthorized** | "I don't know who you are": the credential is missing, wrong or expired. |
| **403 Forbidden** | "I know who you are, but you're not allowed to do this": a permissions problem. |
| **Long-lived secret** | A password, token or key that only works until it expires or is rotated. |
| **OIDC federation** | The pipeline gets short-lived credentials by proving its identity. Nothing is stored. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the exact error and note the code

| Error | Likely meaning |
|---|---|
| `401`, `invalid_client`, `Bad credentials`, `ExpiredToken` | Credential **expired, rotated or deleted** |
| `403`, `AccessDenied`, `AuthorizationFailed` | Identity is fine, but its **permissions changed** |
| `AADSTS7000222` / `client secret expired` | **Azure** service principal secret expired |
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` | **OIDC trust policy** no longer matches (repo, branch or environment renamed) |
| `x509: certificate has expired` | A **certificate** (yours or a server's) expired |
| Connection timeout to the auth endpoint | **Network/IP allowlist** changed, or a proxy issue |

### Step 2 — Check the usual causes

| Cause | Where to look |
|---|---|
| **Token/secret expired** (PATs, Azure SP secrets, Docker Hub tokens often expire after 90 days–2 years) | Provider's token settings; expiry date |
| **Secret rotated** by security, but the CI variable wasn't updated | Secret manager history; ask the security team |
| **Account disabled** (the person who created the token left the company!) | Identity provider / user list |
| **Permissions changed** (role removed, policy tightened, SCP added) | IAM / RBAC audit logs (CloudTrail, Azure Activity Log) |
| **OIDC claims changed** | Repo renamed or transferred, branch/environment renamed |
| **IP allowlist** on the target (registry, cluster API, database) | Runner IPs changed (new runners, new NAT IP) |

### Step 3 — Test the credential directly

```bash
# AWS
aws sts get-caller-identity

# Azure
az login --service-principal -u $CLIENT_ID -p $CLIENT_SECRET --tenant $TENANT_ID
az account show

# Container registry
echo "$REGISTRY_TOKEN" | docker login registry.example.com -u ci-bot --password-stdin

# GitHub token
curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/user
```

### Step 4 — Fix it, then fix the reason it happened

Short term: issue a new credential and update the CI secret.

Long term: move to credentials that **can't expire unnoticed**:

| Instead of… | Use… |
|---|---|
| AWS access keys | **OIDC** → IAM role |
| Azure SP client secret | **Workload identity federation** service connection / federated credential |
| GCP service-account JSON key | **Workload Identity Federation** |
| Personal access tokens of a person | A **bot/service account** or a **GitHub App** (not tied to an employee) |
| Registry passwords | Short-lived tokens from the cloud registry via OIDC |

---

## 🛡️ Prevention

- **Inventory** every credential the pipelines use: owner, expiry date, what it's for.
- **Alert before expiry** (e.g., 30 and 7 days before). Azure Key Vault and many secret managers can send expiry events.
- Never use a **personal** account for automation.
- Prefer **OIDC / workload identity** everywhere it's supported.

---

### 🔗 Related
- [Giving a pipeline cloud access without secret keys](05-cloud-credentials-oidc.md)
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
