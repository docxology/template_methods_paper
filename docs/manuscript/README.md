# `template_methods_paper` — Manuscript

The manuscript for the methods-specification-DSL exemplar. It describes a
controlled-method specification language in prose and references the
compiled-plan table and figure produced by the thin analysis script — every
numeric claim is a `{{TOKEN}}` traceable to a tested function in
`src/template_methods_paper/methods_dsl/`.

## Manuscript Structure

The `docs/manuscript/` directory contains the raw markdown the renderer
(`infrastructure/rendering/pdf_renderer.py`) transforms into the final PDF:

- `00_abstract.md`: Abstract — the DSL's design and the headline numbers.
- `01_introduction.md`: Why a methods paper needs its own DSL; what generalizes from BPL.
- `02_methodology.md`: Vocabulary, units, model, staged gates, compiler, export, trust.
- `03_results.md`: The compiled-plan table and step-count figure.
- `04_conclusion.md`: What the DSL guarantees.
- `05_experimental_setup.md`: Controlled vocabulary, worked examples, environment, reproduction commands.
- `06_reproducibility.md`: Artifact inventory and regeneration commands.
- `07_scope_and_related_work.md`: Scope limits and positioning against BPL.

## Architecture

```mermaid
graph TD
    classDef project fill:#e1f5fe,stroke:#0277bd,stroke-width:2px;
    classDef infra fill:#f5f5f5,stroke:#333,stroke-width:2px;

    Script["scripts/methods_analysis.py"]:::project
    Lib["src/template_methods_paper/methods_dsl/*"]:::project
    GMV["scripts/z_generate_manuscript_variables.py"]:::project
    Manuscript["docs/manuscript/*.md"]:::project
    Rendering["infrastructure.rendering"]:::infra

    Script -->|calls| Lib
    Script -->|writes exports + reports + figure| Out["output/data + output/reports + output/figures"]:::project
    GMV -->|reads| Out
    GMV -->|resolves TOKENs in| Manuscript
    Manuscript -->|compiled by| Rendering
    Rendering -->|produces| PDF["output/.../pdf/...combined.pdf"]:::project
```

## Quick Start

```bash
# From repository root
uv run python projects/templates/template_methods_paper/scripts/methods_analysis.py
uv run python projects/templates/template_methods_paper/scripts/z_generate_manuscript_variables.py
uv run python scripts/pipeline/stage_03_render.py --project templates/template_methods_paper
```

## AI Agent Directives

If you are an AI agent operating in this repository, read [`AGENTS.md`](AGENTS.md)
before editing — it defines the zero-mock testing constraints and the
token/figure protocol.

## See also

- [`SYNTAX.md`](SYNTAX.md) — Pandoc citation / `{{TOKEN}}` / cross-reference conventions.
- [`../../../docs/guides/manuscript-semantics.md`](https://github.com/docxology/template/blob/main/docs/guides/manuscript-semantics.md) — Repository-wide manuscript semantics.
- [Monorepo projects guide](https://github.com/docxology/template/blob/main/projects/AGENTS.md#permanent-canonical-exemplars) — public exemplar roster.

## Public-repository standard

Edit the numbered Markdown templates here. The ordered `files` list in
`config.yaml` points at generated copies under `resolved/`. From the standalone
repository root, run the following after changing a section or analysis input.

```bash
uv run --no-sync python scripts/methods_analysis.py
uv run --no-sync python scripts/z_generate_manuscript_variables.py
uv run --no-sync python scripts/render_manuscript.py --root . --validate-only
uv run --no-sync python scripts/render_manuscript.py --root . --formats md,html
uv run --no-sync python scripts/render_manuscript.py --root . --check
```

Hydration writes the pipeline tree under `output/manuscript/` and refreshes the
standalone sections. Use `--snapshot-only` on the hydration command to replay
the saved build variables when only the standalone copies need rebuilding.
Validation compares the copies with their templates and saved values, checks
the configuration and analysis values against the current inputs, and verifies
local links in this guide and the configured sections. A replay preserves the
recorded build environment and artifact counts. If an analysis value changes,
run full hydration before rendering. The `--allow-draft` option leaves the
tracked sections untouched and permits fallback values under `output/`.
