# Lua dependency graph

- lua files: 4,036
- nodes: 3,784 · edges: 7,899
- required-but-absent modules: 79
- dependency cycles (SCC > 1): 8

## Most required (in-degree)

| module | refs |
| --- | --- |
| `core.framework.mvc.BaseWidgetController` | 1293 |
| `core.framework.mvc.BasePopupPanelController` | 684 |
| `features.common.controllers.viewControllers.widgets.ItemCardBase` | 382 |
| `features.playerinfo.views.PlayerAvatarItem` | 259 |
| `features.map.MapUtils` | 244 |
| `core.framework.mvc.BaseFullPanelController` | 180 |
| `features.battle.BattleEnums` | 141 |
| `core.framework.mvc.BaseModuleController` | 115 |
| `features.common.views.EntranceSubViewBase` | 102 |
| `features.activity.models.base.BaseActModel` | 97 |
| `features.home.roles.RoleConstants` | 87 |
| `features.noviceGuide.NoviceGuideTempDataKey` | 82 |
| `features.dawnIsland.common.DawnIslandConstants` | 81 |
| `features.common.controllers.viewControllers.panels.BubbleTipsPanel` | 77 |
| `core.database.Database` | 76 |
| `features.battle.BattleConstant` | 76 |
| `features.league.views.LeagueFlagItem` | 62 |
| `features.map.utils.MapUtilServer` | 60 |
| `features.home.roles.manager.PathWayNodesManager` | 57 |
| `features.home.roles.stateMachines.StateConstants` | 57 |

## Widest fan-out (out-degree)

| module | requires |
| --- | --- |
| `features.battle.logic.sub.cardBattle.BattleActionManager` | 32 |
| `features.home.citizen.moduleController.CitizenModuleController` | 21 |
| `features.home.building.moduleControllers.BuildingModuleController` | 20 |
| `features.battle.common.action.BattleActionAddBuff` | 18 |
| `features.chat.views.widgets.ChatBody` | 18 |
| `features.login.moduleControllers.LoginController` | 17 |
| `features.battle.BattleController` | 16 |
| `features.battle.logic.CBCoinBattleLogicManager` | 16 |
| `features.home.roles.RoleControllerManager` | 16 |
| `core.framework.init` | 15 |
| `features.battle.controllers.unit.CardHeroController` | 15 |
| `features.utils.init` | 15 |
| `features.activity.views.ActPinballMachine.PinballMachineMainView` | 14 |
| `features.battle.controllers.unit.CardEnemyController` | 14 |
| `features.battle.logic.CBPirateLogicManager` | 14 |
| `features.home.roles.manager.StateStoryManager` | 14 |
| `features.init` | 14 |
| `features.map.MapController` | 14 |
| `features.dawnIsland.DawnIslandContext` | 13 |
| `features.league.LeagueController` | 13 |

## First cycles

- 8 modules: `features.home.roles.manager.FishingQTESubMgr`, `features.home.roles.manager.FloatageCollectSubMgr`, `features.home.roles.manager.PullFloatingObjectSubMgr`, `features.home.roles.manager.RoleStateMachineManager`, `features.home.roles.manager.StateStoryManager`, `features.home.roles.manager.StoryPhaseSubMgr`
- 4 modules: `features.dawnIsland.manager.IslandNpcAssignmentManager`, `features.dawnIsland.manager.IslandNpcWorkOrderManager`, `features.dawnIsland.roles.stateMachine.DawnIslandNpcStateMachine`, `features.dawnIsland.roles.stateMachine.DawnIslandNpcStateMachineManager`
- 3 modules: `core.net.Packet.PacketCli`, `core.net.Packet.PacketPool`, `core.net.Packet.PacketSvr`
- 2 modules: `features.map.MapUtils`, `features.map.landComp.LC_LandName`
- 2 modules: `features.localNotification.LocalNoticeConfigHelper`, `features.localNotification.LocalNotificationHelper`
- 2 modules: `features.map.MapLandEntityManager`, `features.map.managers.MapLandSpawnEffectManager`
- 2 modules: `features.map.MapTroopEntity`, `features.map.managers.MapTroopsManager`
- 2 modules: `features.home.roles.manager.HomeNavMeshManager`, `features.home.roles.manager.PathWayNodesManager`
