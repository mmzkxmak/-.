import * as BABYLON from '@babylonjs/core';
import './style.css';
import { WORLD } from './core/terrain.js';
import { createCharacter, stepCharacter } from './core/character.js';
import { Colliders } from './core/collision.js';
import { QUALITY_PRESETS, FPS_OPTIONS, loadSettings, saveSettings } from './core/settings.js';
import { buildWorld } from './engine/world.js';
import { buildPlayer } from './engine/player.js';
import { InputManager } from './engine/input.js';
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
  const engine = new BABYLON.Engine(canvas, false, {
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

  // ---------- Lights & shadows (daylight, sun direction fixed) ----------
  const sunDir = new BABYLON.Vector3(-0.6, -1, -0.45).normalize();
  const hemi = new BABYLON.HemisphericLight('hemi', new BABYLON.Vector3(0, 1, 0), scene);
  hemi.intensity = 0.55;
  hemi.groundColor = new BABYLON.Color3(0.35, 0.3, 0.22);
  const sun = new BABYLON.DirectionalLight('sun', sunDir.clone(), scene);
  sun.intensity = 1.25;
  sun.diffuse = new BABYLON.Color3(1.0, 0.96, 0.88);
  // Shadow frustum follows the player (set each frame) to keep shadows sharp.
  sun.autoUpdateExtends = false;
  const SHADOW_HALF = 55;
  sun.orthoLeft = -SHADOW_HALF; sun.orthoRight = SHADOW_HALF;
  sun.orthoBottom = -SHADOW_HALF; sun.orthoTop = SHADOW_HALF;
  sun.shadowMinZ = 1; sun.shadowMaxZ = 260;

  const shadowSize = Math.min(quality.shadowMap, engine.getCaps().maxTextureSize || 2048);
  const shadowGen = new BABYLON.ShadowGenerator(shadowSize, sun);
  shadowGen.usePercentageCloserFiltering = quality.shadowPCF;
  shadowGen.bias = 0.0006;
  shadowGen.normalBias = 0.02;
  shadowGen.darkness = 0.35;

  // ---------- World ----------
  const { colliders, terrain } = buildWorld(scene, shadowGen, quality);
  terrain.freezeWorldMatrix();

  // ---------- Player ----------
  const player = buildPlayer(scene, shadowGen);
  const ch = createCharacter(WORLD.spawn.x, WORLD.spawn.z);

  // ---------- Camera (third-person, orbit around player) ----------
  const camera = new BABYLON.ArcRotateCamera('cam', -Math.PI / 2, 1.1, 7, new BABYLON.Vector3(0, 2, 0), scene);
  camera.lowerRadiusLimit = 2.5;
  camera.upperRadiusLimit = 18;
  camera.lowerBetaLimit = 0.25;
  camera.upperBetaLimit = 1.42;
  camera.minZ = 0.3;
  camera.maxZ = 900;
  camera.fov = 0.9;
  // Input is handled by InputManager (touch first), so the camera controls are not attached.

  // Post-processing: anti-aliasing & FXAA per quality.
  if (quality.fxaa || quality.msaa > 1) {
    try {
      const pipe = new BABYLON.DefaultRenderingPipeline('pipe', true, scene, [camera]);
      pipe.samples = quality.msaa;
      pipe.fxaaEnabled = quality.fxaa;
      pipe.imageProcessingEnabled = true;
    } catch (e) {
      console.warn('post-processing unavailable', e);
    }
  }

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

  // Settings panel.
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
    // Quality affects world geometry and shadow maps, so reload to rebuild.
    location.reload();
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

  // ---------- Frame loop with optional FPS cap ----------
  const stats = { frames: 0, acc: 0, fps: 0, ms: 0 };
  const tmp = new BABYLON.Vector3();
  let last = 0;

  function update(dt) {
    // Camera controls from touch/mouse.
    const cam = input.consumeCamera();
    camera.alpha -= cam.yaw;
    camera.beta = Math.min(camera.upperBetaLimit, Math.max(camera.lowerBetaLimit, camera.beta + cam.pitch));
    camera.radius = Math.min(camera.upperRadiusLimit, Math.max(camera.lowerRadiusLimit, camera.radius + cam.zoom * 0.5));

    // Movement relative to where the camera looks.
    const forward = BABYLON.Vector3.Zero();
    const target = new BABYLON.Vector3(ch.x, ch.y + 1.4, ch.z);
    forward.copyFrom(target).subtractInPlace(camera.position);
    forward.y = 0;
    forward.normalize();
    const right = BABYLON.Vector3.Cross(BABYLON.Vector3.Up(), forward);

    const mv = input.readMove();
    const dirX = right.x * mv.x + forward.x * mv.y;
    const dirZ = right.z * mv.x + forward.z * mv.y;
    stepCharacter(ch, { dirX, dirZ, magnitude: mv.magnitude, jump: input.consumeJump() }, dt, colliders);

    player.update(ch, dt);

    // Smooth camera follow.
    tmp.set(ch.x, ch.y + 1.4, ch.z);
    camera.target.x += (tmp.x - camera.target.x) * Math.min(1, dt * 12);
    camera.target.y += (tmp.y - camera.target.y) * Math.min(1, dt * 12);
    camera.target.z += (tmp.z - camera.target.z) * Math.min(1, dt * 12);

    // Keep the sun's shadow box centred on the player.
    const sd = sunDir;
    sun.position.set(ch.x - sd.x * 120, ch.y - sd.y * 120 + 20, ch.z - sd.z * 120);
  }

  function frame(now) {
    requestAnimationFrame(frame);
    const target = settings.fps;
    if (target > 0) {
      const interval = 1000 / target;
      if (last && now - last < interval - 1.5) return; // frame cap
    }
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
    const frameMs = last ? now - last : 16.7;
    last = now;

    update(dt);
    engine.beginFrame();
    scene.render();
    engine.endFrame();

    // FPS / frame time counter once per second.
    stats.frames++;
    stats.acc += frameMs;
    if (stats.acc >= 1000) {
      stats.fps = Math.round((stats.frames * 1000) / stats.acc);
      stats.ms = stats.acc / stats.frames;
      stats.frames = 0;
      stats.acc = 0;
      if (settings.showStats) {
        $('stats').textContent =
          `FPS ${stats.fps} · ${stats.ms.toFixed(1)} ms · ${quality.label} · ` +
          `الحركة ${ch.speed.toFixed(1)} م/ث · الارتفاع ${ch.y.toFixed(1)} م · ` +
          `مواد ${scene.materials.length} · شخصيات 1`;
      }
    }
  }

  // Remove the loading screen once the first frame is ready.
  scene.executeWhenReady(() => {
    $('loading').style.display = 'none';
    requestAnimationFrame(frame);
  });
  window.__game = { engine, scene, ch, settings, colliders }; // for debugging/tests
}

main().catch(showFatal);
