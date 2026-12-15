"""Original midway rides. Run python -I examples/iso_rides.py for a 3x contact sheet.

Track travels +x, entering at (0, 16, 16); the left bend exits towards -y.
Place the next tile 0, 8 (transition) or 16 (hill) units higher. Cars use the
same tile origin as the flat or gentle track. Gate huts occupy adjacent tiles.
"""
from __future__ import annotations

import sys
from math import atan2, cos, pi, sin, tau
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image

from pxkit.iso import (Box, Convex, Cylinder, Ellipsoid, Model, flat, gable, glow,
                       pyramid, scheme, sheet)

IRON = flat("iron")
LIGHT = flat("iron", -1)
GOLD = flat("yellow", -1)
RED = flat("red")
TEAL = flat("teal")
CREAM = flat("cream", -1)


def _prism(points, lo, hi, mat, horizontal=False):
    """Extrude a counterclockwise x,z profile along y (or x,y profile along z)."""
    planes = [(0, 0, -1, -lo), (0, 0, 1, hi)]
    for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
        planes.append((v - y, x - u, 0, x * v - u * y))
    xs, ys = zip(*points)
    bounds = (min(xs), min(ys), lo, max(xs), max(ys), hi)
    if not horizontal:
        planes = [(a, c, b, d) for a, b, c, d in planes]
        bounds = (min(xs), lo, min(ys), max(xs), hi, max(ys))
    return Convex(planes, bounds, mat)


def _beam(a, b, y, width, mat, depth=None):
    """Rectangular strut in the vertical plane, with square-cut ends."""
    x, z = a
    u, v = b
    angle = atan2(v - z, u - x)
    dx, dz = -sin(angle) * width / 2, cos(angle) * width / 2
    r = (depth or width) / 2
    return _prism([(x - dx, z - dz), (u - dx, v - dz),
                   (u + dx, v + dz), (x + dx, z + dz)], y - r, y + r, mat)


# Paired profiles keep the exact 0 and 1:2 end tangents. Heights are rail centres.
PROFILES = {
    "flat": [(0, 16), (32, 16)],
    "gentle": [(0, 16), (32, 32)],
    "flat_to_gentle": [(0, 16), (4, 16), (12, 17), (20, 19), (28, 22), (32, 24)],
    "gentle_to_flat": [(0, 16), (4, 18), (12, 21), (20, 23), (28, 24), (32, 24)],
}
TRACKS = (*PROFILES, "left", "station", "lift")


def _station():
    def canopy(p, n, s):
        return ("cream" if int(p[1] // 4) % 2 else "red"), s - 1

    parts = [gable(3, 0, 29, 32, 41, 49, canopy), Box(14, 0, 48, 18, 32, 50, RED)]
    for y in (0, 26):
        edge = 1 if not y else 30
        parts += [Box(0, y, 12, 32, y + 6, 16, IRON),
                  Box(0, y, 16, 32, y + 6, 17, CREAM),
                  Box(0, edge, 24, 32, edge + 1, 26, RED),
                  Box(3, edge, 39, 29, edge + 1, 41, RED)]
        for x in (5, 27):
            parts += [Box(x - 1, edge - 1, 0, x + 1, edge + 1, 41, LIGHT),
                      Box(x - 2, edge - 1, 0, x + 2, edge + 1, 4, IRON)]
        for x in (10, 16, 22):
            parts.append(Box(x - .6, edge, 17, x + .6, edge + 1, 25, LIGHT))
    return parts


def track(kind):
    parts = []
    rail = flat("red", -1)
    ties = flat("red", 1)
    if kind == "left":
        # Concentric arcs about the back corner, from the -x to the -y edge.
        def polar(r, a):
            return r * cos(a), r * sin(a)

        def arc(r, w, a, b, z0, z1, mat):
            return _prism([polar(r - w, a), polar(r + w, a), polar(r + w, b),
                           polar(r - w, b)], z0, z1, mat, horizontal=True)

        for i in range(10):
            for r in (10, 22):
                parts.append(arc(r, 1.25, i * pi / 20, (i + 1) * pi / 20, 15, 17, rail))
        for i in range(5):
            a = (i + .5) * pi / 10
            parts.append(arc(16, 8, a - .07, a + .07, 13, 15, ties))
        x, y, z = 11.3, 11.3, 16
    else:
        profile = PROFILES[{"lift": "gentle", "station": "flat"}.get(kind, kind)]

        def height(x):
            for (a, za), (b, zb) in zip(profile, profile[1:]):
                if x <= b:
                    return za + (zb - za) * (x - a) / (b - a)

        def strip(a, b, y0, y1, bottom, top, mat):
            za, zb = height(a), height(b)
            return _prism([(a, za + bottom), (b, zb + bottom), (b, zb + top),
                           (a, za + top)], y0, y1, mat)

        for (a, _), (b, _) in zip(profile, profile[1:]):
            for y in (10, 22):
                parts.append(strip(a, b, y - 1.25, y + 1.25, -1, 1, rail))
        for x in range(1, 32, 5):
            parts.append(strip(x - 1, x + 1, 8, 24, -3, -1, ties))
        if kind == "station":
            parts += _station()
        if kind == "lift":
            parts.append(strip(0, 32, 14, 18, -1, .3, flat("iron", 2)))
            for x in range(0, 32, 4):
                parts.append(strip(x, x + 2, 14.5, 17.5, .3, 1, GOLD))
        x, y, z = 16, 16, height(16)
    parts += [Cylinder(x, y, 4, 0, 2, IRON), Cylinder(x, y, 2.4, 2, z - 3, LIGHT),
              Cylinder(x, y, 3, z - 6, z - 2, IRON), Cylinder(x, y, 2.6, 3, 5, RED)]
    return Model(32, 32, 50 if kind == "station" else 34, parts, outline=False)


def car(climbing=False):
    """Open two-seater. Pitch the entire chassis and both riders about the axle line."""
    angle = atan2(1, 2) if climbing else 0
    c, s = cos(angle), sin(angle)

    def pose(x, z):
        return 16 + c * x - s * z, (24 if climbing else 16) + s * x + c * z

    def body(profile, y0, y1, mat):
        return _prism([pose(x, z) for x, z in profile], y0, y1, mat)

    def oval(x, y, z, rx, ry, rz, mat):
        u, v = pose(x, z)
        return Ellipsoid(u, y, v, rx, ry, rz, mat)

    side = [(-8, 3), (8, 3), (10, 6), (8, 8), (-8, 10)]
    parts = [body([(-8, 2), (8, 2), (9, 5), (-8, 5)], 8, 24, RED),
             body([(5, 4), (9, 4), (10, 6), (7, 9), (5, 9)], 8, 24, RED),
             body([(-8, 4), (-5, 4), (-5, 12), (-8, 12)], 8, 24, RED),
             body([(2, 9), (3, 9), (3, 10), (2, 10)], 8, 24, LIGHT),
             body([(7, 8), (8, 8), (7, 9.3), (6, 9.3)], 10, 22, LIGHT)]
    for y in (7, 23):
        parts += [body(side, y, y + 2, RED),
                  body([(-7, 6), (8, 5), (8, 6), (-7, 7)], y - .2, y + 2.2, LIGHT)]
    for y in (10, 22):
        for x in (-5, 5):
            parts.append(oval(x, y, 2, 2, 1.6, 2, flat("iron", 1)))
    for y, hair in ((12.4, flat("wood", 1)), (19.6, flat("wood", -1))):
        parts += [oval(-2, y, 9, 3, 3.2, 4, IRON),
                  oval(-1, y, 14, 2.7, 2.7, 3, flat("skin", -1)),
                  oval(-1.7, y, 15.5, 2.5, 2.8, 2, hair)]
    return Model(32, 32, 44, parts)


def ferris_wheel(f):
    """Eight alternating lanterns. Advance two bays per loop; both axle faces are decorated."""
    parts = [Box(19, 1, 0, 109, 31, 3, IRON), Box(21, 2, 3, 107, 30, 5, LIGHT)]
    for y in (3, 29):
        for x in (27, 101):
            parts += [_beam((x, 4), (64, 70), y, 4, TEAL),
                      Box(x - 5, y - 3, 3, x + 5, y + 3, 9, TEAL)]
        parts += [Ellipsoid(64, y, 70, 8, 2.8, 8, TEAL),
                  Ellipsoid(64, y, 70, 5, 3, 5, GOLD)]
    parts.append(Box(61, 2, 67, 67, 30, 73, IRON))

    def rim(i, r=50):
        a = tau * (i + (f % 8) / 4) / 8
        return 64 + r * cos(a), 70 + r * sin(a)

    for k in range(8):
        x, z = rim(k)
        accent = RED if k % 2 else GOLD
        for y in (8, 24):
            parts += [_beam((64, 70), (x, z), y, 1.8, LIGHT),
                      _beam(rim(k, 26), rim(k + .5), y, 1.2, TEAL),
                      _beam(rim(k + .5), rim(k + 1, 26), y, 1.2, TEAL)]
            for j in (k, k + .5):
                parts.append(_beam(rim(j), rim(j + .5), y, 3, TEAL))
        # Only the pin orbits: cabin floor, posts and cap stay vertical beneath it.
        parts += [Box(x - 1, 7, z - 1, x + 1, 25, z + 1, IRON),
                  Cylinder(x, 16, 6.5, z - 13, z - 8, accent),
                  Cylinder(x, 16, 6.8, z - 9, z - 8, LIGHT),
                  Cylinder(x, 16, 5, z - 14, z - 13, IRON),
                  Cylinder(x, 16, 7, z - 3, z - 1, accent),
                  Ellipsoid(x, 16, z - 1, 6, 6, 2.3, accent)]
        for dx in (-4, 4):
            parts.append(Cylinder(x + dx, 16, .85, z - 8, z - 3, LIGHT))
    return Model(128, 32, 126, parts)


def swinging_ship(f):
    """A high-prowed sun barge swinging beneath a pair of trestles."""
    sea = flat("blue")

    def waves(p, n, s):
        crest = (p[0] + 2 * sin(p[1] * pi / 8)) % 16
        return "blue", s + (1 if crest < 7 else -1 if crest < 9 else 0)

    parts = [Box(31, 0, 0, 129, 32, 3, IRON), Box(33, 1, 3, 127, 31, 5, waves)]
    for y in (3, 29):
        for x in (39, 121):
            parts += [_beam((x, 5), (80, 77), y, 5, sea),
                      Box(x - 4, y - 3, 3, x + 4, y + 3, 11, GOLD)]
        parts += [_beam((59, 39), (101, 39), y, 2, sea),
                  Ellipsoid(80, y, 77, 7, 2.6, 7, sea), Ellipsoid(80, y, 77, 4, 3, 4, GOLD)]
    parts.append(Box(78, 1, 75, 82, 31, 79, IRON))
    a = .98 * sin(tau * (f % 8) / 8)
    c, s = cos(a), sin(a)

    def pose(x, z):
        return 80 + x * c + (58 - z) * s, 77 + x * s - (58 - z) * c

    def hull(points, lo, hi, mat):
        return _prism([pose(x, z) for x, z in points], lo, hi, mat)

    parts += [hull([(-38, 13), (-26, 3), (-16, 0), (16, 0), (26, 3), (38, 13)], 8, 24, RED),
              hull([(-37, 11), (37, 11), (39, 14), (-39, 14)], 7.5, 24.5, GOLD),
              hull([(-31, 14), (31, 14), (28, 15), (-28, 15)], 10, 22, flat("iron", 2))]
    for y in (8, 24):
        for x in (-25, 25):
            parts.append(_beam((80, 77), pose(x, 13), y, 2.5, GOLD))
        for x in range(-24, 25, 8):
            u, v = pose(x, 8)
            parts.append(Ellipsoid(u, y, v, 1.8, 1, 1.8, GOLD))
    for x in range(-24, 25, 8):
        parts.append(_beam(pose(x, 14), pose(x, 19), 16, 2, sea, 12))
    for sign in (-1, 1):
        u, v = pose(sign * 37, 16)
        parts += [_beam(pose(sign * 29, 13), (u, v), 16, 4, RED, 15),
                  Ellipsoid(u, 16, v, 3, 7, 3, GOLD)]
    return Model(160, 32, 86, parts)


def spinning_cups(f):
    """Six handled cups spin on saucers around a lidded, striped teapot."""
    violet = flat("purple")
    pink = flat("pink")
    phase = tau * (f % 8) / 8

    def bands(p, n, s):
        a = atan2(p[1] - 48, p[0] - 48) - phase / 3
        return ("cream" if int((a + tau) * 6 / pi) % 2 else "purple"), s - 1

    parts = [Cylinder(48, 48, 47, 0, 4, violet), Cylinder(48, 48, 46, 4, 6, bands),
             Cylinder(48, 48, 42, 6, 7, CREAM), Cylinder(48, 48, 17, 7, 10, violet),
             Ellipsoid(48, 48, 21, 13, 13, 13, bands), Cylinder(48, 48, 10, 30, 32, pink),
             Ellipsoid(48, 48, 32, 9, 9, 3, TEAL), Ellipsoid(48, 48, 36, 3, 3, 3, pink),
             _beam((56, 18), (68, 30), 48, 6, TEAL), Cylinder(68, 48, 4, 29, 32, TEAL)]
    for i in range(9):
        a = pi * i / 8
        parts.append(Ellipsoid(38 - 8 * sin(a), 48, 22 + 7 * cos(a), 2, 2, 2, pink))

    for i in range(6):
        a = tau * i / 6 + phase / 3
        x, y = 48 + 32 * cos(a), 48 + 32 * sin(a)
        mat = pink if i % 2 else TEAL
        parts += [Cylinder(x, y, 12, 7, 9, violet), Cylinder(x, y, 11, 9, 10, CREAM),
                  Ellipsoid(x, y, 17, 9.6, 9.6, 7, lambda p, n, s, m=mat: m(p, n, s) if p[2] <= 17 else None),
                  Cylinder(x, y, 10, 17, 22, mat),
                  Cylinder(x, y, 10.4, 21, 23, CREAM), Cylinder(x, y, 8.5, 23, 23.5, flat("purple", 3)),
                  Cylinder(x, y, 2, 23.5, 26, CREAM)]
        for j in range(7):
            t = pi * j / 6
            r = 9 + 5 * sin(t)
            parts.append(Ellipsoid(x + r * cos(a - phase), y + r * sin(a - phase),
                                   17 + 4 * cos(t), 1.65, 1.65, 1.65, mat))
    return Model(96, 96, 40, parts)


def drop_tower(f):
    """Slow winch, brief crest, free fall and a short rebound."""
    z = (9, 29, 51, 73, 95, 98, 62, 7)[f % 8]
    parts = [Box(1, 1, 0, 31, 31, 3, IRON), Cylinder(16, 16, 14, 3, 6, RED),
             Box(12, 12, 5, 20, 20, 112, IRON), Box(9, 9, 111, 23, 23, 115, RED),
             pyramid(16, 16, 8, 115, 121, 4, GOLD), Ellipsoid(16, 16, 122, 2, 2, 2, RED)]
    for x in (11, 21):
        for y in (11, 21):
            parts.append(Cylinder(x, y, 1.5, 5, 112, LIGHT))
    for i in range(10):
        h = 10 * i + 10
        parts.append(Box(11, 11, h, 21, 21, h + 2, RED))
        for y in (11, 21):
            parts.append(_beam((11, h if i % 2 else h + 10), (21, h + 10 if i % 2 else h), y, 1.8, RED))
    parts += [Cylinder(16, 16, 15, z, z + 3, GOLD), Cylinder(16, 16, 13, z + 3, z + 5, RED),
              Cylinder(16, 16, 10, z + 5, z + 10, RED), Cylinder(16, 16, 11, z + 10, z + 12, GOLD)]
    for i in range(12):
        a = tau * (i + .5) / 12
        x, y = 16 + 12 * cos(a), 16 + 12 * sin(a)
        parts += [Cylinder(x, y, 2.3, z + 4, z + 9, flat("iron", 2)),
                  Ellipsoid(x, y, z + 10, 2, 2, 2, flat("cream", -1))]
    return Model(32, 32, 125, parts)


def gate(exit_gate):
    """Walk-through hut; green inbound or orange outbound cap and pennant."""
    accent = flat("orange") if exit_gate else TEAL
    parts = [Box(5, 3, 0, 27, 29, 2, IRON), Box(7, 4, 2, 25, 11, 18, CREAM),
             Box(7, 21, 2, 25, 28, 18, CREAM), Box(6, 3, 18, 26, 29, 21, accent),
             gable(4, 2, 28, 30, 21, 28, accent), Box(15, 2, 27, 17, 30, 29, CREAM),
             Cylinder(16, 16, .85, 28, 38, IRON), Box(16, 16, 33, 23, 17, 38, accent),
             Box(15, 11, 9, 17, 21, 10, IRON), Box(11, 15, 9, 21, 17, 10, IRON),
             Cylinder(16, 16, 1, 2, 10, IRON)]
    for x in (7, 25):
        for y in (7.5, 24.5):
            parts += [Box(x - .5, y - 2, 8, x + .5, y + 2, 15, flat("iron", 1)),
                      Box(x - 1, y - 3, 7, x + 1, y + 3, 8, accent)]
        parts.append(Ellipsoid(x, 16, 19, 2, 2, 2, glow("yellow")))
    return Model(32, 32, 39, parts)


ANIMATED = {"ferris_wheel": ferris_wheel, "swinging_ship": swinging_ship,
            "spinning_cups": spinning_cups, "drop_tower": drop_tower}


def catalogue():
    entries = {}
    steel = {f"track_{k}": track(k) for k in TRACKS}
    steel.update(car_flat=car(), car_gentle=car(True))
    for colour in ("red", "blue", "yellow", "teal"):
        remap = None if colour == "red" else scheme("red", colour)
        for name, model in steel.items():
            entries[f"ride_{name}_{colour}"] = ([model], 4, (1, 1), remap)
    for name, build in ANIMATED.items():
        frames = [build(i) for i in range(8)]
        entries[f"ride_{name}"] = (frames, 4, (frames[0].w // 32, frames[0].d // 32), None)
    for name in ("entrance", "exit"):
        entries[f"ride_{name}"] = ([gate(name == "exit")], 4, (1, 1), None)
    return entries


def preview():
    entries = catalogue()
    rows = []
    for colour in ("red", "blue", "yellow", "teal"):
        rows.append([(name, len(rows), 0) for name in entries if name.endswith("_" + colour)])
    for name in ANIMATED:
        rows.append([("ride_" + name, r, (0, 2, 5, 7)[r]) for r in range(4)])
    rows.append([("ride_" + name, r, 0) for name in ("entrance", "exit") for r in range(4)])
    cells = []
    y = 8
    for row in rows:
        step = 790 // len(row)
        height = 0
        for i, (name, view, frame) in enumerate(row):
            frames, _, _, remap = entries[name]
            img, (w, h), _ = sheet(frames[frame], view + 1, remap=remap)
            im = img.crop((view * w, 0, (view + 1) * w, h))
            im = im.crop(im.getbbox())
            cells.append((im, (i * step + (step - im.width) // 2, y)))
            height = max(height, im.height)
        y += height + 10
    board = Image.new("RGB", (790, y), (52, 70, 68))
    for im, xy in cells:
        board.paste(im, xy, im)
    dest = Path("/tmp/orca-px/rides/preview.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    board.resize((board.width * 3, y * 3), Image.Resampling.NEAREST).save(dest)


if __name__ == "__main__":
    preview()
