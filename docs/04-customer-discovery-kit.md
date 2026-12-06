# Phase 1B — Customer discovery execution kit

**Status:** Ready for field use; no interviews or observations have been conducted.  
**Purpose:** Learn from real work before committing to an MVP specification. The kit is designed for one Maharashtra mill first and should be adapted to that site's terms and rules.

## Entry criteria and guardrails

Before scheduling: identify the mill and sponsor; obtain permission for each interview and any site visit; follow site safety instructions; clarify whether notes may identify the mill/person; and agree what information must not be recorded. Do not photograph, copy, upload, or process plant/customer records without explicit authorization. Do not solicit restricted ERP exports, personal data, process-sensitive values, or safety/security details. A participant may skip any question or stop at any time.

Explain: “We are exploring whether a small software tool could improve selected mill workflows. We are not representing that a product exists or that it will replace your ERP. We want to understand what happens today. We will not record names or share identifiable comments without your permission.” Ask separately before recording audio, taking photos, or quoting. Default to written notes without identifiers.

## Sample plan

Target 8–12 conversations at one mill, reaching these perspectives. This is a target, not a completed sample.

| Perspective | Suggested participants | Main learning goal |
|---|---|---|
| Frontline production | Operator, shift supervisor, production engineer | Real entry, handover, exception, timing, terminology and device constraints |
| Maintenance | Engineer, technician, planner | Breakdown lifecycle, assignment, downtime definition, work closure and spare dependencies |
| Department leadership | Production/engineering head, GM/operations lead | Decisions, report latency, escalation, measurable operational impact |
| IT and systems | Mill IT/ERP owner; incumbent vendor only if mill authorizes | System of record, exports/APIs, hosting/security requirements, duplicate-entry risk |
| Adjacent function | Stores, laboratory/quality, co-generation where relevant | Cross-department dependencies and definition/source boundaries |
| Commercial decision | Buyer, finance/procurement or board/committee representative as applicable | Budget, approvals, procurement path, pilot requirements and buying criteria |

Interview people with different levels of authority and tenure. Seek at least two observed shift handovers and one breakdown-to-closure lifecycle only if permitted and operationally safe. Avoid collecting a convenience sample solely from management.

## Interview runbook (35–50 minutes)

1. **Context (5 min):** role, responsibilities, season/shift context, systems and artifacts used. No confidential values required.
2. **Recent event walkthrough (15–20 min):** ask for the most recent concrete instance; reconstruct steps, actors, handoffs, timestamps, decisions, exceptions and evidence. Prefer “show me the blank/redacted form or describe its fields” over hypothetical feature discussion.
3. **Frequency and consequence (5–10 min):** how often, time spent, delay/rework, what decision was affected, how the impact is measured, and who bears it. Separate estimates from measured records.
4. **Current tools and constraints (5–10 min):** paper, ERP, messaging, calls, spreadsheets; system of record; network/device/language/access restrictions; approval and correction rules.
5. **Buying and pilot (5 min, leadership/IT only):** sponsor, budget line, approval path, security review, season calendar, integration permission, success evidence, support expectations.
6. **Close (2 min):** ask what was missed, who else sees the workflow, whether follow-up is welcome, and confirm note/quote permissions.

### Core questions

- Walk me through the last shift handover. What was written or said, by whom, where, and what needed acknowledgement?
- Tell me about the most recent breakdown. How was it reported, assigned, worked, and closed? Which times/statuses are reliable and who can correct them?
- Which report did you last have to chase, rebuild, or correct? How long did it take and who needed it?
- What happens when the network, power, or a shared device is unavailable?
- Which information is duplicated across books, ERP, spreadsheets, calls, or messages? Which one is authoritative?
- What is the cost of a missed or delayed action? Is that measured or an estimate? What evidence could establish a baseline?
- Which current system/vendor handles this today? Which functions are used in practice? What is hard to change?
- What would make a new tool unacceptable: safety, security, privacy, extra entry, language, device, workflow, or reporting concerns?
- If one narrow workflow were piloted, who would approve it, who would use it, what permissions would be needed, and what result would justify continuing?

### Role-specific prompts

- **Operator/supervisor:** entry timing, shift boundaries, units, corrections, late/missing readings, gloves/PPE, shared devices, Marathi/Hindi/English labels, offline behavior.
- **Maintenance:** asset naming, failure codes, triage, assignment, permit/isolation boundary (do not capture procedure details unless explicitly approved), return-to-service authority, recurrence, downtime start/end definition, spares.
- **Department head/GM:** decisions and cadence, freshness requirements, escalation path, accepted report format, missing-data tolerance, cross-department visibility, ROI evidence.
- **IT/ERP owner:** system of record and owners, approved read-only interface/export, vendor permission, network segmentation, identity, hosting, backups, audit, data retention, security review, support model.
- **Stores/lab/energy:** request/issue or sample/result dependencies, approved master data, source timestamps, units and sign-off; do not infer an operational metric from a lab figure.
- **Buyer/procurement:** authority and thresholds, calendar, contracting/security checklist, vendor onboarding, pilot-to-contract route, budget owner, implementation and support expectations.

## Observation protocol

Observe without interrupting hazardous or time-critical work; obey site escort and PPE requirements. At each step note the role (not name by default), action, artifact/system, approximate time relative to event, handoff, wait/rework, exception, and confidence. Do not photograph screens, logbooks, control panels, or people unless separately authorized. Do not access or touch industrial systems. Ask what a step means after work is safe. Record only enough detail to understand the workflow; do not copy sensitive operational numbers by default.

## Interview note template

Copy one block per conversation. Keep the mill/person unnamed unless consent permits identification.

```text
Session ID:
Date / duration:
Mill context (only approved details):
Participant role / tenure band (no name by default):
Consent: notes [ ] anonymous [ ] quote [ ] recording [ ] photos [ ]
Interviewer:

Workflow / recent event:
Trigger and desired outcome:
Steps / actors / handoffs:
Tools and artifacts (system of record?):
Times, waits, re-entry, corrections:
Exceptions and failure modes:
Frequency (measured / estimate / unknown):
Consequences (measured / estimate / unknown):
Current workaround:
Device / network / language / safety constraints:
Data owner and access boundary:
Buyer / approval / procurement evidence (if applicable):
Participant's exact terms (quote only if authorized):

Evidence classification: observed / participant report / estimate / interpretation
Hypotheses supported:
Hypotheses contradicted:
Open questions / follow-up:
Researcher interpretation (kept separate from evidence):
```

## Hypothesis ledger and decision rules

For each candidate workflow (production report, breakdown/maintenance, handover), record evidence by role and confidence. One enthusiastic executive is insufficient evidence of frontline usability; one anecdote is not frequency data.

| Hypothesis | Evidence to collect | Disconfirming evidence |
|---|---|---|
| H1: Users regularly lose time or miss action because handover/reporting is fragmented | Observe handovers; compare artifact timestamps and follow-up behavior with permission; ask multiple roles for recent examples | Existing workflow is timely, complete, acknowledged and low effort; no meaningful consequence |
| H2: Breakdown tracking needs faster assignment/status visibility | Follow real request through closure; identify current owner, timestamps and delays | Current CMMS/ERP is adopted, reliable, and exposes required status to all relevant roles |
| H3: Mobile/offline capture improves usability | Test device/network conditions and worker constraints; prototype with users only after discovery | Personal/mobile devices prohibited, offline queue unsafe, or desktop/paper works better |
| H4: Complementary integration is feasible | IT owner confirms approved interface, data owner, access, reconciliation and vendor consent path | No authorized interface or data owners reject parallel system |
| H5: A buyer will fund the proposed outcome | Buyer identifies budget, approval process, procurement timing and evidence threshold | No budget/authority or procurement cycle incompatible with pilot economics |

**Advance to Phase 2** only when at least one workflow has repeated evidence across affected user roles, a named sponsor and pilot buyer are identified, baseline measures can be collected, the data/system-of-record boundary is documented, and IT/security confirms a plausible authorized path. Otherwise revise the wedge, seek another mill, or stop. Log contradictory evidence; do not average it away.

## Pilot measurement plan (agree before pilot)

Select no more than a small set of outcomes with the mill and define numerator, denominator, event timestamps, exclusions, source, and owner before collecting baseline. Candidate measures: time from shift end to complete report; required field completion rate; handover acknowledgement within agreed window; breakdown report-to-acknowledgement or assignment time; duplicate entry minutes per role; correction rate; weekly active use among eligible users. Capture operational value only with an agreed method. No targets or savings are set here.

## Discovery tracker

| Session ID | Role group | Scheduled/completed | Consent checked | Workflow(s) covered | Artifacts/observations | Evidence confidence | Follow-up |
|---|---|---|---|---|---|---|---|
| — | — | Not scheduled | — | — | No customer validation yet | — | Founder/contact to facilitate access |

## Next action requiring founder context

Use the industry contact to identify one candidate mill and sponsor, then request permission for the interviews/observations above. Before any site visit, share the short purpose and data-handling explanation, ask what safety and confidentiality rules apply, and accept the mill's restrictions. Until access is arranged, P1-B is prepared but not executed; Phase 2 should not treat the hypotheses as validated.
