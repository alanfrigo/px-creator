"""24x24 modular character creator: bakes the layers, proves every combination and writes the data godot_creator/ reads.

    python examples/creator24.py                      build + checks (exit 1 on failure)
    python examples/creator24.py --sheets             also contact sheets in out/creator24/ (LOOK at them)
    python examples/creator24.py --verify <godot> 60  also: the game composes the very pixels checked here
    godot --path godot_creator                        run the creator

What was learned making it: references/personagem-modular.md. What it proves (each line is an AI failure it answers):
  * one sheet per part, never one per combination: parts cannot drift apart between combinations
  * the feet row is declared per sheet (manifest "feet"), not assumed to be the 16 px one
  * every option changes what the player sees: an earring hidden under the hair is a failure, not a choice
  * the planted foot stays on the floor in the side walk
  * the game's run-time composer is compared pixel by pixel with the one that was checked
"""
from __future__ import annotations

import itertools
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

import creator24_parts as P
from pxkit.compose import check_composition
from pxkit.draw import blank
from pxkit.layers import option_differences
from pxkit.palette import DATA
from pxkit.preview import upscale
from pxkit.validate import print_report, validate_all

GAME = KIT / "godot_creator"
OUT = KIT / "out" / "creator24"
CELL, FEET = P.CELL, P.FEET


def file_of(layer: str) -> str:
    return "layers/" + layer.replace(":", "_") + ".png"


def floor_tile() -> Image.Image:
    """The floor of the preview box: one calm slab with dashed joints (the game scrolls it while walking)."""
    img = Image.new("RGBA", (CELL, CELL), P.C("bone2"))
    for i in range(CELL):
        if (i // 3) % 4 != 3:
            img.putpixel((i, CELL - 1), P.C("bone3"))
            img.putpixel((CELL - 1, i), P.C("bone3"))
    for xy in ((5, 7), (16, 14), (9, 18)):
        img.putpixel(xy, P.C("bone3"))
    return img


def write_game(game: Path = GAME) -> dict:
    """Writes <game>/assets, <game>/data and the manifest. Returns the baked layers."""
    assets, data = game / "assets", game / "data"
    for d in (assets, data):
        if d.exists():
            shutil.rmtree(d)
    for d in (assets / "layers", assets / "char", assets / "ui", data):
        d.mkdir(parents=True)

    baked, sheets = P.bake_all(), {}
    for layer, img in baked.items():
        img.save(assets / file_of(layer))
        sheets[file_of(layer)] = {"kind": "layer", "cell": [CELL, CELL]}
    floor_tile().save(assets / "ui" / "floor.png")
    sheets["ui/floor.png"] = {"kind": "decor", "cell": [CELL, CELL]}
    for sex, cfg in P.DEFAULTS.items():
        P.compose(cfg, baked).save(assets / "char" / f"default_{sex}.png")
        sheets[f"char/default_{sex}.png"] = {"kind": "char", "cell": [CELL, CELL], "feet": FEET}
    (assets / "char" / "walk.json").write_text(json.dumps({"anims": {"walk_side": {"foot_slip": P.foot_slip()}}}), encoding="utf-8")
    sheets["char/walk.json"] = {"kind": "data"}
    (game / "art_manifest.json").write_text(json.dumps({"sheets": sheets}, indent=1), encoding="utf-8")

    spec = {"cell": CELL, "feet": FEET, "dirs": P.DIRS, "anims": P.ANIMS, "order": P.ORDER, "options": P.OPTIONS,
            "label": P.LABEL, "ramps": P.RAMPS, "keys": P.KEYS, "sleeves": P.SLEEVES, "defaults": P.DEFAULTS,
            "over_hair": P.OVER_HAIR,
            "hairback": [h for h in P.HAIR if h != "bald" and P.px(f"hair_{h}").has_frame("s_back")]}
    (data / "creator.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy(DATA / "palette.json", data / "palette.json")
    # this game has no particles and no weapons: empty tables, so the validator does not look for the combat kit's sheets
    (data / "vfx.json").write_text('{"particles": {}, "effects": {}}', encoding="utf-8")
    (data / "weapons.json").write_text('{"weapons": []}', encoding="utf-8")
    return baked


def closest_options(baked: dict, order: dict = P.ORDER) -> dict:
    """(sex, category) -> (pixels, a, b, hair): the two options that look most alike in the front idle frame.
    Details are judged under EVERY hair, because the hair can hide them."""
    worst = {}
    for sex, options in P.OPTIONS.items():
        for key in ("hair", "detail", "torso", "legs"):
            for hair in (P.HAIR if key == "detail" else [P.DEFAULTS[sex]["hair"]]):
                base = dict(P.DEFAULTS[sex], hair=hair)

                def front(option):
                    return P.compose(dict(base, **{key: option}), baked, order).crop((0, 0, CELL, CELL))

                n, a, b = option_differences(front, options[key])[0]
                if (sex, key) not in worst or n < worst[sex, key][0]:
                    worst[sex, key] = (n, a, b, hair)
    return worst


def screen_report(sheet: Image.Image) -> dict:
    """Composition check of the character standing on the preview floor of the creator screen."""
    ground = Image.new("RGBA", (240, 135))
    tile = floor_tile()
    for y in range(0, 135, CELL):
        for x in range(0, 240, CELL):
            ground.paste(tile, (x, y))
    actor = blank(240, 135)
    actor.alpha_composite(sheet.crop((0, 0, CELL, CELL)), (108, 50))
    return check_composition(ground, [("player", "character", actor)])


def check(baked: dict) -> bool:
    """Every combination, every colour and every option. Prints what it measured; True when nothing failed."""
    combos, frames, worst, bad_feet = 0, 0, 0, []
    for cfg in P.all_configs():
        sheet = P.compose(cfg, baked)
        combos += 1
        for row, col in itertools.product(range(len(P.DIRS)), range(len(P.COLUMNS))):
            cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
            frames += 1
            worst = max(worst, len({c for _, c in cell.getcolors(maxcolors=1024) if c[3]}))
            bottom = cell.getchannel("A").getbbox()[3] - 1
            if bottom != FEET:
                bad_feet.append((cfg["sex"], cfg["hair"], cfg["detail"], cfg["torso"], cfg["legs"], P.DIRS[row], col, bottom))
    print(f"combinations: {combos} x {len(P.DIRS) * len(P.COLUMNS)} = {frames} frames | most colours in a frame: {worst} "
          f"(warns above 8, fails above 10) | frames with feet off row {FEET}: {len(bad_feet)}")
    for b in bad_feet[:8]:
        print("   ", b)

    variants = []
    for sex in P.OPTIONS:
        for material, key in P.MATERIALS:
            for i, ramp in enumerate(P.RAMPS[material]):
                r = screen_report(P.compose(dict(P.DEFAULTS[sex], **{key: i}), baked))
                variants.append((r["metrics"]["character.edge_share"], sex, material, ramp[0], r["errors"] + r["warnings"]))
    variants.sort()
    findings = [v for v in variants if v[4]]
    print(f"composition on the preview floor: {len(variants)} colour variants, weakest outline contrast {variants[0][0]:.0%}, "
          f"{len(findings)} with findings")
    for f in findings[:4]:
        print("   ", f[1], f[2], f[3], f[4])

    closest = closest_options(baked)
    dead = 0
    for (sex, key), (n, a, b, hair) in closest.items():
        note = f" (hair {hair})" if key == "detail" else ""
        print(f"closest options, {sex} {key}: {a} / {b} differ by {n} px{note}" + ("   <- NO VISIBLE DIFFERENCE" if n == 0 else ""))
        dead += n == 0

    slip = P.foot_slip()
    print("foot slip (side walk):", slip, "px")
    return not bad_feet and worst <= 10 and slip <= 1 and not dead


def sheets_png(baked: dict):
    """Contact sheets for LOOKING at the art (integer magnification, never a game asset)."""
    def grid(rows, scale=6, pad=2):
        width = max(len(r) for r in rows) * (CELL + pad) + pad
        img = Image.new("RGBA", (width, len(rows) * (CELL + pad) + pad), P.C("slate"))
        for j, row in enumerate(rows):
            for i, cell in enumerate(row):
                img.alpha_composite(cell, (pad + i * (CELL + pad), pad + j * (CELL + pad)))
        return upscale(img, scale)

    def cell(sheet, row, col):
        return sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))

    OUT.mkdir(parents=True, exist_ok=True)
    m, f = P.DEFAULTS["m"], P.DEFAULTS["f"]
    four = [m, f, dict(m, hair="spiky", detail="beard", torso="jacket", legs="boots", skin=2, hairc=0, topc=2, bottomc=1),
            dict(f, hair="ponytail", detail="bow", torso="overalls", legs="shorts", skin=3, hairc=3, topc=3, bottomc=5)]
    rows = []
    for cfg in four:
        sheet = P.compose(cfg, baked)
        rows += [[cell(sheet, r, c) for c in range(len(P.COLUMNS))] for r in range(len(P.DIRS))]
    grid(rows).save(OUT / "poses.png")
    rows = []
    for sex in P.OPTIONS:
        for key in ("hair", "detail", "torso", "legs"):
            for r in ((0, 2, 1) if key == "hair" else (0, 2)):              # front, side, (back)
                rows.append([cell(P.compose(dict(P.DEFAULTS[sex], **{key: o}), baked), r, 0) for o in P.OPTIONS[sex][key]])
    grid(rows).save(OUT / "options.png")
    print("contact sheets:", OUT)


def verify_game(godot: str, baked: dict, n: int) -> bool:
    """godot_creator composes characters at run time; this proves it produces the pixels checked here."""
    rnd = random.Random(1)
    work = OUT / "verify"
    work.mkdir(parents=True, exist_ok=True)
    configs = [dict(P.DEFAULTS["m"]), dict(P.DEFAULTS["f"])]
    while len(configs) < n:
        sex = rnd.choice("mf")
        cfg = dict(P.DEFAULTS[sex])
        for key, options in P.OPTIONS[sex].items():
            cfg[key] = rnd.choice(options)
        for material, key in P.MATERIALS:
            cfg[key] = rnd.randrange(len(P.RAMPS[material]))
        configs.append(cfg)
    (work / "configs.json").write_text(json.dumps(configs), encoding="utf-8")
    subprocess.run([godot, "--headless", "--path", str(GAME), "--", f"--verify={work.as_posix()}"], check=True, capture_output=True)
    different = []
    for i, cfg in enumerate(configs):
        ours, theirs = P.compose(cfg, baked), Image.open(work / f"godot_{i}.png").convert("RGBA")
        # compare what is visible: transparent pixels may carry any colour
        a, b = [Image.composite(x, Image.new("RGBA", x.size), x.getchannel("A")) for x in (ours, theirs)]
        if ours.size != theirs.size or a.tobytes() != b.tobytes():
            different.append(i)
    print(f"game vs build: {len(configs)} characters, {len(different)} differ"
          + (f" (first: {configs[different[0]]})" if different else ""))
    return not different


def main():
    args = sys.argv[1:]
    baked = write_game()
    rep = validate_all(GAME, GAME / "data")
    print_report(rep)
    ok = not rep["errors"]
    ok = check(baked) and ok
    if "--sheets" in args:
        sheets_png(baked)
    if "--verify" in args:
        rest = args[args.index("--verify") + 1:]
        ok = verify_game(rest[0], baked, int(rest[1]) if len(rest) > 1 and rest[1].isdigit() else 60) and ok
    print("CREATOR " + ("OK" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
