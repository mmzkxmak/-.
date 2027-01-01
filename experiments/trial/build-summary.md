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

## فحص تطابق المانيفست مع كل الحزم
- حزم مفحوصة: 2,686 · مطابقة: **2,036** · غير مطابقة: 0 · بلا بصمة: 650

## ما الناقص للتثبيت
- التوقيع بمفتاحك (Secret أو جهازك) — كل الملفات الثلاثة بنفس المفتاح.
- التثبيت على جهاز/محاكي ثانٍ، أو بعد إزالة الأصل (لا يمكن وجود الاثنين بنفس اسم الحزمة).
```

## التوقيع
```
mode=throwaway key generated inside the runner (deleted afterwards)

=== base.apk
Verifies
Verified using v1 scheme (JAR signing): false
Verified using v2 scheme (APK Signature Scheme v2): true
Verified using v3 scheme (APK Signature Scheme v3): true
Verified using v4 scheme (APK Signature Scheme v4): false
Verified for SourceStamp: false
Number of signers: 1
Signer #1 certificate DN: CN=MNARA Trial, O=Trial Build, C=IQ
Signer #1 certificate SHA-256 digest: ab7867416ac0a82ec068e7897b1e1bf5237fc737bf56bb7fb30b94663bca441a
Signer #1 certificate SHA-1 digest: f2b3cc75ac80571145028da65a8192b521afaee5
Signer #1 certificate MD5 digest: c39bdca492b47f240d370d9c11fc8990
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: c801d30fc6e469f6371d065449c5851bd37dec9433beed14a0b90b9471fd78f3
Signer #1 public key SHA-1 digest: 6b4d39ce81989e6174db2ad1ff172b22dfa8747c
Signer #1 public key MD5 digest: 916ccef4376efb76934f2c0fce564a31
RESULT: verified OK
=== split_config.arm64_v8a.apk
Verifies
Verified using v1 scheme (JAR signing): true
Verified using v2 scheme (APK Signature Scheme v2): true
Verified using v3 scheme (APK Signature Scheme v3): true
Verified using v4 scheme (APK Signature Scheme v4): false
Verified for SourceStamp: false
Number of signers: 1
Signer #1 certificate DN: CN=MNARA Trial, O=Trial Build, C=IQ
Signer #1 certificate SHA-256 digest: ab7867416ac0a82ec068e7897b1e1bf5237fc737bf56bb7fb30b94663bca441a
Signer #1 certificate SHA-1 digest: f2b3cc75ac80571145028da65a8192b521afaee5
Signer #1 certificate MD5 digest: c39bdca492b47f240d370d9c11fc8990
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: c801d30fc6e469f6371d065449c5851bd37dec9433beed14a0b90b9471fd78f3
Signer #1 public key SHA-1 digest: 6b4d39ce81989e6174db2ad1ff172b22dfa8747c
Signer #1 public key MD5 digest: 916ccef4376efb76934f2c0fce564a31
RESULT: verified OK
=== split_pad_sy.apk
Verifies
Verified using v1 scheme (JAR signing): true
Verified using v2 scheme (APK Signature Scheme v2): true
Verified using v3 scheme (APK Signature Scheme v3): true
Verified using v4 scheme (APK Signature Scheme v4): false
Verified for SourceStamp: false
Number of signers: 1
Signer #1 certificate DN: CN=MNARA Trial, O=Trial Build, C=IQ
Signer #1 certificate SHA-256 digest: ab7867416ac0a82ec068e7897b1e1bf5237fc737bf56bb7fb30b94663bca441a
Signer #1 certificate SHA-1 digest: f2b3cc75ac80571145028da65a8192b521afaee5
Signer #1 certificate MD5 digest: c39bdca492b47f240d370d9c11fc8990
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: c801d30fc6e469f6371d065449c5851bd37dec9433beed14a0b90b9471fd78f3
Signer #1 public key SHA-1 digest: 6b4d39ce81989e6174db2ad1ff172b22dfa8747c
Signer #1 public key MD5 digest: 916ccef4376efb76934f2c0fce564a31
RESULT: verified OK
```

## بصمات الملفات
```
aebbe54fffde89707c37e0eaf90b3ba434280f59046f55b16ae3c8238d2d2635  trial/base.apk
a69394dfe30684c857ebed7413b0cce8e751e234431c7b1cd0dc89015c92c558  trial/split_config.arm64_v8a.apk
ce86edac4590ccda8913013d7dabc431ba5e5d3fbe444460ba7f4e4d45fef7d0  trial/split_pad_sy.apk
```
