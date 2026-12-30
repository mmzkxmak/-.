# Text assets analysis

- text assets: 5,299 — lua: 4,105 · config: 68 · other: 1,126 · binary: 0
- bytes — lua: 46.1 MiB · config: 15.8 MiB
- functions declared: 73,093
- distinct require targets: 1,767

## Largest Lua modules

| module | bundle | KiB | functions | requires |
| --- | --- | --- | --- | --- |
| `configs.data.BuildingUpgradeConfig` | `firstpkg_lua_configs_data.bundle` | 2892 | 0 | 0 |
| `L10N_pt` | `firstpkg_localization.bundle` | 1130 | 0 | 0 |
| `configs.data.ResearchGroupConfig` | `firstpkg_lua_configs_data.bundle` | 1070 | 0 | 0 |
| `L10N_en` | `firstpkg_localization.bundle` | 1011 | 0 | 0 |
| `features.activity.views.ActTreasureGulf.ActTreasureGulfView` | `firstpkg_lua_scripts_features_activity.bundle` | 229 | 230 | 7 |
| `proto.Enums` | `firstpkg_lua_scripts_proto.bundle` | 216 | 0 | 0 |
| `features.activity.DatabaseActivity` | `firstpkg_lua_scripts_features_activity.bundle` | 201 | 182 | 2 |
| `features.activity.views.Tetris.ActTetrisLevelPanel` | `firstpkg_lua_scripts_features_activity.bundle` | 177 | 175 | 3 |
| `features.dawnIsland.DawnIslandModuleController` | `firstpkg_lua_scripts_features_dawnisland.bundle` | 168 | 226 | 13 |
| `features.activity.ActivityController` | `firstpkg_lua_scripts_features_activity.bundle` | 165 | 360 | 18 |
| `features.home.building.moduleControllers.BuildingModuleController` | `firstpkg_lua_scripts_features_home.bundle` | 163 | 287 | 24 |
| `features.chat.views.widgets.ChatBody` | `firstpkg_lua_scripts_features_chat.bundle` | 162 | 185 | 18 |
| `features.main.viewControllers.widgets.MiddleBottom` | `firstpkg_lua_scripts_features_main.bundle` | 153 | 221 | 16 |
| `features.activity.views.ActPinballMachine.PinballMachineMainView` | `firstpkg_lua_scripts_features_activity.bundle` | 152 | 149 | 14 |
| `features.map.MapController` | `firstpkg_lua_scripts_features_map.bundle` | 152 | 248 | 20 |
| `LuaPanda.lua` | `data.unity3d` | 151 | 175 | 5 |
| `features.activity.views.Halloween.ActHalloweenView` | `firstpkg_lua_scripts_features_activity.bundle` | 148 | 176 | 5 |
| `features.chat.ChatController` | `firstpkg_lua_scripts_features_chat.bundle` | 122 | 198 | 7 |
| `features.home.citizen.moduleController.CitizenModuleController` | `firstpkg_lua_scripts_features_home.bundle` | 121 | 230 | 21 |
| `features.personalSpace.PersonalController` | `firstpkg_lua_scripts_features_personalspace.bundle` | 120 | 225 | 11 |
| `features.dawnIsland.manager.IslandOperationManager` | `firstpkg_lua_scripts_features_dawnisland.bundle` | 118 | 90 | 4 |
| `features.home.roles.manager.CitizenChatBubbleSubMgr` | `firstpkg_lua_scripts_features_home.bundle` | 116 | 108 | 4 |
| `features.home.roles.RoleControllerManager` | `firstpkg_lua_scripts_features_home.bundle` | 109 | 186 | 16 |
| `features.noviceGuide.moduleControllers.NoviceGuideController` | `firstpkg_lua_scripts_features_noviceguide.bundle` | 106 | 166 | 7 |
| `features.map.MapUtils` | `firstpkg_lua_scripts_features_map.bundle` | 105 | 172 | 1 |

## Most required modules

| target | refs |
| --- | --- |
| `core.framework.mvc.BaseWidgetController` | 1293 |
| `core.framework.mvc.BasePopupPanelController` | 684 |
| `features.common.controllers.viewControllers.widgets.ItemCardBase` | 382 |
| `features.map.MapUtils` | 286 |
| `features.playerinfo.views.PlayerAvatarItem` | 259 |
| `core.framework.mvc.BaseFullPanelController` | 180 |
| `features.battle.BattleEnums` | 143 |
| `core.framework.mvc.BaseModuleController` | 115 |
| `features.common.views.EntranceSubViewBase` | 102 |
| `features.activity.models.base.BaseActModel` | 97 |
| `features.map.utils.MapUtilServer` | 94 |
| `features.home.roles.RoleConstants` | 91 |
| `features.noviceGuide.NoviceGuideTempDataKey` | 85 |
| `features.dawnIsland.common.DawnIslandConstants` | 82 |
| `features.battle.BattleConstant` | 79 |
| `features.common.controllers.viewControllers.panels.BubbleTipsPanel` | 77 |
| `core.database.Database` | 76 |
| `features.league.views.LeagueFlagItem` | 62 |
| `features.home.roles.stateMachines.StateConstants` | 62 |
| `features.home.roles.manager.PathWayNodesManager` | 57 |
| `features.common.views.RechargeBuyBtn` | 53 |
| `features.dawnIsland.common.DawnIslandUtils` | 46 |
| `features.map.landComp.BaseLandEntityComp` | 46 |
| `features.home.roles.manager.StateStoryManager` | 41 |
| `features.home.building.BuildingConstants` | 41 |

## Top packages

| package | assets | MiB |
| --- | --- | --- |
| `features` | 3965 | 38.62 |
| `configs` | 802 | 51.27 |
| `core` | 74 | 0.85 |
| `unity` | 19 | 0.07 |
| `proto` | 7 | 0.47 |
| `ganenjie` | 4 | 0.04 |
| `shengdanjie` | 4 | 0.06 |
| `debug` | 3 | 0.01 |
| `LineBreaking_Following_Characters` | 2 | 0.00 |
| `LineBreaking_Leading_Characters` | 2 | 0.00 |
| `Simple_Localize` | 2 | 0.02 |
| `21101` | 2 | 0.04 |
| `21102` | 2 | 0.21 |
| `21301` | 2 | 0.17 |
| `22101` | 2 | 0.13 |
| `22102` | 2 | 0.08 |
| `22201` | 2 | 0.16 |
| `22202` | 2 | 0.08 |
| `22203` | 2 | 0.14 |
| `22301` | 2 | 0.20 |
