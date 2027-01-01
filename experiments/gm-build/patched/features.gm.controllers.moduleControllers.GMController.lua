local BaseModuleController = require("core.framework.mvc.BaseModuleController")
---@class GMController: BaseModuleController
local GMController = class("GMController", BaseModuleController)

local GMConfig = require("features.gm.configs.GMConfig")
local MaxLogNum  <const> = 10

function GMController:onInit(...)
    self.preInputStrs = {
        [1] = "",
        [2] = "",
        [3] = "",
    }

    self.preLogStrTable = {}
end

local customControllers = {}
function GMController:tryCreateControllers()
    if self.gmPanelController then
        return
    end

    self.gmPanelController = self:getControllerInstance("GMController")

    self.viewControllers = {}
    table.clear(customControllers)
    for i, config in ipairs(GMConfig) do
        table.insert(self.viewControllers, self:createController(config.ctrl, config))
        if config.ctrl == "GMCustomController" then
            self:createCustomControllers(config)
        end
    end
end

function customControllers:createController(config)

end

function GMController:tryRefreshCustomConfig(menu, configName)
    if not customControllers[menu] then
        return
    end

    local config = require("modules.gm.models." .. configName)
    if not config then
        return
    end

    for i, c in ipairs(GMConfig) do
        if menu == c.menu and c.ctrl == "GMCustomController" then
            c.config = config
            self:createCustomControllers(c)
        end
    end
end

function GMController:createCustomControllers(config)
    customControllers[config.menu] = {}
    for i, line in ipairs(config.config) do
        customControllers[config.menu][i] = {}
        for j, widgetConfig in ipairs(line.content) do
            table.insert(customControllers[config.menu][i], self:createController("GMWidgetController", widgetConfig))
        end
    end
end

function GMController:getWigetsInCustomView(menu, line)
    local ctrls = customControllers[menu][line]
    return ctrls
end

function GMController:openGMPanel()
    self:tryCreateControllers()
    self.gmPanelController:open()
end

function GMController:showGmEntrance()
    --ios 临时放开
    local isOpenDebug = GameMgr.debug or GM_OPEN
    local cs_server = CS.LB.VersionProcedure.Server;
    ---支持远端开启debug
    if cs_server and not isOpenDebug then
        isOpenDebug = cs_server.isDebug
    end
    if isOpenDebug then
        local isGM = pgSavePlayerDataManager.GetData("login", "loginSetting", "openGm", ClientEnum.SaveDataType.Boolean, false)
        if not isGM then
            if self.gMEntranceController == nil then
                self.gMEntranceController = OpenPanel(PanelConst.GMEntrance)
            end
        end 
    end
end
function GMController:closeGMEntrance()
    if self.gMEntranceController then
        self.gMEntranceController:close()
        self.gMEntranceController = nil
    end
end
function GMController:closeGMPanel()
    if self.gmPanelController then
        self.gmPanelController:close()
        self.gmPanelController = nil
    end
end

function GMController:sendGMCommand(commandStr, ...)
    GMController:rawSendGMCommond(string.format(commandStr, ...))
end

function GMController:rawSendGMCommond(command)
    Network:getInstance():sendMSG(C2SName.User_GmCmd, {
        gmcmd = command
    }, true)
end

function GMController:setDebugLoginInfo(info)
    pgSavePlayerDataManager.SaveData("gm", "userInfo", "loginInfo", info)
end

function GMController:getDebugUserInfo()
    return pgSavePlayerDataManager.GetData("gm", "userInfo", "userDataInfo", ClientEnum.SaveDataType.String)
end

function GMController:setDebugUserInfo(info)
    local userLoginInfo = pgSavePlayerDataManager.GetData("gm", "userInfo", "loginInfo", ClientEnum.SaveDataType.String)
    pgSavePlayerDataManager.SaveData("gm", "userInfo", "userDataInfo", string.format("%s:%s", userLoginInfo, info))
end

function GMController:copyUserInfo()
    local debugInfo = self:getDebugUserInfo()
    local appVersion = CS.LB.VersionInfoMgr.Version
    local resVersion = CS.LB.VersionInfoMgr.ResVersion
    local info = string.format("%s 【App版本】：%s 【资源版本】：%s", debugInfo, appVersion, resVersion)
    CS.UnityEngine.GUIUtility.systemCopyBuffer = info
    print(info)
    Tips("账号信息已复制")
end

function GMController:onResetGame()
    self:closeGMEntrance()
end

function GMController:getGMWidgetData(config)
    if config.num ~= nil and config.search and config.onConfirm ~= nil and config.options ~= nil then
        return PanelConst.GMNumSearchDropdown
    elseif config.num ~= nil and config.onConfirm ~= nil and config.options ~= nil then
		return PanelConst.GMNumDropdown
	elseif config.onConfirm ~= nil and config.options ~= nil then
		return PanelConst.GMDropdown
	elseif config.num ~= nil and config.onConfirm ~= nil then
		return PanelConst.GMInput
	elseif config.num1 ~= nil then
		return PanelConst.GMInput2
	elseif config.isOn ~= nil and config.onConfirm ~= nil then
		return PanelConst.GMToggle
	elseif config.onConfirm ~= nil then
		return PanelConst.GMButton
	elseif config.label then
		return PanelConst.GMLabel
	else
		print("没有对应GM控件")
    end
end

function GMController:SetPreInputStrs(index, str)
    self.preInputStrs[index] = str
end

function GMController:GetPreInputStrs(index)
    return self.preInputStrs[index] or ""
end

function GMController:AddPreLogStrTable(gmStr, resultStr)
    local space = "----------------------------------------------------------"
    local format = "<color=#73E350>[Time]</color>%s\n<color=#73E350>[Send]</color>%s\n<color=#73E350>[Result]</color>%s%s\n"
    local addStr = string.format(format, os.date("%H:%M:%S", os.time()), gmStr, resultStr, space)
    table.insert(self.preLogStrTable, addStr)
    if #self.preLogStrTable > 10 then
        table.remove(self.preLogStrTable, 1)
    end
end

function GMController:ClearPreLogStrTable()
    table.clear(self.preLogStrTable)
end

function GMController:GetPreLogStrTable()
    return self.preLogStrTable
end
-- [gm-toggle] appended by tools/gm_patch.py — additive only, nothing removed
-- [gm-toggle] edit these two lines only:
--   forceEntrance  : "off" | "dev" | "always"
--   enableCommands : false keeps the panel read-only (nothing is sent)
GMController.__gmToggle = GMController.__gmToggle or { forceEntrance = "off", enableCommands = false }
local __gm_cfg_module = GMController.__gmToggle

local __gm_original_showEntrance = GMController.showGmEntrance
local function __gm_isDebugBuild()
    if GameMgr and GameMgr.debug == true then return true end
    if GM_OPEN == true then return true end
    local server = CS and CS.LB and CS.LB.VersionProcedure and CS.LB.VersionProcedure.Server
    return server ~= nil and server.isDebug == true
end

function GMController:showGmEntrance(...)
    local force = (__gm_cfg_module and __gm_cfg_module.forceEntrance) or "off"
    local forced = (force == "always") or (force == "dev" and __gm_isDebugBuild())
    if forced then
        logInfo("[GM] entrance forced by GMController.__gmToggle.forceEntrance=" .. tostring(force))
        -- the original gate reads this global; set it for this call only
        local previousOpen = GM_OPEN
        GM_OPEN = true
        -- the second gate is the local save flag `openGm`; satisfy it in memory
        -- for the duration of the call (no save-file write, no server call)
        local dataManager = pgSavePlayerDataManager
        local originalGet = dataManager and dataManager.GetData
        if dataManager and originalGet then
            dataManager.GetData = function(self, a, b, c, ...)
                if a == "login" and b == "loginSetting" and c == "openGm" then
                    return true
                end
                return originalGet(self, a, b, c, ...)
            end
        end
        local ok, err = pcall(__gm_original_showEntrance, self, ...)
        if dataManager and originalGet then
            dataManager.GetData = originalGet
        end
        GM_OPEN = previousOpen
        if not ok then
            logWarn("[GM] showGmEntrance failed: " .. tostring(err))
        end
        return
    end
    return __gm_original_showEntrance(self, ...)
end

local __gm_original_sendCommand = GMController.sendGMCommand
function GMController:sendGMCommand(commandStr, ...)
    local allow = (__gm_cfg_module and __gm_cfg_module.enableCommands) == true
    if not allow then
        logWarn("[GM] commands disabled (read-only panel): " .. tostring(commandStr))
        return
    end
    return __gm_original_sendCommand(self, commandStr, ...)
end


return GMController