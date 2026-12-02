# Lambda functions time out or get throttled

> **Level:** Intermediate · **Topic:** AWS serverless

---

## 🧩 Scenario

> An order-processing Lambda (triggered by SQS and API Gateway) started failing during busy periods. CloudWatch shows `Task timed out after 30.00 seconds`, and API users get `429 Too Many Requests`/`502` errors. How do you troubleshoot it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Timeout** | Maximum time one invocation may run (up to 15 minutes). When it's reached, Lambda stops the function. |
| **Concurrency** | How many copies of the function run **at the same time**. There's an **account limit per region** (default 1,000). |
| **Throttling** | Lambda refuses new invocations because the concurrency limit is reached. |
| **Reserved concurrency** | A guaranteed (and maximum) concurrency for one function. |
| **Cold start** | Extra startup time when Lambda creates a new execution environment. |
| **Visibility timeout (SQS)** | How long a message is hidden after a consumer picks it up. |

---

## 🛠️ Part 1 — Timeouts

### Step 1 — Look at the duration pattern

CloudWatch → function metrics → **Duration** (p50, p99, max) and **Errors**.

| Pattern | Meaning |
|---|---|
| Normally fast, sometimes hits the timeout | Waiting on something slow (DB, external API, a lock) |
| Always slow | The function does too much, or has too little memory/CPU |
| Slow only on the first call | Cold starts |

### Step 2 — Find where the time goes

- Turn on **AWS X-Ray** tracing (or OpenTelemetry). It shows time per downstream call.
- Add timing logs around external calls.

Common causes:

| Cause | Fix |
|---|---|
| Slow downstream (DB, API) without its own timeout | Set **client timeouts** shorter than the Lambda timeout; add retries with backoff |
| Too little memory | Lambda gives **CPU in proportion to memory**: 128 MB is very slow. Try 512–1024 MB (often **cheaper** overall because it runs faster). Use **AWS Lambda Power Tuning** to find the best value |
| New DB connection per invocation | Create clients **outside** the handler so they're reused; use **RDS Proxy** |
| Too much work in one invocation | Split the work (Step Functions, smaller batches) |
| Lambda in a VPC with no route to the internet/AWS APIs | Calls hang until timeout. Add a NAT gateway or **VPC endpoints** |

---

## 🛠️ Part 2 — Throttling

### Step 1 — Confirm it

CloudWatch metrics: **Throttles** > 0 and **ConcurrentExecutions** hitting a ceiling.

```bash
aws lambda get-account-settings --query 'AccountLimit.ConcurrentExecutions'
aws lambda get-function-concurrency --function-name order-processor
```

### Step 2 — Find the cause

| Cause | Fix |
|---|---|
| **Account limit** reached (all functions together) | Request a **quota increase**; reserve concurrency for critical functions |
| **Reserved concurrency** set too low on this function | Raise it |
| **Another function** uses up the shared pool | Give critical functions **reserved concurrency** so others can't starve them |
| Huge burst | Smooth it: put **SQS** in front, let Lambda consume at a controlled rate |

> 💡 **Concurrency maths:** concurrency ≈ requests per second × average duration (seconds). 200 req/s × 2 s = **400** concurrent executions. Making the function **faster** also reduces concurrency.

---

## 🛠️ Part 3 — SQS-triggered Lambdas

| Setting | Recommendation |
|---|---|
| **Visibility timeout** | At least **6× the function timeout**, so messages aren't processed twice while still running |
| **Batch size / batching window** | Tune for throughput vs latency |
| **Dead-letter queue (DLQ)** + `maxReceiveCount` | Failing messages move aside instead of retrying forever |
| **Partial batch responses** (`ReportBatchItemFailures`) | Only the failed messages are retried, not the whole batch |
| **Maximum concurrency** (on the event source mapping) | Protects the downstream database from too many parallel consumers |

---

## 🛠️ Part 4 — Cold starts (if latency matters)

- More memory, smaller deployment packages, fewer heavy libraries.
- **Provisioned concurrency** keeps environments warm (costs extra).
- **SnapStart** (Java, Python, .NET) restores from a snapshot for much faster starts.

---

## 🛡️ Prevention

- Alarms on **Errors**, **Throttles**, **Duration p99** (close to the timeout) and **DLQ message count**.
- Load test with realistic traffic.
- Make processing **idempotent** (safe to run twice), because retries will happen.

---

### 🔗 Related
- [RDS database at 95% CPU and "too many connections"](07-rds-high-cpu-connections.md)
- [Private instances need internet access](06-private-subnet-internet-access.md)
