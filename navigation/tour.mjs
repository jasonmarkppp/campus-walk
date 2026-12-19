// SPDX-License-Identifier: GPL-3.0-only
// Follow one destination at a time. Compass zero points along negative Z.
export function createTour(nav, landmarks) {
  const points = new Map(Object.entries(landmarks));
  let goal = '',
    path = [],
    distance = 0,
    moveAt = null,
    retryAt = 0,
    rev = 0;
  function set(key) {
    if (key && !points.has(key)) throw new RangeError('Unknown landmark');
    if (key === goal) return;
    goal = key;
    path = [];
    moveAt = null;
    distance = 0;
    retryAt = 0;
    rev++;
  }
  function refresh(x, y, force = false) {
    if (!goal) return;
    const [tx, ty] = points.get(goal);

    if (!force && path.length && moveAt && Math.hypot(x - moveAt[0], y - moveAt[1]) < 0.68) return;
    moveAt = [x, y];
    if (path.length > 1) {
      let skip = 1,
        near = Infinity;
      for (let j = 1; j < Math.min(7, path.length); j++) {
        const [a, b] = path[j - 1],
          [u, v] = path[j],
          dx = u - a,
          dy = v - b;
        const k = Math.min(
          1,
          Math.max(0, ((x - a) * dx + (y - b) * dy) / Math.max(0.00001, dx * dx + dy * dy)),
        );
        const gap = Math.hypot(x - a - k * dx, y - b - k * dy);
        near = Math.min(near, gap);
        if (j > 1 && gap < 4 && nav.visible([x, y], [u, v])) skip = j;
      }
      if (near > 4 || !nav.visible([x, y], path[skip])) force = true;
      else if (skip > 1) path.splice(1, skip - 1);
    }
    if (force || (!path.length && performance.now() >= retryAt)) {
      path = nav.route([x, y], [tx, ty]);
      retryAt = path.length ? 0 : performance.now() + 900;
    }
    distance = 0;
    if (path.length > 1) {
      path[0] = [x, y];
      for (let i = 1; i < path.length; i++)
        distance += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
    } else distance = Infinity;
    rev++;
  }
  function bearing(x, y) {
    if (!goal || !path.length) return null;
    let [a, b] = points.get(goal);
    const direct = Math.hypot(x - a, y - b);
    if (direct < 1e-6) return null;
    if (path.length > 1 && (direct > 9 || !nav.visible([x, y], [a, b]))) {
      [a, b] = path[1];
      for (let i = 2; i < path.length && Math.hypot(x - a, y - b) < 7; i++) {
        if (!nav.visible([x, y], path[i])) break;
        [a, b] = path[i];
      }
    }
    return Math.atan2(a - x, y - b);
  }
  return {
    set,
    refresh,
    bearing,
    get key() {
      return goal;
    },
    get road() {
      return path;
    },
    get length() {
      return distance;
    },
    get serial() {
      return rev;
    },
  };
}
