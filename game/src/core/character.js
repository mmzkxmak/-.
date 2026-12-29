// Third-person character locomotion. Pure logic: no Babylon, no DOM.
//
// Model:
//  - Desired direction comes from the joystick, interpreted RELATIVE TO THE
//    CAMERA's horizontal yaw (camera-relative movement).
//  - Horizontal velocity eases toward the target velocity with separate
//    acceleration / deceleration rates. All easing is exponential in dt, so the
//    motion is the same at 30, 60 or 120 FPS.
//  - Collisions correct the real displacement; the velocity is rewritten to the
//    displacement that actually happened, so the character slides along walls
//    instead of jittering or snapping.
//  - Facing turns smoothly toward the direction of travel (shortest arc).
import { terrainHeight, isDeepWater, clampToWorld } from './terrain.js';
import { cameraForward, cameraRight } from './camera.js';

export const CHARACTER = {
  radius: 0.4,
  height: 1.8,
  walkSpeed: 2.6,
  runSpeed: 6.2,
  accel: 9,          // 1/s, how fast we reach the target speed
  decel: 13,         // 1/s, how fast we stop (stopping is snappier)
  turnRate: 11,      // 1/s, facing turn speed (exponential)
  gravity: -22,
  jumpVelocity: 8.0,
  stepDown: 0.35,    // metres: max drop we stick to while walking
};

export function createCharacter(x, z) {
  return {
    x,
    y: terrainHeight(x, z),
    z,
    vx: 0,             // horizontal velocity (m/s), actual achieved motion
    vz: 0,
    vy: 0,
    grounded: true,
    yaw: 0,            // facing (radians, around Y)
    speed: 0,          // smoothed horizontal speed, drives animation
    airTime: 0,
    running: false,
  };
}

/** Shortest signed angle from a to b, in (-PI, PI]. */
export function angleDiff(a, b) {
  let d = (b - a) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d <= -Math.PI) d += Math.PI * 2;
  return d;
}

/**
 * Convert joystick input (x right, y forward, each in [-1,1]) into a world-space
 * direction, using the camera yaw. Returns a unit vector or zero.
 */
export function joystickToWorldDirection(joyX, joyY, cameraYaw) {
  const f = cameraForward(cameraYaw);
  const r = cameraRight(cameraYaw);
  const x = r.x * joyX + f.x * joyY;
  const z = r.z * joyX + f.z * joyY;
  const len = Math.hypot(x, z);
  return len > 1e-6 ? { x: x / len, z: z / len } : { x: 0, z: 0 };
}

/**
 * Advance the character one step.
 * @param {object} ch        character state (mutated and returned)
 * @param {object} input     { joyX, joyY, magnitude (0..1), cameraYaw, jump }
 * @param {number} dt        seconds (clamped)
 * @param {object} colliders Colliders instance
 */
export function stepCharacter(ch, input, dt, colliders) {
  dt = Math.min(Math.max(dt, 0), 1 / 20);

  const mag = Math.min(1, Math.max(0, input.magnitude || 0));
  const dir = joystickToWorldDirection(input.joyX || 0, input.joyY || 0, input.cameraYaw || 0);

  // Target speed: walk scales with stick deflection; past 85% it becomes run.
  let targetSpeed = 0;
  if (mag > 0.02) {
    ch.running = mag > 0.85;
    targetSpeed = ch.running ? CHARACTER.runSpeed : CHARACTER.walkSpeed * (0.3 + 0.7 * mag);
  } else {
    ch.running = false;
  }
  const tvx = dir.x * targetSpeed;
  const tvz = dir.z * targetSpeed;

  // Exponential easing: accelerate or decelerate depending on direction of change.
  const curSpeed = Math.hypot(ch.vx, ch.vz);
  const rate = targetSpeed > curSpeed ? CHARACTER.accel : CHARACTER.decel;
  const k = 1 - Math.exp(-rate * dt);
  ch.vx += (tvx - ch.vx) * k;
  ch.vz += (tvz - ch.vz) * k;

  // Move with collision and water blocking; then keep velocity consistent with
  // what actually happened (prevents "stuck but still pushing" drift).
  const x0 = ch.x;
  const z0 = ch.z;
  moveWithCollision(ch, ch.vx * dt, ch.vz * dt, colliders);
  if (dt > 0) {
    ch.vx = (ch.x - x0) / dt;
    ch.vz = (ch.z - z0) / dt;
  }
  ch.speed = Math.hypot(ch.vx, ch.vz);

  // Smooth facing toward direction of travel (only when really moving).
  if (ch.speed > 0.25) {
    const want = Math.atan2(ch.vx, ch.vz);
    ch.yaw += angleDiff(ch.yaw, want) * (1 - Math.exp(-CHARACTER.turnRate * dt));
  }

  // Jump and vertical motion.
  const wasGrounded = ch.grounded;
  if (input.jump && ch.grounded) {
    ch.vy = CHARACTER.jumpVelocity;
    ch.grounded = false;
  }
  ch.vy += CHARACTER.gravity * dt;
  ch.y += ch.vy * dt;
  const ground = terrainHeight(ch.x, ch.z);
  // Step-down snap: small drops (bumps, the top of a hump) keep us on the ground
  // instead of bouncing into micro-air, which looked like jitter. Jumps are unaffected.
  const snapDown = wasGrounded && ch.vy <= 0 && ch.y - ground < CHARACTER.stepDown;
  if (ch.y <= ground || snapDown) {
    ch.y = ground;
    ch.vy = 0;
    ch.grounded = true;
    ch.airTime = 0;
  } else {
    ch.grounded = false;
    ch.airTime += dt;
  }

  const c = clampToWorld(ch.x, ch.z);
  ch.x = c.x;
  ch.z = c.z;
  return ch;
}

/** Move in XZ with sub-steps (no tunnelling), sliding along obstacles. */
function moveWithCollision(ch, dx, dz, colliders) {
  const dist = Math.hypot(dx, dz);
  const parts = Math.max(1, Math.ceil(dist / 0.2));
  const sx = dx / parts;
  const sz = dz / parts;
  for (let i = 0; i < parts; i++) {
    const r = colliders.resolve(ch.x + sx, ch.z + sz, CHARACTER.radius);
    let nx = r.x;
    let nz = r.z;
    if (isDeepWater(nx, nz)) {
      if (!isDeepWater(nx, ch.z)) nz = ch.z;        // slide along x
      else if (!isDeepWater(ch.x, nz)) nx = ch.x;   // slide along z
      else break;                                    // blocked by water
    }
    ch.x = nx;
    ch.z = nz;
  }
}
