"""Four-legged creature assembler (method: references/personagens-e-criaturas.md, "Criaturas de quatro patas").

Same philosophy as rig.py: nothing is scaled or rotated. A frame is COMPOSED from hand-drawn interior parts (.px: body in
two silhouettes, head with the mouth shut or open, ear, tail) placed at integer offsets, plus four legs drawn as Bresenham
lines from a joint on the body to a paw target. The 1 px outline is generated around the silhouette of the parts
(body + head + ear + tail), never drawn by hand; the thin legs stay outside it, drawn in their own darker colours.

Every frame is ANCHORED TO ITS LOWEST PAW: the image is shifted so the last opaque row is `feet`, and the shift is
stored as `lift` (px above the ground). A frame in mid-air therefore still passes the "feet on the right row" validator,
and the game adds `lift` to the vertical position (the contact shadow stays on the ground).

Parts face RIGHT, with the light from the top-left. For the other direction mirror the sheet (an exact flip), or draw it again
if the light side matters.

ROOT MOTION is part of the pose: `adv` is how far the body moves while that pose is shown, and the game must move the creature
by exactly that, when the pose starts. A paw on the ground has to drop `adv` px in cell x from one pose to the next, so that it
stays put in the world; `foot_slip` measures it and the validator rejects a sheet whose planted paws slide.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from .draw import blank, line_points, put, stamp
from .palette import PALETTE, rgba
from .px import PxFile, parse_px, render_px
from .world import outline

LEGS = ("hind_far", "hind_near", "front_far", "front_near")


@dataclass
class QPose:
    body: str = "long"
    bx: int = 4
    by: int = 4
    head: str = "closed"
    hdx: int = 0                      # head offset from its default place
    hdy: int = 0
    ear: str = "down"
    edx: int = 0                      # ear offset from its default place (on the skull)
    edy: int = 0
    tail: str = "up"
    tdy: int = 0
    paws: dict = field(default_factory=dict)      # leg name -> (x, y) paw target in cell coordinates
    dur: int = 70                     # ms
    contact: bool = False             # a paw lands on this frame (footstep event)
    adv: int = 0                      # px the BODY advances while this pose is shown (root motion, snapped to the pose)


class Creature:
    def __init__(self, parts_dir: Path, prefix: str, cell=(24, 16), feet: int = 14, ink: str = "ink",
                 leg_colors=None, pal=None):
        self.cell, self.feet, self.ink, self.pal = cell, feet, ink, pal or PALETTE
        self.parts: dict[str, PxFile] = {}
        for f in sorted(Path(parts_dir).glob(f"{prefix}_*.px")):
            self.parts[f.stem[len(prefix) + 1:]] = parse_px(f, self.pal)
        # legs are a step darker than the coat (they sit in the body's shade, and a pale floor still separates them); far legs darker again; paws darkest
        self.leg_colors = leg_colors or {"near": "amber4", "far": "earth3", "paw": "ink"}

    def _part(self, kind: str, frame: str) -> Image.Image:
        return render_px(self.parts[kind], frame, palette=self.pal)

    def _leg(self, img: Image.Image, joint, paw, near: bool):
        c = rgba(self.leg_colors["near" if near else "far"], self.pal)
        pc = rgba(self.leg_colors["paw"], self.pal)
        pts = list(line_points(joint[0], joint[1], paw[0], paw[1]))
        steep = abs(paw[1] - joint[1]) >= abs(paw[0] - joint[0])
        for i, (x, y) in enumerate(pts):
            put(img, x, y, c)
            if near:                                  # near legs are 2 px thick, far legs 1 px
                put(img, x + 1, y, c) if steep else put(img, x, y + 1, c)
        put(img, paw[0], paw[1], pc)
        if near:
            put(img, paw[0] + 1, paw[1], pc)

    def render(self, pose: QPose):
        cw, ch = self.cell
        body = self._part("body", pose.body)
        bx, by = pose.bx, pose.by
        # silhouette parts (get the automatic outline): tail, body, head, ear
        shape = blank(cw, ch)
        tail = self._part("tail", pose.tail)
        stamp(shape, tail, bx - tail.width + 2, by - tail.height + 4 + pose.tdy)
        stamp(shape, body, bx, by)
        hx, hy = bx + body.width - 4 + pose.hdx, by - 3 + pose.hdy
        head = self._part("head", pose.head)
        stamp(shape, head, hx, hy)
        ear = self._part("ear", pose.ear)
        stamp(shape, ear, hx + pose.edx, hy + 1 + pose.edy)
        # grow the canvas margin for the outline, then draw it
        out = shape.copy()
        outline(out, self.ink, self.pal)
        # legs go on top (far first so the near ones overlap them), anchored on the body
        j = {"hind_far": (bx + 2, by + 5), "hind_near": (bx + 3, by + 5),
             "front_far": (bx + body.width - 4, by + 5), "front_near": (bx + body.width - 3, by + 5)}
        for name in LEGS:
            if name in pose.paws:
                self._leg(out, j[name], pose.paws[name], near=name.endswith("near"))
        # redraw the body over the leg tops so the joints look attached (interior pixels only)
        stamp(out, body, bx, by)
        stamp(out, head, hx, hy)
        stamp(out, ear, hx + pose.edx, hy + 1 + pose.edy)
        # anchor to the lowest paw
        a = out.getchannel("A")
        bottom = max(y for y in range(ch) for x in range(cw) if a.getpixel((x, y)))
        lift = self.feet - bottom
        if lift:
            out = out.transform(out.size, Image.Transform.AFFINE, (1, 0, 0, 0, 1, -lift), resample=Image.Resampling.NEAREST)
        # mouth anchor: front-bottom of the head, shifted down by the anchor shift (where a carried object is drawn)
        mouth = (hx + head.width - 1, hy + head.height - 3 + lift)
        low = max(y for _, y in pose.paws.values())
        cx = sum(x for x, y in pose.paws.values() if y == low) / sum(1 for _, y in pose.paws.values() if y == low)
        return out, {"ground_lift": max(0, lift), "mouth": mouth, "contact_x": round(cx + 0.5)}

    def build(self, anims: dict[str, list[QPose]], out_dir: Path, name: str, cyclic=("run", "carry")) -> dict:
        """Sheets (one row of frames per anim, facing right) + JSON with timing, lift, mouth anchor and contact frames."""
        out_dir = Path(out_dir)
        meta = {"cell": list(self.cell), "dirs": ["E"], "anims": {}}
        for aname, poses in anims.items():
            frames, info = [], []
            for p in poses:
                img, i = self.render(p)
                frames.append(img)
                info.append(i)
            sheet = blank(self.cell[0] * len(frames), self.cell[1])
            for k, f in enumerate(frames):
                sheet.paste(f, (k * self.cell[0], 0))
            sheet.save(out_dir / f"{name}_{aname}.png")
            meta["anims"][aname] = {
                "frames": len(frames), "dur": [p.dur for p in poses],
                "lift": [i["ground_lift"] for i in info], "mouth": [list(i["mouth"]) for i in info],
                "contact_x": [i["contact_x"] for i in info],
                "contact": [k for k, p in enumerate(poses) if p.contact],
                "adv": [p.adv for p in poses],
                "foot_slip": foot_slip(poses, self.feet, cyclic=aname in cyclic),
            }
        (out_dir / f"{name}.json").write_text(json.dumps(meta), encoding="utf-8")
        return meta


def foot_slip(poses: list[QPose], ground: int = 14, cyclic: bool = False) -> int:
    """Largest slide, in px, of a paw that stays on the ground across two consecutive poses.

    A paw on the ground (target row == `ground`) in pose i and pose i+1 must stay put IN THE WORLD, and between the two poses
    the body advanced `adv` px, so its cell x must drop by exactly `adv`. Anything else is the classic sliding-feet defect
    (a creature that skates). 0 means every planted paw is nailed to the floor."""
    worst = 0
    n = len(poses)
    for i in range(n if cyclic else n - 1):
        a, b = poses[i], poses[(i + 1) % n]
        for leg, (xa, ya) in a.paws.items():
            if ya == ground and leg in b.paws and b.paws[leg][1] == ground:
                worst = max(worst, abs((b.paws[leg][0] - xa) + a.adv))
    return worst
