---
name: write-skill-guide-page
description: "Write the public guide page for one skill from its reviewed guide record and a recorded run: what it does, how it works, setup, inputs, the request to type, what comes back, a case study, common mistakes and related skills. Sends a nine-line section plan first and builds the page in the selected brand profile. Use when a skill needs its guide page or the page needs a refresh after the skill changed. Not for changing a guide record or recording a showcase run (maintain-skills-estate), articles and case studies for publication (publish-content) or a site covering a group of skills (build-interactive-explorer). Does not publish or share anything."
---

# Write skill guide page

Each run of this workflow produces one reader page. Its sources are an entry in `config/skill-guide.json` and a run saved in `showcase/`.

Two terms stay apart here. The guide record is that short entry. The guide page is the long page written from it.

## When to use

- Someone asks for the guide page of a named skill, or asks to refresh one because its skill file is newer.
- A new skill is ready for readers and needs its guide page.

## When NOT to use

- To change a guide record, add a skill or record a showcase run, use `maintain-skills-estate`.
- For an article, a review or a case study meant for publication, use `publish-content`.
- For a portfolio case study of the owner's work, use `write-portfolio-case-study`.
- For one site that spans several skills or a whole project, use `build-interactive-explorer`.

## Required inputs

- The skill's identifier and the checkout that holds it.
- Optional: a real run to feature, a link where readers can get the skill and a brand profile.

## Workflow

### 1. Collect the sources

Run the collector from this skill's directory:

```sh
python3 scripts/guide_plan.py --repo /path/to/checkout --skill SKILL_ID
```

It prints four things: the guide record, the recorded runs with their source kind, a note when the skill file is newer than the reviewed record and a section plan of nine lines. Then read the skill's `SKILL.md`, the files it links for the behavior the page describes and the chosen run in full. A skill with no guide record is planned from its `SKILL.md` alone. The plan says so.

### 2. Choose the run

Before choosing, look in the owner's project records for the work the skill was made for. A skill usually began as real work, and that work is the strongest example. Client work needs the owner's approval and has the client's name and details removed.

Then use the first source that exists.

1. A recorded run marked `real-owned` or `real-redacted` in `showcase/`.
2. A real run the owner names. Add it to `showcase/` under the rules in `showcase/README.md`: the owner approves it and `approvedBy` records the name.
3. A run marked `fictional`. The page labels it as a sample.

Never write or polish a run's output by hand. With no recorded run, ask for one on line 7.

### 3. Send the section plan and wait

The plan is the one stop in this workflow. Every section starts as included. Fill each of the nine lines with include or omit and the part that will show the content. Line 7 names the run.

Leave a section out only when the skill has none of that content:

- Before your first use: no install step, profile, connector or one-time setup.
- How it works: the skill has one step and never pauses for an answer.
- Common mistakes: fewer than two, counted from the skill's refusal rules, its missing-input rules and the recorded run.
- Works with: the skill names no other skill to use before it, after it or in its place.

What the skill does, What it needs, Using the skill and What you receive always appear. Content you could not find becomes a question on its line. It is never a reason to omit the section.

Send the plan in one message. Proceed on "go" or on changes given by line number. When no one can answer, include every section, state that reading at the top of the draft and mark the page as a draft.

### 4. Write the content

Read [the section definitions](references/sections.md) and write each included section from its named sources.

- A part that shows the content replaces the prose. Text beside it adds only what the part cannot show.
- Content with no shape stays as two or three sentences.
- What you receive quotes or pictures real output from the run. Using the skill gives the request as typed.
- How it works marks each point where the skill stops for the reader. Using the skill says what the reader does at that point.
- The case study's heading names what happened in the run.
- Draw any architecture, schema, system design or sequence the skill relies on. A technical diagram is an expected part of a guide page.
- Explain each term of the trade where it first appears, and spell out an abbreviation the request uses.
- Before the case study shows any output, say in two sentences who and what it involves.
- Show the real deliverable. What you receive and the case study show the page, file or screen the run produced, running live on the guide page as it is. Never use a screenshot or any other picture of it. Never redraw it, restyle it or build a stand-in for it. Put the real before beside it when one exists. Add up to four headline figures from the run.
- When the real deliverable cannot be shown, say so on its line of the plan and ask.
- Write for the person who will use the result. Say what they see and what they can do with it. Leave out file names, script names and record codes unless the reader has to type them.
- Keep every diagram, table and tab label readable at phone width.

### 5. Build the page

Build with the brand profile that `manage-brand-profile` resolves. Start from the profile's guide page recipe when it has one and use its components for each part. With the neutral profile, use plain tables, ordered lists, figures and disclosure elements.

The page is one full page. Every section sits in one column, in order, with a contents list beside it. Do not split the sections into tabs or views. Save the content and the page under `guides/SKILL_ID/` in the checkout.

### 6. Review and hand over

Run the `writing` skill's scan on the text extracted from the built page and fix its findings. Show the owner the draft.

When the owner says the page is going out, the `writing` skill's review for outgoing copy runs once, with the list of private details that must not appear. This skill never publishes or shares a page.

## Failure patterns

- **A section dropped for lack of effort.** The plan lists nine lines so each omission is visible and carries a reason.
- **A section filled with nothing to say.** A section with no sourced content is left out or raised as a question.
- **A sample presented as real work.** The page states the source kind of its run.
- **Prose that repeats a diagram or table.** Remove the paragraph and keep the part.

## Output format

1. **Section plan**: nine lines, sent before any writing.
2. **Guide page**: the content file and the built page, saved where step 5 says.
3. **Recorded run**: a new `showcase/` file when a real run was added.
4. **Completion note**: the sections included and omitted, the run used and its source kind, the scan result and what is still pending.

## Reference files

- `references/sections.md`: for each section, the reader's question, its sources and the part that fits each content shape.
- `scripts/guide_plan.py`: collects a skill's guide record and recorded runs and prints the section plan.
