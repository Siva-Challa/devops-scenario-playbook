# Designing a secrets management strategy

> **Level:** Intermediate · **Topic:** DevSecOps / secrets

---

## 🧩 Scenario

> Secrets are everywhere in your company: `.env` files, CI variables, Kubernetes Secrets, config files on servers, even a shared spreadsheet. Nobody knows which secrets exist, who uses them, or when they were last changed. You're asked to design a proper secrets management approach.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Secret** | Anything that grants access: passwords, API keys, tokens, certificates, private keys. |
| **Secret manager** | A secure, audited store: HashiCorp Vault, AWS Secrets Manager, Azure Key Vault, GCP Secret Manager. |
| **Rotation** | Regularly replacing a secret with a new one. |
| **Dynamic secret** | A credential created **on demand**, valid for a short time (e.g., a database user that lives for 1 hour). |
| **Workload identity** | Apps prove **who they are** using the platform's identity (IAM roles, managed identities), so no secret is needed at all. |

---

## 🧭 The levels of maturity

```
Level 0: secrets in code, files, spreadsheets            ❌
Level 1: secrets in CI variables / K8s Secrets            ⚠️ scattered, rarely rotated
Level 2: one central secret manager, apps read from it    ✅
Level 3: automatic rotation + short-lived/dynamic secrets ✅✅
Level 4: no secrets at all where possible (workload identity, OIDC) ✅✅✅
```

---

## 🛠️ Step-by-step plan

### Step 1 — Find all existing secrets

- Scan Git repositories (including history) with **gitleaks** / **trufflehog**.
- List CI/CD variables, Kubernetes Secrets, server config files.
- Interview teams: *"what does your app need to connect to?"*

Record: **what** it is, **who** owns it, **where** it's used, **when** it was last rotated.

### Step 2 — Remove the need for secrets where you can

| Instead of… | Use… |
|---|---|
| Cloud access keys in apps | IAM roles / managed identities / workload identity |
| Cloud keys in CI | **OIDC federation** |
| Database passwords (cloud DBs) | **IAM database authentication** (RDS IAM auth, Entra auth for Azure SQL, Cloud SQL IAM) |

### Step 3 — Put the remaining secrets in one central manager

Choose based on your platform:

| Option | Good when |
|---|---|
| **AWS Secrets Manager / Azure Key Vault / GCP Secret Manager** | Mostly one cloud; managed, simple |
| **HashiCorp Vault** | Multi-cloud/on-prem, dynamic secrets, advanced policies |

Organise by **environment and app** (`prod/orders/db`, `dev/orders/db`), with access policies per app.

### Step 4 — Deliver secrets to apps safely

| Platform | How |
|---|---|
| Kubernetes | **External Secrets Operator** or **Secrets Store CSI Driver** |
| ECS / Lambda | Native integration with Secrets Manager / SSM Parameter Store |
| App Service / Functions | **Key Vault references** in app settings |
| VMs | The app reads from the secret manager at startup using its machine identity |
| CI/CD | Fetch at job time using OIDC (no copies stored in the CI tool) |

### Step 5 — Automate rotation

- **Managed rotation**: e.g., Secrets Manager rotation Lambdas for RDS, Key Vault rotation policies.
- **Dynamic secrets** (Vault): each app instance gets its own short-lived DB credentials:

```bash
vault read database/creds/orders-app
# username: v-orders-app-8XkQ2   password: ...   lease_duration: 1h
```

Apps must handle rotation: **reload** credentials or reconnect, instead of reading them once at startup.

### Step 6 — Audit and monitor

- Log every secret access (CloudTrail, Key Vault diagnostic logs, Vault audit device).
- Alert on unusual access (new identity, unusual time, bulk reads).
- Keep secret scanning in **pre-commit** and **CI** to stop new leaks.

---

## 🛡️ Rules to publish for all teams

1. **Never** put secrets in code, images, tickets, chat or spreadsheets.
2. Every secret has an **owner** and lives in the **central manager**.
3. Prefer **identity over secrets**.
4. Rotate automatically. If a secret can't be rotated, plan how to fix that.
5. If a secret leaks: **rotate first**, then investigate.

---

### 🔗 Related
- [How do you handle secrets with GitOps?](../gitops/03-secrets-in-gitops.md)
- [A developer committed a secret to Git](02-secret-committed-to-git.md)
