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

## ١١. البنود الخمسة: النتائج المقيسة

كل رقم أدناه من تشغيل فعلي (`mode=full`, run `53034437793`) ومصدره ملفات `mnara_extraction/study/` و`mnara_extraction/il2cpp/`.

### (١) الإعدادات: `configs.* ← ConfigManager ← الوحدات`

الاصطلاح الحقيقي ليس `require("configs.x")`، بل **`pg.loadConfig("Table")` داخل صنف اسمه ينتهي بـ`ConfigManager`**:

```lua
function BuildingConfigManager:getAllBuildingConfigs()
    return pg.loadConfig("BuildingConfig")   -- ← هنا يجري الربط الفعلي
end
```

- `pg.loadConfig(...)` في الشيفرة: **1,844** استدعاءً · `getConfigMgr()` في الوحدات: 5 فقط (الوحدات تنادي مدير حزمتها لا مديرًا بالاسم) · `pg.load("configs")`: 726.
- الناتج `study/config_map.csv`: **25 وصلة** من **6 مديري إعدادات** إلى جداولهم وأسماء الوحدات المستفيدة.
  مثال: `BuildingConfig ← features.home.building.BuildingConfigManager ← 89 ملفًا` (منها `BuildingBaseModel`, `BuildingFactory`, `FurnitureLoadScheduler`).
- الربط بالوحدات يقوم على **حدود الحزمة** (`features.home.building.*`) لأن الوحدة تحصل على مديرها عبر `self:getConfigMgr()` الذي يزرعه الحزمة — وهذا مذكور صراحة في الملف كي لا يُقرأ كربط مباشر بالاسم.

### (٢) خريطة الرسائل: `C2SName` / `S2CName` → المعالجات

- `study/net_messages.csv`: **1,762** رسالة (1,046 `S2CName` + 716 `C2SName`)، منها **1,570** لها تعريف في `core.database.DatabaseConst`.
- الربط: موقع التعريف نفسه **مستبعَد** من قائمة المعالجات، وإلا بدا كل حدث معالجًا لنفسه.
- أكثر الرسائل معالجين: `S2CName.Map_MapLandPush` و`S2CName.Reward_GetReward` (9 لكل منهما)، ثم `C2SName.PersonalSpace_PSThumbUp` (5).
- `handleNetMsg` يظهر في 10 ملفات فقط لأن المسار مركزي في `core.database.Database`:

```lua
function Database:handleNetMsg(protoName, rspData, reqData, code, extParams)
    ...
    self:dispatch(event, rspData, reqData, code, extParams)   -- الإرسال بالمتغيّر لا بالثابت
end
```

لذلك أحداث `DATABASE_*` تظهر **بلا مرسِل ثابت**: الإرسال يتم باسم حدث مُشتق من الخريطة، لا بثابت مكتوب. أي تحليل يعتمد على الثوابت الحرفية سيظنها غير مُرسَلة.

### (٣) الأحداث: `EventConstants`

- `study/events.csv`: **1,745** حدثًا، منها **847** لها مرسِل ثابت و**1,550** لها مستمع واحد على الأقل.
- الالتقاط يعتمد على **وسيط الاستدعاء** لا على نافذة نصية:

```lua
self:addListener(EventConstants.BUILDING_LEVEL_UP, self.onLevelUp, self)
self:dispatch(EventConstants.BUILDING_REFRESH)
```

- أكثر الأحداث استماعًا: `DATABASE_GOODS_ON_ITEM_CHG` (134 ملفًا) · `DATABASE_ACT_ON_GET_TASK_REWARD` (89) · `DATABASE_ACT_ON_ACT_INFO_PUSH` (85 مستمعًا + مرسِل واحد).
- أكثر المرسِلين: `ACT_ON_ACT_REDPOINT_CHG` (36 ملفًا يرسله).

### (٤) دورة الحياة

- `study/lifecycle.md`: سلاسل فعلية لكل دالة في `core.framework.mvc.*` و`core.framework.loop.*` و`core.framework.frameload.*` (34 ملف إطار).

```text
BasePanelController:onLoaded(gameObject, data)  → initEventHandle
BasePanelController:close(tBackParam)           → removeAllListeners → dispatch
BaseAssetController:load(address, parent, ...)  → _cancelCurrentLoad → _handlePackageNotReady → _doLoad
_doLoad(...)                                    → _resetLoadState → onLoadCompleted → onLoadFailed
```

- ملاحظة تصحيح: الطريقة الفعلية للفتح هي **`onLoaded`** لا `onLoadPanel` (هذه تخصّ `WindowsController`)، والتهيئة `ctor → initEventHandle`، والتحميل غير المتزامن يمرّ بـ`BaseAssetController`.

### (٥) IL2CPP: من الأسماء إلى شجرة أصناف C# كاملة

`global-metadata.dat` (**12,732,880** بايت · sha256 `4218abf7…d0be` · إصدار `0x1F`) ترويسته ليست حقولًا مسماة بل **أزواج (إزاحة، حجم) متتالية**: إزاحة كل جدول تساوي إزاحة سابقه + حجمه. استخرجنا **29 جدولًا** ثم فُكّت الجداول التعريفية:

| الجدول | الإزاحة | الحجم | الصفوف | بنية الصف |
| --- | --- | --- | --- | --- |
| `string` | 1,011,272 | 1,946,340 | 109,025 معرّفًا | نصوص منتهية بـNUL |
| `methods` | 3,317,796 | 3,706,020 | **102,945** | 36 بايت |
| `typeDefinitions` | 10,228,512 | 1,240,448 | **14,096** | 88 بايت |
| `fields` | 8,719,492 | 705,564 | **58,797** | 12 بايت |
| `images` | 11,468,960 | 4,480 | **112** تجميعًا | 40 بايت |

**لم تُفترض أحجام البنى**: كل حجم مرشّح (84/88/92/96/100/104) جُرّب، وحُكِم عليه بثلاثة شروط — أن تُحلّ أسماء الأنواع داخل جدول النصوص، وأن يساوي مجموع عدّادات الدوال صفوف جدول الدوال، وأن يساوي مجموع عدّادات الحقول صفوف جدول الحقول. النتيجة تطابقت **تمامًا**:

```text
types: 14,096 from typeDefinitions (images declare 14,096)
methods: struct 36 B rows=102,945 parsed=102,945 (type counters expect 102,945)
fields: struct 12 B rows=58,797 (type counters expect 58,797)
```

كذلك انكشف أن **14,096 نوعًا موزّعة على 112 تجميعًا** (`Assembly-CSharp.dll` 2,680 نوعًا · `mscorlib.dll` 1,734 · `UnityEngine.CoreModule` 807 · `System` 844 · `UnityEngine.UIElementsModule` 785).

#### نطاقات اللعبة (938 نوعًا تحت `LB.*`)

| النطاق | أنواع | الدلالة |
| --- | --- | --- |
| `LB` | 398 | النواة: `LuaHelper` (221 دالة) · `IslandInteractableController` (100) · `WayNodePathManager` (98) · `MapSystem` (94) · `RuntimeMemorySystemMono` (84) · `CameraController` (77) |
| `LB.FileUpload` | 81 | رفع الملفات (Amazon S3 أيضًا 133+106 نوعًا) |
| `LB.Login` | 48 | تسجيل الدخول |
| `LB.Lua` | 46 | جسر Lua (`LuaHelper` هنا) |
| `LB.LandMap` | 43 | خريطة الأرض |
| `LB.UISystem` | 37 | `UIView` · `UIPanel` · `UIMaskType` · `UIManager` |
| `LB.Assets` | 36 | إدارة الأصول فوق **YooAsset** (228 نوعًا) |

#### الجسر Lua ↔ C#

- **609 غلافًا مُولَّدًا** في `XLua.CSObjectWrap` (من أصل 655 نوعًا في `XLua`) (مثل `LBLuaLuaHelperWrap` 178 دالة) — هذه هي الواجهة التي تناديها Lua.
- من الشيفرة: **406 مرجع `CS.*` مختلف**، منها **390 حُلّت** (96%) مقابل أسماء C# الفعلية:

| المرجع في Lua | مرات | النوع |
| --- | --- | --- |
| `CS.LB.UI.UIExpansion` | 2,506 | `LB` (لعبة) |
| `CS.UnityEngine.UI.LayoutRebuilder.ForceRebuildLayoutImmediate` | 363 | إطار |
| `CS.UnityEngine.Vector3` | 171 | إطار |
| `CS.LB.Login.LoginManager.Instance` | 23 | لعبة |
| `CS.LB.UISystem.UICanvasType.Follow` | 13 | لعبة |

الخلاصة المعمارية: **اللعبة C# + Lua معًا**؛ C# يملك العرض والرندر وإدارة الأصول (YooAsset) والجسر (xLua)، وLua يملك منطق اللعبة (3,686 صنفًا · 64,762 دالة). أي إعادة بناء للطبقتين يجب أن تحترم هذا الحدّ: تغيير Lua وحده لا يكفي، وتغيير C# وحده يعطّل كل `CS.*`.

### شجرة الوراثة: كيف حُلّت (ونتيجة ذلك)

المشكلة كانت أن `parentIndex` فهرس في مصفوفة `Il2CppType` **داخل `libil2cpp.so`**. الحل جاء بثلاث خطوات، كلها مسنودة بدليل:

1. **تشخيص ثنائي** (`il2cpp/binary.txt`): الملف **غير مغلَّف** — الإنتروبيا طبيعية (`.text` 5.82 · `il2cpp` 6.38) والسلاسل موجودة (`mscorlib` 66 · `System.Object` 55 · `global-metadata.dat` 1). إذًا المشكلة في تحديد العنوان لا في التشفير.
2. **مِرساة `Il2CppMetadataRegistration`**: مسح `.data` عن أزواج (عدد، مؤشر) أنتج مرشّحًا عند الإزاحة 72,598,640؛ ومحيطه كشف الزوج الصحيح عند **+32 بايت**: `count = 38,563` و`ptr = 0x45702f0`.
3. **الحكم**: لا نقبل مصفوفة إلا إذا وصلت سلاسل آباء الأنواع الحقيقية إلى `System.Object` — والنتيجة **112/115 = 0.974**، وهي أفضل من أي مرشّح آخر (البقية 0/115).

النتيجة المنشورة في `types.csv`:

| البند | العدد |
| --- | --- |
| آباء مُحلّة | **13,015 / 14,096** |
| class | 9,242 |
| struct | 1,746 |
| enum | 1,602 |
| delegate | 425 |
| بلا أب (root) | 1,081 |

وأكثر الأسس: `System.Object` 5,228 · `System.ValueType` 1,746 · `System.Enum` 1,602 · `UnityEngine.MonoBehaviour` 464 · `System.MulticastDelegate` 424 · `System.Attribute` 303. وأمثلة من `LB.*`: `AnimationController → UnityEngine.MonoBehaviour` · `TPSpriteModify → UnityEngine.UI.BaseMeshEffect` · `AnimationManager → System.Object`.

هذا يثبت أيضًا أن `YooAsset` هو محرّك الأصول (51 نوعًا يرث `AsyncOperationBase`) وأن 464 نوعًا من اللعبة يعيش على `MonoBehaviour`.

### محاولة شجرة الوراثة: ما أثبتته البيانات وما أوقفني

نشرتُ جدول الصفوف الخام (`il2cpp/rowdump.txt`) وإحصاءات كل عمود، فثبت الآتي:

| العمود (int) | القيمة عند ‎-1 | ما يعنيه |
| --- | --- | --- |
| 3 | 9,880 | `declaringType` (النوع الأعلى فقط بلا أب) |
| 4 | 688 | `parentIndex` (‎`Object` + الواجهات الجذرية) |
| 6 | 13,379 | `genericContainer` (معظم الأنواع غير عامة) |

المشكلة: قيم `parentIndex` تصل إلى **22,369** بينما عدد تعريفات الأنواع 14,096 — أي أنها
فهرس في **مصفوفة `Il2CppType` وقت التشغيل** داخل `libil2cpp.so`، لا فهرس داخل الميتاداتا.
هذا يفسّر فشل المحاولتين السابقتين (0/2000 وصول إلى `System.Object`).

ثم جرّبت تحديد تلك المصفوفة باختبار ذاتي صارم: لكل تعريف `t` يجب أن يكون
`record[base + byval(t) * stride].klassIndex == t.index`. جرّبت أربعة أنماط
(`flat` بخطوة 16/24/32 و`pointer` بخطوة 8) وبتصويت متقاطع على ستة مجسّات.
**النتيجة: لا مرشّح**؛ وعدد مرات ظهور كل فهرس في 76.5 MiB لم يتجاوز 6–205 مرة،
أي أن النمط غير موجود بهذه الصورة (احتمالان: طبقة حماية/تغليف على `libil2cpp.so`،
أو وسيط إضافي بين `byvalTypeIndex` والمصفوفة).

القرار: **لم أنشر شجرة وراثة**. `types.csv` يحمل `kind` و`parent` فارغين حين لا
يُحلّان، بدل تسمية كل شيء «root» كما فعلتُ في محاولة سابقة (وكانت مغالطة).

### ملاحظة تصحيح: ما لم أنشره

حاولت استخراج **شجرة الوراثة** (`parentIndex`) من صفوف الأنواع بافتراضين للانزياح (88−72 و88−60)، وقِستُ كلًّا منهما باختبار واحد: هل تصل سلسلة الأصل إلى `System.Object`؟ النتيجة **0/2000** في كل المرشّحات، وأفضل مرشّح يُحلّ 2,955/14,096 فقط — أي أن الحقل ليس فهرسًا داخل `typeDefinitions` في هذا البناء. فحذفت المخرَج بدل نشر أرقام غير صحيحة، وأبقيت على `types.csv` بالأعمدة المُتحقَّق منها (الاسم/النطاق/الدوال/الحقول) وثلاثة أرقام مطابقة تمامًا (102,945 دالة · 58,797 حقلًا · 14,096 نوعًا). استخراج الوراثة يحتاج جدول `Il2CppType` من `libil2cpp.so` — عمل قادم، لا تخمين.

### حدود هذه المرحلة (بصراحة)

| ما تم | ما لم يتم بعد |
| --- | --- |
| جدول نصوص IL2CPP كامل + تصنيف | جداول `Il2CppTypeDefinition`/`MethodDefinition` المرتبطة بالفهارس (=شجرة أصناف C# كاملة) |
| ربط الإعدادات عبر `pg.loadConfig` + حدود الحزمة | ربط الوحدة بالمدير عبر متغيّر محسوب (`self:getConfigMgr()` يُحلّ وقت التشغيل) |
| الأحداث الثابتة (حرفية) | الأحداث المُشتقّة بالمتغيّر (`self:dispatch(event, …)`) — تبقى غير مرئية ثابتًا |
| دورة حياة طبقة الإطار | تسلسل الزمن الحقيقي للشاشات (يحتاج أثر تشغيل) |

## الخطوة التالية بعد الدراسة

1. تحليل جداول تعريفات C# في الميتاداتا (ليس النصوص فقط) لبناء شجرة أصناف C# ومقارنتها بأنواع `MonoScript` في الحزم.
2. استخدام `config_map.csv` + `net_messages.csv` لتوليد **مخطّط بيانات** (ERD) للطبقة `Database`— وهو مدخل إعادة البناء.
3. تصميم بديل للمحرّك: `Module + MVC + Database` مع `EventBus` مُسمّى (بدل `self:dispatch(event,…)`) كي تصبح الأحداث قابلة للتحليل الساكن — هذه أول فائدة هندسية مباشرة من الدراسة.
