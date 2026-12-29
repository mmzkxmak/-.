// Third-person character rig (primitive humanoid with real joints) and its
// procedural animation. Physics lives in core/character.js; this file only
// renders and animates from the physics state.
import * as BABYLON from '@babylonjs/core';
import { CHARACTER } from '../core/character.js';

const damp = (current, target, rate, dt) => current + (target - current) * (1 - Math.exp(-rate * dt));

export function buildPlayer(scene, shadowGen) {
  const root = new BABYLON.TransformNode('player', scene);

  const mat = (name, r, g, b) => {
    const m = new BABYLON.StandardMaterial(name, scene);
    m.diffuseColor = new BABYLON.Color3(r, g, b);
    m.specularColor = new BABYLON.Color3(0.12, 0.12, 0.12);
    return m;
  };
  const shirt = mat('shirtMat', 0.15, 0.45, 0.85);
  const pants = mat('pantsMat', 0.18, 0.18, 0.24);
  const skin = mat('skinMat', 0.93, 0.76, 0.62);
  const hair = mat('hairMat', 0.12, 0.08, 0.05);
  const boots = mat('bootMat', 0.12, 0.09, 0.07);

  // Hips/torso pivot: everything above the hips leans with the torso.
  const hips = new BABYLON.TransformNode('hips', scene);
  hips.parent = root;
  hips.position.y = 0.95;

  const torso = BABYLON.MeshBuilder.CreateBox('torso', { width: 0.5, height: 0.6, depth: 0.28 }, scene);
  torso.material = shirt;
  torso.parent = hips;
  torso.position.y = 0.34;

  const neck = new BABYLON.TransformNode('neck', scene);
  neck.parent = hips;
  neck.position.y = 0.66;
  const head = BABYLON.MeshBuilder.CreateSphere('head', { diameter: 0.3, segments: 12 }, scene);
  head.material = skin;
  head.parent = neck;
  head.position.y = 0.18;
  const hairMesh = BABYLON.MeshBuilder.CreateSphere('hair', { diameter: 0.32, segments: 10, slice: 0.5 }, scene);
  hairMesh.material = hair;
  hairMesh.parent = head;
  hairMesh.position.y = 0.03;

  // A limb = pivot at the joint + cylinder hanging from it (rotation drives the swing).
  const limb = (name, parent, x, y, length, width, material) => {
    const pivot = new BABYLON.TransformNode(name + 'Pivot', scene);
    pivot.parent = parent;
    pivot.position.set(x, y, 0);
    const m = BABYLON.MeshBuilder.CreateCylinder(name, { height: length, diameter: width, tessellation: 8 }, scene);
    m.material = material;
    m.parent = pivot;
    m.position.y = -length / 2;
    return { pivot, mesh: m };
  };

  // Legs: hip -> thigh -> knee -> shin -> foot.
  const legL = limb('thighL', hips, -0.14, 0, 0.45, 0.17, pants);
  const legR = limb('thighR', hips, 0.14, 0, 0.45, 0.17, pants);
  const shinL = limb('shinL', legL.pivot, 0, -0.45, 0.42, 0.14, pants);
  const shinR = limb('shinR', legR.pivot, 0, -0.45, 0.42, 0.14, pants);
  for (const s of [shinL, shinR]) {
    const foot = BABYLON.MeshBuilder.CreateBox('foot', { width: 0.16, height: 0.1, depth: 0.28 }, scene);
    foot.material = boots;
    foot.parent = s.pivot;
    foot.position.set(0, -0.45, 0.06);
  }

  // Arms: shoulder -> upper arm -> elbow -> forearm.
  const armL = limb('upperArmL', torso, -0.33, 0.22, 0.3, 0.12, shirt);
  const armR = limb('upperArmR', torso, 0.33, 0.22, 0.3, 0.12, shirt);
  const foreL = limb('foreArmL', armL.pivot, 0, -0.3, 0.28, 0.1, skin);
  const foreR = limb('foreArmR', armR.pivot, 0, -0.3, 0.28, 0.1, skin);

  const all = root.getChildMeshes();
  for (const m of all) {
    m.receiveShadows = true;
    shadowGen.getShadowMap().renderList.push(m);
  }

  // Soft contact shadow disc under the feet.
  const blob = BABYLON.MeshBuilder.CreateDisc('blob', { radius: 0.45, tessellation: 24 }, scene);
  blob.rotation.x = Math.PI / 2;
  blob.position.y = 0.03;
  blob.parent = root;
  const blobMat = new BABYLON.StandardMaterial('blobMat', scene);
  blobMat.diffuseColor = new BABYLON.Color3(0, 0, 0);
  blobMat.emissiveColor = new BABYLON.Color3(0, 0, 0);
  blobMat.alpha = 0.3;
  blobMat.disableLighting = true;
  blob.material = blobMat;

  let phase = 0;
  let time = 0;
  let airBlend = 0;   // 0 = on ground, 1 = fully airborne (smoothed)
  let runBlend = 0;   // 0 = walk pose, 1 = run pose (smoothed)
  let land = 0;       // landing dip, decays after touchdown
  let swimBlend = 0;  // 0 = land pose, 1 = full swimming pose
  let swimPhase = 0;

  /**
   * @param {object} ch physics state (core/character.js)
   * @param {number} dt seconds
   */
  function update(ch, dt) {
    const lerp = (a, b, t) => a + (b - a) * t;
    swimBlend = damp(swimBlend, ch.swimming ? 1 : 0, 6, dt);
    if (ch.swimming) swimPhase += dt * (ch.speed > 0.1 ? 5.5 : 2.2);
    const sw = swimBlend;
    const ss = Math.sin(swimPhase);
    time += dt;
    root.position.set(ch.x, ch.y, ch.z);
    // Facing is already smoothed in physics; apply it directly.
    root.rotation.y = ch.yaw;

    const speed = Math.min(1, ch.speed / CHARACTER.runSpeed);
    const moving = speed > 0.02 && ch.grounded;
    const wantRun = ch.running ? 1 : 0;
    runBlend = damp(runBlend, wantRun, 8, dt);
    airBlend = damp(airBlend, ch.grounded ? 0 : 1, 14, dt);
    if (ch.grounded) land = Math.max(0, land - dt * 3.5);

    // ---- Locomotion cycle: frequency and stride scale with speed ----
    const strideHz = 1.6 + speed * 1.2 + runBlend * 0.9;
    if (moving) phase += dt * strideHz * Math.PI * 2;
    const stride = (0.25 + 0.55 * speed + 0.2 * runBlend) * (moving ? 1 : 0);
    const s = Math.sin(phase);
    const c = Math.cos(phase);

    // Legs: thigh swings; knee bends only during the forward swing (lift).
    const thighL = s * stride;
    const thighR = -s * stride;
    const kneeL = Math.max(0, -c) * stride * 1.1;
    const kneeR = Math.max(0, c) * stride * 1.1;

    // Arms: opposite to the legs; elbows bend more when running.
    const armSwingL = -s * stride * 0.9;
    const armSwingR = s * stride * 0.9;
    const elbow = 0.35 + runBlend * 0.9;

    // ---- Target pose per state, then blend toward it ----
    const k = 14;
    // Airborne pose: knees tucked, arms raised for balance; mid-air tuck by air time.
    const air = airBlend;
    const tuck = Math.min(1, ch.airTime * 3);
    const ascending = ch.vy > 0 ? 1 : 0;

    let tgtThighL = air ? -0.7 * tuck * ascending - 0.25 * (1 - ascending) : thighL;
    let tgtThighR = air ? -0.45 * tuck * ascending - 0.25 * (1 - ascending) : thighR;
    let tgtKneeL = air ? 1.0 * tuck : kneeL;
    let tgtKneeR = air ? 0.9 * tuck : kneeR;
    let tgtArmL = air ? -2.2 * tuck : armSwingL;
    let tgtArmR = air ? -2.2 * tuck : armSwingR;
    let tgtElbowL = air ? 0.4 : elbow;
    let tgtElbowR = air ? 0.4 : elbow;
    const tgtZL = lerp(air ? -0.2 : -0.06 - 0.04 * speed, -0.5, sw);
    const tgtZR = lerp(air ? 0.2 : 0.06 + 0.04 * speed, 0.5, sw);

    legL.pivot.rotation.x = damp(legL.pivot.rotation.x, tgtThighL, k, dt);
    legR.pivot.rotation.x = damp(legR.pivot.rotation.x, tgtThighR, k, dt);
    shinL.pivot.rotation.x = damp(shinL.pivot.rotation.x, tgtKneeL, k, dt);
    shinR.pivot.rotation.x = damp(shinR.pivot.rotation.x, tgtKneeR, k, dt);
    armL.pivot.rotation.x = damp(armL.pivot.rotation.x, tgtArmL, k, dt);
    armR.pivot.rotation.x = damp(armR.pivot.rotation.x, tgtArmR, k, dt);
    foreL.pivot.rotation.x = damp(foreL.pivot.rotation.x, tgtElbowL, k, dt);
    foreR.pivot.rotation.x = damp(foreR.pivot.rotation.x, tgtElbowR, k, dt);
    armL.pivot.rotation.z = damp(armL.pivot.rotation.z, tgtZL, k, dt);
    armR.pivot.rotation.z = damp(armR.pivot.rotation.z, tgtZR, k, dt);

    // Torso: lean into the run, bob with each step, dip on landing, breathe at idle.
    // ---- Swimming overlay: prone-ish body, freestyle arm stroke, small kick ----
    tgtArmL = lerp(tgtArmL, -2.6 + 1.3 * ss, sw);
    tgtArmR = lerp(tgtArmR, -2.6 - 1.3 * ss, sw);
    tgtElbowL = lerp(tgtElbowL, 0.25, sw);
    tgtElbowR = lerp(tgtElbowR, 0.25, sw);
    tgtThighL = lerp(tgtThighL, 0.15 * Math.sin(swimPhase * 2), sw);
    tgtThighR = lerp(tgtThighR, -0.15 * Math.sin(swimPhase * 2), sw);
    tgtKneeL = lerp(tgtKneeL, 0.2, sw);
    tgtKneeR = lerp(tgtKneeR, 0.2, sw);
    const leanTarget = lerp((0.06 + 0.16 * runBlend) * speed * (1 - air), 1.25, sw);
    const bob = moving ? Math.abs(s) * 0.035 * speed : 0;
    const breath = moving ? 0 : Math.sin(time * 2.2) * 0.012;
    hips.rotation.x = damp(hips.rotation.x, leanTarget, 8, dt);
    hips.position.y = lerp(0.95 + bob + breath - land * 0.08 + air * 0.05, 0.55, sw);
    neck.rotation.x = -hips.rotation.x * 0.6;
    if (!ch.grounded) land = 1;
  }

  return { root, update };
}
