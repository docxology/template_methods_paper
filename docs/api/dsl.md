# Methods DSL

The `src/template_methods_paper/methods_dsl/` package defines the small domain
language for specifying, validating, and deterministically compiling controlled
procedures.

- **Model** — typed procedure, step, condition, and evidence declarations parsed from local YAML/JSON sources.
- **Validator** — rejects unknown keys, missing steps, invalid references, and contradictory procedure metadata with line/path diagnostics.
- **Compiler** — deterministically compiles validated procedures into the manuscript/analysis plan consumed by the scripts.
- **Error types** — validation/compilation errors carry the source path and offending construct; callers should not catch and ignore them.

Use the tests under `tests/` as executable examples of valid and deliberately
invalid DSL inputs.
