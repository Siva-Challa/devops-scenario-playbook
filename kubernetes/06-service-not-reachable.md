# One app can't reach another app's Service

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes networking

---

## 🧩 Scenario

> The `orders` app needs to call the `payments` app inside the same cluster. The calls fail with `connection refused`, a timeout, or `could not resolve host`. Both apps show `Running`. How do you troubleshoot it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **ClusterIP Service** | The default Service type. It gives a group of pods a stable internal IP and DNS name. |
| **Service DNS name** | `payments` (same namespace) or `payments.<namespace>.svc.cluster.local` (from anywhere in the cluster). |
| **port / targetPort** | `port` is what clients call; `targetPort` is the port the container listens on. |
| **CoreDNS** | The cluster's DNS server. It turns Service names into IPs. |
| **NetworkPolicy** | Firewall rules for pods: which pods may talk to which. |

---

## 🛠️ Step-by-step troubleshooting

The error message tells you which layer is broken:

| Error | Layer |
|---|---|
| `could not resolve host` / `no such host` | **DNS**: the name doesn't resolve |
| `connection refused` | The IP is reachable, but **nothing is listening** on that port |
| `timeout` | Packets are being **dropped**: usually a NetworkPolicy, or there are no endpoints |

### Step 1 — Start a test pod in the *caller's* namespace

```bash
kubectl run nettest -n orders --rm -it --image=nicolaka/netshoot -- bash
```

### Step 2 — Test DNS

```bash
nslookup payments.payments.svc.cluster.local
```

```
Name:    payments.payments.svc.cluster.local
Address: 10.96.142.18
```

- **Fails?** You may be using the short name `payments` from a *different* namespace. Short names only work inside the same namespace. Use `payments.<namespace>` or the full name.
- **Still fails with the full name?** Check that the Service exists (`kubectl get svc -n payments`) and that CoreDNS is healthy (`kubectl get pods -n kube-system -l k8s-app=kube-dns`).

### Step 3 — Test the port

```bash
curl -v http://payments.payments.svc.cluster.local:80/health
```

On `connection refused`, compare the ports:

```bash
kubectl get svc payments -n payments -o yaml | grep -A4 ports
kubectl get pod -n payments -l app=payments -o jsonpath='{.items[0].spec.containers[0].ports}'
```

Also check that the app listens on **`0.0.0.0`**, not `127.0.0.1`. An app bound to localhost only accepts connections from inside its own container.

```bash
kubectl exec -n payments deploy/payments -- netstat -tlnp
# 127.0.0.1:8080  ← only local, won't work
# 0.0.0.0:8080    ← correct
```

### Step 4 — Check Endpoints

```bash
kubectl get endpoints payments -n payments
```

`<none>` means the selector doesn't match the pod labels, or the pods aren't Ready (see [Pods Running but 503](05-pods-running-but-503.md)).

### Step 5 — Check NetworkPolicies (if you get a timeout)

```bash
kubectl get networkpolicy -n payments
kubectl describe networkpolicy -n payments
```

A common setup is a **default-deny** policy that blocks everything not explicitly allowed. Add a rule that lets `orders` in:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-from-orders
  namespace: payments
spec:
  podSelector:
    matchLabels:
      app: payments
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: orders
      ports:
        - port: 8080
```

> 💡 Also check for **egress** policies in the `orders` namespace. Outbound traffic can be blocked too, including DNS (port 53).

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Short DNS name used across namespaces | Use `service.namespace` or the full DNS name |
| Wrong port / targetPort | Align the Service ports with the container port |
| App listens on `127.0.0.1` | Bind to `0.0.0.0` |
| Selector/label mismatch → no endpoints | Fix labels or selector |
| NetworkPolicy blocks traffic | Add an ingress/egress allow rule |
| Service mesh (Istio/Linkerd) mTLS or authorization rules | Check the mesh policies and sidecar logs |

---

## 🛡️ Prevention

- Always use **fully qualified service names** in config for cross-namespace calls.
- Keep NetworkPolicies in Git and **test them in staging**.
- Add synthetic checks between critical services so a broken path is noticed quickly.

---

### 🔗 Related
- [Pods are Running, but users get 503](05-pods-running-but-503.md)
- [Intermittent DNS failures](13-dns-intermittent-failures.md)
