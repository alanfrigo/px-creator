"""Compose a small scene from the scenery sheets, the same way an engine would, and save it magnified.

    python examples/world_preview.py [out.png] [scale]
Shows how the pieces are placed: ground tiles by hash, the DUAL GRID (a corner piece where four tiles meet) for
the dirt path, the bank and the water, the 47-tile wall lookup, props sorted by their base row with contact
shadows, and decor kept off paths and water. Also writes <out>_sheets.png with every sheet over a checkerboard.
"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from PIL import Image

from pxkit import world as W
from pxkit.palette import rgba
from pxkit.preview import checker_bg, upscale

TW, TH = 14, 9                      # tiles
WALL = {(x, y) for x in range(TW) for y in range(TH) if x == 0 or y == 0 or x == TW - 1 or y == TH - 1}
WATER = {(x, y) for x in range(8, 12) for y in range(4, 8)} | {(10, 3), (11, 3), (7, 6)}
DEEP = {(9, 5), (10, 5), (9, 6), (10, 6)}
DIRT = {(x, 4) for x in range(1, 8)} | {(4, y) for y in range(1, 4)} | {(3, 4), (3, 5)}


def corner_bits(tiles: set, cx: int, cy: int) -> int:
    """Corner (cx, cy) sits where tiles (cx-1, cy-1), (cx, cy-1), (cx-1, cy), (cx, cy) meet."""
    return (((cx - 1, cy - 1) in tiles) | ((cx, cy - 1) in tiles) << 1 |
            ((cx - 1, cy) in tiles) << 2 | ((cx, cy) in tiles) << 3)


def wall_mask(x: int, y: int) -> int:
    def is_wall(px, py):
        return (px, py) in WALL or not (0 <= px < TW and 0 <= py < TH)      # outside the map counts as wall
    m = 0
    for bit, (dx, dy) in ((W.N, (0, -1)), (W.NE, (1, -1)), (W.E, (1, 0)), (W.SE, (1, 1)),
                          (W.S, (0, 1)), (W.SW, (-1, 1)), (W.W, (-1, 0)), (W.NW, (-1, -1))):
        if is_wall(x + dx, y + dy):
            m |= bit
    return m


def compose(sheets: dict, frame: int = 0) -> Image.Image:
    img = Image.new("RGBA", (TW * 16, TH * 16))
    ground = sheets["ground"][0]
    for y in range(TH):
        for x in range(TW):
            r = W.rnd(x, y, seed=3)
            t = 5 + int(r * 30) % 3 if r < 0.12 else int(r * 97) % 5          # rare detail tiles
            img.alpha_composite(ground.crop((t * 16, 0, t * 16 + 16, 16)), (x * 16, y * 16))
    # dual grid layers, bottom to top: dirt, bank, shallow, deep
    for name, tiles, row in (("dirt", DIRT, 0), ("bank", WATER, 0), ("shallow", WATER, frame), ("deep", DEEP, frame)):
        sheet = sheets[name][0]
        for cy in range(TH + 1):
            for cx in range(TW + 1):
                b = corner_bits(tiles, cx, cy)
                if b:
                    piece = sheet.crop((b * 16, row * 16, b * 16 + 16, row * 16 + 16))
                    img.alpha_composite(piece, (cx * 16 - 8, cy * 16 - 8))
    blocked = WALL | WATER | DIRT
    decor = sheets["decor"][0]
    for y in range(1, TH - 1):
        for x in range(1, TW - 1):
            if (x, y) in blocked or W.rnd(x, y, seed=9) > 0.35:
                continue
            k, v = int(W.rnd(x, y, 1, seed=9) * 4), int(W.rnd(x, y, 2, seed=9) * 4)
            img.alpha_composite(decor.crop((v * 16, k * 16, v * 16 + 16, k * 16 + 16)), (x * 16, y * 16))
    wall = sheets["wall"][0]
    for x, y in WALL:
        i = W.BLOB_LOOKUP[wall_mask(x, y)]
        img.alpha_composite(wall.crop((i * 16, 0, i * 16 + 16, 16)), (x * 16, y * 16))
    # props, drawn in order of their base row (y-sort), each with a contact shadow touching that row
    props = [("tree", 0, 0, 40, 74), ("tree", 1, 0, 66, 66), ("tree", 0, 1, 196, 126), ("boulder", 0, 0, 104, 120),
             ("boulder", 1, 2, 30, 126), ("bush", 0, 1, 120, 46), ("stump", 0, 0, 160, 46),
             ("rubble", 0, 0, 24, 46), ("tree_fall", 0, 4, 136, 126), ("tree_fall", 1, 8, 200, 126)]
    shade = rgba("leaf4")
    for name, row, col, bx, by in sorted(props, key=lambda p: p[4]):
        sheet, cw, ch, _ = sheets[name]
        rx = {"tree": 9, "tree_fall": 9, "boulder": 9}.get(name, 6)
        for yy in range(-2, 3):
            for xx in range(-rx, rx + 1):
                if (xx / rx) ** 2 + (yy / 2.2) ** 2 <= 1 and 0 <= bx + xx < img.width and 0 <= by + yy < img.height:
                    img.putpixel((bx + xx, by + yy), shade)
        cell = sheet.crop((col * cw, row * ch, col * cw + cw, row * ch + ch))
        ox = cw // 2 if name != "tree_fall" else W.FALL_PIVOT
        img.alpha_composite(cell, (bx - ox, by - (ch - 2)))
    return img


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out" / "world_preview.png"
    scale = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    out.parent.mkdir(parents=True, exist_ok=True)
    sheets = W.all_world_sheets()
    upscale(compose(sheets), scale).save(out)
    # every sheet over a checkerboard, for a close look
    rows = [s[0] for s in sheets.values()]
    w = max(r.width for r in rows)
    h = sum(r.height + 4 for r in rows)
    board = checker_bg(w, h)
    y = 0
    for r in rows:
        board.alpha_composite(r, (0, y))
        y += r.height + 4
    upscale(board, 3).save(out.with_name(out.stem + "_sheets.png"))
    print("wrote", out)


if __name__ == "__main__":
    main()
