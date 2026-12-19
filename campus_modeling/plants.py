# SPDX-License-Identifier: GPL-3.0-only
"""Seeded plant meshes. Z up, units in metres, origin at ground level.

All output triangles are indexed locally within one sRGB colour group. Use
two-sided materials for thin leaf surfaces. Instantiate a small number of
seeded variants, then rotate about Z and scale uniformly to make a grove.
"""
from math import cos, sin, pi, radians, sqrt
from random import Random

TAU = 2.0 * pi
UP = (0., 0., 1.)
O = (0., 0., 0.)

# A small common paint box. Keep these constant across seeds for instancing.
BARK = ('#634934', '#775941', '#8F704F', '#A58560')
STEM = ('#827357', '#A09072', '#C2AB87', '#CDB894', '#879049')
FERN = ('#305E38', '#3B753D', '#4C883F', '#669946', '#80AC4D', '#9ABC55')
JADE = ('#2D6446', '#397A4D', '#478C50', '#609F56', '#7AB158', '#93BD60')
LIME = ('#4E7535', '#628D3D', '#7AA342', '#91B74D', '#ACCA5D', '#C2D872')
PINK = ('#983C61', '#B54A72', '#D05E84', '#E67597', '#F498AE', '#FFC0C7')
SPEAR = ('#216354', '#347F61', '#449969', '#63AD72', '#9CCA79')


def _add(a, b, k=1.):
    return (a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k)


def _delta(a, b):
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def _unit(v):
    s = 1./sqrt(sum(i*i for i in v))
    return (v[0]*s, v[1]*s, v[2]*s)


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _rad(a, r=1., z=0.):
    return (r*cos(a), r*sin(a), z)


class _Model:
    def __init__(self, seed):
        self.r = Random(seed)
        self.parts = {}

    def tri(self, color, a, b, c, flip=False):
        block = self.parts.get(color)
        if block is None:
            block = self.parts[color] = ({}, [])
        lookup, faces = block
        i = lookup.setdefault(a, len(lookup))
        j = lookup.setdefault(b, len(lookup))
        k = lookup.setdefault(c, len(lookup))
        faces.append((i, k, j) if flip else (i, j, k))

    def out(self, height):
        cap = max(v[2] for vs, _ in self.parts.values() for v in vs)
        s = height/cap
        return [([(x*s, y*s, z*s) for x, y, z in vs], fs, color)
                for color, (vs, fs) in self.parts.items()]

    def tube(self, points, radii, sides, colors, rough=False, angle=0.):
        """Joined tapered stem, with transported section frame at each elbow."""
        p0 = _unit(_delta(points[1], points[0]))
        first = (1., 0., 0.) if abs(p0[0]) < .85 else (0., 1., 0.)
        b = _unit(_cross(p0, first))
        prev = None
        uneven = [self.r.uniform(.85, 1.12) if rough else 1. for _ in range(sides)]
        for j, (p, radius) in enumerate(zip(points, radii)):
            tangent = _unit(_delta(points[min(len(points)-1, j+1)], points[max(0, j-1)]))
            if p == O:
                tangent = UP
            a = _unit(_cross(b, tangent))
            b = _cross(tangent, a)
            ring = []
            for i in range(sides):
                w = radius*uneven[i]
                t = angle+TAU*i/sides
                ring.append(_add(_add(p, a, w*cos(t)), b, w*sin(t)))
            if prev is None:
                for i in range(1, sides-1):
                    self.tri(colors[0], ring[0], ring[i+1], ring[i])
            else:
                for i in range(sides):
                    col = colors[j-1]
                    if rough and i%4 == 1 and col in BARK:
                        col = BARK[max(0, BARK.index(col)-1)]
                    self.tri(col, prev[i-1], prev[i], ring[i])
                    self.tri(col, prev[i-1], ring[i], ring[i-1])
            prev = ring
        for i in range(1, sides-1):
            self.tri(colors[-1], ring[0], ring[i], ring[i+1])

    def crown(self, center, size, palette, tone, n=6, layers=3, rough=.18, flat=False):
        """Coherent offset latitude rings give an asymmetric volume with no UV seam."""
        sx, sy, sz = size
        r = self.r
        angle = r.random()*TAU
        low = _add(center, _rad(angle, -.16*min(sx, sy), -sz))
        high = _add(center, _rad(angle+.4, .21*min(sx, sy), sz))
        prev = None
        for layer in range(layers):
            t = pi*((layer+1)/(layers+1)-.5)
            ring = []
            for i in range(n):
                a = angle + TAU/n*(i+.37*(layer%2)+r.uniform(-.12, .12))
                radius = r.uniform(1.-rough, 1.+rough)*cos(t)
                if flat:
                    radius = cos(t)**.56 * r.uniform(.91, 1.09)
                h = sin(t)+r.uniform(-.18, .18)*cos(t)
                ring.append(_add(center, (sx*(radius*cos(a)+.12*h*cos(angle)),
                                          sy*(radius*sin(a)+.12*h*sin(angle)), sz*h)))
            for i in range(n):
                shade = tone + (1 if layer >= 2 else 0) + r.choice([-1, 0, 0, 0, 0, 1])
                col = palette[max(0, min(5, shade))]
                if prev is None:
                    self.tri(palette[max(0, tone-1)], low, ring[i], ring[i-1])
                elif layer%2:
                    self.tri(col, prev[i-1], prev[i], ring[i-1])
                    self.tri(col, ring[i-1], prev[i], ring[i])
                else:
                    self.tri(col, prev[i-1], prev[i], ring[i])
                    self.tri(col, ring[i-1], prev[i-1], ring[i])
                if layer == layers-1:
                    self.tri(palette[min(5, tone+r.choice((1, 1, 1, 2)))], high, ring[i-1], ring[i])
            prev = ring

    def tips(self, center, size, palette, tone, count):
        """Short sprays catching light around the lower outline of the crown."""
        sx, sy, sz = size
        r = self.r
        for i in range(count):
            a = (i+r.random()) * TAU/count
            t = r.uniform(-1.05, .7)
            p = _add(center, (.74*sx*cos(t)*cos(a), .74*sy*cos(t)*sin(a), .76*sz*sin(t)))
            for j in (-1, 1):
                u = a + j*r.uniform(.12, .6)
                side = _rad(u+pi*.5)
                q = _add(p, _rad(u, .58*sx, sz*(.34*sin(t)-r.uniform(.08, .42))))
                m = _add(p, _delta(q, p), .56)
                col = palette[max(0, min(5, tone+r.choice((-1, 0, 1, 2))))]
                self.tri(col, p, _add(m, side, -.15*sy), q)
                self.tri(col, p, q, _add(_add(m, side, .16*sy), UP, -.07*sz))


def _palm(m, far):
    r = m.r
    h = r.uniform(9.1, 10.3)
    trunk_angle, spread = r.uniform(0., TAU), r.uniform(.32, 1.24)
    def trunk(t):
        return _rad(trunk_angle+.45*t, spread*sin(t*pi*.71), t*h)
    if far:
        m.tube([trunk(t) for t in (0., .48, .86, 1.)], [.37, .25, .18, .23],
               4, [STEM[1], STEM[2], STEM[4]])
    else:
        ts = [0., .016, .065, .21, .46, .67, .84, .853, .90, .97, 1.005]
        rs = [.38, .32, .245, .26, .27, .238, .194, .218, .228, .196, .175]
        m.tube([trunk(t) for t in ts], rs, 9, [STEM[i] for i in (0,1,1,2,2,2,0,4,4,4)])
        # Leaf scars follow the curved trunk. These are short sleeves without
        # internal caps, sharing the same 9-sided section as the trunk.
        for j in range(13):
            t = .068+j*.061+r.uniform(-.009, .009)
            i = next(i for i in range(1, len(ts)) if t <= ts[i])
            rad = rs[i-1]+(rs[i]-rs[i-1])*(t-ts[i-1])/(ts[i]-ts[i-1])
            p = trunk(t)
            tangent = _unit(_delta(trunk(t+.005), trunk(t-.005)))
            axis = _unit(_cross(tangent, (1., 0., 0.)))
            other = _cross(axis, tangent)
            ring = [_add(_add(p, axis, (rad+.009)*sin(k*TAU/9)),
                         other, (rad+.009)*cos(k*TAU/9)) for k in range(9)]
            offset = r.uniform(.028, .05)
            col = STEM[0 if j < 3 else 1]
            for k in range(9):
                a, b = ring[k-1], ring[k]
                c, d = _add(b, tangent, offset), _add(a, tangent, offset)
                m.tri(col, a, b, c)
                m.tri(col, a, c, d)

    count = 10 if far else 14
    offset = r.uniform(0., TAU)
    for i in range(count):
        age = i/(count-1)
        a = offset+2.399963*i+r.uniform(-.085, .085)
        pitch = radians(19.+66.*age+r.uniform(-7., 6.))
        drop = pitch-radians(-105.+125.*age**1.66+r.uniform(-8., 7.))
        length = (4.15+1.16*sin(age*pi)-1.15*age**2)*r.uniform(.9, 1.075)
        width = r.uniform(.69, .92)*(1.-.35*age**4)
        base = _add(trunk(.936+.062*age), _rad(a, .098))
        side = _rad(a+pi*.5)
        sway = r.uniform(-.43, .43)
        def point(t):
            d = length/drop
            v = _rad(a, d*(sin(pitch)-sin(pitch-drop*t)), d*(cos(pitch-drop*t)-cos(pitch)))
            return _add(_add(base, v), side, sway*t*t)
        pal = LIME if i == 0 or i == count-1 else r.choice([JADE, FERN, FERN])
        tone = 1 if age < .22 else (3 if age > .68 else 2)
        if far:
            # A double ridge keeps the lower silhouette of each frond.
            root, tip = point(0.), point(1.)
            a1, b1, c1 = point(.28), point(.55), point(.82)
            for s in (-1, 1):
                edge1 = _add(_add(a1, side, .71*s*width), UP, -.19)
                edge2 = _add(_add(b1, side, .86*s*width), UP, -.28)
                edge3 = _add(_add(c1, side, .48*s*width), UP, -.17)
                c = pal[tone+(s<0)]
                m.tri(c, root, a1, edge1, s<0)
                m.tri(c, a1, b1, edge2, s<0)
                m.tri(c, a1, edge2, edge1, s<0)
                m.tri(c, b1, c1, edge3, s<0)
                m.tri(c, b1, edge3, edge2, s<0)
                m.tri(c, c1, tip, edge3, s<0)
            continue
        sections = 12 if age < .76 else 10
        ridge = [point(j/sections) for j in range(sections+1)]
        radius = [.058*(1.-j/sections)+.007 for j in range(sections+1)]
        lo = [_add(p, side, -d) for p, d in zip(ridge, radius)]
        hi = [_add(p, side,  d) for p, d in zip(ridge, radius)]
        for j in range(sections):
            t = (j+.5)/sections
            stemcol = LIME[2] if j < 4 else pal[min(5, tone+1)]
            m.tri(stemcol, lo[j], lo[j+1], hi[j+1])
            m.tri(stemcol, lo[j], hi[j+1], hi[j])
            for s, axis in ((-1, lo), (1, hi)):
                # Each pinna is folded along its centre and swept forward.
                # A narrow v-shaped gap separates the pointed ends.
                start, end = axis[j], axis[j+1]
                tangent = _unit(_delta(end, start))
                w = width*sin(pi*(t**.85))**.64*r.uniform(.84, 1.1)
                if j == 0:
                    w *= .31
                reach = w*(.4+.42*t)
                mid = _add(start, _delta(end, start), .49)
                outer = _add(_add(mid, side, s*w), tangent, reach)
                outer = _add(outer, UP, -w*r.uniform(.36, .73))
                bend = _add(_add(start, side, s*w*.70), tangent, reach*.61)
                bend = _add(bend, UP, -w*.14)
                bend2 = _add(bend, _delta(end, start), r.uniform(.72, .98))
                tint = min(5, max(0, tone+r.choice((-1, 0, 0, 0, 1))+(s<0)))
                m.tri(pal[tint], start, end, bend2, s<0)
                m.tri(pal[tint], start, bend2, bend, s<0)
                m.tri(pal[max(0, tint-1)], bend, bend2, outer, s<0)
    return m.out(r.uniform(11.15, 12.95))


def _broadleaf(m, flower, far):
    r = m.r
    a = r.random()*TAU
    foot = _rad(a, .09, .36)
    fork = _rad(a+.56, .28, r.uniform(2.35, 2.8))
    middle = _add(fork, _rad(a+2.7, r.uniform(.34, .58), 1.51))
    top = _add(middle, _rad(a+1.11, .55, 2.88))
    height = r.uniform(5.8, 6.6) if flower else r.uniform(8.45, 9.95)
    reach = r.uniform(.90, 1.03) if flower else r.uniform(.93, 1.12)
    if far:
        m.tube([O, fork, top], [.43,.32,.101], 4, [BARK[1], BARK[2]])
        m.crown(top, (2.52,2.47,2.05), FERN, 3, 5, 2)
        for i in range(6):
            b = a+i*TAU/6+r.uniform(-.17, .17)
            p = _add(middle, _rad(b, reach*r.uniform(1.94, 2.45), 1.75+r.uniform(-.58, .68)))
            m.crown(p, (2.29,2.25,1.94), r.choice((FERN,JADE)), r.choice((1,2,2,3)), 5-i%2, 2)
        return m.out(height)
    t = .78 if flower else 1.
    m.tube([O, foot, fork, middle, top], [t*x for x in (.60,.42,.33,.23,.105)],
           9, [BARK[1], BARK[2], BARK[1], BARK[2]], True)
    for i in range(5):
        b = a+i*TAU/5+r.uniform(-.2,.2)
        m.tube([_add(foot, UP, .55), _rad(b, .42*t, .19), _rad(b, r.uniform(.84,1.21)*t, .018)],
               [.18*t, .16*t, .025], 4, [BARK[1], BARK[2]], True)
    main = r.choice((FERN, JADE))
    alt = r.choice((JADE, FERN, LIME))
    m.crown(top, (2.36,2.22,1.83), main, 3, 7 if flower else 8, 3)
    m.crown(_add(top, UP, -1.24), (2.63,2.45,1.97), main, 1, 6 if flower else 7, 3)
    for i in range(7):
        b = a+i*2.399963+r.uniform(-.18, .18)
        u = i/6.
        pal = main if r.random() < .7 else alt
        start = _add(fork, _delta(middle, fork), .05+u*.91)
        elbow = _add(start, _rad(b+r.uniform(-.46,.46), r.uniform(.66,1.19)*reach, r.uniform(.71,1.28)))
        branch = _add(elbow, _rad(b-.17, r.uniform(.69,1.13)*reach, r.uniform(.52,1.04)))
        crown = _add(branch, _rad(b+.24,r.uniform(.4,.88)*reach, r.uniform(.76,1.34)))
        m.tube([start, elbow, branch, crown], [t*x for x in (.2-.07*u,.145,.10,.04)],
               5, [BARK[1], BARK[2], BARK[2]], True)
        outer = _add(elbow, _rad(b+.67, 1.71*reach, 1.12))
        tip = _add(outer, _rad(b+.47, .51, .8))
        m.tube([elbow, outer, tip], [.119*t, .068*t, .03], 4, [BARK[2], BARK[2]], True)
        tone = 1+int(u*2.08)+r.choice((0,0,1))
        size = (r.uniform(1.62,2.18), r.uniform(1.58,2.2), r.uniform(1.26,1.73))
        m.crown(crown, size, pal, tone, 6, 3)
        m.crown(tip, (1.44,1.45,1.18), pal, max(1,tone-1), 6, 2)
        outer = _add(crown, _rad(b-.49,r.uniform(1.,1.44), r.uniform(-.76,.51)))
        m.crown(outer, (1.24,1.18,.96), pal, tone, 6, 2)
        m.tips(outer, (1.21,1.11,.94), pal, tone, 2 if flower else 3)
        m.tips(tip, (1.41,1.34,1.11), pal, tone, 2 if flower else 3)
        if flower:
            for base, ang, shift, w in ((outer, b-.49, .19, .85), (tip,b+.62,.36,.96), (crown,b,.99,1.16)):
                bloom = _add(base, _rad(ang, .74*w, shift+.19))
                m.crown(bloom, (w,.93*w,.7*w), PINK, r.choice((2,3,3,4)), 5, 2 if w > 1 else 1, .23)
                m.tips(bloom, (w,.97*w,.78*w), PINK, 3, 1)
        else:
            high = _add(crown, _rad(b-.78, 1.21, .84))
            small = _add(tip, _rad(b+.48, 1.19, -.38))
            m.crown(high, (1.23,1.29,1.12), pal, min(4, tone+1), 6, 2)
            m.crown(small, (.89,.87,.79), pal, tone, 5, 2)
            m.tips(small, (.85,.83,.79), pal, tone, 2)
    if flower:
        for i in range(5):
            p = _add(top, _rad(a+i*TAU/5, 1.4, 1.16))
            m.crown(p, (1.06, .92,.68), PINK, 3, 4, 2, .24)
    return m.out(height)


def _agave(m):
    r = m.r
    a = r.random()*TAU
    for i in range(15):
        t = i/14
        b = a+i*2.399963+r.uniform(-.13,.13)
        side = _rad(b+pi*.5)
        length = r.uniform(.63,.81)*(1.-.91*t)
        h = .112+.68*t+r.uniform(-.043,.04)
        lift = .164*(1.-t)**.56
        w = r.uniform(.082,.129)*(1.-.45*t)
        root = _rad(b, .018, 0.)
        low = _rad(b, length*.34, h*.29+lift)
        high = _rad(b, length*.73, h*.68+lift*.78)
        tip = _add(_rad(b,length,h),side,r.uniform(-.063,.063))
        tone = 1+int(1.81*t)
        for s in (-1, 1):
            u = _add(_add(low,side,s*w),UP,w*.41)
            v = _add(_add(high,side,s*w*.65),UP,w*.25)
            c = SPEAR[tone+(s==1)]
            m.tri(SPEAR[tone-1], root, low, u, s<0)
            m.tri(c, low, high, u, s<0)
            m.tri(c, u, high, v, s<0)
            m.tri(SPEAR[tone+2], high, tip, v, s<0)
    return m.out(.82)


def _bush(m):
    r = m.r
    pal = r.choice((FERN, LIME, JADE))
    m.tube([O, (0.,0.,.4)], [.073,.042], 4, [BARK[1]])
    p = (0.,0.,.602)
    m.crown(p, (.71,.69,.531), pal, 2, 9, 4, .1, True)
    for i in range(5):
        a = i*TAU/5+.21
        v = _add(p,_rad(a,.474,r.uniform(-.065,.135)))
        m.crown(v, (.29,.303,.312), pal, 3, 4, 1, .12)
        m.tips(v, (.29,.303,.312), pal, 3, 1)
    return m.out(1.10)


def make(kind, seed=0):
    """Return [(vertices, triangle_indices, '#RRGGBB'), ...] in local coordinates."""
    m = _Model(seed)
    if kind in ('palm', 'palmfar'):
        return _palm(m, kind == 'palmfar')
    if kind in ('shade', 'flower', 'shadefar'):
        return _broadleaf(m, kind == 'flower', kind == 'shadefar')
    if kind == 'agave':
        return _agave(m)
    if kind == 'bush':
        return _bush(m)
    raise ValueError('Unknown plant kind: '+str(kind))
