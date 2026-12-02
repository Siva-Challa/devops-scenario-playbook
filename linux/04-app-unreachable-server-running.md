# The application is unreachable, but the server is running

> **Level:** Beginner → Intermediate · **Topic:** Linux networking

---

## 🧩 Scenario

> The server is up (you can SSH in), but users can't reach the web application on port 8080. The browser either **hangs** or says **connection refused**. How do you find where the connection is failing?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Listening socket** | A program waiting for connections on a port (e.g., `0.0.0.0:8080`). |
| **Connection refused** | The packet **reached** the server, but **nothing is listening** on that port (or a firewall actively rejected it). |
| **Timeout (hangs)** | The packet was **silently dropped**, usually by a firewall or security group, or it never got there. |
| **`0.0.0.0` vs `127.0.0.1`** | `0.0.0.0` = listen on all network interfaces. `127.0.0.1` = only accept connections from the same machine. |

---

## 🧭 Work from the inside out

```
Is the app running? → Is it listening on the right port and address?
→ Does it work locally? → Host firewall? → Cloud firewall (SG/NSG)?
→ Load balancer? → DNS?
```

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Is the application running?

```bash
systemctl status myapp
# or
ps aux | grep -i myapp
journalctl -u myapp --since "30 min ago" | tail -30
```

If it crashed, the logs say why (port already in use, config error, out of memory).

### Step 2 — Is it listening, and on which address?

```bash
sudo ss -tlnp | grep 8080
```

```
LISTEN 0  4096  127.0.0.1:8080  0.0.0.0:*  users:(("java",pid=2314,fd=45))
```

`127.0.0.1:8080` → it only accepts **local** connections. Outside users get **connection refused**.

✅ Configure the app to bind to `0.0.0.0` (or the server's private IP), and restart it.

If **nothing** is listening on 8080, the app is down or configured with a different port.

**Port already used by something else?**

```bash
sudo ss -tlnp 'sport = :8080'
sudo lsof -i :8080
```

### Step 3 — Does it work locally?

```bash
curl -v http://localhost:8080/health
```

- ❌ **Fails locally** → it's an application problem (Step 1/2).
- ✅ **Works locally** → the problem is between the user and the server: a **firewall** or the **network**.

### Step 4 — Check the host firewall

```bash
sudo iptables -L -n -v | head -30
sudo nft list ruleset | head -40
sudo firewall-cmd --list-all      # RHEL/CentOS (firewalld)
sudo ufw status                   # Ubuntu (ufw)
```

Open the port if needed:

```bash
sudo firewall-cmd --add-port=8080/tcp --permanent && sudo firewall-cmd --reload
# or
sudo ufw allow 8080/tcp
```

**SELinux** (RHEL family) can also block apps from using non-standard ports:

```bash
sudo ausearch -m avc -ts recent
sudo semanage port -a -t http_port_t -p tcp 8080
```

### Step 5 — Check the cloud firewall

- **AWS:** the instance's **security group** must allow inbound TCP 8080 from the right source (or from the **load balancer's** security group). Check the **NACL** too.
- **Azure:** **NSG** rules on the NIC and the subnet.
- **GCP:** **VPC firewall rules** and network tags.

### Step 6 — Test from another machine

```bash
# from another server in the same network
nc -zv 10.0.2.15 8080
curl -v http://10.0.2.15:8080/health

# trace the path
traceroute -T -p 8080 10.0.2.15
```

On the server, watch whether packets even arrive:

```bash
sudo tcpdump -ni any port 8080
```

| What you see | Meaning |
|---|---|
| No packets at all | Dropped **before** the server: cloud firewall, routing, wrong IP/DNS |
| SYN arrives, no reply | Host firewall dropping it |
| SYN arrives, RST sent back | Nothing listening (or REJECT rule) → connection refused |
| Full handshake | Network is fine, so look at the app/LB |

### Step 7 — Load balancer and DNS (if used)

- Load balancer **health checks** failing → it won't send traffic (see [ALB 502/503/504](../aws/03-alb-502-503-504.md)).
- `dig app.example.com` → does it point to the right IP/load balancer?

---

## 🔍 Quick reference

| Symptom | Most likely |
|---|---|
| `connection refused` from outside, works on localhost | App bound to `127.0.0.1`, or a host firewall REJECT rule |
| Hangs / timeout | Cloud security group/NSG, NACL, or host firewall DROP |
| Works by IP, not by name | DNS |
| Worked yesterday | Recent firewall/SG change, app restarted with a different config, IP changed |

---

### 🔗 Related
- [Can't SSH or connect to an EC2 instance](../aws/01-ec2-ssh-unreachable.md)
- ["It works on my machine" but fails in the container](../docker/03-works-locally-fails-in-container.md)
