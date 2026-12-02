# The CI/CD pipeline takes 45 minutes — make it faster

> **Level:** Intermediate · **Topic:** CI/CD optimisation

---

## 🧩 Scenario

> Developers wait **45 minutes** for the pipeline on every pull request. They batch up changes to avoid waiting, so releases get bigger and riskier. How do you bring it under 10 minutes without lowering quality?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Stage / job** | A step in the pipeline (build, unit test, scan, deploy). Jobs can run **one after another** or **in parallel**. |
| **Runner / agent** | The machine that runs the jobs. |
| **Cache** | Saved files (dependencies, build outputs) reused between runs, so they don't have to be downloaded or rebuilt. |
| **Artifact** | The output of a build (JAR, Docker image) passed to later stages. |
| **Test sharding** | Splitting a test suite into parts that run at the same time on different runners. |

---

## 🛠️ Step-by-step

### Step 1 — Measure before changing anything

Find out **where** the time goes. Most CI tools show the duration of each job.

| Stage | Duration |
|---|---|
| Checkout | 1 min |
| Install dependencies | 9 min ⚠️ |
| Build | 5 min |
| Unit tests | 6 min |
| Integration tests | 14 min ⚠️ |
| Docker build + push | 8 min ⚠️ |
| Security scans | 2 min |
| **Total (all one after another)** | **45 min** |

Now you know what to attack first.

### Step 2 — Cache dependencies

Downloading the same packages on every run is the most common waste.

**GitHub Actions example:**
```yaml
- uses: actions/setup-node@v4
  with:
    node-version: 20
    cache: npm          # caches ~/.npm, keyed on package-lock.json
- run: npm ci
```

**Maven:**
```yaml
- uses: actions/setup-java@v4
  with:
    distribution: temurin
    java-version: 21
    cache: maven
```

⏱️ Typical result: 9 min → 1–2 min.

### Step 3 — Run independent jobs in parallel

Lint, unit tests and security scans don't depend on each other:

```
Before:  lint → unit → scan → build → integration → docker      (one after another)

After:   ┌ lint ┐
         ├ unit ┼→ build → ┌ integration (4 shards) ┐ → deploy
         └ scan ┘          └ docker build           ┘
```

**GitHub Actions:** jobs run in parallel by default; use `needs:` only where there's a real dependency.

### Step 4 — Split slow test suites (sharding)

```yaml
integration-tests:
  strategy:
    matrix:
      shard: [1, 2, 3, 4]
  steps:
    - run: npx jest --shard=${{ matrix.shard }}/4
```

⏱️ 14 min ÷ 4 shards ≈ 4 min.

### Step 5 — Speed up Docker builds

- Order the Dockerfile so **dependencies are installed before the source code is copied** (cache-friendly).
- Use a **registry cache** so fresh CI runners can reuse layers:

```yaml
- uses: docker/build-push-action@v6
  with:
    push: true
    tags: myrepo/app:${{ github.sha }}
    cache-from: type=gha
    cache-to: type=gha,mode=max
```

See [Docker image is 2 GB and builds are slow](../docker/01-image-too-big-slow-builds.md).

### Step 6 — Only run what's needed

- **Path filters:** don't run the backend pipeline when only docs changed.

```yaml
on:
  pull_request:
    paths:
      - 'backend/**'
```

- **Monorepos:** build only the affected services (Nx, Turborepo, Bazel).
- Move very slow checks (full end-to-end tests, DAST scans) to **after merge** or **nightly**, and keep the PR pipeline fast.

### Step 7 — Check the runners

- Are jobs **waiting in a queue** for a free runner? Add more, or use autoscaling runners.
- Are the runners too small? A bigger machine can halve the build time for compile-heavy projects.

### Step 8 — Fix flaky tests

Retries and re-runs caused by **flaky tests** waste huge amounts of time. Track them, quarantine them, and fix them.

---

## 📊 Possible end result

| Stage | Before | After |
|---|---|---|
| Install dependencies | 9 min | 1 min (cache) |
| Lint + unit + scan | 8 min (sequential) | 6 min (parallel) |
| Integration tests | 14 min | 4 min (4 shards) |
| Docker build | 8 min | 2 min (layer cache) |
| **Total PR pipeline** | **45 min** | **~10 min** |

---

## 🛡️ Prevention

- Treat pipeline duration as a **metric**: chart it and alert when it grows.
- Set a team goal (e.g., *"PR pipeline under 10 minutes"*).
- Review the pipeline when adding new tests or tools.

---

### 🔗 Related
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
- [Build once, promote the same artifact](04-promote-same-artifact.md)
