"""What a game does at run time with the animation JSON. Kept tiny and engine-agnostic so it can be ported 1:1."""
from __future__ import annotations


def phase_frame(phase: list, progress: float) -> int:
    """Pick the frame of a phase by the weights. progress in [0, 1]."""
    total = sum(f["weight"] for f in phase)
    t = max(0.0, min(0.999999, progress)) * total
    acc = 0.0
    for f in phase:
        acc += f["weight"]
        if t < acc:
            return f["frame"]
    return phase[-1]["frame"]


def attack_frame(anim: dict, windup: float, active: float, recovery: float, t: float):
    """(frame, phase_name) for time t since the attack began. The durations come from the weapon data."""
    ph = anim["phases"]
    if t < windup:
        return phase_frame(ph["windup"], t / windup), "windup"
    t -= windup
    if t < active:
        return phase_frame(ph["active"], t / active), "active"
    t -= active
    return phase_frame(ph["recover"], min(1.0, t / recovery)), "recover"


def cycle_frame(anim: dict, t_ms: float, speed: float = 1.0) -> int:
    """Looping animation with per-frame durations."""
    durs = anim["dur"]
    total = sum(durs)
    t = (t_ms * speed) % total
    for i, d in enumerate(durs):
        if t < d:
            return i
        t -= d
    return len(durs) - 1
