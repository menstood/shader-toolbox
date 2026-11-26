# Shader Toolbox

Agent skills for porting hand-written Unity shaders (HLSL / ShaderLab) to Shader Graph and proving the port is correct.

Generic Unity Editor access (connecting, running commands, console, screenshots) is **not** part of this repo. It comes from Unity's official CLI and the official `unity-pipeline` agent skill. Shader Toolbox only holds the shader-specific workflow.

## Skills

| Skill | Stage | Needs a running Editor? |
|---|---|---|
| [`shader-teardown`](skills/shader-teardown/SKILL.md) | **Analysis.** HLSL → Mermaid diagram of the equivalent Shader Graph, every node and port checked against the docs for the project's exact Shader Graph version | No (optional, for package version lookup) |
| [`shader-brainstorm`](skills/shader-brainstorm/SKILL.md) | **Design from conversation.** Describe an effect → approaches → explained Mermaid design for your exact Shader Graph version → (on yes) build + preview + refine loop. No HLSL needed | Only for building |
| [`shadergraph-build`](skills/shadergraph-build/SKILL.md) | **Generation + validation.** Mermaid → `.shadergraph`, then import/compile check, edge-count check, and pixel comparison against the original shader | Yes |

Inside `shadergraph-build`:

| Part | Role | Runs in |
|---|---|---|
| `scripts/SgCatalog.cs` | Unity-side: dump the installed Shader Graph node catalog | Editor |
| `scripts/mermaid2sg.py` | Generation: Mermaid → `.shadergraph` (offline) | Python 3 |
| `scripts/GraphCheck.cs` | Validation: import, compile messages, node/edge survival | Editor |
| `scripts/CompareShaders.cs` | Validation: render original vs graph, pixel diff sheet | Editor |
| `scripts/PreviewShader.cs` | Validation: render one shader with presets, NaN/blown/black stats | Editor |

## Prerequisites

- Unity 6.x project with URP (existing work was done on Unity 6.3 / Shader Graph 17.3; confirm your project's versions)
- Python 3 (standard library only)
- For `shadergraph-build`: the `com.unity.pipeline` package in the project, the official Unity CLI, and Unity's `unity-pipeline` agent skill:

```bash
unity setup <client>               # e.g. `unity setup claude`; official Unity plugin/skills for your agent
unity pipeline install             # in each Unity project
```

Then copy or symlink `skills/<name>` into the same skills folder as the agent's Unity skills. Every supported agent and its folder is listed in [docs/runbook.md §0](docs/runbook.md#0-one-time-setup).

## Limitations

- Not every shader can be expressed in Shader Graph: multi-pass, stencil, GrabPass, geometry/tessellation stages need manual work. The teardown lists these in its Notes.
- `shadergraph-build` currently targets URP **Unlit**, Opaque, single graph, no Sub Graphs or Keywords.
- A visual comparison is required before trusting a generated graph. A compiling graph can still have silently dropped edges.

Agents: start with [docs/runbook.md](docs/runbook.md) (verified commands, versions, preflight). Provenance: [docs/MIGRATION.md](docs/MIGRATION.md).
