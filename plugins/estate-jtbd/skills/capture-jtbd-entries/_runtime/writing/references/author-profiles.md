# Writing as another person

Use this file when a piece goes out under the name of someone other than the owner and that person has a confirmed writing profile. It replaces the retired `apply-author-style` and `author-style-runtime` modules. The profile itself is built, corrected and revoked by `manage-writing-profile`; this file only decides whether a profile applies and how it ranks against other requirements. It carries no one's voice.

## Find the profile

Resolve the intended author, audience, purpose and format from the request. Read only a profile that the task supplies or that its owner has authorized for this context. A person's name, a shared account, an installed connector or a familiar path does not authorize reading their material. Do not search unrelated stores for a matching owner.

Read the profile's `person_id`, `authorization.granted`, version and `revoked` fields before using it. With no applicable profile, draft plainly and run the ordinary review. Do not invent the person's preferences, and never substitute another person's profile, scanner or learning store.

## Route before applying anything

Work out six things from the request:

1. Authorship: the profiled person, an organizational voice, or someone else.
2. Mode: written or spoken.
3. Surface: chat, email, document, brief, deck, talk track, call or other.
4. Audience: peer, internal group, leadership, client, prospect or public.
5. Relationship: new, transactional, established or close.
6. Communication job: informing, requesting, correcting, persuading, deciding, setting a boundary, coordinating a group or supporting someone.

Apply the profile only when authorship resolves to the profiled person. Being asked to write in the person's voice settles whether they want the voice; it does not override authorship.

`scripts/route_check.py REQUEST.json PROFILE.json` runs this gate. It prints `apply_profile` and a reason and never returns voice content. Its selftest uses the synthetic profile in `author-profile-fixture.json` beside this file.

## Do not apply the profile when

- another named person is the author, even if the profiled person asked for the draft;
- the text is a quotation or a verbatim excerpt of someone else's words;
- organizational, brand, legal, contractual or regulatory voice governs the artifact;
- the surface, audience or job has no confirmed entry in the profile, including anything in its `insufficient_evidence_for` list; draft plainly rather than extrapolate;
- `revoked` is true or `authorization.granted` is not true.

## Precedence

1. Verified facts, legal meaning and explicit user instruction.
2. Surface, audience and communication job.
3. Governing organizational or artifact requirements.
4. The confirmed personal profile.
5. The prose checks the surface already requires.

A voice adjustment never weakens a scope boundary, changes a fact, drops a qualification the reader needs, or overrides a format requirement ranked above it. A profile cannot require hiding a material limitation. Quotations stay unchanged.

## Load only what the step needs

| Level | What loads | When |
|---|---|---|
| Routing metadata | The profile's `routing` block | Every request, to decide whether the profile applies |
| Base profile | `base_profile.<mode>.core_tendencies` for the resolved mode | Authorship is the profiled person |
| Channel overlay | The one `channel_overlays` entry for this surface, audience and job | Only when that entry exists |
| Examples | Paired before-and-after examples, where the profile store holds them | Only to settle a real ambiguity |

Never load raw evidence while drafting. Raw evidence stays in the builder's narrower store.

## Per-person installs

An install names the profile path, the `person_id` that matches the profile and the runtimes it is cleared for (for example Claude Code, Claude.ai or Cowork). It checks `authorization.granted` and `revoked` before first use and after every profile update, and refuses to apply voice when either check fails. An install never embeds profile content or raw evidence and never falls back to another person's profile. A person's install and profile never ship in an estate plugin.

## Corrections and reporting

Apply a correction throughout the current artifact and session. Persist it only through the person's own profile workflow in `manage-writing-profile`. Report a missing profile or an unrun route check only when it affects the result. Never claim a profile was loaded, a correction saved or a check run without its evidence.
