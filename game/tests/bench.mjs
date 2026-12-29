// Sandbox micro-benchmark (Node, no GPU). Times the CPU work done per frame.
// These are NOT device numbers; the device FPS comes from the in-app stats line.
import * as BABYLON from '@babylonjs/core';
import { buildWorld } from '../src/engine/world.js';
import { QUALITY_PRESETS } from '../src/core/settings.js';
import { fieldHeight, terrainHeight, findSpawn } from '../src/core/terrain.js';
import { cameraPose, createCameraState } from '../src/core/camera.js';
import { createCharacter, stepCharacter } from '../src/core/character.js';

const engine = new BABYLON.NullEngine();
const scene = new BABYLON.Scene(engine);
const sun = new BABYLON.DirectionalLight('s', new BABYLON.Vector3(0, -1, 0), scene);
const gen = new BABYLON.ShadowGenerator(512, sun);
const q = QUALITY_PRESETS.medium;

let t = performance.now();
const { colliders, tiles } = buildWorld(scene, gen, q);
console.log(`buildWorld (medium, node): ${(performance.now() - t).toFixed(0)} ms, tiles ${tiles.length}, circles ${colliders.circles.length}, boxes ${colliders.boxes.length}`);

const N = 200000;
t = performance.now(); let s = 0;
for (let i = 0; i < N; i++) s += terrainHeight((i % 600) - 300, ((i * 7) % 600) - 300);
const exactUs = ((performance.now() - t) * 1000) / N;
t = performance.now();
for (let i = 0; i < N; i++) s += fieldHeight((i % 600) - 300, ((i * 7) % 600) - 300);
const fieldUs = ((performance.now() - t) * 1000) / N;
console.log(`height query: exact ${exactUs.toFixed(2)} us, cached field ${fieldUs.toFixed(3)} us (x${(exactUs / fieldUs).toFixed(0)})`);

const sp = findSpawn();
const ch = createCharacter(sp.x, sp.z);
const cam = createCameraState(0, -0.25, 7);
const pivot = { x: ch.x, y: ch.y, z: ch.z };
t = performance.now();
for (let i = 0; i < 5000; i++) cameraPose(cam, pivot, fieldHeight);
console.log(`camera solve: ${(((performance.now() - t) * 1000) / 5000).toFixed(1)} us per call`);

t = performance.now();
for (let i = 0; i < 5000; i++) stepCharacter(ch, { joyX: 0, joyY: 1, magnitude: 1, cameraYaw: i * 0.001 }, 1 / 60, colliders);
console.log(`character step (moving): ${(((performance.now() - t) * 1000) / 5000).toFixed(1)} us`);
t = performance.now();
for (let i = 0; i < 5000; i++) stepCharacter(ch, { magnitude: 0 }, 1 / 60, colliders);
console.log(`character step (stationary): ${(((performance.now() - t) * 1000) / 5000).toFixed(1)} us`);
