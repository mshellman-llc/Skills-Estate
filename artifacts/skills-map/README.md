# Skills Estate map

[Open the current Skills Estate site](https://megan-skills-estate.livelaughcod-8893.chatgpt.site).

Browse the workflows by work group, sort their names, and copy links to the matching GitHub groups. The site opens directly in a browser.

Each overview explains the task and when to use it. It lists what to provide and what the skill produces, followed by an example request. Open the setup and sharing details when needed. [The reuse review](../../browse/reuse-review.md) separates general-use methods from workflows that need personal context and lists personal references that need attention before sharing.

The catalog identifies primary task packages. It records their included modes and the supporting modules they need. The [naming convention](../../policies/naming.md) defines identifiers for public workflows and supporting modules.

The reader hides the repeated title and generic build-card preamble. Managed policy blocks and comments outside code are also omitted. Connection excerpts and print views use the same cleaned text. Exact Markdown remains in Source and files and in downloaded packages. Rendering never executes source HTML.


## Portable owner kit and website exports

Download **skills-estate-portable** from a successful main [verification run](https://github.com/mshellman-llc/Skills-Estate/actions/workflows/verify.yml). It contains three ZIPs:

- `skills-estate-owner.zip`: the complete local catalog, show/hide manager and launcher. Unzip, then open `open-map.command` on macOS or run `python3 viewer.py --settings visibility.json --open`. Python 3.10 or later is required. Initial refresh uses an authenticated GitHub CLI; if unavailable, the existing snapshot remains usable.
- `skills-estate-estate.zip`: the selected Skills Estate website, with its reusable component and export manifest.
- `skills-estate-portfolio.zip`: the independently selected portfolio website. Its selection comes from `config/skills-publication.json`, where the portfolio target already marks most entries visible. Newly discovered IDs start hidden.

In the owner kit, choose **Manage content**. Set visibility separately for Skills Estate and Portfolio. Filter by content type or work group, select rows for bulk actions, and set downloads, featured placement and order for each destination. Preview checks the current draft; save persists choices locally with revision protection and a previous-save restore. Export produces a new filtered website ZIP. Public exports leave out excluded records. The owner manager and its settings stay in the owner kit.

The [portfolio integration guide](INTEGRATION.md) includes a working HTML component example and the boundary for future Railway/Supabase integration. No portfolio framework or hosting account is created by this project.

From a checkout, build the portable artifacts after rebuilding the map:

```sh
python3 artifacts/skills-map/package_portable.py --output .local/portable
```

Add `--packages dist` only when the built release's source commit matches the catalog baseline. Actions does this on main after building task packages. Exports reject mismatched revisions and package hashes; without matching packages, task ZIP controls are omitted. Individual Markdown downloads and published plugin links follow their own per-item controls. There is no CSV export.

The show/hide configuration is `config/skills-publication.json`. It controls website presentation and does not change installed plugins or task dependencies. Salesforce development, career, and personal skills remain separate installable plugins. Newly discovered IDs default to hidden, and a workflow with a hidden required skill is omitted with a report in the owner preview. Website settings are excluded from the plugin version fingerprint and runtime packages.

## Maintain the reader guides

`config/skill-guide.json` holds the reader-facing summaries and the reviewed entrypoint hashes. Review a guide against its source after changing the entrypoint. An unmatched hash makes the map show current source excerpts and a review notice instead of the old guide. Keep the full instructions and downloads unchanged when editing a summary.

`tools/skill_guide.py` checks workflows and their supporting files for named personal references. Its scan also covers declared runtime dependencies and shared policies. It separates examples and tests from workflow text. The audience classification describes intended use; it does not certify that a package works in another environment. The sharing review also identifies shared policy wording copied into every assembled package.

Regenerate the GitHub review with `python3 tools/skill_guide.py --report`. Source or policy changes require reviewing the findings. A catalog change affects the map. Installation and promotion have their own workflows; generalizing a personal skill requires reviewing its inputs and behavior.

## Show examples

Each skill's Examples section draws on recorded runs in [`showcase/`](../../showcase/README.md). A run includes the request and inputs alongside the resulting output. Fictional and redacted real examples carry different labels. An example recorded against an older SKILL.md stays visible with a "From an older version" label. The "With examples" filter finds skills with recorded examples. Examples never enter a plugin or task package.

## Refresh the site

Ask Codex to refresh the Skills Estate site from GitHub. Retrieve a passing build for current main and verify its workflow and group data. Update the existing Site, then confirm which GitHub revision it serves.

Site identity: `appgprj_6ae246ca64f88191af4dfb318b704b65`. Preserve its existing audience and access controls. Read the Site source README and `.openai/hosting.json` before updating it. Reuse this identity rather than creating another Site. Resolve the local checkout through the private workspace configuration.

The Site's page is the `skills-estate-site` artifact from the latest passing main run, built by [the site builder](../skills-site/README.md).

GitHub main at `mshellman-llc/Skills-Estate` remains the source of truth. The Site is a published snapshot refreshed on request. GitHub Actions rebuilds the downloadable map and group collections on every main update.

## Share a group

[Browse the groups on GitHub](../../browse/README.md). Each group has a link and a collection of complete task packages. Download `skill-collections` from the [latest successful main workflow](https://github.com/mshellman-llc/Skills-Estate/actions/workflows/verify.yml). Repository access is required for GitHub links.

## Maintain the groups

`config/skill-groups.json` is the shared source for the map and GitHub browse pages. Each source workflow has one group. Optional local skills are declared separately. `config/skill-catalog.json` continues to control task packaging and merged modes.

After adding or moving a workflow between groups, run:

```sh
python3 tools/browse.py
python3 artifacts/skills-map/build.py --base PUBLISHED_COMMIT
```

Commit the group configuration and generated browse pages with the source change. CI rejects missing or duplicate group assignments and stale browse pages. The workflow rebuilds the map before testing and uploading it on every main update. It also supports manual runs.

## Source and build

The builder requires an explicit published base commit reachable from `--published-ref` (default `refs/remotes/origin/main`). Fetch that ref before building locally. For branch previews, compare with the published main baseline; local changes remain labeled. The builder does no network work.

```sh
git fetch origin main
python3 artifacts/skills-map/build.py --base PUBLISHED_COMMIT
python3 tools/browse.py --check
python3 tools/estate.py validate
python3 -m unittest discover -s tests -v
python3 tools/estate.py sync
python3 tools/browse.py --bundle
```

`sync` refreshes candidate build and package ZIPs. The group bundler uses those complete task ZIPs, including their existing dependencies and modes. Collection manifests record the source hash and ZIP hashes. Package readiness follows the current catalog and release gates.

Each mapped workflow retains its exact entrypoint Markdown and hash. Connections quote literal skill-name references from those instructions. Supporting files are inventoried; their contents remain in the skill packages. Families and suggested routes support navigation; the instructions determine which workflow applies.

The map uses LiveLaughCode Day roles: a white page, white panels separated by a hairline and a soft shadow, near-black text and links, grey control borders and a navy focus ring. It keeps the bundled Inter fonts. Skill rows expand in place. The overview and instructions stay visible with the examples; connections and source files follow in the same expansion. Section shortcuts scroll to their headings without hiding any content. Status and audience badges are removed. Secondary filters and sharing details remain available on demand. Nineteen suggested workflows cover the work groups shown in the map. Each gives starting inputs, a request to copy, the reason for each step and the result to expect. These suggested paths are separate from recorded skill examples.

The claude.ai artifact viewer cannot save files, so the copy published there is built without download buttons or download code:

```bash
python3 artifacts/skills-map/build.py --base origin/main --no-downloads --output <scratch path>/skills-map.html
```

The default build, which the local viewer and the hosted site use, keeps the "Download SKILL.md" and "Download skill packages" buttons. The template marks those parts with `<!--downloads-->` and `/*downloads*/` comments.

## Verify updates

`tests/test_map_updates.py` checks whether an artifact matches current main. It rejects stale or expired artifacts and changed data, and covers interrupted updates and localhost request checks. `tests/test_skill_groups.py` verifies complete group assignment and package-mode links. Browser checks open every readable view and verify exact source downloads. They check filtering and keyboard behavior. They verify complete package downloads and inspect narrow screens and print output.

The local viewer binds only to loopback. Update requests require the same origin and a per-run token. GitHub authentication remains in `gh`; no credentials are embedded in the HTML.

## Download task packages

The hosted map downloads the complete task ZIPs for the filtered workflows. Shared runtime modules travel inside their owning tasks; workflows without a catalog task package are listed in the download notes. Each package is checked against the release manifest from the same successful GitHub run as the map. The outer ZIP includes an inventory of the selected workflows with package hashes. Installation notes travel with it. Downloading candidates does not install or promote them.
