// Headless smoke test of the Babylon.js layer using NullEngine (no GPU needed).
// Verifies: world + player build without errors, water exists only in low basins,
// spawn is dry, and running/jumping keeps the character on the terrain.
import * as BABYLON from '@babylonjs/core';
import assert from 'node:assert/strict';
import { buildWorld } from '../src/engine/world.js';
import { buildPlayer } from '../src/engine/player.js';
import { QUALITY_PRESETS } from '../src/core/settings.js';
import { findSpawn, terrainHeight, WORLD } from '../src/core/terrain.js';
import { createCharacter, stepCharacter } from '../src/core/character.js';

const engine = new BABYLON.NullEngine();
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

const tb = terrain.getBoundingInfo().boundingBox;
assert.ok(tb.maximum.y - tb.minimum.y > 120, 'terrain must have real relief');

const sp = findSpawn();
assert.ok(terrainHeight(sp.x, sp.z) > WORLD.waterLevel + 2);

const player = buildPlayer(scene, gen);
const ch = createCharacter(sp.x, sp.z);
for (let i = 0; i < 300; i++) {
  stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0, jump: i === 60 }, 1 / 60, colliders);
  player.update(ch, 1 / 60);
  if (i > 130) assert.ok(ch.y >= terrainHeight(ch.x, ch.z) - 1e-6, 'never below terrain');
}
assert.ok(ch.speed > 5, 'character reached run speed');
console.log(`smoke OK: ${scene.meshes.length} meshes, water verts ${water.getTotalVertices()}, spawn ${sp.x.toFixed(1)},${sp.z.toFixed(1)}`);
