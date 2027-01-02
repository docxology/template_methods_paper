#!/usr/bin/env python3
"""Thin orchestrator: generate and inject manuscript variables.

Reads paper config and analysis outputs, writes
``output/data/manuscript_variables.json``, and substitutes
``{{TOKEN}}`` markers in manuscript sections into
``output/manuscript/`` and the configured ``docs/manuscript/resolved/`` sections.

All computation lives in ``src.manuscript_variables``; all injection lives in
``infrastructure.rendering.manuscript_injection``.

Exit codes:
    0   variables written and injected successfully
    1   unexpected error
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(_PROJECT_ROOT / "src"))
sys.path.insert(0, str(_PROJECT_ROOT / "_template_resources"))


def hydrate(root: Path, *, allow_draft: bool = False, snapshot_only: bool = False) -> None:
    """Write the pipeline tree and the sections consumed by the standalone renderer."""
    from _docxology_standard.manuscript import load_config
    from _docxology_standard.snapshots import resolved_sections, saved_variables
    from infrastructure.core.files.secure_write import atomic_write_bytes_confined
    from infrastructure.rendering.manuscript_injection import (
        write_resolved_manuscript_tree,
    )

    from template_methods_paper.manuscript_variables import (
        generate_variables,
        save_variables,
    )

    root = root.resolve()
    names = load_config(root).get("files")
    if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
        raise ValueError("config.yaml must list the resolved manuscript files")
    variables = (saved_variables(root) if snapshot_only
                 else generate_variables(root, require_analysis_outputs=not allow_draft))
    # A draft may contain N/A placeholders. Keep those out of the tracked snapshots.
    sections = {} if allow_draft else resolved_sections(root, names, variables)
    if not snapshot_only:
        out_path = root / "output/data/manuscript_variables.json"
        save_variables(variables, out_path)
        write_resolved_manuscript_tree(root, variables)
        print(out_path)
    for path, text in sections.items():
        atomic_write_bytes_confined(root, path, text.encode("utf-8"))
        print(path)


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Generate manuscript variables for template_methods_paper")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--allow-draft",
        action="store_true",
        help="Allow N/A in the draft output tree and leave standalone snapshots untouched",
    )
    mode.add_argument(
        "--snapshot-only",
        action="store_true",
        help="Rebuild only docs/manuscript/resolved from the saved build variables",
    )
    args = parser.parse_args()
    hydrate(_PROJECT_ROOT, allow_draft=args.allow_draft, snapshot_only=args.snapshot_only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
