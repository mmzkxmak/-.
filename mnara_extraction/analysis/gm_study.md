# دراسة لوحة GM — أدلة من الكود فقط

> هذا التقرير مولَّد بـ`tools/mnara_gm_study.py`. قراءة وعدّ **فقط**: لا تفعيل ولا تجاوز.
> الملفات النصية الممسوحة: **5,299** · وحدات GM: **31** · إشارات إلى أصناف GM: **345**.

## ١. ملفات GM وموقعها

لا توجد ملفات `.lua` على القرص: كل وحدة هي TextAsset داخل حزمة YooAsset، وتظهر في التصدير كـ`<bundle>/text/<module>__<pathId>.txt`.

| الوحدة | الحزمة | الحجم | الأسطر | دوال | require |
| --- | --- | --- | --- | --- | --- |
| `features.gm.configs.MapDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 57,770 | 1,458 | 72 | 9 |
| `features.gm.configs.GMShortCutsConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 31,825 | 868 | 89 | 1 |
| `features.gm.configs.GMDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 20,697 | 580 | 52 | 1 |
| `features.gm.configs.GMBattleDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 20,281 | 549 | 39 | 2 |
| `features.gm.configs.GMHomeDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 19,653 | 597 | 37 | 3 |
| `features.gm.controllers.viewControllers.widgets.GMCommandView` | `firstpkg_lua_scripts_features_gm.bundle` | 19,028 | 451 | 49 | 1 |
| `features.gm.configs.GMDawnIslandDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 15,970 | 492 | 32 | 10 |
| `features.gm.configs.GMNotificationConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 15,115 | 329 | 14 | 2 |
| `features.gm.configs.DressupGMConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 12,795 | 333 | 18 | 7 |
| `features.gm.configs.GMGuideDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 12,011 | 305 | 20 | 0 |
| `features.gm.configs.GMTemplateConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 10,639 | 320 | 23 | 0 |
| `features.gm.controllers.viewControllers.widgets.GMProtoView` | `firstpkg_lua_scripts_features_gm.bundle` | 7,817 | 192 | 24 | 1 |
| `features.gm.configs.GMGardenConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 7,478 | 209 | 18 | 0 |
| `features.gm.controllers.viewControllers.panels.GMPanel` | `firstpkg_lua_scripts_features_gm.bundle` | 7,000 | 209 | 19 | 3 |
| `features.gm.controllers.moduleControllers.GMController` | `firstpkg_lua_scripts_features_gm.bundle` | 6,236 | 193 | 23 | 3 |
| `features.gm.controllers.viewControllers.widgets.GMInput2` | `firstpkg_lua_scripts_features_gm.bundle` | 5,883 | 136 | 18 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMNumSearchDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 5,317 | 154 | 14 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMCustomItem` | `firstpkg_lua_scripts_features_gm.bundle` | 4,651 | 140 | 10 | 9 |
| `features.gm.controllers.viewControllers.widgets.GMLuaConsoleView` | `firstpkg_lua_scripts_features_gm.bundle` | 4,017 | 114 | 15 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMCustomView` | `firstpkg_lua_scripts_features_gm.bundle` | 3,727 | 107 | 9 | 2 |
| `features.gm.controllers.viewControllers.widgets.GMNumDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 3,637 | 109 | 11 | 1 |
| `features.gm.controllers.viewControllers.panels.GMEntrance` | `firstpkg_lua_scripts_features_gm.bundle` | 3,228 | 108 | 14 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 2,939 | 100 | 11 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMInput` | `firstpkg_lua_scripts_features_gm.bundle` | 2,330 | 82 | 8 | 1 |
| `features.gm.controllers.viewControllers.widgets.GmTab` | `firstpkg_lua_scripts_features_gm.bundle` | 2,249 | 90 | 12 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMToggle` | `firstpkg_lua_scripts_features_gm.bundle` | 2,048 | 74 | 10 | 1 |
| `features.gm.configs.GMConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 1,927 | 71 | 0 | 0 |
| `features.gm.controllers.viewControllers.widgets.GMButton` | `firstpkg_lua_scripts_features_gm.bundle` | 1,420 | 57 | 7 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMLabel` | `firstpkg_lua_scripts_features_gm.bundle` | 1,174 | 52 | 7 | 1 |
| `features.gm.controllers.moduleControllers.GMCustomController` | `firstpkg_lua_scripts_features_gm.bundle` | 1,004 | 36 | 4 | 0 |
| `features.gm.DatabaseGM` | `firstpkg_lua_scripts_features_gm.bundle` | 681 | 23 | 2 | 1 |

## ٢. من يستدعي من (داخل GM وخارجها)

| الصنف | إشارات كلية | من خارج GM |
| --- | --- | --- |
| `GMController` | 186 | 12 |
| `GMCommandView` | 57 | 3 |
| `GMButton` | 33 | 3 |
| `GMPanel` | 32 | 5 |
| `GMEntrance` | 21 | 3 |
| `GMCustomController` | 9 | 0 |
| `DatabaseGM` | 7 | 1 |

### إشارات من خارج GM

| المُستدعي | الهدف | السطر | المقتطف |
| --- | --- | --- | --- |
| `core.database.DatabaseConst` | `DatabaseGM` | 839 | `path = "features.gm.DatabaseGM",` |
| `core.framework.mvc.ModuleControllerConst` | `GMController` | 50 | `ModuleControllerConst.GMController = "features.gm.controllers.moduleControllers.GMController"` |
| `core.framework.mvc.ModuleControllerConst` | `GMController` | 50 | `ModuleControllerConst.GMController = "features.gm.controllers.moduleControllers.GMController"` |
| `core.framework.mvc.ModuleControllerConst` | `GMController` | 167 | `---@field GMController GMController` |
| `core.framework.mvc.ModuleControllerConst` | `GMController` | 167 | `---@field GMController GMController` |
| `core.framework.mvc.PanelConst` | `GMPanel` | 8967 | `GMPanel = {` |
| `core.framework.mvc.PanelConst` | `GMPanel` | 8968 | `panelname = "GMPanel",` |
| `core.framework.mvc.PanelConst` | `GMPanel` | 8969 | `script = "features.gm.controllers.viewControllers.panels.GMPanel",` |
| `core.framework.mvc.PanelConst` | `GMEntrance` | 8974 | `GMEntrance = {` |
| `core.framework.mvc.PanelConst` | `GMEntrance` | 8975 | `panelname = "GMEntrance",` |
| `core.framework.mvc.PanelConst` | `GMEntrance` | 8976 | `script = "features.gm.controllers.viewControllers.panels.GMEntrance",` |
| `core.framework.mvc.PanelConst` | `GMCommandView` | 8982 | `GMCommandView = {` |
| `core.framework.mvc.PanelConst` | `GMCommandView` | 8983 | `panelname = "GMCommandView",` |
| `core.framework.mvc.PanelConst` | `GMCommandView` | 8984 | `script = "features.gm.controllers.viewControllers.widgets.GMCommandView",` |
| `core.framework.mvc.PanelConst` | `GMButton` | 9073 | `GMButton = {` |
| `core.framework.mvc.PanelConst` | `GMButton` | 9074 | `panelname = "GMButton",` |
| `core.framework.mvc.PanelConst` | `GMButton` | 9075 | `script = "features.gm.controllers.viewControllers.widgets.GMButton",` |
| `features.login.viewControllers.panels.DebugLoginPanel` | `GMController` | 266 | `ModuleControllerCenter.GMController:setDebugLoginInfo(string.format("【用户名】：%s【服务器】：%s", uid, server.tag))` |
| `features.login.viewControllers.panels.DebugLoginReviewPanel` | `GMController` | 100 | `ModuleControllerCenter.GMController:setDebugLoginInfo(string.format("【用户名】：%s【服务器】：%s", uid, server.tag))` |
| `features.mapBattle.MapBattleController` | `GMController` | 140 | `ModuleControllerCenter.GMController:sendGMCommand(buildCmd(opts.roomId))` |
| `features.pay.PayController` | `GMController` | 257 | `ModuleControllerCenter.GMController:sendGMCommand(self.giftOrder:getGmBuyGiftSendData())` |
| `features.personalSpace.DatabasePersonal` | `GMController` | 1207 | `ModuleControllerCenter.GMController:setDebugUserInfo(string.format("【UTC】：%s 【区服】：%s【UID】：%s", time.getUTCFormatYMDHMS()` |
| `features.scene.entity.GuideScene` | `GMController` | 56 | `ModuleControllerCenter.GMController:showGmEntrance()` |
| `features.scene.entity.HomeScene` | `GMController` | 43 | `ModuleControllerCenter.GMController:showGmEntrance()` |
| `features.scene.entity.IosTestScene` | `GMController` | 53 | `ModuleControllerCenter.GMController:showGmEntrance()` |
| `features.window.moduleControllers.WindowsController` | `GMPanel` | 154 | `if self:isPanelOpened(PanelConst.GMPanel.panelname) then` |
| `features.window.moduleControllers.WindowsController` | `GMPanel` | 156 | `local gmpanel = self:getPanelCtl(PanelConst.GMPanel)` |

## ٣. سطور تحقّق (بوابات) داخل وحدات GM

| الوحدة | السطر | المقتطف |
| --- | --- | --- |
| `features.gm.configs.GMDawnIslandDataModifyConfig` | 111 | `ModuleControllerCenter.GMController:sendGMCommand("gmSwitchRoom %d", num)` |
| `features.gm.configs.GMNotificationConfig` | 272 | `local switchKey = LocalNoticeConfigHelper.resolveSwitchKey(targetKey)` |
| `features.gm.configs.GMNotificationConfig` | 273 | `local switchText = "非本地通知条目，不受开关控制"` |
| `features.gm.configs.GMNotificationConfig` | 274 | `if switchKey then` |
| `features.gm.configs.GMNotificationConfig` | 275 | `switchText = string.format("%s（%s）", switchKey,` |
| `features.gm.configs.GMNotificationConfig` | 276 | `LocalNoticeConfigHelper.getLocalSwitch(switchKey) and "开" or "关")` |
| `features.gm.configs.GMNotificationConfig` | 295 | `string.format("设置开关：%s", switchText),` |
| `features.gm.configs.MapDataModifyConfig` | 549 | `ModuleControllerCenter.GMController:sendGMCommand("ac gmOpenByTime 62030 1036 0 1036")` |
| `features.gm.configs.MapDataModifyConfig` | 1053 | `ModuleControllerCenter.GMController:sendGMCommand("ac gmOpenByTime 62122 1134 0 1134")` |
| `features.gm.configs.MapDataModifyConfig` | 1244 | `print("[OasisTest] 绿洲之战战果推送完成，胜利=" .. tostring(resultSummary.victory))` |
| `features.gm.configs.MapDataModifyConfig` | 1311 | `print("[OasisTest] 绿洲之战战果推送完成（失败），胜利=" .. tostring(resultSummary.victory))` |
| `features.gm.controllers.moduleControllers.GMController` | 84 | `isOpenDebug = cs_server.isDebug` |
| `features.gm.controllers.moduleControllers.GMController` | 87 | `local isGM = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)` |
| `features.gm.controllers.moduleControllers.GMController` | 88 | `if not isGM then` |

## ٤. بوابات في وحدات تستدعي GM

| الوحدة | السطر | المقتطف |
| --- | --- | --- |
| `core.framework.mvc.PanelConst` | 1687 | `address = "leaguetrainpkg/ui/prefabs/leaguetrainswitchteamtipspanel.prefab",` |
| `core.framework.mvc.PanelConst` | 2239 | `address = "firstpkg/ui/league/prefabs/leaguepermissiontips.prefab",` |
| `core.framework.mvc.PanelConst` | 2245 | `address = "firstpkg/ui/league/prefabs/leaguepermissionoffceritem.prefab",` |
| `core.framework.mvc.PanelConst` | 5003 | `address = "firstpkg/ui/common/prefabs/switchbtn.prefab",` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 46 | `--控制台/文件通道日志级别存档（0=Debug ... 4=Fatal，5=关闭）；面板仅 isDebug 模式可见。` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 51 | `self.gm = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 61 | `--面板仅 isDebug 模式可见，打开即按存档覆盖当前级别（value 相等不触发 onValueChanged，显式应用一次）` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 88 | `ModuleControllerCenter.NoviceGuideController:switchOpen(isOn)` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 359 | `pgSavePlayerDataManager.SaveData("login", "loginSetting", "openGm", self.gm)` |
| `features.mapBattle.MapBattleController` | 2 | `--- @author jinchu` |
| `features.pay.PayController` | 4 | `--	@author     xusheng` |
| `features.scene.entity.GuideScene` | 4 | `--	@author     xusheng` |
| `features.scene.entity.HomeScene` | 4 | `--	@author     xusheng` |
| `features.scene.entity.IosTestScene` | 4 | `--	@author     xusheng` |

## ٥. كيف تُقرأ هذه الأدلة

1. إن ظهرت إشارات إلى `GMEntrance` من وحدات أخرى ⇒ هناك نقطة دخول معروفة في اللعبة.
2. إن كانت كل الإشارات داخل `features.gm` ⇒ اللوحة لا تُفتح من مسار عادي، وأقوى الاحتمالات بوابة تنشيط أو أمر من الخادم.
3. سطور البوابات أعلاه هي المكان الذي يجب قراءته قبل أي قرار — لا قبل ذلك.

