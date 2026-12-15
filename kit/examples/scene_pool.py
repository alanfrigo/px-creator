"""A couple sunbathing by a pool while a caramel dog chases a red ball: ONE scene, not a game.

    python examples/scene_pool.py [outdir]

Builds every asset from source (art/pool/*.px, art/creature/*.px, examples/pool_art.py, pxkit/creature.py), writes them into
<out>/assets/scene next to the kit's own assets, validates all of it, simulates a seamless 6 s loop at 25 fps, writes the GIF and
the contact sheets and runs the composition check on the two key frames (the bite and the splash). What was learned making it:
references/exemplo-cena-piscina.md.

What the scene is built to prove (each line is an AI failure it answers, see references/licoes.md):
  * a four-legged creature is a bound gallop with a gather, a flight and two landings, not a sliding sprite
  * the ball obeys gravity (decaying bounces, a squash frame on contact, a shadow that shrinks with height)
  * the bite has anticipation (the crouch), an impact (jaws shut + 2 frames of hit-stop) and a recovery (landing run)
  * the dust is DARKER than the pale deck: dust that is the floor's own colour is invisible (composition rule)
  * the calm things (water, breathing, palms) loop on whole multiples of their period, so the seam does not show
  * a splash is layers, not one puff: a shadow that grows (where it will land), the ball squashing and going under, a crown,
    drops that fall back, rings that spread, the ball popping up (a second, smaller splash) and bobbing, the float answering
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

import build_all
import pool_art as P
from dog_anims import anims as dog_anims, dog as make_dog
from pxkit.compose import check_composition, print_composition
from pxkit.draw import blank, put, stamp
from pxkit.fx import Ctx, Fx
from pxkit.palette import ART, DATA, PALETTE, rgba
from pxkit.preview import save_gif, upscale
from pxkit.px import parse_px, render_px
from pxkit.validate import print_report, validate_all
from pxkit.vfxart import all_sheets

LOOP, FPS = 6.0, 25
DT = 1.0 / FPS
N = round(LOOP * FPS)
LANE = 98                         # the row the dog's paws (and the ball) touch
HIT_STOP = 0.08                   # the bite freezes the dog and the ball for 2 frames

# where things stand (cell origins, native pixels)
LOUNGER_W, WOMAN = (44, 58), (44, 58)
LOUNGER_M, MAN = (88, 58), (80, 58)
TABLE = (76, 62)
PALMS = [(3, 58), (173, 58)]
FLOAT = (120, 26)
GLINTS = [(0.35, 40, 30), (0.95, 150, 22), (1.55, 96, 36), (2.15, 60, 18), (2.75, 168, 38), (3.35, 118, 17),
          (3.95, 32, 38), (4.55, 140, 30), (5.15, 80, 28)]      # (time, x, y) on the water; the last one ends before the loop does

SPLASH_T = 3.6                    # the beach ball hits the water
FALL = 0.55                       # it comes from outside the screen for this long before that
BEACH_X, BEACH_Y = 66, 32         # where it lands: centre column and water line
DRIFT, EDGE = 18.0, 18            # the breeze carries it left (px/s) until it reaches the pool's edge, then it hops out


def beach_state(t: float):
    """-> (x, height, submerged rows, spin phase, squash) or None. Loop safe: it is thrown in, splashes, floats and hops out
    over the left edge, so nothing is left to vanish at the loop seam."""
    tau = (t - SPLASH_T + 1e-6) % LOOP
    if tau >= LOOP - FALL:                                             # falling in, accelerating
        s = (tau - (LOOP - FALL)) / FALL
        return BEACH_X - 70 * FALL * (1 - s), 52 * (1 - s * s), 0, int(s * FALL / 0.06) % P.BEACH_PHASES, False
    if tau < 0.04:
        return BEACH_X, 0, 4, 0, True                                   # the slap: one squashed frame
    for until, depth in ((0.12, 9), (0.22, 8), (0.30, 4)):              # goes under
        if tau < until:
            return BEACH_X, 0, depth, 1, False
    if tau < 0.75:                                                      # buoyancy throws it back up
        s = (tau - 0.30) / 0.45
        return BEACH_X, 4 * 9 * s * (1 - s), 0, 1 + int(s * 3), False
    if tau < 0.92:
        return BEACH_X, 0, 6, 4, False
    leave = 0.92 + (BEACH_X - EDGE) / DRIFT
    if tau < leave:                                                     # bobbing and drifting
        bob = (0, 0, 1, 1, 0, 0, -1, -1)[int(tau / 0.1) % 8]
        return BEACH_X - DRIFT * (tau - 0.92), 0, 3 + bob, (4 + int(tau / 0.4)) % P.BEACH_PHASES, False
    h = (tau - leave) / 0.5
    if h < 1:                                                           # over the edge and out
        return EDGE - 36 * h, 4 * 12 * h * (1 - h), 0, int(tau / 0.06) % P.BEACH_PHASES, False
    return None


# ------------------------------------------------------------------------------------------------- assets
def sheet(frames: list[Image.Image]) -> Image.Image:
    out = blank(frames[0].width * len(frames), frames[0].height)
    for i, f in enumerate(frames):
        out.paste(f, (i * f.width, 0))
    return out


def build_scene_assets(out: Path) -> dict:
    """Writes the scene's sheets under <out>/assets/scene and extends the manifest. Returns the dog's JSON (anchors, lift)."""
    sc = out / "assets" / "scene"
    sc.mkdir(parents=True, exist_ok=True)
    man = json.loads((out / "art_manifest.json").read_text(encoding="utf-8"))
    add = man["sheets"]

    def save(img, name, kind, cell, **kw):
        img.save(sc / name)
        add[f"scene/{name}"] = {"kind": kind, "cell": list(cell), **kw}

    save(sheet([P.background(f) for f in range(P.WATER_FRAMES)]), "pool_bg.png", "decor", (16, 16))
    save(sheet([P.lounger(True), P.lounger(False)]), "lounger.png", "prop", (32, 20))
    # woman: frame = breath + 2 * foot
    save(sheet([P.woman(b, f) for f in (0, 1) for b in (0, 1)]), "woman.png", "char", (32, 20))
    save(sheet([P.man(0), P.man(1), P.man(0, "reach"), P.man(0, "reach_g"), P.man(0, "lift"), P.man(0, "sip")]), "man.png", "char", (40, 20))
    save(sheet([P.table("two"), P.table("one")]), "table.png", "prop", (12, 16))
    save(sheet([P.palm(s) for s in (0, 1, 0, -1)]), "palm.png", "prop", (16, 24))
    save(P.float_ring(), "float.png", "decor", (16, 10))
    save(sheet([P.beach_ball(k) for k in range(P.BEACH_PHASES)] + [P.beach_ball(0, True)]), "beach_ball.png", "prop", (16, 16))
    ball = parse_px(ART / "pool" / "ball.px")
    save(sheet([render_px(ball, "round"), render_px(ball, "squash")]), "ball.png", "prop", (8, 8))

    dog = make_dog()
    meta = dog.build(dog_anims(), sc, "dog")
    for anim, m in meta["anims"].items():
        add[f"scene/dog_{anim}.png"] = {"kind": "char", "cell": list(dog.cell), "frames": m["frames"], "dirs": 1}
    add["scene/dog.json"] = {"kind": "data"}
    (out / "art_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    return meta


# ------------------------------------------------------------------------------------------------- the ball
def ball_track(t0=0.55, x0=-6.0, z0=42.0, vx0=92.0, e=0.66, g=420.0, kx=0.88, roll=55.0) -> dict:
    """Integrates the ball at 1 ms. Returns per-ms (x, z) and the instants of every bounce."""
    xs, zs, bounces = [], [], []
    x, z, vx, vz, t = x0, z0, vx0, 0.0, 0.0
    steps = int(LOOP * 1000) + 1
    for i in range(steps):
        t = i / 1000.0
        if t >= t0:
            if z > 0 or vz > 0:
                vz -= g * 0.001
                z += vz * 0.001
                x += vx * 0.001
                if z <= 0:
                    z = 0.0
                    if abs(vz) > 25:
                        vz, vx = -vz * e, vx * kx
                        bounces.append(t)
                    else:
                        vz = 0.0
            else:
                vx = max(0.0, vx - roll * 0.001)
                x += vx * 0.001
        xs.append(x if t >= t0 else None)
        zs.append(z)
    return {"x": xs, "z": zs, "bounces": bounces, "t0": t0}


def pick_catch(track: dict, z_mouth: float = 6.5) -> float:
    """The catch happens on the way DOWN after the 4th bounce, when the ball falls to the height of the dog's open jaws."""
    b = track["bounces"][3]
    apex = max(range(int(b * 1000), int(b * 1000) + 600), key=lambda i: track["z"][i])
    for i in range(apex, len(track["z"])):
        if track["z"][i] <= z_mouth:
            return i / 1000.0
    raise RuntimeError("the ball never falls to the dog's mouth")


# ------------------------------------------------------------------------------------------------- the dog
class DogPlan:
    """Where the dog is at every instant. Root motion is SNAPPED to the poses (the body advances `adv` px when a pose starts and
    stays still while it is shown), so a planted paw never slides. The plan is solved BACKWARDS from the bite so that the jaws
    meet the ball on the right pose, then the run is extended backwards, one whole gallop cycle at a time, until the dog starts
    fully off screen."""

    def __init__(self, meta: dict, track: dict, tc: float):
        self.meta, self.track, self.tc = meta, track, tc
        self.anims = meta["anims"]
        L, run = self.anims["lunge"], self.anims["run"]
        self.ldur = [d / 1000.0 for d in L["dur"]]
        self.lunge_dur = sum(self.ldur)
        self.pose_t = run["dur"][0] / 1000.0                          # every gallop pose lasts the same time
        self.stride = run["adv"][0]
        self.cycle = len(run["dur"])
        self.tl = tc - self.ldur[0] - self.ldur[1]                    # the bite is the START of the jaws-shut pose
        mouth_x = L["mouth"][2][0]
        x_bite = round(track["x"][int(tc * 1000)] - mouth_x + 1)      # the ball sits 1 px behind the snout tip
        xs = [x_bite - L["adv"][0] - L["adv"][1]]
        for k in range(4):
            xs.append(xs[-1] + L["adv"][k])
        self.lunge_x, self.x_after = xs[:4], xs[4]
        cycles = -(-(xs[0] + 24) // (self.stride * self.cycle))       # whole cycles so that it enters fully off screen
        self.n_run = cycles * self.cycle
        self.x_enter = xs[0] - self.n_run * self.stride
        self.t_enter = self.tl - self.n_run * self.pose_t

    def state(self, tg: float):
        """-> (anim, pose, x_cell, lift) or None when the dog is off screen. tg is game time (frozen during hit-stop)."""
        eps = 1e-6
        if tg < self.t_enter - eps:
            return None
        if tg < self.tl - eps:
            i = int((tg - self.t_enter + eps) / self.pose_t)
            anim, k, x = "run", i % self.cycle, self.x_enter + self.stride * i
        elif tg < self.tl + self.lunge_dur - eps:
            t_in, acc, k = tg - self.tl + eps, 0.0, 0
            for k, d in enumerate(self.ldur):
                acc += d
                if t_in < acc:
                    break
            anim, x = "lunge", self.lunge_x[k]
        else:
            i = int((tg - self.tl - self.lunge_dur + eps) / self.pose_t) + 1      # the landing pose IS pose 0, carry continues at 1
            anim, k, x = "carry", i % self.cycle, self.x_after + self.stride * (i - 1)
        if x > 196:
            return None
        return anim, k, x, self.anims[anim]["lift"][k]


# ------------------------------------------------------------------------------------------------- the frame
class Scene:
    def __init__(self, out: Path):
        a = out / "assets"
        self.bg = [self._crop(a / "scene" / "pool_bg.png", i, P.W, P.H) for i in range(P.WATER_FRAMES)]
        self.lounger = [self._crop(a / "scene" / "lounger.png", i, 32, 20) for i in range(2)]
        self.woman = [self._crop(a / "scene" / "woman.png", i, 32, 20) for i in range(4)]
        self.man = [self._crop(a / "scene" / "man.png", i, 40, 20) for i in range(6)]
        self.table = [self._crop(a / "scene" / "table.png", i, 12, 16) for i in range(2)]
        self.palm = [self._crop(a / "scene" / "palm.png", i, 16, 24) for i in range(4)]
        self.float = Image.open(a / "scene" / "float.png").convert("RGBA")
        self.ball = [self._crop(a / "scene" / "ball.png", i, 8, 8) for i in range(2)]
        self.beach = [self._crop(a / "scene" / "beach_ball.png", i, 16, 16) for i in range(P.BEACH_PHASES + 1)]
        self.meta = json.loads((a / "scene" / "dog.json").read_text(encoding="utf-8"))
        self.dog = {n: Image.open(a / "scene" / f"dog_{n}.png").convert("RGBA") for n in self.meta["anims"]}
        self.track = ball_track()
        self.tc = pick_catch(self.track)
        self.plan = DogPlan(self.meta, self.track, self.tc)
        vfx = json.loads((DATA / "vfx.json").read_text(encoding="utf-8"))
        self.fx = Fx(vfx, all_sheets(), PALETTE, seed=7)
        self.shadow = rgba("bone3", PALETTE)
        self.glints = list(GLINTS)
        self.last = {"dog": None, "catch": False}

    @staticmethod
    def _crop(path: Path, i: int, w: int, h: int) -> Image.Image:
        return Image.open(path).convert("RGBA").crop((i * w, 0, i * w + w, h))

    # -- time helpers
    def game_time(self, t: float) -> float:
        """Hit-stop: dog and ball hold their frame for HIT_STOP after the bite, everything else keeps running."""
        if t < self.tc:
            return t
        if t < self.tc + HIT_STOP:
            return self.tc
        return t - HIT_STOP

    def ball_at(self, tg: float):
        i = int(tg * 1000)
        x = self.track["x"][i] if i < len(self.track["x"]) else None
        return x, self.track["z"][min(i, len(self.track["z"]) - 1)]

    # -- gameplay events (the simulation only EMITS events; the recipes in vfx.json decide what they look like)
    def emit(self, t: float, tg: float):
        fx, plan = self.fx, self.plan
        st = plan.state(tg)
        bit = tg >= self.tc
        for b in self.track["bounces"]:                           # the ball touches the ground
            if t - DT < b <= t and not bit and (self.ball_at(b)[0] or -1) > 2:
                fx.play("ball.bounce", Ctx(self.ball_at(b)[0], LANE + 1, power=0.3, now=t))
        if st and st != self.last["dog"]:
            anim, k, x, lift = st
            if k in self.meta["anims"][anim]["contact"] and (self.last["dog"] is None or self.last["dog"][:2] != (anim, k)):
                cx = x + self.meta["anims"][anim]["contact_x"][k]
                fx.play("step.deck", Ctx(cx, LANE, power=0.5, now=t))
            self.last["dog"] = st
        if t >= self.tc and not self.last["catch"]:
            self.last["catch"] = True
            bx = self.ball_at(self.tc)[0]
            fx.play("ball.catch", Ctx(bx, LANE, power=0.7, now=t))
        for after, key, power in ((0.0, "splash.big", 1.0), (0.75, "splash.small", 0.4)):
            if round(t * FPS) == round((SPLASH_T + after) * FPS):
                fx.play(key, Ctx(BEACH_X, BEACH_Y, power=power, now=t))
        leave = SPLASH_T + 0.92 + (BEACH_X - EDGE) / DRIFT              # the ball pulls out of the water at the edge
        if round(t * FPS) == round((leave % LOOP) * FPS):
            fx.play("splash.small", Ctx(EDGE, BEACH_Y, power=0.3, now=t))
        for g in [g for g in self.glints if g[0] <= t]:
            self.glints.remove(g)
            fx.play("pool.glint", Ctx(g[1], g[2], now=t))

    # -- drawing, in layers (the same layers feed the composition check)
    def layers(self, t: float) -> dict:
        tg = self.game_time(t)
        W, H = P.W, P.H
        wf = int(t / 0.25) % P.WATER_FRAMES
        ground = self.bg[wf].copy()
        bob = -1 if 0.7 <= (t % 3.0) < 2.2 else 0
        wave = t - SPLASH_T - 0.9                                         # the splash's wave reaches the float
        if 0 <= wave < 0.48:
            bob += (-2, -2, -1, 0, 1, 1)[int(wave / 0.08)]
        ground.alpha_composite(self.float, (FLOAT[0], FLOAT[1] + bob))
        for i, (px, py) in enumerate(PALMS):
            ground.alpha_composite(self.palm[(int(t / 0.75) + 2 * i) % 4], (px, py))
        ground.alpha_composite(self.lounger[0], LOUNGER_W)
        ground.alpha_composite(self.lounger[1], LOUNGER_M)
        # the man's glass: it is on the table until he picks it up, then in his hand
        drink = self.man_frame(t)
        has_glass = drink in (3, 4, 5)
        ground.alpha_composite(self.table[1 if has_glass else 0], TABLE)

        woman = blank(W, H)
        breath = 1 if 1.1 <= (t % 3.0) < 2.4 else 0
        foot = 1 if (t % 1.5) >= 0.75 else 0
        woman.alpha_composite(self.woman[breath + 2 * foot], WOMAN)
        man = blank(W, H)
        man.alpha_composite(self.man[drink], MAN)

        decal = blank(W, H)
        dog_l, ball_l = blank(W, H), blank(W, H)
        st = self.plan.state(tg)
        bx, bz = self.ball_at(tg)
        carried = tg >= self.tc
        if st:
            anim, k, x, lift = st
            frame = self.dog[anim].crop((k * 24, 0, k * 24 + 24, 16))
            dog_l.alpha_composite(frame, (x, LANE - 14 - lift))
            width = max(8, 16 - 2 * lift)
            self._ellipse(decal, x + 11, LANE + 1, width, 2)
            if carried:
                mx, my = self.meta["anims"][anim]["mouth"][k]
                ball_l.alpha_composite(self.ball[0], (x + mx - 4, LANE - 14 - lift + my - 5))
        if not carried and bx is not None and bx > -8:
            squash = bz <= 0.5 and self.on_ground(tg)
            sprite = self.ball[1 if squash else 0]
            ball_l.alpha_composite(sprite, (round(bx) - 4, LANE - 6 - round(bz)))
            self._ellipse(decal, round(bx), LANE + 1, 5 if bz < 8 else 3, 2 if bz < 8 else 1)

        vfx_g, vfx_t = blank(W, H), blank(W, H)                       # effects BELOW the actors (dust, glints) and above them
        beach = blank(W, H)
        bs = beach_state(t)
        if bs:
            x, z, depth, phase, squash = bs
            frame = self.beach[P.BEACH_PHASES if squash else phase]
            if depth:
                frame = frame.crop((0, 0, 16, 15 - depth))                    # what is under the water line is not drawn
            stamp(beach, frame, round(x) - 8, BEACH_Y - 14 + depth - round(z))
            tau = (t - SPLASH_T + 1e-6) % LOOP
            if tau >= LOOP - FALL:                                            # its shadow grows: you see where it will land
                k = (tau - (LOOP - FALL)) / FALL
                self._ellipse(decal, round(x), BEACH_Y - 2, round(6 + 9 * k), 3 + round(2 * k), rgba("water3", PALETTE))
            elif depth:
                self._waterline(vfx_t, frame, round(x) - 8, t)
        self.fx.draw_particles(vfx_g, "ground")
        self.fx.draw_sprites(vfx_g, "ground")
        for layer in ("world", "top"):
            self.fx.draw_particles(vfx_t, layer)
            self.fx.draw_sprites(vfx_t, layer)
        return {"ground": ground, "decal": decal, "vfx_g": vfx_g, "beach": beach, "woman": woman, "man": man, "dog": dog_l, "ball": ball_l, "vfx_t": vfx_t}

    def on_ground(self, tg: float) -> bool:
        """True on the one 40 ms frame after each bounce: the ball is squashed against the floor."""
        return any(0 <= tg - b < 0.045 for b in self.track["bounces"])

    def man_frame(self, t: float) -> int:
        """rest(0/1) reach(2) reach_g(3) lift(4) sip(5): he picks the glass up, sips, puts it back."""
        seq = [(1.60, 1.85, 2), (1.85, 2.05, 3), (2.05, 2.35, 4), (2.35, 3.05, 5), (3.05, 3.35, 4), (3.35, 3.55, 3), (3.55, 3.80, 2)]
        for a, b, f in seq:
            if a <= t < b:
                return f
        return 1 if 0.2 <= ((t + 0.9) % 3.0) < 1.7 else 0

    @staticmethod
    def _waterline(img, frame, x0, t):
        """Foam where a floating thing meets the water: a lip at both sides and a broken line under it, shimmering."""
        row = [x for x in range(frame.width) if frame.getpixel((x, frame.height - 1))[3]]
        if not row:
            return
        a, b = x0 + row[0], x0 + row[-1]
        for x in (a - 2, a - 1, b + 1, b + 2):
            put(img, x, BEACH_Y, rgba("glint", PALETTE))
        for x in range(a - 1, b + 2):
            if (x + int(t / 0.2)) % 4 != 0:
                put(img, x, BEACH_Y + 1, rgba("water1", PALETTE))

    def _ellipse(self, img, cx, cy, w, h, color=None):
        for yy in range(h):
            for xx in range(w):
                nx, ny = (xx + 0.5 - w / 2) / (w / 2), (yy + 0.5 - h / 2) / (h / 2)
                if nx * nx + ny * ny <= 1.15:
                    put(img, cx - w // 2 + xx, cy + yy, color or self.shadow)

    @staticmethod
    def flatten(L: dict) -> Image.Image:
        img = L["ground"].copy()
        for k in ("decal", "vfx_g", "beach", "woman", "man", "dog", "ball", "vfx_t"):
            img.alpha_composite(L[k])
        return img

    def run(self):
        frames, peak, splash = [], None, None
        t_peak = self.tc + HIT_STOP + 0.12
        for i in range(N):
            t = i * DT
            tg = self.game_time(t)
            self.emit(t, tg)
            L = self.layers(t)
            frames.append(self.flatten(L))
            if peak is None and t >= t_peak:
                peak = (t, L)
            if splash is None and t >= SPLASH_T + 0.16:                   # the crown at its highest
                splash = (t, L)
            self.fx.update(DT, t + DT)
        return frames, peak, splash


# ------------------------------------------------------------------------------------------------- main
def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out"
    build_all.build(out)
    build_scene_assets(out)
    rep = validate_all(out, DATA)
    print_report(rep)
    if rep["errors"]:
        sys.exit(1)

    sc = Scene(out)
    pl = sc.plan
    print(f"ball: {len(sc.track['bounces'])} bounces at " + ", ".join(f"{b:.2f}" for b in sc.track["bounces"][:5]) + f" s; bite at {sc.tc:.2f} s")
    t_exit = next((i * 0.01 for i in range(int(pl.tl * 100), int(LOOP * 100)) if i * 0.01 > pl.tl + 0.5 and pl.state(i * 0.01) is None), LOOP)
    t_exit += HIT_STOP
    print(f"dog: enters {pl.t_enter:.2f} s, lunge {pl.tl:.2f}-{pl.tl + pl.lunge_dur:.2f} s, leaves {t_exit:.2f} s (loop {LOOP} s)")
    print("foot slip (px, planted paws; 0 = nailed to the floor):", {a: m["foot_slip"] for a, m in sc.meta["anims"].items()})
    if pl.t_enter < 0.2 or t_exit > LOOP - 0.3:
        print("WARNING: the dog does not clear the screen with margin at the loop seam")
    frames, peak, splash = sc.run()

    shots = out / "scene_pool"
    shots.mkdir(parents=True, exist_ok=True)
    save_gif(frames, shots / "scene_pool.gif", ms=round(1000 / FPS), scale=4)
    # contact sheet: the moments that matter, taken from the plan so that they stay right when the timing changes
    pl, tc = sc.plan, sc.tc
    moments = [("ball thrown", sc.track["t0"] + 0.20), ("dog enters", pl.t_enter + 0.35), ("beach ball hops out", 1.40),
               ("jaws open", pl.tl + 0.14), ("bite", tc + 0.01), ("drink: sip", 2.70), ("beach ball falls", SPLASH_T - 0.16),
               ("splash", SPLASH_T + 0.01), ("crown", SPLASH_T + 0.16), ("pops up", SPLASH_T + 0.50),
               ("bobbing", SPLASH_T + 1.40), ("loop seam", LOOP - 0.04)]
    cells = []
    for name, tt in moments:
        i = max(0, min(N - 1, round(tt * FPS)))
        cells.append(upscale(frames[i], 2))
    cols = 3
    rows = (len(cells) + cols - 1) // cols
    cw, ch = cells[0].size
    sheet_img = Image.new("RGBA", (cw * cols + 4 * (cols + 1), ch * rows + 4 * (rows + 1)), (20, 18, 28, 255))
    for n, c in enumerate(cells):
        sheet_img.alpha_composite(c, (4 + (n % cols) * (cw + 4), 4 + (n // cols) * (ch + 4)))
    sheet_img.save(shots / "scene_pool_sheet.png")
    upscale(frames[round(sc.tc * FPS)], 5).save(shots / "scene_pool_bite.png")

    # the splash, frame by frame (every other frame), cropped and magnified
    crop = (28, 0, 108, 48)
    ids = range(round((SPLASH_T - 0.24) * FPS), round((SPLASH_T + 1.04) * FPS), 2)
    cells = [upscale(frames[i].crop(crop), 5) for i in ids]
    cw, ch = cells[0].size
    strip_img = Image.new("RGBA", (cw * 4 + 20, ch * ((len(cells) + 3) // 4) + 4 * ((len(cells) + 3) // 4 + 1)), (20, 18, 28, 255))
    for n, c in enumerate(cells):
        strip_img.alpha_composite(c, (4 + (n % 4) * (cw + 4), 4 + (n // 4) * (ch + 4)))
    strip_img.save(shots / "scene_pool_splash.png")

    # the composition check again, on the splash
    ts, S = splash
    fxl = S["vfx_g"].copy()
    fxl.alpha_composite(S["vfx_t"])
    layers_s = [("item", "beach ball", S["beach"]), ("item", "woman", S["woman"]), ("item", "man", S["man"]), ("vfx", "splash", fxl)]
    rep_s = check_composition(S["ground"], [x for x in layers_s if x[2].getbbox() is not None])
    print_composition(rep_s, f"composition on the splash, t={ts:.2f} s")

    # the composition check at the peak frame
    t, L = peak
    vfx = L["vfx_g"].copy()
    vfx.alpha_composite(L["vfx_t"])
    layers = [("decal", "shadows", L["decal"]), ("player", "dog", L["dog"]), ("item", "ball", L["ball"]),
              ("item", "woman", L["woman"]), ("item", "man", L["man"]), ("vfx", "dust and glints", vfx)]
    layers = [x for x in layers if x[2].getbbox() is not None]
    rep = check_composition(L["ground"], layers)
    print_composition(rep, f"composition at t={t:.2f} s")
    errors = rep["errors"] + rep_s["errors"]
    print("COMPOSITION " + ("FAILED" if errors else "OK") + f" (bite and splash), {len(rep['warnings']) + len(rep_s['warnings'])} warnings")
    print("sounds the engine would play:", sorted({x[2] for x in sc.fx.log if x[1] == "sound"}))
    print("wrote", shots)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
