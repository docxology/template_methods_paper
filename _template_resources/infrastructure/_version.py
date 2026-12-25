"""Runtime version from the distribution's canonical package metadata."""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import tomllib


def _resolve_version() -> str:
    for distribution_name in ("research-project-template", "template-methods-paper"):
        try:
            return version(distribution_name)
        except PackageNotFoundError:
            continue
    pyproject = Path(__file__).parent.parent / "pyproject.toml"
    if pyproject.is_file():
        return tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]
    raise PackageNotFoundError("could not determine the installed infrastructure version")


__version__ = _resolve_version()

if not isinstance(__version__, str) or not __version__.strip():
    raise ValueError("Package metadata must declare a non-empty version")
