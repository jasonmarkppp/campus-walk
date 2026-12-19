// SPDX-License-Identifier: GPL-3.0-only
// Coordinates are ground-plane x/y in metres, height is up. For a Three.js
// scene use world (x, height, -y). A zero height sample denotes an obstacle.
export const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const toward = (x, v, d) => x + clamp(v - x, -d, d);
export const deg = 180 / Math.PI;
// Push past the walking range to gradually accelerate. Cubic easing on the
// outer ring avoids switching straight to sprint when the thumb crosses it.
export function stickMotion(dx, dy, r) {
  const d = Math.hypot(dx, dy),
    extent = d / Math.max(1, r),
    f = clamp((extent - 0.1) / 0.51, 0, 1);
  const t = clamp((extent - 0.62) / 0.38, 0, 1);
  const nx = dx / Math.max(1, d),
    ny = dy / Math.max(1, d),
    limit = Math.min(d, r * 0.78);
  return {
    forward: -ny * f,
    side: nx * f,
    run: t * t * (3 - 2 * t),
    left: nx * limit,
    top: ny * limit,
  };
}
export function terrain(spec, heights, surfaces) {
  const { width: w, height: h, left: left, top: top, cellsPerMetre: r } = spec.grid;
  if (
    !Number.isInteger(w) ||
    !Number.isInteger(h) ||
    !(w > 0 && h > 0 && r > 0) ||
    ![left, top, r].every(Number.isFinite)
  )
    throw new RangeError('地面栅格参数无效。');
  if (heights.length !== w * h || surfaces.length !== w * h) throw Error('地面栅格与尺寸不符。');
  const cell = (x, y) => {
    const i = Math.floor((x - left) * r),
      j = Math.floor((top - y) * r);
    return i >= 0 && j >= 0 && i < w && j < h ? j * w + i : -1;
  };
  const at = (x, y) => heights[cell(x, y)] || 0;
  function floor(x, y) {
    const u = (x - left) * r - 0.5,
      v = (top - y) * r - 0.5;
    const a = Math.floor(u),
      b = Math.floor(v),
      s = u - a,
      t = v - b,
      z = at(x, y);
    const near = (i, j) => {
      const val = i >= 0 && i < w && j >= 0 && j < h ? heights[j * w + i] : 0;
      return val && Math.abs(val - z) <= 35 ? val : z;
    };
    return (
      ((near(a, b) * (1 - s) + near(a + 1, b) * s) * (1 - t) +
        (near(a, b + 1) * (1 - s) + near(a + 1, b + 1) * s) * t) *
        0.01 -
      16
    );
  }
  function pass(x, y, u, v) {
    const a = at(x, y),
      b = at(u, v);
    if (!a || !b || Math.abs(a - b) > 39) return false;
    if (u !== x && v !== y) {
      const c = at(x, v),
        d = at(u, y);
      if (
        !c ||
        !d ||
        Math.max(Math.abs(c - a), Math.abs(d - a), Math.abs(c - b), Math.abs(d - b)) > 39
      )
        return false;
    }
    return true;
  }
  return {
    at,
    floor,
    cell,
    pass,
    cellsPerMetre: r,
    material: (x, y) => surfaces[cell(x, y)] & 7,
    headroom: (x, y) => 1.75 + (surfaces[cell(x, y)] >> 3) * 0.05,
  };
}
export class Body {
  constructor(land, onStep = () => {}) {
    this.land = land;
    this.onStep = onStep;
    this.bobbing = true;
  }
  place(mark) {
    [this.x, this.y] = mark.xy;
    if (!this.land.at(this.x, this.y)) throw Error('观察点超出室外地面范围。');
    this.ground = this.land.floor(this.x, this.y);
    this.yaw = Math.atan2(mark.aim[0] - this.x, mark.aim[1] - this.y);
    this.pitch = clamp(
      Math.atan2(
        mark.aim[2] - this.ground - 1.65,
        Math.hypot(mark.aim[0] - this.x, mark.aim[1] - this.y),
      ),
      -0.19,
      0.575,
    );
    this.bike = false;
    this.pedal = 0;
    this.wheel = 0;
    this.boosted = false;
    this.zoom = 1;
    this.stride = this.sway = this.bob = this.stepCycle = this.rush = this.duck = 0;
    this.jumpHeight = this.jumpSpeed = this.buffer = this.idle = this.speed = 0;
    this.vx = this.vy = this.elapsed = this.walked = 0;
    this.wall = false;
    this.grounded = true;
    this.surface = this.land.material(this.x, this.y);
  }
  stop() {
    this.vx = this.vy = this.speed = this.buffer = this.sway = this.bob = this.rush = this.idle = 0;
    this.wall = false;
  }
  look(dx, dy) {
    this.yaw += dx / this.zoom;
    this.pitch = clamp(this.pitch + dy / this.zoom, -1.495, 1.456);
  }
  setBike(on) {
    if (!this.grounded || this.bike === on) return false;
    this.bike = on;
    this.duck = this.stepCycle = this.bob = this.sway = this.buffer = 0;
    if (on) this.wheel = this.pedal = 0;
    return true;
  }
  maxSpeed(run, crouch = false) {
    const r = clamp(Number(run) || 0, 0, 1);
    const v = this.bike ? 7.75 + r * 1.62 : 2.76 + r * 3.62;
    return crouch && this.bike ? 0 : this.boosted ? (this.bike ? 12.2 : 8.55) : v;
  }
  queueJump() {
    if (!this.bike) this.buffer = 0.145;
  }
  get eye() {
    return this.ground + this.jumpHeight + (this.bike ? 1.715 : 1.65) - this.duck * 0.6 + this.bob;
  }
  get clearance() {
    return this.land.headroom(this.x, this.y) - (1.65 - this.duck * 0.6) - 0.13;
  }
  strideStep(dx, dy) {
    // Resolve each axis separately at blocked diagonals. The substep is
    // always less than half a cell even at full sprint.
    const a = this.x,
      b = this.y;
    const move = (x, y) => {
      if (!this.land.pass(this.x, this.y, x, y)) return false;
      if (
        this.jumpHeight > 0.02 &&
        this.land.headroom(x, y) - 1.78 + 0.6 * this.duck < this.jumpHeight - 0.045
      )
        return false;
      this.x = x;
      this.y = y;
      return true;
    };
    if (!move(a + dx, b + dy)) {
      if (Math.abs(dx) > Math.abs(dy)) {
        if (!dx || !move(a + dx, b)) move(a, b + dy);
      } else if (!dy || !move(a, b + dy)) move(a + dx, b);
    }
    return Math.hypot(this.x - a, this.y - b);
  }
  update(dt, input = {}) {
    if (!Number.isFinite(dt) || dt <= 0) return false;
    dt = clamp(dt, 0, 0.15);
    const n = Math.max(1, Math.ceil(dt * Math.max(100, (this.land.cellsPerMetre || 4) * 25)));
    let travel = 0;
    const { forward = 0, side = 0, spin = 0, run = 0, crouch = false } = input;
    const inputMag = Math.hypot(forward, side),
      mag = Math.max(1, inputMag);
    for (let j = 0; j < n; j++) {
      const t = dt / n;
      this.elapsed += t;
      this.yaw += (spin * t * 1.66) / this.zoom;
      this.duck = toward(this.duck, crouch && !this.bike ? 1 : 0, t * 4.95);
      const sprint = !crouch && inputMag > 0.1 ? clamp(Number(run) || 0, 0, 1) : 0;
      const speed = (this.maxSpeed(sprint, crouch) * (1 - this.duck * 0.578)) / mag;
      const sn = Math.sin(this.yaw),
        cs = Math.cos(this.yaw);
      const ax = speed * (forward * sn + side * cs) - this.vx;
      const ay = speed * (forward * cs - side * sn) - this.vy;
      const rate = this.bike
        ? crouch
          ? 45
          : inputMag
            ? 27
            : 23
        : this.grounded
          ? inputMag
            ? 31
            : 39
          : inputMag
            ? 10.5
            : 4.7;
      const damp = Math.min(1, (t * rate) / Math.max(0.0001, Math.hypot(ax, ay)));
      this.vx += ax * damp;
      this.vy += ay * damp;
      if (this.buffer > 0 && this.grounded && this.clearance > 0.09) {
        this.jumpSpeed = 4.18;
        this.grounded = false;
        this.jumpHeight = 0;
        this.buffer = 0;
        this.stepCycle = 0;
      }
      this.buffer = Math.max(0, this.buffer - t);
      const d = this.vx || this.vy ? this.strideStep(this.vx * t, this.vy * t) : 0;
      travel += d;
      this.walked += d;
      if (d > 0) {
        const old = this.ground;
        this.ground = this.land.floor(this.x, this.y);
        this.surface = this.land.material(this.x, this.y);
        if (!this.grounded) this.jumpHeight += old - this.ground;
      }
      if (!this.grounded) {
        // Analytically integrate the parabola and clip the player's head
        // below real cantilevers. Landing is evaluated on the new footprint.
        this.jumpHeight += this.jumpSpeed * t - 5.45 * t * t;
        this.jumpSpeed -= 10.9 * t;
        const maxJump = Math.max(0, this.clearance);
        if (this.jumpHeight > maxJump) {
          this.jumpHeight = maxJump;
          this.jumpSpeed = Math.min(0, this.jumpSpeed);
        }
        if (this.jumpHeight <= 0) {
          if (this.jumpSpeed < -1.5)
            this.onStep(this.surface, clamp(-this.jumpSpeed * 0.265, 0.58, 1.22), true);
          this.jumpHeight = this.jumpSpeed = 0;
          this.grounded = true;
          this.stepCycle = 0;
        }
      }
      this.rush = toward(this.rush, d / t > 2.78 ? clamp((d / t - 2.78) / 3.59, 0, 1) : 0, t * 4.3);
      if (this.bike) {
        this.wheel = (this.wheel + d / 0.337) % (2 * Math.PI);
        this.pedal = (this.pedal + d * 0.937) % (2 * Math.PI);
      } else if (this.grounded && d > 0) {
        const gait = 1.044 + this.rush * 0.57 - this.duck * 0.315;
        this.stride += (Math.PI * d) / gait;
        this.stepCycle += d / gait;
        if (this.stepCycle >= 1) {
          this.stepCycle -= 1;
          this.onStep(this.surface, (0.68 + 0.32 * this.rush) * (1 - this.duck * 0.65), false);
        }
      }
      const active = !this.bike && this.grounded && d / t > 0.18 && this.bobbing;
      const amp = (0.019 + 0.013 * this.rush) * (1 - 0.61 * this.duck);
      this.bob = toward(this.bob, active ? -Math.cos(2 * this.stride) * amp : 0, t * 0.86);
      this.sway = toward(this.sway, active ? Math.sin(this.stride) * 0.0021 : 0, t * 0.06);
    }
    this.speed = dt > 0 ? travel / dt : 0;
    this.idle = inputMag > 0.16 && this.speed < 0.02 ? this.idle + dt : 0;
    this.wall = this.idle > 0.24;
    return Boolean(
      inputMag ||
      spin ||
      this.vx ||
      this.vy ||
      !this.grounded ||
      this.bob ||
      this.sway ||
      this.rush ||
      this.duck !== (crouch && !this.bike ? 1 : 0) ||
      this.buffer,
    );
  }
}
