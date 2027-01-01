# تصميم طبقة المحرّك المُعاد بناؤها + أداة اختبار التكامل

> هذا المستند يحوّل دراسةً إلى تنفيذ: كل قرار تصميمي هنا مسنود إلى رقم مقيس في
> `docs/code-study.md` و`docs/erd.md`، وكل عقد (contract) في الكود مُختبر في
> `tests/test_engine.py` ومُثبت في `engine/report.md`.

## ١. النطاق — ما نبنيه وما لا نبنيه

**نبنيه:** محرّك بديل **محلي** (Python) يعيد إنتاج نفس الطبقات التي قِسناها —
`Module` + `MVC` + `Database` + `config` + `eventbus` + `frameload` — مع فرق جوهري:
كل ارتباط صريح وقابل للتحليل الساكن. تُستخدم أداة الاختبار للتحقق من تدفّق
البيانات وإدارة الموارد **داخل بيئتنا**، على بيانات الإعدادات التي استخرجناها.

**لا نبنيه (حدّ ثابت):**

| الطلب | الموقف | السبب |
| --- | --- | --- |
| المسار الدقيق لتفعيل لوحة GM داخل اللعبة | لا | لوحة المطوّر في لعبة أونلاين تمنح عملات/عناصر/صلاحيات؛ تفعيلها = غشّ يضرّ لاعبين آخرين ويخالف شروط الخدمة |
| حزمة YooAsset خارجية تُحمِّل Lua في العميل الأصلي | لا | تحميل شيفرة غير موقّعة داخل عميل حيّ = تجاوز حماية تقنية وتلاعب بعميل خدمة متصلة |
| كيف نتجاوز/نحاكي `SignatureVerifier`/`VersionProcedure` | لا | هذا تجاوز صريح لإجراءات الحماية (anti-tamper) — ممنوع |
| اختبار تكامل محلي لتدفّق البيانات والموارد | **نعم** | لا يلمس اللعبة ولا خوادمها، ويخدم هدف المشروع: إعادة بناء الطبقات |

للعلم فقط (وصفًا لا تجاوزًا): الميتاداتا تحتوي فعلًا على منظومة إصدار/بصمات
(`LB.VersionProcedure`, `LB.VersionPackageHashCalculator`, `EVerifyResult`) وربط
بـSDK مكافحة احتيال (`LB.AntiFraud…`). أي أن أي محاولة تحميل محتوى خارجي في العميل
الأصلي تصطدم بها — وهذا سبب إضافي لاختبار كل شيء خارج العميل.

## ٢. الطبقات: الأصلي ↔ البديل

| الطبقة | الأصل (مقيس) | البديل | الفرق الجوهري |
| --- | --- | --- | --- |
| الإعدادات | 25 وصلة · 6 مديرين · 1,844 `pg.loadConfig` · جداول مجمّدة بـ`__newindex` | `engine/config.py` — `ConfigStore` + `ConfigManager(owned=(...))` + `Table` مجمّدة | الملكية **مُعلَنة** (لا تخمين حدود الحزمة)، والخطأ نوعي (`TableNotOwned`/`UnknownTable`) |
| الأحداث | 1,745 حدثًا · 3,762 `addListener` · 1,454 `dispatch`· منها 602 `DATABASE_*` غير مرئية ساكنًا | `engine/events.py` — `EventBus(names=...)` مع تسجيل أثر كل بثّ | اسم غير مُعلَن = خطأ؛ كل تسليم مُسجَّل بمالكه ونجاحه |
| الرسائل | 1,762 رسالة · 1,570 تعريفًا · `handleNetMsg` يوزّع باسم محسوب | `engine/database.py` — `@db.handler("S2CName.X")` + سجل قابل للإعادة | ربط صريح، رسالة مجهولة = خطأ، وسجل `Exchange` لكل تبادل |
| الوحدات | 74 صنف `Database` · 15,387 مرجع `ModuleControllerCenter` · `self:getConfigMgr()` وقت التشغيل | `engine/module.py` — `Module(manager=..., database=...)` + `ModuleCenter` بدورة حياة | علاقة الوحدة بمديرها **ثابتة على مستوى الكود** |
| الموارد | `FrameSlice`/`FrameSliceBudget` لتقطيع العمل على إطارات | `engine/resources.py` — `FrameBudget(per_tick=...)` بترتيب أولويات | ميزانية قابلة للقياس والاختبار (`peak_cost <= per_tick`) |

## ٣. العقود المُختبرة

| العقد | كيف يُثبت |
| --- | --- |
| جدول إعدادات غير قابل للتعديل | `setitem` يرفع `TypeError` |
| مدير لا يقرأ جدولًا لا يملكه | `TableNotOwned` |
| حدث غير مُعلَن مرفوض | `UnknownEvent` |
| رسالة بلا معالج تفشل بصوت عالٍ وتُسجَّل | `UnknownMessage` + `db.log[-1].error` |
| تحديث النموذج يسبق بثّ الحدث | `before/after` في حمولة الحدث |
| المستمع يستقبل الحمولة كاملة | `view.seen[0]` |
| مستمع فاشل لا يُسقِط الآخرين | `failures()` = 1 مع وصول البقية |
| ميزانية الإطار لا تُتجاوَز | `peak_cost <= per_tick` بعد `drain()` |
| ترتيب دورة الحياة | `register → init → enter → leave` |
| الإرسال لا يحجب | زمن `dispatch` أقل من 50 مللي ثانية |

النتيجة الحالية: **13/13 فحصًا ناجحًا** و**20 اختبار وحدة ناجحًا** (انظر `engine/report.md`).

## ٤. كيف تشغّله

```bash
python3 -m unittest discover -s tests -v        # 20 اختبارًا
python3 -m engine.harness --report engine/report.md
```

ولربطه بجداول اللعبة الحقيقية بعد تحويلها إلى JSON (توجد في الـartifact
`mnara-analysis-*` تحت `analysis/configs/`):

```bash
python3 -m engine.harness --configs mnara_extraction/analysis/configs
```

يقرأ الهارنس أي مجلد JSON: لكل ملف اسم جدول، ولكل صف `id`. وإن لم يجد
`BuildingConfig` يستخدم بياناته التجريبية حتى يبقى الاختبار قابلًا للتشغيل دائمًا.

## ٥. ما الذي يجعل هذا «اختبار تكامل» فعلًا

1. **يهرس طبقات حقيقية**: config ↔ manager ↔ module ↔ database ↔ eventbus ↔ resource.
2. **يثبت الترتيب** لا مجرد النجاح: `before/after` في الحدث تثبت أن النموذج حُدِّث قبل البث.
3. **يقيس** الميزانية والزمن ويطبعها في تقرير.
4. **يعيد الإنتاج**: لا عشوائية ولا شبكة ولا لعبة — نفس النتيجة في كل تشغيل، ولهذا يعمل في CI (`.github/workflows/engine-tests.yml`).
5. **قابل للتوسيع**: أي ميزة جديدة = `Module` + `ConfigManager(owned=...)` + `@handler` + حدث مُعلَن، تمامًا كما في `docs/code-study.md §١٠` لكن بلا غموض.

## ٦. الخرائط المولَّدة من القياس (بلا كتابة يدوية)

`tools/engine_gen.py` يقرأ مخرجات الدراسة ويكتب تصريحات Python:

| المصدر | المخرَج | المحتوى |
| --- | --- | --- |
| `study/config_map.csv` | `engine/generated/managers.py` | 6 مديرين يملكون 25 جدولًا + `OWNED_BY` (جدول ← مدير) |
| `study/net_messages.csv` | `engine/generated/messages.py` | 1,762 رسالة مع `defined_in` وعدد المعالجات |
| `study/events.csv` | `engine/generated/events.py` | 1,745 حدثًا، منها 602 `DATABASE_*` + `LISTENED` / `DISPATCHED` |

فهذه ليست أرقامًا في مستند، بل **قيودًا يفرضها الكود**: أي حدث غير موجود في
`events.py` لا يمكن بثّه، وأي جدول لا يملكه المدير لا يمكن قراءته، وأي رسالة بلا
معالج تفشل عند الإرسال.

## ٧. إعادة التشغيل بالحجم الكامل

`python3 -m engine.replay` يحمّل **كل** السطح المقيس في المحرّك ويقيسه:

| المقياس | النتيجة |
| --- | --- |
| رسائل مُرسَلة عبر `Database` | **1,762 / 1,762** |
| رسائل مجهولة أو أخطاء إرسال | **0** |
| أحداث مُعلَنة / بثّت | 1,745 (منها 602 حدث بيانات) |
| تسليمات ناجحة / فاشلة | **1,550 / 0** |
| مديرو إعدادات / وحدات مهيّأة | 6 / 6 |
| زمن التنفيذ الكلي | **9.3 مللي ثانية** |

وهو يكشف أيضًا ثلاث ثغرات في الأصل لا في البديل:

| الملاحظة | العدد | أثرها على إعادة البناء |
| --- | --- | --- |
| رسائل بلا تعريف في الخريطة | 192 | في البديل: رسالة غير معرَّفة = خطأ وقت التحميل |
| أحداث لا يرسلها أي ملف (إرسال بمتغيّر) | 898 | في البديل: الاسم مُعلَن، فالإرسال مرئي ساكنًا |
| جداول بلا مدير | 0 | كل جدول مقيس له مالك صريح |

## ٨. طبقة MVC ومخطّط SQL (منجزتان)

**MVC** (`engine/mvc.py`): حالات صريحة `loading → loaded → shown → hidden → closed`،
و`WindowCenter` يمنع فتح لوحة مرتين ويحفظ ترتيب المكدّس. الدورة المقيسة من
`study/lifecycle.md` صارت عقدًا مُختبَرًا:

```text
ctor → initEventHandle → onLoad → onLoaded → onShow → onHide → onClose → dispatch(PANEL.CLOSE_SUCCESS)
```

- الانتقال غير المشروع يرفع `TransitionError` (مثال: `show()` قبل `loaded()`، أو `hide()` مرتين).
- `close()` يحذف كل مستمعي اللوحة ويبثّ `PANEL.CLOSE_SUCCESS` — وهذا ما يفسّر 1,550 حدثًا بمستمعين في اللعبة الأصلية.
- الفحوص: **18/18** في الهارنس + 9 اختبارات MVC (المجموع **37 اختبارًا**).

**مخطّط SQL** (`tools/engine_schema.py` → `engine/schema.sql` + `docs/data-schema.md`):
الجداول: `message` 1,762 · `message_handler` 3,463 · `event` 1,745 · `event_file` 3,720 ·
`config_table` 25 · `config_module` 204 · `lua_class` 3,686 · `csharp_type` 12,564 ·
`image` 112. مع عرضين جاهزين: `v_message_family` و`v_config_reach`، وستة استعلامات
نتائجها موثّقة في `docs/data-schema.md`.

## ٩. الهارنس على جداول اللعبة الحقيقية

أُضيف في CI خطوة `python3 -m engine.harness --configs mnara_extraction/analysis/configs`
تنتج `engine/report-real.md`. النتيجة من التشغيل `53069865131`:

| البند | القيمة |
| --- | --- |
| الفحوص | **18/18** ناجحة |
| الجداول المحمّلة | **29** جدولًا · 295 صفًا |
| المصدر | `analysis/configs/*.json` (مخرجات التحويل الحقيقية) |

**وهذا يفضح مشكلة أهم من الهارنس:** من 602 جدولًا في `DatabaseConst` لم يتحوّل إلا **29**؛
و`analysis/diagnostics.txt` يقول السبب صراحةً — ملفات الإعدادات ليست جداول، بل **كود Lua**:

```text
features.gm.configs.GMDataModifyConfig :: unexpected character '(' at 14996
    'local zoneDebugTimerId ... return { { height = 40, content = { ... } } }'
features.map.landComp.MapLandEntityConfigs :: trailing 'MapLandEntityConfigs.CompType '
    'local MapUtils = require "features.map.MapUtils" ...'
```

أي أن التحويل بالتحليل النصّي (literal parsing) يصلح لـ29 ملفًا فقط. الخطوة الصحيحة ليست
تحسين المحلّل النصّي، بل **تشغيل Lua داخل صندوق رملي** واستخراج القيمة المُرجَعة من
`return { ... }` — بلا تنفيذ أي شيء يلمس الشبكة أو اللعبة. هذا مسجّل كالخطوة التالية.

## ١٠. الخطوة التالية

- تغذية الهارنس بسجل رسائل حقيقي مُسجَّل (replay من ملف) لإعادة إنتاج خطأ بعينه.
- توسيع `engine/generated` ليشمل `handler_count` كي تُقارن كثافة المعالجات بين الرسائل.
- بناء MVC (`BasePanelController`/`BaseWidgetController`) على نفس الحافلات، مع دورة `onLoaded → onShow → onHide → onClose` المقيسة في `study/lifecycle.md`.
