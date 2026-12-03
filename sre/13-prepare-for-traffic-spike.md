# Preparing for a big, known traffic spike (sale day, launch)

> **Level:** Intermediate → Advanced · **Topic:** SRE / capacity planning

---

## 🧩 Scenario

> In four weeks, your e-commerce site runs its biggest **sale of the year**. Marketing expects **10×** normal traffic in the first hour. Last year the site crashed within 15 minutes. How do you prepare?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Capacity planning** | Working out how much infrastructure you need for the expected load. |
| **Load test** | Simulating real user traffic to see where the system breaks. |
| **Pre-scaling** | Adding capacity **before** the event instead of waiting for autoscaling. |
| **Thundering herd** | Many users or processes doing the same expensive thing at once (e.g., everyone loading the sale page at 9:00:00). |
| **Load shedding / rate limiting** | Deliberately rejecting some requests to keep the system alive for the rest. |
| **Change freeze** | No non-essential deployments around the event. |

---

## 🛠️ Step-by-step plan

### Week 4 — Forecast and find the critical path

- Get numbers from marketing: expected users, peak requests/second, which pages (home, product, cart, checkout).
- Use last year's data and add a margin (e.g., plan for **1.5–2×** the forecast).
- Map the **critical user journey** and every dependency it touches: CDN → load balancer → web → APIs → cache → database → payment provider → email.

### Week 3 — Load test and find the bottlenecks

- Load test **in a production-like environment** (or production at a quiet time) with realistic traffic shapes: a **sudden** spike, not a slow ramp.
- Tools: **k6**, **Locust**, **Gatling**, **JMeter**, Azure Load Testing, Distributed Load Testing on AWS.
- Increase load until something breaks. **Write down what broke first.**

Typical findings:

| Bottleneck | Fix |
|---|---|
| Database CPU / connections | Query/index fixes, read replicas, connection pooling, bigger instance |
| Cache misses at start → DB overload | **Pre-warm caches**; request coalescing |
| Autoscaling too slow | **Pre-scale** (raise minimum capacity) before the event |
| Third-party API rate limits (payments, email) | Ask providers for higher limits; queue non-urgent calls |
| Hidden limits | Cloud **service quotas**, load balancer warm-up, NAT/port limits, Lambda concurrency |

### Week 2 — Protect the system

- **CDN caching** for everything cacheable (product pages, images, static files).
- **Rate limiting** per client/IP at the edge (WAF) to stop bots.
- A **virtual waiting room / queue** (e.g., Queue-it, CloudFront + Lambda@Edge, Azure Front Door rules) if demand may exceed capacity.
- **Feature flags** to switch off heavy, non-essential features (recommendations, reviews, personalisation) under load.
- **Graceful degradation**: the checkout keeps working even if "recently viewed" doesn't.

### Week 1 — Get ready operationally

- **Change freeze** (only critical fixes) from a few days before.
- **Request quota increases** with cloud providers; tell them about the event if needed.
- Dashboards for the event: traffic, error rate, latency, orders/minute, DB health, queue depths.
- **Runbooks** for likely problems, with tested commands.
- Staff a **war room** (on-call, DB expert, platform, product owner) with clear roles and an incident commander.

### Event day

- **Pre-scale** an hour before (minimum replicas/instances, DB read replicas, cache warmed).
- Watch the dashboards. React early to rising latency, before errors appear.
- After the peak, scale down gradually.

### After the event

A review: what worked, what broke, what to improve for next time. Keep the load test scripts for the next event.

---

## 🛡️ Good habits

- Run load tests **regularly**, not just before big events.
- Keep capacity models up to date as the product changes.
- Ask marketing to share campaign plans early. Surprise campaigns are the most dangerous.

---

### 🔗 Related
- [HPA can't scale fast enough for a sudden surge](../kubernetes/20-hpa-too-slow-for-surge.md)
- [The app works with 5 replicas but fails at 50](../kubernetes/23-works-at-5-fails-at-50-replicas.md)
