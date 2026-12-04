# Cluster upgrade worked in staging, but broke CoreDNS in production

> **Level:** Advanced · **Topic:** Kubernetes upgrades and DNS

---

## 🧩 Scenario

> You upgraded the staging cluster last week with no problems. Today you ran the same upgrade on production. Right after, services start failing with `no such host` and `i/o timeout` errors. CoreDNS pods are crashing or answering wrongly. How do you restore service, and then fix it properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **CoreDNS** | The DNS server inside the cluster. Every lookup like `orders.default.svc.cluster.local` or `api.stripe.com` from a pod goes through it. |
| **Corefile** | CoreDNS's config, stored in the `coredns` ConfigMap in `kube-system`. Custom forwarding rules live here. |
| **Add-on** | A component the cloud provider manages for you (EKS/AKS/GKE). CoreDNS, kube-proxy and the CNI are add-ons. |
| **Stub domain / conditional forwarding** | A rule like "send `*.corp.internal` lookups to the on-prem DNS servers". |
| **Conflict resolution (EKS)** | When upgrading an add-on: `OVERWRITE` replaces your changes with the default config; `PRESERVE` keeps them. |

> 💡 **Why staging didn't catch it:** production almost always has something staging doesn't: custom Corefile rules for on-prem domains, more load, a different node image, or add-ons that were set up by hand years ago.

---

## 🛠️ Step 1 — Restore service first (the first 10–15 minutes)

You can't roll back a Kubernetes **control plane** upgrade. But DNS problems almost always come from the **CoreDNS add-on or its config**, and those you *can* roll back.

### 1a. Confirm it's DNS and see what CoreDNS is doing

```bash
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=30
```

```
coredns-6d4b7c8f9-x2k1p   0/1   CrashLoopBackOff   5   4m
[FATAL] plugin/loop: Loop (127.0.0.1:55316 -> :53) detected for zone "."
```

or

```
[ERROR] plugin/errors: 2 orders.corp.internal. A: read udp ...: i/o timeout
```

Test from a pod:

```bash
kubectl run dnstest --rm -it --image=busybox:1.36 -- nslookup kubernetes.default
kubectl run dnstest --rm -it --image=busybox:1.36 -- nslookup orders.corp.internal
```

### 1b. Compare the Corefile with what it was before

If you keep the ConfigMap in Git (you should), diff it. Otherwise check a backup or the old cluster's config:

```bash
kubectl -n kube-system get configmap coredns -o yaml > coredns-now.yaml
diff coredns-before.yaml coredns-now.yaml
```

```diff
-    corp.internal:53 {
-        forward . 10.20.0.2 10.20.0.3
-    }
```

The custom on-prem forwarding block is **gone**. The add-on upgrade replaced the Corefile with the default one.

### 1c. Put the working config back

```bash
kubectl -n kube-system apply -f coredns-before.yaml
kubectl -n kube-system rollout restart deployment coredns
kubectl -n kube-system rollout status deployment coredns
```

If the problem is the **new CoreDNS version** itself (crash, removed plugin), roll the add-on back to the previous version. On EKS:

```bash
aws eks describe-addon --cluster-name prod --addon-name coredns \
  --query 'addon.addonVersion'
aws eks update-addon --cluster-name prod --addon-name coredns \
  --addon-version v1.11.1-eksbuild.9 --resolve-conflicts PRESERVE
```

### 1d. Verify recovery

```bash
kubectl run dnstest --rm -it --image=busybox:1.36 -- nslookup orders.corp.internal
kubectl -n kube-system top pods -l k8s-app=kube-dns
```

Watch the error rate on your services drop. Apps with long DNS caches may need a restart.

---

## 🛠️ Step 2 — Find the real root cause

| Symptom in CoreDNS logs | Likely cause |
|---|---|
| Custom zones stop resolving | Add-on upgrade with `OVERWRITE` replaced your Corefile |
| `Unknown directive 'proxy'` or `upstream` errors | Old Corefile syntax removed in the newer CoreDNS. Use `forward` instead of `proxy` |
| `plugin/loop: Loop detected` | New node image uses `systemd-resolved` (`127.0.0.53` in `/etc/resolv.conf`), so CoreDNS forwards to itself. Point `forward` at real upstream servers |
| Pods `OOMKilled` or slow under load | New version uses more memory, or prod has much more traffic than staging. Raise limits, add replicas |
| Only 1 CoreDNS pod, and it moved during node replacement | Too few replicas and no PodDisruptionBudget |
| Works for some nodes only | kube-proxy or CNI add-on version doesn't match the new Kubernetes version |

---

## 🛠️ Step 3 — Fix it properly before the next upgrade

1. **Keep the Corefile in Git** and apply it through GitOps, so it's never "lost".
2. On EKS, upgrade add-ons with `--resolve-conflicts PRESERVE`, or use the add-on's **configuration values** instead of editing the ConfigMap by hand.
3. **Make staging match production**: same custom DNS rules, same node image, same add-on versions, and some load.
4. Run **2+ CoreDNS replicas** with a PodDisruptionBudget and spread across zones. Consider **NodeLocal DNSCache** so short CoreDNS blips don't reach apps.
5. Add a **post-upgrade check** in the runbook: resolve an internal Service, an on-prem name and an external name from a test pod.

---

## 🛡️ Prevention

- Upgrade **one thing at a time**: control plane, then each add-on, then nodes, checking DNS after each step.
- Alert on CoreDNS `SERVFAIL` rate and lookup latency (`coredns_dns_responses_total`, `coredns_dns_request_duration_seconds`).
- Read the release notes of **both** Kubernetes and each add-on version.
- Back up add-on ConfigMaps before every upgrade.

---

### 🔗 Related
- [Upgrading a production Kubernetes cluster safely](14-cluster-upgrade.md)
- [Intermittent DNS failures inside the cluster](13-dns-intermittent-failures.md)
- [Running a postmortem](../sre/11-running-a-postmortem.md)
