"""Parking tiles, vehicles and equipment. Roads and sidewalks use the park path mask
(1 -x, 2 -y, 4 +x, 8 +y). Bay rows: through, capped at the low end, capped at the
high end. Vehicle noses and the uphill lane point along +y at rotation zero.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from PIL import Image

from pxkit.iso import (LAND_STEP, TILE, Box, Convex, Cylinder, Ellipsoid, Model, flat, glow, h,
                       render, scheme, sheet, tile)
from pxkit.preview import upscale


# Ground. An integer-wide band in world space gives a two-pixel tread per scanline.
def asphalt(x, y):
    grain = h(x, y, 23)
    return 'tar', 3 if grain < 4 else 5 if grain > 96 else 4


def road(mask, crossing=False):
    def paint(x, y):
        # Union of a square junction and the enabled half-lanes. Every open
        # mouth has identical shoulders, regardless of the other three bits.
        radius = max(abs(x - 16), abs(y - 16))
        for bit, d, along in ((1, x, y), (2, y, x), (4, TILE - x, y), (8, TILE - y, x)):
            if mask & bit and d < 16:
                radius = min(radius, abs(along - 16))
                if abs(along - 16) < .5 and (d < 4 or (not crossing and mask in (5, 10) and d >= 12)):
                    return 'yellow', 2
        if radius > 13:
            return ('tar', 5) if radius > 14 else ('snow', 3)
        if crossing:
            run, across = (x, y) if mask == 5 else (y, x)
            if 9 < run < 23 and 5 < across < 27 and (across - 5) % 4 < 2:
                return 'snow', 2
        return asphalt(x, y)
    return paint


def bay(axis, cap):
    def paint(x, y):
        run, across = (x, y) if axis == 'x' else (y, x)
        d = run if cap == 1 else TILE - run
        if cap and d < 2:
            return 'tar', 5
        if min(across, TILE - across) < 1 or (cap and d < 3):
            return 'snow', 2
        if cap and 5 < d < 6 and 8 < across < 24:
            return 'yellow', 2
        return asphalt(x, y)
    return paint


def sidewalk(mask):
    def paint(x, y):
        for bit, d, along in ((1, x, y), (2, y, x), (4, TILE - x, y), (8, TILE - y, x)):
            if not mask & bit and d < 4:
                if d < 1:
                    return 'tar', 5
                if d > 3 or along % 8 < 1:
                    return 'iron', 3
                return 'snow', 1 if d < 2 else 3
        if y % 8 < 1 or (x + 8 * int(y // 8)) % 16 < 1:
            return 'iron', 3
        return 'iron', 1 if h(x, y, 53) < 8 else 2
    return paint


def verge(x, y):
    cluster = h(x // 3, y // 3, 29)
    v = h(x, y, 30)
    if cluster < 5 and v < 18:
        return 'cream', 1
    if cluster < 20 and v < 60:
        return 'turf', 1 if v < 8 else 2
    return 'turf', 2 if v < 10 else 4 if v > 90 else 3


def ground():
    return {
        'parking_road': [tile(road(m)) for m in range(16)],
        'parking_sidewalk': [tile(sidewalk(m)) for m in range(16)],
        'parking_asphalt': [tile(asphalt)],
        **{f'parking_bay_{axis}': [tile(bay(axis, cap)) for cap in range(3)] for axis in 'xy'},
        'parking_crosswalk': [tile(road(m, crossing=True)) for m in (5, 10)],
        'parking_verge': [tile(verge)],
    }


# Vehicles. Only the enamel uses red; the fixed lenses use their own ramps.
PAINTS = ('red', 'blue', 'yellow', 'teal', 'purple', 'orange', 'snow')
VEHICLES = ('hatchback', 'sedan', 'van', 'shuttle', 'pickup')


def glass(u, z, shade):
    streak = (u - z * .55) % 12
    if streak < 2:
        return 'lake', 1 if streak < 1 else 2
    return 'lake', 4 if shade <= 3 else 5


def cabin(kind, x0, y0, y1, sill, roof, rear, front):
    """Taper the two windscreens independently; keep the pillars in model space."""
    def glazing(p, n, s):
        x, y, z = p
        if n[2] == 1 or z > roof - 1 or z < sill + .5:
            return 'red', s
        if n[0]:
            lo = y0 + (z - sill) * rear / height
            hi = y1 - (z - sill) * front / height
            if y < lo + 1 or y > hi - 1:
                return 'red', s
            if kind == 'van' and y < y1 - 10:
                return 'red', s + (1 if y1 - y < 11 or z < sill + 2 else 0)
            if kind == 'shuttle' and (y - y0) % 8 < 1.5:
                return 'iron', 6
            if kind in ('hatchback', 'sedan') and abs(y - (y0 + y1) / 2) < 1:
                return 'iron', 6
        elif abs(x - 16) > 15 - x0 or (n[1] < 0 and kind == 'van' and abs(x - 16) < 1):
            return 'red', s
        return glass(y if n[0] else x, z, s)

    height = roof - sill
    return Convex([(-1, 0, 0, -x0), (1, 0, 0, 32 - x0), (0, 0, -1, -sill), (0, 0, 1, roof),
                   (0, -height, rear, rear * sill - y0 * height),
                   (0, height, front, front * sill + y1 * height)],
                  (x0, y0, sill, 32 - x0, y1, roof), glazing)


def vehicle(kind, frame):
    # Half-width, end inset, belt height, roof height, glass extents and rake.
    half, end, sill, roof, back, nose, rear, front = {
        'hatchback': (8, 4, 8, 15, 5, 23, 2, 4),
        'sedan': (8, 2, 8, 14, 7, 23, 4, 4),
        'van': (9, 2, 9, 20, 2, 27, 0, 3),
        'shuttle': (10, 4, 10, 22, 4, 59, 0, 2),
        'pickup': (9, 2, 9, 16, 14, 25, 0, 3),
    }[kind]
    depth = 64 if kind == 'shuttle' else 32
    left, right, tail, head = 16 - half, 16 + half, end, depth - end
    signal = frame % 2

    def enamel(p, n, s):
        x, y, z = p
        if n[1]:
            off = abs(x - 16)
            if n[1] < 0 and sill - 4 < z < sill - .5 and half - 6 < off <= half - 2:
                return ('blood', 1) if sill - 3.5 < z < sill - 1 and off > half - 5 else ('iron', 6)
            if sill - 3.5 < z < sill - 1:
                if off > half - 2:
                    return 'amber', 1 if signal else 4
                if off > half - 5:
                    return 'cream', 1
                if n[1] > 0:
                    return 'iron', 6
                if off < 2.5:
                    return 'iron', 1
            if n[1] < 0 and kind == 'van' and off < .5:
                return 'red', 6
        if n[0] and kind == 'shuttle' and 6 < z < 8:
            return 'iron', 1
        return 'red', s

    parts = [Box(left + 1, tail, 2, right - 1, head, 4, flat('iron', 2)),
             Box(left, tail, 4, right, head, sill, enamel),
             cabin(kind, left + 1, back, nose, sill, roof, rear, front)]
    for y in (tail - .75, head - .25):
        parts.append(Box(left + 1, y, 3, right - 1, y + 1, 4.5, flat('iron')))
    for x, sign in ((left, -1), (right, 1)):
        for y in (tail + (8 if depth == 64 else 5), head - (9 if depth == 64 else 5)):
            radius = 4 if kind in ('pickup', 'shuttle') else 3.5
            parts += [Ellipsoid(x, y, radius, 1.8, radius, radius, glow('iron', 6)),
                      Ellipsoid(x + 1.7 * sign, y, radius, .6, 1.7, 1.7, flat('iron', -1))]
    if kind == 'pickup':
        def liner(p, n, s):
            return 'iron', 6 if int(p[0]) % 3 == 0 else 5
        parts.append(Box(left + 2, tail + 2, sill, right - 2, back - 1, sill + .2, liner))
        for x in (left, right - 2):
            parts.append(Box(x, tail, sill, x + 2, back, sill + 1, flat('red')))
    if kind == 'shuttle':
        parts += [Box(10, 18, roof, 22, 33, roof + 2, flat('iron', -1)),
                  Box(12, 20, roof + 2, 20, 26, roof + 2.5, flat('iron', 2)),
                  Box(10, 56, roof - 3, 22, 58, roof, flat('iron', 3))]
    if kind == 'hatchback':
        parts.append(Box(left, 4, roof - 1, right, 9, roof, flat('red')))
    return Model(TILE, depth, roof + 3, parts)


# Parking furnishings.
def ticket_gate(frame):
    # A rigid rotating prism; local axes u (along arm) and v (thickness).
    angle = (0, 45, 90, 45)[frame % 4]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    u0, v0 = 13 * c + 9 * s, -13 * s + 9 * c

    def stripes(p, n, shade):
        u = p[0] * c + p[2] * s - u0
        return ('red' if int(u // 3) % 2 else 'snow'), shade - 1

    def kiosk(p, n, shade):
        x, y, z = p
        if 8 < z < 16:
            u = x if n[1] else y
            if (n[1] and 3 < u < 10) or (n[0] and 8 < u < 19):
                return 'lake', 1 if (u - z * .55) % 10 < 2 else 5
        return ('blue' if z < 3 or 6 < z < 8 else 'snow'), shade

    return Model(TILE, TILE, 28, [
        Box(1, 6, 0, 12, 22, 1, flat('snow', 1)),
        Box(2, 7, 1, 11, 20, 17, kiosk),
        Box(1, 6, 17, 12, 21, 20, flat('blue')),
        Box(3, 8, 20, 10, 19, 21, flat('snow')),
        Box(5, 12, 21, 8, 15, 24, glow('turf' if angle == 90 else 'red', 2)),
        Box(10, 8, 7, 13, 19, 8, flat('snow')),
        Box(11, 21, 0, 15, 26, 11, flat('blue')),
        Box(11, 21, 11, 15, 26, 13, glow('turf' if angle == 90 else 'red', 2)),
        Convex([(0, -1, 0, -23), (0, 1, 0, 25), (-c, 0, -s, -u0), (c, 0, s, u0 + 18),
                (s, 0, -c, 1 - v0), (-s, 0, c, 1 + v0)], (12, 23, 8, 32, 25, 28), stripes),
    ])


def pay_machine():
    return Model(TILE, TILE, 22, [
        Box(10, 11, 0, 22, 21, 2, flat('iron', 1)),
        Box(11, 12, 2, 21, 20, 20, flat('blue')),
        Box(10, 11, 19, 22, 22, 22, flat('yellow')),
        Box(12, 19, 12, 20, 21, 18, flat('iron', 2)),
        Box(13, 21, 13, 19, 21.5, 17, glow('teal', 2)),
        Box(12, 20, 8, 17, 21, 10, flat('iron', 2)),
        Box(18, 20, 8, 20, 21, 10, glow('yellow')),
        Box(13, 20, 4, 19, 21, 6, flat('iron', -1)),
    ])


def sign():
    def face(p, n, s):
        x, y, z = p
        if n[1] == 1 and abs(x - 16) < 7 and 16 < z < 27:
            # A simple windscreen and two wheels within a blue field.
            dx = abs(x - 16)
            if (19 < z < 22 and dx < 5) or (22 <= z < 24 and dx < 3) or (18 < z <= 19 and 2 < dx < 4):
                return 'snow', 1
            return 'blue', 4
        return 'iron', s - 1
    return Model(TILE, TILE, 28, [Cylinder(16, 16, 3, 0, 2, flat('iron', 1)),
                                 Cylinder(16, 16, 1.2, 2, 20, flat('iron')),
                                 Box(8, 15, 15, 24, 17, 28, face)])


def wheel_stop():
    def concrete(p, n, s):
        return ('yellow' if 6 < abs(p[0] - 16) < 9 else 'iron'), s
    return Model(TILE, TILE, 3, [Box(5, 26, 0, 27, 30, 2, concrete),
                                 Box(6, 27, 2, 26, 29, 3, concrete)])


def lamp():
    return Model(TILE, TILE, 42, [
        Cylinder(16, 16, 3, 0, 3, flat('iron', 1)),
        Cylinder(16, 16, 2, 3, 8, flat('yellow')),
        Cylinder(16, 16, 1.3, 8, 39, flat('iron')),
        Box(15, 15, 38, 17, 26, 40, flat('iron')),
        Box(13, 22, 37, 19, 31, 40, glow('yellow')),
        Box(12, 21, 40, 20, 32, 42, flat('iron')),
    ])


def charger():
    return Model(TILE, TILE, 23, [
        Box(9, 11, 0, 23, 21, 2, flat('iron', 1)),
        Box(11, 13, 2, 20, 19, 22, flat('snow')),
        Box(10, 12, 12, 21, 20, 21, flat('teal')),
        Box(12, 20, 15, 19, 21, 19, glow('iron', 6)),
        Box(13, 21, 16, 17, 21.5, 18, glow('turf', 1)),
        Box(11, 13, 21, 20, 19, 23, flat('teal', -1)),
        Box(19, 15, 5, 25, 17, 7, flat('iron', 2)),
        Box(23, 15, 7, 25, 17, 15, flat('iron', 2)),
        Box(20, 14, 14, 25, 18, 17, flat('iron', 1)),
    ])


def planter():
    def leaves(p, n, s):
        return 'turf', s + (h(p[0] // 2, (p[1] + p[2]) // 3, 63) < 24)
    return Model(TILE, TILE, 35, [
        Box(7, 7, 0, 25, 25, 4, flat('iron')),
        Box(6, 6, 4, 26, 26, 6, flat('snow')),
        Box(8, 8, 6, 24, 24, 6.2, glow('soil', 5)),
        Cylinder(16, 16, 1.8, 6, 23, flat('wood', 1)),
        Ellipsoid(12, 16, 21, 6, 7, 7, leaves),
        Ellipsoid(19, 17, 22, 7, 7, 8, leaves),
        Ellipsoid(15, 15, 28, 6, 6, 7, leaves),
    ])


def garage_ramp():
    rise = LAND_STEP / (2 * TILE)

    def surface(p, n, s):
        x, y, z = p
        if not n[2]:
            return 'iron', s + (z < rise * y - 3)
        if 3 < min(x, 32 - x) < 4:
            return 'snow', 2
        if abs(x - 16) < 7 and (y + abs(x - 16)) % 20 < 3:
            return 'yellow', 2
        return asphalt(x, y)

    def guard(p, n, s):
        x, y, z = p
        if n[2] or z > rise * y + 3:
            return ('yellow', 2) if int(y // 5) % 2 else ('tar', 6)
        if z < rise * y:
            return 'iron', s + (1 if y % 16 < 1 or z < 2 else 0)
        return 'iron', s - 1

    def wedge(x0, x1, lip, mat):
        return Convex([(-1, 0, 0, -x0), (1, 0, 0, x1), (0, -1, 0, 0), (0, 1, 0, 64),
                       (0, 0, -1, 0), (0, -rise, 1, lip)], (x0, 0, 0, x1, 64, LAND_STEP + lip), mat)

    return Model(TILE, 2 * TILE, LAND_STEP + 4,
                 [wedge(0, 2, 4, guard), wedge(30, 32, 4, guard), wedge(2, 30, 0, surface)], outline=False)


def garage_floor():
    def pillar(p, n, s):
        if 3 < p[2] < 8:
            return ('yellow', 3) if (p[0] + p[1] + p[2]) % 6 < 3 else ('tar', 6)
        return 'iron', s

    def deck(p, n, s):
        if n[2]:
            return asphalt(*p[:2])
        return 'iron', s + (p[2] < LAND_STEP - 2)

    posts = [Box(x, y, 0, x + 4, y + 4, LAND_STEP - 3, pillar) for x in (1, 27) for y in (1, 27)]
    return Model(TILE, TILE, LAND_STEP, posts + [Box(0, 0, LAND_STEP - 3, 32, 32, LAND_STEP, deck)], outline=False)


def catalogue():
    entries = {}
    for kind in VEHICLES:
        frames = [vehicle(kind, f) for f in range(2)]
        for paint in PAINTS:
            remap = None if paint == 'red' else scheme('red', paint)
            entries[f'parking_{kind}_{paint}'] = (frames, 4, (1, frames[0].d // TILE), remap)
    entries['parking_ticket_gate'] = ([ticket_gate(f) for f in range(4)], 4, (1, 1), None)
    for build in (pay_machine, sign, wheel_stop, lamp, charger, planter, garage_ramp, garage_floor):
        model = build()
        entries[f'parking_{build.__name__}'] = ([model], 4, (1, model.d // TILE), None)
    return entries


def preview():
    # Group the views and colour swatches; crop only in this contact sheet.
    rows = []
    entries = catalogue()
    for frames, views, _, remap in entries.values():
        count = 1 if remap else views
        img, (w, hgt), _ = sheet(frames[0], count, frames=frames if not remap else None, remap=remap)
        if remap:
            rows[-1].append(img)
        else:
            cells = [img.crop((x, y, x + w, y + hgt)) for y in range(0, img.height, hgt)
                     for x in range(0, img.width, w)]
            rows.append(cells)
            if len(frames) == 2:
                rows.append([])
    ground_tiles = ground()
    tiles = [im for variants in ground_tiles.values() for im in variants]
    rows.extend(tiles[i:i + 8] for i in range(0, len(tiles), 8))
    boxes = [[im.crop(im.getbbox()) for im in row] for row in rows]
    width = max(sum(im.width + 8 for im in row) for row in boxes)
    height = sum(max(im.height for im in row) + 7 for row in boxes)
    canvas = Image.new('RGBA', (width, height), (36, 32, 58, 255))
    y = 3
    for row in boxes:
        base = y + max(im.height for im in row)
        x = 4
        for im in row:
            canvas.alpha_composite(im, (x, base - im.height))
            x += im.width + 8
        y = base + 7
    # Full-scale lot in the negative space beside the single-tile props. Check
    # road seams and the shared origin of bays and parked vehicles in context.
    objects = {(0, 0): 'planter', (0, 1): 'charger', (0, 3): 'lamp', (0, 4): 'sign',
               (1, 0): 'hatchback_teal', (1, 1): 'sedan_yellow', (1, 3): 'pickup_red',
               (2, 4): 'ticket_gate', (3, 0): 'van_snow', (3, 2): 'sedan_blue',
               (3, 3): 'hatchback_purple', (4, 1): 'pay_machine', (4, 4): 'planter'}
    ox, oy = width - 175, sum(max(im.height for im in row) + 7 for row in boxes[:11]) + 38
    for i in range(5):
        for j in range(5):
            if i in (0, 4):
                key, index = ('verge', 0) if j in (0, 4) else ('sidewalk', 10)
            elif i == 2:
                key, index = ('crosswalk', 1) if j == 2 else ('road', 10)
            else:
                key, index = 'bay_x', 1 if i == 1 else 2
            canvas.alpha_composite(ground_tiles['parking_' + key][index], (ox + 32 * (j - i) - 32, oy + 16 * (i + j)))
    for (i, j), key in sorted(objects.items(), key=lambda pair: sum(pair[0])):
        frames, _, _, remap = entries['parking_' + key]
        view = 3 if i == 1 else 1 if i == 3 else 0
        img, (cx, cy) = render(frames[0], view, remap=remap)
        canvas.alpha_composite(img, (ox + 32 * (j - i) - cx, oy + 16 * (i + j) - cy))
    dest = Path('/tmp/orca-px/parking/preview.png')
    dest.parent.mkdir(exist_ok=True, parents=True)
    upscale(canvas, 3).save(dest)


if __name__ == '__main__':
    preview()
