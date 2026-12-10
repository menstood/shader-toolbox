---
name: shadergraph-build
description: Stage 3 of the Shader Toolbox pipeline (brainstorm → teardown → build). Build a real Unity Shader Graph (.shadergraph) from a shader-teardown Mermaid design, then verify it in the running Editor (import, compile messages, nodes/edges that survived loading) and either compare renders pixel by pixel with the original HLSL shader or render a preset preview sheet and refine. Use after shader-teardown once the user said yes to building. Needs a running Unity Editor with com.unity.pipeline, the official Unity CLI, and Python 3.
---

# Shader Graph build — Mermaid → .shadergraph → verified

Stage 3 of the pipeline: **shader-brainstorm → shader-teardown → shadergraph-build**. It always builds from a **teardown** (whose input was shader code or a brainstorm brief), after the user said yes. It turns the teardown's Mermaid design into a `.shadergraph` for the project's exact Shader Graph version, and proves it works. Nothing is hand-typed from memory: node classes, slot IDs, port names, defaults and setting values all come from the running Editor.

Scripts are in `scripts/`:

| Script | Runs in | Does |
|---|---|---|
| `SgCatalog.cs` | Editor (`script eval --file`) | Dumps every Shader Graph node of the installed version to `Temp/sg_catalog.json`: class, slots (id, name, direction, serialized JSON) and, for every UI setting, the node JSON each value produces |
| `mermaid2sg.py` | Python | Converts the teardown's Mermaid diagrams into one `.shadergraph`. Fails loudly on any node, port or setting it can't map |
| `GraphCheck.cs` | Editor (`script eval --file`) | Imports the graph, reports compile messages, loads it through Shader Graph's importer and counts nodes / edges / nodes with errors, writes the generated HLSL to `Temp/` |
| `CompareShaders.cs` | Editor (`script eval --file`) | Renders the original shader and the graph on the same sphere under 5 light directions, reports pixel differences, saves an original / graph / diff sheet |
| `PreviewShader.cs` | Editor (`script eval --file`) | Renders one shader with property presets (sphere front/top light, plane at grazing angle) for visual review when there's no original; reports NaN / blown-out / black pixels |

## Before you start

- **Run only on the user's yes.** Normally that's the question at the end of shader-teardown. If the user asks for a build directly and there's no teardown yet, run shader-teardown first and show it. The user should see the explanation and diagram before the graph is built.
- **Ask before writing into the project.** Put everything in one new folder (e.g. `Assets/_ShaderGraphBuild/`). If the project isn't under version control, say so, and offer `git init` with a Unity `.gitignore` plus a baseline commit, so the work can be reverted.
- Editor connection and generic command syntax come from the **official Unity CLI** and Unity's **`unity-pipeline` agent skill** (`unity skill install <client> --skill unity-pipeline`, CLI 1.1+). This skill does not maintain its own command reference.
- Command lines below are **verified on CLI 1.1.0 + Pipeline 1.0.1** (see `docs/runbook.md` at the repo root). On another version, run `unity command <group>` to check names and flags before use. The scripts themselves only need a way to run an Editor C# file.
- `--timeout` on `script eval` is the command's own, in **seconds** (default 30).
- Turn on auto-tick first, so the Editor keeps working while it's in the background: `unity command editor set_auto_tick --enabled true`.
- Every Editor script here also writes its result to a `Temp/sgbuild_*_result.txt` file. If a call times out (first renders compile shader variants), wait for that file instead of re-running.

## 1. Node catalog (once per Shader Graph version)

```bash
unity command script eval --file <skill>/scripts/SgCatalog.cs --timeout 120
cp <project>/Temp/sg_catalog.json <work dir>/
```

Expect about 200 nodes and 0 failures (17.3 has 205). Re-dump whenever the Shader Graph version changes.

## 2. Prepare the inputs

- **Mermaid:** the teardown markdown. Every ```` ```mermaid ```` block is read, and diagrams are stitched through `[["NAME"]]` boxes. It must follow shader-teardown's conventions: exact node names, `Key: value` settings, port names on every edge.
- **Property hints** for anything the original `Properties` block doesn't cover: `= (x,y,z)` default, `hidden` (exposed but `[HideInInspector]`, for values set from script), `normal` (bump default texture), `range(min,max)` (Float slider, when there's no `.shader` to take the Range from).
- **Custom Function file:** write the teardown's HLSL into the project folder as a `.hlsl` file. Functions must be named `<Name>_float` and guarded with `#if defined(SHADERGRAPH_PREVIEW) || !defined(UNIVERSAL_PIPELINE_CORE_INCLUDED)` plus a fallback branch. Import it, then read its GUID: `unity command script eval --code 'return UnityEditor.AssetDatabase.AssetPathToGUID("Assets/.../Funcs.hlsl");'`.
- **Display names (optional):** a JSON `{ "_Ref": "Display Name" }` file. Use it when the source labels are in a language the user can't read, or are unclear. Offer translations; don't silently keep foreign-language labels.

## 3. Convert

```bash
PYTHONIOENCODING=utf-8 python -I <skill>/scripts/mermaid2sg.py \
  --md teardown.md --catalog sg_catalog.json \
  --samples "<project>/Library/PackageCache/com.unity.shadergraph@<hash>" \
  --shader Original.shader \          # from code: display names, defaults, Range sliders
  --hlsl <project>/Assets/.../Funcs.hlsl --hlsl-guid <guid> \
  --names names.json \                # from a brief: <Name>.names.json; otherwise optional overrides
  --out Name.shadergraph
```

From a brief there's no `--shader`: defaults and sliders come from the Mermaid property hints (`= value`, `range(min,max)`) and names from `--names`. Then copy the file into the project folder. `--samples` supplies Unity's own serialized templates for properties, property nodes, the URP target and the Master Stack blocks. On failure, the converter lists every problem (unknown node, missing port, bad setting) and writes nothing. Fix the Mermaid, don't patch the output.

## 4. Check

Write `Temp/sgbuild_check.txt` containing `graph=Assets/.../Name.shadergraph`, then run `GraphCheck.cs`. Pass criteria:

- `messages=0` and an empty console (`unity command console status`: `groundTruth.consoleErrors` = 0)
- the loaded **edge count equals the converter's edge count** (Shader Graph drops edges it doesn't accept, silently)
- `nodesWithError=0`
- `groups:` count equals the teardown's step groups, and each group lists the expected node count. The converter prints `N groups`; a group with 0 nodes means a subgraph id or nesting mistake in the Mermaid
- the property list shows the expected reference names, display names, and `[hidden]` flags; `global` properties are un-exposed (not in the material Inspector), which is correct

## 5. Compare with the original (when the HLSL shader is in the project)

Write `Temp/sgbuild_compare.txt` (format in the script header: `original=`, `graph=`, then `texture` / `float` / `color` / `vector` overrides), then run `CompareShaders.cs`. Use real textures where you have them, and solid-color masks to force specific branches (e.g. a refine mask with G = 0 so an SDF path runs everywhere). Read the sheet image.

First check the last line of the report. `result: INCONCLUSIVE` means at least one light drew almost nothing (under 0.5% of the frame) in both renders, so a zero difference proves nothing: fix the setup and run again before judging. Otherwise, what to expect from a correct graph is a mean difference well under 1% and no pixel above 5%. Small leftovers concentrated in a highlight usually come from Shader Graph renormalizing interpolated normals per pixel. Large or uniform differences mean a real bug (see Gotchas).

**Animated shaders** (`_Time` / Time node): the two shaders are rendered a moment apart, so moving patterns differ slightly (sparse full-intensity pixels on thresholds such as foam). Compare once with the motion inputs zeroed (e.g. `vector _WaveSpeed=0,0,0,0`); that run must be pixel-exact.

## 5b. Preview (from a brief, so no original; or extra review after 5)

Write `Temp/sgbuild_preview.txt` (format in the script header: `shader=`, then `preset <Name>` rows with `float` / `color` / `vector` / `texture` overrides), then run `PreviewShader.cs`. Read the sheet: rows are presets; columns are sphere lit from the front, sphere lit from the top, and a plane at a grazing angle.

Statistics per view:
- `nan`: must be 0. NaN pixels show magenta.
- `blown>1`: values above 1. Fine for emissive glow, otherwise often an Add that should be a Lerp.
- `black`: dark pixels. All-black usually means a broken connection.

A `WARNING properties not on shader` line means a preset names a property the graph doesn't have, usually a typo.

Pick **2–3 presets** that show the design's range (e.g. Default / Calm / Stormy, from the brief's properties). Show the sheet to the user.

**Refine loop:** the user says what to change.
- A **tuning** change ("foam a bit smaller"): update the property default (or node setting) in the teardown's Mermaid, show only the changed step and diagram part, then re-convert, re-check and re-preview. Re-render the teardown page with offline-artifact (`md2page.py <Name>.teardown.md --open`) so the open page matches.
- A **look or intent** change ("add sparkles"): update the brief (shader-brainstorm §6), then teardown, then build again.

Repeat until the user is happy.

## 6. Assign to a material (if asked)

Switching a material's shader keeps values for matching reference names. Set textures and values, `EditorUtility.SetDirty`, `AssetDatabase.SaveAssets`, then **read the values back from the `.mat` file**. Then capture (`unity command capture scene_view --output-path Temp/sg_material.png`) after framing with `SceneView.LookAt`. Script-driven values (head direction etc.) are a snapshot. Say that the original's per-frame setter script is needed for animation.

## 7. Report to the user

End with a short report in the reply, not only files on disk:

- a table of each step and its result: catalog node count, converter nodes/edges/properties, GraphCheck (messages, loaded edges vs converter edges, nodes with errors), compare (mean/max difference per light, and a motion-zeroed run for animated shaders), and console errors;
- the comparison sheet: open `Temp/sgbuild_compare.png` and describe what it shows. If the client can display images, show it;
- the files written into the project and their paths;
- what differs from the original and why: approximations, parts left out because of the limits, small expected differences;
- what the user can try next in the graph to learn from it, e.g. "change `_FoamThreshold` and watch the Step node's preview".

## Gotchas (all hit in practice)

- **Settings must be explicit.** A template node carries whatever its sample used. A Sample Texture 2D copied as *Type: Normal* ran `UnpackNormal` and zeroed blue. The catalog gives clean defaults, and the converter applies every setting from the label.
- **Silent edge loss.** A wrong node key made every Custom Function edge disappear, and the graph still compiled. Always compare edge counts (step 4) and render (step 5).
- **Un-exposed properties can't be saved.** A property with Exposed off isn't in the Properties block, so the material drops values set from script. Use `hidden` (exposed + `[HideInInspector]`).
- **Write after reimport, then verify on disk.** Setting a material value right after its shader reimports can be lost. Read the `.mat` back.
- **sRGB colors in pixel tests.** `Material.SetColor` converts to linear in a linear-space project (0.5 → 0.214). Compute expected values with `Color.linear`.
- **Dynamic vectors** resolve to the *smallest* connected width (Float excluded), so a Vector 4 Color into a Vector 3 path is truncated automatically. `(.xyz)` edge hints don't need Swizzle nodes.
- **Your own failed commands show up as console errors.** Clear the console (`unity command console clear`) before each check. A domain reload during a call (package resolve, recompile) also logs `/api/exec` connection errors; clear them too.
- **Windows:** run Python with `PYTHONIOENCODING=utf-8`. Labels contain `→` and may contain non-ASCII display names.

## Limits

- Target: URP **Unlit**, Opaque surface; Alpha Clip turns on automatically when the diagram wires the `Alpha Clip Threshold` block; vertex stage (`Position` / `Normal` / `Tangent` blocks, object space) is supported; `--render-face Both` for two-sided. One graph (no Sub Graphs, no Keywords yet). Node layout is automatic: one titled **group** per teardown step, laid out left to right toward the Master Stack, with columns by distance to the output inside each group. Without groups in the Mermaid, it falls back to one big column layout.
- Custom Functions: File mode, float/float2/float3/float4 ports.
- Properties: Texture2D, Color, Float (Range → slider), Vector2/3/4.
