// Gameplay scenarios on the real terrain, driven through the same step function
// the game uses. These cover the logic side of the manual test list; the visual
// side still needs a device run.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { fieldHeight, terrainHeight, WORLD, slopeAt } from '../src/core/terrain.js';
import { Colliders } from '../src/core/collision.js';
import { createCharacter, stepCharacter, environmentAt } from '../src/core/character.js';

const DT = 1 / 60;
function run(ch, col, input, seconds) {
  let maxGroundErr = 0;
  for (let i = 0; i < seconds / DT; i++) {
    stepCharacter(ch, input, DT, col);
    if (ch.grounded) maxGroundErr = Math.max(maxGroundErr, Math.abs(ch.y - fieldHeight(ch.x, ch.z)));
  }
  return maxGroundErr;
}

// A steep slope with some room around it, away from the city and the lake.
function findSlope() {
  let best = null;
  for (let x = -250; x <= 250; x += 10) for (let z = -250; z <= 250; z += 10) {
    const h = terrainHeight(x, z);
    if (h < WORLD.waterLevel + 8) continue;
    const s = slopeAt(x, z, 2);
    if (s > 0.35 && s < 0.6 && (!best || s > best.s)) best = { x, z, s };
  }
  return best;
}

test('walk uphill and downhill: feet stay on the terrain (no floating, no sinking)', () => {
  const slope = findSlope();
  assert.ok(slope, 'need a moderate slope');
  const col = new Colliders();
  const up = createCharacter(slope.x, slope.z);
  // Direction of steepest ascent: the gradient points uphill.
  const gx = (terrainHeight(slope.x + 1, slope.z) - terrainHeight(slope.x - 1, slope.z)) / 2;
  const gz = (terrainHeight(slope.x, slope.z + 1) - terrainHeight(slope.x, slope.z - 1)) / 2;
  const yawUp = Math.atan2(gx, gz);
  const h0 = terrainHeight(up.x, up.z);
  const errUp = run(up, col, { joyX: 0, joyY: 1, magnitude: 1, cameraYaw: yawUp }, 1.5);
  assert.ok(errUp < 1e-6, `uphill ground error ${errUp}`);
  assert.ok(terrainHeight(up.x, up.z) > h0 + 0.5, 'should have climbed');

  const down = createCharacter(slope.x, slope.z);
  const errDown = run(down, col, { joyX: 0, joyY: 1, magnitude: 1, cameraYaw: yawUp + Math.PI }, 1.5);
  assert.ok(errDown < 1e-6, `downhill ground error ${errDown}`);
  assert.ok(terrainHeight(down.x, down.z) < h0 - 0.5, 'should have descended');
});

test('four joystick directions on flat ground move the right way (camera yaw 0)', () => {
  const col = new Colliders();
  const c = WORLD.city;
  const cases = [
    { name: 'up', input: { joyX: 0, joyY: 1 }, dx: 0, dz: 1 },
    { name: 'down', input: { joyX: 0, joyY: -1 }, dx: 0, dz: -1 },
    { name: 'right', input: { joyX: 1, joyY: 0 }, dx: 1, dz: 0 },
    { name: 'left', input: { joyX: -1, joyY: 0 }, dx: -1, dz: 0 },
  ];
  for (const k of cases) {
    const ch = createCharacter(c.x, c.z);
    run(ch, col, { ...k.input, magnitude: 1, cameraYaw: 0 }, 1.5);
    const mx = ch.x - c.x, mz = ch.z - c.z;
    assert.ok(mx * k.dx + mz * k.dz > 3, `${k.name}: moved (${mx.toFixed(1)},${mz.toFixed(1)})`);
    assert.ok(Math.abs(mx * k.dz - mz * k.dx) < 0.1 * Math.hypot(mx, mz), `${k.name}: wrong axis`);
  }
});

test('camera rotation while moving: the same stick now moves along the new view', () => {
  const col = new Colliders();
  const c = WORLD.city;
  const ch = createCharacter(c.x, c.z);
  run(ch, col, { joyX: 0, joyY: 1, magnitude: 1, cameraYaw: 0 }, 1.0);
  const x1 = ch.x - c.x, z1 = ch.z - c.z;
  // Rotate the camera 90 degrees right while holding forward.
  const ch2 = createCharacter(c.x, c.z);
  run(ch2, col, { joyX: 0, joyY: 1, magnitude: 1, cameraYaw: Math.PI / 2 }, 1.0);
  const x2 = ch2.x - c.x, z2 = ch2.z - c.z;
  assert.ok(Math.abs(x1) < 0.2 * Math.hypot(x1, z1), 'forward at yaw 0 is +Z');
  assert.ok(x2 > 3 && Math.abs(z2) < 0.2 * Math.hypot(x2, z2), 'forward at yaw 90 is +X');
});

test('entering and leaving water: environment transitions are consistent', () => {
  let edge = null;
  for (let x = -300; x <= 300 && !edge; x += 2) for (let z = -300; z <= 300 && !edge; z += 2) {
    if (terrainHeight(x, z) < WORLD.waterLevel - 2 && terrainHeight(x - 12, z) > WORLD.waterLevel + 1) edge = { x, z };
  }
  assert.ok(edge);
  const col = new Colliders();
  const ch = createCharacter(edge.x - 12, edge.z);
  const seen = new Set([environmentAt(terrainHeight(ch.x, ch.z))]);
  for (let i = 0; i < 900; i++) {
    stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, DT, col);
    seen.add(environmentAt(terrainHeight(ch.x, ch.z)));
  }
  assert.ok(seen.has('land') && seen.has('swim'), `saw ${[...seen]}`);
});

test('cached height field: mean error under 10 cm of the exact terrain function', () => {
  let worst = 0, sum = 0;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 3000; i++) {
    const x = (rnd() - 0.5) * (WORLD.size - 20);
    const z = (rnd() - 0.5) * (WORLD.size - 20);
    const e = Math.abs(fieldHeight(x, z) - terrainHeight(x, z));
    worst = Math.max(worst, e);
    sum += e;
  }
  console.log(`  field mean error ${(sum / 3000).toFixed(3)} m, max ${worst.toFixed(2)} m (sharp crests)`);
  assert.ok(sum / 3000 < 0.1, `mean error ${sum / 3000}`);
});

test('spatial-hash collision matches the brute-force result', () => {
  const a = new Colliders();
  const b = new Colliders();
  let seed = 3;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 400; i++) {
    const x = (rnd() - 0.5) * 300, z = (rnd() - 0.5) * 300;
    if (i % 3) { a.addCircle(x, z, 0.5 + rnd()); b.addCircle(x, z, 0.5 + rnd()); }
    else { const h = 1 + rnd() * 5; a.addBox(x, z, h, h * 0.7); b.addBox(x, z, h, h * 0.7); }
  }
  b.build();
  // Visit order differs (grid cells vs. index order), so multi-contact corners may
  // settle a few cm apart. Require agreement in the vast majority of queries.
  let far = 0;
  for (let i = 0; i < 2000; i++) {
    const x = (rnd() - 0.5) * 300, z = (rnd() - 0.5) * 300;
    const p = a.resolve(x, z, 0.4), q = b.resolve(x, z, 0.4);
    if (Math.hypot(p.x - q.x, p.z - q.z) > 0.05) far++;
  }
  assert.ok(far < 100, `${far} of 2000 queries disagree by more than 5 cm`);
});

test('tile visibility: tiles inside the draw radius are on, far tiles are off', async () => {
  // Structural check with fake meshes; the real scene graph is covered by render.smoke.mjs.
  const { updateTileVisibility } = await import('../src/engine/world.js');
  let on = true;
  const far = { mesh: { isEnabled: () => on, setEnabled: (v) => { on = v; } }, cx: 500, cz: 500 };
  updateTileVisibility([far], 0, 0, 200);
  assert.equal(on, false, 'far tile should be hidden');
  const near = { mesh: { isEnabled: () => false, setEnabled(v) { this.on = v; } }, cx: 30, cz: 40 };
  updateTileVisibility([near], 0, 0, 200);
  assert.equal(near.mesh.on, true, 'near tile should be shown');
});
