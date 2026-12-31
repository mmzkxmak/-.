# واجهة نواة المحرّك (core.*)

## `core.Protobuf.Protobuf`

- `Protobuf:ctor()`
- `Protobuf:init()`
- `Protobuf:registerByDeps(deps, pbDescs)`
- `Protobuf:enableDecodeLog(enabled)`
- `Protobuf:default(protoName, tab)`
- `Protobuf:encode(protoName, rawData)`
- `Protobuf:decode(protoName, pbData)`
- `Protobuf:defaultNet(protoName, tab)`
- `Protobuf:encodeNet(protoName, rawData)`
- `Protobuf:decodeNet(shortName, pbData, silent)`
- `Protobuf:enumStr2Int(protoName, value)`
- `Protobuf:check(protoName)`
- `Protobuf:errorCode(errorStr)`

## `core.database.Database`

- `Database:ctor(type)`
- `Database:handleNetMsg(protoName, rspData, reqData, code, extParams)`
- `Database:handleTail(fieldName, tailData)`
- `Database:getData()`
- `Database:destroy()`
- `Database:reset()`
- `Database:resetGetServerData()`
- `Database:_innerPullRespMap()`
- `Database:_innerIsPullResp(protoName)`
- `Database:_innerAllPullSucceeded()`
- `Database:getServerData()`
- `Database:onInit()`
- `Database:onResetGame()`
- `Database:onReconnect()`
- `Database:onDestroy()`
- `Database:getRedPointCount()`

## `core.framework.InputFieldSafeUtil`

- `InputFieldSafeUtil.SetText(inputField, newText, caretPos)`
- `InputFieldSafeUtil.DeferSetText(inputField, newText, caretPos)`

## `core.framework.components.BaseComponent`

- `BaseComponent:ctor()`
- `BaseComponent:onRelease()`
- `BaseComponent:onAttach(container)`
- `BaseComponent:onAdd(...)`
- `BaseComponent:onRemove()`
- `BaseComponent:onReset()`
- `BaseComponent:getType()`
- `BaseComponent:updateData()`

## `core.framework.components.ComponentContainer`

- `ComponentContainer:ctor(componentCreator)`
- `ComponentContainer:addComponent(ctype, ...)`
- `ComponentContainer:hasComponent(type)`
- `ComponentContainer:getComponent(type)`
- `ComponentContainer:removeComponent(type)`
- `ComponentContainer:getOrAddComponent(type,...)`
- `ComponentContainer:updateComponentData(type, ...)`
- `ComponentContainer:addOrUpdateComponent(type, ...)`
- `ComponentContainer:removeAll()`
- `ComponentContainer:internalRemoveComponent(component)`
- `ComponentContainer:resetAll()`

## `core.framework.events.EventHandle`

- `EventHandle:onSpawn(listener, owner)`
- `EventHandle:onRelease()`
- `EventHandle:dispatch(...)`

## `core.framework.events.EventHandler`

- `EventHandler:ctor(eventName)`
- `EventHandler:dispatch(...)`
- `EventHandler:resize()`
- `EventHandler:findListener(listener, owner)`
- `EventHandler:addListener(listener, owner)`
- `EventHandler:removeListener(eventId)`
- `EventHandler:record(handle)`
- `EventHandler:unrecord(handle)`

## `core.framework.events.EventListener`

- `EventListener:ctor()`
- `EventListener:__tostring()`
- `EventListener:addListener(eventName, listener, owner)`
- `EventListener:dispatch(eventName, ...)`
- `EventListener:removeListener(eventId)`
- `EventListener:hasListener(eventName)`
- `EventListener:addUpdate(interval, immediately)`
- `EventListener:removeUpdate()`
- `EventListener:update()`
- `EventListener:removeAllListeners()`

## `core.framework.events.EventMapping`

- `EventMapping:ctor()`
- `EventMapping:onSpawn(owner)`
- `EventMapping:record(handle)`
- `EventMapping:unrecord(handle)`
- `EventMapping:find(listener)`
- `EventMapping:onRelease()`

## `core.framework.events.event`

- `Event.addListener(eventName, listener, owner)`
- `Event.removeListener(eventId)`
- `Event.hasListener(eventName)`
- `Event.hasListenerById(eventId)`
- `Event.dispatch(eventName, ...)`
- `Event.dumpAllListeners()`

## `core.framework.frameload.FrameSlice`

- `FrameSlice.register(group, opts)`
- `FrameSlice.unregister(group)`
- `FrameSlice.post(group, opts)`
- `FrameSlice.cancel(opts)`
- `FrameSlice.cancelById(group, id)`
- `FrameSlice.cancelGroup(group)`
- `FrameSlice.pendingCount(group)`
- `FrameSlice.isIdle(group)`
- `FrameSlice.setViewCamera(camera)`
- `FrameSlice.init()`

## `core.framework.frameload.FrameSliceBudget`

- `FrameSliceBudget.refreshCachedTime()`
- `FrameSliceBudget.reset()`
- `FrameSliceBudget.canAfford(taskCost)`
- `FrameSliceBudget.isTaskCostTooLarge(taskCost)`
- `FrameSliceBudget.add(taskCost)`
- `FrameSliceBudget.getElapsedMilliseconds()`
- `FrameSliceBudget.isTimeExceeded()`
- `FrameSliceBudget.getSpentTaskCost()`
- `FrameSliceBudget.getMaxTasksPerFrame()`

## `core.framework.frameload.FrameSliceConfig`

- `FrameSliceConfig.ensureResolved()`
- `FrameSliceConfig.get()`

## `core.framework.frameload.FrameSliceRuntime`

- `FrameSliceRuntime.init()`
- `FrameSliceRuntime.setViewCamera(camera)`
- `FrameSliceRuntime.register(group, opts)`
- `FrameSliceRuntime.unregister(group)`
- `FrameSliceRuntime.post(group, opts)`
- `FrameSliceRuntime.cancel(opts)`
- `FrameSliceRuntime.cancelById(group, id)`
- `FrameSliceRuntime.cancelGroup(group)`
- `FrameSliceRuntime.pendingCount(group)`
- `FrameSliceRuntime.isIdle(group)`

## `core.framework.frameload.FrameSliceVisibility`

- `FrameSliceVisibility.setViewCamera(camera)`
- `FrameSliceVisibility.beginFrame()`
- `FrameSliceVisibility.endFrame()`
- `FrameSliceVisibility.normalizeWorldPosition(position)`
- `FrameSliceVisibility.isInView(position)`

## `core.framework.frameload.models.FrameSliceCancelOptions`

- `FrameSliceCancelOptions:ctor(group, id)`

## `core.framework.frameload.models.FrameSlicePostOptions`

- `FrameSlicePostOptions:ctor(id, pos, context, priority, taskCost)`

## `core.framework.frameload.models.FrameSliceRegisterOptions`

- `FrameSliceRegisterOptions:ctor(execute, priority, onCancel)`

## `core.framework.handler.HandlerCache`

- `HandlerCache:ctor()`
- `HandlerCache:cacheHandler(callback)`

## `core.framework.init`

- `pg.disable_global()`

## `core.framework.list`

- `list.new()`
- `list.pushleft(list, value)`
- `list.pushright(list, value)`
- `list.popleft(list)`
- `list.getleft(list)`
- `list.getright(list)`
- `list.popright(list)`
- `list.getCount(list)`
- `list.isEmpty(list)`
- `list.list_iter(list)`
- `list.quickSort(list, getOrderFunc)`
- `list.print(list, getPrintValueFunc)`
- `list.find(list, predict, startPos)`

## `core.framework.loop.LoopHandle`

- `LoopHandle:onSpawn(listener, owner)`
- `LoopHandle:onRelease()`
- `LoopHandle:execute()`

## `core.framework.loop.LoopHandler`

- `LoopHandler:ctor(name)`
- `LoopHandler:execute()`
- `LoopHandler:resize()`
- `LoopHandler:findListener(listener, owner)`
- `LoopHandler:addListener(listener, owner, ...)`
- `LoopHandler:createHandle(listener, owner, ...)`
- `LoopHandler:removeListener(id)`
- `LoopHandler:hasListener(id)`
- `LoopHandler:record(handle)`
- `LoopHandler:unrecord(handle)`

## `core.framework.loop.LoopManager`

- `LoopManager.time()`
- `LoopManager.unscaleTime()`
- `LoopManager.deltaTime()`
- `LoopManager.unscaledDeltaTime()`
- `LoopManager.frameCount()`
- `LoopManager.addTime(listener, time, owner)`
- `LoopManager.addTimeDelay(listener, delay, owner)`
- `LoopManager.addServerTimeDelay(listener, delay, owner)`
- `LoopManager.addUnScaleTimeDelay(listener,delay,owner)`
- `LoopManager.removeTimeDelay(id)`
- `LoopManager.addUpdate(listener, interval, owner)`
- `LoopManager.removeUpdate(id)`
- `LoopManager.addUnScaleUpdate(listener, interval, owner)`
- `LoopManager.removeUnScaleUpdate(id)`
- `LoopManager.update(time, frameCount, unscaleTime)`
- `LoopManager.hasListener(id)`

## `core.framework.loop.LoopMapping`

- `LoopMapping:ctor()`
- `LoopMapping:onSpawn(owner)`
- `LoopMapping:record(handle)`
- `LoopMapping:unrecord(handle)`
- `LoopMapping:find(listener)`
- `LoopMapping:onRelease()`

## `core.framework.loop.LoopServerTimeHandle`

- `LoopServerTimeHandle:onSpawn(listener, owner, executeTime)`
- `LoopServerTimeHandle:onRelease()`
- `LoopServerTimeHandle:execute()`

## `core.framework.loop.LoopTimeHandle`

- `LoopTimeHandle:onSpawn(listener, owner, executeTime)`
- `LoopTimeHandle:onRelease()`
- `LoopTimeHandle:execute()`

## `core.framework.loop.LoopTimeHandler`

- `LoopTimeHandler:addListener(listener, owner, ...)`
- `LoopTimeHandler:createHandle(listener, owner, time)`
- `LoopTimeHandler:addServerTimeListener(listener, owner, ...)`
- `LoopTimeHandler:createServerTimeHandle(listener, owner, time)`
- `LoopTimeHandler:addUnScaleTimeListener(listener, owner, ...)`
- `LoopTimeHandler:createUnScaleTimeHandle(listener, owner, time)`

## `core.framework.loop.LoopUnScaleTimeHandle`

- `LoopUnScaleTimeHandle:onSpawn(listener, owner, executeTime)`
- `LoopUnScaleTimeHandle:onRelease()`
- `LoopUnScaleTimeHandle:execute()`

## `core.framework.loop.LoopUnScaleUpdateHandle`

- `LoopUnScaleUpdateHandle:onSpawn(listener, owner, interval)`
- `LoopUnScaleUpdateHandle:onRelease()`
- `LoopUnScaleUpdateHandle:execute()`

## `core.framework.loop.LoopUnScaleUpdateHandler`

- `LoopUnScaleUpdateHandler:createHandle(listener, owner, interval)`

## `core.framework.loop.LoopUpdateHandle`

- `LoopUpdateHandle:onSpawn(listener, owner, interval)`
- `LoopUpdateHandle:onRelease()`
- `LoopUpdateHandle:execute()`

## `core.framework.loop.LoopUpdateHandler`

- `LoopUpdateHandler:createHandle(listener, owner, interval)`

## `core.framework.mvc.BaseAssetController`

- `BaseAssetController:onRelease()`
- `BaseAssetController:load(address, parent, noPool, callback)`
- `BaseAssetController:_cancelCurrentLoad()`
- `BaseAssetController:_resetLoadState()`
- `BaseAssetController:_doLoad(address, parent, noPool, callback, isFallback)`
- `BaseAssetController:_handlePackageNotReady(address, parent, noPool, callback)`
- `BaseAssetController:onLoadCompleted(gameObject)`
- `BaseAssetController:onLoaded(gameObject)`
- `BaseAssetController:onLoadFailed(exception, parent, noPool, callback)`
- `BaseAssetController:getDefaultResAddress()`
- `BaseAssetController:useQualityKey()`
- `BaseAssetController:getGameObject()`
- `BaseAssetController:unload()`
- `BaseAssetController:release()`

## `core.framework.mvc.BaseController`

- `BaseController:ctor(...)`
- `BaseController:initEventHandle()`
- `BaseController:onInit(...)`
- `BaseController:initListeners()`
- `BaseController:bind()`
- `BaseController:unbind()`
- `BaseController:setSprite(gameObj, address, bNativeSize)`
- `BaseController:cleanSprite(gameObj)`
- `BaseController:releaseSpriteRef()`
- `BaseController:setTexture(rawImageObj, address, bNativeSize)`
- `BaseController:cleanTexture(gameObj)`
- `BaseController:releaseTextureRef()`
- `BaseController:setVideoClip(videoPlayerObj, address, bIsPlay)`
- `BaseController:cleanVideoClip(gameObj)`
- `BaseController:releaseVideoClipRef()`
- `BaseController:setVideoPlayerExClip(playerEx, address, isPlay, packMode)`
- `BaseController:setVideoPlayerExUrl(playerEx, url, packMode)`
- `BaseController:cleanVideoPlayerEx(playerEx)`
- `BaseController:releaseVideoPlayerExRef()`
- `BaseController:setDoubleBufferUrl(db, url, packMode)`
- `BaseController:cleanDoubleBuffer(db)`
- `BaseController:releaseDoubleBufferRef()`
- `BaseController:setSharedVideoUrl(switcher, url, packMode, loop)`
- `BaseController:cleanSharedVideo(switcher)`
- `BaseController:releaseSharedVideoRef()`
- `BaseController:setSpriteAnimationClip(spriteAnimationObj, address, bIsPlay, bIsLoop)`
- `BaseController:cleanSpriteAnimationClip(gameObj)`
- `BaseController:releaseSpriteBaseAnimationRef()`
- `BaseController:removeLuaRefRef(luaRef)`
- `BaseController:removeUiExpansionRef(uiExpansion)`
- `BaseController:addUpdateTimer(func, interval, owner, immediately)`
- `BaseController:cancelUpdateTimer(updaterId)`
- `BaseController:addDelayTimer(func,delay,owner)`
- `BaseController:addDelayUnscaleTimer(func,delay)`
- `BaseController:cancelDelayTimer(delayId)`
- `BaseController:removeAllTimer()`
- `BaseController:isReleased()`
- `BaseController:release()`
- `BaseController:onRelease()`
- `BaseController:Regist()`

## `core.framework.mvc.BaseFullPanelController`

- `BaseFullPanelController:ctor(params)`
- `BaseFullPanelController:getParentName()`

## `core.framework.mvc.BaseModuleController`

- `BaseModuleController:ctor(type, ...)`
- `BaseModuleController:onInit(...)`
- `BaseModuleController:initListeners()`
- `BaseModuleController:release()`
- `BaseModuleController:sendNetMsg(protoName, reqData, isGmSend, extParams)`
- `BaseModuleController:onResetGame()`
- `BaseModuleController:onReconnect()`

## `core.framework.mvc.BasePanelController`

- `BasePanelController:ctor(...)`
- `BasePanelController:onLoaded(gameObject, data, canvasType, tOpenParam, tWindowParam)`
- `BasePanelController:setPanelHandle(handle)`
- `BasePanelController:getPanelType()`
- `BasePanelController:getPanelName()`
- `BasePanelController:getCanvasType()`
- `BasePanelController:getPanelGameObject()`
- `BasePanelController:getNotCloseByESC()`
- `BasePanelController:createPanelMask(onOpenFailed)`
- `BasePanelController:maskclose()`
- `BasePanelController:cancelTimeOut(needOpen)`
- `BasePanelController:hide(skipWidget)`
- `BasePanelController:back(backParams)`
- `BasePanelController:release()`
- `BasePanelController:close(tBackParam, backReason)`
- `BasePanelController:closeAll()`
- `BasePanelController:onOpen(params)`
- `BasePanelController:onHide()`
- `BasePanelController:onClose()`
- `BasePanelController:setFollowPanelUid(uid)`
- `BasePanelController:getFollowPanelUid()`
- `BasePanelController:loadSpineAsync(spine, address, isReset, callback)`
- `BasePanelController:getOpenParams()`
- `BasePanelController:setActive(active)`

## `core.framework.mvc.BasePopupPanelController`

- `BasePopupPanelController:ctor(params)`
- `BasePopupPanelController:onLoaded(...)`
- `BasePopupPanelController:release()`
- `BasePopupPanelController:getParentName()`

## `core.framework.mvc.BaseWidgetController`

- `BaseWidgetController:ctor(gameObject, tOpenParam)`
- `BaseWidgetController:onLoaded(...)`
- `BaseWidgetController:close()`
- `BaseWidgetController:updateWidget(data, index, ...)`
- `BaseWidgetController:setExtraParam(...)`
- `BaseWidgetController:onItemUpdate(data, index)`
- `BaseWidgetController:onActiveChg(bool)`
- `BaseWidgetController:setParentName(parentName)`
- `BaseWidgetController:getParentName()`
- `BaseWidgetController:onShow()`
- `BaseWidgetController:hideSelf()`
- `BaseWidgetController:showSelf()`

## `core.framework.mvc.IGuideSupport`

- `IGuideSupport:onLoaded(panelName)`
- `IGuideSupport:searchGuideBtn(btnName)`
- `IGuideSupport:setGuideIndex(index)`
- `IGuideSupport:getGuideIndex()`

## `core.framework.package_support`

- `pg.register(name, package)`
- `pg.load(name)`

## `core.framework.pool.ObjectPool`

- `ObjectPool:isInPool()`
- `ObjectPool:get(...)`
- `ObjectPool:release()`
- `ObjectPool:onSpawn(...)`
- `ObjectPool:onRelease()`

## `core.framework.service.Service`

- `Service:onSpawn(callback, owner)`
- `Service:execute(...)`

## `core.framework.service.ServiceCenter`

- `ServiceCenter.add(key, callback, owner)`
- `ServiceCenter.remove(key)`
- `ServiceCenter.execute(key, ...)`

## `core.framework.service.ServiceProvider`

- `ServiceProvider:ctor()`
- `ServiceProvider:removeAll()`
- `ServiceProvider:add(key, handler, owner)`

## `core.framework.time.time`

- `time.server()`
- `time.serverMS()`
- `time.getSvrZone()`
- `time.getLocalZone()`
- `time.resetNaturalDayStartTime()`
- `time.getNaturalDayStartTime(unixTime)`
- `time.getNaturalDayEndTime(unixTime)`
- `time.getNaturalDayHourTime(hour)`
- `time.getGamDayOffset()`
- `time.getGameDayStartTime(unixTime)`
- `time.getGameDayEndTime(unixTime)`
- `time.getGameDayHourTime(hour)`
- `time.getGameDayChangeRemainTime()`
- `time.isSameGameDay(t1, t2)`
- `time.isSameGameWeek(t1, t2)`
- `time.getServerOpenDayCount(opentime)`
- `time.getSeasonStartTime()`
- `time.getSeasonDuration()`
- `time.numberFormatFull(value, limitLength, splitDay)`
- `time.numberFormatShort(seconds)`
- `time.dayHourMin(seconds)`
- `time.dayHourMinZeroNoShow(seconds)`
- `time.dayHourMinSecZeroNoShow(seconds)`
- `time.getCurrTimeSecond()`
- `time.hourMin(seconds)`
- `time.hourMinZeroNoShow(seconds)`
- `time.minute(seconds)`
- `time.getSvrZoneTimeOffset()`
- `time.getLocalZoneTime(timeStamp)`
- `time.utcTime(dateTable)`
- `time.getUTCFormatYMDHMS(timeStamp, sign, isLocal)`
- `time.getUTCFormatMDHMS(timeStamp, sign, isLocal)`
- `time.getUTCFormatYMDHM(timeStamp, sign, isLocal)`
- `time.getUTCFormatYMD(timeStamp, sign, isLocal)`
- `time.getUTCFormatMD(timeStamp, sign, isLocal)`
- `time.getUTCFormatHMS(timeStamp, sign, isLocal)`
- `time.getUTCFormatHM(timeStamp, isLocal)`
- `time.getUTCFormatMDHM(timeStamp, sign, isLocal)`
- `time.getUTCFormatW(timeStamp, isLocal)`
- `time.getUTCFormatD(timeStamp, isLocal)`
- `time.formatTime(seconds, showHour)`
- `time.getSecondsNearestCheckpoint(utcTimestamp)`
- `time.getUTCDay(timeStamp)`
- `time.getServerDayOffset(day)`
- `time.getTimeStampOffsetToday(timestamp)`
- `time.getTimeOffsetDesc(timeStamp)`
- `time.getTimeStampYear(timeStamp)`
- `time.getTimeStampMonth(timeStamp)`
- `time.getTimeStampDay(timeStamp)`
- `time.getTimeStampHour(timeStamp)`
- `time.getTimeStampMinute(timeStamp)`
- `time.getTimeStampSecond(timeStamp)`
- `time.formatTimestamp(timestamp)`
- `time.getUTCFormatYMDHMSMS(timeStamp)`

## `core.framework.vector`

- `VectorUtility.distance(vectorA, vectorB)`
- `VectorUtility.dot(v1, v2)`
- `VectorUtility.cross(v1, v2)`
- `VectorUtility.module(v)`
- `VectorUtility.normalize(v)`
- `VectorUtility.angle(v1, v2)`
- `VectorUtility.sub(v1, v2)`
- `VectorUtility.add(v1, v2)`
- `VectorUtility.mul(v, scalar)`
- `VectorUtility.magnitude(v)`
- `VectorUtility.sqrMagnitude(v)`
- `VectorUtility.getRandomPointOfXZPlane(rx,ry,rz,r)`

## `core.net.Packet.PacketCli`

- `Packet:ctor()`
- `Packet:reset()`
- `Packet:tostring()`
- `Packet:head()`
- `Packet:body()`
- `Packet:recycle()`

## `core.net.Packet.PacketPool`

- `PacketPool:ctor()`
- `PacketPool:getPacket(meta)`
- `PacketPool:recycle(packet)`

## `core.net.Packet.PacketSvr`

- `Packet:ctor()`
- `Packet:reset()`
- `Packet:tostring()`
- `Packet:head()`
- `Packet:body()`
- `Packet:tail()`
- `Packet:recycle()`
- `Packet:isBodyCompressed()`
- `Packet:isTailCompressed()`
- `Packet:isEncrypted()`

## `core.net.network`

- `Network:ctor()`
- `Network:init()`
- `Network:reset()`
- `Network:connect(ip, host)`
- `Network:onConnected(isReConnect)`
- `Network:setTokenSuccess(flag)`
- `Network:disconnect(userDisconnect)`
- `Network:onDisconnect(needShowReconnectPopup)`
- `Network:flushRequestMapWithInterrupt()`
- `Network:isConnected()`
- `Network:isSendBlocked()`
- `Network:isConnecting()`
- `Network:sendMSG(c2sProto, rawData, isGMSend, extParams)`
- `Network:sendInternal(c2sProto, rawData, cmdId, extParams)`
- `Network:onReceiveProto(code, cliSeq, cmdId, pdData)`
- `Network:popErrorTips(cmdId, code, msg)`
- `Network:getErrorMsg(code)`
- `Network:doOnceAllParamCheck(cmdId)`
- `Network:doOnceOneOfParamCheck(cmdId, tCheckKey, rawData)`
- `Network:clearParamCheck(cmdId, s2cProto, rawReqData)`
- `Network:GetGamePing()`
- `Network:GetRealtimePing()`
- `Network:IsReConnect()`
- `Network:clearNetInterrupting()`
- `Network:ReconnectFinish()`
- `Network:SetShowWaitingPanel(needShowWaitingPanel, notMaskClick)`
- `Network:tryTrackWaitingDuration()`
- `Network:forceRefreshToken()`
- `Network:revertForceReauth()`

## `core.pg.base64`

- `base64.makeencoder(s62, s63, spad)`
- `base64.makedecoder(s62, s63, spad)`
- `base64.encode(str, encoder, usecaching)`
- `base64.decode(b64, decoder, usecaching)`

## `core.pg.class`

- `cls:getInstance()`

## `core.pg.math`

- `math.newrandomseed()`
- `math.round(value)`
- `math.angle2radian(angle)`
- `math.radian2angle(radian)`
- `math.floorTrunc(value, precision)`
- `math.ceilTrunc(value, precision)`
- `math.tostring(value, precision, trunc_type, force_sign)`
- `math.lerp(a, b, t)`
- `math.lerp_vec2(a,b,t)`
- `math.lerp_vec3(a,b,t)`
- `math.repeatNum(t, len)`
- `math.clamp(value, min, max)`
- `math.eq(v1, v2, e)`
- `math.gcd(a, b)`
- `math.atan2(y, x)`
- `math.cal_distance_vec2(posA, posB)`
- `math.cal_distance_vec3(posA, posB)`
- `math.cal_bezier_two(t, p1, p2, p3)`
- `math.cal_bezier_three(t, p1, p2, p3, p4)`
- `math.keepDecimal(num,n)`

## `core.pg.string`

- `string.toRomeNumber(num)`
- `string.toSeasonNumberText(num)`
- `string.htmlspecialchars(input)`
- `string.restorehtmlspecialchars(input)`
- `string.nl2br(input)`
- `string.text2html(input)`
- `string.split(input, delimiter)`
- `string.ltrim(input)`
- `string.rtrim(input)`
- `string.trim(input)`
- `string.removespace(input)`
- `string.ucfirst(input)`
- `string.urlencode(input)`
- `string.urldecode(input)`
- `string.formatnumberthousands(num)`
- `string.isNilOrEmpty(input)`
- `string.isValidNameOrRemark(text)`
- `string:startWith(s)`
- `string.getStringCheckLength(checkText, maxLength)`
- `string.getStringLength(checkText)`
- `string.replace(input, src, dst, plain)`
- `string.base64_decode(str)`
- `string.contains(str, target)`
- `string:ipairs()`
- `string:utf8_len(i, j)`
- `string:to_char_array(out)`
- `string.sub_string_utf8(str, startIndex, endIndex)`
- `string.getViewName(name)`

## `core.pg.table`

- `table.count(t)`
- `table.isEmpty(t)`
- `table.reverse(array, l, r)`
- `table.rotate(array, k)`
- `table.keys(hashtable, keys)`
- `table.values(hashtable, values)`
- `table.merge(dest, src)`
- `table.insertto(dest, src, begin)`
- `table.indexof(array, value, begin)`
- `table.keyof(hashtable, value)`
- `table.removebyvalue(array, value, removeall)`
- `table.map(t, fn)`
- `table.walk(t, fn)`
- `table.filter(t, fn)`
- `table.unique(t, bArray)`
- `table.clear(t)`
- `table.recycleAndClear(t)`
- `table.recycleAndClearList(lt)`
- `table.hashtolist(ht, lt, fn)`
- `table.listtohash(lt, k, ht)`
- `table.itransform(s, d, f, ...)`
- `table.addkv(t, key, value)`
- `table.readonly(t)`
- `table.tostring(tab, name, indent, depth)`
- `table.print(tab, name, indent, depth)`
- `table._quick_sort(t, left, right, func, ...)`
- `table.quicksort(t, func, ...)`
- `table.copy(src, dst, shallow)`
- `table.deepCopy(object)`
- `table.randomTraverse(t, isInPlace)`
- `table.append(...)`
- `table.same(t1, t2, checked)`

