# Maintaining the resource repair record

Read the [parent guidance](../AGENTS.md) and the
[maintenance index](README.md) before editing this directory.

Preserve the [historical repair record](template-resource-link-repair.json) when
bundled resources change. Its paths and before and after hashes describe the
recorded repair. For a new repair, review the affected guides under
[`_template_resources/infrastructure/`](../../_template_resources/infrastructure/README.md),
resolve local and upstream targets at the relevant revisions, and record
before and after hashes for the affected paths. Review the
[publication-tree inventory](../../.template-publication-tree.json) for ownership
before changing imported files.
