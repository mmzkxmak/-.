// Pure terrain definition: height function + city layout + water mask.
// Shared by rendering, object placement, collision and ground-snapping so
// everything agrees. Tuned by measurement (see tests/terrain.stats.test.js).
import { fbm, valueNoise } from './noise.js';

export const WORLD = {
  size: 640,            // square world, metres (x and z from -size/2 to +size/2)
  waterLevel: 0,        // terrain below this height is water (lakes, sea basins)
  spawn: { x: 0, z: 20 },
  city: { x: -95, z: 60, radius: 50, height: 9 },
  massif: { x: 110, z: -150, radius: 200, peak: 150 },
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
    h += Math.pow(falloff, 1.2) * Math.pow(ridge, 2.2) * m.peak;
  }
  return h;
}

/** World height in metres at (x, z). */
export function terrainHeight(x, z) {
  let h = naturalHeight(x, z);

  // Flatten the city plateau, blending smoothly back to natural terrain.
  const c = WORLD.city;
  const dc = Math.hypot(x - c.x, z - c.z);
  const t = smoothstep(clamp01((dc - c.radius) / 35));
  h = c.height + (h - c.height) * t;

  return h;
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
      const h = terrainHeight(x, z);
      if (h > WORLD.waterLevel + 3 && h < 25 && slopeAt(x, z, 2) < 0.25 && !inCity(x, z, 10)) {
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
