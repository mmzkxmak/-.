# دراسة لوحة GM — أدلة من الكود فقط

> هذا التقرير مولَّد بـ`tools/mnara_gm_study.py`. قراءة وعدّ **فقط**: لا تفعيل ولا تجاوز.
> الملفات النصية الممسوحة: **5,299** · وحدات GM: **31** · إشارات إلى أصناف GM: **344**.

## ١. ملفات GM وموقعها

لا توجد ملفات `.lua` على القرص: كل وحدة هي TextAsset داخل حزمة YooAsset، وتظهر في التصدير كـ`<bundle>/text/<module>__<pathId>.txt`.

| الوحدة | الحزمة | الحجم | الأسطر | دوال | require |
| --- | --- | --- | --- | --- | --- |
| `features.gm.configs.MapDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 57,770 | 1,457 | 72 | 9 |
| `features.gm.configs.GMShortCutsConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 31,825 | 867 | 89 | 1 |
| `features.gm.configs.GMDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 20,697 | 579 | 52 | 1 |
| `features.gm.configs.GMBattleDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 20,281 | 549 | 39 | 2 |
| `features.gm.configs.GMHomeDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 19,653 | 597 | 37 | 3 |
| `features.gm.controllers.viewControllers.widgets.GMCommandView` | `firstpkg_lua_scripts_features_gm.bundle` | 19,028 | 450 | 49 | 1 |
| `features.gm.configs.GMDawnIslandDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 15,970 | 492 | 32 | 10 |
| `features.gm.configs.GMNotificationConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 15,115 | 328 | 14 | 2 |
| `features.gm.configs.DressupGMConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 12,795 | 332 | 18 | 7 |
| `features.gm.configs.GMGuideDataModifyConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 12,011 | 305 | 20 | 0 |
| `features.gm.configs.GMTemplateConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 10,639 | 320 | 23 | 0 |
| `features.gm.controllers.viewControllers.widgets.GMProtoView` | `firstpkg_lua_scripts_features_gm.bundle` | 7,817 | 191 | 24 | 1 |
| `features.gm.configs.GMGardenConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 7,478 | 209 | 18 | 0 |
| `features.gm.controllers.viewControllers.panels.GMPanel` | `firstpkg_lua_scripts_features_gm.bundle` | 7,000 | 208 | 19 | 3 |
| `features.gm.controllers.moduleControllers.GMController` | `firstpkg_lua_scripts_features_gm.bundle` | 6,236 | 193 | 23 | 3 |
| `features.gm.controllers.viewControllers.widgets.GMInput2` | `firstpkg_lua_scripts_features_gm.bundle` | 5,883 | 135 | 18 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMNumSearchDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 5,317 | 153 | 14 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMCustomItem` | `firstpkg_lua_scripts_features_gm.bundle` | 4,651 | 139 | 10 | 9 |
| `features.gm.controllers.viewControllers.widgets.GMLuaConsoleView` | `firstpkg_lua_scripts_features_gm.bundle` | 4,017 | 113 | 15 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMCustomView` | `firstpkg_lua_scripts_features_gm.bundle` | 3,727 | 106 | 9 | 2 |
| `features.gm.controllers.viewControllers.widgets.GMNumDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 3,637 | 108 | 11 | 1 |
| `features.gm.controllers.viewControllers.panels.GMEntrance` | `firstpkg_lua_scripts_features_gm.bundle` | 3,228 | 107 | 14 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMDropdown` | `firstpkg_lua_scripts_features_gm.bundle` | 2,939 | 99 | 11 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMInput` | `firstpkg_lua_scripts_features_gm.bundle` | 2,330 | 81 | 8 | 1 |
| `features.gm.controllers.viewControllers.widgets.GmTab` | `firstpkg_lua_scripts_features_gm.bundle` | 2,249 | 89 | 12 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMToggle` | `firstpkg_lua_scripts_features_gm.bundle` | 2,048 | 73 | 10 | 1 |
| `features.gm.configs.GMConfig` | `firstpkg_lua_scripts_features_gm.bundle` | 1,927 | 71 | 0 | 0 |
| `features.gm.controllers.viewControllers.widgets.GMButton` | `firstpkg_lua_scripts_features_gm.bundle` | 1,420 | 56 | 7 | 1 |
| `features.gm.controllers.viewControllers.widgets.GMLabel` | `firstpkg_lua_scripts_features_gm.bundle` | 1,174 | 51 | 7 | 1 |
| `features.gm.controllers.moduleControllers.GMCustomController` | `firstpkg_lua_scripts_features_gm.bundle` | 1,004 | 36 | 4 | 0 |
| `features.gm.DatabaseGM` | `firstpkg_lua_scripts_features_gm.bundle` | 681 | 23 | 2 | 1 |

## ٢. من يستدعي من (داخل GM وخارجها)

| الصنف | إشارات كلية | من خارج GM |
| --- | --- | --- |
| `GMController` | 185 | 12 |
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
| `features.login.moduleControllers.LoginLogic` | 81 | `self:logInfo("[doDiffLogin] is debugMode: " .. tostring(GameMgr.debug) .. ", isDebug: " .. tostring(cs_server.isDebug) .. ", IOS review: " .. tostring` |
| `features.login.moduleControllers.LoginLogic` | 83 | `if GameMgr.debug or cs_server.isDebug then` |
| `features.login.moduleControllers.LoginLogic` | 107 | `local server = { id = 0, tag = "None", ip = "", port = 0, server_notices = {}, isDebug = false, server_code = 0 }` |
| `features.login.moduleControllers.LoginLogic` | 118 | `server.isDebug = remoteServer.isDebug` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 51 | `self.gm = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 61 | `--面板仅 isDebug 模式可见，打开即按存档覆盖当前级别（value 相等不触发 onValueChanged，显式应用一次）` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 88 | `ModuleControllerCenter.NoviceGuideController:switchOpen(isOn)` |
| `features.login.viewControllers.panels.DebugLoginPanel` | 359 | `pgSavePlayerDataManager.SaveData("login", "loginSetting", "openGm", self.gm)` |
| `features.playerinfo.PlayerInfoModel` | 34 | `---@field signature string` |
| `features.playerinfo.PlayerInfoModel` | 76 | `self.signature = ""` |
| `features.playerinfo.PlayerInfoModel` | 366 | `function PlayerInfoModel:GetSignature()` |
| `features.playerinfo.PlayerInfoModel` | 367 | `return self.signature` |
| `proto.Enums` | 2372 | `ItemType_Signature = 31,` |
| `proto.Enums` | 2423 | `[31] = "ItemType_Signature",` |
| `proto.Enums` | 5234 | `TeamSkillType_Signature = 2,` |
| `proto.Enums` | 5238 | `[2] = "TeamSkillType_Signature",` |

## ٥. مواضع القرار مع سياقها (كود حقيقي)

**`features.chat.ChatController` — السطر 1810**

```lua
        return
    end
    local channel = messageInfo.channel
    if channel == Enums.Chat.ChatChannel.ChatChannel_GmService then
        channel = Enums.Chat.ChatChannel.ChatChannel_Person --客服频道视为私聊频道
    end
    local roomId = messageInfo.chatRoomId
    local roomModel = self:GetChatRoomModelByChannelAndRoomId(channel, roomId)
```

**`features.chat.DatabaseChat` — السطر 42**

```lua
---@field luid           number               联盟uid
---@field officer        ChatOfficerInfo[]    官职 (需求要求征服者优先级显示高于总统)
---@field serverId       number               玩家所属区服
---@field isGmService    boolean              是否Gm客服
---@field isOwnDress     boolean              是否拥有指定装扮

--聊天室
---@class ChatRoomInfo
```

**`features.chat.DatabaseChat` — السطر 1002**

```lua
            logWarnF("onGetAllChatRoomIds invalid chatRoomInfo: %s", tostring(chatRoomInfo))
        else
            local channel = chatRoomInfo.channel
            if channel == Enums.Chat.ChatChannel.ChatChannel_GmService then
                channel = Enums.Chat.ChatChannel.ChatChannel_Person --客服频道视为私聊频道
            end
            local roomId = chatRoomInfo.chatRoomId
            if channel == nil or roomId == nil then
```

**`features.chat.DatabaseChat` — السطر 1234**

```lua
    local infos = rspData and rspData.infos or {}
    for _,chatRoomInfo in ipairs(infos or {}) do
        local channel = chatRoomInfo.channel
        if channel == Enums.Chat.ChatChannel.ChatChannel_GmService then
            channel = Enums.Chat.ChatChannel.ChatChannel_Person --客服频道视为私聊频道
        end
        --详情推送可能早于全量房间推送到达（登录/重连竞态）：频道表/房间条目不存在时先创建，避免裸链式访问
        if not self._data.ChatRoomInfoListByChannel[channel] then
```

**`features.chat.DatabaseChat` — السطر 1297**

```lua
    if channel == 0 or chatRoomId == 0 then
        return
    end
    if channel == Enums.Chat.ChatChannel.ChatChannel_GmService then
        channel = Enums.Chat.ChatChannel.ChatChannel_Person --客服频道视为私聊频道
    end
    if (not DatabaseCenter.personal:isSelfPlayer(data.sender.puid)) and data.isSelfVisible then
        return
```

**`features.chat.DatabaseChat` — السطر 1321**

```lua
        --receiver 仅两人私聊有效（私聊消息必然一方是自己），客服房间按频道直接判定
        local senderPuid = data.sender.puid or 0
        local receiverPuid = data.receiver and data.receiver.puid or 0
        local isGmService = data.channel == Enums.Chat.ChatChannel.ChatChannel_GmService
        local isPrivate = isGmService or (senderPuid ~= 0 and receiverPuid ~= 0
                and (DatabaseCenter.personal:isSelfPlayer(senderPuid)
                        ~= DatabaseCenter.personal:isSelfPlayer(receiverPuid)))
        roomInfo={}
```

**`features.gm.configs.GMDataModifyConfig` — السطر 21**

```lua
                listeners = {},
                num = 10,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("addallitem %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 52**

```lua
                    return string.format("[%s]%s", config.id, config.name)
                end,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("additem %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 83**

```lua
                    return string.format("[%s]%s", config.id, config.name)
                end,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("addItem %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 116**

```lua
                    return string.format("[%s]%s", config.id, config.name)
                end,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("createequip %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 127**

```lua
            {
                label = "一键装备超神",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("superequip")
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 150**

```lua
                num = 10,
                onConfirm = function(num)
                    DatabaseCenter.home:gmPreSetAllBuildingLvInfo(num)
                    ModuleControllerCenter.GMController:sendGMCommand("superBuilding %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 189**

```lua
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:closeGMPanel()
                    DatabaseCenter.home:setBuildingLvInfo(config.id, num)
                    ModuleControllerCenter.GMController:sendGMCommand("setBuildingLv %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 202**

```lua
                num = 10,
                onConfirm = function(num)
                    DatabaseCenter.home:clearAllFurnitureLvInfo()
                    ModuleControllerCenter.GMController:sendGMCommand("setAllFurnitureLevel %s", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 219**

```lua
                    if num1 and num1 ~= nil then
                        local group = string.split(num1, ";")
                        DatabaseCenter.home:clearFurnitureLvInfo(tonumber(group[1]),tonumber(group[2]))
                        ModuleControllerCenter.GMController:sendGMCommand("setFurnitureLevel %s %s %s", group[1], group[2], num2)
                    end
                end
            }
        }
```

**`features.gm.configs.GMDataModifyConfig` — السطر 261**

```lua
                    return string.format("%s %s", config.id, config.name)
                end,
                onConfirm = function(config)
                    ModuleControllerCenter.GMController:sendGMCommand("createHero %d", config.id)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 291**

```lua
                    return string.format("%s", config.name)
                end,
                onConfirm = function(config)
                    ModuleControllerCenter.GMController:sendGMCommand("superHero %d", config.id)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 322**

```lua
                end,
                num = 10,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("setHeroLv %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 353**

```lua
                end,
                num = 10,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("setHeroStarLv %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 392**

```lua
                    return string.format("[%s]%s", config.id, config.name)
                end,
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow %d %d", config.id, num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 414**

```lua
            {
                label = "开启区域解锁（设置chapter到3）",
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("jumpchapter 3")
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 428**

```lua
                onConfirm = function(num)
                    if num <= 2 then
                        --关卡数小于2的时候，默认为0 0，因为设计问题不存在第一关
                        ModuleControllerCenter.GMController:sendGMCommand("setcardprogress 0 0")
                    else
                        ModuleControllerCenter.GMController:sendGMCommand("setcardprogress %d 1", num - 1)
                    end
                end
```

**`features.gm.configs.GMDataModifyConfig` — السطر 443**

```lua
                label = "设置解锁区域",
                num = 0,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("setblock %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 476**

```lua
                            local previousMaxProgress = #cfgProgress
                            local code = "setcardprogress " .. tostring(previousLevel) .. " " .. tostring(previousMaxProgress)
                            logWarnF("[GM] 区域解锁关卡快捷debug: " .. tostring(code))
                            ModuleControllerCenter.GMController:sendGMCommand(code)
                        end

                        --下一个关卡
                        if Input.GetKeyDown(KeyCode.I) then
```

**`features.gm.configs.GMDataModifyConfig` — السطر 483**

```lua
                        if Input.GetKeyDown(KeyCode.I) then
                            local code = "setcardprogress " .. tostring(lastPassedLevel + 1) .. " " .. tostring(#(pg.loadConfig("HomeHeroMapConfig")[lastPassedLevel + 1].items))
                            logWarnF("[GM] 区域解锁关卡快捷debug: " .. tostring(code))
                            ModuleControllerCenter.GMController:sendGMCommand(code)
                        end
                    end)

                    Tips("已开启区域解锁关卡快捷debug")
```

**`features.gm.configs.GMDataModifyConfig` — السطر 509**

```lua
                label = "迁服(迁完需重登)",
                num = 1,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("createInServer %d", num)
                end
            },
        },
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 521**

```lua
                label = "成为官员，默认为总统",
                num = 1,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st setcfg %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDataModifyConfig` — السطر 567**

```lua
                label = "n个机器人登陆活跃",
                num = 50,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("randomLeagueExecCmd %d login", num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 9**

```lua
            {
                label = "加入荧光海园+添加仓库资源",
                onConfirm = function()
                    --ModuleControllerCenter.GMController:sendGMCommand("gmInitDawnIsland ")
                    ModuleControllerCenter.GMController:sendGMCommand("gmAddDawnWarehouse")
                end
            },
        }
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 54**

```lua
            {
                label = "一键解锁所有地块",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("gmUnlockAllDawnLands")
                end
            },
        }
    },
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 82**

```lua
                listeners = {},
                num = 10,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("gmUnlockDawnPos " .. num)
                end
            }
        }
    },
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 96**

```lua
                listeners = {},
                num = 10,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("gmUnlockDawnBlock %d", num)
                    --ModuleControllerCenter.GMController:sendGMCommand("gmUnlockDawnBlock " .. tostring(num))
                end
            }
        }
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 111**

```lua
                listeners = {},
                num = 10,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("gmSwitchRoom %d", num)
                    --ModuleControllerCenter.GMController:sendGMCommand("gmUnlockDawnBlock " .. tostring(num))
                end
            }
        }
```

**`features.gm.configs.GMDawnIslandDataModifyConfig` — السطر 134**

```lua
                listeners = {},
                num = 1,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("gmSetWeather %d", num)
                end
            },
        }
    },
```

**`features.gm.configs.GMGardenConfig` — السطر 199**

```lua
                label = "删除场上所有植物",
                listeners = {},
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("gmClearGarden")
                end
            },
        }
    },
```

**`features.gm.configs.GMGuideDataModifyConfig` — السطر 249**

```lua
            {
                label = "保留引导的家园超神",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("buildingmax")
                end
            }
        }
    },
```

**`features.gm.configs.GMHomeDataModifyConfig` — السطر 92**

```lua
                onConfirm = function()
                    local list = ModuleControllerCenter.CitizenModuleController:getGMAddCitizenData()
                    for _, v in ipairs(list) do
                        ModuleControllerCenter.GMController:sendGMCommand("addCitizen %d",v)
                        ModuleControllerCenter.CitizenModuleController:getCitizenLocalDataModel():addCitizenStates(v)
                    end
                end
            },
```

**`features.gm.configs.GMHomeDataModifyConfig` — السطر 488**

```lua
    --                return string.format("[%s]%s", config.id, config.name)
    --            end,
    --            onConfirm = function(config, num)
    --                ModuleControllerCenter.GMController:sendGMCommand("addItem %d %d", config.id, num)
    --            end
    --        },
    --    }
    --},
```

**`features.gm.configs.GMHomeDataModifyConfig` — السطر 504**

```lua
    --            onConfirm = function(config)
    --                for _, v in pairs(pg.load("configs").load("CollectionsItemConfig")) do
    --                    if v.quality == 4 then
    --                        ModuleControllerCenter.GMController:sendGMCommand("addItem %d %d", v.item_id, 1)
    --                    end
    --                end
    --            end
    --        },
```

**`features.gm.configs.GMShortCutsConfig` — السطر 14**

```lua
                label = "货币超神",
                onConfirm = function(module)
                    for _, v in pairs(pg.load("configs").load("CurrencyConfig")) do
                        ModuleControllerCenter.GMController:sendGMCommand("addItem %d %d", v.id, 99999999)
                    end
                    Tips("资源超神成功")
                end
            },
```

**`features.gm.configs.GMShortCutsConfig` — السطر 22**

```lua
            {
                label = "宝石超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("additem 30000 10000000")
                end
            },
            {
                label = "资源超神",
```

**`features.gm.configs.GMShortCutsConfig` — السطر 28**

```lua
            {
                label = "资源超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("addallcurrency 1000000000")
                end
            },
            {
                label = "家园超神",
```

**`features.gm.configs.GMShortCutsConfig` — السطر 34**

```lua
            {
                label = "家园超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("buildingmax")
                    --完成全部新手引导
                    ModuleControllerCenter.NoviceGuideController:finishAllSequenceGuide()
                    ModuleControllerCenter.NoviceGuideController:finishAllParallelGuide()
                    if ModuleControllerCenter.NoviceGuideController:isOpen() then
```

**`features.gm.configs.GMShortCutsConfig` — السطر 47**

```lua
            {
                label = "科技超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("supremeResearch")
                    Tips("需要重启一下游戏")
                end
            }
        }
```

**`features.gm.configs.GMShortCutsConfig` — السطر 60**

```lua
            {
                label = "解锁所有船队",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("unlockallfightqueue")
                end
            },
            {
                label = "士兵超神",
```

**`features.gm.configs.GMShortCutsConfig` — السطر 66**

```lua
            {
                label = "士兵超神",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("addallsoldiercnt 999999")
                end
            },
            {
            label = "成为盟主",
```

**`features.gm.configs.GMShortCutsConfig` — السطر 72**

```lua
            {
            label = "成为盟主",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("setleader")
                end
            },
            {
            label = "成为国王",
```

**`features.gm.configs.GMShortCutsConfig` — السطر 78**

```lua
            {
            label = "成为国王",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("st setcfg 1")
                end
            },
        }
    },
```

**`features.gm.configs.GMShortCutsConfig` — السطر 90**

```lua
            {
                label = "清空资源",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("clearcurrency")
                    Tips("清空货币成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 97**

```lua
            {
                label = "清空背包",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("clearconsumable")
                    Tips("清空背包道具成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 104**

```lua
            {
                label = "清空英雄",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("clearallhero")
                    Tips("清空英雄成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 111**

```lua
            {
                label = "清空士兵",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("clearSoldier")
                    Tips("清空成功")
                end
            }
        }
```

**`features.gm.configs.GMShortCutsConfig` — السطر 124**

```lua
            {
                label = "1K美刀",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("additem 38888 100000")
                    Tips("添加1K美刀成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 131**

```lua
            {
                label = "1M美刀",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("additem 38888 100000000")
                    Tips("添加1M美刀成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 138**

```lua
            {
                label = "预制号",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("buildingmax slg;setsingleresearchlv 16107 1;setsingleresearchlv 16120 1;addallsoldiercnt 10000;superHero 22201;superHero 22102;additem 30000 999999;additem 34303 999;setBuildingLv 15101 15")
                    Tips("重启下游戏")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 145**

```lua
            {
                label = "20倍移速",
                onConfirm = function(module)
                ModuleControllerCenter.GMController:sendGMCommand("reviseBuff 2036 200000")
                end
            }
        }
    },
```

**`features.gm.configs.GMShortCutsConfig` — السطر 157**

```lua
            {
                label = "打印buff",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("overviewbuff")
                    Tips("查看右侧协议→User.GmCmdS2C")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 164**

```lua
            {
                label = "重置BUFF",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("resumebuff")
                    Tips("重置BUFF成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 171**

```lua
            {
                label = "战斗buff超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("revisebuff 2001 100000;revisebuff 2002 100000;revisebuff 2003 100000;revisebuff 2004 100000")
                    Tips("重置BUFF成功")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 178**

```lua
            {
                label = "全服迁城到禁区",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("randomexeccmd 300 st moveCityAroundPos 497 497")
                    Tips("全服300人传送到禁区了")
                end
            },
        }
```

**`features.gm.configs.GMShortCutsConfig` — السطر 233**

```lua
            {
                label = "模拟经营建筑超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("buildingmax simulate")
                    Tips("需要重启一下游戏")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 240**

```lua
            {
                label = "SLG建筑超神",
                onConfirm = function(module)
                    ModuleControllerCenter.GMController:sendGMCommand("buildingmax slg")
                    Tips("需要重启一下游戏")
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 263**

```lua
            {
                label = "开启所有美食节活动",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62036 7 1 1 1")
                    ModuleControllerCenter.GMController:sendGMCommand("timeadd 1d")
                    LoopManager.addTimeDelay(function()
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62037 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62038 7 0 0 1")
```

**`features.gm.configs.GMShortCutsConfig` — السطر 268**

```lua
                    LoopManager.addTimeDelay(function()
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62037 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62038 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62039 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62040 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62041 7 0 0 1")
                        ModuleControllerCenter.GMController:sendGMCommand("ac gmopenactnow 62042 2 7 0 1")
                    end, 6)
```

**`features.gm.configs.GMShortCutsConfig` — السطر 280**

```lua
                onConfirm = function()
                    local cfg = pg.loadConfig("JigsawQuestConfig")[1]
                    for i, v in pairs(cfg.items) do
                        ModuleControllerCenter.GMController:sendGMCommand("reportQuest %s 0 100000000", v.task_type)
                    end
                end
            },
            {
```

**`features.gm.configs.GMShortCutsConfig` — السطر 289**

```lua
                onConfirm = function()
                    local cfg = pg.loadConfig("FesJigsawQuestConfig")[62073]
                    for i, v in pairs(cfg.items) do
                        ModuleControllerCenter.GMController:sendGMCommand("reportQuest %s 0 100000000", v.task_type)
                    end
                end
            },
        }
```

**`features.gm.configs.GMShortCutsConfig` — السطر 539**

```lua
            {
                label = "重置账号",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("resetMe")
                    Tips("重置账号成功，请重新登录游戏")
                end
            },
            {
```

**`features.gm.configs.GMTemplateConfig` — السطر 85**

```lua
            {
                label = "发送指令",
                onConfirm = function()
                    --ModuleControllerCenter.GMController:sendGMCommand("help")
                    Tips("可以调用  ModuleControllerCenter.GMController:sendGMCommand('xxx')")
                end
            },
        }
```

**`features.gm.configs.GMTemplateConfig` — السطر 127**

```lua
                label = "加全部资源",
                num = 99999999, -- 默认数量
                onConfirm = function(num)
                    --ModuleControllerCenter.GMController:sendGMCommand("addallcurrency %d", num)
                    Tips("可以调用  ModuleControllerCenter.GMController:sendGMCommand('xxx')")
                end
            },
        }
```

**`features.gm.configs.GMTemplateConfig` — السطر 194**

```lua
                format = function(config) return string.format("%d %s", config.id, pg.getLocalizeString(config.name)) end,
                -- 点击确认按钮
                onConfirm = function(config)
                    ModuleControllerCenter.GMController:sendGMCommand("addHero %d", config.id)
                end
            },
        }
    },
```

**`features.gm.configs.GMTemplateConfig` — السطر 234**

```lua
                format = function(config) return string.format("%s %s", config.id, config.name) end,
                -- 点击确认按钮
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("additem %d %d", config.id, num)
                end
            },
        }
    },
```

**`features.gm.configs.GMTemplateConfig` — السطر 275**

```lua
                format = function(config) return string.format("%s %s", config.id, config.name) end,
                -- 点击确认按钮
                onConfirm = function(config, num)
                    ModuleControllerCenter.GMController:sendGMCommand("additem %d %d", config.id, num)
                end
            },
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 326**

```lua
                label = "重置城池",
                num = 10082,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st resetcastle %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 339**

```lua
                label = "设置城池npc数量为1",
                num = 10082,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st setLeftNPCCount %d 1", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 365**

```lua
            {
                label = "重置联盟宣战次数",
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st setDeclareCount  0")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 377**

```lua
                label = "占领某个城池",
                num = 10082,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st capturecastle %s", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 413**

```lua
                        cmd = string.format("%s %s", cmd, num2)
                        saveBrawlOtherPlayerIds(num2)
                    end
                    ModuleControllerCenter.GMController:sendGMCommand(cmd)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 424**

```lua
            {
                label = "删除乱斗战场",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("removeBrawlWar")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 465**

```lua
                        -- 同一 type 可能有多条配置，只发一次
                        if item_id and item_id > 0 and not addedTypes[item_id] then
                            addedTypes[item_id] = true
                            ModuleControllerCenter.GMController:sendGMCommand("gmBattleFieldAddItem %d %d %d", uid, item_id, count)
                        end
                    end
                end
            }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 549**

```lua
            {
                label = "开启旋涡活动",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("ac gmOpenByTime 62030 1036 0 1036")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 607**

```lua

                    local offset = targetTime - currentTime - 10
                    -- 执行时间跳转
                    ModuleControllerCenter.GMController:sendGMCommand("timeadd %ds", offset)
                    Tips(string.format("已跳到%s时间", stageName))
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 650**

```lua
                    end

                    local offset = targetTime - currentTime
                    ModuleControllerCenter.GMController:sendGMCommand("timeadd %ds", offset)
                    Tips(string.format("已跳到%s结束前11秒", stageName))
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 685**

```lua

                    local offset = targetTime - currentTime
                    -- 执行时间跳转
                    ModuleControllerCenter.GMController:sendGMCommand("timeadd %ds", offset)
                    Tips(string.format("已跳转到超级矿刷新前12秒"))
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 699**

```lua
                num1 = 2,
                num2 = 10,
                onConfirm = function(num1, num2)
                    ModuleControllerCenter.GMController:sendGMCommand("st vortexAddBuff %d %d", num1, num2)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 719**

```lua
                label = "设置要塞活跃人数",
                num = 1,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st setFortressApplyNum %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 731**

```lua
                label = "机器人入盟",
                num = 30,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("learobotjoin %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 747**

```lua
                    local cityPos = DatabaseCenter.World:getPlayerCityPos()
                    local x = cityPos.x + 2
                    local y = cityPos.y
                    ModuleControllerCenter.GMController:sendGMCommand("st refreshboss %d %d %d %d", x, y, num1, num2)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 799**

```lua
                label = "修改部队移速",
                num = 2000,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("reviseBuff 2036 %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 864**

```lua
                num1 = 3000,
                num2 = 101,
                onConfirm = function(num1, num2)
                    ModuleControllerCenter.GMController:sendGMCommand("randomexeccmd %d randommarch %d 15 1 1", num1, num2)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 919**

```lua
                label = "添加野怪奖励",
                num1 = 20,
                onConfirm = function(num1)
                    ModuleControllerCenter.GMController:sendGMCommand("addMonsterRewards %d", num1)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1018**

```lua
                    local MapUtils = require("features.map.MapUtils")
                    local pos = MapUtils.tileId2Pos(num2)
                    if targetServerId ~= DatabaseCenter.World:getPlayerCityServer() then
                        ModuleControllerCenter.GMController:sendGMCommand("setCrossSvr %d", targetServerId)

                        ModuleControllerCenter.MapController:sendCrossSeverEnter(targetServerId, pos)

                        ModuleControllerCenter.MapController:enter(
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1053**

```lua
            {
                label = "开启跨服王战活动",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("ac gmOpenByTime 62122 1134 0 1134")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1071**

```lua
                        return
                    end
                    saveCrossKingWarMatchServerIds(num1, num2)
                    ModuleControllerCenter.GMController:sendGMCommand("setCrossKingWarMatch %d %d", num1, num2)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1098**

```lua
                        Tips("王战已开始或距开战不足20秒")
                        return
                    end
                    ModuleControllerCenter.GMController:sendGMCommand("timeadd %ds", offset)
                    Tips("已跳到王战开始前20秒")
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1110**

```lua
            {
                label = "成为至高总统",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("setSupremePresident")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1135**

```lua
                        Tips("请输入uid")
                        return
                    end
                    ModuleControllerCenter.GMController:sendGMCommand("createOwWar %d ", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1146**

```lua
            {
                label = "销毁绿洲房间",
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("removeOwWar")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1168**

```lua
            {
                label = "创建绿洲采集点",
                onConfirm = function(num1, num2)
                    ModuleControllerCenter.GMController:sendGMCommand("ow createCollect")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1326**

```lua
                onConfirm = function(num)
                    local serverId = DatabaseCenter.personal:getServerId()

                    ModuleControllerCenter.GMController:sendGMCommand("randomLeagueExecCmd 51 enterOwWar", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1361**

```lua
                    local targetTime = battleStartTime + collectTime - 10
                    local offset = targetTime - currentTime

                    ModuleControllerCenter.GMController:sendGMCommand("timeadd %ds", offset)
                    Tips(string.format("已跳到第%d波采集点前10秒", num))
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1374**

```lua
                label = "奇观捐献n个金条",
                num = 1,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st addwonderscore %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1385**

```lua
            {
                label = "刷新打捞",
                onConfirm = function()
                    ModuleControllerCenter.GMController:sendGMCommand("tryrefreshsalvage")
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1406**

```lua
                label = "清除全部奇观技能CD",
                onConfirm = function()
                    for _, v in pairs(pg.loadConfig("WonderfulSkillConfig")) do
                        ModuleControllerCenter.GMController:sendGMCommand("clearWonderCd %d", v.id)
                    end
                end
            }
        }
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1419**

```lua
                label = "设置破坏值",
                num = 10000,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("reviseBuff 2039 %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1431**

```lua
                label = "设置奇观破坏值",
                num = 0,
                onConfirm = function(num)
                    ModuleControllerCenter.GMController:sendGMCommand("st gmSetWonderDestory %d", num)
                end
            }
        }
    },
```

**`features.gm.configs.MapDataModifyConfig` — السطر 1444**

```lua
                num1 = 1,
                num2 = 1,
                onConfirm = function(num1, num2)
                    ModuleControllerCenter.GMController:sendGMCommand("randomLeagueExecCmd %d st moveCityAroundPos %d %d", 50, num1, num2)
                end
            }
        }
    },
```

**`features.gm.controllers.moduleControllers.GMController` — السطر 78**

```lua
    self.gmPanelController:open()
end

function GMController:showGmEntrance()
    --ios 临时放开
    local isOpenDebug = GameMgr.debug or GM_OPEN
    local cs_server = CS.LB.VersionProcedure.Server;
    ---支持远端开启debug
```

**`features.gm.controllers.moduleControllers.GMController` — السطر 83**

```lua
    local isOpenDebug = GameMgr.debug or GM_OPEN
    local cs_server = CS.LB.VersionProcedure.Server;
    ---支持远端开启debug
    if cs_server and not isOpenDebug then
        isOpenDebug = cs_server.isDebug
    end
    if isOpenDebug then
        local isGM = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)
```

**`features.gm.controllers.moduleControllers.GMController` — السطر 108**

```lua
    end
end

function GMController:sendGMCommand(commandStr, ...)
    GMController:rawSendGMCommond(string.format(commandStr, ...))
end

function GMController:rawSendGMCommond(command)
```

**`features.gm.controllers.viewControllers.widgets.GMCommandView` — السطر 90**

```lua

function GMCommandView:clickSend(index)
   local gmStr = self.inputFields["cmd"..index].text
   ModuleControllerCenter.GMController:sendGMCommand(gmStr)
end

--endregion
--region 回调方法
```

**`features.gm.controllers.viewControllers.widgets.GMCommandView` — السطر 184**

```lua
function GMCommandView:onClickBtn_SetTime()
	pgAudioManager.playSFX(AudioEnums.sfx_click)
    local timeTable = os.date("!*t", time.server())
    ModuleControllerCenter.GMController:sendGMCommand(string.format("timeset %s-%s-%s 23:59:50", timeTable.year, timeTable.month, timeTable.day))
end

function GMCommandView:onCMD1InputSubmit(value)
end
```

**`features.login.moduleControllers.LoginLogic` — السطر 81**

```lua
    local cs_server = CS.LB.VersionProcedure.Server
    local versionInfoMgr = CS.LB.VersionInfoMgr
    ---或者是远端开启的debug
    self:logInfo("[doDiffLogin] is debugMode: " .. tostring(GameMgr.debug) .. ", isDebug: " .. tostring(cs_server.isDebug) .. ", IOS review: " .. tostring(SdkHelper.IsIOSReview()))
    self:logInfo("[doDiffLogin] Version: " .. tostring(versionInfoMgr.Version) .. ", ResVersion: " .. tostring(versionInfoMgr.ResVersion))
    if GameMgr.debug or cs_server.isDebug then
        LoginTool.ShowLoginPanel(ModuleControllerCenter.LoginController:getDebugLoginInfo(), versionInfoMgr.Version, versionInfoMgr.ResVersion)
        if ModuleControllerCenter.LoginController:getIsSwitchPlayer() then
```

**`features.login.viewControllers.panels.DebugLoginPanel` — السطر 51**

```lua
    local defaultLogLevel = Application.isEditor() and 0 or 2
    self.consoleLogLevel = pgSavePlayerDataManager.GetData("login", "loginSetting", "consoleLogLevel", ClientEnum.SaveDataType.Number, defaultLogLevel)
    self.logLevel = pgSavePlayerDataManager.GetData("login", "loginSetting", "logLevel", ClientEnum.SaveDataType.Number, defaultLogLevel)
    self.gm = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false) 
end

function DebugLoginPanel:onOpen()
    if self.isFirstOpen then
```

**`features.login.viewControllers.panels.DebugLoginPanel` — السطر 359**

```lua
function DebugLoginPanel:onTgGmTogValueChg(isOn)
    self.gm = isOn
    GM_OPEN = isOn
    pgSavePlayerDataManager.SaveData("login", "loginSetting", "openGm", self.gm)
end

---当TgGm被点击时
---@return boolean 是否能够切换，如果为false则不会触发onValueChanged逻辑
```

**`features.mapBattle.MapBattleController` — السطر 140**

```lua
            return
        end

        ModuleControllerCenter.GMController:sendGMCommand(buildCmd(opts.roomId))
    else
        self:reqEnterBattleField(opts.battleFieldType)
    end
end
```

**`features.pay.PayController` — السطر 257**

```lua
---@param giftOrder GiftOrder
function PayController:createServerPayOrder()
    if Application.isEditor() then
        ModuleControllerCenter.GMController:sendGMCommand(self.giftOrder:getGmBuyGiftSendData())
        self:reset()
    else
        logInfo("[PayController] createServerPayOrder " .. tostring(self.giftOrder.giftId))
        self:OrderOrderPurcahseState(OrderPurcahseState.CreateOrder)
```

**`features.playerinfo.PlayerInfoModel` — السطر 29**

```lua
---@field leaOfficer number
---@field banner table
-- 社交特有
---@field isGmService boolean
---@field isOnline boolean
---@field lastOnline number
---@field nationId number
---@field vipLevel number
```

**`features.playerinfo.PlayerInfoModel` — السطر 71**

```lua
    self.leaOfficer = 0
    self.banner = {}
    -- 社交特有
    self.isGmService = false
    self.isOnline = false
    self.lastOnline = 0
    self.nationId = 0
    self.vipLevel = 0
```

**`features.playerinfo.PlayerInfoModel` — السطر 98**

```lua
    if not data then
        return
    end
    self.isGmService  = self.isGmService or data.isGmService
    self.gender =data.gender or self.gender or 0
    --在线状态以本次回包为准（显式 false 必须覆盖，否则离线好友无法置灰）
    self.isOnline = data.isOnline == true
    self.nationId = data.nationId or self.nationId or 0
```

**`features.playerinfo.PlayerInfoModel` — السطر 280**

```lua
--endregion

function PlayerInfoModel:GetIsGM()
    return self.isGmService or false
end

function PlayerInfoModel:GetPuid()
    return self.puid
```

**`features.playerinfo.PlayerInfoModel` — السطر 336**

```lua
end

function PlayerInfoModel:GetAvatar()
    if self.isGmService then
        return {
            roleId = 56,
            frameId = 0,
            selfCustomUrl = "",
```

**`features.playerinfo.PlayerInfoModel` — السطر 531**

```lua
end

function PlayerInfoModel:getAvatar()
    if self.isGmService then
        return {
            roleId = 56,
            frameId = 0,
            selfCustomUrl = "",
```

**`features.scene.entity.GuideScene` — السطر 56**

```lua
function GuideScene:OnLoadingComplate()
    self:dispatch(EventConstants.ON_SCENE_ENTER_GUIDE)
    self:dispatch(EventConstants.SCENE_CLOSE_LOADING)
    ModuleControllerCenter.GMController:showGmEntrance()
end

function GuideScene:OnUpdate()
end
```

**`features.scene.entity.HomeScene` — السطر 43**

```lua
    ---场景已经加载完了，进入到了指定场景，可以进行相关业务逻辑
    -- pg.module("weather")
    self:dispatch(EventConstants.MAIN_PANEL_UPDATE_VISIBLE, true)
    ModuleControllerCenter.GMController:showGmEntrance()
    self:OnLoadingComplate()
    ModuleControllerCenter.PayController:initStore()
    print("[HomeScene]-OnEnter")
end
```

**`features.scene.entity.IosTestScene` — السطر 53**

```lua
end

function IosTestScene:OnLoadingComplate()
    ModuleControllerCenter.GMController:showGmEntrance()
end

function IosTestScene:OnUpdate()
end
```

**`proto.Enums` — السطر 1645**

```lua
            ChatChannel_Bulletin = 9,
            ChatChannel_Space = 10,
            ChatChannel_OasisWar = 11,
            ChatChannel_GmService = 12,
            ChatChannel_LeagueBulletin = 13,
            ChatChannel_LeagueMail = 14,
            ChatChannel_TrainDeclare = 15,
            ChatChannel_Brawl = 16,
```

**`proto.Enums` — السطر 1663**

```lua
            [9] = "ChatChannel_Bulletin",
            [10] = "ChatChannel_Space",
            [11] = "ChatChannel_OasisWar",
            [12] = "ChatChannel_GmService",
            [13] = "ChatChannel_LeagueBulletin",
            [14] = "ChatChannel_LeagueMail",
            [15] = "ChatChannel_TrainDeclare",
            [16] = "ChatChannel_Brawl",
```

**`Chat` — السطر 88**

```lua
.PG.Net.Chat.ChatOfficerInfoRofficer
serverId (RserverId 

isGmService (R
isGmService


isOwnDress (R
```

**`Chat` — السطر 635**

```lua

ChatChannel_OasisWar

ChatChannel_GmService


ChatChannel_LeagueBulletin

```


## ٦. كيف تُقرأ هذه الأدلة

1. إن ظهرت إشارات إلى `GMEntrance` من وحدات أخرى ⇒ هناك نقطة دخول معروفة في اللعبة.
2. إن كانت كل الإشارات داخل `features.gm` ⇒ اللوحة لا تُفتح من مسار عادي، وأقوى الاحتمالات بوابة تنشيط أو أمر من الخادم.
3. سطور البوابات أعلاه هي المكان الذي يجب قراءته قبل أي قرار — لا قبل ذلك.

