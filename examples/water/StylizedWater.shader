// Stylized water (URP, unlit, opaque). Test fixture for shader-teardown / shadergraph-build.
// Two counter-scrolling gradient-noise layers -> deep/shallow color, Fresnel horizon tint,
// thresholded foam. Noise matches Shader Graph 17.3's Gradient Noise (Hash Type: Deterministic).
Shader "ShaderToolbox/StylizedWater"
{
    Properties
    {
        _DeepColor ("Deep Color", Color) = (0.02, 0.16, 0.32, 1)
        _ShallowColor ("Shallow Color", Color) = (0.08, 0.55, 0.65, 1)
        _HorizonColor ("Horizon Color", Color) = (0.75, 0.9, 1, 1)
        _WaveScale ("Wave Scale", Range(1, 50)) = 12
        _WaveSpeed ("Wave Speed (XY)", Vector) = (0.05, 0.03, 0, 0)
        _FresnelPower ("Fresnel Power", Range(0.5, 10)) = 4
        _FoamThreshold ("Foam Threshold", Range(0, 1)) = 0.72
        _FoamColor ("Foam Color", Color) = (1, 1, 1, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Hashes.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _DeepColor;
                float4 _ShallowColor;
                float4 _HorizonColor;
                float _WaveScale;
                float4 _WaveSpeed;
                float _FresnelPower;
                float _FoamThreshold;
                float4 _FoamColor;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                float3 normalWS : TEXCOORD2;
            };

            // Gradient noise, same math as Shader Graph's Gradient Noise node (Deterministic hash).
            float2 GradientDir(float2 p)
            {
                float x; Hash_Tchou_2_1_float(p, x);
                return normalize(float2(x - floor(x + 0.5), abs(x) - 0.5));
            }
            float GradientNoise(float2 uv, float scale)
            {
                float2 p = uv * scale;
                float2 ip = floor(p);
                float2 fp = frac(p);
                float d00 = dot(GradientDir(ip), fp);
                float d01 = dot(GradientDir(ip + float2(0, 1)), fp - float2(0, 1));
                float d10 = dot(GradientDir(ip + float2(1, 0)), fp - float2(1, 0));
                float d11 = dot(GradientDir(ip + float2(1, 1)), fp - float2(1, 1));
                fp = fp * fp * fp * (fp * (fp * 6 - 15) + 10);
                return lerp(lerp(d00, d01, fp.y), lerp(d10, d11, fp.y), fp.x) + 0.5;
            }

            Varyings vert (Attributes v)
            {
                Varyings o;
                VertexPositionInputs pos = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionHCS = pos.positionCS;
                o.positionWS = pos.positionWS;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                o.uv = v.uv;
                return o;
            }

            half4 frag (Varyings i) : SV_Target
            {
                float t = _Time.y;
                float2 flow = _WaveSpeed.xy * t;

                // two counter-scrolling noise layers
                float nA = GradientNoise(i.uv + flow, _WaveScale);
                float nB = GradientNoise(i.uv - flow, _WaveScale * 1.7);
                float n = (nA + nB) * 0.5;

                float3 water = lerp(_DeepColor.rgb, _ShallowColor.rgb, n);

                // Fresnel horizon tint
                float3 N = normalize(i.normalWS);
                float3 V = GetWorldSpaceNormalizeViewDir(i.positionWS);
                float fresnel = pow(1.0 - saturate(dot(N, V)), _FresnelPower);
                float3 col = lerp(water, _HorizonColor.rgb, fresnel);

                // foam on noise peaks
                col += step(_FoamThreshold, n) * _FoamColor.rgb;
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
