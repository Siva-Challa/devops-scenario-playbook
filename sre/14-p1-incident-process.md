# Handling a P1 incident: process, priorities and communication

> **Level:** Beginner → Intermediate · **Topic:** Incident management (ITIL / SRE)

---

## 🧩 Scenario

> At 11 p.m. a **P1 (priority 1) incident** is raised: customers can't log in. You're on call. The SLA says P1s must be resolved within **4 hours**, with updates every 30 minutes. A user later says *"it works now"*, but your monitoring still shows errors. How do you handle the whole incident properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Incident** | An unplanned interruption or reduction in service quality. |
| **Priority** | Based on **impact** (how many users/how important) × **urgency** (how fast it must be fixed). |
| **Major incident** | A high-impact incident handled with a special process (bridge call, incident commander). |
| **Problem record** | Used to find and remove the **root cause** of one or more incidents (especially repeating ones). |
| **Emergency change** | A change needed urgently to restore service, approved through a fast-track process (e.g., ECAB). |
| **SLA** | The agreed response/resolution times for each priority. |

---

## 🧭 Setting the priority

| | **High urgency** | **Medium urgency** | **Low urgency** |
|---|---|---|---|
| **High impact** (many users / critical service) | **P1** | P2 | P3 |
| **Medium impact** | P2 | P3 | P4 |
| **Low impact** (one user / workaround exists) | P3 | P4 | P4 |

"Customers can't log in" = high impact, high urgency → **P1**.

---

## 🛠️ The first 15 minutes

1. **Acknowledge** the incident (stops escalation timers, shows someone owns it).
2. **Confirm the impact**: reproduce it, check dashboards. All users or some? Since when?
3. **Open the major incident process**: incident channel / bridge call; name an **incident commander** (IC) and a **communications lead**.
4. **First update** to stakeholders (and status page if customer-facing):

> *"23:12: We are investigating an issue preventing customers from logging in. Next update 23:45."*

5. **Ask "what changed?"**: deployments, config, certificates, identity provider, infrastructure.

## 🛠️ During the incident

- Focus on **restoring service** (rollback, failover, workaround) before finding the root cause.
- Raise an **emergency change** if a production change is needed, following the fast-track approval (don't skip it, just make it fast).
- **Updates at the agreed interval**, even if there's no news: *"Still investigating; identity provider ruled out; checking the session cache."*
- Keep a **timeline** of actions in the incident record.

### If the SLA is at risk (e.g., 20 minutes left)

- **Escalate early**: more experts, vendor support, management.
- Inform the customer **before** the breach, with the plan.
- Never close the incident just to meet the SLA.

---

## 🛠️ "The user says it's fixed, but monitoring disagrees"

Don't close the incident on either signal alone:

| Possibility | Check |
|---|---|
| User retried and hit a healthy server, but some servers are still broken | Error rate **per instance/region** |
| Only some user groups affected | Errors by region, browser, app version, account type |
| Monitoring measures something else, or is delayed | Check what the alert actually measures |
| Monitoring is right, user tested the wrong thing | Re-test the exact failing journey (synthetic test) |

Close only when **metrics are back to normal for a sustained period** (e.g., 30 minutes) **and** the key user journey is verified.

---

## 🛠️ After the incident

1. **Resolve** the incident with clear **resolution notes**: what happened, what fixed it, any workaround still in place.
2. **Postmortem** within a few days (blameless).
3. Open a **problem record** if the root cause isn't fully removed, or if this incident has happened before.
4. Turn the fix into a **knowledge article / runbook**, so the next on-call engineer is faster.

**Good resolution notes example:**

> *"Root cause: expired TLS certificate on the internal session-cache endpoint (auto-renewal failed due to a DNS validation error). Fix: renewed the certificate at 00:41, restarted the auth service. Users able to log in from 00:44. Follow-up: PRB0012345 to fix auto-renewal and add expiry monitoring."*

---

### 🔗 Related
- [Running a good postmortem](11-running-a-postmortem.md)
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
