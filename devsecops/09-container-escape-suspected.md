# A container escape or compromised pod is suspected

> **Level:** Advanced · **Topic:** DevSecOps / incident response

---

## 🧩 Scenario

> Your runtime security tool (Falco/Defender/GuardDuty) alerts: **"Shell spawned in container"** in a production web pod, followed by **unexpected outbound connections** and **access to the node's filesystem**. It looks like an attacker exploited the app and may have escaped to the node. What do you do?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Container escape** | An attacker breaks out of a container and gets access to the **host (node)**. |
| **Lateral movement** | Using one compromised system to reach others. |
| **Containment** | Stopping the attacker from doing more damage, **without destroying evidence**. |
| **Forensics** | Collecting and analysing evidence: logs, memory, disk images. |
| **IoC** (Indicator of Compromise) | Signs of an attack: suspicious IPs, files, processes. |

> ⚠️ Don't just **delete the pod**. That destroys evidence, and the attacker may already be on the node or have stolen credentials.

---

## 🛠️ Step-by-step response

### Step 1 — Declare a security incident

Involve the security team / incident response process immediately. Start a **timeline** of everything you see and do.

### Step 2 — Contain (isolate without destroying)

**Isolate the pod's network** with a deny-all NetworkPolicy that matches it:

```bash
kubectl label pod web-7c9d8f6b5-qwert -n shop quarantine=true
```

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: shop
spec:
  podSelector:
    matchLabels:
      quarantine: "true"
  policyTypes: ["Ingress", "Egress"]   # no rules = block all traffic
```

**Remove it from the Service** so it gets no user traffic (change its `app` label, so the ReplicaSet creates a clean replacement):

```bash
kubectl label pod web-7c9d8f6b5-qwert -n shop app=web-quarantined --overwrite
```

**Isolate the node:**

```bash
kubectl cordon ip-10-0-3-17
```

In the cloud: apply a restrictive **security group** to the node instance (keep the instance running for forensics).

### Step 3 — Preserve evidence

- **Snapshot the node's disk** (EBS snapshot / Azure disk snapshot).
- Capture **memory** if your team has tooling for it.
- Export logs: Kubernetes **audit logs**, container logs, runtime alerts, cloud audit logs (CloudTrail), VPC flow logs.
- Save the pod spec and image digest:

```bash
kubectl get pod web-7c9d8f6b5-qwert -n shop -o yaml > evidence/pod.yaml
```

### Step 4 — Assume credentials are stolen, and rotate them

Anything the pod **or the node** could access:
- The pod's **ServiceAccount token** and any cloud role it used (IRSA/Workload Identity).
- The **node's IAM role** (if the attacker reached the node, they may have used its credentials via the metadata service).
- Secrets mounted in the pod (DB passwords, API keys).
- Check **cloud audit logs** for actions taken with those credentials.

### Step 5 — Eradicate and recover

- **Replace** the node with a fresh one (don't clean it in place).
- Deploy a **patched** image (fix the exploited vulnerability).
- Check other pods/nodes for the same IoCs.

### Step 6 — Find the root cause

Common reasons an escape becomes possible:

| Weakness | Fix |
|---|---|
| Container ran as **root** | `runAsNonRoot`, drop capabilities |
| **Privileged** pod / `hostPath` / `hostPID` / Docker socket mounted | Pod Security Admission `restricted` |
| Old kernel or container runtime with known escape CVEs | Patch nodes regularly |
| Pods could reach the **instance metadata service** (node credentials) | IMDSv2 with hop limit 1; block metadata from pods |
| Vulnerable app dependency (the initial entry point) | Patch; SCA scanning; WAF |

---

## 🛡️ Prevention

- **Runtime detection** (Falco, Defender for Containers, GuardDuty EKS Runtime Monitoring) with alerts to on-call.
- **Pod Security Admission `restricted`**, read-only root filesystem, no privilege escalation.
- **Default-deny NetworkPolicies**, including **egress**.
- Least-privilege **workload identities**; minimal node roles.
- Practise this scenario in a **security game day**.

---

### 🔗 Related
- [Hardening a Kubernetes cluster for production](05-kubernetes-hardening.md)
- [Runtime security beyond image scanning](10-runtime-security.md)
