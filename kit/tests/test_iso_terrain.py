"""Terrain sheet and placement invariants: python -I tests/test_iso_terrain.py."""
from __future__ import annotations

import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "examples"))

from iso_terrain import catalogue, cliff, corner_mask, ground, land, queue, steep
from pxkit.iso import LAND_STEP, TILE, render, sheet, to_screen
from pxkit.iso import PALETTE
from pxkit.palette import palette_rgb_set


def pixels(model, rot=0):
    img, (ox, oy) = render(model, rot)
    return {(x - ox, y - oy): img.getpixel((x, y))[:3] for y in range(img.height)
            for x in range(img.width) if img.getpixel((x, y))[3]}


def test_rotation():
    # Project the four world corners independently of bit arithmetic.
    corners = ((0, 0), (0, TILE), (TILE, TILE), (TILE, 0))
    views = [pixels(land(mask)).keys() for mask in range(16)]
    diagonals = [pixels(steep(i)).keys() for i in range(4)]
    for cam in range(4):
        projected = [to_screen(x - 16, y - 16, 0, cam) for x, y in corners]
        for mask in range(16):
            expected = sum(1 << [(0, -16), (32, 0), (0, 16), (-32, 0)].index(p)
                           for i, p in enumerate(projected) if mask & (1 << i))
            assert corner_mask(mask, cam) == expected
            assert pixels(land(mask), cam).keys() == views[expected], (cam, mask)
        for i in range(4):
            assert pixels(steep(i), cam).keys() == diagonals[(i + cam) % 4]


def test_seams():
    turf = {PALETTE[f"turf{i}"] for i in range(1, 7)}
    tiles = [pixels(land(m)) for m in range(16)]
    # For each matching pair, composite back then front at their map origins.
    # Every column of the shared edge must switch to the front tile on the
    # first pixel past its projected height, with no exposed dirt or sky.
    for dx, dy, far, near in ((TILE, 0, (8, 4), (1, 2)), (0, TILE, (2, 4), (1, 8))):
        sx, sy = to_screen(dx, dy)
        for m, back in enumerate(tiles):
            heights = tuple(LAND_STEP if m & bit else 0 for bit in far)
            for n, front in enumerate(tiles):
                if heights != tuple(LAND_STEP if n & bit else 0 for bit in near):
                    continue
                for col in range(TILE):
                    u = col + .5
                    x = col - TILE if dx else TILE - 1 - col
                    edge = sy + u / 2 - (heights[0] + (heights[1] - heights[0]) * u / TILE)
                    first = int(edge + .5)
                    # At the diamond tips the whole projected facet may fit
                    # between pixel centres. Bound the strip by its outer edges.
                    start = (TILE - u) / 2 - (heights[0] * (TILE - u) + (16 if m & 1 else 0) * u) / TILE
                    end = sy + TILE - u / 2 - (heights[1] * u + (16 if n & 4 else 0) * (TILE - u)) / TILE
                    assert (x - sx, first - 1 - sy) not in front, (m, n, x, edge)
                    for y in range(math.floor(start + .5), math.floor(end + .5)):
                        colour = back.get((x, y)) if y < first else front.get((x - sx, y - sy))
                        assert colour in turf, (m, n, x, y, start, edge, end)


def test_stacking():
    top = {(x, y - LAND_STEP) for x, y in pixels(land(0))}
    block = pixels(land(15)).keys()
    for rock in (False, True):
        sides = pixels(cliff(rock)).keys()
        assert sides == block - top
        assert sides.isdisjoint((x, y + LAND_STEP) for x, y in sides)


def test_contact_shadows():
    model = queue("cream", 5)
    shaded = pixels(model)
    model.contact_shadows = False
    unshaded = pixels(model)
    assert shaded.keys() == unshaded.keys()
    darker = {PALETTE[f"{ramp}{i}"]: PALETTE[f"{ramp}{i+1}"]
              for ramp in ("cream", "iron") for i in range(1, 6)}
    changes = [(unshaded[p], col) for p, col in shaded.items() if unshaded[p] != col]
    assert any(a == PALETTE["cream2"] for a, b in changes)
    assert all(darker[a] == b for a, b in changes)


def test_sheets():
    palette = palette_rgb_set(PALETTE)

    def check(name, images):
        colours = set()
        for img in images:
            for _, (r, g, b, a) in img.getcolors(img.width * img.height):
                assert a in (0, 255), name
                if a:
                    colours.add((r, g, b))
        assert colours <= palette and 0 < len(colours) <= 24, (name, len(colours))

    for name, (frames, views, footprint, remap) in catalogue().items():
        img, (w, ht), origin = sheet(frames[0], views, frames, remap=remap)
        assert footprint == (1, 1) and img.size == (views * w, len(frames) * ht)
        assert all((f.w, f.d, f.height) == (TILE, TILE, origin[1] - 1) for f in frames)
        check(name, [img])
    for name, variants in ground().items():
        assert len(variants) == 16
        assert all(im.size == (64, 32) and im.getchannel("A").histogram()[255] == 1024 for im in variants)
        check(name, variants)


if __name__ == "__main__":
    test_rotation()
    test_seams()
    test_stacking()
    test_contact_shadows()
    test_sheets()
    print("TERRAIN OK")
