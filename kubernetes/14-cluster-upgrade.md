# Upgrading a production Kubernetes cluster safely

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes operations

---

## 🧩 Scenario

> Your production EKS (or AKS/GKE) cluster is on an older Kubernetes version that will soon be out of support. You need to upgrade it **without downtime**. How do you plan and run the upgrade?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Control plane** | The "brain" of the cluster (API server, scheduler, etcd). Managed by the cloud provider on EKS/AKS/GKE. |
| **Data plane / nodes** | The worker machines where your pods run. |
| **Add-ons** | Cluster components such as CoreDNS, kube-proxy, the CNI (networking) and CSI (storage) drivers. |
| **Deprecated API** | An old version of a Kubernetes object type (e.g., `extensions/v1beta1` Ingress) that gets **removed** in a newer release. |
| **PodDisruptionBudget (PDB)** | Rules that stop too many pods of an app from being taken down at the same time. |

> 💡 Kubernetes upgrades go **one minor version at a time** (1.29 → 1.30 → 1.31). You **can't downgrade** a control plane, so preparation is everything.

---

## 🛠️ Step-by-step plan

### Step 1 — Read the release notes and find removed APIs

Every Kubernetes release removes some old API versions. If your manifests or Helm charts still use them, they'll break after the upgrade.

```bash
# Scan the live cluster and your manifests for deprecated APIs
kubent                       # "kube-no-trouble"
pluto detect-files -d ./k8s-manifests
pluto detect-helm -owide
```

```
KIND      NAMESPACE   NAME      API_VERSION           REPLACE_WITH (SINCE)
Ingress   shop        web-ing   extensions/v1beta1    networking.k8s.io/v1 (v1.19.0)
```

Update those manifests and charts **before** upgrading.

> ☁️ EKS also shows **upgrade insights** in the console, listing deprecated API usage it has detected.

### Step 2 — Check add-on and tool compatibility

Make a list and check each one's supported Kubernetes versions:
- CNI (VPC CNI / Azure CNI / Calico / Cilium)
- CoreDNS, kube-proxy
- CSI drivers (EBS, EFS)
- Ingress controller, cert-manager, external-dns
- Monitoring agents, service mesh, Argo CD

### Step 3 — Upgrade a non-production cluster first

Run the exact same steps on **dev/staging**. Run your smoke tests and watch for a day or two.

### Step 4 — Make sure apps can survive node replacement

```bash
kubectl get pdb -A
```

Check that:
- Every important app has **2+ replicas** and a PDB.
- No PDB is impossible to satisfy (e.g., `minAvailable: 3` with exactly 3 replicas would **block the node drain forever**).

### Step 5 — Upgrade the control plane

```bash
# EKS example
aws eks update-cluster-version --name prod --kubernetes-version 1.31
aws eks describe-update --name prod --update-id <id>
```

Running apps aren't affected while the control plane upgrades. Only API calls may briefly be slower.

### Step 6 — Upgrade the add-ons

```bash
aws eks update-addon --cluster-name prod --addon-name coredns --addon-version <compatible-version>
aws eks update-addon --cluster-name prod --addon-name kube-proxy --addon-version <compatible-version>
aws eks update-addon --cluster-name prod --addon-name vpc-cni --addon-version <compatible-version>
```

### Step 7 — Upgrade the nodes

Two common ways:

| Approach | How | Pros / cons |
|---|---|---|
| **In-place rolling** | Managed node group update: new nodes are created, old ones cordoned and drained one by one | Simple; slower for big clusters |
| **Blue/green node groups** | Create a new node group on the new version, cordon and drain the old group, then delete it | Easy to roll back (just uncordon the old nodes); costs extra while both groups run |

```bash
kubectl cordon <old-node>
kubectl drain <old-node> --ignore-daemonsets --delete-emptydir-data
```

### Step 8 — Verify

```bash
kubectl get nodes          # all on the new version and Ready
kubectl get pods -A | grep -v Running
```

Run smoke tests, check dashboards and error rates.

---

## ↩️ What if something goes wrong?

- You **can't downgrade** the control plane.
- **Nodes:** with blue/green node groups, uncordon the old group and move pods back.
- **Worst case:** build a new cluster on the old version from your IaC (Terraform) and redeploy with GitOps. This is why having everything as code matters.

---

## 🛡️ Prevention / good habits

- Upgrade **regularly** (every few months), not once every few years: small jumps are much safer.
- Run `pluto`/`kubent` in **CI**, so deprecated APIs are caught when code is written.
- Keep the whole cluster in **Terraform + GitOps**, so it can be rebuilt quickly.
- Write the upgrade down as a **runbook** and reuse it each time.

---

### 🔗 Related
- [A node shows NotReady](08-node-notready.md)
- [Rolling updates still cause a few seconds of errors](07-rolling-update-drops-requests.md)
- [Cluster upgrade broke CoreDNS in production](29-coredns-broken-after-upgrade.md)
