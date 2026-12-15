"""Game feel in integer pixels: hit-stop, camera shake, recoil, sprite flash. Pure functions, no engine.

All of this is PRESENTATION. Presets and accessibility settings scale these numbers; they never touch damage, speed or
combat timing. The one exception is hit-stop, which is a time dial and is only exposed as an explicit, labelled setting.
"""
from __future__ import annotations

import math

MAX_SHAKE_PX = 7
MAX_IMPULSES = 6


class Shake:
    """Sum of impulses, amplitude a*k^2 (quadratic decay), sign flipping at ~40 Hz, always rounded to whole pixels."""

    def __init__(self):
        self.impulses: list[dict] = []

    def add(self, amp: float, dur: float, direction=None, now: float = 0.0, scale: float = 1.0):
        if scale <= 0:
            return
        if len(self.impulses) >= MAX_IMPULSES:
            self.impulses.pop(0)
        self.impulses.append({"amp": amp * scale, "dur": dur, "dir": direction, "t0": now})

    def offset(self, now: float) -> tuple[int, int]:
        ox = oy = 0.0
        alive = []
        for im in self.impulses:
            age = now - im["t0"]
            if age >= im["dur"]:
                continue
            alive.append(im)
            k = 1 - age / im["dur"]
            a = im["amp"] * k * k
            sign = 1 if int(age * 80) % 2 == 0 else -1     # a flip every 12.5 ms = 40 Hz
            if im["dir"]:
                dx, dy = im["dir"]
                n = math.hypot(dx, dy) or 1
                ox += sign * a * dx / n
                oy += sign * a * dy / n
            else:
                ox += sign * a * 0.7
                oy -= sign * a * 0.7
        self.impulses = alive
        cl = lambda v: max(-MAX_SHAKE_PX, min(MAX_SHAKE_PX, round(v)))
        return cl(ox), cl(oy)


def recoil(direction, power: float, age: float) -> tuple[int, int]:
    """Knock-back that falls in steps (100% -> 50% -> 0) over 0.09+0.07*power seconds. Integer pixels."""
    dur = 0.09 + 0.07 * power
    if age >= dur:
        return 0, 0
    dist = max(1, min(4, round(1 + 3 * power)))
    step = 1.0 if age < dur * 0.4 else 0.5
    n = math.hypot(*direction) or 1
    return round(direction[0] / n * dist * step), round(direction[1] / n * dist * step)


def flash_amount(age: float, power: float) -> float:
    """Sprite flash in steps 0 / 0.55 / 1, never a fade. Lasts 0.05+0.07*power seconds."""
    dur = 0.05 + 0.07 * power
    if age >= dur:
        return 0.0
    return 1.0 if age < dur * 0.5 else 0.55


def body_shake(age: float, power: float) -> int:
    """1 px left/right at 60 Hz for 0.04+0.1*power seconds."""
    dur = 0.04 + 0.1 * power
    if age >= dur:
        return 0
    return 1 if int(age * 60) % 2 == 0 else -1


def screen_flash_alpha(alpha: float, reduce_flashes: bool = False) -> float:
    """Full-screen flash: alpha <= 0.3 in steps of 0.04; 0 when the player asked to reduce flashes."""
    if reduce_flashes:
        return 0.0
    return min(0.3, round(alpha / 0.04) * 0.04)


PRESETS = {  # presentation multipliers only
    "subtle":    {"particles": 0.55, "shake": 0.33, "light": 0.7, "flash": 0.5},
    "balanced":  {"particles": 1.0,  "shake": 0.65, "light": 1.0, "flash": 1.0},
    "cinematic": {"particles": 1.5,  "shake": 1.0,  "light": 1.3, "flash": 1.4},
}
