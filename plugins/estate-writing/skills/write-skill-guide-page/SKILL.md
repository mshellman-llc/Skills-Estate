---
name: write-skill-guide-page
description: "Write the public guide page for one skill: what you give it, what it makes (built by the skill and running live on the page), what that output shows, how to use it, and the skills that go with it. Sends a five-line plan first, builds the example with the skill itself from anonymized example data, and builds the page in the selected brand profile. Use when a skill needs its guide page or the page needs a refresh after the skill changed. Not for changing a guide record or recording a showcase run (maintain-skills-estate), articles and case studies for publication (publish-content) or a site covering a group of skills (build-interactive-explorer). Does not publish or share anything."
---

# Write skill guide page

Each run of this workflow produces one reader page for one skill. The page proves the skill's value by showing what goes in, what the skill makes from it and what that output lets a reader see. The skill's own output is the center of the page.

Two terms stay apart here. The guide record is the short entry in `config/skill-guide.json`. The guide page is the page written for a reader.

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
- Optional: a run or piece of the owner's work to base the example on, a link where readers can get the skill and a brand profile.

## The page

The page has a title, one opening sentence and five parts, in this order, on one full page. Do not split them into tabs or views, and do not add sections.

1. What goes in: the input the skill reads, shown as a reader would hand it over, such as a ticket list or a transcript. One line under it says what that input cannot show on its own.
2. What comes out: the deliverable the skill made from that input, running live on the page as the skill built it. One line under it says the example is based on client work, cut down, with names changed, when it is.
3. What the output shows: up to three headline figures, then up to four findings. Each finding names one thing the output makes visible that the input hides, and has a button that moves the live output to that spot: a filter, a story, a section.
4. Use it on your work: the things the reader brings, as a numbered list. The request to copy. A short paragraph on how the skill decides, in the words of its `SKILL.md`, and where the reader can check or change what it decided. Where the skill runs.
5. Works with: the skills to run before and after this one, one line each.

The opening sentence says what the skill does with the input, in plain words: "The build-moscow-story-map skill for Claude reads a release's tickets from a tracker export and lays them out by the steps of the work."

## Workflow

### 1. Collect the sources

Run the collector from this skill's directory:

```sh
python3 scripts/guide_plan.py --repo /path/to/checkout --skill SKILL_ID
```

It prints the guide record, the recorded runs with their source kind, a note when the skill file is newer than the reviewed record, and the five-line plan. Then read the skill's `SKILL.md` and the files it links for the behavior the page describes. Every claim on the page about what the skill does comes from `SKILL.md`, not from the guide record alone.

### 2. Find the example

Look in the owner's project records for the work the skill was made for, before anything else. A skill usually began as real work, and that work makes the strongest example. Then a recorded run in `showcase/`, then a run the owner names. Use a fictional example only when none of these exists, and label it as a sample.

Build the example data from that work:

- Remove the client's name, people, products, ticket numbers, dates and any word that points to the client's industry.
- Cut it down to what a reader can take in: about 30 items, not the full set.
- Add items only to make the value visible, such as open work in the coming sprints, and say on the page that the example is cut down with names changed.
- Make the data obey the skill's own rules. Every value in it must be one the skill would produce, down to each reason and workaround.

Client work needs the owner's approval. Keep the example data and the built page out of any public repository.

### 3. Build the output with the skill

Run the skill itself, or its scripts, on the example data to make the deliverable. Render it in the brand profile that `manage-brand-profile` resolves, the same profile as the page. Run the skill's own checks on it.

Never use a screenshot or any other picture of the output. Never build a stand-in for it either, by hand or by restyling it. When the output is a file rather than a page, show it the way a reader opens it. When it cannot be shown live, say so on line 2 of the plan and ask.

### 4. Send the plan and wait

The plan is the one stop in this workflow. Send the five lines in one message, each saying what will fill that part. Proceed on "go" or on changes given by line number. When no one can answer, build the page, state that reading at the top and mark it as a draft.

### 5. Write and build the page

Read [the part definitions](references/sections.md).

- Compute every figure and finding from the output's own data. Count what is on the page.
- Write for the person who will use the result. Say what they see and what they can do. Leave out file names and record codes unless the reader has to type them.
- Use one name for each thing across the page and the output: one name per role, per story, per state.
- Explain a term of the trade where it first appears.
- Build with the profile's guide page recipe and its components. With the neutral profile, use plain tables and ordered lists.
- Keep every part readable at phone width, and make each finding's button work on a phone.

Save the page in the owner's working folder, never in a public repository.

### 6. Check and hand over

1. Click every button and filter on desktop and phone width, and confirm no errors.
2. Extract every word a viewer can see, including each panel of the output, and run the `writing` skill's engine on all of it. Fix its findings and read the lines it leaves to you.
3. Check each claim about the skill against `SKILL.md`, and each figure against the output's data.
4. Show the owner the draft.

When the owner says the page is going out, the `writing` skill's review for outgoing copy runs once. This skill never publishes or shares a page.

## Failure patterns

- A picture or stand-in for the output: The output on the page is the one the skill built, running live.
- A section added to fill a pattern: The page has the five parts and nothing else.
- A claim the skill does not support: The page says the skill reads a tracker when it reads an export, or that it decides something its `SKILL.md` leaves to the team.
- An example that names the client: A product, a role title, a date or an industry word can name the client as clearly as its name.
- A figure that disagrees with the output: Recount from the output's data after every change to the example.

## Output format

1. Plan: five lines, sent before the page is built.
2. Guide page: the built page and its example data, in the owner's working folder.
3. Completion note: the example's source, what was cut or added, the checks that ran and what is still pending.

## Reference files

- `references/sections.md`: what fills each part, and where its content comes from.
- `scripts/guide_plan.py`: collects a skill's guide record and recorded runs and prints the five-line plan.

## Shared standards

Apply the [shared workflow](references/estate/workflow.md) and [writing standard](references/estate/writing.md).
