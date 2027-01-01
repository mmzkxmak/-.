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
Signer #1 certificate SHA-256 digest: caf252578813fe29217be195ec3dfe666aed1430271e2341324b97849f865e80
Signer #1 certificate SHA-1 digest: 9a9f46352f52a62b413e96d7dbdd76ba1b94d699
Signer #1 certificate MD5 digest: ecb39f4afc40ff7f2b98edd3331c0ae5
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: cd0e845cb561bec7768b38977b10eb5043eedc347866d6d08de2484f435e712d
Signer #1 public key SHA-1 digest: 96ab052714a3c155e1025568cd148a8f70b7a6f2
Signer #1 public key MD5 digest: a88d7b1fbcb13440a10fdf5ad9211f69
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
Signer #1 certificate SHA-256 digest: caf252578813fe29217be195ec3dfe666aed1430271e2341324b97849f865e80
Signer #1 certificate SHA-1 digest: 9a9f46352f52a62b413e96d7dbdd76ba1b94d699
Signer #1 certificate MD5 digest: ecb39f4afc40ff7f2b98edd3331c0ae5
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: cd0e845cb561bec7768b38977b10eb5043eedc347866d6d08de2484f435e712d
Signer #1 public key SHA-1 digest: 96ab052714a3c155e1025568cd148a8f70b7a6f2
Signer #1 public key MD5 digest: a88d7b1fbcb13440a10fdf5ad9211f69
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
Signer #1 certificate SHA-256 digest: caf252578813fe29217be195ec3dfe666aed1430271e2341324b97849f865e80
Signer #1 certificate SHA-1 digest: 9a9f46352f52a62b413e96d7dbdd76ba1b94d699
Signer #1 certificate MD5 digest: ecb39f4afc40ff7f2b98edd3331c0ae5
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: cd0e845cb561bec7768b38977b10eb5043eedc347866d6d08de2484f435e712d
Signer #1 public key SHA-1 digest: 96ab052714a3c155e1025568cd148a8f70b7a6f2
Signer #1 public key MD5 digest: a88d7b1fbcb13440a10fdf5ad9211f69
RESULT: verified OK
```

## بصمات الملفات
```
cfa7af84b2da942f71c46878f4ff3bf77cc444faf2fe283e90bac02a89b8fc1a  trial/base.apk
94be655eeebbafbf0911d46d6acca84ef5fad669463b010b5eaadd3830c9ea11  trial/split_config.arm64_v8a.apk
78bea39997b3b95709c2b622aa4d63592d753bbda230f987e409f1f292b13419  trial/split_pad_sy.apk
```
