---
name: shader-teardown
description: Break down HLSL / ShaderLab shader code, or a shader-brainstorm effect brief, into a step-by-step explanation and a Mermaid diagram of the equivalent Unity Shader Graph — Blackboard properties, nodes, port-to-port wiring, and Master Stack outputs — verified against the Shader Graph docs for the project's exact Shader Graph version, shown to the user for learning, then asks whether to build it with shadergraph-build. Use when asked to tear down, visualize, port, or rebuild a hand-written shader (.shader, .hlsl, .cginc, Custom Function code) as a Shader Graph, or as the second stage after shader-brainstorm (brief → node design).
---

# Shader Teardown — code or brief → Shader Graph design

Stage 2 of the Shader Toolbox pipeline: **shader-brainstorm → shader-teardown → shadergraph-build**.

Turns either input into an explained Mermaid diagram that shows how to build it in Shader Graph:
- **hand-written shader code** (§2a), or
- an **effect brief** from shader-brainstorm (§2b).

 Every node in the diagram must exist, with those exact port names, in the **Shader Graph version the project uses**. Use the docs for that version only.

## 1. Pin the Shader Graph version (always first)

Find the installed `com.unity.shadergraph` version. Check these in order and stop at the first hit:

1. `Packages/packages-lock.json` → `"com.unity.shadergraph": { "version": "17.3.0", ... }`. This is the authoritative source. Shader Graph usually arrives as a URP/HDRP dependency, so it is often **not** in `manifest.json`.
2. `Packages/manifest.json` → `"com.unity.shadergraph"` (only if it was added explicitly).
3. If a Unity Editor is running with `com.unity.pipeline`, ask it for the package list through the official Unity CLI (`unity command` with no arguments lists the commands the installed Pipeline exposes; use Unity's `unity-pipeline` agent skill for syntax).
4. No project, or none of the above: **ask the user** for the Shader Graph version or Unity version. Do not guess silently.

The docs version is the **major.minor** part: `17.3.0` → `17.3`, `14.0.12` → `14.0`.

Docs base URL (verified for 14.0, 17.0 and 17.3):

```
https://docs.unity3d.com/Packages/com.unity.shadergraph@<major.minor>/manual/
```

- Node library: `Node-Library.html` → category pages `<Category>-Nodes.html` (e.g. `Math-Nodes.html`, `UV-Nodes.html`)
- Single node: `<Node-Name>-Node.html`, words joined by `-` (e.g. `Lerp-Node.html`, `Custom-Function-Node.html`)
- Do **not** use `@latest`, because it returns 404. Always use the pinned version.

The category set differs between versions. For example, 14.0 has no UI or Custom Render Texture categories, and its Master Stack blocks are listed per pipeline (`Built-In-Blocks.html`, Universal, High Definition). Don't assume the node list from one version holds for another.

## 2a. Input: shader code

Read the whole file, plus any `#include`d project files that hold the logic. Skip Unity's own core includes. Extract:

| From the code | Becomes in Shader Graph |
|---|---|
| `Properties { ... }` / `CBUFFER_START(UnityPerMaterial)` vars | **Blackboard** properties (type, default, reference name) |
| `Tags { "RenderPipeline" = ... }`, includes (`Core.hlsl` = URP, HDRP `ShaderPass` = HDRP, `UnityCG.cginc` = Built-in) | **Graph target** (Universal / HDRP / Built-In) |
| Lit vs unlit (`UniversalFragmentPBR`, `LightingStandard`, or a plain `return col;`) | **Material** type (Lit / Unlit / ...) |
| `Blend`, `ZWrite`, `Cull`, `clip()` / alpha test, `Queue` | **Graph Settings** (Surface Type, Blend, Render Face, Alpha Clipping) |
| Vertex function math that changes position/normal | **Vertex** context blocks (Position, Normal, Tangent) |
| Fragment function results | **Fragment** context blocks (Base Color, Normal, Metallic, Smoothness, Emission, Alpha, Alpha Clip Threshold, ...) |
| `#pragma shader_feature` / `multi_compile` | **Keywords** (Boolean / Enum) |
| Interpolator values passed v2f → fragment | Usually just the matching Input node in the fragment stage, or a **Custom Interpolator** when the value is computed in the vertex stage |

Also grep the project's C# for the shader's uniforms (`SetVector`, `SetGlobalVector`, `SetFloat`, MaterialPropertyBlock). Uniforms that scripts set but `Properties` doesn't declare become Blackboard properties with the same reference name: mark them `global` when they're set with `Shader.SetGlobal*` (un-exposed, declared globally, so the global value reaches them), and `hidden` when they're set per material or through a MaterialPropertyBlock (exposed but hidden, so the material stores the value). An exposed property would hide a global value behind the material's own copy. Uniforms that nothing sets are likely bugs, and go in Notes. Properties that are declared but never read can be dropped.

Trace data flow **backwards from each output**. Every output block is the root of a sub-tree. Shared intermediate values become a single node with multiple outgoing edges.

## 2b. Input: effect brief (from shader-brainstorm)

Read `<Name>.brief.md`. There's no code, so the brief is the spec:

| From the brief | Becomes in Shader Graph |
|---|---|
| Surface (opaque / cutout / transparent, lit / unlit, render face) | **Graph target**, **Material**, **Graph Settings** |
| Properties table (reference, type, default, range, purpose) | **Blackboard** properties with hints `= default`, `range(min,max)` |
| Layers / stages of the effect, in order | node chains, one sub-tree per stage, built **forwards** from the inputs (coordinates → pattern → color → lighting/rim → details → output) |
| Motion | **Time** node and flow/offset math |
| Where it's used (mesh, UVs, world size) | **UV** vs **Position**/world-space coordinates, tiling scale |
| Builder fit notes | which stages to simplify or mark "wire by hand" |

Pick the simplest node chain that produces each stage's described look. If a stage is ambiguous ("swirly pattern"), choose one concrete technique, and say in Notes which one you chose and the alternative. Don't go back to brainstorming unless the brief contradicts itself. If it does, ask one focused question.

In "How it works" (§5) explain **why each node produces the described look**, since there are no HLSL lines to point at. Quote the brief's words for each stage.

## 3. Map each operation to a node, then verify it

Use [references/hlsl-to-nodes.md](references/hlsl-to-nodes.md) as a starting map from HLSL intrinsics and Unity macros to candidate nodes. Then **verify every node you use** against the pinned docs:

- Fetch `<base>/<Node-Name>-Node.html` and confirm the page exists and the **port names** (Ports table: Name / Direction / Type) match what you will draw. Use the doc's port names exactly on edges (`A`, `B`, `T`, `Out`, `UV`, `RGBA`, ...).
- If a node page 404s, look it up through `Node-Library.html` → category page. It may be renamed, or missing in this version.
- Batch the lookups: fetch each distinct node once, not once per use.
- Keep a list of every doc URL you actually verified. It goes in the output.

When there is no equivalent node in this version, use a **Custom Function** node. In File mode, name each function `<Name>_float`. Guard URP calls with `#if defined(SHADERGRAPH_PREVIEW) || !defined(UNIVERSAL_PIPELINE_CORE_INCLUDED)` and give that branch a fallback value, the same pattern Unity's Custom Lighting sample uses. Verify `Custom-Function-Node.html` for the version. Show its inputs and outputs, and put the HLSL body it needs below the diagram. Do not invent nodes, ports, or settings.

Constant folding: literal numbers become either inline port defaults (preferred for one-off scalars) or a `Float` / `Vector` node when reused.

## 4. Draw the Mermaid diagram

Conventions, so diagrams look the same every time:

- `flowchart LR`. Data flows left → right into the Master Stack.
- `subgraph` blocks: `Blackboard`, `Vertex` (only if vertex logic exists), `Fragment`, `MasterStack`.
- Node IDs: short and unique (`lerp1`, `tex_albedo`). Labels in quotes, with the **exact node name** on the first line and the key settings below: `tex_albedo["Sample Texture 2D<br/>Type: Default"]`.
- Properties: `prop_baseColor[/"_BaseColor : Color"/]` (parallelogram = Blackboard property). Add hints after the type when the shader's `Properties` block doesn't cover them, and **always for a brief** (there's no `Properties` block): `= (0,0,1)` or `= 0.5` for a default, `range(0,1)` for a Float slider, `hidden` for a property set per material from script (exposed but `[HideInInspector]`, so the material can still store its value), `global` for one set with `Shader.SetGlobal*` (un-exposed and declared outside the per-material buffer), `normal` for a texture whose default is the flat normal map (`bump`). Example: `[/"_ZmdFF : Vector3 = (0,0,1) hidden"/]`.
- Master Stack blocks: `out_baseColor(["Base Color"])` (stadium shape). A block nothing is wired into can carry a constant: `out_clip(["Alpha Clip Threshold = 0.2"])`. The builder sets it on the block (one number, or a vector with exactly the block's component count), and rejects anything else. Using the `Alpha Clip Threshold` block also turns on Alpha Clipping in the graph settings.
- Edges carry **port names from the docs**: `tex_albedo -->|"RGBA → A"| mul1`. Use `-->|"Out → B"|` style for every edge, so whoever builds the graph knows exactly which pin to connect.
- Custom Function nodes: `cf_name{{"Custom Function: Name"}}` (hexagon).
- **Groups, one per "How it works" step (required).** Inside `Fragment` (or `Vertex`), wrap each step's nodes in a nested subgraph with a numbered title that matches the step: `subgraph g_motion["1 · Wave motion"]` ... `end`. shadergraph-build turns each one into a titled Shader Graph group, laid out left to right in this order, so the built graph reads like the explanation. Property nodes stay in `Blackboard`; the builder places each in the group of the first node that uses it. Every node should be in a group. Keep a group to about 15 nodes or fewer, and split a bigger step into sub-steps (`3a`, `3b`).
- Always quote labels. Unquoted `()`, `[]`, `:` and `→` break Mermaid parsing.
- Color properties and RGBA outputs are Vector 4. Where the code uses `.rgb`/`.xyz`, mark the edge `(.xyz)` or add a Swizzle node.

Example (URP Unlit, `col = tex * _Color; col.rgb *= lerp(1, _Tint, mask);`):

```mermaid
flowchart LR
  subgraph Blackboard
    prop_mainTex[/"_MainTex : Texture2D"/]
    prop_color[/"_Color : Color"/]
    prop_tint[/"_Tint : Color"/]
  end
  subgraph Fragment
    uv0["UV<br/>Channel: UV0"]
    tex["Sample Texture 2D"]
    mul1["Multiply"]
    lerp1["Lerp<br/>A: 1"]
    mul2["Multiply"]
  end
  subgraph MasterStack
    out_base(["Base Color"])
    out_alpha(["Alpha"])
  end
  prop_mainTex -->|"→ Texture"| tex
  uv0 -->|"Out → UV"| tex
  tex -->|"RGBA → A"| mul1
  prop_color -->|"→ B"| mul1
  prop_tint -->|"→ B"| lerp1
  tex -->|"A → T"| lerp1
  mul1 -->|"Out → A"| mul2
  lerp1 -->|"Out → B"| mul2
  mul2 -->|"Out → Base Color"| out_base
  mul1 -->|"Out → Alpha"| out_alpha
```

(Port names in this example are illustrative. Verify them against the pinned docs before using them in real output.)

## 5. Output: show it to the user (required)

The teardown is a **learning document for the user**. Its main deliverable is what you show **in your reply**. A file on disk or a pass/fail summary does **not** replace it. Always put the full teardown in the reply, even when you also write a file or another skill runs afterwards.

Show, in this order:

1. **Header:** Shader Graph version and where it came from (e.g. `17.3.0 from packages-lock.json`), the docs base URL, the target, the material type, and the Graph Settings that differ from defaults.
2. **How it works:** a numbered, plain-language walkthrough of the effect, one step per stage (e.g. motion → pattern → base color → rim/fresnel → highlights → output). For each step say:
   - what it computes and **why it looks the way it does** (e.g. "Fresnel is ~0 facing the camera and ~1 at grazing angles, so edges pick up the horizon color");
   - which **HLSL lines** it comes from (or, from a brief, which brief stage it implements, quoted) and which **nodes** build it;
   - the properties that control it and what changing them does visually.

   Write for someone learning Shader Graph: explain the idea, not only the wiring. Name non-obvious tricks (counter-scrolling layers, smoothstep bands, SDF lookups, ramp textures).
3. **The Mermaid diagram,** in a ```` ```mermaid ```` block in the reply. If a single diagram would exceed roughly 40 nodes, split it into stages (inputs → lighting terms → composite → output) and explain each stage before its diagram. Pass values between diagrams with named boxes, `o_N[["N"]]` in an `Out` subgraph and `i_N[["N"]]` in the next diagram's `In` subgraph, using the same NAME on both sides. Add one line explaining the edge labels (`output port → input port`, exact pin names).
4. **Node table:** node ID | node name | used for | settings | doc URL (verified).
5. **Notes:** anything approximated, Custom Function bodies, keywords, things Shader Graph can't express (multi-pass, stencil, `GrabPass`, geometry/tessellation stages), any HLSL that was intentionally dropped (e.g. fog/shadow boilerplate that the Lit target handles for you), and gotchas worth learning (e.g. a node setting that must match the code, such as a noise Hash Type).

Also write the teardown (header through Notes, same content) to `<ShaderName>.teardown.md` next to the shader or brief, or to a path the user names. Start the file with a `#` title and the header paragraph, then use `## How it works`, `## Diagram`, `## Node table` and `## Notes` headings, so it renders cleanly as a page. When the input was a brief, also write `<Name>.names.json` (`{ "_Ref": "Display Name" }` from the brief's properties), so the built graph gets readable names without a `.shader`. Ask first if that would write into a project the user hasn't okayed writing to. `shadergraph-build` reads this file.

### Open it as a page (required when the file was written)

A terminal shows Mermaid as text, so draw it for the user. Right after writing `<ShaderName>.teardown.md`, use the **offline-artifact** skill to turn it into one self-contained HTML page and open it:

```bash
python <offline-artifact>/scripts/md2page.py <ShaderName>.teardown.md --open
```

This writes `<ShaderName>.teardown.html` next to the Markdown file and opens it in the default browser. The page draws every diagram, puts the first one in the first screen, and needs no network. Give the user the path the script printed. If the browser can't open (remote shell), give the path only. Re-run it whenever the teardown changes, for example after a tuning round in shadergraph-build.

## 6. Ask before building

After showing the teardown, **stop and ask the user** whether to build it into a real Shader Graph with the **shadergraph-build** skill. Don't build without a yes. Say briefly what that involves, so the user can decide:

- it needs a running Unity Editor with `com.unity.pipeline`, the official Unity CLI, and Python 3;
- it writes into the project: one folder with the `.shadergraph`, plus a `.hlsl` file if there are Custom Functions;
- it verifies the graph: compile messages and edges that survived loading. From code, it also runs a pixel comparison with the original shader when the original is in the project. From a brief, it renders a preview sheet with property presets instead, and you can refine the graph in a loop;
- current limits (URP Unlit, Opaque, fragment stage only, no Keywords or Sub Graphs). If the teardown uses anything outside these limits, say which parts would be left out.

If the user says no, or only wanted to understand the shader, stop there. The teardown is complete on its own.

## Rules

- **Version-matched docs only.** If the version is unknown, ask. If a docs page for that version can't be fetched, say so instead of falling back to another version's docs.
- Boilerplate is not graph logic: space transforms the target does for you (`TransformObjectToHClip`), lighting loops a Lit target provides, fog and shadow-caster passes. Mention them in Notes; don't draw them.
- Prefer the most direct node: `One Minus` over `Subtract(1, x)`, `Saturate` over `Clamp(0,1)`, `Fresnel Effect` when the code is a recognizable fresnel.
- Analysis only: this skill explains and diagrams. It writes nothing except the `.teardown.md` file, its offline `.teardown.html` page, and `.names.json` for a brief. It never creates `.shadergraph` assets. That's **shadergraph-build**, and only after the user says yes in step 6.
