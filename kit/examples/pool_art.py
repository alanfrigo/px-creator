"""Poolside scenery and sunbathers: a worked example of a CALM scene that still reads (references/composicao-e-legibilidade.md).

Nothing here is scaled, rotated or blended. Every function returns RGBA pixel art built from palette names:
  background(frame)   the deck and the pool at native size (192x112); the water has 4 frames, everything else is static
  lounger(head_right) a low sun lounger, 32x20, base on row 18 (props stand on the row above the cell's last one)
  woman(), man()      sunbathers lying on a lounger, one hand-authored figure each, animated by small integer edits
  table(variant)      a side table with glasses, 12x16
  palm(sway)          a potted palm, 16x24, the fronds' tips shift by whole pixels
  float_ring()        a pool float, 16x10
  beach_ball(phase)   a child's beach ball, 16x16; its wedges turn while the light stays put

Rules the scene is built to keep: values separate planes (pale deck > pool > dark actors), the deck is nearly flat so that
the dog and the ball are the busiest thing on screen, the light comes from the top-left (highlight on top rows, shade under).
"""
from __future__ import annotations

import math

from PIL import Image

from pxkit.draw import blank, line_points, put, stamp
from pxkit.palette import PALETTE, rgba
from pxkit.world import outline, rnd

W, H = 192, 112                      # native screen: 12 x 7 tiles of 16 px
WATER_FRAMES = 4                     # one water frame is held 0.25 s, so a loop that is a multiple of 1 s is seamless


def C(name: str):
    return rgba(name, PALETTE)


# ------------------------------------------------------------------------------------------------- deck and pool
COPING = (6, 2, 185, 52)             # outer rectangle of the pool coping: x0, y0, x1, y1 (inclusive)
WATER = (10, 12, 181, 46)            # visible water surface
WALL = (10, 5, 181, 11)              # the far inner wall, seen from above


def _deck(img: Image.Image, seed: int = 3) -> None:
    """Sand-coloured slabs, 32x24 px in a running bond, dashed joints, very few specks (a calm floor)."""
    s1, s2 = C("bone2"), C("bone3")
    for y in range(H):
        row = y // 24
        off = 16 if row % 2 else 0
        for x in range(W):
            img.putpixel((x, y), s1)
            joint_h = y % 24 == 23 and (x // 3) % 5 != 4                    # dashed: 3 on, ... with gaps
            joint_v = (x + off) % 32 == 31 and (y // 2) % 5 != 4
            if joint_h or joint_v:
                img.putpixel((x, y), s2)
    # at least one speck per 16x16 cell (a cell with a single colour is what the validator reads as magnified art)
    for cy in range(H // 16):
        for cx in range(W // 16):
            for k in range(1 + (rnd(cx, cy, 1, seed=seed) < 0.55)):
                x = cx * 16 + int(rnd(cx, cy, 2 + k, seed=seed) * 16)
                y = cy * 16 + int(rnd(cx, cy, 5 + k, seed=seed) * 16)
                if img.getpixel((x, y)) == s1:
                    img.putpixel((x, y), s2)


def _water(img: Image.Image, frame: int, seed: int = 8) -> None:
    x0, y0, x1, y1 = WATER
    wx0, wy0, wx1, wy1 = WALL
    w1, w2, w3 = C("water1"), C("water2"), C("water3")
    # far wall: dark, with vertical tile joints, and the waterline as one bright row
    for y in range(wy0, wy1 + 1):
        for x in range(wx0, wx1 + 1):
            img.putpixel((x, y), w3)
    for x in range(wx0 + 7, wx1, 16):
        for y in range(wy0, wy1):
            if (y + frame // 2) % 3 != 0:
                img.putpixel((x, y), w2)
    for x in range(wx0, wx1 + 1):                                             # waterline, broken so it shimmers
        if (x + 2 * frame) % 7 not in (3, 4):
            img.putpixel((x, y0 - 1), w1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            img.putpixel((x, y), w2)
    # shade right under the south coping
    for x in range(x0, x1 + 1):
        if (x // 4) % 5 != 3:
            img.putpixel((x, y1), w3)
    sway = (0, 1, 2, 1)[frame % 4]
    cells = []
    for cy in range(y0 // 8, y1 // 8 + 1):
        for cx in range(x0 // 8, x1 // 8 + 1):
            cells.append((cx, cy))
    for cx, cy in cells:
        if rnd(cx, cy, 1, seed=seed) < 0.30:
            continue
        bx = cx * 8 + int(rnd(cx, cy, 2, seed=seed) * 5)
        by = cy * 8 + int(rnd(cx, cy, 3, seed=seed) * 8)
        col = w1 if rnd(cx, cy, 4, seed=seed) < 0.62 else w3                    # caustic dash or a dark ripple
        for i in range(3):
            x, y = bx + i + sway * (1 if col == w1 else -1), by
            if x0 <= x <= x1 and y0 + 1 <= y <= y1 - 1:
                img.putpixel((x, y), col)


def _coping(img: Image.Image) -> None:
    x0, y0, x1, y1 = COPING
    b1, b2, gl, s2, s3 = C("bone1"), C("bone2"), C("glint"), C("bone3"), C("earth1")
    wx0, wy0, wx1, wy1 = WATER
    # the pale rim: 3 px on the three far sides, a 3 px top and a darker front face on the near side
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            inside = wx0 <= x <= wx1 and WALL[1] <= y <= wy1
            if inside:
                continue
            if y <= WALL[1] - 1 or x < wx0 or x > wx1:
                img.putpixel((x, y), b1)
            elif y >= wy1 + 1:
                if y <= wy1 + 3:
                    img.putpixel((x, y), b1)
                elif y <= wy1 + 5:
                    img.putpixel((x, y), s2)
                else:
                    img.putpixel((x, y), s2 if (x // 3) % 4 != 1 else C("bone2"))   # soft shadow on the deck
    for x in range(x0, x1 + 1):                                                  # sun glint along the top edge
        if (x // 5) % 3 == 0:
            img.putpixel((x, y0), gl)
    for y in range(WALL[1] - 1, wy1 + 4):                                        # and down the left side
        if (y // 4) % 2 == 0:
            img.putpixel((x0, y), gl)
    for x in range(x0 + 2, x1 - 1, 14):                                          # expansion joints in the near rim
        for y in range(wy1 + 1, wy1 + 4):
            img.putpixel((x, y), b2)


def background(frame: int = 0) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    _deck(img)
    _water(img, frame)
    _coping(img)
    return img


# ------------------------------------------------------------------------------------------------- lounger
def _cushion_top(x: int, head_right: bool) -> int:
    k = x if head_right else 31 - x
    return 15 - min(5, max(0, (k - 18) // 2))


def lounger(head_right: bool = True) -> Image.Image:
    """Cell 32x20. The cushion top is row 15 (outline 14, under the person); the bottom outline is row 18."""
    img = blank(32, 20)
    l1, l2, l3 = C("leaf1"), C("leaf2"), C("leaf3")
    for x in range(2, 31):
        top = _cushion_top(x, head_right)
        for y in range(top, 18):
            if y == top:
                c = l1
            elif y == 17:
                c = l3
            elif y <= top + 2:
                c = l2
            else:
                c = l3
            img.putpixel((x, y), c)
    seam = 19 if head_right else 12                                              # where the backrest starts
    for y in range(_cushion_top(seam, head_right) + 1, 17):
        img.putpixel((seam, y), l3)
    outline(img, "ink", PALETTE)
    return img


# ------------------------------------------------------------------------------------------------- people
def _body(cols: dict, colors: dict, extra: list[tuple[int, int, str]] = (), width: int = 32) -> Image.Image:
    """cols {x: (top, bottom)} interior rows; rim light on the top row of every column, shade on the bottom row."""
    img = blank(width, 20)
    for x, (top, bot) in cols.items():
        for y in range(top, bot + 1):
            name = colors["hi"] if y == top else colors["lo"] if y == bot and bot - top >= 2 else colors["mid"]
            img.putpixel((x, y), C(name))
    for x, y, name in extra:
        put(img, x, y, C(name))
    return img


def woman(breath: int = 0, foot: int = 0) -> Image.Image:
    """Lying on her back, head to the RIGHT. breath 0/1 raises the ribcage, foot 0/1 lifts the near foot."""
    cols = {3: (12 - foot, 13), 4: (11 - foot, 13), 5: (11, 13)}
    for x in range(6, 9):
        cols[x] = (11, 13)
    for x in range(9, 15):
        cols[x] = (10, 13)                                                         # knee up, thigh
    for x in range(15, 20):
        cols[x] = (10, 13)                                                         # hips
    for x in (20, 21):
        cols[x] = (10, 12)                                                         # waist
    for x in (22, 23):
        cols[x] = (8 - breath, 11)                                                 # ribs
    for x in (24, 25):
        cols[x] = (7 - breath, 10)                                                 # chest
    for x in (26, 27):
        cols[x] = (6, 9)                                                           # shoulder
    skin = {"hi": "skin1", "mid": "skin2", "lo": "skin3"}
    extra = []
    for x in range(15, 20):                                                        # bikini bottom
        extra += [(x, 11, "steel2"), (x, 12, "steel2"), (x, 13, "steel3")]
    for x in (23, 24, 25):                                                         # bikini top
        extra += [(x, 8 - breath + (x == 25), "steel2"), (x, 9 - breath + (x == 25), "steel2"), (x, 10, "steel3")]
    for x in range(17, 23):                                                        # the near arm resting along her side
        extra += [(x, 12 if x < 20 else 11 if x < 22 else 10, "skin1")]
    img = _body(cols, skin, extra)
    head = {26: (5, 9), 27: (4, 9), 28: (4, 8), 29: (4, 8), 30: (5, 8)}
    hd = _body(head, skin, [(26, 5, "earth4"), (26, 6, "earth4"), (26, 7, "earth4"), (26, 8, "earth4"), (26, 9, "earth4"),
                            (27, 4, "earth4"), (27, 5, "earth4"), (27, 6, "earth4"), (27, 7, "earth4"), (27, 8, "earth4"),
                            (28, 4, "earth4"), (28, 5, "earth4"), (29, 4, "earth4"),
                            (29, 6, "ink"), (30, 6, "ink"), (28, 6, "ink")])
    stamp(img, hd, 0, 0)
    outline(img, "ink", PALETTE)
    return img


def man(breath: int = 0, arm: str = "rest") -> Image.Image:
    """Cell 40x20 (the lounger starts at x=8): lying on his back, head to the LEFT. arm: rest | reach | reach_g | lift | sip."""
    ox = 8

    def mx(x):                                                                     # mirrored into the lounger cell, then shifted
        return 31 - x + ox
    cols = {}
    for x in range(3, 6):
        cols[mx(x)] = (11, 13)                                                     # feet
    for x in range(6, 9):
        cols[mx(x)] = (10, 13)
    for x in range(9, 15):
        cols[mx(x)] = (10, 13)                                                     # shins and thighs
    for x in range(15, 20):
        cols[mx(x)] = (9, 13)                                                      # hips
    for x in (20, 21):
        cols[mx(x)] = (9, 12)
    for x in (22, 23):
        cols[mx(x)] = (7 - breath, 11)                                             # ribs
    for x in (24, 25):
        cols[mx(x)] = (6 - breath, 10)                                             # chest
    for x in (26, 27):
        cols[mx(x)] = (5, 9)                                                       # shoulders
    skin = {"hi": "skin2", "mid": "skin3", "lo": "skin3"}
    extra = []
    for x in range(15, 20):                                                        # trunks
        extra += [(mx(x), 10, "rust2"), (mx(x), 11, "rust2"), (mx(x), 12, "rust2"), (mx(x), 13, "rust3")]
    img = _body(cols, skin, extra, width=40)
    head = {26: (5, 9), 27: (4, 9), 28: (4, 8), 29: (4, 8), 30: (5, 8)}
    hcols = {mx(x): v for x, v in head.items()}
    hd = _body(hcols, skin, [(mx(26), y, "ink") for y in (5, 6, 7, 8, 9)] + [(mx(27), y, "ink") for y in (4, 5, 6)] +
               [(mx(28), 4, "ink"), (mx(29), 4, "ink"), (mx(28), 6, "ink"), (mx(29), 6, "ink"), (mx(30), 6, "ink")], width=40)
    stamp(img, hd, 0, 0)
    _man_arm(img, arm, mx)
    outline(img, "ink", PALETTE)
    return img


def _thick(img, p0, p1, color):
    for x, y in line_points(*p0, *p1):
        put(img, x, y, color)
        put(img, x, y + 1, color)


def _man_arm(img: Image.Image, arm: str, mx) -> None:
    sh = mx(26), 9                                                                 # the shoulder, in the lounger cell
    skin2, skin3 = C("skin2"), C("skin3")
    if arm == "rest":                                                              # forearm lying along his side
        for x in range(mx(16), mx(21) + 1):
            put(img, x, 12, skin2)
        return
    poses = {"reach": ((mx(26) - 3, 11), (5, 9)), "reach_g": ((mx(26) - 3, 11), (5, 9)),
             "lift": ((mx(26) - 3, 9), (6, 6)), "sip": ((mx(26) - 2, 8), (9, 5))}
    elbow, hand = poses[arm]
    _thick(img, sh, elbow, skin3)
    _thick(img, elbow, hand, skin2)
    put(img, hand[0], hand[1], skin2)
    if arm != "reach":
        gx, gy = hand[0] - 1, hand[1] - 3                                          # the glass in his hand
        for i, c in enumerate(("glint", "amber2", "amber2", "amber3")):
            put(img, gx, gy + i, C(c))
            put(img, gx + 1, gy + i, C(c))


# ------------------------------------------------------------------------------------------------- props
def table(variant: str = "two") -> Image.Image:
    """Side table 12x16, base on row 14. variant: two glasses | one (the man took his)."""
    img = blank(12, 16)
    e1, e2, e3 = C("earth1"), C("earth2"), C("earth3")
    for x in range(1, 11):                                                          # the top, a flat ellipse
        img.putpixel((x, 7), e1)
        img.putpixel((x, 8), e2)
    for x in range(2, 10):
        img.putpixel((x, 9), e3)
    for y in range(10, 13):
        img.putpixel((5, y), e3)
        img.putpixel((6, y), e3)
    for x in range(3, 9):
        img.putpixel((x, 13), e3)
    for gx in ((3, 7) if variant == "two" else (3,)):
        for i, c in enumerate(("glint", "amber2", "amber2", "amber3")):
            put(img, gx, 3 + i, C(c))
            put(img, gx + 1, 3 + i, C(c))
    outline(img, "ink", PALETTE)
    return img


def palm(sway: int = 0) -> Image.Image:
    """Potted palm 16x24, base row 22. sway in -1..1 moves only the outer parts of the fronds."""
    img = blank(16, 24)
    r1, r2, r3 = C("rust1"), C("rust2"), C("rust3")
    for y in range(17, 22):                                                         # the pot, wider at the rim
        w = 3 if y > 18 else 4
        for x in range(8 - w, 8 + w):
            img.putpixel((x, y), r1 if x < 6 else r3 if x > 9 else r2)
    for x in range(4, 12):
        img.putpixel((x, 17), r1)
    for y in range(9, 17):                                                          # trunk
        put(img, 8, y, C("earth3"))
        put(img, 7 + (y > 13), y, C("earth3"))
    cx, cy = 8, 9
    fronds = [(-7, 3, "leaf3"), (7, 3, "leaf3"), (-6, -1, "leaf2"), (6, -1, "leaf2"), (-3, -6, "leaf1"), (3, -6, "leaf1"),
              (0, -7, "leaf1"), (-4, 6, "leaf3"), (4, 6, "leaf3")]
    for dx, dy, col in fronds:
        mid = (cx + dx // 2, cy + dy // 2 - 2)
        tip = (cx + dx + sway, cy + dy + (1 if abs(sway) and dy > 0 else 0))
        for p0, p1 in (((cx, cy), mid), (mid, tip)):
            for x, y in line_points(*p0, *p1):
                put(img, x, y, C(col))
                if col == "leaf2":
                    put(img, x, y + 1, C("leaf3"))
    outline(img, "ink", PALETTE)
    return img


BEACH_PHASES = 8


def beach_ball(phase: int = 0, squash: bool = False) -> Image.Image:
    """A child's beach ball, 16x16, base on row 14. Six wedges (red, white, blue, white, yellow, white) turn with `phase` while
    the LIGHT stays put: rotating the picture would carry the shade with it, so every phase is drawn by membership tests."""
    img = blank(16, 16)
    cx, cy, rx, ry = (7.5, 9.0, 6.8, 5.0) if squash else (7.5, 7.5, 6.6, 6.6)
    px, py = -0.22, -0.32                                                           # where the wedges meet (tilted pole)
    wedges = [("blood1", "blood2"), ("glint", "glint"), ("bolt2", "bolt3"), ("glint", "glint"), ("amber1", "amber2"), ("glint", "glint")]
    turn = phase / BEACH_PHASES
    for y in range(16):
        for x in range(16):
            nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if nx * nx + ny * ny > 1.0:
                continue
            angle = math.atan2(ny - py, nx - px) / math.tau
            lit, shade = wedges[int(((angle + turn) % 1.0) * 6) % 6]
            name = shade if nx * 0.55 + ny * 0.75 > 0.34 else lit
            if (nx - px) ** 2 + (ny - py) ** 2 < 0.035:
                name = "glint"                                                      # the white cap
            img.putpixel((x, y), C(name))
    outline(img, "ink", PALETTE)
    return img


def float_ring() -> Image.Image:
    """A pool float seen at an angle: a ring 14x7 with the water showing through the hole. 16x10 cell, no base rule."""
    img = blank(16, 10)
    b1, b2, b3 = C("glint"), C("bone1"), C("steel2")
    cx, cy, rx, ry = 7.5, 4.5, 6.5, 3.2
    for y in range(10):
        for x in range(16):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0 and d >= 0.22:
                img.putpixel((x, y), b1 if (y < cy - 1 and x < cx) else b3 if y > cy + 1 else b2)
    outline(img, "ink", PALETTE)
    # the hole must stay empty; the outline filled its rim, which reads as the inside edge of the ring
    return img
