# Designing GitOps for 20+ teams

> **Level:** Advanced · **Topic:** GitOps at scale

---

## 🧩 Scenario

> Your company has **20+ product teams** and several Kubernetes clusters (dev, staging, prod, in two regions). Each team releases on its own schedule. How do you structure Argo CD so teams are independent but the platform stays secure and consistent?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Application** | An Argo CD object: *"sync this Git path into this cluster/namespace"*. |
| **ApplicationSet** | A template that **generates many Applications** automatically (e.g., one per team folder × cluster). |
| **AppProject** | A security boundary in Argo CD: which repos, clusters, namespaces and resource types a team may use. |
| **App of apps** | One Argo CD app that manages other Argo CD apps. |
| **Platform team** | The team that runs the shared tooling (clusters, Argo CD, ingress, monitoring). |

---

## 🧭 Target design

```
Platform config repo (platform team)
  ├── cluster add-ons (ingress, cert-manager, monitoring, policies)
  ├── AppProjects (one per team)
  └── ApplicationSets (generate team apps automatically)

Team config repos (one per team, or folders per team)
  └── team-orders/
      ├── orders-api/envs/{dev,staging,prod}
      └── orders-worker/envs/{dev,staging,prod}

Argo CD (one per environment tier, or one central instance)
  → generates an Application for every team app × environment
```

---

## 🛠️ Step-by-step

### Step 1 — One AppProject per team (security boundary)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: team-orders
  namespace: argocd
spec:
  sourceRepos:
    - https://github.com/acme/team-orders-config
  destinations:
    - server: '*'
      namespace: 'orders-*'          # can only deploy to its own namespaces
  clusterResourceWhitelist: []       # no cluster-wide objects (no CRDs, ClusterRoles)
  namespaceResourceBlacklist:
    - group: ''
      kind: ResourceQuota            # quotas are managed by the platform team
  roles:
    - name: deployers
      groups: [ "acme:team-orders" ]  # SSO group
      policies:
        - p, proj:team-orders:deployers, applications, sync, team-orders/*, allow
```

### Step 2 — Generate Applications automatically with an ApplicationSet

Teams just add a folder; the Application appears by itself:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata:
  name: team-orders-apps
  namespace: argocd
spec:
  goTemplate: true
  generators:
    - matrix:
        generators:
          - git:
              repoURL: https://github.com/acme/team-orders-config
              revision: main
              directories:
                - path: '*/envs/*'
          - clusters:
              selector:
                matchLabels:
                  env: '{{index .path.segments 2}}'   # dev/staging/prod folder → matching cluster
  template:
    metadata:
      name: '{{index .path.segments 0}}-{{index .path.segments 2}}-{{.name}}'
    spec:
      project: team-orders
      source:
        repoURL: https://github.com/acme/team-orders-config
        targetRevision: main
        path: '{{.path.path}}'
      destination:
        server: '{{.server}}'
        namespace: 'orders-{{index .path.segments 0}}'
      syncPolicy:
        automated: { prune: true, selfHeal: true }
        syncOptions: [ CreateNamespace=true ]
```

### Step 3 — Separate platform and team responsibilities

| Platform team owns | Product teams own |
|---|---|
| Clusters, Argo CD, AppProjects | Their app manifests/Helm values |
| Namespaces, quotas, NetworkPolicy defaults | Their release timing and promotions |
| Ingress, cert-manager, monitoring, policy engine | Their alerts and dashboards |

### Step 4 — Independent release cycles

Each team promotes **its own apps** with PRs in **its own repo/folder** (see [Promoting with GitOps](04-promote-across-environments.md)). No shared release train.

### Step 5 — Guardrails

- **Policy engine** (Kyverno/Gatekeeper) enforces rules for everyone (no `latest`, resource limits, non-root).
- **SSO + RBAC** in Argo CD: teams can only sync and see their own apps.
- **Notifications** (Slack/Teams) per team for sync failures and degraded apps.

### Step 6 — Scale Argo CD itself

Large installations: enable **controller sharding**, increase repo-server replicas, and consider one Argo CD per environment tier (dev/prod) to limit blast radius.

---

## 🛡️ Good habits

- A **self-service template** (Backstage / a cookiecutter repo) to create a new app with the right structure.
- Clear docs: *"how to add an app, how to promote, how to roll back"*.
- Measure **lead time** and **deployment frequency** per team to see that independence is working.

---

### 🔗 Related
- [Promoting releases from Dev to Prod with GitOps](04-promote-across-environments.md)
- [One team's workload starves everyone else](../kubernetes/25-multi-tenant-noisy-neighbour.md)
