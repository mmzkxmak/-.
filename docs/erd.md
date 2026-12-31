# خريطة البيانات والطبقات (ERD مستخلص من الشيفرة)

> كل رقم هنا مقيس من مخرجات فعلية في `mnara_extraction/study/` و`mnara_extraction/il2cpp/`، لا من تقدير.
> المصدر: `config_map.csv` · `net_messages.csv` · `events.csv` · `class_hierarchy.csv`.

## ١. الطبقات كما هي فعلًا

```mermaid
flowchart TD
    P["البروتوكول<br/>proto.* (89 ملفًا)"] -->|encodeNet / decodeNet| N["C2SName / S2CName<br/>1,762 رسالة"]
    N -->|DatabaseConst<br/>1,570 تعريفًا| M["خريطة الرسائل<br/>message → event"]
    M --> D["Database<br/>74 صنفًا فرعيًا"]
    D -->|self:dispatch(event)| E["EventConstants.DATABASE_*<br/>602 حدثًا"]
    E --> C["وحدات وواجهات<br/>1,550 حدثًا بمستمعين"]
    C --> S["ConfigManager<br/>6 مديرين"]
    S -->|pg.loadConfig| T["جداول الإعدادات<br/>29 جدولًا"]
```

| الطبقة | العنصر | العدد المقيس | ملف المصدر |
| --- | --- | --- | --- |
| النقل | رسائل `C2SName` + `S2CName` | 1,762 (716 + 1,046) | `net_messages.csv` |
| النقل | رسائل بلا تعريف في `DatabaseConst` | 192 | `net_messages.csv` |
| البيانات | `Database` وأصنافه الفرعية | 74 صنفًا | `class_hierarchy.csv` |
| الأحداث | `EventConstants` كلها | 1,745 | `events.csv` |
| الأحداث | أحداث `DATABASE_*` (طبقة البيانات) | 602 | `events.csv` |
| الإعدادات | جداول مرتبطة بمدير | 25 وصلة / 6 مديرين | `config_map.csv` |
| الإعدادات | جداول مُحوّلة إلى JSON | 29 (3 غير محلّلة) | `analysis/configs_catalog.csv` |
| الشيفرة | أصناف Lua | 3,686 · 64,762 دالة | `class_hierarchy.csv` |
| الشيفرة | مراجع `ModuleControllerCenter` | 15,387 في 2,839 ملفًا | `idiom_counts.csv` |
| المحرّك | أنواع C# (IL2CPP) | **14,096** نوعًا في 112 تجميعًا | `il2cpp/summary.md` |
| المحرّك | دوال C# / حقولها | **102,945** دالة · 58,797 حقلًا | `il2cpp/diagnostics.txt` |
| الجسر | أغلفة xLua المُولَّدة | 609 غلافًا من 655 نوعًا | `il2cpp/types.csv` |
| الجسر | مراجع `CS.*` في Lua | 406 مرجعًا، 390 مُحلًّا (96%) | `study/csharp_binding.csv` |

## ٢. مسار الرسالة (من البايت إلى الشاشة)

```text
proto.Building.BuildingUpgradeReq            (bytes)
  → Protobuf.encodeNet(C2SName.Building_BuildingUpgrade, req)
  → السيرفر → S2CName.Building_BuildingUpgradeAck
  → DatabaseHome:handleNetMsg(protoName, rspData, reqData, code, extParams)
      event = DatabaseConst[S2CName.<X>].event        -- 1,570 تعريفًا
  → self:dispatch(event, rspData, reqData, code, extParams)
  → المستمعون: self:addListener(EventConstants.DATABASE_<X>, ...)   (602 حدثًا)
  → الوحدة تحدّث Model ثم تطلق حدثًا داخليًا للواجهة
```

نقطتان مهمّتان هندسيّتان:

1. **الإرسال بالمتغيّر**: `self:dispatch(event, …)` حيث `event` مشتق من الخريطة، لا ثابت مكتوب. لذلك الأحداث `DATABASE_*` تظهر بلا مرسِل حرفي (0 في `events.csv`) — وهذا سبب بنيوي لا خطأ تحليل.
2. **`handleNetMsg` مركزي**: يظهر في 10 ملفات فقط (16 ذكرًا) لأن التوزيع يحدث في `core.database.Database`، ثم تتفرّع الأصناف الـ74 عبر `onHandle<Msg>` أو عبر الأحداث.

## ٣. عائلات الرسائل (أكثر 12)

| العائلة | رسائل |
| --- | --- |
| `Activities_*` | 307 |
| `League_*` | 121 |
| `Chat_*` | 93 |
| `SandTable_*` | 85 |
| `DawnIsland_*` | 78 |
| `PersonalSpace_*` | 75 |
| `KingWar_*` | 69 |
| `Soldier_*` | 41 |
| `SeaAreaTrade_*` | 39 |
| `Mail_*` | 36 |
| `OasisWar_*` | 35 |
| `User_*` | 34 |

الرسائل ذات المعالجات الأكثر: `S2CName.Map_MapLandPush` (9) · `S2CName.Reward_GetReward` (9) · `C2SName.PersonalSpace_PSThumbUp` (5) · `S2CName.Boost_BoostInfoPush` (5).

## ٤. طبقة الإعدادات (القراءة فقط)

```mermaid
erDiagram
    MODULE ||--o{ MODULE_CONTROLLER : "ينادي getConfigMgr"
    MODULE_CONTROLLER }o--|| CONFIG_MANAGER : "مدير الحزمة"
    CONFIG_MANAGER ||--o{ CONFIG_TABLE : "pg.loadConfig"
    CONFIG_TABLE ||--o{ CONFIG_ROW : "id → row"
    DATABASE }o--|| CONFIG_TABLE : "يقرأ عبر المدير"
    MODULE ||--o{ DATABASE : "DatabaseCenter.<x>"
```

- الجدول مقروء فقط: `__newindex` يرفع `Attempt to modify read-only table` — أي أن أي «كتابة» في الإعدادات خطأ برمجي.
- الربط الحقيقي: `XxxConfigManager` → `pg.loadConfig("Table")` (1,844 استدعاءً في الشيفرة).
- أكبر حزمة ربطًا: `features.home.building.BuildingConfigManager` يخدم 6 جداول و**89 ملفًا** داخلها.
- `pg.load("configs")` يظهر 726 مرة لكنه تحميل الوحدة لا ربط الجدول — لذلك لا يُستخدم كدليل ربط.

## ٥. طبقة الوحدات والواجهات

| النمط | العدد | الدلالة |
| --- | --- | --- |
| `ModuleControllerCenter.<Module>` | 15,387 | نقطة الوصول الوحيدة للوحدات |
| `DatabaseCenter.<x>` | 6,723 | الوصول لطبقة البيانات |
| `self:addListener(EventConstants.…)` | 3,762 | الربط بالأحداث |
| `self:dispatch(EventConstants.…)` | 1,454 | الإرسال المباشر |
| `BaseWidgetController` / `BasePopupPanelController` / `BaseFullPanelController` | 1,201 / 610 / 168 | تسلسل الواجهات |

## ٥-ب. ما تحت Lua: طبقة C#

| الطبقة | الأرقام | ملاحظة |
| --- | --- | --- |
| `Assembly-CSharp.dll` | 2,680 نوعًا | كود اللعبة C# |
| `LB.*` | 938 نوعًا / 50 نطاقًا | نواة اللعبة: `LuaHelper` 221 دالة · `MapSystem` 94 · `CameraController` 77 |
| `XLua` | 655 نوعًا، منها **609** غلافًا في `XLua.CSObjectWrap` | الواجهة التي تناديها Lua |
| `YooAsset` | 228 نوعًا | إدارة الحزم والأصول (بديل AssetBundle اليدوي) |
| `Amazon.*` | 606 نوعًا | رفع الملفات عبر S3 |
| `Cinemachine` / `FMODUnity` | 98 / 55 | كاميرا سينمائية، صوت FMOD |
| `UnityEngine.*` / `System.*` | 2,090 / 2,996 | الإطار (خارج نطاق إعادة البناء) |

هذا يفسّر عزل الطبقتين: Lua لا يلمس Unity مباشرة، بل عبر أغلفة xLua (`CS.LB.UISystem.UIView` …) — أي أن **حدّ إعادة البناء هو `LB.*`**: ما دام هذا النطاق يقدّم نفس الواجهة، يمكن استبدال ما فوقه أو ما تحته.

## ٦. ما يعنيه هذا لإعادة البناء

1. **البيانات**: بديل `Database` = جدول واحد `message → handler` صريح (بدل `DatabaseConst` + متغيّر)، مع مستمعين مُسجَّلين بالثابت ⇒ يصبح كل مسار قابلًا للتحليل الساكن.
2. **الإعدادات**: بديل `ConfigManager` = وصول مُصرَّح بالجدول (`Config.get("BuildingConfig", id)`) مع فهرس مسبق، وإلغاء الـ`read-only` الغامض لصالح نوع ثابت.
3. **الوحدات**: بديل `ModuleControllerCenter` = حاوية حقن واضحة (DI) تُسجّل `Module` ومديرها، فتُحلّ علاقة «وحدة ← مدير» وقت التحميل لا وقت التشغيل.
4. **الأحداث**: تسمية مُولَّدة من النوع (`EVENT.DATABASE.Reward.Updated`) تُغني عن `string.upper(eventName)` وعن الأحداث المحسوبة.
