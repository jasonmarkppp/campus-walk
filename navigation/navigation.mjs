// SPDX-License-Identifier: GPL-3.0-only
/**
 * Build one static navigation grid per scene. Coordinates are [x,z] in metres.
 * Rectangles use [minX,minZ,maxX,maxZ]. Preferred paths are soft constraints.
 */
export function createNavigator({
  bounds,
  cellSize = 0.5,
  obstacles = [],
  padding = 0,
  paths = [],
} = {}) {
  const rect = (r) =>
    Array.isArray(r) && r.length === 4 && r.every(Number.isFinite) && r[0] <= r[2] && r[1] <= r[3];
  if (
    !rect(bounds) ||
    bounds[0] === bounds[2] ||
    bounds[1] === bounds[3] ||
    !Number.isFinite(cellSize) ||
    cellSize <= 0 ||
    !Number.isFinite(padding) ||
    padding < 0
  )
    throw new RangeError('Invalid navigation bounds, cell size or padding');
  if (
    !Array.isArray(obstacles) ||
    !Array.isArray(paths) ||
    !obstacles.every(rect) ||
    !paths.every(rect)
  )
    throw new TypeError('Expected obstacle and path rectangles');
  const [minX, minZ, maxX, maxZ] = bounds;
  // A one-cell closed border prevents row wrap in the eight-neighbour search.
  const width = Math.max(1, Math.ceil((maxX - minX) / cellSize));
  const height = Math.max(1, Math.ceil((maxZ - minZ) / cellSize));
  const N = width + 2,
    H = height + 2,
    CELLS = N * H;
  if (!Number.isSafeInteger(CELLS) || CELLS > 4500000)
    throw new RangeError('Grid too large; increase cellSize');
  const sx = (maxX - minX) / width,
    sz = (maxZ - minZ) / height;
  if (!(sx > 0 && sz > 0)) throw new RangeError('Grid precision is too small.');
  const gx = (x) => 1 + Math.min(width - 1e-8, Math.max(0, (x - minX) / sx));
  const gz = (z) => 1 + Math.min(height - 1e-8, Math.max(0, (z - minZ) / sz));
  function cell(x, z) {
    if (!Number.isFinite(x) || !Number.isFinite(z) || x < minX || x > maxX || z < minZ || z > maxZ)
      return -1;
    return Math.floor(gz(z)) * N + Math.floor(gx(x));
  }
  function raster(rectangles, extra) {
    const data = new Uint8Array(CELLS);
    for (const [x0, z0, x1, z1] of rectangles) {
      if (x1 + extra < minX || x0 - extra > maxX || z1 + extra < minZ || z0 - extra > maxZ)
        continue;
      const first = Math.floor(gx(x0 - extra)),
        last = Math.floor(gx(x1 + extra));
      for (let j = Math.floor(gz(z0 - extra)), end = Math.floor(gz(z1 + extra)); j <= end; j++)
        data.fill(1, j * N + first, j * N + last + 1);
    }
    return data;
  }
  const mask = raster(obstacles, padding);
  const preferred = paths.length ? raster(paths, 0) : null;
  const changes = new Int32Array([1, -1, N, -N, N + 1, N - 1, 1 - N, -N - 1]);
  const toll = new Uint8Array([255, 255, 255, 23, 16, 12, 8, 6, 4, 3, 2, 2, 1, 1, 1, 0]);
  function setup(mask, paths) {
    // Distances in thirds of a cell, capped at five cells. The perimeter
    // already has a closed fringe. Reserve the outer row as a guard.
    const gap = new Uint8Array(CELLS);
    for (let y = 1; y < H - 1; ++y) {
      for (let k = y * N + 1, end = k + N - 2; k < end; ++k) {
        if (!mask[k])
          gap[k] = Math.min(
            15,
            gap[k - 1] + 3,
            gap[k - N] + 3,
            gap[k - N - 1] + 4,
            gap[k - N + 1] + 4,
          );
      }
    }
    for (let y = H - 2; y > 0; --y) {
      for (let k = y * N + N - 2, end = y * N; k > end; --k) {
        if (gap[k])
          gap[k] = Math.min(
            gap[k],
            gap[k + 1] + 3,
            gap[k + N] + 3,
            gap[k + N + 1] + 4,
            gap[k + N - 1] + 4,
          );
      }
    }
    const surface = gap.slice();
    if (paths) for (let i = 0; i < CELLS; i++) if (!paths[i]) surface[i] = 0;
    return {
      mask,
      gap,
      paths,
      surface,
      score: new Int32Array(CELLS),
      prev: new Int32Array(CELLS),
      next: new Int32Array(CELLS),
      back: new Int32Array(CELLS),
      queue: new Int32Array(64),
    };
  }

  // Supercover traversal. At an exact corner both incident cells must be free,
  // so the smoothed route obeys the same no-corner-cutting rule as the search.
  function sight(gap, ax, az, bx, bz, minimum) {
    const x = gx(ax),
      z = gz(az);
    const u = gx(bx),
      v = gz(bz);
    const i = Math.floor(x),
      j = Math.floor(z);
    let n = j * N + i,
      leftX = Math.abs(Math.floor(u) - i),
      leftZ = Math.abs(Math.floor(v) - j);
    const sx = u > x ? 1 : -1,
      sz = v > z ? N : -N;
    const dx = Math.abs(u - x),
      dz = Math.abs(v - z);
    let tx = (sx > 0 ? i + 1 - x : x - i) * dz,
      tz = (sz > 0 ? j + 1 - z : z - j) * dx;
    if (gap[n] < minimum) return false;
    while (leftX + leftZ > 0) {
      if (!leftZ || (leftX && tx < tz - 1e-8)) {
        n += sx;
        --leftX;
        tx += dz;
      } else if (!leftX || tz < tx - 1e-8) {
        n += sz;
        --leftZ;
        tz += dx;
      } else {
        if (gap[n + sx] < minimum || gap[n + sz] < minimum) return false;
        n += sx + sz;
        --leftX;
        --leftZ;
        tx += dz;
        tz += dx;
      }
      if (gap[n] < minimum) return false;
    }
    return true;
  }

  function estimate(k, x, z) {
    const dx = Math.abs((k % N) - x),
      dz = Math.abs(((k / N) | 0) - z);
    return 10 * Math.max(dx, dz) + 4 * Math.min(dx, dz);
  }

  function findPath(work, start, goal) {
    const { gap, score, prev, next, back, queue } = work;
    score.fill(0);
    queue.fill(0);
    const gx = goal % N,
      gz = (goal / N) | 0;
    // Consistent octile heuristic. A move can increase f by at most 2*14+23+11,
    // so 64 rolling buckets suffice. Index zero is an unreachable boundary.
    let f = estimate(start, gx, gz) + 1,
      count = 1;
    score[start] = 1;
    prev[start] = 0;
    next[start] = 0;
    queue[f & 63] = start;
    while (count > 0) {
      while (!queue[f & 63]) ++f;
      const k = queue[f & 63];
      if (k === goal) return true;
      const after = next[k];
      queue[f & 63] = after;
      if (after) prev[after] = 0;
      prev[k] = -1;
      --count;
      for (let d = 0; d < 8; ++d) {
        const q = k + changes[d];
        if (!gap[q]) continue;
        const old = score[q];
        if (old && prev[q] === -1) continue;
        if (d >= 4 && (!gap[k + changes[d & 1]] || !gap[k + changes[d < 6 ? 2 : 3]])) continue;
        const cost =
          score[k] + (d < 4 ? 10 : 14) + toll[gap[q]] + (work.paths && !work.paths[q] ? 11 : 0);
        if (old && old <= cost) continue;
        const h = estimate(q, gx, gz);
        if (old) {
          const left = prev[q],
            right = next[q];
          if (left) next[left] = right;
          else queue[(old + h) & 63] = right;
          if (right) prev[right] = left;
        } else ++count;
        score[q] = cost;
        back[q] = changes[d];
        const which = (cost + h) & 63,
          first = queue[which];
        if (first) prev[first] = q;
        next[q] = first;
        prev[q] = 0;
        queue[which] = q;
      }
    }
    return false;
  }

  function simplify({ gap, back, surface }, start, goal, from, to) {
    const points = [to],
      radii = [gap[goal]];
    for (let q = goal; ; q -= back[q]) {
      points.push([minX + ((q % N) - 0.5) * sx, minZ + (((q / N) | 0) - 0.5) * sz]);
      radii.push(gap[q]);
      if (q === start) break;
    }
    points.push(from);
    radii.push(gap[start]);
    points.reverse();
    radii.reverse();
    const path = [from];
    for (let i = 0; i < points.length - 1;) {
      const a = points[i];
      let off = false,
        j = i + 1,
        radius = Math.min(11, radii[i], radii[j]);
      for (let k = i + 2; k < points.length && k - j <= 24; ++k) {
        radius = Math.min(radius, radii[k]);
        off = off || !surface[cell(...points[k - 1])];
        const b = points[k];
        if (
          sight(
            !off && surface[cell(...a)] && surface[cell(...b)] ? surface : gap,
            a[0],
            a[1],
            b[0],
            b[1],
            Math.max(3, radius - 1),
          )
        )
          j = k;
      }
      const p = points[j];
      if (a[0] !== p[0] || a[1] !== p[1]) path.push(p);
      i = j;
    }
    return path;
  }

  const workspace = setup(mask, preferred);
  const validPoint = (p) => Array.isArray(p) && p.length === 2 && cell(...p) >= 0;
  function walkable(p) {
    return validPoint(p) && mask[cell(...p)] === 0;
  }
  function visible(a, b) {
    return walkable(a) && walkable(b) && sight(workspace.gap, ...a, ...b, 3);
  }
  function route(from, to) {
    if (!walkable(from) || !walkable(to)) return [];
    const start = cell(...from),
      goal = cell(...to);
    const a = from.slice(),
      b = to.slice();
    if (start === goal || sight(workspace.surface, ...a, ...b, 10)) return [a, b];
    if (!findPath(workspace, start, goal)) return [];
    return simplify(workspace, start, goal, a, b);
  }
  function routeVia(stops) {
    if (!Array.isArray(stops) || !stops.length || !stops.every(walkable)) return [];
    const result = [stops[0].slice()];
    for (let i = 1; i < stops.length; i++) {
      const segment = route(stops[i - 1], stops[i]);
      if (!segment.length) return [];
      for (let j = 1; j < segment.length; j++) result.push(segment[j]);
    }
    return result;
  }
  return Object.freeze({ route, routeVia, visible, walkable });
}
