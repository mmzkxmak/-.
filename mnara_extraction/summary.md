# Mnara.apks extraction

- source: `Mnara.apks` — 459,739,793 bytes
- mode: `full`, workers: 4, elapsed: 891s
- splits: base.apk (1 bundles), split_config.arm64_v8a.apk (0 bundles), split_pad_sy.apk (2036 bundles)
- bundles processed: 2,038 (ACTR: 98)
- objects: 399,633
- exported files: 19,889 (955.2 MiB)
- raw (non-bundle) files: 1,310 (198.5 MiB)
- bundles with errors: 7

## Object types

| type | count |
| --- | --- |
| MonoBehaviour | 99,270 |
| GameObject | 88,687 |
| RectTransform | 55,402 |
| CanvasRenderer | 41,299 |
| Transform | 33,285 |
| ParticleSystemRenderer | 11,831 |
| ParticleSystem | 11,831 |
| MonoScript | 7,622 |
| Sprite | 6,695 |
| Texture2D | 6,412 |
| TextAsset | 5,309 |
| MeshRenderer | 4,909 |
| MeshFilter | 4,784 |
| Material | 4,763 |
| CanvasGroup | 3,972 |
| Animation | 2,068 |
| AssetBundle | 2,036 |
| AnimationClip | 1,743 |
| Mesh | 1,446 |
| SkinnedMeshRenderer | 1,170 |
| Canvas | 868 |
| Animator | 827 |
| SpriteRenderer | 790 |
| BoxCollider | 470 |
| SortingGroup | 398 |
| Shader | 377 |
| NavMeshObstacle | 280 |
| ShaderVariantCollection | 233 |
| LineRenderer | 177 |
| TrailRenderer | 100 |

## Analysis

- config tables converted to JSON: 29 (unparsed: 3)
- localization languages: 18 · keys: 258,138
- lua graph: 3,784 nodes · 7,899 edges · cycles: 8
- search index chunks: 94,066 (228.9 MiB)
- code study: 3,686 class · 64,762 method · 5 config link · 1,150 command · 0 event
- download archives: `audio.zip`, `mesh.zip`, `raw.zip`, `sprite.zip`, `text.zip`, `texture2d.zip`

## First errors

```
data.unity3d: Texture2D 22: ValueError('No image data found')
data.unity3d: Texture2D 22: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-bold.bundle: Texture2D -4122931229592190533: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal-cj.bundle: Texture2D -5993022162037743349: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal.bundle: Texture2D -9192368091006423124: ValueError('No image data found')
3rd_textmesh_pro_fonts_alibabapuhuiti-3-95-extrabold-cj.bundle: Texture2D 549658125708060389: ValueError('No image data found')
3rd_textmesh_pro_fonts_korean-bold.bundle: Texture2D 5944735822320187760: ValueError('No image data found')
```
