# TintUnlit teardown (fixture)

Shader Graph 17.3.0 (packages-lock.json) · URP · Unlit · Opaque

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
  end
  prop_mainTex -->|"Out → Texture"| tex
  uv0 -->|"Out → UV"| tex
  tex -->|"RGBA → A"| mul1
  prop_color -->|"Out → B"| mul1
  prop_tint -->|"Out → B"| lerp1
  tex -->|"A → T"| lerp1
  mul1 -->|"Out → A"| mul2
  lerp1 -->|"Out → B"| mul2
  mul2 -->|"Out → Base Color"| out_base
```
