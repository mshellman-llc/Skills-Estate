---
name: build-moscow-story-map
description: Build and maintain a MoSCoW story map from tracker tickets. Places stories by workflow step and class, computes readiness and Must share, lists unclassed tickets, draws the critical path from Blocks links, and queues changed or new tickets for mapping. Use for "class the release stories by workflow step", "what is ready to build", "what's on the critical path", or mapping new tickets after an export. Do NOT use for MoSCoW values on captured requirements in the requirements workbook (capture-requirements), INVEST grading and sprint readiness reports (refine-backlog), ranking by value (prioritization), or writing new stories (capture-requirements).
---

# Build moscow story map

The story map is `content/stories.json`: steps down the side, classes across, one entry per story. You write the judgment fields. The script computes everything that comes from the tracker, so statuses and estimates never drift from the export.

## Write the stories

Read the release's epics and tickets in `tracker/tickets.json` and the client's workflow steps. For each story, record these fields:

- `id`, `label`, `step` and `class`: `must`, `should`, `could` or `wont`.
- `class_reason`: one sentence on why the story has its class, naming the answer to the test below that decided it.
- `tickets`: the primary ticket first.
- `roles`, plus `what` (what it does, in one sentence) and `interim` (the manual workaround until it is built).
- `depends_on` for story-level dependencies.

A planned story with no ticket yet gets an empty `tickets` list and `planned_in` set to the epic that plans it. A story whose work finished outside the tracker gets `status: "done"`; that is the only status you write, and only for a story with no ticket.

## Propose the classes

You propose a class for every story. The team confirms or changes each one in the story panel's class review. Do not ask the team to define the classes or to class the stories first.

Find the release goal first: the work people must be able to do on the first day the release is live. Take it from the scope document, the epics or the team's notes. If no source states it, write it in one sentence from the epics and show it to the user before you class anything.

Test each story against the release goal with three questions:

1. Does someone need it to do the first-day work?
2. If it is missing, can a manual step cover it until it is built?
3. Is the rule behind it decided?

The answers set the class:

- A story is a Must when the first-day work needs it and no manual step covers it.
- A story is a Should when the first-day work needs it and a manual step covers it. Write that step in `interim`.
- A story is a Could when it helps but the first-day work does not need it.
- A story is a Won't when it falls outside the release goal. It moves to a later release.

The third question never changes the class. When the rule is not decided, keep the class and record the open question in `content/questions.json` with the story's id, so the map marks it.

When the team already has a class for a story, in a tracker field, a scope document or a review, use it and write where it came from in `class_reason`. When the team's class and your test disagree, keep the team's class and add a question that asks about it.

Put the class definitions in `config/site.json` under `classes`. Use the team's own wording when it has one. Otherwise use the meanings above.

Change a class the team has confirmed only through the class review or the decision register, never with a silent edit.

Do not store status (other than the case above), sprint, points or readiness in `stories.json`; the renderer computes them. Leave acceptance criteria to the tickets unless the client wrote them somewhere else; then list them under `acceptance`.

## Calculate

```bash
python3 scripts/story_map.py summary --config <project>/config/site.json \
  --content <project>/content --tickets <project>/tracker/tickets.json
```

The summary reports these values:

- Stories by class and the stories that are not ready.
- Open points per class and the Must share. When no open Must, Should or Could story has points, the share is `null` with a `basis` saying it was not computed; report it that way, never as 0.
- Unclassed tickets: open tickets that no story references, under `release_epics` when the config names them, otherwise across the whole export.
- The critical path: open Must tickets, their open upstream blockers, and Musts not in the tracker yet.

A story is ready when it meets every rule in `config.readiness`. The default rules are acceptance criteria, an estimate, no open question and no blocked dependency. A dependency blocks while the story it names is unfinished: any of its tickets is open, or it has no ticket and no `status: "done"`. A done story is always ready.

## After a new export

```bash
python3 scripts/story_map.py queue --content <project>/content \
  --tickets <project>/tracker/tickets.json --delta <project>/tracker/delta.json --out <project>/tracker
```

`review-queue.md` lists two groups:

- Stories whose tickets changed, with each field change.
- New tickets, each with candidate stories ranked by shared words and epic.

Decide each new ticket: add it to a story's `tickets`, or create a story and propose its class with the three questions. Leave a ticket in Not yet classed only when its place in the work is unclear, and say why. Revise a story's `what` or `interim` only when its ticket's change makes the text wrong. Leave unaffected stories as they are.

## Export class reviews

The published Scope page saves class decisions to the shared store (`moscow/<story id>`). Read them with the artifact data tool, save them as JSON, and export:

```bash
python3 scripts/story_map.py export-reviews --config <project>/config/site.json --content <project>/content \
  --tickets <project>/tracker/tickets.json --reviews moscow.json --out <project>/exports
```

`class-reviews.csv` lists each story, its ticket, the class on the map, why it has that class, the class decided and the reviewer's note, ready to import into the tracker.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
