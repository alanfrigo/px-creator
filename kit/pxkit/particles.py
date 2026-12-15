"""Data-driven pixel particles. The engine port is ~150 lines: this is the reference behaviour.

Each particle is a 1-3 px SQUARE drawn at floor(x), floor(y - z). `z` is height above the ground, so a spark can rise and
fall in a top-down view. The ground plane is foreshortened (vy*0.8, rings/areas oy*0.7).
Colour is chosen by life STAGE (never interpolated). Dissolve is a checkerboard that flips every 2 frames (never alpha).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PIL import Image

from .palette import PALETTE, rgba

GROUND_Y = 0.8     # vy foreshortening
GROUND_OY = 0.7    # ring/area vertical radius
MAX_PER_LAYER = 2500


@dataclass
class P:
    x: float; y: float; z: float
    vx: float; vy: float; vz: float
    life: float; age: float
    colors: list; size0: int; size1: int
    gravity: float; drag: float; bounce: float
    flicker: float; dissolve: bool; wind: float
    resting: bool = False


class ParticleSystem:
    def __init__(self, presets: dict, palette: dict | None = None, seed: int = 1, wind=(0.0, 0.0)):
        self.presets, self.pal = presets, palette or PALETTE
        self.rng = random.Random(seed)
        self.items: list[P] = []
        self.dropped = 0
        self.wind = wind
        self.frame = 0

    # ------------------------------------------------------------------ emit
    def emit(self, preset: str, x: float, y: float, direction=None, power: float = 0.5, n: float = 1.0):
        """direction: (dx, dy) or None. power 0..1 scales count (0.6+0.8p) and speed (0.85+0.3p)."""
        pr = self.presets[preset]
        rng = self.rng
        count = round(rng.randint(pr.get("count_min", 4), pr.get("count_max", 8)) * (0.6 + 0.8 * power) * n)
        spd_k = 0.85 + 0.3 * power
        base = math.atan2(direction[1], direction[0]) if direction and (direction[0] or direction[1]) else None
        shape = pr.get("shape", "cone")
        cone_bases = [rng.choice((0.0, 2.0944, 4.18879))] if base is None else [base]  # no direction: 3 cones at 120 degrees
        for _ in range(count):
            if len(self.items) >= MAX_PER_LAYER:
                self.dropped += 1
                continue
            spread = math.radians(pr.get("spread", 60))
            ang = (base if base is not None else cone_bases[0]) + rng.uniform(-spread / 2, spread / 2)
            ox = oy = 0.0
            r = pr.get("radius", 0)
            if shape == "ring":
                a = rng.uniform(0, math.tau)
                ox, oy, ang = math.cos(a) * r, math.sin(a) * r * GROUND_OY, a
            elif shape == "area":
                a, rr = rng.uniform(0, math.tau), r * math.sqrt(rng.random())
                ox, oy = math.cos(a) * rr, math.sin(a) * rr * GROUND_OY
                ang = rng.uniform(0, math.tau)
            elif shape == "line":
                t = rng.uniform(0, pr.get("along", 8))
                ba = base if base is not None else 0.0
                ox, oy = math.cos(ba) * t, math.sin(ba) * t
            elif shape == "point":
                ang = rng.uniform(0, math.tau) if base is None else ang
            sp = rng.uniform(pr.get("speed_min", 20), pr.get("speed_max", 60)) * spd_k
            self.items.append(P(
                x + ox, y + oy, pr.get("z0", 0.0),
                math.cos(ang) * sp, math.sin(ang) * sp * GROUND_Y,
                rng.uniform(pr.get("up_min", 0), pr.get("up_max", 0)),
                rng.uniform(pr.get("life_min", 0.3), pr.get("life_max", 0.6)), 0.0,
                [rgba(c, self.pal) for c in pr["colors"]], pr.get("size0", 1), pr.get("size1", 1),
                pr.get("gravity", 0.0), pr.get("drag", 0.0), pr.get("bounce", 0.0),
                pr.get("flicker", 0.0), pr.get("dissolve", True), pr.get("wind", 0.0)))

    # ------------------------------------------------------------------ step
    def step(self, dt: float):
        """Explicit step (not tied to the engine's frame callback): pause, slow motion and frame-step just scale dt."""
        self.frame += 1
        keep = []
        for p in self.items:
            p.age += dt
            if p.age >= p.life:
                continue
            if not p.resting:
                k = max(0.0, 1.0 - p.drag * dt)
                p.vx, p.vy = p.vx * k, p.vy * k
                p.vz -= p.gravity * dt          # positive gravity falls, NEGATIVE rises (smoke, dust)
                p.x += (p.vx + self.wind[0] * p.wind) * dt
                p.y += (p.vy + self.wind[1] * p.wind) * dt
                p.z += p.vz * dt
                if p.z <= 0:
                    p.z = 0.0
                    if p.gravity > 0:
                        if p.bounce > 0 and abs(p.vz) > 12:
                            p.vz, p.vx, p.vy = -p.vz * p.bounce, p.vx * 0.7, p.vy * 0.7
                        else:
                            p.resting, p.vx, p.vy, p.vz = True, 0, 0, 0   # settles on the ground until its life ends
            keep.append(p)
        self.items = keep

    # ------------------------------------------------------------------ draw
    def draw(self, img: Image.Image, ox: int = 0, oy: int = 0):
        pixels = img.load()
        rng = random.Random(self.frame * 7919)   # flicker must not disturb the emit stream
        n_col = None
        for p in self.items:
            ratio = p.age / p.life
            n_col = len(p.colors)
            stage = min(n_col - 1, int(ratio * n_col))
            size = p.size0 if ratio < 0.55 else p.size1
            x, y = math.floor(p.x) + ox, math.floor(p.y - p.z) + oy
            if p.flicker and rng.random() < p.flicker:
                continue
            c = p.colors[stage]
            for dy in range(size):
                for dx in range(size):
                    px, py = x + dx, y + dy
                    if p.dissolve and ratio > 0.8 and (px + py + self.frame // 2) % 2 == 0:
                        continue
                    if 0 <= px < img.width and 0 <= py < img.height:
                        pixels[px, py] = c
