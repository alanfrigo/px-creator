"""Event -> recipe -> layers.

The game core decides WHAT happened (swing, impact, footstep, death...) and emits an event with a few facts (position,
direction, power 0..1, material, tag). This module only READS events: it never decides damage, timing or collisions, so
any feedback can be scaled or switched off without changing the game.

A recipe (data/vfx.json -> "effects"[key]) is a list of independent layers:
  {"p": preset, "dir": hit|face|back|up|none, "n": 1.0, "off": [x,y], "layer": ground|world|top, "delay": s}
  {"s": sheet, "fps": 36, "orient": true, "off": [x,y], "layer": ..., "loop": false, "hold": false, "delay": s}
  {"l": "#ffcc66", "e": 1.0, "r": 40, "dur": 0.12, "off": [x,y], "flicker": 0}   light (applied by the engine)
  {"k": 1.4, "dur": 0.12, "dir": true}                                           camera shake
  {"f": "#ffffff", "a": 0.1, "dur": 0.06}                                         full-screen flash (alpha <= 0.3)
  {"snd": "name", "vol": 1, "pitch": [0.95, 1.1]}                                 sound
Keys compose: one event can play several (impact.weapon.<id> + impact.material.<m> + impact.tag.<t>) together.
A missing key is silently ignored, so the validator must check every reference (see validate.py).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from PIL import Image

from .feel import PRESETS, Shake, screen_flash_alpha
from .particles import ParticleSystem
from .palette import PALETTE


@dataclass
class Ctx:
    x: float
    y: float
    direction: tuple = (1, 0)
    facing: tuple = (1, 0)
    power: float = 0.5
    orient: int = 2          # compass index of the heading, for 8-orientation sheets
    now: float = 0.0


class Fx:
    def __init__(self, vfx: dict, sheets: dict, palette: dict | None = None, seed: int = 1, preset: str = "balanced"):
        self.effects = vfx["effects"]
        self.pal = palette or PALETTE
        self.particles = {k: ParticleSystem(vfx["particles"], self.pal, seed + i) for i, k in enumerate(("ground", "world", "top"))}
        self.sheets = sheets
        self.rules = dict(PRESETS[preset])
        self.shake = Shake()
        self.sprites: list[dict] = []
        self.queue: list[tuple] = []
        self.log: list[tuple] = []       # what the engine would do for layers this offline kit cannot draw
        self.rng = random.Random(seed)

    def has_effect(self, key: str) -> bool:
        return key in self.effects

    def play(self, keys, ctx: Ctx):
        for key in ([keys] if isinstance(keys, str) else keys):
            for layer in self.effects.get(key, []):
                delay = layer.get("delay", 0.0)
                if delay > 0:
                    self.queue.append((ctx.now + delay, layer, ctx))
                else:
                    self._run(layer, ctx)

    def _run(self, L: dict, c: Ctx):
        off = L.get("off", [0, 0])
        x, y = c.x + off[0], c.y + off[1]
        if "p" in L:
            d = {"hit": c.direction, "face": c.facing, "back": (-c.direction[0], -c.direction[1]), "up": None, "none": None}[L.get("dir", "hit")]
            self.particles[L.get("layer", "world")].emit(L["p"], x, y, d, c.power, L.get("n", 1.0) * self.rules["particles"])
        if "s" in L:
            sheet, cw, ch = self.sheets[L["s"]]
            cols = sheet.width // cw
            self.sprites.append({"sheet": L["s"], "x": x, "y": y, "t": 0.0, "fps": L.get("fps", 30), "cols": cols,
                                 "row": c.orient if L.get("orient") else 0, "loop": L.get("loop", False),
                                 "hold": L.get("hold", False), "layer": L.get("layer", "top")})
        if "k" in L:
            self.shake.add(L["k"], L.get("dur", 0.12), c.direction if L.get("dir") else None, c.now, self.rules["shake"])
        if "l" in L:
            self.log.append((c.now, "light", L["l"], L.get("e", 1.0) * self.rules["light"], L.get("r", 30), L.get("dur", 0.1), x, y))
        if "f" in L:
            self.log.append((c.now, "screen_flash", L["f"], screen_flash_alpha(L.get("a", 0.1) * self.rules["flash"]), L.get("dur", 0.06)))
        if "snd" in L:
            lo, hi = L.get("pitch", [1, 1])
            self.log.append((c.now, "sound", L["snd"], L.get("vol", 1.0), round(self.rng.uniform(lo, hi), 3)))

    def update(self, dt: float, now: float):
        due = [q for q in self.queue if q[0] <= now]
        self.queue = [q for q in self.queue if q[0] > now]
        for _, layer, ctx in due:
            self._run(layer, ctx)
        for ps in self.particles.values():
            ps.step(dt)
        alive = []
        for s in self.sprites:
            s["t"] += dt
            n = int(s["t"] * s["fps"])
            if n >= s["cols"] and not s["loop"] and not s["hold"]:
                continue
            alive.append(s)
        self.sprites = alive

    def draw_sprites(self, img: Image.Image, layer: str, ox: int = 0, oy: int = 0):
        for s in self.sprites:
            if s["layer"] != layer:
                continue
            sheet, cw, ch = self.sheets[s["sheet"]]
            n = int(s["t"] * s["fps"])
            col = (n % s["cols"]) if s["loop"] else min(n, s["cols"] - 1)
            frame = sheet.crop((col * cw, s["row"] * ch, col * cw + cw, s["row"] * ch + ch))
            self._paste_clipped(img, frame, round(s["x"] - cw / 2) + ox, round(s["y"] - ch / 2) + oy)

    @staticmethod
    def _paste_clipped(img, frame, x, y):
        for yy in range(frame.height):
            for xx in range(frame.width):
                c = frame.getpixel((xx, yy))
                if c[3] and 0 <= x + xx < img.width and 0 <= y + yy < img.height:
                    img.putpixel((x + xx, y + yy), c)

    def draw_particles(self, img: Image.Image, layer: str, ox: int = 0, oy: int = 0):
        self.particles[layer].draw(img, ox, oy)
