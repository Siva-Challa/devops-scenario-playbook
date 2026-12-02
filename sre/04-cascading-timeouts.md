# Many services start timing out at once (cascading failure)

> **Level:** Advanced · **Topic:** SRE / resilience

---

## 🧩 Scenario

> Suddenly, **many microservices** start failing with timeout errors at the same time. Each team says *"our service looks fine, it's someone else's problem"*. How do you find the real cause, and how do you design services so one slow component doesn't take everything down?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Cascading failure** | One slow or failing service causes the services that call it to fail, and then *their* callers fail, and so on. |
| **Timeout** | How long a caller waits for an answer before giving up. |
| **Retry storm** | Every caller retries failed requests, multiplying the load on an already struggling service. |
| **Circuit breaker** | After too many failures, stop calling the broken service for a while and fail fast instead. |
| **Bulkhead** | Separate resource pools (threads, connections) per dependency, so one slow dependency can't use up everything. |

---

## 🧠 How a cascade happens

```
1. Database gets slow (e.g., a bad query)
2. payments-api waits on the DB → its threads fill up waiting
3. checkout calls payments-api → its threads fill up waiting too
4. Everything calling checkout times out
5. Everyone RETRIES → 3× more load on the slow database → it gets even slower 💥
```

Many services fail, but there's usually **one root** at the bottom.

---

## 🛠️ Step-by-step investigation

### Step 1 — Look for something shared

When many services fail together, suspect **shared dependencies** first:

| Shared dependency | Quick check |
|---|---|
| **Database / cache** | CPU, connections, slow queries, replication lag |
| **DNS** | Lookup failures/timeouts (see [DNS failures](../kubernetes/13-dns-intermittent-failures.md)) |
| **Auth / identity service** | Everything needs it to validate tokens |
| **Message broker** (Kafka, RabbitMQ) | Broker health, disk, consumer lag |
| **Network / NAT / egress** | NAT gateway limits, firewall changes |
| **Service mesh / ingress** | Control plane health, sidecar CPU limits |
| **Expired certificate** | TLS errors across many callers at once |

### Step 2 — Use traces to find the deepest slow call

Distributed tracing shows the **first** service in the chain that got slow:

```
web ─► checkout (timeout 5s)
          └─► payments (4.9s)
                 └─► postgres (4.8s)   ← root cause is down here
```

On a **service dependency map** (Grafana, Datadog, Kiali), look for the node **lowest in the graph** that's unhealthy.

### Step 3 — Check the timeline

Which service's latency went up **first**? The others followed. Line up the graphs and find the earliest change.

### Step 4 — Mitigate

- Fix or relieve the root (kill the runaway query, scale the DB, fail over).
- **Shed load**: rate-limit, disable non-critical features that call the struggling service.
- **Stop retry storms**: temporarily reduce retries or turn on circuit breakers.

---

## 🧱 Design to prevent cascades

### 1. Timeouts everywhere (and shorter than the caller's)

```
web timeout 5s > checkout timeout 3s > payments timeout 2s > DB timeout 1.5s
```

A call should **never wait forever**. Inner calls must time out **before** outer ones.

### 2. Retries with limits, backoff and jitter

```
retry 1 after 100ms (+ random jitter)
retry 2 after 300ms (+ jitter)
then give up
```

Only retry **safe** (idempotent) operations, and use a **retry budget** (e.g., retries are at most 10% of requests).

### 3. Circuit breakers

```
CLOSED (normal) ──too many failures──► OPEN (fail fast, don't call)
     ▲                                     │ after 30s
     └──── success ◄── HALF-OPEN (try a few calls) ◄┘
```

Libraries: Resilience4j (Java), Polly (.NET), or a service mesh (Istio outlier detection).

### 4. Bulkheads

Give each dependency its **own** connection pool or thread pool, so a slow `recommendations` service can't block `payments` calls.

### 5. Graceful degradation

If a non-critical dependency fails, **show something reasonable** instead of an error: hide recommendations, show cached prices, queue the email for later.

---

## 🛡️ Prevention

- **Load test** and run **chaos experiments** (inject latency into one dependency and watch what happens).
- Alert on **saturation** (thread pools, connection pools, queue depth), not only on errors.
- Review timeout and retry settings across services as part of design reviews.

---

### 🔗 Related
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
- [Intermittent DNS failures](../kubernetes/13-dns-intermittent-failures.md)
