---
name: import-tracker-export
description: Turn a tracker export (Jira CSV, another tracker's table export, or tickets pulled through a connector) into canonical tickets, an intake record and a delta against the previous export. Use when a new Jira or tracker export arrives, to see what changed since the last export, or before refreshing a review site, status report or backlog view. Do NOT use to change tickets in the tracker, for a weekly status report (track-delivery), to write requirements (capture-requirements) or to grade readiness for a sprint (refine-backlog).
---

# Import tracker export

Every refresh starts with intake. The adapter turns the export into `tickets.json`, records where it came from and writes the delta. Downstream skills read only `tickets.json`, so a client on another tracker needs one adapter and nothing else.

## Inputs

| Input | Source | If missing |
|---|---|---|
| The export | Jira "All fields" CSV, a table CSV from another tracker, a raw GitHub issues pull, or JSON tickets you pulled through a connector | Ask for the file. A connector pull needs the user's authorization for that project. |
| `config/site.json` | The engagement folder | Create it with `build-review-site init`, or write a file holding only `{"format": 1, "tracker": {...}}`. Intake reads only the tracker block; a site build needs the rest. |
| Origin and scope | Who supplied the export and what it covers, for example "Jira export from the client PM, project NW, all issues" | Ask; the intake record requires both. |

The `tracker` block in `site.json` selects the adapter:

- `jira-csv`: the default. It reads the repeated Sprint, Labels, link and Comment columns as lists and treats `Inward issue link (Blocks)` as the tickets that block this one.
- `table-csv`: any tracker's table export. Set `tracker.columns` to map `key`, `summary`, `status` and any of `type`, `epic`, `parent`, `sprint`, `points`, `labels`, `priority`, `created`, `updated`, `description`, `acceptance`, `blocked_by` and `blocks` to the export's column names.
- `table-csv` also reads `comments`: a column holding a comment count, or the comments one per line. Without that column every count is 0. The record then states that counts were not kept.
- `github-json`: the raw output of `gh issue list --json number,title,state,stateReason,body,labels,milestone,createdAt,updatedAt,comments`, or the same array from the GitHub REST API. Number becomes the key (set `tracker.key_prefix`, for example `"LK-"`), state becomes the status (a closed issue marked not planned is canceled), the milestone becomes the sprint and the body gives the acceptance and background extracts. Pull requests in a REST response are skipped. `gh issue list` cannot return blocking links, so the critical path stays empty. When it matters, pull with `scripts/github_pull.py --repo OWNER/NAME --out issues.json`: it reads the issues through the REST API and adds each issue's `blocked_by` from GitHub's issue dependencies.
- `json`: tickets already in [the ticket schema](_runtime/review-site-runtime/schema/tickets.schema.json). Each needs `key`, `summary` and `status`; the optional fields are the `table-csv` names above plus `sprints`, `comments` and `comment_count`. Convert any other connector response to these fields first, or use `github-json` for GitHub. The adapter keeps only the schema's fields, so comments, people and full descriptions are dropped here too.

Acceptance criteria are read from the section under the heading `tracker.acceptance_heading`, `Acceptance criteria` by default. Set it when the tracker uses another heading, such as `Done when`. The intake record states the heading and the number of tickets with criteria. When that number is 0, check the heading first.

Set `tracker.status_map` for statuses the default list does not know. Set `tracker.base_url` to the tracker's browse URL so pages can link each ticket.

## Run

```bash
python3 scripts/intake.py --config <project>/config/site.json --input <export> \
  --out <project>/tracker --origin "<who and how>" --scope "<what it covers>"
```

When you converted the export before intake, add `--source-file <original>`. The intake record then names and hashes the original next to the converted file.

The script writes these files to `--out`:

- `tickets.json`.
- `delta.json`: added, removed and changed tickets, with field-level changes.
- `intake-log.json`: a record appended for this export, with the original name, SHA-256, received date, origin, scope, acceptance heading, tickets with criteria, redactions, conflicts and, with `--source-file`, the original export's name and SHA-256.

The previous `tickets.json` moves to `history/`. An export with the same hash as the current one changes nothing and reports `unchanged`.

The adapter drops comment text, assignees and reporters. Comment counts survive only when the export carries them; the record names the case. It keeps descriptions only as acceptance-criteria and background extracts plus a hash. Keep the original export in the engagement's evidence folder; it never goes into the skill or the rendered site.

## Report

Report the ticket count, the tickets with acceptance criteria, and the added, removed and changed counts. List every conflict from the intake record, such as an unknown status or a duplicate key, and fix the `status_map` when a status is unknown. A newer export is not an approved scope change, and a ticket status does not prove deployment. Say what changed in the tracker and leave approval to its owner.

Then hand `tickets.json` and `delta.json` to `build-moscow-story-map queue` or `build-review-site refresh`.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
