# ملخص بناء النسخة التجريبية

```
# بناء نسخة تجريبية منفصلة
- نمط الظهور: `forceEntrance = off` · أوامر GM: معطّلة
- نُسخ كما هو: `base.apk` (28,602,429 بايت)
- نُسخ كما هو: `split_config.arm64_v8a.apk` (128,752,096 بايت)
- **وضع المقارنة**: نُسخ `split_pad_sy.apk` كما هو بدون أي تعديل
- المحتوى مطابق للأصل: 441,186,542 بايت
- بلا توقيع (لم يُطلب).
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
Signer #1 certificate SHA-256 digest: ae4ee66186cd57c172dc8fd43ca71fd231daac36b568d675d7343541c4335345
Signer #1 certificate SHA-1 digest: 874d76232d3e43d573ced892f447b30d2ed07324
Signer #1 certificate MD5 digest: 8baeb9bf0092a3acfdb41c207ba955b3
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 72c59df42e391e0553503ae9266b3b715a1561d07579c9cbe6f3986d6171688b
Signer #1 public key SHA-1 digest: 87082979d5459ce731976585269316edf378a1e8
Signer #1 public key MD5 digest: f7030acf76ad454256da10383efe0820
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
Signer #1 certificate SHA-256 digest: ae4ee66186cd57c172dc8fd43ca71fd231daac36b568d675d7343541c4335345
Signer #1 certificate SHA-1 digest: 874d76232d3e43d573ced892f447b30d2ed07324
Signer #1 certificate MD5 digest: 8baeb9bf0092a3acfdb41c207ba955b3
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 72c59df42e391e0553503ae9266b3b715a1561d07579c9cbe6f3986d6171688b
Signer #1 public key SHA-1 digest: 87082979d5459ce731976585269316edf378a1e8
Signer #1 public key MD5 digest: f7030acf76ad454256da10383efe0820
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
Signer #1 certificate SHA-256 digest: ae4ee66186cd57c172dc8fd43ca71fd231daac36b568d675d7343541c4335345
Signer #1 certificate SHA-1 digest: 874d76232d3e43d573ced892f447b30d2ed07324
Signer #1 certificate MD5 digest: 8baeb9bf0092a3acfdb41c207ba955b3
Signer #1 key algorithm: RSA
Signer #1 key size (bits): 2048
Signer #1 public key SHA-256 digest: 72c59df42e391e0553503ae9266b3b715a1561d07579c9cbe6f3986d6171688b
Signer #1 public key SHA-1 digest: 87082979d5459ce731976585269316edf378a1e8
Signer #1 public key MD5 digest: f7030acf76ad454256da10383efe0820
RESULT: verified OK
```

## بصمات الملفات
```
b4eb12ac3f0628aff3fa2e5e7959eead25a715b61e73689c629d38c7cf2d99b2  trial/base.apk
786a9aec99db03dd0d9e299cf74cbc7d2a761675d497a01902da6162b8d58850  trial/split_config.arm64_v8a.apk
f5fb294466124d7c324ddf58d60a8178b0b79f0445059a349061c21a2665bddc  trial/split_pad_sy.apk
```
