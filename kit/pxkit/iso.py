"""Isometric 2:1 sprites in the Roller Coaster Tycoon convention, as used by OpenRCT2:

    screen_x = y - x                 (world units: one tile edge = 32, one height unit = 8)
    screen_y = (x + y) / 2 - z       -> so a tile spans 64x32 px and one land step (16 units) is 16 px (derived)

(`Translate3DTo2DWithZ` in src/openrct2/interface/Viewport.cpp, constants in src/openrct2/world/MapLimits.h,
rotation in CoordsXY::rotate, src/openrct2/world/Location.hpp.)

Models are parts in world units: boxes, ellipsoids, vertical cylinders and convex solids (ramps, gable roofs,
pyramids). Each screen pixel casts one ray along the view axis and keeps the nearest hit (a per-pixel depth test,
so overlapping parts never need sorting). A material returns (ramp, shade) or None (a hole: the ray goes on).
Shade comes from the normal as seen by the CAMERA, so the light stays put when the model turns:

    shade = 5 - (2 nx + ny + 3 nz)   -> top 2, left (+x) 3, right (+y) 4; slopes and curves fall in between

while materials are evaluated in MODEL space, so stripes, windows and signs rotate with the object. The four views
are the same model turned 90 degrees. Colour is always a palette ramp name + shade (1 = lightest), clamped to the
ramp's length, so a colour scheme (red -> blue) is a name swap.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

from PIL import Image

from .draw import blank
from .palette import ART, PALETTE as BASE_PALETTE, load_palette

PALETTE = load_palette(ART / "iso" / "ramps.json") | BASE_PALETTE

TILE = 32            # world units per tile edge (OpenRCT2 kCoordsXYStep)
Z_STEP = 8           # world units per height unit (kCoordsZStep); one land step is 2 units = 16 px
LAND_STEP = 16
TILE_W, TILE_H = 64, 32
SHADES = 6


def to_screen(x: float, y: float, z: float = 0, rot: int = 0) -> tuple[float, float]:
    """World -> screen offset, OpenRCT2 rotation (0: x,y  1: y,-x  2: -x,-y  3: -y,x)."""
    for _ in range(rot % 4):
        x, y = y, -x
    return y - x, (x + y) / 2 - z


def ground_point(sx: float, sy: float) -> tuple[float, float]:
    """Inverse of to_screen on the z = 0 plane (rotation 0)."""
    return sy - sx / 2, sy + sx / 2


def h(x: int, y: int, seed: int = 0) -> int:
    """Deterministic 0..99 hash of a world cell: texture noise that is identical on every build."""
    return ((int(x) * 73856093) ^ (int(y) * 19349663) ^ (seed * 83492791)) % 100


Material = Callable[[tuple, tuple, int], "tuple[str, int] | None"]   # (model point, model normal, base shade)


def flat(ramp: str, offset: int = 0) -> Material:
    return lambda p, n, s: (ramp, s + offset)


def glow(ramp: str, shade: int = 1) -> Material:
    """Emissive: ignores the light (lamps, signs)."""
    return lambda p, n, s: (ramp, shade)


# ---- parts. hit(o, dv) -> (t, model normal) of the surface the viewer sees, or None. The ray is o + t*dv with
# dv = (+-1, +-1, 1) and o on z = 0, so z == t along it; larger t is nearer to the viewer.

@dataclass
class Box:
    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float
    mat: Material
    smooth = False

    def bounds(self):
        return self.x0, self.y0, self.z0, self.x1, self.y1, self.z1

    def hit(self, o, dv):
        tmin, tmax, axis = -math.inf, math.inf, None
        for k, (lo, hi) in enumerate(((self.x0, self.x1), (self.y0, self.y1), (self.z0, self.z1))):
            a, c = (lo - o[k]) / dv[k], (hi - o[k]) / dv[k]
            if a > c:
                a, c = c, a
            tmin = max(tmin, a)
            if c < tmax or (c == tmax and k == 2):     # an exact edge: the top face wins
                tmax, axis = c, k
        if tmax <= tmin:
            return None
        n = [0, 0, 0]
        n[axis] = 1 if dv[axis] > 0 else -1
        return tmax, tuple(n)


@dataclass
class Ellipsoid:
    cx: float
    cy: float
    cz: float
    rx: float
    ry: float
    rz: float
    mat: Material
    smooth = True

    def bounds(self):
        return self.cx - self.rx, self.cy - self.ry, self.cz - self.rz, self.cx + self.rx, self.cy + self.ry, self.cz + self.rz

    def hit(self, o, dv):
        q = ((o[0] - self.cx) / self.rx, (o[1] - self.cy) / self.ry, (o[2] - self.cz) / self.rz)
        r = (dv[0] / self.rx, dv[1] / self.ry, dv[2] / self.rz)
        a = r[0] * r[0] + r[1] * r[1] + r[2] * r[2]
        b = 2 * (q[0] * r[0] + q[1] * r[1] + q[2] * r[2])
        c = q[0] * q[0] + q[1] * q[1] + q[2] * q[2] - 1
        disc = b * b - 4 * a * c
        if disc <= 0:
            return None
        t = (-b + math.sqrt(disc)) / (2 * a)
        p = (o[0] + t * dv[0], o[1] + t * dv[1], t)
        return t, ((p[0] - self.cx) / self.rx ** 2, (p[1] - self.cy) / self.ry ** 2, (p[2] - self.cz) / self.rz ** 2)


@dataclass
class Cylinder:
    """Vertical cylinder (poles, trunks, ride platforms)."""
    cx: float
    cy: float
    r: float
    z0: float
    z1: float
    mat: Material
    smooth = True

    def bounds(self):
        return self.cx - self.r, self.cy - self.r, self.z0, self.cx + self.r, self.cy + self.r, self.z1

    def hit(self, o, dv):
        ax, ay = o[0] - self.cx, o[1] - self.cy
        b = 2 * (ax * dv[0] + ay * dv[1])
        c = ax * ax + ay * ay - self.r * self.r
        disc = b * b - 8 * c                       # a = dx^2 + dy^2 = 2
        if disc <= 0:
            return None
        sq = math.sqrt(disc)
        t1, t2 = (-b - sq) / 4, (-b + sq) / 4
        lo, hi = max(t1, self.z0), min(t2, self.z1)
        if hi <= lo:
            return None
        if hi == self.z1:
            return hi, (0, 0, 1)
        return hi, ((ax + hi * dv[0]) / self.r, (ay + hi * dv[1]) / self.r, 0)


@dataclass
class Convex:
    """Intersection of half-spaces n . p <= d, given as (nx, ny, nz, d); `box` bounds it for culling."""
    planes: list
    box: tuple
    mat: Material
    smooth = False

    def bounds(self):
        return self.box

    def hit(self, o, dv):
        lo, hi, normal = -math.inf, math.inf, None
        for nx, ny, nz, d in self.planes:
            nd = nx * dv[0] + ny * dv[1] + nz * dv[2]
            val = d - (nx * o[0] + ny * o[1] + nz * o[2])
            if nd > 0:
                t = val / nd
                if t < hi - 1e-9 or (t <= hi + 1e-9 and normal is not None and nz > normal[2]):   # edge: upper face wins
                    hi, normal = min(t, hi), (nx, ny, nz)
            elif nd < 0:
                lo = max(lo, val / nd)
            elif val < 0:
                return None
        if hi <= lo or normal is None:
            return None
        return hi, normal


def _slab(x0, y0, z0, x1, y1):
    return [(-1, 0, 0, -x0), (1, 0, 0, x1), (0, -1, 0, -y0), (0, 1, 0, y1), (0, 0, -1, -z0)]


def ramp(x0, y0, x1, y1, z0, z_lo, z_hi, mat: Material) -> Convex:
    """Block whose top rises from z_lo at x = x0 to z_hi at x = x1 (turn the model for the other directions)."""
    k = (z_hi - z_lo) / (x1 - x0)
    ln = math.hypot(k, 1)
    top = (-k / ln, 0, 1 / ln, (z_lo - k * x0) / ln)
    return Convex(_slab(x0, y0, z0, x1, y1) + [top], (x0, y0, z0, x1, y1, max(z_lo, z_hi)), mat)


def gable(x0, y0, x1, y1, z0, z1, mat: Material) -> Convex:
    """Gable roof with its ridge along y, at z1 over the middle of x0..x1."""
    xc, k = (x0 + x1) / 2, (z1 - z0) / ((x1 - x0) / 2)
    ln = math.hypot(k, 1)
    planes = _slab(x0, y0, z0, x1, y1) + [(-k / ln, 0, 1 / ln, (z0 - k * x0) / ln),
                                          (k / ln, 0, 1 / ln, (z0 + k * x1) / ln)]
    return Convex(planes, (x0, y0, z0, x1, y1, z1), mat)


def pyramid(cx, cy, r, z0, z1, sides: int, mat: Material, turn: float = 0.0) -> Convex:
    """Regular `sides`-gon pyramid (a cone when sides is large): apothem r at z0, apex at z1."""
    k = r / (z1 - z0)
    planes = [(0, 0, -1, -z0)]
    for i in range(sides):
        a = 2 * math.pi * (i + turn) / sides
        c, s = math.cos(a), math.sin(a)
        ln = math.sqrt(1 + k * k)
        planes.append((c / ln, s / ln, k / ln, (r + c * cx + s * cy + k * z0) / ln))
    R = r / math.cos(math.pi / sides)
    return Convex(planes, (cx - R, cy - R, z0, cx + R, cy + R, z1), mat)


@dataclass
class Model:
    w: int                 # footprint along x, world units
    d: int                 # footprint along y
    height: int            # world units, for the sprite bounds
    parts: list
    outline: bool = True   # selective outline: silhouette pixels two shades darker
    meta: dict = field(default_factory=dict)
    contact_shadows: bool = False  # darken horizontal surfaces beside a nearer part
    dark_outline: bool = False  # outline in the ramp's darkest shade instead: small figures that must read on any floor


def _view_to_model(u, v, rot, w, d):
    """Inverse of the footprint-preserving quarter turn (model W x D -> view)."""
    r = rot % 4
    if r == 0:
        return u, v
    if r == 1:
        return w - v, u
    if r == 2:
        return w - u, d - v
    return v, d - u


def _model_to_view(x, y, rot, w, d):
    r = rot % 4
    if r == 0:
        return x, y
    if r == 1:
        return y, w - x
    if r == 2:
        return w - x, d - y
    return d - y, x


def _model_dir_to_view(nx, ny, rot):
    for _ in range(rot % 4):
        nx, ny = ny, -nx
    return nx, ny


def _bounds(model: Model, margin: int = 1):
    """Screen bounding box common to all four views, so one cell size and one origin serve the whole sheet."""
    xs, ys = [], []
    for w, d in ((model.w, model.d), (model.d, model.w)):
        for x in (0, w):
            for y in (0, d):
                for z in (0, model.height):
                    sx, sy = to_screen(x, y, z)
                    xs.append(sx)
                    ys.append(sy)
    x0, y0 = math.floor(min(xs)) - margin, math.floor(min(ys)) - margin
    x1, y1 = math.ceil(max(xs)) + margin, math.ceil(max(ys)) + margin
    return x1 - x0, y1 - y0, (-x0, -y0)


_RAMP_LEN: dict = {}


def _ramp_len(pal: dict, name: str) -> int:
    key = (id(pal), name)
    if key not in _RAMP_LEN:
        n = 0
        while f"{name}{n + 1}" in pal:
            n += 1
        if not n:
            raise KeyError(f"no palette ramp '{name}1..'")
        _RAMP_LEN[key] = n
    return _RAMP_LEN[key]


def render(model: Model, rot: int = 0, pal: dict | None = None, remap: dict | None = None):
    """One view of the model. Returns (image, origin): origin is the pixel where the back corner of the footprint
    (view-space world 0, 0, 0) lands; the engine places the sprite at to_screen(corner) - origin."""
    pal = pal or PALETTE
    w, hgt, (ox, oy) = _bounds(model)
    dirm = _model_dir_to_view(1, 1, -rot % 4)                 # the view axis (1, 1) seen in model space
    dv = (dirm[0], dirm[1], 1)
    # cull: screen rectangle of every part, from its model-space bounds
    rects = []
    for part in model.parts:
        x0, y0, z0, x1, y1, z1 = part.bounds()
        pts = [to_screen(*_model_to_view(x, y, rot, model.w, model.d), z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        rects.append((math.floor(min(p[0] for p in pts)) + ox, math.floor(min(p[1] for p in pts)) + oy,
                      math.ceil(max(p[0] for p in pts)) + ox, math.ceil(max(p[1] for p in pts)) + oy))
    buf = {}
    for py in range(hgt):
        sy = py - oy + 0.5
        row = [(i, p, r) for i, (p, r) in enumerate(zip(model.parts, rects)) if r[1] <= py <= r[3]]
        if not row:
            continue
        for px in range(w):
            live = [(i, p) for i, p, r in row if r[0] <= px <= r[2]]
            if not live:
                continue
            sx = px - ox + 0.5
            bu, bv = ground_point(sx, sy)                     # view-space ray origin on z = 0
            o = (*_view_to_model(bu, bv, rot, model.w, model.d), 0.0)
            best = None
            for idx, part in live:
                hit = part.hit(o, dv)
                if hit is None or (best is not None and hit[0] <= best[0]):
                    continue
                t, n = hit
                vx, vy = _model_dir_to_view(n[0], n[1], rot)
                ln = math.sqrt(vx * vx + vy * vy + n[2] * n[2]) or 1
                f = 5 - (2 * vx + vy + 3 * n[2]) / ln
                if part.smooth:                               # checker between bands, never a gradient
                    base = int(f) + (1 if f % 1 > 0.5 and (px + py) % 2 else 0)
                else:
                    base = int(f + 0.5)
                col = part.mat((o[0] + t * dv[0], o[1] + t * dv[1], t), n, max(1, min(SHADES, base)))
                if col is not None:
                    best = (t, idx, vx == 0 and vy == 0, col)
            if best:
                buf[px, py] = best
    img = blank(w, hgt)
    put = img.load()
    for (px, py), (t, idx, is_top, (ramp_name, s)) in buf.items():
        if is_top:                                            # rim light: top edge over a side face of the same part
            below = buf.get((px, py + 1))
            if below and below[1] == idx and not below[2]:
                s -= 1
            if model.contact_shadows:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    other = buf.get((px + dx, py + dy))
                    if other and other[1] != idx and other[0] > t + 1:
                        s += 1
                        break
        if model.outline and any((px + dx, py + dy) not in buf for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            s = SHADES if model.dark_outline else s + 2
        name = f"{ramp_name}{max(1, min(_ramp_len(pal, ramp_name), s))}"
        if remap:
            name = remap.get(name, name)
        put[px, py] = pal[name] + (255,)
    return img, (ox, oy)


def sheet(model: Model, rotations: int = 4, frames: list | None = None, pal=None, remap=None):
    """Rows = animation frames (list of models; default the single model), columns = views. Returns (img, cell, origin)."""
    rows = frames or [model]
    cells = [[render(m, r, pal, remap)[0] for r in range(rotations)] for m in rows]
    cw, ch = cells[0][0].size
    out = blank(cw * rotations, ch * len(rows))
    for j, row in enumerate(cells):
        for i, im in enumerate(row):
            out.paste(im, (i * cw, j * ch))
    return out, (cw, ch), _bounds(rows[0])[2]


def scheme(src: str, dst: str) -> dict:
    """Colour-scheme remap between two ramps of the same length: {'red1': 'blue1', ...}."""
    return {f"{src}{i}": f"{dst}{i}" for i in range(1, SHADES + 1)}


def tile(paint: Callable[[float, float], "tuple[str, int]"], pal=None) -> Image.Image:
    """A flat 64x32 ground tile, origin (32, 0). Membership is the world test 0 <= x, y < 32 on the pixel centre, so
    tiles laid out at to_screen(i*32, j*32) cover the plane with no gap and no overlap."""
    pal = pal or PALETTE
    img = blank(TILE_W, TILE_H)
    put = img.load()
    for py in range(TILE_H):
        for px in range(TILE_W):
            x, y = ground_point(px - TILE_W // 2 + 0.5, py + 0.5)
            if 0 <= x < TILE and 0 <= y < TILE:
                ramp_name, s = paint(x, y)
                put[px, py] = pal[f"{ramp_name}{s}"] + (255,)
    return img


def footprint_corner(i: float, j: float, fw: float, fd: float, cam: int) -> tuple[float, float]:
    """World rectangle [i, i+fw) x [j, j+fd) (tile units) seen from camera `cam`: the view-space back corner, in world
    units, where a sprite's origin goes. Draw at to_screen(*corner, z) - origin, with sprite column (orient + cam) % 4."""
    xs, ys = [], []
    for x in (i, i + fw):
        for y in (j, j + fd):
            rx, ry = x, y
            for _ in range(cam % 4):
                rx, ry = ry, -rx
            xs.append(rx)
            ys.append(ry)
    return min(xs) * TILE, min(ys) * TILE
