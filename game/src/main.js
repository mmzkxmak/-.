import * as BABYLON from '@babylonjs/core';
import './style.css';
import { WORLD, fieldHeight, findSpawn } from './core/terrain.js';
import { CAMERA } from './core/camera.js';
import { createCharacter, stepCharacter } from './core/character.js';
import {
  createCameraState, applyCameraInput, smoothCamera, cameraPose, smoothDistance,
} from './core/camera.js';
import { QUALITY_PRESETS, FPS_OPTIONS, loadSettings, saveSettings } from './core/settings.js';
import { buildWorld, applyDebugMode } from './engine/world.js';
import { buildPlayer } from './engine/player.js';
import { loadAvatar } from './engine/avatar.js';
import { InputManager } from './engine/input.js';
import { updateTileVisibility } from './engine/world.js';
import { Ambience } from './engine/audio.js';

const $ = (id) => document.getElementById(id);
const canvas = $('render');

function showFatal(err) {
  console.error(err);
  const box = $('fatal');
  box.textContent = 'حدث خطأ: ' + (err && err.message ? err.message : err);
  box.style.display = 'block';
}
window.addEventListener('error', (e) => showFatal(e.error || e.message));
window.addEventListener('unhandledrejection', (e) => showFatal(e.reason));

async function main() {
  const settings = loadSettings();
  const quality = QUALITY_PRESETS[settings.quality];

  // ---------- Engine ----------
  const engine = new BABYLON.Engine(canvas, quality.msaa > 1, {
    preserveDrawingBuffer: false,
    stencil: false,
    powerPreference: 'high-performance',
    adaptToDeviceRatio: false,
  }, true);
  const dpr = window.devicePixelRatio || 1;
  engine.setHardwareScalingLevel(1 / (dpr * quality.renderScale));

  const scene = new BABYLON.Scene(engine);
  scene.clearColor = new BABYLON.Color4(0.66, 0.80, 0.92, 1);
  scene.ambientColor = new BABYLON.Color3(0.25, 0.25, 0.28);
  scene.skipPointerMovePicking = true;

  // ---------- Lights & shadows (sun direction fixed, shadow box follows player) ----------
  const sunDir = new BABYLON.Vector3(-0.6, -1, -0.45).normalize();
  const hemi = new BABYLON.HemisphericLight('hemi', new BABYLON.Vector3(0, 1, 0), scene);
  hemi.intensity = 0.55;
  hemi.groundColor = new BABYLON.Color3(0.35, 0.3, 0.22);
  const sun = new BABYLON.DirectionalLight('sun', sunDir.clone(), scene);
  sun.intensity = 1.25;
  sun.diffuse = new BABYLON.Color3(1.0, 0.96, 0.88);
  sun.autoUpdateExtends = false;
  const SHADOW_HALF = 55;
  sun.orthoLeft = -SHADOW_HALF; sun.orthoRight = SHADOW_HALF;
  sun.orthoBottom = -SHADOW_HALF; sun.orthoTop = SHADOW_HALF;
  sun.shadowMinZ = 1; sun.shadowMaxZ = 260;
  const drawRadius = quality.drawRadius || 220;

  const shadowSize = Math.min(quality.shadowMap, engine.getCaps().maxTextureSize || 2048);
  const shadowGen = new BABYLON.ShadowGenerator(shadowSize, sun);
  shadowGen.usePercentageCloserFiltering = quality.shadowPCF;
  shadowGen.bias = 0.0006;
  shadowGen.normalBias = 0.02;
  shadowGen.darkness = 0.35;
  // Shadow map re-renders every other frame (sun follows the player slowly; cheaper than every frame).
  shadowGen.getShadowMap().refreshRate = quality.shadowRefresh || 2;

  // ---------- World ----------
  const { colliders, terrain, tiles } = buildWorld(scene, shadowGen, quality);
  applyDebugMode(scene, terrain, new URLSearchParams(location.search).get('debug'));

  // ---------- Player (spawn chosen from measured terrain: dry, gentle, outside city) ----------
  const spawn = findSpawn();
  // Rigged GLB avatar; falls back to the procedural rig if loading fails.
  let player;
  try {
    player = await loadAvatar(scene, shadowGen);
  } catch (e) {
    console.warn('avatar load failed, using procedural rig', e);
    player = buildPlayer(scene, shadowGen);
  }
  const ch = createCharacter(spawn.x, spawn.z);

  // ---------- Camera: explicit yaw/pitch, see core/camera.js ----------
  const camState = createCameraState(0, -0.25, 7);
  let effDist = camState.distance; // distance actually used after obstruction checks
  let camPos = null;               // rendered camera position (smoothed)
  const pivot = { x: ch.x, y: ch.y, z: ch.z }; // smoothed follow point
  const camera = new BABYLON.FreeCamera('cam', new BABYLON.Vector3(ch.x, ch.y + 6, ch.z - 6), scene);
  const camTarget = new BABYLON.Vector3();   // reused every frame (no per-frame allocation)
  camera.minZ = 0.3;
  camera.maxZ = 900;
  camera.fov = 0.9;

  // ---------- Input, audio, UI ----------
  const input = new InputManager(canvas, $('joystick'), $('knob'), $('jump'));
  const ambience = new Ambience();
  ambience.setEnabled(settings.sound);

  const startOverlay = $('start');
  $('startBtn').addEventListener('click', () => {
    ambience.start();
    startOverlay.style.display = 'none';
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) ambience.suspend(); else ambience.resume();
  });

  const qSel = $('setQuality');
  const fSel = $('setFps');
  const sndChk = $('setSound');
  const statChk = $('setStats');
  qSel.innerHTML = Object.entries(QUALITY_PRESETS).map(([k, v]) => `<option value="${k}">${v.label}</option>`).join('');
  fSel.innerHTML = FPS_OPTIONS.map((o) => `<option value="${o.value}">${o.label}</option>`).join('');
  qSel.value = settings.quality;
  fSel.value = String(settings.fps);
  sndChk.checked = settings.sound;
  statChk.checked = settings.showStats;
  $('stats').style.display = settings.showStats ? 'block' : 'none';

  $('settingsBtn').addEventListener('click', () => {
    const p = $('panel');
    p.style.display = p.style.display === 'block' ? 'none' : 'block';
  });
  qSel.addEventListener('change', () => {
    settings.quality = qSel.value;
    saveSettings(settings);
    location.reload(); // quality changes world geometry and shadow maps
  });
  fSel.addEventListener('change', () => {
    settings.fps = Number(fSel.value);
    saveSettings(settings);
  });
  sndChk.addEventListener('change', () => {
    settings.sound = sndChk.checked;
    saveSettings(settings);
    ambience.setEnabled(settings.sound);
    if (settings.sound) ambience.start();
  });
  statChk.addEventListener('change', () => {
    settings.showStats = statChk.checked;
    saveSettings(settings);
    $('stats').style.display = settings.showStats ? 'block' : 'none';
  });

  window.addEventListener('resize', () => engine.resize());

  // ---------- Per-frame update ----------
  function update(dt) {
    // 1) Camera input -> camera targets -> smoothed camera state.
    applyCameraInput(camState, input.consumeCamera());
    smoothCamera(camState, dt);

    // 2) Movement: joystick interpreted relative to the camera's yaw.
    const mv = input.readMove();
    stepCharacter(ch, {
      joyX: mv.x,
      joyY: mv.y,
      magnitude: mv.magnitude,
      cameraYaw: camState.yaw,
      jump: input.consumeJump(),
    }, dt, colliders);
    player.update(ch, dt);

    // 3) Camera pose from the smoothed pivot (follows the character gently).
    const k = 1 - Math.exp(-18 * dt);
    pivot.x += (ch.x - pivot.x) * k;
    pivot.y += (ch.y - pivot.y) * k;
    pivot.z += (ch.z - pivot.z) * k;
    // Obstruction: probe at the desired distance, pull in instantly when blocked,
    // release slowly. The final pose is always clear of the terrain.
    const probe = cameraPose(camState, pivot, fieldHeight);
    effDist = smoothDistance(effDist, probe.distance, dt);
    if (effDist > probe.distance) effDist = probe.distance;
    // Reuse the probe when the smoothed distance has settled on the obstructed distance.
    const pose = Math.abs(effDist - probe.distance) < 1e-6
      ? probe
      : cameraPose({ ...camState, distance: effDist }, pivot, fieldHeight);
    // Smooth the rendered position (no pops when the camera rises over an obstacle),
    // then guard once more so the rendered camera can never be under the ground.
    if (!camPos) camPos = { x: pose.position.x, y: pose.position.y, z: pose.position.z };
    const kc = 1 - Math.exp(-12 * dt);
    camPos.x += (pose.position.x - camPos.x) * kc;
    camPos.y += (pose.position.y - camPos.y) * kc;
    camPos.z += (pose.position.z - camPos.z) * kc;
    const floorY = fieldHeight(camPos.x, camPos.z) + CAMERA.clearance;
    if (camPos.y < floorY) camPos.y = floorY;
    camera.position.set(camPos.x, camPos.y, camPos.z);
    camTarget.set(pose.target.x, pose.target.y, pose.target.z);
    camera.setTarget(camTarget);

    // 5) Distance culling of vegetation/city tiles (only state changes touch the scene graph).
    updateTileVisibility(tiles, ch.x, ch.z, drawRadius);

    // 4) Keep the sun's shadow box centred on the player.
    sun.position.set(ch.x - sunDir.x * 120, ch.y - sunDir.y * 120 + 20, ch.z - sunDir.z * 120);
  }

  // ---------- Frame loop with optional FPS cap ----------
  const stats = { frames: 0, acc: 0, fps: 0, ms: 0, draws: 0, lastDraws: 0 };
  let resScale = quality.renderScale;
  let last = 0;

  function frame(now) {
    requestAnimationFrame(frame);
    const target = settings.fps;
    if (target > 0 && last) {
      const interval = 1000 / target;
      if (now - last < interval - 1.5) return; // frame cap
    }
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
    const frameMs = last ? now - last : 16.7;
    last = now;

    update(dt);
    engine.beginFrame();
    scene.render();
    engine.endFrame();

    stats.frames++;
    stats.frameCount = (stats.frameCount || 0) + 1;
    if (engine._drawCalls) { const cur = engine._drawCalls.current; stats.draws += cur - stats.lastDraws; stats.lastDraws = cur; }
    stats.acc += frameMs;
    if (stats.acc >= 1000) {
      stats.fps = Math.round((stats.frames * 1000) / stats.acc);
      stats.ms = stats.acc / stats.frames;
      // Dynamic resolution: drop the render scale when frames are slow, recover when there is headroom.
      // Floor is 0.5 of native; the preset's renderScale is the ceiling.
      if (stats.ms > 18 && resScale > 0.5) resScale = Math.max(0.5, resScale - 0.1);
      else if (stats.ms < 13.5 && resScale < quality.renderScale) resScale = Math.min(quality.renderScale, resScale + 0.05);
      engine.setHardwareScalingLevel(1 / (dpr * resScale));
      stats.frames = 0;
      stats.acc = 0;
      if (settings.showStats) {
        const mem = performance.memory ? ` · heap ${(performance.memory.usedJSHeapSize / 1048576).toFixed(0)} MB` : '';
        const dc = Math.round(stats.draws / Math.max(1, stats.frameCount || 1));
        stats.draws = 0; stats.frameCount = 0;
        $('stats').textContent =
          `FPS ${stats.fps} · ${stats.ms.toFixed(1)} ms · ${quality.label} · ` +
          `${engine.getRenderWidth()}x${engine.getRenderHeight()} (${resScale.toFixed(2)}) · draw ${dc} · meshes ${scene.getActiveMeshes().length}` +
          `${mem} · سرعة ${ch.speed.toFixed(1)} م/ث`;
      }
    }
  }

  scene.executeWhenReady(() => {
    $('loading').style.display = 'none';
    requestAnimationFrame(frame);
  });
  window.__game = { engine, scene, ch, camState, settings, colliders, player }; // debugging hook
}

main().catch(showFatal);
