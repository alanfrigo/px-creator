"""Automatic validation. A generator without a validator produces silent garbage, and a validator that was never
tested against a planted defect proves nothing (see tests/test_validator.py)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageChops

from .palette import load_palette, palette_rgb_set

LAYER_KEYS = {"p", "s", "l", "k", "f", "snd"}
DIRS = {"hit", "face", "back", "up", "none"}
COLOR_WARN, COLOR_ERR = 8, 10     # colours per frame: aim for 4-8
COLOR_LIMITS = {"iso": (24, 32)}


def _cells(img: Image.Image, cw: int, ch: int):
    for j in range(img.height // ch):
        for i in range(img.width // cw):
            yield i, j, img.crop((i * cw, j * ch, i * cw + cw, j * ch + ch))


def check_image(rel: str, img: Image.Image, cell, pal_rgb, kind: str, rep: dict, feet: int = 14):
    """feet: the row every frame of a "char" sheet must end on (manifest "feet"; 14 is the 16 px cell)."""
    err, warn = rep["errors"], rep["warnings"]
    if img.mode != "RGBA":
        err.append(f"{rel}: mode {img.mode}, expected RGBA")
        return
    cw, ch = cell
    if img.width % cw or img.height % ch:
        err.append(f"{rel}: size {img.size} is not a whole number of {cw}x{ch} cells")
        return
    alpha = img.getchannel("A").histogram()
    partial = any(alpha[1:255])
    colors = img.getcolors(img.width * img.height)
    bad_color = any(a and (r, g, b) not in pal_rgb for _, (r, g, b, a) in colors)
    if partial or bad_color:
        px = img.load()
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = px[x, y]
                if a not in (0, 255):
                    err.append(f"{rel}: partial alpha {a} at ({x},{y}) (anti-aliasing / blending is forbidden)")
                    return
                if a and (r, g, b) not in pal_rgb:
                    err.append(f"{rel}: colour {(r, g, b)} at ({x},{y}) is not in the palette")
                    return
    warn_limit, err_limit = COLOR_LIMITS.get(kind, (COLOR_WARN, COLOR_ERR))
    for i, j, cell_img in _cells(img, cw, ch):
        ch_alpha = cell_img.getchannel("A")
        opaque = ch_alpha.histogram()[255]
        if not opaque:
            # a corner set has an empty piece (mask 0) on purpose; a character layer draws nothing in some directions
            if kind not in ("vfx", "tileset", "layer"):
                err.append(f"{rel}: frame ({i},{j}) is empty")
            continue
        n = len({(r, g, b) for _, (r, g, b, a) in cell_img.getcolors(cw * ch) if a})
        if n > err_limit:
            err.append(f"{rel}: frame ({i},{j}) uses {n} colours (limit {err_limit})")
        elif n > warn_limit:
            warn.append(f"{rel}: frame ({i},{j}) uses {n} colours (aim for 4-{warn_limit})")
        if opaque >= 24 and cw >= 8 and _looks_upscaled(cell_img):
            err.append(f"{rel}: frame ({i},{j}) looks magnified (every aligned 2x2 block is uniform)")
        if kind == "prop" and (base := ch_alpha.getbbox()[3] - 1) != ch - 2:
            # every prop stands on the row above its cell's last one, so the engine can place the contact shadow
            err.append(f"{rel}: frame ({i},{j}) base ends on row {base}, expected {ch - 2}")
        if kind == "char":
            bbox = ch_alpha.getbbox()
            bottom = bbox[3] - 1
            if bottom != feet:
                err.append(f"{rel}: frame ({i},{j}) feet end on row {bottom}, expected {feet}")


def _looks_upscaled(cell_img: Image.Image) -> bool:
    w, h = cell_img.size
    w, h = w // 2 * 2, h // 2 * 2
    if not w or not h:
        return True
    cropped = cell_img.crop((0, 0, w, h))
    small = cropped.resize((w // 2, h // 2), Image.Resampling.NEAREST)
    restored = small.resize((w, h), Image.Resampling.NEAREST)
    diff = ImageChops.difference(cropped, restored)
    return all(diff.getchannel(channel).getbbox() is None for channel in ("R", "G", "B", "A"))


def check_capture(path: Path, scale: int) -> list[str]:
    """A screenshot of the running game: every native pixel must be a uniform scale x scale block
    (a bilinear filter or a fractional scale breaks this)."""
    img = Image.open(path).convert("RGB")
    bad = []
    w, h = img.width // scale * scale, img.height // scale * scale
    region = img.crop((0, 0, w, h))
    small = region.resize((w // scale, h // scale), Image.Resampling.NEAREST)
    restored = small.resize((w, h), Image.Resampling.NEAREST)
    if ImageChops.difference(region, restored).getbbox() is None:
        return bad
    px = img.load()
    for y in range(0, h, scale):
        for x in range(0, w, scale):
            first = px[x, y]
            for dy in range(scale):
                for dx in range(scale):
                    if px[x + dx, y + dy] != first:
                        bad.append(f"{path.name}: block at ({x},{y}) is not uniform")
                        return bad
    return bad


def check_data(data_dir: Path, manifest: dict, assets_char_json: dict | None, pal: dict, rep: dict):
    err, warn = rep["errors"], rep["warnings"]
    vfx = json.loads((data_dir / "vfx.json").read_text(encoding="utf-8"))
    sheets = {v["name"] for v in manifest["sheets"].values() if v.get("kind") == "vfx"}
    for pname, p in vfx["particles"].items():
        if not 1 <= len(p["colors"]) <= 4:
            err.append(f"vfx particle '{pname}': {len(p['colors'])} colours (1-4 allowed)")
        for c in p["colors"]:
            if c not in pal:
                err.append(f"vfx particle '{pname}': colour '{c}' is not in the palette")
        if p.get("count_min", 0) > p.get("count_max", 0) or p.get("life_min", 0) > p.get("life_max", 0) or p.get("speed_min", 0) > p.get("speed_max", 0):
            err.append(f"vfx particle '{pname}': a min is greater than its max")
        if p.get("shape", "cone") not in {"point", "cone", "ring", "area", "line"}:
            err.append(f"vfx particle '{pname}': unknown shape")
    for key, layers in vfx["effects"].items():
        for i, L in enumerate(layers):
            where = f"vfx effect '{key}' layer {i}"
            if not (set(L) & LAYER_KEYS):
                err.append(f"{where}: no known layer type")
            if "p" in L and L["p"] not in vfx["particles"]:
                err.append(f"{where}: particle preset '{L['p']}' does not exist (it would silently do nothing)")
            if "s" in L and L["s"] not in sheets:
                err.append(f"{where}: sprite sheet '{L['s']}' is not in the manifest")
            if L.get("dir", "hit") not in DIRS and "p" in L:
                err.append(f"{where}: unknown dir '{L.get('dir')}'")
            if "f" in L and L.get("a", 0) > 0.3:
                err.append(f"{where}: screen flash alpha {L['a']} > 0.3")
            if L.get("delay", 0) < 0:
                err.append(f"{where}: negative delay")
    if manifest.get("perspective") == "sideview":
        return  # the side-view scene shares VFX but has no arena weapons or world props
    weapons = json.loads((data_dir / "weapons.json").read_text(encoding="utf-8"))["weapons"]
    seen = set()
    for w in weapons:
        wid = w["id"]
        if wid in seen:
            err.append(f"weapon '{wid}': duplicate id")
        seen.add(wid)
        for k in ("windup", "active", "recovery"):
            if not w.get(k, 0) > 0:
                err.append(f"weapon '{wid}': {k} must be > 0")
        if w.get("windup", 1) < 0.05:
            warn.append(f"weapon '{wid}': windup < 0.05 s leaves fewer than 3 frames at 60 fps, the anticipation will not read")
        if w.get("trail") and w["trail"] not in sheets:
            err.append(f"weapon '{wid}': trail sheet '{w['trail']}' is not in the manifest")
        if assets_char_json is not None:
            a = assets_char_json["anims"].get(w["anim"])
            if a is None:
                err.append(f"weapon '{wid}': animation '{w['anim']}' does not exist")
            elif not a.get("phases") or any(not a["phases"].get(ph) for ph in ("windup", "active", "recover")):
                err.append(f"weapon '{wid}': animation '{w['anim']}' lacks a windup/active/recover phase")
            elif len(a["phases"]["active"]) != 1:
                warn.append(f"weapon '{wid}': animation '{w['anim']}' should have exactly ONE active frame (the impact)")
        for k in (f"swing.{wid}", f"impact.weapon.{wid}"):
            if k not in vfx["effects"]:
                warn.append(f"weapon '{wid}': no effect '{k}'")
    check_props(data_dir, manifest, vfx, rep)


def check_props(data_dir: Path, manifest: dict, vfx: dict, rep: dict):
    """Scenery objects: the sheet must exist, the material must have an impact effect (or hits on it are silent)."""
    f = data_dir / "props.json"
    if not f.exists():
        return
    err = rep["errors"]
    world = {v.get("name") for v in manifest["sheets"].values() if v.get("kind") in ("prop", "tile", "tileset", "decor")}
    seen = set()
    for p in json.loads(f.read_text(encoding="utf-8"))["props"]:
        pid = p["id"]
        if pid in seen:
            err.append(f"prop '{pid}': duplicate id")
        seen.add(pid)
        if p.get("sheet") not in world:
            err.append(f"prop '{pid}': sheet '{p.get('sheet')}' is not in the manifest")
        if f"impact.material.{p.get('material')}" not in vfx["effects"]:
            err.append(f"prop '{pid}': material '{p.get('material')}' has no impact.material effect (hits would be silent)")
        if not p.get("hp", 0) > 0 or not p.get("radius", 0) > 0:
            err.append(f"prop '{pid}': hp and radius must be > 0")
        if p.get("falls") and "tree_fall" not in world:
            err.append(f"prop '{pid}': falls but there is no tree_fall sheet")


def check_motion(assets: Path, manifest: dict, rep: dict):
    """A paw (or foot) on the ground must not slide. Sheets built by creature.py carry the measure, per animation, in their JSON:
    px a planted paw moves in the world between two consecutive poses (see creature.foot_slip)."""
    for rel, meta in manifest["sheets"].items():
        f = assets / rel
        if meta["kind"] != "data" or f.suffix != ".json" or not f.exists():
            continue
        for name, anim in (json.loads(f.read_text(encoding="utf-8")).get("anims") or {}).items():
            slip = anim.get("foot_slip", 0)
            if slip > 1:
                rep["errors"].append(f"{rel}: anim '{name}': a planted paw slides {slip} px; move the body by the pose's `adv` "
                                     f"or keep the paw where it landed")
            elif slip == 1:
                rep["warnings"].append(f"{rel}: anim '{name}': a planted paw slides 1 px")


def validate_all(out_dir: Path, data_dir: Path, palette_path: Path | None = None) -> dict:
    rep = {"errors": [], "warnings": [], "checked": 0}
    out_dir, data_dir = Path(out_dir), Path(data_dir)
    pal = load_palette(palette_path or data_dir / "palette.json")
    rgb = palette_rgb_set(pal)
    if len(set(pal.values())) != len(pal):
        rep["errors"].append("palette: duplicate colours")
    manifest = json.loads((out_dir / "art_manifest.json").read_text(encoding="utf-8"))
    assets = out_dir / "assets"
    listed = set(manifest["sheets"])
    on_disk = {p.relative_to(assets).as_posix() for p in assets.rglob("*") if p.is_file()}
    for orphan in sorted(on_disk - listed):
        rep["errors"].append(f"{orphan}: file has no entry in art_manifest.json (art that did not come from a source)")
    for rel, meta in manifest["sheets"].items():
        if meta["kind"] == "iso" and (not isinstance(meta.get("origin"), list) or len(meta["origin"]) != 2 or any(type(v) is not int for v in meta["origin"])):
            rep["errors"].append(f"{rel}: iso sheet without origin")
        if meta["kind"] == "data":
            continue
        f = assets / rel
        if not f.exists():
            rep["errors"].append(f"{rel}: listed in the manifest but missing")
            continue
        with Image.open(f) as img:
            check_image(rel, img, tuple(meta["cell"]), rgb, meta["kind"], rep, meta.get("feet", 14))
        rep["checked"] += 1
    char_json = None
    cj = assets / "char" / "hero.json"
    if cj.exists():
        char_json = json.loads(cj.read_text(encoding="utf-8"))
    if manifest.get("perspective") != "iso":
        check_data(data_dir, manifest, char_json, pal, rep)
    check_motion(assets, manifest, rep)
    return rep


def print_report(rep: dict):
    for w in rep["warnings"]:
        print("WARN ", w)
    for e in rep["errors"]:
        print("ERROR", e)
    print(f"{rep['checked']} images checked, {len(rep['errors'])} errors, {len(rep['warnings'])} warnings")
    print("VALIDATION " + ("FAILED" if rep["errors"] else "OK"))
