# Development log — OPEN WORLD ANDROID (AGENT CAPABILITY TEST)

This log replaces earlier entries. Earlier "verified" claims were overstated and are withdrawn.

## Environment limits (stated honestly)
- The sandbox has no GPU, no browser, no Android device, no Java/Android SDK. Visual quality and FPS cannot be measured here.
- Build route: GitHub Actions builds the debug APK and publishes it as a pre-release (`debug-<run>`).
- Device evidence comes only from user screenshots and reports.

## Status of the DEBUG-5 directive

| Phase | Requirement | Status |
|---|---|---|
| 1 | Terrain renders from above | Root cause found and fixed: triangle order `(a,c,b),(b,c,d)` produced downward normals, so top faces were culled. Now `(a,b,c),(b,d,c)`. A regression test checks every triangle's orientation and normal direction against Babylon's own ground. Not seen on a device yet. |
| 2 | Camera never below terrain | Sight-line sampling along the whole camera-to-head segment, endpoint clearance, lift when needed, auto pitch-down, and a per-frame ground guard in main.js. Unit tests pass (`camera.obstruction.test.js`). Not verified on a device. |
| 3 | Navigable water | Wading (0.7x), swimming (0.45x), float at water level, swim stroke, no walking on the lake bed. Tests pass (`water.test.js`, `scenarios.test.js`). Underwater obstacle collision: not implemented. |
| 4 | Smooth movement | Delta-time, accel/decel, camera-relative, smooth facing, grounding. Ground-error and direction tests pass on real terrain. Foot placement (IK): NOT implemented. Visual smoothness not verified on a device. |
| 5 | Graphics (PBR, licensed assets, non-cuboid architecture) | Partially: gable roofs, lumpy trees and rocks, sidewalks, procedural rig. NOT done: licensed PBR texture sets, licensed tree/rock models, real water shader. The rig is procedural, not a licensed character model. |
| 6 | Gameplay test list | Automated scenarios: uphill/downhill ground contact, four joystick directions, camera-relative rotation, water entry and swim. NOT done on device: rotate in all directions, complex slope walking, city entry visuals, "nothing disappears" check. |

## Test results (sandbox, `npm test`)
- `node --test tests/*.test.js`: 45 pass, 0 fail (core, water, camera obstruction, scenarios).
- `tests/render.smoke.mjs` (Babylon NullEngine): passes. Includes winding regression and a swim animation run.
- `npm run build`: passes.
- CI build `debug-6`: succeeded.

## Known bugs / open items
1. Device FPS and frame time are unmeasured. The debug-5 device reading was 37 FPS / 27.4 ms.
2. Visual correctness of the terrain fix is unconfirmed until the user installs `debug-6`.
3. Camera at very steep ridges: when no orbit position is clear, the camera lifts above the obstacle; it does not clip below ground.
4. The camera still uses sampled heights, not a true mesh raycast.
5. Underwater obstacles are not collided.
6. No foot IK; feet may slide on steep slopes.
7. Assets: no licensed textures or models yet; everything is procedural.
8. No audio verification on a device (`audio.js` is basic ambient only).

## Modified files this session
- `game/src/core/camera.js`: sight-line clearance, auto pitch-down, `lineClear`, `smoothDistance`.
- `game/src/core/character.js`: water states, wade/swim factors, buoyancy.
- `game/src/engine/world.js`: terrain winding fix, closed meshes, gable roofs, lumps, roads and sidewalks, `applyDebugMode`.
- `game/src/engine/player.js`: jointed rig, gait, swim overlay; fixed use-before-init of `sw`.
- `game/src/main.js`: camera pose, smoothing, per-frame ground guard.
- `game/tests/camera.obstruction.test.js`, `game/tests/water.test.js`, `game/tests/scenarios.test.js` (new), `game/tests/core.test.js`, `game/tests/render.smoke.mjs`.
- `game/src/engine/input.js`: reviewed; API matches main.js, no change needed.

## Continuation plan
1. Install `debug-6` on the user's phone; collect screenshots of the terrain from above and below, plus a short recording of walking, swimming, and camera rotation.
2. Measure FPS and frame time on the device and record them here.
3. Add licensed PBR texture sets and optimized tree and rock models (CC0 or equivalent, with license files in the repo).
4. Add foot IK and a water surface shader.
5. Add underwater obstacle collision.

## debug-10 (latest)
- Rendering fix: thin instances on hidden base meshes never drew (Babylon skips invisible meshes). Replaced with merged per-tile geometry. Confirmed in headless-browser screenshots.
- City levelled to the average natural ground height (no floating platform). Confirmed in screenshot.
- Massif softened (peak 115 m, sharper ridges removed) and snow limited to gentle slopes. Confirmed: white artifact gone.
- Avatar: CesiumMan.glb (CC-BY 4.0, see public/models/CesiumMan-LICENSE.md) replaces the primitive rig when it loads. Only one clip (walk) exists: idle/air/swim are approximations (held frame, slowed walk, forward tilt). Facing direction and swim look NOT verified closely.
- Not done: PBR textures, licensed trees/rocks/buildings, streetlight and prop variety, shoreline/water shading, grass/bush detail, foot IK, dedicated jump/swim clips, device FPS measurements, tile-boundary tests with screenshots.
- Headless-browser verification uses SwiftShader (software GL): frame times there are not device numbers.

## debug-11
- Added: grass tufts (batched, alpha-tested blade texture, density per preset); water ripple texture and edge-fresnel opacity; lower water specular; dynamic resolution scaling (floor 0.5, ceiling = preset) driven by frame time; tile-visibility test.
- Verified in headless browser (SwiftShader) only: grass placement, water appearance, resolution scaling reacts to the slow software renderer.
- Still NOT done: PBR material sets and licensed tree/rock/building models; dedicated jump, fall, land and swim clips; foot IK; shoreline geometry; building variety beyond the current boxes; device FPS, frame time and memory measurements for debug-11.
