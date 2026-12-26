# Script entry points

The `scripts/` directory contains thin orchestrators that import business logic
from `src/` and write generated artifacts:

- validation/variable generation scripts used by the manuscript pipeline,
- analysis/figure scripts with deterministic fixture defaults,
- test/verification helpers referenced by `docs/manuscript/README.md`.

Run commands from the monorepo root when using the shared Template SDK; follow
the README quick start and `docs/manuscript/README.md` for exact invocations.
