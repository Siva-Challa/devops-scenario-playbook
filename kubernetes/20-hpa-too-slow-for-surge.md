# HPA can't scale fast enough for a sudden traffic surge

> **Level:** Advanced · **Topic:** Kubernetes autoscaling

---

## 🧩 Scenario

> A marketing push sends traffic from 1,000 to 15,000 requests per second within two minutes. The HPA **does** scale, but new pods only become ready after 5–6 minutes. By then users have already seen errors. How do you make scaling faster?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Scaling chain** | All the steps between "traffic went up" and "a new pod serves traffic". |
| **Node provisioning** | Starting a new VM when there's no room for new pods. Often the slowest step. |
| **Overprovisioning / headroom** | Keeping spare capacity ready **before** it's needed. |
| **KEDA** | Kubernetes Event-Driven Autoscaling: scales on external signals like queue length or request rate. |
| **Karpenter** | A fast node autoscaler (AWS, also Azure) that picks and launches the right instances quickly. |

---

## 🧠 Where the time goes

```
Traffic spike
 → metrics collected (15–60s)
 → HPA calculates (every 15s, plus its scale-up policy limits)
 → new pods created → no room → Pending
 → node autoscaler launches a VM (1–4 min)
 → VM joins the cluster
 → image pulled (30s–2min for big images)
 → app starts + warms up (JVM, caches: 30s–2min)
 → readiness passes → finally serving
 ≈ 4–7 minutes
```

To be faster, **shorten each step**, or **start scaling before** the spike.

---

## 🛠️ Step-by-step improvements

### 1. Scale up aggressively, scale down slowly

```yaml
behavior:
  scaleUp:
    stabilizationWindowSeconds: 0
    policies:
      - type: Percent
        value: 200          # allow tripling every 15s
        periodSeconds: 15
      - type: Pods
        value: 20
        periodSeconds: 15
    selectPolicy: Max
  scaleDown:
    stabilizationWindowSeconds: 600
```

### 2. Scale on a leading signal, not CPU

CPU rises **after** requests have already piled up. Requests per second or queue length react earlier. With **KEDA** (Prometheus trigger):

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: web
spec:
  scaleTargetRef:
    name: web
  minReplicaCount: 10
  maxReplicaCount: 200
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://prometheus.monitoring:9090
        query: sum(rate(http_requests_total{app="web"}[1m]))
        threshold: "100"      # 1 pod per 100 req/s
```

### 3. Keep spare node capacity (overprovisioning)

Run low-priority **"placeholder" pods** that reserve space. When real pods need room, they **preempt** the placeholders instantly, and the autoscaler adds nodes for the placeholders in the background.

```yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: overprovisioning
value: -10
globalDefault: false
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: capacity-reservation
spec:
  replicas: 5
  selector:
    matchLabels: { app: capacity-reservation }
  template:
    metadata:
      labels: { app: capacity-reservation }
    spec:
      priorityClassName: overprovisioning
      containers:
        - name: pause
          image: registry.k8s.io/pause:3.9
          resources:
            requests: { cpu: "2", memory: "4Gi" }
```

### 4. Faster nodes

Use **Karpenter** (or a well-tuned Cluster Autoscaler), and pre-built node images with common images already cached.

### 5. Faster pods

- **Smaller images**, with images pre-pulled on nodes.
- **Faster startup**: lazy initialisation, JVM tuning (or CRaC/native images), warm caches in the background.
- Accurate **startup and readiness probes**, so pods get traffic as soon as they can really serve it.

### 6. Scale **before** known events

If you know about the event (sale, launch, TV ad):

```bash
kubectl patch hpa web -p '{"spec":{"minReplicas":60}}'
```

Or schedule it (KEDA **cron** trigger, or a CronJob that raises `minReplicas` an hour before).

### 7. Protect the system while it scales

**Rate limiting** and **load shedding** at the edge, so the existing pods aren't overwhelmed during the few minutes it takes to scale.

---

## 🛡️ Prevention

- **Load test** with a realistic spike shape (sudden, not gradual) and measure the time to scale.
- Track **"time from spike to ready pods"** as a metric.
- Agree with marketing/product to be told about big campaigns in advance.

---

### 🔗 Related
- [HPA isn't scaling during high traffic](09-hpa-not-scaling.md)
- [HPA vs VPA vs Cluster Autoscaler](21-hpa-vpa-cluster-autoscaler.md)
