---
name: writing
description: "Write or review every word a person will read, in any format, so it sounds like a person wrote it. Use before returning a document, page, deck, message, interface label, commit message or pull request description, and when asked for writing integrity, a prose pass, a de-AI pass or to humanize text. Checks saved text with the owner's pattern engine, logs wording corrections as patterns, and writes as the owner or as a brand. Code and exact quotations are exempt."
---

Run this module's relative commands from the directory containing this WORKFLOW.md. Resolve that directory to an absolute path first. A command that explicitly names another working directory keeps that requirement. This file is a supporting workflow, not another installed skill entrypoint.


# Writing

Load this skill before writing text for a reader. It is the estate's one writing skill, and other skills send their prose here. It also answers to "writing integrity", "prose pass", "de-AI" and "humanize".

The owner's writing rules and patterns live outside this skill, in a folder the owner keeps. This skill copies none of them.

## How text is checked

The owner's pattern engine does the checking. It is a separate, private tool with its own repository. Each pattern names one habit of machine-written prose, such as a list of three used by default, a "not X, it's Y" reframe or a slogan heading. The engine reads the pattern files from the owner's rules folder and checks a saved file in under a second, with no model call.

Before writing copy, read the habits the engine checks for. On the owner's workstation Claude Code gets the list when a session starts. Elsewhere, run `pattern_check.py habits`, or call the Knowledge Hub's `get_context` or `check_writing` with no text.

Check each revision once. Reuse the result from a hook or the Hub when it covered the same text under the same rules. Check any uncovered passages separately. Choose one of these routes:

1. On the owner's workstation, a Claude Code hook runs the engine after each Markdown or text file Claude writes or edits. Rewrite the lines it reports and settle its questions before moving on.
2. From a shell with the engine checked out, run `python3 pattern_check.py check FILE`. Exit 0 is clean, exit 1 lists lines to rewrite or questions to settle, and exit 2 means the check did not run.
3. Through the Knowledge Hub, call `check_writing` with the text. It returns the same report.

Fix a reported line by rewriting the sentence. Swapping one word for a synonym leaves the habit in place. When a hit is a deliberate choice, such as three items that are three legal tiers, keep it with `pattern_check.py keep` and a reason.

A pattern at level `ask` holds a question instead of a wording rule. Read every line against each question once and rewrite the lines that fail. Then answer with `pattern_check.py answer`, or with `answers` in `check_writing`: give a reason for each picked line that stays, and name the habits no line shows. Settle the questions yourself and never pass them to the owner. A good draft passes unchanged.

When a line claims something nothing supports, say what is true or cut the line. Change the wording only, and keep the steps and scope. Never add a note or section about what is missing unless the owner or the reader asks for one.

When no route can reach the engine, read the text against the rules folder yourself and say the check did not run.

## Scope

The rules cover text in every format: documents, pages, decks and speaker notes, headings, table cells, captions, chart labels, interface text, emails, posts, bios, commit messages, pull request descriptions and résumé lines. For a rendered page, workbook or deck, check the text a reader sees, not the markup.

Code and code comments are exempt, and so are quotations kept word for word. A label or message string inside code is in scope.

## Choose the mode

1. Review is the default. Apply the rules folder and the engine to the text.
2. Write as the owner when the piece goes out under the owner's name. Read `voice-profile.md` in the rules folder.
3. Write as a brand for a piece published under that brand. Use the brand's voice file when it exists; when it does not, ask which voice applies.
4. Learn when the owner corrects wording. Apply the fix to every affected passage, then log it as a pattern (below).

To write as another person, use their confirmed profile only, following [references/author-profiles.md](references/author-profiles.md). With no confirmed profile, draft plainly.

## Log a correction as a pattern

A pattern is a general habit, never a copy of the one line the owner fixed. When the owner flags wording:

1. Name the habit. Use an existing pattern when one fits. A flag under an unknown name lists the patterns that exist and saves nothing.
2. When none fits, describe the wider habit in one sentence, give it a short name and write the question a writer should ask of each line.
3. Log it with `pattern_check.py flag --line "..." --pattern NAME --fix "..."`, or call `flag_pattern` through the Hub. A new pattern also needs `--what`, `--question`, `--closest` and at least three `--like` lines that show the habit in other kinds of writing. The engine adds the line as an example and records the correction. The habit works from the next check, with nothing for the owner to approve.
4. Tell the owner the pattern's name in one line.

When the owner says a line was fine, record it with `pattern_check.py clear` or the Hub's `clear_line`.

A flag can create a pattern at level `ask` or turn a reminder into one. It leaves a wording rule's level and finder as they are.

## Set the register

For each piece, note the channel, who reads it, what they already know and what they must do. Those four answers set its length, structure and formality.

## Report

In ordinary work, fix the wording and deliver it without describing the check. When asked, say whether the engine ran and what it reported. An AI-detector score is never a pass or a fail.

## Instruction files

`scripts/writing_system.py instructions` builds the owner's Claude Code and Codex instruction files from one source, `instructions.md` beside the rules folder. With `--install` it writes them into `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`, keeping every line outside its own block and a backup of the previous file.
