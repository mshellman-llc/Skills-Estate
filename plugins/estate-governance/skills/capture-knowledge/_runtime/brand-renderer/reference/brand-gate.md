# Brand gate reference

Visual values come from the selected Markdown profile. The estate neutral policy
is packaged at `references/estate/brand.md`; a confirmed project profile can
replace it through `SKILLS_BRAND_PROFILE` or the current project's `brand.md`.

## Draft profiles

A draft profile does not load by default. When the user authorizes it for one
artifact, such as a preview page they will judge before confirming, pass
`allow_draft=True` to `load_profile` (`allowDraft` in the Node loader) or set
`SKILLS_BRAND_ALLOW_DRAFT=1` for that one run, so `tools/brand.py` and the
checkers read it. Only `status: draft` qualifies. The CSS is marked as a draft
and the token provenance records the status. Confirm the profile before reuse.

## Pages whose script fills the template

`parity_audit.py` reads the file as written. A page that fills its headings and
text from a script (an interactive proposal, a roadmap) has an empty `h1` and
none of its names in that file. Audit the page the reader sees instead:

```bash
layout=scripts/layout_check.cjs
node $layout page.html --manifest manifest.json --dump-dom dom.html
python3 scripts/parity_audit.py manifest.json dom.html --strict
```

`--dump-dom` writes the DOM after the scripts ran, as text, never an image. A
page with several states, such as option tabs, names them in the manifest. Each
state is selected by clicking its selector, measured for layout and contrast, and
its DOM is written as `dom.<name>.html`:

```json
"states": [{"name": "version-C", "click": "#tab-C"}],
"phraseStates": {"Also measure how quickly the team responds.": "version-C"}
```

A phrase listed in `phraseStates` is required only in that state: the layout check
looks for it after selecting the state, and `parity_audit.py manifest.json
dom.version-C.html --state version-C` checks it there. Other phrases are checked in
the default state. A manifest phrase must be text the page prints; do not require a
sentence the build never writes.

The parity selector grammar has no attribute selectors. Give a source index
`class="source-index"` so a manifest can name it.

For a roadmap, gate the single-file page from `build-roadmap/scripts/rk_embed.py`.
The four-file bundle fetches `plan.json`, which a file page cannot do, so it
renders an error message instead of the roadmap.

## What the checker enforces

Every literal palette color must resolve to the profile. Renderer compatibility
keys are mapped in `brand/token-roles.json`; their values are compiled at runtime
by the Python and Node loaders. No brand CSS repository or company account is
required. Use `scripts/sync_tokens.py --output tokens.json` only for consumers
that need a snapshot, and `--check tokens.json` to detect drift.

In HTML and SVG the palette check reads styles only: `<style>` and `<script>`
blocks, style attributes, SVG paint attributes and the theme-color meta tag. A
hex value shown as page text, such as a table documenting a client's draft
palette, is content and passes. In a workbook it reads the fills, font colours
and borders of the cell formats in use, conditional formats, and chart and
drawing colours. A workbook font outside the profile's type stacks is a review
flag.

The checker applies the selected border width and radius and checks for title
underlines and long centered body copy. It reports sentence-case and label
tracking issues for review. It does not ban warm colors that the selected profile
allows. The neutral policy has no logo and imposes no footer convention.

## What the artifact decides

Choose page structure, chart encoding, density, and slide composition for the
content and audience. A deck and a workbook can share an identity without using
the same layout. The profile supplies visual values; it does not establish
that a repeated card grid or a particular logo position suits the content.

Use only supplied logo assets, with their recorded usage rights. A profile's
relative asset paths resolve beside that profile. System font stacks need no
font files; explicitly required font files must resolve before rendering.

## Decks and document exports

The DDOC builders can consume the compiled tokens. A supplied template remains
an option when the task requires it. Inspect its palette, fonts, logos, document
properties, and notes for conflicting identity before using it.

Run the checker against generated files, then inspect rendered slides or pages.
The PPTX extractor preserves table text for parity checks; it is not a visual
preview. Re-run parity after content edits so figures and protected qualifiers
remain present in the exported result. The extract wraps the slides in one
`<main>`, so `parity_audit.py` accepts it without hand-wrapping.

## Contrast and limits

Check foreground/background contrast in the actual rendered view. Body text
needs at least 4.5:1 and large text at least 3:1. If a confirmed profile cannot
meet a required use, choose an accessible combination within that profile or
request an explicit profile correction. Do not recreate a historical exception
as permission for unreadable text.

For decks the checker resolves one inherited style: a shape's shadow. A shape
that carries no effect list of its own takes the theme effect its style's
`a:effectRef` index points at (index 0 means none, an empty `a:effectLst` means
none), so a default python-pptx rounded box renders a theme shadow though its
slide XML names none. When the selected profile forbids shadows, the checker
fails such a shape with `SHADOW`; set the shape's effect list empty
(`shape.shadow.inherit = False`) or its `effectRef` index to 0.

The checker does not otherwise evaluate CSS variables, inherited styles, image
colors, or font substitution by viewers. Its
passing result supports the visual review; it cannot replace it.

## Layout check browser

The layout check runs on one named Playwright install. `node scripts/layout_check.cjs --probe`
prints the module path, its version and the Chromium build, and exits 2 when none is
available. The runtime preflight runs that probe and reports a missing browser under
`missing`, so a machine without Playwright no longer reads as ready. Point `PW_MODULE` at the
install (and `PW_CHROMIUM` at its browser when it is not the default) instead of borrowing a
library from another project. Every layout report records the module, version and browser
build it ran on, under `browser`.
