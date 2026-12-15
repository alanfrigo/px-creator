"""End-to-end demo: a hero hits a training post with a quick sword and then a heavy axe.

Shows every layer of the method working together, and renders a 'basic vs polished' comparison so the difference
between 'it works' and 'it feels good' is visible. Run:  python examples/demo_combat.py [outdir]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

from hero_anims import build_hero
from pxkit import feel
from pxkit.draw import blank, put
from pxkit.fx import Ctx, Fx
from pxkit.palette import ART, DATA, PALETTE, rgba
from pxkit.preview import save_gif, upscale
from pxkit.px import parse_px, render_px
from pxkit.runtime import attack_frame, cycle_frame
from pxkit.vfxart import all_sheets
from pxkit.weapons import CELL, GRIP, weapon_sheet, weapon_sprite

W, H, M = 128, 72, 12            # world size and the margin that hides the shake
DT = 0.02                        # 50 fps: an exact GIF frame time
FACING = (1, 0)


def ground() -> Image.Image:
    """Plain ground with sparse detail: calm background, high-contrast actors."""
    g = blank(W + 2 * M, H + 2 * M)
    base, lo, hi, tuft = (rgba(n) for n in ("leaf3", "leaf4", "leaf2", "leaf1"))
    for y in range(g.height):
        for x in range(g.width):
            h = (x * 73856093 ^ y * 19349663) % 100
            g.putpixel((x, y), lo if h < 6 else hi if h < 14 else tuft if h == 99 else base)
    return g


def shadow(img, cx, base_y, rx=6, ry=2, color="leaf4"):
    """Contact shadow: an ellipse that TOUCHES the sprite's lowest opaque row (measure it, don't guess)."""
    c = rgba(color)
    for y in range(base_y - ry, base_y + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - base_y) / ry) ** 2 <= 1:
                put(img, x, y, c)


def paste(img, spr, x, y):
    for yy in range(spr.height):
        for xx in range(spr.width):
            c = spr.getpixel((xx, yy))
            if c[3]:
                put(img, x + xx, y + yy, c)


def flash_sprite(spr, amount):
    """Hit flash in steps (0 / 0.55 / 1), stays inside the palette: full = glint, half = glint on a checkerboard."""
    if amount <= 0:
        return spr
    out = spr.copy()
    g = rgba("glint")
    for y in range(spr.height):
        for x in range(spr.width):
            if spr.getpixel((x, y))[3] and (amount >= 1 or (x + y) % 2 == 0):
                out.putpixel((x, y), g)
    return out


def run(polish: bool, outdir: Path):
    hero = build_hero()
    cache = {a: hero.frames(a, "E") for a in hero.anims}
    weapons = {w["id"]: w for w in json.loads((DATA / "weapons.json").read_text())["weapons"]}
    vfx = json.loads((DATA / "vfx.json").read_text())
    sheets = all_sheets()
    wsheets = {k: weapon_sheet(k) for k in ("sword", "axe")}
    dummy_img = render_px(parse_px(ART / "props" / "dummy.px"), "idle")
    fx = Fx(vfx, sheets, seed=7, preset="balanced")

    hx, hy = 40, 52
    dx, dy = 66, 52
    schedule = [(0.55, "sword"), (2.35, "axe")]
    total = 4.3
    # actor state
    freeze = {"hero": 0.0, "dummy": 0.0}
    atk = None                      # {"w": weapon, "t": seconds, "hit": bool}
    d_age = 99.0                    # seconds (un-frozen) since the dummy was hit
    d_power = 0.0
    idle_t = 0.0
    now = 0.0
    frames = []
    base = ground()
    log_events = []

    n = int(total / DT)
    for i in range(n):
        now = i * DT
        for t0, wid in schedule:
            if t0 - 1e-9 <= now < t0 + DT - 1e-9:
                atk = {"w": weapons[wid], "t": 0.0, "hit": False}
        # ---- hero clock (the cycle clock stops during hit-stop too)
        if freeze["hero"] > 0:
            freeze["hero"] -= DT
        else:
            if atk:
                atk["t"] += DT
            else:
                idle_t += DT * 1000
        if freeze["dummy"] > 0:
            freeze["dummy"] -= DT
        else:
            d_age += DT

        weapon = atk["w"] if atk else weapons["sword"]
        if atk:
            w = atk["w"]
            anim = hero.anims[w["anim"]]
            meta = {"phases": anim["phases"]}
            fi, phase = attack_frame(meta, w["windup"], w["active"], w["recovery"], atk["t"])
            frame, info = cache[w["anim"]][fi]
            if phase == "active" and not atk["hit"]:
                atk["hit"] = True
                ctx = Ctx(x=dx - 6, y=dy - 8, direction=FACING, facing=FACING, power=w["power"], orient=2, now=now)
                log_events.append((round(now, 2), w["id"], "impact"))
                if polish:
                    fx.play([f"swing.{w['id']}"], Ctx(x=hx + 4, y=hy - 7, direction=FACING, facing=FACING, power=w["power"], orient=2, now=now))
                    fx.play([f"impact.weapon.{w['id']}", "impact.material.wood"], ctx)
                    freeze["hero"] = freeze["dummy"] = w["hitstop"]
                d_age, d_power = 0.0, w["power"]
            if phase == "recover" and atk["t"] >= w["windup"] + w["active"] + w["recovery"] - 1e-6:
                atk = None
        if not atk:
            fi = cycle_frame({"dur": [p.dur for p in hero.anims["idle"]["poses"]]}, idle_t)
            frame, info = cache["idle"][fi]
            weapon = weapons["sword"] if now < 1.9 else weapons["axe"]

        if polish:
            fx.update(DT, now)
            sh = fx.shake.offset(now)
        else:
            sh = (0, 0)

        # ---- compose
        img = base.copy()
        fx.draw_sprites(img, "ground", M, M) if polish else None
        fx.draw_particles(img, "ground", M, M) if polish else None
        shadow(img, hx + M, hy + M)
        shadow(img, dx + M, dy + M)
        # dummy (flash, recoil and 1 px body shake only when polished)
        dsp, rx, ry, bs = dummy_img, 0, 0, 0
        if polish:
            rx, ry = feel.recoil(FACING, d_power, d_age)
            dsp = flash_sprite(dummy_img, feel.flash_amount(d_age, d_power))
            bs = feel.body_shake(d_age, d_power)
        paste(img, dsp, dx - 8 + rx + bs + M, dy - 14 + ry + M)
        # hero, weapon behind or in front of the body
        wi = info.get("weapon")
        wspr = None
        if wi and "orient" in wi:
            wspr = weapon_sprite(wsheets[weapon["sprite"]], wi["orient"])
        ox, oy = hx - 8 + M, hy - 14 + M
        if wspr and not wi["front"]:
            paste(img, wspr, ox + wi["x"] - GRIP[0], oy + wi["y"] - GRIP[1])
        paste(img, frame, ox, oy)
        if wspr and wi["front"]:
            paste(img, wspr, ox + wi["x"] - GRIP[0], oy + wi["y"] - GRIP[1])
        if polish:
            fx.draw_particles(img, "world", M, M)
            fx.draw_sprites(img, "top", M, M)
            fx.draw_particles(img, "top", M, M)
        frames.append(img.crop((M - sh[0], M - sh[1], M - sh[0] + W, M - sh[1] + H)))
    return frames, log_events, fx


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out"
    out.mkdir(parents=True, exist_ok=True)
    polished, events, fx = run(True, out)
    basic, _, _ = run(False, out)
    save_gif(polished, out / "combat_polished.gif", ms=20, scale=4)
    # side by side: basic (left) x polished (right)
    both = []
    for a, b in zip(basic, polished):
        im = Image.new("RGBA", (W * 2 + 2, H), (20, 18, 28, 255))
        im.paste(a, (0, 0)); im.paste(b, (W + 2, 0))
        both.append(im)
    save_gif(both, out / "combat_basic_vs_polished.gif", ms=20, scale=3)
    # contact strip around the first impact, 4x, for a quick look
    idx = [int(t / DT) for t in (0.5, 0.62, 0.70, 0.72, 0.76, 0.84, 0.95, 1.2)]
    strip = Image.new("RGBA", (W * 4, H * 2), (0, 0, 0, 255))
    for k, i in enumerate(idx):
        strip.paste(polished[i], ((k % 4) * W, (k // 4) * H))
    upscale(strip, 2).save(out / "contact_impact.png")
    print("events:", events)
    print("engine-side layers logged (light/flash/sound):", len(fx.log))
    for e in fx.log[:6]:
        print("  ", e)
    print("wrote", out)


if __name__ == "__main__":
    main()

