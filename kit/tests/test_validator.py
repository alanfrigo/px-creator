"""Plant known defects in a copy of the build and demand that the validator catches EACH one.
    python tests/test_validator.py        -> prints 'DEFECTS CAUGHT n/n' and exits 1 if any slipped through.
A clean build must also pass (otherwise 'caught' could just mean 'always failing')."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image, ImageFilter

import creator24
import creator24_parts
from build_all import build
from dog_anims import anims as dog_poses, dog as make_dog
from pxkit.palette import DATA, PALETTE
from pxkit.validate import check_capture, validate_all


def edit_json(path: Path, fn):
    d = json.loads(path.read_text(encoding="utf-8"))
    fn(d)
    path.write_text(json.dumps(d), encoding="utf-8")


def edit_png(path: Path, fn):
    im = Image.open(path).convert("RGBA")
    fn(im)
    im.save(path)


def add_dog(out: Path, poses: dict):
    """Builds the example four-legged creature into a build folder and lists it in the manifest."""
    meta = make_dog().build(poses, out / "assets/char", "dog")

    def add(man):
        for anim, m in meta["anims"].items():
            man["sheets"][f"char/dog_{anim}.png"] = {"kind": "char", "cell": meta["cell"], "frames": m["frames"], "dirs": 1}
        man["sheets"]["char/dog.json"] = {"kind": "data"}
    edit_json(out / "art_manifest.json", add)


def main():
    work = Path(tempfile.mkdtemp(prefix="pxkit_test_"))
    base_out = work / "base"
    build(base_out, "gallery")
    shutil.copytree(base_out / "data", work / "base_data")
    clean = validate_all(base_out, work / "base_data")
    assert not clean["errors"], f"a clean build must pass, got: {clean['errors'][:3]}"

    def antialias(o, d):      edit_png(o / "assets/vfx/hit_flash.png", lambda im: im.putpixel((8, 8), (255, 226, 122, 128)))
    def off_palette(o, d):    edit_png(o / "assets/char/hero_idle.png", lambda im: im.putpixel((8, 5), (1, 2, 3, 255)))
    def bad_grid(o, d):       Image.new("RGBA", (30, 8), (0, 0, 0, 0)).save(o / "assets/vfx/sparkle.png")
    def floating_feet(o, d):
        def f(im):
            cell = im.crop((0, 0, 16, 16)); blank = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
            im.paste(blank, (0, 0)); im.paste(cell, (0, -1))
        edit_png(o / "assets/char/hero_idle.png", f)
    def upscaled(o, d):
        def f(im):
            small = im.crop((0, 0, 16, 16)).resize((8, 8), Image.Resampling.NEAREST)
            im.paste(small.resize((16, 16), Image.Resampling.NEAREST), (0, 0))
        edit_png(o / "assets/char/hero_walk.png", f)
    def orphan(o, d):         Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(o / "assets/vfx/pasted_from_elsewhere.png")
    def too_many_colors(o, d):
        def f(im):
            for i, c in enumerate([(20, 18, 28), (36, 32, 58), (58, 58, 92), (196, 200, 207), (147, 153, 166), (107, 112, 128), (72, 76, 92), (244, 241, 230), (201, 150, 106), (154, 107, 69), (110, 74, 49), (255, 226, 122)]):
                im.putpixel((i, 1), c + (255,))
        edit_png(o / "assets/vfx/smoke_puff.png", f)
    def missing_preset(o, d): edit_json(d / "vfx.json", lambda j: j["effects"]["swing.sword"].append({"p": "does_not_exist"}))
    def missing_sheet(o, d):  edit_json(d / "vfx.json", lambda j: j["effects"]["swing.sword"].append({"s": "does_not_exist"}))
    def preset_5_colors(o, d): edit_json(d / "vfx.json", lambda j: j["particles"]["sparks"].__setitem__("colors", ["glint", "amber1", "amber2", "amber3", "amber4"]))
    def preset_bad_color(o, d): edit_json(d / "vfx.json", lambda j: j["particles"]["sparks"].__setitem__("colors", ["glint", "hot_pink"]))
    def flash_too_strong(o, d): edit_json(d / "vfx.json", lambda j: j["effects"]["impact.weapon.axe"].append({"f": "#ffffff", "a": 0.5, "dur": 0.1}))
    def weapon_no_anim(o, d): edit_json(d / "weapons.json", lambda j: j["weapons"][0].__setitem__("anim", "nonexistent"))
    def weapon_zero_active(o, d): edit_json(d / "weapons.json", lambda j: j["weapons"][0].__setitem__("active", 0))
    def weapon_no_trail(o, d): edit_json(d / "weapons.json", lambda j: j["weapons"][1].__setitem__("trail", "no_such_sheet"))
    def anim_without_active(o, d):
        edit_json(o / "assets/char/hero.json", lambda j: j["anims"]["slash"]["phases"].__setitem__("active", []))
    def min_gt_max(o, d):     edit_json(d / "vfx.json", lambda j: j["particles"]["dust"].__setitem__("life_min", 9))
    def floating_prop(o, d):
        def f(im):
            cell = im.crop((0, 0, 24, 24)); blank = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
            im.paste(blank, (0, 0)); im.paste(cell, (0, -1))
        edit_png(o / "assets/world/boulder.png", f)
    def prop_no_sheet(o, d):  edit_json(d / "props.json", lambda j: j["props"][0].__setitem__("sheet", "no_such_sheet"))
    def prop_silent(o, d):    edit_json(d / "props.json", lambda j: j["props"][2].__setitem__("material", "jelly"))
    def sliding_paws(o, d):   # the body advances 2 px less per pose than the planted paws were drawn for
        add_dog(o, {a: [replace(p, adv=p.adv - 2 if p.adv else 0) for p in v] for a, v in dog_poses().items()})
    def iso_too_many_colors(o, d):
        def f(im):
            for i, c in enumerate(list(PALETTE.values())[:33]):   # 33 palette colours: over the iso budget of 32
                im.putpixel((20 + i % 11, 20 + i // 11), c + (255,))
        edit_png(o / "assets/iso/stall_red.png", f)
    def iso_no_origin(o, d):
        edit_json(o / "art_manifest.json", lambda j: j["sheets"]["iso/tree.png"].pop("origin"))

    defects = [
        ("alpha antialias pixel", antialias, "partial alpha"),
        ("colour outside the palette", off_palette, "not in the palette"),
        ("sheet not on the cell grid", bad_grid, "whole number"),
        ("feet floating one row up", floating_feet, "feet end on row"),
        ("art magnified 2x", upscaled, "looks magnified"),
        ("PNG without a source/manifest entry", orphan, "no entry in art_manifest"),
        ("frame with 12 colours", too_many_colors, "colours (limit"),
        ("effect points to a missing particle preset", missing_preset, "does not exist"),
        ("effect points to a missing sprite sheet", missing_sheet, "not in the manifest"),
        ("particle preset with 5 colours", preset_5_colors, "(1-4 allowed)"),
        ("particle colour not in the palette", preset_bad_color, "hot_pink"),
        ("screen flash alpha 0.5", flash_too_strong, "> 0.3"),
        ("weapon with a missing animation", weapon_no_anim, "does not exist"),
        ("weapon with active = 0", weapon_zero_active, "active must be > 0"),
        ("weapon with a missing trail sheet", weapon_no_trail, "trail sheet"),
        ("animation without an active phase", anim_without_active, "lacks a windup/active/recover"),
        ("particle min greater than max", min_gt_max, "greater than its max"),
        ("scenery prop floating one row up", floating_prop, "base ends on row"),
        ("prop pointing to a missing sheet", prop_no_sheet, "is not in the manifest"),
        ("prop whose material has no impact effect", prop_silent, "hits would be silent"),
        ("creature whose planted paws slide", sliding_paws, "planted paw slides"),
        ("isometric frame with 33 colours", iso_too_many_colors, "colours (limit 32)"),
        ("isometric sheet without an origin", iso_no_origin, "iso sheet without origin"),
    ]
    caught = 0
    for name, plant, needle in defects:
        out, data = work / ("o_" + str(abs(hash(name)))), work / ("d_" + str(abs(hash(name))))
        shutil.copytree(base_out, out); shutil.copytree(base_out / "data", data)
        plant(out, data)
        rep = validate_all(out, data)
        hit = any(needle in e for e in rep["errors"])
        caught += hit
        print(("CAUGHT " if hit else "MISSED ") + name + ("" if hit else f"   (errors: {rep['errors'][:2]})"))

    # positive control: the example creature as authored must pass (its paws are nailed to the floor)
    out = work / "dog_ok"
    shutil.copytree(base_out, out)
    add_dog(out, dog_poses())
    dog_rep = validate_all(out, work / "base_data")
    dog_ok = not dog_rep["errors"] and not dog_rep["warnings"]
    print(("PASSED " if dog_ok else "FAILED ") + "the example creature is accepted" + ("" if dog_ok else f"   ({dog_rep})"))

    # screenshot check: bilinear blur must break the uniform-block rule, a clean nearest scale must pass
    shot = work / "shot_clean.png"
    Image.new("RGB", (8, 8), (10, 20, 30)).resize((32, 32), Image.Resampling.NEAREST).save(shot)
    src = Image.new("RGB", (8, 8)); [src.putpixel((x, y), (x * 30, y * 30, 90)) for x in range(8) for y in range(8)]
    src.resize((32, 32), Image.Resampling.NEAREST).save(shot)
    clean_ok = not check_capture(shot, 4)
    src.resize((32, 32), Image.Resampling.BILINEAR).save(work / "shot_blur.png")
    blur_caught = bool(check_capture(work / "shot_blur.png", 4))
    print(("CAUGHT " if blur_caught else "MISSED ") + "screenshot with a bilinear filter")
    print(("PASSED " if clean_ok else "FAILED ") + "clean nearest screenshot is accepted")
    caught += blur_caught

    # the 24 px layered character: its own build (feet row declared in the manifest, "layer" sheets with empty frames)
    base24 = work / "creator"
    baked = creator24.write_game(base24)
    clean24 = validate_all(base24, base24 / "data")
    creator_ok = not clean24["errors"]
    print(("PASSED " if creator_ok else "FAILED ") + "the 24 px layered character is accepted"
          + ("" if creator_ok else f"   ({clean24['errors'][:2]})"))

    def floating_24(o):
        def f(im):
            cell = im.crop((0, 0, 24, 24)); im.paste(Image.new("RGBA", (24, 24), (0, 0, 0, 0)), (0, 0)); im.paste(cell, (0, -1))
        edit_png(o / "assets/char/default_m.png", f)

    def empty_frame(o):     # only "layer" sheets may have one
        edit_png(o / "assets/char/default_m.png", lambda im: im.paste(Image.new("RGBA", (24, 24), (0, 0, 0, 0)), (0, 0)))

    creator_defects = [("24 px character floating above its declared feet row", floating_24, "expected 22"),
                       ("empty frame in a character sheet", empty_frame, "is empty")]
    for name, plant, needle in creator_defects:
        out = work / ("c_" + str(abs(hash(name))))
        shutil.copytree(base24, out)
        plant(out)
        rep = validate_all(out, out / "data")
        hit = any(needle in e for e in rep["errors"])
        caught += hit
        print(("CAUGHT " if hit else "MISSED ") + name + ("" if hit else f"   (errors: {rep['errors'][:2]})"))

    # an option that changes nothing on screen: the earring drawn BEFORE the hair disappears under it
    buried = {d: [s for s in slots if s != "detailtop"] for d, slots in creator24_parts.ORDER.items()}
    for slots in buried.values():
        slots.insert(slots.index("hair"), "detailtop")
    dead = [k for k, v in creator24.closest_options(baked, buried).items() if v[0] == 0]
    visible = all(v[0] > 0 for v in creator24.closest_options(baked).values())
    hit = ("f", "detail") in dead
    caught += hit
    print(("CAUGHT " if hit else "MISSED ") + "option with no visible effect (earring hidden under the hair)")
    print(("PASSED " if visible else "FAILED ") + "every option as authored changes what is seen")
    creator_ok = creator_ok and visible

    # screen composition: the clean test screen must pass, each planted composition defect must be reported
    import composition_check
    from composition_check import VARIANTS, build as build_screen
    composition_check.ASSETS = base_out / "assets"          # the fresh build, not whatever is in out/
    from pxkit.compose import check_composition
    comp_total = 0
    for name, kw, needle in VARIANTS:
        ground, layers, cap = build_screen(**kw)
        rep = check_composition(ground, layers, text_cap=cap)
        found = rep["errors"] + rep["warnings"]
        if needle is None:
            clean_ok = clean_ok and not found
            print(("PASSED " if not found else "FAILED ") + "clean test screen has no composition finding" +
                  ("" if not found else f"   ({found[:2]})"))
            continue
        comp_total += 1
        hit = any(needle in e for e in found)
        caught += hit
        print(("CAUGHT " if hit else "MISSED ") + "screen: " + name + ("" if hit else f"   (found: {found[:2]})"))
    total = len(defects) + len(creator_defects) + 1 + 1 + comp_total     # +earring, +screenshot
    print(f"DEFECTS CAUGHT {caught}/{total}")
    shutil.rmtree(work, ignore_errors=True)
    sys.exit(0 if caught == total and clean_ok and dog_ok and creator_ok else 1)


if __name__ == "__main__":
    main()
