# SPDX-License-Identifier: GPL-3.0-only
"""Metric, Z-up mesh primitives with a stack of nested local coordinate systems."""
import contextlib
import math
from array import array
from math import atan2, ceil, cos, degrees, hypot, pi, radians, sin

F = [(0.0, 0.0, 0.0, 0.0, 1.0, 0.0)]
B = []
MESH = []


def lerp(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    return tuple((lerp(m, n, t) for m, n in zip(a, b)))


def ang(a):
    return (cos(radians(a)), sin(radians(a)))


def angle(a, b):
    return degrees(atan2(b[1] - a[1], b[0] - a[0]))


def dist(a, b):
    return math.dist(a[:2], b[:2])


def local(x, y, a, u=0, v=0):
    c, s = ang(a)
    return (x + c * u - s * v, y + s * u + c * v)


def coords(x, y, a, pts):
    return [local(x, y, a, *p) for p in pts]


def arc(x, y, r, a=0, b=360, n=36, ry=None):
    r2 = r if ry == None else ry
    return [(x + r * cos(radians(a + (b - a) * i / n)), y + r2 * sin(radians(a + (b - a) * i / n))) for i in range(n + 1)]


def pathsplit(path):
    for p, q in zip(path, path[1:]):
        if dist(p, q) > 0.0001:
            yield (p, q, dist(p, q), angle(p, q))


def zval(z, x, y):
    return z(x, y) if callable(z) else z


@contextlib.contextmanager
def at(x=0, y=0, a=0, z=0):
    X, Y, A, Z, c, s = F[-1]
    B = A + a
    F.append((X + x * c - y * s, Y + x * s + y * c, B, Z + z, *ang(B)))
    try:
        yield
    finally:
        F.pop()


class Builder:

    def __init__(self, group, name, proto=False, bevel=0):
        self.name = name
        self.group = group
        self.proto = proto
        self.bevel = bevel
        self.v = array('f')
        self.idx = array('I')
        self.starts = array('I')
        self.mats = array('H')
        self.slots = {}
        self.sm = array('B')

    def vertices(self, points):
        k = len(self.v) // 3
        X, Y, A, Z, c, s = F[-1]
        vv = self.v.extend
        if abs(A) < 1e-07 and X == Y == Z == 0:
            for q in points:
                vv(q)
        else:
            for x, y, z in points:
                vv((X + c * x - s * y, Y + s * x + c * y, Z + z))
        return k

    def face(self, idx, m, sm=0):
        self.starts.append(len(self.idx))
        self.idx.extend(idx)
        self.mats.append(self.slots.setdefault(m, len(self.slots)))
        self.sm.append(int(sm))

    def geom(self, points, faces, m, sm=0):
        k = self.vertices(points)
        if isinstance(m, (tuple, list)):
            for i, q in enumerate(faces):
                self.face([k + t for t in q], m[i], sm)
        else:
            for q in faces:
                self.face([k + t for t in q], m, sm)


@contextlib.contextmanager
def part(group, name, proto=False, bevel=0):
    b = Builder(group, name, proto, bevel)
    B.append(b)
    try:
        yield b
    finally:
        B.pop()
        if len(b.v) > 0:
            MESH.append(b)


def quad(m, *vs, sm=False):
    k = B[-1].vertices(vs)
    B[-1].face(range(k, k + len(vs)), m, sm)


def surf(m, points, z):
    quad(m, *[(x, y, zval(z, x, y)) for x, y in points])


def block(m, x, y, z, w, d, h, a=0):
    if w <= 0 or d <= 0 or h <= 0:
        return
    if a:
        c, s = ang(a)
        u, v = (c * w / 2, s * w / 2)
        l, r = (-s * d / 2, c * d / 2)
        q = [(x - u - l, y - v - r), (x + u - l, y + v - r), (x + u + l, y + v + r), (x - u + l, y - v + r)]
    else:
        x1 = x - w * 0.5
        x2 = x + w * 0.5
        y1 = y - d * 0.5
        y2 = y + d * 0.5
        q = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    B[-1].geom([(a, b, t) for t in (z, z + h) for a, b in q], ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)), m)


def beam(m, p, q, z, w, h, extra=0):
    block(m, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z, dist(p, q) + extra, w, h, angle(p, q))


def post(m, x, y, z, r, h, n=12, top=None, sm=True):
    if top is None:
        top = r
    xy = [(cos(i * 2 * pi / n), sin(i * 2 * pi / n)) for i in range(n)]
    b = B[-1]
    k = b.vertices([(x + a * u, y + a * v, t) for a, t in ((r, z), (top, z + h)) for u, v in xy])
    for i in range(n):
        j = (i + 1) % n
        b.face((k + i, k + j, k + n + j, k + n + i), m, sm)
    b.face(range(k + n - 1, k - 1, -1), m)
    if top:
        b.face(range(k + n, k + 2 * n), m)


def rod(m, p, q, r, n=8, top=None, sm=True, ends=True):
    if top is None:
        top = r
    x, y, z = p
    u, v, t = q
    dx = u - x
    dy = v - y
    dz = t - z
    l = hypot(dx, dy)
    ll = hypot(l, dz)
    if ll < 1e-05:
        return
    a, b = (1, 0) if l < 1e-07 else (dx / l, dy / l)
    loop = []
    for i in range(n):
        co = cos(2 * pi * i / n)
        si = sin(2 * pi * i / n)
        loop.append((-b * co - a * dz / ll * si, a * co - b * dz / ll * si, l / ll * si))
    bb = B[-1]
    k = bb.vertices([(aa + xx * s, ab + yy * s, ac + zz * s) for (aa, ab, ac), s in ((p, r), (q, top)) for xx, yy, zz in loop])
    for i in range(n):
        j = (i + 1) % n
        bb.face((k + i, k + j, k + n + j, k + n + i), m, sm)
    if ends:
        bb.face(range(k + n - 1, k - 1, -1), m)
        if top > 0:
            bb.face(range(k + n, k + 2 * n), m)


def pipe(m, points, r, n=7, end=False):
    for a, b in zip(points, points[1:]):
        rod(m, a, b, r, n, ends=end)


def fence(m, path, z, h, pitch=1.7, r=0.035, rails=(0.1, 1.0), rail=0.035):
    for a, b, l, d in pathsplit(path):
        za = zval(z, *a)
        zb = zval(z, *b)
        for t in rails:
            rod(m, (*a, za + t * h), (*b, zb + t * h), rail, 6)
        n = ceil(l / pitch)
        for i in range(n):
            x, y = blend(a, b, i / n)
            post(m, x, y, lerp(za, zb, i / n), r, h, 6)
    post(m, *path[-1], zval(z, *path[-1]), r, h, 6)


def skin(m, grids, sm=False, flip=False):
    b = B[-1]
    n = len(grids[0])
    k = b.vertices((p for ln in grids for p in ln))
    assert all((len(x) == n for x in grids))
    for i in range(len(grids) - 1):
        for j in range(n - 1):
            v = k + i * n + j
            idx = (v, v + 1, v + n + 1, v + n)
            b.face(idx[::-1] if flip else idx, m[i] if isinstance(m, (list, tuple)) else m, sm)


def decal(m, x, y, z, w, d, a=0):
    surf(m, coords(x, y, a, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]), z)
