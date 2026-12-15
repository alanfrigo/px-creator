"""Rebuild the reference images in ../exemplos from the current code (run after changing poses, weapons or effects).

    python examples/make_exemplos.py
Writes elenco.png (every attack of the cast, 4 directions, weapon included), compare_stills.png (five instants of
the demo, without and with feedback) and combat_basic_vs_polished.gif. The Godot recording (arena_godot.gif) is made
by the Godot project itself: see godot/README.md.
"""
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

import demo_combat
from hero_anims import FOES, build_foe, build_hero_full
from pxkit.preview import contact_sheet, upscale
from pxkit.weapons import weapon_sheet

OUT = KIT.parent / "exemplos"


def elenco():
    hero = build_hero_full("hero")
    sheets = [contact_sheet(hero, "heavy", weapon_sheet("axe"), scale=3),
              contact_sheet(hero, "slash", weapon_sheet("sword"), scale=3)]
    for name, wpn in (("skeleton", "dagger"), ("goblin", "spear"), ("knight", "mace")):
        sheets.append(contact_sheet(build_foe(name, FOES[name]), "strike", weapon_sheet(wpn), scale=3))
    w = max(s.width for s in sheets)
    out = Image.new("RGB", (w, sum(s.height for s in sheets) + 6 * (len(sheets) - 1)), (20, 18, 28))
    y = 0
    for s in sheets:
        out.paste(s.convert("RGB"), (0, y))
        y += s.height + 6
    out.save(OUT / "elenco.png")


def stills():
    tmp = KIT / "out"
    tmp.mkdir(exist_ok=True)
    polished, _, _ = demo_combat.run(True, tmp)
    basic, _, _ = demo_combat.run(False, tmp)
    times = [0.60, 0.66, 2.55, 2.70, 2.86]      # sword wind-up, sword impact, axe raised, axe impact, axe recovery
    box = (14, 18, 122, 70)
    cw, ch = box[2] - box[0], box[3] - box[1]
    out = Image.new("RGB", (cw * 2 + 3, ch * len(times) + 3 * (len(times) - 1)), (20, 18, 28))
    for k, t in enumerate(times):
        i = int(round(t / demo_combat.DT))
        out.paste(basic[i].convert("RGB").crop(box), (0, k * (ch + 3)))
        out.paste(polished[i].convert("RGB").crop(box), (cw + 3, k * (ch + 3)))
    upscale(out, 3).save(OUT / "compare_stills.png")
    demo_combat.main.__globals__["sys"].argv = [sys.argv[0], str(tmp)]
    demo_combat.main()
    shutil.copy(tmp / "combat_basic_vs_polished.gif", OUT / "combat_basic_vs_polished.gif")
    shutil.copy(tmp / "contact_impact.png", OUT / "contact_impact.png")


if __name__ == "__main__":
    elenco()
    stills()
    print("wrote", OUT)
