"""Palette loading. One closed palette (data/palette.json) is the only source of colour."""
from __future__ import annotations

import json
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
DATA = KIT / "data"
ART = KIT / "art"


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def load_palette(path: Path | None = None) -> dict[str, tuple[int, int, int]]:
    data = json.loads(Path(path or DATA / "palette.json").read_text(encoding="utf-8"))
    return {name: hex_to_rgb(h) for name, h in data["colors"].items()}


PALETTE = load_palette()


def rgba(name: str, palette: dict | None = None) -> tuple[int, int, int, int]:
    pal = palette or PALETTE
    if name not in pal:
        raise KeyError(f"colour '{name}' is not in the palette")
    return pal[name] + (255,)


def palette_rgb_set(palette: dict | None = None) -> set[tuple[int, int, int]]:
    return set((palette or PALETTE).values())


def write_gpl(path: Path, palette: dict | None = None, title: str = "kit palette") -> None:
    """GIMP/Aseprite palette file, handy for drawing by hand with the same colours."""
    pal = palette or PALETTE
    lines = [f"GIMP Palette", f"Name: {title}", "Columns: 8", "#"]
    for name, (r, g, b) in pal.items():
        lines.append(f"{r:3d} {g:3d} {b:3d}  {name}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
