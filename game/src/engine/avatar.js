// Rigged humanoid avatar (CesiumMan.glb, CC-BY 4.0, see public/models/CesiumMan-LICENSE.md).
// Loaded asynchronously. If loading fails, the procedural rig in player.js is used.
//
// The asset has ONE skeletal clip (walk). Locomotion uses it at a speed-matched
// rate. Idle and airborne poses hold a frame of that clip. Swimming plays the
// walk cycle slowly with the body tilted forward. These are approximations, not
// dedicated idle/jump/swim clips.
import * as BABYLON from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { CHARACTER } from '../core/character.js';

const TARGET_HEIGHT = 1.8;
const WALK_REF = CHARACTER.walkSpeed;   // clip is authored at roughly walking speed

export async function loadAvatar(scene, shadowGen) {
  const res = await BABYLON.SceneLoader.ImportMeshAsync('', 'models/', 'CesiumMan.glb', scene);
  const root = new BABYLON.TransformNode('avatar', scene);
  const top = res.meshes[0];
  top.parent = root;

  // Normalise size: scale so the model stands TARGET_HEIGHT tall with its feet on y=0.
  top.computeWorldMatrix(true);
  let minY = Infinity, maxY = -Infinity;
  for (const m of res.meshes) {
    if (!m.getTotalVertices || m.getTotalVertices() === 0) continue;
    m.computeWorldMatrix(true);
    const bb = m.getBoundingInfo().boundingBox;
    minY = Math.min(minY, bb.minimumWorld.y);
    maxY = Math.max(maxY, bb.maximumWorld.y);
  }
  const h = Math.max(0.01, maxY - minY);
  const s = TARGET_HEIGHT / h;
  top.scaling.scaleInPlace(s);
  top.position.y = -minY * s;

  for (const m of res.meshes) {
    if (m.getTotalVertices && m.getTotalVertices() > 0) {
      m.receiveShadows = true;
      shadowGen.addShadowCaster(m);
    }
  }

  const group = res.animationGroups[0] || null;
  if (group) {
    group.start(true, 1, group.from, group.to, false);
    group.pause();
  }
  const clipLen = group ? group.to - group.from : 1;
  let phase = 0;     // seconds into the clip
  let holdPhase = 0; // frame used for idle / air pose

  return {
    root,
    update(ch, dt) {
      root.position.set(ch.x, ch.y, ch.z);
      root.rotation.y = ch.yaw + Math.PI; // clip faces -Z in this asset (checked visually)
      if (!group) return;

      const speed = ch.speed || 0;
      const swimming = !!ch.swimming;
      const airborne = !ch.grounded && !swimming;
      const moving = speed > 0.15 && ch.grounded;

      // Tilt: swimmers lean forward, others stay upright.
      const tiltTarget = swimming ? 1.25 : 0;
      root.rotation.x += (tiltTarget - root.rotation.x) * (1 - Math.exp(-6 * dt));

      if (moving || swimming) {
        const rate = swimming ? 0.55 : Math.min(2.2, Math.max(0.45, speed / WALK_REF));
        phase = (phase + dt * rate) % 1;
        group.goToFrame(group.from + phase * clipLen);
      } else if (airborne) {
        // Hold a stretched frame while in the air (no dedicated jump clip).
        group.goToFrame(group.from + 0.25 * clipLen);
      } else {
        // Idle: slow breathing-like sway of the held pose.
        holdPhase += dt * 0.5;
        group.goToFrame(group.from + (0.02 + 0.01 * Math.sin(holdPhase * 6.28)) * clipLen);
      }
    },
    dispose() { res.meshes.forEach((m) => m.dispose()); root.dispose(); },
  };
}
