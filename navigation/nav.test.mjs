// SPDX-License-Identifier: GPL-3.0-only
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  createNavigator,
  createTour,
  framing,
  matchesPlace,
  Body,
  terrain,
  stickMotion,
  Chase,
  collisionMask,
  motion,
} from './index.mjs';

const def = {
  bounds: [-30, -20, 30, 20],
  cellSize: 0.5,
  obstacles: [[-4, -3, 4, 3]],
  padding: 0.3,
};
test('routes keep exact XZ endpoints and clear a padded obstacle', () => {
  const nav = createNavigator(def);
  const a = [-10.01, 0.13],
    b = [10.36, 0.031];
  const p = nav.route(a, b);
  assert.deepEqual(p[0], a);
  assert.deepEqual(p.at(-1), b);
  assert(!nav.visible(a, b));
  assert(!nav.walkable([4.2, 0]));
  assert(nav.walkable([6, 0]));
  assert(p.some(([, z]) => Math.abs(z) > 3.3));
  for (let i = 1; i < p.length; i++) assert(nav.visible(p[i - 1], p[i]));
  assert.deepEqual(nav.route(a, b), p);
  assert.deepEqual(nav.route(b, b), [b, b]);
  assert.deepEqual(nav.route(a, [3, 0]), []);
  assert.deepEqual(nav.route([100, 0], b), []);
  assert.deepEqual(nav.routeVia([a, [3, 0], b]), []);
  assert.deepEqual(nav.routeVia([]), []);
  const stop = [0, 8];
  const u = nav.routeVia([a, stop, b]);
  assert.equal(u.filter(([x, z]) => x === 0 && z === 8).length, 1);
});
test('grid protects edges and forbids corner cutting', () => {
  const nav = createNavigator({
    bounds: [0, 0, 2, 2],
    cellSize: 1,
    obstacles: [
      [0.3, 1.3, 0.8, 1.8],
      [1.3, 0.3, 1.8, 0.8],
    ],
  });
  assert.deepEqual(nav.route([0, 0], [2, 2]), []);
  assert(!nav.visible([0, 0], [2, 2]));
  assert(nav.walkable([2, 2]));
  const full = createNavigator({ ...def, obstacles: [[0, -20, 1, 20]] });
  assert.deepEqual(full.route([-15, 0], [15, 0]), []);
  assert.deepEqual(full.route([0, 0], [NaN, 5]), []);
  assert.throws(() => createNavigator({ bounds: [0, 0, 1, 1], cellSize: 0 }), RangeError);
  assert.throws(() => createNavigator({ ...def, cellSize: 0.00001 }), RangeError);
  assert.throws(() => createNavigator({ ...def, obstacles: [[1, 1, 0, 0]] }), TypeError);
});
test('non-square scene handles preferred paths, boundary and repeated searches', () => {
  const nav = createNavigator({
    bounds: [0, 0, 31, 11],
    cellSize: 0.43,
    paths: [[0, 5, 31, 6]],
    obstacles: [[12, 0, 14, 3]],
  });
  assert.deepEqual(nav.route([4, 5.5], [26, 5.5]), [
    [4, 5.5],
    [26, 5.5],
  ]);
  for (let i = 0; i <= 25; i++) {
    const a = [0, (11 * i) / 25],
      b = [31, 11 - (11 * i) / 25];
    const p = nav.route(a, b);
    assert.deepEqual(p[0], a);
    assert.deepEqual(p.at(-1), b);
    for (let j = 1; j < p.length; j++) assert(nav.visible(p[j - 1], p[j]));
  }
});
test('routes agree with a separate flood-fill on deterministic obstacle maps', () => {
  let seed = 137;
  const random = () => (seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296;
  for (let trial = 0; trial < 45; trial++) {
    const w = 13,
      h = 8;
    const blocked = new Set();
    const obstacles = [];
    for (let i = 1; i < w * h - 1; i++)
      if (random() < 0.3) {
        blocked.add(i);
        const u = i % w,
          v = Math.floor(i / w);
        obstacles.push([u + 0.1, v + 0.1, u + 0.9, v + 0.9]);
      }
    const nav = createNavigator({ bounds: [0, 0, w, h], cellSize: 1, obstacles });
    const visited = new Set([0]);
    for (const i of visited) {
      for (const [dx, dz] of [
        [0, 1],
        [0, -1],
        [1, 0],
        [-1, 0],
      ]) {
        const x = (i % w) + dx,
          z = Math.floor(i / w) + dz,
          n = z * w + x;
        if (x >= 0 && x < w && z >= 0 && z < h && !blocked.has(n)) visited.add(n);
      }
    }
    const route = nav.route([0.5, 0.5], [w - 0.5, h - 0.5]);
    assert.equal(route.length > 0, visited.has(w * h - 1));
    for (let i = 1; i < route.length; i++) assert(nav.visible(route[i - 1], route[i]));
  }
});
test('landmark following can retarget and handles unreachable destinations', () => {
  const nav = createNavigator(def);
  const t = createTour(nav, { north: [-10, -10], east: [10, 0], blocked: [0, 0] });
  assert.equal(t.bearing(-10, 0), null);
  t.set('north');
  t.refresh(-10, 0, true);
  assert.equal(t.length, 10);
  assert.equal(t.bearing(-10, 0), 0);
  t.set('east');
  t.refresh(-10, 0, true);
  assert(t.length > 20);
  assert(t.road.length >= 3);
  t.set('blocked');
  t.refresh(-10, 0, true);
  assert.equal(t.length, Infinity);
  assert.equal(t.bearing(-10, 0), null);
  assert.throws(() => t.set('unknown'), RangeError);
});
test('portrait framing, aliases, map IDs and building numbers', () => {
  const [wide, scale] = framing(0.53, 0, 0);
  assert(wide > framing(0.53, 23, 0)[0] && scale < 1);
  assert.deepEqual(framing(0.53, 0, 0, true), [67, 1]);
  assert.throws(() => framing(0, 1), RangeError);
  assert(matchesPlace('宿舍11栋', 2, '宿舍十至十二栋'));
  assert(matchesPlace('宿舍11栋', 2, '宿舍10至12栋'));
  assert(!matchesPlace('宿舍11栋', 2, '1栋'));
  assert(matchesPlace('宿舍11栋', 2, '十一号楼'));
  assert(matchesPlace('宿舍11栋', 2, '０２'));
  assert(matchesPlace('第一饭堂', 3, '第1食堂'));
  assert(matchesPlace('正门', 9, '东门', ['东门']));
});
function flat() {
  const grid = { width: 128, height: 128, left: -16, top: 16, cellsPerMetre: 4 };
  return terrain(
    { grid },
    new Uint16Array(128 * 128).fill(1600),
    new Uint8Array(128 * 128).fill(249),
  );
}
test('controller moves, changes gait and lands without a renderer', () => {
  const player = new Body(flat());
  player.place({ xy: [0, 0], aim: [0, 5, 1.65] });
  assert.equal(player.ground, 0);
  assert.equal(stickMotion(0, -100, 100).run, 1);
  assert.equal(stickMotion(0, -1, 100).run, 0);
  for (let i = 0; i < 20; i++) player.update(1 / 60, { forward: 1 });
  assert(player.y > 0.5 && player.x === 0 && player.walked > 0);
  player.queueJump();
  player.update(0.03);
  assert(player.jumpHeight > 0 && !player.grounded);
  assert(!player.setBike(true));
  for (let i = 0; i < 75; i++) player.update(1 / 60);
  assert.equal(player.jumpHeight, 0);
  assert(player.setBike(true));
  player.update(0.1, { forward: 1 });
  assert(player.pedal > 0);
});
test('walkable height grid blocks walls, tall steps and diagonal shortcuts', () => {
  const grid = { width: 2, height: 2, left: 0, top: 2, cellsPerMetre: 1 };
  const land = terrain({ grid }, Uint16Array.of(1600, 0, 1700, 1600), new Uint8Array(4));
  assert(!land.pass(0.5, 1.5, 1.5, 0.5));
  assert(!land.pass(0.5, 1.5, 0.5, 0.5));
  assert.equal(land.at(-0.1, 1), 0);
  assert.throws(() => terrain({ grid }, new Uint16Array(3), new Uint8Array(4)));
});
test('pose and camera remain finite, passing to first-person when blocked', () => {
  const p = new Body(flat());
  p.place({ xy: [0, 0], aim: [0, 4, 1.65] });
  const c = new Chase();
  c.start(p);
  p.update(0.016, { forward: 1 });
  c.step(p, 0.016);
  assert(Object.values(c.pose(p)).flat().every(Number.isFinite));
  assert.notDeepEqual(motion({ walk: 1, step: 1 }), motion());
  const view = c.view(p, 1.6, 50);
  assert(view && view.z > 0 && view.fov >= 50 && view.fov <= 95);
  const wall = new Chase(() => true);
  wall.start(p);
  assert.equal(wall.view(p, 1.6, 50), null);
  assert.throws(() => collisionMask(new ArrayBuffer(24)));
});
