"""Reference public-repository standard for the docxology fleet."""

from __future__ import annotations

__version__ = "0.1.0"
STANDARD_NAME = "docxology-public-repository-standard"
STANDARD_VERSION = "0.1.0"
SEVERITY_LEVELS = ("critical", "major", "medium", "minor", "ambitious")

__all__ = [
    "SEVERITY_LEVELS",
    "STANDARD_NAME",
    "STANDARD_VERSION",
    "__version__",
]
