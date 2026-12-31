## `infrastructure/docker/`

Docker assets for running the repository in a container. This directory is a
vendored copy of the Template monorepo's `infrastructure/docker/` reference
assets.

The development image uses Python 3.14 and checksum-verified uv 0.13.12.
`docker-compose.yml` builds from the repository root (`context: ../../../`)
with this vendored Dockerfile. Before dependency installation the Dockerfile
copies the repository-root `pyproject.toml`, `uv.lock` and `.python-version`;
all three must exist in the build context. The root `.python-version` selects
the runtime that the container asserts at the end of the build.

Verify the three COPY inputs exist from the repository root:

```bash
test -f pyproject.toml && test -f uv.lock && test -f .python-version
docker compose -f _template_resources/infrastructure/docker/docker-compose.yml --profile dev build
```

The build itself needs network access for the base image, apt packages, the
uv installer and locked Python dependencies. Verify an actual container build
and runtime there before claiming operational acceptance.

### Start

See `docs/CLOUD_DEPLOY.md` for the recommended usage patterns.
