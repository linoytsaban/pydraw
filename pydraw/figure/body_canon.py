"""Full-figure canon for the 2D-first body (wave 20, body lane). Pure code, no data files.

All lengths are in HEAD UNITS H (crown to chin) and every value is a RANGE sampled by the seed; nothing is typed from
one picture. Sources (rule ids from docs/research21/rules/human.jsonl, research 20 copy_people.md P-rules):
  heads tall by style / age / role: human-398 (Stratz ages), human-425 (age table), human-472 (manga roles),
  human-479 (comic 6.5 average, 8.75 hero), human-473 (deformed 3-5 H), human-436 (cartoon types), copy P4 (book adult
  5.5-6.5, book child 4.5-5, painterly adult 7-7.5), scale.md S3 (pixel 3.2-4.3 heads at 50-65 grid px)
  widths by sex and build: human-419 (bideltoid / waist / hip by BMI band), human-424 (sex switch), human-225
  hand 0.75-0.85 H: human-338, human-074 (0.82-0.86); foot 1.10-1.14 H: human-359; thigh 1.9-2.0 H (WAVE20 brief)
  crotch height fraction by age: human-425; child stature vs adult: human-399
"""
import random
import zlib


def srng(*salt):
    """a seeded rng that is stable across processes (no hash() randomisation)"""
    return random.Random(zlib.crc32(repr(salt).encode()))

# heads tall (adult) by style family: (lo, hi)
HEADS = {
    "paint": (7.0, 7.6),      # copy P4 painterly adult 1/7 - 1/7.5; human-424 7.26-7.37
    "ink": (7.0, 7.6),
    "anime": (6.6, 7.4),      # human-472 average adults 6-7 H, models 7-8
    "book": (5.6, 6.4),       # copy P4 children's-book adult 5.5-6.5
    "pixel": (6.4, 7.0),      # large pixel figures; small ones get the head ladder below
    "chibi": (2.8, 3.4),      # human-473 baby style 3 H
}
# age -> (heads tall realistic, stature vs adult man, crotch fraction)   human-398 / human-399 / human-425
AGES = [(1, 4.5, .40, .40), (3, 5.25, .54, .43), (5, 5.75, .62, .45), (8, 6.3, .73, .46), (10, 6.5, .79, .47),
        (13, 7.0, .90, .48), (16, 7.25, .98, .48), (30, 7.4, 1.0, .48), (70, 7.1, .97, .475)]

# front widths in H (bideltoid, waist, hip) by sex and build: human-419 (BMI 20-25 row), human-424
WIDTH = {"m": (2.00, 1.22, 1.36), "f": (1.86, 1.10, 1.48)}
BUILD = {   # multipliers (shoulder, waist, hip, limb girth)   human-248/249: girth changes, bones stay
    "normal": (1.0, 1.0, 1.0, 1.0), "slim": (.94, .88, .92, .86), "heavyset": (1.08, 1.38, 1.18, 1.22),
    "chubby": (1.04, 1.32, 1.16, 1.2), "muscular": (1.14, 1.04, 1.0, 1.2), "stocky": (1.1, 1.22, 1.1, 1.15),
}


def _lerp_table(age):
    if age <= AGES[0][0]:
        return AGES[0][1:]
    for a, b in zip(AGES, AGES[1:]):
        if a[0] <= age <= b[0]:
            t = (age - a[0]) / float(b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return AGES[-1][1:]


def age_years(age_word):
    return {"baby": 1, "toddler": 2.5, "child": 7, "kid": 7, "teen": 15, "adult": 30, "old": 72}.get(age_word, 30)


def pixel_heads(px):
    """small pixel figures carry the head (scale.md S3/S4, copy P4): heads tall by working-grid stature in px"""
    if px <= 24:
        return 2.9
    if px <= 40:
        return 2.9 + (px - 24) / 16.0 * .7        # 3.6 at 40
    if px <= 70:
        return 3.6 + (px - 40) / 30.0 * .8        # 4.4 at 70
    if px <= 130:
        return 4.4 + (px - 70) / 60.0 * 1.4       # 5.8 at 130
    return None


def canon(style="paint", age=30, sex="m", build="normal", px=200, seed=0, chibi=False, book=False):
    """the figure canon: a dict of head-unit lengths and widths plus heads tall N. `px` = standing stature in output
    (working) pixels; it sets the small-figure head ladder (pixel style) and the detail row."""
    r = srng(seed, "canon", style, age, sex, build)
    u = lambda lo, hi: lo + (hi - lo) * r.random()
    fam = "chibi" if chibi else ("book" if book and style in ("anime", "paint", "ink") else style)
    lo, hi = HEADS.get(fam, HEADS["paint"])
    N_ad = u(lo, hi)
    N_real, stat_k, crotch = _lerp_table(age)
    # children and old people scale the style's adult heads by the realistic ratio (human-398 ladder kept per style)
    N = N_ad * (N_real / 7.4) if not chibi else N_ad
    if style == "pixel" and not chibi:
        ph = pixel_heads(px)
        if ph is not None:
            N = min(N, ph * (N_real / 7.4) ** .5)
    elif px < 60 and not chibi:
        N *= .9 + .1 * max(0.0, (px - 30) / 30.0)   # scale.md S1: small heads enlarge a little in every medium
    if sex == "f" and not chibi and age >= 13:
        N -= u(.05, .15)                            # human-424 a woman 7.26 vs 7.37 heads
    w_sh, w_wa, w_hi = WIDTH["f" if sex == "f" else "m"]
    b = BUILD.get(build, BUILD["normal"])
    # narrower shoulders in children, in head units (the head is a bigger share): human-425 girth, copy P14
    kid = min(1.0, max(0.0, (age - 2) / 14.0))
    wk = .72 + .28 * kid
    if chibi:
        wk = .62
    C = dict(N=N, age=age, sex=sex, build=build, style=style, px=px, chibi=chibi)
    C["head_w"] = u(.74, .80) if age >= 13 else u(.82, .9)       # head width / height (rounder for children)
    C["neck"] = (.05 if age >= 13 else .03) * (0 if chibi else 1)   # chin ~0.33 H above the shoulder line (8 H canon)  # neck length below the chin
    if style == "pixel" and px < 48:
        C["neck"] = 0.0                                             # scale.md C4: no neck below 48 px
    C["neck_w"] = .5 * (.8 if sex == "f" else 1) * (.9 + .1 * b[3])
    # vertical landmarks, standing, from the sole (H units)
    crotch_h = crotch * N
    if chibi:
        crotch_h = .26 * N
    C["ankle_h"] = .045 * N * (1.0 if not chibi else 1.4)          # ankle bone .27 foot (human-359)
    C["hip_h"] = crotch_h + .03 * N                                  # hip joints ~ the trochanters, half the stature (human-209)
    leg = C["hip_h"] - C["ankle_h"]
    C["thigh"] = leg * u(.50, .52)
    C["shin"] = leg - C["thigh"]
    C["crown_h"] = N
    C["neckbase_h"] = N - 1.0 - C["neck"]
    C["torso"] = C["neckbase_h"] - C["hip_h"]                       # neck base to hip-joint line
    C["sh_drop"] = .15 if not chibi else .08                         # shoulder joint below the neck base
    # arm: fingertips reach mid-thigh adult (shoulder - fingertip span split .43 / .335 / .235, pydraw canon kept)
    tip = C["hip_h"] - C["thigh"] * (.48 if not chibi else .1)
    span = (C["neckbase_h"] - C["sh_drop"]) - tip
    C["upper"], C["fore"], C["hand"] = span * .43, span * .335, span * .235
    if not chibi:
        C["hand"] = min(max(C["hand"], .74), .86)                     # human-338 0.75-0.80 H, human-074 0.82-0.86
    C["foot"] = u(1.08, 1.14) * (.86 if sex == "f" else 1) * (1.0 if age >= 13 else .82 + .18 * kid)   # human-359
    if chibi:
        C["foot"] = .55
    # widths (front), H units
    C["sh_w"] = w_sh * b[0] * wk
    C["waist_w"] = w_wa * b[1] * wk
    C["hip_w"] = w_hi * b[2] * wk
    C["chest_d"] = (1.05 if sex == "m" else 1.0) * b[1] ** .5 * wk    # side depths
    C["belly_d"] = .9 * b[1] * wk
    C["hip_d"] = .95 * b[2] * wk
    g = b[3] * (.88 if sex == "f" else 1.0) * (.92 + .08 * kid)
    if chibi:
        g *= 1.15
    C["arm_w"] = (.50 * g, .44 * g, .40 * g, .24 * g)      # shoulder, mid upper arm, elbow, wrist
    C["leg_w"] = (.78 * g * (1.06 if sex == "f" else 1), .66 * g, .40 * g, .46 * g, .24 * g)   # top, mid thigh, knee, calf, ankle
    C["fat"] = max(0.0, b[1] - 1.0)
    if sex == "f" and C["fat"] > 0:
        # women carry weight on the hips, buttocks and thighs, not a belly ball (human-249 female zones)
        C["hip_w"] *= 1.0 + C["fat"] * .35
        C["waist_w"] /= 1.0 + C["fat"] * .3
        C["leg_w"] = (C["leg_w"][0] * (1 + C["fat"] * .4), C["leg_w"][1] * (1 + C["fat"] * .3)) + tuple(C["leg_w"][2:])
    return C


def stature_k(age):
    """stature of a person of this age relative to an adult (human-399)"""
    return _lerp_table(age)[1]
