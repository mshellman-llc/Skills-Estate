# Guide page parts

The page has a title, one opening sentence and these five parts, in this order, on one full page.

Each entry gives the question a reader brings, where the content comes from and what fills it. A name in code font, such as `inputs`, is a field of the skill's guide record in `config/skill-guide.json`. "The example" is the anonymized example data built in step 2.

## Opening sentence

- Question: is this the right skill for my job?
- Sources: `what`, checked against `SKILL.md`.
- Fills it: one sentence that names the skill, what it reads and what it makes. No second sentence about the page.

## 1. What goes in

- Question: what do I hand it?
- Sources: `inputs` and the example's input.
- Fills it: the input itself, shown the way a reader holds it: a table for an export, the text for a transcript, the sheet for a workbook. A box head names it and its size. One line under it says what the input cannot show.

## 2. What comes out

- Question: what will I get back?
- Sources: `outputs` and the output the skill built from the example.
- Fills it: the output, running live as the skill built it, in the page's brand profile. One line before it says how to read it, such as what rows and columns mean. One line after it says where the example came from.

## 3. What the output shows

- Question: why would I use this instead of what I have?
- Sources: `value` and the output's own data.
- Fills it: up to three headline figures, then up to four findings. A figure counts something the output made, such as stories placed or work it found with no ticket. A finding names one thing the input hides and the output shows, in one bold sentence and one plain one, with a button that moves the live output to it. Every number is counted from the output's data.

## 4. Use it on your work

- Question: what do I do first?
- Sources: `example`, `requires`, `preparation` and `expect`, checked against `SKILL.md`.
- Fills it: a numbered list of what the reader brings. The request to copy, in a code block with a copy button. One short paragraph on how the skill decides, using the skill's own rule, and where the reader checks or changes its decisions. One line on where the skill runs.

## 5. Works with

- Question: what do I run before or after it?
- Sources: `preparationSkills` and the skills `SKILL.md` names to run around this one.
- Fills it: one row per skill, labelled "Before this skill" or "After this skill", with one line on what it adds.
