return
{
    -- [gm-toggle] independent switch, added by tools/gm_patch.py
    forceEntrance = "off",   -- "off" | "dev" | "always"
    enableCommands = false,  -- false keeps the panel read-only

    {
        menu = "GM命令",
        panelType = PanelConst.GMCommandView
    },
    {
        menu = "修改数据",
        panelType = PanelConst.GMCustomView,
        config = import(".GMDataModifyConfig")
    },
    {
        menu = "快捷键", -- 菜单名
        panelType = PanelConst.GMCustomView,
        config = import(".GMShortCutsConfig"), -- 配置名，在同级目录下新建配置
    },
    {
        menu = "家园测试",
        panelType = PanelConst.GMCustomView,
        config = import(".GMHomeDataModifyConfig"),
    },
    {
        menu = "荧光海园测试",
        panelType = PanelConst.GMCustomView,
        config = import(".GMDawnIslandDataModifyConfig"),
    },
    {
        menu = "农场测试",
        panelType = PanelConst.GMCustomView,
        config = import(".GMGardenConfig"),
        hideBG = true,
    },
    {
        menu = "沙盘",
        panelType = PanelConst.GMCustomView,
        config = import(".MapDataModifyConfig")
    },
    {
        menu = "引导",
        panelType = PanelConst.GMCustomView,
        config = import(".GMGuideDataModifyConfig"),
    },
    {
        menu = "战斗",
        panelType = PanelConst.GMCustomView,
        config = import(".GMBattleDataModifyConfig")
    },
    {
        menu = "装扮",
        panelType = PanelConst.GMCustomView,
        config = import(".DressupGMConfig")
    },
    {
        menu = "组件模板",
        panelType = PanelConst.GMCustomView,
        config = import(".GMTemplateConfig")
    },
    {
        menu = "伪造协议",
        panelType = PanelConst.GMProtoView,
    },
    {
        menu = "通知测试",
        panelType = PanelConst.GMCustomView,
        config = import(".GMNotificationConfig"),
    },
    {
        menu = "Lua控制台",
        panelType = PanelConst.GMLuaConsoleView,
    },
}