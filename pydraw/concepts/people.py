"""People and the things people carry or play with (GenEval classes): person, bags, umbrella, tie, sports gear.
Every object is drawn standing/propped so its silhouette reads at 15-60 px in pixel art."""
from ..kit import *
from ..colorcheck import name_of

# rule: people vary deterministically from inst.rng: diverse skin tones, natural hair, everyday clothes
SKINS = [(255, 219, 186), (241, 194, 160), (224, 172, 128), (198, 140, 98), (160, 105, 72), (118, 76, 52), (88, 58, 42)]
HAIRS = [(40, 30, 26), (62, 42, 30), (105, 70, 40), (150, 100, 55), (215, 175, 100), (165, 70, 35), (30, 26, 28)]
SHIRTS = [(205, 60, 55), (60, 110, 200), (60, 150, 90), (240, 190, 60), (235, 235, 230), (150, 80, 170),
          (245, 140, 60), (40, 150, 160), (225, 120, 150)]
PANTS = [(55, 80, 135), (45, 60, 100), (40, 40, 46), (185, 160, 120), (110, 110, 118), (75, 65, 55)]
SHOES = [(40, 34, 32), (235, 235, 235), (120, 70, 40), (50, 50, 60)]


# rule: outfits that are not a full role (wave 9 attrs): karate gi, student, sailor, racer...
OUTFIT_ROLES = {
    "karate": dict(top=(242, 242, 238), bottom=(242, 242, 238), sleeves=True, belt=True, shoes=(225, 190, 160), main="top"),
    "sailor": dict(top=(242, 242, 238), bottom=(242, 242, 238), sleeves=True, neck="scarf_red", main="top"),
    "racer": dict(top=(210, 35, 40), bottom=(210, 35, 40), sleeves=True, boots=True, shoes=(34, 32, 38), main="top"),
    "astronaut": dict(top=(240, 240, 240), bottom=(240, 240, 240), sleeves=True, boots=True, shoes=(200, 200, 205), main="top"),
    "santa": dict(top=(200, 30, 35), bottom=(200, 30, 35), sleeves=True, belt=True, boots=True, shoes=(34, 32, 38),
                  face="beard_long", main="top"),
    "vampire": dict(top=(34, 32, 38), bottom=(34, 32, 38), sleeves=True, cape=(150, 20, 30), main="top"),
}
SKIN_TONES = {"dark": [(118, 76, 52), (88, 58, 42)], "brown": [(198, 140, 98), (160, 105, 72)],
              "light": [(255, 219, 186), (241, 194, 160)]}



# (night characters 3, body) words that throw the arms up in joy (plain "happy" / "smiling" keep the relaxed stance)
JOY_WORDS = {"excited", "joyful", "delighted", "cheering", "celebrating", "ecstatic", "overjoyed", "thrilled", "elated",
             "triumphant", "jubilant", "victorious", "cheers", "celebrates"}


def _night_on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def _reach(sho, tgt, l1, l2):
    """(upper, fore) bone angles (0 = down, +pi/2 = +x) so a two-bone arm from sho ends at tgt (or points at it)"""
    dx, dy = tgt[0] - sho[0], tgt[1] - sho[1]
    d = math.hypot(dx, dy) or 1e-6
    base = math.atan2(dx, dy)
    if d >= l1 + l2 * .98:
        return base, base
    c1 = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    t1 = math.acos(c1)
    sg = 1 if dx >= 0 else -1
    a1 = base - sg * t1          # the elbow drops (toward "down" = 0)
    ex, ey = sho[0] + math.sin(a1) * l1, sho[1] + math.cos(a1) * l1
    return a1, math.atan2(tgt[0] - ex, tgt[1] - ey)


def _cape2():
    """night knob: PYDRAW_EXP cape2=0 restores the old cape rules"""
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("cape2", "1") != "0"

def _named(col):
    """Colour name from the parser -> rgb (None stays None)."""
    if not col:
        return None
    from ..understanding import COLORS as _C
    return _C.get(col)


# (wave 14 figures2, pparts) material parts of a person: the pixel finish bands each with its own ramp; >= 100 = marks
PARTS = dict(hair=1, top=2, bottom=3, shoes=4, metal=5, tabard=6, cape=7, coat=8, prop=9, hat=11, vest=12, skin=14, arm=15,
             face=100, mark=101)


def _pp(cv, name):
    if _night_on("pparts"):
        cv.set_part(PARTS.get(name) if name else None)


class _Steel:
    """(wave 14 figures2, psteel) polished plate armour painted the way illustrators paint steel: not a grey fill but a
    mirror of its surroundings with a hard value plan - a near-white specular, a lit plane that takes the sky colour,
    a dark core band (the reflected dark of the horizon / the viewer), and reflected ground light on the shadow-side
    edge. Metal-coloured bases go through this; everything else (tabard, plume, cross) uses the scene light."""

    def __init__(self, L, metal, sky, ground):
        self.L, self.metal, self.sky, self.ground = L, metal, sky, ground
        self.d = L.d
        s_ = sum(metal) or 1
        self.chroma = tuple(c / s_ for c in metal)
        self.mlum = .3 * metal[0] + .59 * metal[1] + .11 * metal[2]

    def __getattr__(self, k):
        return getattr(self.L, k)

    def _metallic(self, base):
        s_ = sum(base) or 1
        return sum(abs(b / s_ - c) for b, c in zip(base, self.chroma)) < .05

    def shade(self, base, nx, ny, nz):
        if not self._metallic(base):
            return self.L.shade(base, nx, ny, nz)
        n_ = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        nx, ny, nz = nx / n_, ny / n_, nz / n_
        d = self.L.d
        t = nx * d[0] + ny * d[1] + nz * d[2]
        rx_, ry_, rz_ = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1
        spec = rx_ * d[0] + ry_ * d[1] + rz_ * d[2]
        k = (.3 * base[0] + .59 * base[1] + .11 * base[2]) / max(1.0, self.mlum)
        m = self.metal
        if spec > .9 and t > .3:
            c = mix(m, (255, 255, 255), .82)                       # the specular: one hard near-white mark
        elif t > .62:
            c = mix(scale(m, 1.18), self.sky, .38)                 # lit plane mirrors the sky
        elif t > .3:
            c = mix(m, self.sky, .16)
        elif nz < .5:
            c = mix(scale(m, .62), self.ground, .4)                # reflected ground light on the shadow-side edge
        else:
            c = mix(scale(m, .4), self.sky, .12)                   # the dark core band
        if ny < -.55 and spec <= .9:
            c = mix(c, self.sky, .25)                              # up-facing plates catch the sky
        return clamp(tuple(v * min(1.15, k) for v in c))


def _knight_kit(cv, L, R, kx, ky, rx, ry, f, h, y, metal, tabard, hand, ar, torso_x, sh_y, hip_y, big, sword=True):
    """(wave 14 figures2, pknight2) the knight's head, sword and shield drawn as an armourer's shapes, not boxes:
    a barrel great helm (cylinder lit as steel, domed crown, brow band, narrow eye slits either side of a centre ridge,
    breaths on the face side), an arming sword (two-bevel blade - one lit, one dark - with a fuller, crossguard, leather
    grip, pommel) and a curved heater shield (steel rim, heraldic field shaded across its curve, the cross as a mark)."""
    hw, hh = rx * 1.08, ry * 1.12
    D = (20, 20, 26)
    plume = tabard if tabard else (200, 40, 40)
    # crest / plume first (behind the crown): a swept tuft trailing back
    _pp(cv, "tabard")
    if hh >= 4:
        _taper(cv, L, kx + f * hw * .15, ky - hh * 1.15, kx - f * hw * 1.4, ky - hh * .45, hw * .45, hw * .16, plume)
        lit_ellipse(cv, L, kx + f * hw * .1, ky - hh * 1.18, hw * .42, hh * .26, plume)
    else:
        lit_ellipse(cv, L, kx - f * hw * .25, ky - hh * 1.2, hw * .5, hh * .42, plume)
    _pp(cv, "metal")
    top, bot = ky - hh * .78, ky + hh * 1.02
    pts = []
    for k in range(13):   # domed crown, from the back temple over the top to the front temple
        a = math.pi + math.pi * k / 12
        pts.append((kx + math.cos(a) * hw * .98, top + math.sin(a) * hh * .32))
    pts += [(kx + hw, top + hh * .05), (kx + hw * 1.0, bot - hh * .1), (kx + hw * 1.06, bot), (kx - hw * 1.06, bot),
            (kx - hw * 1.0, bot - hh * .1), (kx - hw, top + hh * .05)]
    ridge = kx + f * hw * .32                  # 3/4 view: the front ridge sits toward the facing side

    def helm(px, py):
        u = (px - kx) / hw
        u = -1 if u < -1 else 1 if u > 1 else u
        nz = math.sqrt(max(0.0, 1 - u * u))
        ny = -.75 if py < top else -.1
        if py >= top and (px - ridge) * f > 0:
            u, nz = u * .6 + f * .35, nz * .9     # the face plate beyond the ridge is a flatter plane turned forward
        return L.shade(metal, u, ny, nz)
    cv.poly(pts, helm)
    if hh >= 4:
        # brow band riveted round the helm, a dark slit under it either side of the ridge, the ridge itself lit
        by = ky - hh * .32
        cv.capsule(kx - hw * .98, by, kx + hw * .98, by, max(.5, hh * .07), L.shade(metal, 0, -.6, .8))
        sy_ = by + hh * .17
        _pp(cv, "face")
        cv.capsule(kx - f * hw * .55, sy_, ridge - f * hw * .08, sy_, max(.5, hh * .055), D)
        cv.capsule(ridge + f * hw * .08, sy_, kx + f * hw * .95, sy_, max(.5, hh * .055), D)
        if hh >= 7:
            cv.capsule(ridge, top + hh * .05, ridge, bot - hh * .05, max(.45, hh * .03), mix(metal, (255, 255, 255), .55))
        for k in range(3 if hh >= 7 else 2):   # breaths on the face plate
            for j in range(2):
                cv.ellipse(ridge + f * hw * (.2 + k * .17), ky + hh * (.25 + j * .2), max(.45, hh * .035), max(.45, hh * .035), D)
        _pp(cv, "metal")
        cv.capsule(kx - hw * 1.02, bot - hh * .04, kx + hw * 1.02, bot - hh * .04, max(.5, hh * .06), L.shade(metal, 0, .5, .7))
    else:
        _pp(cv, "face")
        cv.capsule(kx - hw * .6 + f * hw * .2, ky - hh * .1, kx + f * hw * .95, ky - hh * .1, max(.6, hh * .1), D)
    # arming sword (a held prompt object - "holding a spear" - replaces it; the gauntlet still closes on the grip)
    hx, hy = hand
    if not sword:
        _pp(cv, "metal")
        lit_ellipse(cv, L, hx, hy, ar * 1.05, ar * 1.12, scale(metal, .8))
        hx = None
    if hx is None:
        pass
    else:
        _knight_sword(cv, L, hx, hy, f, h, ar, metal)
    _knight_shield(cv, L, R, f, h, metal, plume, torso_x, sh_y)


def _knight_sword(cv, L, hx, hy, f, h, ar, metal):
    tip = (hx + f * h * .14, hy - h * .42)
    ln = math.hypot(tip[0] - hx, tip[1] - hy) or 1
    ux, uy = (tip[0] - hx) / ln, (tip[1] - hy) / ln
    px_, py_ = -uy, ux
    bw = max(.8, h * .017)
    g0 = (hx + ux * ar * 1.0, hy + uy * ar * 1.0)                    # guard just above the fist
    _pp(cv, "prop")
    tipc = (tip[0], tip[1])
    for side, lit in ((1, None), (-1, None)):
        half = [g0, (g0[0] + side * px_ * bw, g0[1] + side * py_ * bw),
                (tipc[0] - ux * bw * 3 + side * px_ * bw * .8, tipc[1] - uy * bw * 3 + side * py_ * bw * .8), tipc]
        nn = side * (px_ * L.d[0] + py_ * L.d[1])
        # a blade is a mirror: the bevel facing the key is near white, the other the sky's mid tone
        c = mix((222, 226, 234), (255, 255, 255), .5) if nn > 0 else mix(scale(metal, .8), getattr(L, "sky", metal), .3)
        cv.poly(half, c)
    if h > 60:   # the fuller: a darker groove down the first two thirds of the blade
        cv.capsule(g0[0] + ux * bw * 2, g0[1] + uy * bw * 2, g0[0] + ux * ln * .6, g0[1] + uy * ln * .6, max(.45, bw * .22),
                   scale(metal, .55))
    gl = max(1.5, h * .05)
    gc = (200, 160, 60)
    cv.capsule(g0[0] - px_ * gl, g0[1] - py_ * gl, g0[0] + px_ * gl, g0[1] + py_ * gl, max(.6, h * .011), gc)
    pm = (hx - ux * ar * 1.25, hy - uy * ar * 1.25)
    cv.capsule(g0[0], g0[1], pm[0], pm[1], max(.6, h * .01), (80, 50, 32))
    lit_ellipse(cv, L, pm[0], pm[1], max(.7, h * .014), max(.7, h * .014), gc)
    _pp(cv, "metal")
    lit_ellipse(cv, L, hx, hy, ar * 1.05, ar * 1.12, scale(metal, .8))   # gauntlet round the grip
    if h > 70:
        cv.capsule(hx - px_ * ar * .7, hy - py_ * ar * .7 + ar * .3, hx + px_ * ar * .7, hy + py_ * ar * .7 + ar * .3,
                   max(.45, ar * .12), scale(metal, .45))    # finger plates


def _knight_shield(cv, L, R, f, h, metal, plume, torso_x, sh_y):
    if R.get("shield"):
        # heater shield on the far arm, turned a little away (narrower), curved: lit edge, darker far edge, steel rim
        sx, sy = torso_x - f * h * .135, sh_y + h * .23
        sw_, sh_ = h * .085, h * .13
        outline = [(sx - sw_, sy - sh_ * .95), (sx + sw_, sy - sh_ * .95)]
        for k in range(1, 9):
            t = k / 8
            outline.append((sx + sw_ * (1 - t ** 1.6), sy - sh_ * .95 + sh_ * 2.05 * t))
        for k in range(1, 8):
            t = 1 - k / 8
            outline.append((sx - sw_ * (1 - t ** 1.6), sy - sh_ * .95 + sh_ * 2.05 * t))
        _pp(cv, "metal")
        cv.poly(outline, lambda px, py: L.shade(metal, (px - sx) / sw_ * .8, -.1, .6))
        inner = [(sx + (qx - sx) * .84, sy + (qy - sy) * .86 - sh_ * .02) for qx, qy in outline]
        _pp(cv, "tabard")
        cv.poly(inner, lambda px, py: L.shade(plume, (px - sx) / sw_ * .75, -.1, math.sqrt(max(.05, 1 - ((px - sx) / sw_) ** 2 * .5))))
        _pp(cv, "mark")
        cr = max(.6, h * .013)
        cv.capsule(sx, sy - sh_ * .78, sx, sy + sh_ * .85, cr, (240, 230, 200))
        cv.capsule(sx - sw_ * .7, sy - sh_ * .35, sx + sw_ * .7, sy - sh_ * .35, cr, (240, 230, 200))


def _warm_shadow(skin, k=1.0):
    """skin in shadow stays skin: darker and redder (blood under the skin), never grey / sky-violet"""
    return (skin[0] * .8 * k, skin[1] * .64 * k, skin[2] * .6 * k)


class _WarmShade:
    """(wave 14 figures2, pneck) the neck sits in the head's shadow: a warm shadow tone of the skin with only a thin
    lit edge on the key side (it was shaded like any tube and came out grey-mauve under the palette snap)"""

    def __init__(self, L, skin):
        self.L, self.ws, self.skin = L, _warm_shadow(skin), skin

    def __getattr__(self, k):
        return getattr(self.L, k)

    def shade(self, base, nx, ny, nz):
        t = nx * self.L.d[0] + ny * self.L.d[1] + nz * self.L.d[2]
        return self.ws if t < .55 else mix(self.ws, self.skin, .45)


def _gest_on():
    from ..rig import knob
    return knob("ggest", "0")   # wave 16 (glyphs): gesture hands in the old drawer; default off until critic8 agrees


def _build_hand(cv, L, wri, ang, ar, col, side, front, gesture=None):
    """(wave 14 figures2, phand) a hand built like an illustrator's construction: a palm block hanging from the wrist,
    one finger mass beyond it (slightly curled), a thumb on the front edge, and a darker knuckle / finger-split line
    once the hand is big enough. Was a ball (reads as a fist or a stump at hero size)."""
    dx, dy = math.sin(ang), math.cos(ang)           # along the forearm, out of the wrist
    px, py = dy, -dx                                # across the hand
    def at(u, v):
        return wri[0] + dx * u + px * v, wri[1] + dy * u + py * v
    rot = math.atan2(dy, dx)
    pc = at(ar * .62, 0)
    lit_ellipse(cv, L, pc[0], pc[1], ar * .78, ar * .74, col, rot=rot)                      # palm
    fa, fb = at(ar * .95, -side * ar * .05), at(ar * 1.55, -side * ar * .18)              # fingers curl in a little
    if gesture == "point":
        # wave 16 (glyphs; figures.md 20 + hands_faces_pixel.md 6, Proko's mitten method): a pointing hand = the three
        # grouped fingers curled into the palm (a short mitten) and the index finger drawn on its own, straight out,
        # on the thumb side - a separated finger is the only one drawn separately
        fc_ = at(ar * 1.05, -side * ar * .12)
        lit_ellipse(cv, L, fc_[0], fc_[1], ar * .62, ar * .55, col, rot=rot)
        ia, ib = at(ar * .9, side * ar * .22), at(ar * 2.25, side * ar * .2)
        cv.capsule(ia[0], ia[1], ib[0], ib[1], max(.55, ar * .24), col)
    else:
        lit_capsule(cv, L, fa[0], fa[1], fb[0], fb[1], ar * .52, col)
    ta, tb = at(ar * .35, side * ar * .62), at(ar * 1.0, side * ar * .7)                  # thumb on the front edge
    lit_capsule(cv, L, ta[0], ta[1], tb[0], tb[1], max(.5, ar * .26), col)
    if ar >= 3.2:
        dk = scale(col, .74)
        k0, k1 = at(ar * .98, -ar * .45), at(ar * .98, ar * .35)
        cv.capsule(k0[0], k0[1], k1[0], k1[1], max(.45, ar * .07), dk, alpha=.7)          # knuckle line
        t0, t1 = at(ar * .45, side * ar * .38), at(ar * .9, side * ar * .45)
        cv.capsule(t0[0], t0[1], t1[0], t1[1], max(.45, ar * .07), dk, alpha=.7)          # thumb split
    if ar >= 4.5 and gesture != "point":
        for v_ in (-.18, .12):
            a_, b_ = at(ar * 1.25, v_ * ar - side * ar * .1), at(ar * 1.62, v_ * ar - side * ar * .2)
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.45, ar * .05), scale(col, .78), alpha=.6)


def _env(cv, ctx, x, y, w):
    """(psteel) the colours a polished surface at x would mirror: the sky / wall above and the ground at its feet"""
    def avg(row, xs):
        row = max(0, min(cv.h - 1, int(row)))
        ps = [cv.px[row][max(0, min(cv.w - 1, int(xx)))] for xx in xs]
        return tuple(sum(p[i] for p in ps) / len(ps) for i in range(3))
    xs = [x + w * k for k in (-1.2, -.6, .6, 1.2)]
    y0 = getattr(ctx, "y0", cv.h * .5) or cv.h * .5
    return avg(max(1, y0 * .4), xs), avg(min(cv.h - 2, y + 2), xs)


def _ground_shadow(cv, x, y, rx, ry):
    cv.ellipse(x, y, rx, ry, (0, 0, 0), alpha=.18)


# ---------------------------------------------------------------- person: roles and ages
# rule: inst.word picks a ROLE (costume = a few huge colour masses + one signature hat/prop) and an AGE.
# Each role names the part that carries the prompt colour ("main"), so "a red wizard" gets a red robe.
WHITE = (242, 242, 238)
GOLD = (236, 190, 52)
BLACK = (34, 32, 38)
NAVY = (32, 48, 96)
GREY_HAIR = (205, 205, 210)
METAL = (165, 170, 180)

ROLES = {
    "chef": dict(top=WHITE, bottom=(45, 45, 50), sleeves=True, hat="chef", neck="scarf_red", buttons=True, main="top"),
    "doctor": dict(top=(110, 160, 210), bottom=(50, 60, 85), coat=WHITE, sleeves=True, neck="stethoscope", main="coat"),
    "nurse": dict(top=(120, 200, 205), bottom=(120, 200, 205), sleeves=False, hat="nurse", neck="stethoscope",
                  shoes=WHITE, main="top", gender="f_lean"),
    "firefighter": dict(top=(225, 180, 40), bottom=(225, 180, 40), sleeves=True, hat="fire", stripes="reflect",
                        shoes=BLACK, boots=True, main="top", gender="m_lean"),
    "police": dict(top=(45, 70, 140), bottom=NAVY, sleeves=True, hat="police", badge=True, belt=True,
                   shoes=BLACK, main="top"),
    "soldier": dict(top=(100, 112, 62), bottom=(100, 112, 62), sleeves=True, hat="army", camo=True, belt=True,
                    shoes=(60, 45, 35), boots=True, backpack=(85, 90, 55), main="top", gender="m_lean"),
    "king": dict(top=(150, 30, 45), bottom=(150, 30, 45), sleeves=True, hat="crown", cape=(170, 25, 40),
                 dress="robe", face="beard", hand="sceptre", main="cape", gender="m", hair_col="greyish"),
    "queen": dict(top=(120, 50, 150), sleeves=True, hat="crown", cape=(170, 25, 40), dress="gown",
                  main="dress", gender="f", hand="sceptre"),
    "princess": dict(top=(242, 140, 190), sleeves=False, hat="tiara", dress="gown", main="dress", gender="f",
                     hair="long", puff=True),
    "prince": dict(top=(50, 90, 175), bottom=WHITE, sleeves=True, hat="crown_small", cape=(170, 25, 40), belt=True,
                   boots=True, shoes=(70, 45, 30), main="top", gender="m", hand="sword"),
    "knight": dict(top=METAL, bottom=METAL, sleeves=True, hat="helm", armour=True, tabard=(40, 80, 170),
                   shoes=METAL, hand="sword", shield=True, main="tabard", gender="m"),
    "wizard": dict(top=(50, 70, 160), sleeves=True, hat="wizard", dress="robe", face="beard_long",
                   hand="staff", main="top", gender="m", hair="long", hair_col=GREY_HAIR),
    "witch": dict(top=(40, 34, 48), sleeves=True, hat="witch", dress="robe", hand="broom", main="top",
                  gender="f", hair="long"),
    "pirate": dict(top=(240, 240, 235), bottom=(40, 40, 46), sleeves=True, stripes="pirate", hat="tricorn",
                   face="eyepatch", belt=True, boots=True, shoes=BLACK, hand="cutlass", main="stripe", gender="m"),
    "cowboy": dict(top=(180, 50, 45), bottom=(55, 85, 140), sleeves=True, hat="cowboy", neck="bandana",
                   vest=(120, 80, 45), boots=True, shoes=(110, 65, 35), belt=True, main="top", gender="m"),
    "cowgirl": dict(top=(180, 50, 45), bottom=(55, 85, 140), sleeves=True, hat="cowboy", neck="bandana",
                    vest=(120, 80, 45), boots=True, shoes=(110, 65, 35), belt=True, main="top", gender="f"),
    "ninja": dict(top=BLACK, bottom=BLACK, sleeves=True, hat="ninja", shoes=BLACK, belt="red", main="top",
                  hand="ninja_sword", gender="m"),
    # night characters 2 (critic C21): samurai = dark red lamellar armour laced in rows, dark wide hakama, a topknot,
    # a katana in the hand (it was a generic person in a coat)
    "samurai": dict(top=(150, 36, 42), bottom=(42, 42, 58), sleeves=True, stripes="lamellar", belt=True, hair="bun",
                    hair_col=BLACK, shoes=(60, 45, 35), hand="ninja_sword", main="top", gender="m"),
    "clown": dict(top=(240, 200, 40), bottom=(40, 120, 210), sleeves=True, hat="clown", face="clown", dots=True,
                  shoes=(220, 40, 40), big_shoes=True, neck="ruff", main="top"),
    "farmer": dict(top=(200, 55, 50), bottom=(60, 95, 160), sleeves=False, hat="straw", overalls=True, plaid=True,
                   boots=True, shoes=(80, 55, 35), hand="pitchfork", main="bottom"),
    "scientist": dict(top=(120, 170, 120), bottom=(55, 55, 65), coat=WHITE, sleeves=True, face="goggles",
                      hand="flask", main="coat"),
    "business": dict(top=(45, 50, 65), bottom=(45, 50, 65), sleeves=True, neck="tie", suit=True, shoes=BLACK,
                     hand="briefcase", main="top"),
    "student": dict(sleeves=None, backpack=True),
    "athlete": dict(top=(215, 50, 50), bottom=(30, 40, 90), sleeves=False, shorts=True, hat="headband",
                    shoes=WHITE, main="top", stripes="jersey"),
    # rule: superheroes = their two-colour suit + cape; the suit carries the prompt colour
    "superman": dict(top=(35, 75, 190), bottom=(35, 75, 190), sleeves=True, cape=(210, 30, 40), belt="red",
                     boots=True, shoes=(210, 30, 40), main="top", gender="m", hair_col=BLACK),
    "spiderman": dict(top=(210, 30, 40), bottom=(35, 70, 180), sleeves=True, boots=True, shoes=(210, 30, 40),
                      main="top", gender="m"),
    "batman": dict(top=(60, 60, 70), bottom=(60, 60, 70), sleeves=True, cape=(28, 28, 34), belt=True,
                   boots=True, shoes=BLACK, main="top", gender="m"),
    "dancer": dict(top=(245, 160, 195), bottom=(250, 205, 215), sleeves=False, dress="tutu", hair="bun",
                   arms="up", shoes=(245, 160, 195), main="top", gender="f"),
}
# rule (night): a generic "superhero" wears the superman suit + flowing cape (it used to be a plain red outfit)
ROLES["superhero"] = {k: v for k, v in ROLES["superman"].items() if k not in ("gender", "hair_col")}

WORD_ROLE = {
    "chef": "chef", "cook": "chef", "baker": "chef",
    "doctor": "doctor", "surgeon": "doctor", "physician": "doctor",
    "nurse": "nurse",
    "firefighter": "firefighter", "fireman": "firefighter", "firewoman": "firefighter",
    "police officer": "police", "policeman": "police", "policewoman": "police", "cop": "police",
    "soldier": "soldier",
    "king": "king", "queen": "queen", "princess": "princess", "prince": "prince",
    "knight": "knight",
    "wizard": "wizard", "sorcerer": "wizard", "mage": "wizard", "witch": "witch",
    "pirate": "pirate", "cowboy": "cowboy", "cowgirl": "cowgirl", "ninja": "ninja", "samurai": "samurai", "ronin": "samurai", "clown": "clown",
    "farmer": "farmer", "scientist": "scientist", "chemist": "scientist",
    "businessman": "business", "businesswoman": "business", "businessperson": "business",
    "student": "student", "schoolboy": "student", "schoolgirl": "student",
    "athlete": "athlete", "runner": "athlete", "jogger": "athlete", "sprinter": "athlete",
    "dancer": "dancer", "ballerina": "dancer", "ballet dancer": "dancer",
    "politician": "business", "senator": "business", "mayor": "business",
    "superman": "superman", "superhero": "superhero", "superheroine": "superhero", "spiderman": "spiderman", "spider man": "spiderman", "batman": "batman",
}
# word -> (age, gender)
WORD_AGE = {
    "man": ("adult", "m"), "woman": ("adult", "f"), "guy": ("adult", "m"), "lady": ("adult", "f"),
    "gentleman": ("adult", "m"),
    "boy": ("child", "m"), "girl": ("child", "f"), "child": ("child", None), "kid": ("child", None),
    "schoolboy": ("child", "m"), "schoolgirl": ("child", "f"), "teenager": ("teen", None),
    "toddler": ("baby", None), "infant": ("baby", None), "baby": ("baby", None), "baby boy": ("baby", None),
    "baby girl": ("baby", None), "newborn": ("baby", None),
    "old man": ("old", "m"), "old woman": ("old", "f"), "old lady": ("old", "f"), "elderly man": ("old", "m"),
    "elderly woman": ("old", "f"), "grandfather": ("old", "m"), "grandmother": ("old", "f"),
    "grandpa": ("old", "m"), "grandma": ("old", "f"), "granny": ("old", "f"), "grandparent": ("old", None),
    "senior": ("old", None), "elderly person": ("old", None),
    "policeman": ("adult", "m"), "policewoman": ("adult", "f"), "fireman": ("adult", "m"),
    "firewoman": ("adult", "f"), "businessman": ("adult", "m"), "businesswoman": ("adult", "f"),
    "ballerina": ("adult", "f"),
    # rule: family words carry age + gender ("a father and a son" = a man and a boy)
    "father": ("adult", "m"), "dad": ("adult", "m"), "daddy": ("adult", "m"), "husband": ("adult", "m"),
    "mother": ("adult", "f"), "mom": ("adult", "f"), "mum": ("adult", "f"), "wife": ("adult", "f"),
    "son": ("child", "m"), "daughter": ("child", "f"), "grandson": ("child", "m"), "granddaughter": ("child", "f"),
    "politician": ("adult", None), "senator": ("adult", None), "mayor": ("adult", None),
    "superman": ("adult", "m"), "spiderman": ("adult", "m"), "spider man": ("adult", "m"), "batman": ("adult", "m"),
}
_IRREG = {"men": "man", "women": "woman", "children": "child", "people": "person", "ladies": "lady",
          "policemen": "policeman", "policewomen": "policewoman", "firemen": "fireman", "firewomen": "firewoman",
          "businessmen": "businessman", "businesswomen": "businesswoman", "gentlemen": "gentleman",
          "babies": "baby", "grannies": "granny", "witches": "witch", "princesses": "princess"}
# rule: bare "baby" is NOT registered: it is a size word ("baby elephant") and would steal those prompts
if _night_on("props"):
    # night: mail carriers are people in a blue uniform (the word used to be unknown: "a postman" drew nothing);
    # characters._activity_props adds the satchel, cap and letter
    ROLES["postman"] = dict(top=(70, 110, 180), bottom=(40, 50, 85), sleeves=True, main="top")
    WORD_ROLE.update({"postman": "postman", "mailman": "postman", "postwoman": "postman", "mailwoman": "postman",
                      "mail carrier": "postman"})
if _night_on("prole"):
    # wave 13 figures (prole; critic4 C7): a fisherman is a man in waders and a knit cap holding a fishing rod (he was
    # drawn as a random passer-by, often with long hair, and no rod)
    ROLES["fisherman"] = dict(top=(70, 96, 78), bottom=(62, 70, 64), sleeves=True, boots=True, shoes=(52, 60, 54),
                              hand="rod", main="top", hat="beanie")
    WORD_ROLE.update({"fisherman": "fisherman", "fisherwoman": "fisherman", "angler": "fisherman", "fisher": "fisherman"})
    WORD_AGE.update({"fisherman": ("adult", "m"), "fisherwoman": ("adult", "f")})
if _night_on("psailor"):
    # (wave 14 figures2, psailor; critic6 fresh): "an old sailor" was not a person word at all (a giant white blob for
    # the beard, a bin for the pipe) - a sailor = navy pea coat, dark trousers, knit cap, boots
    ROLES["sailor"] = dict(top=(38, 50, 90), bottom=(46, 50, 64), sleeves=True, boots=True, shoes=(40, 36, 38), hat="beanie",
                           main="top", gender="m")
    WORD_ROLE.update({"sailor": "sailor", "seaman": "sailor", "mariner": "sailor", "sea captain": "sailor", "deckhand": "sailor"})
    WORD_AGE.update({"sailor": ("adult", "m"), "seaman": ("adult", "m"), "mariner": ("adult", "m")})
ROLE_SYNONYMS = sorted((set(WORD_ROLE) | set(WORD_AGE)) - {"baby"})


def _singular(word):
    """inst.word may be a plural ("chefs", "old men", "children"); map it back to a known singular."""
    word = (word or "").lower().strip()
    toks = word.split()
    if not toks:
        return ""
    last = toks[-1]
    known = set(WORD_ROLE) | set(WORD_AGE)
    cands = [_IRREG.get(last, last)]
    if last.endswith("ies"):
        cands.append(last[:-3] + "y")
    if last.endswith("es"):
        cands.append(last[:-2])
    if last.endswith("s"):
        cands.append(last[:-1])
    for c in cands:
        w = " ".join(toks[:-1] + [c])
        if w in known:
            return w
    return " ".join(toks[:-1] + [cands[0]])


def _role_age(word):
    w = _singular(word)
    role = WORD_ROLE.get(w)
    if role is None and w not in WORD_AGE and " " in w and _night_on("roleword"):
        # night characters 2 (roleword, critic C27): "sad clown", "brave knight", "tired chef" - an adjective left in
        # the word hid the role; the last word alone still names it
        role = WORD_ROLE.get(w.split()[-1])
    if role == "superhero" and not _cape2():
        role = None
    age, gender = WORD_AGE.get(w, WORD_AGE.get(w.split()[-1], ("adult", None)) if w and _night_on("roleword") else ("adult", None))
    return w, role, age, gender


def _tone(c, k):
    """A darker/lighter tone of colour c that still reads as the same colour name (falls back to c itself)."""
    t = scale(c, k)
    return t if name_of(t) == name_of(c) else c


def _star(cv, cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * .45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    cv.poly(pts, col)


def _draw_hat(cv, L, kind, hx, hy, rx, ry, f, col, rng):
    """hx, hy = head centre; rx, ry = head radii. Hats sit on the crown at top = hy - ry."""
    top = hy - ry
    if kind == "chef":
        # rule: chef's toque = tall white pleated band + a puffed mushroom top, about 1.6 heads tall: the role's signature
        band_b, band_t = top + ry * .35, top - ry * 1.0
        cv.poly([(hx - rx * 1.0, band_b), (hx + rx * 1.0, band_b), (hx + rx * 1.15, band_t), (hx - rx * 1.15, band_t)],
                lambda px, py: L.shade(WHITE, (px - hx) / (rx * 2.2), 0, .95))
        for k in (-1, 0, 1):
            lit_ellipse(cv, L, hx + k * rx * .7, band_t - ry * .35 - (ry * .2 if k == 0 else 0), rx * .8, ry * .7, WHITE)
        cv.capsule(hx - rx, band_b - ry * .05, hx + rx, band_b - ry * .05, max(.5, ry * .12), (205, 205, 205))
    elif kind in ("crown", "crown_small"):
        # rule: crown = gold band with three points and a red jewel; small crown for a prince
        k = 1.0 if kind == "crown" else .75
        bb, bt = top + ry * .3, top - ry * .2 * k
        cv.poly([(hx - rx * .9 * k, bb), (hx + rx * .9 * k, bb), (hx + rx * .95 * k, bt), (hx - rx * .95 * k, bt)],
                L.shade(GOLD, 0, -.2, .95))
        for p in (-1, 0, 1):
            px = hx + p * rx * .7 * k
            cv.poly([(px - rx * .32 * k, bt + 1e-3), (px + rx * .32 * k, bt + 1e-3), (px, bt - ry * .75 * k)],
                    L.shade(GOLD, p * .3, -.4, .9))
            cv.ellipse(px, bt - ry * .75 * k, max(.5, rx * .12), max(.5, rx * .12), GOLD)
        cv.ellipse(hx + f * rx * .1, (bb + bt) / 2, max(.6, rx * .18), max(.6, ry * .15), (220, 30, 50))
    elif kind == "tiara":
        # rule: tiara = gold arc with a tall centre point and two side points, bigger than real so it survives 40 px
        bb = top + ry * .25
        cv.capsule(hx - rx * .85, bb, hx + rx * .85, bb, max(.7, ry * .15), (245, 210, 90))
        cv.poly([(hx - rx * .5, bb), (hx + rx * .5, bb), (hx, bb - ry * .85)], L.shade((250, 215, 90), 0, -.3, .9))
        for s in (-1, 1):
            cv.poly([(hx + s * rx * .85, bb), (hx + s * rx * .35, bb), (hx + s * rx * .6, bb - ry * .5)], (245, 210, 90))
        cv.ellipse(hx, bb - ry * .25, max(.6, rx * .17), max(.6, rx * .17), (230, 70, 140))
    elif kind in ("wizard", "witch"):
        # rule: pointy hat = wide flat brim + a tall cone whose tip flops backwards; 2.5 heads tall
        hc = col if kind == "wizard" else (38, 32, 46)
        by = top + ry * .35
        tip = (hx - f * rx * .9, top - ry * 2.5)
        mid = (hx - f * rx * .1, top - ry * 1.3)
        cv.poly([(hx - rx * 1.0, by), (mid[0] - rx * .45, mid[1]), tip, (mid[0] + rx * .45, mid[1]), (hx + rx * 1.0, by)],
                lambda px, py: L.shade(hc, (px - hx) / (rx * 2.5), -.3, .9))
        cv.ellipse(hx, by, rx * 1.9, ry * .32, L.shade(scale(hc, .85), 0, -.7, .7))
        if kind == "witch":
            cv.poly([(hx - rx * .98, by - ry * .05), (hx + rx * .98, by - ry * .05), (hx + rx * .86, by - ry * .38),
                     (hx - rx * .86, by - ry * .38)], (140, 70, 170))
        else:
            _star(cv, hx + f * rx * .05, top - ry * .8, max(1.0, rx * .38), (250, 225, 80))
    elif kind == "tricorn":
        # rule: pirate tricorn = black hat with both brim ends turned up and gold edging
        pts = [(-1.6, .15), (-1.35, -.75), (-.7, -.45), (0, -1.05), (.7, -.45), (1.35, -.75), (1.6, .15), (0, .42)]
        P = [(hx + px * rx, top + ry * .2 + py * ry) for px, py in pts]
        cv.poly(P, lambda px, py: L.shade(BLACK, (px - hx) / (rx * 3), -.3, .9))
        for a, b in ((P[6], P[7]), (P[7], P[0])):
            cv.capsule(a[0], a[1], b[0], b[1], max(.5, ry * .09), GOLD)
        cv.ellipse(hx, top - ry * .25, max(.7, rx * .26), max(.7, ry * .24), WHITE)   # skull badge (a white dot)
    elif kind == "cowboy":
        # rule: cowboy hat = very wide brim curling up at both ends + creased crown with a dark band
        hc = (125, 80, 42)
        by = top + ry * .3
        cv.poly([(hx - rx * .85, by), (hx - rx * .8, top - ry * .85), (hx - rx * .3, top - ry * 1.0), (hx, top - ry * .78),
                 (hx + rx * .3, top - ry * 1.0), (hx + rx * .8, top - ry * .85), (hx + rx * .85, by)],
                lambda px, py: L.shade(hc, (px - hx) / (rx * 2), -.2, .9))
        cv.poly([(hx - rx * .87, by - ry * .05), (hx + rx * .87, by - ry * .05), (hx + rx * .85, by - ry * .35),
                 (hx - rx * .85, by - ry * .35)], scale(hc, .45))
        cv.ellipse(hx, by + ry * .05, rx * 2.1, ry * .3, L.shade(scale(hc, .9), 0, -.6, .8))
        for s in (-1, 1):
            cv.ellipse(hx + s * rx * 1.95, by - ry * .25, rx * .42, ry * .26, L.shade(hc, s * .5, -.4, .8), rot=-s * .7)
    elif kind == "fire":
        # rule: firefighter helmet = red dome with a long brim flaring down at the back and a gold front shield
        hc = (210, 40, 35)
        # brim all round, long and sloping at the back
        cv.poly([(hx + f * rx * 1.45, top + ry * .75), (hx - f * rx * 2.1, top + ry * 1.05), (hx - f * rx * 2.1, top + ry * 1.35),
                 (hx + f * rx * 1.45, top + ry * .95)], L.shade(scale(hc, .8), 0, -.4, .9))
        cv.ellipse(hx, top + ry * .5, rx * 1.2, ry * 1.05, L.shade(hc, 0, -.5, .85))
        cv.poly([(hx - rx * 1.25, top + ry * .5), (hx + rx * 1.25, top + ry * .5), (hx + rx * 1.25, top + ry * .9),
                 (hx - rx * 1.25, top + ry * .9)], hc)
        cv.capsule(hx - f * rx * .2, top - ry * .5, hx - f * rx * .2, top + ry * .5, max(.5, rx * .14), scale(hc, .7))
        cv.ellipse(hx + f * rx * .6, top + ry * .25, max(.8, rx * .35), max(.9, ry * .4), GOLD)
    elif kind == "police":
        # rule: police peaked cap = flat navy top wider than the head, black visor forward, gold badge
        cv.poly([(hx - rx * .95, top + ry * .5), (hx + rx * .95, top + ry * .5), (hx + rx * 1.25, top - ry * .2),
                 (hx - rx * 1.25, top - ry * .2)], lambda px, py: L.shade(NAVY, (px - hx) / (rx * 2.5), -.3, .9))
        cv.capsule(hx - rx * .95, top + ry * .45, hx + rx * .95, top + ry * .45, max(.6, ry * .14), BLACK)
        cv.poly([(hx + f * rx * .2, top + ry * .4), (hx + f * rx * 1.35, top + ry * .55), (hx + f * rx * .3, top + ry * .7)], BLACK)
        cv.ellipse(hx + f * rx * .25, top + ry * .1, max(.6, rx * .2), max(.6, ry * .2), GOLD)
    elif kind == "army":
        hc = (90, 100, 55)
        cv.ellipse(hx, top + ry * .65, rx * 1.2, ry * 1.0, L.shade(hc, 0, -.5, .85))
        cv.capsule(hx - rx * 1.25, top + ry * .65, hx + rx * 1.25, top + ry * .65, max(.6, ry * .14), scale(hc, .7))
    elif kind == "straw":
        # rule: farmer straw hat = wide pale-yellow brim + low crown + red band
        hc = (232, 200, 115)
        by = top + ry * .35
        cv.ellipse(hx, top - ry * .05, rx * .9, ry * .7, L.shade(hc, 0, -.6, .8))
        cv.capsule(hx - rx * .85, by - ry * .2, hx + rx * .85, by - ry * .2, max(.6, ry * .15), (190, 50, 45))
        cv.ellipse(hx, by, rx * 1.9, ry * .3, L.shade(hc, 0, -.5, .85))
    elif kind == "nurse":
        cv.poly([(hx - rx * .7, top + ry * .2), (hx + rx * .7, top + ry * .2), (hx + rx * .55, top - ry * .45),
                 (hx - rx * .55, top - ry * .45)], WHITE)
        c = max(.6, rx * .14)
        cv.capsule(hx, top - ry * .3, hx, top + ry * .05, c, (215, 35, 40))
        cv.capsule(hx - rx * .17, top - ry * .12, hx + rx * .17, top - ry * .12, c, (215, 35, 40))
    elif kind == "beanie":
        # rule (wave 13 figures, prole): a fisherman's knit watch cap - a snug dome over the crown down to the brows,
        # a folded ribbed cuff, a few knit ribs
        hc = (190, 60, 50) if not col or col[0] < col[2] + 60 else (45, 60, 110)   # red cap, navy over a red top
        cv.poly(_arc(hx, hy - ry * .05, rx * 1.1, ry * 1.08, math.pi, 2 * math.pi, 12) + [(hx + rx * 1.1, hy - ry * .1)],
                lambda px, py: L.shade(hc, (px - hx) / (rx * 1.4), -.5, .85))
        cv.capsule(hx - rx * 1.08, hy - ry * .22, hx + rx * 1.08, hy - ry * .22, max(.7, ry * .2), L.shade(scale(hc, .85), 0, -.2, .9))
        if ry > 7:
            for k in range(-3, 4):
                cv.capsule(hx + k * rx * .28, hy - ry * .35, hx + k * rx * .3, hy - ry * .12, max(.45, ry * .025), scale(hc, .7))
    elif kind == "headband":
        cv.capsule(hx - rx * .95, top + ry * .45, hx + rx * .95, top + ry * .45, max(.6, ry * .15), WHITE)
    elif kind == "clown":
        # rule: clown = big orange-red hair puffs on both sides of a bald crown + tiny party hat
        for s in (-1, 1):
            lit_ellipse(cv, L, hx + s * rx * 1.05, hy - ry * .25, rx * .62, ry * .6, (240, 90, 40))
        cv.poly([(hx - rx * .45, top + ry * .15), (hx + rx * .45, top + ry * .15), (hx + f * rx * .1, top - ry * 1.1)],
                L.shade((60, 170, 90), 0, -.3, .9))
        cv.ellipse(hx + f * rx * .1, top - ry * 1.1, max(.6, rx * .2), max(.6, rx * .2), (240, 220, 60))


def _draw_guitar(cv, L, G, h, f):
    """(wave 13 figures, pguitar) a guitar held across the body: figure-eight body with a dark sound hole and a
    bridge, a long neck with frets up to the headstock."""
    bx, by = G["body"]
    nx, ny = G["neck"]
    c = G["col"]
    ang = math.atan2(ny - by, nx - bx)
    ca, sa = math.cos(ang), math.sin(ang)

    def at(u, v):      # u along the neck axis, v across it
        return bx + u * ca - v * sa, by + u * sa + v * ca
    nk = (95, 62, 38)
    cv.capsule(*at(h * .1, 0), nx, ny, max(.6, h * .013), L.shade(nk, 0, -.3, .9))
    hx_, hy_ = at(math.hypot(nx - bx, ny - by) + h * .025, 0)
    cv.capsule(nx, ny, hx_, hy_, max(.7, h * .017), scale(nk, .7))           # headstock
    rot = ang
    if G.get("kind") == "banjo":
        # a banjo: a round drum head with a dark rim
        cx_, cy_ = at(-h * .02, 0)
        cv.ellipse(cx_, cy_, h * .085, h * .085, (70, 50, 36))
        lit_ellipse(cv, L, cx_, cy_, h * .072, h * .072, (236, 228, 205))
        cv.capsule(*at(-h * .06, -h * .02), *at(-h * .06, h * .02), max(.5, h * .008), (60, 38, 26))
        return
    lit_ellipse(cv, L, *at(-h * .05, 0), h * .095, h * .08, c, rot=rot)      # lower bout
    lit_ellipse(cv, L, *at(h * .055, 0), h * .07, h * .06, c, rot=rot)       # upper bout
    cv.ellipse(*at(h * .04, 0), max(.7, h * .024), max(.7, h * .024), (35, 24, 20))   # sound hole
    cv.capsule(*at(-h * .09, -h * .03), *at(-h * .09, h * .03), max(.5, h * .008), (60, 38, 26))   # bridge


def _draw_hand_item(cv, L, kind, hx, hy, h, f, y, col):
    """Prop held in the near hand (hx, hy). h = figure height px."""
    r = max(.6, h * .012)
    if kind == "sword":
        # rule: sword raised at an angle in front of the body: long silver blade + gold crossguard
        tx, ty = hx + f * h * .12, hy - h * .38
        cv.capsule(hx, hy, tx, ty, max(.7, h * .016), (215, 220, 228))
        cv.capsule(hx - h * .04, hy - h * .015, hx + h * .045, hy - h * .005, max(.7, h * .014), GOLD)
    elif kind == "cutlass":
        pts = [(hx, hy)]
        for k in range(1, 6):
            t = k / 5
            pts.append((hx + f * h * (.06 * t + .08 * t * t), hy - h * .27 * t))
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a[0], a[1], b[0], b[1], max(.7, h * .017), (215, 220, 228))
        cv.capsule(hx - h * .035, hy - h * .01, hx + h * .035, hy - h * .01, max(.6, h * .012), GOLD)
    elif kind == "ninja_sword":
        cv.capsule(hx - f * h * .02, hy + h * .02, hx + f * h * .2, hy - h * .3, max(.6, h * .012), (210, 215, 225))
    elif kind == "staff":
        # rule: wizard staff = tall brown pole beside the body topped by a glowing orb
        sx = hx + f * h * .02
        cv.capsule(sx, y - h * .01, sx, y - h * 1.0, max(.7, h * .014), (120, 80, 45))
        cv.ellipse(sx, y - h * 1.02, h * .05, h * .05, (150, 220, 255), alpha=.35)
        lit_ellipse(cv, L, sx, y - h * 1.02, h * .032, h * .032, (160, 225, 255))
    elif kind == "sceptre":
        cv.capsule(hx, hy + h * .03, hx + f * h * .05, hy - h * .2, max(.6, h * .013), GOLD)
        lit_ellipse(cv, L, hx + f * h * .05, hy - h * .22, h * .025, h * .025, (220, 40, 60))
    elif kind == "broom":
        # rule: broom handle crosses the body diagonally with a straw bristle bundle on the ground
        bx, by = hx - f * h * .1, y - h * .05
        tx, ty = hx + f * h * .12, hy - h * .3
        cv.capsule(bx, by, tx, ty, max(.6, h * .013), (120, 80, 45))
        cv.poly([(bx - f * h * .0, by - h * .07), (bx + f * h * .03, by - h * .05), (bx - f * h * .05, by + h * .04),
                 (bx - f * h * .2, by + h * .02)], L.shade((205, 165, 85), 0, -.2, .95))
        cv.capsule(bx - f * h * .005, by - h * .055, bx + f * h * .025, by - h * .045, max(.6, h * .012), (150, 60, 160))
    elif kind == "cane":
        cv.capsule(hx + f * h * .01, hy, hx + f * h * .05, y, max(.6, h * .012), (110, 70, 40))
        cv.capsule(hx - f * h * .015, hy - h * .01, hx + f * h * .02, hy - h * .015, max(.6, h * .013), (110, 70, 40))
    elif kind == "pitchfork":
        sx = hx + f * h * .02
        cv.capsule(sx, y - h * .01, sx, y - h * .85, max(.6, h * .012), (125, 85, 45))
        for k in (-1, 0, 1):
            cv.capsule(sx + k * h * .025, y - h * .85, sx + k * h * .025, y - h * .96, max(.5, h * .008), (150, 150, 158))
        cv.capsule(sx - h * .026, y - h * .85, sx + h * .026, y - h * .85, max(.5, h * .009), (150, 150, 158))
    elif kind == "flask":
        # rule: scientist holds a glowing green flask (cone + neck) at chest height
        fx, fy = hx + f * h * .03, hy - h * .04
        cv.poly([(fx - h * .035, fy + h * .03), (fx + h * .035, fy + h * .03), (fx + h * .01, fy - h * .03),
                 (fx - h * .01, fy - h * .03)], (110, 225, 110))
        cv.capsule(fx, fy - h * .03, fx, fy - h * .06, max(.6, h * .01), (200, 225, 230))
    elif kind == "knitting":
        # rule (night): knitting = two needles crossing at the hands, a knitted swatch hanging below, a strand of
        # yarn running down to a ball on the ground
        yc = col if col and sum(col) < 600 and col != (240, 240, 235) else (200, 70, 90)
        yc = (205, 75, 95) if sum(yc) < 200 else yc
        cv.poly([(hx - h * .03, hy + h * .005), (hx + h * .03, hy + h * .005), (hx + h * .026, hy + h * .06), (hx - h * .026, hy + h * .06)],
                L.shade(yc, 0, 0, .9))
        for k in range(3):
            cv.capsule(hx - h * .026, hy + h * (.018 + k * .016), hx + h * .026, hy + h * (.018 + k * .016), max(.4, h * .003), scale(yc, .75))
        for s_ in (-1, 1):
            cv.capsule(hx - s_ * h * .045, hy - h * .035, hx + s_ * h * .04, hy + h * .025, max(.45, h * .005), (205, 190, 150))
        bx_, by_ = hx + f * h * .1, y - h * .025
        cv.capsule(hx + f * h * .02, hy + h * .05, bx_, by_ - h * .02, max(.4, h * .003), yc)
        lit_ellipse(cv, L, bx_, by_, h * .028, h * .025, yc)
        cv.capsule(bx_ - h * .02, by_ - h * .008, bx_ + h * .02, by_ + h * .006, max(.4, h * .003), scale(yc, .7))
    elif kind == "bubbles":
        # rule (night): blowing bubbles = a wand ring held at the lips and a drift of see-through bubbles
        wx, wy = hx + f * h * .05, hy - h * .1
        cv.capsule(hx, hy, wx, wy, max(.5, h * .005), (230, 90, 160))
        cv.ellipse(wx, wy - h * .02, h * .022, h * .022, (230, 90, 160))
        import random as _r
        rr = _r.Random(int(hx * 3 + hy))
        for k_ in range(6):
            t_ = (k_ + 1) / 6
            bx_ = wx + f * (h * .1 + t_ * h * .6) + rr.uniform(-h * .04, h * .04)
            by_ = wy - h * .04 - t_ * h * .42 + rr.uniform(-h * .06, h * .06)
            br_ = h * (.035 + .04 * rr.random())
            # thin bright rings (a filled translucent disc posterised into grey lumps), tinted cyan / pink like soap film
            rc_ = (120, 205, 245) if k_ % 2 == 0 else (235, 140, 210)
            _ring = [(bx_ + math.cos(a_) * br_, by_ + math.sin(a_) * br_) for a_ in [i_ * math.pi / 7 for i_ in range(15)]]
            for p0, p1 in zip(_ring, _ring[1:]):
                cv.capsule(p0[0], p0[1], p1[0], p1[1], max(.45, h * .004), rc_)
            cv.ellipse(bx_ - br_ * .4, by_ - br_ * .4, max(.6, br_ * .2), max(.6, br_ * .2), (255, 255, 255))
    elif kind == "lasso":
        # rule (night): a lasso = a rope loop twirled above the head, its line running down to the hand
        lx_, ly_ = hx + f * h * .02, y - h * 1.08
        pts_ = [(lx_ + math.cos(a_) * h * .16, ly_ + math.sin(a_) * h * .05) for a_ in [i_ * math.pi / 8 for i_ in range(17)]]
        for p0, p1 in zip(pts_, pts_[1:]):
            cv.capsule(p0[0], p0[1], p1[0], p1[1], max(.5, h * .006), (200, 170, 110))
        cv.capsule(hx, hy, lx_ + f * h * .12, ly_ + h * .03, max(.5, h * .006), (200, 170, 110))
    elif kind == "pillow":
        # rule (night): a pillow swung overhead + a few feathers drifting around it
        px_, py_ = hx + f * h * .03, hy - h * .06
        lit_ellipse(cv, L, px_, py_, h * .1, h * .065, (246, 244, 240), rot=f * .3)
        cv.capsule(px_ - h * .07, py_ - h * .03, px_ + h * .07, py_ + h * .03, max(.4, h * .004), (215, 210, 205))
        import random as _r
        rr = _r.Random(int(hx * 7 + hy))
        for k_ in range(5):
            fx_, fy_ = px_ + rr.uniform(-h * .25, h * .25), py_ + rr.uniform(-h * .2, h * .15)
            cv.capsule(fx_ - h * .012, fy_, fx_ + h * .012, fy_ - h * .008, max(.5, h * .006), (250, 250, 250))
    elif kind == "jumprope":
        # rule (night): jumping rope = a rope loop from the near hand, swung down under the lifted feet and back up
        ax_, ay_ = hx, hy
        bx_ = hx - f * h * .18
        pts_ = [(ax_ + (bx_ - ax_) * t_, ay_ + math.sin(t_ * math.pi) * (y - ay_ + h * .16)) for t_ in [k_ / 12 for k_ in range(13)]]
        for a_, b_ in zip(pts_, pts_[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .006), (220, 60, 90))
        for e_ in (ax_, bx_):
            cv.capsule(e_, ay_ - h * .015, e_, ay_ + h * .03, max(.6, h * .012), (240, 200, 60))
    elif kind == "paperplane":
        # rule (night): a paper airplane = a small white folded dart held up, about to be thrown
        tx_, ty_ = hx + f * h * .09, hy - h * .05
        cv.poly([(hx - f * h * .02, hy - h * .01), (tx_, ty_), (hx, hy - h * .05)], (248, 248, 244))
        cv.poly([(hx - f * h * .02, hy - h * .01), (tx_, ty_), (hx + f * h * .01, hy + h * .015)], (220, 222, 228))
    elif kind == "rod":
        # rule (night): fishing = a long thin rod angled up and out from the hand, the line dropping from its tip
        tx, ty = hx + f * h * .42, hy - h * .38
        cv.capsule(hx - f * h * .03, hy + h * .03, tx, ty, max(.5, h * .007), (110, 80, 55))
        cv.capsule(hx, hy, hx + f * h * .04, hy - h * .02, max(.6, h * .012), (60, 60, 64))
        lx_, ly_ = tx + f * h * .06, y - h * .02
        cv.capsule(tx, ty, lx_, ly_, max(.4, h * .003), (235, 235, 235))
        cv.ellipse(lx_, ly_ - h * .01, max(.6, h * .012), max(.6, h * .012), (220, 50, 50))
    elif kind == "ladle":
        # rule (night): stirring = a long wooden spoon / ladle reaching down from the hand into the pot
        tx, ty = hx + f * h * .1, hy + h * .14
        cv.capsule(hx - f * h * .02, hy - h * .03, tx, ty, max(.6, h * .009), (150, 105, 60))
        cv.ellipse(tx, ty, h * .02, h * .012, (125, 85, 50))
    elif kind == "letter":
        # rule (night): a letter held up = a white envelope with the flap's V and a red stamp
        ex, ey = hx + f * h * .02, hy - h * .02
        cv.poly([(ex - h * .045, ey - h * .03), (ex + h * .045, ey - h * .03), (ex + h * .045, ey + h * .03), (ex - h * .045, ey + h * .03)],
                (246, 244, 236))
        cv.capsule(ex - h * .042, ey - h * .027, ex, ey + h * .002, max(.4, h * .004), (180, 175, 165))
        cv.capsule(ex, ey + h * .002, ex + h * .042, ey - h * .027, max(.4, h * .004), (180, 175, 165))
        cv.ellipse(ex + f * h * .03, ey - h * .015, h * .009, h * .009, (210, 50, 50))
    elif kind == "briefcase":
        bx, by = hx, hy + h * .05
        cv.capsule(bx - h * .015, hy + h * .01, bx + h * .015, hy + h * .01, max(.5, h * .006), (60, 40, 30))
        lit_box(cv, L, bx - h * .055, by - h * .01, bx + h * .055, by + h * .07, h * .01, (110, 70, 40), side=f)


def _draw_baby(cv, ctx, inst, skin, hair, top):
    # rule: baby = sitting chubby figure ~40% of the person box: huge round head (~45% of its height),
    # round onesie belly, stubby legs stuck forward, arms out; no neck
    L, H, x, y = ctx.L, inst.h, inst.x, inst.y
    f = -1 if inst.facing == "left" else 1
    h = H * .42
    if H > getattr(ctx, "H", 1e9) * 1.4:
        # rule: a close-up baby is drawn whole inside the frame (the portrait crop is built for standing adults)
        h, y = ctx.H * .8, ctx.H * .97
    _ground_shadow(cv, x, y, h * .45, h * .06)
    far = lambda c: scale(c, .8)
    bcx, bcy = x - f * h * .05, y - h * .3
    # far leg, far arm
    lit_capsule(cv, L, bcx, y - h * .12, bcx + f * h * .38, y - h * .07, h * .1, far(top))
    lit_ellipse(cv, L, bcx + f * h * .45, y - h * .08, h * .075, h * .065, far(skin))
    lit_capsule(cv, L, bcx - f * h * .1, bcy - h * .12, bcx - f * h * .3, bcy + h * .02, h * .07, far(top))
    lit_ellipse(cv, L, bcx - f * h * .32, bcy + h * .05, h * .06, h * .06, far(skin))
    # body: round belly
    lit_ellipse(cv, L, bcx, bcy, h * .27, h * .3, top)
    # near leg forward
    lit_capsule(cv, L, bcx + f * h * .05, y - h * .1, bcx + f * h * .35, y - h * .06, h * .11, top)
    lit_ellipse(cv, L, bcx + f * h * .44, y - h * .07, h * .08, h * .07, skin)
    # near arm reaching forward
    lit_capsule(cv, L, bcx + f * h * .08, bcy - h * .12, bcx + f * h * .3, bcy - h * .02, h * .075, top)
    lit_ellipse(cv, L, bcx + f * h * .34, bcy - h * .01, h * .065, h * .065, skin)
    inst.hand = (bcx + f * h * .34, bcy - h * .01)
    # head
    hx, hy = bcx + f * h * .04, y - h * .74
    lit_ellipse(cv, L, hx, hy, h * .26, h * .25, skin)
    # rule: babies have a tiny curl of hair, not a hairstyle
    cv.ellipse(hx - f * h * .03, hy - h * .21, h * .13, h * .06, L.shade(hair, 0, -.5, .85))
    cv.capsule(hx + f * h * .02, hy - h * .27, hx + f * h * .06, hy - h * .3, max(.5, h * .02), hair)
    cv.ellipse(hx - f * h * .2, hy + h * .02, h * .045, h * .06, scale(skin, .88))
    for e in (-1, 1):
        cv.ellipse(hx + f * h * .07 + e * h * .08, hy + h * .02, max(.55, h * .025), max(.6, h * .03), (35, 25, 25))
    cv.ellipse(hx + f * h * .15, hy + h * .1, h * .045, h * .03, (240, 140, 130), alpha=.4)
    # pacifier / mouth
    if h > 22:
        cv.ellipse(hx + f * h * .09, hy + h * .13, max(.6, h * .03), max(.6, h * .025), (120, 190, 230))


# ---------------------------------------------------------------- person: anatomy helpers
# rule: prompt hair colour words ("a red-haired girl") map to natural-looking dyes
HAIR_WORDS = {"orange": (225, 115, 40), "blonde": (225, 185, 105), "blond": (225, 185, 105), "brown": (105, 70, 40), "black": (34, 28, 28),
              "red": (180, 70, 35), "gray": (175, 175, 180), "grey": (175, 175, 180), "white": (238, 238, 240),
              "pink": (240, 130, 175), "blue": (70, 110, 210), "purple": (140, 80, 190), "green": (70, 160, 90)}
EYES = [(70, 45, 30), (70, 45, 30), (50, 35, 28), (95, 65, 40), (60, 110, 160), (75, 120, 80)]


def _taper(cv, L, ax, ay, bx, by, ra, rb, col, alpha=1.0):
    """Lit tapered capsule (radius ra at a, rb at b): limbs are thicker at the joint they hang from."""
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy)
    if ln < 1e-3:
        lit_ellipse(cv, L, ax, ay, max(ra, rb), max(ra, rb), col, alpha=alpha)
        return
    ux, uy = dx / ln, dy / ln
    px, py = -uy, ux
    pts = []
    for k in range(9):
        a = math.pi / 2 + math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        pts.append((ax + ra * (c * ux + s * px), ay + ra * (c * uy + s * py)))
    for k in range(9):
        a = -math.pi / 2 + math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        pts.append((bx + rb * (c * ux + s * px), by + rb * (c * uy + s * py)))

    def color(x, y):
        t = ((x - ax) * ux + (y - ay) * uy) / ln
        t = 0 if t < 0 else 1 if t > 1 else t
        r = ra + (rb - ra) * t
        nx, ny = (x - ax - ux * ln * t) / r, (y - ay - uy * ln * t) / r
        d2 = nx * nx + ny * ny
        if d2 > 1:
            k = 1 / math.sqrt(d2)
            nx, ny, d2 = nx * k, ny * k, 1
        return L.shade(col, nx, ny, math.sqrt(1 - d2))
    cv.poly(pts, color, alpha)


def _seg(p, length, ang):
    """End of a bone of `length` from p at angle `ang` (0 = straight down, +pi/2 = +x)."""
    return p[0] + math.sin(ang) * length, p[1] + math.cos(ang) * length


def _knee(hip, foot, l1, l2, f):
    """2-bone IK: the knee always bends forward (toward the facing side) or up when the foot is in front."""
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = math.hypot(dx, dy) or 1e-6
    if d >= l1 + l2:
        return hip[0] + dx * l1 / d, hip[1] + dy * l1 / d
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    hgt = math.sqrt(max(0.0, l1 * l1 - a * a))
    ux, uy = dx / d, dy / d
    nx, ny = -uy, ux
    return hip[0] + ux * a - f * nx * hgt, hip[1] + uy * a - f * ny * hgt


def _shoe(cv, L, ax, ay, s, f, col, big=1.0):
    """Shoe under the ankle (ax, ay): heel behind, rounded toe forward, dark sole.  s = foot length unit."""
    s *= big
    hx, tx = ax - f * s * .45, ax + f * s * 1.15
    top = ay - s * .15
    sole = ay + s * .5
    pts = [(hx, top), (ax + f * s * .3, top + s * .05), (tx - f * s * .15, ay + s * .05), (tx, ay + s * .3),
           (tx - f * s * .05, sole), (hx, sole)]
    cv.poly(pts, lambda px, py: L.shade(col, f * (px - ax) / (s * 2.2), (py - ay) / (s * 1.5) - .55, .8))
    cv.capsule(hx, sole - s * .08, tx - f * s * .1, sole - s * .08, max(.5, s * .12), scale(col, .55))


def _expression(cv, hx, hy, rx, ry, f, skin, expr):
    """Expression overlay on top of the default friendly face (rule: mouth + brows carry the emotion)."""
    fx = hx + f * rx * .2
    my, mx = hy + ry * .64, fx + f * rx * .08
    dark = (40, 22, 22)
    if expr == "happy" and _night_on("psmile"):
        # rule (wave 14 figures2, psmile): "smiling" / "happy" = a CLOSED smile - a curve with lifted corners, a soft
        # lower-lip shadow and lifted cheeks; teeth are kept for "laughing" (a white tooth bar read as a grimace)
        mw = rx * .27
        lipc = (150, 66, 62)
        pts = [(mx - mw, my - ry * .07), (mx - mw * .55, my + ry * .02), (mx, my + ry * .045), (mx + mw * .55, my + ry * .02),
               (mx + mw, my - ry * .07)]
        small_ = ry < 9.5
        if not small_:
            cv.ellipse(mx, my + ry * .02, mw * 1.05, ry * .09, skin)                    # clear the default mouth
        else:
            lipc = (110, 40, 40)   # at 192 px a smile must stay a visible dark curve (critic6: q2 no longer read)
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a[0], a[1], b[0], b[1], max(.6 if small_ else .5, ry * (.06 if small_ else .03)), lipc)
        cv.ellipse(mx, my + ry * .11, mw * .45, ry * .035, scale(skin, .86), alpha=.7)  # under-lip shadow
        for e in (-1, 1):
            cv.ellipse(fx + e * rx * .42, hy + ry * .44, rx * .16, ry * .07, mix(skin, (255, 255, 255), .25), alpha=.5)
    elif expr in ("happy", "laughing"):
        cv.ellipse(mx, my + ry * .02, rx * .24, ry * .12, dark)                    # open laughing mouth
        cv.ellipse(mx, my - ry * .04, rx * .2, ry * .04, (250, 248, 240))           # teeth
    elif expr in ("angry",):
        for e in (1, -1):   # brows slanting down toward the nose
            ex = fx + f * e * rx * .34
            cv.capsule(ex - f * e * rx * .16, hy - ry * .02, ex + f * e * rx * .14, hy - ry * .16, max(.6, ry * .06), dark)
        cv.ellipse(mx, my + ry * .02, rx * .2, ry * .05, scale(skin, .95))          # erase the smile
        cv.capsule(mx - rx * .18, my + ry * .06, mx + rx * .18, my + ry * .02, max(.5, ry * .04), dark)
    elif expr in ("sad", "crying"):
        cv.ellipse(mx, my + ry * .02, rx * .2, ry * .05, scale(skin, .95))
        cv.capsule(mx - rx * .18, my + ry * .08, mx, my + ry * .01, max(.5, ry * .035), dark)   # mouth turned down
        cv.capsule(mx, my + ry * .01, mx + rx * .18, my + ry * .08, max(.5, ry * .035), dark)
        if expr == "crying":
            cv.ellipse(fx + f * rx * .3, hy + ry * .35, rx * .05, ry * .09, (120, 190, 240))      # a tear
    elif expr in ("surprised", "shouting", "scared"):
        cv.ellipse(mx, my + ry * .03, rx * .11, ry * .12, dark)                     # open O mouth
        for e in (1, -1):   # raised brows
            ex = fx + f * e * rx * .34
            cv.capsule(ex - rx * .12, hy - ry * .24, ex + rx * .12, hy - ry * .28, max(.5, ry * .045), dark)


def _face(cv, L, hx, hy, rx, ry, f, skin, hair, eye_c, old, fem, smile=True, expr=None):
    """Eyes, brows, nose, mouth on a 3/4 head facing f.  Detail scales with the head size in pixels.
    rule: three detail levels so faces read at every size: dots (tiny), ovals + brows + smile (mid),
    sclera/iris/glint/lids/nose/lips (portrait)."""
    fx = hx + f * rx * .2                       # rule: 3/4 view: the face centre sits toward the facing side
    ey = hy + ry * .14
    dark = (38, 26, 24)
    darkskin = .3 * skin[0] + .59 * skin[1] + .11 * skin[2] < 120
    if ry < 4.6:
        for e, k in ((1, .3), (-1, .34)):
            if darkskin and ry >= 3:
                # rule: on dark skin a pale eye-white pixel beside the pupil keeps tiny eyes readable
                cv.ellipse(fx + f * e * rx * k - f * .7, ey, .55, .6, (225, 220, 214))
            cv.ellipse(fx + f * e * rx * k, ey, .55, .7, dark)
        if ry >= 2.4 and _night_on("pmouth"):
            # rule (wave 14 figures2, pmouth): a face reads at EVERY head size - small heads (most figures at 192 px) had
            # two eye dots and no mouth, so "smiling" / "sad" / "surprised" never showed. One 1-2 px mark: an upturned
            # curve for happy, a downturned one for sad, a dark dot for surprised / shouting, a soft line otherwise.
            my, mx = hy + ry * .62, fx + f * rx * .05
            mc = (112, 44, 42)
            w_ = max(.9, rx * .28)
            if expr in ("happy", "laughing"):
                cv.capsule(mx - w_, my - .5, mx, my + .1, .5, mc)
                cv.capsule(mx, my + .1, mx + w_, my - .5, .5, mc)
            elif expr in ("sad", "crying"):
                cv.capsule(mx - w_, my + .4, mx, my - .2, .5, mc)
                cv.capsule(mx, my - .2, mx + w_, my + .4, .5, mc)
            elif expr in ("surprised", "shouting", "scared"):
                cv.ellipse(mx, my, .6, .75, (60, 24, 24))
            elif ry >= 3.2:
                cv.capsule(mx - w_ * .7, my, mx + w_ * .7, my, .5, scale(skin, .7), alpha=.85)
        return
    browc = scale(hair, .62) if sum(hair) < 560 else (150, 145, 145)
    if ry < 9.5:
        er = max(.6, rx * .1)
        for e, k in ((1, .32), (-1, .34)):
            ex = fx + f * e * rx * k
            if darkskin:
                cv.ellipse(ex - f * er * .9, ey, er * 1.1, max(.7, ry * .12), (225, 220, 214))
            cv.ellipse(ex, ey, er, max(.8, ry * .15), dark)
            if ry >= 6:
                cv.capsule(ex - rx * .12, ey - ry * .27, ex + rx * .12, ey - ry * .3 - (0 if e > 0 else 0), max(.45, ry * .05), browc)
        # rule: a gentle friendly smile by default: short mouth line with lifted corners
        my, mx = hy + ry * .6, fx + f * rx * .05
        mc = (150, 70, 66)
        cv.capsule(mx - rx * .17, my - ry * .03, mx + rx * .17, my - ry * .03, max(.45, ry * .045), mc)
        cv.ellipse(fx + f * rx * .48, hy + ry * .42, rx * .18, ry * .1, (235, 120, 115), alpha=.3)
        cv.ellipse(fx - f * rx * .5, hy + ry * .42, rx * .14, ry * .09, (235, 120, 115), alpha=.22)
        return
    # ---- portrait detail
    lx = L.d[0]
    for e, k, sz in ((1, .34, 1.0), (-1, .36, .86)):      # rule: far eye is narrower (foreshortened)
        ex = fx + f * e * rx * k
        ew, eh = rx * .17 * sz, ry * .12
        cv.ellipse(ex, ey, ew, eh, (246, 244, 240))
        ix = ex + f * ew * .18
        cv.ellipse(ix, ey + eh * .05, ew * .62, eh * .98, eye_c)
        cv.ellipse(ix, ey + eh * .05, ew * .32, eh * .55, (20, 14, 14))
        cv.ellipse(ix + ew * .25 * (1 if lx >= 0 else -1), ey - eh * .35, max(.5, ew * .17), max(.5, eh * .2), (255, 255, 255))
        # upper lid: a thick dark arc that also reads as lashes
        cv.poly([(ex - ew * 1.1, ey + eh * .05), (ex - ew * .6, ey - eh * 1.05), (ex + ew * .6, ey - eh * 1.05),
                 (ex + ew * 1.12, ey - eh * .1), (ex + ew * .7, ey - eh * .7), (ex - ew * .7, ey - eh * .7)], dark)
        if fem:
            oc = ex + f * e * ew * 1.05      # rule: women get a little lash flick at the outer corner
            cv.capsule(oc, ey - eh * .4, oc + f * e * ew * .35, ey - eh * 1.0, max(.45, ry * .025), dark)
        cv.capsule(ex - ew * .7, ey + eh * 1.25, ex + ew * .7, ey + eh * 1.25, max(.4, ry * .02), scale(skin, .88), alpha=.6)
        if old:
            # rule: old age = crow's feet at the outer eye corner and a soft bag under the eye
            oc = ex + f * e * ew * 1.2
            for d in (-1, 0, 1):
                cv.capsule(oc, ey + d * eh * .5, oc + f * e * ew * .45, ey + d * eh * .8, max(.4, ry * .018), scale(skin, .82), alpha=.45)
        # brow: thick, slightly arched, higher in the middle
        bx0, bx1 = ex - ew * 1.05, ex + ew * 1.1
        by = ey - eh * 2.1
        bw = max(.6, ry * (.045 if fem else .06))
        cv.capsule(bx0, by + eh * .35, (bx0 + bx1) / 2, by - eh * .2, bw, browc)
        cv.capsule((bx0 + bx1) / 2, by - eh * .2, bx1, by + eh * .25, bw * .85, browc)
    # rule: nose = shading only: a shadow on the side away from the light plus a nostril and a lit tip
    nx_, ny_ = fx + f * rx * .2, hy + ry * .43
    away = -1 if lx >= 0 else 1
    cv.capsule(nx_ - f * rx * .02, hy + ry * .18, nx_ + away * rx * .06, ny_ - ry * .02, max(.5, rx * .045), scale(skin, .84), alpha=.7)
    cv.ellipse(nx_ - f * rx * .05, ny_ + ry * .02, rx * .1, ry * .05, scale(skin, .8), alpha=.8)
    cv.ellipse(nx_ + f * rx * .02, ny_ - ry * .04, rx * .05, ry * .035, mix(skin, (255, 255, 255), .35), alpha=.7)
    # mouth: smile curve with a soft lower lip
    my, mx = hy + ry * .64, fx + f * rx * .08
    mw = rx * .26
    lipc = (155, 70, 70) if not fem else (185, 70, 85)
    pts = [(mx - mw, my - ry * .06), (mx - mw * .5, my + ry * .015), (mx, my + ry * .03), (mx + mw * .5, my + ry * .015),
           (mx + mw, my - ry * .06)]
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], max(.5, ry * .028), lipc)
    cv.ellipse(mx, my + ry * .09, mw * .55, ry * .05, mix(skin, lipc, .45 if fem else .25), alpha=.8)
    if old:
        for e in (-1, 1):   # rule: smile lines from the nose to the mouth corners
            cv.capsule(mx + e * mw * 1.05, my - ry * .02, mx + e * mw * .8 + f * rx * .05, ny_ + ry * .02, max(.4, ry * .02),
                       scale(skin, .8), alpha=.55)
    cv.ellipse(fx + f * rx * .5, hy + ry * .42, rx * .17, ry * .09, (235, 115, 110), alpha=.25)
    cv.ellipse(fx - f * rx * .48, hy + ry * .42, rx * .12, ry * .08, (235, 115, 110), alpha=.2)


def _hair_shade(L, hair, hx, hy, rx, ry):
    """Hair coloured as one round mass around the head centre, with a soft sheen band on the lit crown."""
    lx = L.d[0]

    def col(px, py):
        u, v = (px - hx) / (rx * 1.25), (py - hy) / (ry * 1.25)
        r2 = u * u + v * v
        c = L.shade(hair, u, v, math.sqrt(max(0, 1 - r2)))
        # rule: sheen = a lighter band on the crown, offset toward the light (classic pixel-art hair highlight)
        sv = math.hypot(u - lx * .25, v + .35)
        if .42 < sv < .55 and v < -.1:
            c = mix(c, (255, 250, 240), .22)
        return c
    return col


def _arc(cx, cy, rx, ry, a0, a1, n=10):
    return [(cx + math.cos(a0 + (a1 - a0) * k / n) * rx, cy + math.sin(a0 + (a1 - a0) * k / n) * ry) for k in range(n + 1)]


def _hair_back(cv, L, style, hx, hy, rx, ry, f, hair, sh_y, h):
    """Hair that hangs behind the neck and shoulders, drawn before the torso."""
    hc = _hair_shade(L, hair, hx, hy, rx, ry)
    if style == "long":
        # rule: long hair = a mass behind the head falling past the shoulders with a wavy rounded bottom;
        # drawn before the body so the shoulders overlap it (drawn after, it reads as a beard)
        bx = hx - f * rx * .15
        bot = sh_y + h * .1
        pts = _arc(bx, hy, rx * 1.15, ry * 1.05, math.pi, 2 * math.pi, 8)
        pts += [(bx + rx * 1.25, hy + ry * .8), (bx + rx * 1.18, bot - ry * .25)]
        n = 5
        for k in range(n + 1):
            t = k / n
            pts.append((bx + rx * 1.18 - t * rx * 2.36, bot + math.sin(t * math.pi * n) * ry * .08 * (1 if k % 2 else -1)))
        pts += [(bx - rx * 1.18, bot - ry * .25), (bx - rx * 1.25, hy + ry * .8)]
        cv.poly(pts, hc)
    elif style == "pony":
        # rule: ponytail = a tapered lock swinging from the back of the crown down behind the neck
        _taper(cv, L, hx - f * rx * .85, hy - ry * .35, hx - f * rx * 1.35, hy + ry * 1.5, rx * .38, rx * .14, hair)
        lit_ellipse(cv, L, hx - f * rx * .95, hy - ry * .25, rx * .32, ry * .3, hair)
    elif style == "bun":
        lit_ellipse(cv, L, hx - f * rx * .45, hy - ry * 1.0, rx * .5, ry * .42, hair)


def _hair_front(cv, L, style, hx, hy, rx, ry, f, hair, age, fem):
    """Hair cap and fringe over the face, drawn after the face."""
    hc = _hair_shade(L, hair, hx, hy, rx, ry)
    if style == "short":
        # rule: short hair = cap that leaves the forehead clear, with a short sideburn in front of the ear
        # and a little forelock lifted toward the facing side
        fr = [(hx + f * rx * 1.0, hy - ry * .2), (hx + f * rx * .85, hy - ry * .48), (hx + f * rx * .45, hy - ry * .5),
              (hx + f * rx * .1, hy - ry * .62), (hx - f * rx * .25, hy - ry * .42), (hx - f * rx * .35, hy + ry * .05),
              (hx - f * rx * .55, hy + ry * .15), (hx - f * rx * 1.02, hy + ry * .05)]
        cv.poly(_cap(hx, hy, rx, ry, f) + fr[::-1], hc)
    elif style in ("long", "pony", "bun"):
        # rule: women's hair = side-parted fringe sweeping toward the face side; long hair also frames the face
        part = hx - f * rx * .15
        fr = [(hx + f * rx * 1.05, hy - ry * .05), (hx + f * rx * .8, hy - ry * .3),
              (hx + f * rx * .4, hy - ry * .42), (part, hy - ry * .78), (hx - f * rx * .3, hy - ry * .3),
              (hx - f * rx * .45, hy + ry * .2), (hx - f * rx * 1.05, hy + ry * .3)]
        cv.poly(_cap(hx, hy, rx, ry, f) + fr[::-1], hc)
        if style == "long":
            # front lock falling past the jaw on the back side of the face
            _taper(cv, L, hx - f * rx * .7, hy - ry * .1, hx - f * rx * .78, hy + ry * 1.05, rx * .32, rx * .2, hair)
    elif style == "cap_hair":
        cv.poly(_cap(hx, hy, rx, ry, f) + [(hx + f * rx * .9, hy - ry * .3), (hx - f * rx * .4, hy - ry * .25),
                                           (hx - f * rx * .5, hy + ry * .2), (hx - f * rx * 1.02, hy + ry * .1)], hc)


def _hair_strands(cv, L, oid, hx, hy, rx, ry, f, hair, curly, y_end):
    """(wave 14 figures2, phair) hair painted as an illustrator does: not one flat cap but locks that follow the growth
    - from the parting over the crown, then hanging - drawn as a direction-aware stroke texture on the hair part:
    1-px dark separations between locks, a broken highlight band of short strokes on the lit side of the crown, darker
    roots where the hair meets the parting. Curly hair = C-shaped curls (lit arc on the light side, dark arc under)."""
    part = getattr(cv, "part", None)
    if part is None or oid is None:
        return
    hp = PARTS["hair"]
    px0, py0 = hx - f * rx * .15, hy - ry * .9          # the parting
    lx = 1 if L.d[0] >= 0 else -1
    x0, x1 = int(max(0, hx - rx * 3)), int(min(cv.w - 1, hx + rx * 3))
    y0_, y1_ = int(max(0, hy - ry * 1.8)), int(min(cv.h - 1, y_end))
    hy_turn = hy + ry * .15
    k = (rx * 1.15) / 4.2                                # locks about 4 px apart round the crown
    dark = scale(hair, .62) if sum(hair) > 180 else mix(hair, (0, 0, 0), .5)
    lite = mix(hair, (255, 248, 235), .38 if sum(hair) < 400 else .22)
    cell = max(2.6, ry * .3)
    for y in range(y0_, y1_ + 1):
        prow, irow, row = part[y], cv.ids[y], cv.px[y]
        for x in range(x0, x1 + 1):
            if irow[x] != oid or prow[x] != hp:
                continue
            dx, dy = x + .5 - px0, y + .5 - py0
            if curly:
                # curls: a grid of little rings, offset every other row; lit arc toward the key, dark arc below
                gy = (y + .5) / cell
                gx = (x + .5) / cell + (.5 if int(gy) % 2 else 0)
                cx_, cy_ = gx - int(gx) - .5, gy - int(gy) - .5
                rr = math.hypot(cx_, cy_)
                if .26 < rr < .48:
                    if cy_ > .1 or cx_ * lx < -.15:
                        row[x] = list(mix(row[x], dark, .75))
                    elif cy_ < -.05 and cx_ * lx > -.1:
                        row[x] = list(mix(row[x], lite, .7))
                continue
            if y + .5 < hy_turn:
                th = math.atan2(dx, dy)
                rho = math.hypot(dx, dy)
            else:                                        # below the ears the locks hang: angle frozen, length grows
                th = math.atan2(dx, hy_turn - py0)
                rho = hy_turn - py0 + (y + .5 - hy_turn)
            t = th * k + .12 * math.sin(rho * .35)
            st = t - math.floor(t)
            if rho < ry * .3:
                row[x] = list(mix(row[x], dark, .35))    # roots at the parting
                continue
            if st < .16 and (rho / 3.1) % 1 < .8:
                row[x] = list(mix(row[x], dark, .7))     # the separation between two locks (broken, not ruled)
            elif .45 < st < .8 and ry * .5 < rho < ry * .85 and (dx * lx > -rx * .3) and (rho / 2.2) % 1 < .72:
                row[x] = list(mix(row[x], lite, .85))    # the broken sheen band on the lit crown


def _cap(hx, hy, rx, ry, f):
    """Top arc of the hair cap from the facing-side temple over the crown to the back of the head."""
    pts = []
    for k in range(13):
        a = -math.pi * .08 - math.pi * 1.0 * k / 12          # from front temple (f side) over the top to the back
        pts.append((hx - f * rx * .02 + f * math.cos(a) * rx * 1.08, hy - ry * .03 + math.sin(a) * ry * 1.06))
    return pts


def _head(cv, L, hx, hy, rx, ry, f, skin, face_c):
    """Egg-shaped 3/4 face: rounded cranium, narrower jaw with the chin pushed toward the facing side."""
    cx, cy = hx + f * rx * .06, hy + ry * .04
    pts = []
    for k in range(28):
        a = 2 * math.pi * k / 28
        s, c = math.sin(a), math.cos(a)
        lo = max(0.0, s)
        px = c * rx * .95 * (1 - .2 * lo * lo) + f * rx * .14 * lo * lo
        py = s * ry * (.96 + .06 * lo)
        pts.append((cx + px, cy + py))

    Lf = L
    if _night_on("pface"):
        # rule (wave 13 figures, pface; form's advice): the face is lit by a frontal copy of the key - the shadow is a
        # crescent on the far cheek, not a hard split down the middle of the face (the pixel side key did that)
        import copy as _copy
        Lf = _copy.copy(L)
        d0 = L.d
        dx, dy, dz = d0[0] * .35, -.45, .82
        n_ = math.sqrt(dx * dx + dy * dy + dz * dz)
        Lf.d = (dx / n_, dy / n_, dz / n_)

    def col(x, y):
        # rule: faces are shaded softly (flattened normal, tipped up): a dark lower face reads as stubble/beard
        u, v = (x - cx) / rx * .8, (y - cy) / ry * .4 - .18
        r2 = u * u + v * v
        return Lf.shade(face_c, u, v, math.sqrt(max(0, 1 - r2)))
    cv.poly(pts, col)
    # rule: ear on the back side of the face where hair meets skin, slightly darker
    ex, ey = hx - f * rx * .48, hy + ry * .16
    lit_ellipse(cv, L, ex, ey, rx * .17, ry * .23, scale(skin, .95))
    if ry > 9:
        cv.ellipse(ex + f * rx * .03, ey + ry * .02, rx * .07, ry * .12, scale(skin, .78))


def draw_person(cv, ctx, inst):
    L, rng, x, y = ctx.L, inst.rng, inst.x, inst.y
    H = inst.h
    f = -1 if inst.facing == "left" else 1
    bound = inst.bound
    bc = getattr(bound, "concept", "") if bound is not None else ""
    in_chair = bound is not None and bc == "wheelchair" and inst.rel == "on"
    if in_chair:
        f = -1 if bound.facing == "left" else 1   # rule: a person in a wheelchair sits in it, facing its way
    if bound is not None and inst.rel == "on" and bc in ("horse", "bicycle", "motorcycle", "camel", "elephant", "snowmobile",
                                                          "donkey", "pony", "scooter") + \
            (("unicorn", "zebra", "deer", "reindeer", "llama", "cow", "ostrich", "dragon", "bear", "lion", "tiger", "dog")
             if _night_on("astride") else ()):
        f = -1 if bound.facing == "left" else 1   # rule: a rider faces where the mount/vehicle faces
    word, role_name, age, gender = _role_age(getattr(inst, "word", ""))
    age = (getattr(inst, "attrs", None) or {}).get("age", age)   # night wave (language): "an old fisherman"
    if getattr(inst, "age_hint", None):
        age = inst.age_hint   # night characters 2 (group): the children of "a family of four"
    inst.hand = (x + f * inst.w * .35, y - H * .45)   # fallback; replaced by the drawn near hand below
    R = ROLES.get(role_name, {})
    skin = rng.choice(SKINS)
    hair = rng.choice(HAIRS)
    if skin[0] < 170 and hair[0] > 140:          # rule: very dark skin rarely pairs with blond hair; keep it plausible
        hair = HAIRS[rng.randrange(3)]
    lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]
    if abs(lum(hair) - lum(skin)) < 32:
        # rule: hair must separate from the face in value, or a small head reads as the back of the head
        hair = (26, 22, 26) if lum(skin) < 140 else HAIRS[4]
    hw_ = getattr(inst, "hair", None)
    hair_named = HAIR_WORDS.get(hw_) if hw_ else None
    eye_c = rng.choice(EYES) if skin[0] > 230 else EYES[rng.randrange(4)]
    pcol = color_of(inst, (150, 150, 150)) if inst.color else None
    shirt = rng.choice(SHIRTS)
    pants = rng.choice(PANTS)
    # rule: trousers must contrast with the shirt, or the figure turns into one blob
    if sum(abs(a - b) for a, b in zip(pants, shirt)) < 120:
        pants = (40, 40, 46) if sum(shirt) > 300 else (185, 160, 120)
    shoes = rng.choice(SHOES)
    style = rng.choice(["short", "short", "long", "bun", "pony", "bald"] if rng.random() < .9 else ["cap"])
    sleeves = rng.random() < .55                 # long sleeves vs short sleeves (skin forearms)
    skirt = style in ("long", "pony", "bun") and rng.random() < .35

    toddler = False
    if age == "baby" and "toddler" in (getattr(inst, "word", "") or "") and _night_on("prig") and \
            dict(kv.split("=") for kv in __import__("os").environ.get("PYDRAW_EXP", "").split(",") if "=" in kv).get("prig", "2") != "0":
        age, toddler = "child", True   # (wave 15 people, prig) a toddler stands and walks: the rig's 4.4-head canon
    if age == "baby":
        top = pcol or rng.choice([(250, 200, 215), (180, 215, 245), (250, 235, 160), (200, 235, 200), WHITE])
        _draw_baby(cv, ctx, inst, skin, hair if rng.random() < .7 else HAIRS[4], top)
        return

    # gender cues: hair and skirt follow the word (man/woman/boy/girl/king/queen...)
    g = R.get("gender", gender) or gender
    if g == "m_lean":
        g = "m" if rng.random() < .75 else None
    elif g == "f_lean":
        g = "f" if rng.random() < .75 else None
    if g == "m":
        # rule: men: short hair, bald or cap; never a skirt
        if style in ("long", "pony", "bun"):
            style = rng.choice(["short", "short", "bald"] if age == "old" else ["short", "short", "cap"])
        skirt = False
    elif g == "f":
        # rule: women: long hair, ponytail or bun; skirts more often
        if style in ("short", "bald", "cap"):
            style = rng.choice(["long", "long", "pony", "bun"])
        skirt = skirt or rng.random() < .3
    fem = g == "f" or (g is None and style in ("long", "pony", "bun"))
    if gender == "m" and age == "adult" and not R and rng.random() < .35:
        R = {"face": "beard_short"}               # rule: some men get a short beard: a strong "man" cue at 40 px
    if getattr(inst, "beard", None):              # rule: the prompt asked for a beard / moustache
        R = dict(R or {}, face="beard")
    # ---- wave 9: parsed attributes (inst.attrs, see understanding.parse): costume role, garments, face features
    A = getattr(inst, "attrs", None) or {}
    outfit = A.get("outfit") or []
    a_role = A.get("role")
    if a_role in ROLES and role_name != a_role:
        # rule: "a woman in a clown costume" / "a man dressed as a pirate": the costume is the role, the word keeps age + gender
        role_name = a_role
        R = dict(ROLES[a_role])
    elif a_role in OUTFIT_ROLES:
        R = dict(OUTFIT_ROLES[a_role])
    for g in outfit:
        k = g.get("kind")
        gc = _named(g.get("color"))
        if k in ("suit",) and not R.get("suit"):
            # rule: suit / tuxedo / formal clothes = the business suit with a tie, in the named colour
            R = dict(R, top=gc or (45, 50, 65), bottom=gc or (45, 50, 65), suit=True, neck="tie", sleeves=True,
                     shoes=BLACK, main="top")
            R.pop("dress", None)
        elif k in ("dress", "gown"):
            # rule: a dress = the floor-length gown silhouette (a short dress = a skirt over bare legs)
            R = dict(R, dress="gown", top=gc or R.get("top") or (210, 60, 90), sleeves=False, main="dress")
        elif k == "robe":
            R = dict(R, dress="robe", top=gc or R.get("top") or (120, 60, 140), sleeves=True, main="top")
        elif k == "tutu":
            R = dict(R, dress="tutu", main="top")
        elif k in ("jacket", "coat", "labcoat", "vest"):
            # rule: a jacket / coat is an open coat over the shirt; it carries the garment colour (leather = near-black)
            cc = gc or (WHITE if k == "labcoat" else (38, 34, 36) if g.get("material") == "leather" else (120, 80, 45))
            if k == "vest":
                R = dict(R, vest=cc)
            else:
                R = dict(R, coat=cc, sleeves=True, main="coat")
                if R.get("top") is None or R.get("top") == cc:
                    R["top"] = WHITE if sum(cc) < 380 else (40, 40, 46)
        elif k == "armor":
            role_name = "knight"
            R = dict(ROLES["knight"])
        elif k == "overalls":
            R = dict(R, overalls=True, bottom=gc or (60, 95, 160))
        elif k == "sportswear":
            R = dict(R, top=gc or (215, 50, 50), bottom=gc and _tone(gc, .75) or (30, 40, 90), shorts=True,
                     shoes=WHITE, sleeves=False, main="top")
        elif k == "spacesuit":
            R = dict(R, top=gc or WHITE, bottom=gc or WHITE, sleeves=True, boots=True, shoes=(200, 200, 205), main="top")
        elif k in ("shirt", "sweater") and gc:
            R = dict(R, top=gc, main="top", sleeves=(k == "sweater") or R.get("sleeves"))
        elif k == "apron" and _night_on("outfit2"):
            # rule (night): "a woman in an apron" wears it (the outfit kind had no rule and was dropped)
            R = dict(R, apron=gc or (248, 246, 240), apron_default=gc is None)
        elif k == "cape" and _cape2():
            # rule (night): "a man in a cape" / "a girl in a red cape" wears the cape (it used to be dropped)
            R = dict(R, cape=gc or R.get("cape") or (200, 35, 40))
            if gc:
                R["main"] = "cape"
    first_col = next((g.get("kind") for g in outfit if g.get("color") and g.get("slot") != "bottom"), None)
    if first_col and R:
        # rule: the prompt colour (= the first coloured garment) goes on that garment, not on a later coat or vest
        R["main"] = "cape" if first_col == "cape" and R.get("cape") and _cape2() else "coat" if first_col in ("jacket", "coat", "labcoat") and R.get("coat") else "dress" if R.get("dress") and first_col in ("dress", "gown", "robe") else "top"
    if _night_on("outfit2"):
        for wi in A.get("wear") or []:
            if wi.get("item") == "boots":
                # rule (night): worn boots = the boot rule (shoe colour up the shin), brown unless coloured
                R = dict(R, boots=True, shoes=tuple(wi["color"]) if wi.get("color") else (95, 62, 40))
            elif wi.get("item") == "backpack" and _night_on("pbackpack"):
                R = dict(R, backpack=tuple(wi["color"]) if wi.get("color") else True)
            elif wi.get("item") == "mittens":
                R = dict(R, mittens=tuple(wi["color"]) if wi.get("color") else (200, 50, 55))
    if A.get("face") == "eyepatch":
        R = dict(R, face="eyepatch")              # rule: "with an eye patch" = the pirate eyepatch

    # apply the role costume
    if R:
        shirt = R.get("top", shirt)
        pants = R.get("bottom", pants)
        shoes = R.get("shoes", shoes)
        if R.get("sleeves") is not None:
            sleeves = R["sleeves"]
        if R.get("hair"):
            style = R["hair"]
        elif style == "cap" and (R.get("hat") or role_name):
            style = "short"                       # rule: no baseball caps on costumed roles (doctor, businessman)
        if R.get("top") is not None or R.get("dress"):
            skirt = False
    hat = R.get("hat")
    dress = R.get("dress")
    coat = R.get("coat")
    cape = R.get("cape")
    tabard = R.get("tabard")
    vest = R.get("vest")
    main = R.get("main", "top")
    metal = METAL
    steel = role_name == "knight" and _night_on("psteel")
    if steel:
        metal = (150, 155, 166)   # agreed with form 16:54: mid steel; the value range comes from _Steel, not the base
        if pcol is None:
            shirt = pants = shoes = metal
    stripes = R.get("stripes")
    if pcol is not None:
        # rule: the prompt colour goes on the role's biggest signature mass, and must cover ~half the figure
        # (the colour-fidelity pass otherwise repaints the largest other region, often the face)
        if main == "coat" and coat:
            coat = pcol
        elif main == "cape" and cape:
            cape = pcol
            shirt = _tone(pcol, .85)
            if role_name == "king":
                pants = shirt
        elif main == "tabard":
            # rule: "a green knight" = green-tinted plate armour with a darker tabard
            metal = pcol
            shirt = pants = shoes = metal
            tabard = _tone(pcol, .7)
        elif main == "bottom":
            pants = pcol
            shirt = _tone(pcol, .62)
        else:
            shirt = pcol
            if not dress:
                # rule: a coloured outfit: trousers take a darker tone of the same colour (a single top is < 45%)
                pants = _tone(pcol, .78)
                sleeves = True if R.get("sleeves") is not False else sleeves
            vest = None
            if stripes == "pirate":
                stripes = None
    # rule: garments below the waist come after the outfit colour, so "a red shirt and blue jeans" keeps blue jeans
    for g in outfit:
        k = g.get("kind")
        gc = _named(g.get("color"))
        if k in ("jeans", "pants", "shorts", "skirt"):
            pants = gc or ((55, 85, 140) if k == "jeans" else pants)
            if k == "skirt":
                skirt, dress = True, None
            elif k == "shorts":
                R = dict(R, shorts=True)
            else:
                skirt = False
    if A.get("skin") in SKIN_TONES:
        skin = rng.choice(SKIN_TONES[A["skin"]])  # rule: "dark skin" / "pale skin" picks from that end of the skin range
    if A.get("eyes") and _named(A["eyes"]):
        eye_c = _named(A["eyes"])                 # rule: named eye colour (visible in close-ups)
    hl = A.get("hair_len")
    if hl in ("long", "short"):
        style = hl if not (hl == "short" and style in ("bald",)) else style   # rule: "long hair" / "short hair" sets the cut
    elif hl == "curly" and style in ("bald", "cap"):
        style = "short"
    if R.get("hair_col") == "greyish":
        hair = GREY_HAIR if rng.random() < .6 else hair
    elif R.get("hair_col"):
        hair = R["hair_col"]
    if role_name == "princess" and rng.random() < .6 and skin[0] >= 170:
        hair = HAIRS[4]
    hand_item = R.get("hand")
    if (getattr(inst, "attrs", None) or {}).get("prop") and _night_on("props"):
        hand_item = inst.attrs["prop"]            # night: what the activity verb puts in the hand (knitting, ladle, letter)
    holding = getattr(inst, "holding", None)      # optional hint from the layout: what the near hand holds
    if holding:
        hand_item = None                          # rule: a held prompt object replaces the role's default prop

    # age: proportions inside the same box
    bodyk, headk, legk = 1.0, 1.0, .47
    chibi = bool((getattr(inst, "attrs", None) or {}).get("chibi"))
    if age == "child":
        # rule: children = ~0.65 of adult height with a bigger head ratio (head ~1/4.5 of height instead of 1/6)
        bodyk, headk, legk = .64, 1.32, .4
        if H > getattr(ctx, "H", 1e9) * 1.4:
            bodyk = 1.0                           # rule: a close-up/portrait child fills the frame (layout crops for adults)
        if style == "bald":
            style = "short"                       # rule: children are never bald
    elif age == "teen":
        bodyk, headk, legk = .88, 1.06, .46
    elif age == "old":
        # rule: old age = grey/white hair, slightly shorter, a forward stoop and a walking cane
        bodyk = .95
        hair = rng.choice([GREY_HAIR, (235, 235, 235), (170, 170, 175)])
        if style == "cap":
            style = "short"
        if not hand_item and not holding and inst.pose != "sitting":
            hand_item = "cane"
    if age in ("adult", "teen", "old") and not chibi:
        from ..rig.glyphs import head_k as _ghk   # wave 16 (glyphs): bigger heads on small pixel figures (knob glyph_heads)
        headk *= _ghk(H * bodyk)
    if chibi:
        # rule (wave 12): chibi / cute = a head about a third of the height on a short body
        bodyk, headk, legk = .97, 2.3 if age != "child" else 2.1, .28
    if hair_named:
        hair = hair_named                         # rule: a hair colour named in the prompt beats role/age/rng hair
        if style == "bald":
            style = "short"
    if hat in ("chef", "wizard", "witch") or hand_item == "staff":
        bodyk *= .86                              # rule: tall hats/staffs must fit inside the box, so the body shrinks
    elif hat in ("crown", "tricorn", "cowboy", "fire", "police"):
        bodyk *= .93
    h = H * bodyk
    stoop = h * .03 * f if age == "old" else 0

    pose = "sitting" if in_chair else inst.pose
    ppose = _night_on("ppose")
    if ppose and pose == "jumping":
        y -= h * .12   # rule (night): a jumping person is off the ground (knees tucked below)
    if ppose and pose == "meditating":
        pose = "sitting"   # cross-legged on the ground, hands on the knees (legs drawn as sitting)
    dancing_ = pose == "dancing" and _night_on("pdance") and not getattr(inst, "reach", None)
    if (R.get("arms") == "up" and pose in (None, "standing")) or dancing_:
        pose = "arms_up"   # night: a dancing person raises both arms in an arch (it stood still)
    stool = bool(getattr(inst, "stool", False)) and pose == "sitting" and _night_on("table")
    shoulder_ride = bool(getattr(inst, "shoulder_ride", False)) and _night_on("shoulders")
    if shoulder_ride:
        pose = "sitting"
    seated_on = pose == "sitting" and ((bound is not None and inst.rel == "on") or stool or shoulder_ride)
    astride = seated_on and bc in ("horse", "camel", "elephant", "donkey", "pony", "bicycle", "motorcycle", "snowmobile", "scooter") + \
        (("unicorn", "zebra", "deer", "reindeer", "llama", "cow", "ostrich", "dragon", "bear", "lion", "tiger", "dog")
         if _night_on("astride") else ())   # night: any mount is ridden astride (a girl lay on a unicorn's back)
    astride = astride or shoulder_ride   # night characters 3 (shoulders): a child straddles the carrier's shoulders
    handlebar = seated_on and bc in ("bicycle", "motorcycle", "snowmobile", "scooter")
    far = lambda c: scale(c, .76)                # rule: limbs on the far side are darker, giving 3/4 depth
    if dress and pose == "sitting":
        pants = shirt                             # rule: seated gown/robe: the cloth covers the thighs
    bulk = 1.15 if role_name == "knight" else 1.0     # rule: armour bulks the limbs
    big = h > 110                                 # portrait / close-up scale: fold lines and fine detail switch on
    # rule: in close-ups of a coloured outfit, skin and hair get their own pixel id so the colour-fidelity pass
    # (which pulls skin-like browns toward red/orange) can never repaint the face; the outfit alone carries the colour
    base_id = cv.cur_id
    skin_id = (base_id - .5) if (big and (pcol is not None or _night_on("pskin")) and base_id is not None) else base_id
    if _night_on("pparts") and _night_on("pskin2"):
        # (wave 14 figures2, pskin2): skin is a material PART of the person (own ramp in the cel bands) instead of a
        # fake id that truncated to 0 = background - background passes (moonlit grade, bg pop) recoloured faces
        skin_id = base_id
        inst.form_keep_parts = (PARTS["skin"], PARTS["face"], PARTS["mark"])
    # (wave 13 figures, pskin): close-ups ALWAYS give skin its own pixel id - the per-object cel-band pass otherwise
    # clusters face, hands and a red / orange / brown shirt into the same few bands (red faces on red shirts)

    def skin_ids(on):
        cv.cur_id = skin_id if on else base_id

    if _night_on("paleskin") and min(shirt) > 215 and .3 * skin[0] + .59 * skin[1] + .11 * skin[2] > 200 \
            and not R and pcol is None:
        # rule (night): pale skin above a white top washes into one grey-white figure in the pixel palette (a seated
        # old lady read as a ghost) - such a person gets a coloured top
        shirt = [c_ for c_ in SHIRTS if min(c_) < 200][int(rng.random() * 997) % max(1, len([c_ for c_ in SHIRTS if min(c_) < 200]))]
    if getattr(ctx, "L", None) is not None and "body2d=" in __import__("os").environ.get("PYDRAW_EXP", ""):
        # (wave 20 body, knob body2d, default OFF): the full figure drawn 2D-first by pydraw/figure/body.py
        from ..figure import body as _b2d
        if _b2d.draw_scene_person(cv, ctx, inst, dict(locals())):
            return
    if _night_on("prig") is not None and getattr(ctx, "L", None) is not None:
        # (wave 15 people, prig: PYDRAW_EXP prig=1) the 3D rig builds the body from this point (canon, verb pose, IK,
        # masses, Loomis head); it returns False for what it does not build yet and this drawer carries on
        from ..rig import person_px as _rig
        if _rig.draw(cv, ctx, inst, dict(locals())):
            return
    # ---- skeleton (top-down): head top at y - h, so worn hats/sunglasses anchored by the layout still fit
    ry = h * .082 * headk
    rx = h * .071 * headk
    neck_len = h * (.03 if age != "child" else .022)
    torso_len = h * (1 - legk) - 2 * ry - neck_len
    kneel = pose == "kneeling" and _night_on("kneel")
    if pose == "sitting":
        hip_y = (y - h * .27 if stool else y) if seated_on else y - h * .06
        sh_y = hip_y - torso_len
        torso_x = x - f * h * .04
    elif kneel:
        # rule (night): kneeling on one knee - the hips drop to about a thigh's length above the ground
        hip_y = y - h * legk * .55
        sh_y = hip_y - torso_len
        torso_x = x
    else:
        hip_y = y - h * legk
        sh_y = hip_y - torso_len
        torso_x = x
    lean = {"running": .07, "walking": .015}.get(pose, 0) * f * h + stoop
    if handlebar:
        lean += f * h * .07                       # rule: a cyclist leans forward over the handlebar
    # (night characters 3, body): emotions read from the whole body at a glance, not only from a few face pixels
    body_ = None
    if _night_on("body") and not big and not holding and not getattr(inst, "reach", None) and not astride and not handlebar \
            and pose in (None, "standing", "sitting") and not (getattr(inst, "attrs", None) or {}).get("inter"):
        ex_ = getattr(inst, "expression", None)
        ew_ = getattr(inst, "expr_word", None)
        if ex_ in ("sad", "sleepy") or ex_ == "crying":
            body_ = ex_ if ex_ != "sleepy" else "sad"
        elif ex_ in ("angry", "scared", "surprised") and not hand_item:
            body_ = ex_
        elif ex_ in ("happy", "laughing") and ew_ in JOY_WORDS and not hand_item and pose != "sitting":
            body_ = "joy"
    # (wave 13 figures, pgest) contrapposto: an idle standing figure puts its weight on the far leg - the pelvis
    # shifts over it and tilts (weight hip up), the shoulders tilt the other way, the free near leg relaxes forward
    # with the knee bent and the heel up. One S-shaped line of action instead of a mannequin on two posts.
    lean_ = getattr(inst, "lean", None) if _night_on("plean") and pose in (None, "standing") and not astride else None
    if lean_:
        # (wave 13 figures, plean): leaning back against a fence / tree - the shoulders tip back toward it, the feet
        # step forward away from it (one ankle crossed over the other), the back hand rests on its top
        lean -= f * h * .06
    cp = 0.0
    if _night_on("pgest") and pose in (None, "standing") and not body_ and not astride and not handlebar and not kneel \
            and not shoulder_ride and not getattr(inst, "reach", None) and not (getattr(inst, "attrs", None) or {}).get("inter") \
            and not (dress in ("gown", "robe")) and not big and not lean_:
        cp = 1.0
        torso_x -= f * h * .02
        lean += f * h * .014                      # the shoulders come back over the feet: an S, not a slant
    if body_ == "scared":
        lean -= f * h * .035                      # recoils, leaning back from the danger
    elif body_ in ("sad", "crying"):
        lean += f * h * .012                      # shoulders slump forward
    scx = torso_x + lean                          # shoulder centre (leans with gait / stoop)
    head_cx = scx + stoop * .8 + f * rx * .08
    head_cy = sh_y - neck_len - ry * .96
    if body_ in ("sad", "crying"):
        head_cx += f * rx * .3                    # the head hangs forward and down
        head_cy += ry * .28
    # body widths: men broad-shouldered, women narrower waist and fuller hips, children stubby
    if age == "child":
        sw, tw, hw = h * .125, h * .1, h * .1
    elif fem:
        sw, tw, hw = h * .108, h * .072, h * .098
    else:
        sw, tw, hw = h * .128, h * .094, h * .092
    if role_name == "knight":
        sw, tw = sw * 1.08, tw * 1.08
    ar = h * .034 * bulk * (1.15 if age == "child" else 1.0)
    lr = h * .045 * bulk * (1.1 if age == "child" else 1.0)
    waist_y = sh_y + (hip_y - sh_y) * .62

    def tcx(py):                                  # torso centre line at height py
        t = (py - sh_y) / max(1e-3, hip_y - sh_y)
        t = 0 if t < 0 else 1 if t > 1 else t
        return scx + (torso_x - scx) * t

    if steel:
        sky_, gnd_ = _env(cv, ctx, x, y, max(4.0, inst.w))
        L = _Steel(L, metal, sky_, gnd_)
    # ---- cape behind everything
    if cape:
        _pp(cv, "cape")
        cb = (hip_y + h * .02) if pose == "sitting" else y - h * (.02 if dress else .12)
        cw0, cw1 = sw * 1.0, h * (.2 if dress else .16)
        cx0 = scx - f * h * .02
        if _cape2() and pose != "sitting":
            # rule (night, cape2): the cape flows - the trailing side (away from the facing) lifts and flares out,
            # the hem is scalloped, folds run down from the shoulders and the lifted hem shows the darker lining
            import math as _m
            top_, H_ = sh_y + h * .01, cb - sh_y
            lb, tb = (cx0 + f * cw1 * 1.05, cb), (cx0 - f * (cw1 * 1.55 + h * .05), cb - H_ * .16)
            hem = []
            for i in range(1, 15):
                t = i / 15
                hem.append((lb[0] + (tb[0] - lb[0]) * t, lb[1] + (tb[1] - lb[1]) * t ** 1.6 - abs(_m.sin(t * _m.pi * 3)) * h * .012))
            tm = (cx0 - f * (cw1 * 1.3 + h * .03), top_ + H_ * .5)
            cpx, cpy = 2 * tm[0] - (tb[0] + cx0 - f * cw0) / 2, 2 * tm[1] - (tb[1] + top_) / 2
            trail = [((1 - t) ** 2 * tb[0] + 2 * (1 - t) * t * cpx + t * t * (cx0 - f * cw0), (1 - t) ** 2 * tb[1] + 2 * (1 - t) * t * cpy + t * t * top_)
                     for t in [i / 8 for i in range(9)]]
            cv.poly([(cx0 + f * cw0, top_), lb] + hem + trail, lambda px, py: L.shade(cape, (px - cx0) / (cw1 * 2.4), .05, .9))
            far_ = [q for q in hem if (q[0] - cx0) * -f > cw1 * .5]
            if len(far_) >= 2:
                up = [(q[0], q[1] - h * .02) for q in far_]
                cv.poly(far_ + [tb] + up[::-1], _tone(cape, .55))
            for k in (1, 2, 3):
                t = k / 3.0 - 1 / 6.0
                cv.capsule(cx0 + f * cw0 * (.6 - 1.2 * t), top_ + H_ * .2, lb[0] + (tb[0] - lb[0]) * t,
                           lb[1] + (tb[1] - lb[1]) * t ** 1.6 - h * .01, max(.5, h * .004), _tone(cape, .72))
        else:
            cv.poly([(cx0 - cw0, sh_y + h * .01), (cx0 + cw0, sh_y + h * .01), (cx0 + cw1, cb), (cx0 - cw1, cb)],
                    lambda px, py: L.shade(cape, (px - cx0) / (cw1 * 2), .1, .85))
        if role_name in ("king", "queen"):
            # rule: royal robe = red cape with a white fur (ermine) hem with black flecks
            cv.capsule(cx0 - cw1, cb - h * .015, cx0 + cw1, cb - h * .015, h * .022, (245, 245, 240))
            for k in range(-2, 3):
                cv.ellipse(cx0 + k * cw1 * .4, cb - h * .015, max(.5, h * .007), max(.5, h * .009), BLACK)
    sat = next((w for w in (A.get("wear") or []) if w.get("item") == "satchel"), None) if _night_on("props") else None
    bpc = None
    if R.get("backpack") is not None:
        bpc = R["backpack"] if R["backpack"] is not True else (pcol if pcol and main != "top" else (60, 110, 190))
        if bpc == shirt:
            bpc = (230, 120, 40)
        _pp(cv, "prop")
        lit_ellipse(cv, L, scx - f * sw * 1.05, sh_y + h * .13, h * .085, h * .14, bpc)

    # ---- hair that hangs behind the shoulders
    _pp(cv, "hair")
    if hat not in ("ninja", "helm") and role_name != "knight":
        _hair_back(cv, L, style, head_cx, head_cy, rx, ry, f, hair, sh_y, h)

    # ---- legs
    l1 = l2 = (h * legk - h * .045) * .502       # rule: thigh = shin, a hair longer than the straight leg so knees soften
    foot_u = h * .042 * (1.1 if age == "child" else 1.0)
    bs = 1.5 if R.get("big_shoes") else 1.0       # rule: clowns wear huge shoes
    shorts = R.get("shorts")

    def leg(s, front):
        col = pants if front else far(pants)
        skc = skin if front else far(skin)
        sc = shoes if front else far(shoes)
        hip = (torso_x + s * hw * .42, hip_y + h * .01 + (h * .018 * (1 if front else -1) * cp))
        if pose == "sitting":
            if shoulder_ride:
                # (night characters 3): legs hang almost straight down over the carrier's shoulders and chest
                knee = (hip[0] + f * l1 * .18, hip[1] + l1 * .95)
                foot = (knee[0] + f * l2 * .1, knee[1] + l2 * .95)
            elif astride:
                # rule: riding = astride: thigh angled down-forward along the flank, shin hanging, foot slightly back
                knee = (hip[0] + f * l1 * .6, hip[1] + l1 * .72)
                foot = (knee[0] - f * l2 * .12, knee[1] + l2 * .95)
            elif seated_on:
                # rule: sitting on a seat = thighs level forward, shins hang down to the floor
                knee = (hip[0] + f * l1 * .97 + s * h * .01, hip[1] - h * .015)
                foot = (knee[0] + f * h * .02, knee[1] + l2 * .97)
            else:
                # rule: sitting on the ground = knees drawn up, feet flat in front
                foot = (hip[0] + f * h * .32 + s * h * .02, y - h * .02)
                knee = _knee(hip, foot, l1, l2, f)
        elif kneel:
            if front:   # the near knee is up: thigh forward, shin straight down to a flat foot
                knee = (hip[0] + f * l1 * .92, hip[1] - h * .01)
                foot = (knee[0] + f * h * .01, y - h * .03)
            else:       # the far knee is on the ground, the shin lies back along it
                knee = (hip[0] - f * h * .01, y - h * .035)
                foot = (knee[0] - f * l2 * .9, y - h * .03)
        else:
            if pose == "running":
                # rule: running = near leg reaches forward with a bent knee, far leg kicks up behind
                foot = (x + f * h * .17, y - h * .03) if front else (x - f * h * .2, y - h * .17)
                if front:
                    knee = _knee(hip, foot, l1, l2, f)
                else:
                    knee = (hip[0] - f * h * .02, hip[1] + l1 * .97)
            elif pose == "walking":
                # rule: walking = scissor legs; the near leg steps forward, the far leg pushes off behind
                foot = (x + f * h * .1, y - h * .035) if front else (x - f * h * .085, y - h * .045)
                if _night_on("pgest"):
                    # pgest walk: a longer stride - the near heel strikes ahead, the far foot pushes off behind
                    # on its toe, heel lifted, knee bent
                    foot = (x + f * h * .13, y - h * .035) if front else (x - f * h * .11, y - h * .07)
                knee = _knee(hip, foot, l1, l2, f)
            elif ppose and pose == "kicking" and front:
                # rule (night): kicking = the near leg swung forward, foot up at the ball
                foot = (x + f * h * .24, y - h * .14)
                knee = _knee(hip, foot, l1, l2, f)
            elif ppose and pose == "yoga" and front:
                # rule (night): yoga tree pose = the near foot pressed to the other knee, knee pointing out
                knee = (hip[0] + f * h * .13, hip[1] + l1 * .55)
                foot = (hip[0] + f * h * .01, hip[1] + l1 * .95)
            elif ppose and pose == "climbing":
                # rule (night): climbing = one knee drawn up high, the other leg reaching down for a foothold
                foot = (x + f * h * .07, y - h * .25) if front else (x - f * h * .02, y - h * .02)
                knee = _knee(hip, foot, l1, l2, f) if not front else (hip[0] + f * h * .13, hip[1] + l1 * .3)
            elif ppose and pose == "jumping":
                foot = (x + s * h * .04 - f * h * .06, y - h * .06)
                knee = (hip[0] + f * h * .1, hip[1] + l1 * .7)
            elif dancing_ and front:
                # rule (night): the dancing near leg points forward and up on its toe
                foot = (x + f * h * .15, y - h * .11)
                knee = _knee(hip, foot, l1, l2, f)
            elif lean_:
                # leaning: both feet forward of the hips, the near ankle crossed over the far one
                foot = (x + f * h * .05, y - h * .035) if front else (x + f * h * .09, y - h * .035)
                knee = _knee(hip, foot, l1, l2, f)
            elif cp:
                # contrapposto: the weight leg plants under the head, the free leg steps out and forward, heel lifted
                foot = (x + f * h * .075, y - h * .05) if front else (x - f * h * .02, y - h * .035)
                knee = _knee(hip, foot, l1, l2, f)
            else:
                foot = (x + s * h * .05 + (f * h * .012 if front else 0), y - h * .035)
                knee = _knee(hip, foot, l1, l2, f)
        _pp(cv, "metal" if role_name == "knight" else "bottom")
        if shorts:
            _pp(cv, "skin")
            _taper(cv, L, knee[0], knee[1], foot[0], foot[1], lr * .8, lr * .62, skc)
            _taper(cv, L, hip[0], hip[1], knee[0], knee[1], lr * 1.12, lr * .85, skc)
            _pp(cv, "bottom")
            mk = (hip[0] + (knee[0] - hip[0]) * .6, hip[1] + (knee[1] - hip[1]) * .6)
            _taper(cv, L, hip[0], hip[1], mk[0], mk[1], lr * 1.2, lr * 1.08, col)
        else:
            shin_c = col
            _taper(cv, L, knee[0], knee[1], foot[0], foot[1], lr * .88, lr * .72, shin_c)
            _taper(cv, L, hip[0], hip[1], knee[0], knee[1], lr * 1.15, lr * .9, col)
            if big and pose != "sitting":
                # rule: trouser crease = a soft fold at the knee
                cv.capsule(knee[0] - f * lr * .3, knee[1] - lr * .4, knee[0] + f * lr * .2, knee[1] + lr * .3, max(.5, lr * .1),
                           scale(col, .8), alpha=.6)
        if R.get("boots"):
            # rule: boots = the shoe colour runs up the shin, a clear "costume" cue (cowboy, pirate, firefighter)
            _pp(cv, "shoes" if role_name != "knight" else "metal")
            bk = (knee[0] + (foot[0] - knee[0]) * .4, knee[1] + (foot[1] - knee[1]) * .4)
            _taper(cv, L, bk[0], bk[1], foot[0], foot[1], lr * 1.0, lr * .85, sc)
        _pp(cv, "shoes" if role_name != "knight" else "metal")
        _shoe(cv, L, foot[0], foot[1], foot_u, f, sc, bs)
        if role_name == "knight" and _night_on("pknight"):
            # rule (wave 13 figures, pknight): plate legs = a round knee cop (poleyn) on each knee
            lit_ellipse(cv, L, knee[0] + f * lr * .25, knee[1], lr * 1.12, lr * 1.0, col if front else far(col))
        if front and shoulder_ride:
            # (night characters 3, shoulders): the rider is drawn behind the carrier (so his head is in front of her
            # body); her near leg is drawn again over his chest by the carrier (see below)
            inst._ride_leg = (hip, knee, foot, lr, col, skc, sc, foot_u, bool(shorts), bool(R.get("boots")))
        return knee, foot

    pb = getattr(inst, "picnic_blanket", None)
    if pb is not None and _night_on("picnic"):
        # rule (night): a picnic = a red-and-white checked blanket on the grass under everyone (drawn first)
        bx0, bx1, by_, bd = pb
        top_, bot_ = by_ - bd * .5, by_ + bd * .5
        sk_ = (bx1 - bx0) * .08
        nx_, ny_ = 8, 3
        for i_ in range(nx_):
            for j_ in range(ny_):
                u0, u1 = i_ / nx_, (i_ + 1) / nx_
                v0, v1 = j_ / ny_, (j_ + 1) / ny_
                def P_(u, v):
                    return (bx0 + sk_ * (1 - v) + (bx1 - bx0 - sk_ * (1 - v) * 2) * u, top_ + (bot_ - top_) * v)
                c_ = (205, 50, 55) if (i_ + j_) % 2 == 0 else (246, 240, 232)
                cv.poly([P_(u0, v0), P_(u1, v0), P_(u1, v1), P_(u0, v1)], c_)
    if pose == "sitting" and shoulder_ride:
        pass
    elif pose == "sitting":
        _ground_shadow(cv, x + f * h * .05, y if (not seated_on or stool) else y + h * .02, h * .16, h * .025)
        if stool:
            # rule (night): at a table with no chair named, a person sits on a plain wooden stool
            wc = (150, 105, 65)
            for s_ in (-1, 1):
                cv.capsule(torso_x + s_ * h * .055, hip_y + h * .04, torso_x + s_ * h * .07, y - h * .005, max(.6, h * .011), scale(wc, .8))
            lit_ellipse(cv, L, torso_x, hip_y + h * .035, h * .085, h * .018, wc)
    else:
        _ground_shadow(cv, x, y, h * .15, h * .024)
    leg(-f, False)
    # pelvis joins the legs (same cloth as the trousers)
    _pp(cv, "metal" if role_name == "knight" else "bottom")
    if not (dress and pose != "sitting"):
        pc = pants
        pel = [(torso_x - hw * .98, hip_y - h * .04), (torso_x + hw * .98, hip_y - h * .04), (torso_x + hw, hip_y + h * .04),
               (torso_x + hw * .3, hip_y + h * .075), (torso_x - hw * .3, hip_y + h * .075), (torso_x - hw, hip_y + h * .04)]
        if cp:
            pel = [(px_, py_ + h * .018 * f * (px_ - torso_x) / hw) for px_, py_ in pel]   # weight hip up, free hip down
        cv.poly(pel, lambda px, py: L.shade(pc, (px - torso_x) / (hw * 1.6), .15, .95))
    knee_n, foot_n = leg(f, True)
    _pp(cv, "metal" if role_name == "knight" else "top" if dress else "bottom")
    if pose == "sitting" and not astride and (skirt or dress in ("gown", "robe")):
        # rule: a seated skirt/robe drapes over the thighs to the knees
        sc_ = pants if not dress else shirt
        cv.poly([(torso_x - hw * 1.05, hip_y - h * .05), (torso_x + hw * 1.05, hip_y - h * .05),
                 (knee_n[0] + f * lr * 1.3, knee_n[1] - lr * 1.3), (knee_n[0] + f * lr * 1.2, knee_n[1] + lr * 1.6),
                 (torso_x - f * hw, hip_y + h * .06)], lambda px, py: L.shade(sc_, 0, -.2, .95))
    if pose != "sitting":
        if skirt:
            # rule: skirt = A-line from the waist to above the knee with a gently curved hem and soft folds
            top_y, hem_y = waist_y + h * .02, y - h * .26
            sw0, sw1 = tw * 1.08, hw * 1.55
            pts = [(torso_x - sw0, top_y), (torso_x + sw0, top_y)]
            for k in range(7):
                t = k / 6
                pts.append((torso_x + sw1 - t * sw1 * 2, hem_y + math.sin(t * math.pi) * h * .015))
            cv.poly(pts, lambda px, py: L.shade(pants, (px - torso_x) / (sw1 * 1.4), .1, .95))
            if big or h > 50:
                for k in (-1, 1):
                    cv.capsule(torso_x + k * sw0 * .4, top_y + h * .03, torso_x + k * sw1 * .55, hem_y - h * .005, max(.5, h * .004),
                               scale(pants, .8), alpha=.55)
        if dress == "gown":
            # rule: gown = bell skirt from the waist to the floor, flaring wider than the shoulders, with folds
            gw = h * .2
            pts = [(torso_x - tw, waist_y), (torso_x + tw, waist_y), (torso_x + gw * .8, y - h * .2), (torso_x + gw, y - h * .01)]
            for k in range(1, 6):
                t = k / 6
                pts.append((torso_x + gw - t * gw * 2, y - h * .01 + math.sin(t * math.pi * 3) * h * .008))
            pts += [(torso_x - gw, y - h * .01), (torso_x - gw * .8, y - h * .2)]
            cv.poly(pts, lambda px, py: L.shade(shirt, (px - torso_x) / (gw * 1.8), .1, .9))
            for k in (-1, 0, 1):
                cv.capsule(torso_x + k * tw * .5, waist_y + h * .05, torso_x + k * gw * .62, y - h * .03, max(.5, h * .005),
                           scale(shirt, .78), alpha=.55)
            cv.capsule(torso_x - gw, y - h * .02, torso_x + gw, y - h * .02, h * .02, L.shade(scale(shirt, .85), 0, .3, .9))
        elif dress == "robe":
            # rule: robe = one long cloth from shoulders to the ankles, only the shoe tips show
            rw = h * .16
            cv.poly([(scx - sw * .9, sh_y + h * .03), (scx + sw * .9, sh_y + h * .03),
                     (torso_x + rw, y - h * .03), (torso_x - rw, y - h * .03)],
                    lambda px, py: L.shade(shirt, (px - torso_x) / (rw * 1.8), .05, .9))
            cv.capsule(torso_x + f * rw * .2, waist_y, torso_x + f * rw * .35, y - h * .05, max(.5, h * .005), scale(shirt, .75), alpha=.6)
        elif dress == "tutu":
            # rule: tutu = a wide flat flared disc at the hips (ballerina)
            cv.ellipse(torso_x, hip_y - h * .01, h * .17, h * .05, L.shade(lighter(shirt, .3), 0, -.3, .9))
            cv.ellipse(torso_x, hip_y + h * .01, h * .15, h * .035, L.shade(shirt, 0, .3, .9))

    # ---- arms
    if R.get("puff"):
        sleeves = False
    sleeve_c = coat or (vest and shirt) or shirt
    if role_name == "knight":
        sleeve_c = metal
    ua, fa = h * .16, h * .14                    # upper arm / forearm lengths

    act_ = (getattr(inst, "attrs", None) or {}).get("action") if _night_on("pact") and not astride and not handlebar else None
    if getattr(inst, "play_wave", False):
        act_ = "wave"                             # (pplay) one of a playing group waves to the others
    gtr_ = None
    if hand_item in ("guitar", "banjo") and _night_on("pguitar") and not holding:
        # rule (wave 13 figures, pguitar): the guitar lies across the body - its body at the hip on the near side,
        # the neck rising diagonally forward-up toward the fretting hand
        seated_ = pose == "sitting"
        gb_ = (torso_x + f * h * .02, (hip_y - h * .03) if not seated_ else (hip_y - h * .06))
        gn_ = (gb_[0] + f * h * .36, gb_[1] - h * .2)
        gtr_ = dict(kind=hand_item, body=gb_, neck=gn_, strum=(gb_[0] - f * h * .005, gb_[1] - h * .02),
                    fret=(gb_[0] + (gn_[0] - gb_[0]) * .82, gb_[1] + (gn_[1] - gb_[1]) * .82),
                    col=_named(A.get("prop_color")) or ((205, 135, 60) if hand_item == "guitar" else (225, 210, 180)))
        hand_item = None
    # (wave 13 figures, pidle): idle standing people don't all hold the same mannequin arms - a hand on the hip or hands
    # in the pockets for some (picked from the instance number, so it never shifts the other random choices); groups
    # of identical figures stop reading as a lineup of clones
    idle_, idle_front = None, True
    if cp and not hand_item and not holding and not act_ and _night_on("pidle") and age != "baby":
        k_ = (getattr(inst, "k", 0) * 2654435761 + int(x * 7)) % 100
        idle_ = "hip" if k_ < 22 else "pockets" if k_ < 40 else None
        idle_front = k_ % 2 == 0
    if act_ in ("wave", "point") and hand_item == "cane":
        hand_item = None                          # the waving / pointing hand lets go of the old-age cane

    def arm_angles(s, front):
        """(upper, fore) bone angles; 0 = hanging straight down, positive = toward +x."""
        if body_ == "sad":
            return s * .02 + f * .04, f * .06      # arms hang limp, close to the body
        if body_ == "crying":
            return (f * .25, f * 2.75) if front else (f * .15, f * 2.65)   # both hands up to the face
        if body_ == "angry" and pose == "sitting":
            return s * .12, -s * 1.45 + f * .1     # seated: arms folded across the chest
        if body_ == "angry":
            return s * .75, -s * 1.35             # fists on the hips, elbows out (arms akimbo)
        if body_ == "scared":
            return (f * .95, f * 2.5) if front else (f * .75, f * 2.35)    # hands up in front, palms out
        if body_ == "surprised":
            return s * .55, s * 2.85              # hands flung up beside the head
        if body_ == "joy":
            return s * 2.7, s * 2.95              # both arms thrown up in a V
        if act_ == "wave" and front:
            # rule (wave 13 figures, pact): waving = the near arm raised, elbow out at shoulder height, forearm upright,
            # open hand beside the head (the verb was parsed but people ignored it)
            return f * 2.0, f * 2.95
        if act_ == "point" and front:
            # rule (pact): pointing = the near arm straight out and up toward what is pointed at
            return f * 2.05, f * 2.15
        if act_ == "drink" and front and not big:
            # rule (pact): drinking = the near hand (and the cup in it) at the mouth
            return f * .3, f * 2.8
        if handlebar:
            return f * .75, f * 1.35              # rule: on a bike the arms reach forward to the handlebar
        if astride:
            return f * .45, f * 1.3               # rule: on a horse the hands hold the reins in front
        if front and holding in ("umbrella", "kite", "balloon", "flag"):
            return f * .55, f * 2.35              # rule: an umbrella/kite string is held up in front at shoulder height
        if holding and holding not in ("umbrella", "kite", "balloon", "flag"):
            return (f * .2, f * 1.75) if front else (f * .12, f * 1.6)   # rule: small things (a book) held at chest height
        if front and hand_item == "cane" and pose == "walking" and _night_on("pcane"):
            return f * .3, f * .45                # (pcane) the cane hand stays on the cane while walking
        if pose == "running":
            # rule: running arms pump with 90-degree elbows, opposite to the legs
            return (-f * .7, f * .9) if front else (f * .6, f * 2.2)
        if pose == "walking" and _night_on("pgest"):
            # rule (wave 13 figures, pgest walk): the arms swing against the legs - near hand well behind the hip,
            # far hand forward past the belly - or both hands meet at the crotch in 3/4 view ("hands clasped")
            return (-f * .6, -f * .4) if front else (f * .45, f * .85)
        if pose == "walking":
            return (-f * .3, -f * .05) if front else (f * .3, f * .6)
        if pose == "sitting":
            return f * .12, f * 1.05              # rule: seated hands rest on the lap
        if pose == "arms_up":
            # rule: dancer: both arms raised in an arch above the head
            return s * 2.8, -s * 2.25
        if front and hand_item in ("sword", "cutlass", "sceptre", "flask", "ninja_sword"):
            return f * .3, f * 1.45               # rule: the near arm bends forward to hold a raised prop
        if front and hand_item in ("staff", "pitchfork", "broom"):
            return f * .3, f * 1.1
        if front and hand_item == "cane":
            return f * .3, f * .45
        if front and hand_item == "briefcase":
            return f * .05, f * .05
        if hand_item == "knitting":
            return (f * .25, f * 1.95) if front else (f * .15, f * 1.8)   # both hands together in front of the chest
        if front and hand_item == "letter":
            return f * .55, f * 2.2
        if front and hand_item == "ladle":
            return f * .45, f * 1.25
        if front and hand_item == "rod":
            return f * .5, f * 1.6
        if hand_item == "jumprope":
            return (f * .35 + s * .5, s * .9) if True else None
        if front and hand_item == "paperplane":
            return -f * .3, f * 2.8   # cocked back over the shoulder
        if ppose and pose == "kicking":
            return (f * .5, f * .9) if not front else (-f * .45, -f * .2)   # arms swing against the kick
        if ppose and pose in ("climbing",):
            return (s * .6 + f * 2.5, s * .2 + f * 2.8) if front else (f * 2.7, f * 3.0)   # both hands up on the trunk
        if ppose and pose == "yoga":
            return s * 2.85, -s * 2.6   # palms together above the head
        if ppose and inst.pose == "meditating":
            return s * .35 + f * .15, s * 1.2 + f * .3   # hands resting on the knees
        if not front and getattr(inst, "dance_up", False):
            return -f * 2.5, -f * 2.9   # a partner dance: the far arm flung up
        if front and hand_item == "pillow":
            return f * 2.6, f * 2.9   # swung up overhead
        if front and hand_item == "bubbles":
            return f * .35, f * 2.6   # the wand at the lips
        if front and hand_item == "lasso":
            return f * 2.7, f * 3.0
        if idle_ == "hip" and (front == idle_front):
            return s * .75, -s * 1.35             # (pidle) one hand on the hip, elbow out
        if idle_ == "pockets":
            return s * .06 - f * .1, s * .02 + f * .12   # (pidle) hands in the pockets: forearms tucked, no hands
        # rule: relaxed arms hang slightly away from the body, elbows soft, hands a little forward
        if big:
            return s * .04 - f * .03, s * .0 + f * .16   # close up: arms rest nearer the body
        return s * .1 - f * .05, s * .04 + f * .2

    def arm(s, front):
        col_sleeve = sleeve_c if front else far(sleeve_c)
        col_skin = skin if front else far(skin)
        if role_name == "knight":
            col_skin = scale(metal, .85) if front else far(metal)
        elif role_name == "ninja":
            col_skin = BLACK
        a1, a2 = arm_angles(s, front)
        sho = (scx + s * (sw - ar * 1.05), sh_y + h * .012 + ar - s * f * h * .012 * cp)
        rch = (getattr(inst, "reach", None) or {}).get("front" if front else "back")
        if rch is not None and _night_on("inter"):
            # rule (night): reaching for a point (handing something over, an arm round a friend): two-bone IK,
            # elbow dropping below the line
            a1, a2 = _reach(sho, rch, ua, fa + ar * .75)
        if lean_ and not front and lean_.get("pt"):
            a1, a2 = _reach(sho, lean_["pt"], ua, fa + ar * .75)   # the back hand rests on the rail / trunk
        if gtr_ is not None:
            # (pguitar) the near hand strums over the sound hole, the far hand frets near the end of the neck
            a1, a2 = _reach(sho, gtr_["strum"] if front else gtr_["fret"], ua, fa + ar * .75)
        elb = _seg(sho, ua, a1)
        wri = _seg(elb, fa, a2)
        wide = 1.3 if dress == "robe" else 1.0
        _pp(cv, "metal" if role_name == "knight" else "arm" if (front and _night_on("pinner")) else "coat" if coat else "top")
        if R.get("puff"):
            lit_ellipse(cv, L, sho[0], sho[1], ar * 1.7, ar * 1.55, col_sleeve)   # rule: princess puff sleeves
        if sleeves:
            _taper(cv, L, elb[0], elb[1], wri[0], wri[1], ar * .98 * wide, ar * .82 * wide, col_sleeve)
            _taper(cv, L, sho[0], sho[1], elb[0], elb[1], ar * 1.15 * wide, ar * 1.0 * wide, col_sleeve)
            if big:
                # rule: sleeve fold at the elbow crease + a darker cuff
                cv.capsule(elb[0] - ar * .5, elb[1] - ar * .2, elb[0] + ar * .5, elb[1] + ar * .2, max(.5, ar * .12),
                           scale(col_sleeve, .78), alpha=.6)
                cv.capsule(wri[0] - (wri[0] - elb[0]) * .12, wri[1] - (wri[1] - elb[1]) * .12, wri[0], wri[1], ar * .85 * wide,
                           L.shade(scale(col_sleeve, .9), 0, 0, .8))
        else:
            _pp(cv, "metal" if role_name == "knight" else "skin")
            _taper(cv, L, elb[0], elb[1], wri[0], wri[1], ar * .9, ar * .72, col_skin)
            mid = (sho[0] + (elb[0] - sho[0]) * .45, sho[1] + (elb[1] - sho[1]) * .45)
            _taper(cv, L, mid[0], mid[1], elb[0], elb[1], ar * .98, ar * .9, col_skin)
            _pp(cv, "metal" if role_name == "knight" else "arm" if (front and _night_on("pinner")) else "coat" if coat else "top")
            _taper(cv, L, sho[0], sho[1], mid[0], mid[1], ar * 1.16, ar * 1.08, col_sleeve)
        if front and big and _night_on("pbust") and abs(a1) < .7 and abs(a2) < 1.0 and role_name != "knight":
            # rule (pbust): an arm hanging in front of the body gets an inner contour line toward the torso - the same
            # cloth on both sides otherwise merges into one slab (pixel-art "inner outline")
            ic = scale(col_sleeve if sleeves else col_skin, .52)
            ox_, oy_ = -s * ar * .92, 0
            for a_, b_ in ((sho, elb), (elb, wri)):
                cv.capsule(a_[0] + ox_, a_[1] + ar * .6 + oy_, b_[0] + ox_ * .9, b_[1], max(.5, ar * .1), ic)
        if role_name == "knight" and _night_on("pknight"):
            # rule (pknight): a knight's arm = plate - a big rounded pauldron capping the shoulder and an elbow cop,
            # so the figure reads as armour, not as a robot on sticks
            mc_ = metal if front else far(metal)
            lit_ellipse(cv, L, elb[0], elb[1], ar * 1.05, ar * .95, mc_)
            lit_ellipse(cv, L, sho[0] + s * ar * .25, sho[1] - ar * .15, ar * 1.75, ar * 1.45, mc_)
            cv.capsule(sho[0] - ar * 1.3 + s * ar * .25, sho[1] + ar * .55, sho[0] + ar * 1.3 + s * ar * .25, sho[1] + ar * .55,
                       max(.5, ar * .14), scale(mc_, .6))
        hand_c = col_skin if role_name != "knight" else scale(metal, .8)
        if R.get("mittens"):
            hand_c = R["mittens"] if front else far(R["mittens"])
        hx2, hy2 = _seg(wri, ar * .75, a2)
        skin_ids(True)
        _pp(cv, "metal" if role_name == "knight" else "prop" if R.get("mittens") else "skin")
        built_ = ar >= 2.4 and _night_on("phand") and idle_ != "pockets" and not (front and act_ == "wave") \
            and not R.get("mittens") and role_name != "knight"
        if built_:
            _build_hand(cv, L, wri, a2, ar, hand_c, f if front else -f, front,
                        gesture="point" if front and act_ == "point" and _gest_on() else None)
        elif idle_ != "pockets":
            lit_ellipse(cv, L, hx2, hy2, ar * 1.0, ar * 1.12, hand_c, rot=a2 * -.3)
        if front and act_ == "wave":
            # rule (pact): a waving hand is an OPEN hand - fingers fanned up, thumb out (a ball reads as a fist)
            for k_ in (-1, -.35, .35, 1):
                ang = math.pi + k_ * .38
                cv.capsule(hx2, hy2, hx2 + math.sin(ang) * ar * 1.9, hy2 + math.cos(ang) * ar * 1.9, max(.5, ar * .3), hand_c)
            cv.capsule(hx2, hy2, hx2 - f * ar * 1.4, hy2 - ar * .3, max(.5, ar * .3), hand_c)
        if idle_ != "pockets" and not (front and act_ == "wave") and role_name not in ("knight", "ninja"):
            from ..rig import glyphs as _gly   # wave 16 (glyphs): the hand symbol for its size row, restamped after the finish
            _gly.hand(cv, hx2, hy2, h, ar, col=hand_c if R.get("mittens") else None, front=f if front else -f)
        if big and not built_:
            # rule: close up, the hand gets a thumb on the front edge
            tx_, ty_ = hx2 + f * ar * .75, hy2 - ar * .3
            lit_ellipse(cv, L, tx_, ty_, ar * .38, ar * .5, hand_c, rot=f * .5)
        skin_ids(False)
        _pp(cv, None)
        return hx2, hy2

    arm(-f, False)

    # ---- torso: shoulders rounded, chest tapering to the waist, out again at the hips
    # rule: shoulders slope down from the neck (trapezius) into a rounded deltoid, never a square corner
    prof = [(-h * .016, rx * .42), (-h * .006, sw * .55), (h * .008, sw * .82), (h * .028, sw * .97), (h * .055, sw), (h * .11, sw * .94),
            ((waist_y - sh_y), tw), ((hip_y - sh_y) + h * .03, hw)]
    if big and _night_on("pbust") and role_name != "knight":
        # rule (wave 13 figures, pbust): close up, the shoulders slope from the neck (trapezius) down to a rounded
        # deltoid - a flat top line from neck to arm reads as a cardboard box
        prof[:5] = [(-h * .03, rx * .44), (-h * .02, sw * .55), (-h * .004, sw * .78), (h * .022, sw * .95), (h * .055, sw)]
    if age == "child":
        prof[-2] = ((waist_y - sh_y), tw * 1.02)
    prof_r, prof_l = prof, prof
    if cp and _night_on("fsvc2d") and len(prof) >= 8:
        # (wave 16 form, figures.md 15 straight against curve + 13 contrapposto) the weight side is the SQUASH side: the hip
        # rises toward the ribs, the waist pinches in and the hip swings out (a curve); the free side is STRETCHED: one
        # nearly straight line from the ribs down to the hip (a mirrored hourglass is the mannequin tell)
        sq = [(d, w) for d, w in prof]
        st = [(d, w) for d, w in prof]
        sq[-2] = (prof[-2][0], prof[-2][1] * .9)
        sq[-1] = (prof[-1][0], prof[-1][1] * 1.06)
        st[-2] = (prof[-2][0], (prof[-3][1] + prof[-1][1]) * .5 * .99)
        st[-1] = (prof[-1][0], prof[-1][1] * .97)
        ws = -f                                   # the weight leg is the far one (pgest): screen side -f
        prof_r, prof_l = (sq, st) if ws > 0 else (st, sq)
    right = [(tcx(sh_y + dy) + w, sh_y + dy) for dy, w in prof_r]
    left = [(tcx(sh_y + dy) - w, sh_y + dy) for dy, w in prof_l][::-1]
    t_pts = right + left
    if cp:
        # contrapposto: shoulder line tilts down toward the weight leg, hip line up toward it (counter-tilt)
        def _tilt(px_, py_):
            t = (py_ - sh_y) / max(1e-3, hip_y - sh_y)
            if t < .62:
                return py_ - h * .012 * f * (px_ - scx) / sw * max(0, 1 - t / .62)
            return py_ + h * .018 * f * (px_ - torso_x) / hw * min(1, (t - .62) / .38)
        t_pts = [(px_, _tilt(px_, py_)) for px_, py_ in t_pts]
    tx0 = scx

    def width_at(py):
        for (d0, w0), (d1, w1) in zip(prof, prof[1:]):
            if py - sh_y <= d1:
                t = (py - sh_y - d0) / max(1e-3, d1 - d0)
                return w0 + (w1 - w0) * max(0, min(1, t))
        return prof[-1][1]

    def torso_col(px, py):
        base = shirt
        if stripes == "pirate":
            # rule: pirate = bold horizontal red/white stripes on the shirt
            base = shirt if int((py - sh_y) / max(1.2, h * .035)) % 2 == 0 else (200, 40, 45)
        elif stripes == "lamellar" and int((py - sh_y) / max(1.5, h * .032)) % 2 == 1 and py - sh_y > h * .02:
            # rule (night characters 2): lamellar armour = rows of plates, every other row a shade darker, gold lacing
            u_ = (px - tcx(py)) / max(1.5, h * .045)
            base = (205, 165, 70) if abs(u_ - round(u_)) < .12 else scale(shirt, .72)
        elif stripes == "reflect" and abs((py - sh_y) - h * .2) < h * .018:
            base = (235, 235, 210)               # rule: firefighter coat = reflective silver band round the middle
        elif stripes == "jersey" and abs((px - tcx(py)) - f * h * .0) < h * .012:
            base = WHITE if sum(shirt) < 600 else (40, 40, 46)   # rule: athlete jersey = a contrasting centre stripe
        elif R.get("camo"):
            n = fbm(px * 6.0 / max(h, 1), py * 6.0 / max(h, 1), 2)
            base = scale(shirt, .7) if n > .58 else ((150, 140, 95) if n < .4 else shirt)
        elif R.get("dots"):
            u, v = (px - tx0) / max(1, h * .07), (py - sh_y) / max(1, h * .07)
            if (u - round(u)) ** 2 + (v - round(v)) ** 2 < .1:
                base = (220, 40, 40) if (round(u) + round(v)) % 2 else (40, 120, 210)
        elif R.get("plaid"):
            if int((px - tx0) / max(1, h * .03)) % 2 == 0 or int((py - sh_y) / max(1, h * .03)) % 2 == 0:
                base = scale(shirt, .75)
        u = (px - tcx(py)) / max(1e-3, width_at(py) * 1.1)
        u = -1 if u < -1 else 1 if u > 1 else u
        v = -.35 + .5 * (py - sh_y) / max(1, hip_y - sh_y)
        return L.shade(base, u, v, math.sqrt(max(.05, 1 - u * u)))
    _pp(cv, "metal" if role_name == "knight" else "top")
    cv.poly(t_pts, torso_col)
    if big and not R.get("armour") and role_name not in ("knight",):
        # rule: cloth folds = soft darker creases from the near armpit toward the waist and pull lines at the belt
        fc = scale(shirt, .8)
        for k in (0, 1):
            ax_, ay_ = tcx(sh_y + h * .12) + f * sw * (.7 - k * .12), sh_y + h * (.12 + k * .05)
            cv.capsule(ax_, ay_, tcx(waist_y) + f * tw * (.25 - k * .2), waist_y + h * (.02 + k * .03), max(.5, h * .004), fc, alpha=.5)
        cv.capsule(tcx(sh_y + h * .14) - f * sw * .75, sh_y + h * .13, tcx(waist_y) - f * tw * .45, waist_y, max(.5, h * .004), fc, alpha=.4)
    if not skirt and not dress:
        if pose != "sitting":
            # waistband where shirt meets trousers
            wt_ = h * .017 * cp * f       # contrapposto: the belt follows the hip tilt
            _pp(cv, "metal" if role_name == "knight" else "bottom")
            cv.capsule(torso_x - hw * .95, hip_y - h * .035 - wt_, torso_x + hw * .95, hip_y - h * .035 + wt_, h * .014,
                       L.shade(pants, 0, -.2, .9))
    _pp(cv, "top")
    if R.get("suit"):
        # rule: suit = dark jacket with a white shirt V and lapels
        vx = tx0 + f * h * .005
        cv.poly([(tx0 - h * .045, sh_y + h * .0), (tx0 + h * .045, sh_y + h * .0), (vx, sh_y + h * .15)], WHITE)
        for s_ in (-1, 1):
            cv.poly([(tx0 + s_ * h * .045, sh_y), (tx0 + s_ * h * .06, sh_y + h * .03), (vx + s_ * h * .005, sh_y + h * .15)],
                    scale(shirt, .75))
    elif coat:
        # rule: lab/doctor coat = long white coat to the knees, open down the front over a coloured shirt
        cb = (hip_y + h * .02) if pose == "sitting" else y - h * .26
        cw = hw * 1.45
        _pp(cv, "coat")
        cv.poly([(tx0 - sw * 1.02, sh_y + h * .02), (tx0 + sw * 1.02, sh_y + h * .02), (tx0 + cw, cb), (tx0 - cw, cb)],
                lambda px, py: L.shade(coat, (px - tx0) / (cw * 1.8), 0, .9))
        ox = tx0 + f * h * .025
        _pp(cv, "top")
        cv.poly([(ox - h * .03, sh_y + h * .0), (ox + h * .03, sh_y + h * .0), (ox + h * .012, hip_y - h * .02),
                 (ox - h * .012, hip_y - h * .02)], L.shade(shirt, 0, 0, .95))
        _pp(cv, "coat")
        cv.capsule(ox, hip_y - h * .02, ox, cb, max(.5, h * .006), scale(coat, .75))
        if big:   # lapels
            for s_ in (-1, 1):
                cv.poly([(ox + s_ * h * .03, sh_y), (ox + s_ * h * .055, sh_y + h * .04), (ox + s_ * h * .014, sh_y + h * .11)],
                        scale(coat, .86))
    elif vest:
        _pp(cv, "vest")
        for s in (-1, 1):
            cv.poly([(tx0 + s * sw * .95, sh_y + h * .03), (tx0 + s * h * .025, sh_y + h * .05),
                     (tx0 + s * h * .03, hip_y - h * .02), (torso_x + s * hw, hip_y - h * .02)], L.shade(vest, s * .4, 0, .9))
    elif tabard:
        # rule: knight's tabard = a coloured tunic over the armour, with a light cross
        _pp(cv, "tabard")
        if _night_on("pknight2"):
            # (wave 14 figures2, pknight2) the tabard is cloth on a body: narrow at the shoulders, cinched by a sword
            # belt, flaring below it into a skirt that hangs in 3 tubular folds with a wavy hem (each fold lit as a
            # cylinder), a split at the front showing the steel between the legs
            hem_y = y - h * .3
            bx0, bx1 = tw * .98, hw * 1.35
            top_pts = [(tx0 - sw * .7, sh_y + h * .035), (tx0 + sw * .7, sh_y + h * .035), (tcx(waist_y) + tw * .92, waist_y),
                       (tcx(waist_y) - tw * .92, waist_y)]
            cv.poly(top_pts, lambda px, py: L.shade(tabard, (px - tcx(py)) / (sw * 1.3), -.1, .9))
            nf = 3
            skirt_ = [(torso_x - tw * .92, waist_y), (torso_x + tw * .92, waist_y)]
            for k in range(nf * 4 + 1):
                t = k / (nf * 4)
                skirt_.append((torso_x + bx1 - t * 2 * bx1, hem_y + math.sin(t * nf * 2 * math.pi) * h * .008 + abs(t - .5) * h * .02))

            def skirt_col(px, py):
                u = (px - torso_x) / bx1
                ph = (u + 1) / 2 * nf * 2 * math.pi    # folds: the normal swings round each tube
                return L.shade(tabard, max(-1, min(1, u * .6 + math.sin(ph) * .45)), .05, .85)
            cv.poly(skirt_, skirt_col)
            sp_ = torso_x + f * tw * .12      # the front split
            cv.poly([(sp_ - h * .008, hem_y - h * .07), (sp_ + h * .008, hem_y - h * .07), (sp_ + h * .02, hem_y + h * .01),
                     (sp_ - h * .02, hem_y + h * .01)], L.shade(metal, 0, .2, .8))
            _pp(cv, "mark")
            cv.capsule(tcx(waist_y) - tw * 1.0, waist_y, tcx(waist_y) + tw * 1.0, waist_y, max(.6, h * .013), (70, 45, 30))
            cv.ellipse(tcx(waist_y) + f * tw * .2, waist_y, max(.6, h * .012), max(.6, h * .011), (200, 160, 60))
        else:
            cv.poly([(tx0 - sw * .78, sh_y + h * .04), (tx0 + sw * .78, sh_y + h * .04), (torso_x + tw * 1.1, y - h * .33),
                     (torso_x - tw * 1.1, y - h * .33)], lambda px, py: L.shade(tabard, (px - tx0) / (sw * 1.6), 0, .9))
        _pp(cv, "mark")
        cv.capsule(tx0, sh_y + h * .07, (tx0 + tcx(waist_y)) / 2 if _night_on("pknight2") else torso_x,
                   (waist_y - h * .015) if _night_on("pknight2") else y - h * .37, max(.6, h * .016), (240, 230, 200))
        cv.capsule(tx0 - tw * .8, sh_y + h * .14, tx0 + tw * .8, sh_y + h * .14, max(.6, h * .016), (240, 230, 200))
    elif R.get("overalls"):
        # rule: overalls = denim bib on the chest with two straps over the shoulders
        _pp(cv, "bottom")
        cv.poly([(tx0 - h * .06, sh_y + h * .1), (tx0 + h * .06, sh_y + h * .1), (torso_x + hw, hip_y + h * .03),
                 (torso_x - hw, hip_y + h * .03)], L.shade(pants, 0, 0, .95))
        for s in (-1, 1):
            cv.capsule(tx0 + s * h * .05, sh_y + h * .11, tx0 + s * h * .07, sh_y + h * .02, max(.6, h * .016), pants)
    elif dress != "robe" and role_name not in ("knight", "ninja", "clown"):
        # rule: a small V neckline in skin tone reads as "shirt" rather than a coloured block
        _pp(cv, "skin")
        cv.poly([(tx0 - rx * .5, sh_y - h * .006), (tx0 + rx * .5, sh_y - h * .006), (tx0 + f * h * .005, sh_y + h * .045)], skin)
        _pp(cv, "top")
        if big:   # collar edge
            for s_ in (-1, 1):
                cv.capsule(tx0 + s_ * rx * .5, sh_y - h * .004, tx0 + f * h * .005, sh_y + h * .045, max(.5, h * .004), scale(shirt, .78))
    if R.get("apron") and pose != "sitting":
        # rule (night): an apron = a bib from mid chest to the knees over the clothes, neck strap, waist tie, a pocket
        ac = R["apron"]
        _pp(cv, "vest")
        if R.get("apron_default") and sum(shirt) > 600:
            ac = (205, 90, 75)   # a white apron vanishes on a white top: default to a red one there
        at_, ab_ = sh_y + h * .07, y - h * .25
        aw0, aw1 = tw * .75, hw * 1.15
        cv.poly([(tx0 - aw0, at_), (tx0 + aw0, at_), (torso_x + aw1, ab_), (torso_x - aw1, ab_)],
                lambda px, py: L.shade(ac, (px - tx0) / (aw1 * 2.4), 0, .95))
        for s_ in (-1, 1):
            cv.capsule(tx0 + s_ * aw0 * .8, at_, tx0 + s_ * rx * .45, sh_y - h * .004, max(.5, h * .006), scale(ac, .8))
        cv.capsule(torso_x - hw * 1.05, waist_y, torso_x + hw * 1.05, waist_y, max(.5, h * .008), scale(ac, .8))
        cv.poly([(torso_x - aw1 * .45, waist_y + h * .05), (torso_x + aw1 * .45, waist_y + h * .05),
                 (torso_x + aw1 * .43, waist_y + h * .1), (torso_x - aw1 * .43, waist_y + h * .1)], scale(ac, .9))
    _pp(cv, "mark")
    if R.get("buttons"):
        for k in range(3):                         # chef's double-breasted buttons
            for s in (-1, 1):
                cv.ellipse(tx0 + f * h * .01 + s * h * .025, sh_y + h * (.08 + k * .07), max(.5, h * .007), max(.5, h * .007), (150, 150, 150))
    if sat is not None:
        # rule (night): a mail satchel = a strap across the chest from the far shoulder and a flap bag at the near hip
        sc_ = tuple(sat["color"]) if sat.get("color") else (125, 82, 45)
        cv.capsule(tx0 - f * sw * .75, sh_y + h * .01, torso_x + f * hw * .95, hip_y - h * .02, max(.6, h * .011), scale(sc_, .8))
        bx_, by_ = torso_x + f * hw * 1.05, hip_y + h * .02
        lit_box(cv, L, bx_ - h * .05, by_ - h * .035, bx_ + h * .05, by_ + h * .04, h * .008, sc_, side=f)
        cv.poly([(bx_ - h * .05, by_ - h * .035), (bx_ + h * .05, by_ - h * .035), (bx_ + h * .05, by_ + h * .005), (bx_ - h * .05, by_ + h * .005)],
                scale(sc_, .85))
        cv.poly([(bx_ - h * .03, by_ - h * .045), (bx_ + h * .03, by_ - h * .045), (bx_ + h * .025, by_ - h * .025), (bx_ - h * .025, by_ - h * .025)],
                (246, 244, 236))
    belt = R.get("belt")
    if belt and pose != "sitting":
        bcol = (200, 40, 40) if belt == "red" else (50, 38, 30)
        cv.capsule(torso_x - hw, hip_y - h * .03, torso_x + hw, hip_y - h * .03, max(.6, h * .016), bcol)
        if belt is True:
            cv.ellipse(torso_x + f * h * .01, hip_y - h * .03, max(.6, h * .014), max(.6, h * .012), GOLD)
    if bpc is not None and pose != "sitting":
        # rule: backpack straps cross the front of the shoulders so the bag reads even though it is behind the body
        for s_ in (-1, 1):
            cv.capsule(tx0 + s_ * h * .07, sh_y + h * .02, tx0 + s_ * h * .06, sh_y + h * .17, max(.6, h * .016), scale(bpc, .8))
    if R.get("badge"):
        _star(cv, tx0 + f * h * .055, sh_y + h * .08, max(.8, h * .018), GOLD)
    neck = R.get("neck")
    if neck == "tie":
        tc = (180, 30, 40) if pcol is None else (200, 40, 45) if sum(shirt) > 200 else (180, 30, 40)
        vx = tx0 + f * h * .005
        cv.poly([(vx - h * .012, sh_y + h * .02), (vx + h * .012, sh_y + h * .02),
                 (vx + h * .016, sh_y + h * .13), (vx, sh_y + h * .16), (vx - h * .016, sh_y + h * .13)], tc)
    elif neck == "stethoscope":
        # rule: stethoscope = dark tube hanging round the neck down the chest, silver disc at the end
        sc_ = (50, 50, 58)
        cv.capsule(tx0 - h * .04, sh_y + h * .01, tx0 - h * .035, sh_y + h * .12, max(.6, h * .009), sc_)
        cv.capsule(tx0 + h * .04, sh_y + h * .01, tx0 + h * .035, sh_y + h * .1, max(.6, h * .009), sc_)
        cv.ellipse(tx0 + h * .035, sh_y + h * .12, max(.7, h * .016), max(.7, h * .016), (200, 205, 215))
    elif neck == "bandana":
        cv.poly([(tx0 - h * .05, sh_y), (tx0 + h * .05, sh_y), (tx0 + f * h * .01, sh_y + h * .07)], (200, 40, 40))
    elif neck == "scarf_red":
        cv.capsule(tx0 - h * .04, sh_y + h * .005, tx0 + h * .04, sh_y + h * .005, max(.6, h * .018), (210, 50, 45))
    elif neck == "ruff":
        for k in range(-2, 3):                     # clown ruff collar
            cv.ellipse(tx0 + k * h * .03, sh_y + h * .005, h * .025, h * .02, WHITE if k % 2 else (240, 120, 160))

    # ---- neck and head
    skin_ids(True)
    _pp(cv, "metal" if role_name == "knight" else "skin")
    neck_c = skin if role_name not in ("knight", "ninja") else (metal if role_name == "knight" else BLACK)
    nr = rx * (.36 if not fem else .3) * (1.2 if role_name == "knight" else 1)
    warm_neck = role_name not in ("knight", "ninja") and _night_on("pneck")
    _taper(cv, _WarmShade(L, skin) if warm_neck else L, head_cx - f * rx * .05, head_cy + ry * .5, tx0, sh_y + h * .005,
           nr, nr * 1.08, neck_c)
    if role_name not in ("knight", "ninja"):
        # rule: the chin casts a soft shadow on the neck: separates head from body at every size
        cv.ellipse(head_cx + f * rx * .05, head_cy + ry * .98, nr * 1.05, ry * .2,
                   _warm_shadow(skin, .8) if warm_neck else scale(skin, .78), alpha=.75)
    # arm in front after the neck so a raised prop arm overlaps the chest
    skin_ids(False)
    rl = getattr(getattr(inst, "_rider", None), "_ride_leg", None)
    if rl is not None and _night_on("shoulders"):
        # (night characters 3, shoulders): the shoulder rider's near leg hangs over the carrier's chest
        hip_, knee_, foot_, lr_, col_, skc_, sc_, fu_, sho_, bt_ = rl
        hip_ = (hip_[0] + (knee_[0] - hip_[0]) * .35, hip_[1] + (knee_[1] - hip_[1]) * .35)   # (keeps his chin clear)
        if sho_:
            _taper(cv, L, knee_[0], knee_[1], foot_[0], foot_[1], lr_ * .8, lr_ * .62, skc_)
            _taper(cv, L, hip_[0], hip_[1], knee_[0], knee_[1], lr_ * 1.12, lr_ * .85, col_)
        else:
            _taper(cv, L, knee_[0], knee_[1], foot_[0], foot_[1], lr_ * .88, lr_ * .72, col_)
            _taper(cv, L, hip_[0], hip_[1], knee_[0], knee_[1], lr_ * 1.15, lr_ * .9, col_)
        _shoe(cv, L, foot_[0], foot_[1], fu_, f, sc_, 1.0)
    if gtr_ is not None:
        id0_ = cv.cur_id
        if id0_ is not None:
            cv.cur_id = id0_ - .25      # its own id: outlined against the shirt, own cel bands
        _draw_guitar(cv, L, gtr_, h, f)
        cv.cur_id = id0_
    near_hand = arm(f, True)
    _pp(cv, "metal" if role_name == "knight" else "skin")
    if gtr_ is not None:
        # the fretting hand wraps over the neck (it was drawn before the torso and the guitar)
        fx_, fy_ = gtr_["fret"]
        lit_ellipse(cv, L, fx_, fy_, ar * .95, ar * 1.05, far(skin) if role_name != "knight" else far(metal))
    skin_ids(True)
    inst.hand = near_hand
    if holding and holding not in ("kite", "balloon") and not R.get("mittens") and role_name not in ("knight", "ninja"):
        from ..rig import glyphs as _gly   # wave 16 (glyphs): the gripping fingers in front of the held thing
        _gly.grip(cv, L, inst, near_hand, ar, skin, cv.cur_id, PARTS["skin"], f)
    dog_ = getattr(inst, "leash_to", None)
    if dog_ is not None and _night_on("leash"):
        # rule (night): the leash = a slack line from the walker's hand to the dog's collar (dog drawn first)
        side_ = 1 if dog_.x >= x else -1
        cx_, cy_ = dog_.x + side_ * dog_.w * .3, dog_.y - dog_.h * .72
        hx_, hy_ = near_hand
        pts_ = [(hx_ + (cx_ - hx_) * t, hy_ + (cy_ - hy_) * t + math.sin(t * math.pi) * h * .05) for t in [k_ / 8 for k_ in range(9)]]
        for a_, b_ in zip(pts_, pts_[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.5, h * .006), (190, 40, 45))
    hp = getattr(inst, "hug_hand_on", None)
    if hp is not None and _night_on("inter"):
        # rule (night): an arm round a friend drawn in front of this person: the hand shows on its far shoulder
        hc_, hr_, base_ = (skin if role_name not in ("knight", "ninja") else scale(metal, .8)), ar * 1.15, cv.cur_id

        def _hand(p=hp[1], hc_=hc_, hr_=hr_, base_=base_):
            old = cv.cur_id
            cv.cur_id = base_
            lit_ellipse(cv, L, p[0], p[1], hr_, hr_ * 1.1, hc_)
            cv.cur_id = old
        hp[0].__dict__.setdefault("after_draw", []).append(_hand)

    if role_name == "knight":
        if _night_on("pknight2"):
            _knight_kit(cv, L, R, head_cx, head_cy, rx, ry, f, h, y, metal, tabard, near_hand, ar, torso_x, sh_y, hip_y, big,
                        sword=not holding)
        else:
            # rule: knight = closed steel great-helm (rounded box) with a dark visor slit and a coloured plume
            kx_, ky_ = head_cx, head_cy
            hw_, hh_ = rx * 1.12, ry * 1.08
            _pp(cv, "metal")
            cv.poly([(kx_ - hw_, ky_ - hh_ * .6), (kx_ + hw_, ky_ - hh_ * .6), (kx_ + hw_ * .95, ky_ + hh_), (kx_ - hw_ * .95, ky_ + hh_)],
                    lambda px, py: L.shade(metal, (px - kx_) / (hw_ * 2), 0, .9))
            lit_ellipse(cv, L, kx_, ky_ - hh_ * .55, hw_, hh_ * .5, metal)
            cv.capsule(kx_ - hw_ * .75 + f * hw_ * .2, ky_ - hh_ * .05, kx_ + hw_ * .9 * f + f * hw_ * .05, ky_ - hh_ * .05,
                       max(.6, hh_ * .12), (25, 25, 30))
            if big:   # rule: close-up helm gets breathing holes and a centre ridge
                cv.capsule(kx_ + f * hw_ * .15, ky_ - hh_ * .9, kx_ + f * hw_ * .15, ky_ + hh_ * .95, max(.5, hh_ * .04), scale(metal, .8))
                for k in range(3):
                    cv.ellipse(kx_ + f * hw_ * (.45 + k * .15), ky_ + hh_ * .35, max(.5, hh_ * .04), max(.5, hh_ * .04), (25, 25, 30))
            plume = tabard if tabard else (200, 40, 40)
            _pp(cv, "tabard")
            lit_ellipse(cv, L, kx_ - f * hw_ * .25, ky_ - hh_ * 1.25, hw_ * .5, hh_ * .45, plume)
            hand_x, hand_y = near_hand
            _pp(cv, "prop")
            _draw_hand_item(cv, L, "sword", hand_x, hand_y, h, f, y, None)
            _pp(cv, "metal")
            lit_ellipse(cv, L, hand_x, hand_y, ar * 1.05, ar * 1.15, scale(metal, .8))
            if R.get("shield"):
                # rule: shield on the far side, kite-shaped, in the tabard colour with a light cross
                sx, sy = torso_x - f * h * .1, sh_y + h * .2
                pts = [(sx - h * .08, sy - h * .11), (sx + h * .08, sy - h * .11), (sx + h * .075, sy + h * .03), (sx, sy + h * .13),
                       (sx - h * .075, sy + h * .03)]
                _pp(cv, "tabard")
                cv.poly(pts, L.shade(plume, -f * .3, 0, .9))
                _pp(cv, "mark")
                cv.capsule(sx, sy - h * .09, sx, sy + h * .1, max(.6, h * .014), (240, 230, 200))
                cv.capsule(sx - h * .06, sy - h * .03, sx + h * .06, sy - h * .03, max(.6, h * .014), (240, 230, 200))
        _pp(cv, None)
        return

    _pp(cv, "hair")
    bald = style == "bald" or hat in ("clown", "ninja")
    face_c = skin if hat != "clown" else (250, 245, 240)     # rule: clown face paint = white face
    if hat == "ninja":
        # rule: ninja = whole head in a black hood, only a skin-coloured eye slit shows
        lit_ellipse(cv, L, head_cx, head_cy, rx * 1.08, ry * 1.04, BLACK)
        cv.capsule(head_cx - rx * .3 + f * rx * .25, head_cy + ry * .08, head_cx + f * rx * .85, head_cy + ry * .08,
                   max(.7, ry * .22), skin)
        for e, k in ((1, .55), (-1, .05)):
            cv.ellipse(head_cx + f * rx * .25 + f * e * rx * .25 + f * rx * k * 0, head_cy + ry * .08, max(.5, rx * .08),
                       max(.5, ry * .1), (30, 22, 22))
        cv.capsule(head_cx - f * rx * .9, head_cy - ry * .3, head_cx - f * rx * 1.6, head_cy + ry * .2, max(.5, ry * .13), (200, 40, 40))
    else:
        if not bald and style not in ("long", "pony", "bun"):
            # rule: back of the head: hair mass behind the face (short hair / cap)
            # (kept above the jaw line, or it reads as a beard)
            cv.ellipse(head_cx - f * rx * .2, head_cy - ry * .1, rx * .92, ry * .88, _hair_shade(L, hair, head_cx, head_cy, rx, ry))
        elif not bald:
            cv.ellipse(head_cx - f * rx * .08, head_cy - ry * .03, rx * 1.06, ry * 1.02, _hair_shade(L, hair, head_cx, head_cy, rx, ry))
        _pp(cv, "skin")
        _head(cv, L, head_cx, head_cy, rx, ry, f, skin, face_c)
        _pp(cv, "hair")
        if style == "bald" and age == "old":
            # rule: bald old man keeps grey tufts above the ears
            lit_ellipse(cv, L, head_cx - f * rx * .7, head_cy + ry * .02, rx * .36, ry * .32, hair)
        face = R.get("face")
        _pp(cv, "face")
        from ..rig import glyphs as _gly   # wave 16 (glyphs): a face symbol fitted to the grid below the portrait row
        _gl = _gly.face(cv, head_cx, head_cy, rx, ry, f, h, expr=getattr(inst, "expression", None), skin=skin, hair=hair,
                        eye_c=eye_c, old=age == "old", fem=fem, child=age == "child")
        # (the old marks are still drawn: the restamp erases them from the finished face before writing the glyph, so the
        # picture's palette - and every non-figure pixel - stays exactly as without glyphs; critic8 17:13)
        _face(cv, L, head_cx, head_cy, rx, ry, f, skin, hair, eye_c, age == "old", fem,
              smile=face not in ("beard", "beard_long"), expr=getattr(inst, "expression", None))
        if getattr(inst, "expression", None) in ("surprised", "scared") and ry >= 6 and _night_on("pexpr"):
            from ..character2d import person_expr   # night: eyes-first surprised / scared faces
            person_expr(cv, head_cx, head_cy, rx, ry, f, skin, hair, inst.expression)
        elif getattr(inst, "expression", None) and ry >= 4.6:
            _expression(cv, head_cx, head_cy, rx, ry, f, skin, inst.expression)
            if inst.expression in ("sleepy", "winking", "asleep"):
                from ..character2d import expression_extra   # wave 12
                expression_extra(cv, head_cx, head_cy, rx, ry, f, skin, inst.expression)
        if not _gl and getattr(inst, "expression", None):
            _gly.face_e(cv, head_cx, head_cy, rx, ry, f, skin, hair, inst.expression)   # wave 16 (glyphs): row E cues
        inst.head = (head_cx, head_cy, rx, ry, f)   # wave 12: anchor for worn hats / glasses / neckwear
        if h >= cv.h * .3 and _night_on("pfocal"):
            inst.focal = True   # (wave 14 figures2) the hero person: craft's focus / detail budget centres on inst.head
        _pp(cv, "hair")
        if not bald:
            hs = style if style != "cap" else "cap_hair"
            _hair_front(cv, L, hs, head_cx, head_cy, rx, ry, f, hair, age, fem)
            if ry >= 7 and _night_on("phair") and _night_on("pparts") and style != "cap":
                _hair_strands(cv, L, base_id, head_cx, head_cy, rx, ry, f, hair, A.get("hair_len") == "curly",
                              sh_y + h * .12 if style == "long" else head_cy + ry * 1.1)
        if style == "cap" and not hat:
            _pp(cv, "hat")
            capc = scale(shirt, .8) if inst.color else rng.choice(SHIRTS)
            cv.poly(_arc(head_cx - f * rx * .02, head_cy - ry * .2, rx * 1.08, ry * .9, math.pi, 2 * math.pi, 10),
                    lambda px, py: L.shade(capc, (px - head_cx) / (rx * 1.3), -.6, .8))
            cv.capsule(head_cx + f * rx * .2, head_cy - ry * .22, head_cx + f * rx * 1.45, head_cy - ry * .15, max(.6, ry * .14),
                       scale(capc, .7))
    face = R.get("face")
    _pp(cv, "hair" if face in ("beard", "beard_long", "beard_short") else "face")
    if face in ("beard", "beard_long", "beard_short"):
        # rule: beard = a hair-coloured mass under the face along the jaw; wizards get a long white one down the chest
        bcl = hair if face != "beard_long" else (238, 238, 240)
        fx_ = head_cx + f * rx * .2
        if face == "beard_long":
            cv.poly([(fx_ - rx * .85, head_cy + ry * .25), (fx_ + rx * .75, head_cy + ry * .25),
                     (fx_ + rx * .3, sh_y + h * .13), (fx_ - rx * .1, sh_y + h * .17)],
                    lambda px, py: L.shade(bcl, (px - fx_) / (rx * 2), .1, .9))
        else:
            k = .7 if face == "beard" else .45
            pts = [(head_cx - f * rx * .5, head_cy + ry * .2)]
            for j in range(9):
                a = math.pi * j / 8
                pts.append((fx_ - f * math.cos(a) * rx * .78, head_cy + ry * .55 + math.sin(a) * ry * (.25 + k * .5)))
            pts.append((head_cx + f * rx * .95, head_cy + ry * .3))
            pts.append((fx_ + f * rx * .3, head_cy + ry * .55))
            pts.append((fx_ - f * rx * .3, head_cy + ry * .5))
            cv.poly(pts, _hair_shade(L, bcl, head_cx, head_cy, rx, ry))
            if ry >= 4.6:   # mouth stays visible inside the beard
                cv.capsule(fx_ - rx * .1 + f * rx * .05, head_cy + ry * .66, fx_ + rx * .18 + f * rx * .05, head_cy + ry * .66,
                           max(.45, ry * .04), (120, 55, 50))
        cv.capsule(fx_ - rx * .3 + f * rx * .05, head_cy + ry * .47, fx_ + rx * .35 + f * rx * .05, head_cy + ry * .47,
                   max(.5, ry * .08), bcl)     # moustache
    elif face == "eyepatch":
        # rule: pirate eyepatch on the near eye + strap across the head, and stubble
        ex_ = head_cx + f * rx * .54
        cv.capsule(head_cx - f * rx * .8, head_cy - ry * .45, ex_ + f * rx * .2, head_cy + ry * .05, max(.5, ry * .07), BLACK)
        cv.ellipse(ex_, head_cy + ry * .14, max(.8, rx * .24), max(.8, ry * .2), BLACK)
        cv.ellipse(head_cx + f * rx * .2, head_cy + ry * .7, rx * .62, ry * .26, mix(skin, hair, .5), alpha=.7)
    elif face == "clown" and getattr(inst, "expression", None) in ("sad", "crying") and _night_on("sadclown"):
        # (night characters 3, sadclown; critic C27): the sad clown's paint - a big downturned red mouth, a blue tear
        # painted under the eye, brows tilted up in the middle; readable when the head is only a few pixels wide
        cx_ = head_cx + f * rx * .2
        my_ = head_cy + ry * .66
        rw_ = max(.6, ry * .1)
        cv.capsule(cx_ - rx * .42, my_ + ry * .16, cx_, my_ - ry * .02, rw_, (220, 40, 50))
        cv.capsule(cx_, my_ - ry * .02, cx_ + rx * .42, my_ + ry * .16, rw_, (220, 40, 50))
        tx_ = head_cx + f * rx * .56
        cv.ellipse(tx_, head_cy + ry * .5, max(.8, rx * .1), max(1.0, ry * .17), (60, 120, 230))
        cv.poly([(tx_ - max(.8, rx * .09), head_cy + ry * .46), (tx_ + max(.8, rx * .09), head_cy + ry * .46),
                 (tx_, head_cy + ry * .26)], (60, 120, 230))
        for e in (1, -1):
            ex = cx_ + f * e * rx * .34
            cv.capsule(ex - f * e * rx * .16, head_cy - ry * .2, ex + f * e * rx * .12, head_cy - ry * .06,
                       max(.5, ry * .05), (40, 30, 40))
        cv.ellipse(head_cx + f * rx * .52, head_cy + ry * .34, max(.9, rx * .22), max(.9, ry * .2), (230, 30, 35))
    elif face == "clown":
        cv.ellipse(head_cx + f * rx * .52, head_cy + ry * .38, max(.9, rx * .26), max(.9, ry * .24), (230, 30, 35))
        cv.capsule(head_cx - rx * .1 + f * rx * .1, head_cy + ry * .62, head_cx + f * rx * .5 + rx * .2, head_cy + ry * .62,
                   max(.6, ry * .1), (220, 40, 50))
    elif face == "goggles":
        # rule: scientist safety goggles = pale blue lenses with a dark strap across the eyes
        gy = head_cy + ry * .14
        cv.capsule(head_cx - f * rx * .9, gy - ry * .05, head_cx + f * rx * .95, gy - ry * .05, max(.5, ry * .09), (40, 40, 50))
        for e, k in ((1, .34), (-1, .36)):
            exx = head_cx + f * rx * .2 + f * e * rx * k
            cv.ellipse(exx, gy, max(.8, rx * .26), max(.8, ry * .22), (40, 40, 50))
            cv.ellipse(exx, gy, max(.6, rx * .18), max(.6, ry * .15), (170, 220, 245))
    if hand_item == "pipe":
        # (ppipe) a tobacco pipe in the mouth corner: the stem dips forward, a dark bowl turned up, a wisp of smoke
        hand_item = None
        if role_name != "knight":
            _pp(cv, "mark")
            mx_, my_ = head_cx + f * rx * .45, head_cy + ry * .66
            bx_, by_ = mx_ + f * rx * .75, my_ + ry * .22
            cv.capsule(mx_, my_, bx_, by_, max(.5, ry * .045), (70, 46, 32))
            cv.poly([(bx_ - f * rx * .05, by_ + ry * .12), (bx_ + f * rx * .3, by_ + ry * .12), (bx_ + f * rx * .32, by_ - ry * .22),
                     (bx_ - f * rx * .06, by_ - ry * .22)], (96, 60, 38))
            cv.capsule(bx_ - f * rx * .06, by_ - ry * .22, bx_ + f * rx * .32, by_ - ry * .22, max(.5, ry * .04), (40, 28, 22))
            if ry >= 5:
                for k_ in range(3):
                    cv.ellipse(bx_ + f * rx * (.15 + .12 * k_), by_ - ry * (.45 + .3 * k_), max(.5, rx * .08), max(.5, ry * .06),
                               (225, 225, 230), alpha=.5)
    if hat:
        _pp(cv, "hat")
        _draw_hat(cv, L, hat, head_cx, head_cy, rx, ry, f, shirt, rng)
    skin_ids(False)
    _pp(cv, "prop")
    if hand_item:
        hand_x, hand_y = near_hand
        _draw_hand_item(cv, L, hand_item, hand_x, hand_y, h, f, y, shirt)
        # rule: the hand is redrawn over the prop handle so it reads as "holding"
        _pp(cv, "skin")
        lit_ellipse(cv, L, hand_x, hand_y, ar * 1.0, ar * 1.12, skin if role_name != "ninja" else BLACK)


# ---------------------------------------------------------------- umbrella
def draw_umbrella(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    rx = w / 2
    top = y - h
    rim = top + h * .36
    # shaft + J handle (rule: the hook is the umbrella's signature, keep it thick enough to survive pixelation)
    sr = max(.8, h * .018)
    cv.capsule(x, top + h * .05, x, y - h * .1, sr, (70, 60, 55))
    for i in range(6):
        a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
        r = h * .055
        cv.capsule(x - r - r * math.cos(a0), y - h * .1 + r * math.sin(a0),
                   x - r - r * math.cos(a1), y - h * .1 + r * math.sin(a1), sr * 1.2, (110, 65, 40))
    _ground_shadow(cv, x, y, rx * .7, h * .03)
    # canopy: dome with scalloped rim, alternating lit gores
    n = 8

    def dome_y(px):
        t = (px - x) / rx
        return rim - (rim - top) * math.sqrt(max(0, 1 - t * t))
    sag = h * .05
    for i in range(n):
        x0 = x - rx + 2 * rx * i / n
        x1 = x - rx + 2 * rx * (i + 1) / n
        steps = 6
        pts = [(x0 + (x1 - x0) * k / steps, dome_y(x0 + (x1 - x0) * k / steps)) for k in range(steps + 1)]
        mx = (x0 + x1) / 2
        # rule: scalloped rim: the fabric sags up between rib tips
        pts += [(x1, rim), (mx + (x1 - mx) * .5, rim - sag * .75), (mx, rim - sag), (mx - (mx - x0) * .5, rim - sag * .75), (x0, rim)]
        nx = (mx - x) / rx
        # rule: alternate gores slightly lighter/darker, so the canopy reads as ribbed fabric, not a blob
        base = c if i % 2 == 0 else scale(c, .84)
        cv.poly(pts, L.shade(base, nx * .9, -.45, .75))
    for i in range(n + 1):    # rib tips
        px = x - rx + 2 * rx * i / n
        cv.ellipse(px, rim, max(.6, h * .012), max(.6, h * .012), (70, 60, 55))
    cv.ellipse(x, top - h * .02, max(.8, h * .015), max(1, h * .03), (70, 60, 55))


# ---------------------------------------------------------------- tie
def draw_tie(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    stripe = lighter(c, .45) if sum(c) < 600 else scale(c, .75)
    top = y - h
    # rule: a tie alone reads best as if worn by an invisible collar: white collar points + knot + long blade
    collar = (240, 240, 236)
    cw = w * .62
    cv.poly([(x - cw * .1, top), (x - cw, top + h * .02), (x - cw * .75, top + h * .14), (x - w * .16, top + h * .11)],
            L.shade(collar, -.4, -.2, .9))
    cv.poly([(x + cw * .1, top), (x + cw, top + h * .02), (x + cw * .75, top + h * .14), (x + w * .16, top + h * .11)],
            L.shade(collar, .4, -.2, .9))
    kt, kb = top + h * .02, top + h * .14
    blade = [(x - w * .13, kb - h * .01), (x + w * .13, kb - h * .01), (x + w * .42, y - h * .13), (x, y),
             (x - w * .42, y - h * .13)]

    def blade_col(px, py):
        # rule: diagonal stripes are the tie's texture cue
        t = ((px - x) + (py - top)) / max(1.0, h * .12)
        base = stripe if (t % 1.0) < .28 else c
        return L.shade(base, (px - x) / (w * .6), 0, .95)
    cv.poly(blade, blade_col)
    cv.poly([(x - w * .2, kt), (x + w * .2, kt), (x + w * .12, kb), (x - w * .12, kb)], L.shade(c, 0, -.3, .9))


# ---------------------------------------------------------------- backpack
def draw_backpack(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    dark = scale(c, .55)
    zip_c = (215, 215, 220)
    _ground_shadow(cv, x, y, w * .55, h * .04)
    top = y - h
    # rule: shoulder straps bulge out past both sides of the bag: the strongest "backpack, not box" cue
    for s in (-1, 1):
        pts = [(x + s * w * .3, top + h * .18), (x + s * w * .47, top + h * .38), (x + s * w * .5, y - h * .3),
               (x + s * w * .42, y - h * .08)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            lit_capsule(cv, L, ax, ay, bx, by, w * .065, dark)
    # top grab loop, standing up above the dome
    lr = max(.8, h * .028)
    loop = [(x - w * .12, top + h * .14), (x - w * .09, top + h * .03), (x, top + h * .005), (x + w * .09, top + h * .03),
            (x + w * .12, top + h * .14)]
    for (ax, ay), (bx, by) in zip(loop, loop[1:]):
        cv.capsule(ax, ay, bx, by, lr, dark)
    # body: dome top + straight sides + rounded bottom corners
    bw = w * .4
    bt = top + h * .1
    shade = lambda px, py: L.shade(c, (px - x) / (bw * 1.6), -.2 + .35 * (py - bt) / h, .9)
    cv.ellipse(x, bt + h * .22, bw, h * .22, shade)
    cv.poly([(x - bw, bt + h * .22), (x + bw, bt + h * .22), (x + bw, y - h * .1), (x - bw, y - h * .1)], shade)
    lit_capsule(cv, L, x - bw + h * .05, y - h * .08, x + bw - h * .05, y - h * .08, h * .05, scale(c, .9))
    # main zip follows the dome
    for i in range(8):
        a0, a1 = math.pi * (1 + i / 8), math.pi * (1 + (i + 1) / 8)
        cv.capsule(x + math.cos(a0) * bw * .82, bt + h * .25 + math.sin(a0) * h * .17,
                   x + math.cos(a1) * bw * .82, bt + h * .25 + math.sin(a1) * h * .17, max(.5, h * .011), zip_c)
    # front pocket: a separate rounded panel on the lower half, own zip + puller
    pk = scale(c, .8)
    pw, pt, pb = bw * .72, y - h * .45, y - h * .14
    cv.ellipse(x, pt + h * .06, pw, h * .07, L.shade(pk, 0, -.5, .85))
    cv.poly([(x - pw, pt + h * .06), (x + pw, pt + h * .06), (x + pw, pb), (x - pw, pb)], L.shade(pk, 0, .1, .95))
    lit_capsule(cv, L, x - pw + h * .04, pb, x + pw - h * .04, pb, h * .04, pk)
    cv.capsule(x - pw * .8, pt + h * .04, x + pw * .8, pt + h * .04, max(.5, h * .011), zip_c)
    cv.capsule(x + pw * .5, pt + h * .04, x + pw * .5, pt + h * .11, max(.6, h * .016), zip_c)


# ---------------------------------------------------------------- handbag
def draw_handbag(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .5, h * .04)
    bt = y - h * .6                                  # body top
    # rule: twin arched handles above a trapezoid body = handbag at a glance
    hr = max(.8, h * .035)
    for s, k in ((-1, .82), (1, 1.0)):
        cx = x + s * w * .03
        prev = None
        for i in range(17):
            a = math.pi * i / 16
            px, py = cx - math.cos(a) * w * .25, bt - math.sin(a) * h * .38
            if prev:
                cv.capsule(prev[0], prev[1], px, py, hr, scale(c, .6 * k + .1))
            prev = (px, py)
    cv.poly([(x - w * .38, bt), (x + w * .38, bt), (x + w * .5, y - h * .02), (x - w * .5, y - h * .02)],
            lambda px, py: L.shade(c, (px - x) / (w * .8), -.1 + .3 * (py - bt) / (h * .6), .9))
    lit_capsule(cv, L, x - w * .47, y - h * .03, x + w * .47, y - h * .03, h * .03, scale(c, .85))
    # flap + gold clasp
    cv.poly([(x - w * .38, bt), (x + w * .38, bt), (x + w * .3, bt + h * .2), (x, bt + h * .26), (x - w * .3, bt + h * .2)],
            L.shade(scale(c, .82), 0, -.4, .9))
    lit_ellipse(cv, L, x, bt + h * .25, max(1, w * .045), max(1, h * .045), (230, 190, 70))


# ---------------------------------------------------------------- suitcase
def draw_suitcase(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .6, h * .03)
    bt = y - h * .78
    bx0, bx1 = x - w * .5, x + w * .5
    # telescopic handle (rule: the pull handle + wheels distinguish a suitcase from a box or fridge)
    hr = max(.8, h * .018)
    gray = (105, 105, 112)
    cv.capsule(x - w * .2, bt, x - w * .2, y - h * .98, hr, gray)
    cv.capsule(x + w * .2, bt, x + w * .2, y - h * .98, hr, gray)
    cv.capsule(x - w * .22, y - h * .98, x + w * .22, y - h * .98, hr * 1.6, (45, 45, 50))
    # wheels
    for s in (-1, 1):
        cv.ellipse(x + s * w * .36, y - h * .03, max(1, h * .035), max(1, h * .035), (35, 35, 38))
    # shell with side depth
    # rule: a thin darker side strip (right edge) gives the shell thickness without breaking the rounded corners
    cv.poly([(bx1 - w * .1, bt + w * .1), (bx1, bt + w * .1), (bx1, y - h * .05), (bx1 - w * .1, y - h * .05)], L.shade(c, 1, 0, .3))
    r = w * .1
    lit_capsule(cv, L, bx0 + r, bt + r, bx1 - r, bt + r, r, c)
    cv.poly([(bx0, bt + r), (bx1 - w * .1, bt + r), (bx1 - w * .1, y - h * .05), (bx0, y - h * .05)],
            lambda px, py: L.shade(c, (px - x) / (w * 1.2), 0, .95))
    cv.poly([(bx0 + r, bt), (bx1 - r, bt), (bx1 - r, bt + r), (bx0 + r, bt + r)], L.shade(c, 0, 0, .95))
    # rule: vertical ribs on the shell, darker lines, read as a hard-shell case
    for k in (-.25, 0, .25):
        cv.capsule(x + k * w, bt + h * .06, x + k * w, y - h * .1, max(.6, w * .025), scale(c, .78))
    cv.capsule(bx0 + w * .04, bt + h * .3, bx1 - w * .04, bt + h * .3, max(.5, h * .008), scale(c, .7), alpha=.6)


# ---------------------------------------------------------------- frisbee
def draw_frisbee(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    # rule: frisbee floats just above the grass (mid-flight), tilted disc so both the rim and the top show
    cy = y - h * .62
    rx, ry = w / 2, h * .32
    _ground_shadow(cv, x, y - h * .02, rx * .7, h * .06)
    rot = -.18
    cv.ellipse(x, cy + ry * .35, rx, ry, scale(c, .6), rot=rot)
    lit_ellipse(cv, L, x, cy, rx, ry, c, rot=rot)
    cv.ellipse(x, cy, rx * .72, ry * .68, L.shade(scale(c, .9), 0, -.3, .95), rot=rot)
    lit_ellipse(cv, L, x, cy, rx * .58, ry * .52, lighter(c, .12), rot=rot)
    cv.ellipse(x - rx * .25, cy - ry * .25, rx * .2, ry * .14, (255, 255, 255), rot=rot, alpha=.45)
    if ctx.place in ("field", None) and h > 6:
        # motion lines behind it, sells "flying disc"
        for k in (-1, 0, 1):
            cv.capsule(x - rx * 1.25, cy + k * ry * .55, x - rx * 1.6, cy + k * ry * .55, max(.5, h * .02), (255, 255, 255), alpha=.5)


# ---------------------------------------------------------------- skis
def draw_skis(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    u = cv.h / 128
    _ground_shadow(cv, x, y, w * .6, h * .02)
    pc = (175, 178, 188) if sum(c) < 500 else (70, 72, 80)
    # rule: poles lean across the skis in an X, each with a dark grip on top and a round snow basket near the
    # tip: says "ski gear" even at 20 px
    pr = max(u * .5, w * .025)
    for s in (-1, 1):
        gx, gy = x - s * w * .44, y - h * .8
        bx_, by_ = x + s * w * .4, y - h * .01
        cv.capsule(bx_, by_, gx, gy, pr, pc)
        kx, ky = bx_ + (gx - bx_) * .08, by_ + (gy - by_) * .08
        cv.ellipse(kx, ky, max(u * 1.2, w * .09), max(u * .6, w * .035), (40, 40, 45))
        cv.capsule(gx, gy, gx - s * w * .01, gy - h * .07, pr * 1.9, (35, 35, 40))
    # rule: the pair stands in the snow splayed in a narrow V (tails together, tips apart): two separate long
    # flat boards, each ending in a fat upturned tip that curls back toward the viewer
    sr = max(u * .9, w * .085)
    for s, col in ((-1, scale(c, .82)), (1, c)):
        bx, by = x + s * w * .07, y
        tx, ty = x + s * w * .22, y - h * .82
        lit_capsule(cv, L, bx, by, tx, ty, sr, col)
        # curled tip: wider, bending outward then back down
        px, py = tx, ty
        for k in range(1, 5):
            a = k * .42
            nx_ = tx + s * w * .16 * (1 - math.cos(a))
            ny_ = ty - h * .12 * math.sin(a) / math.sin(1.68)
            lit_capsule(cv, L, px, py, nx_, ny_, sr * (1.05 - .05 * k), col)
            px, py = nx_, ny_
        # rule: a dark binding block across each ski at boot height + a light stripe running up the ski
        my = y - h * .36
        mx = bx + (tx - bx) * .36 / .82
        cv.poly([(mx - sr * 1.35, my - h * .05), (mx + sr * 1.35, my - h * .05), (mx + sr * 1.35, my + h * .04), (mx - sr * 1.35, my + h * .04)],
                L.shade((40, 40, 46), 0, 0, 1))
        cv.capsule(bx + (tx - bx) * .55, y - h * .45 - h * .01, bx + (tx - bx) * .92, ty + h * .06, max(u * .45, sr * .3), lighter(col, .55))


# ---------------------------------------------------------------- snowboard
def draw_snowboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    accent = (245, 245, 240) if sum(c) < 560 else (40, 40, 48)
    _ground_shadow(cv, x, y, w * .7, h * .025)
    # rule: board leans a little; outline = wide rounded tip + tail with a pinched waist (sidecut)
    ang = .12
    cx, cy = x, y - h * .5
    hl = h * .49
    hw = w * .4
    pts = []
    n = 14
    for i in range(n + 1):                      # right edge, top to bottom
        t = -1 + 2 * i / n
        side = hw * (.84 + .16 * t * t)
        pts.append((cx + side, cy + t * (hl - hw * .9)))
    for i in range(9):                          # rounded tail
        a = math.pi * i / 8
        pts.append((cx + math.cos(a) * hw, cy + hl - hw * .9 + math.sin(a) * hw * .9))
    for i in range(n + 1):                      # left edge, bottom to top
        t = 1 - 2 * i / n
        side = hw * (.84 + .16 * t * t)
        pts.append((cx - side, cy + t * (hl - hw * .9)))
    for i in range(9):                          # rounded nose
        a = math.pi + math.pi * i / 8
        pts.append((cx + math.cos(a) * hw, cy - hl + hw * .9 + math.sin(a) * hw * .9))
    pts = rot_pts(pts, cx, cy, ang)
    # rule: a dark rim around the deck keeps the outline against white snow
    cv.poly([(cx + (px - cx) * 1.06, cy + (py - cy) * 1.02) for px, py in pts], scale(c, .45))

    def col(px, py):
        # rule: one bold diagonal graphic band across the deck (snowboards are graphic, surfboards plain)
        u = (px - cx) * .9 + (py - cy) * .45
        b = accent if abs(u) < hw * .35 else c
        return L.shade(b, (px - cx) / (hw * 1.8), 0, .95)
    cv.poly(pts, col)
    # rule: bindings are the snowboard signature: two CHUNKY dark binding plates across the board (as wide as the
    # board, a third of its width tall), each with two light straps; thin lines vanished at 20 px
    u = cv.h / 128
    for t, sa in ((-.36, -.22), (.36, .22)):
        bx, by = rot_pts([(cx, cy + t * hl)], cx, cy, ang)[0]
        bh_ = max(u * 1.8, hl * .13)
        tray = rot_pts([(bx - hw * .92, by - bh_), (bx + hw * .92, by - bh_), (bx + hw * .92, by + bh_),
                        (bx - hw * .92, by + bh_)], bx, by, ang + sa)
        cv.poly(tray, L.shade((30, 30, 36), 0, 0, 1))
        # highback: a rounded dark cup rising from the heel side of each plate
        hx, hy = rot_pts([(bx, by - bh_ * .9 * (1 if t < 0 else -1))], bx, by, ang + sa)[0]
        cv.ellipse(hx, hy, hw * .85, bh_ * .75, (22, 22, 28), rot=ang + sa)
        sx0, sy0 = rot_pts([(bx - hw * .95, by + bh_ * .25)], bx, by, ang + sa)[0]
        sx1, sy1 = rot_pts([(bx + hw * .95, by + bh_ * .25)], bx, by, ang + sa)[0]
        cv.capsule(sx0, sy0, sx1, sy1, max(u * .45, hl * .018), (120, 120, 132))


# ---------------------------------------------------------------- kite
def draw_kite(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    second = lighter(c, .5) if sum(c) < 560 else scale(c, .7)
    top = y - h
    # diamond occupies the upper ~62% of the box; tail fills the rest
    dt, db = top, top + h * .62
    dm = top + h * .2
    left, right = x - w * .5, x + w * .5
    N, E, S, W = (x, dt), (right, dm), (x, db), (left, dm)
    C = (x, dm)
    # rule: four panels in two tones (quartered diamond) = classic kite read
    cv.poly([N, E, C], L.shade(c, .3, -.3, .9))
    cv.poly([N, C, W], L.shade(second, -.3, -.3, .9))
    cv.poly([W, C, S], L.shade(c, -.3, .3, .9))
    cv.poly([C, E, S], L.shade(second, .3, .3, .9))
    sp = max(.5, h * .012)
    cv.capsule(N[0], N[1], S[0], S[1], sp, (90, 70, 50))
    cv.capsule(W[0], W[1], E[0], E[1], sp, (90, 70, 50))
    # wavy tail with bows
    prev = S
    for i in range(1, 8):
        t = i / 7
        px = x + math.sin(t * 5) * w * .18
        py = db + (y - db) * t
        cv.capsule(prev[0], prev[1], px, py, max(.5, h * .008), (80, 70, 60))
        if i % 2 == 0:
            bw = w * .09
            cv.poly([(px - bw, py - bw * .6), (px, py), (px - bw, py + bw * .6)], second if i % 4 else c)
            cv.poly([(px + bw, py - bw * .6), (px, py), (px + bw, py + bw * .6)], second if i % 4 else c)
        prev = (px, py)
    # string trailing down-and-sideways out of frame (rule: a line to the ground says "flying kite")
    hb = getattr(inst, "bound", None)
    if inst.pose == "flying" and hb is not None and getattr(hb, "hand", None) and _night_on("inter"):
        # rule (night): a held kite's string runs to the flyer's hand, sagging a little (it used to run past
        # the girl to the ground - critic C6)
        hx_, hy_ = hb.hand
        pts = []
        for i in range(9):
            t = i / 8
            pts.append((C[0] + (hx_ - C[0]) * t, C[1] + h * .05 + (hy_ - C[1] - h * .05) * t + math.sin(t * math.pi) * h * .25))
        for a_, b_ in zip(pts, pts[1:]):
            cv.capsule(a_[0], a_[1], b_[0], b_[1], max(.4, h * .005), (245, 245, 245), alpha=.6)
    elif inst.pose == "flying":
        sx = 1 if x < cv.w / 2 else -1
        cv.capsule(C[0], C[1] + h * .05, C[0] + sx * h * 1.2, C[1] + h * 2.5, max(.4, h * .005), (245, 245, 245), alpha=.45)


# ---------------------------------------------------------------- baseball bat
def draw_baseball_bat(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    _ground_shadow(cv, x, y, w * .45, h * .02)
    # rule: bat leans with the fat barrel on the ground and the thin handle up, knob at the top
    bx, by = x - f * w * .3, y - h * .05
    tx, ty = x + f * w * .32, y - h * .95
    n = 10
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        # radius profile: barrel thick, tapering to handle
        r0 = h * (.068 - .046 * min(1, max(0, (t0 - .15) / .6)))
        lit_capsule(cv, L, bx + (tx - bx) * t0, by + (ty - by) * t0, bx + (tx - bx) * t1, by + (ty - by) * t1, r0, c)
    # grip tape near the handle + knob
    gx, gy = bx + (tx - bx) * .82, by + (ty - by) * .82
    cv.capsule(gx, gy, tx, ty, h * .022, L.shade((45, 40, 40), 0, -.2, .9))
    lit_ellipse(cv, L, tx + (tx - bx) * .02, ty + (ty - by) * .02, h * .032, h * .032, scale(c, .85))


# ---------------------------------------------------------------- baseball glove
def draw_baseball_glove(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst, (160, 95, 45))
    f = -1 if inst.facing == "left" else 1
    light = sum(c) > 430
    edge = scale(c, .42) if not light else mix(c, (60, 45, 35), .72)
    # rule: rawhide laces contrast with the leather (brown on a pale glove, tan on a dark one): lacing is what
    # makes a white or yellow glove read as a stitched leather mitt rather than a cartoon hand
    lace = (120, 70, 38) if light else (232, 205, 160)
    _ground_shadow(cv, x, y, w * .5, h * .04)
    # local frame: glove tilted toward `facing`, palm toward the viewer
    ang = f * .28
    pcx, pcy = x - f * w * .03, y - h * .4

    def P(a, b):
        co, si = math.cos(ang), math.sin(ang)
        return pcx + (a * f * w) * co - (b * h) * si, pcy + (a * f * w) * si + (b * h) * co
    fr = h * .088
    # rule: fingers are FAT padded tubes packed side by side (one dark seam between each), short and rounded:
    # separated thin fingers read as a hand, a fused padded block reads as a mitt
    fingers = []
    for i, (a0, ln) in enumerate(((-.1, .43), (.06, .46), (.21, .43), (.34, .36))):
        bx, by = P(a0 * .8, -.05)
        tx, ty = P(a0 * 1.05 + .02, -.05 - ln)
        fingers.append((bx, by, tx, ty))
    tb = P(-.2, .1)
    tt = P(-.47, -.24)
    # web between thumb and index: dark leather panel with a criss-cross lace lattice
    wp = [P(-.46, -.25), P(-.12, -.42), P(-.1, -.05), P(-.25, .05)]
    for bx, by, tx, ty in fingers:
        cv.capsule(bx, by, tx, ty, fr * 1.22, edge)
    cv.capsule(tb[0], tb[1], tt[0], tt[1], fr * 1.25, edge)
    cv.poly([(px - f * 0, py) for px, py in wp], edge)
    inner = [mix_pt(wp[0], wp[2], .12), mix_pt(wp[1], wp[3], .12), mix_pt(wp[2], wp[0], .12), mix_pt(wp[3], wp[1], .12)]
    cv.poly(inner, scale(c, .62))
    lw = max(cv.h / 128 * .55, h * .018)
    for k in range(4):
        t = (k + .5) / 4
        a1, b1 = mix_pt(inner[0], inner[1], t), mix_pt(inner[3], inner[2], t)
        cv.capsule(a1[0], a1[1], b1[0], b1[1], lw, lace)
        a2, b2 = mix_pt(inner[0], inner[3], t), mix_pt(inner[1], inner[2], t)
        cv.capsule(a2[0], a2[1], b2[0], b2[1], lw, lace)
    # palm / heel: big rounded body under the fingers
    hb = P(0, .14)
    cv.ellipse(hb[0], hb[1], w * .41, h * .33, edge, rot=ang)
    for i, (bx, by, tx, ty) in enumerate(fingers[::-1]):
        lit_capsule(cv, L, bx, by, tx, ty, fr, c if i % 2 else scale(c, .9 if not light else .82))
    lit_capsule(cv, L, tb[0], tb[1], tt[0], tt[1], fr * 1.05, scale(c, .95))
    # lace loops tying the finger tips together
    for bx, by, tx, ty in fingers:
        cv.ellipse(tx + (bx - tx) * .08, ty + (by - ty) * .08, fr * .35, fr * .35, lace)
    cv.ellipse(tt[0] + (tb[0] - tt[0]) * .08, tt[1] + (tb[1] - tt[1]) * .08, fr * .35, fr * .35, lace)
    lit_ellipse(cv, L, hb[0], hb[1], w * .38, h * .3, c, rot=ang)
    # rule: a dark oval pocket with a white baseball in it: "glove" + "ball" = baseball glove
    pk = P(.02, .06)
    cv.ellipse(pk[0], pk[1], w * .25, h * .2, scale(c, .6), rot=ang)
    br = h * .135
    cv.ellipse(pk[0], pk[1], br * 1.12, br * 1.12, (70, 66, 62))
    lit_ellipse(cv, L, pk[0], pk[1], br, br, (248, 246, 240))
    sw = max(cv.h / 128 * .5, br * .1)
    # rule: below ~3 px radius the red stitches would swamp the ball; draw it plain white
    for sgn in ((-1, 1) if br > cv.h / 128 * 3 else ()):
        pts = [(pk[0] + sgn * br * (.62 - .25 * math.cos(t)), pk[1] + br * .8 * math.sin(t)) for t in [-1.1 + .55 * k for k in range(5)]]
        for q0, q1 in zip(pts, pts[1:]):
            cv.capsule(q0[0], q0[1], q1[0], q1[1], sw, (215, 40, 40))
    # rule: a lace seam runs around the heel edge of the glove
    for k in range(7):
        t = math.pi * (.1 + .8 * k / 6)
        q = P(.37 * math.cos(t) * 1.0, .14 + .29 * math.sin(t))
        cv.ellipse(q[0], q[1], max(lw, h * .02), max(lw, h * .02), lace)
    # wrist strap
    s0, s1 = P(-.26, .4), P(.26, .4)
    cv.capsule(s0[0], s0[1], s1[0], s1[1], h * .08, edge)
    lit_capsule(cv, L, s0[0], s0[1], s1[0], s1[1], h * .062, scale(c, .72))


def mix_pt(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


# ---------------------------------------------------------------- skateboard
def draw_skateboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: 3/4 view from above: the deck is yawed ~20 degrees and foreshortened, so its top surface,
    # kicktails and four wheels all show (edge-on it reads as a plank)
    yaw = .22 * f
    k = .62
    Ld, Wd = w * .9, w * .3
    cy = y - h * .62
    co, si = math.cos(yaw), math.sin(yaw)
    lift = h * .16

    def P(u, v, dz=0.0):
        X = x + u * Ld / 2 * co - v * Wd / 2 * si
        Y = cy + (u * Ld / 2 * si + v * Wd / 2 * co) * k + dz
        Y -= lift * max(0, abs(u) - .72) / .28 * (1 if dz == 0 else .8)   # kicktails curl up
        return X, Y

    outline = []
    for i in range(32):                 # rounded-rectangle (superellipse) deck outline in deck coordinates
        t = i / 32 * 2 * math.pi
        cu, sv = math.cos(t), math.sin(t)
        outline.append((math.copysign(abs(cu) ** .35, cu), math.copysign(abs(sv) ** .8, sv)))
    thick = max(1.0, h * .045)
    _ground_shadow(cv, x, y - h * .04, w * .45, h * .1)
    wheel = (240, 230, 195)
    wr = h * .14
    for u in (-.6, .6):
        for v in (-.7, .7):
            wx, wy = P(u, v, 0)
            cv.capsule(wx, wy, wx, wy + thick + h * .1, max(.6, h * .04), (150, 150, 160))   # truck
            lit_ellipse(cv, L, wx, wy + thick + h * .17, wr * .85, wr, wheel if v > 0 else scale(wheel, .75))
    cv.poly([P(u, v, thick) for u, v in outline], L.shade(scale(c, .6), 0, .5, .6))
    top = [P(u, v) for u, v in outline]
    cv.poly(top, lambda px, py: L.shade(c, 0, -.85, .5))
    # rule: a lighter centre stripe on the deck graphic gives direction without turning the top black (keeps colour)
    s0, s1 = P(-.55, 0), P(.55, 0)
    cv.capsule(s0[0], s0[1], s1[0], s1[1], max(.6, Wd * k * .12), lighter(c, .45))
    for u in (-.6, .6):                 # truck bolts
        bx, by = P(u, 0)
        cv.ellipse(bx, by, max(.5, h * .03), max(.5, h * .02), scale(c, .5))


# ---------------------------------------------------------------- surfboard
def draw_surfboard(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    stripe = (245, 245, 240) if sum(c) < 600 else (60, 140, 200)
    accent = (225, 70, 50) if not (c[0] > 180 and c[1] < 120) else (40, 90, 170)
    # rule: surfboard stands upright, tail in the sand, leaning a little; long pointed-oval outline with the widest
    # point just below the middle, a dark rim, a centre stringer, two bold bands near the nose and a dark fin
    # sticking out at the tail: the fin + bands keep it from reading as a candle or a bullet when small
    ang = f * .1
    bot = y + h * .02
    top = y - h
    cx, cy = x, (top + bot) / 2
    pts = []
    n = 18
    for i in range(n + 1):
        t = i / n
        py = top + (bot - top) * t
        half = w * .44 * math.sin(math.pi * (.03 + t * .82)) ** .5
        pts.append((x + half, py))
    pts += [(2 * x - px, py) for px, py in reversed(pts)]
    pts = rot_pts(pts, cx, cy, ang)
    u = cv.h / 128
    # fin: dark triangle poking out of the board's side near the tail
    fb = rot_pts([(x + f * w * .3, y - h * .22), (x + f * w * .3, y - h * .07), (x + f * w * .68, y - h * .08)], cx, cy, ang)
    cv.poly(fb, (40, 40, 48))
    cv.poly([(cx + (px - cx) * 1.12, cy + (py - cy) * 1.01) for px, py in pts], scale(c, .45))

    def col(px, py):
        # local coords: undo the lean
        lx = (px - cx) * math.cos(-ang) - (py - cy) * math.sin(-ang)
        ly = (px - cx) * math.sin(-ang) + (py - cy) * math.cos(-ang)
        t = (ly + h / 2) / h
        b = c
        if .17 < t < .22 or .26 < t < .31:
            b = accent
        if abs(lx) < max(u * .5, w * .06):
            b = stripe
        return L.shade(b, lx / (w * .7), 0, .95)
    cv.poly(pts, col)
    # sand mound around the buried tail
    cv.ellipse(x, y, w * .75, h * .035, L.shade((225, 200, 150), 0, -.6, .8))


# ---------------------------------------------------------------- tennis racket
def draw_tennis_racket(cv, ctx, inst):
    L, h, w, x, y = ctx.L, inst.h, inst.w, inst.x, inst.y
    c = color_of(inst)
    _ground_shadow(cv, x, y, w * .4, h * .02)
    # rule: racket stands on its handle, head up: big oval frame + string grid + V throat
    hcx, hcy = x, y - h * .7
    rx, ry = w * .48, h * .29
    fr = max(1.2, w * .12)   # rule: thick frame so the prompt colour is a strong ring, not a hairline
    cv.ellipse(hcx, hcy, rx, ry, L.shade(c, 0, -.3, .9))
    cv.ellipse(hcx, hcy, rx - fr, ry - fr, (225, 230, 220) if ctx.place != "snow" else (170, 175, 170), alpha=.35)
    # strings
    sc = (240, 240, 230)
    sw = max(.35, w * .01)
    for k in range(-2, 3):
        u = k / 3
        dx = (rx - fr) * u
        dy = (ry - fr) * math.sqrt(max(0, 1 - u * u))
        cv.capsule(hcx + dx, hcy - dy, hcx + dx, hcy + dy, sw, sc)
        dy2 = (ry - fr) * u
        dx2 = (rx - fr) * math.sqrt(max(0, 1 - u * u))
        cv.capsule(hcx - dx2, hcy + dy2, hcx + dx2, hcy + dy2, sw, sc)
    # throat V + shaft + grip
    tb = y - h * .3
    cv.capsule(hcx - rx * .5, hcy + ry * .8, x, tb, fr * .7, L.shade(c, -.3, 0, .9))
    cv.capsule(hcx + rx * .5, hcy + ry * .8, x, tb, fr * .7, L.shade(c, .3, 0, .9))
    lit_capsule(cv, L, x, tb, x, y - h * .03, max(1, w * .07), c)
    lit_capsule(cv, L, x, y - h * .2, x, y - h * .02, max(1.1, w * .09), (40, 40, 45))


# ---------------------------------------------------------------- registry
def _inner_contour(cv, oid, h):
    """(wave 14 figures2, pinner) the pixel artist's inner line: where the near sleeve crosses the body (same cloth on
    both sides), its edge pixels next to the torso / coat / trousers get a darker tone of the sleeve, so the arm reads
    as a form in front of the body instead of melting into one slab"""
    P = getattr(cv, "part", None)
    if P is None or oid is None or h < 56:
        return
    A = PARTS["arm"]
    back = (PARTS["top"], PARTS["coat"], PARTS["bottom"], PARTS["vest"])
    H, W = cv.h, cv.w
    hits = []
    for y in range(1, H - 1):
        prow, irow = P[y], cv.ids[y]
        if A not in prow:
            continue
        for x in range(1, W - 1):
            if prow[x] != A or irow[x] != oid:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if cv.ids[y + dy][x + dx] == oid and P[y + dy][x + dx] in back:
                    hits.append((x, y))
                    break
    for x, y in hits:
        p = cv.px[y][x]
        p[0], p[1], p[2] = p[0] * .62, p[1] * .6, p[2] * .66
        P[y][x] = 101          # a mark: kept as drawn by the cel bands


def _draw_person_then(cv, ctx, inst):
    draw_person(cv, ctx, inst)
    if _night_on("pinner") and _night_on("pparts"):
        _inner_contour(cv, getattr(inst, "_oid", None), inst.h)
    if getattr(cv, "set_part", None):
        cv.set_part(None)
    from ..character2d import run_after   # night: what a partner drawn earlier puts over this person (a hugging arm)
    run_after(inst)


concept("person", height=1.75, aspect=.38, row="front", setting="street", on_top=.55, default_color=None,
        synonyms=["man", "woman", "boy", "girl", "child", "kid", "guy", "lady", "pedestrian", "human", "adult",
                  "teenager", "student", "player", "tourist"] + ROLE_SYNONYMS,
        plurals={"person": "people", "man": "men", "woman": "women", "child": "children", "human": "humans",
                 "lady": "ladies", "guy": "guys", "policeman": "policemen", "policewoman": "policewomen",
                 "fireman": "firemen", "firewoman": "firewomen", "businessman": "businessmen",
                 "businesswoman": "businesswomen", "gentleman": "gentlemen", "old man": "old men",
                 "old woman": "old women", "elderly man": "elderly men", "elderly woman": "elderly women",
                 "baby boy": "baby boys"})(_draw_person_then)
concept("umbrella", height=1.0, aspect=1.15, row="front", setting="beach", on_top=1.0, default_color=(215, 50, 60),
        synonyms=["parasol", "beach umbrella"])(draw_umbrella)
concept("tie", height=.42, aspect=.38, row="front", setting="table", default_color=(170, 30, 45),
        synonyms=["necktie", "neck tie", "bow tie"])(draw_tie)
concept("backpack", height=.5, aspect=.78, row="front", setting="room", default_color=(60, 110, 190),
        synonyms=["rucksack", "knapsack", "schoolbag", "school bag", "back pack"])(draw_backpack)
concept("handbag", height=.32, aspect=1.15, row="front", setting="table", default_color=(150, 60, 50),
        synonyms=["purse", "hand bag", "tote", "tote bag"])(draw_handbag)
concept("suitcase", height=.75, aspect=.6, row="front", setting="room", default_color=(70, 90, 120),
        synonyms=["luggage", "baggage", "trolley case", "suit case"])(draw_suitcase)
concept("frisbee", height=.18, aspect=1.6, row="front", setting="field", default_color=(240, 120, 40),
        synonyms=["flying disc"])(draw_frisbee)
concept("skis", height=1.7, aspect=.42, row="front", setting="snow", default_color=(210, 45, 45),
        synonyms=["ski", "pair of skis"])(draw_skis)
concept("snowboard", height=1.5, aspect=.3, row="front", setting="snow", default_color=(60, 170, 200))(draw_snowboard)
concept("kite", height=1.3, aspect=.62, row="sky", setting="field", flying=True, default_color=(230, 50, 60))(draw_kite)
concept("baseball bat", height=.85, aspect=.55, row="front", setting="field", default_color=(205, 160, 105),
        synonyms=["cricket bat", "softball bat"])(draw_baseball_bat)
concept("baseball glove", height=.3, aspect=.95, row="front", setting="field", default_color=(160, 95, 45),
        synonyms=["glove", "mitt", "baseball mitt", "catcher mitt"])(draw_baseball_glove)
concept("skateboard", height=.28, aspect=2.6, row="front", setting="street", default_color=(225, 90, 40),
        synonyms=["skate board", "longboard"])(draw_skateboard)
concept("surfboard", height=2.0, aspect=.28, row="front", setting="beach", default_color=(245, 200, 60),
        synonyms=["surf board", "surfing board"])(draw_surfboard)
concept("tennis racket", height=.68, aspect=.42, row="front", setting="field", default_color=(40, 120, 200),
        synonyms=["racket", "racquet", "tennis racquet"])(draw_tennis_racket)
