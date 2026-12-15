"""Pixel primitives. Geometry is only ever a membership test: a pixel is in the shape or it is not."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageOps

from .palette import PALETTE, rgba


def blank(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def put(img: Image.Image, x: int, y: int, color) -> None:
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), color)


def stamp(img: Image.Image, part: Image.Image, x: int, y: int) -> None:
    """Copy opaque pixels of `part` at an integer offset. No blending."""
    for py in range(part.height):
        for px in range(part.width):
            c = part.getpixel((px, py))
            if c[3]:
                put(img, x + px, y + py, c)


def line_points(x0: int, y0: int, x1: int, y1: int):
    """Bresenham, integers only."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def checker(x: int, y: int, phase: int = 0) -> bool:
    """True on half of the pixels in a chessboard. This is how the kit 'fades': never with alpha."""
    return (x + y + phase) % 2 == 0


def disc(img: Image.Image, cx: float, cy: float, r: float, color, ry_scale: float = 1.0) -> None:
    for y in range(img.height):
        for x in range(img.width):
            dx, dy = x + 0.5 - cx, (y + 0.5 - cy) / ry_scale
            if dx * dx + dy * dy <= r * r:
                img.putpixel((x, y), color)


def ring(img: Image.Image, cx: float, cy: float, r: float, thick: float, color,
         ry_scale: float = 1.0, dither: bool = False, phase: int = 0) -> None:
    """A ring is a distance test. `ry_scale` < 1 squashes it to the ground plane; `dither` thins it with a checkerboard."""
    for y in range(img.height):
        for x in range(img.width):
            dx, dy = x + 0.5 - cx, (y + 0.5 - cy) / ry_scale
            d = math.hypot(dx, dy)
            if abs(d - r) <= thick / 2 and (not dither or checker(x, y, phase)):
                img.putpixel((x, y), color)


def fill_rect(img: Image.Image, x: int, y: int, w: int, h: int, color) -> None:
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            put(img, xx, yy, color)


def mirror(img: Image.Image) -> Image.Image:
    """Exact left/right flip (allowed)."""
    return ImageOps.mirror(img)


def turn90(img: Image.Image, quarter_turns: int) -> Image.Image:
    """Exact quarter turns (allowed). Any other angle is not."""
    ops = {0: None, 1: Image.Transpose.ROTATE_90, 2: Image.Transpose.ROTATE_180, 3: Image.Transpose.ROTATE_270}
    op = ops[quarter_turns % 4]
    return img if op is None else img.transpose(op)


def remap_colors(img: Image.Image, mapping: dict, palette: dict | None = None) -> Image.Image:
    """Swap palette colours by name (a variant without redrawing): {'leaf2': 'blood2'}."""
    pal = palette or PALETTE
    table = {pal[a]: pal[b] for a, b in mapping.items()}
    out = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = img.getpixel((x, y))
            if a and (r, g, b) in table:
                out.putpixel((x, y), table[(r, g, b)] + (a,))
    return out


def bolt_path(p0, p1, jag: float, rng: random.Random, min_step: int = 4) -> list[tuple[int, int]]:
    """Irregular polyline by midpoint displacement. Endpoints stay put; displacement is strongest in the middle."""
    pts = [p0, p1]
    amp = jag
    while True:
        new = [pts[0]]
        long_seg = False
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy)
            if length <= min_step:
                new.append(b)
                continue
            long_seg = True
            nx, ny = -dy / length, dx / length
            off = rng.uniform(-amp, amp)
            mid = (round((a[0] + b[0]) / 2 + nx * off), round((a[1] + b[1]) / 2 + ny * off))
            new += [mid, b]
        pts = new
        amp *= 0.55
        if not long_seg:
            return pts


def strip(frames: list[Image.Image]) -> Image.Image:
    """Frames side by side (one row)."""
    w, h = frames[0].size
    sheet = blank(w * len(frames), h)
    for i, f in enumerate(frames):
        sheet.paste(f, (i * w, 0))
    return sheet


def grid(rows: list[list[Image.Image]]) -> Image.Image:
    w, h = rows[0][0].size
    sheet = blank(w * max(len(r) for r in rows), h * len(rows))
    for j, row in enumerate(rows):
        for i, f in enumerate(row):
            sheet.paste(f, (i * w, j * h))
    return sheet
