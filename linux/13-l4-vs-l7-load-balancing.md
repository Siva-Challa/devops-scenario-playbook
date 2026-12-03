# Choosing L4 vs L7 load balancing

> **Level:** Beginner → Intermediate · **Topic:** Networking / load balancing

---

## 🧩 Scenario

> You're designing a platform with several kinds of traffic: a public website, REST/gRPC APIs, a WebSocket chat service, a PostgreSQL database cluster, and an MQTT service for IoT devices that must see the **real client IP**. Which kind of load balancer should each use: Layer 4 or Layer 7?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Layer 4 (L4)** | Works with **IP addresses and ports** (TCP/UDP). Doesn't look inside the traffic. |
| **Layer 7 (L7)** | Understands the **application protocol** (HTTP, gRPC). Can route by hostname, path, headers or cookies. |
| **TLS termination** | The load balancer decrypts HTTPS, so it can see and route the HTTP content. |
| **TLS passthrough** | The load balancer forwards encrypted traffic untouched; the backend decrypts it. |
| **Client IP preservation** | The backend sees the user's real IP address (not the load balancer's). |

---

## 🧭 Side-by-side

| | **L4 load balancer** | **L7 load balancer** |
|---|---|---|
| Looks at | IP + port | HTTP: host, path, headers, cookies |
| Protocols | Any TCP/UDP (databases, MQTT, SMTP, game servers, DNS) | HTTP/1.1, HTTP/2, gRPC, WebSocket |
| Routing options | By port only | `api.example.com` → API service, `/images/*` → image service |
| TLS | Usually passthrough (or simple termination) | Terminates TLS; can re-encrypt to backends |
| Extra features | Very high throughput, low latency, static IPs | WAF, authentication, redirects, header rewrites, sticky sessions by cookie |
| Client IP | Preserved (or via **PROXY protocol**) | Passed in the `X-Forwarded-For` header |
| Examples | AWS **NLB**, Azure **Load Balancer**, GCP **Network LB**, HAProxy (TCP mode), Kubernetes `Service type: LoadBalancer` | AWS **ALB**, Azure **Application Gateway / Front Door**, GCP **HTTP(S) LB**, NGINX, Envoy, Kubernetes Ingress / Gateway API |

---

## 🛠️ Applying it to our scenario

| Traffic | Choice | Why |
|---|---|---|
| **Public website** | **L7** (+ WAF, CDN) | Host/path routing, TLS termination, attack protection, caching |
| **REST / gRPC APIs** | **L7** | Route by path/host; gRPC needs HTTP/2-aware balancing (per-request, not per-connection) |
| **WebSocket chat** | **L7** with WebSocket support (or L4) | Long-lived connections; increase idle timeouts |
| **PostgreSQL cluster** | **L4** (or a DB-aware proxy like PgBouncer/HAProxy, RDS Proxy) | Not HTTP; route writes to the primary |
| **MQTT for IoT, needs client IP** | **L4** (NLB with client IP preservation, or PROXY protocol) | Not HTTP; very many long-lived connections; real IP needed |
| **End-to-end encryption required** (no decryption in the middle) | **L4 TLS passthrough** | The load balancer never sees the plaintext |

---

## ⚠️ Gotchas

- **gRPC behind an L4 balancer**: gRPC keeps **one long HTTP/2 connection**, so all requests from a client go to **one** backend → uneven load. Use L7 (or client-side load balancing).
- **Real client IP behind L7**: the app must read `X-Forwarded-For` and only **trust it from your own load balancer**.
- **Idle timeouts**: long-lived connections (WebSockets, streaming) are cut if the load balancer's idle timeout is too short.
- **Health checks**: L4 checks only "is the port open?"; L7 checks can call `/health` and verify the response.

---

## 🧭 Kubernetes mapping

| Kubernetes object | Usually creates |
|---|---|
| `Service type: LoadBalancer` | An **L4** cloud load balancer (NLB, Azure LB) |
| `Ingress` / `Gateway` (HTTPRoute) | An **L7** proxy or cloud L7 load balancer (ALB, App Gateway, GCP HTTP LB) |
| `Gateway` with `TCPRoute`/`TLSRoute` | L4 routing through a Gateway implementation |

---

### 🔗 Related
- [NSG vs Azure Firewall vs Application Gateway](../azure/10-nsg-firewall-appgateway.md)
- [The website returns 502, 503 or 504 errors](../aws/03-alb-502-503-504.md)
