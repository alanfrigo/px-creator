"""A small test screen, built in layers, checked for composition and legibility, plus one variant per common defect.

    python examples/composition_check.py [out.png]
Builds the same moment (a player hits a threat, an effect at its peak, marks on the floor, a HUD) eight times:
one that passes and seven that each plant ONE defect. Prints the metrics of every variant and writes a side by side
sheet (each screen magnified by a whole number, labels outside the screens). Exits 1 if the clean screen fails
or a planted defect is not caught, so it doubles as the test of pxkit/compose.py.
"""
import random
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from PIL import Image, ImageDraw

from pxkit.compose import check_composition, print_composition
from pxkit.palette import rgba

ASSETS = KIT / "out" / "assets"
DIRS = ["S", "N", "W", "E"]

# 5x7 and 3x5 glyphs, only what the test HUD writes
GLYPHS = {
    7: {"H": ["X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
        "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
        "1": ["..X..", ".XX..", "..X..", "..X..", "..X..", "..X..", ".XXX."],
        "2": [".XXX.", "X...X", "....X", "...X.", "..X..", ".X...", "XXXXX"],
        "3": ["XXXX.", "....X", "....X", ".XXX.", "....X", "....X", "XXXX."]},
    4: {"H": ["X.X", "XXX", "X.X", "X.X"], "P": ["XX.", "X.X", "XX.", "X.."],
        "1": [".X.", "XX.", ".X.", "XXX"], "2": ["XX.", "..X", ".X.", "XXX"], "3": ["XXX", ".XX", "..X", "XXX"]},
}


def cell(sheet: str, d: str = "S", f: int = 0, cw: int = 16, ch: int = 16) -> Image.Image:
    im = Image.open(ASSETS / sheet).convert("RGBA")
    r = DIRS.index(d) if im.height > ch else 0
    return im.crop((f * cw, r * ch, f * cw + cw, r * ch + ch))


def write(img: Image.Image, x: int, y: int, text: str, color, cap: int = 7) -> int:
    for chh in text:
        if chh == " ":
            x += 3
            continue
        rows = GLYPHS[cap][chh]
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == "X":
                    img.putpixel((x + i, y + j), color)
        x += len(rows[0]) + 1
    return x


def recolor(img: Image.Image, mapping: dict) -> Image.Image:
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            p = px[x, y]
            if p[3] and p[:3] in mapping:
                px[x, y] = mapping[p[:3]] + (255,)
    return out


def build(w=320, h=180, floor="grass", busy=0.0, hud="bar", text_cap=7, decal="calm", seed=4):
    rnd = random.Random(seed)
    ground = Image.new("RGBA", (w, h))
    tiles = Image.open(ASSETS / "world" / "ground.png").convert("RGBA")
    for ty in range(0, h, 16):
        for tx in range(0, w, 16):
            r = rnd.random()
            t = 5 + int(r * 30) % 3 if r < 0.10 else int(r * 97) % 5
            ground.alpha_composite(tiles.crop((t * 16, 0, t * 16 + 16, 16)), (tx, ty))
    # a few props behind the actors
    boulder = Image.open(ASSETS / "world" / "boulder.png").convert("RGBA").crop((0, 0, 24, 24))
    for bx, by in ((40, 120), (250, 60), (w - 70, h - 50)):
        ground.alpha_composite(boulder, (bx, by))
    if floor == "dark":                      # floor remapped to the darkest ramp: the ink outline sinks into it
        ramp = {rgba(n)[:3]: rgba(m)[:3] for n, m in (("leaf1", "slate"), ("leaf2", "night"), ("leaf3", "night"),
                                                         ("leaf4", "ink"), ("stone1", "slate"), ("stone2", "slate"),
                                                         ("stone3", "night"), ("stone4", "ink"))}
        ground = recolor(ground, ramp)
    if floor == "sand":                      # floor in the same light warm values as the effect
        ramp = {rgba(n)[:3]: rgba(m)[:3] for n, m in (("leaf1", "bone1"), ("leaf2", "amber1"), ("leaf3", "bone1"),
                                                         ("leaf4", "bone2"))}
        ground = recolor(ground, ramp)
    if busy:
        loud = [rgba(n) for n in ("glint", "ink", "amber1", "leaf1", "stone1", "night")]
        for y in range(h):
            for x in range(w):
                if rnd.random() < busy:
                    ground.putpixel((x, y), rnd.choice(loud))

    cx, cy = w // 2, h // 2 + 8
    def actor(sheet, x, y, d="S", f=0):
        lay = Image.new("RGBA", (w, h))
        lay.alpha_composite(cell(sheet, d, f), (x - 8, y - 15))
        return lay
    layers = [("player", "player", actor("char/hero_idle.png", cx - 22, cy, "E")),
              ("threat", "threat", actor("char/goblin_idle.png", cx + 14, cy, "W")),
              ("threat", "threat2", actor("char/skeleton_idle.png", cx + 70, cy - 40, "W"))]

    fx = Image.new("RGBA", (w, h))
    fx.alpha_composite(Image.open(ASSETS / "vfx" / "hit_flash.png").convert("RGBA").crop((16, 0, 32, 16)), (cx + 2, cy - 16))
    layers.append(("vfx", "impact", fx))

    dec = Image.new("RGBA", (w, h))
    mark = rgba("leaf4") if decal == "calm" else rgba("ink")
    count = 6 if decal == "calm" else 90
    for _ in range(count):
        mx, my, r = rnd.randrange(8, w - 8), rnd.randrange(24, h - 8), rnd.choice((2, 3, 4) if decal == "calm" else (5, 6, 7))
        for yy in range(-r, r + 1):
            for xx in range(-r - 1, r + 2):
                if (xx / (r + 1)) ** 2 + (yy / r) ** 2 <= 1 and (xx + yy) % 2 == 0 or (xx / (r * 0.6 + 1)) ** 2 + (yy / (r * 0.6)) ** 2 <= 1:
                    if 0 <= mx + xx < w and 0 <= my + yy < h:
                        dec.putpixel((mx + xx, my + yy), mark)
    layers.insert(0, ("decal", "marks", dec))

    hud_l = Image.new("RGBA", (w, h))
    txt = Image.new("RGBA", (w, h))
    dh = ImageDraw.Draw(hud_l)
    panel, bar, back = rgba("night"), rgba("blood1"), rgba("ink")
    if hud == "bar":
        dh.rectangle((0, 0, w - 1, 11), fill=panel)
        dh.rectangle((30, 3, 90, 8), fill=back)
        dh.rectangle((31, 4, 75, 7), fill=bar)
        tx = write(txt, 4, 2 if text_cap == 7 else 4, "HP", rgba("glint"), text_cap)
        write(txt, w - 20, 2 if text_cap == 7 else 4, "12", rgba("amber1"), text_cap)
    else:                                    # side panels a third of the width
        side = w // 6 + 6
        dh.rectangle((0, 0, side, h - 1), fill=panel)
        dh.rectangle((w - side - 1, 0, w - 1, h - 1), fill=panel)
        for k in range(4):
            dh.rectangle((6, 20 + k * 38, side - 6, 48 + k * 38), fill=back)
            dh.rectangle((w - side + 5, 20 + k * 38, w - 7, 48 + k * 38), fill=back)
        write(txt, 8, 4, "HP", rgba("glint"), text_cap)
    layers += [("hud", "hud", hud_l), ("text", "text", txt)]
    return ground, layers, text_cap


VARIANTS = [
    ("clean screen", dict(), None),
    ("actors too small (native 640x360)", dict(w=640, h=360), "of a 360 px screen"),
    ("HUD side panels", dict(hud="side"), "HUD covers"),
    ("busy floor", dict(busy=0.25), "ground:"),
    ("dark floor under a dark outline", dict(floor="dark"), "of its outline"),
    ("effect the same value as the floor", dict(floor="sand"), "impact: only"),
    ("floor marks louder than actors", dict(decal="loud"), "floor marks"),
    ("4 px text", dict(text_cap=4), "text capitals"),
]


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out" / "composition.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not (ASSETS / "char" / "hero_idle.png").exists():
        sys.exit("run examples/build_all.py first")
    from pxkit.compose import composite
    shots, ok = [], True
    for name, kw, needle in VARIANTS:
        ground, layers, cap = build(**kw)
        rep = check_composition(ground, layers, text_cap=cap)
        print_composition(rep, name)
        found = rep["errors"] + rep["warnings"]
        if needle is None:
            good = not found
        else:
            good = any(needle in e for e in found)
        print("   " + ("PASSED" if good else "FAILED") + (" (clean)" if needle is None else " (defect caught)"))
        ok &= good
        img = composite(ground, layers).convert("RGB")
        k = 640 // img.width
        shots.append((name, img.resize((img.width * k, img.height * k), Image.Resampling.NEAREST), bool(rep["errors"]), bool(rep["warnings"])))
    cols, pad, lab = 2, 10, 16
    sw, sh = shots[0][1].size
    sheet = Image.new("RGB", (cols * (sw + pad) + pad, ((len(shots) + 1) // cols) * (sh + lab + pad) + pad), (24, 22, 30))
    d = ImageDraw.Draw(sheet)
    for i, (name, img, err, warn) in enumerate(shots):
        x = pad + (i % cols) * (sw + pad)
        y = pad + (i // cols) * (sh + lab + pad)
        tag = "OK" if not (err or warn) else ("ERROR" if err else "WARN")
        d.text((x, y + 2), f"{tag}  {name}", fill=(230, 230, 230) if tag == "OK" else (255, 140, 120))
        sheet.paste(img, (x, y + lab))
    sheet.save(out)
    print("wrote", out)
    print("COMPOSITION CHECK " + ("OK" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
