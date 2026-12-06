# Phase 1A — Industry and competitor desk research

**As of:** 6 December 2026. Sources below are public; this is desk research, not customer validation. Public vendor pages document what vendors say they offer, not independent product verification.

## Evidence ledger

### Verified public facts

1. India's Department of Food & Public Distribution reports 534 operational sugar factories in the 2023–24 season, comprising 195 cooperative, 328 private, and 11 public (the total includes three standalone refineries). It describes typical crushing capacities as roughly 2,500–5,000 tonnes crushed per day, with some above 10,000. [DFPD Annual Report 2024–25, sugar section](https://dfpd.gov.in/WriteReadData/AnnualRecordUploadDocuments/b9c640b8-5889-4ffd-a62d-5b56c5d4f029_Food%20AR%202024-25%20English%20small%20size.pdf#page=74)
2. DFPD says the 2025–26 FRP is ₹355 per quintal at a basic recovery rate of 10.25%, with the policy's stated linked adjustments and floor. This shows that pricing is policy-sensitive and recovery terms are material. It does **not** define a mill's internal daily production or recovery accounting formula. [DFPD Directorate of Sugar & Edible Oils](https://dfpd.gov.in/directorate-of-sugar-and-edible-oils/en)
3. ICAR Indian Institute of Sugarcane Research researchers describe harvest-to-mill delay, transport delay, crushing capacity, sanitation, and cane quality as relevant to post-harvest loss. Their 2017 article reports deterioration after harvest and discusses 72-hour delay; figures in the article are research context, not a guaranteed savings claim or universal MillOS ROI. [ICAR, Post-harvest Handling of Sugarcane for High Sugar Recovery](https://epubs.icar.org.in/index.php/IndFarm/article/view/73631)
4. The DFPD annual report describes a sector with cooperative and private operators and a broad factory capacity range. This supports having configurable roles/operations as a design hypothesis; it does not prove that any particular workflow or software is desired.

### Public competitor/vendor claims (not independently verified)

| Vendor/product | Publicly advertised scope | Implication for MillOS discovery | Evidence |
|---|---|---|---|
| SugarX / Quantbit (ERPNext-based) | Cane fields/farmers, procurement, weighbridge, payments, harvest/transport, crushing, lab, inventory, distillery, HR, finance | Existing products may already span the factory lifecycle. Ask what is deployed, how workers use it, and what remains disconnected. | [SugarX](https://www.quantbit.io/solutions/sugar/sugar-erp), [product page](https://www.quantbit.io/products/sugarx) |
| Sugar Cube ERP | Cane procurement/payments, purchasing, cane pricing, inventory, assets, lab reporting, maintenance | Maintenance/lab workflows may already be covered in advertised suites. Compare actual workflow depth, mobile support, integration, offline behavior and adoption. | [Sugar Cube](https://sugarcubeerp.com/) |
| Huda's Technologies | Cane development/procurement through production; preventive and breakdown maintenance, spares and history | Breakdown management is not automatically a whitespace. Test whether assignment, response, shift transfer and closure are usable at the target mill. | [Huda's sugar ERP](https://hudastechnologies.com/erp-solutions/sugar-industry-erp.php) |
| Autosys Computers | Cane procurement, weighbridge, crushing, production stock, grower payments, accounts/inventory links | ERP breadth and local incumbent presence must be identified mill-by-mill. | [Autosys sugar ERP](https://autosyscomputers.com/erp.php?s=sugar) |
| ERPLax | Cane, weighment, production/recovery, by-products, distillery, quality, maintenance, labor, accounting | Broad module coverage is common in marketing. Verify implementation claims, references and support directly. | [ERPLax sugar/distillery ERP](https://erplax.com/sugar-distillery-erp-software) |

No public evidence reviewed provides reliable comparative pricing, independently audited implementation outcomes, market share, offline synchronization quality, accessibility, or user satisfaction. Do not infer these.

## Sugar-mill operating model to validate onsite

This is a discovery map, not a definitive process specification. The order and ownership vary by mill and integrated complex.

1. **Cane procurement and arrival:** grower/plot registration and supply planning, harvest/transport coordination, gate and weighbridge records, cane yard queues, quality sampling, farmer settlement. Often seasonal and policy-linked; ask which application is authoritative.
2. **Crushing and process:** cane preparation/milling, juice handling and clarification, evaporation, crystallization, centrifuging, sugar drying/packing, with molasses, bagasse, and press mud/by-products. Record boundaries, shift attribution, labs, units, and reconciliation as the mill defines them; do not introduce formulas as official figures.
3. **Utilities and co-generation:** boilers, steam/power, water and energy balances may be important operating areas. Tag names and values may come from existing DCS/SCADA/PLC, meters, or manual logs. MillOS should not command this equipment; read-only authorized integration is a separate scope.
4. **Reliability and stores:** asset hierarchy, work requests, breakdown classification, time lost, maintenance assignments, permits/isolation procedures, spares, preventive work. Do not encode safety procedures without mill review.
5. **Shift management:** production log, abnormal conditions, outstanding work, samples/results, handover, acknowledgement, escalation. Exact shift boundary and approval chain are site-configurable.
6. **Enterprise functions:** inventory, procurement, HR/payroll, accounts, quality, dispatch, and statutory reporting may belong to a current ERP. Integration requires written authority, data ownership, field mapping, and reconciliation.

## Differentiation hypotheses to test

- A small, fast, multilingual operational workflow may achieve better frontline adoption than module-heavy systems at some mills.
- Offline-first capture and transparent sync/conflict status may be valuable in process areas with poor connectivity or restricted devices.
- Cross-department handover and action ownership may reduce missed follow-up where information currently sits in paper books, calls, or isolated applications.
- Read-only imports and source/freshness visibility may add a shared operational view without forcing ERP replacement.
- Configurable, explicitly non-authoritative operational indicators may be more acceptable than imposing one vendor's recovery/production definitions.

These are hypotheses; competitors may already do some or all of them. Demonstrate against observed workflows and named alternatives before claiming differentiation.

## Initial customer and buying hypotheses

- **Provisional ICP:** a Maharashtra cooperative or private mill with an identifiable operational sponsor, recurring manual or fragmented shift/maintenance reporting, and willingness to run a limited workflow alongside its existing ERP. Mill size is not yet a qualification criterion; validate complexity and support burden across small and large sites.
- **Daily users:** operator, production supervisor, maintenance engineer/technician, shift lead, stores user, department head.
- **Champion:** production or engineering leader accountable for timely reports and action follow-up (hypothesis).
- **Economic buyer:** GM/CEO, mill management/board, or group operations/IT leadership depending on ownership and governance (must be mapped at the site).
- **Technical/security approver:** IT/ERP owner, group IT, or external ERP vendor; may veto connectivity or data hosting.
- **Procurement/legal approvers:** purchase/finance, board/committee for a cooperative, or group procurement/legal. Exact path unknown.
- **Blockers:** incumbent vendor, users facing duplicate entry, safety/security staff, network/device restrictions, and finance/procurement.

### Business model and pricing hypotheses (unpriced)

Test an annual per-factory subscription plus one-time, scoped onboarding/integration fees; an alternative is a paid, time-boxed pilot credited toward an annual contract. A per-seat price may discourage broad frontline use; a per-mill tier may better align with value but needs capacity/site complexity bands. Do not publish a price until interviews establish budget owner, procurement thresholds, implementation scope, support expectations, taxes, hosting cost, and renewal criteria. Unit economics remain unknown; do not invent CAC, gross margin, payback, or revenue forecasts.

## Preliminary business strategy (hypothesis)

Lead with an operational workflow and an evidence-based pilot, then expand only where data ownership, integration and user adoption are proven. Offer a configuration and deployment service that respects the incumbent ERP's system-of-record boundaries. Position around measured reduction in reporting delay/rework and improved action visibility only after baseline comparison. A likely go-to-market sequence is founder-led discovery through the industry contact, a single-mill co-design, a controlled seasonal pilot, then referrals/industry associations and regional implementation partners if support economics hold. These are proposed tactics, not executed partnerships or validated channel access.

Risks to this plan include seasonal buying windows, long procurement/security review, mill-specific customization, dependence on incumbent ERP vendors, support/onboarding load, and a pilot that cannot measure incremental value. The first pilot should prove a narrow operational outcome and deployment repeatability, not maximize module count.

## Customer discovery and pilot validation plan (P1-B)

### Interview sample and method

Start with one accessible Maharashtra mill; seek 8–12 interviews across at least production supervisor/operator, department head/GM, maintenance engineer/technician, IT/ERP owner, stores and (where relevant) co-generation/quality. Include at least one budget/procurement decision maker. This is a discovery target, not a claim that interviews have happened. Observe two handovers and one breakdown/work-order lifecycle if access and safety rules permit.

Use retrospective, artifact-led questions; avoid pitching or asking only whether an idea sounds useful:

- “Walk me through the last shift change. What did you record, where, and who had to act?”
- “Show the last breakdown from report to return-to-service. Where were times and status captured? What was delayed?”
- “Which report is late or manually rebuilt? Who uses it, how often, and what decision changes?”
- “What is the authoritative system/book for this field? Who corrects discrepancies?”
- “Where does the workflow fail when network, power, or device access is unavailable?”
- “What must never be captured on a personal phone or outside the plant network?”
- “What software/vendor is deployed and which functions are actually used? May we document a redacted workflow or export sample?”
- Buyer: “What budget line and approval process funds this? What evidence is required to buy or pilot? What is the cost of the current problem?”

Record role, site context, workflow, artifact/source, frequency, consequences, workaround, permissions, exact vocabulary, quote only with permission, and evidence confidence. Do not collect personal or commercial records without explicit authorization. No sensitive process values in research notes unless the mill authorizes them.

### Validation gate and pilot success measures

Proceed to PRD only if (a) a named operational sponsor and users identify a repeated high-value workflow, (b) current source-of-record and duplication risks are understood, (c) a buyer identifies a plausible procurement route, (d) a lawful/authorized data and integration path exists, and (e) frontline users agree to evaluate a prototype. Pre-register pilot baselines and targets with the mill—for example report completion latency, missing required entries, breakdown acknowledgement/assignment latency, handover acknowledgement, repeat entry burden, and active use by role. Define denominators, exclusions, and measurement source before pilot. Do not promise an ROI or set target values until baseline and sponsor approval.

## Unknowns to resolve

- First target mill, ownership type, capacity, season dates, integrated distillery/cogeneration units, and incumbent ERP/vendor.
- Actual paper/app/report workflows and definitions for every production metric, event timestamp, shift, downtime, and approval.
- Frequency and cost of missed handovers, delayed breakdown response, reporting lag, re-entry, and data correction.
- Phone ownership/MDM rules, device availability and PPE/glove requirements; Marathi/Hindi/English literacy and terminology preferences.
- Plant Wi-Fi/cellular dead zones, power availability, shared devices, and acceptable offline retention/sync behavior.
- Hosting/data residency, security questionnaire, IT procurement, backup/DR, identity provider, and vendor access restrictions.
- Existing integration contract/export formats, API access, data ownership and ERP vendor consent.
- Sponsor, champion, budget authority, purchasing calendar, pilot contracting and insurance/security requirements.
- Pricing model, implementation effort, support burden, gross margin and customer acquisition cost.

## Sources and caveats

Official policy/sector data are time-bound; confirm current rules and season reports before product decisions. ICAR research provides scientific context but cannot be converted directly into per-mill benefit estimates. Vendor product pages are marketing material. Research retrieved 6 December 2026; keep links and access date in future revisions.
