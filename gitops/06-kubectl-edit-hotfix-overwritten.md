# A kubectl hotfix got overwritten by the next deployment

> **Level:** Beginner → Intermediate · **Topic:** GitOps / configuration drift

---

## 🧩 Scenario

> During a night-time incident, an engineer fixed production by running `kubectl edit deployment payments` and raising a memory limit. Everything recovered. Two days later, a normal deployment went out, and **the same incident happened again**. What went wrong, and how do you prevent it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Imperative change** | Directly changing live objects with commands (`kubectl edit`, `kubectl scale`, `kubectl set`). |
| **Declarative config** | Files in Git describing the desired state, applied by a pipeline or GitOps tool. |
| **Configuration drift** | The live cluster no longer matches the files in Git. |
| **Self-heal** | Argo CD/Flux automatically reverts live changes that don't match Git. |

---

## 🧠 What happened

```
Night:   kubectl edit → memory limit 512Mi → 1Gi       (live cluster only)
Git:     still says 512Mi
Day +2:  normal deployment applies Git → back to 512Mi → OOMKilled again 💥
```

The fix was real, but it only existed in the **live cluster**. The next declarative deployment overwrote it with what Git said.

With GitOps **self-heal** on, it would have been reverted within minutes. That's better than reverting silently two days later, because at least it's visible.

---

## 🛠️ What to do now

### Step 1 — Put the fix into Git

```yaml
# apps/payments/envs/prod/resources-patch.yaml
spec:
  template:
    spec:
      containers:
        - name: payments
          resources:
            limits:
              memory: 1Gi
```

Open a PR referencing the incident, get it reviewed, merge it.

### Step 2 — Find any other drift

```bash
argocd app diff payments           # GitOps
kubectl diff -f manifests/         # plain manifests
helm diff upgrade payments ./chart -f values-prod.yaml   # Helm (helm-diff plugin)
```

### Step 3 — Close the incident properly

Add to the incident checklist: **"All emergency changes are back in Git"** (an action item with an owner).

---

## 🛡️ Prevention

| Practice | How it helps |
|---|---|
| **Emergency fixes through Git too** | A fast-track PR (one reviewer, deploy immediately) is often only a few minutes slower than `kubectl edit` |
| **GitOps with self-heal** | Drift is reverted automatically, and the drift is **visible** in Argo CD |
| **Read-only RBAC for humans in prod** | `kubectl edit` isn't possible day-to-day |
| **Break-glass access** | For real emergencies, a logged and time-limited admin role |
| **Pause auto-sync during an incident (if needed)** | If you must change things live, pause sync on that app, fix, commit to Git, then resume. That's documented and visible |
| **Drift detection alerts** | Alert when apps stay OutOfSync |

**Example: read-only access for an on-call group in production**

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: oncall-view
subjects:
  - kind: Group
    name: oncall-engineers
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: view
  apiGroup: rbac.authorization.k8s.io
```

---

### 🔗 Related
- [Argo CD application is always OutOfSync](01-argocd-app-outofsync-forever.md)
- [Someone changed infrastructure manually (Terraform drift)](../terraform/03-drift-manual-changes.md)
