"""Parking art invariants. Run from kit: python -I tests/test_iso_parking.py."""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / 'examples'))

from iso_parking import PAINTS, VEHICLES, catalogue, ground, ticket_gate, vehicle
from pxkit.iso import LAND_STEP, TILE, ground_point, render, sheet
from pxkit.iso import PALETTE
from pxkit.palette import palette_rgb_set

PAL = palette_rgb_set(PALETTE)


def colors(img):
    inks = set()
    for _, (r, g, b, a) in img.getcolors(256):
        assert a in (0, 255)
        if a:
            inks.add((r, g, b))
    assert inks and inks <= PAL
    return inks


def test_ground():
    tiles = ground()
    for name, rows in tiles.items():
        assert len(set.union(*(colors(im) for im in rows))) <= 24, name
        for im in rows:
            assert im.size == (64, 32)
            assert im.getchannel('A').histogram()[255] == TILE * TILE

    # Classify the actual raster at each mouth. Each edge has one sample per
    # world unit; grain may vary, but matching connectors must have the same ink bands.
    samples = []
    for py in range(32):
        for px in range(64):
            x, y = ground_point(px - 31.5, py + .5)
            if 0 <= x < 32 and 0 <= y < 32:
                samples.append((x, y, (px, py)))
    for key, masks in [('parking_road', range(16)), ('parking_crosswalk', (5, 10)), ('parking_sidewalk', range(16))]:
        for mask, im in zip(masks, tiles[key], strict=True):
            for bit in (1, 2, 4, 8):
                for x, y, pixel in samples:
                    across, depth = (y, x) if bit in (1, 4) else (x, y)
                    if (depth if bit < 4 else 32 - depth) >= 1:
                        continue
                    ink = im.getpixel(pixel)[:3]
                    if key == 'parking_sidewalk':
                        if 4 <= across < 28:
                            assert (ink != PALETTE['tar5']) == bool(mask & bit)
                    elif not mask & bit or min(across, 32 - across) < 2:
                        assert ink == PALETTE['tar5']
                    elif min(across, 32 - across) < 3:
                        assert ink == PALETTE['snow3']
                    elif abs(across - 16) < .5:
                        assert ink == PALETTE['yellow2']
                    else:
                        assert ink in (PALETTE['tar3'], PALETTE['tar4'], PALETTE['tar5'])
    for axis in 'xy':
        through, low, high = tiles[f'parking_bay_{axis}']
        for x, y, pixel in samples:
            run, across = (x, y) if axis == 'x' else (y, x)
            assert (through.getpixel(pixel)[:3] == PALETTE['snow2']) == (min(across, 32 - across) < 1)
            if 4 < across < 28:
                for im, d in ((low, run), (high, 32 - run)):
                    assert (im.getpixel(pixel)[:3] == PALETTE['snow2']) == (2 < d < 3)


def test_sheets():
    entries = catalogue()
    red = {}
    for name, (frames, views, footprint, remap) in entries.items():
        first = frames[0]
        assert all((m.w, m.d, m.height) == (footprint[0] * TILE, footprint[1] * TILE, first.height) for m in frames)
        img, (w, h), (ox, oy) = sheet(first, views, frames=frames, remap=remap)
        inks = colors(img)
        assert len(inks) <= 24, (name, len(inks))
        assert img.size == (w * views, h * len(frames)) and 0 < ox < w and 0 < oy < h
        family, paint = name.rsplit('_', 1)
        if paint == 'red':
            red[family] = img
        if remap:
            assert paint in PAINTS and family in red
            swap = {PALETTE[f'red{i}'] + (255,): PALETTE[f'{paint}{i}'] + (255,) for i in range(1, 7)}
            base = red[family]
            assert base.tobytes() != img.tobytes()
            source, target = base.load(), img.load()
            assert base.size == img.size
            for y in range(img.height):
                for x in range(img.width):
                    a = source[x, y]
                    assert swap.get(a, a) == target[x, y], (name, x, y)
        for r in range(views):
            cell = img.crop((r * w, 0, (r + 1) * w, h))
            x0, y0, x1, y1 = cell.getbbox()
            assert 0 < x0 < x1 < w and 0 < y0 < y1 < h, name
    assert entries['parking_garage_ramp'][2] == (1, 2)
    floor = entries['parking_garage_floor'][0][0]
    ramp = entries['parking_garage_ramp'][0][0]
    for model, length in ((floor, TILE), (ramp, 2 * TILE)):
        # At the elevated end the road surface meets the deck, without an extra lip.
        hits = (part.hit((16 - LAND_STEP, length - LAND_STEP, 0), (1, 1, 1)) for part in model.parts)
        assert max(hit[0] for hit in hits if hit) == LAND_STEP


def test_vehicle_paint_and_lights():
    entries = catalogue()
    for kind in VEHICLES:
        frames, views, footprint, _ = entries[f'parking_{kind}_red']
        assert (views, len(frames), footprint) == (4, 2, (1, 2 if kind == 'shuttle' else 1))
        for r in range(4):
            base, _ = render(frames[0], r)
            assert base.tobytes() == render(vehicle(kind, 2), r)[0].tobytes()
            lit = render(frames[1], r)[0]
            assert base.tobytes() != lit.tobytes(), (kind, r)
            assert PALETTE['amber1'] in colors(lit)
            assert PALETTE['cream1' if r < 2 else 'blood1'] in colors(base), (kind, r)


def test_barrier_loop():
    frames, views, _, _ = catalogue()['parking_ticket_gate']
    assert (len(frames), views) == (4, 4)
    for r in range(4):
        closed, raising, opened, lowering = [render(m, r)[0] for m in frames]
        assert len({im.tobytes() for im in (closed, raising, opened)}) == 3
        assert raising.tobytes() == lowering.tobytes()
        assert closed.tobytes() == render(ticket_gate(4), r)[0].tobytes()
        assert PALETTE['turf2'] in colors(opened) and PALETTE['turf2'] not in colors(closed)


if __name__ == '__main__':
    test_ground()
    test_sheets()
    test_vehicle_paint_and_lights()
    test_barrier_loop()
    print('PARKING OK')
