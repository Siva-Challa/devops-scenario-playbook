# Argo CD application is always "OutOfSync"

> **Level:** Intermediate · **Topic:** GitOps / Argo CD

---

## 🧩 Scenario

> An Argo CD application shows **OutOfSync** all the time. You click **Sync**, it turns green, and a minute later it's OutOfSync again. Nobody is changing the Git repo. Why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **GitOps** | Git holds the desired state of the cluster. A tool (Argo CD, Flux) keeps the cluster matching Git. |
| **Synced / OutOfSync** | Synced = the live objects match Git. OutOfSync = something is different. |
| **Self-heal** | Argo CD automatically reverts live changes back to what Git says. |
| **Mutation** | Something in the cluster changing an object after it's applied (a controller, webhook or autoscaler). |
| **`ignoreDifferences`** | Tells Argo CD to ignore specific fields when comparing. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — See exactly what's different

Argo CD UI → the app → **App Diff**, or:

```bash
argocd app diff web
```

```diff
 spec:
-  replicas: 3
+  replicas: 7
```

The diff tells you **which field** keeps changing.

### Step 2 — Match the field to its cause

| Field keeps changing | Who changes it | Fix |
|---|---|---|
| `spec.replicas` on a Deployment | The **HPA** scales it | Remove `replicas` from Git (let the HPA own it) **or** ignore it |
| Webhook `caBundle`, cert fields | cert-manager / the webhook's controller injects them | `ignoreDifferences` on that field |
| Extra containers, annotations, labels | **Mutating webhooks** (Istio sidecar injection, policy engines) | Ignore those fields |
| Default values appear (e.g., `protocol: TCP`, `imagePullPolicy`) | The API server fills in defaults | Write the defaults in Git, or enable server-side diff |
| A field someone edited with `kubectl` | A **human** | Self-heal reverts it; fix the process (see [kubectl edit hotfix](06-kubectl-edit-hotfix-overwritten.md)) |
| Secrets with generated values | A generator creates new values on every render (e.g., random passwords in Helm templates) | Don't generate secrets in templates; use an external secret store |

### Step 3 — Fix it

**Option A — Stop managing the field in Git** (best for HPA replicas):

```yaml
# deployment.yaml in Git: no "replicas:" line when an HPA controls scaling
spec:
  selector:
    matchLabels: { app: web }
  template: ...
```

**Option B — Tell Argo CD to ignore it:**

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: web
spec:
  ignoreDifferences:
    - group: apps
      kind: Deployment
      jsonPointers:
        - /spec/replicas
    - group: admissionregistration.k8s.io
      kind: MutatingWebhookConfiguration
      jqPathExpressions:
        - .webhooks[].clientConfig.caBundle
  syncPolicy:
    syncOptions:
      - RespectIgnoreDifferences=true   # also don't overwrite these fields when syncing
```

**Option C — Use server-side diff** (Argo CD compares the way the API server would, which avoids many false differences from defaults):

```yaml
metadata:
  annotations:
    argocd.argoproj.io/compare-options: ServerSideDiff=true
```

### Step 4 — Check the app itself isn't fighting another tool

Two Argo CD apps (or Argo CD and Helm/Terraform) managing **the same object** will keep overwriting each other. Look for duplicates:

```bash
kubectl get deploy web -o jsonpath='{.metadata.labels}{"\n"}{.metadata.annotations}'
```

Each object should be owned by **one** tool only.

---

## 🛡️ Good habits

- Decide **who owns each field**: Git, an autoscaler, or a controller.
- Use **auto-sync with self-heal** for most apps, so drift is corrected automatically.
- Watch Argo CD's metrics/notifications for apps that stay OutOfSync or Degraded.

---

### 🔗 Related
- [A kubectl hotfix got overwritten](06-kubectl-edit-hotfix-overwritten.md)
- [HPA isn't scaling during high traffic](../kubernetes/09-hpa-not-scaling.md)
