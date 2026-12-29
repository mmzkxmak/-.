// 2D (XZ-plane) collision against static obstacles: circles (trees, rocks,
// lamp posts) and axis-aligned boxes (buildings). Pure logic, no rendering.

export class Colliders {
  constructor() {
    this.circles = []; // {x, z, r}
    this.boxes = [];   // {minX, maxX, minZ, maxZ}
  }

  addCircle(x, z, r) {
    this.circles.push({ x, z, r });
  }

  addBox(cx, cz, halfX, halfZ) {
    this.boxes.push({ minX: cx - halfX, maxX: cx + halfX, minZ: cz - halfZ, maxZ: cz + halfZ });
  }

  /**
   * Push a circular body of radius `radius` out of all obstacles.
   * Returns the corrected {x, z}. Runs a few iterations so that corners
   * between two obstacles do not let the body tunnel through.
   */
  resolve(x, z, radius) {
    for (let iter = 0; iter < 3; iter++) {
      let moved = false;

      for (const c of this.circles) {
        const dx = x - c.x;
        const dz = z - c.z;
        const minD = c.r + radius;
        const d2 = dx * dx + dz * dz;
        if (d2 < minD * minD) {
          const d = Math.sqrt(d2) || 1e-6;
          const push = minD - d;
          x += (dx / d) * push;
          z += (dz / d) * push;
          moved = true;
        }
      }

      for (const b of this.boxes) {
        const nx = Math.min(Math.max(x, b.minX), b.maxX);
        const nz = Math.min(Math.max(z, b.minZ), b.maxZ);
        const dx = x - nx;
        const dz = z - nz;
        const d2 = dx * dx + dz * dz;
        if (d2 < radius * radius) {
          if (d2 > 1e-12) {
            // Outside the box but within radius: push along the closest-point normal.
            const d = Math.sqrt(d2);
            const push = radius - d;
            x += (dx / d) * push;
            z += (dz / d) * push;
          } else {
            // Centre is inside the box: exit through the nearest face.
            const left = x - b.minX;
            const right = b.maxX - x;
            const up = z - b.minZ;
            const down = b.maxZ - z;
            const m = Math.min(left, right, up, down);
            if (m === left) x = b.minX - radius;
            else if (m === right) x = b.maxX + radius;
            else if (m === up) z = b.minZ - radius;
            else z = b.maxZ + radius;
          }
          moved = true;
        }
      }

      if (!moved) break;
    }
    return { x, z };
  }
}
