# Writing pattern engine against the AI-native SDLC playbook

Status: draft for the owner, 7 December 2026.

The owner asked that this build follow Anthropic's AI-native SDLC as Anthropic describes it. The source is the playbook of that name by Louis Claxton of Anthropic, published 21 August 2026 at claude.com/resources/articles/the-ai-native-sdlc-playbook, with a PDF edition and a Claude Academy course of the same name. This file maps the engine's design to each stage of that playbook and lists where the two differ. Stage names and practices come from the PDF.

## What the playbook asks for

Six stages run as a loop: Plan, Design, Build, Test, Deploy and Maintain. Each stage ends by committing a file the next stage reads: intent.md, spec.md, plan.md, the diff and its tests, the pull request with its review findings, and the incident record. Humans approve at the gates. Skills are advisory, so a rule with no exceptions also needs a hook or a review pass. The agent that wrote the code never approves it. Detection in production stays deterministic, and a breach becomes the next intent.md.

## Stage by stage

| Stage | Playbook | This design today | Change |
|---|---|---|---|
| Plan | The originator's intent in their own words, committed as intent.md, corrected by them and accepted by the product owner | The intent is the first section of the design file | Split it into its own intent.md in the owner's words, for her to correct and accept |
| Design | Claude writes spec.md from the accepted intent, with areas of concern flagged; the owner reviews it and decides if it goes to build | The design file is the spec; its open questions sit in a separate considerations list | Rename the design as the spec and move the open questions into a flagged-concerns section of it |
| Build | Plan mode first. plan.md names the files, the order of work, the risks and the proof, and is updated in the same commit when the build departs from it | Next step after approval, through the planning skill | Commit plan.md beside the spec, in the playbook's four headings, and keep it in step with the code |
| Build | A CLAUDE.md under a page, with commands and the mistakes Claude repeats; a correction goes in after the second mistake | The repository has a CLAUDE.md; the engine has none | Add a short CLAUDE.md for the engine package |
| Build | Hooks back the policies that must hold: block protected paths, run the formatter and linter after edits | Ruff and mypy in CI only | Add an edit hook that runs Ruff on changed engine files |
| Test | The session checks its own work before a person sees it; tests come first; a hook stops the agent editing tests during a fix | Tests first; the writer reruns the check until it passes | Add the hook that blocks test edits during a fix |
| Test | 20 to 50 real past tasks with accepted outcomes run as evals whenever CLAUDE.md, skills or hooks change; a drop in pass rate blocks the merge | `test` checks each finder against its examples and the owner's samples; `regress` runs on her Mac | Finder `test` already is an eval on the engine's settings. An eval of the writer itself needs model calls, which is the owner's decision 3 |
| Deploy | Review passes on every pull request against spec.md and plan.md, written in REVIEW.md; a person approves through branch protection | No review pass on pull requests; this repository merges on green CI without the owner | The owner's decisions 1 and 2 |
| Deploy | The agent acts up to the gate and cannot pass it | The heal step commits to the patterns repository by itself | Treat each heal action as a pre-approved routine, which the playbook allows at its top tier: written as code, tested and reviewed once before it can run |
| Maintain | A deterministic script watches a metric against a rolling baseline; tiers in a version-controlled file set log, diagnose or propose | Deterministic counts with fixed thresholds in code | Move the thresholds (three pieces, five keeps, 14 days, three changes a day) into one versioned settings file |
| Maintain | Every artifact has one named source of truth | Copies of the design sit in the project folder as well as the repository | The repository copy is the source; the others are copies |
| All | Each play names a leading and a lagging measure | The success line only | Leading: hits per check and rewrites per hit. Lagging: the owner's flags per piece, and repeat flags on one pattern |

## Where the design already matches

- The pattern entries play the part of the playbook's skills: advisory text the writer reads before writing. The check plays the part of the hook: a deterministic gate behind them.
- Detection uses no model, as the Maintain stage requires.
- A line the owner flags becomes a permanent example, as the playbook turns each incident into a permanent eval.
- The autonomy levels match the playbook's tiers: report, propose, then act only through gated routes.

## Known gap

In Claude.ai a skill cannot be backed by a hook, so the check there runs only when the model calls the Hub tool. The playbook says such a rule needs a deterministic layer. Saves of Hub records will refuse text with open hits; files and artifacts made in Claude.ai have no such gate. The report names this gap.

## The owner's decisions

1. Merging the engine's pull requests: the playbook has a person approve every merge through branch protection; this repository's rules let Claude merge on green CI.
2. A review pass on each engine pull request, against the spec and the plan, through the repository's existing GitHub review. This reviews code, not her writing.
3. A writer eval: 20 to 50 of her past writing tasks run through the model on a schedule, which costs API spend each run.

## Other principle lists

A pasted specification named four "Anthropic AI-native SDLC principles": Context Architecture, Deterministic Tooling Gates, Invariant-Driven Test Verification and Ephemeral Sub-Agent Isolation. None of the four names appears in the playbook or on its article page, and a search found no Anthropic source for them. Its MAPE-K label for the self-operating loop comes from IBM's autonomic computing work, not from Anthropic.
