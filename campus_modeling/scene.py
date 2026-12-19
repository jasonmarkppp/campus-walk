# SPDX-License-Identifier: GPL-3.0-only
"""A fictional campus. Lengths are in metres and all placement angles are in degrees."""
from random import Random
from geometry import at, part, post, block, pipe, beam, rod, ang, arc, quad
from details import basketball, courtfence, curtain, door, pane, hip, lobby, bays, dirsides


def arch(x, y, z, rx, rz, width=.22, depth=.32):
    """Build an elliptical band in the XZ plane."""
    points = arc(x, z, rx, 0, 180, n=16, ry=rz)
    outer = arc(x, z, rx+width, 0, 180, n=16, ry=rz+width)
    for i in range(16):
        u, v, a, b = points[i], points[i+1], outer[i], outer[i+1]
        for side in (-1, 1):
            f = [(t, y+side*depth/2, h) for t,h in (u, a, b, v)]
            quad("StoneEdge", *(f if side < 0 else reversed(f)))
        for p,q in ((u,v),(b,a)):
            quad("Sand", (p[0],y-depth/2,p[1]), (q[0],y-depth/2,q[1]),
                 (q[0],y+depth/2,q[1]), (p[0],y+depth/2,p[1]))


def clock():
    """Build an analogue dial on a wall facing local -Y."""
    for radius, depth, paint in [(1.44, .11, "Bronze"), (1.29, .14, "Ivory")]:
        rod(paint, (0, 0, 0), (0, -depth, 0), radius, 48)
    for i in range(12):
        x, z = ang(i * 30)
        rod("Slate", (.98*x, -.17, .98*z), (1.16*x, -.17, 1.16*z), .038)
    for a, length in [(32, .92), (145, .63)]:
        x, z = ang(a)
        rod("Slate", (0, -.21, 0), (length*x, -.21, length*z), .064)
    rod("Bronze", (0, -.16, 0), (0, -.3, 0), .112)


def teaching_hall(floors=3):
    """Two symmetrical lecture wings flank a four-sided clock tower."""
    height = 4 * floors + .55
    with part("Academic", "Lecture wings"), at(0, 19):
        for side in (-1, 1):
            with at(12.25 * side, 0):
                block("Ivory", 0, 0, .24, 17.5, 13.85, height-.24)
                block("Stone", 0, 0, .005, 17.9, 14, .52)
                for x, y, a, length in dirsides(17.5, 13.85):
                    with at(x, y, a):
                        count = round(length / 3.45)
                        for k in range(floors):
                            z = k*4+.58
                            block("Sand", 0, -.15, z, length+.18, .33, .24)
                            for u in bays(count, length):
                                pane(u, -.03, z+.83, length/count-.85, 2.35, 3)
                                block("StoneEdge", u, -.28, z+3.22, length/count-.4, .6, .115)
                        for i in range(count+1):
                            u = length * (i/count - .5)
                            block("Brick", u, -.1, .45, .45, .43, height-.45)
                            block("StoneEdge", u, -.17, height-.42, .68, .6, .35)
                hip(0, 0, height+.14, 17.92, 14.22, 2.44)
                for x in bays(5, 17.5):
                    arch(x, -7.4, 2.65, 1.51, 1.05, .24, .43)
                for j in range(6):
                    post("StoneEdge", (j-2.5)*3.5, -7.4, .28, .237, 2.42, 10)
    with part("Academic", "Clock tower"), at(0, 19):
        block("Sand", 0, 0, .04, 7.44, 14.52, height+.11)
        block("Ivory", 0, -3.75, height, 7.6, 7.24, 5.4)
        for s in (-1, 1):
            with at(0, 0, 0 if s==1 else 180):
                lobby(0, -7.31, .49, 5.75, 3.04, 5)
                curtain((-2.65, -7.32), (2.65, -7.32), 4.51, height-5.1, 1.07)
                for x in (-3.13, 3.13):
                    block("Ivory", x, -7.47, .41, .61, .68, height-.3)
                    block("Stone", x, -7.54, .34, .81, .79, .67)
                block("Bronze", 0, -8.33, 3.73, 7.54, 2.5, .27)
                block("Ivory", 0, -8.33, 4.0, 7.56, 2.53, .25)
                for i in range(3):
                    block("Paving", 0, -8.24+.3*i, .02+i*.15, 8.8-.4*i, 2.5-.57*i, .15)
        with at(0, -3.75):
            block("TileRoof", 0, 0, height+.21, 8.27, 7.99, .39)
            for x, y, a, side in dirsides(7.6, 7.24):
                with at(x, y, a, height+2.86):
                    clock()
                    for dx in (-1, 1):
                        block("Brick", dx*(side/2-.34), -.1, -2.35, .55, .34, 4.92)
            hip(0, 0, height+5.52, 8.12, 7.75, 2.47)
            post("Bronze", 0, 0, height+7.97, .11, 1.32, 12, .02)
        block("Roof", 0, 3.67, height+.13, 7.8, 7.5, .24)


def reading_room():
    """Stack two glass reading rooms over an open arcade."""
    with part("Library", "Reading room"), at(-30, 2, 90):
        block("Stone", 0, 0, .01, 28.1, 11.95, .26)
        block("Slate", 0, .7, .22, 25.28, 9.39, 11.54)
        for x, y, a, length in dirsides(25.5, 9.6):
            with at(x, y+.7, a):
                curtain((-length/2, 0), (length/2, 0), .23, 11.49, 1.56, 4, mat="Glass", rows=3)
        for level in range(1, 4):
            block("Ivory", 0, 0, level*3.84, 28.4, 12.36, .53)
            block("Bronze", 0, 0, level*3.84+.04, 28.45, 12.4, .087)
        for x in bays(29, 28):
            block("Timber", x, -5.53, 4.22, .164, 1.14, 7.49, 18)
        for x in bays(6, 27):
            post("Ivory", x, -5.6, .16, .22, 3.78)
        door(0, -4.27, .3, 4.1, 3.19)
        block("Paving", 0, -6.15, .023, 7.2, 1.2, .14)
        block("Roof", 0, 0, 12.02, 27.44, 11.44, .18)
        hip(0, 0, 12.36, 27.1, 11.17, 2.67)
        block("Timber", 0, -6.85, 3.09, 8.2, 2.96, .3)
        for x in (-3.72, 3.72):
            block("Bronze", x, -7.95, .08, .15, .15, 3.04)


def water_garden():
    with part("Garden", "Plaza fountain"):
        post("Stone", 0, 0, .04, 4.5, .38, 56)
        post("StoneEdge", 0, 0, .42, 4.56, .19, 56)
        post("Water", 0, 0, .61, 4.04, .016, 56)
        post("Bronze", 0, 0, .63, .78, 1.06, 24, .37)
        post("Bronze", 0, 0, 1.69, .37, .47, 24, 1.17)
        post("Water", 0, 0, 2.16, 1.08, .03, 24)
        for i in range(10):
            with at(a=i*36):
                pipe("Spray", [(1.0+t*2.25, 0, 2.18+t*1.64-t*t*3.2)
                               for t in (j/8 for j in range(9))], .038, 5)
        for r in (5.3, 7.4):
            pipe("Sand", [(x,y,.047) for x,y in arc(0,0,r,n=52)], .048, 5)
    with part("Garden", "Garden pavilion"), at(-22, -20):
        block("Paving", 0, 0, .012, 8.77, 7.4, .19)
        block("Timber", 0, 0, .2, 8.04, 6.6, .13)
        for s in (-1, 1):
            for i in (-1, 1):
                post("Stone", s*3.43, i*2.74, .33, .38, .42)
                post("Brick", s*3.43, i*2.74, .74, .21, 3.08)
                block("Timber", s*3.43, i*2.74, 3.44, .84, .8, .35)
            block("Timber", 0, s*2.74, 3.72, 8.62, .4, .38)
            block("Timber", s*3.43, 0, 3.72, .4, 7.34, .38)
            block("Timber", 0, s*2.74, .75, 6.13, .58, .19)
            for i in (-2, 0, 2):
                block("Slate", i, s*2.74, .33, .19, .51, .42)
        hip(0, 0, 4.22, 8.93, 7.84, 2.66)


def gate():
    with part("Garden", "South gate"), at(0, -30):
        for s in (-1, 1):
            for x in (5.38, 11.53):
                block("Stone", x*s, 0, .04, 1.54, 1.73, .88)
                block("Brick", x*s, 0, .92, 1.27, 1.43, 4.21)
                block("StoneEdge", x*s, 0, 5.11, 1.66, 1.83, .41)
            hip(s*8.48, 0, 5.5, 7.47, 2.21, .86)
            block("Bronze", s*5.38, -.79, 1.8, .48, .16, 2.41)
        block("Ivory", 0, 0, 5.23, 12.29, 1.6, 1.03)
        hip(0, 0, 6.41, 12.6, 2.66, 1.1)
        arch(0, 0, 3.1, 4.85, 2.19, .59, 1.48)
        for sign in (-1, 1):
            arch(sign*8.48, 0, 3.07, 2.48, 1.84, .40, 1.18)
            block("Sand", sign*27.35, 0, .01, 30.5, .62, 1.64)
            block("StoneEdge", sign*27.35, 0, 1.65, 30.5, .81, .22)
            for dx in (16, 22, 28, 34, 40):
                block("Ivory", sign*dx, 0, .01, 1.21, 1.13, 2.29)
                block("StoneEdge", sign*dx, 0, 2.3, 1.42, 1.34, .18)


def site():
    with part("Ground", "Campus paths"):
        block("Lawn", 0, 0, -.84, 96, 76, .84)
        block("Stone", 0, 0, -1.18, 94.9, 74.9, .43)
        block("Paving", 0, -12.9, 0, 8.8, 50.12, .025)
        block("Paving", -2.7, 1, 0, 43.2, 6.54, .021)
        block("Paving", 0, 9.8, 0, 45, 4.84, .029)
        block("Paving", -14, -20, 0, 25.1, 3.62, .016)
        post("Paving", 0, 0, .024, 8.16, .018, 48)
        for side in (-1, 1):
            block("Sand", side*4.16, -22.93, .026, .23, 30.01, .009)
            block("StoneEdge", side*4.5, -22.93, .01, .12, 30.01, .08)
        for i in range(14):
            block("Sand", 0, -36+2.1*i, .025, 8.26, .031, .006)
        for i in (-1, 1):
            block("Sand", 0, i*36.5, 0, 95.2, 1.7, .018)
            block("Sand", i*46.5, 0, 0, 1.72, 73, .02)
        block("Paving", 14.04, -8.2, 0, 7.28, 14, .017)
    with part("Sports", "Basketball court"), at(26, -3):
        block("CourtDark", 0, 0, .005, 18.45, 33.15, .091)
        basketball(0, 0, 0, .101)
        courtfence([(-9.12, 1.9), (-9.12, 16.43), (9.12, 16.43),
                    (9.12, -16.43), (-9.12, -16.43), (-9.12, -1.9)], 2.67)
    with part("Garden", "Benches and lighting"):
        for side in (-1, 1):
            for i in range(4):
                with at(side*5.75, -26+i*6, 90):
                    post("Slate", 0, 0, .01, .176, .52)
                    post("Slate", 0, 0, .53, .079, 3.39, 10, .056)
                    block("Slate", 0, -.02, 3.86, .46, .46, .13)
                    block("Lamp", 0, -.02, 3.98, .33, .33, .47)
                    block("Bronze", 0, -.02, 4.44, .55, .55, .12)
            for y in (-23, -11):
                with at(side*5.24, y, -side*90):
                    for u in (-.86, .86):
                        block("Slate", u, 0, 0, .096, .61, .49)
                        block("Slate", u, .27, .49, .099, .082, .55)
                    for j in range(4):
                        block("Timber", 0, -.21+j*.14, .49, 2.41, .126, .084)
                    for j in range(3):
                        block("Timber", 0, .226, .66+j*.143, 2.41, .067, .114)
            for i in range(4):
                block("Hedge", side*7.8, -26+i*5.45, 0, 1.47, 4.48, .64)


def plantings():
    """Return linked-mesh placements as kind, x, y, angle, scale."""
    rng = Random(304)
    for sign in (-1, 1):
        for i in range(12):
            yield ("shadefar", sign*42.4, i*5.5-30, rng.uniform(0, 360), rng.uniform(.79, 1.18))
        for i in range(7):
            yield ("shade", sign*(3+i*5.96), 32.8, rng.uniform(0, 360), rng.uniform(.75, 1.05))
        for i in range(4):
            yield ("palm", sign*8.25, -26+i*5.45, rng.uniform(0, 360), rng.uniform(.8, 1.14))
        for i in range(5):
            yield ("bush", sign*(10.5+i*1.95), 6.18, rng.uniform(0, 360), .91)
    for x,y in [(-33,-26), (-16,-26), (-13,-9), (27,20), (33,18), (19,-25), (32,-27), (-23,22)]:
        yield ("flower", x, y, rng.uniform(0, 360), rng.uniform(.68,.92))
    for sign in (-1, 1):
        for i in range(7):
            yield ("shadefar", sign*(14.93+4.3*i), -33.68, rng.uniform(0,360), .83)
        for i in range(7):
            yield ("bush", sign*(13.46+4.54*i), -31.58, rng.uniform(0,360), 1.48)
    for i in range(4):
        yield ("palm", 38.05, -19+i*10.1, i*57, 1.07)
    for i in range(9):
        yield ("agave", -19+1.12*i, -16.4, rng.uniform(0,360), .88)


def build():
    site()
    teaching_hall()
    reading_room()
    water_garden()
    gate()
