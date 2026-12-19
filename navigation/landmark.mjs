// SPDX-License-Identifier: GPL-3.0-only
/**
 * Keep a landmark sign visible in a portrait viewport.
 * Returns [vertical FOV in degrees, relative camera distance].
 * Use width 0.535 for a single arch, 0.668 for a wide facade.
 */
export function framing(aspect, metres, heading = 0, first = false, width = 0.668) {
  if (
    ![aspect, metres, heading, width].every(Number.isFinite) ||
    aspect <= 0 ||
    width <= 0 ||
    metres < 0
  )
    throw new RangeError('Invalid framing input');
  const normal = Math.max(56, Math.min(73, 56 + (1.32 - aspect) * 17));
  if (first || aspect >= 1.08 || metres > 17) return [first ? 67 : normal, 1];
  const ease = (t) => {
    const v = Math.max(0, Math.min(1, t));
    return v * v * (3 - 2 * v);
  };
  const start = Math.tan((normal * Math.PI) / 360);
  const wide = Math.min(1.72, Math.max(start, width / aspect));
  const blend = ease(1 - metres / 17) * ease((Math.cos(heading) - 0.25) / 0.7);
  const plane = start + (wide - start) * blend;
  return [(Math.atan(plane) * 360) / Math.PI, start / plane];
}

// Shared by the walking map and the 3D gallery. Printed location numbers and
// building numbers are separate: "17" is map ID 17, "17栋" is a building.
const digits = '零一二三四五六七八九';
const normal = (text) =>
  text
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[\s·\-－—_()]/g, '')
    .replaceAll('两', '二')
    .replace(/[一二三四五六七八九]?十[一二三四五六七八九]?/g, (s) => {
      const [a, b] = s.split('十');
      return 10 * (a ? digits.indexOf(a) : 1) + (b ? digits.indexOf(b) : 0);
    })
    .replace(/[零一二三四五六七八九]/g, (d) => digits.indexOf(d))
    .replace(/第(?=\d)/g, '')
    .replace(/(^|\D)0+(?=\d)/g, '$1')
    .replaceAll('饭堂', '食堂');

const towerWords = {
  教: ['教', '教学', '教学楼', '教室楼'],
  实训: ['实训', '实训楼'],
  宿舍: ['宿舍', '宿舍楼', '学生宿舍', '学生公寓', '公寓', '公寓楼'],
};
function searchNames(name, aliases) {
  const names = [normal(name), ...aliases.map(normal)];
  const building = names[0].match(/^(教|实训|宿舍)(\d+)栋$/);
  if (building) {
    const [, type, n] = building;
    names.push(n + '栋');
    for (const word of towerWords[type]) {
      for (const suffix of ['栋', '号楼', '号', '']) {
        names.push(word + n + suffix, n + suffix + word);
      }
    }

    names.push(n + '号楼');
  }
  return names;
}

/** A numeric query addresses a map ID. A query with 栋 or 号楼 names a building. */
export function matchesPlace(name, id, query, aliases = []) {
  // The marked campus plan groups some dormitories under one label.
  const group = normal(query.normalize('NFKC').replace(/[-—–~]/g, '至')).match(
    /^(?:学生)?(?:宿舍楼?|公寓楼?)?(\d+)栋?[-—–~至](\d+)栋$/,
  );
  if (group) {
    const room = normal(name).match(/^宿舍(\d+)栋$/);
    return !!room && Number(room[1]) >= Number(group[1]) && Number(room[1]) <= Number(group[2]);
  }
  const term = normal(query);
  if (/^\d+$/.test(term)) return Number(id) === Number(term);
  const names = searchNames(name, aliases);

  // Full number tokens prevent "1栋" from also selecting 11栋 or 17栋.
  if (/\d/.test(term))
    return names.some((text) => {
      const start = text.indexOf(term);
      if (start < 0) return false;
      if (/^\d/.test(term) && /\d/.test(text[start - 1])) return false;
      return !(/\d$/.test(term) && /\d/.test(text[start + term.length]));
    });
  return names.some((text) => text.includes(term));
}
