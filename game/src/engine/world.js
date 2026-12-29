// Babylon.js world builder: terrain mesh, water, vegetation, rocks, city.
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

/** Terrain as one mesh with vertex colours (grass, dirt, rock, sand, snow). */
function buildTerrain(scene, segments) {
  const size = WORLD.size;
  const n = segments + 1;
  const step = size / segments;
  const positions = new Float32Array(n * n * 3);
  const colors = new Float32Array(n * n * 4);
  const indices = [];

  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = -size / 2 + i * step;
      const z = -size / 2 + j * step;
      const y = terrainHeight(x, z);
      const k = j * n + i;
      positions[k * 3] = x;
      positions[k * 3 + 1] = y;
      positions[k * 3 + 2] = z;

      // Slope from neighbouring samples (for rock on steep faces).
      const dx = terrainHeight(x + step, z) - terrainHeight(x - step, z);
      const dz = terrainHeight(x, z + step) - terrainHeight(x, z - step);
      const slope = Math.sqrt(dx * dx + dz * dz) / (2 * step);

      let c;
      if (y < WORLD.waterLevel + 1.2) c = rgb(0.80, 0.74, 0.55);          // sand
      else if (y > 95) c = rgb(0.93, 0.95, 0.98);                          // snow
      else if (slope > 0.9 || y > 60) c = rgb(0.45, 0.42, 0.40);          // bare rock
      else if (y > 30 || slope > 0.55) c = rgb(0.36, 0.40, 0.25);         // highland
      else c = rgb(0.30 + (valueVar(x, z) * 0.06), 0.52 + valueVar(z, x) * 0.08, 0.22); // grass
      colors[k * 4] = c.r; colors[k * 4 + 1] = c.g; colors[k * 4 + 2] = c.b; colors[k * 4 + 3] = 1;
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
  mesh.checkCollisions = false;
  return mesh;
}

// Small, cheap colour variation without extra noise calls.
function valueVar(a, b) {
  return (Math.sin(a * 0.37) * Math.cos(b * 0.23) + 1) * 0.5;
}

/** Large flat water plane. Semi-transparent, with subtle specular. */
function buildWater(scene) {
  const water = BABYLON.MeshBuilder.CreateGround('water', { width: WORLD.size, height: WORLD.size, subdivisions: 1 }, scene);
  water.position.y = WORLD.waterLevel;
  const m = stdMat(scene, 'waterMat', rgb(0.10, 0.36, 0.55), { specular: rgb(0.6, 0.7, 0.8), alpha: 0.78 });
  m.backFaceCulling = false;
  water.material = m;
  water.isPickable = false;
  return water;
}

/**
 * Builds the complete static world and registers collision for it.
 * @returns {{ colliders: Colliders, shadowCasters: BABYLON.AbstractMesh[] }}
 */
export function buildWorld(scene, shadowGen, quality) {
  const colliders = new Colliders();
  const shadowCasters = [];
  const rnd = seededRandom(20260101);

  // Terrain & water.
  const terrain = buildTerrain(scene, quality.terrainSegments);
  terrain.receiveShadows = true;
  buildWater(scene);

  // Sky-blue fog for distance.
  if (quality.fog) {
    scene.fogMode = BABYLON.Scene.FOGMODE_EXP2;
    scene.fogDensity = 0.0022;
    scene.fogColor = rgb(0.66, 0.80, 0.92);
  }

  // --- Vegetation (instanced from one prototype each: low memory). ---
  const trunkProto = BABYLON.MeshBuilder.CreateCylinder('trunkProto', { height: 1, diameterTop: 0.35, diameterBottom: 0.6, tessellation: 6 }, scene);
  trunkProto.material = stdMat(scene, 'trunkMat', rgb(0.38, 0.25, 0.14));
  const crownProto = BABYLON.MeshBuilder.CreateIcoSphere('crownProto', { radius: 1, subdivisions: 1 }, scene);
  crownProto.material = stdMat(scene, 'crownMat', rgb(0.16, 0.42, 0.18));
  trunkProto.isVisible = false;
  crownProto.isVisible = false;
  shadowGen.getShadowMap().renderList.push(trunkProto, crownProto);

  const rockProto = BABYLON.MeshBuilder.CreateIcoSphere('rockProto', { radius: 1, subdivisions: 1 }, scene);
  rockProto.material = stdMat(scene, 'rockMat', rgb(0.46, 0.45, 0.43));
  rockProto.isVisible = false;
  shadowGen.getShadowMap().renderList.push(rockProto);

  const placeAttempts = quality.trees * 4;
  let trees = 0;
  for (let a = 0; a < placeAttempts && trees < quality.trees; a++) {
    const x = (rnd() - 0.5) * (WORLD.size - 20);
    const z = (rnd() - 0.5) * (WORLD.size - 20);
    const y = terrainHeight(x, z);
    if (y < WORLD.waterLevel + 2 || y > 55) continue;           // no trees in water or high rock
    if (inCity(x, z, 8)) continue;
    if (Math.hypot(x - WORLD.spawn.x, z - WORLD.spawn.z) < 6) continue;
    const s = 0.8 + rnd() * 1.1;
    const trunk = trunkProto.createInstance(`tree${trees}_t`);
    trunk.position.set(x, y + 1.2 * s * 0.5, z);
    trunk.scaling.set(s, 1.2 * s, s);
    const crown = crownProto.createInstance(`tree${trees}_c`);
    crown.position.set(x, y + 1.2 * s + 1.1 * s, z);
    crown.scaling.set(1.9 * s, 2.1 * s, 1.9 * s);
    crown.rotation.y = rnd() * Math.PI;
    colliders.addCircle(x, z, 0.45 * s);
    trees++;
  }

  let rocks = 0;
  for (let a = 0; a < quality.rocks * 4 && rocks < quality.rocks; a++) {
    const x = (rnd() - 0.5) * (WORLD.size - 20);
    const z = (rnd() - 0.5) * (WORLD.size - 20);
    const y = terrainHeight(x, z);
    if (y < WORLD.waterLevel - 0.5 || inCity(x, z, 6)) continue;
    const s = 0.6 + rnd() * 2.4;
    const r = rockProto.createInstance(`rock${rocks}`);
    r.position.set(x, y + s * 0.2, z);
    r.scaling.set(s * (0.9 + rnd() * 0.4), s * (0.6 + rnd() * 0.3), s * (0.9 + rnd() * 0.4));
    r.rotation.set(rnd() * 3, rnd() * 3, rnd() * 3);
    colliders.addCircle(x, z, 0.8 * s);
    rocks++;
  }

  // --- Small city on the plateau. ---
  buildCity(scene, shadowGen, colliders, shadowCasters, rnd);

  for (const m of [trunkProto, crownProto, rockProto]) shadowCasters.push(m);
  return { colliders, shadowCasters, terrain };
}

function buildCity(scene, shadowGen, colliders, shadowCasters, rnd) {
  const c = WORLD.city;
  const boxProto = BABYLON.MeshBuilder.CreateBox('boxProto', { size: 1 }, scene);
  boxProto.isVisible = false;

  // Road grid (flat strips slightly above the plateau).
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

  // Buildings: a few material variants, each instanced many times.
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
      // Leave the road cross-sections and a central plaza free.
      if (gx === 0 || gz === 0) continue;
      if (rnd() < 0.15) continue;
      const cx = c.x + gx * 16 + (rnd() - 0.5) * 2;
      const cz = c.z + gz * 16 + (rnd() - 0.5) * 2;
      const w = 7 + rnd() * 3;
      const d = 7 + rnd() * 3;
      const h = 6 + Math.floor(rnd() * 4) * 3.5; // storeys
      const proto = variants[Math.floor(rnd() * variants.length)];
      const b = proto.createInstance(`bldg${count}`);
      b.position.set(cx, c.height + h / 2, cz);
      b.scaling.set(w, h, d);
      colliders.addBox(cx, cz, w / 2 + 0.1, d / 2 + 0.1);
      count++;
    }
  }

  // Lamp posts along the main roads (also collidable).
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

  shadowCasters.push(boxProto, lampProto, ...variants);
}
