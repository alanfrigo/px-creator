"""Theme-park isometric set in the Roller Coaster Tycoon style, all in 4 views: ground (grass, autotiled paths,
animated water, land block and slope), stalls in three colour schemes, toilets, trees, fence, bench, lamp, an
animated carousel and walking guests; plus a park scene that turns with the camera.

    python examples/iso_park.py [outdir]   -> <out>/iso_park.png (3x), <out>/iso_park.gif, <out>/iso_park_cam{0..3}.png
build_all.py calls build_iso() to write the sheets into <out>/assets/iso with their manifest entries.
"""
from __future__ import annotations

import contextlib
import importlib
import io
import json
import math
import multiprocessing
import os
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

from pxkit.draw import blank, stamp
from pxkit.iso import (LAND_STEP, TILE, TILE_H, TILE_W, Box, Cylinder, Ellipsoid, Model, flat, footprint_corner,
                       gable, glow, h, pyramid, ramp, scheme, sheet, tile, to_screen)
from pxkit.preview import save_gif, upscale

WATER_FRAMES = 4
CAROUSEL_FRAMES = 8
WALK_FRAMES = 4
SCENE_FRAMES = 32
BG = (36, 32, 58, 255)
SCHEMES = {"red": None, "blue": scheme("red", "blue"), "yellow": scheme("red", "yellow")}
# sibling modules with catalogue(), optional ground() (rows = variants unless listed in ANIMATED_GROUND) and optional
# VARIANT_ROWS (catalogue sheets whose rows are variants rather than frames)
PACKS = ("iso_terrain", "iso_rides", "iso_scenery", "iso_parking")
ANIMATED_GROUND = {"tile_water"}


# ---- ground materials: (x, y) in tile-local world units -> (ramp, shade)
def grass(x, y):
    v = h(x, y, 1)
    if h(x // 3, y // 3, 2) < 7 and v < 60:      # small tufts
        return "turf", 2
    return "turf", 2 if v < 8 else 4 if v > 91 else 3


def path(mask: int):
    """Paving with a kerb on every side that has no path neighbour. Bits: 1 = -x, 2 = -y, 4 = +x, 8 = +y."""
    def paint(x, y):
        for bit, d in ((1, x), (2, y), (4, TILE - x), (8, TILE - y)):
            if not mask & bit and d < 3:
                return ("tar", 1) if d < 2 else ("tar", 5)
        if int(x) % 16 == 0 or int(y) % 16 == 0:  # paving joints
            return "tar", 4
        return "tar", 2 if h(x, y, 3) < 7 else 3
    return paint


def water(f):
    def paint(x, y):
        crest = (int(y) + 4 * f + h(int(x) // 6, 0, 4) % 16) % 16   # 4 frames x 4 units = one 16-unit period
        if crest == 0:
            return "lake", 1
        if crest in (1, 15):
            return "lake", 2
        return "lake", 4 if h(x // 2, y // 2, 5) < 5 else 3
    return paint


def soil(p, n, s):
    return "soil", min(6, s + (1 if p[2] < 4 else 0) + (1 if h(p[0] + p[1], p[2], 6) < 9 else 0))


# ---- models (world units, model space; the views are quarter turns of these)
def land_block():
    def mat(p, n, s):
        if n[2]:
            return grass(p[0], p[1])
        if p[2] >= 13:                            # grass lip over the soil
            return "turf", s
        return soil(p, n, s)
    return Model(TILE, TILE, LAND_STEP, [Box(0, 0, 0, TILE, TILE, LAND_STEP, mat)], outline=False)


def slope():
    """One land step over one tile, rising towards model +x."""
    def mat(p, n, s):
        if n[2] > 0:
            return "turf", min(6, grass(p[0], p[1])[1] + s - 2)
        return soil(p, n, s)
    return Model(TILE, TILE, LAND_STEP, [ramp(0, 0, TILE, TILE, 0, 0, LAND_STEP, mat)], outline=False)


def stall():
    def body(p, n, s):
        if n[0] == 1 and 9 <= p[1] < 23:          # serving hatch on the model +x side
            if 8 <= p[2] < 15:
                return "wood", 6
            if 6 <= p[2] < 8:
                return "wood", 2
        return "cream", s - (0 if p[2] < 2 else 1)

    def awning(p, n, s):
        along = p[0] if n[1] else p[1]
        if not n[2] and p[2] < 19.5 and not 1 <= along % 4 < 3:    # scalloped edge
            return None
        return ("red" if int(along // 4) % 2 else "cream"), s - 1

    return Model(TILE, TILE, 38, [
        Box(5, 5, 0, 27, 27, 18, body),
        Box(3, 3, 18, 29, 29, 23, awning),
        Box(9, 9, 23, 23, 23, 27, awning),
        Box(15, 15, 27, 17, 17, 37, flat("iron", -1)),
        Box(17, 15, 31, 23, 17, 36, flat("yellow", -1)),
    ])


def toilets():
    def wall(p, n, s):
        if n[0] == 1 and (6 <= p[1] < 12 or 20 <= p[1] < 26) and p[2] < 13:   # two doors on the model +x side
            return ("wood", 5) if p[2] < 12 else ("wood", 3)
        if n[0] == 1 and 13 <= p[1] < 19 and 9 <= p[2] < 14:                   # sign
            return "blue", 2
        return "cream", s - 1 + (1 if p[2] < 2 else 0)

    def roof(p, n, s):
        return "red", s - 1 + (1 if int(p[1]) % 6 == 0 else 0)                  # tile rows across the slope
    return Model(TILE, TILE, 34, [
        Box(4, 3, 0, 28, 29, 18, wall),
        gable(2, 1, 30, 31, 18, 31, roof),
        Box(14, 1, 18, 18, 31, 32, flat("red", 1)),                             # ridge cap
    ])


def tree():
    def leaves(p, n, s):
        return "foliage", min(6, s + (1 if h(p[0] // 3, p[1] // 3 + p[2] // 3 * 7, 7) < 22 else 0))
    return Model(TILE, TILE, 46, [
        Cylinder(16, 16, 2.2, 0, 16, flat("wood", 1)),
        Ellipsoid(16, 16, 24, 11, 11, 10, leaves),
        Ellipsoid(14, 17, 34, 7, 7, 7, leaves),
    ])


def pine():
    def needles(p, n, s):
        return "foliage", min(6, s + 1 + (1 if h(p[0] // 2, p[2] // 2, 8) < 15 else 0))
    return Model(TILE, TILE, 54, [
        Cylinder(16, 16, 2, 0, 10, flat("wood", 1)),
        pyramid(16, 16, 11, 8, 30, 8, needles, 0.5),
        pyramid(16, 16, 9, 20, 42, 8, needles),
        pyramid(16, 16, 6, 32, 53, 8, needles, 0.5),
    ])


def fence():
    posts = [Box(x, 0, 0, x + 2, 2, 12, flat("wood", 0)) for x in (0, 15, 30)]
    rails = [Box(0, 0, z, TILE, 2, z + 2, flat("wood", -1)) for z in (4, 9)]
    return Model(TILE, TILE, 12, posts + rails)


def bench():
    slats = [Box(10, 8, 6, 14, 24, 7, flat("wood", -1)), Box(14.5, 8, 6, 18.5, 24, 7, flat("wood", -1)),
             Box(10, 8, 8, 11, 24, 13, flat("wood", 0))]                       # backrest on the model -x side
    legs = [Box(11, y, 0, 18, y + 1.5, 6, flat("iron", 1)) for y in (9, 21.5)]
    return Model(TILE, TILE, 14, legs + slats)


def lamp():
    return Model(TILE, TILE, 36, [
        Cylinder(16, 16, 2.5, 0, 2, flat("iron", 1)),
        Cylinder(16, 16, 1, 2, 28, flat("iron", 0)),
        Ellipsoid(16, 16, 31, 3, 3, 3.5, glow("yellow", 1)),
        Cylinder(16, 16, 3.5, 34, 35.5, flat("tar", 0)),
    ])


def carousel(f: int):
    """2x2 tiles. Six horses in two alternating colours go round; the 8 frames cover two horse spacings (120 deg),
    after which every horse sits where a same-coloured one started, so the cycle loops without a pop."""
    c = TILE                                       # centre of the 64x64 footprint
    stripe = lambda p, n, s: (("red" if int((math.atan2(p[1] - c, p[0] - c) / math.pi + 1) * 8) % 2 else "cream"), s - 1)

    def skirt(p, n, s):
        a = (math.atan2(p[1] - c, p[0] - c) / math.pi + 1) * 8
        if p[2] < 32 and abs(a % 1 - 0.5) > 0.3:  # scallops
            return None
        return ("red" if int(a) % 2 else "cream"), s - 1
    parts = [
        Cylinder(c, c, 27, 0, 4, flat("wood", 0)),
        Cylinder(c, c, 24, 4, 5, flat("wood", -1)),
        Cylinder(c, c, 5, 5, 34, flat("yellow", 0)),
        Cylinder(c, c, 29, 30, 35, skirt),
        pyramid(c, c, 30, 35, 48, 16, stripe),
        Ellipsoid(c, c, 49, 2, 2, 2, glow("yellow", 1)),
    ]
    colours = ("cream", "wood")
    for k in range(6):
        a = 2 * math.pi * (k + 2 * f / CAROUSEL_FRAMES) / 6
        x, y = c + 18 * math.cos(a), c + 18 * math.sin(a)
        bob = 2.5 * math.sin(3 * a)               # depends on the angle only: horses rise and fall in place
        parts += [Cylinder(x, y, 0.8, 5, 30, flat("yellow", 1)),
                  Ellipsoid(x, y, 13 + bob, 3.6, 3.6, 2.6, flat(colours[k % 2], -1)),
                  Ellipsoid(x + 2.2 * math.cos(a + 1.6), y + 2.2 * math.sin(a + 1.6), 16.5 + bob, 1.6, 1.6, 2.2,
                            flat(colours[k % 2], -1))]
    return Model(2 * TILE, 2 * TILE, 50, parts)


def guest(f: int):
    """A park guest walking towards model +x; the shirt is the remappable `red` ramp."""
    swing = (1.6, 0, -1.6, 0)[f % WALK_FRAMES]
    lift = 0.6 if f % 2 else 0
    return Model(TILE, TILE, 25, [
        Box(15 + swing, 13.6, 0, 17 + swing, 15.6, 9, flat("tar", 0)),
        Box(15 - swing, 16.4, 0, 17 - swing, 18.4, 9, flat("tar", 0)),
        Box(14.5, 13, 9 + lift, 17.5, 19, 17 + lift, flat("red", -1)),
        Box(15 - swing, 11.4, 10 + lift, 17 - swing, 13, 16.5 + lift, flat("red", -1)),
        Box(15 + swing, 19, 10 + lift, 17 + swing, 20.6, 16.5 + lift, flat("red", -1)),
        Ellipsoid(16.3, 16, 20.3 + lift, 2.6, 2.6, 2.9, flat("skin", -1)),
        Ellipsoid(15.6, 16, 21.8 + lift, 2.5, 2.7, 1.9, flat("wood", 1)),
    ], dark_outline=True)


# name: (frames, rotations, footprint, remap)
def catalogue():
    return {
        "block_grass": ([land_block()], 1, (1, 1), None),
        "slope_grass": ([slope()], 4, (1, 1), None),
        **{f"stall_{k}": ([stall()], 4, (1, 1), r) for k, r in SCHEMES.items()},
        "toilets": ([toilets()], 4, (1, 1), None),
        "tree": ([tree()], 1, (1, 1), None),
        "pine": ([pine()], 1, (1, 1), None),
        "fence": ([fence()], 4, (1, 1), None),
        "bench": ([bench()], 4, (1, 1), None),
        "lamp": ([lamp()], 1, (1, 1), None),
        "carousel": ([carousel(f) for f in range(CAROUSEL_FRAMES)], 4, (2, 2), None),
        **{f"guest_{k}": ([guest(f) for f in range(WALK_FRAMES)], 4, (1, 1), r) for k, r in SCHEMES.items()},
    }


_MODELS: dict = {}

def _render_entry(name: str):
    frames, rot, _, remap = _MODELS[name]
    img, cell, origin = sheet(frames[0], rot, frames=frames, remap=remap)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue(), cell, origin

def build_iso(dest: Path) -> dict:
    """Write every sheet into dest (assets/iso). Returns {relative path: manifest entry}."""
    dest.mkdir(parents=True, exist_ok=True)
    entries, meta = {}, {}

    def save(name, img, cell, origin, rotations, frames, footprint=(1, 1)):
        if img is not None:
            img.save(dest / f"{name}.png")
        m = {"cell": list(cell), "origin": list(origin), "rotations": rotations, "frames": frames,
             "footprint": list(footprint), "rows": "variants" if name in variant_rows else "frames"}
        entries[f"iso/{name}.png"] = {"kind": "iso", **m}
        meta[name] = m

    def column(tiles):
        out = blank(TILE_W, TILE_H * len(tiles))
        for f, im in enumerate(tiles):
            out.paste(im, (0, f * TILE_H))
        return out

    grounds = {"tile_grass": [tile(grass)], "tile_path": [tile(path(m)) for m in range(16)],
               "tile_water": [tile(water(f)) for f in range(WATER_FRAMES)]}
    models = dict(catalogue())
    variant_rows: set = set()        # sheets whose rows are alternatives (neighbour masks...), not animation frames
    for pack in map(importlib.import_module, PACKS):
        ground_fn = getattr(pack, "ground", None)
        for got, mine in ((ground_fn() if ground_fn else {}, grounds), (pack.catalogue(), models)):
            clash = got.keys() & (grounds.keys() | models.keys())
            assert not clash, f"{pack.__name__}: duplicate asset names {sorted(clash)}"
            mine.update(got)
        variant_rows |= set(getattr(pack, "VARIANT_ROWS", ()))
    variant_rows |= {n for n, tiles in grounds.items() if len(tiles) > 1 and n not in ANIMATED_GROUND}
    for name, tiles in grounds.items():
        save(name, column(tiles), (TILE_W, TILE_H), (TILE_W // 2, 0), 1, len(tiles))
    global _MODELS
    _MODELS = models
    # ponytail: fork shares the closure-based models without pickling; on non-fork platforms it renders serially
    ctx = "fork" in multiprocessing.get_all_start_methods() and multiprocessing.get_context("fork")
    with (ctx.Pool(min(os.cpu_count() or 1, len(models))) if ctx else contextlib.nullcontext()) as pool:
        rendered = pool.imap(_render_entry, models) if pool else map(_render_entry, models)
        for name, (png, cell, origin) in zip(models, rendered):
            frames, rot, fp, _ = models[name]
            (dest / f"{name}.png").write_bytes(png)
            save(name, None, cell, origin, rot, len(frames), fp)
    (dest / "iso.json").write_text(json.dumps({
        "projection": "rct-2:1", "tile": [TILE_W, TILE_H], "land_step_px": LAND_STEP,
        "layout": "columns = views (orientation + camera) % rotations; rows = animation frames, or variants when "
                  "sprite.rows == 'variants' (tile_path rows = kerb mask 1 -x, 2 -y, 4 +x, 8 +y: bit set = path "
                  "neighbour on that side; terrain masks: see examples/iso_terrain.py)",
        "sprites": meta}, indent=1), encoding="utf-8")
    entries["iso/iso.json"] = {"kind": "data"}
    return entries


# ---- scene
N = 8
PATH = {(i, 3) for i in range(N)} | {(4, j) for j in range(N)}
POND = {(6, 0), (7, 0), (6, 1), (7, 1)}
HILL = {(0, 5), (0, 6), (0, 7)}
# (i, j, name, orientation, z)
OBJECTS = (
    [(0, j, "block_grass", 0, 0) for j in (5, 6, 7)] + [(1, j, "slope_grass", 2, 0) for j in (5, 6, 7)]
    + [(2, 2, "stall_red", 3, 0), (3, 4, "stall_yellow", 1, 0), (5, 2, "stall_blue", 2, 0), (3, 2, "toilets", 3, 0),
       (0, 0, "tree", 0, 0), (1, 0, "tree", 0, 0), (0, 1, "tree", 0, 0), (1, 2, "tree", 0, 0),
       (0, 6, "tree", 0, LAND_STEP), (0, 7, "pine", 0, LAND_STEP), (0, 5, "pine", 0, LAND_STEP),
       (2, 5, "pine", 0, 0), (3, 6, "tree", 0, 0), (2, 7, "pine", 0, 0), (7, 4, "pine", 0, 0),
       (3, 0, "bench", 2, 0), (5, 7, "bench", 3, 0), (3, 1, "lamp", 0, 0), (5, 4, "lamp", 0, 0), (3, 5, "lamp", 0, 0)]
    + [(5, j, "fence", 0, 0) for j in (0, 1)] + [(i, 2, "fence", 3, 0) for i in (6, 7)]
)
CAROUSEL_AT = (5, 5)
# guests walk back and forth on a path: (start x, start y, dx, dy, scheme, phase)
GUESTS = [(1.5, 3.5, 1, 0, "red", 0), (4.5, 0.6, 0, 1, "blue", 5), (6.2, 3.5, -1, 0, "yellow", 9),
          (4.5, 6.8, 0, -1, "red", 3)]
STEP = 3          # world units per frame; 16 frames out, 16 back -> 48 units, and the loop is seamless


def path_mask(i, j):
    return sum(bit for bit, (di, dj) in ((1, (-1, 0)), (2, (0, -1)), (4, (1, 0)), (8, (0, 1))) if (i + di, j + dj) in PATH)


def rotate_mask(mask, cam):
    """World kerb mask -> the mask of the same tile seen from camera `cam` (each quarter turn: bit k -> bit k-1)."""
    for _ in range(cam % 4):
        mask = sum(1 << ((k + 3) % 4) for k in range(4) if mask >> k & 1)
    return mask


def load_sheets(assets: Path):
    meta = json.loads((assets / "iso.json").read_text())["sprites"]
    return meta, {k: Image.open(assets / f"{k}.png").convert("RGBA") for k in meta}


def sprite(meta, sheets, name, col=0, row=0):
    m = meta[name]
    cw, ch = m["cell"]
    col %= m["rotations"]
    return sheets[name].crop((col * cw, row * ch, col * cw + cw, row * ch + ch)), m["origin"]


def scene(meta, sheets, cam: int = 0, frame: int = 0) -> Image.Image:
    W, H = TILE_W * N + 32, TILE_H * N + 150
    img = Image.new("RGBA", (W, H), BG)
    mx, my = to_screen(N * TILE / 2, N * TILE / 2, 0, cam)
    ox, oy = W // 2 - int(mx), H // 2 + 50 - int(my)

    def draw(name, wx, wy, z, col, row):
        s, (cx, cy) = sprite(meta, sheets, name, col, row)
        sx, sy = to_screen(wx, wy, z)
        stamp(img, s, ox + int(sx) - cx, oy + int(sy) - cy)

    for i in range(N):
        for j in range(N):
            cx, cy = footprint_corner(i, j, 1, 1, cam)
            if (i, j) in POND:
                draw("tile_water", cx, cy, 0, 0, (frame // 2) % WATER_FRAMES)
            elif (i, j) in PATH:
                draw("tile_path", cx, cy, 0, 0, rotate_mask(path_mask(i, j), cam))
            elif (i, j) not in HILL:
                draw("tile_grass", cx, cy, 0, 0, 0)

    items = []                                     # (depth, z, name, corner x, corner y, z, column, row)

    def add(name, i, j, fw, fd, orient, z, row=0):
        cx, cy = footprint_corner(i, j, fw, fd, cam)
        depth = cx + cy + (fw + fd) * TILE / 2     # view-space centre x + y
        items.append((depth, z, name, cx, cy, z, orient + cam, row))

    for i, j, name, orient, z in OBJECTS:
        add(name, i, j, 1, 1, orient, z)
    add("carousel", *CAROUSEL_AT, 2, 2, 0, 0, frame % CAROUSEL_FRAMES)
    for x0, y0, dx, dy, colour, phase in GUESTS:
        k = (frame + phase) % SCENE_FRAMES
        back = k >= SCENE_FRAMES // 2
        d = STEP * (SCENE_FRAMES - k if back else k)
        x, y = x0 * TILE + dx * d, y0 * TILE + dy * d
        sx, sy = (-dx, -dy) if back else (dx, dy)
        orient = {(1, 0): 0, (0, -1): 1, (-1, 0): 2, (0, 1): 3}[(sx, sy)]
        # the guest model stands at the middle of a 1x1 footprint: put that footprint's corner at (x - 16, y - 16)
        add(f"guest_{colour}", x / TILE - 0.5, y / TILE - 0.5, 1, 1, orient, 0, k % WALK_FRAMES)
    for depth, _, name, cx, cy, z, col, row in sorted(items, key=lambda t: (t[0], t[1])):
        draw(name, cx, cy, z, col, row)
    return img


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out" / "iso"
    assets = out / "assets" / "iso"
    if not (assets / "iso.json").exists():
        from build_all import build
        build(out, "iso")
    meta, sheets = load_sheets(assets)
    frames = [scene(meta, sheets, 0, f) for f in range(SCENE_FRAMES)]
    upscale(frames[0], 3).save(out / "iso_park.png")
    save_gif(frames, out / "iso_park.gif", ms=110, scale=2)
    for cam in range(4):
        upscale(scene(meta, sheets, cam, 0), 2).save(out / f"iso_park_cam{cam}.png")
    print("wrote", out / "iso_park.png", out / "iso_park.gif", "and iso_park_cam0..3.png")


if __name__ == "__main__":
    main()
