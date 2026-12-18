---
name: jtbd-base-core
description: Internal rules, data model and local-vault helper shared by the JTBD base skills. Loaded by set-up-jtbd-base, capture-jtbd-entries, query-jtbd-base, ingest-jtbd-research and run-jtbd-method; not a task entrypoint.
---

Run this module's relative commands from the directory containing this WORKFLOW.md. Resolve that directory to an absolute path first. A command that explicitly names another working directory keeps that requirement. This file is a supporting workflow, not another installed skill entrypoint.


# JTBD base rules

Every JTBD base skill reads this file before it acts. The base records who the work serves (job performers), the jobs they are trying to get done, the outcomes they judge success by, the alternatives they use today with the forces around each, and the evidence behind every entry. Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

## Configuration

The configuration lives in `jtbd.config.yaml` in the working folder. It names the backend, the projects, the doc or Notion ids and the vault path. Read it before any JTBD task. When it is missing or `backend` is empty, run `set-up-jtbd-base` first. Use the ids it holds instead of searching for them. When an id fails, read the doc by its link (Claude Doc) or fetch the hub (Notion), then propose the corrected values.

```yaml
backend: claude-doc        # claude-doc | notion | local
projects: [Example project]
hub_project:               # optional Knowledge Hub project id
vault_path: jtbd-vault     # local only
doc:                       # claude-doc only
  url:
  id:
  base_tab_body:
  concepts_tab_body:
  enums: {status: , job_type: , direction: , metric: , alternative_type: , evidence_type: , force: }
notion:                    # notion only
  hub_page:
  concepts_page:
  performers_ds:
  jobs_ds:
  outcomes_ds:
  alternatives_ds:
  evidence_ds:
  view_job_map:
  view_opportunity_ranking:
```

## Backends

| What | Claude Doc (default) | Notion | Local vault |
|---|---|---|---|
| Base | One table per entity on the doc's Base tab | Five databases under the hub | One Markdown file per entry |
| Concepts and writing rules | The doc's Concepts and rules tab | Concepts page | `<vault_path>/concepts.md` |
| Raw research | `inbox/` in the working folder, never copied whole into the base | same | same |
| Method deliverables | A new Claude Doc linked from the base | `outputs/` and optionally a page under the hub | `outputs/` |

The full model, the doc layout, the Notion definitions and the vault templates are in [schema.md](references/schema.md). The concepts text the base carries is [concepts.md](references/concepts.md).

Claude Doc: use only the Claude Docs connector tools (`read`, `update`, `batch`, `create`, `query`, `guide`), never a web fetch. Call `guide( items = ["topic.index"] )` before the first write in a session and `["topic.editing"]` before adding or changing table rows. Read the Base tab outline, then a table in full with `{"kind":"view","parentId":"<table id>"}`, or find text with `{"kind":"search","text":"..."}`. People edit the doc while you work: read again with `sinceRev` before each write, and keep a teammate's edit over yours.

Notion: read data sources in rows mode filtered on Project, Type, Status, Performer and Parent job; fetch a page for its content. Formula values come back as opaque references, so compute scores yourself.

Local: run [jtbd_local.py](scripts/jtbd_local.py) with `index`, `tree`, `next-id <PREFIX>`, `lint` and `graph`; run `graph` after every write. Read files for content. Never renumber an ID.

## Data model

```
Job performer (JP)
  Main job (JOB, Type = Main job)
    Job step or sub-job (Parent job = main job, Step = 1..n)
      Desired outcome (OUT, Job = the step)
    Emotional job and social job (Parent job = main job)
    Alternatives (ALT, Jobs = main job or step, with the four forces)
Evidence (EV) links to performers, jobs, outcomes and alternatives
```

## Scores

Compute scores yourself from Importance (I), Satisfaction (S) and Satisfaction post-launch (P), each a survey average from 1 to 7:

- Opportunity = I + max(I minus S, 0), one decimal.
- Quadrant: Not worth going after when I is below 4. Otherwise Opportunity when S is below 4, and Competitive market when it isn't.
- Satisfaction delta = P minus S.

Write Opportunity into its doc column whenever Importance or Satisfaction changes, and leave it empty while either is missing. Never write a Notion formula property.

## Rules that always apply

1. Statement grammar. A job is a verb, an object and a context, with no solution and no quality adjective. An outcome is a direction, a metric, an object and a clarifier. Emotional jobs start "Feel" or "Avoid feeling"; social jobs start "Be perceived as" or "Avoid being perceived as". Forces describe the performer's situation, never a feature of a product.
2. Status follows evidence. New entries are Hypothesis. Supported needs at least one linked evidence row from an actual source. Validated needs 3 or more participants or a survey. Never raise a status without evidence and never invent evidence.
3. Check for duplicates by meaning before creating, and prefer updating or merging.
4. Confirm before writing. Show the proposed entries and write once the user agrees. On the Claude Doc backend, lay new and changed rows as doc suggestions (`"suggest":true`) so the team accepts or rejects each one; write directly only when the user says to.
5. Never delete. Set Status to Deprecated and give the reason in Notes.
6. Privacy. Raw transcripts stay out of the base. Evidence quotes are short and anonymized with participant codes such as P03, with no identifying detail unless the user allows it. Everyone the doc is shared with can read every quote.
7. Always set Project from the config, and ask when it is ambiguous.
8. Evidence comes from sources the team can reopen. A quote's Source names where it came from, such as the transcript file.

## Knowledge Hub

When `hub_project` is set or the work belongs to a Knowledge Hub project, call the Hub's `get_context` for that project first. Record the base link as an output the first time, and record decisions that change the base, such as a deprecated job or a validated outcome, with `save_update`, following `manage-consulting-knowledge`. The JTBD base remains the record of the entries themselves, and the Hub records that the work happened and where it lives.

## Writing

Statements in the base follow the grammar above, not prose rules. Every other sentence a reader sees, such as notes, a method deliverable or a readout, goes through the `writing` skill before delivery.

## Related skills

- `frame-jobs-to-be-done` owns JTBD as a method, including switch interviews, workshops and its audit of JTBD work.
- `synthesize-discovery` owns research synthesis that has no JTBD base behind it.
- `prioritize-work` owns ranking across frameworks. The base still computes its own opportunity scores for outcomes.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
