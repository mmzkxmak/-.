# ملخص بناء النسخة التجريبية

```
# بناء نسخة تجريبية منفصلة
- نمط الظهور: `forceEntrance = always` · أوامر GM: معطّلة
- نُسخ كما هو: `base.apk` (28,602,429 بايت)
- نُسخ كما هو: `split_config.arm64_v8a.apk` (128,752,096 بايت)
- الحزمة: 61,540 → 62,861 بايت (UnityFS 61,535 → 62,856)
- علامة التبديل داخل النص: نعم
- المانيفست محدَّث: md5 `0b5fa01d7b3baab053a43d8743f9cdc8` · crc `a94324ec` · size 62,861
- `.hash`: `d3829478` → `14913def`
- أُعيد بناء `split_pad_sy.apk`: 441,180,737 بايت
- تحقق نهائي: md5 مطابق نعم · الحجم مطابق نعم

## ما الناقص للتثبيت
- التوقيع بمفتاحك (Secret أو جهازك) — كل الملفات الثلاثة بنفس المفتاح.
- التثبيت على جهاز/محاكي ثانٍ، أو بعد إزالة الأصل (لا يمكن وجود الاثنين بنفس اسم الحزمة).
```

## بصمات الملفات
```
f9b2d47565fcaafa55268ca0215b23459fe4597a94cb13016f3915c9ca267087  trial/base.apk
fea871f5e66f08c7bfcf78a9484bcc8cb8418e5da075ec2b9a261f181ccdb756  trial/base.apk.tmp.idsig
37a681f35bc73813cc92e0d693a50f061a55676a77ecd13f1b2e79542be52219  trial/sign-mode.txt
66c04bb010d42584a110324cbbacc884a23e862b93c42c80407ba98394e29505  trial/split_config.arm64_v8a.apk
8ebeecce1b78fcfec2b17df1431e1b71bf1165ed994e7debfd3f9946e6bcffec  trial/split_config.arm64_v8a.apk.tmp.idsig
e20511d2972f9037c8d7ef0bdc9d91b80386456bce0baf7fc71c5f6de8039451  trial/split_pad_sy.apk
f779741901bc61f0c7a7e66be182a5f6770896ca2d6136ebfc9c8608073659fa  trial/split_pad_sy.apk.tmp.idsig
```
