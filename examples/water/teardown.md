# StylizedWater → Shader Graph teardown

**Shader Graph 17.3.0** from `Packages/packages-lock.json` (endfielding) · docs base `https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/` · Target **Universal** · Material **Unlit** · Graph Settings: Surface Type Opaque, Render Face Front, Alpha Clipping off (all defaults).

```mermaid
flowchart LR
  subgraph Blackboard
    prop_deep[/"_DeepColor : Color"/]
    prop_shallow[/"_ShallowColor : Color"/]
    prop_horizon[/"_HorizonColor : Color"/]
    prop_scale[/"_WaveScale : Float"/]
    prop_speed[/"_WaveSpeed : Vector2"/]
    prop_fpow[/"_FresnelPower : Float"/]
    prop_foamT[/"_FoamThreshold : Float"/]
    prop_foamC[/"_FoamColor : Color"/]
  end
  subgraph Fragment
    subgraph g_motion["1 · Wave motion"]
      time["Time"]
      flow["Multiply"]
      negflow["Negate"]
      uvA["Tiling And Offset"]
      uvB["Tiling And Offset"]
    end
    subgraph g_pattern["2 · Two noise layers → wave height"]
      scaleB["Multiply<br/>B: 1.7"]
      noiseA["Gradient Noise<br/>Hash Type: Deterministic"]
      noiseB["Gradient Noise<br/>Hash Type: Deterministic"]
      sumN["Add"]
      avgN["Multiply<br/>B: 0.5"]
    end
    subgraph g_color["3 · Deep → shallow color"]
      water["Lerp"]
    end
    subgraph g_fresnel["4 · Horizon tint (Fresnel)"]
      fres["Fresnel Effect"]
      tint["Lerp"]
    end
    subgraph g_foam["5 · Foam on crests"]
      foamStep["Step"]
      foamCol["Multiply"]
      final["Add"]
    end
  end
  subgraph MasterStack
    out_base(["Base Color"])
  end
  prop_speed -->|"Out → A"| flow
  time -->|"Time → B"| flow
  flow -->|"Out → In"| negflow
  flow -->|"Out → Offset"| uvA
  negflow -->|"Out → Offset"| uvB
  uvA -->|"Out → UV"| noiseA
  prop_scale -->|"Out → Scale"| noiseA
  uvB -->|"Out → UV"| noiseB
  prop_scale -->|"Out → A"| scaleB
  scaleB -->|"Out → Scale"| noiseB
  noiseA -->|"Out → A"| sumN
  noiseB -->|"Out → B"| sumN
  sumN -->|"Out → A"| avgN
  prop_deep -->|"Out → A"| water
  prop_shallow -->|"Out → B"| water
  avgN -->|"Out → T"| water
  prop_fpow -->|"Out → Power"| fres
  water -->|"Out → A"| tint
  prop_horizon -->|"Out → B"| tint
  fres -->|"Out → T"| tint
  prop_foamT -->|"Out → Edge"| foamStep
  avgN -->|"Out → In"| foamStep
  foamStep -->|"Out → A"| foamCol
  prop_foamC -->|"Out → B"| foamCol
  tint -->|"Out → A"| final
  foamCol -->|"Out → B"| final
  final -->|"Out → Base Color"| out_base
```

## Node table

| ID | Node | Settings | Doc (verified 200, ports checked) |
|---|---|---|---|
| time | Time | output `Time` (= `_Time.y`) | [Time-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Time-Node.html) |
| flow, scaleB, avgN, foamCol | Multiply | scaleB `B: 1.7`, avgN `B: 0.5` | [Multiply-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Multiply-Node.html) |
| negflow | Negate | | [Negate-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Negate-Node.html) |
| uvA, uvB | Tiling And Offset | UV default UV0, Tiling default (1,1) | [Tiling-And-Offset-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Tiling-And-Offset-Node.html) |
| noiseA, noiseB | Gradient Noise | Hash Type: Deterministic | [Gradient-Noise-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Gradient-Noise-Node.html) |
| sumN, final | Add | | [Add-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Add-Node.html) |
| water, tint | Lerp | | [Lerp-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Lerp-Node.html) |
| fres | Fresnel Effect | Normal / View Dir defaults (world space) | [Fresnel-Effect-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Fresnel-Effect-Node.html) |
| foamStep | Step | | [Step-Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Step-Node.html) |

Port names also cross-checked against the live node catalog (`SgCatalog.cs`, 205 nodes).

## Notes

- **Gradient Noise math:** SG 17.3 generates `Hash_Tchou_2_1` (core `Hashes.hlsl`) for Hash Type *Deterministic*, read from `GradientNoiseNode.cs` in the installed package. The original shader uses the same hash, so the noise matches exactly. Older docs/samples show a `% 289` hash; that is Hash Type *LegacyMod*.
- **Fresnel:** SG computes `pow(1 - saturate(dot(normalize(Normal), ViewDir)), Power)` with `ViewDir = GetWorldSpaceNormalizeViewDir(positionWS)`: identical to the original.
- **Vector widths:** `_WaveSpeed` is a Vector4 in ShaderLab `Properties`, used as `.xy`; in the graph it is a Vector2 property. Color lerps/adds run on Vector4; Base Color takes `.xyz`, matching the original's `.rgb`.
- **Dropped as boilerplate:** `TransformObjectToHClip` / `GetVertexPositionInputs`, `TransformObjectToWorldNormal` (the target provides position, world normal and view direction).
- **Not expressible with the current converter:** vertex wave displacement (no vertex-block wiring), depth-based shoreline foam and refraction (need Transparent + Scene Depth / Scene Color). Left out of this fixture on purpose.
