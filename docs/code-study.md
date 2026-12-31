# دراسة الشيفرة — الآلية والأوامر والطبقات

هذا الملف **مبني على حقائق مستخرجة آليًا** من 4,105 وحدة Lua داخل `Mnara.apks`، لا على تخمين. الأدلة الخام في `mnara_extraction/study/`:

| الملف | ماذا يحوي |
| --- | --- |
| `class_hierarchy.csv` | 3,686 صنفًا: الصنف ← الأب ← الأصل المعرِّف |
| `methods.csv` | 64,762 دالة: المالك · الاسم · ثابت/كائن · عدد الوسائط (في artifact) |
| `core_api.md` | تواقيع دوال `core.*` (النواة) |
| `idioms.txt` | أسطر حقيقية من الكود لكل اصطلاح مهم |
| `commands.csv` | 1,150 معرّف أمر/ثابت رقمي |
| `entrypoints.csv` | دوال دورة الحياة (`OnCreate`, `OnShow`, `Update` …) |
| `config_usage.csv` | ربط الإعدادات بالوحدات (5 وصلات مباشرة — الربط الفعلي غير مباشر، انظر §٥) |

---

## ١. تسلسل الإقلاع

```
main
 ├─ require("configs.init")      → pg.register("configs", require("configs.configs"))
 ├─ core.init                    → require("proto.c2skeymap")
 └─ features.init                → require("proto.code")
```

الدليل: أسطر من `main` و`configs.init` و`core.init` و`features.init` في `idioms.txt`. المفهوم الأساسي: **سجل حزم (`pg`)** — كل ملف يُسجّل نفسه في مساحة اسم، والتحميل بالاسم لا بالمسار:

```lua
pg.register("configs", require("configs.configs"))
pg.load("configs").register("ShadowActionDispatch", { ... })
```

النتيجة العملية: `configs.<Name>` و`pg.load(...)` هي نقطة الوصول الموحّدة للبيانات، والتهيئة مرتّبة (بيانات ← بروتوكول ← ميزات).

## ٢. نظام الأصناف

لا يوجد `Class(...)` كبير؛ الاصطلاح هو `class` من `core.pg.class`:

```lua
local Database = class("Database", EventListener)
local BaseComponent = class("BaseComponent", ObjectPool)
```

الأب قد يكون كائنًا (mixin/مسبح كائنات) لا صنفًا فقط. توزيع الوراثة الفعلي:

| الأب | عدد الأصناف | الدلالة |
| --- | --- | --- |
| `BaseWidgetController` | **1,201** | عنصر واجهة داخل شاشة |
| `BasePopupPanelController` | **610** | نافذة منبثقة |
| `Base` | 425 | جذر عام |
| `GuideBaseAction` | 180 | خطوة في دليل المبتدئين |
| `BaseFullPanelController` | 168 | شاشة كاملة |
| `EntranceSubViewBase` | 96 | عرض فرعي داخل مدخل |
| `BaseModuleController` | **95** | وحدة ميزة (منطق) |
| `ObjectPool` | 81 | كائنات قابلة لإعادة الاستخدام |
| `Database` | **74** | قاعدة بيانات ميزة |

اقرأها هكذا: **الواجهة هي الكتلة الأكبر (1,201 + 610 + 168)، والمنطق فقط 95 وحدة**. أي تطوير جدي يبدأ من الـ95 وحدة ومن الـ74 قاعدة بيانات، لا من الشاشات.

## ٣. طبقة MVC

الأصناف الأساسية في `core.framework.mvc.*`:

| الصنف | الدور |
| --- | --- |
| `BaseController` | الجذر: دورة حياة + تحميل أصول |
| `BaseModuleController` | وحدة ميزة: `onGameInit`, `getConfigMgr`, تفعيل/تعطيل |
| `BasePanelController` / `BaseFullPanelController` | شاشة: `onLoadPanel(canvasType, data, self, tWindowParam)` |
| `BasePopupPanelController` | منبثقة + إدارة القناع (`transferPopupMask`) |
| `BaseWidgetController` | عنصر داخل شاشة |
| `BaseAssetController` | تحكم في تحميل حزمة أصول (`AssetManager.QueryPkgGroupName`) |
| `IGuideSupport` | واجهة دعم دليل المبتدئين |

الوصول بين الأجزاء يتم عبر مركز واحد مركزي — لا مراجع مباشرة:

```lua
ModuleControllerCenter.LoginController:onGameInit()
ModuleControllerCenter.WindowsController:onLoadPanel(canvasType, data, self, tWindowParam)
```

## ٤. طبقة البيانات

`core.database.Database` (74 صنفًا يرثه) هو العقد الموحّد بين الشبكة والحالة:

```lua
Database:handleNetMsg(protoName, rspData, reqData, code, extParams)
Database:getData() / :reset() / :resetGetServerData()
Database:onInit() / :onResetGame() / :onReconnect() / :onDestroy()
Database:getRedPointCount()
```

قراءة ذلك: كل ميزة لها `Database<Feature>`، تستقبل رسائلها بالاسم، وتُدير **إعادة الاتصال** و**نقاط الإشعار (red points)** داخليًا. الوصول عبر `DatabaseCenter.<feature>`:

```lua
DatabaseCenter.home:getBuildingConfigManager():getHomeFactorByKey("lens_zoom").value1
```

## ٥. طبقة الإعدادات (المفتاح لفهم الربط)

الإعدادات **جداول للقراءة فقط** مع قيمة افتراضية عند غياب المفتاح:

```lua
local base = {
  __index = defaultValueTable,
  __newindex = function() error("Attempt to modify read-only table") end,
}
```

وهذا يفسّر لماذا الربط المباشر بين الشيفرة و`configs.*` قليل (5 وصلات): الشيفرة لا تقرأ الجدول، بل تمرّ عبر **مدير إعدادات** (`XxxConfigManager`) يلفّ الجدول. المسار الكامل:

```
الشيفرة → ModuleControllerCenter.<Module>:getConfigMgr() → XxxConfigManager → pg.load("configs").<Table>
```

لذلك الخطوة التالية في التحليل هي ربط من طبقتين: `configs.* ← XxxConfigManager ← الوحدات`. البنية موجودة في `config_usage.csv` وتحتاج توسيعًا (انظر «ما تبقّى»).

## ٦. الأحداث

بنية الأحداث كاملة داخل النواة: `EventListener` (base)، `EventHandler`، `EventHandle`، `EventMapping`، `event`، وثوابت في `EventConstants` و`NetEventConstants`:

```lua
Event.dispatch(EventConstants.GUIDE_ON_PANEL_OPENED, panelName)
xpcall(function() self:dispatch(EventConstants.PANEL_CLOSE_SUCCESS, { ... }) end, ...)
```

ملاحظة هندسية مهمة: الإرسال مغلّف بـ`xpcall` في دورة حياة الشاشات — أي أن أي مستمع يسقط لا يُسقِط الشاشة. عند إعادة البناء، هذا التفصيل يجب تقليده.

## ٧. الشبكة والبروتوكول

`core.Protobuf.Protobuf` يوفّر الترميز/الفك بالاسم لا بالرقم:

| الدالة | الوظيفة |
| --- | --- |
| `encode(protoName, rawData)` / `decode(protoName, pbData)` | الرسائل العادية |
| `encodeNet` / `decodeNet(shortName, pbData, silent)` | رسائل الشبكة |
| `default(protoName, tab)` / `defaultNet` | تعبئة القيم الافتراضية |
| `check(protoName)` · `enumStr2Int` · `errorCode` | تحقق وتحويل |
| `registerByDeps(deps, pbDescs)` | تحميل الأوصاف من `proto.proto_deps` |

والربط بين اسم الرسالة ومعالجها في `core.database.DatabaseConst`:

```lua
[C2SName.Citizens_CitizensDispatch] = { ... }
```

مع `proto.c2skeymap` (خريطة مفاتيح C2S) و`NetEventConstants.NET_CONNECTING` لأحداث الاتصال.

## ٨. الأوامر والمعرّفات

`commands.csv` يحوي 1,150 معرّفًا: `proto.Enums` (أنواع اللعبة: `BuildingType_PowerStation`, `ItemType_SoleItem` …) و`features.ProtoRegis.ProtoRegisConstants` (معرّفات الواجهات) وغيرها. للبحث السريع:

```sql
SELECT asset, name, value FROM commands WHERE name LIKE '%Building%' ORDER BY value;
```

## ٩. آليتان جديرتان بالتقليد

| المكوّن | الفكرة |
| --- | --- |
| `core.framework.frameload.*` (`FrameSlice`, `FrameSliceBudget`, `FrameSliceRuntime` …) | تقطيع العمل الثقيل على عدّة إطارات بميزانية زمنية — بديل عن التجميد |
| `core.framework.loop.*` (`LoopHandler`, `LoopHandle`, `LoopTimeHandler`, `LoopServerTimeHandle` …) | إدارة مؤقتات موحّدة: وقت السيرفر، وقت غير متأثر بـ`TimeScale`، تحديث لكل إطار |

## ١٠. كيف تضيف ميزة (مستخلص من النمط الفعلي)

1. `class("XxxModuleController", "BaseModuleController")` وسجّلها في `ModuleControllerCenter`.
2. `class("DatabaseXxx", "Database")` + `handleNetMsg` لرسائل الميزة، وأضفها إلى `DatabaseCenter`.
3. `class("XxxConfigManager")` يلفّ `pg.load("configs")`، وأضف `XxxConfig` إلى `configs.*` إن كانت بيانات ثابتة.
4. شاشات: `BaseFullPanelController` للشاشة، `BasePopupPanelController` للنوافذ، `BaseWidgetController` للعناصر — وكلها تُفتح عبر `WindowsController:onLoadPanel`.
5. أحداث داخلية بـ`EventConstants` موحّدة، ومراسلة خارجية عبر `Protobuf.encodeNet` مع اسم من `C2SName`.
6. أي قراءة إعداد تمرّ عبر مدير الإعدادات، وأي كتابة على جدول إعداد خطأ (read-only).

## ما تبقّى لاستكمال الدراسة (مرتّب)

1. **ربط من طبقتين** للإعدادات: `configs.* ← ConfigManager ← الوحدات` (الآن 5 وصلات مباشرة فقط).
2. **خريطة الرسائل**: استخراج `C2SName`/`S2CName` كاملة من `core.database.DatabaseConst` + `proto.c2skeymap` وربط كل رسالة بمعالجها في `Database:*`.
3. **الأحداث**: جرد `EventConstants` كلها وربط كل حدث بمن يرسله ومن يستمع له.
4. **دورة حياة الشاشات**: استخراج تسلسل `onLoadPanel → onShow → onHide → onClose` من `BasePanelController` و`BasePopupPanelController` كوثيقة رسم.
5. **فك IL2CPP** (`global-metadata.dat` + `libil2cpp.so` في `raw.zip`) لربط أصناف C# بـ`MonoScript` في الحزم — الطبقة التي تفسّر ما قبل Lua.
