# Every pod in one namespace suddenly fails its readiness check

> **Level:** Intermediate · **Topic:** Kubernetes troubleshooting

---

## 🧩 Scenario

> All 40 pods in the `orders` namespace switch to `0/1 Ready` at the same moment. Nothing was deployed to those apps. Other namespaces are fine. Where do you look?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Readiness probe** | A check that decides whether a pod should get traffic. Failing = removed from Services (not restarted). |
| **Shared cause** | When many different pods fail **at the same time**, they almost always share one cause. |
| **ResourceQuota / LimitRange** | Namespace-level limits on total resources and on default container sizes. |

> 💡 40 pods don't break independently at the same second. Look for **what they have in common**: the namespace, a dependency, a config, a network rule.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the probe failures and namespace events

```bash
kubectl get events -n orders --sort-by=.lastTimestamp | tail -30
kubectl describe pod -n orders <any-pod> | grep -A3 Readiness
```

```
Warning  Unhealthy  Readiness probe failed: HTTP probe failed with statuscode: 503
```

Check **what the readiness endpoint checks** (database? cache? another service?). Call it yourself:

```bash
kubectl exec -n orders deploy/orders-api -- wget -qO- localhost:8080/ready
# {"status":"DOWN","db":"UP","redis":"DOWN: connection timed out"}
```

Here, Redis is unreachable.

### Step 2 — Go through the shared suspects

| Shared thing | How to check |
|---|---|
| **A dependency** (DB, Redis, auth service) used by every readiness check | Call the dependency from a pod in the namespace; check its health |
| **A new NetworkPolicy** in the namespace | `kubectl get networkpolicy -n orders`; check recent changes in Git/GitOps |
| **An expired Secret / certificate** | Look at the TLS errors in logs; `kubectl get secret -n orders` + cert expiry |
| **A shared ConfigMap** changed | GitOps history; `kubectl get cm -n orders -o yaml` |
| **ResourceQuota / LimitRange change** lowering CPU → throttling → probe timeouts | `kubectl describe quota,limitrange -n orders` |
| **Service mesh** policy (mTLS STRICT, AuthorizationPolicy) | Mesh config changes; sidecar logs |
| **DNS** | `nslookup` from a pod in the namespace |

### Step 3 — Check recent changes

```bash
# GitOps
argocd app history orders-platform

# Kubernetes audit / recent objects
kubectl get networkpolicy,configmap,secret,resourcequota -n orders \
  --sort-by=.metadata.creationTimestamp
```

**Example:** a new `default-deny-egress` NetworkPolicy was applied to the namespace an hour ago. It blocked traffic to Redis in the `cache` namespace, so every readiness check failed.

✅ Fix: add an egress rule allowing traffic to Redis (port 6379), or roll back the policy.

---

## 🧠 Should readiness check dependencies?

It's a trade-off:

| Readiness checks dependencies | Readiness checks only the app |
|---|---|
| ✅ Pods stop getting traffic when they can't serve it | ✅ A dependency outage doesn't remove **all** pods at once |
| ❌ A shared dependency outage removes **every** pod → total 503 | ❌ Requests may reach pods that will fail them |

A common compromise: readiness checks only **critical** dependencies the pod **can't work without**, and the app degrades gracefully for the rest.

---

## 🛡️ Prevention

- Review NetworkPolicy changes carefully, and test them in staging with the **same** policies.
- Alert on **"Service has zero ready endpoints"**.
- Monitor certificate and secret **expiry dates**.
- Keep a change log (GitOps history) so "what changed in the last hour?" is easy to answer.

---

### 🔗 Related
- [Pods restart in waves (liveness probe problem)](12-liveness-probe-restarts-under-load.md)
- [One app can't reach another app's Service](06-service-not-reachable.md)
