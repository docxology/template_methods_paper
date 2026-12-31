"""Static checks that the vendored Compose build context supplies COPY inputs."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCKER_DIR = ROOT / "_template_resources" / "infrastructure" / "docker"


def _compose_service() -> dict:
    compose = yaml.safe_load((DOCKER_DIR / "docker-compose.yml").read_text(encoding="utf-8"))
    return compose["services"]["research-template"]


def test_compose_build_context_supplies_every_dockerfile_copy_input() -> None:
    service = _compose_service()
    build = service["build"]
    context = (DOCKER_DIR / build["context"]).resolve()
    assert context == ROOT
    dockerfile = (context / build["dockerfile"]).resolve()
    assert dockerfile == DOCKER_DIR / "Dockerfile"
    assert dockerfile.is_file()

    lines = dockerfile.read_text(encoding="utf-8").splitlines()
    copy_inputs: set[str] = set()
    for line in lines:
        match = re.match(r"^\s*COPY\s+(.*)$", line)
        if not match:
            continue
        tokens = [token for token in match.group(1).split() if not token.startswith("--")]
        # Last token is the destination inside the image.
        copy_inputs.update(token for token in tokens[:-1] if token not in {".", "./"})
    required = {"pyproject.toml", "uv.lock", ".python-version"}
    assert required <= copy_inputs
    missing = sorted(name for name in copy_inputs if not (context / name).is_file())
    assert missing == []


def test_compose_volumes_mount_the_same_repository_root() -> None:
    service = _compose_service()
    context = (DOCKER_DIR / service["build"]["context"]).resolve()
    mounts = [volume.split(":", 1)[0] for volume in service["volumes"] if volume.startswith(".")]
    assert mounts
    assert all((DOCKER_DIR / mount).resolve() == context for mount in mounts)


def test_dockerfile_python_matches_declared_python_version() -> None:
    dockerfile = (DOCKER_DIR / "Dockerfile").read_text(encoding="utf-8")
    base = re.search(r"^FROM\s+python:([0-9]+\.[0-9]+)", dockerfile, re.MULTILINE)
    assert base is not None
    assert (ROOT / ".python-version").read_text(encoding="utf-8").strip() == base.group(1)
