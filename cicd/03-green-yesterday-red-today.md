# Pipeline was green yesterday, red today — with no code change

> **Level:** Intermediate · **Topic:** CI/CD troubleshooting

---

## 🧩 Scenario

> Yesterday the pipeline passed. Today it fails on the **same commit**, with no code changes. Re-running it sometimes works, sometimes doesn't. Where do you start?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Floating version** | A version range like `^1.2.0` or a tag like `latest` that can point to something **newer** tomorrow. |
| **Lock file** | `package-lock.json`, `poetry.lock`, `go.sum`: records **exact** dependency versions so every build is identical. |
| **Pinning** | Fixing a dependency to one exact version (or commit SHA). |
| **Flaky test** | A test that sometimes passes and sometimes fails without any code change. |
| **Runner image** | The operating system and tools pre-installed on the CI machine (e.g., `ubuntu-latest`). |

> 💡 If the code didn't change, **something around the code did**. Your job is to find what.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Compare a good run with a bad run

Open the last green run and the first red run side by side. Compare:
- The **exact error** and the step where it fails.
- **Tool versions** printed in the logs (Node, Java, Terraform, Docker).
- The **runner image version** (GitHub Actions prints it at the top of each job).
- **Dependency versions** that were downloaded.

### Step 2 — Go through the usual suspects

| Suspect | How to spot it | Fix |
|---|---|---|
| **Dependency got a new version** | `npm install` / `pip install` pulled a newer package; errors in third-party code | Commit and use the lock file (`npm ci`, `pip install -r requirements.txt` with pinned versions) |
| **Base image `latest` changed** | `FROM python:latest` pulled a new major version | Pin `FROM python:3.12.4-slim` (or by digest) |
| **CI runner image updated** | `ubuntu-latest` moved to a new Ubuntu; a tool version changed | Pin the runner (`ubuntu-24.04`) and install the tools you need explicitly |
| **Unpinned CI action/plugin** | `uses: some/action@v2` or `@main` changed behaviour | Pin to a **commit SHA**; pin Jenkins plugin versions |
| **Expired credentials or certificates** | `401 Unauthorized`, `certificate has expired` | Rotate them; better, use short-lived OIDC credentials |
| **External service down / rate-limited** | Timeouts, `429 Too Many Requests`, Docker Hub `toomanyrequests` | Retry with backoff; mirror dependencies in your own registry |
| **Disk full on the agent** | `No space left on device` | Clean workspaces and images; use ephemeral runners |
| **Date/time-based test** | Fails only on certain days (month end, leap year, time zone) | Don't use the real clock in tests; inject a fixed date |
| **Flaky test** | Different tests fail on each run | Quarantine and fix it (see below) |

### Step 3 — Reproduce locally with the same versions

Run the failing step in the **same container image** the pipeline uses:

```bash
docker run --rm -it -v "$PWD":/src -w /src node:20.15.0 bash -c "npm ci && npm test"
```

If it fails locally too, it's not the runner, it's the dependencies or the code.

### Step 4 — Handle flaky tests properly

- **Don't** just retry the whole pipeline until it's green. That hides real bugs.
- **Quarantine** the flaky test (move it to a non-blocking job) with an owner and a deadline.
- Common root causes: tests depending on **each other's data**, on **order**, on **timing** (`sleep`), or on **real network services**.

---

## ✅ Example

The error log shows:

```
TypeError: Cannot read properties of undefined (reading 'parse')
    at node_modules/some-lib/dist/index.js:42
```

`package.json` has `"some-lib": "^3.1.0"`, and version `3.2.0` was released overnight with a bug. There's no lock file in the repo.

✅ Fix: pin `"some-lib": "3.1.4"`, commit `package-lock.json`, and use `npm ci` in the pipeline.

---

## 🛡️ Prevention

- **Pin everything:** dependencies (lock files), base images, runner images, CI actions (by SHA), tool versions.
- Use **Renovate** or **Dependabot** to update versions **on purpose**, through pull requests that run the full pipeline.
- Use **ephemeral runners** (a fresh machine per job), so leftover state can't break builds.
- Track flaky-test rates and fix the worst offenders regularly.

---

### 🔗 Related
- [The CI/CD pipeline takes 45 minutes](02-slow-pipeline.md)
- [Cloud credentials in a pipeline (OIDC)](05-cloud-credentials-oidc.md)
