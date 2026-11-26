# Migration notes

## Provenance

Migrated from `menstood/unity-pipeline-commands-skill` at commit `713173d` (2026-11-26). Fresh history; the source repo keeps the full history. Copyright and MIT license carried over unchanged (`LICENSE`). No third-party code is included: all scripts were written for this project and use only Unity / Shader Graph public and reflected APIs and the Python standard library.

| Source path | Destination | Changes |
|---|---|---|
| `skills/shader-teardown/**` | `skills/shader-teardown/**` | Version lookup step 3 now points at the official CLI / `unity-pipeline` skill instead of `unity-pipeline-commands` |
| `skills/shadergraph-build/**` | `skills/shadergraph-build/**` | Dependency on `unity-pipeline-commands` removed; beta-era command syntax marked as "verify on your version"; `--timeout` unit caveat added. Scripts unchanged |
| `skills/unity-pipeline-commands/**` | not migrated | Replaced by Unity's official CLI and `unity-pipeline` skill |

## Compatibility status

| Item | Status |
|---|---|
| CLI installed on the migration machine | `1.0.0-beta.2` (stable `1.1.0` available, not installed) |
| `unity command`, `unity status`, `--timeout <seconds>` | **Verified** from `--help` on 1.0.0-beta.2 |
| `unity skill install ... --skill unity-pipeline` | **From the 1.1.0 changelog only**, not run |
| `eval_file`, `"console get"`, `"console clear"`, `"editor set_auto_tick"`, `screenshot --view scene` | **Unverified.** Pipeline commands; need a connected Editor (`unity command` lists them) |
| `--timeout 60000` on `eval_file` lines | **Open question.** CLI option is seconds; may have been an `eval_file` arg in ms |

## Verification done at migration

- `python -I -m py_compile mermaid2sg.py` → OK
- `python -I mermaid2sg.py --help` → OK
- `grep unity-pipeline-commands` over the repo → no references
- Secret / private path scan of migrated files → none found

## Not verified (no running Editor at migration time)

- Catalog dump, `.shadergraph` generation, import/compile check, pixel comparison: end-to-end **not run**.
- First task with an Editor: run `unity command` to list the Pipeline's commands, update the command lines in `shadergraph-build/SKILL.md`, then do one full teardown → build → compare on a known shader.
