# تسلسل دورة الحياة (مُستخرج من النواة)

الأعمدة: الترتيب الذي تستدعيه النواة داخل كل دالة إطار.

## `core.framework.mvc.BasePanelController`

**`onOpen(params)`** → 
**`onHide()`** → 
**`hide(skipWidget)`** → `removeAllListeners` → `onHide`
**`onClose()`** → 
**`close(tBackParam, backReason)`** → `dispatch`

## `core.framework.mvc.BaseWidgetController`

**`onShow()`** → 
**`close()`** → `getParentName`

