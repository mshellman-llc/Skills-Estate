# Brand Renderer

> Renders and release-gates the requested branded document, deck, workbook, PDF, webpage, email, Slack message, and piece of UI copy after proving the bundled brand and release runtimes are present.

**What it does.** Applies a confirmed brand profile, or the shared neutral policy, and runs the release gates on the result.

**Use it when.** For Word or DOCX documents, PowerPoint or PPTX decks, Excel or XLSX workbooks, PDFs, HTML pages, one-pagers, reports, proposals, emails, Slack messages, and UI copy. Use when creating, reviewing, editing, exporting, or finalizing any branded output.

**Related.** Uses the bundled [`writing`](_runtime/writing/README.md) check and the [`review-deliverable`](_runtime/review-deliverable/README.md) control. The producing workflow owns any Knowledge Hub operation; this renderer does not include that integration.

**Full trigger logic and boundaries:** [SKILL.md](WORKFLOW.md) · tier `core`
