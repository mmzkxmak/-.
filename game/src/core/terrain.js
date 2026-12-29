// Pure terrain definition: height function + city layout + water mask.
// Shared by rendering, object placement, collision and ground-snapping so
// everything agrees. Tuned by measurement (see tests/terrain.stats.test.js).
import { fbm, valueNoise } from './noise.js';

export const WORLD = {
  size: 640,            // square world, metres (x and z from -size/2 to +size/2)
  waterLevel: 0,        // terrain below this height is water (lakes, sea basins)
  spawn: { x: 0, z: 20 },
  city: { x: -95, z: 60, radius: 50 },
  massif: { x: 110, z: -150, radius: 200, peak: 115 },
};

const clamp01 = (t) => Math.min(1, Math.max(0, t));
const smoothstep = (t) => t * t * (3 - 2 * t);

/** Natural (un-modified) terrain height. */
function naturalHeight(x, z) {
  // Domain warp: displace sample coordinates with low-frequency noise so
  // ridges and valleys look organic rather than blob-like.
  const wx = x + (valueNoise(x * 0.004, z * 0.004, 21) - 0.5) * 120;
  const wz = z + (valueNoise(x * 0.004, z * 0.004, 22) - 0.5) * 120;

  // Broad hills: roughly -35 .. +45 m.
  let h = (fbm(wx * 0.0065, wz * 0.0065, 4, 1) - 0.5) * 80 + 14;
  // Medium undulation and small bumps.
  h += (fbm(x * 0.03, z * 0.03, 4, 7) - 0.5) * 9;
  h += (fbm(x * 0.12, z * 0.12, 2, 9) - 0.5) * 1.6;

  // Mountain massif: ridged multifractal, strongest near its centre.
  const m = WORLD.massif;
  const dm = Math.hypot(x - m.x, z - m.z);
  const falloff = clamp01(1 - dm / m.radius);
  if (falloff > 0) {
    const n = fbm(wx * 0.014, wz * 0.014, 5, 3);
    const ridge = 1 - Math.abs(n * 2 - 1);
    h += Math.pow(falloff, 1.2) * Math.pow(ridge, 1.4) * m.peak;
  }
  return h;
}

// City base: the average natural height under the city footprint. The whole
// footprint is levelled to this value, so roads and buildings sit on the ground
// instead of on a floating platform.
let cityBaseHeight = null;
export function cityBase() {
  if (cityBaseHeight === null) {
    const c = WORLD.city;
    let sum = 0, n = 0;
    for (let x = c.x - c.radius; x <= c.x + c.radius; x += 4) {
      for (let z = c.z - c.radius; z <= c.z + c.radius; z += 4) {
        if (Math.hypot(x - c.x, z - c.z) > c.radius) continue;
        sum += naturalHeight(x, z);
        n++;
      }
    }
    cityBaseHeight = sum / Math.max(1, n);
  }
  return cityBaseHeight;
}

/** World height in metres at (x, z). */
export function terrainHeight(x, z) {
  let h = naturalHeight(x, z);

  // Level the city footprint, blending smoothly back to natural terrain.
  const c = WORLD.city;
  const dc = Math.hypot(x - c.x, z - c.z);
  const t = smoothstep(clamp01((dc - c.radius) / 35));
  const base = cityBase();
  h = base + (h - base) * t;

  return h;
}

// ---- Cached height field (runtime queries) ----
// terrainHeight() evaluates ~20 noise octaves, far too costly to call dozens of
// times per frame. We sample it once on a regular grid and use bilinear lookups.
const FIELD_STEP = 2;                       // metres between samples
const FIELD_N = WORLD.size / FIELD_STEP + 1;
let field = null;

/** Build the height grid (once). Returns the Float32Array. */
export function buildHeightField() {
  if (field) return field;
  const f = new Float32Array(FIELD_N * FIELD_N);
  const half = WORLD.size / 2;
  for (let j = 0; j < FIELD_N; j++) {
    for (let i = 0; i < FIELD_N; i++) {
      f[j * FIELD_N + i] = terrainHeight(-half + i * FIELD_STEP, -half + j * FIELD_STEP);
    }
  }
  field = f;
  return f;
}

/** Fast bilinear height from the cached grid. Matches terrainHeight within a few cm on this grid. */
export function fieldHeight(x, z) {
  if (!field) buildHeightField();
  const half = WORLD.size / 2;
  let gx = (x + half) / FIELD_STEP;
  let gz = (z + half) / FIELD_STEP;
  gx = gx < 0 ? 0 : gx > FIELD_N - 1.000001 ? FIELD_N - 1.000001 : gx;
  gz = gz < 0 ? 0 : gz > FIELD_N - 1.000001 ? FIELD_N - 1.000001 : gz;
  const i = Math.floor(gx), j = Math.floor(gz);
  const fx = gx - i, fz = gz - j;
  const k = j * FIELD_N + i;
  const a = field[k], b = field[k + 1], c = field[k + FIELD_N], d = field[k + FIELD_N + 1];
  return a + (b - a) * fx + (c - a) * fz + (a - b - c + d) * fx * fz;
}

export const FIELD = { step: FIELD_STEP, n: FIELD_N };

/** Slope from the cached field (same meaning as slopeAt, for runtime use). */
export function fieldSlope(x, z, d = 1) {
  const dx = (fieldHeight(x + d, z) - fieldHeight(x - d, z)) / (2 * d);
  const dz = (fieldHeight(x, z + d) - fieldHeight(x, z - d)) / (2 * d);
  return Math.hypot(dx, dz);
}

/** Water surface is only where terrain dips below the water level. */
export function isWaterAt(x, z) {
  return terrainHeight(x, z) < WORLD.waterLevel;
}

/** Terrain is "deep water" where the player cannot walk. */
export function isDeepWater(x, z) {
  return terrainHeight(x, z) < WORLD.waterLevel - 0.4;
}

/** Local slope magnitude (rise over run) at (x, z). */
export function slopeAt(x, z, d = 1) {
  const dx = (terrainHeight(x + d, z) - terrainHeight(x - d, z)) / (2 * d);
  const dz = (terrainHeight(x, z + d) - terrainHeight(x, z - d)) / (2 * d);
  return Math.hypot(dx, dz);
}

/**
 * Find a dry, gently sloped spawn point near the configured one so the player
 * never starts in water or on a cliff. Deterministic.
 */
export function findSpawn() {
  const s = WORLD.spawn;
  for (let r = 0; r < 200; r += 4) {
    for (let k = 0; k < Math.max(1, r) * 4; k++) {
      const a = (k / (Math.max(1, r) * 4)) * Math.PI * 2;
      const x = s.x + Math.cos(a) * r;
      const z = s.z + Math.sin(a) * r;
      const h = fieldHeight(x, z);
      if (h > WORLD.waterLevel + 3 && h < 25 && fieldSlope(x, z, 2) < 0.25 && !inCity(x, z, 10)) {
        return { x, z };
      }
    }
  }
  return { x: s.x, z: s.z };
}

/** Clamp a position to the playable square. */
export function clampToWorld(x, z, margin = 6) {
  const half = WORLD.size / 2 - margin;
  return { x: Math.min(half, Math.max(-half, x)), z: Math.min(half, Math.max(-half, z)) };
}

/** Deterministic seeded random generator (mulberry32). */
export function seededRandom(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** True if (x,z) is inside the city footprint (used to keep trees/rocks out). */
export function inCity(x, z, pad = 0) {
  const c = WORLD.city;
  return Math.hypot(x - c.x, z - c.z) < c.radius + pad;
}
