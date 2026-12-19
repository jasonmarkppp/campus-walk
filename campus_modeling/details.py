# SPDX-License-Identifier: GPL-3.0-only
"""Parametric details for small buildings and outdoor sports courts."""
import random
from math import hypot
from geometry import (ang, angle, arc, at, beam, block, decal, dist, fence,
                      pathsplit, pipe, post, quad, rod, skin, zval)

R = random.Random(67)
RR = random.Random(39)


def flat(m, x, y, z, w, h):
    quad(m, (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h))


def pane(x, y, z, w, h, n=0, detail=0, tint=None):
    n = n or max(2, round(w / 0.82))
    tone = tint or RR.choice(['Window', 'Window', 'Window1', 'Glass', 'Window3', 'Window2'])
    flat('Mullion', x, y - 0.014, z, w, h)
    step = (w - 0.07) / n
    for i in range(n):
        xc = x + (i - (n - 1) * 0.5) * step
        flat(tone if RR.random() > 0.14 else RR.choice(['GlassSky', 'Window1', 'GlazeLow', 'Window2']), xc, y - 0.023, z + 0.068, step - 0.044, h - 0.14)
        if detail and RR.random() < 0.24:
            flat('Window3', xc - 0.12 * step, y - 0.026, z + 0.08, step * 0.52, h * 0.7)
        if detail and i:
            block('Mullion', xc - 0.5 * step, y - 0.054, z + 0.005, 0.047, 0.068, h - 0.01)
    transom = z + h * 0.74
    if detail:
        for v in (z, transom, z + h - 0.06):
            block('Mullion', x, y - 0.061, v, w, 0.084, 0.064)
        block('StoneEdge', x, y - 0.056, z - 0.088, w + 0.17, 0.22, 0.081)
        block('Sand', x, y - 0.057, z + h, w + 0.16, 0.21, 0.083)
    else:
        flat('Mullion', x, y - 0.034, transom, w, 0.054)
        flat('Stone', x, y - 0.032, z - 0.074, w + 0.12, 0.07)


def hip(x, y, z, w, d, h):
    a, b = (w * 0.5 + 0.47, d * 0.5 + 0.47)
    block('StoneEdge', x, y, z - 0.19, w + 0.94, d + 0.94, 0.19)
    with at(x, y, 0 if a >= b else 90, z):
        a, b = (max(a, b), min(a, b))
        q = a - b + 0.06
        for s in (-1, 1):
            quad('TileRoof', (-s * a, -s * b, 0), (s * a, -s * b, 0), (s * q, 0, h), (-s * q, 0, h))
            quad('TileRoof', (s * a, -s * b, 0), (s * a, s * b, 0), (s * q, 0, h))
            for t in (-1, 1):
                rod('Steel', (s * a, t * b, 0), (s * q, 0, h), 0.064, 7)
        rod('TileRoof', (-q, 0, h), (q, 0, h), 0.089)
        for i in range(1, int(2*a/.4)):
            x0 = -a + i*.4
            run = min(b, a-abs(x0))
            for sign in (-1,1):
                rod("Clay", (x0, sign*b, .008),
                    (x0, sign*(b-run), h*run/b+.008), .027, 4, ends=False)
        for i in range(1, int(2*b/.4)):
            y0 = -b + i*.4
            run = b-abs(y0)
            for sign in (-1,1):
                rod("Clay", (sign*a, y0, .008),
                    (sign*(a-run), y0, h*run/b+.008), .027, 4, ends=False)
def curtain(p, q, z, h, bay=1.48, transom=3.7, mat='Window', frames='Mullion', bar=0.092, rows=None, edge=True, fins=0, narrow=False):
    L = dist(p, q)
    n = max(1, round(L / bay))
    dy = L / n
    a = angle(p, q)
    with at(*p, a, z):
        nrow = rows or max(1, round(h / transom))
        dh = h / nrow
        for i in range(n):
            x = dy * i
            tint = R.choice([mat, mat, 'Window1', 'Window', 'Window2', 'Window4', 'GlassSky'] if mat == 'Glass' else [mat, mat, 'Window', 'Window4', 'Window1']) if mat != 'GlazeLow' else R.choice(['GlazeLow', 'Window2', 'Window4'])
            for j in range(nrow):
                t = j * dh
                col = tint if R.random() < 0.62 else R.choice([mat, 'Window', 'Window2', 'Window4', 'Window1'])
                quad(col, (x, 0, t), (x + dy, 0, t), (x + dy, 0, t + dh), (x, 0, t + dh))
        for i in range(0 if edge else 1, n + int(edge)):
            block(frames, dy * i, -0.03, 0, bar, 0.107, h)
            if fins and i % fins == 0:
                block('LightMetal', dy * i, -0.24, 0, bar * 1.25, 0.52, h)
        for j in range(nrow + 1):
            block(frames, L / 2, -0.045, j * dh - 0.034, L + 0.07, 0.146, bar * 0.92)
            if j < nrow and dh > 2 and (not narrow):
                block(frames, L / 2, -0.04, (j + 0.72) * dh, L, 0.102, bar * 0.7)


def door(x, y, z, w=3.3, h=2.85, a=0, mat='Alu'):
    with at(x, y, a, z):
        block('GlazeLow', 0, 0, 0, w, 0.105, h)
        for t in [-0.5, 0, 0.5]:
            block(mat, w * t, -0.09, 0, 0.095, 0.12, h)
        for u in [0.05, h - 0.12, h * 0.8]:
            block(mat, 0, -0.119, u, w + 0.09, 0.125, 0.115)
        for v in (-0.17, 0.17):
            post('Alu', v, -0.209, 0.83, 0.026, 0.84, 8)


def rooftop(x, y, z, w=7, d=5, h=3.05, a=0, mat='Quartz'):
    with at(x, y, a, z):
        block(mat, 0, 0, 0, w, d, h)
        block('RoofLight', 0, 0, h, w + 0.32, d + 0.32, 0.21)
        block('Seam', 0.26, -d / 2 - 0.032, 0.16, 1.58, 0.092, 2.2)
        for i in range(5):
            block('DarkMetal', -w * 0.3, -d / 2 - 0.084, h - 1.34 + i * 0.14, w * 0.27, 0.11, 0.092)
        for s in [-1, 1]:
            for j in range(3):
                block('Seam', s * (w / 2 + 0.022), 0, h - 1.6 + j * 0.19, 0.057, d * 0.64, 0.12)
def bays(n, L, c=0):
    return [(i + 0.5 - n / 2) * L / n + c for i in range(n)]


def dirsides(w, d):
    return ((0, -d / 2, 0, w), (w / 2, 0, 90, d), (0, d / 2, 180, w), (-w / 2, 0, -90, d))


def window(x, y, z, w, h, bars=3, glass='Window1', frame='Eaves', sill=True):
    with at(x, y, 0, z):
        block('Mullion', 0, -0.032, 0, w, 0.07, h)
        flat(glass, 0, -0.069, 0.034, w - 0.07, h - 0.068)
        for i in range(bars + 1):
            block(frame, w * (i / bars - 0.5), -0.078, 0, 0.047, 0.051, h)
        if h > 0.85:
            block(frame, 0, -0.094, h * 0.73, w, 0.05, 0.039)
        if sill:
            block('StoneEdge', 0, -0.052, -0.068, w + 0.14, 0.25, 0.078)


def lobby(x, y, z, w, h, bays_=5, gl='Glass'):
    with at(x, y, 0, z):
        block('Shade', 0, 0, 0, w, 0.15, h)
        for i, u in enumerate(bays(bays_, w)):
            width = w / bays_
            window(u, -0.066, 0.05, width - 0.089, h - 0.09, 2, gl, 'Alu', False)
            if abs(u) < width * 0.6:
                for v in [-0.105, 0.105]:
                    post('Silver', u + v, -0.26, 0.82, 0.029, 0.91, 7)
                block('RedBanner', u, -0.162, 1.29, width - 0.17, 0.022, 0.059)

def stripe(m, pts, z, w=0.1):
    """Generate a continuous line marking, with a miter limit at sharp turns."""
    if len(pts) < 2:
        return
    normals = []
    for (x, y), (u, v) in zip(pts, pts[1:]):
        length = max(1e-7, hypot(u - x, v - y))
        normals.append(((y - v) / length, (u - x) / length))
    rows = []
    for i, (x, y) in enumerate(pts):
        a, b = normals[max(i - 1, 0)], normals[min(i, len(normals) - 1)]
        nx, ny = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        scale = w * 0.5 / max(nx * nx + ny * ny, 0.4)
        dx, dy = nx * scale, ny * scale
        rows.append([(x-dx, y-dy, zval(z, x-dx, y-dy)), (x+dx, y+dy, zval(z, x+dx, y+dy))])
    skin(m, rows)


def marks(m, x1, y1, x2, y2, z, w=0.106):
    stripe(m, [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], z, w)


def hoop(side, base=0):
    with at(0, 0, 0 if side == 1 else 180, base):
        block('Wire', 0, 15.42, 0, 1.4, 1.47, 0.39)
        rod('Wire', (0, 15.45, 0.15), (0, 15.14, 2.62), 0.117, 8)
        rod('Wire', (0, 15.14, 2.58), (0, 12.84, 3.49), 0.104, 8)
        for s in [-1, 1]:
            rod('Wire', (0, 15.16, 2.08), (s * 0.61, 12.86, 3.1), 0.06)
        block('Net', 0, 12.85, 2.93, 1.82, 0.09, 1.06)
        block('GlassSky', 0, 12.79, 2.97, 1.71, 0.037, 0.99)
        pipe('Safety', [(x, 12.75, z) for x, z in [(-0.295, 3.06), (0.295, 3.06), (0.295, 3.5), (-0.295, 3.5), (-0.295, 3.06)]], 0.023, 5)
        pipe('Safety', [(x, y, 3.05) for x, y in arc(0, 12.41, 0.233, n=16)], 0.021, 5)
        for t in range(8):
            co, si = ang(t * 45)
            rod('Net', (0.225 * co, 12.41 + 0.225 * si, 3.05), (0.11 * co, 12.41 + 0.11 * si, 2.58), 0.009, 4)


def basketball(x, y, a, z, palette=0, tiny=False):
    with at(x, y, a, z):
        pal = [('Cyan', 'CourtSea', 'CourtDark', 'StadiumRed'), ('CourtMint', 'CourtPink', 'CourtYellow', 'CourtBlue'), ('CourtGreen', 'CourtMint', 'CourtSea', 'CourtDark')][palette]
        decal(pal[0], 0, 0, 0, 17.3, 32.02)
        marks('CourtWhite', -7.5, -14, 7.5, 14, 0.048, 0.082)
        stripe('CourtWhite', [(-7.5, 0), (7.5, 0)], 0.05, 0.082)
        stripe('CourtWhite', arc(0, 0, 1.8, n=29), 0.05, 0.083)
        for sign in [-1, 1]:
            with at(0, 0, 0 if sign == 1 else 180):
                decal(pal[3], 0, 11.12, 0.033, 4.88, 5.74)
                marks('CourtWhite', -2.45, 8.2, 2.45, 14, 0.048, 0.082)
                stripe('CourtWhite', arc(0, 8.2, 1.8, n=28), 0.05, 0.083)
                stripe('CourtWhite', [(-6.64, 14), (-6.64, 11.1)] + arc(0, 12.42, 6.75, 191.2, 348.8, 28)[1:-1] + [(6.64, 11.1), (6.64, 14)], 0.054, 0.085)
                hoop(1, 0.057)


def tennis(x, y, z, a=0):
    with at(x, y, a, z):
        decal('CourtGreen', 0, 0, 0, 17.14, 32)
        decal('CourtBlue', 0, 0, 0.012, 10.97, 23.77)
        marks('CourtWhite', -5.485, -11.885, 5.485, 11.885, 0.029, 0.073)
        marks('CourtWhite', -4.115, -11.885, 4.115, 11.885, 0.029, 0.073)
        marks('CourtWhite', -4.114, -6.405, 4.114, 6.405, 0.03, 0.075)
        stripe('CourtWhite', [(0, -6.41), (0, 6.41)], 0.029, 0.075)
        for x in [-6.25, 6.25]:
            post('Wire', x, 0, 0, 0.052, 1.1)
        beam('Net', (-6.25, 0), (6.25, 0), 1.01, 0.034, 0.075)
        for k in range(8):
            beam('Wire', (-6.25, 0), (6.25, 0), k * 0.127, 0.012, 0.016)


def courtfence(points, h=4.08):
    fence('Wire', points, 0.04, h, 3.44, 0.061, (0.05, 0.44, 0.99), 0.041)
    for p, q, l, a in pathsplit(points):
        with at(*p, a):
            n = int(l / 1.24)
            for u in range(n - 1):
                xx = u * 1.23
                rod('Wire', (xx, 0, 0.26), (xx + 1.23, 0, h - 0.12), 0.012, 4, ends=False)
                rod('Wire', (xx, 0, h - 0.12), (xx + 1.23, 0, 0.26), 0.012, 4, ends=False)
