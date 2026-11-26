# Migration notes

## Provenance

Migrated from `menstood/unity-pipeline-commands-skill` at commit `713173d` (2026-11-26). Fresh history; the source repo keeps the full history. Copyright and MIT license carried over unchanged (`LICENSE`). No third-party code is included: all scripts were written for this project and use only Unity / Shader Graph public and reflected APIs and the Python standard library.

| Source path | Destination | Changes |
|---|---|---|
| `skills/shader-teardown/**` | `skills/shader-teardown/**` | Version lookup step 3 now points at the official CLI / `unity-pipeline` skill instead of `unity-pipeline-commands` |
| `skills/shadergraph-build/**` | `skills/shadergraph-build/**` | Dependency on `unity-pipeline-commands` removed; beta-era command syntax marked as "verify on your version"; `--timeout` unit caveat added. Scripts unchanged |
| `skills/unity-pipeline-commands/**` | not migrated | Replaced by Unity's official CLI and `unity-pipeline` skill |

## Compatibility status

Superseded by [runbook.md](runbook.md): all commands used by the skills were verified end to end on CLI 1.1.0 + Pipeline 1.0.1 (2026-11-26), and the old → new command mapping is in its section 4.

## Verification done at migration

- `python -I -m py_compile mermaid2sg.py` → OK
- `grep unity-pipeline-commands` over the repo → no references
- Secret / private path scan of migrated files → none found
