# نتائج دراسة لوحة GM — أدلة من الكود (قراءة فقط)

> مولَّد من تشغيل حقيقي (`53150901557`). الملفات الممسوحة: **5,299** ملفًا نصيًا ·
> وحدات GM: **31** · إشارات إلى أصناف GM: **344** (منها **27** من خارج `features.gm`).
> **لا تعديل ولا تفعيل ولا تجاوز** — قراءة وعدّ واقتباس فقط.
> التقرير الخام الكامل: `mnara_extraction/analysis/gm_study.md` · البيانات: `gm_assets.csv` و`gm_refs.csv`.

---

## ١. أين توجد وحدات GM؟

لا توجد ملفات `.lua` على القرص. كل وحدة هي **TextAsset داخل حزمة YooAsset**، وتظهر بعد التصدير كـ:

```
<split>/firstpkg_lua_scripts_features_gm.bundle/text/<module>__<pathId>.txt
```

مثالان يمكن التحقق منهما في `mnara_extraction/index.csv`:

| الوحدة | مسار التصدير |
| --- | --- |
| `GMEntrance` | `split_pad_sy.apk, firstpkg_lua_scripts_features_gm.bundle, text/features.gm.controllers.viewControllers.panels.GMEntrance__-2827099622875516651.txt` |
| `GMPanel` | `split_pad_sy.apk, firstpkg_lua_scripts_features_gm.bundle, text/features.gm.controllers.viewControllers.panels.GMPanel__661453045349757115.txt` |

وأكبر الوحدات (31 وحدة، كلها في الحزمة نفسها):

| الوحدة | بايت | أسطر |
| --- | --- | --- |
| `features.gm.configs.MapDataModifyConfig` | 57,770 | 1,458 |
| `features.gm.configs.GMShortCutsConfig` | 31,825 | 868 |
| `features.gm.configs.GMDataModifyConfig` | 20,697 | 580 |
| `features.gm.controllers.viewControllers.widgets.GMCommandView` | 19,028 | 451 |
| `features.gm.configs.GMBattleDataModifyConfig` | 20,281 | 549 |
| `features.gm.controllers.viewControllers.panels.GMPanel` | 7,000 | 209 |
| `features.gm.controllers.moduleControllers.GMController` | 6,236 | 193 |
| `features.gm.controllers.viewControllers.panels.GMEntrance` | 3,228 | 108 |
| `features.gm.controllers.moduleControllers.GMCustomController` | 1,004 | 36 |
| `features.gm.DatabaseGM` | 681 | 23 |

---

## ٢. وظيفة كل صنف (من قائمة الدوال المستخرجة فعليًا)

| الصنف | النوع | الدوال المسجّلة |
| --- | --- | --- |
| `GMController` | `BaseModuleController` | `onInit` · `openGMPanel` · `closeGMPanel` · `closeGMEntrance` · `rawSendGMCommond` · `createCustomControllers` · `getGMWidgetData` · `getWigetsInCustomView` · `setDebugLoginInfo` / `setDebugUserInfo` · `getDebugUserInfo` · `copyUserInfo` · `onResetGame` · `GetPreInputStrs` / `SetPreInputStrs` · `AddPreLogStrTable` / `ClearPreLogStrTable` |
| `GMEntrance` | `BaseFullPanelController` | `onOpen` · `onClose` · `onClick` · `onDrag` · `onEndDrag` · `bind` / `unbind` · `bindWidgets` · `bindListeners` / `unbindListeners` · `update` |
| `GMPanel` | `BaseFullPanelController` | `onInit` · `onOpen` · `onClose` · `bind` / `unbind` · `bindWidgets` · `bindListeners` / `unbindListeners` · `onSelectTabItem` · `onTabsItemGenerated` · `updateContentView` · `getContentRt` · `onClickShowRSDebugPanel` · `onClickSwitchTimeButton` · `update` |
| `GMCustomController` | `BaseModuleController` | `onInit` · `onCreate` · `onDestroy` · `getAddress` |
| `GMCommandView` | `BaseWidgetController` | `clickSend` (يرسل الأمر) · أزرار أوامر جاهزة (`onClickBtn_SetTime` …) |
| `GMButton` | `BaseWidgetController` | `onClickRoot` · `bind` / `unbind` · `bindWidgets` · `bindListeners` / `unbindListeners` · `updateWidget` |
| `DatabaseGM` | `Database` | `onInit` · `onGMCmd` |
| `GMConfig` | جدول إعدادات | 71 سطرًا، بلا دوال |

باختصار: **`GMEntrance`** زر/مدخل صغير، **`GMPanel`** هو اللوحة نفسها (تبويبات + محتوى)،
**`GMController`** العقل الذي يفتحها ويغلقها ويُرسل الأوامر، **`GMCustomController`** يبني تبويبات
مخصّصة من الإعدادات، و**`DatabaseGM`** يستقبل ردود الخادم (`onGMCmd`).

---

## ٣. كيف ترتبط؟

```
HomeScene / GuideScene / IosTestScene
        └── ModuleControllerCenter.GMController:showGmEntrance()
                    │  (بوابة: انظر البند ٥)
                    ├── openPanel(PanelConst.GMEntrance)   → features.gm...panels.GMEntrance
                    │        └── GMPanel (تبويبات) → GMCommandView (أوامر)
                    └── sendGMCommand/rawSendGMCommond → شبكة → خادم → DatabaseGM:onGMCmd

التسجيل:
  core.framework.mvc.PanelConst         السطر 8967..8990  (GMPanel / GMEntrance / GMCommandView / GMButton)
  core.framework.mvc.ModuleControllerConst  السطر 50      (GMController = "features.gm.controllers.moduleControllers.GMController")
  core.database.DatabaseConst           السطر 839         (path = "features.gm.DatabaseGM")
  features.window.moduleControllers.WindowsController السطر 154..156 (يمنع فتح GMPanel مرتين)
```

---

## ٤. من يستدعي `GMEntrance`؟ (27 إشارة من خارج GM)

**المستدعون الفعليون لمدخل GM (ثلاثة أماكن فقط):**

| الملف | السطر | الكود |
| --- | --- | --- |
| `features.scene.entity.HomeScene` | 43 | `ModuleControllerCenter.GMController:showGmEntrance()` |
| `features.scene.entity.GuideScene` | 56 | `ModuleControllerCenter.GMController:showGmEntrance()` |
| `features.scene.entity.IosTestScene` | 53 | `ModuleControllerCenter.GMController:showGmEntrance()` |

**إشارات أخرى مهمّة:**

- `features.window.moduleControllers.WindowsController` 154–156: يتحقّق `isPanelOpened(PanelConst.GMPanel.panelname)` — منع تكرار.
- `features.login.viewControllers.panels.DebugLoginPanel` 51 و359: يقرأ/يكتب مفتاح `openGm` (وهو مفتاح البوابة الثانية).
- `features.login.moduleControllers.LoginLogic` 81–83: يظهر لوحة الدخول التشخيصية فقط عند `GameMgr.debug or cs_server.isDebug`.
- `features.mapBattle.MapBattleController` 140 و`features.pay.PayController` 257: إرسال أوامر GM من مسارات اللعب (غرف المعارك، هدايا الاختبار).

**الخلاصة:** لا يوجد زر عادي في واجهة المدينة يستدعي GM مباشرة؛ الزر يُنشأ **داخل** `GMController`
عبر `showGmEntrance()`، والدعوة تأتي من المشاهد الثلاثة فقط.

---

## ٥. الشروط التي تمنع الظهور (كود حقيقي، بلا أي محاولة تجاوز)

```lua
-- features.gm.controllers.moduleControllers.GMController  (السطر ~78)
function GMController:showGmEntrance()
    --ios 临时放开
    local isOpenDebug = GameMgr.debug or GM_OPEN
    local cs_server = CS.LB.VersionProcedure.Server;
    ---支持远端开启debug                       -- «يدعم تشغيل التصحيح عن بُعد»
    if cs_server and not isOpenDebug then
        isOpenDebug = cs_server.isDebug
    end
    if isOpenDebug then
        local isGM = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm",
                     ClientEnum.SaveDataType.Boolean, false)
        if not isGM then
            ...                               -- (السطر 88 وما بعده)
```

وتُكتب البوابة الثانية من لوحة الدخول التشخيصية:

```lua
-- features.login.viewControllers.panels.DebugLoginPanel
-- السطر 51
self.gm = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)
-- السطر 359
function DebugLoginPanel:onTgGmTogValueChg(isOn)
    self.gm = isOn
    GM_OPEN = isOn
    pgSavePlayerDataManager.SaveData("login", "loginSetting", "openGm", self.gm)
end
-- السطر 61 (تعليق في الكود): «面板仅 isDebug 模式可见» = اللوحة مرئية فقط في وضع isDebug
```

**إذًا الظهور يحتاج شرطين معًا:**
1. `isOpenDebug` = (`GameMgr.debug` أو `GM_OPEN` أو `cs_server.isDebug`).
2. مفتاح الحفظ المحلي `login.loginSetting.openGm` = `true` — وقيمته الافتراضية `false`.

---

## ٦. هل توجد صلاحيات من الخادم؟

**نعم، ودليلها صريح:** المتغيّر `cs_server.isDebug` مصدره `CS.LB.VersionProcedure.Server`
(أي جسر C# إلى `VersionProcedure`) والتعليق في الكود يقول **«支持远端开启debug»** = «يدعم تشغيل
التصحيح عن بُعد». و`LoginLogic` يطبع قيمته: `"[doDiffLogin] isDebug: " .. tostring(cs_server.isDebug)`.

كما أن **كل** أوامر GM تُرسل للخادم عبر `rawSendGMCommond`، و`DatabaseGM:onGMCmd` يستقبل الردّ —
أي أن الظهور في الواجهة ليس سلطة بحد ذاته؛ السلطة عند الخادم.

**لم أتحقّق منه:** قيمة `isDebug` التي يرسلها خادمكم فعلًا — هذه حالة تشغيل لا تظهر في ملفات المشروع.

---

## ٧. فروق نسخة البناء مقابل نسخة المطوّر

| الفارق | الدليل | أثره |
| --- | --- | --- |
| `GameMgr.debug` | `GMController` + `LoginLogic` 83 | مفتاح بناء؛ إذا كان `false` لا يظهر مدخل GM ولا لوحة الدخول التشخيصية |
| `cs_server.isDebug` | `LoginLogic` 118 (`server.isDebug = remoteServer.isDebug`) | يفعّله الخادم عن بُعد |
| `SdkHelper.IsIOSReview()` | `LoginLogic` 81 (في سطر السجل) | نسخة مراجعة iOS تُستثنى من مسار التصحيح |
| مشهد مستقل | `features.scene.entity.IosTestScene` 53 | مشهد اختبار iOS يستدعي `showGmEntrance()` أيضًا |

---

## ٨. ملفات تحتاج مراجعة إضافية (بالترتيب)

1. `features.gm.controllers.moduleControllers.GMController` — 193 سطرًا: كل شروط الظهور والإرسال.
2. `features.login.viewControllers.panels.DebugLoginPanel` (51، 359) — مكان كتابة `openGm`.
3. `features.login.moduleControllers.LoginLogic` (81–118) — متى تُبنى لوحة الدخول التشخيصية.
4. `core.framework.mvc.PanelConst` (8967–8990) — تسجيل `GMPanel`/`GMEntrance`، ويجب التأكد من وجود حقل `address` (مسار الـPrefab) لكل منهما.
5. `features.scene.entity.HomeScene` / `GuideScene` / `IosTestScene` — لحظة النداء وترتيبها.
6. `CS.LB.VersionProcedure.Server.isDebug` (طرف C#) — من يضبطه ومتى.
7. جدول الحفظ `login.loginSetting.openGm` (`pgSavePlayerDataManager`) — قيمته على الجهاز.
8. الـPrefab نفسه (`firstpkg/ui/…`): **غير مُصدَّر** في التحليل (13 صف Prefab فقط في `index.csv`)، فلا يمكن تأكيد وجوده من المخرجات.

---

## أقوى ثلاثة أسباب محتملة لعدم الظهور

### السبب ١ — البوابة الأولى مغلقة: البناء إصدار عادي والخادم لا يفعّل التصحيح (الأقوى)

- **يؤيده:** شرط `isOpenDebug = GameMgr.debug or GM_OPEN` ثم `cs_server.isDebug` يُخفي المدخل كليًا؛ و`LoginLogic` يربط ظهور لوحة الدخول التشخيصية بالشرط نفسه؛ و`entrypoints.csv` لا يحتوي أي ذكر لـGM (خارج مسار الإقلاع).
- **يُضعفه:** لا نعرف قيمة `cs_server.isDebug` التي يرسلها خادمكم؛ ولو كان البناء اختباريًا فقد يكون `GameMgr.debug=true`.

### السبب ٢ — البوابة الثانية: مفتاح `openGm` المحلي ما زال `false`

- **يؤيده:** `GetData(..., "openGm", ..., false)` — القيمة الافتراضية `false`، و`if not isGM then` تمنع المتابعة؛ ولا يُكتب المفتاح إلا من لوحة ظاهرة فقط في وضع التصحيح.
- **يُضعفه:** يُحفظ دائمًا بعد أول تبديل؛ فجهاز جُرّب عليه سابقًا قد يُظهر المدخل فورًا متى فُتحت البوابة الأولى.

### السبب ٣ — اللوحة مسجّلة لكن أصل الواجهة (Prefab) غير موجود أو لا يُحمّل

- **يؤيده:** `PanelConst` يسجّل `GMPanel`/`GMEntrance`، لكن الـPrefabs غير مُصدَّرة في التحليل (13 صفًا فقط) فلا دليل على وجودها في هذه الحزمة؛ وإن فشل التحميل لا يظهر شيء.
- **يُضعفه:** الصنفان يحتويان دوال ربط كاملة (`bindWidgets`, `onOpen`, `onTabsItemGenerated`) أي أنهما مؤلَّفان فعليًا، ولا يوجد في المخرجات أي خطأ تحميل مسجّل باسمهما.

---

## حدود هذه الدراسة (بصراحة)

- نعم أستطيع: الجزم بالملفات والأسطر والسلاسل والشروط المكتوبة.
- لا أستطيع من مخرجات المستودع: قراءة **حالة التشغيل** — قيمة `GameMgr.debug` في بناءٍ ما، وقيمة `cs_server.isDebug` القادمة من خادمكم، وقيمة `openGm` المحفوظة على الجهاز، ووجود الـPrefab داخل الحزمة.
- تحديد السبب النهائي يحتاج سجلًّا وقت التشغيل (log) من جهاز/بناء واحد: سطر `[doDiffLogin] isDebug: ...` يحسم السبب الأول وحده.

---

## توضيح بخصوص القيد

قلت إن صاحب المشروع طلب عدم لمس مسار تفعيل GM. **مصدر هذه المعلومة تعليماتك أنت** في وقت سابق من
هذا العمل، وهي مسجّلة عندي كقيد دائم، وليست استنتاجًا من الكود. لم أبنِ عليها أي حكم تقني في هذا
التقرير: كل ما سبق قراءة كود وتوثيق. وإن أردت تعديل هذا القيد أو رفعه، فقُل ذلك صراحةً وسأعمل بموجبه —
مع بقاء ما لن أفعله في كل الأحوال: تجاوز `SignatureVerifier`/`VersionProcedure`/`AntiFraud` أو منح
صلاحيات إدارية على خادم.
