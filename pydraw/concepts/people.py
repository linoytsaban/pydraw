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
    "dancer": dict(top=(245, 160, 195), bottom=(250, 205, 215), sleeves=False, dress="tutu", hair="bun",
                   arms="up", shoes=(245, 160, 195), main="top", gender="f"),
}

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
    "pirate": "pirate", "cowboy": "cowboy", "cowgirl": "cowgirl", "ninja": "ninja", "clown": "clown",
    "farmer": "farmer", "scientist": "scientist", "chemist": "scientist",
    "businessman": "business", "businesswoman": "business", "businessperson": "business",
    "student": "student", "schoolboy": "student", "schoolgirl": "student",
    "athlete": "athlete", "runner": "athlete", "jogger": "athlete", "sprinter": "athlete",
    "dancer": "dancer", "ballerina": "dancer", "ballet dancer": "dancer",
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
}
_IRREG = {"men": "man", "women": "woman", "children": "child", "people": "person", "ladies": "lady",
          "policemen": "policeman", "policewomen": "policewoman", "firemen": "fireman", "firewomen": "firewoman",
          "businessmen": "businessman", "businesswomen": "businesswoman", "gentlemen": "gentleman",
          "babies": "baby", "grannies": "granny", "witches": "witch", "princesses": "princess"}
# rule: bare "baby" is NOT registered: it is a size word ("baby elephant") and would steal those prompts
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
    age, gender = WORD_AGE.get(w, ("adult", None))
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
    elif kind == "headband":
        cv.capsule(hx - rx * .95, top + ry * .45, hx + rx * .95, top + ry * .45, max(.6, ry * .15), WHITE)
    elif kind == "clown":
        # rule: clown = big orange-red hair puffs on both sides of a bald crown + tiny party hat
        for s in (-1, 1):
            lit_ellipse(cv, L, hx + s * rx * 1.05, hy - ry * .25, rx * .62, ry * .6, (240, 90, 40))
        cv.poly([(hx - rx * .45, top + ry * .15), (hx + rx * .45, top + ry * .15), (hx + f * rx * .1, top - ry * 1.1)],
                L.shade((60, 170, 90), 0, -.3, .9))
        cv.ellipse(hx + f * rx * .1, top - ry * 1.1, max(.6, rx * .2), max(.6, rx * .2), (240, 220, 60))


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


def draw_person(cv, ctx, inst):
    L, rng, x, y = ctx.L, inst.rng, inst.x, inst.y
    H = inst.h
    f = -1 if inst.facing == "left" else 1
    in_chair = inst.bound is not None and getattr(inst.bound, "concept", "") == "wheelchair" and inst.rel == "on"
    if in_chair:
        f = -1 if inst.bound.facing == "left" else 1   # rule: a person in a wheelchair sits in it, facing its way
    word, role_name, age, gender = _role_age(getattr(inst, "word", ""))
    R = ROLES.get(role_name, {})
    skin = rng.choice(SKINS)
    hair = rng.choice(HAIRS)
    if skin[0] < 170 and hair[0] > 140:          # rule: very dark skin rarely pairs with blond hair; keep it plausible
        hair = HAIRS[rng.randrange(3)]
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
    if gender == "m" and age == "adult" and not R and rng.random() < .35:
        R = {"face": "beard_short"}               # rule: some men get a short beard: a strong "man" cue at 40 px

    # apply the role costume
    if R:
        shirt = R.get("top", shirt)
        pants = R.get("bottom", pants)
        shoes = R.get("shoes", shoes)
        if R.get("sleeves") is not None:
            sleeves = R["sleeves"]
        if R.get("hair"):
            style = R["hair"]
        elif style == "cap" and R.get("hat"):
            style = "short"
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
    if R.get("hair_col") == "greyish":
        hair = GREY_HAIR if rng.random() < .6 else hair
    elif R.get("hair_col"):
        hair = R["hair_col"]
    if role_name == "princess" and rng.random() < .6:
        hair = HAIRS[4]
    hand_item = R.get("hand")

    # age: proportions inside the same box
    bodyk, headk = 1.0, 1.0
    if age == "child":
        # rule: children = ~0.65 of adult height with a bigger head ratio (head ~1/5 of height instead of 1/7)
        bodyk, headk = .64, 1.4
        if style == "bald":
            style = "short"                       # rule: children are never bald
    elif age == "teen":
        bodyk, headk = .88, 1.08
    elif age == "old":
        # rule: old age = grey/white hair, slightly shorter, a forward stoop and a walking cane
        bodyk = .95
        hair = rng.choice([GREY_HAIR, (235, 235, 235), (170, 170, 175)])
        if style == "cap":
            style = "short"
        if not hand_item and inst.pose != "sitting":
            hand_item = "cane"
    if hat in ("chef", "wizard", "witch") or hand_item == "staff":
        bodyk *= .86                              # rule: tall hats/staffs must fit inside the box, so the body shrinks
    elif hat in ("crown", "tricorn", "cowboy", "fire", "police"):
        bodyk *= .93
    h = H * bodyk
    stoop = h * .025 * f if age == "old" else 0

    pose = "sitting" if in_chair else inst.pose
    if R.get("arms") == "up" and pose in (None, "standing"):
        pose = "arms_up"
    seated_on = pose == "sitting" and inst.bound is not None and inst.rel == "on"
    far = lambda c: scale(c, .78)                # rule: limbs on the far side are darker, giving 3/4 depth
    if dress and pose == "sitting":
        pants = shirt                             # rule: seated gown/robe: the cloth covers the thighs
    lr = h * .043                                # limb radius
    ar = h * .036                                # arm radius
    if role_name == "knight":
        lr, ar = lr * 1.15, ar * 1.2              # rule: armour bulks the limbs

    hip_y = y - h * .48
    sh_y = y - h * .80
    torso_x = x
    if pose == "sitting":
        hip_y = y if seated_on else y - h * .05
        sh_y = hip_y - h * .31
        torso_x = x - f * h * .04
    else:
        lean = {"running": .05, "walking": .015}.get(pose, 0) * f * h
        torso_x = x + lean

    # ---- cape behind everything
    if cape:
        cb = (hip_y + h * .02) if pose == "sitting" else y - h * (.02 if dress else .12)
        cw0, cw1 = h * .12, h * (.2 if dress else .16)
        cx0 = torso_x - f * h * .02
        cv.poly([(cx0 - cw0, sh_y + h * .01), (cx0 + cw0, sh_y + h * .01), (cx0 + cw1, cb), (cx0 - cw1, cb)],
                lambda px, py: L.shade(cape, (px - cx0) / (cw1 * 2), .1, .85))
        if role_name in ("king", "queen"):
            # rule: royal robe = red cape with a white fur (ermine) hem with black flecks
            cv.capsule(cx0 - cw1, cb - h * .015, cx0 + cw1, cb - h * .015, h * .022, (245, 245, 240))
            for k in range(-2, 3):
                cv.ellipse(cx0 + k * cw1 * .4, cb - h * .015, max(.5, h * .007), max(.5, h * .009), BLACK)
    if R.get("backpack") is not None:
        bpc = R["backpack"] if R["backpack"] is not True else (pcol if pcol and main != "top" else (60, 110, 190))
        if bpc == shirt:
            bpc = (230, 120, 40)
        bx = torso_x - f * h * .13
        lit_ellipse(cv, L, bx, sh_y + h * .13, h * .085, h * .14, bpc)

    # ---- legs
    if pose == "sitting":
        _ground_shadow(cv, x + f * h * .05, y if not seated_on else y + h * .02, h * .16, h * .025)
        hx = torso_x
        for s, col in ((-1, far(pants)), (1, pants)):
            kx, ky = hx + f * h * .2 + s * h * .02, hip_y - (h * .02 if seated_on else h * .14)
            cv_foot_y = hip_y + (h * .22 if seated_on else h * .03)
            fx = kx + f * h * (.02 if seated_on else .07)
            lit_capsule(cv, L, hx + s * h * .025, hip_y - h * .03, kx, ky, lr * 1.05, col)
            shin = col if not R.get("shorts") else (skin if s > 0 else far(skin))
            lit_capsule(cv, L, kx, ky, fx, cv_foot_y - h * .02, lr * .9, shin)
            lit_ellipse(cv, L, fx + f * h * .025, cv_foot_y - h * .015, h * .045, h * .022, shoes if s > 0 else far(shoes))
    else:
        _ground_shadow(cv, x, y, h * .14, h * .022)
        stride = {"walking": .09, "running": .15}.get(pose, 0)
        for s, col in ((-1, far(pants)), (1, pants)):
            hipx = x + s * h * .045
            if pose == "running":
                # rule: running = near leg reaches forward with a bent knee, far leg kicks up behind
                if s > 0:
                    kx, ky = hipx + f * h * .11, y - h * .29
                    fx, fy = kx + f * h * .03, y
                else:
                    kx, ky = hipx - f * h * .02, y - h * .24
                    fx, fy = hipx - f * h * .17, y - h * .13
            elif stride:
                # rule: walking = scissor legs; the near leg goes forward, the far leg back
                fx = x + f * s * h * stride * 1.2
                kx = (hipx + fx) / 2 + f * h * .01
                ky, fy = y - h * .25, y
            else:
                fx = x + s * h * .055
                kx, ky, fy = (hipx + fx) / 2, y - h * .25, y
            lit_capsule(cv, L, hipx, hip_y, kx, ky, lr * 1.08, col)
            shin = col if not R.get("shorts") else (skin if s > 0 else far(skin))
            if dress == "tutu":
                shin = col
            lit_capsule(cv, L, kx, ky, fx, fy - h * .045, lr * .95, shin)
            sc = shoes if s > 0 else far(shoes)
            if R.get("boots"):
                # rule: boots = the shoe colour runs up the shin, a clear "costume" cue (cowboy, pirate, firefighter)
                cv.capsule(kx + (fx - kx) * .45, ky + (fy - ky) * .45, fx, fy - h * .04, lr * 1.05, sc)
            bs = 1.5 if R.get("big_shoes") else 1.0   # rule: clowns wear huge shoes
            lit_ellipse(cv, L, fx + f * h * .022 * bs, fy - h * .02, h * .048 * bs, h * .024 * max(1, bs * .8), sc)
        if skirt:
            cv.poly([(torso_x - h * .1, hip_y - h * .04), (torso_x + h * .1, hip_y - h * .04),
                     (torso_x + h * .14, y - h * .3), (torso_x - h * .14, y - h * .3)], L.shade(pants, 0, .2, .95))
        if dress == "gown":
            # rule: gown = bell skirt from the waist to the floor, flaring wider than the shoulders
            gw = h * .2
            cv.poly([(torso_x - h * .085, hip_y - h * .05), (torso_x + h * .085, hip_y - h * .05),
                     (torso_x + gw * .8, y - h * .2), (torso_x + gw, y - h * .01), (torso_x - gw, y - h * .01),
                     (torso_x - gw * .8, y - h * .2)],
                    lambda px, py: L.shade(shirt, (px - torso_x) / (gw * 1.8), .1, .9))
            cv.capsule(torso_x - gw, y - h * .02, torso_x + gw, y - h * .02, h * .02, L.shade(scale(shirt, .85), 0, .3, .9))
        elif dress == "robe":
            # rule: robe = one long cloth from shoulders to the ankles, only the shoe tips show
            rw = h * .16
            cv.poly([(torso_x - h * .11, sh_y + h * .03), (torso_x + h * .11, sh_y + h * .03),
                     (torso_x + rw, y - h * .03), (torso_x - rw, y - h * .03)],
                    lambda px, py: L.shade(shirt, (px - torso_x) / (rw * 1.8), .05, .9))
        elif dress == "tutu":
            # rule: tutu = a wide flat flared disc at the hips (ballerina)
            cv.ellipse(torso_x, hip_y + h * .03, h * .17, h * .05, L.shade(lighter(shirt, .3), 0, -.3, .9))
            cv.ellipse(torso_x, hip_y + h * .05, h * .15, h * .035, L.shade(shirt, 0, .3, .9))

    # ---- arms (far arm behind torso)
    sw = h * .115
    if R.get("puff"):
        sleeves = False
    sleeve_c = coat or (vest and shirt) or shirt
    if role_name == "knight":
        sleeve_c = metal

    def arm(s, front):
        col_sleeve = sleeve_c if front else far(sleeve_c)
        col_skin = skin if front else far(skin)
        if role_name == "knight":
            col_skin = scale(metal, .85) if front else far(metal)
        elif role_name in ("ninja",):
            col_skin = BLACK
        ax, ay = torso_x + stoop * .5 + s * sw, sh_y + h * .03
        if pose == "running":
            sx = f * s * .1
            ex, ey = ax + h * sx, ay + h * .14
            hx2, hy2 = ex + f * h * .09, ey - h * .05
        elif pose == "walking":
            ex, ey = ax + f * s * h * .045 + s * h * .015, ay + h * .15
            hx2, hy2 = ex + f * s * h * .04, ey + h * .13
        elif pose == "sitting":
            ex, ey = ax + s * h * .02 + f * h * .02, ay + h * .15
            hx2, hy2 = ex + f * h * .1, ey + h * .06
        elif pose == "arms_up":
            # rule: dancer: both arms raised in an arch above the head
            ex, ey = ax + s * h * .07, ay - h * .1
            hx2, hy2 = ax + s * h * .03, ay - h * .25
        elif front and hand_item in ("sword", "cutlass", "sceptre", "flask", "ninja_sword"):
            # rule: the near arm bends forward to hold a raised prop
            ex, ey = ax + f * h * .03, ay + h * .15
            hx2, hy2 = ex + f * h * .1, ey + h * .02
        elif front and hand_item in ("staff", "pitchfork", "broom"):
            ex, ey = ax + f * h * .04, ay + h * .13
            hx2, hy2 = ex + f * h * .06, ey + h * .03
        elif front and hand_item == "cane":
            ex, ey = ax + f * h * .04, ay + h * .15
            hx2, hy2 = ex + f * h * .05, ey + h * .12
        else:
            # rule: relaxed arms hang slightly away from the body so the silhouette shows a gap
            ex, ey = ax + s * h * .03, ay + h * .155
            hx2, hy2 = ex + s * h * .015, ey + h * .15
        if R.get("puff"):
            lit_ellipse(cv, L, ax, ay + h * .015, ar * 1.6, ar * 1.5, col_sleeve)   # rule: princess puff sleeves
        wide = 1.35 if dress == "robe" else 1.0
        if sleeves:
            lit_capsule(cv, L, ax, ay, ex, ey, ar * 1.1 * wide, col_sleeve)
            lit_capsule(cv, L, ex, ey, hx2, hy2, ar * wide, col_sleeve)
        else:
            lit_capsule(cv, L, ex, ey, hx2, hy2, ar * .85, col_skin)
            lit_capsule(cv, L, ax, ay, (ax + ex) / 2 + (ex - ax) * .1, (ay + ey) / 2 + (ey - ay) * .1, ar * 1.15, col_sleeve)
        hand_c = col_skin
        if role_name in ("knight",):
            hand_c = scale(metal, .8)
        lit_ellipse(cv, L, hx2, hy2 + h * .012, ar * 1.05, ar * 1.15, hand_c)
        return hx2, hy2 + h * .012

    arm(-f, False)
    # ---- torso
    tw = h * .088
    tx0 = torso_x + stoop * .5

    def torso_col(px, py):
        base = shirt
        if stripes == "pirate":
            # rule: pirate = bold horizontal red/white stripes on the shirt
            base = shirt if int((py - sh_y) / max(1.2, h * .035)) % 2 == 0 else (200, 40, 45)
        elif stripes == "reflect" and abs((py - sh_y) - h * .2) < h * .018:
            base = (235, 235, 210)               # rule: firefighter coat = reflective silver band round the middle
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
        return L.shade(base, (px - tx0) / (sw * 1.6), -.15 + .3 * (py - sh_y) / max(1, hip_y - sh_y), .9)
    cv.poly([(tx0 - sw, sh_y + h * .02), (tx0 + sw, sh_y + h * .02), (tx0 + tw, hip_y + h * .02),
             (tx0 - tw, hip_y + h * .02)], torso_col)
    lit_capsule(cv, L, tx0 - sw + h * .02, sh_y + h * .035, tx0 + sw - h * .02, sh_y + h * .035, h * .04,
                shirt if stripes != "pirate" else shirt)
    if not skirt and pose != "sitting" and not dress:
        cv.capsule(tx0 - tw, hip_y + h * .02, tx0 + tw, hip_y + h * .02, h * .018, L.shade(pants, 0, -.2, .9))
    if R.get("suit"):
        # rule: suit = dark jacket with a white shirt V and lapels
        cv.poly([(tx0 - h * .045, sh_y + h * .005), (tx0 + h * .045, sh_y + h * .005), (tx0 + f * h * .005, sh_y + h * .15)], WHITE)
    elif coat:
        # rule: lab/doctor coat = long white coat to the knees, open down the front over a coloured shirt
        cb = (hip_y + h * .02) if pose == "sitting" else y - h * .26
        cw = h * .14
        cv.poly([(tx0 - sw * 1.02, sh_y + h * .02), (tx0 + sw * 1.02, sh_y + h * .02), (tx0 + cw, cb), (tx0 - cw, cb)],
                lambda px, py: L.shade(coat, (px - tx0) / (cw * 1.8), 0, .9))
        ox = tx0 + f * h * .025
        cv.poly([(ox - h * .03, sh_y + h * .01), (ox + h * .03, sh_y + h * .01), (ox + h * .012, hip_y - h * .02),
                 (ox - h * .012, hip_y - h * .02)], L.shade(shirt, 0, 0, .95))
        cv.capsule(ox, hip_y - h * .02, ox, cb, max(.5, h * .006), scale(coat, .75))
    elif vest:
        for s in (-1, 1):
            cv.poly([(tx0 + s * sw * .95, sh_y + h * .03), (tx0 + s * h * .025, sh_y + h * .05),
                     (tx0 + s * h * .03, hip_y), (tx0 + s * tw, hip_y)], L.shade(vest, s * .4, 0, .9))
    elif tabard:
        # rule: knight's tabard = a coloured tunic over the armour, with a light cross
        cv.poly([(tx0 - sw * .8, sh_y + h * .04), (tx0 + sw * .8, sh_y + h * .04), (tx0 + tw * 1.1, y - h * .33),
                 (tx0 - tw * 1.1, y - h * .33)], lambda px, py: L.shade(tabard, (px - tx0) / (sw * 1.6), 0, .9))
        cv.capsule(tx0, sh_y + h * .07, tx0, y - h * .37, max(.6, h * .016), (240, 230, 200))
        cv.capsule(tx0 - tw * .8, sh_y + h * .14, tx0 + tw * .8, sh_y + h * .14, max(.6, h * .016), (240, 230, 200))
    elif R.get("overalls"):
        # rule: overalls = denim bib on the chest with two straps over the shoulders
        cv.poly([(tx0 - h * .06, sh_y + h * .1), (tx0 + h * .06, sh_y + h * .1), (tx0 + tw, hip_y + h * .03),
                 (tx0 - tw, hip_y + h * .03)], L.shade(pants, 0, 0, .95))
        for s in (-1, 1):
            cv.capsule(tx0 + s * h * .05, sh_y + h * .11, tx0 + s * h * .07, sh_y + h * .02, max(.6, h * .016), pants)
    elif dress != "robe" and role_name not in ("knight", "ninja", "clown"):
        # rule: a small V neckline in skin tone reads as "shirt" rather than a coloured block
        cv.poly([(tx0 - h * .03, sh_y + h * .005), (tx0 + h * .03, sh_y + h * .005), (tx0 + f * h * .005, sh_y + h * .05)], skin)
    if R.get("buttons"):
        for k in range(3):                         # chef's double-breasted buttons
            for s in (-1, 1):
                cv.ellipse(tx0 + f * h * .01 + s * h * .025, sh_y + h * (.08 + k * .07), max(.5, h * .007), max(.5, h * .007), (150, 150, 150))
    belt = R.get("belt")
    if belt and pose != "sitting":
        bc = (200, 40, 40) if belt == "red" else (50, 38, 30)
        cv.capsule(tx0 - tw, hip_y, tx0 + tw, hip_y, max(.6, h * .016), bc)
        if belt is True:
            cv.ellipse(tx0 + f * h * .01, hip_y, max(.6, h * .014), max(.6, h * .012), GOLD)
    if R.get("backpack") is not None and pose != "sitting":
        # rule: backpack straps cross the front of the shoulders so the bag reads even though it is behind the body
        for s_ in (-1, 1):
            cv.capsule(tx0 + s_ * h * .07, sh_y + h * .02, tx0 + s_ * h * .06, sh_y + h * .17, max(.6, h * .016), scale(bpc, .8))
    if R.get("badge"):
        _star(cv, tx0 + f * h * .055, sh_y + h * .08, max(.8, h * .018), GOLD)
    neck = R.get("neck")
    if neck == "tie":
        tc = (180, 30, 40) if pcol is None else (200, 40, 45) if sum(shirt) > 200 else (180, 30, 40)
        cv.poly([(tx0 + f * h * .005 - h * .012, sh_y + h * .02), (tx0 + f * h * .005 + h * .012, sh_y + h * .02),
                 (tx0 + f * h * .005 + h * .016, sh_y + h * .13), (tx0 + f * h * .005, sh_y + h * .16),
                 (tx0 + f * h * .005 - h * .016, sh_y + h * .13)], tc)
    elif neck == "stethoscope":
        # rule: stethoscope = dark tube hanging round the neck down the chest, silver disc at the end
        sc_ = (50, 50, 58)
        cv.capsule(tx0 - h * .04, sh_y + h * .01, tx0 - h * .035, sh_y + h * .12, max(.6, h * .009), sc_)
        cv.capsule(tx0 + h * .04, sh_y + h * .01, tx0 + h * .035, sh_y + h * .1, max(.6, h * .009), sc_)
        cv.ellipse(tx0 + h * .035, sh_y + h * .12, max(.7, h * .016), max(.7, h * .016), (200, 205, 215))
    elif neck == "bandana":
        cv.poly([(tx0 - h * .05, sh_y), (tx0 + h * .05, sh_y), (tx0 + f * h * .01, sh_y + h * .07)], (200, 40, 40))
    elif neck == "scarf_red":
        cv.capsule(tx0 - h * .04, sh_y + h * .01, tx0 + h * .04, sh_y + h * .01, max(.6, h * .018), (210, 50, 45))
    elif neck == "ruff":
        for k in range(-2, 3):                     # clown ruff collar
            cv.ellipse(tx0 + k * h * .03, sh_y + h * .01, h * .025, h * .02, WHITE if k % 2 else (240, 120, 160))

    # ---- head
    hk = headk
    hh = h * hk
    head_cx = torso_x + stoop * 1.5 + f * hh * .012
    head_cy = sh_y - (h * .03 + hh * .065)
    hr_x, hr_y = hh * .066, hh * .077
    if style in ("long", "pony"):
        # rule: long hair = a rounded mass behind the head down to the shoulders, drawn BEFORE the neck
        # (drawn after, it reads as a beard)
        bx = head_cx - f * hh * .012
        lit_ellipse(cv, L, bx, head_cy - hh * .005, hr_x * 1.18, hr_y * 1.08, hair)
        drop = hh * (.1 if style == "long" else .07)
        # rule: in 3/4 view the hair falls behind the far shoulder, keeping the chin/neck clear
        wid = hr_x * (.8 if style == "long" else .5)
        hx0 = bx - f * hr_x * (.4 if style == "long" else .85)
        cv.poly([(hx0 - wid, head_cy), (hx0 + wid, head_cy), (hx0 + wid * .95, sh_y + drop * .3),
                 (hx0 - wid * .95, sh_y + drop * .3)], L.shade(hair, -f * .3, 0, .9))
    neck_c = scale(skin, .9) if role_name not in ("knight", "ninja") else (metal if role_name == "knight" else BLACK)
    lit_capsule(cv, L, tx0, sh_y + h * .01, head_cx, head_cy + hh * .04, h * .026, neck_c)
    # arm in front after the neck so a raised prop arm overlaps the chest
    near_hand = arm(f, True)

    if role_name == "knight":
        # rule: knight = closed steel great-helm (rounded box) with a dark visor slit and a coloured plume
        kx_, ky_ = head_cx, head_cy - hh * .005
        hw_, hh_ = hr_x * 1.15, hr_y * 1.12
        cv.poly([(kx_ - hw_, ky_ - hh_ * .6), (kx_ + hw_, ky_ - hh_ * .6), (kx_ + hw_ * .95, ky_ + hh_), (kx_ - hw_ * .95, ky_ + hh_)],
                lambda px, py: L.shade(metal, (px - kx_) / (hw_ * 2), 0, .9))
        lit_ellipse(cv, L, kx_, ky_ - hh_ * .55, hw_, hh_ * .5, metal)
        cv.capsule(kx_ - hw_ * .75 + f * hw_ * .2, ky_ - hh_ * .05, kx_ + hw_ * .9 * f + f * hw_ * .05, ky_ - hh_ * .05,
                   max(.6, hh_ * .12), (25, 25, 30))
        plume = tabard if tabard else (200, 40, 40)
        lit_ellipse(cv, L, kx_ - f * hw_ * .25, ky_ - hh_ * 1.25, hw_ * .5, hh_ * .45, plume)
        hand_x, hand_y = near_hand
        _draw_hand_item(cv, L, "sword", hand_x, hand_y, h, f, y, None)
        lit_ellipse(cv, L, hand_x, hand_y, ar * 1.05, ar * 1.15, scale(metal, .8))
        if R.get("shield"):
            # rule: shield on the far side, kite-shaped, in the tabard colour with a light cross
            sx, sy = torso_x - f * h * .1, sh_y + h * .2
            pts = [(sx - h * .08, sy - h * .11), (sx + h * .08, sy - h * .11), (sx + h * .075, sy + h * .03), (sx, sy + h * .13),
                   (sx - h * .075, sy + h * .03)]
            cv.poly(pts, L.shade(plume, -f * .3, 0, .9))
            cv.capsule(sx, sy - h * .09, sx, sy + h * .1, max(.6, h * .014), (240, 230, 200))
            cv.capsule(sx - h * .06, sy - h * .03, sx + h * .06, sy - h * .03, max(.6, h * .014), (240, 230, 200))
        return

    if style == "bun":
        lit_ellipse(cv, L, head_cx - f * hh * .015, head_cy - hr_y * 1.05, hh * .035, hh * .03, hair)
    # rule: 3/4 head = hair mass shifted back, face shifted toward the facing side
    bald = style == "bald" or hat in ("clown", "ninja")
    if not bald:
        lit_ellipse(cv, L, head_cx - f * hh * .008, head_cy - hh * .012, hr_x * 1.08, hr_y * 1.02, hair)
    face_c = skin if hat != "clown" else (250, 245, 240)     # rule: clown face paint = white face
    if hat == "ninja":
        # rule: ninja = whole head in a black hood, only a skin-coloured eye slit shows
        lit_ellipse(cv, L, head_cx, head_cy - hh * .005, hr_x * 1.08, hr_y * 1.05, BLACK)
        cv.capsule(head_cx - hr_x * .3 + f * hr_x * .25, head_cy + hh * .004, head_cx + f * hr_x * .85, head_cy + hh * .004,
                   max(.7, hh * .016), skin)
        cv.capsule(head_cx - f * hr_x * .9, head_cy - hr_y * .3, head_cx - f * hr_x * 1.6, head_cy + hr_y * .2, max(.5, hh * .01), (200, 40, 40))
    else:
        lit_ellipse(cv, L, head_cx + f * hh * .009, head_cy + hh * .01, hr_x * .9, hr_y * .88, face_c)
        if not bald:
            cv.ellipse(head_cx + f * hh * .004, head_cy - hr_y * .6, hr_x * .9, hr_y * .32, L.shade(hair, 0, -.6, .8))
        if style == "bald" and age == "old":
            # rule: bald old man keeps grey tufts above the ears
            cv.ellipse(head_cx - f * hr_x * .55, head_cy - hr_y * .1, hr_x * .45, hr_y * .35, L.shade(hair, 0, -.3, .9))
        if style == "cap" and not hat:
            capc = scale(shirt, .8) if inst.color else rng.choice(SHIRTS)
            cv.ellipse(head_cx, head_cy - hr_y * .6, hr_x * 1.05, hr_y * .55, L.shade(capc, 0, -.6, .8))
            cv.capsule(head_cx + f * hr_x * .3, head_cy - hr_y * .3, head_cx + f * hr_x * 1.5, head_cy - hr_y * .3, hh * .012, scale(capc, .7))
        cv.ellipse(head_cx - f * hr_x * .72, head_cy + hh * .012, hh * .013, hh * .019, scale(skin, .88))
        ey = head_cy + hh * .006
        er = max(hh * .0085, .55)
        for e in (-1, 1):
            exx = head_cx + f * hh * .012 + e * hh * .024
            cv.ellipse(exx, ey, er, er * 1.25, (35, 25, 25))
        if h > 60 and R.get("face") not in ("beard", "beard_long"):
            cv.capsule(head_cx + f * hh * .006 - hh * .012, head_cy + hh * .042, head_cx + f * hh * .006 + hh * .012, head_cy + hh * .042,
                       max(.5, hh * .004), (170, 80, 75))
            cv.ellipse(head_cx + f * hh * .04, head_cy + hh * .03, hh * .012, hh * .007, (240, 140, 130), alpha=.35)
    face = R.get("face")
    if face in ("beard", "beard_long", "beard_short"):
        # rule: beard = a hair-coloured mass under the face; wizards get a long white one down the chest
        bc = hair if face != "beard_long" else (238, 238, 240)
        fx_ = head_cx + f * hh * .012
        if face == "beard_long":
            cv.poly([(fx_ - hr_x * .8, head_cy + hr_y * .2), (fx_ + hr_x * .8, head_cy + hr_y * .2),
                     (fx_ + hr_x * .25, sh_y + hh * .13), (fx_ - hr_x * .1, sh_y + hh * .17)],
                    lambda px, py: L.shade(bc, (px - fx_) / (hr_x * 2), .1, .9))
        else:
            k = .7 if face == "beard" else .5
            cv.ellipse(fx_, head_cy + hr_y * .55, hr_x * .78, hr_y * .48 * k + hr_y * .1, L.shade(bc, 0, .3, .9))
        cv.capsule(fx_ - hr_x * .35, head_cy + hr_y * .3, fx_ + hr_x * .45, head_cy + hr_y * .3, max(.6, hh * .011), bc)
    elif face == "eyepatch":
        # rule: pirate eyepatch on the near eye + strap across the head
        ex_ = head_cx + f * hh * .036
        cv.capsule(head_cx - f * hr_x * .8, head_cy - hr_y * .45, ex_ + f * hr_x * .2, head_cy + hh * .003, max(.5, hh * .007), BLACK)
        cv.ellipse(ex_, head_cy + hh * .007, max(.8, hh * .018), max(.8, hh * .016), BLACK)
        cv.ellipse(head_cx + f * hh * .012, head_cy + hr_y * .6, hr_x * .7, hr_y * .3, L.shade(hair, 0, .3, .9))
    elif face == "clown":
        cv.ellipse(head_cx + f * hr_x * .55, head_cy + hh * .022, max(.9, hh * .022), max(.9, hh * .022), (230, 30, 35))
        cv.capsule(head_cx + f * hh * .0 - hh * .02, head_cy + hh * .045, head_cx + f * hh * .03 + hh * .02, head_cy + hh * .045,
                   max(.6, hh * .009), (220, 40, 50))
    elif face == "goggles":
        # rule: scientist safety goggles = pale blue lenses with a dark strap across the eyes
        cv.capsule(head_cx - f * hr_x * .9, head_cy, head_cx + f * hr_x * .9, head_cy, max(.5, hh * .008), (40, 40, 50))
        for e in (-1, 1):
            exx = head_cx + f * hh * .012 + e * hh * .025
            cv.ellipse(exx, head_cy + hh * .004, max(.8, hh * .019), max(.8, hh * .018), (40, 40, 50))
            cv.ellipse(exx, head_cy + hh * .004, max(.6, hh * .013), max(.6, hh * .012), (170, 220, 245))
    if hat:
        _draw_hat(cv, L, hat, head_cx, head_cy, hr_x, hr_y, f, shirt, rng)
    if hand_item:
        hand_x, hand_y = near_hand
        _draw_hand_item(cv, L, hand_item, hand_x, hand_y, h, f, y, shirt)
        # rule: the hand is redrawn over the prop handle so it reads as "holding"
        lit_ellipse(cv, L, hand_x, hand_y, ar * 1.05, ar * 1.15, skin if role_name != "ninja" else BLACK)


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
    if inst.pose == "flying":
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
concept("person", height=1.75, aspect=.38, row="front", setting="street", on_top=.55, default_color=None,
        synonyms=["man", "woman", "boy", "girl", "child", "kid", "guy", "lady", "pedestrian", "human", "adult",
                  "teenager", "student", "player", "tourist"] + ROLE_SYNONYMS,
        plurals={"person": "people", "man": "men", "woman": "women", "child": "children", "human": "humans",
                 "lady": "ladies", "guy": "guys", "policeman": "policemen", "policewoman": "policewomen",
                 "fireman": "firemen", "firewoman": "firewomen", "businessman": "businessmen",
                 "businesswoman": "businesswomen", "gentleman": "gentlemen", "old man": "old men",
                 "old woman": "old women", "elderly man": "elderly men", "elderly woman": "elderly women",
                 "baby boy": "baby boys"})(draw_person)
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
