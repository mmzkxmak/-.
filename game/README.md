# Open World — Android prototype (Babylon.js + Capacitor)

A third-person open-world prototype: mountains, lakes, forests, rocks, and a small city,
with touch controls, procedural ambient sound, quality presets, and an FPS cap option.

## Architecture

```
game/
├── index.html              UI shell (HUD, joystick, jump, settings, start screen)
├── src/
│   ├── main.js             Bootstrap: engine, lights/shadows, camera, frame loop, UI wiring
│   ├── style.css           Mobile-first layout (safe areas, large touch targets)
│   ├── core/               PURE LOGIC — no Babylon/DOM, unit-tested with Node
│   │   ├── noise.js        Deterministic value noise + fBm
│   │   ├── terrain.js      World height function, lakes, city plateau, seeded RNG
│   │   ├── collision.js    Circle/box obstacle collision (sliding push-out)
│   │   ├── camera.js       Orbit camera: explicit yaw/pitch, clamped, smoothed, terrain clearance
│   │   ├── character.js    Locomotion: camera-relative, accel/decel, facing, jump, collision
│   │   └── settings.js     Quality presets, FPS options, settings storage
│   └── engine/             RENDERING & PLATFORM — Babylon.js + Web APIs
│       ├── world.js        Terrain mesh, water, instanced trees/rocks, city buildings
│       ├── player.js       Primitive humanoid rig + procedural walk/run/jump/idle
│       ├── input.js        Virtual joystick, jump button, drag-to-rotate, pinch zoom, keyboard
│       └── audio.js        Procedural wind + bird chirps (Web Audio, no audio files)
├── tests/core.test.js      29 automated tests for the pure logic (terrain, camera, movement, collision)
├── tests/render.smoke.mjs  Headless Babylon smoke test (NullEngine, no GPU)
├── DEVELOPMENT_LOG.md      Progress log, root causes, remaining tasks (update every session)
├── capacitor.config.json   Android packaging config
└── vite.config.js
```

Key design points:
- **One source of truth for the ground.** `terrainHeight(x,z)` drives the mesh, object placement,
  collision, and player ground-snapping, so they never disagree.
- **Memory:** trees, rocks, buildings, and lamp posts are *instanced* from one prototype per type.
  Static terrain has a frozen world matrix. Quality presets scale vegetation count and map sizes.
- **Frame control:** a custom `requestAnimationFrame` loop caps FPS at 30/60/90/120 or runs unlocked.
  Caps above the display refresh rate cannot exceed the refresh rate (e.g. 120 needs a 120 Hz screen).

## Build & run

### A) On a phone only (no PC)
1. Open the GitHub repository in your phone browser.
2. Go to **Releases** (or open `https://github.com/mmzkxmak/-./releases`).
3. Open the newest **debug-N** pre-release and tap **OpenWorld-debug-debug-N.apk** to download.
4. Open the downloaded file and install it (allow "Install unknown apps" for your browser/file manager).

Each push that touches `game/` runs **Build Android APK** and publishes a new pre-release.
To trigger one manually: **Actions → Build Android APK → Run workflow**.

### B) On a computer (for development)
```bash
cd game
npm install
npm test          # logic tests
npm run dev       # http://localhost:5173 — desktop browser testing (WASD + mouse drag)
npm run build     # production build into dist/
npx cap add android && npx cap sync android   # first time only
cd android && ./gradlew assembleDebug         # needs JDK 21 + Android SDK
# APK: android/app/build/outputs/apk/debug/app-debug.apk
```

## Controls
| Action | Touch | Keyboard/Mouse |
|---|---|---|
| Move | Left-bottom joystick (push further = run) | WASD / arrows |
| Jump | Right-bottom **قفز** button | Space |
| Rotate camera | Drag anywhere else (drag up = look up, drag down = look down) | Mouse drag |
| Zoom | Two-finger pinch | Mouse wheel |

## Settings (⚙ button)
- **Graphics quality:** سلس فائق (smooth) · متوسط · عالي · ألترا (ultra). Changing it reloads the world.
- **FPS:** 30 · 60 · 90 · 120 · مفتوح (unlocked). Applies immediately.
- **Ambient sound**, **performance overlay** toggles.

## Feature status

### Implemented in code
- Fully 3D explorable terrain (~640 m square), rolling hills, a mountain massif, lakes, sand/grass/rock/snow colours.
- Water plane; terrain below water level is blocked for the player.
- Trees (instanced), rocks (instanced), a small city with buildings, roads, and lamp posts.
- Third-person character with walk, run, jump (rise/fall pose), landing dip, idle breathing, and turning.
- Touch joystick, jump button, camera drag, pinch zoom; keyboard/mouse fallback.
- Collision: trees, rocks, buildings, lamp posts (push-out / sliding), world bounds, deep-water block.
- Daylight directional sun with dynamic shadows that follow the player; hemispheric fill light; fog.
- Procedural ambient wind and bird sounds (start after first tap, as Android requires).
- Quality presets (render scale, shadow map size, PCF, terrain resolution, vegetation count, MSAA/FXAA).
- FPS options 30/60/90/120/unlocked and an on-screen FPS/frame-time overlay.
- Settings saved in local storage.
- Android packaging via Capacitor and a GitHub Actions workflow that builds a debug APK.

### Automated tests (`npm test`)
- 29/29 pure-logic tests and the headless smoke test pass (`npm test`). Earlier list: terrain finiteness, spawn on dry land, flat city, mountains
  above 60 m, presence of lakes, collider push-out, jump/land, obstacle blocking, water blocking,
  deterministic RNG, settings sanitisation.

### NOT yet verified (be aware)
- **Rendering was not verified visually.** The build sandbox has no browser/GPU, so screenshots
  were not taken and the look of shadows, colours, and water is unconfirmed.
- **Not run on a physical Android device or emulator.** The APK is produced by the CI workflow
  and has not been installed or tested by me.
- **Performance numbers** (FPS, memory, battery) are not measured yet. Measure with the on-screen
  overlay on your device and record them.
- Gameplay recording and screenshots must be captured from a real run.

### Not implemented (out of scope for this prototype)
- Enemies, NPCs, quests, inventory, combat, vehicles, day/night cycle, weather, multiplayer.
- Building interiors, climbing or standing on roofs, swimming.
- Realistic/ photogrammetry assets: visuals use primitive low-poly shapes.
- Save/load of world state.
- Bundle size: the Babylon.js core bundle is ~7 MB before gzip (~1.6 MB gzip), so the APK is
  larger than a minimal game. Tree-shaking to a smaller build is future work.

## Known limitations
- Ultra quality (4096 shadow map, 4× MSAA, native resolution) may be too heavy for mid-range phones.
  If it stutters, use the smooth/medium preset. Real measurements are needed to set defaults.
- Debug-signed APK: fine for installing on your own phone; a release build needs a signing key.
