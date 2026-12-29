# Development log — Open World Android prototype

Single source of truth for progress. Update at the end of every session.
Status legend: DONE = implemented AND verified · PARTIAL = implemented, not fully verified · TODO = not started.

---

## Session 1 — Foundation prototype (commit `186caf2`, CI fixes `251ff31`, `adaae10`, `fd8ed2e`)

Built: Babylon.js 9 + Vite + Capacitor 9 project, first playable third-person prototype,
touch joystick/jump/camera drag, quality presets, FPS cap option, procedural ambience,
GitHub Actions workflow that builds a debug APK and publishes it as a pre-release.

Verified: `npm run build` OK; 11 logic tests OK; CI build succeeded (debug-3, debug-4 pre-releases).
NOT verified: rendering look, device performance, gameplay on a real phone.

---

## Session 2 — Critical revision (camera, movement, world, testing)

### Root causes found (by inspecting the code and measuring the world)

| # | Symptom reported | Root cause | Evidence |
|---|---|---|---|
| 1 | Vertical camera inverted | Camera used Babylon `ArcRotateCamera.beta`, which is a **polar angle measured from the top**. Drag-down increased beta, which *lowered* the camera, so "look down" and "look up" were swapped. | Code in session 1 `main.js`: `camera.beta += pitch`. |
| 2 | Blue surface covering the playfield | A single **640 m square water plane at y=0** was added regardless of terrain. Only ~9% of the terrain was below 0 m, so the plane was visible wherever ground dipped near 0 m. | `buildWater()` in session 1 `world.js`; terrain measurement. |
| 3 | Player started at the water edge | Spawn was hard-coded at (0,20), where the terrain is 1 m high, i.e. standing on the water plane's level. | Measured spawn height 1.0 m in session 1. |
| 4 | "Excessively flat" world | Hills had amplitude ~16 m times fBm values clustered near 0.5, giving real relief of only a few metres. Steep slopes covered 13.7% of the map. The mountain massif centre was ~188 m from spawn (radius 190 m), where its falloff was almost zero, so no mountains were visible from the start. | Measured sd 10.6 m, steep 13.7%, massif falloff ≈ 0 at spawn. |
| 5 | Movement felt unstable / snapped | Velocity was set directly from input each frame (no acceleration), facing snapped to the input direction, and the controller did not use the achieved velocity after collisions. | Code review of session 1 `character.js`. |
| 6 | Movement not camera-relative enough | Camera forward was re-derived from `camera.position - target` each frame in the render layer, mixing physics with rendering. | Code review. |
| 7 | Micro-air hops when walking over small drops | Ground snap only applied when `y <= ground`, so a drop could leave the character briefly airborne. | Simulation of a run down a slope: `grounded` flipped false for several frames after a drop. Fixed with a 0.35 m step-down snap; the flat-ground test now asserts zero air frames. |
| 8 | Character looked like a stiff stick | No knees or elbows; limbs rotated about their centre. | Code review of session 1 `player.js`. |
| 9 | CI APK build failed | Capacitor 9 requires Node ≥ 24; workflow used Node 22. | GitHub Actions log, step "Generate Android project". |

### Changes made

**Terrain (`src/core/terrain.js`)** — rewritten and tuned by measurement:
- Domain-warped broad hills (-35..+45 m), medium undulation, small bumps.
- Ridged mountain massif up to ~157 m.
- Water exists only where terrain < 0 m. Measured coverage **13.1%** (was a full plane).
- Spawn is found by search (`findSpawn`): dry, gentle slope (< 0.3), outside city. Current spawn 8.9, 33.3 at 4.1 m.
- City plateau moved to (-95, 60) at 9 m, dry and flat.
- Measured: 30.4% of the map is steep (> 0.5 slope), min -17 m, max 157 m.

**Water (`src/engine/world.js`)** — one quad per terrain cell that is under water level. The full-map plane is gone.

**Camera (`src/core/camera.js`, new)** — explicit `yaw` (turn right = +) and `pitch` (look up = +).
- Swipe up → look up; swipe down → look down (`pitch -= dy * k`).
- Pitch clamped to [-66°, +24°]. Yaw is unbounded.
- Targets are smoothed exponentially in dt, so rotation is smooth and frame-rate independent.
- Camera never goes under terrain: it slides closer to the pivot.
- Rendered with `FreeCamera.setTarget` (no more beta confusion).

**Movement (`src/core/character.js`)** — rewritten:
- Joystick is camera-relative: `joystickToWorldDirection(joyX, joyY, cameraYaw)`.
- Velocity eases toward target with accel 9/s and decel 13/s (exponential in dt).
- Collision corrects the real displacement; velocity is rewritten to what actually happened (no drift or teleport).
- Facing turns toward the direction of travel (shortest arc, exponential).
- Step-down snap (0.35 m) prevents micro-air on small drops.

**Input (`src/engine/input.js`)** — now passes raw drag `dx, dy`; the camera module interprets them.

**Character rig & animation (`src/engine/player.js`)** — rebuilt with hips → torso → neck → head, thigh → shin (knees), upper arm → forearm (elbows), boots. Walk/run cycle scales stride and frequency with speed; run leans the torso; airborne pose tucks knees and raises arms; landing dip; idle breathing.

**Main loop (`src/main.js`)** — wires the above. Camera follow is smoothed.

### Testing

| Test | Result |
|---|---|
| `tests/core.test.js` (29 tests incl. terrain measurements, camera signs/clamps/smoothing/clearance, four joystick directions, camera-relative movement, acceleration/deceleration, frame-rate independence 30/60/120 FPS, facing, jump, wall sliding, deep water) | **29/29 pass** |
| `tests/render.smoke.mjs` (Babylon NullEngine, no GPU: builds world and player, water only in low basins, spawn dry, run+jump keeps character on terrain) | **pass** (645 meshes) |
| `npm run build` | **pass** |
| Four joystick directions and four camera directions | Verified by unit tests on the math, **not** visually |
| Simultaneous move + camera | Verified by logic (camera yaw feeds movement); **not** visually |
| Before/after screenshots and gameplay video | **NOT DONE** — no browser/GPU in the build sandbox |
| Performance on a real Android device | **NOT DONE** — no device |
| APK build on CI | Pending at time of writing (see the release link in the final report) |

### Changed files
- `game/src/core/terrain.js` (rewritten)
- `game/src/core/camera.js` (new)
- `game/src/core/character.js` (rewritten)
- `game/src/engine/world.js` (water rewritten, trees/rocks use new heights)
- `game/src/engine/player.js` (rig and animation rewritten)
- `game/src/engine/input.js` (raw camera deltas)
- `game/src/main.js` (wiring rewritten)
- `game/tests/core.test.js` (rewritten, 29 tests)
- `game/tests/render.smoke.mjs` (new)
- `game/package.json` (test script includes smoke test; Node ≥ 24 engines)
- `game/package-lock.json`
- `game/DEVELOPMENT_LOG.md` (new), `game/README.md`
- `.github/workflows/android-apk.yml` (unchanged in this session)

---

## Remaining tasks (priority order for session 3)

1. **Visual verification.** Get real screenshots or a recording from a phone or desktop browser. Until then, do not claim visual results.
2. **Graphics quality (section D of the brief), not started:**
   - Real textures or procedural PBR materials for terrain, rock, bark, and foliage (currently flat StandardMaterial with vertex colours).
   - Better foliage: alpha-tested leaf cards or billboard LODs; the current trees are two primitives.
   - Realistic water: animated normals and a shoreline foam band.
   - Atmospheric depth: sky gradient and tuned fog, plus an optional HDR environment if an asset is available.
   - Improve the city: windows, varied roofs, road markings.
3. **Camera occlusion.** Buildings and trees can still block the camera. Add a short raycast from pivot to camera.
4. **Performance.** Measure on a real device with the overlay: FPS, frame time, draw calls. Set quality defaults from the measurements.
5. **Bundle size.** The Babylon core import is ~7 MB before gzip. Investigate tree-shaking.
6. **Edge cases:** pinch zoom on touch screens, joystick multi-touch with the jump button, and a deep-water edge for the camera.

## Known bugs / unresolved issues
- Visual look is unverified (see Testing).
- The camera can clip into trees or buildings when they are between the pivot and camera.
- Water is flat and static; no shoreline or animation.
- The quality setting reloads the page (by design: it rebuilds the world).
- Lakes are a set of cell quads, so shorelines are slightly stair-stepped.

## Continuation plan for session 3
1. `cd game && npm install && npm test` — confirm 29/29 and the smoke test pass before any change.
2. Check the latest CI run and release on GitHub; record the result here.
3. Implement item 2 (graphics) in small steps, running `npm test` and `npm run build` after each one.
4. Add the camera occlusion raycast (item 3) with a unit test using a fake occluder.
5. Update this log: move items from "Remaining" to "Changed" only when tested.
