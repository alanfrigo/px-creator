"""The 24x24 modular character: choices, colours, procedural legs and arms, and how each layer is drawn.

Hand-drawn parts live in art/char24/*.px (head, hair, face/head details, torsos). Legs and arms come from code because they
change with every pose. Layer sheets: 8 columns (idle 0-3, walk 0-3) x 4 rows (S, N, W, E); east is the mirror of west.
Parts use KEY colours for skin, hair, top and bottom (KEYS); the build and the game swap them for the chosen ramp (RAMPS).
"""
from __future__ import annotations

import itertools

from PIL import Image

from pxkit.draw import blank, put, stamp
from pxkit.layers import bake, recolour, stack
from pxkit.palette import ART as KIT_ART, PALETTE, rgba
from pxkit.px import parse_px, render_px
from pxkit.world import outline

ART = KIT_ART / "char24"
CELL, FEET = 24, 22                       # one empty row under the feet (row 23), so shadow and outline have a place
DIRS = ["S", "N", "W", "E"]

# ------------------------------------------------------------------------------------------------ animation
# one entry per column: upper-body offset, eyes shut, leg phase
IDLE = [(0, False, "stand"), (1, False, "stand"), (0, False, "stand"), (0, True, "stand")]
WALK = [(0, False, "a"), (-1, False, "pa"), (0, False, "b"), (-1, False, "pb")]
COLUMNS = IDLE + WALK
ANIMS = {"idle": {"cols": [0, 1, 2, 3], "dur": [900, 450, 700, 120], "adv": [0, 0, 0, 0]},
         "walk": {"cols": [4, 5, 6, 7], "dur": [130, 130, 130, 130], "adv": [3, 3, 3, 3]}}

# side view: (near foot, far foot) as (x, y). A planted foot (y = 21) moves back exactly `adv` px per pose.
SIDE_FEET = {"stand": ((11, 21), (13, 21)),
             "a": ((9, 21), (15, 21)), "pa": ((12, 21), (15, 20)), "b": ((15, 21), (9, 21)), "pb": ((15, 20), (12, 21))}
FRONT_LIFT = {"stand": None, "a": "R", "pa": None, "b": "L", "pb": None}
ARM_SWING = {"a": (-1, 0), "b": (0, -1)}                      # front view: the arm on the side of the forward leg swings back
SIDE_SWING = {"a": 2, "b": -2}                                # side view: the near hand, opposite to the near foot

# ------------------------------------------------------------------------------------------------ choices
RAMPS = {                                                     # (label shown to the player, light, shade)
    "skin": [("Clara", "skin1", "skin2"), ("Média", "skin2", "skin3"), ("Morena", "skin3", "earth3"), ("Escura", "earth3", "earth4")],
    "hair": [("Preto", "slate", "night"), ("Castanho", "earth2", "earth3"), ("Ruivo", "rust1", "rust2"),
             ("Loiro", "amber1", "amber2"), ("Grisalho", "stone1", "stone2"), ("Azul", "bolt2", "bolt3")],
    "top": [("Azul", "water2", "water3"), ("Vermelho", "blood1", "blood2"), ("Verde", "leaf2", "leaf3"),
            ("Amarelo", "amber2", "amber3"), ("Branco", "bone1", "bone2"), ("Cinza", "stone2", "stone3")],
    "bottom": [("Jeans", "steel3", "slate"), ("Marrom", "earth2", "earth3"), ("Preto", "slate", "night"),
               ("Cinza", "stone3", "stone4"), ("Cáqui", "bone2", "bone3"), ("Verde", "leaf3", "leaf4"), ("Vinho", "blood2", "blood3")],
}
MATERIALS = (("skin", "skin"), ("hair", "hairc"), ("top", "topc"), ("bottom", "bottomc"))     # (ramp set, config key)
KEYS = {"skin": ("skin1", "skin2"), "hair": ("rust1", "rust2"), "top": ("water1", "water2"), "bottom": ("leaf1", "leaf2")}
SLEEVES = {"tee": "short", "tank": "none", "jacket": "long", "overalls": "short"}
HAIR = ["bald", "short", "quiff", "spiky", "ponytail", "bob", "long"]
TORSOS = ["tee", "tank", "jacket", "overalls"]
OPTIONS = {
    "m": {"hair": HAIR, "detail": ["none", "glasses", "mustache", "goatee", "beard"], "torso": TORSOS,
          "legs": ["pants", "shorts", "boots"]},
    "f": {"hair": HAIR, "detail": ["none", "glasses", "bow", "earring"], "torso": TORSOS,
          "legs": ["pants", "skirt", "shorts", "boots"]},
}
DEFAULTS = {
    "m": {"sex": "m", "hair": "short", "detail": "none", "torso": "tee", "legs": "pants", "skin": 0, "hairc": 1, "topc": 0, "bottomc": 0},
    "f": {"sex": "f", "hair": "long", "detail": "none", "torso": "tee", "legs": "skirt", "skin": 0, "hairc": 2, "topc": 1, "bottomc": 0},
}
LABEL = {"m": "HOMEM", "f": "MULHER", "bald": "CARECA", "short": "CURTO", "quiff": "TOPETE", "spiky": "ESPETADO",
         "ponytail": "RABO", "bob": "CHANEL", "long": "LONGO", "none": "NENHUM", "glasses": "ÓCULOS", "mustache": "BIGODE",
         "goatee": "CAVANHAQUE", "beard": "BARBA", "bow": "LAÇO", "earring": "BRINCO", "tee": "CAMISETA", "tank": "REGATA",
         "jacket": "CASACO", "overalls": "MACACÃO", "pants": "CALÇA", "shorts": "BERMUDA", "boots": "BOTAS", "skirt": "SAIA"}
OVER_HAIR = ("bow", "earring")            # details drawn on the hair canvas, after the hair: under it they would be invisible
# draw order per direction (east = west mirrored). The same table drives the game.
ORDER = {
    "S": ["hairback", "legs", "torso", "arms", "head", "detail", "hair", "detailtop"],
    "N": ["legs", "torso", "arms", "head", "detail", "hair", "detailtop"],
    "W": ["armfar", "hairback", "legs", "torso", "head", "detail", "hair", "detailtop", "arms"],
}
ORDER["E"] = ORDER["W"]


def C(name):
    return rgba(name, PALETTE)


# ------------------------------------------------------------------------------------------------ parts
_px = {}


def px(name):
    if name not in _px:
        _px[name] = parse_px(ART / f"{name}.px")
    return _px[name]


def part(name, frame, x, y):
    """A hand-drawn part stamped on a cell; an absent frame gives an empty cell."""
    img = blank(CELL, CELL)
    f = px(name)
    if f.has_frame(frame):
        stamp(img, render_px(f, frame), x, y)
    return img


def skin(light):
    return C(KEYS["skin"][0 if light else 1])


def arms_front(sleeve, phase, dy):
    img = blank(CELL, CELL)
    left, right = ARM_SWING.get(phase, (0, 0))
    for x, swing, light in ((7, left, True), (16, right, False)):
        top, hand = 14 + dy, 17 + dy + swing
        for y in range(top, hand + 1):
            bare = y == hand or sleeve == "none" or (sleeve == "short" and y - top >= 2)
            put(img, x, y, skin(light) if bare else C(KEYS["top"][0 if light else 1]))
    return outline(img, "ink")


def arm_side(sleeve, phase, dy, near):
    img = blank(CELL, CELL)
    swing = SIDE_SWING.get(phase, 0)
    hx = 11 + swing if near else 13 - swing
    sx, top, hand = (11 if near else 13), 14 + dy, 17 + dy
    for y in range(top, hand + 1):
        x = round(sx + (hx - sx) * (y - top) / (hand - top))
        bare = y == hand or sleeve == "none" or (sleeve == "short" and y - top >= 2)
        for k in ((0, 1) if near else (0,)):
            front = near and k == 0
            put(img, x + k, y, skin(front) if bare else C(KEYS["top"][1]))
    if not near:
        return outline(img, "ink")
    inked = outline(img.copy(), "ink")
    for y in range(CELL):                       # no ink over the torso: it would turn the whole side view into a black mass
        for x in range(CELL):
            if inked.getpixel((x, y))[3] and not img.getpixel((x, y))[3] and not (10 <= x <= 14 and 13 + dy <= y <= 17 + dy):
                img.putpixel((x, y), C("ink"))
    put(img, hx, hand + 1, C("ink"))            # a 1 px line under the hand separates it from the hip
    put(img, hx + 1, hand + 1, C("ink"))
    return img


def leg_colour(style, row, light):
    """row: 'hip' | 'upper' | 'mid' | 'lower' -> key colour of that piece of leg for this style."""
    bottom = C(KEYS["bottom"][0 if light else 1])
    if style == "skirt":
        return bottom if row == "hip" else skin(light)
    if row == "lower" and style == "shorts":
        return skin(light)
    if row == "lower" and style == "boots":
        return C("earth4")
    return bottom


def skirt(img, x0, x1):
    """Three rows flaring down from the hips x0..x1."""
    for row, (a, b) in enumerate(((x0, x1), (x0 - 1, x1 + 1), (x0 - 1, x1 + 1))):
        for x in range(a, b + 1):
            put(img, x, 17 + row, C(KEYS["bottom"][1 if row == 2 or x >= b - 1 else 0]))


def legs_front(style, phase):
    img = blank(CELL, CELL)
    for x in range(9, 15):
        put(img, x, 17, leg_colour(style, "hip", x < 13))
    for side, x0, light in (("L", 9, True), ("R", 13, False)):
        up = 1 if FRONT_LIFT[phase] == side else 0
        for x in (x0, x0 + 1):
            put(img, x, 18 - up, leg_colour(style, "upper", light))
            put(img, x, 19 - up, leg_colour(style, "mid", light))
            put(img, x, 20 - up, leg_colour(style, "lower", light))
            put(img, x, 21 - up, C("earth4"))
    if style == "skirt":
        skirt(img, 9, 14)
    return outline(img, "ink")


def legs_side(style, phase):
    near, far = SIDE_FEET[phase]
    out = blank(CELL, CELL)
    for foot, light in ((far, False), (near, True)):
        leg = blank(CELL, CELL)
        fx, fy = foot
        for y in range(18, fy):
            x = round(12 + (fx - 12) * (y - 17) / (fy - 17))
            for k in (0, 1):
                put(leg, x - 1 + k, y, leg_colour(style, ("upper", "mid", "lower")[min(2, y - 18)], light))
        for x in (fx - 2, fx - 1, fx):                       # the shoe: toe toward the walking direction
            put(leg, x, fy, C("earth4"))
        outline(leg, "ink")
        out.alpha_composite(leg)
    hips = blank(CELL, CELL)
    for x in range(10, 15):
        put(hips, x, 17, leg_colour(style, "hip", x < 13))
    if style == "skirt":
        skirt(hips, 10, 14)
    outline(hips, "ink")
    out.alpha_composite(hips)
    return out


def layer_frame(layer: str, d: str, col: int) -> Image.Image:
    kind, _, rest = layer.partition(":")
    dy, blink, phase = COLUMNS[col]
    v = d.lower()
    if kind == "head":
        name = f"{rest}_{v}" + ("_blink" if blink and d != "N" else "")
        return part("head", name, 6, 3 + dy)
    if kind == "hair":
        return part(f"hair_{rest}", v, 4, 1 + dy)
    if kind == "hairback":
        return part(f"hair_{rest}", f"{v}_back", 4, 1 + dy)
    if kind == "detail":
        return part(f"detail_{rest}", v, 6, 3 + dy)
    if kind == "detailtop":
        return part(f"detail_{rest}", v, 4, 1 + dy)
    if kind == "torso":
        style, sex = rest.split(":")
        return part(f"torso_{style}", f"{sex}_{v}", 6, 12 + dy)
    if kind == "arms":
        return arm_side(rest, phase, dy, True) if d == "W" else arms_front(rest, phase, dy)
    if kind == "armfar":
        return arm_side(rest, phase, dy, False) if d == "W" else blank(CELL, CELL)
    if kind == "legs":
        return legs_side(rest, phase) if d == "W" else legs_front(rest, phase)
    raise KeyError(layer)


def layer_ids(cfg: dict) -> dict:
    """slot -> layer id for one configuration (a missing slot draws nothing)."""
    sleeve = SLEEVES[cfg["torso"]]
    out = {"head": f"head:{cfg['sex']}", "torso": f"torso:{cfg['torso']}:{cfg['sex']}", "arms": f"arms:{sleeve}",
           "armfar": f"armfar:{sleeve}", "legs": f"legs:{cfg['legs']}"}
    if cfg["hair"] != "bald":
        out["hair"] = f"hair:{cfg['hair']}"
        if px(f"hair_{cfg['hair']}").has_frame("s_back"):
            out["hairback"] = f"hairback:{cfg['hair']}"
    if cfg["detail"] in OVER_HAIR:
        out["detailtop"] = f"detailtop:{cfg['detail']}"
    elif cfg["detail"] != "none":
        out["detail"] = f"detail:{cfg['detail']}"
    return out


def all_configs():
    """Every style combination (default colours)."""
    for sex, o in OPTIONS.items():
        for hair, detail, torso, legs in itertools.product(o["hair"], o["detail"], o["torso"], o["legs"]):
            yield dict(DEFAULTS[sex], hair=hair, detail=detail, torso=torso, legs=legs)


def bake_all() -> dict:
    ids = sorted({i for cfg in all_configs() for i in layer_ids(cfg).values()})
    return {i: bake(layer_frame, i, CELL, len(COLUMNS), DIRS) for i in ids}


def compose(cfg: dict, baked: dict, order: dict = ORDER) -> Image.Image:
    """The full 8x4 sheet of one character: the layers in the order of each direction, then the colour swap."""
    swap = {}
    for material, key in MATERIALS:
        _, light, shade = RAMPS[material][cfg[key]]
        swap[C(KEYS[material][0])] = C(light)
        swap[C(KEYS[material][1])] = C(shade)
    return recolour(stack(baked, layer_ids(cfg), order, DIRS, CELL), swap)


def foot_slip() -> int:
    """Largest slide of a planted foot (side view) between consecutive walk poses; the body advances `adv` px per pose."""
    adv, worst = ANIMS["walk"]["adv"], 0
    for i, (_, _, phase) in enumerate(WALK):
        nxt = WALK[(i + 1) % len(WALK)][2]
        for leg in (0, 1):
            (xa, ya), (xb, yb) = SIDE_FEET[phase][leg], SIDE_FEET[nxt][leg]
            if ya == 21 and yb == 21:
                worst = max(worst, abs((xb - xa) - adv[i]))
    return worst
