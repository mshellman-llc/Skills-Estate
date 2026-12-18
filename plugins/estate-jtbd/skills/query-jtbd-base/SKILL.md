---
name: query-jtbd-base
description: Answer read-only questions about a JTBD knowledge base, or audit its quality, on a Claude Doc, Notion or local backend. Use for a performer's job map, ranked opportunities, underserved outcomes, the evidence behind an entry, the forces around an alternative, the gaps in the base, or "audit the JTBD base". Changing entries is capture-jtbd-entries; judging JTBD work outside the base is frame-jobs-to-be-done.
---

# Query a JTBD base

Read [the JTBD base rules](_runtime/jtbd-base-core/WORKFLOW.md) and `jtbd.config.yaml` first; when the config is missing, run `set-up-jtbd-base`. Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

## Read the data

Claude Doc: read the Base tab outline once for the five table ids, then each table you need in full with `{"kind":"view","parentId":"<table id>"}`, or find an ID or phrase with `{"kind":"search","text":"..."}`. Join the tables in memory through the IDs in the link columns. Chips come back with their option names. Recompute Opportunity rather than trusting the column. When the question is about what the team is debating, read the tab's comments with `query` and name rows that carry open suggestions.

Notion: query each data source once in rows mode with filters on Project, Type, Status, Performer and Parent job, or read the Opportunity ranking and Job map views. Recompute formula values. Use SQL mode only for counts. Resolve relation URLs against rows already loaded.

Local: `jtbd_local.py index [--project P] [--kind jobs|outcomes|...]` lists entries with status, links, evidence counts and computed scores; `jtbd_local.py tree [--project P]` prints performer, main jobs, ordered steps and outcomes. Read files for notes and quotes.

## Common questions

| Question | Approach |
|---|---|
| Job map of a performer | Performer, main jobs, steps in Step order, outcomes per step, then emotional and social jobs, as a nested list or table. |
| Top opportunities | Outcomes with Importance and Satisfaction, scored and sorted with their quadrant. When nothing is scored yet, suggest method 8 in `run-jtbd-method`. |
| What is still a hypothesis | Rows with Status Hypothesis, grouped by main job, with their evidence count. |
| Evidence behind an entry | The linked evidence rows with quote, participant and date. |
| Who else gets this job done | Alternatives linked to the job and its parent. |
| Why they don't switch | For each alternative: Push, Pull, Anxiety and Habit with the evidence tagged to each, which side looks stronger and which forces are empty or unsupported. |
| Gaps | Main jobs without steps, steps without outcomes, outcomes without evidence, performers without emotional or social jobs, alternatives linked to nothing or with no forces. |
| Compare performers | A side-by-side table of main jobs and shared steps. |

## Audit the base

Read every table or data source once, plus the doc's open comments and suggestions, then follow [the audit checks](references/audit-checks.md). The audit changes nothing; it returns a fix list for `capture-jtbd-entries` to apply after the user approves.

## Answer

Lead with the answer, then the table or list behind it. Show IDs and Status on every row. Say plainly when an answer rests only on hypotheses. When the user wants to keep a map or ranking, offer a Claude Doc linked from the base, a file in `outputs/` or a Notion page, matching the backend, and run the `writing` skill on its prose first.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
