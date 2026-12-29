// 2D (XZ-plane) collision against static obstacles: circles (trees, rocks,
// lamp posts) and axis-aligned boxes (buildings). Pure logic, no rendering.
//
// Obstacles are binned into a uniform spatial hash (CELL metres) once by
// build(). A query only visits the cells the moving body touches, so cost no
// longer grows with the number of trees in the world.

const CELL = 8;

export class Colliders {
  constructor() {
    this.circles = []; // {x, z, r}
    this.boxes = [];   // {minX, maxX, minZ, maxZ}
    this.grid = null;  // Map: cellKey -> number[] (index*2 + type; type 0 circle, 1 box)
    this._stamp = null;
    this._q = 0;
    this._x = 0;
    this._z = 0;
  }

  addCircle(x, z, r) {
    this.circles.push({ x, z, r });
  }

  addBox(cx, cz, halfX, halfZ) {
    this.boxes.push({ minX: cx - halfX, maxX: cx + halfX, minZ: cz - halfZ, maxZ: cz + halfZ });
  }

  /** Bin every obstacle into the spatial hash. Call once after the world is built. */
  build() {
    this.grid = new Map();
    const put = (minX, maxX, minZ, maxZ, code) => {
      const i0 = Math.floor(minX / CELL), i1 = Math.floor(maxX / CELL);
      const j0 = Math.floor(minZ / CELL), j1 = Math.floor(maxZ / CELL);
      for (let i = i0; i <= i1; i++) {
        for (let j = j0; j <= j1; j++) {
          const key = i * 100003 + j;
          let list = this.grid.get(key);
          if (!list) { list = []; this.grid.set(key, list); }
          list.push(code);
        }
      }
    };
    this.circles.forEach((c, i) => put(c.x - c.r, c.x + c.r, c.z - c.r, c.z + c.r, i * 2));
    this.boxes.forEach((b, i) => put(b.minX, b.maxX, b.minZ, b.maxZ, i * 2 + 1));
    this._stamp = new Int32Array(this.circles.length + this.boxes.length);
  }

  /**
   * Push a circular body of radius `radius` out of all obstacles.
   * Returns the corrected {x, z}. Runs a few iterations so that corners
   * between two obstacles do not let the body tunnel through.
   */
  resolve(x, z, radius) {
    for (let iter = 0; iter < 3; iter++) {
      this._x = x;
      this._z = z;
      const moved = this.grid ? this._resolveGrid(radius) : this._resolveAll(radius);
      x = this._x;
      z = this._z;
      if (!moved) break;
    }
    return { x, z };
  }

  _resolveGrid(radius) {
    const x = this._x, z = this._z;
    const i0 = Math.floor((x - radius) / CELL), i1 = Math.floor((x + radius) / CELL);
    const j0 = Math.floor((z - radius) / CELL), j1 = Math.floor((z + radius) / CELL);
    const q = ++this._q;
    let moved = false;
    for (let i = i0; i <= i1; i++) {
      for (let j = j0; j <= j1; j++) {
        const list = this.grid.get(i * 100003 + j);
        if (!list) continue;
        for (let n = 0; n < list.length; n++) {
          const code = list[n];
          const idx = code >> 1;
          if (this._stamp[(code & 1) ? this.circles.length + idx : idx] === q) continue;
          this._stamp[(code & 1) ? this.circles.length + idx : idx] = q;
          if (code & 1) moved = this._box(this.boxes[idx], radius) || moved;
          else moved = this._circle(this.circles[idx], radius) || moved;
        }
      }
    }
    return moved;
  }

  _resolveAll(radius) {
    let moved = false;
    for (const c of this.circles) moved = this._circle(c, radius) || moved;
    for (const b of this.boxes) moved = this._box(b, radius) || moved;
    return moved;
  }

  _circle(c, radius) {
    const dx = this._x - c.x;
    const dz = this._z - c.z;
    const minD = c.r + radius;
    const d2 = dx * dx + dz * dz;
    if (d2 >= minD * minD) return false;
    const d = Math.sqrt(d2) || 1e-6;
    const push = minD - d;
    this._x += (dx / d) * push;
    this._z += (dz / d) * push;
    return true;
  }

  _box(b, radius) {
    const x = this._x, z = this._z;
    const nx = Math.min(Math.max(x, b.minX), b.maxX);
    const nz = Math.min(Math.max(z, b.minZ), b.maxZ);
    const dx = x - nx;
    const dz = z - nz;
    const d2 = dx * dx + dz * dz;
    if (d2 >= radius * radius) return false;
    if (d2 > 1e-12) {
      // Outside the box but within radius: push along the closest-point normal.
      const d = Math.sqrt(d2);
      const push = radius - d;
      this._x += (dx / d) * push;
      this._z += (dz / d) * push;
    } else {
      // Centre is inside the box: exit through the nearest face.
      const left = x - b.minX;
      const right = b.maxX - x;
      const up = z - b.minZ;
      const down = b.maxZ - z;
      const m = Math.min(left, right, up, down);
      if (m === left) this._x = b.minX - radius;
      else if (m === right) this._x = b.maxX + radius;
      else if (m === up) this._z = b.minZ - radius;
      else this._z = b.maxZ + radius;
    }
    return true;
  }
}
