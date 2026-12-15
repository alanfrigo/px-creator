"""Contact sheet of one animation, every direction, weapon included, magnified for review only.

    python examples/peek.py <anim> <weapon> out.png [scale]      e.g.  python examples/peek.py slash sword out/slash.png 6
"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from hero_anims import build_hero
from pxkit.preview import contact_sheet
from pxkit.weapons import weapon_sheet

anim, weapon, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
scale = int(sys.argv[4]) if len(sys.argv) > 4 else 6
out.parent.mkdir(parents=True, exist_ok=True)
contact_sheet(build_hero(), anim, weapon_sheet(weapon) if weapon != "none" else None, scale=scale).save(out)
print("wrote", out)
