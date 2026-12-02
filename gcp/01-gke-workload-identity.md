# GKE: giving pods access to Google Cloud without service account keys

> **Level:** Intermediate · **Topic:** GCP / GKE security

---

## 🧩 Scenario

> An app on **GKE** reads files from a **Cloud Storage** bucket and publishes to **Pub/Sub**. Today it uses a **service account JSON key** stored as a Kubernetes Secret. Security wants all keys removed. How do you do it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Google service account (GSA)** | An identity for workloads in Google Cloud. |
| **Service account key (JSON)** | A long-lived credential file. If leaked, anyone can act as that service account. |
| **Kubernetes ServiceAccount (KSA)** | An identity for pods inside the cluster. |
| **Workload Identity Federation for GKE** | Lets a KSA get Google Cloud access **without keys**, using short-lived tokens. |
| **IAM principal identifier** | A way to grant roles **directly** to a Kubernetes ServiceAccount, without a GSA. |

---

## 🛠️ Step-by-step

### Step 1 — Enable Workload Identity on the cluster and node pools

```bash
gcloud container clusters update prod-cluster \
  --region=australia-southeast1 \
  --workload-pool=acme-prod.svc.id.goog

gcloud container node-pools update default-pool \
  --cluster=prod-cluster --region=australia-southeast1 \
  --workload-metadata=GKE_METADATA
```

(Autopilot clusters have it enabled by default.)

### Step 2 — Create the Kubernetes ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: reports-app
  namespace: reports
```

### Step 3 — Grant roles

**Option A — grant directly to the KSA (simplest, recommended for new setups):**

```bash
PROJECT_NUMBER=$(gcloud projects describe acme-prod --format='value(projectNumber)')

gcloud storage buckets add-iam-policy-binding gs://acme-reports \
  --role=roles/storage.objectViewer \
  --member="principal://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/acme-prod.svc.id.goog/subject/ns/reports/sa/reports-app"
```

**Option B — link the KSA to a Google service account (classic approach):**

```bash
gcloud iam service-accounts create reports-app

gcloud storage buckets add-iam-policy-binding gs://acme-reports \
  --role=roles/storage.objectViewer \
  --member="serviceAccount:reports-app@acme-prod.iam.gserviceaccount.com"

gcloud iam service-accounts add-iam-policy-binding \
  reports-app@acme-prod.iam.gserviceaccount.com \
  --role=roles/iam.workloadIdentityUser \
  --member="serviceAccount:acme-prod.svc.id.goog[reports/reports-app]"

kubectl annotate serviceaccount reports-app -n reports \
  iam.gke.io/gcp-service-account=reports-app@acme-prod.iam.gserviceaccount.com
```

### Step 4 — Use the ServiceAccount in the Deployment

```yaml
spec:
  template:
    spec:
      serviceAccountName: reports-app
      containers:
        - name: app
          image: australia-southeast1-docker.pkg.dev/acme-prod/apps/reports:3f9a2c1
```

Google client libraries use **Application Default Credentials** and pick up the token automatically.

### Step 5 — Remove the old key

Delete the Kubernetes Secret, remove `GOOGLE_APPLICATION_CREDENTIALS` from the pod, then **delete the key** in IAM:

```bash
gcloud iam service-accounts keys list --iam-account=reports-app@acme-prod.iam.gserviceaccount.com
gcloud iam service-accounts keys delete <KEY_ID> --iam-account=reports-app@acme-prod.iam.gserviceaccount.com
```

---

## 🔍 Verify and troubleshoot

```bash
kubectl run -it --rm wi-test -n reports --overrides='{"spec":{"serviceAccountName":"reports-app"}}' \
  --image=google/cloud-sdk:slim -- gcloud auth list
```

| Problem | Check |
|---|---|
| Pod still uses the **node's** service account | Node pool not using `GKE_METADATA`; wrong `serviceAccountName` |
| `403 Permission denied` | Role granted to the wrong member string (namespace/KSA name typo) or wrong resource |
| Works in one namespace only | The member string includes the namespace: `ns/<namespace>/sa/<name>` |

---

## 🛡️ Good habits

- Use the **organisation policy** `iam.disableServiceAccountKeyCreation` to stop new keys being created.
- **One identity per app**, least privilege at the resource level (bucket, topic).
- The same pattern exists on AWS (EKS Pod Identity/IRSA) and Azure (Workload ID).

---

### 🔗 Related
- [CI/CD deploying to GCP without service account keys](02-ci-without-service-account-keys.md)
- [Giving EKS pods access to AWS without access keys](../aws/11-eks-pod-aws-access.md)
