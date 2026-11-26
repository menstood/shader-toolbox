# Shader Toolbox

Agent skills that turn a shader idea or existing shader code into a verified Unity Shader Graph, and explain every step so you learn how it works.

Generic Unity Editor access (connecting, running commands, console, screenshots) is **not** part of this repo. It comes from Unity's official CLI and the official `unity-pipeline` agent skill. Shader Toolbox only holds the shader-specific workflow.

## Pipeline

```mermaid
flowchart LR
  idea(["Idea in conversation"]) --> brainstorm["shader-brainstorm<br/>questions → approaches"]
  code(["Existing HLSL / ShaderLab"]) --> teardown["shader-teardown<br/>read code → map to nodes"]
  brainstorm --> doc["Explained design:<br/>how it works + Mermaid + node table<br/>(shown to you)"]
  teardown --> doc
  doc --> ask{"Build it?"}
  ask -->|no| done(["Done: you have the explanation"])
  ask -->|yes| build["shadergraph-build<br/>convert → import → GraphCheck"]
  build --> verify{"Original shader?"}
  verify -->|yes| compare["CompareShaders: pixel diff vs original"]
  verify -->|no| preview["PreviewShader: preset sheet"]
  compare --> report(["Report + .shadergraph + material"])
  preview --> refine{"Change something?"}
  refine -->|yes| doc
  refine -->|no| report
```

There are two ways in and one way out. Both entry skills **always show you the explained design first and ask before building**. Nothing is written into a Unity project until you say yes.

## Skills

| Skill | Stage | Needs a running Editor? |
|---|---|---|
| [`shader-brainstorm`](skills/shader-brainstorm/SKILL.md) | **Entry A, from an idea.** Conversation → approaches → explained Mermaid design → asks to build → preview and refine loop. No HLSL needed | Only for building |
| [`shader-teardown`](skills/shader-teardown/SKILL.md) | **Entry B, from code.** HLSL → explained Mermaid design of the equivalent Shader Graph, every node and port checked against the docs for the project's exact Shader Graph version → asks to build | No (optional, for package version lookup) |
| [`shadergraph-build`](skills/shadergraph-build/SKILL.md) | **Build and verify.** Mermaid → `.shadergraph`, then compile check, edge-count check, and a pixel comparison with the original (teardown) or a preset preview sheet (brainstorm) | Yes |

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
