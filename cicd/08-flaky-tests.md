# Flaky tests block every merge

> **Level:** Intermediate · **Topic:** CI/CD quality

---

## 🧩 Scenario

> Pull requests fail randomly. Developers click "re-run" two or three times until the pipeline turns green. Trust in the tests is gone, and real bugs are slipping through because "it's probably just flaky". How do you fix this?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Flaky test** | A test that sometimes passes and sometimes fails **without any code change**. |
| **Quarantine** | Move a flaky test out of the blocking pipeline into a separate, non-blocking job until it's fixed. |
| **Test isolation** | Each test sets up and cleans up its own data, so tests don't affect each other. |
| **Deterministic** | Same input → same result, every time. |

---

## 🛠️ Step-by-step

### Step 1 — Measure which tests are flaky

You can't fix what you can't see. Options:
- CI analytics (GitHub Actions test reports, GitLab's unit test reports, Jenkins JUnit trends, BuildPulse, Datadog CI).
- A nightly job that runs the suite **10 times** and reports tests that didn't pass every time.

```bash
# Example: run a Jest suite 10 times and collect failures
for i in $(seq 1 10); do npx jest --ci --json --outputFile=run-$i.json || true; done
```

Make a list: test name, failure rate, last failure, owner.

### Step 2 — Quarantine the worst offenders (with an owner and a deadline)

```js
// Jest example: skip in the blocking run, keep running in a separate job
const maybe = process.env.RUN_QUARANTINED ? test : test.skip;
maybe('payment webhook retries on timeout', async () => { ... });
```

```yaml
quarantined-tests:
  runs-on: ubuntu-latest
  continue-on-error: true          # never blocks merges
  steps:
    - run: RUN_QUARANTINED=1 npx jest --testNamePattern="payment webhook"
```

Create a ticket for each quarantined test. Quarantine is **temporary**, not a place to hide tests forever.

### Step 3 — Find and fix the root cause

| Common cause | Example | Fix |
|---|---|---|
| **Timing / `sleep`** | `sleep(2)` then assert, but it sometimes takes 3s | Wait for a **condition** (poll until ready, with a timeout) |
| **Shared state between tests** | Test B depends on data created by test A | Each test creates and cleans its own data |
| **Test order** | Passes alone, fails when run with others | Run tests in random order locally to expose it |
| **Real clock / time zone** | Fails at midnight or month end | Inject a fixed clock |
| **Real network / external services** | Calls a real third-party API | Mock it, or use a local fake (WireMock, Testcontainers) |
| **Randomness** | Random data occasionally hits an edge case | Use a fixed seed; log the seed when it fails |
| **Concurrency** | Parallel tests use the same DB rows/ports | Unique names/ports per test, separate schemas |
| **UI tests** | Clicking before the element is ready | Use the framework's auto-wait (Playwright), stable selectors (`data-testid`) |

### Step 4 — Limit automatic retries

Some frameworks support retries (`jest.retryTimes`, Playwright `retries`). They're OK **as a short-term measure**, but:
- **report** every retry, so flakiness stays visible,
- never retry the **whole pipeline** blindly.

---

## 🛡️ Prevention

- Track the **flaky-test rate** as a team metric, and review it every sprint.
- New tests must pass **many times in a row** (e.g., run them 20× in CI) before merging.
- Use **Testcontainers** or ephemeral environments so tests get clean, real dependencies.
- Code review guideline: no `sleep()` in tests.

---

### 🔗 Related
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
- [The CI/CD pipeline takes 45 minutes](02-slow-pipeline.md)
