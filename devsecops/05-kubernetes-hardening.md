# Hardening a Kubernetes cluster for production

> **Level:** Intermediate → Advanced · **Topic:** DevSecOps / Kubernetes security

---

## 🧩 Scenario

> A security audit of your production Kubernetes cluster found: pods running as **root**, **no network restrictions** between apps, developers with **cluster-admin**, and a public API endpoint. You're asked to harden the cluster. What do you do, in what order?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **RBAC** | Role-Based Access Control: who can do what in the cluster. |
| **cluster-admin** | Full control of everything. Should be very rare. |
| **Pod Security Admission (PSA)** | Built-in Kubernetes feature that blocks insecure pod settings (`privileged`, running as root, etc.) per namespace. |
| **NetworkPolicy** | Firewall rules between pods. |
| **securityContext** | Settings on a pod/container: which user it runs as, its permissions, file system access. |
| **Admission controller / policy engine** | Checks every object **before** it's created and can reject it (Kyverno, OPA Gatekeeper). |

---

## 🛠️ Step-by-step hardening (layer by layer)

### 1️⃣ Lock down access to the cluster API

- Make the API endpoint **private**, or restrict it to known IP ranges (company VPN, CI runners).
- Use **SSO** through the cloud provider (EKS access entries / IAM, AKS with Entra ID, GKE with Google identities). No shared kubeconfig files.
- Turn on **audit logging**.

### 2️⃣ Least-privilege RBAC

Remove `cluster-admin` from people and apps. Give teams access **only to their namespaces**:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: team-shop-edit
  namespace: shop
subjects:
  - kind: Group
    name: team-shop          # from your SSO / identity provider
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: edit                 # built-in role: manage apps, but not RBAC or quotas
  apiGroup: rbac.authorization.k8s.io
```

Find who has too much power:

```bash
kubectl get clusterrolebindings -o wide | grep cluster-admin
```

Production changes should go through **GitOps/CI**, with humans mostly **read-only** plus a logged break-glass process.

### 3️⃣ Secure the pods themselves

Turn on **Pod Security Admission** at the `restricted` level per namespace:

```bash
kubectl label namespace shop \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/warn=restricted
```

Make pods compliant:

```yaml
securityContext:              # pod level
  runAsNonRoot: true
  runAsUser: 10001
  seccompProfile:
    type: RuntimeDefault
containers:
  - name: app
    image: myrepo/shop@sha256:...
    securityContext:          # container level
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
```

> 💡 Roll out with `warn`/`audit` first to see what would break, then switch to `enforce`.

### 4️⃣ Restrict network traffic

Start with **default deny** in each namespace, then allow only what's needed:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: shop
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: shop
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
      ports:
        - { port: 53, protocol: UDP }
        - { port: 53, protocol: TCP }
```

Then add policies like *"ingress controller → shop on 8080"*, *"shop → payments on 8443"*.

> Your CNI must support NetworkPolicies (Calico, Cilium, Azure NPM, the VPC CNI's network policy feature).

### 5️⃣ Secrets

- Turn on **encryption at rest** for Secrets (KMS envelope encryption on EKS/AKS/GKE).
- Keep the real secrets in a **secret manager** and sync them (External Secrets Operator / CSI driver).
- Use **workload identity** (IRSA / EKS Pod Identity, Entra Workload ID, GKE Workload Identity), so pods get cloud access **without** keys.

### 6️⃣ Trust only good images

With **Kyverno** or **Gatekeeper**, reject pods that:
- use images from **unapproved registries**,
- use the `latest` tag,
- aren't **signed** by your pipeline (Cosign verification),
- have no resource limits.

### 7️⃣ Detect threats at runtime

- **Falco** (or a commercial runtime tool) alerts on suspicious behaviour: a shell opened in a container, unexpected outbound connections, writes to `/etc`.
- Send audit logs and alerts to your **SIEM**.

### 8️⃣ Keep it up to date and check regularly

- Upgrade Kubernetes and node images regularly.
- Run **kube-bench** (CIS benchmark) and **kubescape** to find gaps.

```bash
kubescape scan framework nsa
```

---

## 🧭 Suggested order if you can't do everything at once

1. API access + remove cluster-admin (biggest risk).
2. Pod Security in `warn` mode → fix → `enforce`.
3. Default-deny NetworkPolicies, one namespace at a time.
4. Secrets + workload identity.
5. Image policies and signing.
6. Runtime detection.

---

### 🔗 Related
- [Design a secure CI/CD pipeline](01-secure-pipeline-design.md)
- [One app can't reach another app's Service](../kubernetes/06-service-not-reachable.md)
