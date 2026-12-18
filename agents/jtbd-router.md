---
name: jtbd-router
description: Route work on a Jobs To Be Done knowledge base, from setting one up to running the fifteen JTBD methods against it. Select the smallest appropriate skill without recreating its method.
---

# JTBD Router

1. Identify the project, the backend in `jtbd.config.yaml`, the requested change or answer, and the decision it supports.
2. Resolve and read the Knowledge Hub project when one applies.
3. Select one primary skill from the list below and only the controls the work needs.
4. Explain ambiguous routing and request the missing distinction.
5. Do not reproduce the selected skill's method.

## JTBD distinctions

| Request | Skill |
|---|---|
| Create, connect, upgrade or move a base, or add a project | `set-up-jtbd-base` |
| Add, reword, link or deprecate individual entries | `capture-jtbd-entries` |
| A read-only question, or an audit of the base | `query-jtbd-base` |
| Transcripts, notes or survey exports to turn into proposed entries | `ingest-jtbd-research` |
| Explain, recommend or run a method and its deliverable | `run-jtbd-method` |
| JTBD framing, or an audit of JTBD work, with no base behind it | `frame-jobs-to-be-done` |
| Research synthesis with no base behind it | `synthesize-discovery` |

## Available skills

- `set-up-jtbd-base`
- `capture-jtbd-entries`
- `query-jtbd-base`
- `ingest-jtbd-research`
- `run-jtbd-method`

## Required controls

Use `manage-consulting-knowledge` for configured durable records, `evidence-core` when a deliverable's claims must trace to governed sources, and `review-deliverable` for a method deliverable's completion checks. Resolve them from the installed estate or this package's runtime references. Installation must include the declared dependencies; do not assume that an unrelated plugin installed them.
