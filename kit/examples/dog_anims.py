"""Poses of the example dog (a four-legged creature, method: references/personagens-e-criaturas.md).

    python examples/dog_anims.py [out.png] [scale]      writes a contact sheet of every pose, magnified, over a checkerboard

The dog runs to the RIGHT. Paw targets are cell coordinates (cell 24x16, the ground row is 14). A frame whose paws are in the
air is still anchored to its lowest paw; the airborne height is stored as `lift` in the sheet's JSON for the game to add.
"""
from __future__ import annotations

import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from pxkit.creature import Creature, QPose
from pxkit.palette import ART

PARTS = ART / "creature"


def dog() -> Creature:
    return Creature(PARTS, "dog")


def P(body, paws, head="closed", tail="back", ear="flap", dur=70, contact=False, **kw) -> QPose:
    kw.setdefault("edx", -2 if ear == "flap" else 0)
    names = ("hind_far", "hind_near", "front_far", "front_near")
    return QPose(body=body, head=head, tail=tail, ear=ear, dur=dur, contact=contact,
                 paws=dict(zip(names, paws)), **kw)


STRIDE = 7        # px the body advances per pose (80 ms): 87.5 px/s, 42 px per cycle = 1.9 body lengths


def gallop(head: str) -> list:
    """A bounding gallop in six poses of 80 ms (two 40 ms render frames each). Body at x 4..15: hind joints ~x 6-7, front joints
    ~x 12-13, ground row 14. Paws on the ground are nailed to the world: a planted paw's x drops by STRIDE per pose.
    Order: front paws land, weight over the front, hind paws land, push off, stretched flight, gathered flight."""
    kw = dict(head=head, dur=80, adv=STRIDE)
    return [
        P("long", [(1, 11), (2, 12), (17, 14), (18, 14)], contact=True, **kw),                            # front paws land, reaching forward
        P("arch", [(8, 12), (9, 13), (10, 14), (11, 14)], tail="up", ear="down", **kw),                    # weight over the front legs
        P("arch", [(7, 14), (8, 14), (14, 12), (15, 13)], tail="up", ear="down", contact=True, **kw),      # hind paws land under the rump
        P("long", [(0, 14), (1, 14), (16, 12), (17, 13)], **kw),                                          # push off, hind legs stretched back
        P("long", [(0, 11), (1, 12), (19, 11), (20, 12)], hdx=1, hdy=-1, **kw),                           # stretched flight
        P("arch", [(8, 12), (9, 12), (12, 12), (13, 12)], tail="up", ear="down", **kw),                    # gathered flight, legs tucked
    ]


def anims() -> dict:
    # carrying the ball: the same cycle with the mouth shut; the ball is a separate sprite drawn at the `mouth` anchor.
    # The lunge: crouch (planted, the body does not move), jump with the jaws open, bite in the air, land INTO the gallop
    # (its last pose is the gallop's first, so the carry cycle continues from its second pose).
    land = gallop("closed")[0]
    lunge = [
        P("arch", [(6, 14), (7, 14), (12, 14), (13, 14)], head="closed", tail="up", ear="down", dur=80, adv=0, by=5, hdy=1, contact=True),
        P("long", [(0, 10), (1, 11), (19, 10), (20, 11)], head="open", tail="back", ear="flap", dur=120, adv=12, hdx=1, hdy=-2),
        P("arch", [(8, 11), (9, 12), (12, 11), (13, 12)], head="closed", tail="up", ear="flap", dur=80, adv=10),
        land,
    ]
    return {"run": gallop("pant"), "carry": gallop("closed"), "lunge": lunge}


def main():
    from PIL import Image
    from pxkit.preview import checker_bg, upscale
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out" / "dog_poses.png"
    scale = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    out.parent.mkdir(parents=True, exist_ok=True)
    c = dog()
    rows = []
    for name, poses in anims().items():
        rows.append([c.render(p)[0] for p in poses])
    cw, ch = c.cell
    n = max(len(r) for r in rows)
    sheet = checker_bg(cw * n, ch * len(rows))
    for j, r in enumerate(rows):
        for i, im in enumerate(r):
            sheet.alpha_composite(im, (i * cw, j * ch))
    upscale(sheet, scale).save(out)
    print("wrote", out, {k: [c.render(p)[1]["ground_lift"] for p in v] for k, v in anims().items()})


if __name__ == "__main__":
    main()
