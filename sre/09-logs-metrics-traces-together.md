# Using logs, metrics and traces together to find a problem

> **Level:** Beginner → Intermediate · **Topic:** Observability

---

## 🧩 Scenario

> Your company has **Prometheus/Grafana** for metrics, **ELK/Loki** for logs and **Jaeger/Tempo** for traces. During incidents, engineers jump between three tools and still take an hour to find the cause. How should these three signals work **together**?

---

## 📖 Key terms

| Signal | What it is | Answers | Example |
|---|---|---|---|
| **Metrics** | Numbers over time, aggregated | **Is** something wrong? How bad? | Error rate 8%, p99 latency 2.4s |
| **Traces** | The path of **one request** through all services, with timings | **Where** is it slow or failing? | `payments-api` call took 2.1s |
| **Logs** | Detailed text events | **Why** did it fail? | `Timeout acquiring DB connection from pool` |
| **Trace ID** | A unique ID for one request, passed between services | Links all three together | `4bf92f3577b34da6a3ce929d0e0e4736` |
| **OpenTelemetry (OTel)** | The open standard for generating metrics, logs and traces | One way to instrument everything | |

---

## 🧭 The investigation flow

```
1. METRICS  → alert: checkout error rate jumped to 8% at 10:42
                 ↓ (click an exemplar on the latency graph)
2. TRACES   → a slow request: checkout → payments-api (2.1s) → postgres (2.0s)
                 ↓ (jump to logs for this trace ID)
3. LOGS     → payments-api: "Timeout acquiring DB connection from pool (max=10)"
                 ↓
   Root cause: connection pool exhausted in payments-api
```

From alert to cause in minutes, **if the signals are connected**.

---

## 🛠️ How to connect them

### Step 1 — Instrument services with OpenTelemetry

Auto-instrumentation exists for most languages (Java agent, Python, Node.js, .NET, Go libraries). It creates traces for incoming/outgoing HTTP, DB and queue calls, and **propagates the trace ID** in headers (`traceparent`).

```bash
# Java example: no code changes needed
java -javaagent:opentelemetry-javaagent.jar \
     -Dotel.service.name=payments-api \
     -Dotel.exporter.otlp.endpoint=http://otel-collector:4317 \
     -jar app.jar
```

### Step 2 — Put the trace ID in every log line

Use **structured (JSON) logs** that include the trace ID:

```json
{"time":"2026-12-03T10:42:13Z","level":"ERROR","service":"payments-api",
 "trace_id":"4bf92f3577b34da6a3ce929d0e0e4736",
 "msg":"Timeout acquiring DB connection from pool","pool_max":10}
```

Most OTel log integrations add `trace_id` and `span_id` automatically.

### Step 3 — Link metrics to traces with exemplars

**Exemplars** attach a sample trace ID to a metric data point. In Grafana, you click a spike on the latency graph and jump straight to an example **trace** from that moment.

### Step 4 — Configure the links in your tools

In Grafana: data source settings for **Tempo → Loki** ("logs for this trace") and **Loki → Tempo** ("trace for this log line", using a derived field on `trace_id`). Other platforms (Datadog, New Relic, Elastic, Dynatrace) do this out of the box when the trace ID is present.

### Step 5 — Use consistent labels everywhere

The same `service.name`, `environment` and `version` attributes on metrics, logs and traces make filtering and correlation easy.

---

## ⚖️ What to use each signal for

| Do | Don't |
|---|---|
| Alert on **metrics** (cheap, reliable) | Alert on individual log lines for everything |
| Put IDs (user, order, request) in **logs and traces** | Put high-cardinality IDs in metric **labels** |
| **Sample** traces in high-traffic systems (keep all errors and slow ones) | Store 100% of traces for every request at large scale |
| Keep logs **structured** | Free-text logs that need complex regex parsing |

---

## 🛡️ Good habits

- One **OpenTelemetry Collector** pipeline for all signals (easier to route to any backend).
- Dashboards per service built on the **golden signals** (latency, traffic, errors, saturation), with links to traces and logs.
- Practise: in a game day, time how long it takes to go from alert to root cause.

---

### 🔗 Related
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
- [Prometheus keeps running out of memory](08-prometheus-out-of-memory.md)
