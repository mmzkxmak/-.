// Third-person character physics/state. Pure logic: no Babylon, no DOM.
import { terrainHeight, isDeepWater, clampToWorld, WORLD } from './terrain.js';

export const CHARACTER = {
  radius: 0.4,
  height: 1.8,
  walkSpeed: 3.2,
  runSpeed: 7.0,
  gravity: -22,
  jumpVelocity: 8.2,
};

export function createCharacter(x = WORLD.spawn.x, z = WORLD.spawn.z) {
  return {
    x,
    y: terrainHeight(x, z),
    z,
    vy: 0,
    grounded: true,
    yaw: 0,      // facing direction (radians, around Y)
    speed: 0,    // current horizontal speed (m/s), used for animation
    airTime: 0,
  };
}

/**
 * Advance the character one step.
 * @param {object} ch         character state (mutated and returned)
 * @param {object} input      { dirX, dirZ, magnitude (0..1), jump (bool) }
 *                            dirX/dirZ are a world-space direction (need not be normalised)
 * @param {number} dt         seconds, clamped by caller
 * @param {object} colliders  Colliders instance
 */
export function stepCharacter(ch, input, dt, colliders) {
  dt = Math.min(Math.max(dt, 0), 1 / 20);

  // Horizontal movement.
  const mag = Math.min(1, Math.max(0, input.magnitude || 0));
  const len = Math.hypot(input.dirX || 0, input.dirZ || 0);
  if (mag > 0.01 && len > 1e-6) {
    const dx = input.dirX / len;
    const dz = input.dirZ / len;
    // Stick past ~85% deflection = run; otherwise walk proportionally.
    const speed = mag > 0.85 ? CHARACTER.runSpeed : CHARACTER.walkSpeed * (0.35 + 0.65 * mag);
    const stepX = dx * speed * dt;
    const stepZ = dz * speed * dt;
    ch.yaw = Math.atan2(dx, dz);
    ch.speed = speed;
    moveWithCollision(ch, stepX, stepZ, colliders);
  } else {
    ch.speed = 0;
  }

  // Jump.
  if (input.jump && ch.grounded) {
    ch.vy = CHARACTER.jumpVelocity;
    ch.grounded = false;
  }

  // Vertical motion.
  ch.vy += CHARACTER.gravity * dt;
  ch.y += ch.vy * dt;
  const ground = terrainHeight(ch.x, ch.z);
  if (ch.y <= ground) {
    ch.y = ground;
    ch.vy = 0;
    ch.grounded = true;
    ch.airTime = 0;
  } else {
    ch.grounded = false;
    ch.airTime += dt;
  }

  // Keep inside the world.
  const c = clampToWorld(ch.x, ch.z);
  ch.x = c.x;
  ch.z = c.z;
  return ch;
}

/** Move in XZ, sliding along obstacles and refusing to enter deep water. */
function moveWithCollision(ch, stepX, stepZ, colliders) {
  // Sub-step to avoid tunnelling through thin obstacles at high speed.
  const dist = Math.hypot(stepX, stepZ);
  const parts = Math.max(1, Math.ceil(dist / 0.25));
  const sx = stepX / parts;
  const sz = stepZ / parts;
  for (let i = 0; i < parts; i++) {
    let nx = ch.x + sx;
    let nz = ch.z + sz;
    const r = colliders.resolve(nx, nz, CHARACTER.radius);
    nx = r.x;
    nz = r.z;
    if (isDeepWater(nx, nz)) {
      // Try sliding along each axis before giving up.
      if (!isDeepWater(nx, ch.z)) {
        nz = ch.z;
      } else if (!isDeepWater(ch.x, nz)) {
        nx = ch.x;
      } else {
        break;
      }
    }
    ch.x = nx;
    ch.z = nz;
  }
}
