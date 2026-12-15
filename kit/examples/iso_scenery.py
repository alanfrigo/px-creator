"""Park storefronts, gate, gardens, furniture and visitors. Run directly for a 3x contact sheet."""
from __future__ import annotations

import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from PIL import Image

from pxkit.iso import Box, Convex, Cylinder, Ellipsoid, Model, TILE, flat, gable, glow, h, pyramid, scheme, sheet
from pxkit.preview import upscale


# The roof, cornice and window frames share red; signs and merchandise keep their colours.
ROOFS = {"burger": "red", "drinks": "teal", "ice_cream": "pink", "balloons": "blue",
         "souvenir": "purple", "info": "yellow", "first_aid": "teal", "cash": "blue"}
SHIRTS = ("red", "blue", "yellow", "pink", "teal", "purple")


def _wall(p, n, s):
    x, y, z = p
    along = x if n[1] else y
    if z < 2 or 18 < z or min(along, 32 - along) < 6:
        return "red", s + (z < 2)
    if n[0] == 1 and 8 < y < 24 and 8 < z < 18:
        return "wood", 6
    if n[1] and 9 < x < 23 and 9 < z < 17:
        return ("cream", s - 1) if 15 < x < 17 else ("wood", 5 if z < 15 else 6)
    if n[0] == -1 and 11 < y < 21 and z < 15:
        return ("cream", 2) if 18 < y < 20 and 6 < z < 8 else ("wood", 4 + (z < 2))
    if 4 <= z < 6:
        return "red", s - 1
    return "cream", s - 1


def _valance(p, n, s):
    along = p[0] if n[1] else p[1]
    if not n[2] and p[2] < 20 and along % 4 < 1:
        return None
    return ("red" if int(along // 4) % 2 else "cream"), s - 1


def _cone():
    # Inverted eight-sided waffle cone, radius 1 at z=25 and 7 at the rim.
    planes = [(0, 0, -1, -25), (0, 0, 1, 39)]
    for i in range(8):
        a = i * math.pi / 4
        x, y = math.cos(a), math.sin(a)
        planes.append((x, y, -6 / 14, (x + y) * 16 + 1 - 25 * 6 / 14))

    def waffle(p, n, s):
        u = math.atan2(p[0] - 16, p[1] - 16) * 6
        return "wood", 2 + (s >= 4) + (min((u + p[2]) % 5, (u - p[2]) % 5) < 1)

    return Convex(planes, (8, 8, 25, 24, 24, 39), waffle)


def _bouquet(z):
    parts = [Cylinder(16, 16, 1, z, z + 13, flat("wood"))]
    for x, y, height, colour in ((11, 16, 12, "yellow"), (20, 19, 13, "pink"), (17, 12, 17, "teal")):
        def vinyl(p, n, s, colour=colour):
            return ("cream", 1) if s == 1 and .09 < n[2] < .15 else (colour, 2)

        parts += [Cylinder(x, y, .65, z + 6, z + height, glow("wood", 3)),
                  Box(min(x, 16) - .5, min(y, 16) - .5, z + 6, max(x, 16) + .5, max(y, 16) + .5, z + 7,
                      flat("wood")),
                  Ellipsoid(x, y, z + height, 4.3, 4.3, 5.6, vinyl)]
    return parts


def _compass(p, n, s):
    x, y = abs(p[0] - 16), abs(p[1] - 16)
    if not n[2] or x*x + y*y > 73:
        return "wood", s
    if max(x, y) + 3 * min(x, y) < 8:
        return "blue", 4 if x > y else 2
    return "cream", 1


def _case(p, n, s):
    if n[0] and max(abs(p[1] - 16), abs(p[2] - 36)) < 5 and min(abs(p[1] - 16), abs(p[2] - 36)) < 1.6:
        return "snow", 1
    return "teal", s


def _cash_point():
    def screen(p, n, s):
        _, y, z = p
        if n[0] and 10 < y < 22:
            if 14 < z < 22:
                return "teal", 1 if 15 < z < 17 or 12 < y < 14 else 4
            if 8 < z < 10:
                return "iron", 6
        return "iron", s

    return Model(TILE, TILE, 42, [
        Box(8, 6, 0, 22, 26, 26, flat("red")), Box(21, 8, 3, 23, 24, 24, screen),
        Box(22, 10, 10, 27, 22, 12, flat("iron", -1)), Box(22, 12, 8, 26, 20, 9, flat("teal", -1)),
        Box(6, 4, 24, 28, 28, 27, flat("red", -1)), Box(7, 5, 27, 27, 27, 28, flat("iron")),
        *[Cylinder(x, y, 6, 28 + 3*i, 31 + 3*i, flat("yellow", i % 2))
          for x, y, count in ((13, 12, 4), (20, 20, 2)) for i in range(count)],
        Cylinder(13, 12, 3.6, 40, 41, flat("yellow", 1)),
    ])


def shop(kind):
    """Service counter faces +x; the rear has a staff door."""
    if kind == "cash":
        return _cash_point()
    parts = [Box(4, 4, 0, 28, 28, 21, _wall), Box(2, 2, 19, 30, 30, 23, _valance)]
    if kind == "first_aid":
        parts += [Box(27, 8, 0, 29, 24, 18, flat("wood", 1)),
                  *[Box(29, y, 1, 30, y + 6, 17, flat("cream")) for y in (9, 17)],
                  gable(1, 1, 31, 31, 23, 31, flat("red")), Box(12, 7, 29, 20, 25, 43, _case),
                  Box(14, 11, 43, 18, 21, 45, flat("wood", 1)),
                  *[Box(15, y, 45, 17, y + 2, 48, flat("wood", 1)) for y in (12, 18)],
                  Box(15, 12, 48, 17, 20, 49, flat("wood", 1))]
    else:
        parts += [Box(27, 6, 7, 32, 26, 9, flat("wood", -1)),
                  Box(28, 7, 9, 31, 11, 12, flat("red")), Box(1, 1, 23, 31, 31, 26, flat("red"))]
        if kind == "burger":
            def bun(p, n, s):
                if p[2] > 40 and h(p[0] // 1.5, p[1] // 1.5, 3) < 12:
                    return "cream", 1
                return "wood", max(1, s - 1)

            parts += [Cylinder(16, 16, 10, 26, 30, flat("wood", -1)), Cylinder(16, 16, 11, 30, 34, glow("wood", 5)),
                      Box(8, 8, 34, 24, 24, 36, flat("cream")), Cylinder(16, 16, 11.5, 36, 38, glow("foliage", 3)),
                      Ellipsoid(16, 16, 38, 11, 11, 7, bun)]
        elif kind == "drinks":
            parts += [Cylinder(16, 16, 6, 26, 33, flat("blue")), Cylinder(16, 16, 7, 33, 37, flat("cream", -1)),
                      Cylinder(16, 16, 8, 37, 44, flat("blue")), Cylinder(16, 16, 9, 44, 46, flat("cream", -1)),
                      Cylinder(16, 16, 7, 46, 47, flat("cream")), Cylinder(16, 16, 1.4, 47, 56, flat("blue")),
                      Box(15, 15, 54, 17, 23, 56, flat("blue"))]
        elif kind == "ice_cream":
            parts += [_cone(), Ellipsoid(16, 16, 40, 8, 8, 6.5, flat("pink")),
                      Ellipsoid(15, 16, 47, 5.5, 5.5, 5, flat("cream", -1)),
                      Ellipsoid(15, 16, 52, 2.3, 2.3, 2.3, flat("pink", 1))]
        elif kind == "balloons":
            parts += _bouquet(26)
        elif kind == "souvenir":
            parts += [Box(8, 8, 26, 24, 24, 39, flat("teal")), Box(7, 7, 37, 25, 25, 40, flat("teal", -1)),
                      Box(6.9, 14, 26, 25.1, 18, 41, flat("cream")), Box(14, 6.9, 26, 18, 25.1, 41, flat("cream"))]
            for y in (12, 20):
                parts += [Ellipsoid(16, y, 43, 2.8, 4.5, 3.5, flat("cream")),
                          Ellipsoid(18, y, 43, 1, 2, 1.6, glow("wood", 4))]
        elif kind == "info":
            parts += [pyramid(16, 16, 15, 26, 33, 4, flat("red")), Cylinder(16, 16, 3, 31, 36, flat("wood")),
                      Cylinder(16, 16, 10, 36, 39, _compass), Cylinder(16, 16, 1, 39, 49, flat("wood")),
                      Box(15, 16, 43, 17, 25, 49, flat("blue")),
                      *[Box(28, y, 9, 30, y + 2, 13, flat("blue")) for y in (18, 21, 24)]]
        else:
            raise ValueError(kind)
    return Model(TILE, TILE, 56, parts)


def entrance(f):
    """Clear middle path along y under a stepped arch with a diamond mosaic."""
    def arch(p, n, s):
        if n[1] and abs(p[0] % 10 - 5) + abs(p[2] - 38) < 4:
            return "yellow", 2
        return "teal", s + (p[2] < 34)

    parts = [Box(22, 13, 34, 74, 19, 42, arch), Box(21, 12, 42, 75, 20, 44, flat("cream")),
             Ellipsoid(48, 16, 40, 6, 5, 6, flat("yellow"))]
    for side, x in enumerate((16, 80)):
        parts += [Box(x - 12, 5, 0, x + 12, 27, 20, flat("cream")),
                  Box(x - 13, 4, 0, x + 13, 28, 3, flat("teal")),
                  Box(x - 15, 1, 19, x + 15, 31, 22, flat("teal")),
                  pyramid(x, 16, 15, 22, 35, 4, flat("teal")),
                  Cylinder(x, 16, 1, 34, 54, flat("teal", 1)), Ellipsoid(x, 16, 54, 1.6, 1.6, 1.6, flat("yellow"))]
        for sign in (-1, 1):
            parts.append(Box(x + sign*12 - 1, 10, 8, x + sign*12 + 1, 22, 16, flat("teal")))
        for y in (4, 26):
            parts += [Box(x - 8, y, 9, x + 8, y + 2, 18, glow("teal", 6)),
                      Box(x - 9, y - 2, 8, x + 9, y + 4, 10, flat("cream", -1)),
                      Box(x - 1, y - 1, 10, x + 1, y + 3, 18, flat("cream"))]
        for i in range(5):
            left = 23 + i * 3 if not side else 70 - i * 3
            parts.append(Box(left, 13, 20 + (0, 5, 9, 12, 14)[i], left + 3, 19, 35, flat("teal")))
        for i in range(6):
            wave = (0, 1, 0, -1)[(i - f + side) % 4]
            y = 16 + wave
            z = 45 + wave - i // 4
            parts.append(Box(x + i*2, y - 1, z, x + i*2 + 2, y + 1, z + 7,
                             flat("yellow" if i == 2 else "red", -1)))
    return Model(3 * TILE, TILE, 56, parts)


# Gardens and path furniture

def fountain(size, f):
    """Four streams on the low bowl, a second cascade on the double-width basin."""
    c = size * TILE // 2
    radius = c - 1

    def water(p, n, s):
        r = math.hypot(p[0] - c, p[1] - c)
        return "lake", 1 if (r - f) % 4 < .7 else 3 if r < radius - 4 else 4

    def stream(p, n, s):
        return "lake", 1 if (int(p[2]) + 2*f) % 8 < 3 else 2 + (s >= 4)

    parts = [Cylinder(c, c, radius, 0, 5, flat("iron")), Cylinder(c, c, radius - 2, 5, 5.3, water),
             Cylinder(c, c, 4, 5, 8, flat("cream")), Cylinder(c, c, 2.5, 8, 14, flat("iron"))]
    for level in range(size):
        z = 14 + level*13
        bowl = (6 if size == 1 else 13) - level*6
        parts += [Cylinder(c, c, bowl - 2, z - 2, z, flat("iron")), Cylinder(c, c, bowl, z, z + 2, flat("cream")),
                  Cylinder(c, c, bowl - 1, z + 2, z + 2.2, water), Cylinder(c, c, 2, z + 2, z + 15, stream)]
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            for i in range(8):
                t = (i + f % 4 / 4) / 8
                r = bowl - 1 + t * (bowl - 1)
                parts.append(Ellipsoid(c + dx*r, c + dy*r, z + 2 + 9*t - (20 + level)*t*t,
                                       1.2, 1.2, 1.7, stream))
            parts.append(Ellipsoid(c + dx*(bowl*2 - 2), c + dy*(bowl*2 - 2), z - 8 - level,
                                   2.1, 2.1, 1 + f % 2, glow("lake", 1)))
    parts.append(Ellipsoid(c, c, z + 14 + (0, 1, 0, -1)[f % 4], 3.2, 3.2, 3, stream))
    return Model(2*c, 2*c, z + 19, parts)


def _leaves(p, n, s):
    return "foliage", s + (h(p[0] // 2 + 3*(p[2] // 2), p[1] // 2, 8) < 19)


def flowers(colour):
    parts = [Box(2, 2, 0, 30, 30, 3, flat("wood")), Box(4, 4, 3, 28, 28, 4, flat("soil", 2))]
    for x in range(7, 26, 6):
        for y in range(7, 26, 6):
            z = 7 if 10 < x < 22 and 10 < y < 22 else 6
            parts += [Ellipsoid(x, y, z - 2, 3.4, 3.4, 2.3, _leaves),
                      Ellipsoid(x, y, z, 2.2, 2.2, 1.5, flat(colour)),
                      Ellipsoid(x, y, z + 1.5, .85, .85, .7, glow("cream"))]
    return Model(TILE, TILE, 10, parts)


def hedge(kind):
    """Straight runs along x, end joins -x, corner joins -x and +y."""
    parts = [Box(0, 11, 0, 32 if kind == "straight" else 21, 21, 13, _leaves)]
    if kind == "corner":
        parts.append(Box(11, 21, 0, 21, 32, 13, _leaves))
    if kind == "end":
        parts.append(Ellipsoid(16, 16, 15, 5.5, 5.5, 5, _leaves))
    return Model(TILE, TILE, 20, parts, outline=False)


def bin_model():
    return Model(TILE, TILE, 14, [Cylinder(16, 16, 4, 0, 11, flat("teal")),
                                Cylinder(16, 16, 4.6, 10, 12, flat("iron")),
                                Cylinder(16, 16, 3, 12, 12.2, glow("iron", 6)),
                                Cylinder(16, 16, 4.2, 1, 2, flat("iron", 1))])


def bush():
    return Model(TILE, TILE, 16, [Ellipsoid(11, 14, 5, 7, 7, 5, _leaves),
                                 Ellipsoid(20, 19, 6, 7, 8, 6, _leaves),
                                 Ellipsoid(16, 16, 8, 6, 6, 7, _leaves)])


def topiary():
    return Model(TILE, TILE, 48, [Cylinder(16, 16, 6, 0, 5, flat("soil")), Cylinder(16, 16, 7, 4, 6, flat("soil")),
                                 Cylinder(16, 16, 5.5, 6, 6.2, flat("soil", 3)), Cylinder(16, 16, 2, 6, 38, flat("wood")),
                                 Ellipsoid(16, 16, 15, 10, 10, 8, flat("foliage")),
                                 Ellipsoid(16, 16, 30, 8, 8, 6.5, flat("foliage")),
                                 Ellipsoid(16, 16, 42, 5, 5, 5, flat("foliage"))])


def palm():
    def bark(p, n, s):
        return "wood", s + (p[2] % 4 < 1)

    parts = [Cylinder(16, 16, 2.4, 0, 32, bark), Cylinder(16, 16, 3.5, 0, 4, bark)]
    for i in range(8):
        a = i * math.pi / 4
        dx, dy = math.cos(a), math.sin(a)
        for r in (1, 3, 5, 7, 9, 11, 12, 13, 14, 15):
            z = 34 + (7 if i % 2 else 4) - (r - 6)**2 / 8
            width = min(2.8, (18 - r) / 2.5)
            parts.append(Ellipsoid(16 + dx*r, 16 + dy*r, z, width, width, 2, flat("foliage", i % 2)))
        if i % 2:
            parts.append(Ellipsoid(16 + dx*3, 16 + dy*3, 31, 2, 2, 2.5, flat("soil", 1)))
    return Model(TILE, TILE, 45, parts)


def bench():
    parts = [Box(x, 4, 6, x + 2.5, 28, 7.5, flat("wood", -1)) for x in (10, 13, 16)]
    parts += [Box(9, 4, z, 10.5, 28, z + 2, flat("teal")) for z in (9, 12)]
    for y in (5, 25):
        parts += [Box(10, y, 0, 12, y + 2, 14, flat("iron", 1)), Box(17, y, 0, 19, y + 2, 10, flat("iron", 1)),
                  Box(10, y, 10, 19, y + 2, 11, flat("teal"))]
    return Model(TILE, TILE, 15, parts)


def picnic():
    def canopy(p, n, s):
        panel = int((math.atan2(p[0] - 16, p[1] - 16) / math.pi + 1) * 4)
        return ("orange" if panel % 2 else "cream"), s

    parts = [Box(10, 4, 11, 22, 28, 13, flat("wood", -1)), Cylinder(16, 16, 1, 13, 35, flat("iron")),
             pyramid(16, 16, 14, 27, 35, 8, canopy, .5), Ellipsoid(16, 16, 35, 1.6, 1.6, 1.6, flat("orange"))]
    for x in (3, 24):
        parts.append(Box(x, 4, 6, x + 5, 28, 8, flat("wood")))
    for y in (7, 23):
        parts += [Box(5, y, 4, 27, y + 2, 6, flat("iron")),
                  *[Box(x, y, 0, x + 3, y + 2, 11, flat("wood", 1)) for x in (10, 19)]]
    return Model(TILE, TILE, 37, parts)


def statue():
    # Patinated dancer balanced on one foot, reaching for a brass sphere.
    parts = [Box(6, 6, 0, 26, 26, 3, flat("iron")), Box(9, 9, 3, 23, 23, 13, flat("iron")),
             Box(8, 8, 12, 24, 24, 15, flat("iron", -1)), Box(23, 12, 6, 24, 20, 10, flat("yellow")),
             Cylinder(16, 16, 1.7, 15, 25, flat("teal")), Ellipsoid(16, 16, 28, 3, 4, 6, flat("teal")),
             Ellipsoid(16, 16, 37, 3, 3, 3.5, flat("teal")), Ellipsoid(16, 26, 44, 3.5, 3.5, 3.5, flat("yellow"))]
    for i in range(1, 6):
        parts += [Ellipsoid(16, 16 + 2*i, 30 + 2*i, 1.7, 1.8, 2, flat("teal")),
                  Ellipsoid(16, 16 - 2*i, 31 - i, 1.6, 2, 1.7, flat("teal")),
                  Ellipsoid(16 - 2*i, 16, 24 - i, 2, 1.7, 1.6, flat("teal"))]
    return Model(TILE, TILE, 48, parts)


def lantern():
    parts = [Cylinder(16, 16, 3, 0, 3, flat("iron")), Cylinder(16, 16, 2, 2, 9, flat("teal", 1)),
             Cylinder(16, 16, 1.2, 9, 36, flat("iron", 1)), Box(15, 8, 28, 17, 24, 30, flat("iron", 1)),
             Ellipsoid(16, 16, 36, 2, 2, 2, flat("yellow"))]
    for y in (8, 24):
        parts += [Cylinder(16, y, 3, 29, 31, flat("teal")), Ellipsoid(16, y, 34, 3, 3, 4, glow("yellow")),
                  pyramid(16, y, 3.5, 37, 41, 6, flat("teal"))]
    return Model(TILE, TILE, 42, parts)


def balloons():
    return Model(TILE, TILE, 38, [Cylinder(16, 16, 3, 0, 3, flat("wood")),
                                Cylinder(16, 16, 1, 3, 16, flat("wood")), *_bouquet(15)])


# People face +x like iso_park.guest; a seated guest uses the bench's origin unchanged.
POSES = ("sitting", "eating", "balloon", "waving")


def person(pose, f):
    f %= 4
    swing = (0, 1, 0, -1)[f]
    lift = (0, 1, 2, 1)[f]
    seated = pose == "sitting"
    x = 15 if seated else 16
    z = -.5 if seated else .5 * (f % 2)
    uniform = {"handyman": "teal", "mechanic": "blue"}.get(pose, "red")
    cloth = flat(uniform, -1)
    skin = flat("skin", -1)
    pants = flat("tar", 1)
    parts = [Box(x - 1.5, 13, 9 + z, x + 1.5, 19, 17 + z, cloth),
             Ellipsoid(x + .4, 16, 20.3 + z, 2.6, 2.6, 2.9, skin),
             Ellipsoid(x - .5, 16, 21.8 + z, 2.5, 2.7, 1.9, flat("wood", 1) if pose in POSES else pants)]
    for side in (-1, 1):
        y = 16 + 1.5*side
        step = 1.5*swing*side if pose in ("mechanic", "balloon") else 0
        foot = 20 + side*swing if seated else x + step
        if seated:
            parts.append(Box(14, y - 1, 8, foot + 1, y + 1, 10, pants))
        parts += [Box(foot - 1, y - 1, 0, foot + 1, y + 1, 9 + z, pants),
                  Box(foot - 1, y - 1, 0, foot + 2, y + 1, 2, glow("tar", 6))]
        y = 16 + 3.7*side
        if side == 1 and pose == "waving":
            parts += [Ellipsoid(x, 20.5, 16 + z, 1.3, 2.4, 1.6, cloth),
                      Box(x - 1, 21, 16 + z, x + 1, 23, 22 + z, skin),
                      Ellipsoid(x + 2*swing, 22, 22 + z, 1.7, 1.4, 1.7, skin)]
        elif side == 1 and pose in ("balloon", "handyman"):
            parts += [Box(x - 1, 19, 13 + z, x + 1, 21, 17 + z, cloth),
                      Box(x - 1, 20, 13 + z, x + 2, 24, 15 + z, skin)]
        elif side == 1 and pose == "eating":
            parts += [Box(x - 1, y - 1, 13 + z, x + 2, y + 1, 17 + z, cloth),
                      Box(x + 1, y - 1, 13 + z, x + 5, y + 1, 15 + z, skin)]
        else:
            parts += [Box(x - step - 1, y - .9, 12 + z, x - step + 1, y + .9, 16.5 + z, cloth),
                      Ellipsoid(x - step + .5, y, 11 + z, 1.1, 1, 1.7, skin)]
    if pose == "balloon":
        parts += [Box(16, 23, 14, 17, 24, 33 + lift, glow("tar", 1)),
                  Ellipsoid(16 + swing, 24, 35 + lift, 3.8, 3.8, 5, lambda p, n, s: ("yellow", 2 if s < 4 else 4)),
                  Ellipsoid(18 + swing, 23, 38 + lift, 1, 1, 1, glow("yellow"))]
    elif pose == "eating":
        y = 20 - lift
        parts += [Ellipsoid(20, y, 15 + lift, 1.6, 1.6, 2, skin),
                  Cylinder(20, y, 1.9, 16 + lift, 18 + lift, glow("wood", 5)),
                  Ellipsoid(20, y, 18 + lift, 2.2, 2.2, 1.2, glow("wood", 1))]
    elif pose in ("handyman", "mechanic"):
        parts += [Ellipsoid(16, 16, 23 + z, 3, 3.2, 1.8, cloth), Box(16, 13, 22 + z, 21, 19, 23 + z, cloth),
                  Box(14, 13, 10 + z, 18, 19, 11 + z, pants)]
        if pose == "handyman":
            parts += [Cylinder(17 + swing, 24, .85, 3, 19, flat("wood")),
                      Box(13 + swing, 23, 3, 21 + swing, 25, 5, flat("wood")),
                      Box(13 + swing, 23, 0, 21 + swing, 25, 3, glow("yellow", 3))]
        else:
            parts += [Box(14 - swing, 19, 8, 18 - swing, 21, 10 + z, pants),
                      Box(12 - swing, 19, 3, 20 - swing, 22, 8, flat("red")),
                      Box(15 - swing, 22, 6, 17 - swing, 22.5, 8, glow("tar", 1))]
    return Model(TILE, TILE, 42 if pose == "balloon" else 26, parts, dark_outline=True)


def catalogue():
    assets = {}
    for kind, colour in ROOFS.items():
        assets[f"shop_{kind}"] = ([shop(kind)], 4, (1, 1), scheme("red", colour) if colour != "red" else None)
    assets["scenery_entrance"] = ([entrance(f) for f in range(4)], 4, (3, 1), None)
    for size in (1, 2):
        assets[f"scenery_fountain_{size}x{size}"] = ([fountain(size, f) for f in range(4)], 1, (size, size), None)
    for colour in ("red", "yellow", "pink"):
        assets[f"scenery_flowers_{colour}"] = ([flowers(colour)], 1, (1, 1), None)
    for shape in ("straight", "corner", "end"):
        assets[f"scenery_hedge_{shape}"] = ([hedge(shape)], 4, (1, 1), None)
    for name, model, rotations in (("bin", bin_model(), 1), ("bush", bush(), 4), ("topiary", topiary(), 1),
                                   ("palm", palm(), 1), ("bench", bench(), 4), ("picnic", picnic(), 4),
                                   ("statue", statue(), 4), ("lamp", lantern(), 4), ("balloons", balloons(), 4)):
        assets[f"scenery_{name}"] = ([model], rotations, (1, 1), None)
    for pose in POSES:
        frames = [person(pose, f) for f in range(4)]
        for colour in SHIRTS:
            assets[f"guest_{pose}_{colour}"] = (frames, 4, (1, 1), scheme("red", colour) if colour != "red" else None)
    for role in ("handyman", "mechanic"):
        assets[f"staff_{role}"] = ([person(role, f) for f in range(4)], 4, (1, 1), None)
    return assets


def preview():
    assets = catalogue()
    rows = []

    def views(name, count=None):
        frames, rotations, _, remap = assets[name]
        img, (w, h), _ = sheet(frames[0], count or rotations, frames=[frames[0]], remap=remap)
        return [img.crop((i*w, 0, (i+1)*w, h)) for i in range(count or rotations)]

    shops = list(ROOFS)
    for a, b in zip(shops[::2], shops[1::2]):
        rows.append(views(f"shop_{a}") + views(f"shop_{b}"))
    rows.append(views("scenery_entrance"))
    rows.append([views(f"scenery_{name}", 1)[0] for name in ("fountain_1x1", "fountain_2x2", "flowers_red",
                 "flowers_yellow", "flowers_pink", "hedge_straight", "hedge_corner", "hedge_end")])
    rows.append([views(f"scenery_{name}", 1)[0] for name in ("bin", "bush", "topiary", "palm", "bench", "picnic",
                                                            "statue", "lamp", "balloons")])
    for pose in POSES:
        rows.append(views(f"guest_{pose}_red") + [views(f"guest_{pose}_{c}", 1)[0] for c in SHIRTS[1:]])
    rows.append(views("staff_handyman") + views("staff_mechanic"))
    out = Image.new("RGBA", (600, sum(max(im.height for im in row) for row in rows)), (36, 32, 58, 255))
    y = 0
    for row in rows:
        y += max(im.height for im in row)
        for i, im in enumerate(row):
            im = im.crop(im.getbbox())
            out.alpha_composite(im, (int(600 * (i + .5) / len(row)) - im.width // 2, y - im.height - 4))
    dest = Path("/tmp/orca-px/scenery/preview.png")
    dest.parent.mkdir(exist_ok=True, parents=True)
    upscale(out, 3).save(dest)


if __name__ == "__main__":
    preview()
