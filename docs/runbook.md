# Runbook: running Shader Toolbox on a live Unity Editor

For agents. Exact commands verified end to end on **2026-11-26**:

| Component | Version |
|---|---|
| Unity CLI | 1.1.0 |
| Claude Code Unity plugin | `unity@claude-plugins-official` 0.1.9-beta |
| `com.unity.pipeline` | 1.0.1 |
| Unity Editor | 6000.3.13f1 |
| URP / Shader Graph | 17.3.0 / 17.3.0 |
| OS | Windows 11 |

Generic Editor control belongs to Unity's own skills, not this repo: **`unity-cli`** (CLI, projects, editors, build/test) and **`unity-pipeline`** (commands against a running Editor). This runbook covers only what the shader workflow needs, and where the official tooling stops.

## 0. One-time setup

Two separate installs:

| What | Where | Once per |
|---|---|---|
| **Unity CLI** (`unity`) | the machine (on PATH) | machine |
| **Pipeline package** (`com.unity.pipeline`, Unity 6.0+) | the Unity project (`Packages/manifest.json`) | project |

The CLI alone can manage editors, projects and builds. It can only control a *running* Editor (`unity command ...`) when the project has the Pipeline package.

**a) Install the CLI on the machine** (skip if `unity --version` works):

```bash
# macOS / Linux
curl -fsSL https://unity.com/install.sh | bash
```
```powershell
# Windows (PowerShell)
irm https://unity.com/install.ps1 | iex
```

Open a new shell, then:

```bash
unity --version                       # need 1.1+ for `unity setup` / `unity skill`
unity upgrade                         # if older
```

Then set up your agent (section **0c**).

**b) Add the Pipeline package to each project.** Run this from the project folder with the project open in the Editor:

```bash
unity pipeline install                # adds com.unity.pipeline; or `unity pipeline upgrade` to update
unity pipeline editors                # hasPipelinePackage=true, pipelineVersion, serverReachable=true
unity status --until-ready
```

Without the CLI: **Window → Package Manager → + → Install package by name** → `com.unity.pipeline`.

**c) Set up the AI agent (once per machine, per agent).** This is the cleanest path: Unity's official setup command. Where a client supports plugins it installs Unity's plugin, which keeps the Unity skills current. Otherwise it installs the skills directly.

```bash
unity setup <client>        # one agent
unity setup all             # every agent found on this machine
unity setup <client> --dry-run   # preview the commands first
```

| Agent | Setup command | Unity skills land in (Windows; `~` = user home) |
|---|---|---|
| Claude Code | `unity setup claude` → plugin `unity@claude-plugins-official` | `~/.claude/skills/` |
| OpenAI Codex CLI | `unity setup codex` | `~/.agents/skills/` |
| GitHub Copilot | `unity setup copilot` | `~/.copilot/skills/` |
| VS Code (Copilot) | `unity setup vscode` (skills; prints plugin steps) | `~/.copilot/skills/` |
| Grok Build | `unity setup grok` | `~/.grok/skills/` |
| Google Antigravity | `unity setup antigravity` | `~/.gemini/config/skills/` |
| Qwen Code | `unity setup qwen` | `~/.qwen/skills/` |
| OpenCode | `unity setup opencode` (skills + updater plugin) | `~/.config/opencode/skills/` (also reads `~/.claude/skills/`) |
| Cursor | `unity skill install cursor` (no `setup` target) | `~/.cursor/skills/` |
| Windsurf | `unity skill install windsurf` | `~/.codeium/windsurf/skills/` |
| Cline | `unity skill install cline` | `~/.cline/skills/` |
| Claude Desktop | `unity skill install claude-desktop` | `%APPDATA%/Claude/skills/` |

- `unity skill install --list` shows every client, its path and install state on this machine. Paths can change between CLI versions, so trust that output over this table.
- Plugin-based setups (`claude` etc.) take effect in the **next session** (Claude Code: or `/reload-plugins`).
- `unity skill install <client>` without `--skill` installs all ~35 Unity skills; `--skill a,b` picks some. `unity skill sync <client>` updates them later and keeps copies you edited.
- Required for this toolbox: **`unity-cli`** and **`unity-pipeline`**. Optional: `shader-graph-create-custom-node` (Shader Graph ≥ 17.5 only).
- Remove any older third-party Unity CLI/Pipeline skills from the agent's skills folder, so two skills don't give conflicting command syntax.

**d) Install Shader Toolbox's own skills** into the same folder as the agent's Unity skills (table above). Copy or symlink:

```bash
# example: Claude Code
cp -r <toolbox>/skills/shader-teardown <toolbox>/skills/shader-brainstorm <toolbox>/skills/shadergraph-build <toolbox>/skills/offline-artifact ~/.claude/skills/
```
```powershell
# example: Codex on Windows
Copy-Item -Recurse <toolbox>\skills\shader-teardown, <toolbox>\skills\shader-brainstorm, <toolbox>\skills\shadergraph-build, <toolbox>\skills\offline-artifact $HOME\.agents\skills\
```

`offline-artifact` is required: shader-teardown uses it to render and open its page. Copy the whole folder, including `vendor/` (the Mermaid renderer the pages embed).

For agents without a skills folder, point the agent at `skills/<name>/SKILL.md` and this runbook.

Notes:
- `shader-graph-create-custom-node` (official) requires **Shader Graph ≥ 17.5**. It does not apply to 17.3 projects. On 17.5+, consider it for Custom Function nodes instead of the file-mode `<Name>_float` pattern.
- After `unity pipeline upgrade`, an open Editor keeps the **old** package until it resolves. `unity pipeline editors` shows the loaded `pipelineVersion`. Force it with `unity command package resolve`, then `unity status --until-ready`. The resolve call's own connection is cut by the domain reload and logs two `/api/exec` errors; clear the console afterwards.

## 1. Preflight (every session)

```bash
unity status                          # port, state=ready, project, version
unity pipeline editors                # pipelineVersion actually loaded
unity command editor set_auto_tick --enabled true
unity command console clear
grep -A1 '"com.unity.shadergraph"' Packages/packages-lock.json   # pin the SG version
```

On a different CLI or Pipeline version, re-check names and flags first: `unity command <group>` (e.g. `script`, `console`, `capture`) lists commands with their flags.

## 2. Shader workflow commands

| Step | Command | Writes |
|---|---|---|
| Node catalog | `unity command script eval --file <toolbox>/skills/shadergraph-build/scripts/SgCatalog.cs --timeout 120` | `Temp/sg_catalog.json` |
| Convert (offline) | `PYTHONIOENCODING=utf-8 python -I <toolbox>/skills/shadergraph-build/scripts/mermaid2sg.py --md teardown.md --catalog Temp/sg_catalog.json --samples Library/PackageCache/com.unity.shadergraph@<hash> --shader Original.shader --out Name.shadergraph` | output file only |
| Import new files | `unity command script eval --code 'UnityEditor.AssetDatabase.Refresh(); return "ok";'` | asset import |
| Graph check | write `Temp/sgbuild_check.txt`, then `unity command script eval --file .../GraphCheck.cs --timeout 120` | `Temp/sgbuild_check_result.txt`, `Temp/<Name>.generated.shader` |
| Preview (no original) | write `Temp/sgbuild_preview.txt`, then `unity command script eval --file .../PreviewShader.cs --timeout 180` | `Temp/sgbuild_preview_result.txt`, `Temp/sgbuild_preview.png` |
| Render compare | write `Temp/sgbuild_compare.txt`, then `unity command script eval --file .../CompareShaders.cs --timeout 180` | `Temp/sgbuild_compare_result.txt`, `Temp/sgbuild_compare.png` |
| Console check | `unity command console status` → `groundTruth.consoleErrors` must be 0; details: `unity command console get --level error` | |
| Material view | `unity command capture scene_view --output-path Temp/sg_material.png` | PNG |

`script eval --file` accepts an absolute path outside the project, so the scripts run straight from the toolbox checkout. Nothing is copied into `Assets/`.

## 3. Official commands useful for shader work

| Need | Command |
|---|---|
| Shader property list (name, type, range, flags) | `unity command material get_shader_properties --shader "<name>"` |
| Find shaders | `unity command material list_shaders --filter <text>` |
| Read / set material values | `unity command material get_properties --material <ref>` / `material set_properties ... --confirm true` |
| Installed packages | `unity command package list` |
| Run a C# builder without domain reload | `unity command script run --file AgentScripts/X.cs --entry X.Main` |

There are **no Shader Graph commands** in Pipeline 1.0.1 (`unity command --query shader` returns only the `material` group). Catalog dump, graph load check and render comparison stay in this repo's scripts.

## 4. Command changes from the old setup

| Old (CLI 1.0.0-beta.2, Pipeline 0.9.1) | Now (CLI 1.1.0, Pipeline 1.0.1) |
|---|---|
| `unity command eval_file --file X --timeout 60000` | `unity command script eval --file X --timeout 120` (seconds) |
| `unity command "console get"` | `unity command console get` / `console status` (no quoting needed) |
| `unity command "editor set_auto_tick" --enable true` | `unity command editor set_auto_tick --enabled true` |
| `unity command screenshot --view scene` | `unity command capture scene_view --output-path <png>` |
| snake_case flags | kebab-case flags (`--output-path`, `--dry-run`); unknown flags are refused |
| `script eval` returned `{output, diagnostics, success, result}` | returns the value; failure = exit code 6 |
| `unity command` listed every command | lists groups; `unity command <group>` lists commands |

### Capture gotcha: `--width/--height` stretch, they don't re-frame

`unity command capture game_view --width W --height H` renders the camera at **its own aspect** (the Game view window's, e.g. 2.01, not 16:9) and then **scales the result to W×H**. Any other ratio squashes the image (verified 2026-11-26: a character's width/height ratio went 0.667 → 0.375 at 1080×1080). Read the aspect first and capture at exactly that ratio, then crop, never resize:

```bash
unity command script eval --code 'return UnityEngine.Camera.main.aspect;'   # e.g. 2.0126
unity command capture game_view --width 2174 --height 1080 --output-path shot.png   # 1080 × aspect
```

## 5. Exit codes and stuck calls

- Exit **2**: bad arguments, nothing ran. Fix the command line.
- Exit **6**: ran and failed, or no Editor. Read the error; for "no Pipeline instance", `unity status --until-ready`.
- Long call: `unity command editor status` answers even when a modal dialog blocks the main thread (`blocked_by_dialog`). A human must dismiss it.

## 6. Verification record (2026-11-26, endfielding project)

| Check | Result |
|---|---|
| `SgCatalog.cs` | 205 nodes, 0 failed (~3 s) |
| Fixture `examples/unlit-tint` → `mermaid2sg.py` | 13 nodes (5 blocks), 9 edges, 3 properties |
| `GraphCheck.cs` on fixture | messages=0, nodes=13, edges=9 (9/9), nodesWithError=0 |
| `CompareShaders.cs` on fixture (`_MainTex=rgba 0.8,0.6,0.4,0.5`) | meanDiff 0.00000, maxDiff 0 under all 5 lights |
| `GraphCheck.cs` on FaceToonSG (290 nodes) | messages=0, edges=383, nodesWithError=0 |
| **Water fixture** `examples/water` (HLSL written for the test) → teardown → `mermaid2sg.py` | 29 nodes (5 blocks), 27 edges, 8 properties; original compiles with 0 messages |
| `GraphCheck.cs` on water | messages=0, edges=27 (27/27), nodesWithError=0, console 0 errors |
| `CompareShaders.cs` water, animated | meanDiff 0.003–0.016; 26–134 foam-edge pixels differ (render time offset) |
| `CompareShaders.cs` water, `_WaveSpeed=0` | meanDiff 0.00000, maxDiff 0 under all 5 lights |
| Water with 5 step **groups** | converter `5 groups`; GraphCheck groups 6/6/3/4/5 nodes (properties joined their first consumer's group), edges 27/27, pixel-exact with `_WaveSpeed=0`; opened in Shader Graph: five titled boxes left to right |
| `CompareShaders.cs` FaceToonSG vs original | **fails**: meanDiff ~0.18 with defaults, uniform across lights. The graph file was edited (2026-11-14) after its recorded ~0.1% pass (2026-11-03); not caused by the CLI/Pipeline change, which reproduces the fixture exactly. Open item. |
