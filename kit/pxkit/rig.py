"""Paper-doll character composer at native resolution (16x16 frames).

A frame is built from hand-authored matrix parts (head, torso, legs) stamped at integer offsets plus 1-2 px limbs
drawn with Bresenham. Nothing is scaled. South, north and west are drawn; east is the exact mirror of west.
Poses are written RELATIVE to the facing direction, so one definition serves every direction.
The weapon is NOT part of the drawing: the composer only reports where the hand is and which way the weapon points,
and the game draws a separate weapon sprite there (swap the weapon = swap the texture).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from .draw import blank, line_points, mirror, put, stamp, strip
from .palette import ART, PALETTE, rgba
from .px import PxFile, parse_px, render_px

DIRS = ["S", "N", "W", "E"]
BASE_ORIENT = {"S": 4, "N": 0, "W": 6, "E": 2}  # screen orientation (0=N,1=NE,2=E...) of "forward"
MIRRORED = {"E": "W"}
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
PARTS = ART / "parts"
MAX_ARM = 5  # longer reach turns an arm into a noodle; move the shoulder, not the arm


@dataclass
class Rig:
    """Everything that makes one character look like itself."""
    name: str
    head: str = "head.px"
    torso: str = "torso.px"
    legs_sn: str = "legs_sn.px"
    legs_w: str = "legs_w.px"
    remap: dict = field(default_factory=dict)       # colour-name swaps: a variant without redrawing
    arm: str = "leaf2"
    arm_shade: str = "leaf3"
    glove: str = "earth2"
    glove_hi: str = "earth2"
    head_top: int = 1
    torso_top: int = 8
    legs_top: int = 12      # legs part is 3 rows: rows 12..14, boots land on row 14
    parts_dir: Path = PARTS

    def __post_init__(self):
        load = lambda f: parse_px(Path(self.parts_dir) / f)
        self.head_px, self.torso_px = load(self.head), load(self.torso)
        self.legs_sn_px, self.legs_w_px = load(self.legs_sn), load(self.legs_w)


@dataclass
class Pose:
    """One frame, facing-relative.

    leg      leg frame: idle | stepL | stepR
    lean     px head/torso move toward the facing direction (negative = back)
    head/torso/legs   extra (dx, dy) in screen px; dy=1 on step poses is the 'footfall'
    hand_r/hand_l     (forward, toward-right, up) from the shoulder, in px
    weapon   (orientation, dx, dy, front) | None ; orientation 0-7 relative to facing, or a compass string "N",
             or a dict per drawn direction {"S": .., "N": .., "W": ..} (E is the mirror of W). Use the dict for
             poses with no single facing-relative meaning: OVERHEAD is 'behind' when facing S but 'up' when facing W.
    grip     'r' | 'l' | 'both'
    dur      ms per frame, for looping cycles
    """
    leg: str = "idle"
    lean: int = 0
    head: tuple = (0, 0)
    torso: tuple = (0, 0)
    legs: tuple = (0, 0)
    hand_r: tuple = (1, 0, -3)
    hand_l: tuple = (1, 0, -3)
    weapon: tuple | str | None = None
    grip: str = "r"
    dur: int = 100


def _forward(d: str) -> tuple[int, int]:
    return {"S": (0, 1), "N": (0, -1), "W": (-1, 0)}[d]


def _hand_screen(d: str, shoulder, rel) -> tuple[int, int]:
    """Facing-relative (forward, toward-right, up) -> screen pixel. The ground plane is squashed to half height."""
    f, s, u = rel
    sx, sy = shoulder
    if d == "S":
        return round(sx - s), round(sy + f * 0.5 - u)
    if d == "N":
        return round(sx + s), round(sy - f * 0.5 - u)
    return round(sx - f), round(sy - s * 0.5 - u)  # W (E is mirrored afterwards)


def screen_orient(direction: str, rel: int) -> int:
    d = MIRRORED.get(direction, direction)
    o = (BASE_ORIENT[d] + rel) % 8
    return (8 - o) % 8 if direction in MIRRORED else o


def _draw_arm(img, shoulder, hand, rig: Rig, palette):
    sx, sy = shoulder
    hx, hy = hand
    length = max(abs(hx - sx), abs(hy - sy))
    if length > MAX_ARM:
        k = MAX_ARM / length
        hx, hy = round(sx + (hx - sx) * k), round(sy + (hy - sy) * k)
    arm, shade = rgba(rig.arm, palette), rgba(rig.arm_shade, palette)
    glove, glove_hi = rgba(rig.glove, palette), rgba(rig.glove_hi, palette)
    steep = abs(hy - sy) > abs(hx - sx)
    for (x, y) in line_points(sx, sy, hx, hy):
        put(img, x, y, arm)
        put(img, x + (1 if steep else 0), y + (0 if steep else 1), shade)  # one shade pixel beside the line
    for gx in range(2):
        for gy in range(2):
            put(img, hx + gx - 1, hy + gy - 1, glove)
    put(img, hx - 1, hy - 1, glove_hi)
    return hx, hy


def render(rig: Rig, direction: str, pose: Pose, palette: dict | None = None) -> tuple[Image.Image, dict]:
    """Return (16x16 frame, info). info carries hand positions and where the weapon sprite goes."""
    pal = palette or PALETTE
    is_mirror = direction in MIRRORED
    d = MIRRORED.get(direction, direction)
    body, legs_l, arms = blank(16, 16), blank(16, 16), blank(16, 16)
    fx, fy = _forward(d)
    lean_dx = pose.lean * fx
    lean_dy = pose.lean * fy if d in ("S", "N") else 0
    hx, hy = lean_dx + pose.head[0], lean_dy + pose.head[1]
    tx, ty = lean_dx + pose.torso[0], lean_dy + pose.torso[1]

    legs_part = rig.legs_w_px if d == "W" else rig.legs_sn_px
    leg_img = render_px(legs_part, pose.leg, rig.remap, pal)
    stamp(legs_l, leg_img, 4 + pose.legs[0], rig.legs_top + pose.legs[1])

    if d == "S":
        sh_r, sh_l = (4 + tx, 9 + ty), (11 + tx, 9 + ty)
    elif d == "N":
        sh_r, sh_l = (11 + tx, 9 + ty), (4 + tx, 9 + ty)
    else:
        sh_r, sh_l = (7 + tx, 8 + ty), (7 + tx, 9 + ty)  # far arm, near arm in side view
    hand_r = _hand_screen(d, sh_r, pose.hand_r)
    hand_l = _hand_screen(d, sh_l, pose.hand_l)

    if d == "W":  # far arm goes behind the torso
        hand_r = _draw_arm(body, sh_r, hand_r, rig, pal)
    view = d.lower()
    stamp(body, render_px(rig.torso_px, view, rig.remap, pal), 4 + tx, rig.torso_top + ty)
    stamp(body, render_px(rig.head_px, view, rig.remap, pal), 4 + hx, rig.head_top + hy)
    if d == "W":
        hand_l = _draw_arm(arms, sh_l, hand_l, rig, pal)
    else:
        hand_r = _draw_arm(arms, sh_r, hand_r, rig, pal)
        hand_l = _draw_arm(arms, sh_l, hand_l, rig, pal)

    info = {"hand_r": hand_r, "hand_l": hand_l}
    if pose.weapon == "hide":
        info["weapon"] = {"hide": True}
    elif pose.weapon:
        w = list(pose.weapon) + [0, 0, True][len(pose.weapon) - 1:]
        rel, wx, wy, front = w[0], w[1], w[2], w[3]
        if isinstance(rel, dict):
            rel = rel[d]
        grip = {"r": hand_r, "l": hand_l, "both": ((hand_r[0] + hand_l[0]) // 2, (hand_r[1] + hand_l[1]) // 2)}[pose.grip]
        o = COMPASS.index(rel) if isinstance(rel, str) else screen_orient(d, rel)
        if front == "auto":
            front = o in (2, 3, 4, 5, 6)  # in front of the body unless it points up the screen
        info["weapon"] = {"orient": o, "x": grip[0] + wx, "y": grip[1] + wy, "front": bool(front)}

    img = blank(16, 16)
    stamp(img, legs_l, 0, 0)
    stamp(img, body, 0, 0)
    stamp(img, arms, 0, 0)
    if is_mirror:
        img = mirror(img)
        if "weapon" in info and "orient" in info["weapon"]:
            wi = info["weapon"]
            wi["orient"] = (8 - wi["orient"]) % 8
            wi["x"] = 15 - wi["x"]
        info["hand_r"] = (15 - info["hand_r"][0], info["hand_r"][1])
        info["hand_l"] = (15 - info["hand_l"][0], info["hand_l"][1])
    return img, info


class Character:
    """A set of named animations. Loops list poses with `dur`; attacks list (pose, weight) per phase."""

    def __init__(self, rig: Rig, dirs=DIRS):
        self.rig, self.dirs, self.anims = rig, list(dirs), {}

    def add(self, name: str, poses: list[Pose], loop: bool = True):
        self.anims[name] = {"poses": poses, "loop": loop, "phases": None}

    def attack(self, name: str, windup, active, recover):
        """Each argument is a list of (Pose, weight). The phase LENGTH comes from the weapon data at run time;
        the weights only share that time among the phase's frames."""
        poses, phases, i = [], {}, 0
        for key, lst in (("windup", windup), ("active", active), ("recover", recover)):
            phases[key] = []
            for pose, weight in lst:
                poses.append(pose)
                phases[key].append({"frame": i, "weight": weight})
                i += 1
        self.anims[name] = {"poses": poses, "loop": False, "phases": phases}

    def frames(self, anim: str, direction: str, palette=None):
        return [render(self.rig, direction, p, palette) for p in self.anims[anim]["poses"]]

    def build(self, out_dir: Path, palette=None) -> dict:
        """Write one sheet per animation (rows = directions, columns = frames) and a JSON the runtime reads."""
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        meta = {"cell": 16, "dirs": self.dirs, "anims": {}}
        for name, a in self.anims.items():
            rows, hands, weapons = [], {}, {}
            for d in self.dirs:
                fr = self.frames(name, d, palette)
                rows.append(strip([f for f, _ in fr]))
                hands[d] = [{"r": list(i["hand_r"]), "l": list(i["hand_l"])} for _, i in fr]
                weapons[d] = [i.get("weapon") for _, i in fr]
            sheet = blank(rows[0].width, 16 * len(rows))
            for j, r in enumerate(rows):
                sheet.paste(r, (0, j * 16))
            sheet.save(out_dir / f"{self.rig.name}_{name}.png")
            n = len(a["poses"])
            meta["anims"][name] = {
                "frames": n, "loop": a["loop"], "dur": [p.dur for p in a["poses"]],
                "phases": a["phases"], "hands": hands, "weapon": weapons,
            }
        (out_dir / f"{self.rig.name}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        return meta
