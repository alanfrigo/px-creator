"""Weapon sprites in 8 orientations, pixel by pixel.

A weapon is a list of samples (along, across, colour[, 'd']) in a local frame whose origin is the grip.
For each of the 8 compass headings only integer steps are used (cardinal or exact diagonal): no fractional rotation.
On diagonals each sample also claims its horizontal neighbour so the weapon is a solid staircase;
the 'd' flag skips shading pixels that would only be noise on a diagonal.
"""
from __future__ import annotations

from PIL import Image

from .draw import blank, put, strip
from .palette import PALETTE, rgba

CELL = 32
GRIP = (16, 16)
HEAD = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]  # N, NE, E, SE, S, SW, W, NW


def sword():
    s = []
    for i in range(-2, 0):                       # grip and pommel
        s.append((i, 0, "earth3"))
    s += [(0, -1, "steel3"), (0, 0, "earth2"), (0, 1, "steel3")]   # crossguard
    for i in range(1, 9):                        # blade: bright edge, mid, shade
        s += [(i, -1, "steel2", "d"), (i, 0, "steel1"), (i, 1, "steel3", "d")]
    s += [(9, 0, "glint")]                       # tip
    return s


def axe():
    s = []
    for i in range(-3, 9):                       # haft
        s.append((i, 0, "earth3"))
        s.append((i, 1, "earth4", "d"))
    for i in range(5, 10):                       # head, on one side
        w = 4 if 6 <= i <= 8 else 2
        for a in range(-w, 0):
            s.append((i, a, "steel2" if a == -w else "steel1" if a > -w + 1 else "steel3"))
    s.append((9, 0, "steel3"))
    return s


def staff():
    s = []
    for i in range(-4, 11):
        s += [(i, 0, "earth2"), (i, 1, "earth4", "d")]
    for a, c in ((-2, "bolt3"), (-1, "bolt2"), (0, "bolt1"), (1, "bolt2"), (2, "bolt3")):  # crystal
        s.append((11, a, c))
        s.append((12, a, c)) if abs(a) < 2 else None
    s.append((13, 0, "glint"))
    return s


def mace():
    s = []
    for i in range(-3, 8):
        s += [(i, 0, "earth3"), (i, 1, "earth4", "d")]
    for i in range(8, 12):                       # flanged head: a 3-wide block with studs
        for a in (-2, -1, 0, 1, 2):
            s.append((i, a, "steel2" if a in (-2, 2) else "steel1" if i == 8 else "steel3"))
    s += [(12, -1, "steel3"), (12, 0, "glint"), (12, 1, "steel3")]
    return s


def spear():
    s = []
    for i in range(-6, 12):
        s += [(i, 0, "earth2"), (i, 1, "earth4", "d")]
    s += [(12, 0, "steel1"), (13, -1, "steel2", "d"), (13, 0, "steel1"), (13, 1, "steel3", "d"), (14, 0, "steel1"), (15, 0, "glint")]
    return s


def dagger():
    s = [(-2, 0, "earth3"), (-1, 0, "earth2"), (0, -1, "steel3"), (0, 0, "earth2"), (0, 1, "steel3")]
    for i in range(1, 6):
        s += [(i, 0, "steel1"), (i, 1, "steel3", "d")]
    s.append((6, 0, "glint"))
    return s


SHAPES = {"sword": sword, "axe": axe, "staff": staff, "mace": mace, "spear": spear, "dagger": dagger}


def render_weapon(shape, orient: int, palette: dict | None = None) -> Image.Image:
    pal = palette or PALETTE
    img = blank(CELL, CELL)
    dx, dy = HEAD[orient]
    px, py = -dy, dx            # perpendicular, a quarter turn clockwise on screen
    diag = dx != 0 and dy != 0
    for smp in shape():
        along, across, color = smp[0], smp[1], smp[2]
        if diag and len(smp) > 3 and smp[3] == "d":
            continue
        x = GRIP[0] + dx * along + px * across
        y = GRIP[1] + dy * along + py * across
        c = rgba(color, pal)
        put(img, x, y, c)
        if diag:
            put(img, x - dx, y, c)
    return img


def weapon_sheet(name: str, palette: dict | None = None) -> Image.Image:
    """8 columns, one per compass heading N..NW, each 32x32 with the grip at (16,16)."""
    return strip([render_weapon(SHAPES[name], o, palette) for o in range(8)])


def weapon_sprite(sheet: Image.Image, orient: int) -> Image.Image:
    return sheet.crop((orient * CELL, 0, orient * CELL + CELL, CELL))
