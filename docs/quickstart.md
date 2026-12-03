# Quickstart

Use Git and uv. The default contributor runtime is Python 3.14.
The same development lock passes the native suite on Python 3.14
and 3.15, and the package supports Python 3.12 or newer. The tests
and analysis run in the project's locked Python environment.
The analysis scripts and their integration tests import shared code from
a separate, pinned Template checkout.

From the root of the methods-paper checkout, clone the pinned Template source and register
a separate copy of the current project commit. Hydration runs inside the
renderer’s project boundary and requires a physical working-project checkout.

```bash
project_root="$(pwd -P)"
git clone https://github.com/docxology/template.git ../template-renderer
renderer_root="$(cd ../template-renderer && pwd -P)"
git -C "$renderer_root" checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
mkdir -p "$renderer_root/projects/working"
git clone "$project_root" "$renderer_root/projects/working/template_methods_paper"
cd "$renderer_root/projects/working/template_methods_paper"
git checkout --detach
```

Install the project's locked development dependencies and run the project tests.

```bash
uv sync --locked --extra dev --python 3.14
export PYTHONPATH="$renderer_root"
uv run --no-sync pytest tests --cov=src/template_methods_paper --cov-fail-under=90
```

The test suite imports `template_methods_paper`. Coverage targets
`src/template_methods_paper/`.
To use Python 3.15, pass `--python 3.15` to both `uv sync` and `uv run`.

For a clean regeneration, move the tracked `output/` out of the way in
this working checkout before running the generators. Then generate the
analysis outputs and hydrate the manuscript.

```bash
uv run --no-sync python scripts/methods_analysis.py
uv run --no-sync python scripts/z_generate_manuscript_variables.py
```

## Render and validate

When you are ready to build the reader files, install the pinned renderer's
locked environment.

```bash
(cd "$renderer_root" && uv sync --locked --no-dev)
```

Continue with the [render and validation commands](rendering_pipeline.md).
