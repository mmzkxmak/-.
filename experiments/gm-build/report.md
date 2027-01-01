# تعديل إظهار مدخل GM — نسخة تجريبية منفصلة

> هذا التقرير يصف تعديلًا جرى على **نسخة** من الوحدات، لا على الأصل.
> التعديل إضافي فقط (`+61` / `-0`)، والافتراضي في الإعداد هو `off`.
> لا مساس بأي حماية أو توقيع أو صلاحية خادم، ولا إعادة حزم تلقائية.

| الوحدة | الحالة | أسطر مضافة | أسطر محذوفة |
| --- | --- | --- | --- |

| `features.gm.configs.GMConfig` | مُعدَّلة | 3 | 0 |
| `features.gm.controllers.moduleControllers.GMController` | مُعدَّلة | 58 | 0 |

## الإعداد المضاف

```lua
GMConfig.forceEntrance  = "off"     -- "off" | "dev" | "always"
GMConfig.enableCommands = false    -- false = اللوحة للعرض فقط
```

## نتيجة التحقّق (صدفة اختبار، لا اللعبة)

| # | الفحص | النتيجة | التفصيل |
| --- | --- | --- | --- |
| 1 | forceEntrance=off keeps the original path | ❌ | RuntimeError: features.gm.configs.GMConfig: does not compile — [string "module"]:3: <eof> expected near '=' |
| 2 | forceEntrance=always shows the entrance | ❌ | RuntimeError: features.gm.configs.GMConfig: does not compile — [string "module"]:3: <eof> expected near '=' |
| 3 | forceEntrance=dev follows the build flag | ❌ | RuntimeError: features.gm.configs.GMConfig: does not compile — [string "module"]:3: <eof> expected near '=' |
| 4 | enableCommands=false blocks the sender | ❌ | RuntimeError: features.gm.configs.GMConfig: does not compile — [string "module"]:3: <eof> expected near '=' |
| 5 | enableCommands=true reaches the sender | ❌ | RuntimeError: features.gm.configs.GMConfig: does not compile — [string "module"]:3: <eof> expected near '=' |

**0/5**

## ما بقي قبل التجربة على الجهاز

1. حزم الوحدتين داخل `firstpkg_lua_scripts_features_gm.bundle` بأدوات YooAsset.
2. بناء/تشغيل يقرأ الحزمة المحلية (لا نلمس التوقيع أو النسخة أو مكافحة الغش).
3. ضبط `forceEntrance = "always"` ثم الدخول إلى المدينة ومراقبة سطر `[GM] entrance forced…`.

الوحدة الكاملة بعد التعديل متاحة في مخرجات التشغيل (artifact) وليست مُثبَّتة في git.
