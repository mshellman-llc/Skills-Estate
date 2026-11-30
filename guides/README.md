# Skill guide pages

This folder holds the guide page for each skill: the long page that teaches a reader to use it. The `write-skill-guide-page` skill writes them. They are not runtime material. No plugin, task package or shared-assembly hash includes this folder, so adding or editing a page never changes a release.

Each page lives at `guides/<skill-id>/`, where `<skill-id>` is the source workflow's folder name under `skills/`. The folder holds the page's content file and the built page.

A guide page is different from a guide record. The guide record is the short entry in `config/skill-guide.json` that the skills map and the site read. A guide page draws on that record and on one recorded run from `showcase/`.

A page is shared or published only when the owner says so.
