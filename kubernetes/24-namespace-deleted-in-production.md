# Someone deleted a namespace in production

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes disaster recovery

---

## 🧩 Scenario

> An engineer meant to clean up a test namespace but ran `kubectl delete namespace payments` against the **production** cluster. Every Deployment, Service, ConfigMap, Secret and volume claim in that namespace is gone. How do you recover, and how do you stop it happening again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Namespace** | A folder-like group of Kubernetes objects. Deleting it deletes **everything inside**. |
| **GitOps** | All Kubernetes manifests live in Git; a tool (Argo CD/Flux) keeps the cluster matching Git. |
| **Reclaim policy** | What happens to the real disk when a PersistentVolume is released: `Delete` (disk deleted) or `Retain` (disk kept). |
| **Velero** | A popular tool to back up and restore Kubernetes objects and volume snapshots. |

---

## 🛠️ Step-by-step recovery

### Step 1 — Declare an incident

Payments are down. Open an incident, communicate, and get the right people involved (platform, app owners, database).

### Step 2 — Recreate the objects

**If you use GitOps (best case):** the manifests are still in Git.

```bash
argocd app sync payments
# (it may need to recreate the namespace: CreateNamespace=true sync option)
```

Most of the namespace comes back in minutes.

**If you use Velero backups:**

```bash
velero backup get
velero restore create --from-backup daily-2026-12-03 --include-namespaces payments
velero restore describe <restore-name>
```

**If you have neither:** redeploy from CI/CD pipelines and Helm charts (`helm install` with the saved values files). That's much slower, and you may discover missing manual config.

### Step 3 — Recover the data (the hard part)

Deleting the namespace deletes the **PersistentVolumeClaims**. What happened to the actual disks depends on the **reclaim policy**:

| Reclaim policy | What happened | Recovery |
|---|---|---|
| `Retain` | The PV and cloud disk still exist (`Released` state) | Clear the old claim reference and rebind it to a new PVC |
| `Delete` (the default for dynamic provisioning!) | The cloud disk was **deleted** | Restore from **volume snapshots** (Velero / EBS snapshots / backups) |

**Rebinding a retained volume:**

```bash
kubectl get pv | grep Released
kubectl patch pv pvc-1a2b3c -p '{"spec":{"claimRef":null}}'
# then create a PVC with the same size/storageClass and volumeName: pvc-1a2b3c
```

### Step 4 — Recover secrets

Secrets that only existed in the cluster are gone. Restore them from:
- your **secret manager** (External Secrets Operator re-syncs them automatically),
- a Velero backup,
- or rotate and re-create them.

### Step 5 — Verify

Pods running, endpoints present, data intact, payments flowing. Then hold a **blameless postmortem**: *why was it possible?*

---

## 🛡️ Prevention

| Control | How |
|---|---|
| **Least-privilege RBAC** | Nobody (person or tool) gets `delete` on namespaces in production except a break-glass role |
| **Admission policy** | Block deletion of protected namespaces (Kyverno/Gatekeeper rule matching a label like `protected: "true"`) |
| **GitOps as the source of truth** | Everything recreatable from Git |
| **Backups** | Scheduled **Velero** backups including volume snapshots, plus regular **restore tests** |
| **`Retain` for important volumes** | A StorageClass with `reclaimPolicy: Retain` for databases |
| **Safer kubectl habits** | Clear context names, coloured prompts per cluster (e.g., `kube-ps1`), `kubectl` aliases that require confirmation in prod |
| **Managed data services** | Keep databases in RDS / Cloud SQL / Azure SQL with their own backups |

**Kyverno example — block deleting protected namespaces:**

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: protect-namespaces
spec:
  validationFailureAction: Enforce
  rules:
    - name: block-delete
      match:
        any:
          - resources:
              kinds: ["Namespace"]
              selector:
                matchLabels:
                  protected: "true"
      validate:
        message: "Protected namespaces cannot be deleted."
        deny:
          conditions:
            any:
              - key: "{{request.operation}}"
                operator: Equals
                value: DELETE
```

---

### 🔗 Related
- [PersistentVolumeClaim stuck in Pending](10-pvc-pending.md)
- [Hardening a Kubernetes cluster](../devsecops/05-kubernetes-hardening.md)
