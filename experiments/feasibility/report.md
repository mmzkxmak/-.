# تقرير فحص الجدوى — MNARA (قراءة فقط)

- الملف: `Mnara.apks` (459,739,793 بايت)
- المفاتيح متاحة: نعم
- استخراج `base.apk` (28,602,429 بايت) …
- استخراج `split_config.arm64_v8a.apk` (128,752,096 بايت) …
- استخراج `split_pad_sy.apk` (441,186,542 بايت) …

## ١) التوقيع

- `base.apk`: مخططات v2/v3 = v2, v3, source-stamp · ملفات v1 = لا يوجد
  - شهادة sha256: `0374e9f9a8bfb91fda7a9832a9506321c2ce555ec6a0eef333e272081d1bb169`
- `split_config.arm64_v8a.apk`: مخططات v2/v3 = v2, v3, source-stamp · ملفات v1 = META-INF/BNDLTOOL.RSA
  - شهادة sha256: `0374e9f9a8bfb91fda7a9832a9506321c2ce555ec6a0eef333e272081d1bb169`
- `split_pad_sy.apk`: مخططات v2/v3 = v2, v3, source-stamp · ملفات v1 = META-INF/BNDLTOOL.RSA
  - شهادة sha256: `0374e9f9a8bfb91fda7a9832a9506321c2ce555ec6a0eef333e272081d1bb169`

- عدد الشهادات المختلفة بين الملفات: **1** (أي أن الملفات موقّعة بنفس المفتاح)

### تفاصيل الشهادة
- `base.apk`:
  - الموضوع: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - المُصدِر: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - ذاتي التوقيع: نعم
  - صلاحية: 2023-09-12 → 2073-08-30
  - md5: `2a0dd71b081ace5042366cc82d2ddcd4`
  - sha1: `98d76286de11076cfe63f1ff64175fcca871b18e`
  - هل بصمة الشهادة مكتوبة داخل الشيفرة؟ لا يوجد تطابق حرفي
- `split_config.arm64_v8a.apk`:
  - الموضوع: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - المُصدِر: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - ذاتي التوقيع: نعم
  - صلاحية: 2023-09-12 → 2073-08-30
  - md5: `2a0dd71b081ace5042366cc82d2ddcd4`
  - sha1: `98d76286de11076cfe63f1ff64175fcca871b18e`
  - هل بصمة الشهادة مكتوبة داخل الشيفرة؟ لا يوجد تطابق حرفي
- `split_pad_sy.apk`:
  - الموضوع: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - المُصدِر: `C=HK,ST=Hong Kong,L=Kowloon,O=HONG KONG IMMERSIVE GAMES CO. LIMITED,OU=Marketing Department,CN=HONG KONG IMMERSIVE GAMES CO. LIMITED`
  - ذاتي التوقيع: نعم
  - صلاحية: 2023-09-12 → 2073-08-30
  - md5: `2a0dd71b081ace5042366cc82d2ddcd4`
  - sha1: `98d76286de11076cfe63f1ff64175fcca871b18e`
  - هل بصمة الشهادة مكتوبة داخل الشيفرة؟ لا يوجد تطابق حرفي

## ٢) آثار التحديث عن بُعد (YooAsset)

- `base.apk`: 1,261 مُدخلًا · مؤشرات تحديث: 0
- `split_config.arm64_v8a.apk`: 33 مُدخلًا · مؤشرات تحديث: 0
- `split_pad_sy.apk`: 2,053 مُدخلًا · مؤشرات تحديث: 2048
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-bold.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal-cj.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_fonts_alibaba_puhuiti_2_0-normal.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_fonts_alibabapuhuiti-3-95-extrabold-cj.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_fonts_korean-bold.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_resources_moved.bundle`
  - `assets/yoo/DefaultPackage/3rd_textmesh_pro_resources_moved_sprite_assets.bundle`
  - `assets/yoo/DefaultPackage/DefaultPackage.version`

## ٣) وضع التشغيل ومستوى التحقق (من نصوص Lua المشحونة)

- حزم Lua المفحوصة: 3
  - لم يُعثر على استدعاء وضع تشغيل YooAsset في نصوص Lua (قد يكون في C#).
- لا ذكر لـ`SignatureVerifier` في نصوص Lua → الفحص (إن وُجد) في طبقة C#.

## ٤) تخزين حزمة GM

- الحزمة: `firstpkg_lua_scripts_features_gm.bundle` · 61,535 بايت بعد فك ACTR
- إصدار UnityFS: 8 · Unity: 5.x.x
- نوع الضغط على مستوى الملف: **LZ4HC** (flags=0x243)
- بلوكات المعلومات: مضغوطة 80 / أصلية 111 · بداية البيانات: 50
- نصوص داخل الحزمة: 31
- هل توجد وحدة `GMController`؟ نعم: features.gm.controllers.moduleControllers.GMController
- حجم نص `GMController`: 6,236 بايت
- بحث البايتات الخام داخل الحزمة: العثور عند الإزاحة -1 (غير موجود خامًا ⇒ مضغوط أو مُعاد ترميزه)

## ٥) آثار التحقق من التوقيع داخل الشيفرة (C#/il2cpp)

- عدد السلاسل في global-metadata: 118,076
- سلاسل تحتوي `[SignatureVerifier]`: 1
  - `: [Signature Algorithm][SignatureVerifier] actual sha256: [SignatureVerifier] expected sha256 empty, skip verify[SignatureVerifier] getSignatureBytes, packageName: {0}, sdkInt: {1}, signers: {2}[Signa`
- سلاسل تحتوي `actual sha256`: 1
  - `: [Signature Algorithm][SignatureVerifier] actual sha256: [SignatureVerifier] expected sha256 empty, skip verify[SignatureVerifier] getSignatureBytes, packageName: {0}, sdkInt: {1}, signers: {2}[Signa`
- سلاسل تحتوي `expected sha256`: 1
  - `: [Signature Algorithm][SignatureVerifier] actual sha256: [SignatureVerifier] expected sha256 empty, skip verify[SignatureVerifier] getSignatureBytes, packageName: {0}, sdkInt: {1}, signers: {2}[Signa`
- سلاسل تحتوي `FileVerifyLevel`: 6
  - `set_FileVerifyLevel`
  - `get_FileVerifyLevel`
  - `<FileVerifyLevel>k__BackingField`
  - `FileVerifyLevel`
  - `_fileVerifyLevel`
  - `EFileVerifyLevel`
- سلاسل تحتوي `PackageHash`: 34
  - ` Not Prepared!! OnLogInSuccess json: PUBLIC  PUBLIC " PackageHash :  Resources.UnloadUnusedAssets  Response Body:  SYSTEM  SYSTEM " Type '{0}' does not implement IComparable interface. Comparison cann`
  - `: DisConnectDisableDisableAccessPointsDisableAllSpritesDisableCSharpExceptionDisableCoppaComplianceInDelayDisableHeroHighlightDisableInputDetectionDisableKeywordDisableLODDisableMultiRegionAccessPoint`
  - `RequestIDRequestInTheFutureRequestLatestVersionRequestLimitExceededRequestPackageVersionImplOperation ESteps.FailedRequestProcessPssSampleRequestRemotePackageVersionOperationRequestThrottledRequestThr`
  - `VersionPackageHashCalculator`
  - `GetBuildinPackageHashFilePath`
  - `_requestBuildinPackageHashOp`
- `InitOfflinePlayMode`: 2 إشارة · أمثلة: `InitOfflinePlayMode` · `<InitOfflinePlayMode>d__25`
- `InitEditorSimulateMode`: 2 إشارة · أمثلة: `InitEditorSimulateMode` · `<InitEditorSimulateMode>d__24`
- `VerifyLevel`: 7 إشارة · أمثلة: `set_FileVerifyLevel` · `get_FileVerifyLevel` · `<FileVerifyLevel>k__BackingField` · `FileVerifyLevel`
- `EFileVerifyLevel`: 1 إشارة · أمثلة: `EFileVerifyLevel`
- `PackageManifest`: 50 إشارة · أمثلة: `: DisConnectDisableDisableAccessPointsDisableAllSpritesDisableCSharpExceptionDisableCoppaC` · `InstancingLineManagerInstancingLineManager InitInstancingLinePool is nullInstantiateInstan` · `{6}[PATCH] [PatchDownloader] Existing temp file found when down {0}. Resuming from {1} byt` · `<updatePackageManifestOperation>5__3`
- `packageVersion`: 42 إشارة · أمثلة: ` ( ()  (0x (<b>{0}</b>) (Generic= (Instance) (Override) (RTL DualLayer 3D) (RTL DualLayer)` · `Not found package bundle, importer file path : Not found sub asset object : Not same devic` · `PackageVersion : Packages/com.unity.render-pipelines.universal/Editor/Gizmos/Camera_Base.p` · `*********RequestRequest Entity Too LargeRequest Error: Request Header Fields Too LargeRequ`
- `SignatureVerifier`: 2 إشارة · أمثلة: `: [Signature Algorithm][SignatureVerifier] actual sha256: [SignatureVerifier] expected sha` · `SignatureVerifier`
- `AntiFraud`: 5 إشارة · أمثلة: `InstancingLineManagerInstancingLineManager InitInstancingLinePool is nullInstantiateInstan` · `] and Style [] because its AtlasPopulationMode is set to Static.] because the provided Uni` · `LBAntiFraudSmSdkLuaBridgeWrap` · `LB.AntiFraud`
- `isDebug`: 11 إشارة · أمثلة: `invalid datainvalid encryptionAlgorithminvalid hash lengthinvalid iterationCountinvalid lu` · `_g_get_isDebug` · `_s_set_isDebug` · `isDebug`
- `signature`: 136 إشارة · أمثلة: ` Not Prepared!! OnLogInSuccess json: PUBLIC  PUBLIC " PackageHash :  Resources.UnloadUnuse` · `$-#$1 $Domain$Domain=$HOME/$HttpOnly$Path$Path=$Port$Version$Version=$arg$args$id$ref$site` · `, Height=, IosBundleId: , IosTeamId: , MODE: , Message:, MfaSerial=, Path: , PublicKeyToke` · `:\s*(\d{3})\s:line :{:{0:00}:{0}:{1};; ; charset=; filename="; logger=; name="; q=;/?:@&=+`
- `getPackageVersion`: 2 إشارة · أمثلة: `GetPackageVersion` · `GetPackageVersionFileName`
- `HostPlayMode`: 2 إشارة · أمثلة: `HostPlayMode` · `HostPlayModeParameters`
- `OfflinePlayMode`: 6 إشارة · أمثلة: `Not found package bundle, importer file path : Not found sub asset object : Not same devic` · `{6}[PATCH] [PatchDownloader] Existing temp file found when down {0}. Resuming from {1} byt` · `InitOfflinePlayMode` · `<InitOfflinePlayMode>d__25`
- `EditorSimulateMode`: 7 إشارة · أمثلة: `InitEditorSimulateMode` · `EditorSimulateModeVersionInit` · `<InitEditorSimulateMode>d__24` · `<EditorSimulateModeVersionInit>d__26`
- `DefaultBuildinFileSystem`: 4 إشارة · أمثلة: ` DEBUG_ONLYDECRYPTION_SERVICESDEEP_ARCHIVEDEFAULTDEFAULT_DURATIONDEF_PKG_NAMEDELEDELETEDES` · `DefaultBuildinFileSystem` · `DefaultBuildinFileSystemDefine` · `CreateDefaultBuildinFileSystemParameters`
- `CacheFileSystem`: 6 إشارة · أمثلة: ` DEBUG_ONLYDECRYPTION_SERVICESDEEP_ARCHIVEDEFAULTDEFAULT_DURATIONDEF_PKG_NAMEDELEDELETEDES` · ` null[BoundingBox][BufferOffsetSize: {0} {1}][BuglyAgent] <Debug> - {0} : {1}[BuglyAgent] ` · `DefaultCacheFileSystem` · `DefaultCacheFileSystemDefine`
- `WebServerFileSystem`: 4 إشارة · أمثلة: ` DEBUG_ONLYDECRYPTION_SERVICESDEEP_ARCHIVEDEFAULTDEFAULT_DURATIONDEF_PKG_NAMEDELEDELETEDES` · `DefaultWebServerFileSystem` · `CreateDefaultWebServerFileSystemParameters` · `WebServerFileSystemParameters`
- `RemoteServices`: 9 إشارة · أمثلة: `set_RemoteServices` · `get_RemoteServices` · `<RemoteServices>k__BackingField` · `RemoteServices`
- `DecryptionServices`: 9 إشارة · أمثلة: `: Text/BitmapText/Mobile/Distance Field SSDTextInfoTextInfo - TextMeshPro/Mobile/BitmapTex` · `set_DecryptionServices` · `get_DecryptionServices` · `<DecryptionServices>k__BackingField`
- `persistentDataPath`: 10 إشارة · أمثلة: `[SimpleLocalizeUtil] Copied Simple_Localize.txt to PersistentDataPath: [SimpleLocalizeUtil` · `[StorageUtility] Application.persistentDataPath` · `package_hashpackage_sizepackedpackingModepackingRotationpaddingpadding can not be negative` · `_g_get_persistentDataPath`
- `StreamingAssets`: 11 إشارة · أمثلة: `no such file '{0}' in streamingAssetsPath!` · ` [SCALE-POLICY] apply failed: [SCALE-POLICY] conf loaded, disabled={0}, rules={1}[SCALE-PO` · `] and Style [] because its AtlasPopulationMode is set to Static.] because the provided Uni` · `ivcivoryjaja-JPjarjar:jar:file:jar:file://jar:file://{0}java.io.Filejava.lang.Booleanjava.`
- `YooAssetSettings`: 4 إشارة · أمثلة: `: Xml type 'List of {0}' does not support Clr type '{1}'.Xml type 'List of {0}' does not s` · `YooAssetSettings` · `YooAssetSettingsData` · ` YooAssetSettings`
- `InitializeParameters`: 2 إشارة · أمثلة: `InitializeParameters` · `CheckInitializeParameters`
- `EFileSystem`: 16 إشارة · أمثلة: ` DEBUG_ONLYDECRYPTION_SERVICESDEEP_ARCHIVEDEFAULTDEFAULT_DURATIONDEF_PKG_NAMEDELEDELETEDES` · `: Elements with the same name and in the same scope must have the same type.EmailEmail Nam` · ` null[BoundingBox][BufferOffsetSize: {0} {1}][BuglyAgent] <Debug> - {0} : {1}[BuglyAgent] ` · `iPhone 14 ProiPhone 14 Pro MaxiPhone 15iPhone 15 PlusiPhone 15 ProiPhone 15 Pro MaxiPhone `
- بصمات sha256 ثابتة داخل الشيفرة: 296
  - `001D686DB504E20C792EAA07FE09224A45FF328E24A80072D04D16ABC5C2B5D2`
  - `00C700F38385659BA060672F86D4A9A5376EADF9ED1CABB1C63290A0FDEFE36A`
  - `021022D5891F99B3B525763EB77BAEC69B107268F560721F5060FCDBD4D5AAE8`
  - `0270BFF41CB170C33C20788C368CB1B5A66B0FD0B98D638A827B783537583821`
  - `042957A0DB5FF2D38A343AC5AE5F8635B88F10C32EB87A238B1DFB4756468476`
  - `04D9D643E5A26924DC98C9906714082D395DCB17CEE9674D5EBFEC15D098C2B5`

## ٦) حزمة YooAsset: الملفات الإدارية وبصمات الحزم

- ملفات تحت `assets/yoo/`: 2,048 (منها 12 غير حزمة)
  - `assets/yoo/DefaultPackage/DefaultPackage.version` (10 بايت)
  - `assets/yoo/DefaultPackage/DefaultPackage_26.12.23.3.bytes` (5,104,826 بايت)
  - `assets/yoo/DefaultPackage/DefaultPackage_26.12.23.3.hash` (8 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/characters/22302/video/22302_video.mp4` (1,365,269 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/gamedata/rawsetting/graphics_api_policy.json` (3,918 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/gamedata/rawsetting/render_scale_policy.json` (156 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/noviceguide/video/rainbubble_video_keep.mp4` (1,029,170 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/noviceguide/video/xinshou1_video_720_34.mp4` (2,482,828 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/noviceguide/video/xinshou5_2_video_720_34.mp4` (2,689,646 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/noviceguide/video/xinshou6_video_720_34.mp4` (2,315,206 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/noviceguide/video/xinshou_balloon_720_34.mp4` (1,923,773 بايت)
  - `assets/yoo/DefaultPackage/firstpkg/ui/personalspace/video/yacht/entry.mp4` (1,452,423 بايت)
  - محتوى `DefaultPackage.version`: `26.12.23.3`
  - محتوى `DefaultPackage_26.12.23.3.hash`: `b'd3829478'`
- مرشّحات المانيفست: 3
- حزمة GM داخل الأرشيف: 61,540 بايت (مشفّرة: نعم)
- بدء فحص المرشّح `AndroidManifest.xml` (1,604 بايت)
- `AndroidManifest.xml` (غير مشفّر) · خام 1,604 بايت · أول 24 بايت: `030008004406000001001c007c0300001900000000000000`
  - محتوى المانيفست بعد المعالجة: 1,604 بايت
  - يحتوي اسم حزمة GM؟ لا
- بدء فحص المرشّح `assets/yoo/DefaultPackage/DefaultPackage_26.12.23.3.bytes` (5,104,826 بايت)
- `assets/yoo/DefaultPackage/DefaultPackage_26.12.23.3.bytes` (غير مشفّر) · خام 5,104,826 بايت · أول 24 بايت: `4f4f59000500322e332e3101000001000000020000001700`
  - محتوى المانيفست بعد المعالجة: 5,104,826 بايت
  - يحتوي اسم حزمة GM؟ نعم
  - md5 (المشفّر): `9a37ad37fb0175a12b211a9589e0a023` · md5 (المفكوك): `07b200e50c363b36f754f364a6ff66cb`
  - crc32 (المشفّر): `e43276ec` · crc32 (المفكوك): `f0289f29`
  - هل يظهر md5 المشفّر في المانيفست؟ نعم
  - هل يظهر md5 المفكوك في المانيفست؟ لا
  - هل يظهر crc32 المشفّر في المانيفست؟ لا
  - هل يظهر crc32 المفكوك في المانيفست؟ لا
  - نافذة حول اسم الحزمة داخل المانيفست: `b"irstpkgI\xca)\xa0 \x00db57d1737df98d0ec10fd17626066615\x08\x002f7f781c\x17\x0f\x00\x00\x00\x00\x00\x00\x01\x01\x00\x03\x00lua\x00\x00'\x00firstpkg_lua_scripts_features_gm.bundle\x08\x00firstpkg\x15*\xb9J \x009a37ad37fb0175a12b211a9589e0a023\x08\x00ec7632e4d\xf0\x00\x00\x00\x00\x00\x00\x01\x01\x00\x03\x00lua\x00\x00*\x00firstpkg_lua_scripts_feature"`
- بدء فحص المرشّح `META-INF/MANIFEST.MF` (266,967 بايت)
- `META-INF/MANIFEST.MF` (غير مشفّر) · خام 266,967 بايت · أول 24 بايت: `4d616e69666573742d56657273696f6e3a20312e300d0a0d`
  - محتوى المانيفست بعد المعالجة: 266,967 بايت
  - يحتوي اسم حزمة GM؟ نعم
  - md5 (المشفّر): `9a37ad37fb0175a12b211a9589e0a023` · md5 (المفكوك): `07b200e50c363b36f754f364a6ff66cb`
  - crc32 (المشفّر): `e43276ec` · crc32 (المفكوك): `f0289f29`
  - هل يظهر md5 المشفّر في المانيفست؟ لا
  - هل يظهر md5 المفكوك في المانيفست؟ لا
  - هل يظهر crc32 المشفّر في المانيفست؟ لا
  - هل يظهر crc32 المفكوك في المانيفست؟ لا
  - نافذة حول اسم الحزمة داخل المانيفست: `b'A1-Digest: kjNCrzuDMqxliL7crI1Jn135CoQ=\r\n\r\nName: assets/yoo/DefaultPackage/firstpkg_lua_scripts_features_gm.bundl\r\n e\r\nSHA1-Digest: KsDX6uXDiq516yXwW7K9E5rgSQ8=\r\n\r\nName: assets/yoo/DefaultPackage/firstpkg_lua_scripts_fea'`

## ٧) من أين يأتي التوقيع المتوقَّع؟ وهل يُفرَض فحص الحزمة؟

- ملفات تحتوي بصمة الشهادة (بحث في كل الملفات الصغيرة غير الحزم): لا شيء
- سلاسل مطوّلة تخصّ التوقيع: 32
  - ` Not Prepared!! OnLogInSuccess json: PUBLIC  PUBLIC " PackageHash :  Resources.UnloadUnusedAssets  Response Body:  SYSTEM  SYSTEM " Type '{0}' does not implement IComparable interface. Comparison cannot be done. TypeEqual  YooAsset package= [ [0x{0:x5}] [Non-matching signature algorithms in CRL] [Timeline] ] ]:[  adjust_eventCode: after unpacking:  already download finished. already existed ! alre`
  - `$-#$1 $Domain$Domain=$HOME/$HttpOnly$Path$Path=$Port$Version$Version=$arg$args$id$ref$site$type$value$values%% #% #-% (% -#% from %#%#-%-#%20%23%25%2B%2C%2F%3D%3F%=%a%backspace%c%down%left%right%up%v%x&&#x&#x{0:X};&&&&=&;=?"'%+_&=&Signature=&amp;&apos;&app_ver=&backspace&channel=&delete&device=&down&eeaRequest=&gt;&h&left&lt;&pkg=&platform=&puid=&quot;&res_ver=&right&timestamp=&up&{0}={1}'' ' (isR`
  - `, Height=, IosBundleId: , IosTeamId: , MODE: , Message:, MfaSerial=, Path: , PublicKeyToken=, PublicKeyToken=null, R=, ReasonPhrase: ', RequestUri: ', ResVersion: , Retargetable=Yes, RoleArn=, RoleSessionName=, SERVERURL: , SecretKey=XXXXX, SourceProfile=, Services=, Signature=, SignedHeaders=, SsoAccountId=, SsoRegion=, SsoRegistrationScopes=, SsoRoleName=, SsoSession=, SsoStartUrl=, Token:, Toke`
  - `:\s*(\d{3})\s:line :{:{0:00}:{0}:{1};; ; charset=; filename="; logger=; name="; q=;/?:@&=+$,;chunk-signature=<< 0< 0 || > 65536<!--<!DOCTYPE <![CDATA[<%(?<code>[^=]((?!<%|%>).)*)%><%=(?<eval>((?!<%|%>).)*)%><'width'><--<---<.*?(>)</</D></DP></DQ></DSAKeyValue></Exponent></G></InverseQ></J></Modulus></P></PgenCounter></Q></RSAKeyValue></STYLE></Seed></X></Y></b></b> is missing for camera <b></b>, f`
  - `AWS AWS GovCloud (US-East)AWS GovCloud (US-West)AWS KMS managed keys require AWS Signature Version 4AWS credential process terminated with {0}AWS secret key found using legacy and non-standard environment variable '{0}', consider updating to the cross-SDK standard variable '{1}'.AWS4AWS4-ECDSA-P256-SHA256AWS4-HMAC-SHA256AWS4-HMAC-SHA256`
  - `An error occured in the FMOD system. Use the logging version of FMOD for more information.An error occurred trying to initialize the recording device.An error occurred when adding a cookie to the container.An error occurred when parsing the Cookie header for Uri '{0}'.An error occurred while deserializing the object.  The serialized data is corrupt.An error occurred while parsing EntityName.An err`
- `PackageHash`: 32 سلسلة
  - ` Not Prepared!! OnLogInSuccess json: PUBLIC  PUBLIC " PackageHash :  Resources.UnloadUnusedAssets  Response Body:  SYSTEM  SYSTEM " Type '{0}' does not implement IComparable interface. Comparison cannot be done. TypeEqual  YooAsset package= [ [0x{0:x5}] [Non-matching signature algorithms in CRL] [Ti`
  - `: DisConnectDisableDisableAccessPointsDisableAllSpritesDisableCSharpExceptionDisableCoppaComplianceInDelayDisableHeroHighlightDisableInputDetectionDisableKeywordDisableLODDisableMultiRegionAccessPointsDisableMultiRegionAccessPoints parameter must be set for endpoint resolutionDisablePlayStoreKidsCom`
  - `RequestIDRequestInTheFutureRequestLatestVersionRequestLimitExceededRequestPackageVersionImplOperation ESteps.FailedRequestProcessPssSampleRequestRemotePackageVersionOperationRequestThrottledRequestThrottledExceptionRequestTimeRequestTimeTooSkewedRequestTimeoutRequestTimeoutExceptionRequestUrlCountRe`
  - `VersionPackageHashCalculator`
  - `GetBuildinPackageHashFilePath`
- `EVerifyResult`: 1 سلسلة
  - `EVerifyResult`
- `GetBuildinPackageHashFilePath`: 1 سلسلة
  - `GetBuildinPackageHashFilePath`
- `debuggable`: 0 سلسلة

## ٨) هل ملف `.hash` قابل لإعادة الحساب؟

- `DefaultPackage_26.12.23.3.hash` = `d3829478` · crc32 للمانيفست = `789482d3` · متطابق: لا

## ٩) محتوى `data.unity3d` وإعدادات YooAsset

- المُدخل: `assets/bin/Data/data.unity3d` · 1,488,517 بايت · مشفّر: لا
- روابط http داخل الحزمة: 5
  - `http://chilliant.blogspot.com.au/2012/08/srgb-aG`
  - `http://github.com/c2`
  - `http://ocsp.t`
  - `http://www.fatorcaos.com.brPerfect`
  - `https://receive.lbapi`
- UnityFS 8 · ضغط LZ4HC
- نصوص: 10
  - `util.lua` (6211 بايت): `-- Tencent is pleased to support the open source community by making xLua available. -- Copyright (C) 2016 THL A29 Limited, a Tencent company. All rights reserved. -- Licensed un`
  - `profiler.lua` (4487 بايت): `-- Tencent is pleased to support the open source community by making xLua available. -- Copyright (C) 2016 THL A29 Limited, a Tencent company. All rights reserved. -- Licensed un`
  - `ta_public_config` (1747 بايت): `<?xml version="1.0" encoding="utf-8"?> <resources>     <!-- ThinkingAnalytics DisablePresetProperties start -->     <!-- <string-array name="TDDisPresetProperties"> -->        `
  - `Simple_Localize` (9546 بايت): `{     "155":     [         {"Code":"ch", "Content":"取消"},         {"Code":"en", "Content":"Cancel"},         {"Code":"de", "Content":"Abbrechen"},         {"Code":"fr", "Cont`
  - `memory.lua` (948 بايت): `-- Tencent is pleased to support the open source community by making xLua available. -- Copyright (C) 2016 THL A29 Limited, a Tencent company. All rights reserved. -- Licensed un`
  - `protobuf.lua` (12733 بايت): `local c = require "protobuf.c"  local setmetatable = setmetatable local type = type local table = table local assert = assert local pairs = pairs local ipairs = ipairs loca`
  - `tdr.lua` (3280 بايت): `-- Tencent is pleased to support the open source community by making xLua available. -- Copyright (C) 2016 THL A29 Limited, a Tencent company. All rights reserved. -- Licensed un`
  - `LineBreaking Leading Characters` (95 بايت): `﻿([｛〔〈《「『【〘〖〝‘“｟«$—…‥〳〴〵\［（{£¥"々〇＄￥￦ #`
  - `LuaPanda.lua` (154370 بايت): `-- Tencent is pleased to support the open source community by making LuaPanda available. -- Copyright (C) 2019 THL A29 Limited, a Tencent company. All rights reserved. -- License`
  - `LineBreaking Following Characters` (269 بايت): `﻿)]｝〕〉》」』】〙〗〟’”｠»ヽヾーァィゥェォッャュョヮヵヶぁぃぅぇぉっゃゅょゎゕゖㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ々〻‐゠–〜?!‼⁇⁈⁉・、%,.:;。！？］）：；＝}¢°"†‡℃〆％，．`
  - ذكر `OfflinePlayMode` في نصوص الحزمة: 0
  - ذكر `HostPlayMode` في نصوص الحزمة: 0
  - ذكر `StreamingAssets` في نصوص الحزمة: 0
  - ذكر `persistentDataPath` في نصوص الحزمة: 0
  - ذكر `yoo` في نصوص الحزمة: 0
  - ذكر `DefaultPackage` في نصوص الحزمة: 0

## ١٠) مسح نصوص Lua: أي مسار تحميل خارجي؟

- في `base.apk`: 0 حزمة Lua
- في `split_config.arm64_v8a.apk`: 0 حزمة Lua
- في `split_pad_sy.apk`: 92 حزمة Lua
- حزم Lua المقروءة: 92 · وحدات نصية: 4076 · حزم متعذّرة: 0
  - `Initialize`: 23 حزمة
    - firstpkg_lua_scripts.bundle · lua_debug: -- Initialize some things used by decode_scanString
    - firstpkg_lua_scripts_core.bundle · core.framework.frameload.FrameSliceRuntime: local hasInitialized = false
    - firstpkg_lua_scripts_features_activity.bundle · features.activity.views.totalTopUp.TotalTopUpView: self.Spine.SkeletonGraphic:Initialize(true);
  - `Offline`: 8 حزمة
    - firstpkg_lua_scripts_core.bundle · core.framework.mvc.PanelConst: SharkAttackOfflinePopupPanel = {
    - firstpkg_lua_scripts_core.bundle · core.database.DatabaseConst: S2CName.Resource_ResourceTryGetOfflineReport,
    - firstpkg_lua_scripts_features_chat.bundle · features.chat.views.widgets.FriendItem: playerModel:GetIsOnline() and ChatConstants.OnlineStateIcon.Online or ChatConstants.OnlineStateIcon.Offline)
  - `Host`: 11 حزمة
    - firstpkg_lua_scripts_features_activity.bundle · features.activity.views.Tetris.ActTetrisLevelPanel: self._bombMoveImgHost = nil
    - firstpkg_lua_scripts_features_activity.bundle · features.activity.views.ActTreasureGulf.ActTGBoard: ---@field _host TGBoardHost
    - firstpkg_lua_scripts_features_battle.bundle · features.battle.model.unit.CardEnemyModel: self.targetCampType = baseProperty.targetCampType or BattleEnums.TargetCampType.Hostile
  - `Sandbox`: 2 حزمة
    - firstpkg_lua_scripts_features_honorduel.bundle · features.honorDuel.views.HDPlayerInfo: self:updateSandboxModel(player)
    - firstpkg_lua_scripts_proto.bundle · proto.code: [-360] = "Code_League_LeaderNotInSandbox",
  - `Cache`: 42 حزمة
    - firstpkg_lua_scripts.bundle · lua_debug: pathCachePaths = {},
    - firstpkg_lua_scripts_core.bundle · core.framework.frameload.FrameSliceRuntime: FrameSliceBudget.refreshCachedTime()
    - firstpkg_lua_scripts_core.bundle · core.framework.mvc.BaseController: ---@type HandlerCache
  - `Override`: 8 حزمة
    - firstpkg_lua_scripts.bundle · global: ---Overrided by HeartBeatDataManager
    - firstpkg_lua_scripts_core.bundle · core.framework.frameload.FrameSliceRuntime: ---@param taskCostOverride number|nil
    - firstpkg_lua_scripts_core.bundle · core.framework.frameload.FrameSliceVisibility: local _cameraOverride = nil
  - `override`: 9 حزمة
    - firstpkg_lua_scripts_core.bundle · core.framework.loop.LoopHandler: error(string.format("please override function %s:createHandle()", self.__cname))
    - firstpkg_lua_scripts_core.bundle · core.framework.frameload.FrameSliceVisibility: ---解析工作相机：override → CameraController2.mainCamera → Camera.main
    - firstpkg_lua_scripts_features_activity.bundle · features.activity.views.findShark.ActFindSharkGamePanel: ---@override
  - `io.open`: 1 حزمة
    - firstpkg_lua_scripts_features_memory.bundle · features.memory.MemoryInfo: if io and io.open then
  - `System.IO`: 1 حزمة
    - firstpkg_lua_scripts_features_memory.bundle · features.memory.MemoryInfo: content = CS.System.IO.File.ReadAllText("/proc/meminfo")
  - `Application.`: 26 حزمة
    - firstpkg_lua_scripts.bundle · main: if not Application.isEditor() then return end
    - firstpkg_lua_scripts_core.bundle · core.pg.table: if Application.isEditor() then
    - firstpkg_lua_scripts_core.bundle · core.framework.coroutine.coroutine: if not CS.UnityEngine.Application.isEditor then

## ١١) الخلاصة

- هذا الفحص لم يعدّل أي ملف من اللعبة، ولم يفكّ تغليفًا، ولم يوقّع شيئًا.
- النتائج أعلاه هي الحدّ الأقصى لما يمكن قوله من الملفات نفسها.
