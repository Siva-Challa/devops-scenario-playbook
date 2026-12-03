# A third-party service (payment provider) is failing

> **Level:** Intermediate · **Topic:** SRE / resilience

---

## 🧩 Scenario

> Your checkout depends on an external **payment provider API**. Today it's slow and returns errors 30% of the time. Your checkout pages hang, threads pile up, and even pages that **don't** need payments become slow. You can't fix the provider. What do you do now, and how do you design for this?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Timeout** | Stop waiting after a set time. Without one, your threads can wait forever. |
| **Retry with backoff + jitter** | Try again after increasing, slightly random delays, so you don't hammer a struggling service. |
| **Circuit breaker** | After many failures, stop calling the service for a while and **fail fast**; try again later. |
| **Bulkhead** | Separate resource pools per dependency, so one slow dependency can't use up **all** your threads/connections. |
| **Graceful degradation / fallback** | Offer a reduced but working experience when a dependency fails. |
| **Idempotency key** | A unique key per payment, so retrying never charges a customer twice. |

---

## 🛠️ Right now (during the incident)

### Step 1 — Confirm it's the provider

- Your metrics: error rate and latency **per dependency** (payment API calls specifically).
- The provider's **status page** and support channel.
- Traces showing time spent in the payment call.

### Step 2 — Protect the rest of your system

| Action | Why |
|---|---|
| **Lower the timeout** for payment calls (e.g., 30s → 3s) via config/feature flag | Threads stop piling up |
| **Reduce retries** | Retries multiply load on a struggling provider |
| **Open the circuit / turn off** the payment feature path if failure is total | Fail fast with a clear message instead of hanging |
| **Switch to a backup provider** (if you have one) | Keep taking payments |
| **Queue payments** for later processing (if the business allows) | Accept the order now, charge when the provider recovers |

### Step 3 — Communicate

Status page: *"Some payments are failing due to an issue with our payment provider. We're working on it."* Tell support what to say to customers.

---

## 🧱 Design for next time

### 1. Timeouts on every external call

```python
response = requests.post(PAYMENT_URL, json=payload, timeout=(2, 5))  # connect, read
```

### 2. Retries done safely

- Only retry **idempotent** operations, or use an **idempotency key** (most payment APIs support it):

```http
POST /v1/charges
Idempotency-Key: order-58213-attempt
```

- Exponential backoff + jitter, and a small maximum (e.g., 2 retries).

### 3. Circuit breaker

```
CLOSED (normal) ──too many failures──► OPEN (fail fast for 30s)
     ▲                                      │
     └──success── HALF-OPEN (try a few) ◄────┘
```

Libraries: **Resilience4j** (Java), **Polly** (.NET), **opossum** (Node.js), or service mesh outlier detection.

### 4. Bulkheads

A separate thread/connection pool for the payment client, so payment slowness **can't** block product pages, search or login.

### 5. Fallbacks and degradation

| Dependency fails | Fallback |
|---|---|
| Payment provider | Backup provider, or "order received, payment pending" |
| Recommendations service | Show popular items, or hide the section |
| Shipping-rate API | Show a standard rate |
| Currency rates | Use the last known rates (cached) |

### 6. Async where possible

Put work on a **queue** (SQS, Service Bus, Pub/Sub, Kafka) and process it with retries and a **dead-letter queue**, instead of making users wait for every external call.

---

## 🛡️ Prevention

- **Dashboards and alerts per external dependency** (error rate, latency).
- Know your providers' **SLAs**, rate limits and status pages; subscribe to their incident notifications.
- **Chaos test**: inject latency/errors into the payment client in staging and check the rest of the site stays fast.

---

### 🔗 Related
- [Many services start timing out at once](04-cascading-timeouts.md)
- [All dashboards are green, but users complain](02-dashboards-green-users-complain.md)
