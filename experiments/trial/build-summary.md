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
Signer #1 certificate SHA-256 digest: 64c77fd18c79d72e3002a669940b0baa129ebd2427abc77c9f994eaa95d42e33
Signer #1 certificate SHA-1 digest: cde8d06073e6283a69dd6f6408fd2cd3a6ec5571
Signer #1 certificate MD5 digest: aaa2e9c68eaa71b66cae8894b69eaa4e
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 2619e129cb1e37816c83c43b4b61f6fc0b9b05ce61b45dd395f93a5005685fa9
Signer #1 public key SHA-1 digest: f265a813b58aa352cef5bf72d29d4fd4efb6de19
Signer #1 public key MD5 digest: c518543bd1dfd15f5c3e61d8b43ecb25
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
Signer #1 certificate SHA-256 digest: 64c77fd18c79d72e3002a669940b0baa129ebd2427abc77c9f994eaa95d42e33
Signer #1 certificate SHA-1 digest: cde8d06073e6283a69dd6f6408fd2cd3a6ec5571
Signer #1 certificate MD5 digest: aaa2e9c68eaa71b66cae8894b69eaa4e
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 2619e129cb1e37816c83c43b4b61f6fc0b9b05ce61b45dd395f93a5005685fa9
Signer #1 public key SHA-1 digest: f265a813b58aa352cef5bf72d29d4fd4efb6de19
Signer #1 public key MD5 digest: c518543bd1dfd15f5c3e61d8b43ecb25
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
Signer #1 certificate SHA-256 digest: 64c77fd18c79d72e3002a669940b0baa129ebd2427abc77c9f994eaa95d42e33
Signer #1 certificate SHA-1 digest: cde8d06073e6283a69dd6f6408fd2cd3a6ec5571
Signer #1 certificate MD5 digest: aaa2e9c68eaa71b66cae8894b69eaa4e
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 2619e129cb1e37816c83c43b4b61f6fc0b9b05ce61b45dd395f93a5005685fa9
Signer #1 public key SHA-1 digest: f265a813b58aa352cef5bf72d29d4fd4efb6de19
Signer #1 public key MD5 digest: c518543bd1dfd15f5c3e61d8b43ecb25
RESULT: verified OK
```

## بصمات الملفات
```
4b15b30adb216f48886181290f2701691669ea932fe67761a183de9d497c46d2  trial/base.apk
4d128cb662bae11af1a0f2647a9228848adeed0ece4cba80ab4ca734b9c27b7f  trial/split_config.arm64_v8a.apk
bb8aa5d89c46b73fcd0dafc279012ce02cb41841df3772fb2c310f60a9430e8f  trial/split_pad_sy.apk
```
