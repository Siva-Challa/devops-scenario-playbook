# Runtime security: going beyond image scanning

> **Level:** Intermediate → Advanced · **Topic:** DevSecOps / runtime protection

---

## 🧩 Scenario

> Your images are scanned in CI and have **no critical vulnerabilities**. A manager asks: *"So we're secure in production, right?"* What does image scanning **not** cover, and what runtime controls should you add?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Image scanning** | Checks images for **known** vulnerabilities (CVEs) **at build time**. |
| **Runtime security** | Watches what containers actually **do** while running, and blocks or alerts on bad behaviour. |
| **Zero-day** | A vulnerability with no known CVE yet. Scanners can't find it. |
| **eBPF** | A Linux technology that lets tools observe system calls and network activity efficiently. Used by Falco, Tetragon, Cilium. |
| **Drift** | A running container changing from its original image (new files or binaries added). |

---

## 🧠 What image scanning misses

| Gap | Example |
|---|---|
| **Zero-days / unknown vulnerabilities** | An app bug an attacker exploits that no scanner knows about |
| **New CVEs after deployment** | The image was clean last month; a new critical CVE came out yesterday |
| **Misconfiguration** | Container runs as root, mounts the host filesystem, has too many permissions |
| **Stolen credentials** | Attacker uses a leaked token, no vulnerability needed |
| **Malicious behaviour** | Crypto-mining, data exfiltration, reverse shells |

Scanning answers *"what's inside the image?"*. Runtime security answers *"what is it doing right now?"*.

---

## 🛠️ The runtime controls (layer by layer)

### 1. Reduce what an attacker can do (prevention)

```yaml
securityContext:
  runAsNonRoot: true
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true      # attacker can't drop new binaries
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault            # blocks dangerous system calls
```

- **Distroless/minimal images**: no shell, no package manager for an attacker to use.
- **Default-deny NetworkPolicies**, including **egress** (block unexpected outbound connections).
- **Least-privilege** service accounts and cloud identities.

### 2. Detect suspicious behaviour

**Falco** (open source, eBPF) example rules:

```yaml
- rule: Shell spawned in a container
  desc: A shell was started inside a container (unusual in production)
  condition: spawned_process and container and proc.name in (bash, sh, zsh)
  output: "Shell in container (user=%user.name container=%container.name image=%container.image.repository cmd=%proc.cmdline)"
  priority: WARNING

- rule: Write below /etc in container
  condition: open_write and container and fd.name startswith /etc
  output: "File written under /etc (file=%fd.name container=%container.name)"
  priority: ERROR
```

Other detections worth having: unexpected outbound connections, crypto-mining pools, reading `/var/run/secrets` or cloud metadata, new executables in a running container (drift), privilege escalation attempts.

**Managed alternatives:** Microsoft Defender for Containers, AWS GuardDuty EKS Runtime Monitoring, GKE Security Posture, Sysdig, Aqua, Prisma Cloud.

### 3. Respond automatically (carefully)

- Send alerts to the **SIEM** and **on-call** (Falcosidekick can forward to Slack, PagerDuty, etc.).
- For high-confidence detections: automatically **isolate** the pod (label + quarantine NetworkPolicy) or kill it.
- **Tetragon** (Cilium) can **block** some behaviours in the kernel (enforcement, not just alerting).

### 4. Keep scanning what's running

Re-scan **running images** daily (Trivy Operator, ECR enhanced scanning, Defender), so new CVEs in deployed images are found quickly.

### 5. Watch the cloud and Kubernetes control plane

- Kubernetes **audit logs**: e.g., someone creating a privileged pod or a ClusterRoleBinding.
- Cloud threat detection: **GuardDuty**, **Defender for Cloud**, **Security Command Center**.

---

## 🛡️ Rollout tips

- Start Falco in **alert-only** mode, tune out noise for a few weeks, then add automatic responses.
- Expect some legitimate behaviours (init scripts, debugging). Use allow-lists per namespace.
- Practise the response with a **game day** (start a shell in a test pod and check the alert arrives).

---

### 🔗 Related
- [A container escape or compromised pod is suspected](09-container-escape-suspected.md)
- [Hardening a Kubernetes cluster for production](05-kubernetes-hardening.md)
