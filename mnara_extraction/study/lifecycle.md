# تسلسل دورة الحياة (مُستخرج من النواة)

لكل دالة في طبقة الإطار: المهام التي تناديها `self:...` بالترتيب داخل جسم الدالة.

## `core.framework.loop.LoopHandler`

**`execute()`** → `removeListener` → `resize`
**`addListener(listener, owner, ...)`** → `findListener` → `createHandle` → `record`
**`removeListener(id)`** → `unrecord`

## `core.framework.loop.LoopTimeHandler`

**`addListener(listener, owner, ...)`** → `createHandle`
**`addServerTimeListener(listener, owner, ...)`** → `createServerTimeHandle`
**`addUnScaleTimeListener(listener, owner, ...)`** → `createUnScaleTimeHandle`

## `core.framework.mvc.BaseAssetController`

**`load(address, parent, noPool, callback)`** → `_cancelCurrentLoad` → `_handlePackageNotReady` → `_doLoad`
**`_resetLoadState()`** → `removeUiExpansionRef`
**`_doLoad(address, parent, noPool, callback, isFal)`** → `_resetLoadState` → `onLoadCompleted` → `onLoadFailed` → `useQualityKey`
**`_handlePackageNotReady(address, parent, noPool, callback)`** → `getDefaultResAddress` → `_doLoad`
**`onLoadCompleted(gameObject)`** → `initListeners` → `onLoaded`
**`onLoadFailed(exception, parent, noPool, callback)`** → `getDefaultResAddress` → `_doLoad`
**`unload()`** → `_resetLoadState`
**`release()`** → `unload`

## `core.framework.mvc.BaseController`

**`ctor(...)`** → `initEventHandle` → `onInit`
**`release()`** → `removeAllTimer` → `releaseSpriteBaseAnimationRef` → `releaseVideoClipRef` → `releaseVideoPlayerExRef` → `releaseDoubleBufferRef` → `releaseSharedVideoRef` → `releaseTextureRef` → `releaseSpriteRef` → `removeAllListeners` → `onRelease`

## `core.framework.mvc.BaseModuleController`

**`ctor(type, ...)`** → `initEventHandle` → `initListeners`

## `core.framework.mvc.BasePanelController`

**`ctor(...)`** → `initEventHandle`
**`onLoaded(gameObject, data, canvasType, tOpenParam)`** → `dispatch` → `cancelTimeOut` → `bind` → `initListeners` → `onInit` → `onOpen` → `getPanelType` → `getCanvasType`
**`createPanelMask(onOpenFailed)`** → `getParentName`
**`maskclose()`** → `close`
**`hide(skipWidget)`** → `removeAllListeners` → `onHide`
**`back(backParams)`** → `initListeners` → `getPanelType` → `createPanelMask` → `onOpen`
**`release()`** → `cancelTimeOut` → `unbind` → `onClose` → `getPanelType` → `getCanvasType`
**`close(tBackParam, backReason)`** → `dispatch`

## `core.framework.mvc.BasePopupPanelController`

**`onLoaded(...)`** → `cacheHandler` → `createPanelMask`

## `core.framework.mvc.BaseWidgetController`

**`ctor(gameObject, tOpenParam)`** → `bind` → `initListeners` → `onInit` → `onOpen`
**`onLoaded(...)`** → `onShow`
**`close()`** → `getParentName` → `release`
**`onItemUpdate(data, index)`** → `updateWidget`
**`hideSelf()`** → `setActive` → `hide`
**`showSelf()`** → `setActive` → `back`

