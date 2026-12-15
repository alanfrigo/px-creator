"""Modular characters built from layers (any cell size).

Each part is baked ONCE as a sheet (columns = animation poses, rows = directions) painted in KEY colours. A character is the
chosen layers stacked in a per-direction order, then the key colours swapped for the chosen ramps. A game can do the same at
run time, so N hairs x M torsos x K colours cost N + M sheets, not N x M x K. Example: examples/creator24.py.
"""
from __future__ import annotations

import itertools

from PIL import Image

from .draw import blank, mirror


def bake(frame_fn, layer, cell: int, columns: int, dirs, mirrors={"E": "W"}) -> Image.Image:
    """frame_fn(layer, direction, column) -> a cell x cell image. A direction listed in `mirrors` is the exact flip of another."""
    sheet = blank(cell * columns, cell * len(dirs))
    for row, d in enumerate(dirs):
        for col in range(columns):
            frame = mirror(frame_fn(layer, mirrors[d], col)) if d in mirrors else frame_fn(layer, d, col)
            sheet.paste(frame, (col * cell, row * cell))
    return sheet


def stack(baked: dict, ids: dict, order: dict, dirs, cell: int) -> Image.Image:
    """The sheet of one character before the colour swap. ids: slot -> layer (a missing slot draws nothing);
    order: direction -> slots, first drawn first."""
    size = next(iter(baked.values())).size
    out = blank(*size)
    for row, d in enumerate(dirs):
        box = (0, row * cell, size[0], (row + 1) * cell)
        for slot in order[d]:
            if slot in ids:
                out.alpha_composite(baked[ids[slot]].crop(box), (0, row * cell))
    return out


def recolour(sheet: Image.Image, swap: dict) -> Image.Image:
    """swap: {key RGBA: ramp RGBA}. Exact colour replacement, never a tint or a blend."""
    out = sheet.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            if px[x, y] in swap:
                px[x, y] = swap[px[x, y]]
    return out


def option_differences(render, options) -> list:
    """render(option) -> the frame the player judges that option by. Returns (differing pixels, a, b) for every pair, smallest
    first. 0 means one of the two has no visible effect (an earring hidden under the hair) or they are the same drawing."""
    frames = {}
    for o in options:
        raw = render(o).convert("RGBA").tobytes()
        frames[o] = [raw[i:i + 4] for i in range(0, len(raw), 4)]
    return sorted((sum(p != q for p, q in zip(frames[a], frames[b])), a, b) for a, b in itertools.combinations(options, 2))
