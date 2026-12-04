# Template resource maintenance

The [link repair record](template-resource-link-repair.json) documents a
one-time repair of links in the bundled Template infrastructure guides. It
records the destination base and tree, historical Template revision, and each
changed file’s before and after Git blob IDs, SHA-256 digests, and rewritten
link targets.

Use the [export manifest](../../.template-export.json) to identify the imported
Template source and the [publication-tree inventory](../../.template-publication-tree.json)
to identify managed paths and their recorded hashes. See the
[standalone guide](../standalone.md) for project setup and the
[rendering guide](../rendering_pipeline.md) for reader verification.
