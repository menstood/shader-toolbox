---
name: shader-brainstorm
description: Design a Unity Shader Graph from a conversation, with no HLSL/GLSL needed. Asks about the look, where it's used, motion and controls, proposes approaches, then explains the chosen design step by step with a Mermaid diagram of the exact Shader Graph nodes and ports for the project's Shader Graph version, for learning. Then asks whether to build it with shadergraph-build and iterates on preview renders. Use when the user describes an effect they want ("I want a water / dissolve / hologram / toon shader...") rather than giving existing shader code.
---

# Shader Brainstorm: idea → Shader Graph design

Turns a described effect into a Shader Graph design the user can learn from, then optionally builds and refines it. There's no source code: **the Mermaid design is the source of truth.** It uses the same diagram conventions as **shader-teardown**, so **shadergraph-build** can build it.

Read [../shader-teardown/SKILL.md](../shader-teardown/SKILL.md) §1 (pin the version), §3 (verify nodes) and §4 (Mermaid conventions). This skill follows them exactly.

## 1. Pin the Shader Graph version

Same as shader-teardown §1: `Packages/packages-lock.json` first, and ask the user if there's no project. Every node and port you propose must exist in that version.

## 2. Understand the effect (conversation)

Ask in **short rounds**, 2–4 questions at a time, each with a sensible default the user can accept by saying "default". Don't ask what the user already told you. Cover:

| Topic | Why it matters for the graph |
|---|---|
| **Look:** reference images or links, style (toon / painterly / realistic), key colors | node choice, color properties |
| **Where it's used:** plane, character, prop, UI, VFX particle; rough world size; does the mesh have usable UVs? | UV vs world-space/triplanar coordinates, tiling scale |
| **Motion:** static, scrolling, pulsing, reacting to something (time, distance, script value) | Time node, flow vectors, script-set hidden properties |
| **Surface:** opaque, cutout, transparent; lit or unlit; should it receive shadows? | Graph target, Material, Graph Settings |
| **Controls:** what an artist should tweak in the material | Blackboard properties, defaults, slider ranges |
| **Constraints:** render pipeline, platform (mobile?), performance budget | node count, texture samples, noise cost |

If the user is unsure, show 2–3 concrete options ("toon water with hard foam bands" vs "soft gradient water") instead of open questions.

## 3. Propose approaches

Offer **2–3 approaches** in a small table: idea, how it looks, cost (nodes and texture samples), what the artist controls, and **whether shadergraph-build can build it today** (see §7 limits). Recommend one. Let the user pick or mix.

## 4. Design brief (show it to the user, required)

This is the learning document. Put it **in the reply**, in the same structure as shader-teardown §5, but explain *why each node produces the look*, since there's no HLSL to map from:

1. **Header:** Shader Graph version and source, docs base URL, target, material type, non-default Graph Settings.
2. **How it works:** numbered steps (coordinates → pattern → color → lighting/rim → details → output). For each step:
   - the visual idea ("two noise layers scrolling in opposite directions never line up, so the pattern never visibly repeats");
   - the nodes that build it, and why those nodes;
   - which properties control it and what changing them does.
3. **Mermaid diagram:** shader-teardown §4 conventions. Every node verified per shader-teardown §3 (pinned docs page plus port names; check the live catalog `Temp/sg_catalog.json` too when it exists). Property hints for building without a `.shader`:
   - default: `= 0.5` or `= (0.1,0.5,0.6,1)`
   - slider: `range(0,1)` (Float only)
   - `hidden` / `normal` as in shader-teardown

   Example: `prop_scale[/"_WaveScale : Float = 12 range(1,50)"/]`.
4. **Node table:** ID | node | used for | settings | doc URL (verified).
5. **Notes:** design choices and alternatives, performance, things the user could add later, parts the builder can't do yet.

Offer to render the diagram, since a terminal shows Mermaid as text.

Also write it to `<Name>.design.md` (in the project folder the user agreed to, or the working directory). Also write `<Name>.names.json`, `{ "_Ref": "Display Name" }`, so the built graph gets readable property names.

**Iterate on paper first.** Changing the design is cheap now. If the user wants changes, update the brief and show the changed steps and diagram again.

## 5. Ask before building

Same as shader-teardown §6: stop and ask whether to build it with **shadergraph-build**. Say what that needs (running Editor with `com.unity.pipeline`, official Unity CLI, Python 3), what it writes into the project, and which parts are outside the current builder limits.

## 6. Build and refine (on yes)

Follow shadergraph-build steps 1–4. The differences from a teardown build:

- Convert **without `--shader`**: `mermaid2sg.py --md <Name>.design.md --catalog ... --samples ... --names <Name>.names.json --out <Name>.shadergraph`. Defaults and sliders come from the property hints.
- **There's no pixel comparison.** Use `PreviewShader.cs` instead (shadergraph-build §5b). Pick **2–3 presets** that show the design's range (e.g. Default / Calm / Stormy), set in `Temp/sgbuild_preview.txt`.
- Show the preview sheet to the user and read its statistics:
  - `nan` > 0: a real bug (division by zero, `pow` of a negative number, `normalize(0)`); fix it.
  - `blown>1`: values above 1 (HDR). Fine for emissive glow under bloom. Otherwise it usually means something was added where a Lerp was meant.
  - `black` across the whole object: usually a missing connection or a zero multiplier.
- **Refine loop:** the user describes what to change ("foam too big", "edges too bright"). Update the Mermaid (a property default, a node, or the wiring), show **only the changed steps and diagram part**, re-convert, re-run GraphCheck and the preview, and show the new sheet. Repeat until the user is happy.
- When done, offer to create a material (shadergraph-build §6) and report per shadergraph-build §7.

## 7. Builder limits (state them when proposing)

shadergraph-build currently builds: URP **Unlit**, **Opaque**, fragment stage only, one graph, no Keywords or Sub Graphs, and Custom Functions in File mode. Designs needing vertex displacement, transparency, depth/scene color, Lit, or keywords can still be **designed and explained** here. Mark those parts "build by hand in Shader Graph" and give exact wiring steps, or simplify the design to fit, after asking the user which they prefer.

## Rules

- No invented nodes, ports or settings: every one is verified for the pinned version.
- The user always sees the explanation and the diagram before anything is built.
- Prefer the simplest node chain that achieves the look. Explain any trick you use.
- Never write into a Unity project without the user's okay (step 5).
