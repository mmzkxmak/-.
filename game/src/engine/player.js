// Third-person character rig (primitive humanoid) with procedural animation.
// Physics lives in core/character.js; this file only renders and animates.
import * as BABYLON from '@babylonjs/core';
import { CHARACTER } from '../core/character.js';

export function buildPlayer(scene, shadowGen) {
  const root = new BABYLON.TransformNode('player', scene);

  const mat = (name, r, g, b) => {
    const m = new BABYLON.StandardMaterial(name, scene);
    m.diffuseColor = new BABYLON.Color3(r, g, b);
    m.specularColor = new BABYLON.Color3(0.1, 0.1, 0.1);
    return m;
  };
  const shirt = mat('shirtMat', 0.15, 0.45, 0.85);
  const pants = mat('pantsMat', 0.18, 0.18, 0.22);
  const skin = mat('skinMat', 0.93, 0.76, 0.62);
  const hair = mat('hairMat', 0.12, 0.08, 0.05);

  const torso = BABYLON.MeshBuilder.CreateBox('torso', { width: 0.5, height: 0.62, depth: 0.28 }, scene);
  torso.material = shirt;
  torso.parent = root;
  torso.position.y = 1.2;

  const head = BABYLON.MeshBuilder.CreateSphere('head', { diameter: 0.3, segments: 12 }, scene);
  head.material = skin;
  head.parent = root;
  head.position.y = 1.62;

  const hairMesh = BABYLON.MeshBuilder.CreateSphere('hair', { diameter: 0.32, segments: 10, slice: 0.5 }, scene);
  hairMesh.material = hair;
  hairMesh.parent = head;
  hairMesh.position.y = 0.03;

  // Legs & arms are pivoted at the joint so rotation looks natural.
  const makeLimb = (name, pivotX, pivotY, length, width, material) => {
    const pivot = new BABYLON.TransformNode(name + 'Pivot', scene);
    pivot.parent = root;
    pivot.position.set(pivotX, pivotY, 0);
    const limb = BABYLON.MeshBuilder.CreateCylinder(name, { height: length, diameter: width, tessellation: 8 }, scene);
    limb.material = material;
    limb.parent = pivot;
    limb.position.y = -length / 2;
    return pivot;
  };
  const legL = makeLimb('legL', -0.14, 0.9, 0.85, 0.16, pants);
  const legR = makeLimb('legR', 0.14, 0.9, 0.85, 0.16, pants);
  const armL = makeLimb('armL', -0.33, 1.5, 0.6, 0.12, shirt);
  const armR = makeLimb('armR', 0.33, 1.5, 0.6, 0.12, shirt);

  // Shadows from all body parts.
  for (const m of [torso, head, hairMesh, ...root.getChildMeshes()]) {
    m.receiveShadows = true;
    shadowGen.getShadowMap().renderList.push(m);
  }

  // Dark disc under the feet, helps depth perception on the terrain.
  const blob = BABYLON.MeshBuilder.CreateDisc('blob', { radius: 0.5, tessellation: 24 }, scene);
  blob.rotation.x = Math.PI / 2;
  blob.position.y = 0.03;
  blob.parent = root;
  const blobMat = new BABYLON.StandardMaterial('blobMat', scene);
  blobMat.diffuseColor = new BABYLON.Color3(0, 0, 0);
  blobMat.emissiveColor = new BABYLON.Color3(0, 0, 0);
  blobMat.alpha = 0.35;
  blobMat.disableLighting = true;
  blob.material = blobMat;

  let phase = 0;
  let breath = 0;
  let landing = 0;

  /**
   * Sync the rig to the physics state and play the matching animation.
   * @param {object} ch character state from core/character.js
   * @param {number} dt seconds
   */
  function update(ch, dt) {
    root.position.set(ch.x, ch.y, ch.z);

    // Smoothly turn toward facing direction.
    let diff = ch.yaw - root.rotation.y;
    diff = Math.atan2(Math.sin(diff), Math.cos(diff));
    root.rotation.y += diff * Math.min(1, dt * 12);

    breath += dt;
    const speedNorm = Math.min(1, ch.speed / CHARACTER.runSpeed);

    if (!ch.grounded) {
      // Airborne pose: tuck legs, raise arms.
      const t = Math.min(1, ch.airTime * 6);
      legL.rotation.x += (-0.55 - legL.rotation.x) * Math.min(1, dt * 10);
      legR.rotation.x += (0.2 - legR.rotation.x) * Math.min(1, dt * 10);
      armL.rotation.x += (-2.4 * t - armL.rotation.x) * Math.min(1, dt * 10);
      armR.rotation.x += (-2.4 * t - armR.rotation.x) * Math.min(1, dt * 10);
      armL.rotation.z = -0.15;
      armR.rotation.z = 0.15;
      landing = 1;
      torso.position.y = 1.2;
    } else {
      if (landing > 0.5) landing = 0.5; // small landing dip
      landing = Math.max(0, landing - dt * 4);
      // Walk/run cycle: frequency and amplitude scale with speed.
      phase += dt * (3 + speedNorm * 9) * (speedNorm > 0.01 ? 1 : 0);
      const amp = 0.15 + speedNorm * 0.65;
      const swing = Math.sin(phase) * amp;
      legL.rotation.x += (swing - legL.rotation.x) * Math.min(1, dt * 18);
      legR.rotation.x += (-swing - legR.rotation.x) * Math.min(1, dt * 18);
      armL.rotation.x += (-swing * 0.8 - armL.rotation.x) * Math.min(1, dt * 18);
      armR.rotation.x += (swing * 0.8 - armR.rotation.x) * Math.min(1, dt * 18);
      armL.rotation.z += (-0.08 - armL.rotation.z) * Math.min(1, dt * 10);
      armR.rotation.z += (0.08 - armR.rotation.z) * Math.min(1, dt * 10);
      // Idle breathing when still.
      const idle = speedNorm < 0.01 ? Math.sin(breath * 2.2) * 0.03 : 0;
      torso.position.y = 1.2 + Math.abs(Math.sin(phase * 2)) * 0.03 * speedNorm - landing * 0.05 + idle;
      head.position.y = 1.62 + (torso.position.y - 1.2);
    }
  }

  return { root, update };
}
