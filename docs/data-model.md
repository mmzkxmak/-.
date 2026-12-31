# نموذج البيانات — ماذا يُنتج الخط وبأي أعمدة

كل ما يلي مُولَّد آليًا؛ لا تُحرّره يدويًا، عدّل الخط وأعد التشغيل.

## `mnara_extraction/summary.json`

```jsonc
{
  "summary": {
    "source": "Mnara.apks",
    "source_size": 459739793,
    "source_sha256": "0121a938…",
    "mode": "full",
    "splits": [{ "name": "split_pad_sy.apk", "entries": 2053, "bundles": 2036 }],
    "bundles_seen": 2038,
    "bundles_encrypted": 98,
    "bundles_encrypted_decrypted": 98,
    "objects": 399633,
    "object_types": { "MonoBehaviour": 99270, "…": 0 },
    "exported_files": 19889,
    "exported_bytes": 1001418857,
    "raw_files": 1310,
    "bundles_with_errors": 7,
    "text_analysis": { "lua_files": 4105, "config_files": 68, "binary_files": 0 },
    "analysis": { "config_tables": 29, "languages": 18, "graph": {}, "fts": {}, "archives": {} }
  },
  "bundles": [
    {
      "bundle": "firstpkg_lua_scripts.bundle",
      "split": "split_pad_sy.apk",
      "encrypted": true,
      "input_bytes": 123456,
      "objects": 7,
      "types": { "TextAsset": 6, "AssetBundle": 1 },
      "exported": 6,
      "exported_bytes": 98765,
      "files": [["text/name__123.txt", 4567]],
      "errors": []
    }
  ]
}
```

## `manifest.csv` — ماذا يحتوي كل ملف حزمة

| العمود | المعنى |
| --- | --- |
| `split` | الحزمة الأم داخل `.apks` |
| `bundle` | اسم ملف الحزمة (مفتاح الربط مع `index.csv`) |
| `asset_type` | نوع كائن Unity (TextAsset · Texture2D · Mesh …) |
| `count` | عدد كائنات هذا النوع في الحزمة |
| `encrypted` | هل كانت الحزمة مشفّرة بـACTR |
| `bundle_bytes` | حجم الحزمة بعد الفك |

## `index.csv` — كل ملف مُصدَّر

`split, bundle, path, bytes` — حيث `path` نسبي إلى جذر التصدير (`text/…` · `texture2d/…` · `raw/…`).

## الإعدادات: `analysis/configs/<asset>.json` و`analysis/configs_catalog.csv`

| العمود | المعنى |
| --- | --- |
| `asset` | اسم الأصل (مثل `configs.buildingPosList.LayOutDataLv_25`) |
| `bundle` | الحزمة المصدر |
| `rows` | عدد الصفوف (عناصر الجدول الأعلى) |
| `max_columns` | أكبر عدد حقول في صف |
| `source_bytes` | حجم المصدر قبل التحويل |
| `json_file` | اسم ملف JSON الناتج |

التحويل: `return { … }` و`local X = {…} return X` ومفاتيح JSON‑style ومصفوفات `[1,2]` ودوال داخلية (تُستبدل بالنص `function(...)`). ما لا يُفكّ يُدرَج في `configs_failures.csv`.

## الترجمة: `analysis/l10n/<lang>.csv` و`analysis/l10n_catalog.csv`

`key,text` — المفتاح رقمي كما في اللعبة (`key` من `localizationCfgs`)، والملف بترميز UTF‑8‑BOM ليفتح في Excel. `l10n_catalog.csv`: `language, asset, keys, csv_file`.

## المخطّط: `analysis/lua_graph.json` / `.dot` / `lua_graph_summary.md`

```jsonc
{
  "nodes": [{ "id": "features.home.building.BuildingConstants", "in": 41, "out": 2, "present": true }],
  "edges": { "features.home.roles.RoleControllerManager": ["core.framework.mvc.BaseModuleController", "…"] },
  "stats": { "lua_files": 4036, "nodes": 3784, "edges": 7899, "missing_targets": 79, "cycles": 8 }
}
```

`present=false` تعني وحدة مطلوبة بـ`require` وغير موجودة في الحزمة.

## فهرس البحث: `analysis/lua_fts.db` (SQLite FTS5)

```sql
CREATE VIRTUAL TABLE lua USING fts5(bundle UNINDEXED, asset UNINDEXED, line UNINDEXED, body);
```

استعلامات عملية:

```sql
-- أين تُستدعى دالة معيّنة
SELECT asset, line FROM lua WHERE lua MATCH 'OnClickItem' LIMIT 20;

-- كل ما يذكره بند الترقية
SELECT asset, line, snippet(lua, 3, '[', ']', '…', 12)
FROM lua WHERE lua MATCH 'BuildingUpgradeConfig' LIMIT 10;

-- أين تُقرأ قيمة إعداد
SELECT asset, line FROM lua WHERE lua MATCH 'configs.data.ResearchGroupConfig';
```

## الأرشيفات: `dist/*.zip`

`text` · `texture2d` · `sprite` · `audio` · `mesh` · `raw` — كل أرشيف يحافظ على المسار النسبي الأصلي (`<bundle>/<kind>/<asset>__<pathId>.<ext>`).
