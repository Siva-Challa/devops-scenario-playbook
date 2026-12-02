# How do you handle secrets with GitOps?

> **Level:** Intermediate · **Topic:** GitOps security

---

## 🧩 Scenario

> With GitOps, **everything** in the cluster comes from Git. But you can't put database passwords and API keys in Git in plain text. Kubernetes Secrets are only base64-encoded, not encrypted. How do you manage secrets in a GitOps setup?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **base64** | An *encoding*, **not encryption**. Anyone can decode it (`echo ... | base64 -d`). |
| **External Secrets Operator (ESO)** | Reads secrets from a secret manager (AWS Secrets Manager, Azure Key Vault, Vault, GCP) and creates Kubernetes Secrets. |
| **Sealed Secrets** | Encrypt a secret with the cluster's public key; only the controller **inside** the cluster can decrypt it. |
| **SOPS** | Encrypts values inside YAML files using KMS/age/PGP keys; GitOps tools decrypt them during sync. |
| **Secrets Store CSI Driver** | Mounts secrets from a secret manager **directly as files** into pods. |

---

## 🧭 The options

### Option 1 — External Secrets Operator ✅ (most common)

Git stores only a **reference** to the secret. The real value lives in the secret manager.

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: orders-db
  namespace: orders
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: ClusterSecretStore
  target:
    name: orders-db             # the Kubernetes Secret ESO will create
  data:
    - secretKey: password
      remoteRef:
        key: prod/orders/db
        property: password
```

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ClusterSecretStore
metadata:
  name: aws-secrets-manager
spec:
  provider:
    aws:
      service: SecretsManager
      region: ap-southeast-2
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets
            namespace: external-secrets   # uses IRSA/Pod Identity, no keys
```

✅ Nothing secret in Git. ✅ Rotation happens in the secret manager and syncs automatically. ✅ Central audit.

### Option 2 — Sealed Secrets

```bash
kubectl create secret generic orders-db --from-literal=password='S3cret!' --dry-run=client -o yaml \
  | kubeseal --format yaml > orders-db-sealed.yaml
git add orders-db-sealed.yaml
```

The encrypted `SealedSecret` is safe to commit; the controller turns it into a normal Secret.

✅ Simple, no external service. ❌ Tied to one cluster's key (back the key up!). ❌ Rotation means re-sealing and committing.

### Option 3 — SOPS

```bash
sops --encrypt --kms arn:aws:kms:ap-southeast-2:123456789012:key/abcd secrets.yaml > secrets.enc.yaml
```

Flux decrypts SOPS natively; Argo CD needs a plugin (e.g., KSOPS / helm-secrets).

✅ Diffs are readable (only values are encrypted). ❌ Plugin setup with Argo CD; key management.

### Option 4 — Secrets Store CSI Driver

Mounts secrets from Key Vault/Secrets Manager as **files** in the pod. Optionally syncs to a Kubernetes Secret too.

---

## ⚖️ Comparison

| | ESO | Sealed Secrets | SOPS | CSI Driver |
|---|---|---|---|---|
| Secret value in Git | ❌ No (reference only) | 🔒 Encrypted | 🔒 Encrypted | ❌ No |
| Needs a secret manager | Yes | No | KMS/age key | Yes |
| Rotation | Automatic | Manual re-seal | Manual re-encrypt | Automatic |
| Best for | Most cloud setups | Small/on-prem clusters | Flux users, multi-cloud | Apps that read files |

---

## 🛡️ Good habits

- **Encryption at rest** for Kubernetes Secrets (KMS) is still important, whatever tool you choose.
- Restrict who can `get secrets` with RBAC.
- Use **workload identity** for the operator, so it doesn't need stored cloud keys.
- Scan the GitOps repo for accidental plain-text secrets (gitleaks in CI).

---

### 🔗 Related
- [A developer committed a secret to Git](../devsecops/02-secret-committed-to-git.md)
- [Secrets management strategy](../devsecops/06-secrets-management-strategy.md)
