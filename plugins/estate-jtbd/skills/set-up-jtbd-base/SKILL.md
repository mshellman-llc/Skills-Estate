---
name: set-up-jtbd-base
description: Create, connect or upgrade a Jobs To Be Done knowledge base, as a shared Claude Doc by default or in Notion or a local Markdown vault, and write its jtbd.config.yaml. Use for "set up a JTBD base", "keep our jobs in a Claude Doc", "connect this JTBD doc", "add a project to the JTBD base", "move the base to Notion" or "upgrade the base". Adding entries to an existing base is capture-jtbd-entries.
---

# Set up a JTBD base

Read [the JTBD base rules](_runtime/jtbd-base-core/WORKFLOW.md) and [the schema](_runtime/jtbd-base-core/references/schema.md) first. Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

## Check what exists

Read `jtbd.config.yaml` in the working folder. When a backend is configured and the user did not ask for a new base, offer the matching operation instead: add a project, move to another backend, upgrade the columns or repair the missing parts. Never create a second base over a working one without the user's yes.

When the user gives a link to a Claude Doc, read it. A doc whose Base tab has the five sections and tables from the schema is a base: connect it by writing the config with its ids and the enum ids found in its dropdown chips, then offer the upgrade for any missing column.

On Notion, search the workspace for a "JTBD Hub" page and the "Job Performers" and "Jobs" databases before creating anything. Notion unique ID prefixes are workspace-wide, so a second base with the same prefixes fails on its first database. When one exists, offer to add the project to it or to use another backend.

## Ask once

Ask in one question set, with the default first: the backend (Claude Doc, Notion or local vault), the first project name, and whether to start empty or with drafted hypotheses. Ask for a Notion parent page only on that backend. When the work belongs to a Knowledge Hub project, confirm its id for `hub_project`.

## Create a Claude Doc base

Load the Claude Docs tools with a tool search for "Claude Docs" when they are not listed, and follow the docs guide on every call.

1. The first call of the turn is one `batch` that creates the doc named "<Project> JTBD base". The Base tab carries the title, a byline with the as-of date chip and the user, a one-sentence lead and one `pending` block for each section: Performers, Jobs, Outcomes, Alternatives and Evidence. The Concepts and rules tab is born in the same batch from [concepts.md](_runtime/jtbd-base-core/references/concepts.md) without its H1. Place Base at `a0` and Concepts and rules at `a1`.
2. Give the user the doc link at once, as the docs guide says.
3. In the batch that fills Performers, create the seven dropdown enums the schema lists. Use their ids for every chip after that.
4. Fill one section per call, replacing its pending block with the heading and its table, columns exactly as the schema lists. An empty base gets the header row and one blank row.
5. Write the config with the doc url and id, both tab body ids and the seven enum ids.
6. Read the Base tab outline and confirm five headings and five tables. Report the link and say the doc stays private until the user shares it.

## Create a Notion base

Use the Notion tools and keep every returned id. Create the "JTBD Hub" page under the chosen parent, then the five databases from the schema's definitions in order: Job Performers, Jobs with its Parent job relation, Outcomes, Alternatives and Evidence. If a database fails with "Unique ID prefix is already in use", stop and tell the user. Offer to trash the pages created so far, and do it only with their yes. Create the Job map and Opportunity ranking views and the concepts page, list the databases and page under a "Knowledge base" heading on the hub, write the config and fetch the hub to confirm five databases and one page.

## Create a local vault

Ask for the vault folder name, `jtbd-vault` by default. Create `performers/`, `jobs/`, `outcomes/`, `alternatives/` and `evidence/` in it, copy the concepts file to `<vault>/concepts.md`, write the config with `backend: local`, then run `jtbd_local.py lint` and `jtbd_local.py graph` from the core's `scripts/`. The vault opens in Obsidian; `Graph/index.md` links every entry.

## Draft starting hypotheses

Ask for the product in two sentences, who uses it and what they use today. Draft one to three performers, one or two main jobs each with four to eight ordered steps, an emotional and a social job, one or two outcomes per step and three to seven alternatives. Mark every entry Hypothesis with the note "Drafted from team knowledge on <date>, no evidence yet". Fill a force only where the team's knowledge supports it and leave the rest empty.

On the Claude Doc backend the doc is the draft: write the rows and tell the user to edit or comment in place. On the other backends, show the draft as a table, adjust it with the user, then write it through `capture-jtbd-entries`.

## Add a project

Claude Doc: add the name to `projects`; rows carry it in their Project column. Local: add the name to `projects`. Notion: for each of the five databases, fetch the schema and set the Project select options to every existing option plus the new one, since omitted options are deleted. Offer drafted hypotheses for the new project.

## Move between backends

Ask whether to bring the data or start empty. Keep the old base untouched until the user confirms the move. Moving into a Claude Doc creates the doc as above, then writes each table and keeps every ID (JOB-3 becomes JOB-003), with relations as IDs in the link columns. Moving into Notion creates the databases, then the rows in dependency order: performers, main jobs, steps, other jobs, outcomes, alternatives and evidence. Notion assigns its own IDs, so the report keeps a mapping table. Moving into a vault writes one file per row from the schema's templates, keeping the IDs.

## Upgrade a base

Compare the base with the schema. Claude Doc: read each table's header row and list the missing columns and enums. Notion: fetch each data source and list the missing properties. Show the list, apply it after the user's yes and leave existing values in place. A local vault needs nothing; offer to add any empty body section the templates now include.

## Finish

Report the base link or folder, the config written, what was created and anything left for the user. When a Knowledge Hub project applies, record the base link as an output with `save_update` and check its receipt.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
