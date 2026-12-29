// Babylon.js world builder: terrain, water, vegetation, rocks, city.
//
// WINDING RULE (root cause of the invisible terrain in debug-5):
//   Babylon's own CreateGround is front-facing from above with the triangle
//   order (a, b, c) when the grid row maps to +Z, and ComputeNormals derives
//   the normals from that order. Our grid used (a, c, b) which faced DOWN, so
//   the top surface was back-face culled and the normals were inverted (dark).
//   Fixed by ordering (a, b, c), (b, d, c). Tests check this against Babylon.
import * as BABYLON from '@babylonjs/core';
import { WORLD, seededRandom, inCity, fieldHeight, fieldSlope, buildHeightField, cityBase } from '../core/terrain.js';
import { Colliders } from '../core/collision.js';
import { valueNoise } from '../core/noise.js';

const rgb = (r, g, b) => new BABYLON.Color3(r, g, b);
const HAS_DOM = typeof document !== 'undefined';

function stdMat(scene, name, color, opts = {}) {
  const m = new BABYLON.StandardMaterial(name, scene);
  m.diffuseColor = color;
  m.specularColor = opts.specular || rgb(0.05, 0.05, 0.05);
  if (opts.emissive) m.emissiveColor = opts.emissive;
  if (opts.alpha !== undefined) m.alpha = opts.alpha;
  return m;
}

const variation = (a, b) => (Math.sin(a * 0.37) * Math.cos(b * 0.23) + 1) * 0.5;

/** Periodic (tileable) value noise in [0,1] for texture generation. */
function tileNoise(x, y, period, seed) {
  const h = (ix, iy) => {
    let h = Math.imul(((ix % period) + period) % period, 374761393) ^ Math.imul(((iy % period) + period) % period, 668265263) ^ Math.imul(seed, 1442695041);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
  const a = h(ix, iy), b = h(ix + 1, iy), c = h(ix, iy + 1), d = h(ix + 1, iy + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

/** Tileable grass/soil detail texture (only in a browser). */
/** Grass tuft texture: blades with alpha (DOM-gated; no-DOM tests use a plain colour). */
function makeGrassTexture(scene) {
  if (!HAS_DOM) return null;
  const size = 128;
  const tex = new BABYLON.DynamicTexture('grassTex', { width: size, height: size }, scene, false);
  const ctx = tex.getContext();
  ctx.clearRect(0, 0, size, size);
  let seed = 11;
  const r = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let b = 0; b < 40; b++) {
    const x0 = r() * size, h = size * (0.45 + r() * 0.5), lean = (r() - 0.5) * 36;
    const w = 3 + r() * 4;
    const g = 110 + Math.round(r() * 80);
    ctx.fillStyle = `rgba(${40 + Math.round(r() * 30)},${g},${30 + Math.round(r() * 20)},1)`;
    ctx.beginPath();
    ctx.moveTo(x0 - w, size);
    ctx.quadraticCurveTo(x0 + lean * 0.3, size - h * 0.6, x0 + lean, size - h);
    ctx.quadraticCurveTo(x0 + lean * 0.3 + w * 0.4, size - h * 0.6, x0 + w, size);
    ctx.closePath();
    ctx.fill();
  }
  tex.update(false);
  tex.hasAlpha = true;
  return tex;
}

/** Two crossed alpha-tested quads: the standard cheap grass tuft. */
function grassProto(scene) {
  const pos = [], uv = [], idx = [];
  const w = 0.5, h = 0.55;
  for (const a of [0, Math.PI / 2]) {
    const c = Math.cos(a) * w, s2 = Math.sin(a) * w;
    const base = pos.length / 3;
    pos.push(-c, 0, -s2, c, 0, s2, c, h, s2, -c, h, -s2);
    uv.push(0, 0, 1, 0, 1, 1, 0, 1);
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  const m = new BABYLON.Mesh('grassProto', scene);
  const vd = new BABYLON.VertexData();
  vd.positions = pos; vd.uvs = uv; vd.indices = idx;
  const nrm = new Float32Array(pos.length); for (let i = 0; i < nrm.length; i += 3) nrm[i + 1] = 1;
  vd.normals = nrm;
  vd.applyToMesh(m);
  const mat = new BABYLON.StandardMaterial('grassMat', scene);
  mat.diffuseColor = rgb(0.85, 0.95, 0.8);
  mat.specularColor = rgb(0, 0, 0);
  const tex = makeGrassTexture(scene);
  if (tex) { mat.diffuseTexture = tex; mat.opacityTexture = tex; mat.useAlphaFromDiffuseTexture = true; }
  else mat.diffuseColor = rgb(0.25, 0.5, 0.2);
  mat.backFaceCulling = false;
  m.material = mat;
  m.isVisible = false;
  return m;
}

/** Soft ripple pattern for water (DOM-gated). */
function makeRippleTexture(scene) {
  if (!HAS_DOM) return null;
  const size = 128;
  const tex = new BABYLON.DynamicTexture('rippleTex', { width: size, height: size }, scene, false);
  const ctx = tex.getContext();
  const img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const n = tileNoise((x / size) * 6, (y / size) * 6, 6, 9) * 0.6 + tileNoise((x / size) * 12, (y / size) * 12, 12, 4) * 0.4;
      const i = (y * size + x) * 4;
      img.data[i] = Math.round(70 + n * 60); img.data[i + 1] = Math.round(120 + n * 80);
      img.data[i + 2] = Math.round(150 + n * 80); img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  tex.update(false);
  return tex;
}

function makeDetailTexture(scene) {
  if (!HAS_DOM) return null;
  const size = 256;
  const tex = new BABYLON.DynamicTexture('detail', { width: size, height: size }, scene, false);
  const ctx = tex.getContext();
  const img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = (x / size) * 8, v = (y / size) * 8;
      const n = 0.5 * tileNoise(u, v, 8, 3) + 0.3 * tileNoise(u * 2, v * 2, 16, 5) + 0.2 * tileNoise(u * 4, v * 4, 32, 7);
      const g = Math.round(180 + n * 75);
      const i = (y * size + x) * 4;
      img.data[i] = g; img.data[i + 1] = g; img.data[i + 2] = g; img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  tex.update();
  tex.wrapU = BABYLON.Texture.WRAP_ADDRESSMODE;
  tex.wrapV = BABYLON.Texture.WRAP_ADDRESSMODE;
  return tex;
}

/** Window facade texture for building walls (only in a browser). */
function makeFacadeTexture(scene, wall) {
  if (!HAS_DOM) return null;
  const size = 128;
  const tex = new BABYLON.DynamicTexture('facade', { width: size, height: size }, scene, false);
  const ctx = tex.getContext();
  ctx.fillStyle = `rgb(${wall[0]},${wall[1]},${wall[2]})`;
  ctx.fillRect(0, 0, size, size);
  for (let row = 0; row < 4; row++) {
    for (let col = 0; col < 3; col++) {
      const x = 14 + col * 38, y = 14 + row * 28;
      ctx.fillStyle = 'rgb(40,60,80)';
      ctx.fillRect(x, y, 22, 16);
      ctx.fillStyle = 'rgba(255,255,255,0.35)';
      ctx.fillRect(x + 2, y + 2, 8, 5);
    }
  }
  tex.update();
  return tex;
}

/** Terrain: one mesh with correct winding, normals, vertex colours and UVs. */
function buildTerrain(scene, segments) {
  const size = WORLD.size;
  const n = segments + 1;
  const step = size / segments;
  const positions = new Float32Array(n * n * 3);
  const colors = new Float32Array(n * n * 4);
  const uvs = new Float32Array(n * n * 2);
  const heights = new Float32Array(n * n);
  const indices = [];

  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = -size / 2 + i * step;
      const z = -size / 2 + j * step;
      const k = j * n + i;
      heights[k] = fieldHeight(x, z);
      positions[k * 3] = x;
      positions[k * 3 + 1] = heights[k];
      positions[k * 3 + 2] = z;
      uvs[k * 2] = x * 0.08;
      uvs[k * 2 + 1] = z * 0.08;
    }
  }

  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const k = j * n + i;
      const x = positions[k * 3], z = positions[k * 3 + 2], y = heights[k];
      const hL = heights[j * n + Math.max(0, i - 1)];
      const hR = heights[j * n + Math.min(n - 1, i + 1)];
      const hD = heights[Math.max(0, j - 1) * n + i];
      const hU = heights[Math.min(n - 1, j + 1) * n + i];
      const slope = Math.hypot(hR - hL, hU - hD) / (2 * step);

      let r, g, b;
      if (y < WORLD.waterLevel + 1.5) { r = 0.80; g = 0.73; b = 0.55; }                            // sand / shore
      else if (y > 115 && slope < 0.6) { r = 0.95; g = 0.97; b = 1.0; }                             // snow (gentle only)
      else if (slope > 0.85 || y > 75) { r = 0.45 + 0.06 * variation(x, z); g = 0.42; b = 0.38; }   // bare rock
      else if (slope > 0.5 || y > 45) { r = 0.37; g = 0.38 + 0.05 * variation(z, x); b = 0.25; }    // highland
      else { r = 0.27 + 0.07 * variation(x, z); g = 0.52 + 0.09 * variation(z, x); b = 0.20; }      // grass
      colors[k * 4] = r; colors[k * 4 + 1] = g; colors[k * 4 + 2] = b; colors[k * 4 + 3] = 1;
    }
  }

  // Cell (i,j) has corners a=(i,j) b=(i+1,j) c=(i,j+1) d=(i+1,j+1).
  // Order (a,b,c),(b,d,c) faces UP (see the winding rule at the top of this file).
  for (let j = 0; j < segments; j++) {
    for (let i = 0; i < segments; i++) {
      const a = j * n + i, b = a + 1, c = a + n, d = c + 1;
      indices.push(a, b, c, b, d, c);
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
  vd.uvs = uvs;
  vd.applyToMesh(mesh, false);

  const mat = new BABYLON.StandardMaterial('terrainMat', scene);
  mat.diffuseColor = rgb(1, 1, 1);
  mat.specularColor = rgb(0, 0, 0);
  mat.useVertexColor = true;
  const detail = makeDetailTexture(scene);
  if (detail) mat.diffuseTexture = detail;
  mat.backFaceCulling = true; // correct winding makes culling safe; not disabled to hide errors
  mesh.material = mat;
  mesh.receiveShadows = true;
  return mesh;
}

/** Water quads only where the average terrain height is below the water level. */
function buildWater(scene, segments) {
  const size = WORLD.size;
  const step = size / segments;
  const level = WORLD.waterLevel;
  const positions = [];
  const indices = [];
  const h = (i, j) => fieldHeight(-size / 2 + i * step, -size / 2 + j * step);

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

  const m = stdMat(scene, 'waterMat', rgb(0.08, 0.32, 0.50), { specular: rgb(0.3, 0.35, 0.4), alpha: 0.72 });
  const ripple = makeRippleTexture(scene);
  if (ripple) {
    m.diffuseTexture = ripple;
    m.diffuseColor = rgb(1, 1, 1);
    ripple.uScale = 24; ripple.vScale = 24;
  }
  // Water is more opaque at grazing angles (edges and far lakes), clearer when looking down.
  m.opacityFresnelParameters = new BABYLON.FresnelParameters();
  m.opacityFresnelParameters.bias = 0.35;
  m.opacityFresnelParameters.power = 2;
  m.opacityFresnelParameters.leftColor = rgb(1, 1, 1);
  m.opacityFresnelParameters.rightColor = rgb(0.6, 0.6, 0.6);
  m.backFaceCulling = false; // seen from below when submerged
  water.material = m;
  water.isPickable = false;
  return water;
}

/**
 * Make a closed convex-ish shape with outward-facing triangles.
 * Each triangle is re-oriented so its normal points away from `center`.
 */
function outwardMesh(scene, name, tris, center) {
  const pos = [];
  const idx = [];
  for (const t of tris) {
    const [a, b, c] = t;
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const nrm = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
    const cen = [(a[0] + b[0] + c[0]) / 3 - center[0], (a[1] + b[1] + c[1]) / 3 - center[1], (a[2] + b[2] + c[2]) / 3 - center[2]];
    // Babylon's convention (see winding rule): outward means cross(e1,e2) points INTO the shape.
    const outward = nrm[0] * cen[0] + nrm[1] * cen[1] + nrm[2] * cen[2] < 0;
    const order = outward ? [a, b, c] : [a, c, b];
    for (const p of order) { idx.push(pos.length / 3); pos.push(p[0], p[1], p[2]); }
  }
  const normals = new Float32Array(pos.length);
  BABYLON.VertexData.ComputeNormals(new Float32Array(pos), idx, normals);
  const mesh = new BABYLON.Mesh(name, scene);
  const vd = new BABYLON.VertexData();
  vd.positions = new Float32Array(pos);
  vd.indices = idx;
  vd.normals = normals;
  vd.applyToMesh(mesh, false);
  return mesh;
}

/** Gable roof prism (unit footprint, height 1, ridge along Z). */
function gableRoofGeometry(scene, name) {
  const A = [-0.5, 0, -0.5], B = [0.5, 0, -0.5], C = [0.5, 0, 0.5], D = [-0.5, 0, 0.5];
  const E = [0, 1, -0.5], F = [0, 1, 0.5];
  const tris = [
    [A, D, F], [A, F, E],       // left slope
    [B, E, F], [B, F, C],       // right slope
    [A, E, B],                  // front gable
    [D, C, F],                  // back gable
  ];
  return outwardMesh(scene, name, tris, [0, 0.5, 0]);
}

/** Irregular rock/lump: deformed icosphere (not a plain sphere). */
function lumpGeometry(scene, name, seed, amount, flatBottom) {
  const base = BABYLON.MeshBuilder.CreateIcoSphere(name + '_base', { radius: 1, subdivisions: 2 }, scene);
  const pos = base.getVerticesData(BABYLON.VertexBuffer.PositionKind).slice();
  const idx = base.getIndices().slice();
  base.dispose();
  for (let k = 0; k < pos.length; k += 3) {
    const x = pos[k], y = pos[k + 1], z = pos[k + 2];
    const len = Math.hypot(x, y, z) || 1;
    const nx = x / len, ny = y / len, nz = z / len;
    const n = 1 + amount * (valueNoise(nx * 2.1 + ny * 1.3, nz * 2.1 - ny * 0.7, seed) * 2 - 1);
    pos[k] = nx * n;
    pos[k + 1] = ny * n * (flatBottom && ny < 0 ? 0.55 : 1);
    pos[k + 2] = nz * n;
  }
  const normals = new Float32Array(pos.length);
  BABYLON.VertexData.ComputeNormals(pos, idx, normals);
  const mesh = new BABYLON.Mesh(name, scene);
  const vd = new BABYLON.VertexData();
  vd.positions = pos;
  vd.indices = idx;
  vd.normals = normals;
  vd.applyToMesh(mesh, false);
  return mesh;
}

/** Builds the static world and registers collision for it. */
export function buildWorld(scene, shadowGen, quality) {
  buildHeightField();
  const colliders = new Colliders();
  const B = new Batcher();
  const rnd = seededRandom(20260101);

  const terrain = buildTerrain(scene, quality.terrainSegments);
  terrain.freezeWorldMatrix();
  buildWater(scene, quality.terrainSegments);

  if (quality.fog) {
    scene.fogMode = BABYLON.Scene.FOGMODE_EXP2;
    scene.fogDensity = 0.0016;
    scene.fogColor = rgb(0.66, 0.80, 0.92);
  }

  // ---- Vegetation prototypes (instanced: one geometry each, cheap memory) ----
  const trunk = BABYLON.MeshBuilder.CreateCylinder('trunkProto', { height: 1, diameterTop: 0.3, diameterBottom: 0.55, tessellation: 7 }, scene);
  trunk.material = stdMat(scene, 'trunkMat', rgb(0.36, 0.24, 0.13));
  // Conifer tiers: tapering cones.
  const cone = BABYLON.MeshBuilder.CreateCylinder('coneProto', { height: 1, diameterTop: 0, diameterBottom: 1, tessellation: 9 }, scene);
  cone.material = stdMat(scene, 'coniferMat', rgb(0.10, 0.30, 0.15));
  // Broadleaf crown: lumpy, not a sphere.
  const crownA = lumpGeometry(scene, 'crownA', 11, 0.22, false);
  crownA.material = stdMat(scene, 'broadMat', rgb(0.20, 0.44, 0.17));
  const crownB = lumpGeometry(scene, 'crownB', 12, 0.26, false);
  crownB.material = crownA.material;

  // Rocks: several irregular shapes.
  const rocks = [0, 1, 2].map((s) => {
    const m = lumpGeometry(scene, `rock${s}`, 30 + s, 0.3, true);
    m.material = stdMat(scene, `rockMat${s}`, rgb(0.44 + s * 0.03, 0.43 + s * 0.02, 0.41));
    return m;
  });

  const protos = [trunk, cone, crownA, crownB, ...rocks];
  for (const m of protos) {
    m.isVisible = false;
    shadowGen.getShadowMap().renderList.push(m);
  }

  const span = WORLD.size - 20;
  let trees = 0;
  for (let a = 0; a < quality.trees * 4 && trees < quality.trees; a++) {
    const x = (rnd() - 0.5) * span;
    const z = (rnd() - 0.5) * span;
    const y = fieldHeight(x, z);
    if (y < WORLD.waterLevel + 2 || y > 70) continue;
    if (inCity(x, z, 8)) continue;
    const s = 0.8 + rnd() * 1.0;
    const conifer = rnd() < 0.55;
    const t = B.inst(trunk, x, z);
    if (conifer) {
      t.position.set(x, y + 0.7 * s, z);
      t.scaling.set(s * 0.8, 1.4 * s, s * 0.8);
      for (let tier = 0; tier < 3; tier++) {
        const c = B.inst(cone, x, z);
        const w = (2.2 - tier * 0.6) * s;
        c.scaling.set(w, 1.3 * s, w);
        c.position.set(x, y + (1.8 + tier * 0.9) * s, z);
      }
    } else {
      t.position.set(x, y + 0.9 * s, z);
      t.scaling.set(s * 0.75, 1.8 * s, s * 0.75);
      const c = B.inst(rnd() < 0.5 ? crownA : crownB, x, z);
      c.position.set(x, y + 2.6 * s, z);
      c.scaling.set(2.1 * s, 1.9 * s, 2.0 * s);
      c.rotation.set(rnd() * 0.4, rnd() * Math.PI, rnd() * 0.4);
    }
    colliders.addCircle(x, z, 0.45 * s);
    trees++;
  }

  let rockCount = 0;
  for (let a = 0; a < quality.rocks * 4 && rockCount < quality.rocks; a++) {
    const x = (rnd() - 0.5) * span;
    const z = (rnd() - 0.5) * span;
    const y = fieldHeight(x, z);
    if (y < WORLD.waterLevel - 0.5 || inCity(x, z, 6)) continue;
    const s = 0.6 + rnd() * 2.4;
    const r = B.inst(rocks[Math.floor(rnd() * rocks.length)], x, z);
    r.position.set(x, y + s * 0.15, z);
    r.scaling.set(s * (0.9 + rnd() * 0.4), s * (0.6 + rnd() * 0.3), s * (0.9 + rnd() * 0.4));
    r.rotation.set(rnd() * 0.5, rnd() * 3, rnd() * 0.5);
    colliders.addCircle(x, z, 0.8 * s);
    rockCount++;
  }

  // ---- Grass tufts on open land (batched like everything else) ----
  const grass = grassProto(scene);
  for (let a = 0, placed = 0; a < quality.grass * 3 && placed < quality.grass; a++) {
    const x = (rnd() - 0.5) * span;
    const z = (rnd() - 0.5) * span;
    const y = fieldHeight(x, z);
    if (y < WORLD.waterLevel + 0.4 || y > 60 || inCity(x, z, 6)) continue;
    if (fieldSlope(x, z, 1.5) > 0.6) continue;
    const sc = 0.7 + rnd() * 0.8;
    const gh = B.inst(grass, x, z);
    gh.position.set(x, y, z);
    gh.scaling.set(sc, sc * (0.8 + rnd() * 0.5), sc);
    gh.rotation.set(0, rnd() * Math.PI * 2, 0);
    placed++;
  }
  grass.setEnabled(false);

  buildCity(scene, shadowGen, colliders, rnd, B);
  const tiles = B.flush(scene, shadowGen);
  colliders.build();
  return { colliders, terrain, tiles };
}

function buildCity(scene, shadowGen, colliders, rnd, B) {
  const c = WORLD.city;
  const roadW = 7;

  // Roads and sidewalks.
  const roadMat = stdMat(scene, 'roadMat', rgb(0.17, 0.17, 0.18));
  const walkMat = stdMat(scene, 'walkMat', rgb(0.72, 0.71, 0.68));
  const strip = (name, w, d, x, z, mat) => {
    const m = BABYLON.MeshBuilder.CreateBox(name, { width: w, height: 0.08, depth: d }, scene);
    m.position.set(x, cityBase() + 0.04, z);
    m.material = mat;
    m.receiveShadows = true;
  };
  for (let k = -3; k <= 3; k++) {
    strip(`roadX${k}`, c.radius * 2, roadW, c.x, c.z + k * 16, roadMat);
    strip(`roadZ${k}`, roadW, c.radius * 2, c.x + k * 16, c.z, roadMat);
    // Sidewalks: raised kerb strips on both sides of each road.
    for (const side of [-1, 1]) {
      const off = roadW / 2 + 0.9;
      const w = BABYLON.MeshBuilder.CreateBox(`walkX${k}${side}`, { width: c.radius * 2, height: 0.16, depth: 1.8 }, scene);
      w.position.set(c.x, cityBase() + 0.08, c.z + k * 16 + side * off);
      w.material = walkMat;
      w.receiveShadows = true;
      const v = BABYLON.MeshBuilder.CreateBox(`walkZ${k}${side}`, { width: 1.8, height: 0.16, depth: c.radius * 2 }, scene);
      v.position.set(c.x + k * 16 + side * off, cityBase() + 0.08, c.z);
      v.material = walkMat;
      v.receiveShadows = true;
    }
  }

  // Buildings: box bodies with a window texture + gable roofs, several colours.
  const walls = [
    [200, 190, 175], [160, 170, 185], [180, 130, 105], [140, 150, 145], [215, 212, 200],
  ];
  const bodies = walls.map((col, i) => {
    const m = BABYLON.MeshBuilder.CreateBox(`bodyProto${i}`, { size: 1 }, scene);
    const mat = stdMat(scene, `bodyMat${i}`, rgb(col[0] / 255, col[1] / 255, col[2] / 255));
    const tex = makeFacadeTexture(scene, col);
    if (tex) {
      mat.diffuseTexture = tex;
      mat.diffuseColor = rgb(1, 1, 1);
      tex.uScale = 2;
      tex.vScale = 3;
    }
    m.material = mat;
    m.isVisible = false;
    shadowGen.getShadowMap().renderList.push(m);
    return m;
  });
  const roofMat = stdMat(scene, 'roofMat', rgb(0.42, 0.22, 0.18));
  const roof = gableRoofGeometry(scene, 'roofProto');
  roof.material = roofMat;
  roof.isVisible = false;
  shadowGen.getShadowMap().renderList.push(roof);

  for (let gx = -3; gx <= 3; gx++) {
    for (let gz = -3; gz <= 3; gz++) {
      if (gx === 0 || gz === 0) continue;
      if (rnd() < 0.15) continue;
      const cx = c.x + gx * 16 + (rnd() - 0.5) * 2;
      const cz = c.z + gz * 16 + (rnd() - 0.5) * 2;
      const w = 7 + rnd() * 3;
      const d = 7 + rnd() * 3;
      const h = 6 + Math.floor(rnd() * 4) * 3.5;
      const body = B.inst(bodies[Math.floor(rnd() * bodies.length)], cx, cz);
      body.position.set(cx, cityBase() + h / 2, cz);
      body.scaling.set(w, h, d);
      if (rnd() < 0.6) {
        const r = B.inst(roof, cx, cz);
        const roofH = Math.min(w, d) * 0.45;
        r.position.set(cx, cityBase() + h, cz);
        r.scaling.set(w + 0.6, roofH, d + 0.6);
        r.rotation.y = rnd() < 0.5 ? 0 : Math.PI / 2;
      }
      colliders.addBox(cx, cz, w / 2 + 0.1, d / 2 + 0.1);
    }
  }

  // Lamp posts (collidable).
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
      const lamp = B.inst(lampProto, x, z);
      lamp.position.set(x, cityBase() + 2.5, z);
      colliders.addCircle(x, z, 0.2);
    }
  }
}


// ---- Batched instancing ----
// Every repeated object (tree parts, rocks, buildings, lamps) is recorded as a
// transform under its prototype and tile. flush() then creates ONE thin-instanced
// mesh per (prototype, tile). That is one draw call per tile per prototype, and
// each tile can be culled or hidden by distance as a unit.
const TILE_SIZE = 120;

function vec3(x = 0, y = 0, z = 0) {
  return {
    x, y, z,
    set(a, b, c) { this.x = a; this.y = b; this.z = c; return this; },
  };
}

export class Batcher {
  constructor() {
    this.groups = new Map(); // key -> { proto, cx, cz, items: [] }
  }

  /** Returns a transform handle with the same API as a Babylon instance (position/scaling/rotation.set). */
  inst(proto, x, z) {
    const tx = Math.floor((x + WORLD.size / 2) / TILE_SIZE);
    const tz = Math.floor((z + WORLD.size / 2) / TILE_SIZE);
    const key = `${proto.name}|${tx}|${tz}`;
    let g = this.groups.get(key);
    if (!g) {
      g = { proto, cx: (tx + 0.5) * TILE_SIZE - WORLD.size / 2, cz: (tz + 0.5) * TILE_SIZE - WORLD.size / 2, items: [] };
      this.groups.set(key, g);
    }
    const h = { position: vec3(), scaling: vec3(1, 1, 1), rotation: vec3() };
    g.items.push(h);
    return h;
  }

  /**
   * Bake every recorded transform into one merged mesh per (prototype, tile).
   * Plain merged geometry (instead of thin instances on a hidden base mesh): Babylon
   * skips invisible base meshes entirely, which is why thin-instance batches disappeared.
   * Returns [{ mesh, cx, cz }] for distance culling.
   */
  flush(scene, shadowGen) {
    const tiles = [];
    const V = BABYLON.VertexBuffer;
    const S = new BABYLON.Vector3(), T = new BABYLON.Vector3(), tmp = new BABYLON.Vector3();
    for (const g of this.groups.values()) {
      const pos = g.proto.getVerticesData(V.PositionKind);
      const idx = g.proto.getIndices();
      const uv = g.proto.getVerticesData(V.UVKind);
      const col = g.proto.getVerticesData(V.ColorKind);
      const vc = pos.length / 3;
      const n = g.items.length;
      const outPos = new Float32Array(n * vc * 3);
      const outIdx = new Uint32Array(n * idx.length);
      const outUv = uv ? new Float32Array(n * vc * 2) : null;
      const outCol = col ? new Float32Array(n * vc * 4) : null;
      let vo = 0, io = 0;
      g.items.forEach((it, k) => {
        S.set(it.scaling.x, it.scaling.y, it.scaling.z);
        T.set(it.position.x, it.position.y, it.position.z);
        const q = BABYLON.Quaternion.RotationYawPitchRoll(it.rotation.y, it.rotation.x, it.rotation.z);
        const M = BABYLON.Matrix.Compose(S, q, T);
        const base = k * vc;
        for (let v = 0; v < vc; v++) {
          BABYLON.Vector3.TransformCoordinatesFromFloatsToRef(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2], M, tmp);
          outPos[vo * 3] = tmp.x; outPos[vo * 3 + 1] = tmp.y; outPos[vo * 3 + 2] = tmp.z;
          if (outUv) { outUv[vo * 2] = uv[v * 2]; outUv[vo * 2 + 1] = uv[v * 2 + 1]; }
          if (outCol) for (let c = 0; c < 4; c++) outCol[vo * 4 + c] = col[v * 4 + c];
          vo++;
        }
        for (let i = 0; i < idx.length; i++) outIdx[io++] = idx[i] + base;
      });
      const outNrm = new Float32Array(outPos.length);
      BABYLON.VertexData.ComputeNormals(outPos, outIdx, outNrm);
      const vd = new BABYLON.VertexData();
      vd.positions = outPos; vd.indices = outIdx; vd.normals = outNrm;
      if (outUv) vd.uvs = outUv;
      if (outCol) vd.colors = outCol;
      const m = new BABYLON.Mesh(`${g.proto.name}_tile`, scene);
      vd.applyToMesh(m);
      m.material = g.proto.material;
      m.receiveShadows = true;
      shadowGen.getShadowMap().renderList.push(m);
      tiles.push({ mesh: m, cx: g.cx, cz: g.cz });
    }
    return tiles;
  }
}

/** Show tiles within `radius` metres of (px,pz); hide the rest. Only touches meshes whose state changes. */
export function updateTileVisibility(tiles, px, pz, radius) {
  const r2 = (radius + TILE_SIZE) * (radius + TILE_SIZE);
  for (const t of tiles) {
    const dx = t.cx - px, dz = t.cz - pz;
    const on = dx * dx + dz * dz < r2;
    if (t.mesh.isEnabled() !== on) t.mesh.setEnabled(on);
  }
}

/**
 * Temporary render diagnostics, enabled with ?debug=wire in the URL.
 * wire: show terrain triangles so winding/culling problems are visible.
 */
export function applyDebugMode(scene, terrain, mode) {
  if (mode === 'wire' && terrain) {
    terrain.material.wireframe = true;
  }
}
