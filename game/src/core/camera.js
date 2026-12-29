// Third-person orbit camera logic. Pure math (no Babylon) so it can be tested.
//
// Conventions (left-handed, Y up, forward = +Z when yaw = 0):
//   yaw   : horizontal view angle. Increasing yaw turns the view to the RIGHT.
//   pitch : view elevation. Positive = looking UP, negative = looking DOWN.
//
// Root cause this replaces: the previous ArcRotateCamera used `beta` (a polar
// angle measured from the top), so adding drag-down to beta lowered the camera
// and inverted the vertical look. Here pitch is an explicit elevation angle.

export const CAMERA = {
  pitchMin: -1.15,        // ~ -66 deg: looking down
  pitchMax: 0.42,         // ~ +24 deg: looking up (clamped to avoid flipping)
  distanceDefault: 7,
  distanceMin: 2.2,
  distanceMax: 16,
  pivotHeight: 1.4,       // look at the head, not the feet
  clearance: 0.7,         // minimum camera height above terrain
  rayClearance: 0.25,     // minimum height of the sight line above terrain
  yawSensitivity: 0.0055, // radians per pixel of horizontal drag
  pitchSensitivity: 0.0045,
  smoothing: 14,          // higher = snappier (exponential rate, per second)
};

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export function createCameraState(yaw = 0, pitch = -0.25, distance = CAMERA.distanceDefault) {
  return {
    yaw, pitch, distance,           // current (rendered) values
    targetYaw: yaw,                 // values the input is steering toward
    targetPitch: pitch,
    targetDistance: distance,
  };
}

/**
 * Apply raw drag input. Screen coordinates: dx > 0 = finger moved right,
 * dy > 0 = finger moved DOWN (the browser's convention).
 */
export function applyCameraInput(state, { dx = 0, dy = 0, zoom = 0 }) {
  state.targetYaw += dx * CAMERA.yawSensitivity;
  // Swipe UP (dy < 0) must look UP, so subtract dy.
  state.targetPitch = clamp(state.targetPitch - dy * CAMERA.pitchSensitivity, CAMERA.pitchMin, CAMERA.pitchMax);
  state.targetDistance = clamp(state.targetDistance + zoom * 0.5, CAMERA.distanceMin, CAMERA.distanceMax);
  return state;
}

/** Frame-rate independent smoothing of the rendered camera toward its targets. */
export function smoothCamera(state, dt) {
  const k = 1 - Math.exp(-CAMERA.smoothing * Math.max(0, dt));
  state.yaw += (state.targetYaw - state.yaw) * k;
  state.pitch += (state.targetPitch - state.pitch) * k;
  state.distance += (state.targetDistance - state.distance) * k;
  return state;
}

/** Horizontal unit vectors for the current view (used for movement). */
export function cameraForward(yaw) {
  return { x: Math.sin(yaw), z: Math.cos(yaw) };
}
export function cameraRight(yaw) {
  return { x: Math.cos(yaw), z: -Math.sin(yaw) };
}

/**
 * Compute the camera position and the point it looks at.
 *
 * Obstruction handling (no underground camera, ever):
 *  1. The desired orbit distance is reduced to the largest distance at which
 *     every sample along the pivot->camera line is above the terrain plus
 *     clearance (a sampled terrain "raycast").
 *  2. As a last-resort guard the camera is lifted above the terrain at its
 *     final position. The camera is never placed below the ground.
 *
 * @param {(x:number,z:number)=>number} heightAt terrain height function
 * @returns {{position, target, distance, obstructed:boolean}}
 */
/** Sight line from `a` to `b` stays above the terrain (samples beyond the minimum orbit distance). */
function lineClear(a, b, heightAt) {
  const len = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
  for (let i = 1; i <= 16; i++) {
    const f = i / 16;
    if (len * f < CAMERA.distanceMin) continue;
    const x = a.x + (b.x - a.x) * f, y = a.y + (b.y - a.y) * f, z = a.z + (b.z - a.z) * f;
    if (y < heightAt(x, z) + CAMERA.rayClearance) return false;
  }
  return true;
}

export function cameraPose(state, pivot, heightAt) {
  const target = { x: pivot.x, y: pivot.y + CAMERA.pivotHeight, z: pivot.z };
  const desired = clamp(state.distance, CAMERA.distanceMin, CAMERA.distanceMax);

  // Solve for one pitch. `lifted` means no valid spot existed on the orbit and the
  // camera had to be raised by the last-resort guard (which can break the sight line).
  const solve = (pitch) => {
    const cp = Math.cos(pitch);
    const look = { x: cp * Math.sin(state.yaw), y: Math.sin(pitch), z: cp * Math.cos(state.yaw) };
    const at = (d) => ({ x: target.x - look.x * d, y: target.y - look.y * d, z: target.z - look.z * d });
    const STEP = 0.25;
    let limit = desired;
    let obstructed = false;

    // 1) Sight line: the first sample under the terrain limits the orbit distance.
    for (let t = CAMERA.distanceMin; t <= desired + 1e-9; t += STEP) {
      const p = at(t);
      if (p.y < heightAt(p.x, p.z) + CAMERA.rayClearance) {
        limit = Math.max(CAMERA.distanceMin, t - STEP);
        obstructed = true;
        break;
      }
    }
    // 2) The camera itself needs clearance above the ground.
    const endOk = (d) => {
      const p = at(d);
      return p.y >= heightAt(p.x, p.z) + CAMERA.clearance;
    };
    while (limit > CAMERA.distanceMin && !endOk(limit)) {
      limit = Math.max(CAMERA.distanceMin, limit - STEP);
      obstructed = true;
    }
    let pos = at(limit);
    const floor = heightAt(pos.x, pos.z) + CAMERA.clearance;
    let lifted = false;
    if (pos.y < floor) {
      pos = { x: pos.x, y: floor, z: pos.z };
      obstructed = true;
      lifted = true;
      // Raise further until the sight line from the head to the camera is clear too.
      for (let k = 0; k < 60 && !lineClear(target, pos, heightAt); k++) {
        pos = { x: pos.x, y: pos.y + 0.5, z: pos.z };
      }
    }
    return { position: pos, target, distance: Math.hypot(pos.x - target.x, pos.y - target.y, pos.z - target.z), obstructed, lifted, pitch };
  };

  let sol = solve(state.pitch);
  // Automatic repositioning: if the camera had to be lifted, look down a little
  // more (the camera drops toward the head) until a clean, unlifted pose exists.
  if (sol.lifted) {
    for (let p = state.pitch - 0.03; p >= CAMERA.pitchMin; p -= 0.03) {
      const alt = solve(p);
      if (!alt.lifted) { sol = alt; break; }
    }
  }
  return { position: sol.position, target: sol.target, distance: sol.distance, obstructed: sol.obstructed, pitch: sol.pitch };
}

/**
 * Effective orbit distance: pulls in INSTANTLY when something blocks the view
 * (attack), and recovers slowly afterwards (release). Avoids both clipping and
 * a rubbery camera.
 */
export function smoothDistance(current, desired, dt) {
  const rate = desired < current ? 25 : 3;
  return current + (desired - current) * (1 - Math.exp(-rate * Math.max(0, dt)));
}
