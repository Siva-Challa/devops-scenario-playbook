# Making a risky change in the middle of an incident

> **Level:** Intermediate → Advanced · **Topic:** SRE / incident response

---

## 🧩 Scenario

> You're 40 minutes into a partial outage. An engineer proposes a fix: *"Let's increase the database connection limit and restart all app pods at once."* It might fix the problem, **or make it much worse**. How do you decide, and how do you apply such a change safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Blast radius** | How much breaks if the change goes wrong. |
| **Reversible change** | Can be undone quickly and completely. |
| **Incident commander (IC)** | The person coordinating the incident and approving risky actions. |
| **Canary change** | Apply the change to a small part first (one pod, one AZ, a small % of traffic). |
| **Mitigation vs fix** | A mitigation reduces impact now; a fix removes the cause. |

---

## 🛠️ Step-by-step

### Step 1 — Ask four questions before acting

| Question | Example answer |
|---|---|
| **What do we expect to happen?** | "Connection errors stop within 2 minutes." |
| **What could go wrong?** | "Restarting all pods at once = full outage for 3–5 min; DB may hit memory limits with more connections." |
| **Can we undo it? How fast?** | "Connection limit: yes, 1 minute. Restart: can't be undone." |
| **Can we try it on a smaller part first?** | "Yes: change one deployment / restart pods gradually." |

### Step 2 — Prefer the safest version of the change

| Risky version | Safer version |
|---|---|
| Restart **all** pods at once | `kubectl rollout restart` (rolling, respects PDBs), or restart **one** pod and observe |
| Change config **everywhere** | Change one service, one AZ or one region first |
| Big jump (10 → 500 connections) | Smaller step (10 → 30) and watch |
| Untested script | A known runbook command |

### Step 3 — Get a second pair of eyes

The **incident commander** approves risky actions. One person types, another **reads the command before Enter** (especially in production databases).

### Step 4 — Announce it, then do it

In the incident channel:

> *"10:52: Raising DB max_connections from 200 → 300 on prod-db (parameter group change, no restart). Expect connection errors to drop within 2 min. Rollback: revert the parameter. Watching: error rate, DB CPU/memory."*

This makes the timeline clear and lets others object in time.

### Step 5 — Watch the right metrics, with a time limit

Decide **in advance**: *"If errors don't drop within 5 minutes, or DB memory goes above 90%, we roll back."*

### Step 6 — Record it

Every change during the incident goes into the timeline (time, who, what, result). It's essential for the postmortem, and for putting the change into **code** afterwards (Git/Terraform), so it isn't lost or overwritten later.

---

## ⚖️ When is a risky change OK?

Sometimes the **current situation is already worse** than the risk (e.g., a full outage that's getting worse). Then a bold move can be justified, but it should be a **conscious decision** by the incident commander, stated out loud, not an engineer acting alone under pressure.

---

## 🛡️ Prepare before incidents happen

- **Runbooks** with tested commands for common mitigations (scale out, fail over, disable feature X, restart gradually).
- **Feature flags / kill switches** for risky features.
- Practise with **game days**, so the team is calm and fast in real incidents.

---

### 🔗 Related
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
- [Running a good postmortem](11-running-a-postmortem.md)
