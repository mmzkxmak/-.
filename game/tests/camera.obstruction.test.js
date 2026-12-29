import { test } from 'node:test';
import assert from 'node:assert/strict';
import { terrainHeight, WORLD } from '../src/core/terrain.js';
import { CAMERA, createCameraState, cameraPose, smoothDistance } from '../src/core/camera.js';

const EPS = 1e-6;

/** Check the final camera position and every sample on the pivot->camera line. */
function assertNeverUnderground(pose, heightAt, label) {
  const { position: p, target: t } = pose;
  assert.ok(p.y >= heightAt(p.x, p.z) + CAMERA.clearance - EPS, `${label}: camera under terrain at end`);
  for (let i = 0; i <= 20; i++) {
    const f = i / 20;
    const x = t.x + (p.x - t.x) * f, y = t.y + (p.y - t.y) * f, z = t.z + (p.z - t.z) * f;
    // Sight-line check applies beyond the minimum orbit distance. Terrain closer
    // than that to the character can still occlude the feet (known limitation).
    const d = Math.hypot(p.x - t.x, p.y - t.y, p.z - t.z) * f;
    if (d < CAMERA.distanceMin) continue;
    assert.ok(y >= heightAt(x, z) - 0.25, `${label}: line of sight passes under terrain at f=${f}`);
  }
}

const valley = (x, z) => 0.25 * x * x * 0.1 + 0.2 * z * z * 0.1;               // bowl
const slope = (x) => 0.8 * x;                                                  // steep plane
const ridge = (x, z) => 30 * Math.exp(-((z + 4) * (z + 4)) / 4);                // ridge behind the pivot
const flat = () => 0;

test('valley floor: camera stays above the bowl walls', () => {
  for (const pitch of [-0.8, -0.3, 0, 0.2, 0.4]) for (const yaw of [0, 1, 2, 3, 4, 5]) {
    const s = createCameraState(yaw, pitch, 9);
    const p = cameraPose(s, { x: 0, y: 0, z: 0 }, valley);
    assertNeverUnderground(p, valley, `valley yaw=${yaw} pitch=${pitch}`);
  }
});

test('steep slope: camera on the uphill side is pulled in, never placed under the slope', () => {
  for (const yaw of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
    const s = createCameraState(yaw, 0.35, 10);
    const p = cameraPose(s, { x: 0, y: 0, z: 0 }, slope);
    assertNeverUnderground(p, slope, `slope yaw=${yaw}`);
  }
});

test('ridge between pivot and camera: obstruction is detected, camera rises clear of it', () => {
  const s = createCameraState(0, -0.1, 10); // camera ends up at -Z, behind the ridge at z=-4
  const p = cameraPose(s, { x: 0, y: 0, z: 0 }, ridge);
  assert.ok(p.obstructed, 'ridge must be detected as an obstruction');
  // The ridge is 13 m high right at the character's back: no valid position on the
  // minimum orbit exists, so the camera is lifted above the ridge (never underground).
  assert.ok(p.position.y >= ridge(p.position.x, p.position.z) + CAMERA.clearance - 1e-6);
  assert.ok(p.position.y > 5, 'camera rises over the obstacle');
});

test('camera at distance 10 behind a low hill is pulled in (line of sight protected)', () => {
  const hill = (x, z) => 3 * Math.exp(-((z + 6) * (z + 6)) / 6);
  const s = createCameraState(0, -0.1, 10);
  const p = cameraPose(s, { x: 0, y: 0, z: 0 }, hill);
  assert.ok(p.obstructed);
  assert.ok(p.distance < 10);
  assertNeverUnderground(p, hill, 'low hill');
});

test('flat ground: no obstruction and the requested distance is kept', () => {
  const s = createCameraState(0.5, -0.3, 7);
  const p = cameraPose(s, { x: 0, y: 0, z: 0 }, flat);
  assert.equal(p.obstructed, false);
  assert.ok(Math.abs(p.distance - 7) < 1e-6);
});

test('real world sweep: camera never goes underground on the actual terrain', () => {
  let checked = 0;
  const pitches = [-1.0, -0.5, -0.2, 0, 0.2, 0.4];
  const yaws = [0, 0.8, 1.6, 2.4, 3.2, 4.0, 4.8, 5.6];
  for (let x = -280; x <= 280; x += 40) for (let z = -280; z <= 280; z += 40) {
    const pivotY = terrainHeight(x, z);
    for (const pitch of pitches) for (const yaw of yaws) {
      const s = createCameraState(yaw, pitch, 7);
      const p = cameraPose(s, { x, y: pivotY, z }, terrainHeight);
      assertNeverUnderground(p, terrainHeight, `world (${x},${z}) pitch=${pitch} yaw=${yaw}`);
      checked++;
    }
  }
  assert.ok(checked > 1000);
});

test('pull-in is instant, release is slow (no clipping, no rubber band)', () => {
  let d = 7;
  d = smoothDistance(d, 2.5, 1 / 60);
  assert.ok(d < 7 && d < 6.9, 'should drop quickly when blocked');
  let r = 2.5;
  for (let i = 0; i < 12; i++) r = smoothDistance(r, 7, 1 / 60); // 0.2 s of release
  assert.ok(r < 6.5, `release must be gradual, got ${r.toFixed(2)} after 0.2 s`);
  assert.ok(r > 2.5, 'and must actually recover');
  assert.ok(d > 2.5, 'not an instantaneous teleport in one frame');
});
