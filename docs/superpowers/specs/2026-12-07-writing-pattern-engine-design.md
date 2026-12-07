# Writing pattern engine design

Status: draft for the owner's approval, 7 December 2026.

## Intent

The owner wants writing an AI produces for her to read as if a person wrote it, and she wants the engine that catches machine habits to evolve as her corrections come in. She also wants it to run itself. Today she finds its failures by reading output, flags them by hand and asks agents to report on what ran. The engine should watch its own results, repair what it can, settle her flags in the conversation where she makes them and keep working across her apps, so that the only things reaching her are her own judgment calls.

Success is a piece of writing she would send without editing, produced without her checking the system that produced it.

## What exists today

It has around 90 rules, a list of 44 fixed phrases, a reviewer agent with two rounds, receipts for every check and a scan of every chat reply. It costs model calls on every run and fills her drive and Hub with records. Its phrase list was built by copying the lines she corrected. It matches those lines and little else, which is why this design replaces it rather than repairing it.

## What a pattern is

A pattern is a named habit of machine-written prose, such as triads in sentence after sentence, a "not X, it's Y" contrast, or a paragraph that ends on a one-line verdict. It is a description of a shape, written so a model can recognise new instances of it. It is never a copy of a corrected line. The corrected lines are kept as examples inside the pattern.

Some patterns are devices that a person also uses. A triad or a closing question is fine once, placed for effect. The fault is using it by default, again and again. Each pattern says when it is allowed.

## Goals

1. Every piece of non-chat writing (files, pages, artifacts, decks, records) is checked against the named patterns before the owner sees it. The writer fixes what the check finds.
2. A correction from the owner becomes engine behaviour in the same conversation, with no manual step on her side.
3. The engine monitors its own results and repairs what it safely can without her.
4. The check is local code. A run uses no model call and writes nothing but one line of counts.
5. The patterns reach the writer before it writes, through the loaded instructions, which leaves the check less to catch.

## Non-goals

- Chat replies. The owner has said the engine does not need to check conversation.
- Fact checking. Facts and sourcing stay with the existing workflow policy.
- Formatting rules such as bold labels on list items. They can live in the same engine as their own group. The design is judged on the prose patterns.
- Detecting whether a text was written by AI.
- A self-healing system for her other tools, such as the Hub, the drive scans and the nightly jobs. She has kept that separate for now. Nothing here should block reusing the loop later.

## Anti-goals

The design fails, even if its code works, when any of these happen:

- A finder is written from one corrected line and only ever matches that line. This is how the current phrase list failed.
- A finder fires on the owner's own writing samples.
- A second agent or model pass is added to check writing.
- A run leaves a receipt, a copy of the text or a Hub record behind.
- The writer weakens the engine by overriding it, since a model favours its own text.
- The instructions every AI loads grow until models stop reading them.
- The owner has to ask whether the engine ran.

## Approaches considered

1. Named pattern library, local finder code, same writer rewrites. Each pattern is a short Markdown entry. Code finds candidate lines cheaply; the writer that produced the draft reads the entry and rewrites or keeps each line in the same turn. This is the owner's model of the engine and the chosen approach.
2. Correction pairs with shape similarity. Each correction is stored as a rejected and accepted line, and code scores new sentences by their similarity to rejected lines. A test on her past corrections caught about half of the rejected sentences and failed on two to four word headings. Storing copies of lines rather than named patterns repeats the old failure. Dropped; its sentence-shape measure may return later as one finder kind.
3. A reviewer model reads every draft. This is the current system. It costs a model call per check, the reviewer shares the writer's habits, and the owner has ruled out extra agents. Dropped.
4. Blocking phrases while the model generates. Research systems suppress overused phrases at sampling time, which needs control of the model. Claude in its hosted apps offers none. Dropped; its method of counting how much more often a model uses a form than people do informs the device rule below.

## Pattern entries

Entries live in their own private git repository on the owner's drive at `05-ai-context/writing/patterns/`, apart from this public repository, which holds only synthetic fixture entries for tests. Every change to an entry is a dated commit that can be reverted. The owner set this layout:

```
05-ai-context/writing/patterns/
  README.md          what the repository is for
  corrections.md     the log of every flagged line
  samples/           her own writing: articles.md, proposals.md, notes.md
  prose/             one file per prose pattern
  formatting/        one file per formatting pattern
```

Her log and samples move here from their current homes, and `sync_corrections.py` and `writing_system.py` follow them.

An entry has a short header of `key: value` lines, then four fixed sections:

```
name: tagline-sentence
group: prose
level: flag
finder: closing_verdict
finder_args: max_words=8
added: 2026-11-17

What it is: a short line that closes a paragraph by summing it up as a verdict. It adds nothing new.
Why it reads as machine-written: it tells the reader what to think of the point instead of making it.
Allowed when: the line states a fact or decision the reader needs, such as a date or an owner.
Examples:
- "<flagged line>" -> cut (<date>)
- "<flagged line>" -> "<her fix>" (<date>)
- "<line that looks like the pattern but meets the allowed case>" -> pass (<date>)
```

The description and the allowed-when line are what the model reads to understand the pattern. The finder only points at candidates.

`level` takes one of four values:

- `describe`: no finder. The writer sees the entry in its instructions and in the check's output, but code cannot find it. Meaning-level patterns stay here, such as a line that would fit any company.
- `judge`: the check lists every unit of the relevant kind (for example every heading) next to the entry, and the writer judges each one. Used where code cannot separate good from bad, as with short headings.
- `device`: a single use passes; a second use within the window counts as a hit. It counts as a hit when the next sentence or list item uses it again, or when it appears more than once per ten sentences in a longer piece.
- `flag`: every finder match is a hit.

## Finders

Finders are named functions in the engine's code, each with tests. An entry chooses a finder and sets its arguments. Examples of finder kinds: `phrase` (a word-boundary regular expression the entry supplies), `closing_verdict` (a paragraph's short last sentence with a linking verb and no name, number or date), `triad` (three parallel items in one sentence), `contrast_reframe` (a negation followed by a correction), `trailing_ing` (a sentence ending in a participle clause), `title_tail` (a heading with a comma followed by a short phrase), `question_close` (a paragraph or piece ending on a question).

A `pass` example resembles the pattern yet fits its allowed-when case. It marks the boundary the finder must respect.

A new finder kind is code and arrives through a pull request with its tests. Choosing a finder and its arguments for an entry is data, kept on the drive.

## Checking a draft

`pattern_check.py check FILE` (or text on standard input) runs with the standard library only. It:

1. Reads Markdown directly. HTML, decks and workbooks go through the existing `extract_review_text.py` first, so the check reads the reader-facing text.
2. Splits the text into units: headings, paragraphs, list items and sentences, each with its line number. Code blocks, block quotes and quoted passages are skipped.
3. Runs each entry's finder at its level and collects hits.
4. Removes hits the writer has already kept with a reason (below).
5. Prints each remaining hit with the line, the pattern name, its description, its allowed-when line and up to two of its examples. It then prints the `judge` lists and the `describe` entries as a short reminder.
6. Appends its counts line (see Monitor) and exits 1 while hits remain, 0 otherwise. `--json` gives the same result for tools.

### What the writer does with a hit

The writer that drafted the text reads the hit and either rewrites the line or keeps it. A rewrite replaces only the flagged sentence and leaves the rest of the paragraph alone. It keeps every name, number and claim the sentence held, since a broad pass asking for more human prose drifts from the meaning. Keeping it means running `pattern_check.py keep` with that line, its pattern and one sentence naming the allowed-when case it meets. A piece may keep one line per pattern; a second keep for the same pattern in the same piece is refused. Keeps are held in a session file outside the drive and expire after a day. Then the writer runs the check again. After two rewrites of the same line the check stops blocking it and names it in its output. A loop cannot run forever.

### Where the check runs

- In Claude Code and Codex, a hook runs the check after a prose file is written or edited, and before an artifact is published, and hands the result back to the model through each app's documented hook fields. Chat replies are not checked.
- Cowork runs the script through its device shell, which has the drive mounted.
- Claude.ai cannot run local scripts. The Hub gains a `check_writing` tool that runs the same script where the Hub runs and returns the same result. The loaded instructions tell the model to call it before it makes a file or artifact. Nothing can force the call there.
- Sessions without the drive, such as cloud sessions, use the Hub tools for both the check and flags.
- The Hub's `write_record` and `bulk_edit_records` today require a full-review receipt from the old checker. They change to run the new check on the content and refuse a save while hits remain.

### How it ships

The engine ships in the `estate-writing` plugin, which already carries the writing skill. The plugin adds the check script and the Claude Code hooks, since a skill on its own is advisory and the hooks are what make the check run. For Claude.ai and cloud sessions, the Hub's new check and flag tools sit on the Hub's existing MCP server; no new MCP server is added. Codex does not read Claude plugins, so the installer adds its hook. Pattern entries, the correction log and the samples stay in the private patterns repository and never enter the plugin, whose repository is public.

### Loaded instructions

`writing_system.py build` adds a patterns block to the text every AI loads (the home instruction files and the core file Claude.ai reads through the Hub). It holds one line per entry, with its allowed-when case and one example. Entries are ranked by their hits and flags over the last 90 days and the block takes the top twelve. Ranking by hits as well as flags puts first the patterns the writer keeps producing. The block stays under 250 words. Every other entry is still checked by code. This block replaces the current "corrections she made" section, which pairs her notes with old rule text and has no before and after lines.

## The self-operating loop

The engine runs a loop of four parts. Each part names what code does without the owner and what still reaches her.

### Monitor

Each check appends one line to a counts file on the machine that ran it: the date, the app, the file type, and for each hit its pattern and whether the writer rewrote or kept it. In apps with hooks, the hook also counts prose files written, so files that were never checked show up. The line holds no text from the piece. Lines older than 90 days are dropped when the file is next written. The Hub keeps its own counts file for checks made through it.

Claude.ai cannot report files it made without calling the Hub, so the monitor sees only the checks that ran there. That gap is stated in the report rather than hidden.

### Heal

These changes happen without the owner, each as a commit in the patterns folder:

- A finder that matches anything in her writing samples, including samples added later, drops to `describe` until a new finder passes `test`.
- An entry with no hits and no flags in 90 days leaves the loaded block. It stays in the check.
- A line she flags under a pattern whose finder should have caught it is added to the entry's examples, and `test` runs again. If the finder now fails, it is not loosened by hand; the entry is marked as missing that case and listed in the report.
- A rewrite loop on one line stops after two tries, as above.

The writer's keeps never lower a finder, since that would let the writer weaken the engine. The report lists such a finder for the owner to judge instead.

Each self-change commit message is its own write-up: the signal that triggered it, the change, the `test` result and, later, the outcome of its verification. No separate record is kept.

### Resolve

When the owner flags a line, the model in the conversation:

1. Names the pattern. If an entry fits, it says the pattern is known and whether the check should have caught it. If none fits, it proposes a name and a description. If it thinks the line is fine, it says why.
2. Runs `pattern_check.py flag` (or the Hub's `flag_pattern` tool from Claude.ai) with the line, her fix if she gave one, and the entry name or the new entry's text. The example is added to the entry and a row is added to `corrections.md`.
3. A new entry starts at `describe`. When a second flag lands on the same entry, the model proposes a finder and arguments from the existing kinds.
4. `pattern_check.py test` runs before any finder is saved. The finder must match every flagged example in its entry, and must match none of its `pass` examples and nothing in the owner's writing samples. `test` only reports; demotions belong to the heal step. A finder that fails is not saved and the entry stays at `describe`.
5. The entry is live from the next check. The model shows the owner the entry in its reply, where she can reject it.

If she overrules the model's view that a line is fine, her view wins and the line becomes an example.

### Operate

`pattern_check.py report` combines the counts files with the correction log. It lists only exceptions: files written but never checked, apps with no checks in a week, finders the writer keeps overriding, entries marked as missing a case and changes the heal step made. It runs when asked. A model working with the owner reads it at the start of a writing task and mentions an exception only when it bears on that task or when she flags a line. No message, Hub record or receipt is sent when the report changes.

### Scout

Once a month a scheduled, read-only model run looks for machine habits the owner has not flagged yet. It reads the Wikipedia guide "Signs of AI writing" and recent research on machine-written text, such as Shaib et al., "Measuring AI 'Slop' in Text" (arXiv 2509.19163). It drafts each new habit as a candidate entry at `describe` under `candidates/`, with a name, a description, an allowed-when line and outside examples. `test` runs each candidate against her samples, and any candidate that matches her writing is dropped. The model working with her lists the rest at the start of her next writing task, and she approves or ignores each one. An approved candidate becomes a normal entry at `describe` and gains a finder only through her flags. Candidates never block a draft. This is the only model run the engine schedules, and it changes nothing without her approval.

## Limits on self-change

These ideas come from autonomous operations practice, where an engine that changes live systems is held inside fixed limits. They are scaled down here to one person's writing rules.

### Autonomy levels

Each kind of change has a level, and the engine acts only at the level its kind allows:

| Level | Meaning | Changes at this level |
|---|---|---|
| 0, report | The engine notes it in the report and changes nothing | Repeated writer overrides; an app with no checks; a finder missing a case |
| 1, propose | The model proposes it to the owner in the conversation and waits for her | New finder code; rewording an entry outside a flag |
| 2, act on her flag | The model makes it after she flags a line, and it must pass `test` | Adding an entry, adding a finder to an entry, changing finder arguments, raising a level |
| 3, act alone | Made by the heal step alone, inside the policy gate | Adding an example, lowering a level, retiring an entry from the loaded block, reverting a failed change |

The rollout climbs these levels. In the shadow week the engine runs at level 0 only. Levels 2 and 3 switch on once the proof is done.

### Policy gate

Every self-change, whether a model or the heal step makes it, passes a fixed check in code before it is committed. The gate reads the change, not the model's reasoning, and refuses it when:

- its kind is above the level allowed for its source;
- `test` fails;
- it would reword an entry the owner edited herself;
- the heal step has already changed three entries that day.

The gate is ordinary code with its own tests. A model cannot change it; changing it takes a pull request.

### Evidence before acting

One signal is not enough to act on, since a single odd piece is noise. The heal step lowers a level only after the same signal appears in three separate pieces, and the report lists a finder the writer overrides only after five keeps.

### Verification and rollback

A self-change is watched for 14 days, or 20 checks that involve its entry, whichever comes later. If the owner flags more lines under that entry during the window than in the 14 days before the change, the heal step reverts the commit and lists the revert in the report. If the window passes cleanly, the commit message records that it held.

### Breakers on the writer's loop

The check uses no model, so there is no token budget to cap in the engine itself. The writer's rewrite loop has two breakers: a line rewritten twice stops blocking, and a hit that comes back with the same line after a rewrite is reported as a repeat rather than run again.

### Compact output

Models read the check's output and the report, so both are digests: hits with their entry text, exceptions with one line each, never raw counts or logs. The Hub tool returns the same digest.

## Code standards

The repository requires a self-test for every script, run in CI. The new engine adds more, on its own files only:

- Python 3.12, standard library only. No language-processing libraries, so the check stays fast and has nothing to install.
- Type hints on every function, checked with `mypy --strict` in CI.
- `ruff check` and `ruff format` in CI, with a complexity limit of 7 per function.
- No file over 300 lines and no function over 40.
- Tests written before the code. Every finder has tests for a match, a non-match and its allowed-when boundary, all on synthetic fixtures. A speed test checks a synthetic 10,000-word document in under a second.
- One module per job, in a package beside the existing scripts: the command line, the text splitter, the entry reader, the finders grouped by kind, keeps, counts and the policy gate.
- `pattern_check.py regress` runs the engine against the private correction log and samples on the owner's Mac, reports what it caught and missed, and writes nothing. CI cannot run it, since the repository is public.

`policies/skill-standard.md` says checker changes may add checks and must never relax one. That rule is rewritten in the same work, since this design removes the old phrase checks.

## Naming

- Pattern names are lowercase with hyphens, such as `tagline-sentence`, and match the entry's file name.
- Finder functions use lowercase with underscores, such as `closing_verdict`.
- The command line has six subcommands, each a verb: `check`, `keep`, `flag`, `test`, `report` and `regress`.
- Commits in the patterns repository start with their kind, then the pattern name and the reason: `pattern(add)`, `pattern(flag)`, `pattern(demote)`, `pattern(retire)`, `pattern(missing)` or `pattern(revert)`.
- Entries change only through `flag`, `test` and the heal step, never by hand. Examples are appended as single lines at the end of their section, so two sessions can add examples to one entry without a conflict.

## What is removed

Nothing below is removed until the new engine passes the proof step. Removal is its own pull request, and deleting files on the drive waits for the owner's word.

| Piece | What it does today | Why it goes | Replaced by |
|---|---|---|---|
| `rules.md`, about 90 rules | Rule text the checker and reviewer cite | Too long to be read; several rules contradict the current nine lines, and one the owner dropped is still there | Pattern entries plus the nine rule lines |
| `patterns.json`, 44 active phrase patterns | Fixed phrases the scanner matches | Built from copied lines; matches her own writing | Pattern entries; any still-useful shape is migrated as an entry |
| `check.py` line pass, document map, spot audit, claims check and receipts | Model-driven review steps and proof files | Each costs model work and leaves records | `pattern_check.py` |
| `review_policy.py` and the reviewer agent | Runs an independent reviewer for up to two rounds | Extra agent and cost; ruled out by the owner | The writer's own rewrite after the check |
| Publish hold in `hook.py` | Blocks publishing without a full-review receipt | Tied to the reviewer and receipts | A check hook before publishing |
| Reply scan in `hook.py` and the instruction sentence asking for it | Scans every chat reply | Chat is out of scope | Nothing |
| `gate_watch.py` | Runs a headless reviewer on every file in a watched folder | Model cost on every file | A check hook on written files |
| `writing_cost.py` | Weekly cost of the writing checks | Nothing left to measure once checks are free | `pattern_check.py report` |
| `check_selection.py` | Checks selected text from a Mac menu with the old checker | Tied to the old checker | Points at the new check |
| Receipts, state, nightly receipts, hit and writer logs on the drive, about 17,000 files | Records of past checks | Nothing reads them after the change | Nothing; the Hub is checked for references first |
| `tools/house-writing` and `tools/writing_gate.py` | The repository's own prose gate in CI and pre-commit | A second copy of the old approach | The same engine, run in CI with generic entries |

Kept: the correction log, the voice samples, `sync_corrections.py`, `extract_review_text.py`, `rendered_read_guard.py`, `route_check.py`, `install_local.py` and the build and install parts of `writing_system.py`.

## Proof before the old system goes

1. Run the engine on the three past cases on the walkthrough page (course headings on 17 November, a Claude.ai reply on 1 December, a demo script page on 2 December) and report which lines it caught and missed.
2. Run `regress` on the owner's correction log and voice samples and report hits on rejected lines and on her own lines.
3. The owner judges one piece she needs, written with the engine in place.

The engine is ready to replace the old system when:

- a check on a 10,000-word document finishes in under a second;
- `flag`-level finders produce no hits on her finished writing samples, while device counts on her first-draft notes are measured to set the device window rather than banned;
- both runs above have been made and their caught and missed lines reported, with no pass mark set before the first run;
- CI passes with `mypy --strict`, Ruff and the full test suite;
- the owner has judged the piece in the third step.

## Delivery

Three pull requests in this repository, plus one in the Hub's repository:

1. The engine, its finders, counts and report, tests, code standards in CI, and the first entries written to the drive from the correction log.
2. Hooks for both coding apps, the monthly scout, the loaded-instructions block, and the Hub's `check_writing` and `flag_pattern` tools, its counts file and the record-save change.
3. Removal, after the proof step.

## Decisions the owner still holds

- The owner's preferences ask for one independent reviewer for copy leaving her hands. This design has no reviewer agent. That line is hers to keep or drop.
- Deleting the old receipt files on the drive.
- The open questions in the companion considerations document.

## Left to the builder

The exact finder thresholds, the sentence splitter, the session keep file's location, the counts file's location on each machine, the hook matchers for each app, and how entries are cached between runs.
