---
name: capture-jtbd-entries
description: Add, reword, link, re-status or deprecate entries in a JTBD knowledge base (job performers, jobs and steps, emotional and social jobs, desired outcomes, alternatives with their forces, and evidence), on a Claude Doc, Notion or local backend. Use for "add this outcome", "record this quote as evidence", "merge these two jobs" or "mark this step validated". Turning a whole transcript into entries is ingest-jtbd-research.
---

# Capture JTBD entries

Read [the JTBD base rules](_runtime/jtbd-base-core/WORKFLOW.md) and `jtbd.config.yaml` first; when the config is missing, run `set-up-jtbd-base`. The writing rules for statements are in [concepts.md](_runtime/jtbd-base-core/references/concepts.md). Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

## Procedure

1. Identify the target: the project, the performer and the main job. Free text such as "sellers hate retyping monthly numbers" can hold several kinds of entry at once, so one input can produce several rows.
2. Load the context. Claude Doc: read the Base tab outline, then each table you need in full. Notion: query the data sources in rows mode filtered on Project and, when known, Performer or Parent job. Local: `jtbd_local.py index --project <P>`.
3. Write each statement in its grammar. Remove solutions ("use a tool to") and quality words ("quickly"). Give each outcome its Direction and Metric, Minimize by preference. Name an alternative as people use it and set its Type. Fill a force only where the source shows it. When the user's wording breaks a rule, propose the corrected version with a one-line reason.
4. Check for duplicates by meaning. For a near duplicate, propose updating it, merging (keep one and deprecate the other with a note naming the kept ID) or keeping both with a reason.
5. Place it in the hierarchy. A step or sub-job gets its Parent job and Step; inserting a step mid-sequence means proposing the siblings' renumbering. Emotional and social jobs take the main job as parent. An outcome attaches to the most specific step it measures. An alternative lists the jobs it helps with. Every job names its Performer and every row its Project.
6. Set the status from evidence. New rows are Hypothesis. With a quote or source, add the evidence row, link it and set the entry to Supported. Validated needs 3 or more participants or a survey.
7. Show, then write. Present a compact table of the rows to create or change, with statement, type, parent, status and evidence.
8. Write after the user's yes, by backend:
   - Claude Doc: add rows at the end of a table, or right after a sibling to keep steps in order, with the docs guide's table rows operation. Change a cell with a `find` inside that cell. Set chips with the enum ids from the config. Lay the rows as suggestions (`"suggest":true`) unless the user said to write directly, and say they wait in the doc for anyone with edit access.
   - Notion: create pages with the data source as parent. Relations take page ids as JSON arrays; Notion assigns the IDs.
   - Local: one file per entry from the schema's templates, named by an ID from `jtbd_local.py next-id <PREFIX>`. Store only child-to-parent links and keep `aliases` equal to the statement. Run `lint`, then `graph`.
9. Report the created or changed IDs with the doc link or Notion links, and any gap noticed, such as a step with no outcome. When a Knowledge Hub project applies, record a decision that changes the base with `save_update`.

## Edits and status changes

A reworded statement replaces the old one in place; when its meaning shifted, the earlier wording goes in Notes. Deprecation never deletes: set Deprecated and write the reason and any replacement ID in Notes.

Survey results go into Importance and Satisfaction as averages from 1 to 7, with one Survey evidence row giving the sample size and date, linked to every rated row. Post-launch results go into Satisfaction post-launch. Recompute Opportunity on the doc backend.

## Evidence rows

An evidence row has a short title ("P03 on retyping the monthly numbers"), Type, Date, Participant as a code, a short anonymized verbatim Quote, the Force it shows when it shows one, the Source the team can reopen and links to every entry it supports.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
