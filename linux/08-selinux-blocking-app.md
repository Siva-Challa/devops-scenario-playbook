# SELinux is blocking the application

> **Level:** Intermediate · **Topic:** Linux security

---

## 🧩 Scenario

> On a RHEL/Rocky/Amazon Linux server, NGINX can't connect to the backend app on port 8081, or can't read files from `/data/www`. Logs say `Permission denied`, but file permissions look correct. Someone suggests *"just disable SELinux"*. What do you do instead?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **SELinux** | A security layer that controls what each **process type** may access, on top of normal file permissions. |
| **Enforcing / Permissive / Disabled** | Enforcing = blocks and logs. Permissive = only logs. Disabled = off. |
| **Context / label** | Every file, port and process has a label (e.g., `httpd_sys_content_t`). Rules say which labels can access which. |
| **AVC denial** | A log entry saying SELinux **blocked** something. |
| **Boolean** | An on/off switch for common SELinux permissions (e.g., "may the web server make network connections?"). |

> 💡 If normal permissions are fine but you still get `Permission denied`, check SELinux **before** changing anything else.

---

## 🛠️ Step-by-step

### Step 1 — Is SELinux enforcing?

```bash
getenforce
# Enforcing
```

### Step 2 — Find the denial

```bash
sudo ausearch -m avc -ts recent
```

```
type=AVC msg=audit(...): avc:  denied  { name_connect } for  pid=1234 comm="nginx"
  dest=8081 scontext=system_u:system_r:httpd_t:s0
  tcontext=system_u:object_r:unreserved_port_t:s0 tclass=tcp_socket permissive=0
```

Read it as: **the `nginx` process (type `httpd_t`) was denied `name_connect` to port 8081**.

Get a plain-English explanation and suggested fix:

```bash
sudo sealert -a /var/log/audit/audit.log    # from the setroubleshoot-server package
```

### Step 3 — Apply the right fix

**Case A — Web server needs to connect to a backend (reverse proxy):**

```bash
sudo setsebool -P httpd_can_network_connect on
```

(`-P` makes it permanent across reboots.)

**Case B — Service listens on a non-standard port** (e.g., web server on 8081):

```bash
sudo semanage port -l | grep http_port_t
sudo semanage port -a -t http_port_t -p tcp 8081
```

**Case C — Files in an unusual location** (e.g., web content in `/data/www`):

```bash
ls -Z /data/www
# unconfined_u:object_r:default_t:s0 index.html   ← wrong label

sudo semanage fcontext -a -t httpd_sys_content_t "/data/www(/.*)?"
sudo restorecon -Rv /data/www

ls -Z /data/www
# system_u:object_r:httpd_sys_content_t:s0 index.html   ← correct
```

> ⚠️ Use `semanage fcontext` + `restorecon`, not just `chcon`. `chcon` changes are lost when the filesystem is relabelled.

**Case D — Files were moved with `mv`** (they keep their old label):

```bash
sudo restorecon -Rv /var/www/html
```

**Case E — A custom app needs a custom policy** (last resort, after checking booleans/labels):

```bash
sudo ausearch -m avc -ts recent | audit2allow -M myapp_local
sudo semodule -i myapp_local.pp
```

Review the generated `.te` file first. Don't blindly allow everything.

### Step 4 — Test

```bash
curl -I http://localhost/
sudo ausearch -m avc -ts recent    # no new denials
```

---

## 🧭 Why not just disable SELinux?

| Disabling SELinux | Fixing the rule |
|---|---|
| Removes an important protection for **every** process | Allows exactly what's needed |
| A web app exploit can then read/write much more of the system | An exploited web server stays confined |
| Often against company security policy and compliance | Keeps you compliant |

**For troubleshooting only**, you can switch to permissive temporarily (`setenforce 0`), reproduce, collect the denials, fix them, then switch back (`setenforce 1`). Or make just one domain permissive: `semanage permissive -a httpd_t`.

---

### 🔗 Related
- [The application is unreachable, but the server is running](04-app-unreachable-server-running.md)
- [SSH fails with "Permission denied (publickey)"](05-ssh-permission-denied-publickey.md)
