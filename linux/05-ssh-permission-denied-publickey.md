# SSH fails with "Permission denied (publickey)"

> **Level:** Beginner · **Topic:** Linux access

---

## 🧩 Scenario

> You try to SSH into a Linux server and get:
> `Permission denied (publickey).`
> The network is fine (you get an answer from the server), and the key worked yesterday. What do you check?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Key pair** | A **private key** (stays on your laptop, secret) and a **public key** (placed on the server). |
| **`~/.ssh/authorized_keys`** | The file on the server listing public keys allowed to log in as that user. |
| **sshd** | The SSH server program on the Linux machine. Config: `/etc/ssh/sshd_config`. |
| **StrictModes** | sshd refuses keys if the user's home or `.ssh` files have unsafe permissions. |

> 💡 `Permission denied (publickey)` means the **network works** and sshd answered, but **authentication failed**. It's not a firewall problem.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Get details from the client

```bash
ssh -v -i ~/.ssh/mykey.pem ec2-user@10.0.2.15
```

Look for lines like:

```
debug1: Offering public key: /home/me/.ssh/mykey.pem RSA SHA256:abc...
debug1: Authentications that can continue: publickey
debug1: No more authentication methods to try.
```

This tells you **which key** was offered and that the server rejected it.

### Step 2 — Check the client side

| Check | Fix |
|---|---|
| **Right username?** | Amazon Linux/RHEL: `ec2-user` · Ubuntu: `ubuntu` · Debian: `admin` · CentOS: `centos` · custom images: ask |
| **Right key file?** | Use `-i` with the key matching the server's `authorized_keys` |
| **Key file permissions** | `chmod 600 ~/.ssh/mykey.pem` (SSH refuses keys readable by others: *"UNPROTECTED PRIVATE KEY FILE"*) |
| **Too many keys in your agent** | The server gives up after several wrong keys. Use `-o IdentitiesOnly=yes -i key` |
| **Old key type** (e.g., `ssh-rsa` with SHA-1) rejected by newer servers | Use an **ed25519** key, or RSA with SHA-2 |

### Step 3 — Check the server side (via the console, SSM, or another admin)

```bash
# Permissions (very common cause!)
ls -ld /home/ec2-user /home/ec2-user/.ssh
ls -l /home/ec2-user/.ssh/authorized_keys
```

Required:

| Path | Permissions | Owner |
|---|---|---|
| Home directory | **not** writable by group/others (e.g., `755` or `700`) | the user |
| `~/.ssh` | `700` | the user |
| `~/.ssh/authorized_keys` | `600` | the user |

```bash
sudo chown -R ec2-user:ec2-user /home/ec2-user/.ssh
sudo chmod 700 /home/ec2-user/.ssh
sudo chmod 600 /home/ec2-user/.ssh/authorized_keys
```

**Is the public key really in `authorized_keys`?** Compare fingerprints:

```bash
ssh-keygen -lf ~/.ssh/mykey.pub                     # on your laptop
ssh-keygen -lf /home/ec2-user/.ssh/authorized_keys  # on the server
```

Watch for a key pasted **across several lines** or with extra spaces.

### Step 4 — Read the server logs

```bash
sudo tail -50 /var/log/secure      # RHEL / Amazon Linux
sudo tail -50 /var/log/auth.log    # Ubuntu / Debian
sudo journalctl -u sshd --since "10 min ago"
```

Typical messages:

| Log message | Meaning |
|---|---|
| `Authentication refused: bad ownership or modes for directory` | Permissions problem (Step 3) |
| `Invalid user bob` | Wrong username |
| `userauth_pubkey: key type ssh-rsa not in PubkeyAcceptedAlgorithms` | Old key algorithm |
| `User ec2-user not allowed because not listed in AllowUsers` | sshd config restricts users |

### Step 5 — SELinux (RHEL family)

If `authorized_keys` was copied or restored, its **SELinux label** may be wrong:

```bash
sudo restorecon -Rv /home/ec2-user/.ssh
```

---

## 🛡️ Good habits

- Prefer **SSM Session Manager**, **EC2 Instance Connect**, Azure Bastion, or **IAP** (GCP): no keys to manage.
- Use **ed25519** keys with a passphrase.
- Manage `authorized_keys` with configuration management, not by hand.
- Remove keys of people who leave the team.

---

### 🔗 Related
- [Can't SSH or connect to an EC2 instance (network side)](../aws/01-ec2-ssh-unreachable.md)
- [SELinux is blocking the application](08-selinux-blocking-app.md)
