# تعديل إظهار مدخل GM — نسخة تجريبية منفصلة

> هذا التقرير يصف تعديلًا جرى على **نسخة** من الوحدات، لا على الأصل.
> التعديل إضافي فقط (`+58` / `-0`)، والافتراضي في الإعداد هو `off`.
> لا مساس بأي حماية أو توقيع أو صلاحية خادم، ولا إعادة حزم تلقائية.

| الوحدة | الحالة | أسطر مضافة | أسطر محذوفة |
| --- | --- | --- | --- |

| `features.gm.controllers.moduleControllers.GMController` | مُعدَّلة | 58 | 0 |

## الإعداد المضاف (داخل `GMController`، لا في `GMConfig`)

`GMConfig` في هذه اللعبة **قائمة عناصر قائمة** (`menu`, `panelType`)، وإضافة مفاتيح
داخلها قد تُربك بناء التبويبات. لذلك وُضع المفتاحان في وحدة التحكم نفسها:

```lua
GMController.__gmToggle = { forceEntrance = "off", enableCommands = false }
```

أي أن الوحدة الوحيدة المعدَّلة هي `GMController` — أسهل في الحزم وأقل خطرًا.

## نتيجة التحقّق (صدفة اختبار، لا اللعبة)

| # | الفحص | النتيجة | التفصيل |
| --- | --- | --- | --- |
| 1 | forceEntrance=off keeps the original path | ✅ | no forced marker |
| 2 | forceEntrance=always shows the entrance | ✅ | marker: [GM] entrance forced by GMController.__gmToggle.forceEntrance=always |
| 3 | forceEntrance=dev follows the build flag | ✅ | off in release, on in debug |
| 4 | enableCommands=false blocks the sender | ✅ | blocked, nothing sent |
| 5 | enableCommands=true reaches the sender | ✅ | sent: additem 1001 5 |

**5/5**

## ما بقي قبل التجربة على الجهاز

1. حزم الوحدتين داخل `firstpkg_lua_scripts_features_gm.bundle` بأدوات YooAsset.
2. بناء/تشغيل يقرأ الحزمة المحلية (لا نلمس التوقيع أو النسخة أو مكافحة الغش).
3. ضبط `forceEntrance = "always"` ثم الدخول إلى المدينة ومراقبة سطر `[GM] entrance forced…`.

الوحدة الكاملة بعد التعديل متاحة في مخرجات التشغيل (artifact) وليست مُثبَّتة في git.
