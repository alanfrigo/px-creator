"""Review helpers. Magnification here is for LOOKING only (integer, nearest) and never enters the game assets."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from .draw import blank, put
from .palette import PALETTE
from .weapons import CELL, GRIP, weapon_sprite


def upscale(img: Image.Image, k: int) -> Image.Image:
    return img.resize((img.width * k, img.height * k), Image.Resampling.NEAREST)


def checker_bg(w: int, h: int, a=(54, 54, 70), b=(66, 66, 84)) -> Image.Image:
    img = Image.new("RGBA", (w, h), a + (255,))
    for y in range(h):
        for x in range(w):
            if (x // 2 + y // 2) % 2:
                img.putpixel((x, y), b + (255,))
    return img


def with_weapon(frame: Image.Image, info: dict, wsheet: Image.Image | None, pad: int = 8) -> Image.Image:
    """16x16 body + its weapon sprite on a 32x32 canvas (the weapon sticks out of the 16x16 cell)."""
    out = blank(frame.width + 2 * pad * 2, frame.height + 2 * pad * 2)
    ox = oy = pad * 2
    w = info.get("weapon")
    drawn = wsheet is not None and w and "orient" in w
    spr = weapon_sprite(wsheet, w["orient"]) if drawn else None

    def paste(img, x, y):
        for yy in range(img.height):
            for xx in range(img.width):
                c = img.getpixel((xx, yy))
                if c[3]:
                    put(out, x + xx, y + yy, c)

    if drawn and not w["front"]:
        paste(spr, ox + w["x"] - GRIP[0], oy + w["y"] - GRIP[1])
    paste(frame, ox, oy)
    if drawn and w["front"]:
        paste(spr, ox + w["x"] - GRIP[0], oy + w["y"] - GRIP[1])
    return out


def contact_sheet(character, anim: str, wsheet=None, dirs=None, scale: int = 6, palette=None) -> Image.Image:
    """One row per direction, one column per frame, weapon included. Look at W/E and N, not only S."""
    dirs = dirs or character.dirs
    rows = []
    for d in dirs:
        rows.append([with_weapon(f, i, wsheet) for f, i in character.frames(anim, d, palette)])
    cw, ch = rows[0][0].size
    sheet = checker_bg(cw * max(len(r) for r in rows), ch * len(rows))
    for j, r in enumerate(rows):
        for i, im in enumerate(r):
            sheet.alpha_composite(im, (i * cw, j * ch))
    return upscale(sheet, scale)


def save_gif(frames: list[Image.Image], path: Path, ms: int = 20, scale: int = 4, loop: int = 0) -> None:
    """GIF with a palette built from every DISTINCT colour of every frame (pixel art has few; a median-cut palette
    would drop the rare ones, e.g. the flame's amber). No dithering, nearest magnification."""
    big = [upscale(f.convert("RGB"), scale) for f in frames]
    colors = set()
    for f in frames:
        colors |= {c for _, c in f.convert("RGB").getcolors(maxcolors=1 << 20)}
    colors = sorted(colors)
    if len(colors) > 256:
        raise ValueError(f"{len(colors)} distinct colours: more than a GIF palette can hold exactly")
    pal_img = Image.new("P", (1, 1))
    flat = [v for c in colors for v in c] + [0] * (768 - 3 * len(colors))
    pal_img.putpalette(flat)
    out = [b.quantize(palette=pal_img, dither=Image.Dither.NONE) for b in big]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=loop, disposal=1, optimize=False)
