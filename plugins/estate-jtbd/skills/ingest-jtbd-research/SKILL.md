---
name: ingest-jtbd-research
description: Turn interview transcripts, research notes, meeting notes, survey exports or support tickets into proposed JTBD entries with anonymized evidence, matched against an existing JTBD base on a Claude Doc, Notion or local backend. Use for "process the inbox", "add this interview to the JTBD base" or "load these survey results". Research synthesis with no JTBD base behind it is synthesize-discovery.
---

# Ingest research into a JTBD base

Read [the JTBD base rules](_runtime/jtbd-base-core/WORKFLOW.md) and `jtbd.config.yaml` first; when the config is missing, run `set-up-jtbd-base`. This skill runs method 6 of `run-jtbd-method`. Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

## Procedure

1. List the inputs: files in `inbox/` not yet logged in `inbox/processed.md`, or the file the user names. Notes the user attaches, or meeting notes and transcripts from a connected app, count too once saved to `inbox/`, so the log stays complete. Ask for the project and, when known, the performer.
2. Snapshot the base: the Jobs, Outcomes and Alternatives tables (Claude Doc), the same data sources in rows mode (Notion) or `jtbd_local.py index --project <P>` (local). Reduce it to ID, type, statement and parent.
3. Read each source yourself in this session, following [the research analysis](references/research-analysis.md). Work through several files one at a time.
4. Merge the results across files, fold duplicates together and count how many participants support each proposal.
5. Present them for review in five groups:
   - Matches to existing entries, with the new evidence and any status change the rules allow.
   - New jobs and steps, placed in the hierarchy with a proposed Step.
   - New outcomes, each on a step.
   - New alternatives and forces, with their quotes.
   - Unclear items to discuss.
6. Write after the user's yes, following `capture-jtbd-entries`: evidence rows first, then new entries, then links and status changes. On the Claude Doc backend the rows go in as suggestions for the team to accept.
7. Log each file in `inbox/processed.md` with its date and a one-line summary. When the log doesn't exist yet, start it with a `| Date | File | Summary |` table. Never move or delete the user's files.

## Survey exports

For a CSV of importance and satisfaction ratings, compute the mean of each statement on the 1 to 7 scale, converting other scales linearly and saying so, and report the sample size. Match the statements to outcome or job rows, then write the values and one Survey evidence row through `capture-jtbd-entries`.

## Privacy

Transcripts stay in `inbox/`; only short anonymized quotes enter the base. Name the source file in each evidence row so the team can reopen it.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
