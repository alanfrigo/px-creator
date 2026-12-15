"""Build every generated asset from source (text parts + code) into <out>/assets, write the manifest, then validate.

    python examples/build_all.py [outdir]
Sources are the .px parts in art/parts, the generators in pxkit/ and the poses in examples/hero_anims.py.
The PNGs are OUTPUT: never edit them by hand, and the validator rejects PNGs that are not in the manifest.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from hero_anims import FOES, build_foe, build_hero_full
from iso_park import build_iso
from pxkit.palette import DATA, write_gpl
from pxkit.vfxart import all_sheets
from pxkit.weapons import SHAPES, weapon_sheet


def build(out: Path) -> dict:
    out = Path(out)
    assets = out / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    (assets / "char").mkdir(parents=True)
    (assets / "weapons").mkdir()
    (assets / "vfx").mkdir()
    manifest = {"cell_sizes": {}, "sheets": {}}

    chars = {"hero": build_hero_full("hero")}
    chars.update({n: build_foe(n, kw) for n, kw in FOES.items()})
    for cname, ch in chars.items():
        meta = ch.build(assets / "char")
        for anim in meta["anims"]:
            manifest["sheets"][f"char/{cname}_{anim}.png"] = {"kind": "char", "cell": [16, 16], "frames": meta["anims"][anim]["frames"], "dirs": len(meta["dirs"])}
        manifest["sheets"][f"char/{cname}.json"] = {"kind": "data"}

    (assets / "props").mkdir()
    from pxkit.px import parse_px, render_sheet
    from pxkit.palette import ART
    for pf in ("remains", "dummy"):
        render_sheet(parse_px(ART / "props" / f"{pf}.px")).save(assets / "props" / f"{pf}.png")
        manifest["sheets"][f"props/{pf}.png"] = {"kind": "prop", "cell": [16, 16]}

    for name in SHAPES:
        weapon_sheet(name).save(assets / "weapons" / f"{name}.png")
        manifest["sheets"][f"weapons/{name}.png"] = {"kind": "weapon", "cell": [32, 32]}

    (assets / "world").mkdir()
    from pxkit import world as W
    for name, (img, cw, ch, kind) in W.all_world_sheets().items():
        img.save(assets / "world" / f"{name}.png")
        manifest["sheets"][f"world/{name}.png"] = {"kind": kind, "cell": [cw, ch], "name": name}
    # the engine maps any 8-neighbour wall mask (N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128) to a column of wall.png
    (assets / "world" / "wall_blob.json").write_text(json.dumps({"lookup": W.BLOB_LOOKUP, "masks": W.BLOB_MASKS}), encoding="utf-8")
    manifest["sheets"]["world/wall_blob.json"] = {"kind": "data"}

    for name, (img, cw, ch) in all_sheets().items():
        img.save(assets / "vfx" / f"{name}.png")
        manifest["sheets"][f"vfx/{name}.png"] = {"kind": "vfx", "cell": [cw, ch], "name": name}

    manifest["sheets"].update(build_iso(assets / "iso"))

    (out / "data").mkdir(exist_ok=True)
    for f in DATA.glob("*.json"):              # the game reads the same data the art was built from
        shutil.copy(f, out / "data" / f.name)
    (out / "art_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    write_gpl(out / "palette.gpl")
    return manifest


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out"
    manifest = build(out)
    print(f"built {len(manifest['sheets'])} files into {out / 'assets'}")
    from pxkit.validate import validate_all, print_report
    rep = validate_all(out, DATA)
    print_report(rep)
    sys.exit(1 if rep["errors"] else 0)


if __name__ == "__main__":
    main()
