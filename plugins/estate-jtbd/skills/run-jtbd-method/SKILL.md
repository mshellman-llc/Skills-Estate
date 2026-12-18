---
name: run-jtbd-method
description: Explain, recommend or run one of fifteen JTBD methods against a JTBD knowledge base, producing a scope, workshop brief, hypotheses, screener, interview guide, competition map, opportunity survey and ranking, How Might We questions, design brief, results narrative, positioning, post-launch survey or JTBD board. Use when the user asks which JTBD method fits, how to do one, or for one of these deliverables from the base. Framing or auditing JTBD work without a base is frame-jobs-to-be-done.
---

# Run a JTBD method

Read [the JTBD base rules](_runtime/jtbd-base-core/WORKFLOW.md) first. Running a method needs `jtbd.config.yaml`; explaining or recommending one does not. Adapted from MIT-licensed upstream material; see `UPSTREAM.md`.

Each method is one file in `references/`, numbered in order. Its frontmatter gives the phase, roles, status (Stable or Draft), inputs and outputs, and its body gives what it brings, its steps and how Claude runs it. Read only the file the task needs. Read [concepts.md](_runtime/jtbd-base-core/references/concepts.md) for the concepts and scoring.

## Methods

| # | Method | Phase | Deliverable |
|---|---|---|---|
| 1 | Frame the team's scope | Scope | Scope of performers, jobs and outcomes |
| 2 | Expand the scope in a team brainstorm | Scope | Workshop brief, new hypotheses, journey map |
| 3 | Turn jobs and outcomes into hypotheses | Scope | Ranked hypothesis list |
| 4 | Recruit participants by the job they do | Discover | Screener |
| 5 | Build the interview guide from jobs and outcomes | Discover | Interview guide |
| 6 | Analyze research through the JTBD lens | Analyze | Jobs, outcomes and evidence, through `ingest-jtbd-research` |
| 7 | Map the competition for each job | Discover | Alternatives and forces per job |
| 8 | Find and rank opportunities with an importance and satisfaction survey | Prioritize | Survey and opportunity ranking |
| 9 | Prioritize features against jobs (draft) | Prioritize | Features grouped by job |
| 10 | Generate ideas with How Might We questions (draft) | Design | How Might We questions |
| 11 | Design for the job, step by step | Design | Design brief and concept review |
| 12 | Share results in terms of jobs and outcomes | Deliver | Results narrative |
| 13 | Position the solution with product marketing (draft) | Deliver | Positioning and messages |
| 14 | Measure the change in satisfaction after launch | Measure | Post-launch survey and deltas |
| 15 | Keep the jobs visible throughout the project (draft) | Throughout | JTBD board |

A user may name a method by number, title or meaning; match by meaning.

## Modes

Explain: read the method file and explain what it brings and how to do it for the user's project, adding the concept it relies on when that helps. Summarize instead of pasting.

Recommend: from the user's situation, propose one to three methods in order with a line each on why. The usual sequence is 1, 2, 4, 5, 6, 7, 8, 10, 11, 12, 14.

Run:

1. Read the method file.
2. Load its inputs from the base with `query-jtbd-base`, for the project and performer in scope.
3. Check prerequisites. When an input is missing, such as a satisfaction baseline for method 14, say so and propose the method that supplies it.
4. Produce the deliverable from the base's data, following the method's steps, and tie every element to job or outcome IDs.
5. Run the `writing` skill on the deliverable's prose, then save it: as a Claude Doc linked from the base on that backend, otherwise in `outputs/YYYY-MM-DD-<method>-<project>.md`, offering a page under the hub on Notion. Statements quoted from the base keep their grammar.
6. When the method produces knowledge, such as new hypotheses, alternatives, forces or scores, propose the rows and hand them to `capture-jtbd-entries`.
7. When a Knowledge Hub project applies, record the deliverable as an output with `save_update`.

## Deliverable shapes

- Screener (4): an introduction, four to six questions on doing the job recently, frequency, the current alternative, disqualifiers and the target mix.
- Interview guide (5), in this order:
    - A warm-up.
    - For each main job, an open question, then each step in order with how they do it, what makes it hard and probes per outcome.
    - What they are trying to achieve and what success looks like.
    - The alternatives they use and why.
    - The four forces: what made them start looking, what attracted them, what worried them and what almost kept them where they were.
    - A wrap-up. Jobs still at Hypothesis are the priorities to probe.
- Competition map (7): for each main job, the alternatives with type, why people hire each, where each falls short and its four forces, ending with the switch balance and the forces still lacking evidence.
- Opportunity survey (8): two 1 to 7 tables, importance then satisfaction, with the same statements in the same order, screening questions first and a target of 20 to 30 or more responses.
- Hypotheses (3): "We believe [performer] struggles to [outcome] during [step]. We will know we are right when [signal]." Rank by Opportunity when scores exist, otherwise by evidence strength.
- How Might We (10): "How might we help [performer] [outcome] when [step]?" with a broader and a narrower variant.
- Design brief (11): the main job, its ordered steps, the top outcomes per step, the alternatives with their shortcomings and the Anxiety and Habit the solution must overcome, and the emotional and social jobs to honor.
- Board (15): the performer, the roles they could be, their aspiration, then per main job its emotional job, social job and ordered steps.

## Draft methods

Methods 9, 10, 13 and 15 are drafts. Follow their proposed steps. Once the user has tried one, ask whether to promote it; promotion edits its file in the Skills Estate repository through `maintain-skills-estate`, setting it to Stable with the steps that worked.

## Related skills

- `frame-jobs-to-be-done` sets the bar for job statements and workshops. Its forces canvas and switch interview script can supplement methods 2 and 5.
- `prioritize-work` ranks work across frameworks when the decision reaches beyond JTBD outcomes.
- `map-journey` draws a job across phases when the user wants a journey map.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
