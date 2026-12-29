// Third-person character locomotion, including water. Pure logic: no Babylon, no DOM.
//
// Land:   camera-relative joystick -> eased velocity -> collision -> ground snap.
// Shallow water (wading): walk on the lake bed at reduced speed.
// Deep water (swimming):  the body floats at a fixed draft below the surface,
//                         moves slower, jump becomes a stroke upward, and the
//                         character can never sink below the lake bed.
import { fieldHeight as terrainHeight, WORLD } from './terrain.js';
import { cameraForward, cameraRight } from './camera.js';

export const CHARACTER = {
  radius: 0.4,
  height: 1.8,
  walkSpeed: 2.6,
  runSpeed: 6.2,
  accel: 9,           // 1/s, how fast we reach the target speed
  decel: 13,          // 1/s, how fast we stop (stopping is snappier)
  turnRate: 11,       // 1/s, facing turn speed (exponential)
  gravity: -22,
  jumpVelocity: 8.0,
  stepDown: 0.35,     // metres: max drop we stick to while walking
  wadeFactor: 0.7,    // speed multiplier in shallow water
  swimSpeed: 2.4,     // m/s at full stick while swimming (independent of land speed, approx 2.2-2.6)
  swimDepth: 0.8,     // water deeper than this (below surface) means swimming
  swimDraft: 0.6,     // metres the body floats below the water surface
  swimStroke: 3.2,    // upward velocity of a jump-stroke in water
};

/** Height the character floats at while swimming (feet below surface by swimDraft). */
export function swimFloatY() {
  return WORLD.waterLevel - CHARACTER.swimDraft;
}

export function createCharacter(x, z) {
  return {
    x,
    y: terrainHeight(x, z),
    z,
    vx: 0,
    vz: 0,
    vy: 0,
    grounded: true,
    swimming: false,
    wading: false,
    yaw: 0,
    speed: 0,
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
 * Joystick (x right, y forward, each in [-1,1]) -> world direction, relative to
 * the camera yaw. Returns a unit vector, or zero.
 */
export function joystickToWorldDirection(joyX, joyY, cameraYaw) {
  const f = cameraForward(cameraYaw);
  const r = cameraRight(cameraYaw);
  const x = r.x * joyX + f.x * joyY;
  const z = r.z * joyX + f.z * joyY;
  const len = Math.hypot(x, z);
  return len > 1e-6 ? { x: x / len, z: z / len } : { x: 0, z: 0 };
}

/** Classify the environment at a ground position. */
export function environmentAt(ground) {
  const level = WORLD.waterLevel;
  if (ground < level - CHARACTER.swimDepth) return 'swim';
  if (ground < level) return 'wade';
  return 'land';
}

/**
 * @param {object} ch        character state (mutated and returned)
 * @param {object} input     { joyX, joyY, magnitude (0..1), cameraYaw, jump }
 * @param {number} dt        seconds (clamped)
 * @param {object} colliders Colliders instance (walls, trees, buildings)
 */
export function stepCharacter(ch, input, dt, colliders) {
  dt = Math.min(Math.max(dt, 0), 1 / 20);

  const groundHere = terrainHeight(ch.x, ch.z);
  const env = environmentAt(groundHere);
  ch.swimming = env === 'swim';
  ch.wading = env === 'wade';
  const envFactor = env === 'wade' ? CHARACTER.wadeFactor : 1;

  const mag = Math.min(1, Math.max(0, input.magnitude || 0));
  const dir = joystickToWorldDirection(input.joyX || 0, input.joyY || 0, input.cameraYaw || 0);

  let targetSpeed = 0;
  if (mag > 0.02) {
    ch.running = mag > 0.85 && !ch.swimming;
    if (ch.swimming) targetSpeed = CHARACTER.swimSpeed * (0.5 + 0.5 * mag);
    else targetSpeed = (ch.running ? CHARACTER.runSpeed : CHARACTER.walkSpeed * (0.3 + 0.7 * mag)) * envFactor;
  } else {
    ch.running = false;
  }
  const tvx = dir.x * targetSpeed;
  const tvz = dir.z * targetSpeed;

  const curSpeed = Math.hypot(ch.vx, ch.vz);
  const rate = targetSpeed > curSpeed ? CHARACTER.accel : CHARACTER.decel;
  const k = 1 - Math.exp(-rate * dt);
  ch.vx += (tvx - ch.vx) * k;
  ch.vz += (tvz - ch.vz) * k;

  const x0 = ch.x;
  const z0 = ch.z;
  moveWithCollision(ch, ch.vx * dt, ch.vz * dt, colliders);
  if (dt > 0) {
    ch.vx = (ch.x - x0) / dt;
    ch.vz = (ch.z - z0) / dt;
  }
  ch.speed = Math.hypot(ch.vx, ch.vz);

  if (ch.speed > 0.25) {
    const want = Math.atan2(ch.vx, ch.vz);
    ch.yaw += angleDiff(ch.yaw, want) * (1 - Math.exp(-CHARACTER.turnRate * dt));
  }

  const ground = terrainHeight(ch.x, ch.z);
  if (ch.swimming) {
    swimVertical(ch, input, dt, ground);
  } else {
    landVertical(ch, input, dt, ground);
  }

  const c = clampToWorldLocal(ch.x, ch.z);
  ch.x = c.x;
  ch.z = c.z;
  return ch;
}

function landVertical(ch, input, dt, ground) {
  const wasGrounded = ch.grounded;
  if (input.jump && ch.grounded) {
    ch.vy = CHARACTER.jumpVelocity;
    ch.grounded = false;
  }
  ch.vy += CHARACTER.gravity * dt;
  ch.y += ch.vy * dt;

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
}

function swimVertical(ch, input, dt, ground) {
  const floatY = swimFloatY();
  if (input.jump) ch.vy = Math.max(ch.vy, CHARACTER.swimStroke);
  // Buoyancy: spring toward the float height with damping. No gravity in water.
  const springAccel = -(ch.y - floatY) * 14 - ch.vy * 5;
  ch.vy += springAccel * dt;
  ch.y += ch.vy * dt;
  if (ch.y < ground) {          // never through the lake bed
    ch.y = ground;
    ch.vy = Math.max(0, ch.vy);
  }
  ch.grounded = false;
  ch.airTime = 0;
}

/** World bounds, local to avoid a circular import with terrain's helper. */
function clampToWorldLocal(x, z) {
  const half = WORLD.size / 2 - 6;
  return { x: Math.min(half, Math.max(-half, x)), z: Math.min(half, Math.max(-half, z)) };
}

/** Move in XZ with sub-steps (no tunnelling), sliding along obstacles. */
function moveWithCollision(ch, dx, dz, colliders) {
  const dist = Math.hypot(dx, dz);
  if (dist < 1e-6) return; // stationary: skip collision work entirely
  const parts = Math.max(1, Math.ceil(dist / 0.2));
  const sx = dx / parts;
  const sz = dz / parts;
  for (let i = 0; i < parts; i++) {
    const r = colliders.resolve(ch.x + sx, ch.z + sz, CHARACTER.radius);
    ch.x = r.x;
    ch.z = r.z;
  }
}
