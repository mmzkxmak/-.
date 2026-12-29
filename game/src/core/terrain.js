// Pure terrain definition: height function + city layout. Shared by rendering,
// object placement, collision and player ground-snapping so everything agrees.
import { fbm } from './noise.js';

export const WORLD = {
  size: 640,            // square world, metres (x and z from -size/2 to +size/2)
  waterLevel: 0,        // heights below this are water
  spawn: { x: 0, z: 20 },
  city: { x: -90, z: 70, radius: 52, height: 3 },
  massif: { x: 80, z: -150, radius: 190 },
};

const clamp01 = (t) => Math.min(1, Math.max(0, t));
const smoothstep = (t) => t * t * (3 - 2 * t);

/** World height in metres at (x, z). */
export function terrainHeight(x, z) {
  // Rolling hills and small bumps.
  let h = (fbm(x * 0.011, z * 0.011, 4, 1) - 0.5) * 16 + 3;
  h += (fbm(x * 0.045, z * 0.045, 3, 7) - 0.5) * 2.2;

  // Mountain massif: ridged noise, strongest near its centre.
  const m = WORLD.massif;
  const dm = Math.hypot(x - m.x, z - m.z);
  const falloff = clamp01(1 - dm / m.radius);
  if (falloff > 0) {
    const n = fbm(x * 0.021, z * 0.021, 5, 3);
    const ridge = 1 - Math.abs(n * 2 - 1);
    h += Math.pow(falloff, 1.4) * ridge * ridge * 95;
  }

  // Flatten the city plateau, blending smoothly back to natural terrain.
  const c = WORLD.city;
  const dc = Math.hypot(x - c.x, z - c.z);
  const t = smoothstep(clamp01((dc - c.radius) / 18));
  h = c.height + (h - c.height) * t;

  return h;
}

/** Terrain is "deep water" where the player cannot walk. */
export function isDeepWater(x, z) {
  return terrainHeight(x, z) < WORLD.waterLevel - 0.4;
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
