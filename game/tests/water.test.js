import { test } from 'node:test';
import assert from 'node:assert/strict';
import { terrainHeight, WORLD } from '../src/core/terrain.js';
import { Colliders } from '../src/core/collision.js';
import { createCharacter, stepCharacter, CHARACTER, swimFloatY, environmentAt } from '../src/core/character.js';

// Find a point where the lake bed is deep (swim), with dry land ~8 m away in -X.
function findLakeEdge() {
  for (let x = -300; x <= 300; x += 2) for (let z = -300; z <= 300; z += 2) {
    if (terrainHeight(x, z) < WORLD.waterLevel - 2 && terrainHeight(x - 12, z) > WORLD.waterLevel + 1) {
      return { x, z };
    }
  }
  return null;
}

test('environment classification: land, wading, swimming', () => {
  assert.equal(environmentAt(5), 'land');
  assert.equal(environmentAt(-0.3), 'wade');
  assert.equal(environmentAt(-3), 'swim');
});

test('the character CAN walk into shallow water (no invisible wall)', () => {
  const edge = findLakeEdge();
  assert.ok(edge, 'need a lake for this test');
  const col = new Colliders();
  const ch = createCharacter(edge.x - 12, edge.z);
  const startGround = terrainHeight(ch.x, ch.z);
  for (let i = 0; i < 600; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  assert.ok(ch.x > edge.x - 12 + 2, `should move into the lake, moved ${ch.x - (edge.x - 12)}`);
  assert.ok(startGround > WORLD.waterLevel);
});

test('swimming: floats at the draft depth, never sinks through the lake bed', () => {
  const edge = findLakeEdge();
  const col = new Colliders();
  const ch = createCharacter(edge.x - 12, edge.z);
  for (let i = 0; i < 600; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  // Settle in deep water.
  for (let i = 0; i < 300; i++) {
    stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
    assert.ok(ch.y >= terrainHeight(ch.x, ch.z) - 1e-6, 'never below the lake bed');
  }
  assert.ok(ch.swimming, 'must be in swim state in deep water');
  assert.ok(Math.abs(ch.y - swimFloatY()) < 0.05, `floats at ${ch.y.toFixed(2)}, expected ${swimFloatY()}`);
});

test('swimming is slower than walking on land', () => {
  const edge = findLakeEdge();
  const col = new Colliders();
  const ch = createCharacter(edge.x, edge.z); // deep water
  assert.ok(ch.y !== undefined);
  // Force a swimming state by placing the character deep in water.
  ch.y = swimFloatY();
  for (let i = 0; i < 240; i++) stepCharacter(ch, { joyY: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  assert.ok(ch.swimming, 'should be swimming here');
  assert.ok(ch.speed <= CHARACTER.runSpeed * CHARACTER.swimFactor + 0.05, `swim speed ${ch.speed}`);
});

test('jump in water is a stroke upward (no gravity drop out of the water)', () => {
  const edge = findLakeEdge();
  const col = new Colliders();
  const ch = createCharacter(edge.x, edge.z);
  for (let i = 0; i < 60; i++) stepCharacter(ch, { magnitude: 0 }, 1 / 60, col);
  const before = ch.y;
  stepCharacter(ch, { magnitude: 0, jump: true }, 1 / 60, col);
  for (let i = 0; i < 20; i++) stepCharacter(ch, { magnitude: 0 }, 1 / 60, col);
  assert.ok(ch.y >= before - 1e-6, 'stroke should not sink the character');
  assert.equal(ch.grounded, false, 'in water the character is not standing');
});

test('leaving the water returns the character to land ground', () => {
  const edge = findLakeEdge();
  const col = new Colliders();
  const ch = createCharacter(edge.x - 12, edge.z);
  for (let i = 0; i < 600; i++) stepCharacter(ch, { joyX: 1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  // Swim back out to the dry side.
  for (let i = 0; i < 1500 && environmentAt(terrainHeight(ch.x, ch.z)) !== 'land'; i++) {
    stepCharacter(ch, { joyX: -1, magnitude: 1, cameraYaw: 0 }, 1 / 60, col);
  }
  for (let i = 0; i < 30; i++) stepCharacter(ch, { magnitude: 0 }, 1 / 60, col);
  assert.equal(environmentAt(terrainHeight(ch.x, ch.z)), 'land', 'should reach dry land');
  assert.ok(ch.grounded, 'should stand on land');
  assert.ok(Math.abs(ch.y - terrainHeight(ch.x, ch.z)) < 1e-6);
});
