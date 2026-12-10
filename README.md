# Shader Toolbox

Agent skills that turn a shader idea or existing shader code into a verified Unity Shader Graph, and explain every step so you learn how it works.

<p align="center">
  <img src="docs/media/toonhalftone.gif" width="360" alt="A toon character with cel shading, halftone dots in the shadow and an ink outline; the light rotates and the shadow edge and dots follow it">
</p>
<p align="center"><sub>Example result: cel shading + halftone, designed from an effect brief and built as an editable Shader Graph with these skills (URP Unlit, custom main-light shading, separate inverted-hull outline).</sub></p>

Generic Unity Editor access (connecting, running commands, console, screenshots) is **not** part of this repo. It comes from Unity's official CLI and the official `unity-pipeline` agent skill. Shader Toolbox only holds the shader-specific workflow.

## Pipeline

**brainstorm → teardown → build.** Each stage has one job, shows you its result, and asks before the next one starts.

```mermaid
flowchart LR
  idea(["Idea in conversation"]) --> brainstorm["1 · shader-brainstorm<br/>questions → approaches → effect brief"]
  brainstorm --> ask1{"Turn into<br/>node design?"}
  ask1 -->|yes| teardown
  teardown -.->|opens| page[["offline-artifact<br/>teardown.html in browser"]]
  code(["Existing HLSL / ShaderLab"]) --> teardown["2 · shader-teardown<br/>brief or code → explained<br/>Mermaid design (verified nodes)"]
  teardown --> ask2{"Build it?"}
  ask2 -->|no| done(["Done: you have the explanation"])
  ask2 -->|yes| build["3 · shadergraph-build<br/>convert → import → GraphCheck"]
  build --> verify{"Original shader?"}
  verify -->|yes| compare["CompareShaders:<br/>pixel diff vs original"]
  verify -->|no, from brief| preview["PreviewShader:<br/>preset sheet"]
  compare --> report(["Report + .shadergraph + material"])
  preview --> refine{"Change?"}
  refine -->|tuning| teardown
  refine -->|look / intent| brainstorm
  refine -->|happy| report
```

| Stage | Decides | You get | Then asks |
|---|---|---|---|
| 1. brainstorm | **what** the effect is | an effect brief: layers, motion, properties, approach and why | "Turn into a node design?" |
| 2. teardown | **how** to build it in nodes | how-it-works steps, Mermaid, node table, notes (nodes verified for your Shader Graph version), opened as an offline HTML page with the diagram drawn | "Build it?" |
| 3. build | the real asset | `.shadergraph`, checks, pixel compare or preview sheet, report | refine or done |

If you already have shader code, start at stage 2. Nothing is written into a Unity project until you say yes to building.

## Skills

| Skill | Stage | Needs a running Editor? |
|---|---|---|
| [`shader-brainstorm`](skills/shader-brainstorm/SKILL.md) | **1. Idea → effect brief.** Conversation, 2–3 approaches, plain-language brief (no nodes, no code) | No |
| [`shader-teardown`](skills/shader-teardown/SKILL.md) | **2. Brief or code → explained node design.** Every node and port checked against the docs for the project's exact Shader Graph version | No (optional, for package version lookup) |
| [`shadergraph-build`](skills/shadergraph-build/SKILL.md) | **3. Design → `.shadergraph`, verified.** Compile and edge checks, then a pixel comparison with the original (from code) or a preview sheet with a refine loop (from a brief) | Yes |
| [`offline-artifact`](skills/offline-artifact/SKILL.md) | **Helper, any stage.** Markdown with Mermaid → one self-contained HTML page (Mermaid vendored, no network), opened in the browser. Teardown uses it to show the diagram drawn. Generic: other agents and skills can use it too | No |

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
- A web browser, to view the offline pages (they need no network)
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
