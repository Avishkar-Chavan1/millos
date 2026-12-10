# Synthetic MillOS demo

**Audience:** founder and prospective mill staff. **Status:** local evaluation only; no factory data or machine connection.

## Preparation

1. Start the local API and web app using the repository `README.md`. Confirm `/health/ready` succeeds.
2. Create a new evaluation account using a clearly synthetic identity (for example, a unique address at `example.com`) and name the workspace `Synthetic Demo Mill`.
3. In Equipment, create department `Synthetic Production` and asset `SYN-PUMP-01` (category `Synthetic pump`).
4. Use only invented values and dates. Say aloud that all entries are synthetic and are not live factory readings.

## Five-minute walkthrough

1. Open Overview and show the empty state and data freshness.
2. In Production, enter metric `demo_output`, value `12.5`, unit `tonne`, shift `Synthetic A shift`, optional department `Synthetic Production`, and a complete date and time. Explain that this is a manual operational record, not an official sugar accounting figure.
3. In Breakdowns, report a synthetic issue against `SYN-PUMP-01`; show its status in Overview.
4. In Shift handovers, submit a synthetic summary and pending action. Explain that recipient-specific acknowledgement is still being built.
5. Ask the worker to narrate the actual steps and vocabulary they use. Record feedback separately; do not imply the example represents a real mill workflow.

## Feedback prompts

- Which step or field differs from your last real shift or breakdown?
- What is the source of truth for this information today?
- Which role may create, correct, approve and acknowledge it?
- What would make this quicker or safer than the existing workflow?

The demo must not be used for real records. Do not promise maintenance, offline sync, reports or ERP/device integration as delivered features.
