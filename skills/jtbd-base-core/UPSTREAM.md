# Upstream source

This skill adapts material from the jtbd-base plugin by Stéphane Giraud, version 0.1.0, licensed MIT. The license text is in `LICENSE-UPSTREAM` and stays with every copy.

Upstream repository: https://github.com/yulldesign/jtbd-base, read from the installed plugin on 2026-12-17.

## Files adapted

| SHA-256 at adoption | Upstream path |
|---|---|
| ec86839c37e3fd43534b5fd4c3357ed109dd998cc1e0e705f2c99a4f6ed94568 | reference/rules.md |
| 6e7e16df9e425adb6f62d5fa01a4e1bcb15d04b2f3fcf3c9f8ba91959ccb5048 | skills/setup/schema.md |
| cf1d5ef1798377613dab2abf212a15c22cdcf885a9a76b029d577e3db00334c7 | skills/setup/seed/concepts.md |
| 368fbfaf215bb42052cdeb190f94ce4d55fdce4a21e3b4f5dd64770163103658 | scripts/jtbd_local.py |

## What changed

The rules, schema and concepts became one internal component that every JTBD base skill loads. A Claude Doc backend was added as the default beside Notion and the local vault, with its own table layout, dropdown lists and suggestion-based review. Knowledge Hub recording and the writing check were added. The default vault folder is `jtbd-vault`.
