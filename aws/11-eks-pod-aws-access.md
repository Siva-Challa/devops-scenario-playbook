# Giving EKS pods access to AWS services without access keys

> **Level:** Intermediate · **Topic:** AWS EKS security

---

## 🧩 Scenario

> An application running on EKS needs to read from an S3 bucket and send messages to SQS. A developer put an **AWS access key** into a Kubernetes Secret. Security says no. How should pods get AWS permissions?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **IRSA** | *IAM Roles for Service Accounts*: a pod's Kubernetes ServiceAccount is linked to an IAM role through the cluster's OIDC provider. |
| **EKS Pod Identity** | The newer, simpler way: an "association" between a ServiceAccount and an IAM role, managed through the EKS API and an agent. |
| **ServiceAccount** | A Kubernetes identity for pods. |
| **Node instance role** | The IAM role of the worker node. Pods could use it too, but then **every pod on the node** gets the same permissions, which is bad. |

---

## 🧭 Options compared

| Approach | Verdict |
|---|---|
| Access keys in a Secret | ❌ Long-lived, easy to leak, hard to rotate |
| Node instance role | ❌ Every pod on the node gets the permissions |
| **IRSA** | ✅ Per-ServiceAccount roles; works everywhere, including self-managed setups |
| **EKS Pod Identity** | ✅ Per-ServiceAccount roles; simpler setup, roles reusable across clusters |

---

## 🛠️ Option A — EKS Pod Identity (simplest)

### Step 1 — Install the agent add-on

```bash
aws eks create-addon --cluster-name prod --addon-name eks-pod-identity-agent
```

### Step 2 — Create an IAM role that trusts Pod Identity

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "pods.eks.amazonaws.com" },
    "Action": ["sts:AssumeRole", "sts:TagSession"]
  }]
}
```

Attach a least-privilege policy (e.g., read one bucket, send to one queue).

### Step 3 — Associate the role with a ServiceAccount

```bash
aws eks create-pod-identity-association \
  --cluster-name prod \
  --namespace orders \
  --service-account orders-api \
  --role-arn arn:aws:iam::222222222222:role/orders-api
```

### Step 4 — Use the ServiceAccount in the Deployment

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: orders-api
  namespace: orders
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
  namespace: orders
spec:
  template:
    spec:
      serviceAccountName: orders-api
      containers:
        - name: app
          image: myrepo/orders-api:3f9a2c1
```

The AWS SDK picks up the credentials **automatically**. No code changes.

---

## 🛠️ Option B — IRSA

### Step 1 — Make sure the cluster has an OIDC provider

```bash
eksctl utils associate-iam-oidc-provider --cluster prod --approve
```

### Step 2 — Role trust policy (limited to ONE ServiceAccount)

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "Federated": "arn:aws:iam::222222222222:oidc-provider/oidc.eks.ap-southeast-2.amazonaws.com/id/ABC123"
    },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "oidc.eks.ap-southeast-2.amazonaws.com/id/ABC123:sub": "system:serviceaccount:orders:orders-api",
        "oidc.eks.ap-southeast-2.amazonaws.com/id/ABC123:aud": "sts.amazonaws.com"
      }
    }
  }]
}
```

### Step 3 — Annotate the ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: orders-api
  namespace: orders
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::222222222222:role/orders-api
```

---

## 🔍 Verify and troubleshoot

```bash
kubectl exec -n orders deploy/orders-api -- aws sts get-caller-identity
# "Arn": "arn:aws:sts::222222222222:assumed-role/orders-api/..."
```

| Problem | Check |
|---|---|
| Still uses the **node role** | Pod doesn't use the right `serviceAccountName`; pod started before the association/annotation (restart it) |
| `AccessDenied` on AssumeRoleWithWebIdentity | IRSA `sub` condition doesn't match `system:serviceaccount:<ns>:<name>` |
| Works, but `AccessDenied` on S3 | The role's **permissions policy** (or bucket/KMS policy) |
| Old SDK version | Very old SDKs don't support these credential providers; upgrade |
| Pods in private subnets can't reach STS | Add an **STS VPC endpoint** |

---

## 🛡️ Good habits

- **One role per app**, least privilege.
- Block pods from using the node role (IMDSv2 with hop limit 1 on nodes).
- Same pattern on other clouds: **Azure Workload Identity**, **GKE Workload Identity**.

---

### 🔗 Related
- [AccessDenied when reading from or writing to S3](02-s3-access-denied.md)
- [AKS pods reading Key Vault secrets without credentials](../azure/04-aks-workload-identity-key-vault.md)
