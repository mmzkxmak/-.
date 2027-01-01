# خطة تقنية: إعداد مستقل لإظهار مدخل GM

> **حالة القيد:** رفعه صاحب المشروع صراحةً في هذه الجلسة («نعم أريد رفع القيد»). النطاق المرفوع:
> دراسة وتصميم طريقة نظامية لإظهار **واجهة** GM لأغراض الاختبار. ما يبقى خارج النطاق دائمًا:
> تجاوز `SignatureVerifier` / `VersionProcedure` / `AntiFraud`، ومنح صلاحيات إدارية على الخادم.
>
> **لا تعديل في هذه المرحلة.** هذه خطة فقط، جاهزة للتنفيذ عند الموافقة.

---

## ٠. الحقائق المتحقَّق منها (قبل أي تصميم)

| الحقيقة | الدليل |
| --- | --- |
| `GMConfig` وحدة إعدادات مشتركة للخاصية كلها | `lua_modules.csv`: كل من `GMController` و`GMPanel` يذكر `features.gm.configs.GMConfig` في قائمة `require` |
| حجمها صغير وخالية من الدوال | 1,927 بايت · 71 سطرًا · 0 دال — أي جدول ثوابت، مكان طبيعي لمفتاح جديد |
| بوابة الظهور في دالة واحدة | `GMController:showGmEntrance()` (حول السطر 78): `isOpenDebug = GameMgr.debug or GM_OPEN` ثم `cs_server.isDebug` ثم مفتاح الحفظ `openGm` |
| المدخل يُنادى من ثلاثة مشاهد فقط | `HomeScene:43` · `GuideScene:56` · `IosTestScene:53` |
| لوحة الدخول التشخيصية هي الكاتب الوحيد لـ`openGm` | `DebugLoginPanel` 51 و359 (`onTgGmTogValueChg` → `GM_OPEN = isOn`) |
| كل الأوامر تُرسل للخادم | `GMController:rawSendGMCommond` → شبكة → `DatabaseGM:onGMCmd` |

---

## ١. هل يمكن إضافة إعداد مستقل؟

**نعم، وبأقل تغيير ممكن:** مفتاح واحد في `GMConfig` + ثلاثة أسطر في `showGmEntrance()`.
لا حاجة لتعديل `PanelConst` ولا `ModuleControllerConst` ولا أي مشهد من المشاهد الثلاثة —
لأن النداء موجود، والمفقود هو *السماح* فقط.

---

## ٢. أفضل مكان للإعداد (ثلاثة خيارات)

| الخيار | أين | يعمل في الإصدار العادي؟ | المخاطر | الحكم |
| --- | --- | --- | --- | --- |
| **A. حقل في `features.gm.configs.GMConfig`** | جدول Lua داخل حزمة GM | لا، إلا إذا حُزمت القيمة وقت البناء | منخفض: قيمة ثابتة في البناء | **موصى به** |
| B. وحدة جديدة `features.gm.configs.GMLocalConfig` | حزمة GM | لا | متوسط: وحدة إضافية تُنسى | بديل |
| C. `GameMgr.debug` أو متغيّر بيئة وقت البناء | C#/بناء | يفتح كل شيء معًا | مرتفع: يفتح مسار التصحيح كله (لوحة الدخول، السجلات، …) | غير مفضّل |

**لماذا A؟** لأنه:
1. مستقل تمامًا عن `DebugLoginPanel` (لا يعتمد على وضع التصحيح في واجهة الدخول).
2. يُقرأ في مكان واحد (`showGmEntrance`) بدل نثر الشروط.
3. يمكن ضبطه **لكل بناء**: بناء اختباري داخلي = `"always"`، بناء نشر = `"off"` — بلا كود مختلف.
4. لا يمسّ أي بوابة حماية أو توقيع.

---

## ٣. الفرق بين «إظهار الواجهة» و«امتلاك صلاحية الأوامر»

| السؤال | الجواب |
| --- | --- |
| هل إظهار اللوحة يمنح صلاحية؟ | **لا.** الأوامر تُرسل كرسائل إلى الخادم (`rawSendGMCommond`)، والخادم وحده يقرّر التنفيذ أو الرفض. |
| هل يمكن أن تُنفَّذ أوامر بلا صلاحية؟ | لا في التصميم الصحيح: الخادم يتحقّق من الحساب. أي تنفيذ بلا صلاحية = ثغرة في الخادم، لا في الواجهة. |
| ماذا يحدث عمليًا لو ظهرت اللوحة؟ | ترى التبويبات والأزرار؛ وعند الضغط يُرسل الأمر ويُرفض/يُتجاهل من الخادم. |
| هل هذا يتجاوز `SignatureVerifier`/`AntiFraud`؟ | لا. لا نلمسها، ولا نحاول تجاوزها. |

**نتيجة عملية مهمة:** إظهار اللوحة آمن *لأنه بلا سلطة*. الخطر الحقيقي سيكون لو أضفنا
طريقة تمنح الخادم صلاحية — وهذا خارج نطاقنا.

---

## ٤. التصميم الآمن المقترح

### ٤.١ المفتاح الجديد في `GMConfig`

```lua
-- features.gm.configs.GMConfig  (إضافة، بلا حذف أي شيء)
GMConfig.forceEntrance = "off"        -- "off" | "dev" | "always"   (الافتراضي: off)
GMConfig.enableCommands = false       -- false = اللوحة للعرض فقط (أمان إضافي)
```

- `"off"` → السلوك الحالي تمامًا (لا تغيير).
- `"dev"` → يُظهر المدخل فقط إذا كان البناء تطويريًا (`GameMgr.debug` أو `cs_server.isDebug`).
- `"always"` → يُظهر المدخل في أي بناء (يُستخدم في بناء اختبار داخلي).

### ٤.٢ التعديل في `GMController:showGmEntrance()`

```lua
function GMController:showGmEntrance()
    local isOpenDebug = GameMgr.debug or GM_OPEN
    local cs_server = CS.LB.VersionProcedure.Server;
    if cs_server and not isOpenDebug then
        isOpenDebug = cs_server.isDebug
    end

    -- ▼ إضافة فقط: مفتاح مستقل عن لوحة الدخول التشخيصية
    local force = GMConfig and GMConfig.forceEntrance or "off"
    if force == "always" or (force == "dev" and isOpenDebug) then
        isOpenDebug = true
        logInfo("[GM] entrance forced by GMConfig.forceEntrance=" .. force)
    end
    -- ▲

    if isOpenDebug then
        local isGM = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ...)
        if force == "always" or force == "dev" then
            isGM = true      -- في وضع الإجبار لا نطلب مفتاح الحفظ المحلي
        end
        if not isGM then
            logInfo("[GM] entrance blocked: openGm=false")
            return
        end
        ...
    end
end
```

### ٤.٣ حاجز أمان للأوامر (اختياري لكن موصى به)

```lua
-- GMController:sendGMCommand  (حول السطر 108)
function GMController:sendGMCommand(commandStr, ...)
    if GMConfig and GMConfig.enableCommands == false then
        logWarn("[GM] commands disabled (read-only panel): " .. tostring(commandStr))
        return
    end
    GMController:rawSendGMCommond(string.format(commandStr, ...))
end
```

بهذا تستطيع فتح اللوحة وفحص الواجهة والتبويبات **بلا إرسال أي أمر** إلى أي خادم.

### ٤.٤ سجلّ تدقيق

كل فتح/منع يُسجَّل بسطر واحد: `[GM] entrance forced…` / `[GM] entrance blocked…` — يكفي لتشخيص
«لماذا لا تظهر» في ثانية، ويغني عن التخمين.

---

## ٥. الملفات التي ستُعدَّل (عند الموافقة)

| # | الملف (وحدة Lua داخل حزمة) | الدالة/الموضع | نوع التعديل |
| --- | --- | --- | --- |
| 1 | `features.gm.configs.GMConfig` | الجدول | إضافة مفتاحين |
| 2 | `features.gm.controllers.moduleControllers.GMController` | `showGmEntrance` (~78) | 6 أسطر إضافة |
| 3 | نفس الملف | `sendGMCommand` (~108) | 4 أسطر حماية (اختياري) |
| 4 | `features.login.viewControllers.panels.DebugLoginPanel` | `onTgGmTogValueChg` (359) | **لا تعديل مطلوب** — يبقى كما هو |

**لن تُلمس:** `core.framework.mvc.PanelConst` · `ModuleControllerConst` · المشاهد الثلاثة ·
`VersionProcedure` · `SignatureVerifier` · `AntiFraud` · أي مسار شبكة أو خادم.

---

## ٦. ما سيعمل وما لن يعمل

| البند | النتيجة |
| --- | --- |
| ظهور مدخل GM في المدينة | **سيعمل** بعد ضبط `forceEntrance="always"` وحزم الوحدة |
| فتح `GMPanel` واستعراض التبويبات | **سيعمل** |
| إرسال أوامر GM وتنفيذها على الخادم | **لن يعمل** بلا صلاحية على الخادم — وليس هذا هدف الخطة |
| تجاوز التوقيع أو النسخة أو مكافحة الغش | **لن نفعله** ولا نحاوله |
| تعديل ملف على الجهاز دون إعادة حزم | **لن يعمل**: الوحدات داخل حزمة YooAsset لها بصمة؛ التغيير يحتاج إعادة حزم وبناء يستخدم حزمًا محلية |
| التأثير على نسخة النشر | **لن يتأثر** إذا بقي الافتراضي `"off"` |

---

## ٧. خطة التحقق (بعد التنفيذ، لا قبله)

1. بناء اختباري واحد مع `forceEntrance="always"` و`enableCommands=false`.
2. الدخول إلى المدينة → يجب أن يظهر المدخل، مع سطر `[GM] entrance forced…` في السجل.
3. فتح اللوحة → استعراض التبويبات، ومحاولة أمر → يجب أن يُسجَّل `[GM] commands disabled…` بلا إرسال.
4. تحويل القيمة إلى `"off"` وإعادة البناء → يجب أن يغيب المدخل (إثبات أن الافتراضي آمن).
5. تشغيل 49 اختبارًا لدينا للتأكد من عدم تأثر الطبقات الأخرى.

**التراجع:** إعادة القيمة إلى `"off"` — لا حاجة لحذف كود.

---

## ٨. القرارات التي أحتاجها من صاحب المشروع

1. القيمة الافتراضية في البناء الحالي: `"off"` أم `"dev"`؟
2. هل نطبّق حاجز `enableCommands=false` (لوحة عرض فقط) في المرحلة الأولى؟
3. هل التعديل يكون على نسخة المشروع الأصلية أم على فرع تجريبي؟
4. من يملك إعادة حزم `firstpkg_lua_scripts_features_gm.bundle` (أدوات YooAsset) — لأن التعديل
   لا يظهر بدون إعادة حزم.

---

## ٩. ملاحظة صريحة عن حدودي

أستطيع هنا: التصميم، والكود المقترح، والمراجعة، وتوليد الفروق (diffs) الجاهزة، وكتابة اختبارات.
لا أستطيع: تشغيل اللعبة على جهازك، أو إعادة حزم الأصول، أو منح صلاحية على أي خادم — وهذه ليست
نقاطًا تقنية أعجز عنها فقط، بل حدود مقصودة.
