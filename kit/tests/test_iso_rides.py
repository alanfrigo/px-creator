"""Track geometry, animation and indexed sprite contract. Run python -I tests/test_iso_rides.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

from iso_rides import ANIMATED, TRACKS, catalogue
from pxkit.iso import footprint_corner, render, sheet, to_screen
from pxkit.iso import PALETTE
from pxkit.palette import palette_rgb_set


RED = {PALETTE[f"red{i}"] + (255,) for i in range(1, 7)}


def rail_end(model, image, origin, view, x, y, z, dx, dy):
    # Probe the actual geometry just inside each cut, not a table of nominal connectors.
    for across in (-1.2, 0, 1.2):
        o = (x + .01 * dx + across * dy, y + .01 * dy + across * dx, 0)
        hits = [part.hit(o, (1e-10, 1e-10, 1)) for part in model.parts]
        assert any(hit and abs(hit[0] - z - 1) < .01 for hit in hits), (x, y, z, across)
    # Express painted rail pixels relative to the seam, independent of sprite height or turn.
    u, v = to_screen(x, y, z, view)
    bx, by = to_screen(*footprint_corner(0, 0, 1, 1, view))
    px, py = int(origin[0] + u - bx), int(origin[1] + v - by)
    return {(i, j) for i in range(-2, 2) for j in range(-2, 2)
            if image.getpixel((px + i, py + j)) in RED}


def test_connectors(entries, sheets):
    def end(kind, view, r, start):
        name = f"ride_track_{kind}_red"
        model = entries[name][0][0]
        img, (w, h), origin = sheets[name]
        cell = img.crop((view * w, 0, (view + 1) * w, h))
        if start:
            cut = (0, r, 16, 1, 0)
        elif kind == "left":
            cut = (r, 0, 16, 0, 1)
        else:
            rise = {"gentle": 16, "lift": 16, "gentle_to_flat": 8, "flat_to_gentle": 8}.get(kind, 0)
            cut = (32, r, 16 + rise, -1, 0)
        return rail_end(model, cell, origin, view, *cut)

    for view in range(4):
        for r in (10, 22):
            for kind in TRACKS:
                before = "gentle" if kind in ("lift", "gentle", "gentle_to_flat") else "flat"
                after = "gentle" if kind in ("lift", "gentle", "flat_to_gentle") else "flat"
                turn = (view + (kind == "left")) % 4
                for a, b in ((end(before, view, r, False), end(kind, view, r, True)),
                             (end(kind, view, r, False), end(after, turn, r, True))):
                    assert any(abs(i - x) + abs(j - y) <= 1 for i, j in a for x, y in b), (kind, view, r, a, b)


def test_sheets(entries):
    palette = palette_rgb_set(PALETTE)
    sheets = {}
    for name, (frames, turns, footprint, remap) in entries.items():
        image, (w, h), origin = sheets[name] = sheet(frames[0], turns, frames=frames, remap=remap)
        assert image.size == (w * turns, h * len(frames))
        assert all((m.w, m.d) == tuple(n * 32 for n in footprint) and m.height == frames[0].height for m in frames)
        assert 0 < origin[0] < w and 0 < origin[1] < h
        colours = {rgba for _, rgba in image.getcolors(256)}
        assert {rgba[3] for rgba in colours} == {0, 255}, name
        rgb = {c[:3] for c in colours if c[3]}
        assert rgb <= palette and len(rgb) <= 24, (name, len(rgb))
        if remap:
            base = sheets[name.rsplit("_", 1)[0] + "_red"][0]
            assert image.getchannel("A").tobytes() == base.getchannel("A").tobytes()
            assert image.tobytes() != base.tobytes() and not colours & RED, name
    return sheets


def test_loops(sheets):
    for name, make in ANIMATED.items():
        img, (w, h), origin = sheets["ride_" + name]
        assert img.size == (4 * w, 8 * h)
        for view in range(4):
            frames = [img.crop((w * view, h * i, w * (view + 1), h * (i + 1))).tobytes() for i in range(8)]
            if view == 0:
                seam, offset = render(make(8), view)
                assert offset == origin and seam.tobytes() == frames[0], name
            assert all(a != b for a, b in zip(frames, frames[1:] + frames[:1])), (name, view)


if __name__ == "__main__":
    assets = catalogue()
    rendered = test_sheets(assets)
    test_connectors(assets, rendered)
    test_loops(rendered)
    print("RIDES OK")
