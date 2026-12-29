// Headless smoke test of the Babylon.js layer using NullEngine (no GPU needed).
// Verifies: world + player build without errors, water exists only in low basins,
// spawn is dry, and running/jumping keeps the character on the terrain.
import * as BABYLON from '@babylonjs/core';
import assert from 'node:assert/strict';
import { buildWorld } from '../src/engine/world.js';
import { buildPlayer } from '../src/engine/player.js';
import { QUALITY_PRESETS } from '../src/core/settings.js';
import { findSpawn, terrainHeight, fieldHeight, WORLD } from '../src/core/terrain.js';
import { createCharacter, stepCharacter } from '../src/core/character.js';

const engine = new BABYLON.NullEngine();

// ---- Winding regression (root cause of the invisible terrain in debug-5) ----
// Babylon's own ground is front-facing from above; its triangles have cross(e1,e2).y < 0.
const crossY = (P, i, j, k) => {
  const e1 = [P[3 * j] - P[3 * i], P[3 * j + 1] - P[3 * i + 1], P[3 * j + 2] - P[3 * i + 2]];
  const e2 = [P[3 * k] - P[3 * i], P[3 * k + 1] - P[3 * i + 1], P[3 * k + 2] - P[3 * i + 2]];
  return e1[2] * e2[0] - e1[0] * e2[2];
};
{
  const ref = BABYLON.MeshBuilder.CreateGround('ref', { width: 4, height: 4, subdivisions: 3 }, new BABYLON.Scene(engine));
  const rp = ref.getVerticesData('position'), ri = ref.getIndices();
  assert.ok(crossY(rp, ri[0], ri[1], ri[2]) < 0, 'reference: Babylon ground should have cross.y < 0');
}
const scene = new BABYLON.Scene(engine);
const sun = new BABYLON.DirectionalLight('sun', new BABYLON.Vector3(-0.6, -1, -0.45), scene);
const gen = new BABYLON.ShadowGenerator(512, sun);

const { colliders, terrain } = buildWorld(scene, gen, QUALITY_PRESETS.medium);
assert.ok(scene.meshes.length > 100, 'world should contain many meshes');

const water = scene.getMeshByName('water');
assert.ok(water, 'water mesh expected (the world has lakes)');
assert.ok(water.getTotalIndices() > 0);
// Every water vertex must sit on the water level and over a below-level basin.
const pos = water.getVerticesData(BABYLON.VertexBuffer.PositionKind);
for (let i = 0; i < pos.length; i += 3 * 37) {
  assert.equal(pos[i + 1], WORLD.waterLevel);
  assert.ok(terrainHeight(pos[i], pos[i + 2]) < WORLD.waterLevel + 3, 'water must not float over high ground');
}

// Every terrain triangle must have the same orientation as Babylon's ground (faces up).
{
  const P = terrain.getVerticesData('position'), I = terrain.getIndices(), N = terrain.getVerticesData('normal');
  let bad = 0;
  for (let t = 0; t < I.length; t += 3) if (!(crossY(P, I[t], I[t + 1], I[t + 2]) < 0)) bad++;
  assert.equal(bad, 0, `${bad} terrain triangles face downward (would be culled from above)`);
  for (let v = 0; v < N.length; v += 3) assert.ok(N[v + 1] > 0, 'terrain normals must point up');
}

const tb = terrain.getBoundingInfo().boundingBox;
assert.ok(tb.maximum.y - tb.minimum.y > 120, 'terrain must have real relief');

const sp = findSpawn();
assert.ok(terrainHeight(sp.x, sp.z) > WORLD.waterLevel + 2);

const player = buildPlayer(scene, gen);
const ch = createCharacter(sp.x, sp.z);
for (let i = 0; i < 300; i++) {
  stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0, jump: i === 60 }, 1 / 60, colliders);
  player.update(ch, 1 / 60);
  if (i > 130) assert.ok(ch.y >= fieldHeight(ch.x, ch.z) - 1e-6, 'never below terrain');
}
assert.ok(ch.speed > 5, 'character reached run speed');

// Swimming animation path: walk into a lake and animate for several seconds.
{
  let edge = null;
  for (let x = -300; x <= 300 && !edge; x += 2) for (let z = -300; z <= 300 && !edge; z += 2) {
    if (terrainHeight(x, z) < WORLD.waterLevel - 2 && terrainHeight(x - 12, z) > WORLD.waterLevel + 1) edge = { x, z };
  }
  assert.ok(edge, 'lake for swim animation test');
  const sc = createCharacter(edge.x - 12, edge.z);
  for (let i = 0; i < 1200; i++) {
    stepCharacter(sc, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, colliders);
    player.update(sc, 1 / 60);
  }
  assert.ok(sc.swimming, 'should be swimming after walking into the lake');
  assert.ok(Number.isFinite(player.root.position.y));
}
console.log(`smoke OK: ${scene.meshes.length} meshes, water verts ${water.getTotalVertices()}, spawn ${sp.x.toFixed(1)},${sp.z.toFixed(1)}`);
