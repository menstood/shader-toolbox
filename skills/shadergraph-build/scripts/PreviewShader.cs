// Renders one shader (a .shadergraph or .shader) for visual review when there is no original to
// compare against, e.g. a graph designed with shader-brainstorm. One row per property preset,
// columns: sphere lit from the front | sphere lit from the top | plane seen at a grazing angle.
// Also reports per-view statistics that catch obvious bugs: NaN/Inf pixels, blown-out (>1) pixels,
// all-black output, mean color.
//
// Config: Temp/sgbuild_preview.txt
//   shader=Assets/.../Name.shadergraph
//   preset Default                              (rows; without any preset line, one row of defaults)
//   preset Calm
//   float _WaveScale=6                         (applies to the preset above it)
//   color _DeepColor=0.0,0.1,0.2,1
//   vector _WaveSpeed=0.01,0,0,0
//   texture _MainTex=Assets/.../albedo.png     (or: gradient u | gradient v | gradient uv | rgba r,g,b,a)
// Every preset starts from the shader's defaults.
// Run:    unity command script eval --file <this> --timeout 180
// Output: returned text, also written to Temp/sgbuild_preview_result.txt; sheet at Temp/sgbuild_preview.png.
// Animated shaders: the sheet is one moment in time. Run it twice to see motion.
string shaderPath = null;
var cfg = System.IO.File.ReadAllLines("Temp/sgbuild_preview.txt");
var presets = new System.Collections.Generic.List<(string name, System.Collections.Generic.List<string> lines)>();
foreach (var raw in cfg)
{
    var l = raw.Trim();
    if (l.StartsWith("shader=")) shaderPath = l.Substring(7).Trim();
    else if (l.StartsWith("preset ")) presets.Add((l.Substring(7).Trim(), new System.Collections.Generic.List<string>()));
    else if (l.Length > 0 && !l.StartsWith("#"))
    {
        if (presets.Count == 0) presets.Add(("Default", new System.Collections.Generic.List<string>()));
        presets[presets.Count - 1].lines.Add(l);
    }
}
if (presets.Count == 0) presets.Add(("Default", new System.Collections.Generic.List<string>()));
var shader = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Shader>(shaderPath);
if (shader == null) return "missing shader: " + shaderPath;

var temp = new System.Collections.Generic.List<UnityEngine.Object>();
float[] Floats(string s) => System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(s.Split(','), x => float.Parse(x.Trim(), System.Globalization.CultureInfo.InvariantCulture)));
UnityEngine.Texture Procedural(string spec)
{
    var t = new UnityEngine.Texture2D(64, 64, UnityEngine.TextureFormat.RGBA32, false, true) { wrapMode = UnityEngine.TextureWrapMode.Clamp };
    float[] c = spec.StartsWith("rgba") ? Floats(spec.Substring(4)) : null;
    for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++)
    {
        float u = (x + 0.5f) / 64, v = (y + 0.5f) / 64;
        t.SetPixel(x, y, c != null ? new UnityEngine.Color(c[0], c[1], c[2], c[3])
            : spec == "gradient u" ? new UnityEngine.Color(u, u, u, 1)
            : spec == "gradient v" ? new UnityEngine.Color(v, v, v, 1)
            : new UnityEngine.Color(u, v, 0.5f * (u + v), 1));
    }
    t.Apply(); temp.Add(t); return t;
}
var unknown = new System.Collections.Generic.List<string>();
UnityEngine.Material MakeMaterial(System.Collections.Generic.List<string> lines)
{
    var m = new UnityEngine.Material(shader); temp.Add(m);
    foreach (var l in lines)
    {
        int sp = l.IndexOf(' '), eq = l.IndexOf('=');
        if (sp < 0 || eq < sp) continue;
        var kind = l.Substring(0, sp); var name = l.Substring(sp + 1, eq - sp - 1).Trim(); var val = l.Substring(eq + 1).Trim();
        if (!m.HasProperty(name)) { if (!unknown.Contains(name)) unknown.Add(name); continue; }
        if (kind == "texture") m.SetTexture(name, val.StartsWith("Assets/") ? UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture>(val) : Procedural(val));
        if (kind == "float") m.SetFloat(name, Floats(val)[0]);
        if (kind == "color") { var c = Floats(val); m.SetColor(name, new UnityEngine.Color(c[0], c[1], c[2], c.Length > 3 ? c[3] : 1)); }
        if (kind == "vector") { var c = Floats(val); m.SetVector(name, new UnityEngine.Vector4(c[0], c.Length > 1 ? c[1] : 0, c.Length > 2 ? c[2] : 0, c.Length > 3 ? c[3] : 0)); }
    }
    return m;
}

var scene = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
UnityEngine.GameObject Add(UnityEngine.GameObject g) { UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(g, scene); return g; }
var sphere = Add(UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Sphere));
var plane = Add(UnityEngine.GameObject.CreatePrimitive(UnityEngine.PrimitiveType.Quad));
plane.transform.rotation = UnityEngine.Quaternion.Euler(90, 0, 0); plane.transform.localScale = new UnityEngine.Vector3(4, 4, 1);
foreach (var g in new[] { sphere, plane }) g.GetComponent<UnityEngine.MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
var cam = Add(new UnityEngine.GameObject("sgPreviewCam")).AddComponent<UnityEngine.Camera>();
cam.scene = scene; cam.clearFlags = UnityEngine.CameraClearFlags.SolidColor;
var bgColor = new UnityEngine.Color(0.18f, 0.18f, 0.2f, 1); cam.backgroundColor = bgColor; cam.fieldOfView = 30f;
var light = Add(new UnityEngine.GameObject("sgPreviewLight")).AddComponent<UnityEngine.Light>();
light.type = UnityEngine.LightType.Directional; light.intensity = 1.2f; light.color = new UnityEngine.Color(1f, 0.95f, 0.9f); light.shadows = UnityEngine.LightShadows.None;

const int W = 192, H = 192;
var rt = new UnityEngine.RenderTexture(W, H, 24, UnityEngine.RenderTextureFormat.ARGBFloat, UnityEngine.RenderTextureReadWrite.Linear);
cam.targetTexture = rt;
var views = new (string name, bool onPlane, UnityEngine.Vector3 camPos, UnityEngine.Vector3 lightEuler)[] {
    ("sphere-front", false, new UnityEngine.Vector3(0.6f, 0.3f, 2.6f), new UnityEngine.Vector3(20, 200, 0)),
    ("sphere-top",   false, new UnityEngine.Vector3(0.6f, 0.3f, 2.6f), new UnityEngine.Vector3(75, 150, 0)),
    ("plane-grazing", true, new UnityEngine.Vector3(0f, 0.9f, 3.2f),   new UnityEngine.Vector3(35, 200, 0)) };

var report = new System.Text.StringBuilder(shader.name + "\n");
var sheet = new UnityEngine.Texture2D(W * views.Length, H * presets.Count, UnityEngine.TextureFormat.RGBA32, false); temp.Add(sheet);
for (int pi = 0; pi < presets.Count; pi++)
{
    var mat = MakeMaterial(presets[pi].lines);
    report.Append("preset " + presets[pi].name + "\n");
    for (int vi = 0; vi < views.Length; vi++)
    {
        var v = views[vi];
        sphere.SetActive(!v.onPlane); plane.SetActive(v.onPlane);
        (v.onPlane ? plane : sphere).GetComponent<UnityEngine.MeshRenderer>().sharedMaterial = mat;
        cam.transform.position = v.camPos; cam.transform.LookAt(v.onPlane ? new UnityEngine.Vector3(0, 0, -0.3f) : UnityEngine.Vector3.zero);
        light.transform.rotation = UnityEngine.Quaternion.Euler(v.lightEuler);
        cam.Render();
        var prev = UnityEngine.RenderTexture.active; UnityEngine.RenderTexture.active = rt;
        var t = new UnityEngine.Texture2D(W, H, UnityEngine.TextureFormat.RGBAFloat, false, true);
        t.ReadPixels(new UnityEngine.Rect(0, 0, W, H), 0, 0); t.Apply();
        UnityEngine.RenderTexture.active = prev;
        var px = t.GetPixels(); UnityEngine.Object.DestroyImmediate(t);
        int cover = 0, nan = 0, blown = 0, black = 0; double r = 0, g = 0, b = 0;
        for (int i = 0; i < px.Length; i++)
        {
            var c = px[i];
            bool isBg = UnityEngine.Mathf.Abs(c.r - bgColor.linear.r) < 1e-4f && UnityEngine.Mathf.Abs(c.g - bgColor.linear.g) < 1e-4f && UnityEngine.Mathf.Abs(c.b - bgColor.linear.b) < 1e-4f;
            if (float.IsNaN(c.r + c.g + c.b) || float.IsInfinity(c.r + c.g + c.b)) { nan++; c = UnityEngine.Color.magenta; }
            else if (!isBg)
            {
                cover++; r += c.r; g += c.g; b += c.b;
                if (UnityEngine.Mathf.Max(c.r, UnityEngine.Mathf.Max(c.g, c.b)) > 1f) blown++;
                if (c.r + c.g + c.b < 0.003f) black++;
            }
            sheet.SetPixel(vi * W + i % W, (presets.Count - 1 - pi) * H + i / W, c.gamma);
        }
        int n = UnityEngine.Mathf.Max(1, cover);
        report.AppendFormat("  {0,-13} pixels={1} mean=({2:F3},{3:F3},{4:F3}) nan={5} blown>1={6} black={7}\n",
            v.name, cover, r / n, g / n, b / n, nan, blown, black);
    }
}
if (unknown.Count > 0) report.Append("WARNING properties not on shader (ignored): " + string.Join(", ", unknown) + "\n");
sheet.Apply();
System.IO.File.WriteAllBytes("Temp/sgbuild_preview.png", sheet.EncodeToPNG());
report.Append("sheet: Temp/sgbuild_preview.png (rows: presets; columns: sphere-front | sphere-top | plane-grazing; NaN pixels shown magenta)\n");
System.IO.File.WriteAllText("Temp/sgbuild_preview_result.txt", report.ToString());
cam.targetTexture = null; rt.Release(); temp.Add(rt);
UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene);
foreach (var o in temp) UnityEngine.Object.DestroyImmediate(o);
return report.ToString();
