"""Run with python -I tests/test_iso_scenery.py from kit/."""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from iso_scenery import POSES, ROOFS, SHIRTS, catalogue, entrance, fountain, person
from pxkit.iso import TILE, render, sheet
from pxkit.iso import PALETTE
from pxkit.palette import palette_rgb_set


def test_sheets():
    palette = palette_rgb_set(PALETTE)
    shirts = {}
    errors = []
    for name, (frames, rotations, fp, remap) in catalogue().items():
        first = frames[0]
        assert all((m.w, m.d, m.height) == (fp[0]*TILE, fp[1]*TILE, first.height) for m in frames), name
        img, (w, h), origin = sheet(first, rotations, frames=frames, remap=remap)
        assert origin == (max(first.w, first.d) + 1, first.height + 1), name
        assert img.size == (rotations*w, len(frames)*h), name
        colours = {colour for _, colour in img.getcolors()}
        assert all(a in (0, 255) and (not a or (r, g, b) in palette) for r, g, b, a in colours), name
        count = sum(c[3] == 255 for c in colours)
        if count > 24:
            errors.append((name, count))
        for col in range(rotations):
            cells = [img.crop((col*w, row*h, (col+1)*w, (row+1)*h)) for row in range(len(frames))]
            for cell in cells:
                x0, y0, x1, y1 = cell.getbbox()
                assert x0 > 0 and y0 > 0 and x1 < w and y1 < h, (name, col)
            if len(frames) > 1:
                assert any(c != cells[0] for c in cells[1:]), (name, col, "static animation")
        if name.startswith("guest_"):
            pose, colour = name[6:].rsplit("_", 1)
            shirts[pose, colour] = img
    assert not errors, errors
    for pose in POSES:
        red = shirts[pose, "red"]
        for colour in SHIRTS[1:]:
            swapped = shirts[pose, colour]
            mapping = {PALETTE[f"red{i}"] + (255,): PALETTE[f"{colour}{i}"] + (255,) for i in range(1, 7)}
            assert swapped != red and swapped.size == red.size
            assert all(mapping.get(a, a) == b for a, b in zip(red.get_flattened_data(), swapped.get_flattened_data())), pose


def test_animation_seams():
    for make in (entrance, lambda f: fountain(1, f), lambda f: fountain(2, f),
                 *(lambda f, p=p: person(p, f) for p in (*POSES, "handyman", "mechanic"))):
        assert render(make(4)) == render(make(0)), make


def test_roofs_remap():
    assets = catalogue()
    for kind in ROOFS:
        frames, _, _, _ = assets[f"shop_{kind}"]
        img, (_, oy) = render(frames[0])
        red = {PALETTE[f"red{i}"] + (255,) for i in range(1, 7)}
        # Roof at z >= 20 must be visible above the centre of the tile in every kiosk.
        assert sum(c in red for c in img.crop((0, 0, img.width, oy - 4)).get_flattened_data()) > 30, kind


if __name__ == "__main__":
    test_sheets()
    test_animation_seams()
    test_roofs_remap()
    print("SCENERY OK")
