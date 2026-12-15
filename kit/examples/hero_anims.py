"""Poses for the example hero. Study the SHAPE of this file: poses are facing-relative, attacks are three phases of
(pose, weight) lists, and the weapon is reported (orientation + offset), never drawn into the body.

Weapon orientation is relative to the facing: 0 forward, 2 to the character's right, 4 backward, 6 to the left.
Hand tuple is (forward, toward-right, up) from the shoulder.
"""
from pxkit.rig import Character, Pose, Rig

R = lambda **k: Pose(**k)


def build_hero(name: str = "hero", remap=None) -> Character:
    ch = Character(Rig(name, remap=remap or {}))

    # idle: breathing is +1 px on head/torso; unequal durations so it never looks like a metronome
    ch.add("idle", [
        R(dur=520, weapon=(1, 0, 0, "auto")),
        R(dur=130, head=(0, 1), torso=(0, 1), weapon=(1, 0, 1, "auto")),
        R(dur=300, head=(0, 1), torso=(0, 1), weapon=(1, 0, 1, "auto")),
        R(dur=130, weapon=(1, 0, 0, "auto")),
    ])
    # walk: contact-passing-contact-passing; hands opposite the feet; the footfall is a 1 px dip
    ch.add("walk", [
        R(leg="stepL", torso=(0, 1), head=(0, 1), hand_r=(2, 0, -3), hand_l=(0, 0, -3), weapon=(1, 0, 0, "auto"), dur=110),
        R(leg="idle", weapon=(1, 0, 0, "auto"), dur=110),
        R(leg="stepR", torso=(0, 1), head=(0, 1), hand_r=(0, 0, -3), hand_l=(2, 0, -3), weapon=(1, 0, 0, "auto"), dur=110),
        R(leg="idle", weapon=(1, 0, 0, "auto"), dur=110),
    ])
    ch.add("hurt", [
        R(lean=-1, head=(0, 1), hand_r=(0, 0, -3), hand_l=(0, 0, -3), weapon=(2, 0, 0, "auto"), dur=90),
        R(lean=-1, weapon=(2, 0, 0, "auto"), dur=110),
    ], loop=False)

    # --- quick slash: short, legible windup; ONE active frame (the impact); recovery settles back
    ch.attack("slash",
        windup=[(R(lean=-1, hand_r=(0, 2, 1), weapon=(2, 0, 0, True)), 2),
                (R(lean=-1, hand_r=(0, 3, 3), weapon=(1, 1, 0, True)), 1)],
        active=[(R(lean=1, leg="stepL", hand_r=(4, -1, -2), weapon=(0, 0, 0, True)), 1)],
        recover=[(R(lean=1, hand_r=(3, -2, -3), weapon=(7, 0, 0, True)), 2),
                 (R(hand_r=(2, 0, -3), weapon=(1, 0, 0, "auto")), 2)])

    # --- heavy axe: long windup with a final 'sink', one active frame, long recovery (weight lives on BOTH sides of the hit)
    ch.attack("heavy",
        windup=[(R(lean=-1, hand_r=(0, 1, 2), hand_l=(0, 0, 1), weapon=(1, 0, 0, True), grip="both"), 3),
                (R(lean=-1, hand_r=(-1, 1, 4), hand_l=(0, 0, 3), weapon=(0, 0, -1, False), grip="both"), 3),
                (R(lean=-2, head=(0, 0), torso=(0, 1), hand_r=(-1, 1, 5), hand_l=(0, 0, 4), weapon=(7, 0, -1, False), grip="both"), 2),
                (R(lean=-2, torso=(0, 1), head=(0, 1), hand_r=(-1, 1, 5), hand_l=(0, 0, 4), weapon=(7, 0, -1, False), grip="both"), 2)],
        active=[(R(lean=2, leg="stepL", torso=(0, 1), head=(0, 1), hand_r=(3, 0, -1), hand_l=(2, 0, -1), weapon=(2, 0, 0, True), grip="both"), 1)],
        recover=[(R(lean=2, torso=(0, 1), head=(0, 1), hand_r=(3, 0, -1), hand_l=(2, 0, -1), weapon=(3, 0, 0, True), grip="both"), 4),
                 (R(lean=1, hand_r=(3, 0, -3), hand_l=(2, 0, -3), weapon=(3, 0, 0, True), grip="both"), 3),
                 (R(hand_r=(2, 0, -3), weapon=(1, 0, 0, "auto")), 3)])
    return ch
