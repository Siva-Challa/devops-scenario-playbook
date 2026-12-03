# Designing a self-healing platform for critical services

> **Level:** Advanced · **Topic:** Reliability architecture

---

## 🧩 Scenario

> Your on-call engineers are woken up several times a week for the same problems: a crashed process, a full disk, a stuck node, a bad deployment. Management asks you to design a **self-healing** platform, so common failures are fixed **automatically** and people only get involved when automation can't fix it.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Self-healing** | The system detects a known failure and **repairs itself** without human action. |
| **Desired state** | What *should* be running (e.g., in Git or Kubernetes specs). Controllers keep reality matching it. |
| **Reconciliation loop** | A controller repeatedly compares desired and actual state, and fixes differences. |
| **Auto-remediation** | An automated action triggered by an alert (e.g., clean the disk, restart the service). |
| **Toil** | Repetitive manual operations work that could be automated. |

---

## 🧱 Layers of self-healing

| Failure | Self-healing mechanism |
|---|---|
| **App process crashes / hangs** | Kubernetes restarts the container (liveness probes); systemd `Restart=on-failure` |
| **Pod/instance dies** | Deployment/ReplicaSet or Auto Scaling group replaces it |
| **Node becomes unhealthy** | Node auto-repair (EKS/AKS/GKE), Karpenter/ASG replaces it; node-problem-detector |
| **Load increases** | HPA/KEDA (pods) + Cluster Autoscaler/Karpenter (nodes) |
| **Bad deployment** | Canary analysis + **automatic rollback** (Argo Rollouts, Flagger, CodeDeploy) |
| **Config drift** | **GitOps self-heal** (Argo CD/Flux) reverts manual changes |
| **AZ failure** | Multi-AZ spread + health-checked load balancers |
| **Database primary fails** | Managed Multi-AZ failover; app reconnects with retries |
| **Known operational issues** (disk full, stuck job, expired cache) | **Auto-remediation runbooks** triggered by alerts |
| **Certificates expiring** | cert-manager / managed certificates renew automatically |

---

## 🛠️ Step-by-step design

### Step 1 — Find the repeat offenders

Look at the last 3 months of pages and incidents. Group them:

| Problem | Pages/month | Manual fix |
|---|---|---|
| Disk full on log volume | 6 | Delete old logs |
| Worker stuck, queue backs up | 4 | Restart worker |
| Bad deploy causing 5xx | 3 | Roll back |
| Node NotReady | 3 | Drain + replace node |

Automate the most frequent, **well-understood** fixes first.

### Step 2 — Make the basics declarative

- Everything in **Git** (GitOps) so the platform can always return to a known good state.
- Health checks (readiness/liveness/startup) that are **accurate**.
- **PodDisruptionBudgets**, multiple replicas, multi-AZ spread.

### Step 3 — Automatic rollback for deployments

```yaml
# Argo Rollouts: roll back automatically if the error rate is too high
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata:
  name: error-rate
spec:
  metrics:
    - name: error-rate
      interval: 1m
      failureLimit: 2
      successCondition: result[0] < 0.02
      provider:
        prometheus:
          address: http://prometheus.monitoring:9090
          query: |
            sum(rate(http_requests_total{app="checkout",status=~"5.."}[2m]))
            / sum(rate(http_requests_total{app="checkout"}[2m]))
```

### Step 4 — Auto-remediation for known alerts

```
Alert: "DiskUsage > 90% on /var/log"  →  automation: rotate and compress logs
                                        →  if still > 90% after 10 min → page a human
```

Tools: **AWS Systems Manager Automation**, **Azure Automation / Logic Apps**, **StackStorm**, **Rundeck**, Kubernetes operators, or alert webhooks to small, tested scripts.

### Step 5 — Guardrails for automation

Automation can make things **worse** if it loops or acts on wrong data:

| Guardrail | Example |
|---|---|
| **Rate limits** | Restart a service at most 3 times per hour; then page a human |
| **Blast radius limits** | Never replace more than 1 node at a time; respect PDBs |
| **Safe defaults** | When unsure, **do nothing and page**, rather than guess |
| **Audit trail** | Every automated action logged and visible in the incident channel |
| **Kill switch** | One flag to pause all auto-remediation during unusual events |

### Step 6 — Measure

- **Pages per week** (should go down)
- **% of incidents auto-resolved**
- **Time to recover** (should go down)
- Toil hours saved

---

## 🧭 Remember

Self-healing **hides** problems as well as fixing them. Always:
- **record** every automated fix,
- review the trends (e.g., "the worker was restarted 40 times this week"),
- and fix the **root cause** in the code or design.

---

### 🔗 Related
- [How do you know your failover actually works?](../sre/15-test-failover-chaos-engineering.md)
- [Too many alerts: define SLOs and fix alert fatigue](../sre/06-slo-and-alert-fatigue.md)
