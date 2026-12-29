import { test } from 'node:test';
import assert from 'node:assert/strict';
import { terrainHeight, slopeAt, WORLD, isDeepWater, isWaterAt, inCity, findSpawn, seededRandom } from '../src/core/terrain.js';
import { Colliders } from '../src/core/collision.js';
import { createCharacter, stepCharacter, joystickToWorldDirection, CHARACTER } from '../src/core/character.js';
import {
  CAMERA, createCameraState, applyCameraInput, smoothCamera, cameraPose, cameraForward, cameraRight,
} from '../src/core/camera.js';
import { sanitizeSettings, QUALITY_PRESETS, FPS_OPTIONS } from '../src/core/settings.js';

// ---------- Terrain: measured properties of the world ----------

function sampleWorld(step = 8) {
  const out = { n: 0, water: 0, steep: 0, maxH: -Infinity, minH: Infinity, mountain: 0 };
  for (let x = -320; x <= 320; x += step) {
    for (let z = -320; z <= 320; z += step) {
      const h = terrainHeight(x, z);
      out.n++;
      if (h < WORLD.waterLevel) out.water++;
      if (h > 100) out.mountain++;
      if (slopeAt(x, z, 1) > 0.5) out.steep++;
      out.maxH = Math.max(out.maxH, h);
      out.minH = Math.min(out.minH, h);
    }
  }
  return out;
}

test('terrain heights are finite across the whole world', () => {
  for (let x = -320; x <= 320; x += 8) for (let z = -320; z <= 320; z += 8) {
    assert.ok(Number.isFinite(terrainHeight(x, z)));
  }
});

test('water covers only a minority of the world (not the whole map)', () => {
  const s = sampleWorld();
  const pct = (100 * s.water) / s.n;
  assert.ok(pct > 5 && pct < 25, `water coverage ${pct.toFixed(1)}% should be between 5% and 25%`);
});

test('terrain has real relief: mountains above 100 m and many steep slopes', () => {
  const s = sampleWorld();
  assert.ok(s.maxH > 100, `max height ${s.maxH.toFixed(0)} m`);
  assert.ok(s.mountain > 0);
  assert.ok((100 * s.steep) / s.n > 15, 'at least 15% of the world should be steep');
  assert.ok(s.maxH - s.minH > 120, 'total relief should exceed 120 m');
});

test('spawn point is dry, gently sloped and outside the city', () => {
  const sp = findSpawn();
  assert.ok(terrainHeight(sp.x, sp.z) > WORLD.waterLevel + 2, 'spawn must be above water');
  assert.ok(slopeAt(sp.x, sp.z, 2) < 0.3, 'spawn must be gentle');
  assert.equal(inCity(sp.x, sp.z), false);
});

test('city plateau is flat and dry', () => {
  const c = WORLD.city;
  const h0 = terrainHeight(c.x, c.z);
  assert.ok(h0 > WORLD.waterLevel + 2);
  for (let dx = -20; dx <= 20; dx += 4) for (let dz = -20; dz <= 20; dz += 4) {
    assert.ok(Math.abs(terrainHeight(c.x + dx, c.z + dz) - h0) < 0.01);
  }
});

test('isWaterAt agrees with terrain height (water only where terrain is below level)', () => {
  for (let x = -200; x <= 200; x += 20) for (let z = -200; z <= 200; z += 20) {
    assert.equal(isWaterAt(x, z), terrainHeight(x, z) < WORLD.waterLevel);
  }
});

// ---------- Camera: vertical direction, clamping, smoothing, terrain clearance ----------

test('swipe UP (dy < 0) makes the camera look UP', () => {
  const s = createCameraState(0, -0.2);
  applyCameraInput(s, { dy: -40 });
  assert.ok(s.targetPitch > -0.2, 'pitch must increase when swiping up');
});

test('swipe DOWN (dy > 0) makes the camera look DOWN', () => {
  const s = createCameraState(0, 0);
  applyCameraInput(s, { dy: 40 });
  assert.ok(s.targetPitch < 0, 'pitch must decrease when swiping down');
});

test('pitch is clamped (no flipping over the top or under the feet)', () => {
  const s = createCameraState(0, 0);
  applyCameraInput(s, { dy: -100000 });
  assert.equal(s.targetPitch, CAMERA.pitchMax);
  applyCameraInput(s, { dy: 100000 });
  assert.equal(s.targetPitch, CAMERA.pitchMin);
});

test('swipe right turns the view right (yaw increases, right vector follows)', () => {
  const s = createCameraState(0, 0);
  applyCameraInput(s, { dx: 30 });
  assert.ok(s.targetYaw > 0);
  // At yaw 0 the camera looks +Z and its right vector is +X (left-handed Babylon space).
  const r = cameraRight(0);
  assert.ok(Math.abs(r.x - 1) < 1e-9 && Math.abs(r.z) < 1e-9);
  const f = cameraForward(0);
  assert.ok(Math.abs(f.z - 1) < 1e-9 && Math.abs(f.x) < 1e-9);
});

test('camera rotation is smooth: rendered value approaches the target gradually', () => {
  const s = createCameraState(0, 0);
  applyCameraInput(s, { dx: 200 });
  smoothCamera(s, 1 / 60);
  assert.ok(s.yaw > 0 && s.yaw < s.targetYaw, 'should not jump straight to the target');
  for (let i = 0; i < 600; i++) smoothCamera(s, 1 / 60);
  assert.ok(Math.abs(s.yaw - s.targetYaw) < 1e-3, 'should converge');
});

test('camera smoothing is frame-rate independent', () => {
  const a = createCameraState(0, 0);
  const b = createCameraState(0, 0);
  applyCameraInput(a, { dx: 200 });
  applyCameraInput(b, { dx: 200 });
  for (let i = 0; i < 60; i++) smoothCamera(a, 1 / 60);
  for (let i = 0; i < 120; i++) smoothCamera(b, 1 / 120);
  assert.ok(Math.abs(a.yaw - b.yaw) < 1e-6);
});

test('camera pose looks at the pivot and sits behind it along the view direction', () => {
  const s = createCameraState(0.7, -0.3, 7);
  const pivot = { x: 10, y: 5, z: -4 };
  const p = cameraPose(s, pivot, () => -100); // flat, far below: no clearance issues
  assert.ok(Math.abs(p.target.y - (pivot.y + CAMERA.pivotHeight)) < 1e-9);
  const dx = p.target.x - p.position.x, dy = p.target.y - p.position.y, dz = p.target.z - p.position.z;
  assert.ok(Math.abs(Math.hypot(dx, dy, dz) - 7) < 1e-9, 'camera at requested distance');
  // View direction from camera to target has the expected yaw and pitch.
  assert.ok(Math.abs(Math.atan2(dx, dz) - 0.7) < 1e-9);
  assert.ok(Math.abs(Math.asin(dy / 7) - (-0.3)) < 1e-9);
});

test('camera pitched UP sits below the pivot (so the view tilts upward)', () => {
  const s = createCameraState(0, 0.3, 7);
  const p = cameraPose(s, { x: 0, y: 10, z: 0 }, () => -100);
  assert.ok(p.position.y < p.target.y);
});

test('camera never goes under the terrain (slides closer to the pivot)', () => {
  const s = createCameraState(0, 0.4, 10);
  const ground = 50;
  const p = cameraPose(s, { x: 0, y: 50, z: 0 }, () => ground);
  assert.ok(p.position.y >= ground + CAMERA.clearance - 1e-6 || p.distance <= CAMERA.distanceMin + 1e-9);
  assert.ok(p.distance < 10, 'distance must shrink to keep the camera above ground');
});

// ---------- Movement: four directions, camera-relative, smoothing, timing ----------

test('joystick directions map correctly at camera yaw 0', () => {
  const up = joystickToWorldDirection(0, 1, 0);
  const down = joystickToWorldDirection(0, -1, 0);
  const right = joystickToWorldDirection(1, 0, 0);
  const left = joystickToWorldDirection(-1, 0, 0);
  assert.ok(Math.abs(up.z - 1) < 1e-9 && Math.abs(up.x) < 1e-9, 'up = forward (+Z)');
  assert.ok(Math.abs(down.z + 1) < 1e-9, 'down = backward (-Z)');
  assert.ok(Math.abs(right.x - 1) < 1e-9, 'right = +X');
  assert.ok(Math.abs(left.x + 1) < 1e-9, 'left = -X');
});

test('joystick directions are relative to camera yaw (rotating camera rotates movement)', () => {
  const yaw = Math.PI / 2; // camera looks +X now
  const up = joystickToWorldDirection(0, 1, yaw);
  assert.ok(Math.abs(up.x - 1) < 1e-9 && Math.abs(up.z) < 1e-9, 'forward follows camera');
  const right = joystickToWorldDirection(1, 0, yaw);
  assert.ok(Math.abs(right.z + 1) < 1e-9, 'screen-right when looking +X is -Z');
});

test('joystick direction is a unit vector and zero input gives zero', () => {
  const d = joystickToWorldDirection(0.6, 0.8, 0.3);
  assert.ok(Math.abs(Math.hypot(d.x, d.z) - 1) < 1e-9);
  assert.deepEqual(joystickToWorldDirection(0, 0, 1), { x: 0, z: 0 });
});

test('character accelerates smoothly (not instantly) and then reaches walk speed', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  const input = { joyX: 0, joyY: 0.5, magnitude: 0.5, cameraYaw: 0 };
  stepCharacter(ch, input, 1 / 60, col);
  assert.ok(ch.speed < 0.5, 'first frame must not jump to full speed');
  for (let i = 0; i < 180; i++) stepCharacter(ch, input, 1 / 60, col);
  const target = CHARACTER.walkSpeed * (0.3 + 0.7 * 0.5);
  assert.ok(Math.abs(ch.speed - target) < 0.05, `speed ${ch.speed} should approach ${target}`);
});

test('character decelerates smoothly when the stick is released', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  for (let i = 0; i < 120; i++) stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  const before = ch.speed;
  stepCharacter(ch, { magnitude: 0, cameraYaw: 0 }, 1 / 60, col);
  assert.ok(ch.speed < before && ch.speed > 0, 'slows down gradually');
});

test('movement is frame-rate independent (60 FPS vs 120 FPS give the same distance)', () => {
  const run = (fps) => {
    const col = new Colliders();
    const ch = createCharacter(WORLD.city.x, WORLD.city.z);
    const dt = 1 / fps;
    for (let i = 0; i < fps * 2; i++) stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0 }, dt, col);
    return ch.z - WORLD.city.z;
  };
  const d60 = run(60), d120 = run(120), d30 = run(30);
  assert.ok(Math.abs(d60 - d120) / d120 < 0.02, `60fps ${d60} vs 120fps ${d120}`);
  assert.ok(Math.abs(d30 - d120) / d120 < 0.03, `30fps ${d30} vs 120fps ${d120}`);
});

test('character turns smoothly toward its direction of travel', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  for (let i = 0; i < 30; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  const first = ch.yaw;
  for (let i = 0; i < 120; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  assert.ok(Math.abs(ch.yaw - Math.PI / 2) < 0.05, `should face +X (π/2), got ${ch.yaw}`);
  assert.ok(first < ch.yaw + 1e-9, 'turning is gradual and monotonic');
});

test('jump rises, then lands back on the terrain', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  const ground = terrainHeight(ch.x, ch.z);
  stepCharacter(ch, { magnitude: 0, jump: true }, 1 / 60, col);
  assert.ok(ch.vy > 0);
  let maxY = ch.y;
  for (let i = 0; i < 240; i++) { stepCharacter(ch, { magnitude: 0 }, 1 / 60, col); maxY = Math.max(maxY, ch.y); }
  assert.ok(maxY > ground + 0.5, 'should rise');
  assert.ok(ch.grounded);
  assert.ok(Math.abs(ch.y - terrainHeight(ch.x, ch.z)) < 1e-6, 'standing exactly on terrain');
});

test('colliders block movement and the character slides along a wall', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  col.addBox(WORLD.city.x + 3, WORLD.city.z, 0.5, 20); // long wall in +X direction
  const startX = ch.x;
  for (let i = 0; i < 120; i++) stepCharacter(ch, { joyX: 1, joyY: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  assert.ok(ch.x < WORLD.city.x + 3 - 0.5, 'must not pass through the wall');
  assert.ok(ch.z > WORLD.city.z + 1, 'must slide along the wall (+Z)');
  assert.ok(ch.x > startX - 1e-9);
});

test('character cannot walk into deep water', () => {
  let target = null;
  outer: for (let x = -300; x <= 300; x += 4) for (let z = -300; z <= 300; z += 4) {
    if (isDeepWater(x, z) && !isDeepWater(x - 8, z)) { target = { x, z }; break outer; }
  }
  assert.ok(target, 'need a lake edge for this test');
  const col = new Colliders();
  const ch = createCharacter(target.x - 8, target.z);
  for (let i = 0; i < 400; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  assert.equal(isDeepWater(ch.x, ch.z), false);
});

// ---------- Collision primitives ----------

test('colliders push circular bodies out of circles and boxes', () => {
  const col = new Colliders();
  col.addCircle(0, 0, 1);
  let p = col.resolve(0.5, 0, 0.4);
  assert.ok(Math.hypot(p.x, p.z) >= 1.4 - 1e-6);
  const col2 = new Colliders();
  col2.addBox(10, 0, 2, 2);
  p = col2.resolve(7.9, 0, 0.4);
  assert.ok(p.x <= 7.6 + 1e-9);
});

// ---------- Misc ----------

test('seeded random is deterministic', () => {
  const a = seededRandom(42), b = seededRandom(42);
  for (let i = 0; i < 10; i++) assert.equal(a(), b());
});

test('settings sanitisation rejects invalid values', () => {
  const s = sanitizeSettings({ quality: 'bogus', fps: 77, sound: 1 });
  assert.ok(QUALITY_PRESETS[s.quality]);
  assert.ok(FPS_OPTIONS.some((o) => o.value === s.fps));
  assert.equal(s.sound, true);
});

test('walking on flat ground never produces air frames (no micro-air jitter)', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.city.x, WORLD.city.z);
  let airFrames = 0;
  for (let i = 0; i < 300; i++) {
    stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
    if (i > 30 && !ch.grounded) airFrames++;
  }
  assert.equal(airFrames, 0, 'flat ground must never produce air frames while walking');
});
