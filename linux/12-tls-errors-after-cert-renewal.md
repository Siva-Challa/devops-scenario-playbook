# TLS/SSL errors after renewing a certificate

> **Level:** Intermediate · **Topic:** Networking / TLS

---

## 🧩 Scenario

> The website's TLS certificate was renewed last night. Since then, **some** users (and several API clients and mobile apps) get errors like `certificate verify failed`, `unable to get local issuer certificate`, or `NET::ERR_CERT_COMMON_NAME_INVALID`. Browsers on laptops mostly work. What went wrong?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Certificate** | Proves a server's identity for a hostname, signed by a **Certificate Authority (CA)**. |
| **Certificate chain** | Server certificate → **intermediate** CA certificate(s) → **root** CA. Clients need the full path to a root they trust. |
| **Intermediate certificate** | The middle link. Servers must **send it** along with their own certificate. |
| **SAN** (Subject Alternative Name) | The list of hostnames the certificate is valid for. |
| **SNI** | The hostname the client sends during the TLS handshake, so the server picks the right certificate. |
| **Certificate pinning** | An app that only accepts **one specific** certificate or key. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Look at what the server actually sends

```bash
openssl s_client -connect shop.example.com:443 -servername shop.example.com -showcerts </dev/null
```

Check:
- `Certificate chain` section: is there **more than one** certificate (server + intermediate)?
- `Verify return code: 0 (ok)`, or an error such as `21 (unable to verify the first certificate)`.

Quick details of the server certificate:

```bash
echo | openssl s_client -connect shop.example.com:443 -servername shop.example.com 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

Online checkers (e.g., SSL Labs) also show chain problems clearly.

### Step 2 — Match the error to the cause

| Error | Cause | Fix |
|---|---|---|
| `unable to get local issuer certificate` / `unable to verify the first certificate` (some clients only) | **Intermediate certificate missing** from the server config. Browsers often fix it themselves (cached intermediates); APIs, curl, Java and mobile apps don't | Install the **full chain** (`fullchain.pem`), not just the leaf certificate |
| `ERR_CERT_COMMON_NAME_INVALID` / hostname mismatch | The new certificate doesn't include this hostname in its **SAN** (e.g., `www.` or `api.` missing) | Reissue with all required names |
| `certificate has expired` on some servers | The certificate was renewed on **one** server/load balancer, but not on others | Update **every** endpoint (all LBs, ingress controllers, CDN, servers) |
| Old certificate still served | Server not reloaded after the file changed | `nginx -s reload` / restart the service |
| Mobile app fails, browsers fine | **Certificate pinning** to the old certificate/key | Update the pins in the app (pin to the CA or public key, with backups) |
| Old clients fail (Android 7, old Java) | New CA chain or root not trusted by old devices; or a stricter TLS version | Choose a chain compatible with old clients, or update client trust stores |
| Wrong certificate for this hostname | **SNI** problem: client doesn't send SNI, or the server's default certificate is used | Check the virtual host / listener configuration |

### Step 3 — Fix the chain (example: NGINX)

```nginx
server {
    listen 443 ssl;
    server_name shop.example.com www.shop.example.com;

    ssl_certificate     /etc/ssl/shop/fullchain.pem;   # server cert + intermediate(s)
    ssl_certificate_key /etc/ssl/shop/privkey.pem;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
```

> For a load balancer (AWS ALB with ACM, Azure Application Gateway with Key Vault), use the managed certificate services. They handle the chain and renewal for you.

### Step 4 — Verify from several clients

```bash
curl -vI https://shop.example.com
openssl s_client -connect shop.example.com:443 -servername shop.example.com </dev/null | grep "Verify return code"
```

Test the specific failing clients (Java app, mobile app) too.

---

## 🛡️ Prevention

- **Automate certificates**: ACM (AWS), Key Vault + App Gateway (Azure), Certificate Manager (GCP), **cert-manager** + Let's Encrypt in Kubernetes. Automatic renewal and correct chains.
- **Monitor expiry** for **every** endpoint (e.g., Prometheus blackbox exporter `probe_ssl_earliest_cert_expiry`, alert at 30 and 7 days).
- Keep an **inventory** of where each certificate is installed.
- Avoid pinning to a single leaf certificate in apps.

---

### 🔗 Related
- [What happens when you type a URL into the browser?](11-what-happens-when-you-type-a-url.md)
- [Prometheus shows the alert firing, but nobody was notified](../sre/05-alert-firing-no-notification.md)
