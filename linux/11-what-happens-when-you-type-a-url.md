# What happens when you type a URL into the browser?

> **Level:** Beginner → Intermediate · **Topic:** Networking fundamentals

---

## 🧩 Scenario

> A user types `https://shop.example.com` and presses Enter. Explain, step by step, everything that happens until the page appears. This flow is the foundation for troubleshooting almost any "the website doesn't work" problem.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **DNS** | The internet's phone book: turns a name into an IP address. |
| **TCP** | A reliable connection between two machines (the "3-way handshake" sets it up). |
| **TLS** | Encryption for the connection (the "S" in HTTPS). It also proves the server is really `shop.example.com` (certificate). |
| **HTTP** | The language browsers and web servers use (`GET /`, `200 OK`). |
| **CDN** | Servers close to users that cache content (CloudFront, Azure Front Door, Cloudflare). |
| **Load balancer** | Spreads requests across several servers. |

---

## 🧭 The journey, step by step

```
① DNS lookup  →  ② TCP connect  →  ③ TLS handshake  →  ④ HTTP request
→  ⑤ CDN / load balancer  →  ⑥ application + database  →  ⑦ response  →  ⑧ browser renders the page
```

### ① DNS: find the IP address

1. Browser cache → OS cache (`/etc/hosts` too) → the configured **DNS resolver** (ISP, company DNS, 8.8.8.8).
2. If the resolver doesn't know it: **root servers** → **`.com` servers** → the **authoritative** name server for `example.com` (e.g., Route 53).
3. Answer: `shop.example.com → 13.54.10.25` (often via a CNAME to a CDN/load balancer), cached for the **TTL**.

```bash
dig shop.example.com +trace
```

### ② TCP: open a connection

The 3-way handshake to port **443**:

```
Client ── SYN ──────────► Server
Client ◄─ SYN-ACK ─────── Server
Client ── ACK ──────────► Server   (connection open)
```

(HTTP/3 uses **QUIC over UDP** instead of TCP, but the idea is the same.)

### ③ TLS: secure the connection

1. Client says hello, including the hostname (**SNI**), so the server knows which certificate to use.
2. Server sends its **certificate**; the browser checks it is valid, not expired, issued by a trusted CA, and matches the hostname.
3. They agree on encryption keys. From now on, everything is encrypted.

```bash
openssl s_client -connect shop.example.com:443 -servername shop.example.com
```

### ④ HTTP: send the request

```http
GET / HTTP/2
Host: shop.example.com
User-Agent: Mozilla/5.0 ...
Accept: text/html
Cookie: session=...
```

### ⑤ Edge and load balancing

- **CDN** may answer directly from its cache (fast).
- Otherwise: **WAF** checks → **load balancer** → picks a healthy backend server/pod.

### ⑥ Application

The app handles the request: checks the session, queries the **database/cache**, may call other services/APIs, builds the HTML or JSON.

### ⑦ Response

```http
HTTP/2 200 OK
Content-Type: text/html
Cache-Control: max-age=60
```

### ⑧ Browser renders the page

Parses HTML → requests CSS, JavaScript and images (more requests, often from the CDN) → builds and paints the page → runs JavaScript.

---

## 🛠️ Using this flow to troubleshoot

| Symptom | Likely step | Check with |
|---|---|---|
| "Server not found" / `NXDOMAIN` | ① DNS | `dig`, `nslookup` |
| Hangs, then times out | ② TCP: firewall, security group, routing | `nc -zv host 443`, `traceroute` |
| "Connection refused" | ② Nothing listening on that port | `ss -ltnp` on the server |
| Certificate warning | ③ TLS: expired, wrong name, missing chain | `openssl s_client` |
| 4xx errors | ④ Request problem: wrong URL (404), not logged in (401), forbidden (403) | Browser dev tools, access logs |
| 502 / 503 / 504 | ⑤ Load balancer can't get a good answer from the backend | LB metrics, target health |
| 500 | ⑥ Application error | App logs, traces |
| Page loads but looks broken | ⑧ CSS/JS failed (CDN, cache, JS error) | Browser dev tools → Console / Network |

```bash
# Timing of each phase in one command
curl -o /dev/null -s -w "dns:%{time_namelookup} connect:%{time_connect} tls:%{time_appconnect} ttfb:%{time_starttransfer} total:%{time_total}\n" https://shop.example.com
```

---

### 🔗 Related
- [The application is unreachable, but the server is running](04-app-unreachable-server-running.md)
- [TLS errors after a certificate renewal](12-tls-errors-after-cert-renewal.md)
