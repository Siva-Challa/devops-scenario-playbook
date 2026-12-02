# DNS resolution fails inside Docker containers

> **Level:** Intermediate · **Topic:** Docker networking

---

## 🧩 Scenario

> On a company laptop or server, `curl https://api.github.com` works on the host. Inside a container, it fails with `Could not resolve host` or `Temporary failure in name resolution`. Builds that run `apt-get update` or `npm install` fail too. Why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **`/etc/resolv.conf`** | The file that tells a system which DNS server to ask. Docker creates one for each container. |
| **systemd-resolved** | A local DNS helper on many Linux hosts, listening on `127.0.0.53`. |
| **Embedded DNS (127.0.0.11)** | Docker's built-in DNS server on user-defined networks. It resolves container names and forwards everything else. |
| **MTU** | The maximum packet size. A mismatch (common with VPNs) can make some network traffic, including DNS, silently fail. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Compare host and container DNS settings

```bash
cat /etc/resolv.conf
# nameserver 127.0.0.53     ← systemd-resolved on the host

docker run --rm busybox cat /etc/resolv.conf
# nameserver 8.8.8.8        ← Docker fell back to Google DNS
```

Docker **can't** use `127.0.0.53` from inside a container (that address means the container itself), so it falls back to **public DNS** (`8.8.8.8`). On a corporate network, **public DNS is often blocked**, so lookups fail. Internal hostnames (e.g., `git.corp.local`) won't resolve through public DNS anyway.

### Step 2 — Test resolution directly

```bash
docker run --rm busybox nslookup api.github.com
docker run --rm busybox nslookup api.github.com 10.20.0.2   # try the company DNS server
```

If the company DNS server works, it's a configuration problem.

### Step 3 — Configure Docker to use the right DNS servers

`/etc/docker/daemon.json`:

```json
{
  "dns": ["10.20.0.2", "10.20.0.3"],
  "dns-search": ["corp.local"]
}
```

```bash
sudo systemctl restart docker
```

Or per container:

```bash
docker run --dns 10.20.0.2 myapp
```

Compose:

```yaml
services:
  app:
    dns:
      - 10.20.0.2
```

> Find the real upstream DNS servers on a systemd-resolved host with `resolvectl status`.

### Step 4 — If DNS works but connections still fail: check MTU

On **VPNs** and some cloud overlays, the network MTU is smaller than Docker's default (1500). Small packets work, but large ones (TLS handshakes, downloads) silently fail.

```bash
ip link show            # check the VPN interface MTU, e.g., 1400
```

```json
{
  "mtu": 1400
}
```

(in `daemon.json`, then restart Docker)

### Step 5 — Check firewalls

Make sure outbound **UDP and TCP port 53** to the DNS server is allowed from the Docker bridge network. Host firewall rules (iptables/firewalld) can block forwarded container traffic.

### Step 6 — Container names not resolving?

That's a different problem: you need a **user-defined network** (see [Two containers can't talk](05-containers-cant-talk.md)).

---

## 🔍 Quick reference

| Symptom | Likely cause | Fix |
|---|---|---|
| Public names fail on corporate network | Docker fell back to blocked public DNS | Set `"dns"` in `daemon.json` |
| Internal company names fail | Public DNS can't resolve them | Use company DNS + `dns-search` |
| Works on Wi-Fi, fails on VPN | MTU mismatch / VPN DNS | Set `"mtu"`; use the VPN's DNS servers |
| Only some sites fail (large responses) | MTU | Lower MTU |
| Container-to-container names fail | Default bridge has no DNS | User-defined network |

---

### 🔗 Related
- [Two containers can't talk to each other](05-containers-cant-talk.md)
- [Intermittent DNS failures inside a Kubernetes cluster](../kubernetes/13-dns-intermittent-failures.md)
