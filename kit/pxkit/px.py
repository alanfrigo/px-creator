""".px text art: one character is one pixel. The source of every hand-drawn asset is text, never a painted PNG.

    # comment
    size: 16x16
    legend:
      K = ink            one symbol per palette colour; '.' is transparent
    frame: idle
    ................     exactly <height> rows of exactly <width> characters
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .palette import PALETTE, rgba


@dataclass
class PxFile:
    path: Path
    width: int
    height: int
    legend: dict
    frames: list  # [(name, [rows])]

    def frame_index(self, name: str) -> int:
        for i, (n, _) in enumerate(self.frames):
            if n == name:
                return i
        raise KeyError(f"{self.path.name}: no frame '{name}' (have {[n for n, _ in self.frames]})")

    def has_frame(self, name: str) -> bool:
        return any(n == name for n, _ in self.frames)


def parse_px(path: Path, palette: dict | None = None) -> PxFile:
    pal = palette or PALETTE
    path = Path(path)
    width = height = None
    legend: dict = {}
    frames: list = []
    mode = None
    cur = None
    for ln, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip("\n")
        if mode != "rows" and (not line.strip() or line.strip().startswith("#")):
            continue
        if mode == "rows" and line.strip().startswith("#"):
            continue
        s = line.strip()
        if s.startswith("size:"):
            w, h = s[5:].strip().lower().split("x")
            width, height = int(w), int(h)
            mode = None
        elif s == "legend:":
            mode = "legend"
        elif s.startswith("frame:"):
            if cur is not None:
                frames.append(cur)
            cur = (s[6:].strip(), [])
            mode = "rows"
        elif mode == "legend":
            sym, _, name = s.partition("=")
            sym, name = sym.strip(), name.strip()
            if len(sym) != 1:
                raise ValueError(f"{path.name}:{ln}: legend symbol must be one character")
            if name not in pal:
                raise ValueError(f"{path.name}:{ln}: colour '{name}' is not in the palette")
            legend[sym] = name
        elif mode == "rows":
            if not line.strip():
                continue
            if len(line) != width:
                raise ValueError(f"{path.name}:{ln}: row is {len(line)} wide, expected {width}")
            for ch in line:
                if ch != "." and ch not in legend:
                    raise ValueError(f"{path.name}:{ln}: symbol '{ch}' is not in the legend")
            cur[1].append(line)
        else:
            raise ValueError(f"{path.name}:{ln}: unexpected line '{s}'")
    if cur is not None:
        frames.append(cur)
    if width is None or not frames:
        raise ValueError(f"{path.name}: missing size or frames")
    for name, rows in frames:
        if len(rows) != height:
            raise ValueError(f"{path.name}: frame '{name}' has {len(rows)} rows, expected {height}")
    return PxFile(path, width, height, legend, frames)


def render_px(px: PxFile, frame: str, remap: dict | None = None, palette: dict | None = None) -> Image.Image:
    """Rasterise one frame. `remap` swaps colour NAMES (a variant without redrawing)."""
    rows = px.frames[px.frame_index(frame)][1]
    img = Image.new("RGBA", (px.width, px.height), (0, 0, 0, 0))
    pixels = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            name = px.legend[ch]
            if remap and name in remap:
                name = remap[name]
            pixels[x, y] = rgba(name, palette)
    return img


def render_sheet(px: PxFile, remap: dict | None = None, palette: dict | None = None) -> Image.Image:
    """All frames side by side, in file order."""
    sheet = Image.new("RGBA", (px.width * len(px.frames), px.height), (0, 0, 0, 0))
    for i, (name, _) in enumerate(px.frames):
        sheet.paste(render_px(px, name, remap, palette), (i * px.width, 0))
    return sheet
