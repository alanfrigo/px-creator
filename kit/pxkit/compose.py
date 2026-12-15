"""Composition and legibility check for a game screen at NATIVE resolution.

The art validator proves each sprite is clean; this proves the SCREEN reads: actors big enough for the screen,
separated from the ground by value (lightness), a calm ground, effects that show against what is under them,
marks on the floor that stay quieter than the actors, a HUD that leaves the play area free and text that can be read.

The screen is passed as layers, all the same native size (no magnification):
    ground   opaque image: floor, scenery and props, everything that sits BEHIND the actors
    layers   list of (role, name, RGBA image), transparent where the layer is empty
             roles: player, threat, item (actors) / vfx (an effect at its peak frame) / decal (marks on the floor)
                    hud (panels, bars, icons) / text (glyph pixels only)
Engines get these by capturing the same frame with layers hidden (or one SubViewport per layer).

All contrast is measured as a difference of CIELAB lightness (L*, 0..100), because what separates a figure from a
background at a glance is lightness, not hue. Text uses the WCAG contrast ratio of relative luminance.
"""
from __future__ import annotations

from PIL import Image

ACTORS = ("player", "threat", "item")

LIMITS = {
    # actor height on screen, as a fraction of the native screen height
    "actor_min_warn": 1 / 16,      # under this the screen is more than 16 actors tall
    "actor_min_err": 1 / 24,
    # silhouette edge vs. backdrop: share of edge pixels whose L* differs from the pixel just outside by >= edge_dl
    "edge_dl": 20.0,
    "edge_share_warn": 0.70,
    "edge_share_err": 0.50,
    # ground noise: share of neighbour pairs in the ground with |dL*| >= noise_dl
    "noise_dl": 12.0,
    "ground_noise_warn": 0.12,
    "ground_noise_err": 0.22,
    "ground_vs_actor_warn": 0.60,  # ground noise / actor inner noise; above this the floor competes with the actors
    # HUD
    "hud_area_warn": 0.12,
    "hud_area_err": 0.20,
    "hud_center_warn": 0.02,       # HUD pixels inside the central safe area (middle 50% x 50%)
    # effects at their peak
    "vfx_size_warn": 0.5,          # effect height / player height
    "vfx_share_warn": 0.60,        # effect pixels that differ from what is under them by >= edge_dl
    "vfx_share_err": 0.35,
    # decals
    "decal_area_warn": 0.10,       # of the play area (screen minus HUD)
    "decal_area_err": 0.20,
    "decal_vs_actor_warn": 0.75,   # median decal dL* / median actor edge dL*
    # text
    "text_cap_err": 5,             # native pixels of a capital letter
    "text_cap_warn": 7,
    "text_ratio_warn": 4.5,        # WCAG contrast ratio, text vs. the pixels around it
    "text_ratio_err": 3.0,
}


# ---------------------------------------------------------------------------------------------- colour maths
def _lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb) -> float:
    """Relative luminance Y (0..1), sRGB."""
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def lightness(rgb) -> float:
    """CIELAB L* (0..100)."""
    y = luminance(rgb)
    f = y ** (1 / 3) if y > 216 / 24389 else (24389 / 27 * y + 16) / 116
    return 116 * f - 16


def wcag_ratio(a, b) -> float:
    la, lb = luminance(a) + 0.05, luminance(b) + 0.05
    return max(la, lb) / min(la, lb)


def _median(v: list[float]) -> float:
    if not v:
        return 0.0
    s = sorted(v)
    return s[len(s) // 2]


# ---------------------------------------------------------------------------------------------- helpers
def _opaque(img: Image.Image) -> set[tuple[int, int]]:
    a = img.getchannel("A")
    w, h = img.size
    px = a.load()
    return {(x, y) for y in range(h) for x in range(w) if px[x, y] == 255}


def _bbox(pts: set) -> tuple[int, int, int, int] | None:
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _edge_pairs(pts: set, w: int, h: int):
    """(inside, outside) pixel pairs across the silhouette edge."""
    for (x, y) in pts:
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in pts and 0 <= q[0] < w and 0 <= q[1] < h:
                yield (x, y), q


def _noise(img: Image.Image, mask: set | None, dl: float, skip: set | None = None) -> float:
    """Share of right/down neighbour pairs with |dL*| >= dl, inside `mask` (None = whole image) and outside `skip`."""
    w, h = img.size
    px = img.load()
    L = {}

    def lt(p):
        if p not in L:
            L[p] = lightness(px[p][:3])
        return L[p]

    pts = mask if mask is not None else {(x, y) for y in range(h) for x in range(w)}
    skip = skip or set()
    hits = total = 0
    for (x, y) in pts:
        if (x, y) in skip:
            continue
        for q in ((x + 1, y), (x, y + 1)):
            if q[0] >= w or q[1] >= h or q in skip or (mask is not None and q not in mask):
                continue
            total += 1
            hits += abs(lt((x, y)) - lt(q)) >= dl
    return hits / total if total else 0.0


def composite(ground: Image.Image, layers: list) -> Image.Image:
    out = ground.convert("RGBA").copy()
    order = {"decal": 0, "item": 1, "threat": 2, "player": 3, "vfx": 4, "hud": 5, "text": 6}
    for role, _name, img in sorted(layers, key=lambda l: order.get(l[0], 9)):
        out.alpha_composite(img.convert("RGBA"))
    return out


# ---------------------------------------------------------------------------------------------- the check
def check_composition(ground: Image.Image, layers: list, text_cap: int | None = None, limits: dict | None = None) -> dict:
    """Returns {"errors": [...], "warnings": [...], "metrics": {...}}. See the module docstring for the inputs."""
    lim = dict(LIMITS, **(limits or {}))
    W, H = ground.size
    for _r, name, img in layers:
        if img.size != (W, H):
            raise ValueError(f"layer {name} is {img.size}, the ground is {(W, H)}: pass every layer at native size")
    errors, warnings, m = [], [], {"screen": [W, H]}

    def judge(value, warn, err, low_is_bad, msg):
        bad_err = value < err if low_is_bad else value > err
        bad_warn = value < warn if low_is_bad else value > warn
        if bad_err:
            errors.append(msg)
        elif bad_warn:
            warnings.append(msg)

    ground = ground.convert("RGBA")
    decals = [img for r, _n, img in layers if r == "decal"]
    backdrop = ground.copy()
    for d in decals:
        backdrop.alpha_composite(d.convert("RGBA"))
    bpx = backdrop.load()
    gpx = ground.load()

    hud_pts: set = set()
    for r, _n, img in layers:
        if r in ("hud", "text"):
            hud_pts |= _opaque(img.convert("RGBA"))

    # ---- actors: size and edge contrast
    actor_pts_all: set = set()
    player_h = None
    edge_dls: list[float] = []
    inner_noise: list[float] = []
    for role, name, img in layers:
        if role not in ACTORS:
            continue
        img = img.convert("RGBA")
        pts = _opaque(img)
        if not pts:
            errors.append(f"{name}: layer is empty")
            continue
        actor_pts_all |= pts
        x0, y0, x1, y1 = _bbox(pts)
        hgt = y1 - y0 + 1
        ratio = hgt / H
        m[f"{name}.height_px"] = hgt
        m[f"{name}.height_ratio"] = round(ratio, 4)
        if role == "player":
            player_h = hgt if player_h is None else max(player_h, hgt)
        if role in ("player", "threat"):
            judge(ratio, lim["actor_min_warn"], lim["actor_min_err"], True,
                  f"{name}: {hgt} px is {ratio:.1%} of a {H} px screen (min {lim['actor_min_warn']:.1%}); "
                  f"lower the native height to <= {hgt * 16} px or draw the actor bigger, never magnify")
        ipx = img.load()
        dls = [abs(lightness(ipx[a][:3]) - lightness(bpx[b][:3])) for a, b in _edge_pairs(pts, W, H)]
        share = sum(d >= lim["edge_dl"] for d in dls) / len(dls) if dls else 0.0
        edge_dls += dls
        m[f"{name}.edge_share"] = round(share, 3)
        m[f"{name}.edge_median_dL"] = round(_median(dls), 1)
        judge(share, lim["edge_share_warn"], lim["edge_share_err"], True,
              f"{name}: only {share:.0%} of its outline differs from the floor by >= {lim['edge_dl']:.0f} L* "
              f"(min {lim['edge_share_warn']:.0%}); move the floor or the outline apart in lightness")
        inner_noise.append(_noise(img, pts, lim["noise_dl"]))

    # ---- ground noise (where it is seen: not under actors or HUD)
    gnoise = _noise(ground, None, lim["noise_dl"], skip=actor_pts_all | hud_pts)
    m["ground.noise"] = round(gnoise, 3)
    judge(gnoise, lim["ground_noise_warn"], lim["ground_noise_err"], False,
          f"ground: {gnoise:.0%} of neighbouring pixels jump >= {lim['noise_dl']:.0f} L* (max {lim['ground_noise_warn']:.0%}); "
          f"calm the floor: fewer specks, closer ramp steps, detail in rare tiles")
    if inner_noise:
        an = sum(inner_noise) / len(inner_noise)
        m["actors.inner_noise"] = round(an, 3)
        if an > 0 and gnoise / an > lim["ground_vs_actor_warn"]:
            warnings.append(f"ground is {gnoise / an:.2f}x as busy as the actors (max {lim['ground_vs_actor_warn']}): "
                            f"the floor competes with them")

    # ---- HUD
    hud_area = len(hud_pts) / (W * H)
    m["hud.area"] = round(hud_area, 3)
    judge(hud_area, lim["hud_area_warn"], lim["hud_area_err"], False,
          f"HUD covers {hud_area:.0%} of the screen (max {lim['hud_area_warn']:.0%}); thin bars at the edges, icons over panels")
    cx0, cy0, cx1, cy1 = W // 4, H // 4, W - W // 4, H - H // 4
    center = sum(1 for (x, y) in hud_pts if cx0 <= x < cx1 and cy0 <= y < cy1) / ((cx1 - cx0) * (cy1 - cy0))
    m["hud.center"] = round(center, 3)
    if center > lim["hud_center_warn"]:
        warnings.append(f"HUD covers {center:.0%} of the central area (max {lim['hud_center_warn']:.0%}): keep the middle free")

    # ---- effects at their peak
    for role, name, img in layers:
        if role != "vfx":
            continue
        img = img.convert("RGBA")
        pts = _opaque(img)
        if not pts:
            errors.append(f"{name}: effect layer is empty")
            continue
        x0, y0, x1, y1 = _bbox(pts)
        hgt = max(y1 - y0 + 1, x1 - x0 + 1)
        if player_h:
            rel = hgt / player_h
            m[f"{name}.size_vs_player"] = round(rel, 2)
            if rel < lim["vfx_size_warn"]:
                warnings.append(f"{name}: {hgt} px at its peak is {rel:.0%} of the player (min {lim['vfx_size_warn']:.0%})")
        ipx = img.load()
        under = composite(ground, [l for l in layers if l[0] in ("decal",) + ACTORS]).load()
        share = sum(abs(lightness(ipx[p][:3]) - lightness(under[p][:3])) >= lim["edge_dl"] for p in pts) / len(pts)
        m[f"{name}.contrast_share"] = round(share, 3)
        judge(share, lim["vfx_share_warn"], lim["vfx_share_err"], True,
              f"{name}: only {share:.0%} of its pixels differ from what is under them by >= {lim['edge_dl']:.0f} L* "
              f"(min {lim['vfx_share_warn']:.0%}); give it a dark rim or a darker/lighter step against this floor")

    # ---- decals
    play_area = W * H - len(hud_pts)
    dpts: set = set()
    ddl: list[float] = []
    for img in decals:
        img = img.convert("RGBA")
        pts = _opaque(img)
        dpts |= pts
        ipx = img.load()
        ddl += [abs(lightness(ipx[p][:3]) - lightness(gpx[p][:3])) for p in pts]
    if decals:
        area = len(dpts) / play_area if play_area else 0.0
        m["decal.area"] = round(area, 3)
        judge(area, lim["decal_area_warn"], lim["decal_area_err"], False,
              f"floor marks cover {area:.0%} of the play area (max {lim['decal_area_warn']:.0%}); cap their number and fade "
              f"the oldest with a thinning checkerboard")
        if edge_dls and ddl:
            rel = _median(ddl) / max(_median(edge_dls), 1e-6)
            m["decal.vs_actor"] = round(rel, 2)
            if rel > lim["decal_vs_actor_warn"]:
                warnings.append(f"floor marks contrast {rel:.0%} as much as the actors' outlines (max {lim['decal_vs_actor_warn']:.0%}): "
                                f"they read as objects; use the floor's own darker ramp step")

    # ---- text
    texts = [img for r, _n, img in layers if r == "text"]
    if texts:
        if text_cap is None:
            warnings.append("text layer given without text_cap: the cap height was not checked")
        else:
            m["text.cap_px"] = text_cap
            judge(text_cap, lim["text_cap_warn"], lim["text_cap_err"], True,
                  f"text capitals are {text_cap} native px (min {lim['text_cap_warn']}); a 5x7 glyph is the smallest that "
                  f"keeps every letter distinct")
        below = composite(ground, [l for l in layers if l[0] != "text"]).load()
        ratios = []
        for img in texts:
            img = img.convert("RGBA")
            pts = _opaque(img)
            ipx = img.load()
            for a, b in _edge_pairs(pts, W, H):
                ratios.append(wcag_ratio(ipx[a][:3], below[b][:3]))
        if ratios:
            r = _median(ratios)
            m["text.contrast_ratio"] = round(r, 2)
            judge(r, lim["text_ratio_warn"], lim["text_ratio_err"], True,
                  f"text contrast {r:.1f}:1 against what is behind it (min {lim['text_ratio_warn']}:1); add a 1 px dark "
                  f"outline or a panel behind it")

    m["advice.max_native_height"] = player_h * 16 if player_h else None
    return {"errors": errors, "warnings": warnings, "metrics": m}


def print_composition(rep: dict, title: str = "composition") -> None:
    print(f"== {title}")
    for k, v in rep["metrics"].items():
        print(f"   {k}: {v}")
    for w in rep["warnings"]:
        print("   WARN  " + w)
    for e in rep["errors"]:
        print("   ERROR " + e)
    print(f"   -> {len(rep['errors'])} errors, {len(rep['warnings'])} warnings")
