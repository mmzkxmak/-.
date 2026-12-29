import { test } from 'node:test';
import assert from 'node:assert/strict';
import { terrainHeight, WORLD, isDeepWater, inCity, seededRandom } from '../src/core/terrain.js';
import { Colliders } from '../src/core/collision.js';
import { createCharacter, stepCharacter, CHARACTER } from '../src/core/character.js';
import { sanitizeSettings, QUALITY_PRESETS, FPS_OPTIONS } from '../src/core/settings.js';

test('terrain heights are finite across the whole world', () => {
  for (let x = -320; x <= 320; x += 8) {
    for (let z = -320; z <= 320; z += 8) {
      assert.ok(Number.isFinite(terrainHeight(x, z)), `bad height at ${x},${z}`);
    }
  }
});

test('spawn point is dry land', () => {
  assert.ok(terrainHeight(WORLD.spawn.x, WORLD.spawn.z) > WORLD.waterLevel + 0.5);
  assert.equal(isDeepWater(WORLD.spawn.x, WORLD.spawn.z), false);
});

test('city plateau is flat', () => {
  const c = WORLD.city;
  const h0 = terrainHeight(c.x, c.z);
  for (let dx = -20; dx <= 20; dx += 4) {
    for (let dz = -20; dz <= 20; dz += 4) {
      assert.ok(Math.abs(terrainHeight(c.x + dx, c.z + dz) - h0) < 0.01);
    }
  }
  assert.ok(inCity(c.x, c.z));
  assert.ok(!inCity(WORLD.spawn.x, WORLD.spawn.z));
});

test('mountains exist and are much higher than the plains', () => {
  let maxH = -Infinity;
  for (let x = -320; x <= 320; x += 4) {
    for (let z = -320; z <= 320; z += 4) maxH = Math.max(maxH, terrainHeight(x, z));
  }
  assert.ok(maxH > 60, `expected mountains above 60m, got ${maxH.toFixed(1)}`);
});

test('some water exists in the world (lakes/sea)', () => {
  let found = false;
  for (let x = -320; x <= 320 && !found; x += 4) {
    for (let z = -320; z <= 320 && !found; z += 4) if (isDeepWater(x, z)) found = true;
  }
  assert.ok(found);
});

test('colliders push circular bodies out of circles and boxes', () => {
  const col = new Colliders();
  col.addCircle(0, 0, 1);
  let p = col.resolve(0.5, 0, 0.4);
  assert.ok(Math.hypot(p.x, p.z) >= 1.4 - 1e-6);

  const col2 = new Colliders();
  col2.addBox(10, 0, 2, 2); // spans x 8..12
  p = col2.resolve(7.9, 0, 0.4);
  assert.ok(p.x <= 7.6 + 1e-9, `expected x<=7.6 got ${p.x}`);
  p = col2.resolve(10, 0, 0.4); // centre inside box -> exit a face
  assert.ok(p.x <= 7.6 + 1e-9 || p.x >= 12.4 - 1e-9 || p.z <= -2.4 + 1e-9 || p.z >= 2.4 - 1e-9);
});

test('character stays on the ground and jumps then lands', () => {
  const col = new Colliders();
  const ch = createCharacter(0, 0);
  ch.x = WORLD.spawn.x; ch.z = WORLD.spawn.z; ch.y = terrainHeight(ch.x, ch.z);
  const ground = terrainHeight(ch.x, ch.z);
  stepCharacter(ch, { magnitude: 0, jump: true }, 1 / 60, col);
  assert.ok(ch.vy > 0, 'jump should give upward velocity');
  let maxY = ch.y;
  for (let i = 0; i < 240; i++) {
    stepCharacter(ch, { magnitude: 0 }, 1 / 60, col);
    maxY = Math.max(maxY, ch.y);
  }
  assert.ok(maxY > ground + 0.5, 'jump should rise above ground');
  assert.ok(ch.grounded, 'should land');
  assert.ok(Math.abs(ch.y - terrainHeight(ch.x, ch.z)) < 1e-6);
});

test('walking moves the character in the requested direction and respects obstacles', () => {
  const col = new Colliders();
  const ch = createCharacter(WORLD.spawn.x, WORLD.spawn.z);
  col.addCircle(ch.x + 3, ch.z, 0.5); // wall ahead along +x
  const start = { x: ch.x, z: ch.z };
  for (let i = 0; i < 120; i++) stepCharacter(ch, { dirX: 1, dirZ: 0, magnitude: 1 }, 1 / 60, col);
  assert.ok(ch.x > start.x + 0.5, 'should move forward');
  assert.ok(ch.x < start.x + 3 - 0.5 - CHARACTER.radius + 0.01, 'should not pass through the obstacle');
});

test('character cannot walk into deep water', () => {
  // Find a deep-water point and approach it from a dry tile.
  let target = null;
  outer: for (let x = -300; x <= 300; x += 4) {
    for (let z = -300; z <= 300; z += 4) {
      if (isDeepWater(x, z) && !isDeepWater(x - 8, z)) { target = { x, z }; break outer; }
    }
  }
  assert.ok(target, 'need a lake edge for this test');
  const col = new Colliders();
  const ch = createCharacter(target.x - 8, target.z);
  ch.y = terrainHeight(ch.x, ch.z);
  for (let i = 0; i < 300; i++) stepCharacter(ch, { dirX: 1, dirZ: 0, magnitude: 1 }, 1 / 60, col);
  assert.equal(isDeepWater(ch.x, ch.z), false);
});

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
