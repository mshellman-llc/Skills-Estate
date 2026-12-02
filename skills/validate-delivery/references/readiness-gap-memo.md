# Readiness-gap memo

Write this memo when a load-bearing input is missing or insufficient and the go/no-go pack cannot be built: the requirements workbook, the Test Plan, the SOW acceptance section or a test environment. It is the stage's output for that run. It says what blocks the pack and what can already be stated, and it carries no recommendation.

Save it as `validation/readiness-gap-YYYY-MM-DD.md` beside the trackers. Keep every section, and write "None" or "Cannot assess" with the reason where a section has nothing.

## Sections

1. **What is missing.** One row per missing input: the input, what it blocks (which pack section or which phase), the owner who can supply it, and the date it is needed by. An input without an owner is itself a decision owed.
2. **Gate counts.** The counts `trace_check.py` printed for the inputs that exist, quoted from its output with the command and date, and any check it reported as skipped. If the gate could not run, say which input stopped it.
3. **Named gaps.** The coverage gap list as it stands, each with owner, reason and resolve-by date.
4. **Acceptance status that can be assessed.** For each acceptance criterion the available sources name: Met, Not met or Cannot assess, with an evidence pointer. Criteria that live in a missing document are listed under section 1, not guessed.
5. **Cutover readiness checklist.** The checklist as far as it can be filled, with per-item status and owner, for manage-cutover-closeout to inherit. Items that depend on a missing input read "Cannot assess" with that input named.
6. **Decisions owed.** Each decision a human must make before the pack can be built, with the person or role who owns it and the date it is needed by.

## What the memo is not

It is not a draft go/no-go pack and not a partial pass. It never states or implies a go or no-go, and it never fills a pack section from an assumption. When the missing inputs arrive, build the full pack from `references/go-no-go-pack.md` and keep the memo as the record of the earlier stop.
