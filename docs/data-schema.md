# مخطّط البيانات (SQL) للطبقة المُعاد بناؤها

> مولَّد بـ`tools/engine_schema.py` من مقاسات الدراسة: رسائل، أحداث، إعدادات، أصناف، أنواع C#.
> محرّك: SQLite 3.40.1 · الملف: `engine/data.sqlite` (غير مُثبَّت في git) · المخطّط: `engine/schema.sql`.

## الجداول والصفوف

| الجدول | الصفوف |
| --- | --- |
| `config_module` | 204 |
| `config_table` | 25 |
| `csharp_type` | 12,564 |
| `event` | 1,745 |
| `event_file` | 3,720 |
| `image` | 112 |
| `lua_class` | 3,686 |
| `message` | 1,762 |
| `message_handler` | 3,463 |

## استعلامات جاهزة (نتائج فعلية)

### أكثر عائلات الرسائل

```sql
SELECT family, direction, messages, handlers
        FROM v_message_family
        ORDER BY messages DESC LIMIT 8
```

| Activities | S2CName | 182 | 360 |
| --- | --- | --- | --- |
| Activities | C2SName | 125 | 248 |
| League | S2CName | 66 | 129 |
| Chat | S2CName | 55 | 101 |
| League | C2SName | 55 | 108 |
| SandTable | S2CName | 50 | 90 |
| DawnIsland | S2CName | 48 | 101 |
| PersonalSpace | S2CName | 47 | 90 |

### رسائل بأكثر من 5 معالجات

```sql
SELECT name, handler_count FROM message
        WHERE handler_count > 5 ORDER BY handler_count DESC, name LIMIT 8
```

| S2CName.Map_MapLandPush | 9 |
| --- | --- |
| S2CName.Reward_GetReward | 9 |

### مديرو الإعدادات ومدى وصولهم

```sql
SELECT manager, tables, module_links FROM v_config_reach LIMIT 8
```

| features.home.building.BuildingConfigManager | 15 | 1335 |
| --- | --- | --- |
| features.home.citizen.CitizenConfigManager | 3 | 105 |
| features.home.zone.ZoneConfigManager | 1 | 18 |
| features.home.level.models.HomeLevelConfigManager | 4 | 8 |
| features.home.bridgeRoads.BridgeRoadsConfigManager | 1 | 3 |
| features.home.scenery.SceneriesConfigManager | 1 | 3 |

### أكثر الأحداث استماعًا

```sql
SELECT name, dispatchers, listeners FROM event
        ORDER BY listeners DESC, name LIMIT 8
```

| EventConstants.DATABASE_GOODS_ON_ITEM_CHG | 0 | 134 |
| --- | --- | --- |
| EventConstants.DATABASE_ACT_ON_GET_TASK_REWARD | 0 | 89 |
| EventConstants.DATABASE_ACT_ON_ACT_INFO_PUSH | 1 | 85 |
| EventConstants.DATABASE_ACT_ON_ACT_TAIL_PUSH | 1 | 44 |
| EventConstants.DATABASE_RANK_GET_RANK_INFO | 0 | 40 |
| EventConstants.ACT_ON_ACT_GAME_DAY_CHANGED | 1 | 36 |
| EventConstants.PANEL_CLOSE_SUCCESS | 2 | 29 |
| EventConstants.DATABASE_GIFT_STORE_ON_GIFT_INFO_CHG_PUSH | 0 | 28 |

### أكثر الأسس وراثةً في Lua

```sql
SELECT base, COUNT(*) AS children FROM lua_class
        WHERE base IS NOT NULL AND base != ''
        GROUP BY base ORDER BY children DESC LIMIT 8
```

| BaseWidgetController | 1201 |
| --- | --- |
| BasePopupPanelController | 610 |
| Base | 425 |
| GuideBaseAction | 180 |
| BaseFullPanelController | 168 |
| EntranceSubViewBase | 96 |
| BaseModuleController | 95 |
| GuideBaseCondition | 90 |

### أكبر أنواع C#

```sql
SELECT namespace || '.' || name AS type, methods, fields FROM csharp_type
        ORDER BY methods DESC LIMIT 8
```

| TMPro.TMP_Text | 357 | 257 |
| --- | --- | --- |
| XLua.ObjectTranslator | 330 | 195 |
| UnityEngine.Mesh | 312 | 0 |
| UnityEngine.UIElements.VisualElement | 290 | 59 |
| UnityEngine.Animator | 280 | 0 |
| System.Xml.XmlTextReaderImpl | 271 | 77 |
| System.Data.ExceptionBuilder | 256 | 0 |
| System.Convert | 245 | 5 |

## لماذا هذا مفيد

1. `DatabaseConst` خريطة بايثون/Lua في الذاكرة؛ هنا صار **جدولًا** يمكن الاستعلام عنه وربطه بمفتاح أجنبي.
2. `v_message_family` و`v_config_reach` يجيبان عن أسئلة كانت تحتاج كتابة سكربت في كل مرة.
3. أي إعادة بناء للطبقة تحتاج مخطّطًا قبل الكود — هذا هو المخطّط، مسنودًا بأرقام مقيسة لا بتقدير.

