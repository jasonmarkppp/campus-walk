// SPDX-License-Identifier: GPL-3.0-only
import test from 'node:test';
import assert from 'node:assert/strict';
import { createNavigator } from '../navigation/index.mjs';
import { places, layout } from './campus.js';

test('the south perimeter is closed on both sides of the entrance', () => {
  const nav = createNavigator(layout);
  for (const x of [-39, -22, -12, -5, 5, 12, 22, 39]) assert.equal(nav.walkable([x, 30]), false);
  assert.equal(nav.visible([0, 28], [0, 35]), true);
  assert.equal(nav.walkable([-13.4, 16.4]), false);
});

test('all 30 ordered walks between landmarks are traversable', () => {
  const nav = createNavigator(layout);
  for (const a of places)
    for (const b of places) {
      if (a === b) continue;
      const path = nav.route(a.stand, b.stand);
      assert.ok(path.length > 1, a.name + ' → ' + b.name);
      assert.deepEqual(path[0], a.stand);
      assert.deepEqual(path.at(-1), b.stand);
      for (let i = 1; i < path.length; i++) assert.ok(nav.visible(path[i - 1], path[i]));
    }
});
