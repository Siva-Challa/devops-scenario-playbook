# Deployment succeeded, but traffic still goes to the old version

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes traffic routing

---

## 🧩 Scenario

> The pipeline is green and `kubectl rollout status` says the new version rolled out. The new pods are running. But users (and your own `curl`) still get the **old version**. Where exactly do you start debugging?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Service selector** | The labels a Service uses to pick pods. Traffic only goes to pods whose labels match. |
| **Blue-green deployment** | Two full copies (blue = old, green = new). You "switch" traffic by changing a selector, a target group or a DNS record. |
| **Canary / weighted routing** | Sending a small percentage of traffic to the new version (Argo Rollouts, Istio, ALB weights, NGINX canary annotations). |
| **DNS TTL** | How long clients and resolvers cache a DNS answer before asking again. |
| **CDN cache** | CloudFront, Akamai or Cloudflare keep copies of responses close to users. They can keep serving old content after a deploy. |

> 💡 **"Deployed" and "receiving traffic" are two different things.** A rollout puts new pods in place. Something else (a selector, a route weight, DNS, a cache) decides where requests actually go.

---

## 🧭 Where a request can get "stuck" on the old version

```
User → (browser cache) → DNS → CDN → Load balancer → Ingress / mesh → Service → Pods
         ①              ②     ③          ④                ⑤             ⑥       ⑦
```

Work from the **inside out**: prove the new pods serve the new version, then move one hop outwards until you find the hop that still returns the old one.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Make the version visible

You can't debug this if you can't tell versions apart. Use a `/version` endpoint, a response header, or the image tag:

```bash
kubectl get pods -l app=shop -L version \
  -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image,READY:.status.containerStatuses[0].ready
```

```
NAME                    IMAGE              READY
shop-7c9f8d6b5-k2x4p    shop:2.4.0         true
shop-7c9f8d6b5-m8n1q    shop:2.4.0         true
shop-blue-5d4c-a1b2c    shop:2.3.1         true   ← an old pod is still around
```

If the new pods run the **old image**, the problem is the image tag. See [New image pushed, but pods still run the old version](11-old-image-still-running.md).

### Step 2 — Hit a new pod directly (hop ⑦)

```bash
kubectl port-forward pod/shop-7c9f8d6b5-k2x4p 8080:8080
curl -s localhost:8080/version
# {"version":"2.4.0"}   ✅ the new pod serves the new version
```

### Step 3 — Check what the Service is sending traffic to (hop ⑥)

```bash
kubectl get endpoints shop -o wide
kubectl get svc shop -o jsonpath='{.spec.selector}'; echo
```

```
{"app":"shop","track":"blue"}   ← still pointing at the old (blue) pods
```

This is the classic **blue-green switch that never happened**. Someone deployed green, but the selector still says `blue`. Also look for:
- **Two Deployments with the same labels** (old one never deleted), so the Service load-balances across old and new.
- An **old ReplicaSet** that still has pods because the rollout is paused or stuck.

```bash
kubectl get rs -l app=shop
kubectl get deploy -l app=shop
```

### Step 4 — Check the Ingress, mesh or rollout controller (hop ⑤)

Traffic splitting often lives here, not in the Deployment:

```bash
# NGINX canary annotations
kubectl get ingress -A -o yaml | grep -n "canary"

# Istio VirtualService weights
kubectl get virtualservice shop -o yaml | grep -A3 weight

# Argo Rollouts
kubectl argo rollouts get rollout shop
```

```
- destination: {host: shop, subset: v1}
  weight: 100      ← still 100% to v1
- destination: {host: shop, subset: v2}
  weight: 0
```

The deploy succeeded, but the **promotion step** (shifting weight to v2) never ran or was aborted.

### Step 5 — Check the load balancer (hop ④)

For AWS ALB with blue-green target groups, check which target group the listener rule forwards to and the weights:

```bash
aws elbv2 describe-rules --listener-arn <arn> \
  --query 'Rules[].Actions[].ForwardConfig.TargetGroups'
```

Also check the **target groups' registered targets**: old instances or IPs may still be registered and healthy.

### Step 6 — Check DNS (hop ②)

If you switch by changing DNS (for example `shop.example.com` → new load balancer):

```bash
dig +short shop.example.com
dig shop.example.com | grep -A1 "ANSWER SECTION"   # shows the remaining TTL
```

- A **TTL of 3600** means some users keep the old address for up to an hour.
- Some clients (old JVM settings, mobile apps) cache DNS even longer.

### Step 7 — Check CDN and browser caches (hops ① and ③)

```bash
curl -sI https://shop.example.com/ | grep -iE "x-cache|age|cache-control|etag"
```

```
x-cache: Hit from cloudfront
age: 5230
```

`Hit` with a large `age` means the CDN is serving a stored copy. Fix it with an **invalidation**, or better, by using versioned file names for static assets (`app.3f9c1.js`) so a new deploy never needs one.

```bash
aws cloudfront create-invalidation --distribution-id <id> --paths "/index.html"
```

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Blue-green selector or target group never switched | Run the switch step; make it part of the pipeline, not a manual task |
| Old Deployment with the same labels still running | Delete or scale it to 0; use unique labels per version |
| Canary weight stuck at 0% / rollout paused | Promote the rollout or fix the failing analysis step |
| DNS TTL too long | Lower the TTL (e.g., 60s) a day **before** a DNS-based cutover |
| CDN serving cached HTML | Invalidate; cache HTML briefly, cache versioned assets long |
| New pods actually run the old image | Use immutable tags (Git SHA), not `latest` |

---

## 🛡️ Prevention

- Expose the **version** (endpoint or header) in every service, and have the pipeline check it **through the public URL** after deploy.
- Make the traffic switch an **automated, verified pipeline step**, with a check that fails if the old version is still answering.
- Keep DNS TTLs low on records you use for cutovers.
- Version static assets and keep CDN caching of HTML short.

---

### 🔗 Related
- [New image pushed, but pods still run the old version](11-old-image-still-running.md)
- [Deployment strategies](../cicd/07-deployment-strategies.md)
- [Route 53 routing and failover](../aws/18-route53-routing-and-failover.md)
