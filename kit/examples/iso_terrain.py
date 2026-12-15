"""One-tile hills, banks and footways. Run directly for a 3x contact sheet.

terrain_land row = raised corners, one 16-unit step each. Bits 1,2,4,8 are
N (0,0), E (0,32), S (32,32), W (32,0). Camera c sends bit k to (k+c)%4:
row = ((mask << c) | (mask >> (4-c))) & 15. terrain_steep has two diagonals
N-S and E-W in both directions: row (high_corner_index+c)%4, heights 32 at
that corner, 16 either side, 0 opposite. All origins are at base elevation.
Stack cliff faces every 16 units below the land; they have no top of their own.

Shore bits mark land neighbours, queue and pavement bits mark open exits.
As in iso_park.path, their order is -x,-y,+x,+y: rotate RIGHT by c instead.
Stairs and ramps rise towards +x in view 0; use tile_path for level tar.
"""
from __future__ import annotations

import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

from iso_park import BG, grass, path, water
from pxkit.iso import LAND_STEP, TILE, Box, Convex, Model, flat, h, ramp, sheet, tile
from pxkit.preview import upscale


CORNERS = ((0, 0), (0, TILE), (TILE, TILE), (TILE, 0))


def corner_mask(mask, cam):
    c = cam % 4
    return ((mask << c) | (mask >> (4 - c))) & 15


def _strata(rock, along, z, shade):
    # Stagger fractures and ledges; the pattern repeats at block boundaries.
    layer = int(z // 4)
    grain = h(along, z, 34)
    if rock:
        seam = (int(along) + 5 * layer + int(z) % 4 // 2) % 11
        if seam == 0 or int(z) % 4 == 3:
            return "iron", shade + 1 + (grain < 15)
        return "iron", shade - (int(z) % 4 == 2 or grain < 12) + (grain > 89)
    vein = (int(z) + h(along // 6, 0, 35) % 3) % 8
    return "soil", shade + (vein < 2) + (grain < 8) - (grain > 90 or vein == 2)


def cliff(rock=False):
    def paint(p, n, s):
        if not n[2]:
            return _strata(rock, p[0] + p[1] - TILE, p[2], s)
    return Model(TILE, TILE, LAND_STEP, [Box(0, 0, 0, TILE, TILE, LAND_STEP, paint)], outline=False)


def _facet(a, b, za, zb, centre):
    # The triangle from edge AB to the tile centre. Inward is perpendicular
    # to AB. This fan keeps saddles symmetric, with no preferred diagonal.
    dx, dy = (b[0] - a[0]) // TILE, (b[1] - a[1]) // TILE
    along, inward = (zb - za) / TILE, (2 * centre - za - zb) / TILE
    gx, gy = along * dx + inward * dy, along * dy - inward * dx
    intercept = za - gx * a[0] - gy * a[1]
    planes = []
    for u, v in ((a, b), (b, (16, 16)), ((16, 16), a)):
        nx, ny = u[1] - v[1], v[0] - u[0]
        planes.append((nx, ny, 0, nx * u[0] + ny * u[1]))
    # A sub-pixel base lets rays hit even the flat z=0 triangles. At a
    # shared 1:1 edge, the exiting ray owns the pixel, not the entering one.
    planes += [(0, 0, -1, 1 / 16), (-gx, -gy, 1, intercept)]

    def paint(p, n, s):
        x, y, z = p
        if n[2]:
            return "turf", grass(x, y)[1] + s - 2
        depth = intercept + gx * x + gy * y - z
        if depth < 2 + (h(x + y, 0, 36) < 30):
            return "turf", s + 1
        if depth < 4:
            return "soil", s + 2
        return _strata(False, x + y - TILE, z, s)

    return Convex(planes, (0, 0, -1 / 16, TILE, TILE, max(za, zb, centre)), paint)


def land(mask):
    heights = [LAND_STEP * ((mask >> i) & 1) for i in range(4)]
    return _hill(heights, LAND_STEP)


def steep(high):
    return _hill([LAND_STEP * (2, 1, 0, 1)[(i - high) % 4] for i in range(4)], 2 * LAND_STEP)


def _hill(z, height):
    centre = sum(z) / 4
    parts = [_facet(CORNERS[i - 1], CORNERS[i], z[i - 1], z[i], centre) for i in range(4)]
    return Model(TILE, TILE, height, parts, outline=False)


def shore(mask):
    lake = water(0)

    def paint(x, y):
        distance = min((d for bit, d in ((1, x), (2, y), (4, TILE - x), (8, TILE - y))
                        if mask & bit), default=TILE)
        grain = h(x, y, 37)
        tide = distance + (h((x + y) // 4, 0, 38) % 3 - 1) * .75
        if distance < 1.5:
            return "soil", 3 + (grain < 26)
        if tide < 5:
            return ("soil", 2) if grain < 14 else ("cream", 2 if tide < 4 else 3)
        if tide < 6.5:
            return ("snow", 1) if grain < 72 else ("lake", 1)
        if tide < 9:
            return "lake", 1 if grain < 14 else 2
        return lake(x, y)
    return paint


def paving(style, mask):
    if style == "tar":
        return path(mask)

    def paint(x, y):
        for bit, d in ((1, x), (2, y), (4, TILE - x), (8, TILE - y)):
            if not mask & bit and d < 3:
                return "cream", 1 if d < 2 else 5
        row = int(y) // 4
        run = int(x) + 4 * (row % 2)
        if int(y) % 4 == 0 or run % 8 == 0:
            return "cream", 4
        return "cream", 2 + (h(run // 8, row, 39) < 32)
    return paint


def queue(style, mask):
    floor = paving(style, mask)
    parts = [Box(0, 0, -.125, TILE, TILE, 0, lambda p, n, s: floor(*p[:2]))]
    # Shared corner posts keep the same mouth width through turns and tees.
    posts = {(x, y) for x in (2, 30) for y in (2, 30)}
    for bit, x, y, dx, dy in ((1, 2, 2, 0, 28), (2, 2, 2, 28, 0),
                             (4, 30, 2, 0, 28), (8, 2, 30, 28, 0)):
        if mask & bit:
            continue
        posts.add((x + dx // 2, y + dy // 2))
        for z in (4, 9):
            parts.append(Box(x - .75, y - .75, z, x + dx + .75, y + dy + .75,
                             z + 1.5, flat("iron", -1 if z == 9 else 1)))
    for x, y in sorted(posts):
        parts += [Box(x - 1, y - 1, 0, x + 1, y + 1, 11, flat("iron", 1)),
                  Box(x - 1.5, y - 1.5, 10, x + 1.5, y + 1.5, 12, flat("yellow"))]
    return Model(TILE, TILE, 12, parts, outline=False, contact_shadows=True)


def slope(style):
    floor = paving(style, 5)

    def paint(p, n, s):
        if n[2]:
            colour, tone = floor(*p[:2])
            return colour, tone + s - 2
        if p[2] > p[0] / 2 - 3:
            return style, s + 1
        return _strata(False, p[0] + p[1] - TILE, p[2], s)

    return Model(TILE, TILE, LAND_STEP, [ramp(0, 0, TILE, TILE, 0, 0, LAND_STEP, paint)], outline=False)


def stairs(style):
    def paint(p, n, s):
        x, y, z = p
        if n[2]:
            if min(y, TILE - y) < 3:
                return style, 1
            return style, 3 if style == "tar" or int(y) % 8 == 0 else 2
        if z > x / 2 - 3:
            return style, s + 1
        return _strata(True, x + y - TILE, z, s)

    # Half-treads at both ends meet level paving at exactly 0 and 16.
    parts = [Box(max(0, 4 * i - 2), 0, -.125, min(TILE, 4 * i + 2), TILE, 2 * i, paint)
             for i in range(9)]
    for y in (2, 30):
        for x in (2, 16, 30):
            z = x // 2
            parts.append(Box(x - 1, y - 1, z - 1, x + 1, y + 1, z + 10, flat("iron", 1)))
        rail = ramp(0, y - 1, TILE, y + 1, 0, 11, 27, flat("iron", -1))
        rail.planes.append((.5, 0, -1, -9))
        parts.append(rail)
    return Model(TILE, TILE, 27, parts, outline=False, contact_shadows=True)


VARIANT_ROWS = ("terrain_land", "terrain_steep", "terrain_queue_tar", "terrain_queue_cream")

def catalogue():
    entries = {
        "terrain_land": ([land(m) for m in range(16)], 1, (1, 1), None),
        "terrain_steep": ([steep(i) for i in range(4)], 1, (1, 1), None),
        "terrain_cliff_soil": ([cliff()], 1, (1, 1), None),
        "terrain_cliff_rock": ([cliff(True)], 1, (1, 1), None),
    }
    for style in ("tar", "cream"):
        entries[f"terrain_slope_{style}"] = ([slope(style)], 4, (1, 1), None)
        entries[f"terrain_stairs_{style}"] = ([stairs(style)], 4, (1, 1), None)
        entries[f"terrain_queue_{style}"] = ([queue(style, m) for m in range(16)], 1, (1, 1), None)
    return entries


def ground():
    return {"terrain_shore": [tile(shore(m)) for m in range(16)],
            "terrain_path_cream": [tile(paving("cream", m)) for m in range(16)]}


def preview():
    rows = []
    for frames, rot, _, remap in catalogue().values():
        img, (w, ht), _ = sheet(frames[0], rot, frames, remap=remap)
        cells = [img.crop((x, y, x + w, y + ht)) for y in range(0, img.height, ht)
                 for x in range(0, img.width, w)]
        if len(cells) <= 4 and rows and len(rows[-1]) + len(cells) <= 8:
            rows[-1].extend(cells)
        else:
            rows.extend(cells[i:i + 8] for i in range(0, len(cells), 8))
    for variants in ground().values():
        rows.extend(variants[i:i + 8] for i in range(0, len(variants), 8))
    heights = [max(im.height for im in row) + 6 for row in rows]
    canvas = Image.new("RGBA", (8 * 72, sum(heights)), BG)
    base = -3
    for row, height in zip(rows, heights):
        base += height
        for i, im in enumerate(row):
            canvas.alpha_composite(im, (i * 72 + 3, base - im.height))
    dest = Path("/tmp/orca-px/terrain/preview.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    upscale(canvas, 3).save(dest)


if __name__ == "__main__":
    preview()
