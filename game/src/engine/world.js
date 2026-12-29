// Babylon.js world builder: terrain mesh, water (only where terrain is below
// the water level), instanced vegetation and rocks, and the city.
import * as BABYLON from '@babylonjs/core';
import { WORLD, terrainHeight, seededRandom, inCity } from '../core/terrain.js';
import { Colliders } from '../core/collision.js';

const rgb = (r, g, b) => new BABYLON.Color3(r, g, b);

function stdMat(scene, name, color, opts = {}) {
  const m = new BABYLON.StandardMaterial(name, scene);
  m.diffuseColor = color;
  m.specularColor = opts.specular || rgb(0.05, 0.05, 0.05);
  if (opts.emissive) m.emissiveColor = opts.emissive;
  if (opts.alpha !== undefined) m.alpha = opts.alpha;
  return m;
}

// Cheap, deterministic colour variation (no extra noise calls per vertex).
const variation = (a, b) => (Math.sin(a * 0.37) * Math.cos(b * 0.23) + 1) * 0.5;

/** Terrain as one mesh with vertex colours (sand, grass, highland, rock, snow). */
function buildTerrain(scene, segments) {
  const size = WORLD.size;
  const n = segments + 1;
  const step = size / segments;
  const positions = new Float32Array(n * n * 3);
  const colors = new Float32Array(n * n * 4);
  const indices = [];
  const heights = new Float32Array(n * n);

  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = -size / 2 + i * step;
      const z = -size / 2 + j * step;
      const y = terrainHeight(x, z);
      const k = j * n + i;
      heights[k] = y;
      positions[k * 3] = x;
      positions[k * 3 + 1] = y;
      positions[k * 3 + 2] = z;
    }
  }

  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const k = j * n + i;
      const x = -size / 2 + i * step;
      const z = -size / 2 + j * step;
      const y = heights[k];
      const hL = heights[j * n + Math.max(0, i - 1)];
      const hR = heights[j * n + Math.min(n - 1, i + 1)];
      const hD = heights[Math.max(0, j - 1) * n + i];
      const hU = heights[Math.min(n - 1, j + 1) * n + i];
      const slope = Math.hypot(hR - hL, hU - hD) / (2 * step);

      let r, g, b;
      if (y < WORLD.waterLevel + 1.5) { r = 0.78; g = 0.72; b = 0.52; }                 // sand
      else if (y > 115) { r = 0.94; g = 0.96; b = 0.99; }                                 // snow
      else if (slope > 0.85 || y > 75) { r = 0.44 + 0.05 * variation(x, z); g = 0.41; b = 0.38; } // rock
      else if (slope > 0.5 || y > 45) { r = 0.36; g = 0.38 + 0.04 * variation(z, x); b = 0.24; }   // highland
      else { r = 0.28 + 0.06 * variation(x, z); g = 0.50 + 0.08 * variation(z, x); b = 0.20; }     // grass
      colors[k * 4] = r; colors[k * 4 + 1] = g; colors[k * 4 + 2] = b; colors[k * 4 + 3] = 1;
    }
  }

  for (let j = 0; j < segments; j++) {
    for (let i = 0; i < segments; i++) {
      const a = j * n + i;
      const b = a + 1;
      const c = a + n;
      const d = c + 1;
      indices.push(a, c, b, b, c, d);
    }
  }

  const normals = new Float32Array(n * n * 3);
  BABYLON.VertexData.ComputeNormals(positions, indices, normals);

  const mesh = new BABYLON.Mesh('terrain', scene);
  const vd = new BABYLON.VertexData();
  vd.positions = positions;
  vd.indices = indices;
  vd.normals = normals;
  vd.colors = colors;
  vd.applyToMesh(mesh, false);

  const mat = new BABYLON.StandardMaterial('terrainMat', scene);
  mat.diffuseColor = rgb(1, 1, 1);
  mat.specularColor = rgb(0, 0, 0);
  mat.useVertexColor = true;
  mesh.material = mat;
  mesh.receiveShadows = true;
  return mesh;
}

/**
 * Water surface ONLY over cells whose terrain lies below the water level.
 * (The previous version used one square plane over the whole map, which
 * painted the entire playfield blue at ground level.)
 */
function buildWater(scene, segments) {
  const size = WORLD.size;
  const step = size / segments;
  const level = WORLD.waterLevel;
  const positions = [];
  const indices = [];
  const h = (i, j) => terrainHeight(-size / 2 + i * step, -size / 2 + j * step);

  for (let j = 0; j < segments; j++) {
    for (let i = 0; i < segments; i++) {
      const avg = (h(i, j) + h(i + 1, j) + h(i, j + 1) + h(i + 1, j + 1)) / 4;
      if (avg >= level) continue;
      const base = positions.length / 3;
      const x0 = -size / 2 + i * step, x1 = x0 + step;
      const z0 = -size / 2 + j * step, z1 = z0 + step;
      positions.push(x0, level, z0, x1, level, z0, x0, level, z1, x1, level, z1);
      indices.push(base, base + 2, base + 1, base + 1, base + 2, base + 3);
    }
  }
  if (indices.length === 0) return null;

  const water = new BABYLON.Mesh('water', scene);
  const vd = new BABYLON.VertexData();
  const normals = new Float32Array(positions.length);
  for (let k = 0; k < positions.length; k += 3) normals[k + 1] = 1;
  vd.positions = positions;
  vd.indices = indices;
  vd.normals = normals;
  vd.applyToMesh(water, false);

  const m = stdMat(scene, 'waterMat', rgb(0.08, 0.32, 0.50), { specular: rgb(0.7, 0.8, 0.9), alpha: 0.72 });
  m.backFaceCulling = false;
  water.material = m;
  water.isPickable = false;
  return water;
}

/**
 * Builds the complete static world and registers collision for it.
 * @returns {{ colliders: Colliders, terrain: BABYLON.Mesh }}
 */
export function buildWorld(scene, shadowGen, quality) {
  const colliders = new Colliders();
  const rnd = seededRandom(20260101);

  const terrain = buildTerrain(scene, quality.terrainSegments);
  terrain.freezeWorldMatrix();
  buildWater(scene, quality.terrainSegments);

  if (quality.fog) {
    scene.fogMode = BABYLON.Scene.FOGMODE_EXP2;
    scene.fogDensity = 0.0016;
    scene.fogColor = rgb(0.66, 0.80, 0.92);
  }

  // --- Vegetation: instanced from one prototype per part (low memory). ---
  const trunkProto = BABYLON.MeshBuilder.CreateCylinder('trunkProto', { height: 1, diameterTop: 0.35, diameterBottom: 0.6, tessellation: 6 }, scene);
  trunkProto.material = stdMat(scene, 'trunkMat', rgb(0.38, 0.25, 0.14));
  const crownProto = BABYLON.MeshBuilder.CreateIcoSphere('crownProto', { radius: 1, subdivisions: 1 }, scene);
  crownProto.material = stdMat(scene, 'crownMat', rgb(0.16, 0.42, 0.18));
  const rockProto = BABYLON.MeshBuilder.CreateIcoSphere('rockProto', { radius: 1, subdivisions: 1 }, scene);
  rockProto.material = stdMat(scene, 'rockMat', rgb(0.46, 0.45, 0.43));
  for (const m of [trunkProto, crownProto, rockProto]) {
    m.isVisible = false;
    shadowGen.getShadowMap().renderList.push(m);
  }

  const span = WORLD.size - 20;
  let trees = 0;
  for (let a = 0; a < quality.trees * 4 && trees < quality.trees; a++) {
    const x = (rnd() - 0.5) * span;
    const z = (rnd() - 0.5) * span;
    const y = terrainHeight(x, z);
    if (y < WORLD.waterLevel + 2 || y > 70) continue;   // no trees underwater or on high rock
    if (inCity(x, z, 8)) continue;
    const s = 0.8 + rnd() * 1.1;
    const t = trunkProto.createInstance(`tree${trees}_t`);
    t.position.set(x, y + 0.6 * 1.2 * s, z);
    t.scaling.set(s, 1.2 * s, s);
    const c = crownProto.createInstance(`tree${trees}_c`);
    c.position.set(x, y + 2.3 * s, z);
    c.scaling.set(1.9 * s, 2.1 * s, 1.9 * s);
    c.rotation.y = rnd() * Math.PI;
    colliders.addCircle(x, z, 0.45 * s);
    trees++;
  }

  let rocks = 0;
  for (let a = 0; a < quality.rocks * 4 && rocks < quality.rocks; a++) {
    const x = (rnd() - 0.5) * span;
    const z = (rnd() - 0.5) * span;
    const y = terrainHeight(x, z);
    if (y < WORLD.waterLevel || inCity(x, z, 6)) continue;
    const s = 0.6 + rnd() * 2.4;
    const r = rockProto.createInstance(`rock${rocks}`);
    r.position.set(x, y + s * 0.2, z);
    r.scaling.set(s * (0.9 + rnd() * 0.4), s * (0.6 + rnd() * 0.3), s * (0.9 + rnd() * 0.4));
    r.rotation.set(rnd() * 3, rnd() * 3, rnd() * 3);
    colliders.addCircle(x, z, 0.8 * s);
    rocks++;
  }

  buildCity(scene, shadowGen, colliders, rnd);
  return { colliders, terrain };
}

function buildCity(scene, shadowGen, colliders, rnd) {
  const c = WORLD.city;
  const boxProto = BABYLON.MeshBuilder.CreateBox('boxProto', { size: 1 }, scene);
  boxProto.isVisible = false;

  const roadMat = stdMat(scene, 'roadMat', rgb(0.18, 0.18, 0.19));
  const roadW = 7;
  for (let k = -3; k <= 3; k++) {
    const r1 = BABYLON.MeshBuilder.CreateBox(`roadX${k}`, { width: c.radius * 2, height: 0.08, depth: roadW }, scene);
    r1.position.set(c.x, c.height + 0.04, c.z + k * 16);
    r1.material = roadMat;
    r1.receiveShadows = true;
    const r2 = BABYLON.MeshBuilder.CreateBox(`roadZ${k}`, { width: roadW, height: 0.08, depth: c.radius * 2 }, scene);
    r2.position.set(c.x + k * 16, c.height + 0.04, c.z);
    r2.material = roadMat;
    r2.receiveShadows = true;
  }

  const palette = [
    rgb(0.78, 0.74, 0.66), rgb(0.62, 0.66, 0.72), rgb(0.70, 0.52, 0.42),
    rgb(0.55, 0.60, 0.58), rgb(0.85, 0.84, 0.80),
  ];
  const variants = palette.map((col, i) => {
    const m = boxProto.clone(`bldgProto${i}`);
    m.isVisible = false;
    m.material = stdMat(scene, `bldgMat${i}`, col);
    shadowGen.getShadowMap().renderList.push(m);
    return m;
  });

  let count = 0;
  for (let gx = -3; gx <= 3; gx++) {
    for (let gz = -3; gz <= 3; gz++) {
      if (gx === 0 || gz === 0) continue;               // keep road cross-sections free
      if (rnd() < 0.15) continue;
      const cx = c.x + gx * 16 + (rnd() - 0.5) * 2;
      const cz = c.z + gz * 16 + (rnd() - 0.5) * 2;
      const w = 7 + rnd() * 3;
      const d = 7 + rnd() * 3;
      const h = 6 + Math.floor(rnd() * 4) * 3.5;
      const proto = variants[Math.floor(rnd() * variants.length)];
      const b = proto.createInstance(`bldg${count}`);
      b.position.set(cx, c.height + h / 2, cz);
      b.scaling.set(w, h, d);
      colliders.addBox(cx, cz, w / 2 + 0.1, d / 2 + 0.1);
      count++;
    }
  }

  const lampMat = stdMat(scene, 'lampMat', rgb(0.2, 0.2, 0.22), { emissive: rgb(0.3, 0.25, 0.1) });
  const lampProto = BABYLON.MeshBuilder.CreateCylinder('lampProto', { height: 5, diameter: 0.25, tessellation: 6 }, scene);
  lampProto.material = lampMat;
  lampProto.isVisible = false;
  shadowGen.getShadowMap().renderList.push(lampProto);
  for (let k = -3; k <= 3; k++) {
    for (let t = -3; t <= 3; t += 2) {
      const x = c.x + k * 16 + 4.5;
      const z = c.z + t * 16;
      if (Math.hypot(x - c.x, z - c.z) > c.radius) continue;
      const lamp = lampProto.createInstance(`lamp_${k}_${t}`);
      lamp.position.set(x, c.height + 2.5, z);
      colliders.addCircle(x, z, 0.2);
    }
  }
}
