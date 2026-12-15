"""Poses for the example hero. Study the SHAPE of this file: poses are facing-relative, attacks are three phases of
(pose, weight) lists, and the weapon is reported (orientation + offset), never drawn into the body.

Weapon orientation is relative to the facing: 0 forward, 2 to the character's right, 4 backward, 6 to the left.
Hand tuple is (forward, toward-right, up) from the shoulder.
"""
from pxkit.rig import Character, Pose, Rig

R = lambda **k: Pose(**k)


# Weapon held OVERHEAD and half-lifted, per drawn direction: no single facing-relative number means 'overhead' in a
# top-down view (it points up the screen, which is BEHIND when facing S and forward when facing N).
RAISE = {"S": "N", "N": "N", "W": "NE"}
LIFT = {"S": "NW", "N": "NW", "W": "N"}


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

    # --- heavy axe: lift, raise OVERHEAD, sink, then ONE active frame slammed forward, and a long recovery with the
    # head resting low (weight lives on BOTH sides of the hit). Orientation 0 is FORWARD, not up: overhead uses RAISE.
    ch.attack("heavy",
        windup=[(R(lean=-1, hand_r=(0, 1, 2), hand_l=(0, 0, 1), weapon=(LIFT, 0, 0, "auto"), grip="both"), 3),
                (R(lean=-1, hand_r=(-1, 1, 4), hand_l=(0, 0, 3), weapon=(RAISE, 0, -1, False), grip="both"), 3),
                (R(lean=-2, head=(0, 0), torso=(0, 1), hand_r=(-1, 1, 5), hand_l=(0, 0, 4), weapon=(RAISE, 0, -1, False), grip="both"), 2),
                (R(lean=-2, torso=(0, 1), head=(0, 1), hand_r=(-1, 1, 4), hand_l=(0, 0, 3), weapon=(RAISE, 0, 0, False), grip="both"), 2)],
        active=[(R(lean=2, leg="stepL", torso=(0, 1), head=(0, 1), hand_r=(3, 0, -1), hand_l=(2, 0, -1), weapon=(0, 0, 0, "auto"), grip="both"), 1)],
        recover=[(R(lean=2, torso=(0, 1), head=(0, 1), hand_r=(3, 0, -1), hand_l=(2, 0, -1), weapon=(7, 0, 0, "auto"), grip="both"), 4),
                 (R(lean=1, hand_r=(3, 0, -3), hand_l=(2, 0, -3), weapon=(7, 0, 0, "auto"), grip="both"), 3),
                 (R(hand_r=(2, 0, -3), weapon=(1, 0, 0, "auto")), 3)])
    return ch


def _add_thrust(ch: Character):
    """Spear: short crouch, ONE active frame with the arm fully extended, quick pull back."""
    ch.attack("thrust",
        windup=[(R(lean=-1, hand_r=(-1, 1, 0), hand_l=(0, 0, 0), weapon=(0, -1, 0, True), grip="both"), 3),
                (R(lean=-2, torso=(0, 1), hand_r=(-2, 1, 0), hand_l=(-1, 0, 0), weapon=(0, -2, 0, True), grip="both"), 2)],
        active=[(R(lean=2, leg="stepL", hand_r=(4, 0, 0), hand_l=(3, 0, 0), weapon=(0, 3, 0, True), grip="both"), 1)],
        recover=[(R(lean=1, hand_r=(3, 0, 0), hand_l=(2, 0, 0), weapon=(0, 2, 0, True), grip="both"), 2),
                 (R(hand_r=(2, 0, -3), weapon=(1, 0, 0, "auto")), 3)])


def build_hero_full(name: str = "hero") -> Character:
    ch = build_hero(name)
    _add_thrust(ch)
    return ch


def build_foe(name: str, rig_kwargs: dict, telegraph_weight: int = 5, weapon_orient: int = 1) -> Character:
    """An enemy built from the SAME poses as the hero, with a longer, clearer windup (the telegraph).
    The kit's contract: windup reads in the body BEFORE any damage; the game blinks a warning colour over it."""
    ch = Character(Rig(name, **rig_kwargs))
    w = weapon_orient
    ch.add("idle", [R(dur=620, weapon=(w, 0, 0, "auto")), R(dur=160, head=(0, 1), torso=(0, 1), weapon=(w, 0, 1, "auto")),
                    R(dur=360, head=(0, 1), torso=(0, 1), weapon=(w, 0, 1, "auto")), R(dur=160, weapon=(w, 0, 0, "auto"))])
    ch.add("walk", [R(leg="stepL", torso=(0, 1), head=(0, 1), hand_r=(2, 0, -3), hand_l=(0, 0, -3), weapon=(w, 0, 0, "auto"), dur=150),
                    R(leg="idle", weapon=(w, 0, 0, "auto"), dur=150),
                    R(leg="stepR", torso=(0, 1), head=(0, 1), hand_r=(0, 0, -3), hand_l=(2, 0, -3), weapon=(w, 0, 0, "auto"), dur=150),
                    R(leg="idle", weapon=(w, 0, 0, "auto"), dur=150)])
    ch.add("hurt", [R(lean=-2, head=(0, 1), hand_r=(0, 0, -3), hand_l=(0, 0, -3), weapon=(2, 0, 0, "auto"), dur=100),
                    R(lean=-1, weapon=(2, 0, 0, "auto"), dur=120)], loop=False)
    ch.attack("strike",
        windup=[(R(lean=-1, hand_r=(0, 1, 2), weapon=(LIFT, 0, 0, "auto")), telegraph_weight),
                (R(lean=-2, torso=(0, 1), hand_r=(-1, 1, 4), weapon=(RAISE, 0, -1, False)), telegraph_weight)],
        active=[(R(lean=1, leg="stepL", hand_r=(3, 0, 0), weapon=(0, 0, 0, "auto")), 1)],
        recover=[(R(lean=1, hand_r=(3, 0, -2), weapon=(7, 0, 0, "auto")), 4), (R(hand_r=(2, 0, -3), weapon=(w, 0, 0, "auto")), 3)])
    # death: two falling poses; the lasting pile is the 'remains' prop frame, owned by the game core, not an animation timer
    ch.add("die", [R(lean=-1, head=(0, 1), torso=(0, 1), hand_r=(0, 0, 0), hand_l=(0, 0, 0), weapon=None, dur=110),
                   R(lean=-1, head=(0, 2), torso=(0, 2), legs=(0, 0), hand_r=(0, 0, 0), hand_l=(0, 0, 0), weapon=None, dur=140)], loop=False)
    return ch


FOES = {
    "skeleton": dict(head="skeleton_head.px", torso="skeleton_torso.px", legs_sn="skeleton_legs_sn.px", legs_w="skeleton_legs_w.px",
                     arm="bone2", arm_shade="bone3", glove="bone1", glove_hi="glove_dummy"),
    "goblin":   dict(head="goblin_head.px", torso="goblin_torso.px", legs_sn="goblin_legs_sn.px", legs_w="goblin_legs_w.px",
                     arm="leaf2", arm_shade="leaf3", glove="leaf1", glove_hi="leaf1", legs_top=12),
    "knight":   dict(head="knight_head.px", torso="knight_torso.px", legs_sn="knight_legs_sn.px", legs_w="knight_legs_w.px",
                     arm="steel2", arm_shade="steel3", glove="steel1", glove_hi="glove_dummy"),
}
FOES["skeleton"]["glove_hi"] = "bone1"
FOES["knight"]["glove_hi"] = "glint"
