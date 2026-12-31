"""Keep the configured standalone sections in sync with their source templates."""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import unquote

# Mask fenced examples and inline code before looking for link destinations.
# Keep the offsets so the original label, title, suffix and attributes survive.
_INLINE = re.compile(
    r"^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}(?P=fence)[`~]*[ \t]*$|\Z)"
    r"|(?<!`)(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)"
    r"|(?P<link>\]\([ \t]*)",
    re.MULTILINE | re.DOTALL,
)
_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:|/")


def _local_paths(text: str) -> Iterator[tuple[int, int]]:
    """Locate relative paths in inline links and images, including balanced parentheses."""
    for match in _INLINE.finditer(text):
        if not match["link"]:
            continue
        start = match.end()
        angled = text.startswith("<", start)
        if angled:
            start += 1
        if _SCHEME.match(text, start):
            continue
        depth = 0
        for end in range(start, len(text)):
            char = text[end]
            if char in "?#" or (angled and char == ">"):
                break
            if not angled:
                if char.isspace() or (char == ")" and not depth):
                    break
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
        else:
            continue
        if end > start and not depth:
            yield start, end


def rebase_links(text: str, source: Path, destination: Path) -> str:
    """Express local links relative to the new parent directory."""
    parts = []
    cursor = 0
    for start, end in _local_paths(text):
        parts.append(text[cursor:start])
        parts.append(Path(os.path.relpath(source / text[start:end], destination)).as_posix())
        cursor = end
    return "".join([*parts, text[cursor:]])


def broken_links(root: Path, document: Path) -> list[str]:
    """Report local targets that escape the checkout or are missing."""
    errors = []
    text = document.read_text(encoding="utf-8")
    for start, end in _local_paths(text):
        name = text[start:end]
        target = (document.parent / unquote(name)).resolve()
        if not target.is_relative_to(root) or not target.exists():
            errors.append(f"{document.relative_to(root)} -> {name}")
    return errors


def _project_imports() -> None:
    # Resolve dependencies from the installed script's project, never from --root.
    project = Path(__file__).resolve().parents[2]
    for folder in ("src", "_template_resources"):
        directory = str(project / folder)
        if directory not in sys.path:
            sys.path.insert(0, directory)


def saved_variables(root: Path) -> dict[str, str]:
    """Load the recorded build values, including its timestamp and platform."""
    path = root / "output/data/manuscript_variables.json"
    values = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict) or not all(isinstance(v, str) for v in values.values()):
        raise ValueError(f"invalid manuscript variables in {path}")
    _project_imports()
    from template_methods_paper.manuscript_variables import generate_variables

    # Replay the recorded environment and inventory, but reject stale analysis or configuration.
    current = generate_variables(root, require_analysis_outputs=True)
    build_fields = {"GENERATION_TIMESTAMP", "PYTHON_VERSION", "PLATFORM"}
    stale = sorted(
        key for key, value in current.items()
        if key not in build_fields and not key.startswith("ARTIFACT_") and values.get(key) != value
    )
    if stale:
        raise ValueError(f"outdated manuscript variables: {', '.join(stale)}. Run full hydration.")
    return values


def resolved_sections(root: Path, names: list[str], variables: dict[str, str]) -> dict[Path, str]:
    """Hydrate only the configured resolved/*.md files, using the project's SDK."""
    _project_imports()
    from infrastructure.rendering.manuscript_injection import substitute_manuscript_text

    base = root / "docs/manuscript"
    sections = {}
    for name in names:
        target = Path(name)
        if target.parent != Path("resolved") or target.suffix != ".md" or name != target.as_posix():
            raise ValueError(f"expected resolved/<section>.md, got {name!r}")
        if (base / target).resolve() != base / target or (base / target) in sections:
            raise ValueError(f"invalid or duplicate snapshot destination: {name}")
        source = base / target.name
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            raise ValueError(f"invalid manuscript template {source}")
        text, missing = substitute_manuscript_text(source.read_text(encoding="utf-8"), variables)
        if missing:
            raise ValueError(f"{source.name} has unknown variables: {', '.join(missing)}")
        sections[base / target] = rebase_links(text, base, base / target.parent)
    return sections
