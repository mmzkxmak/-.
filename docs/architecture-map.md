# خريطة معمارية — مستخلصة من أكواد Lua المستخرجة

مُولَّدة من `mnara_extraction/lua_modules.csv` (4,105 وحدة). الهدف: خريطة عمل للتطوير، لا وصف لعبة.

## توزيع الأدوار (4,105 وحدة)

| الدور | العدد |
| --- | --- |
| أخرى | 1,582 |
| Item | 864 |
| Panel | 702 |
| View | 264 |
| Model | 255 |
| Controller | 204 |
| Manager | 94 |
| Widget | 61 |
| Constants | 32 |
| Config | 22 |
| Utils | 18 |
| Module | 4 |
| Enums | 2 |
| Database | 1 |

## أكبر الحزم (feature)

| النطاق | وحدات | KiB |
| --- | --- | --- |
| `features.activity` | 1021 | 11366 |
| `features.noviceGuide` | 357 | 854 |
| `features.home` | 266 | 4056 |
| `features.battle` | 222 | 1238 |
| `features.dawnIsland` | 184 | 2199 |
| `features.map` | 179 | 2316 |
| `features.league` | 130 | 1330 |
| `features.chat` | 117 | 1421 |
| `features.mail` | 108 | 948 |
| `features.common` | 102 | 650 |
| `features.hero` | 78 | 717 |
| `features.honorDuel` | 66 | 904 |
| `features.personalSpace` | 56 | 843 |
| `core.framework` | 52 | 177 |
| `features.wonder` | 51 | 541 |
| `features.ark` | 47 | 484 |
| `features.giftStore` | 43 | 315 |
| `features.main` | 40 | 695 |
| `features.login` | 40 | 158 |
| `features.gainBeast` | 38 | 403 |

## أكبر وحدة في كل نطاق

| النطاق | الوحدة | KiB | دوال |
| --- | --- | --- | --- |
| `features.activity` | `features.activity.views.ActTreasureGulf.ActTreasureGulfView` | 229 | 230 |
| `features.noviceGuide` | `features.noviceGuide.moduleControllers.NoviceGuideController` | 106 | 166 |
| `features.home` | `features.home.building.moduleControllers.BuildingModuleController` | 163 | 287 |
| `features.battle` | `features.battle.BattleController` | 52 | 107 |
| `features.dawnIsland` | `features.dawnIsland.DawnIslandModuleController` | 168 | 226 |
| `features.map` | `features.map.MapController` | 152 | 248 |
| `features.league` | `features.league.LeagueController` | 98 | 231 |
| `features.chat` | `features.chat.views.widgets.ChatBody` | 162 | 185 |
| `features.mail` | `features.mail.models.BattleReportModel` | 68 | 87 |
| `features.common` | `features.common.controllers.moduleControllers.CommonController` | 84 | 98 |
| `features.hero` | `features.hero.HeroController` | 37 | 92 |
| `features.honorDuel` | `features.honorDuel.HonorDuelController` | 86 | 102 |
| `features.personalSpace` | `features.personalSpace.PersonalController` | 120 | 225 |
| `core.framework` | `core.framework.time.time` | 26 | 54 |
| `features.wonder` | `features.wonder.WonderController` | 77 | 121 |

## ملاحظات للمعمارية

- النمط السائد MVC على نمط YooAsset/Unity: `BaseWidgetController` و`BasePopupPanelController` هما القاعدة لكل واجهة (1,293 و684 استدعاء).
- `features.*ModuleController` + `features.*Database` = وحدة اللعب (Module) وطبقة البيانات (Database) — أي إضافة ميزة جديدة تتبع النمط نفسه.
- `configs.*` هي البيانات الثابتة، و`proto.*` هي رسائل الشبكة — أي توافق مع السيرفر يمر بها.
- الدور "أخرى" يستحق مراجعة: وحدات بلا لاحقة معيارية قد تكون نماذج بيانات أو أدوات داخلية.

