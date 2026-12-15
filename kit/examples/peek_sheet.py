"""Look at a generated sheet (VFX, weapon) on a checker background, magnified. python examples/peek_sheet.py slash_sword out.png [scale]"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from pxkit.preview import checker_bg, upscale
from pxkit.vfxart import all_sheets
from pxkit.weapons import SHAPES, weapon_sheet

name, out = sys.argv[1], Path(sys.argv[2])
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 4
sheet = weapon_sheet(name) if name in SHAPES else all_sheets()[name][0]
bg = checker_bg(*sheet.size)
bg.alpha_composite(sheet)
out.parent.mkdir(parents=True, exist_ok=True)
upscale(bg, scale).save(out)
print("wrote", out, sheet.size)
