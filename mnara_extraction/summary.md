# Mnara.apks extraction

- source: `Mnara.apks` — 459,739,793 bytes
- mode: `full`, workers: 4, elapsed: 22s
- splits: base.apk (1 bundles), split_config.arm64_v8a.apk (0 bundles), split_pad_sy.apk (2036 bundles)
- bundles processed: 1,940 (ACTR: 0)
- objects: 27,118
- exported files: 530 (22.9 MiB)
- raw (non-bundle) files: 1,310 (198.5 MiB)
- bundles with errors: 1,897

## Object types

| type | count |
| --- | --- |
| MonoScript | 7,256 |
| MonoBehaviour | 6,900 |
| GameObject | 4,254 |
| RectTransform | 4,062 |
| CanvasRenderer | 2,710 |
| Sprite | 316 |
| ParticleSystem | 224 |
| ParticleSystemRenderer | 224 |
| Transform | 192 |
| Texture2D | 171 |
| Shader | 158 |
| CanvasGroup | 145 |
| LineRenderer | 87 |
| Canvas | 67 |
| Animation | 62 |
| TextAsset | 60 |
| AssetBundle | 48 |
| Material | 41 |
| AnimationClip | 33 |
| Font | 17 |
| AudioMixerGroupController | 6 |
| PreloadData | 5 |
| AnimatorController | 4 |
| Animator | 4 |
| SpriteRenderer | 4 |
| RenderSettings | 3 |
| LightmapSettings | 3 |
| NavMeshSettings | 3 |
| Cubemap | 3 |
| BoxCollider | 3 |

## First errors

```
data.unity3d: Texture2D 22: ValueError('No image data found')
data.unity3d: Texture2D 22: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-bold.bundle: Texture2D -4122931229592190533: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal-cj.bundle: Texture2D -5993022162037743349: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal.bundle: Texture2D -9192368091006423124: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibabapuhuiti-3-95-extrabold-cj.bundle: Texture2D 549658125708060389: ValueError('No image data found')
3rd_textmesh_pro_fonts_korean-bold.bundle: Texture2D 5944735822320187760: ValueError('No image data found')
actblankpkg_pfs.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actblankpkg_texs.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actlossrewardpkg_animation.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actlossrewardpkg_efs.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actlossrewardpkg_layoutvariant.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actlossrewardpkg_pfs.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
actlossrewardpkg_texs.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
battlepkg_sceneenv_battle_01.bundle: worker crashed repeatedly (UnityPy segfault); bundle skipped
```
