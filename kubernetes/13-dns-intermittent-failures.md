# Intermittent DNS failures inside the cluster

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes networking

---

## 🧩 Scenario

> Across several services you see random errors like `i/o timeout`, `no such host` or `temporary failure in name resolution`. They happen a few times an hour, then go away. How do you investigate?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **CoreDNS** | The DNS server inside the cluster. Pods ask it to turn names into IP addresses. |
| **/etc/resolv.conf** | The file in each pod that says which DNS server to use and which **search domains** to try. |
| **ndots** | A setting that decides when a name is treated as "complete". Kubernetes sets it to `5` by default. |
| **conntrack** | A Linux table that tracks network connections. Under heavy UDP traffic it can drop DNS packets. |
| **NodeLocal DNSCache** | A small DNS cache on every node, so pods don't have to send every lookup across the network to CoreDNS. |

> 💡 Errors that come and go across **many different services** usually point to something **shared**, and DNS is the most common shared dependency.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Confirm it's DNS

From a test pod, repeat lookups in a loop and count the failures:

```bash
kubectl run dnstest --rm -it --image=nicolaka/netshoot -- bash
for i in $(seq 1 200); do nslookup payments.payments.svc.cluster.local >/dev/null 2>&1 || echo "fail $i"; done
```

A few `fail` lines confirm intermittent DNS trouble.

### Step 2 — Check CoreDNS health and load

```bash
kubectl get pods -n kube-system -l k8s-app=kube-dns
kubectl top pods -n kube-system -l k8s-app=kube-dns
kubectl logs -n kube-system -l k8s-app=kube-dns --tail=50
```

Look for:
- CoreDNS pods **restarting** or using a lot of CPU.
- Only **1–2 replicas** for a big cluster.
- Errors such as `i/o timeout` when CoreDNS forwards queries to the upstream (cloud) DNS.

### Step 3 — Understand the `ndots:5` effect

```bash
kubectl exec -it <any-pod> -- cat /etc/resolv.conf
```

```
nameserver 10.96.0.10
search default.svc.cluster.local svc.cluster.local cluster.local ec2.internal
options ndots:5
```

With `ndots:5`, a lookup for `api.stripe.com` (only 2 dots) is first tried with **every search domain**:

```
api.stripe.com.default.svc.cluster.local   ❌
api.stripe.com.svc.cluster.local           ❌
api.stripe.com.cluster.local               ❌
api.stripe.com.ec2.internal                ❌
api.stripe.com                             ✅
```

That's **5 lookups** (×2 for IPv4 and IPv6) for one name. This multiplies the load on CoreDNS.

✅ **Fixes:**
- Use a **trailing dot** for external names: `api.stripe.com.`
- Or lower `ndots` for the pod:

```yaml
spec:
  dnsConfig:
    options:
      - name: ndots
        value: "2"
```

### Step 4 — Check for conntrack / UDP packet drops

On a node:

```bash
conntrack -S | grep -E "insert_failed|drop"
```

Non-zero `insert_failed` points to a known Linux race condition with parallel UDP DNS queries. Symptom: lookups that take exactly **5 seconds** (the retry timeout).

✅ **Fix:** enable **NodeLocal DNSCache**, which avoids this path and caches answers on every node.

### Step 5 — Cloud provider DNS limits

> ☁️ **AWS:** the VPC DNS resolver allows about **1024 packets per second per network interface**. A busy CoreDNS pod can hit this. Spread CoreDNS across more nodes and use NodeLocal DNSCache.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Too few CoreDNS replicas / CPU-throttled | Scale CoreDNS (or enable the DNS autoscaler); give it more CPU |
| `ndots:5` multiplying lookups | Trailing dots for external names; lower `ndots` |
| conntrack race on UDP | NodeLocal DNSCache |
| Upstream DNS throttling (AWS 1024 pps) | NodeLocal DNSCache; spread CoreDNS pods |
| NetworkPolicy blocks port 53 for some pods | Allow egress to kube-dns on UDP **and** TCP 53 |

---

## 🛡️ Prevention

- Run **NodeLocal DNSCache** in production clusters.
- Monitor CoreDNS metrics (`coredns_dns_requests_total`, `coredns_dns_responses_total{rcode="SERVFAIL"}`) and latency.
- Use **pod anti-affinity** so CoreDNS replicas are spread across nodes and zones.
- Make applications **reuse connections** and cache DNS results sensibly.

---

### 🔗 Related
- [One app can't reach another app's Service](06-service-not-reachable.md)
- [Many services start timing out at once](../sre/04-cascading-timeouts.md)
- [Cluster upgrade broke CoreDNS in production](29-coredns-broken-after-upgrade.md)
