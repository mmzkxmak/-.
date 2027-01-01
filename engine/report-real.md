# تقرير اختبار التكامل — طبقة المحرّك المُعاد بناؤها

> يعمل محليًا فقط: لا يلمس اللعبة ولا حزمها ولا خوادمها.

- الفحوص: **18/18** ناجحة
- الأحداث: 6 بثًّا · 1 اشتراكًا · 0 فشل تسليم
- الرسائل: 1 معالجًا · 2 تبادلًا
- الموارد: 3 أصلًا في 3 إطارًا (الميزانية 2، الذروة 2)
- الإعدادات: **113** جدولًا · 24,958 صفًا · المصدر: جداول اللعبة المحوّلة

## الفحوص

| # | الفحص | النتيجة | التفصيل |
| --- | --- | --- | --- |
| 1 | config table is frozen | ✅ | raised TypeError |
| 2 | manager cannot read a table it does not own | ✅ | raised TableNotOwned |
| 3 | unknown config table is an error | ✅ | raised UnknownTable |
| 4 | undeclared event name is rejected | ✅ | raised UnknownEvent |
| 5 | message routed to a declared handler | ✅ | S2CName.Building_UpgradeAck |
| 6 | model updated before the event fired | ✅ | 1 |
| 7 | listener received the new level | ✅ | 2 |
| 8 | linked config row is attached to the event | ✅ | 'building_1001' |
| 9 | unknown protocol message fails loudly and is logged | ✅ | 'unknown message' |
| 10 | resource loads stay inside the frame budget | ✅ | 3 assets in 3 ticks, peak 2 |
| 11 | all queued assets completed | ✅ | 0 |
| 12 | lifecycle order is register → init → enter | ✅ | ['register', 'register', 'init', 'init', 'enter', 'enter'] |
| 13 | panel opened through WindowCenter | ✅ | state=shown |
| 14 | lifecycle order matches onLoaded → onShow | ✅ | ['ctor', 'initEventHandle', 'onLoad', 'onLoaded', 'onShow'] |
| 15 | hide after show is allowed, hide twice is not | ✅ | raised TransitionError |
| 16 | close removes the panel listeners | ✅ | 'closed' |
| 17 | widget cannot be shown before it is created | ✅ | raised TransitionError |
| 18 | dispatch completed quickly (no blocking load) | ✅ | 0.03 ms |

## أثر الأحداث

| الحدث | الحمولة | التسليمات |
| --- | --- | --- |
| `MODULE.ENTERED` | `{"module": "building"}` | 0 |
| `MODULE.ENTERED` | `{"module": "building_view"}` | 0 |
| `BUILDING.REFRESH_UI` | `{"buildingId": 1001, "model": "building_1001"}` | 0 |
| `BUILDING.UPGRADED` | `{"buildingId": 1001, "before": 1, "after": 2, "model": "building_1001"}` | 1 |
| `PANEL.OPENED` | `{"panel": "BuildingPanel"}` | 0 |
| `PANEL.CLOSE_SUCCESS` | `{"panel": "BuildingPanel", "backParam": {}, "removed": 0}` | 0 |

## سجل الرسائل

| # | الرسالة | المعالجات | خطأ |
| --- | --- | --- | --- |
| 1 | `S2CName.Building_UpgradeAck` | BuildingDatabase.__init__.<locals>.on_upgrade_ack | — |
| 2 | `S2CName.Not_A_Message` |  | unknown message |

## دورة حياة الوحدات

```text
register:building
register:building_view
init:building
init:building_view
enter:building
enter:building_view
```

