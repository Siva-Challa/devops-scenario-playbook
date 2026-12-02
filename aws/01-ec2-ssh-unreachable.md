# Can't SSH or connect to an EC2 instance

> **Level:** Beginner · **Topic:** AWS networking

---

## 🧩 Scenario

> You launched an EC2 instance (or an existing one stopped responding). `ssh` just hangs or says `Connection timed out`. The instance shows `running` in the console. How do you troubleshoot it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Security group (SG)** | A firewall attached to the instance. **Stateful**: if inbound is allowed, the reply is allowed automatically. |
| **Network ACL (NACL)** | A firewall on the **subnet**. **Stateless**: you must allow **both** inbound and outbound (including the return ports). |
| **Route table** | Decides where traffic leaving a subnet goes. |
| **Internet Gateway (IGW)** | Connects a VPC to the internet. A subnet is "public" if its route table sends `0.0.0.0/0` to an IGW. |
| **Public IP / Elastic IP** | An internet-reachable address. Without one, the instance can't be reached from the internet directly. |
| **SSM Session Manager** | A way to get a shell on the instance **without SSH or open ports**. |

---

## 🛠️ Step-by-step: check the path from outside in

```
Your laptop → Internet → IGW → Route table → NACL → Security group → Instance OS → sshd
```

### Step 1 — Read the error

| Error | Meaning |
|---|---|
| `Connection timed out` (hangs) | Packets are **dropped** somewhere: SG, NACL, routing, no public IP |
| `Connection refused` | Packets **arrive**, but nothing listens on port 22 (sshd down, wrong port) |
| `Permission denied (publickey)` | Network is fine; the **key or username** is wrong |

### Step 2 — Instance status checks

EC2 console → instance → **Status checks**:

| Check failed | Meaning | Action |
|---|---|---|
| **System status** | Problem with the AWS host underneath | **Stop and start** the instance (it moves to a new host) |
| **Instance status** | Problem inside the OS (out of memory, disk full, bad network config, kernel issue) | Look at the system log/screenshot (Step 7) |

### Step 3 — Public IP

Does the instance have a **public IPv4** or **Elastic IP**? If not, it can't be reached from the internet. Attach an Elastic IP, or connect through a bastion/VPN/SSM.

> A public IP that isn't an Elastic IP **changes** every time the instance is stopped and started.

### Step 4 — Security group

Inbound rule needed:

| Type | Port | Source |
|---|---|---|
| SSH | 22 | **Your IP** (e.g., `203.0.113.25/32`), not `0.0.0.0/0` |

Check your current IP (`curl ifconfig.me`). It may have changed since the rule was created.

### Step 5 — Route table

The instance's subnet route table needs:

| Destination | Target |
|---|---|
| `10.0.0.0/16` | local |
| `0.0.0.0/0` | `igw-xxxx` |

If `0.0.0.0/0` goes to a **NAT gateway**, it's a **private** subnet and can't be reached from the internet.

### Step 6 — Network ACL

NACLs are stateless, so you need **both**:
- **Inbound:** TCP 22 from your IP.
- **Outbound:** TCP **1024–65535** (ephemeral ports) back to your IP, for the replies.

A missing outbound ephemeral rule is a classic cause of "it just hangs".

### Step 7 — Inside the OS

If the network looks right, check the OS:
- EC2 → **Actions → Monitor and troubleshoot → Get system log** (boot errors, disk full, `sshd` failed).
- **Get instance screenshot** (kernel panic, emergency mode).
- **EC2 Serial Console** for an interactive login when networking is broken.

### Step 8 — Use the AWS tools that do this for you

- **VPC Reachability Analyzer:** pick source and destination, and it tells you exactly **which** component blocks the path.
- **EC2 Instance Connect** or **SSM Session Manager**: get a shell without fixing SSH first.

```bash
aws ssm start-session --target i-0abc123def4567890
```

---

## 🔍 For "Permission denied (publickey)"

| Check | Fix |
|---|---|
| Correct **username** for the AMI | Amazon Linux: `ec2-user` · Ubuntu: `ubuntu` · Debian: `admin` · RHEL: `ec2-user` |
| Correct **key pair** | Use the `.pem` matching the key pair the instance was launched with |
| Key file permissions | `chmod 400 mykey.pem` |

```bash
ssh -i mykey.pem -v ec2-user@54.12.34.56   # -v shows where it fails
```

---

## 🛡️ Good habits

- Prefer **SSM Session Manager** over SSH: no open port 22, no keys to manage, and every session is logged.
- Never allow SSH from `0.0.0.0/0`.
- Keep instances in **private subnets** and use SSM, a bastion host or a VPN for access.

---

### 🔗 Related
- [Private instances need internet access](06-private-subnet-internet-access.md)
- [Application unreachable though the server is running](../linux/04-app-unreachable-server-running.md)
