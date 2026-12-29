// Touch + keyboard + mouse input.
//  - Left-bottom virtual joystick  -> movement
//  - Right-bottom JUMP button       -> jump
//  - Drag anywhere else on screen   -> rotate camera (one finger / mouse)
//  - Two-finger pinch               -> zoom camera
//  - WASD / arrows, Space, mouse drag, wheel for desktop testing

export class InputManager {
  constructor(canvas, joystickEl, knobEl, jumpBtn) {
    this.canvas = canvas;
    this.joyEl = joystickEl;
    this.knobEl = knobEl;
    this.jumpBtn = jumpBtn;

    this.move = { x: 0, y: 0 };       // joystick: x right, y forward (already normalised, length<=1)
    this.jumpQueued = false;
    this.camDelta = { dx: 0, dy: 0 };     // raw screen drag (px) accumulated since last frame
    this.zoomDelta = 0;               // accumulated pinch/wheel delta

    this.keys = new Set();
    this._joyId = null;
    this._joyCenter = { x: 0, y: 0 };
    this._joyRadius = 60;
    this._dragId = null;
    this._lastDrag = null;
    this._pinch = new Map();          // pointerId -> {x,y}
    this._pinchDist = 0;

    this._bind();
  }

  _bind() {
    const c = this.canvas;
    c.style.touchAction = 'none';

    // ----- Joystick -----
    this.joyEl.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      this._joyId = e.pointerId;
      this.joyEl.setPointerCapture(e.pointerId);
      const r = this.joyEl.getBoundingClientRect();
      this._joyCenter = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
      this._joyRadius = r.width / 2;
      this._updateJoy(e.clientX, e.clientY);
    });
    this.joyEl.addEventListener('pointermove', (e) => {
      if (e.pointerId === this._joyId) this._updateJoy(e.clientX, e.clientY);
    });
    const endJoy = (e) => {
      if (e.pointerId !== this._joyId) return;
      this._joyId = null;
      this.move.x = 0;
      this.move.y = 0;
      this.knobEl.style.transform = 'translate(-50%, -50%)';
    };
    this.joyEl.addEventListener('pointerup', endJoy);
    this.joyEl.addEventListener('pointercancel', endJoy);

    // ----- Jump button (stops propagation so it does not also start a camera drag) -----
    this.jumpBtn.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      e.stopPropagation();
      this.jumpQueued = true;
    });

    // ----- Camera drag / pinch on the canvas -----
    c.addEventListener('pointerdown', (e) => {
      this._pinch.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (this._pinch.size === 2) {
        this._pinchDist = this._currentPinchDist();
        this._dragId = null; // two fingers: zoom, not rotate
      } else if (this._dragId === null) {
        this._dragId = e.pointerId;
        this._lastDrag = { x: e.clientX, y: e.clientY };
      }
      try { c.setPointerCapture(e.pointerId); } catch { /* ignore */ }
    });
    c.addEventListener('pointermove', (e) => {
      if (this._pinch.has(e.pointerId)) this._pinch.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (this._pinch.size === 2) {
        const d = this._currentPinchDist();
        this.zoomDelta += (this._pinchDist - d) * 0.02;
        this._pinchDist = d;
      } else if (e.pointerId === this._dragId && this._lastDrag) {
        this.camDelta.dx += e.clientX - this._lastDrag.x;
        this.camDelta.dy += e.clientY - this._lastDrag.y;
        this._lastDrag = { x: e.clientX, y: e.clientY };
      }
    });
    const endDrag = (e) => {
      this._pinch.delete(e.pointerId);
      if (e.pointerId === this._dragId) {
        this._dragId = null;
        this._lastDrag = null;
      }
    };
    c.addEventListener('pointerup', endDrag);
    c.addEventListener('pointercancel', endDrag);
    c.addEventListener('wheel', (e) => {
      this.zoomDelta += e.deltaY * 0.01;
      e.preventDefault();
    }, { passive: false });

    // ----- Keyboard (desktop testing) -----
    window.addEventListener('keydown', (e) => {
      this.keys.add(e.code);
      if (e.code === 'Space') { this.jumpQueued = true; e.preventDefault(); }
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));
  }

  _currentPinchDist() {
    const pts = [...this._pinch.values()];
    if (pts.length < 2) return 0;
    return Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
  }

  _updateJoy(px, py) {
    let dx = px - this._joyCenter.x;
    let dy = py - this._joyCenter.y;
    const r = this._joyRadius;
    const len = Math.hypot(dx, dy);
    if (len > r) { dx = (dx / len) * r; dy = (dy / len) * r; }
    this.knobEl.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
    const deadzone = 0.12;
    let nx = dx / r;
    let ny = -dy / r; // screen Y is down, forward is up
    const m = Math.hypot(nx, ny);
    if (m < deadzone) { nx = 0; ny = 0; }
    else {
      const scaled = Math.min(1, (m - deadzone) / (1 - deadzone));
      nx = (nx / m) * scaled;
      ny = (ny / m) * scaled;
    }
    this.move.x = nx;
    this.move.y = ny;
  }

  /** Movement combining joystick and keyboard. Returns {x, y, magnitude}. */
  readMove() {
    let x = this.move.x;
    let y = this.move.y;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) y += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) y -= 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) x -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) x += 1;
    const m = Math.min(1, Math.hypot(x, y));
    const len = Math.hypot(x, y) || 1;
    return { x: (x / len) * m, y: (y / len) * m, magnitude: m };
  }

  /** Consume one-shot events. */
  consumeJump() {
    const j = this.jumpQueued;
    this.jumpQueued = false;
    return j;
  }

  consumeCamera() {
    const d = { dx: this.camDelta.dx, dy: this.camDelta.dy, zoom: this.zoomDelta };
    this.camDelta.dx = 0;
    this.camDelta.dy = 0;
    this.zoomDelta = 0;
    return d;
  }
}
