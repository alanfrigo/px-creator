"""Isometric (RCT 2:1) invariants. Plain asserts: python -I tests/test_iso.py -> 'ISO OK'."""
from __future__ import annotations

import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from iso_park import CAROUSEL_FRAMES, carousel, fence, grass, rotate_mask, stall, tree
from pxkit.iso import (TILE, TILE_H, TILE_W, Box, Model, flat, footprint_corner, gable, ramp, render, scheme, tile,
                       to_screen)
from pxkit.iso import PALETTE
from pxkit.palette import palette_rgb_set

PAL = palette_rgb_set(PALETTE)


def opaque(img):
    return {(x, y) for y in range(img.height) for x in range(img.width) if img.getpixel((x, y))[3]}


def check_pixels(img, what):
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = img.getpixel((x, y))
            assert a in (0, 255), f"{what}: partial alpha at {(x, y)}"
            assert not a or (r, g, b) in PAL, f"{what}: off-palette colour at {(x, y)}"


def test_projection_matches_openrct2():
    # Translate3DTo2DWithZ: (y - x, (x + y) / 2 - z); a tile is 64 x 32, one land step (16 units) is 16 px
    assert to_screen(TILE, 0) == (-32, 16) and to_screen(0, TILE) == (32, 16) and to_screen(TILE, TILE) == (0, 32)
    assert to_screen(0, 0, 16) == (0, -16)
    assert to_screen(TILE, 0, 0, rot=1) == to_screen(0, -TILE)       # CoordsXY::rotate(1): (y, -x)


def test_tile_rows_step_two_to_one():
    t = tile(grass)
    widths = [sum(1 for x in range(TILE_W) if t.getpixel((x, y))[3]) for y in range(TILE_H)]
    assert widths == [4 * r + 2 for r in range(16)] + [4 * r + 2 for r in reversed(range(16))], widths


def test_tiles_cover_plane_without_gaps_or_overlaps():
    t = tile(grass)
    mask = opaque(t)
    count = {}
    for i in range(3):
        for j in range(3):
            sx, sy = to_screen(i * TILE, j * TILE)
            for x, y in mask:
                p = (x + int(sx) - TILE_W // 2, y + int(sy))
                count[p] = count.get(p, 0) + 1
    assert max(count.values()) == 1, "two tiles paint the same pixel"
    # every pixel of the centre tile's own diamond is painted (no holes along the seams)
    cx, cy = to_screen(TILE, TILE)
    assert all((x + int(cx) - TILE_W // 2, y + int(cy)) in count for x, y in mask)


def test_square_symmetric_model_is_identical_in_all_views():
    m = Model(TILE, TILE, 20, [Box(8, 8, 0, 24, 24, 20, flat("cream"))])
    views = [render(m, r)[0] for r in range(4)]
    for r in range(1, 4):
        assert views[0].tobytes() == views[r].tobytes(), f"view {r} differs"


def test_box_faces_get_camera_shades():
    m = Model(TILE, TILE, 16, [Box(0, 0, 0, TILE, TILE, 16, flat("cream"))], outline=False)
    img, (ox, oy) = render(m, 0)
    c = lambda name: PALETTE[name] + (255,)
    assert img.getpixel((ox, oy)) == c("cream2"), "top face"                      # world (16, 16, 16)
    assert img.getpixel((ox - 16, oy + 16)) == c("cream3"), "left (+x) face"     # world (32, 16, 8)
    assert img.getpixel((ox + 16, oy + 16)) == c("cream4"), "right (+y) face"    # world (16, 32, 8)
    assert img.getpixel((ox, oy - 17))[3] == 0 and img.getpixel((ox, oy + 32))[3] == 0, "outside the box"


def test_slopes_shade_between_top_and_sides():
    c = lambda name: PALETTE[name] + (255,)
    up = Model(TILE, TILE, 16, [ramp(0, 0, TILE, TILE, 0, 0, 16, flat("cream"))], outline=False)
    # the light comes from the +x (left) side: a ramp rising towards +x tilts away from it, the turned one towards it
    img, (ox, oy) = render(up, 0)
    assert img.getpixel((ox, oy + 8)) == c("cream3")  # ray hits world (16, 16, 8), mid-slope
    img, (ox, oy) = render(up, 2)
    assert img.getpixel((ox, oy + 8)) == c("cream1")
    # a shallow gable (slopes under 45 deg, so the camera sees both): one lit and one shaded face
    roof = Model(TILE, TILE, 8, [gable(0, 0, TILE, TILE, 0, 8, flat("cream"))], outline=False)
    img, (ox, oy) = render(roof, 0)
    assert img.getpixel((ox, oy + 16)) != img.getpixel((ox + 16, oy + 16))   # one ray lands on each side of the ridge
    assert {img.getpixel((ox, oy + 16)), img.getpixel((ox + 16, oy + 16))} <= {c(f"cream{i}") for i in range(1, 7)}


def test_carousel_cycle_loops():
    a, b = render(carousel(0), 1)[0], render(carousel(CAROUSEL_FRAMES), 1)[0]
    assert a.tobytes() == b.tobytes(), "frame N must equal frame 0, or the loop pops"
    assert a.tobytes() != render(carousel(1), 1)[0].tobytes()


def test_kerb_mask_follows_the_camera():
    dirs = {1: (-1, 0), 2: (0, -1), 4: (1, 0), 8: (0, 1)}
    for cam in range(4):
        for bit, (dx, dy) in dirs.items():
            for _ in range(cam):
                dx, dy = dy, -dx                      # CoordsXY::rotate
            assert rotate_mask(bit, cam) == {v: k for k, v in dirs.items()}[(dx, dy)]


def test_footprint_corner_is_the_view_back_corner():
    for cam in range(4):
        sx, sy = to_screen(*footprint_corner(2, 3, 2, 1, cam))
        corners = [to_screen(x * TILE, y * TILE, 0, cam) for x in (2, 4) for y in (3, 4)]
        assert (sx, sy) == min(corners, key=lambda p: p[1]), cam   # the topmost corner on screen


def test_rotation_turns_the_model():
    st = stall()
    v = [render(st, r)[0] for r in range(4)]
    assert all(v[r].tobytes() != v[(r + 1) % 4].tobytes() for r in range(4)), "adjacent views must differ"
    assert render(st, 4)[0].tobytes() == v[0].tobytes(), "rotation is modulo 4"
    # a fence on the model's y = 0 edge walks around the tile: back-left, back-right, front-right, front-left
    cents = []
    for r in range(4):
        img, (ox, oy) = render(fence(), r)
        pts = opaque(img)
        cents.append((sum(x for x, _ in pts) / len(pts) - ox, sum(y for _, y in pts) / len(pts) - oy))
    assert [c[0] < 0 for c in cents] == [True, False, False, True], cents
    assert max(cents[0][1], cents[1][1]) < min(cents[2][1], cents[3][1]), cents


def test_scheme_remap_only_touches_the_scheme_ramp():
    st = stall()
    red, (o1) = render(st, 0)
    blue, (o2) = render(st, 0, remap=scheme("red", "blue"))
    assert o1 == o2 and opaque(red) == opaque(blue)
    rev = {v: k for k, v in PALETTE.items()}
    changed = 0
    for p in opaque(red):
        a, b = rev[red.getpixel(p)[:3]], rev[blue.getpixel(p)[:3]]
        if a != b:
            assert a.startswith("red") and b == "blue" + a[3:], (p, a, b)
            changed += 1
    assert changed > 50


def test_determinism_and_palette():
    for name, m in (("stall", stall()), ("tree", tree()), ("fence", fence())):
        for r in range(4):
            img, origin = render(m, r)
            assert img.tobytes() == render(m, r)[0].tobytes(), f"{name} view {r} is not deterministic"
            check_pixels(img, f"{name} view {r}")
            ox, oy = origin
            assert 0 <= ox < img.width and 0 <= oy < img.height


def test_guests_read_against_grass_and_path():
    # compose.py's figure/ground rule: >= 70% of a figure's outline differs from the floor by >= 20 L*
    from iso_park import guest, path
    from pxkit.compose import lightness
    floors = {"grass": tile(grass), "path": tile(path(15))}
    for colour in ("red", "blue", "yellow"):
        remap = None if colour == "red" else scheme("red", colour)
        for r in range(4):
            fig, _ = render(guest(0), r, remap=remap)
            for fname, floor in floors.items():
                fx, fy = (fig.width - TILE_W) // 2, fig.height - TILE_H   # feet on the middle of the tile
                fpx, gpx = fig.load(), floor.load()
                good = total = 0
                for y in range(fig.height):
                    for x in range(fig.width):
                        if not fpx[x, y][3]:
                            continue
                        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            if 0 <= nx < fig.width and 0 <= ny < fig.height and fpx[nx, ny][3]:
                                continue
                            u, v = nx - fx, ny - fy
                            if not (0 <= u < TILE_W and 0 <= v < TILE_H and gpx[u, v][3]):
                                continue                                # neighbour off the floor tile
                            total += 1
                            good += abs(lightness(fpx[x, y][:3]) - lightness(gpx[u, v][:3])) >= 20
                assert total and good / total >= 0.7, f"guest {colour} view {r} on {fname}: {good}/{total} edge pixels read"

def main():
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print("ISO OK")


if __name__ == "__main__":
    main()
