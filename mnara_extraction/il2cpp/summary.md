# IL2CPP — أول تحليل

- الملف: `base.apk/assets/bin/Data/Managed/Metadata/global-metadata.dat` (12,732,880 بايت)
- SHA-256: `4218abf76f5b4b92a8334bd5678f2ff7af682eeebf5b2e53f163315d0a18d0be`
- إصدار الميتاداتا: `0x0000001F`
- جدول النصوص: إزاحة 1,240,448 · حجم 11,468,960 (header word 39 (ident 0.98, nul 0.056))
- كلمات الترويسة الأولى: 256, 216736, 216992, 794280, 1011272, 1946340, 2957612, 7104, 2964716, 353080, 3317796, 3706020
- المعرّفات: 1,728,367 — نطاقات: 1,101 · أنواع: 47,538 · دوال/حقول: 42,463 · أخرى: 1,637,265

## المكتبات الأصلية

| الملف | MiB |
| --- | --- |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libil2cpp.so` | 73.0 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libunity.so` | 20.1 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libFirebaseCppApp-13_10_0.so` | 5.6 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libsqlcipher.so` | 5.5 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libxlua.so` | 5.0 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libArmGPUInfo.so` | 2.7 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libfmod.so` | 1.4 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libsigner.so` | 1.3 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libdu.so` | 1.2 |
| `split_config.arm64_v8a.apk/lib/arm64-v8a/libfmodstudio.so` | 1.2 |

## أكثر النطاقات تكرارًا

| النطاق | مرات |
| --- | --- |
| `UnityEngine.Timeline.IMarker.Initialize` | 1 |
| `UnityEngine.Timeline.IMarker.get_time` | 1 |
| `UnityEngine.Timeline.IMarker.set_time` | 1 |
| `UnityEngine.Timeline.IMarker.get_parent` | 1 |
| `UnityEngine.Timeline.IMarker.time` | 1 |
| `UnityEngine.Timeline.IMarker.parent` | 1 |
| `UnityEngine.UI` | 1 |
| `UnityEngine.Rendering.Universal` | 1 |
| `SoftMasking.ISoftMask.get_isAlive` | 1 |
| `SoftMasking.ISoftMask.GetReplacement` | 1 |
| `SoftMasking.ISoftMask.ReleaseReplacement` | 1 |
| `SoftMasking.ISoftMask.UpdateTransformChildren` | 1 |
| `SoftMasking.ISoftMask.isAlive` | 1 |
| `SoftMasking.Extensions` | 1 |
| `SoftMasking.Samples` | 1 |

## مرشحو جدول النصوص

| كلمة | إزاحة | حجم | نسبة المعرّفات | نسبة الأصفار | ينتهي بصفر |
| --- | --- | --- | --- | --- | --- |
| 39 | 1,240,448 | 11,468,960 | 0.98 | 0.056 | True |
| 5 | 1,946,340 | 2,957,612 | 0.933 | 0.052 | True |
| 4 | 1,011,272 | 1,946,340 | 0.93 | 0.067 | True |

## الحدود

هذه المرحلة تستخرج **جدول النصوص** فقط (أسماء)، لا جداول التعريفات (أصناف/دوال/حقول مرتبطة بفهارس). الخطوة التالية هي تحليل `Il2CppTypeDefinition` و`Il2CppMethodDefinition` لبناء شجرة أصناف C# كاملة، ثم ربطها بـ`MonoScript` في حزم Unity.
