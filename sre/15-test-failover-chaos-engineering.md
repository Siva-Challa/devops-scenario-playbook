# How do you know your failover actually works? (Chaos engineering)

> **Level:** Intermediate → Advanced · **Topic:** SRE / resilience testing

---

## 🧩 Scenario

> Your architecture has multiple AZs, database failover and autoscaling. On paper, it survives failures. But **nobody has ever tested it**. Management asks: *"How confident are we that we'd survive losing an AZ or the database primary?"* How do you find out safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Chaos engineering** | Deliberately injecting failures in a controlled way, to find weaknesses **before** real incidents do. |
| **Hypothesis** | What you expect to happen, e.g., *"If one AZ fails, error rate stays below 1%."* |
| **Steady state** | The normal, measurable behaviour of the system (error rate, latency, orders/minute). |
| **Blast radius** | How much of the system an experiment can affect. Start small. |
| **Game day** | A planned session where a team runs failure experiments together and practises the response. |

---

## 🛠️ Step-by-step

### Step 1 — Define the steady state

Pick a few metrics that show the system is healthy **for users**:
- Checkout success rate ≥ 99.5%
- p99 latency < 800 ms
- Error rate < 0.5%

### Step 2 — Write a hypothesis

> *"If we terminate the RDS primary (forcing a Multi-AZ failover), the app recovers automatically within 2 minutes, and checkout errors stay below 2% during the failover."*

### Step 3 — Start small and safe

| Stage | Example |
|---|---|
| 1. **Staging**, one component | Kill one pod; terminate one instance |
| 2. **Staging**, bigger failure | Fail over the database; block one AZ's subnets |
| 3. **Production**, small blast radius, business hours, team watching | Kill a few pods; inject latency into 1% of calls |
| 4. **Production**, bigger scenarios | AZ outage simulation, dependency outage |

Always have a **stop button** (abort the experiment) and **stop conditions** (e.g., stop if error rate > 2%).

### Step 4 — Run the experiment

**Tools:**

| Tool | Platform |
|---|---|
| **AWS Fault Injection Service (FIS)** | AWS (EC2, ECS, EKS, RDS, AZ power interruption scenarios) |
| **Azure Chaos Studio** | Azure |
| **Chaos Mesh**, **LitmusChaos** | Kubernetes |
| **Gremlin** | Commercial, multi-platform |
| Simple scripts | `kubectl delete pod`, `aws rds reboot-db-instance --force-failover` |

**Example (Chaos Mesh): kill one random checkout pod every 5 minutes:**

```yaml
apiVersion: chaos-mesh.org/v1alpha1
kind: Schedule
metadata:
  name: checkout-pod-kill
  namespace: chaos
spec:
  schedule: "*/5 * * * *"
  type: PodChaos
  historyLimit: 5
  concurrencyPolicy: Forbid
  podChaos:
    action: pod-kill
    mode: one
    selector:
      namespaces: ["shop"]
      labelSelectors:
        app: checkout
```

**Example: force an RDS failover (staging first!):**

```bash
aws rds reboot-db-instance --db-instance-identifier staging-db --force-failover
```

### Step 5 — Observe and compare to the hypothesis

| Expected | Observed (example) |
|---|---|
| App recovers in < 2 min | App took **9 minutes**: the connection pool kept dead connections |
| Errors < 2% | Errors peaked at 35% |

### Step 6 — Fix and repeat

Found weakness → fix (connection validation, shorter DNS TTL, retries) → **run the experiment again** to prove it works.

---

## 🧭 Scenarios worth testing

- Pod/instance termination (does autoscaling replace it?)
- **Database failover**
- **AZ failure** (subnets blocked or AZ power interruption scenario)
- **Dependency slow or down** (inject latency/errors into a downstream service)
- **DNS failures**
- **Region failover** (DR drill)
- Disk full, CPU stress on a node
- Expired certificate (in staging)

---

## 🛡️ Good habits

- **Get agreement first**: stakeholders, on-call and support know when experiments run.
- Run regular **game days** (e.g., monthly or quarterly), and rotate who leads them.
- Automate proven experiments in CI/CD or schedules, so resilience doesn't quietly regress.
- Treat every finding like an incident: a ticket, an owner, a fix.

---

### 🔗 Related
- [The app runs in multiple AZs, yet one AZ failure caused an outage](../aws/12-multi-az-still-down.md)
- [Disaster recovery: choosing a strategy](../aws/20-disaster-recovery-strategy.md)
