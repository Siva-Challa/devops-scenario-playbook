# Route 53: routing users and failing over between regions

> **Level:** Beginner → Intermediate · **Topic:** AWS DNS

---

## 🧩 Scenario

> Your application runs in two regions: **Sydney** (primary) and **Melbourne** (standby). If Sydney goes down, users should automatically be sent to Melbourne. Later you also want to send 10% of traffic to a new version for testing. How do you do this with **Route 53**?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Route 53** | AWS's DNS service: turns `app.example.com` into IP addresses / load balancer names. |
| **Routing policy** | How Route 53 chooses **which answer** to give for a name. |
| **Health check** | Route 53 regularly calls your endpoint; unhealthy endpoints are removed from the answers. |
| **TTL** | How long clients cache a DNS answer. Lower TTL = faster failover, more DNS queries. |
| **Alias record** | A Route 53 record pointing to an AWS resource (ALB, CloudFront) for free, following its IP changes automatically. |

---

## 🧭 The routing policies

| Policy | What it does | Typical use |
|---|---|---|
| **Simple** | One answer | A single endpoint |
| **Failover** | Primary while healthy; secondary if primary fails | **Active-passive DR** |
| **Weighted** | Split by percentage (e.g., 90/10) | **Canary releases**, migrations |
| **Latency-based** | Sends users to the region with the lowest latency for them | **Active-active** multi-region |
| **Geolocation** | By the user's country/continent | Legal/data residency, localised content |
| **Geoproximity** | By distance, with a "bias" to shift traffic | Fine-tuned regional balancing |
| **Multivalue answer** | Up to 8 healthy IPs | Simple client-side load spreading |

---

## 🛠️ Example 1 — Active-passive failover

### Step 1 — Create a health check for the primary

```hcl
resource "aws_route53_health_check" "sydney" {
  fqdn              = "sydney-alb.example.com"
  port              = 443
  type              = "HTTPS"
  resource_path     = "/health"
  failure_threshold = 3
  request_interval  = 10
}
```

> Make `/health` check what really matters (e.g., the app **and** its database), not just "the web server is up".

### Step 2 — Primary and secondary failover records

```hcl
resource "aws_route53_record" "primary" {
  zone_id         = aws_route53_zone.main.zone_id
  name            = "app.example.com"
  type            = "A"
  set_identifier  = "sydney"
  health_check_id = aws_route53_health_check.sydney.id
  failover_routing_policy { type = "PRIMARY" }
  alias {
    name                   = aws_lb.sydney.dns_name
    zone_id                = aws_lb.sydney.zone_id
    evaluate_target_health = true
  }
}

resource "aws_route53_record" "secondary" {
  zone_id        = aws_route53_zone.main.zone_id
  name           = "app.example.com"
  type           = "A"
  set_identifier = "melbourne"
  failover_routing_policy { type = "SECONDARY" }
  alias {
    name                   = aws_lb.melbourne.dns_name
    zone_id                = aws_lb.melbourne.zone_id
    evaluate_target_health = true
  }
}
```

**Failover time** ≈ health check detection (3 failures × 10s = ~30s) + client DNS cache (TTL, ~60s for alias records) ≈ **1–2 minutes**.

> ⚠️ DNS failover only moves **traffic**. The Melbourne region must have **current data** (database replication) and **enough capacity**.

---

## 🛠️ Example 2 — Weighted routing for a canary

```hcl
resource "aws_route53_record" "stable" {
  zone_id        = aws_route53_zone.main.zone_id
  name           = "api.example.com"
  type           = "CNAME"
  ttl            = 60
  set_identifier = "stable"
  records        = ["api-v1.example.com"]
  weighted_routing_policy { weight = 90 }
}

resource "aws_route53_record" "canary" {
  zone_id        = aws_route53_zone.main.zone_id
  name           = "api.example.com"
  type           = "CNAME"
  ttl            = 60
  set_identifier = "canary"
  records        = ["api-v2.example.com"]
  weighted_routing_policy { weight = 10 }
}
```

> DNS-based canaries are **coarse**: clients cache answers, so the real split isn't exact. For precise per-request splitting, use **ALB weighted target groups** or a service mesh.

---

## 🔍 Weighted vs latency-based (common question)

| | Weighted | Latency-based |
|---|---|---|
| Decides by | Fixed percentages **you** set | Measured network latency **per user** |
| Use for | Gradual migrations, canaries | Sending each user to the fastest region |
| Changes over time | Only when you change weights | Automatically as network conditions change |

---

## 🛡️ Good habits

- **Test failover** regularly (fail the health check on purpose in a game day).
- Keep TTLs low (60s) on records you may need to fail over.
- Alarm on health check status changes.
- For very fast, controlled regional failover, look at **Route 53 Application Recovery Controller**.

---

### 🔗 Related
- [Disaster recovery: choosing a strategy](20-disaster-recovery-strategy.md)
- [Choosing a deployment strategy](../cicd/07-deployment-strategies.md)
