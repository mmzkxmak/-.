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
 * The camera never drops below the terrain: if the orbit would go under the
 * ground, it slides closer to the pivot instead.
 * @param {(x:number,z:number)=>number} heightAt terrain height function
 */
export function cameraPose(state, pivot, heightAt) {
  const cp = Math.cos(state.pitch);
  const look = { x: cp * Math.sin(state.yaw), y: Math.sin(state.pitch), z: cp * Math.cos(state.yaw) };
  const target = { x: pivot.x, y: pivot.y + CAMERA.pivotHeight, z: pivot.z };

  let d = state.distance;
  let pos = null;
  for (; d >= CAMERA.distanceMin; d -= 0.25) {
    pos = {
      x: target.x - look.x * d,
      y: target.y - look.y * d,
      z: target.z - look.z * d,
    };
    if (pos.y >= heightAt(pos.x, pos.z) + CAMERA.clearance) break;
  }
  if (d < CAMERA.distanceMin) {
    d = CAMERA.distanceMin;
    pos = { x: target.x - look.x * d, y: target.y - look.y * d, z: target.z - look.z * d };
  }
  return { position: pos, target, distance: d };
}
