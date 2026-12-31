# IL2CPP — أول تحليل

- الملف: `base.apk/assets/bin/Data/Managed/Metadata/global-metadata.dat` (12,732,880 بايت)
- SHA-256: `4218abf76f5b4b92a8334bd5678f2ff7af682eeebf5b2e53f163315d0a18d0be`
- إصدار الميتاداتا: `0x0000001F`
- جدول النصوص: إزاحة 0 · حجم 0 (not found)
- المعرّفات: 0 — نطاقات: 0 · أنواع: 0 · دوال/حقول: 0 · أخرى: 0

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

## الحدود

هذه المرحلة تستخرج **جدول النصوص** فقط (أسماء)، لا جداول التعريفات (أصناف/دوال/حقول مرتبطة بفهارس). الخطوة التالية هي تحليل `Il2CppTypeDefinition` و`Il2CppMethodDefinition` لبناء شجرة أصناف C# كاملة، ثم ربطها بـ`MonoScript` في حزم Unity.
