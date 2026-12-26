# Shared infrastructure and manuscript binding

The exemplar imports shared infrastructure from the template SDK and binds
manuscript numbers through the repository's variable pipeline:

- claim/ledger helpers validate declared claims against cited evidence.
- manuscript variable generation reads `docs/manuscript/config.yaml` and layer
  contracts to produce token values for the rendered sections.
- figure/table registries bind captions and labels to source artifacts.

Generated output belongs under `output/` (or a documented disposable path) and
must never be hand-edited; regenerate through the repository scripts.
