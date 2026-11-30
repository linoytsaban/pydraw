"""Birds on the creature rig (wave 15, animals lane): built the way bird illustrators build them.

- the body is an egg (breast forward, tapering to the vent), the head a ball on a short S-neck, the beak a cone with its
  own colour (hooked for raptors / owls, flat and broad for ducks), legs = a thin tarsus + toes that wrap a perch
- FEATHER GROUPS as overlapping cards (thin ellipsoids, each its own tag so the overlaps draw lines): folded wing =
  the shoulder coverts patch, a row of greater coverts, the secondaries stacked behind them and the long primaries
  converging to a point past the base of the tail; open wing = an arm (shoulder -> elbow -> wrist -> hand) with the
  primaries fanned from the hand, the secondaries along the forearm, coverts over the leading edge; tail = a fan of
  rectrices (forked for swallows)
- postures: perched (upright, tail down, toes on the branch line), standing / walking (duck, goose, gull: level body),
  swimming (body on the water line, nothing drawn below it), flying (wings up / down / glide by the instance number,
  so a flock flaps), soaring raptors with fingered primaries.
Units: perched / standing height = 1. Outputs like creature.py (pixel canvas + part ids + normals + feather direction)."""
import math
import numpy as np
from . import core
from .core import V, unit, ell, tube
from .creature import rot_pitch, rot_yaw, rot_roll, _look, _sm, _cam, _bbox2, on, _lum, _mixc, PART_IDS
from .sdfraster import raster_sdf

PART_IDS = dict(PART_IDS)
PART_IDS.update({"feather": 213, "primary": 214, "secondary": 215, "covert": 216, "beak": 217, "face": 218})

B0 = dict(bl=.62, bw=.36, bh=.38, post=35, neck=.12, nang=70, head=.19, beak=.12, beak_r=.045, hook=0, bill=0,
          eye=.2, eye_fwd=.2, tail=.42, tail_w=.2, tail_ang=-25, fork=0, leg=.18, toe=.12, legcol=(150, 110, 90),
          wing=1.0, prim=.42, pointed=1, fingers=0, crest=0, tufts=0, disc=0, upright=False,
          col=dict(base=(130, 100, 76), belly=(232, 220, 200), beak=(70, 60, 56)))
BIRDS = {
    "songbird": dict(),
    "robin": dict(col=dict(base=(128, 112, 96), belly=(232, 116, 52), vent=(238, 230, 216), beak=(60, 50, 40),
                           eyering=(240, 236, 220))),
    "sparrow": dict(col=dict(base=(150, 108, 70), belly=(222, 212, 190), cap=(120, 100, 90), streak=(70, 50, 36),
                             beak=(70, 60, 50), wingbar=(236, 226, 200))),
    "bluebird": dict(col=dict(base=(70, 120, 215), belly=(226, 140, 80), beak=(40, 36, 36))),
    "cardinal": dict(crest=1, col=dict(base=(205, 35, 40), belly=(215, 50, 50), mask=(30, 24, 24), beak=(240, 130, 60))),
    "canary": dict(col=dict(base=(245, 210, 60), belly=(250, 232, 120), beak=(236, 190, 140))),
    "crow": dict(bl=.72, beak=.24, beak_r=.07, col=dict(base=(36, 34, 42), belly=(46, 44, 54), beak=(30, 28, 32)),
                 legcol=(40, 36, 40)),
    "pigeon": dict(bl=.7, head=.17, beak=.1, col=dict(base=(140, 142, 156), belly=(170, 165, 180), neck=(110, 150, 140),
                                                     wingbar=(60, 60, 70), beak=(60, 56, 60)), legcol=(210, 110, 110)),
    "swallow": dict(bl=.62, bh=.3, prim=.62, tail=.62, fork=1, wing=1.25,
                    col=dict(base=(36, 56, 110), belly=(240, 232, 222), throat=(190, 80, 50), beak=(30, 26, 26))),
    "parrot": dict(beak=.2, beak_r=.09, hook=1, tail=.8, col=dict(base=(60, 170, 70), belly=(80, 190, 90),
                   prim_col=(40, 100, 200), face=(240, 210, 60), beak=(60, 50, 50))),
    "gull": dict(bl=.78, bh=.34, post=12, neck=.14, beak=.22, beak_r=.05, prim=.6, wing=1.5, tail=.32, leg=.3,
                 legcol=(232, 160, 100), col=dict(base=(244, 244, 242), wing=(178, 186, 198), belly=(248, 248, 246), headc=(248, 248, 246),
                                                  prim_col=(30, 30, 34), beak=(240, 200, 60))),
    "eagle": dict(bl=.85, bw=.42, bh=.42, post=45, neck=.14, head=.2, beak=.2, beak_r=.075, hook=1, prim=.5, wing=1.9,
                  fingers=1, tail=.45, tail_w=.28, leg=.2, legcol=(236, 196, 60), eye_fwd=.45,
                  col=dict(base=(92, 62, 40), belly=(84, 56, 36), headc=(246, 244, 238), tailc=(246, 244, 238),
                           beak=(240, 196, 60), iris=(236, 200, 60))),
    "hawk": dict(parent="eagle", col=dict(base=(120, 84, 56), belly=(236, 224, 204), streak=(110, 76, 50),
                                          tailc=(186, 92, 48), beak=(60, 56, 60), cere=(236, 200, 60))),
    "owl": dict(bl=.62, bw=.42, bh=.42, post=78, neck=.02, head=.36, beak=.08, beak_r=.04, hook=1, eye=.3, eye_fwd=1.0,
                tail=.2, leg=.1, prim=.3, disc=1, tufts=1, upright=True, legcol=(180, 150, 110),
                col=dict(base=(140, 100, 64), belly=(226, 206, 170), discc=(226, 206, 170), streak=(96, 66, 44),
                         beak=(70, 62, 60), iris=(250, 206, 40))),
    "barn owl": dict(parent="owl", tufts=0, col=dict(base=(205, 160, 95), belly=(246, 238, 222), discc=(250, 246, 238),
                                                     beak=(230, 210, 190), iris=(20, 16, 18), streak=None)),
    "snowy owl": dict(parent="owl", tufts=0, col=dict(base=(238, 236, 230), belly=(246, 245, 240), discc=(250, 250, 246),
                                                      streak=(60, 56, 60), beak=(50, 46, 50), iris=(250, 206, 40))),
    "duck": dict(bl=.85, bw=.38, bh=.34, post=8, neck=.16, nang=80, head=.17, beak=.2, beak_r=.06, bill=1, tail=.18,
                 leg=.12, legcol=(240, 140, 50), prim=.32,
                 col=dict(base=(150, 120, 96), belly=(196, 180, 160), headc=(40, 110, 60), collar=(246, 246, 240),
                          breast=(120, 74, 54), spec=(70, 80, 200), beak=(236, 200, 60))),
    "goose": dict(bl=.9, bw=.4, bh=.36, post=12, neck=.42, nang=78, head=.15, beak=.18, beak_r=.055, bill=1, tail=.2,
                  leg=.22, legcol=(40, 36, 36), prim=.4,
                  col=dict(base=(140, 120, 98), belly=(220, 212, 196), headc=(36, 32, 34), cheek=(246, 244, 238),
                           beak=(40, 36, 36))),
    "swan": dict(parent="goose", neck=.55, nang=88, head=.14, col=dict(base=(246, 245, 240), belly=(246, 245, 240),
                                                                     headc=(246, 245, 240), beak=(236, 120, 50),
                                                                     knob=(30, 26, 26)), legcol=(40, 36, 36)),
    "duckling": dict(bl=.7, bw=.42, bh=.42, post=10, neck=.1, nang=80, head=.27, beak=.13, beak_r=.05, bill=1, tail=.08,
                     leg=.14, legcol=(240, 150, 50), prim=.12, wing=.6, eye=.2,
                     col=dict(base=(250, 212, 80), belly=(252, 230, 140), beak=(240, 140, 40), wing=(244, 200, 70))),
    "gosling": dict(parent="duckling", col=dict(base=(200, 190, 110), belly=(226, 218, 160), beak=(50, 46, 40))),
    "chick": dict(parent="duckling", bill=0, beak=.08, beak_r=.04, col=dict(base=(250, 220, 90), beak=(240, 150, 40))),
    "chicken": dict(bl=.7, bw=.4, bh=.46, post=22, neck=.16, head=.18, beak=.1, beak_r=.05, tail=.42, tail_ang=40,
                    leg=.24, legcol=(236, 190, 70), prim=.3, comb=1,
                    col=dict(base=(170, 90, 44), belly=(150, 80, 40), tailc=(40, 50, 40), beak=(236, 190, 70))),
}
SYN = {"robin": "robin", "sparrow": "sparrow", "finch": "sparrow", "wren": "sparrow", "bluebird": "bluebird",
       "blue jay": "bluebird", "jay": "bluebird", "cardinal": "cardinal", "canary": "canary", "crow": "crow",
       "raven": "crow", "blackbird": "crow", "pigeon": "pigeon", "dove": "pigeon", "swallow": "swallow",
       "swift": "swallow", "parrot": "parrot", "parakeet": "parrot", "macaw": "parrot", "gull": "gull",
       "seagull": "gull", "eagle": "eagle", "hawk": "hawk", "falcon": "hawk", "kestrel": "hawk", "buzzard": "hawk",
       "barn owl": "barn owl", "snowy owl": "snowy owl", "owl": "owl", "owlet": "owl", "duck": "duck",
       "mallard": "duck", "duckling": "duck", "goose": "goose", "gosling": "goose", "swan": "swan", "cygnet": "swan",
       "chicken": "chicken", "hen": "chicken", "rooster": "chicken", "duckling": "duckling", "gosling": "gosling",
       "chick": "chick", "baby duck": "duckling"}


def get(name):
    kw = dict(BIRDS.get(name, {}))
    par = kw.pop("parent", None)
    out = dict(B0) if not par else get(par)
    col = dict(out["col"])
    col.update(kw.pop("col", {}))
    out.update(kw)
    out["col"] = col
    out["name"] = name
    return out


def lookup(concept, word):
    w = " %s " % " ".join((word or "").lower().split())
    r = None
    for k in sorted(SYN, key=len, reverse=True):
        # whole words only ("beagle" is not an eagle); a plural s / es is allowed
        if (" %s " % k) in w or (" %ss " % k) in w or (" %ses " % k) in w:
            r = SYN[k]
            break
    if r is None:
        r = {"bird": "songbird", "owl": "owl", "eagle": "eagle", "duck": "duck", "goose": "goose", "swan": "swan",
             "chicken": "chicken"}.get(concept)
    if r == "parrot" and not on("crig_parrot", "0"):
        return None     # the old parrot (big, bright, front-on) reads better than the rig's small 3/4 parrot
    if r in ("owl", "barn owl", "snowy owl") and not on("crig_owl", "0") and not _LANDING[0]:
        return None     # the front-facing owl drawer (wave 14 qowl) still reads better than the rig's 3/4 owl
                        # (a LANDING owl is the rig's: the old drawer has no open wings - critic8 17:49)
    return r


def _card(part, col, c, R, length, width, tag, thick=.18, mark=None):
    """a feather card: a thin ellipsoid, long axis = R's z, flat in R's x"""
    return ell(part, col, c, (width * thick, width, length), R=R, tag=tag, mark=mark or (part,))


def build(B, pose, k=0):
    """prims + eye points for bird row B in pose (perch | stand | walk | swim | fly)"""
    col = B["col"]
    base = col["base"]
    belly = col.get("belly", base)
    prims, eyes = [], []
    blend = {"body": .05, "head": .03}
    attach = {"head": (.06, "body"), "neck": (.05, "body"), "legs": (.02, "body")}
    land = pose == "land"
    fly = pose in ("fly", "land")
    post = B["post"] if pose in ("perch", "stand", "walk") else (5 if pose == "swim" else 0)
    if pose == "stand" and B["upright"]:
        post = B["post"]
    if fly:
        post = -4 if not land else 32     # rule 21: braking to land, the body tips up behind the spread wings
    Rb = rot_pitch(post)
    bl, bw, bh = B["bl"], B["bw"], B["bh"]
    # rule: a perched bird crouches - the belly feathers hang over short visible legs
    hip = V(0, (B["leg"] * (.55 if pose == "perch" else 1.0)) + bh * .55 if pose != "swim" else bh * .42, 0)
    if fly:
        hip = V(0, .6, 0)
    C = hip + Rb @ V(0, 0, bl * .12)
    # body egg: the breast fuller, tapering to the vent / tail
    prims.append(ell("body", base, C, (bw * .5, bh * .5, bl * .5), R=Rb, tag="body", mark=("body",)))
    prims.append(ell("body", base, C + Rb @ V(0, -bh * .06, bl * .2), (bw * .52, bh * .5, bl * .3), R=Rb, tag="body",
                     mark=("body",)))
    prims.append(ell("body", base, C + Rb @ V(0, -bh * .05, -bl * .3), (bw * .36, bh * .34, bl * .3), R=Rb, tag="body",
                     mark=("body",)))
    # neck + head
    nb = C + Rb @ V(0, bh * .22, bl * .36)
    nang = B["nang"] - post
    if fly:
        nang = 8
    Rn = Rb @ rot_pitch(nang)
    hd = nb + Rn @ V(0, 0, B["neck"] + B["head"] * .4)
    if B["neck"] > .1:
        # a long neck (goose, swan) is an S: up from the breast, then forward under the head
        m = nb + Rn @ V(0, 0, B["neck"] * .55) + Rb @ V(0, 0, -B["neck"] * .12)
        prims.append(tube("body", base, nb, m, bw * .26, B["head"] * .42, tag="neck", mark=("neck",)))
        prims.append(tube("body", base, m, hd, B["head"] * .42, B["head"] * .38, tag="neck", mark=("neck",)))
    Rh = _look(V(0, 0, 1) if not fly else Rb[:, 2], V(1, 0, 0)) @ rot_yaw(-12 if not fly else 0)
    if B["disc"]:
        Rh = rot_yaw(-64)      # rule: an owl turns its face to us
    hr = B["head"] * .5
    headc = col.get("headc", base)
    prims.append(ell("head", headc, hd, (hr * .92, hr, hr * 1.05), R=Rh, tag="head", mark=("head",)))
    if B["disc"]:
        # facial disc: a flattened dish in front of the skull, ringed darker
        prims.append(ell("face", col.get("discc", belly), hd + Rh @ V(0, -hr * .05, hr * .55), (hr * .95, hr * .85, hr * .35),
                         R=Rh, tag="face", mark=("face",)))
        attach["face"] = (.015, "head")
    # beak
    bc = col.get("beak", (70, 60, 56))
    b0 = hd + Rh @ V(0, -hr * .15 if not B["disc"] else -hr * .2, hr * (.85 if not B["disc"] else .8))
    b1 = b0 + Rh @ V(0, -B["beak"] * (.25 + .6 * B["hook"]), B["beak"])
    if B["bill"]:
        # rule: a duck's bill is a flat broad spatula
        prims.append(ell("beak", bc, (b0 + b1) * .5, (B["beak_r"] * 1.3, B["beak_r"] * .5, B["beak"] * .55),
                         R=Rh @ rot_pitch(-12), tag="beak", mark=("beak",)))
    else:
        prims.append(tube("beak", bc, b0, b1, B["beak_r"], B["beak_r"] * .15, tag="beak", mark=("beak",)))
    attach["beak"] = (.01, "head")
    for sd in (-1, 1):
        ef = B["eye_fwd"]
        n = unit(Rh @ (V(sd * (1 - ef * .75), .25, .3 + ef) if not B["disc"] else V(sd * .48, .18, 1.0)))
        eyes.append((hd + n * hr * (.98 if not B["disc"] else 1.0), n, hr * B["eye"] * (1.15 if B["disc"] else 1.0), sd))
    if B["tufts"]:
        for sd in (-1, 1):
            a = hd + Rh @ V(sd * hr * .55, hr * .7, hr * .1)
            prims.append(tube("ear", base, a, a + Rh @ V(sd * hr * .3, hr * .7, -hr * .1), hr * .2, hr * .05, tag="head",
                              mark=("head",)))
    if B.get("crest"):
        a = hd + Rh @ V(0, hr * .8, -hr * .1)
        prims.append(tube("head", headc, a, a + Rh @ V(0, hr * .7, -hr * .5), hr * .3, hr * .06, tag="head", mark=("head",)))
    if B.get("comb"):
        for i in range(3):
            a = hd + Rh @ V(0, hr * .85, hr * (.4 - .35 * i))
            prims.append(ell("head", (220, 40, 40), a, (hr * .12, hr * .32, hr * .2), R=Rh, tag="comb", mark=("comb",)))
        prims.append(ell("head", (220, 40, 40), b0 + Rh @ V(0, -hr * .45, -hr * .1), (hr * .12, hr * .3, hr * .16), R=Rh,
                         tag="comb", mark=("comb",)))
    # tail fan
    tb = C + Rb @ V(0, bh * .1, -bl * .45)
    tang = B["tail_ang"] if not fly else (-6 if not land else 38)
    if pose == "swim":
        tang = 25
    Rt = Rb @ rot_yaw(180) @ rot_pitch(-tang)
    tc = col.get("tailc", _mixc(base, (0, 0, 0), .15))
    nf = 5
    for i in range(nf):
        a = (i - (nf - 1) / 2) / ((nf - 1) / 2)
        spread = (20 if fly else 9) * a * (1.8 if land else 1.0)   # rule 21: the tail fans and lowers when landing
        L = B["tail"] * (1 + (.35 * abs(a) if B["fork"] else -.1 * abs(a)))
        Rf = Rt @ rot_yaw(spread)
        R2 = Rf @ rot_roll(90 - 0)
        c = tb + Rf @ V(0, 0, L * .5)
        prims.append(ell("feather", tc, c, (B["tail_w"] * .32, B["tail_w"] * .035 + .006, L * .5), R=Rf,
                         tag="tail%d" % (i % 2), mark=("tail",)))
    # wings
    if land:
        _flap_wings(B, prims, C, Rb, k, phase=.02)      # wings high and fully spread, cupped against the air
    elif fly and _flap_on():
        _flap_wings(B, prims, C, Rb, k)
    elif fly:
        _open_wings(B, prims, C, Rb, k)
    else:
        _folded_wings(B, prims, C, Rb, pose)
    # legs
    if land:
        # landing: legs swung forward and down, toes spread to grab
        lc = B["legcol"]
        for sd in (-1, 1):
            a = C + Rb @ V(sd * bw * .18, -bh * .3, 0)
            g = a + V(0, -B["leg"] * 1.1 - bh * .1, bl * .22)
            prims.append(tube("leg", lc, a, g, .022, .014, tag="legs", mark=("leg",)))
            for ang in (-30, 0, 30):
                d = rot_yaw(ang) @ V(0, -.3, 1)
                prims.append(tube("leg", lc, g, g + unit(d) * B["toe"], .013, .009, tag="toes", mark=("leg",)))
    if pose in ("perch", "stand", "walk"):
        lc = B["legcol"]
        for sd in (-1, 1):
            a = hip + V(sd * bw * .18, 0, bl * .06)
            g = V(a[0], 0.0, a[2] + (.04 if pose != "walk" else .08 * sd))
            prims.append(tube("leg", lc, a + V(0, bh * .12, 0), g + V(0, .02, 0), .022, .014, tag="legs", mark=("leg",)))
            T = B["toe"]
            for ang in (-25, 0, 25):
                d = rot_yaw(ang) @ V(0, 0, 1)
                if pose == "perch":
                    # rule: perched toes wrap the branch - forward over the top, then curling down its front
                    k1 = g + V(0, .01, 0) + d * T * .55
                    prims.append(tube("leg", lc, g + V(0, .015, 0), k1, .013, .011, tag="toes", mark=("leg",)))
                    prims.append(tube("leg", lc, k1, k1 + d * T * .2 - V(0, T * .45, 0), .011, .008, tag="toes",
                                      mark=("leg",)))
                else:
                    prims.append(tube("leg", lc, g + V(0, .015, 0), g + V(0, .01, 0) + d * T, .013, .009,
                                      tag="toes", mark=("leg",)))
            back = g + V(0, .01, -T * (.45 if pose == "perch" else .6))
            prims.append(tube("leg", lc, g + V(0, .015, 0), back, .012, .009, tag="toes", mark=("leg",)))
            if pose == "perch":
                prims.append(tube("leg", lc, back, back - V(0, T * .4, T * .1), .009, .007, tag="toes", mark=("leg",)))
    return prims, blend, attach, eyes, Rb, Rh


def _folded_wings(B, prims, C, Rb, pose):
    """rule: a folded wing lies along the flank in feather groups - the coverts patch at the shoulder, a row of greater
    coverts, the secondaries, then the long primaries converging past the base of the tail"""
    col = B["col"]
    base = col["base"]
    wc = col.get("wing", _mixc(base, (0, 0, 0), .12))
    pc = col.get("prim_col", _mixc(base, (0, 0, 0), .32))
    bl, bw, bh = B["bl"], B["bw"], B["bh"]
    for sd in (-1, 1):
        side = Rb @ V(sd * bw * .44, 0, 0)
        sh = C + side + Rb @ V(0, bh * .16, bl * .22)
        Rw = Rb @ rot_yaw(180 - sd * 4) @ rot_pitch(-8)        # pointing back along the body
        Rw = _look(Rw[:, 2], Rb[:, 0] * sd)
        tg = "w%d" % sd
        prims.append(_card("covert", wc, sh + Rw @ V(0, -bh * .05, bl * .18), Rw, bl * .26, bh * .3, tg + "c", .3))
        for i in range(3):
            c = sh + Rw @ V(sd * .004, -bh * (.12 + .02 * i), bl * (.34 + .02 * i)) + Rw[:, 1] * 0
            prims.append(_card("covert", col.get("wingbar", wc) if i == 1 else wc, c, Rw, bl * .14, bh * .1, tg + "g"))
        for i in range(4):
            c = sh + Rw @ V(-sd * .004 * i, -bh * (.1 + .05 * i), bl * (.48 + .02 * i))
            prims.append(_card("secondary", wc, c, Rw @ rot_pitch(-4 - 3 * i), bl * .22, bh * .16, tg + "s"))
        L = B["prim"] * B["wing"]
        for i in range(4):
            c = sh + Rw @ V(-sd * .006 * i, -bh * (.02 + .03 * i), bl * .5 + L * .5 - .02 * i)
            prims.append(_card("primary", pc, c, Rw @ rot_pitch(2 + 1.5 * i), L * .55, bh * .09 * (1.2 - .1 * i), tg + "p"))


def _flap_on():
    from .creature import on
    return on("tflap", "0")


# rule 21 (animals.md; corn-vanilla "bird flight", design.tutsplus "how to animate a flying bird"): the flap cycle.
# Downstroke (phase 0 .. .58, slightly longer than the upstroke): the wing fully spread sweeps from top-back to
# front-down, primary tips bent back by the air; upstroke (.58 .. 1): the wing folds at elbow and wrist (spread
# 1 -> .4) and the feathers part. Most rotation is at the shoulder, the elbow is never fully straight. The body moves
# opposite to the wings (wings up, body low). A flock shows different phases, never only the two extremes.
FLAP_PHASES = (.08, .3, .72, .5, .9)


def flap_state(ph):
    """(elevation deg, spread 0..1, sweep deg) of the wing at flap phase ph"""
    d = .58
    if ph < d:
        q = ph / d
        elev = 42 - 72 * (1 - math.cos(math.pi * q)) * .5           # top -> bottom
        spread = 1.0
        sweep = 8 - 16 * q                                          # top-back -> front-down
    else:
        q = (ph - d) / (1 - d)
        elev = -30 + 72 * (1 - math.cos(math.pi * q)) * .5
        spread = 1.0 - .6 * math.sin(math.pi * q)                   # folds to .4 mid-upstroke
        sweep = -8 + 16 * q
    return elev, spread, sweep


def _flap_wings(B, prims, C, Rb, k, phase=None):
    """the wing as an arm (rule 20: humerus, forearm with the secondaries, hand with the primaries; coverts in rows over
    the roots) posed by flap_state (rule 21)"""
    col = B["col"]
    base = col["base"]
    wc = col.get("wing", _mixc(base, (0, 0, 0), .1))
    pc = col.get("prim_col", _mixc(base, (0, 0, 0), .3))
    bl, bw, bh = B["bl"], B["bw"], B["bh"]
    span = B["wing"] * .9
    ph = FLAP_PHASES[k % len(FLAP_PHASES)] if phase is None else phase
    elev, spread, sweep = flap_state(ph)
    if B["fingers"]:
        elev, spread, sweep = elev * .35 + 6, max(spread, .85), sweep * .5   # big raptors: shallow beats
    fold = 1.0 - spread
    # rule 21: the body moves opposite to the wings (applied as a shift of every body prim before the wings go on)
    dy = -.2 * math.sin(math.radians(elev)) * span * .5
    for pr in prims:
        if pr.kind == "ell":
            pr.c = pr.c + V(0, dy, 0)
        else:
            pr.a, pr.b = pr.a + V(0, dy, 0), pr.b + V(0, dy, 0)
    C = C + V(0, dy, 0)
    for sd in (-1, 1):
        sh = C + Rb @ V(sd * bw * .4, bh * .25, bl * .12)
        D = rot_roll(sd * elev) @ rot_yaw(sd * sweep)
        # humerus out and back; forearm out and FORWARD (the elbow folds back with `fold`, never straight); the hand out
        # and back, folding back along the forearm on the upstroke
        el = sh + D @ V(sd * span * .26 * (1 - .3 * fold), 0, -span * (.06 + .1 * fold))
        wr = el + D @ V(sd * span * .3 * (1 - .55 * fold), 0, span * (.07 + .12 * fold))
        hand = unit(V(sd * (1 - .75 * fold), 0, -.3 - 1.1 * fold))
        tip = wr + D @ (hand * span * .38 * (1 - .35 * fold))
        tg = "W%d" % sd
        prims.append(tube("covert", wc, sh, el, bh * .16, bh * .12, tag=tg + "a", mark=("covert",)))
        prims.append(tube("covert", wc, el, wr, bh * .12, bh * .08, tag=tg + "a", mark=("covert",)))
        prims.append(tube("covert", wc, wr, tip, bh * .07, bh * .03, tag=tg + "a", mark=("covert",)))
        back = V(0, 0, -1)
        ns = 6
        for i in range(ns):
            t = (i + .5) / ns
            a = sh + (wr - sh) * t
            Lc = span * .3 * (1.0 - .2 * t) * (1 - .25 * fold)
            # rule 20: vary feather lengths / spacing (even radiation reads as a fan) - a small alternation
            Lc *= 1.0 + (.06 if i % 2 else -.04)
            Rf = _look(D @ unit(back + V(sd * .05, 0, 0)), D @ V(0, 1, 0))
            Rf = np.stack([Rf[:, 1], Rf[:, 0], Rf[:, 2]], 1)
            prims.append(_card("secondary", wc, a + Rf[:, 2] * Lc * .45, Rf, Lc * .5, span * .06, tg + "s%d" % (i % 2), .12))
        npf = 6
        bend = 12 if ph < .58 else -4        # downstroke: primary tips bent back by the air
        for i in range(npf):
            t = i / (npf - 1)
            ang = 15 + (70 - 40 * fold) * t + bend * (1 - t)
            dirv = unit(D @ V(sd * math.cos(math.radians(ang)) * (1 - .5 * fold), 0, -math.sin(math.radians(ang)) - .6 * fold))
            Lp = span * (.42 - .12 * t) * (1.1 if B["fingers"] and t < .5 else 1) * (1 + (.05 if i % 2 else -.03))
            a = wr + (tip - wr) * (1 - t) * .5
            Rf = _look(dirv, D @ V(0, 1, 0))
            Rf = np.stack([Rf[:, 1], Rf[:, 0], Rf[:, 2]], 1)
            # rule 21: on the upstroke the feathers part (narrower cards = gaps between them)
            prims.append(_card("primary", pc, a + dirv * Lp * .45, Rf, Lp * .5,
                               span * (.045 if B["fingers"] else .055) * (1 - .35 * fold), tg + "p%d" % (i % 2), .12))
        # rule 20: coverts in two rows over the feather roots
        for r_, (w_, o_) in enumerate(((.1, .0), (.07, -.035))):
            prims.append(ell("covert", wc, (sh + wr) * .5 + D @ V(0, .01, -span * (.05 - o_)),
                             (float(np.linalg.norm(wr - sh)) * .55, span * .02, span * w_), R=D, tag=tg + "c%d" % r_,
                             mark=("covert",)))


def _open_wings(B, prims, C, Rb, k):
    """rule: an open wing is an arm with feathers - humerus out and back, forearm out and forward, hand out and back;
    primaries fan from the hand (finger-tipped on raptors), secondaries hang from the forearm, coverts cover the
    leading edge. Wing beat by the instance number: up, level (glide), down"""
    col = B["col"]
    base = col["base"]
    wc = col.get("wing", _mixc(base, (0, 0, 0), .1))
    pc = col.get("prim_col", _mixc(base, (0, 0, 0), .3))
    bl, bw, bh = B["bl"], B["bw"], B["bh"]
    span = B["wing"] * .9
    beat = [34, 8, -22][k % 3] if not B["fingers"] else [14, 6, 10][k % 3]
    for sd in (-1, 1):
        sh = C + Rb @ V(sd * bw * .4, bh * .25, bl * .12)
        D = rot_roll(sd * beat)     # dihedral: + raises the wing
        out = D @ V(sd, 0, 0)
        back = V(0, 0, -1)
        el = sh + D @ V(sd * span * .3, 0, -span * .06)
        wr = el + D @ V(sd * span * .3, 0, span * .07)
        tip = wr + D @ V(sd * span * .38, 0, -span * .12)
        tg = "W%d" % sd
        prims.append(tube("covert", wc, sh, el, bh * .16, bh * .12, tag=tg + "a", mark=("covert",)))
        prims.append(tube("covert", wc, el, wr, bh * .12, bh * .08, tag=tg + "a", mark=("covert",)))
        prims.append(tube("covert", wc, wr, tip, bh * .07, bh * .03, tag=tg + "a", mark=("covert",)))
        # secondaries: cards hanging back from the arm
        ns = 6
        for i in range(ns):
            t = (i + .5) / ns
            a = sh + (wr - sh) * t
            Lc = span * .3 * (1.0 - .2 * t)
            Rf = _look(D @ unit(back + out * .05), D @ V(0, 1, 0))
            Rf = np.stack([Rf[:, 1], Rf[:, 0], Rf[:, 2]], 1)     # flat in the wing plane
            prims.append(_card("secondary", wc, a + Rf[:, 2] * Lc * .45, Rf, Lc * .5, span * .06, tg + "s%d" % (i % 2), .12))
        # primaries fanned from the hand
        npf = 6
        for i in range(npf):
            t = i / (npf - 1)
            dirv = unit(D @ (V(sd * (math.cos(math.radians(15 + 70 * t))), 0, -math.sin(math.radians(15 + 70 * t)))))
            Lp = span * (.42 - .12 * t) * (1.1 if B["fingers"] and t < .5 else 1)
            a = wr + (tip - wr) * (1 - t) * .5
            Rf = _look(dirv, D @ V(0, 1, 0))
            Rf = np.stack([Rf[:, 1], Rf[:, 0], Rf[:, 2]], 1)
            prims.append(_card("primary", pc, a + dirv * Lp * .45, Rf, Lp * .5, span * (.045 if B["fingers"] else .055),
                               tg + "p%d" % (i % 2), .12))
        # upper coverts over the leading edge
        prims.append(ell("covert", wc, (sh + wr) * .5 + D @ V(0, .01, -span * .05), (span * .3, span * .02, span * .1),
                         R=D, tag=tg + "c", mark=("covert",)))


def paint(B, Bd, prims, Pm, idx, Nm, Rb, Rh, hd_c):
    col = B["col"]
    cols = np.array([p.col for p in prims], float)[idx]
    kind = np.array([(p.mark or ("",))[0] for p in prims])[idx]
    up = V(0, 1, 0)
    nup = Nm @ up
    body = (kind == "body") | (kind == "neck")
    if "belly" in col:
        # rule: the underparts colour covers the breast (facing forward-down) as well as the belly - a robin's red
        # breast is its front, not its underside
        u = unit(Rb[:, 2] * .8 - up * .6)
        wgt = body * np.maximum(_sm(.1, -.45, nup), _sm(.05, .45, Nm @ u))
        cols = cols * (1 - wgt[:, None]) + np.array(col["belly"], float) * wgt[:, None]
    if "breast" in col:
        rel = (Pm - hd_c) @ Rb[:, 2]
        wgt = body * _sm(-.2, -.05, rel) * _sm(.1, -.2, nup) * 0 + ((kind == "body") * _sm(.05, .2, (Pm - hd_c) @ Rb[:, 2] + .3)
                                                                   * _sm(.2, -.1, nup))
        cols = cols * (1 - wgt[:, None]) + np.array(col["breast"], float) * wgt[:, None]
    if "throat" in col:
        wgt = ((kind == "head") | (kind == "neck")) * _sm(-.1, -.5, nup)
        cols = cols * (1 - wgt[:, None]) + np.array(col["throat"], float) * wgt[:, None]
    if "collar" in col:
        d = np.abs((Pm - hd_c)[:, 1] + B["head"] * .75)
        wgt = (kind == "neck") * _sm(.025, .01, d)
        cols = cols * (1 - wgt[:, None]) + np.array(col["collar"], float) * wgt[:, None]
    if "neck" in col:
        wgt = (kind == "neck") * .7
        cols = cols * (1 - wgt[:, None]) + np.array(col["neck"], float) * wgt[:, None]
    if "cheek" in col:
        # canada goose chinstrap
        wgt = (kind == "head") * _sm(.1, -.3, nup) * _sm(-.4, .2, Nm @ Rh[:, 2] * -1)
        cols = cols * (1 - wgt[:, None]) + np.array(col["cheek"], float) * wgt[:, None]
    if "mask" in col:
        wgt = (kind == "head") * _sm(.45, .8, Nm @ Rh[:, 2]) * .9
        cols = cols * (1 - wgt[:, None]) + np.array(col["mask"], float) * wgt[:, None]
    if col.get("streak") is not None:
        # rule: breast streaks / owl bars - short dark dashes on the pale underside, in rows
        from .creature import _noise
        s = np.sin(Pm[:, 1] * 90 + _noise(Pm, 30, 2) * 3) * np.sin(Pm[:, 0] * 70)
        wgt = body * _sm(.0, -.3, nup + .2) * _sm(.55, .8, s) * .8
        cols = cols * (1 - wgt[:, None]) + np.array(col["streak"], float) * wgt[:, None]
    if "spec" in col:
        wgt = (kind == "secondary") * .9
        cols = cols * (1 - wgt[:, None]) + np.array(col["spec"], float) * wgt[:, None]
    if B["disc"]:
        # the facial disc's rim is darker; the disc itself pale
        fm = kind == "face"
        ring = _sm(.25, .05, Nm @ Rh[:, 2])
        wgt = fm * ring * .8
        cols = cols * (1 - wgt[:, None]) + np.array(col["base"], float) * .6 * wgt[:, None]
    # feather edges: every card is a little darker toward its root and lighter at its edge (the scallop that says
    # "feather" at pixel size)
    fe = (kind == "primary") | (kind == "secondary") | (kind == "covert") | (kind == "feather")
    cols = cols * (1 - .12 * fe[:, None] * _sm(.6, .1, np.abs(Nm @ Rb[:, 0]))[:, None])
    return np.clip(cols, 0, 255)


_LANDING = [False]


def draw(cv, ctx, inst):
    _LANDING[0] = on("tland") and _landing(ctx, inst)
    try:
        name = lookup(inst.concept, getattr(inst, "word", ""))
    finally:
        _LANDING[0] = False
    if name is None:
        return False
    B = get(name)
    if getattr(inst, "color", None):
        from ..kit import color_of
        c = tuple(float(v) for v in color_of(inst))
        B["col"] = dict(B["col"], base=c, belly=_mixc(c, (248, 242, 230), .5 if _lum(c) > 60 else .2))
        for k_ in ("headc", "breast", "streak", "spec", "neck", "tailc", "wing", "prim_col"):
            B["col"].pop(k_, None)
    p = getattr(inst, "pose", None)
    pose = {"flying": "fly", "perched": "perch", "walking": "walk", "swimming": "swim", "running": "walk",
            "floating": "swim"}.get(p, None)
    if pose is None:
        if inst.concept in ("duck", "swan", "goose") and getattr(inst, "info", {}).get("setting") == "water" \
                and p in (None, "standing") and _on_water(ctx, inst):
            pose = "swim"
        elif getattr(inst, "info", {}).get("flying") and p is None and getattr(inst, "bound", None) is None \
                and inst.y < getattr(ctx, "y0", 0) - inst.h * .2:
            pose = "fly"     # a flying-kind bird placed up in the sky with nothing under it
        else:
            pose = "perch" if name not in ("duck", "goose", "swan", "gull", "chicken") else "stand"
    if on("tland") and _landing(ctx, inst):
        pose = "land"
    if pose == "swim" and not on("crig_swim"):
        return False
    if pose == "fly" and B["fingers"] and not on("crig_soar", "0"):
        return False     # a soaring raptor stays the old front-on spread-eagle silhouette (iconic, reads better)
    k = getattr(inst, "k", 0) or 0
    prims, blend, attach, eyes, Rb, Rh = build(B, pose, k)
    f = -1 if getattr(inst, "facing", "right") == "left" else 1
    yaw = 62 if pose not in ("fly", "land") else 76
    pitch = 8 if pose not in ("fly", "land") else (14 if pose == "fly" else 6)
    if B["disc"]:
        yaw = 70
    cam0 = _cam(90, 1, 0, 1.0, (0, 0))

    class _B:
        pass
    Bx = _B()
    Bx.prims = prims
    sx0, sy0, sx1, sy1 = _bbox2(Bx, cam0)
    hgt = max(sy1 - min(sy0, 0), 1e-3)
    s = inst.h / hgt
    if name in ("duckling", "gosling", "chick"):
        s *= .72      # rule: a baby bird is drawn well inside its box (the old drawer's chick scale), smaller than mum
    bw = getattr(inst, "w", None) or inst.h * inst.info.get("aspect", 1.3)
    s = min(s, bw * 1.1 / max(sx1 - sx0, 1e-3))
    cam = _cam(yaw, f, pitch, s, (0, 0))
    x0, y0, x1, y1 = _bbox2(Bx, cam)
    gref = cam.R @ V(0, 0, 0)
    oy = inst.y + gref[1] * s
    if pose == "fly":
        oy = inst.y - inst.h * .5 + ((y0 + y1) * .5 - 0) * s
    if pose == "land":
        oy = inst.y - inst.h * .06 + y0 * s       # the spread toes just above what it lands on
    cam = _cam(yaw, f, pitch, s, (inst.x - (x0 + x1) * .5 * s, oy))
    old = cv.clip_y
    cv.clip_y = None
    clip = None
    if pose == "swim":
        # rule: a swimming bird sits IN the water - nothing below the water line, a ripple ring around it
        clip = inst.y
        try:
            from ..concepts.animals2 import ripple
            ripple(cv, ctx, inst, inst.x, inst.y, inst.w * .55)
        except Exception:
            pass
    try:
        R = raster_sdf(prims, cam, SS=2, blend=blend, attach=attach, clip_y=clip, rect=(0, 0, cv.w, cv.h))
        if R is None:
            return False
        from .creature import composite as _comp

        class BB:
            pass
        Bd = BB()
        Bd.prims, Bd.eyes, Bd.closed, Bd.Rb, Bd.Rh = prims, eyes, False, Rb, Rh
        hd_c = eyes[0][0]
        Bd.paintfn = lambda Pm, idx, Nm: paint(B, Bd, prims, Pm, idx, Nm, Rb, Rh, hd_c)
        S = dict(eye_col=B["col"].get("iris"), name=name, legs="bird", coat=B["col"])
        _comp(cv, ctx, inst, R, Bd, S, cam, pose)
    finally:
        cv.clip_y = old
    return True


def _landing(ctx, inst):
    """the bird is the subject of a "landing / lands / coming in to land" action in the prompt (critic8 16:26: a landing
    bird was drawn perched with closed wings)"""
    sc = getattr(ctx, "scene", None) or {}
    ents = sc.get("entities") or []
    w = (getattr(inst, "word", "") or "").lower()
    for a in sc.get("actions") or []:
        v = str(a.get("verb", ""))
        if v.startswith("land") or v.startswith("touching down"):
            i = a.get("subject")
            if i is not None and 0 <= i < len(ents) and (ents[i].get("word") or "").lower() in (w, inst.concept):
                return True
    t = str(sc.get("text", "")).lower()
    return (" landing" in t or " lands" in t or "coming in to land" in t) and w and w in t


def _on_water(ctx, inst):
    try:
        from ..concepts.animals2 import on_water
        return bool(on_water(ctx, inst))
    except Exception:
        return False
