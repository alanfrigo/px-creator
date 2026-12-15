"""Build and validate one perspective. Run python -I examples/build_all.py --help."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from pxkit.palette import DATA, PALETTE, write_gpl

MODES = ("topdown", "iso", "sideview")
PREFERENCE = KIT / "perspective.json"


def build_topdown(assets: Path, manifest: dict):
    from hero_anims import FOES, build_foe, build_hero_full
    from pxkit.weapons import SHAPES, weapon_sheet

    (assets / "char").mkdir(parents=True)
    (assets / "weapons").mkdir()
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


def build_vfx(assets: Path, manifest: dict):
    from pxkit.vfxart import all_sheets

    (assets / "vfx").mkdir()
    for name, (img, cw, ch) in all_sheets().items():
        img.save(assets / "vfx" / f"{name}.png")
        manifest["sheets"][f"vfx/{name}.png"] = {"kind": "vfx", "cell": [cw, ch], "name": name}


def build(out: Path, perspective: str = "topdown") -> dict:
    """Explicit for library callers. Only the CLI consults the project preference."""
    if perspective not in (*MODES, "gallery"):
        raise ValueError(f"Unknown perspective: {perspective}")
    out = Path(out)
    assets = out / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    assets.mkdir(parents=True)
    manifest = {"perspective": perspective, "cell_sizes": {}, "sheets": {}}
    palette = PALETTE
    if perspective in ("topdown", "gallery"):
        build_topdown(assets, manifest)
    if perspective != "iso":
        build_vfx(assets, manifest)
    if perspective == "sideview":
        from scene_pool import build_scene_assets
        build_scene_assets(out, manifest["sheets"])
    if perspective in ("iso", "gallery"):
        from iso_park import build_iso
        from pxkit.iso import PALETTE as iso_palette
        palette = iso_palette
        manifest["sheets"].update(build_iso(assets / "iso"))

    data = out / "data"
    data.mkdir(exist_ok=True)
    if perspective in ("topdown", "gallery"):
        for f in DATA.glob("*.json"):
            shutil.copy(f, data / f.name)
    elif perspective == "sideview":
        for name in ("palette.json", "vfx.json"):
            shutil.copy(DATA / name, data / name)
    if perspective in ("iso", "gallery"):
        colors = {k: "#%02x%02x%02x" % rgb for k, rgb in palette.items()}
        (data / "palette.json").write_text(json.dumps({"name": "iso", "colors": colors}, indent=2), encoding="utf-8")
    (out / "art_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    write_gpl(out / "palette.gpl", palette)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outdir", nargs="?", type=Path, help="output directory (assets/ is regenerated)")
    modes = parser.add_mutually_exclusive_group()
    for mode in MODES:
        modes.add_argument("--" + mode, dest="mode", action="store_const", const=mode)
    parser.add_argument("--remember", action="store_true", help="save the selected mode in kit/perspective.json")
    args = parser.parse_args()
    mode = args.mode
    if args.remember and not mode:
        parser.error("--remember requires a perspective flag")
    if not mode and PREFERENCE.exists():
        try:
            mode = json.loads(PREFERENCE.read_text(encoding="utf-8"))["perspective"]
            if mode not in MODES:
                raise ValueError("expected topdown, iso or sideview")
        except (ValueError, KeyError, TypeError) as exc:
            parser.error(f"Invalid {PREFERENCE}: {exc}")
    mode = mode or "topdown"
    out = args.outdir or KIT / "out" / ("" if mode == "topdown" else mode)
    if mode != "topdown" and out.resolve() == (KIT / "godot").resolve():
        parser.error("The Godot arena requires --topdown. Choose another output folder.")
    manifest = build(out, mode)
    print(f"built {len(manifest['sheets'])} files ({mode}) into {out / 'assets'}")
    from pxkit.validate import validate_all, print_report
    rep = validate_all(out, out / "data")
    print_report(rep)
    if rep["errors"]:
        sys.exit(1)
    if args.remember:
        PREFERENCE.write_text(json.dumps({"perspective": mode}) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
