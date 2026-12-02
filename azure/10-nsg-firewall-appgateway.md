# NSG vs Azure Firewall vs Application Gateway — which one where?

> **Level:** Beginner → Intermediate · **Topic:** Azure network security

---

## 🧩 Scenario

> You're designing the network for a new web application on Azure. Someone asks: *"Do we need an NSG, Azure Firewall, Application Gateway, or all three? Aren't they the same thing?"* Explain the differences and where each fits.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Layer 4 (L4)** | Network level: IP addresses and ports (e.g., "allow TCP 443 from 10.0.0.0/16"). |
| **Layer 7 (L7)** | Application level: HTTP hosts, paths, headers (e.g., "send `/api/*` to the API servers"). |
| **Stateful** | Remembers connections, so reply traffic is allowed automatically. |
| **WAF** (Web Application Firewall) | Blocks web attacks (SQL injection, cross-site scripting) by inspecting HTTP requests. |
| **East-west / north-south** | Traffic **between** internal networks / traffic **in and out** of your network (internet, on-premises). |

---

## 🧭 Side-by-side

| | **NSG** | **Azure Firewall** | **Application Gateway** |
|---|---|---|---|
| What it is | Simple allow/deny rules | Central, managed network firewall | Web traffic load balancer (+ optional WAF) |
| Layer | L3/L4 | L3–L7 (FQDN filtering, TLS inspection in Premium) | L7 (HTTP/HTTPS) |
| Attached to | Subnets / NICs | Its own subnet in the **hub** | Its own subnet, in front of web apps |
| Typical traffic | Any, inside the VNet | **Outbound to internet**, spoke-to-spoke, to/from on-prem | **Inbound web traffic** from users |
| Key features | Free, simple, service tags, ASGs | Threat intelligence, DNAT, FQDN rules, central logging | Path/host routing, TLS termination, autoscaling, **WAF** |
| Cost | Free | Hourly + per GB (significant) | Hourly + capacity units |

---

## 🛠️ How they fit together

```
Internet users
     │ HTTPS
     ▼
Application Gateway + WAF        ← inbound web traffic: routing, TLS, attack filtering
     │
     ▼
Spoke VNet: web/app subnets      ← NSGs on each subnet: only allow what's needed
     │                              (e.g., App Gateway subnet → app subnet on 8443)
     ▼ (UDR: outbound 0.0.0.0/0 → firewall)
Hub VNet: Azure Firewall         ← outbound internet control, spoke-to-spoke, on-prem
     │
     ▼
Internet / on-premises
```

| Need | Use |
|---|---|
| Restrict which subnets/VMs can talk to each other | **NSG** |
| Control and log **outbound** internet access (allow only `*.github.com`, `pypi.org`…) | **Azure Firewall** |
| Inspect traffic between spokes or to on-premises centrally | **Azure Firewall** |
| Publish web apps, route by host/path, terminate TLS | **Application Gateway** |
| Protect web apps from OWASP Top 10 attacks | **App Gateway WAF** (or **Front Door WAF** for global apps) |

---

## 🛠️ Example NSG rules for the app subnet

| Priority | Direction | Source | Destination port | Action |
|---|---|---|---|---|
| 100 | Inbound | App Gateway subnet (`10.1.0.0/24`) | 8443 | Allow |
| 110 | Inbound | `AzureLoadBalancer` (service tag) | Any | Allow (health probes) |
| 4096 | Inbound | Any | Any | **Deny** |

> 💡 **Service tags** (e.g., `AzureLoadBalancer`, `Storage.AustraliaEast`) and **Application Security Groups** keep NSG rules readable and easy to maintain.

---

## 🧭 Related services to know

| Service | When |
|---|---|
| **Azure Front Door** | Global entry point for web apps: CDN, global load balancing, WAF at the edge |
| **Azure Load Balancer** | L4 load balancing (non-HTTP, or very high throughput) |
| **DDoS Protection** | Extra protection for public IPs against large attacks |
| **Private endpoints** | Reach PaaS services (Storage, SQL, Key Vault) privately, without the internet |

---

### 🔗 Related
- [Hub-and-spoke: a spoke can't reach on-premises](07-hub-spoke-onprem-connectivity.md)
- [Choosing L4 vs L7 load balancing](../linux/13-l4-vs-l7-load-balancing.md)
