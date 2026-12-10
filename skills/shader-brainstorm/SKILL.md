---
name: shader-brainstorm
description: Stage 1 of the Shader Toolbox pipeline (brainstorm → teardown → build). Turn an effect the user describes into a clear effect brief, with no HLSL/GLSL needed. Asks about the look, where it's used, motion, surface and controls, proposes 2–3 approaches with trade-offs, writes a plain-language brief the user can learn from, then asks to hand it to shader-teardown for the node design. Use when the user describes an effect they want ("I want a water / dissolve / hologram / toon shader...") rather than giving existing shader code.
---

# Shader Brainstorm: idea → effect brief

Stage 1 of the pipeline: **shader-brainstorm → shader-teardown → shadergraph-build**.

This skill decides **what** the shader should do and look like. It doesn't draw nodes: turning the brief into a verified Shader Graph design is **shader-teardown**'s job (§2b there), and building it is **shadergraph-build**'s job.

## 1. Context

- Find the project's Shader Graph version and render pipeline (shader-teardown §1: `Packages/packages-lock.json`). It decides what's possible (e.g. some nodes exist only in newer versions). No project: ask.
- Know the builder's limits (§5), so you can tell the user early which ideas build automatically.

## 2. Understand the effect (conversation)

Ask in **short rounds**, 2–4 questions at a time, each with a sensible default the user can accept by saying "default". Don't ask what the user already told you.

| Topic | Why it matters |
|---|---|
| **Look:** reference images or links, style (toon / painterly / realistic), key colors | pattern and color choices |
| **Where it's used:** plane, character, prop, UI, VFX particle; rough world size; does the mesh have usable UVs? | UV vs world-space coordinates, tiling scale |
| **Motion:** static, scrolling, pulsing, reacting to something (time, distance, script value) | animation approach, script-set properties |
| **Surface:** opaque, cutout, transparent; lit or unlit | graph target and settings |
| **Controls:** what an artist should tweak in the material | exposed properties |
| **Constraints:** platform (mobile?), performance budget | how many layers and texture samples |

If the user is unsure, show 2–3 concrete options ("toon water with hard foam bands" vs "soft gradient water") instead of open questions.

## 3. Propose approaches

Offer **2–3 approaches** in a small table: the idea, how it looks, rough cost (layers and texture samples), what the artist controls, and **whether shadergraph-build can build it today** (§5). Recommend one, and explain the core trick of each in one or two sentences, since this is where the user learns the most. Let the user pick or mix.

## 4. Effect brief (show it to the user, required)

Show the brief **in the reply**, then save it as `<Name>.brief.md` (in a folder the user agreed to, or the working directory). Structure:

1. **Summary:** one or two sentences on the effect, plus the chosen approach and why.
2. **Context:** Shader Graph version and pipeline; where it's used; surface (opaque / cutout / transparent, lit / unlit, render face).
3. **Layers, in order:** numbered stages (coordinates → pattern → color → lighting/rim → details → output). For each:
   - what it does visually and **why that creates the look** ("two noise layers scrolling in opposite directions never line up, so the surface never visibly repeats");
   - the technique, in words, not node names (e.g. "scrolling gradient noise", "fresnel rim", "threshold on the noise for foam");
   - which properties control it.
4. **Motion:** what moves, its direction and speed, and which properties control it.
5. **Properties table:** reference (`_Name`) | type (Float / Color / Vector2-4 / Texture2D) | default | range (Floats) | display name | what it does.
6. **Builder fit:** which layers shadergraph-build can build, and which need hand wiring or a simplified version (§5).
7. **Open choices:** anything the teardown may decide (e.g. "noise type: gradient or simple").

Then **ask**: "Turn this into a Shader Graph design with shader-teardown?" On yes, run **shader-teardown** with the brief as input (its §2b). If the user wants changes, update the brief and show it again.

## 5. Builder limits (state them when proposing)

shadergraph-build currently builds: URP **Unlit**, **Opaque** or **alpha-clipped (cutout)**, fragment stage plus vertex Position/Normal/Tangent (object space), front/back/two-sided, one graph, no Keywords or Sub Graphs, and Custom Functions in File mode. Effects needing soft transparency, scene depth or color, Lit lighting, or keywords can still be brainstormed and torn down. Those parts get exact hand-wiring steps, or a simplified version that fits. Ask the user which they prefer.

## 6. Refining after a build

When shadergraph-build shows a preview and the user wants changes:
- a **look or intent change** ("make it stormier", "add sparkles") → update the brief here, then re-run teardown and build;
- a **tuning change** ("foam a bit smaller") → teardown can just change a property default. There's no need to come back here.

## Rules

- No node names or Mermaid in the brief. That's teardown's job, so each stage has one owner.
- The user sees the brief and approves it before teardown starts.
- Never write into a Unity project without the user's okay.
