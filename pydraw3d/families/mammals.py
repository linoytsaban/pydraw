"""Mammal families + the mammal taxonomy (WordNet mammal.n.01 subtree; whales / dolphins / seals live elsewhere).

quadruped : any four-legged mammal. One skeleton (torso between a chest and a rump ball, two leg pairs, neck, head,
            snout) plus a few decisive features chosen by small enums: ears, tail, horns / antlers, tusks, trunk, hump,
            mane, hooves vs paws, spikes, armour, coat pattern, belly / bib / muzzle colours.
primate   : an upright mammal (sitting monkey / ape, standing meerkat, hopping kangaroo) with the face to the camera.
bat       : a bat with its wings spread.

Toy / Pixar proportions: slightly big heads, big glossy eyes, smooth unions. Every model is built in a natural frame
and then scaled so the ground is y=0 and the top is y=1 (bounds are tracked analytically while building).
Parameters live on the most general WordNet synset where they are true, so an unlisted mammal still inherits a
plausible body from its ancestors ("quoll" -> dasyurid -> marsupial -> mammal).
"""
import math
import numpy as np
from . import family, taxon
from ..models import Part, V, darker
from .. import sdf as S
from ..models_animals import rcone, chain, mirror_z, eyes, xform
from ..pose import pose_of, action_of, Rigid, rot_axis, about, posed, ik2, finish_posed, eyelids, Model
from pydraw.registry import CONCEPTS as CONCEPTS_

EYE = (22, 18, 18)
PINK = (232, 160, 160)
WHITE = (246, 244, 238)
BLACK = (38, 34, 32)


def _light(c, k=.55):
    return tuple(int(min(255, v + (255 - v) * k)) for v in c)


def _dir(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a), 0.0])


class _BB:
    """running 2D (x, y) bounds of everything built, for normalising to height 1 and computing the aspect"""
    def __init__(self):
        self.x0, self.x1, self.y1 = 1e9, -1e9, -1e9

    def add(self, pt, r=0.0):
        self.x0 = min(self.x0, pt[0] - r)
        self.x1 = max(self.x1, pt[0] + r)
        self.y1 = max(self.y1, pt[1] + r)

    def pts(self, pts, rs):
        for a, r in zip(pts, rs if hasattr(rs, "__len__") else [rs] * len(pts)):
            self.add(a, r)


def _finish(parts, bb):
    h = max(bb.y1, 1e-3)
    s = 1.0 / h
    cx = (bb.x0 + bb.x1) * .5
    xform(parts, s, (-cx * s, 0, 0))
    return parts, (bb.x1 - bb.x0) / h


def _zscale(fn, w):
    """squash / widen a shape along z (body width); stays an under-estimate"""
    k = min(w, 1.0)
    return lambda p: fn(p * np.array([1.0, 1.0, 1.0 / w])) * k


def _shell(base, region, lift=.003):
    """paint: a thin skin over `base` inside `region` (both SDFs)"""
    return lambda p: np.maximum(base(p) - lift, region(p))


def _ccol(v, col):
    """a colour parameter: a tuple, or 'coat' / None (= the coat colour), 'dark' (a darker coat), 'light'"""
    if v is None or v == "coat":
        return col
    if v == "dark":
        return darker(col, .55)
    if v == "light":
        return _light(col, .6)
    return tuple(v)


def _poly(p0, d0, length, curl_deg, n=3):
    """points of a curve starting at p0 along unit dir d0 (in x-y), turning by curl_deg per segment"""
    pts = [np.asarray(p0, float)]
    a = math.atan2(d0[1], d0[0])
    seg = length / n
    for i in range(n):
        a += math.radians(curl_deg) * (1 if i else .5)
        pts.append(pts[-1] + seg * np.array([math.cos(a), math.sin(a), 0.0]))
    return pts


# ============================================================ quadruped poses
def rotz_pt(p, c, ang):
    """points rotated by -ang about the z axis through c (evaluate a shape there to see it rotated by +ang)"""
    q = p - np.asarray(c, float)
    cs, sn = math.cos(ang), math.sin(ang)
    out = q.copy()
    out[:, 0] = cs * q[:, 0] + sn * q[:, 1]
    out[:, 1] = -sn * q[:, 0] + cs * q[:, 1]
    return out + np.asarray(c, float)


# rule: quadruped poses as joint targets, shared by every four-legged species. feet: per leg (fl, fr = front
# near / far, hl, hr = hind) the foot target relative to the leg's posed root, in units of that leg's length
# (dx forward, dy down; dy = 0 means "on the ground"), optional knee bend (+1 joint forward, -1 back).
# lift: body raised (+) / lowered (-) in leg lengths; pitch: chest up (deg); neck / head: pitch deltas (deg, + up);
# yaw: head turned toward the camera (deg); mouth: jaw opening (deg); tail: tail angle in the world (deg above level).
QPOSES = {
    "walk": dict(feet=dict(fl=(.3, 0), fr=(-.2, 0), hl=(-.22, 0), hr=(.25, 0)), neck=-6),
    "carry": dict(feet=dict(fl=(.28, 0), fr=(-.18, 0), hl=(-.2, 0), hr=(.22, 0)), neck=-10, head=-6, mouth=16, yaw=12),
    "run": dict(lift=.32, pitch=-3, feet=dict(fl=(.78, -.6), fr=(.48, -.8), hl=(-.85, -.55), hr=(-.62, -.75)), neck=-14, tail=12, mouth=10),
    "jump": dict(lift=.6, pitch=14, feet=dict(fl=(.33, -.42, 1), fr=(.24, -.5, 1), hl=(-.88, -.45), hr=(-.78, -.55)), neck=-2, tail=18),
    "crawl": dict(lift=-.32, feet=dict(fl=(.35, 0), fr=(-.05, 0), hl=(-.18, 0), hr=(.15, 0)), neck=-14, head=4),
    "sit": dict(mode="sit", yaw=22, tail=-4),
    "howl": dict(mode="sit", neck=40, head=28, mouth=30, tail=-4),
    "balance": dict(mode="sit", neck=34, head=40, yaw=8, tail=-4),
    "lie": dict(mode="lie", yaw=26, tail=-6),
    "sleep": dict(mode="lie", sleep=1, yaw=18, head=-6, closed=1),
    "rear": dict(mode="rear", pitch=46, neck=-26, feet=dict(fl=(.3, -.42, 1), fr=(.38, -.34, 1), hl=(.12, 0), hr=(.04, 0)), tail=-30),
    "upright": dict(mode="rear", pitch=70, neck=-58, yaw=14, feet=dict(fl=(.3, -.62, -1), fr=(.38, -.55, -1), hl=(.1, 0), hr=(.0, 0)), tail=-40),
    "graze": dict(mode="graze", feet=dict(fl=(.16, 0), fr=(-.06, 0), hl=(-.05, 0), hr=(.08, 0))),
    "swim": dict(mode="swim", feet=dict(fl=(.55, -.6), fr=(.2, -.82), hl=(-.6, -.62), hr=(-.3, -.8)), neck=16, head=-10, tail=0),
}
_QALIAS = {"perch": "sit", "ride": "sit", "kneel": "lie", "dance": "upright", "coil": "sleep", "hang": None, "fly": None,
           "one_leg": None, "stand": None, "eat": "graze"}


def _qpose_name(inst):
    p = pose_of(inst)
    p = _QALIAS.get(p, p)
    if p is not None and p not in QPOSES:
        p = None
    if getattr(inst, "holding", None) and p in (None, "walk"):
        p = "carry"   # rule: an animal holding something carries it in its mouth, head a little down
    return p


def _quad_pose(pose, P, G):
    sp = QPOSES[pose]
    R, C, g, gr, by, foot_y, ll = G["R"], G["C"], G["g"], G["gr"], G["by"], G["foot_y"], G["ll"]
    nb, H, st = G["nb"], G["H"], G["st"]
    lr = G["lr"]
    # rest-frame legs: root, rest joint, rest foot, bone lengths, radii, default bend
    legs0 = {}
    for side, z in (("l", -G["zl"]), ("r", G["zl"])):
        af = np.array([G["fx"], C[1] - g * .35, z])
        Lf = af[1] - foot_y
        legs0["f" + side] = (af, Lf * .5, Lf * .5, [lr * 1.35, lr * 1.1, lr], 1)
        ah = np.array([G["hx"], R[1] - g * .1, z])
        hk = np.array([G["hx"] - lr * .9, ll * .42 + foot_y * .5, z])
        ft = np.array([G["hx"], foot_y, z])
        legs0["h" + side] = (ah, float(np.linalg.norm(ah - hk)), float(np.linalg.norm(hk - ft)),
                             [g * .55 * P.thigh * P.rump, lr * .95, lr * .92], -1)
    feet = dict(fl=(0, 0), fr=(0, 0), hl=(0, 0), hr=(0, 0))
    feet.update(sp.get("feet", {}))
    pitch = sp.get("pitch", 0.0)
    mode = sp.get("mode")
    hip0 = np.array([G["hx"], R[1] - g * .1, 0.0])
    floor = None
    zmul = {}

    def body_T(th, dy=0.0, piv=hip0):
        return Rigid(t=(0, dy, 0)) @ about(piv, rot_axis("z", th))

    if mode == "sit":
        # rule: sitting = chest raised about the hips until the straight front legs reach the ground, rump on the ground
        best = None
        for th in range(8, 72, 2):
            T = body_T(th)
            T = Rigid(t=(0, gr * .92 - T.pt(R)[1], 0)) @ T
            af = T.pt(legs0["fl"][0])
            err = abs(af[1] - foot_y - .96 * (legs0["fl"][1] + legs0["fl"][2]))
            if best is None or err < best[0]:
                best = (err, th, T)
        _, pitch, Tb = best
        feet.update(fl=(.06, 0), fr=(.02, 0), hl=(.5, 0, 1), hr=(.42, 0, 1))
        zmul = {"hl": 1.15, "hr": 1.15}
    elif mode in ("lie",):
        # rule: lying (sphinx) = torso down on the ground, front legs stretched forward, hind legs folded beside it
        Tb = Rigid(t=(0, g * 1.0 - by + .004, 0))
        feet.update(fl=(.85, 0, -1), fr=(.72, 0, -1), hl=(.42, 0, 1), hr=(.48, 0, 1))
        zmul = {"hl": 1.3, "hr": 1.3}
    elif mode == "rear":
        Tb = body_T(pitch)
    elif mode == "swim":
        Tb = Rigid()
        floor = by + g * .45
    else:
        Tb = body_T(pitch, sp.get("lift", 0.0) * ll)

    def head_T(Tb_, neck, yaw, head):
        Tn = Tb_ @ about(nb, rot_axis("y", yaw)) @ about(nb, rot_axis("z", neck))
        return Tn, Tn @ about(H, rot_axis("z", head))

    neck, yaw, head = sp.get("neck", 0.0), sp.get("yaw", 0.0), sp.get("head", 0.0)
    if mode == "sit":
        neck -= pitch * .85   # rule: a sitting animal keeps its head level although its chest is raised
    if sp.get("sleep"):
        # rule: a sleeping animal lays its head down on its front paws (neck lowered until the head rests on them)
        for nk in range(0, -100, -3):
            Tn, Th = head_T(Tb, nk, yaw, head)
            if Th.pt(H)[1] <= G["h"] * 1.05 + foot_y:
                break
        neck = nk
    if mode == "graze":
        # rule: grazing / drinking = the neck lowered until the mouth reaches the ground; a long-necked animal that
        # still can't reach spreads its front legs and tips its chest down
        for th, fx_ in ((0, None), (-8, (.42, .2)), (-14, (.55, .3))):
            Tb = body_T(th, 0, hip0)
            if fx_:
                feet.update(fl=(fx_[0], 0), fr=(fx_[1], 0))
            ok = False
            for nk in range(0, -126, -3):
                Tn, Th = head_T(Tb, nk, yaw, -10)
                if Th.pt(st)[1] <= foot_y + G["r2"] * 1.3:
                    ok = True
                    break
            if ok:
                break
        neck, head, pitch = nk, -10, th
    Tn, Th = head_T(Tb, neck, yaw, head)
    legs = {}
    for k, (a0, l1, l2, rs, bend) in legs0.items():
        a = Tb.pt(a0)
        a[2] *= zmul.get(k, 1.0)
        spec = feet[k]
        Lt = l1 + l2
        tgt = np.array([a[0] + spec[0] * Lt, foot_y if spec[1] == 0 else a[1] + spec[1] * Lt, a[2]])
        if mode == "swim":
            tgt[1] = a[1] + spec[1] * Lt
        j, ft = ik2(a, tgt, l1, l2, spec[2] if len(spec) > 2 else bend)
        legs[k] = ([a, j, ft], rs)
    return dict(Tb=Tb, Tn=Tn, Th=Th, legs=legs, mouth=sp.get("mouth", 0) if (P.feet != "hooves" or pose in ("howl",)) else 0,
                closed=bool(sp.get("closed")), sleep=bool(sp.get("sleep")), tail=sp.get("tail"), pitch=pitch, floor=floor, mode=mode)


def _quad_legs(QZ, P, lr, g):
    chains = list(QZ["legs"].values())
    paws = P.feet == "paws"

    def legs(p):
        d = None
        for pts, rs in chains:
            e = chain(p, pts, rs)
            if paws:
                e = S.smin(e, S.ellipsoid(p, V(*(pts[2] + np.array([lr * .45, -lr * .05, 0]))), V(lr * 1.5, lr * .75, lr * 1.15)), lr * .5)
            d = e if d is None else np.minimum(d, e)
        return d
    return legs


def _quad_feet(QZ, P, lr, hoofed, col):
    chains = list(QZ["legs"].values())
    if hoofed:
        segs = []
        for pts, rs in chains:
            u = pts[2] - pts[1]
            u = u / max(np.linalg.norm(u), 1e-6)
            segs.append((pts[2] - u * .012, pts[2] + u * .04))
        return [Part(lambda p: np.minimum.reduce([rcone(p, a, b, lr * 1.06, lr * 1.0) for a, b in segs]),
                     _ccol(P.hoof_col, col), spec=.5, rough=.3)]
    if P.feet == "pads":
        cs = [pts[2] + np.array([lr * .9, -lr * .4, dz]) for pts, rs in chains for dz in (-lr * .45, lr * .45)]
        return [Part(lambda p: np.minimum.reduce([S.sphere(p, V(*c), lr * .28) for c in cs]), (225, 218, 200), spec=.4, rough=.35)]
    return []


# ============================================================ quadruped
QDEF = dict(
    body_len=.32, girth=.17, width=.95, rump=.95, leg_len=.28, leg_r=.05, thigh=1.0, slope=0.0,
    neck_len=.14, neck_ang=50, neck_r=.62, head=.15, snout=.1, snout_r=.55, snout_drop=12, nose="dot", nose_col=(32, 26, 26),
    ears="pointed", ear_size=1.0, ear_col=None, inner_ear=PINK,
    tail=.3, tail_kind="thin", tail_ang=25, tail_curl=-25, tail_r=.028, tail_col=None, tip_col=None, tail_rings=None,
    horns="none", horn_len=1.0, horn_col=(225, 212, 185), tusks=0.0, tusk_col=(245, 240, 225), trunk=0.0,
    hump=0.0, humps=1, hump_x=0.0, mane=None, mane_col="dark", beard=0.0,
    feet="paws", hoof_col=(45, 38, 34),
    pat=None, pat_tail=1, belly=None, bib=None, muzzle=None, eye_size=1.0, eye_up=.32, eye_white=1, eye_patch=None,
    mask=None, back_stripe=None, sock=None, sock_h=.7, spikes=0.0, spike_col=None, spike_pat=None, armor=0.0, armor_col=None,
    fluffy=0.0, spec=.12, rough=.78, tex="fur",
)


def _quad(P, col, inst):
    col = tuple(col) if col else (150, 112, 78)
    pose = _qpose_name(inst)
    if P.trunk > 0 and pose == "graze":
        pose = None   # rule: an elephant eats / drinks with its trunk, standing
    bb = _BB()
    L, g, w = P.body_len, P.girth, P.width
    ll, lr = P.leg_len, P.leg_r
    h = P.head
    by = ll + g
    half = max(L - g, .02)
    R = np.array([-half, by, 0.0])
    C = np.array([half, by + P.slope, 0.0])
    gr = g * P.rump
    zl = g * w * .55
    bb.pts([R, C], [gr, g])
    hoofed = P.feet == "hooves"
    foot_y = .045 if hoofed else lr * .75
    fx, hx = C[0] + g * .08, R[0] - g * .02

    # ---- torso
    def torso(p):
        d = rcone(p, R, C, gr, g)
        d = S.smin(d, S.ellipsoid(p, V(0, by - g * .08, 0), V(L * .82, g * 1.02, g)), g * .4)
        return d
    torso_w = _zscale(torso, w)

    hump_c = []
    if P.hump > 0:
        xs = [P.hump_x * L] if P.humps == 1 else [-L * .32, L * .3]
        for x in xs:
            yb = by + P.slope * (x + half) / (2 * half)
            c = np.array([x, yb + g * .75, 0.0])
            hump_c.append((c, g * .75 * P.hump))
            bb.add(c, g * .75 * P.hump)

    # ---- legs (mirrored in z: evaluate one side)
    def legs(p):
        q = mirror_z(p)
        front = rcone(q, (fx, C[1] - g * .35, zl), (fx + .012, foot_y, zl), lr * 1.35, lr)
        hind = chain(q, [(hx, R[1] - g * .1, zl), (hx - lr * .9, ll * .42 + foot_y * .5, zl), (hx, foot_y, zl)],
                     [g * .55 * P.thigh * P.rump, lr * .95, lr * .92])
        d = np.minimum(front, hind)
        if P.feet == "paws":
            paws = np.minimum(S.ellipsoid(q, V(fx + lr * .45, lr * .7, zl), V(lr * 1.5, lr * .75, lr * 1.15)),
                              S.ellipsoid(q, V(hx + lr * .45, lr * .7, zl), V(lr * 1.55, lr * .75, lr * 1.15)))
            d = S.smin(d, paws, lr * .5)
        return d

    # ---- neck + head
    nd = _dir(P.neck_ang)
    nb = np.array([C[0] + g * .4, C[1] + g * .45, 0.0])
    ne = nb + nd * P.neck_len
    nr = g * P.neck_r
    H = nb + nd * (P.neck_len + h * .55)
    bb.add(H, h)
    sd = _dir(-P.snout_drop)
    sb = H + sd * h * .3
    st = H + sd * (h * .55 + P.snout)
    r1 = h * P.snout_r
    r2 = r1 * .82
    bb.add(st, r2)

    def neck_head(p):
        d = rcone(p, nb - nd * g * .3, ne, nr * 1.25, nr)
        d = S.smin(d, S.sphere(p, H, h), nr * .6)
        return d

    # ---- pose: rigid transforms for the torso group (b), the neck (n) and the head group (h); posed legs in world
    QZ = _quad_pose(pose, P, dict(R=R, C=C, g=g, gr=gr, zl=zl, ll=ll, lr=lr, by=by, fx=fx, hx=hx, foot_y=foot_y,
                                  nb=nb, nd=nd, H=H, h=h, st=st, sd=sd, r2=r2, w=w, half=half)) if pose else None
    if QZ is not None:
        tb_, tn_, th_ = QZ["Tb"], QZ["Tn"], QZ["Th"]
        legs = _quad_legs(QZ, P, lr, g)

    def body(p):
        if QZ is None:
            d = S.smin(torso_w(p), legs(p), lr * 1.2)
            d = S.smin(d, neck_head(p), g * .35)
            hp = p
        else:
            hp = tb_.inv_pts(p)
            d = S.smin(torso_w(hp), legs(p), lr * 1.2)
            nk = rcone(tn_.inv_pts(p), nb - nd * g * .3, ne, nr * 1.25, nr)
            d = S.smin(d, S.smin(nk, S.sphere(th_.inv_pts(p), H, h), nr * .6), g * .35)
        for c, r in hump_c:
            d = S.smin(d, S.sphere(hp, c, r), g * .4)
        if P.fluffy > 0:
            d = d * .8 + P.fluffy * .03 * (S.noise3(p * 16) - .5)
        return d

    mouth = QZ["mouth"] if QZ else 0

    def snout(p):
        if mouth:
            # rule: an open mouth = the snout split into an upper jaw and a lower jaw hinged at the snout base
            d = rcone(p, sb, st + np.array([0, r2 * .12, 0]), r1 * .92, r2 * .85)
            q = rotz_pt(p, sb, -math.radians(mouth))
            d = np.minimum(d, rcone(q, sb - np.array([0, r1 * .35, 0]), st - np.array([r2 * .3, r2 * .55, 0]), r1 * .6, r2 * .4))
        else:
            d = rcone(p, sb, st, r1, r2)
        if P.trunk > 0:
            t = P.trunk
            tp = [st, st + np.array([.14 * t, -.32 * t, 0]), st + np.array([.24 * t, -.62 * t, 0]),
                  st + np.array([.36 * t, -.66 * t, 0])]
            d = S.smin(d, chain(p, tp, [r2 * .95, r2 * .7, r2 * .55, r2 * .5]), r2 * .5)
        return d
    if P.trunk > 0:
        t = P.trunk
        bb.pts([st + np.array([.24 * t, -.62 * t, 0]), st + np.array([.36 * t, -.66 * t, 0])], r2)

    coat_pat = tuple(P.pat) if P.pat else None
    parts = [Part(body, col, spec=P.spec, rough=P.rough, tex=P.tex, pat=coat_pat),
             Part(snout, _ccol(P.muzzle, col), k=h * .25, spec=P.spec, rough=P.rough, tex=P.tex)]
    marks = [(0, "w"), (1, "h")]
    if mouth:
        mc_ = (sb + st) * .5 - np.array([r2 * .2, r1 * .45, 0])
        parts.append(Part(lambda p: S.ellipsoid(p, V(*mc_), V((P.snout + h * .25) * .45, r1 * .42, r1 * .55)), (120, 40, 45), spec=.4, rough=.4))

    def torso_neck(p):
        return S.smin(torso_w(p), rcone(p, nb - nd * g * .3, ne, nr * 1.25, nr), g * .35)
    marks.append((len(parts), "b"))

    # ---- belly / bib / sock / back stripe / mask paints
    if P.belly:
        reg = lambda p: S.ellipsoid(p, V(0, by - g * 1.0, 0), V(L * .9, g * .72, g * 1.3))
        parts.append(Part(_shell(torso_w, reg), _ccol(P.belly, col), spec=P.spec, rough=P.rough, tex=P.tex))
    if P.bib:
        bc = nb + nd * P.neck_len * .4
        reg = lambda p: np.maximum(S.ellipsoid(p, V(bc[0] + g * .35, bc[1] - g * .35, 0), V(g * .55, g * .9 + P.neck_len * .4, g * .8)),
                                   by - g * .55 - p[:, 1])
        parts.append(Part(_shell(body if QZ is None else torso_neck, reg), _ccol(P.bib, col), spec=P.spec, rough=P.rough, tex=P.tex))
    if P.back_stripe:
        reg = lambda p: np.maximum(np.abs(p[:, 2]) - g * .28, by + g * .3 - p[:, 1])
        parts.append(Part(_shell(body if QZ is None else torso_neck, reg), _ccol(P.back_stripe, col), spec=P.spec, rough=P.rough, tex=P.tex))
    marks.append((len(parts), "w"))
    if P.sock:
        parts.append(Part(_shell(legs, lambda p: p[:, 1] - ll * P.sock_h, .004), _ccol(P.sock, col), spec=P.spec, rough=P.rough, tex=P.tex))
    marks.append((len(parts), "h"))
    if P.mask:
        # face mask / blaze over the front of the head
        reg = lambda p: S.ellipsoid(p, V(H[0] + h * .55, H[1] + h * .1, 0), V(h * .55, h * .5, h * .35))
        parts.append(Part(_shell(neck_head, reg), _ccol(P.mask, col), spec=P.spec, rough=P.rough, tex=P.tex))

    # ---- nose
    if P.nose == "disc":
        parts.append(Part(lambda p: S.ellipsoid(p, V(*(st + sd * r2 * .82)), V(r2 * .3, r2 * .78, r2 * .85)),
                          _ccol(P.nose_col, col), k=.01, spec=.35, rough=.4))
    elif P.nose == "dot":
        nc = st + sd * r2 * .78 + np.array([0, r2 * .3, 0])
        parts.append(Part(lambda p: S.ellipsoid(p, V(*nc), V(r2 * .38, r2 * .3, r2 * .5)), _ccol(P.nose_col, col), spec=.9, rough=.12))
    elif P.nose == "bill":   # platypus
        bl = P.snout * 1.4

        def bill(p):
            return S.rbox(p, V(*(st + sd * bl * .3)), (bl * .55, r2 * .28, r2 * 1.1), r2 * .25)
        bb.add(st + sd * bl * .9, r2)
        parts.append(Part(bill, _ccol(P.nose_col, col), k=.01, spec=.4, rough=.4))

    # ---- eyes (+ dark patches around them)
    en = np.array([.5, P.eye_up, .8])
    en /= np.linalg.norm(en)
    er = h * .22 * P.eye_size
    ec = H + en * h * (.9 - .06 * P.eye_size)
    if P.eye_patch:
        parts.append(Part(_shell(neck_head, lambda p: S.ellipsoid(mirror_z(p), V(*(ec - np.array([h * .04, h * .06, 0]))),
                                                                   V(er * 1.7, er * 2.0, er * 1.9))),
                          _ccol(P.eye_patch, col), spec=P.spec, rough=P.rough, tex=P.tex))
    if QZ is not None and QZ["closed"]:
        parts += eyelids(ec, er, en, darker(_ccol(P.mask, col) if P.mask else col, .92), mirror=mirror_z)
    else:
        parts += eyes(tuple(ec), er, tuple(en), iris=EYE, white=bool(P.eye_white), pupil=.66)

    # ---- ears
    eb = H + h * np.array([-.22, .7, .52])
    es = P.ear_size
    ecol = _ccol(P.ear_col, col)
    ears = inner = None
    if P.ears == "pointed":
        e_tip = eb + h * es * np.array([-.06, .55, .12])
        ears = lambda p: rcone(mirror_z(p), eb, e_tip, h * .24 * es, h * .03)
        e_it = eb + h * es * np.array([.02, .45, .1])
        inner = lambda p: np.maximum(rcone(mirror_z(p), eb + np.array([h * .1 * es, 0, 0]), e_it, h * .15 * es, h * .02), ears(p) - .002)
        bb.add(e_tip, h * .03)
    elif P.ears == "round":
        e_c = eb + h * np.array([0, .1 * es, .06])
        ears = lambda p: S.ellipsoid(mirror_z(p), V(*e_c), V(h * .1, h * .25 * es, h * .23 * es))
        inner = lambda p: np.maximum(S.ellipsoid(mirror_z(p), V(*(e_c + np.array([h * .08, 0, 0]))), V(h * .06, h * .16 * es, h * .15 * es)),
                                     ears(p) - .002)
        bb.add(e_c, h * .25 * es)
    elif P.ears == "long":
        e_tip = eb + h * es * np.array([-.3, 1.5, .1])
        ears = lambda p: rcone(mirror_z(p), eb, e_tip, h * .17 * es, h * .15 * es)
        inner = lambda p: np.maximum(rcone(mirror_z(p), eb + np.array([h * .09, h * .15, 0]), e_tip + np.array([h * .1, -h * .05, 0]),
                                           h * .09 * es, h * .09 * es), ears(p) - .002)
        bb.add(e_tip, h * .16 * es)
    elif P.ears == "floppy":
        e_pts = [eb, eb + h * np.array([.0, .08, .22]), eb + h * np.array([.06, -.55 * es, .4])]
        ears = lambda p: chain(mirror_z(p), e_pts, [h * .14, h * .19 * es, h * .15 * es])
    elif P.ears == "side":
        e_c = eb + h * np.array([0, -.15, .2 * es])
        ears = lambda p: S.ellipsoid(mirror_z(p), V(*e_c), V(h * .09, h * .11 * es, h * .3 * es))
        inner = lambda p: np.maximum(S.ellipsoid(mirror_z(p), V(*(e_c + np.array([h * .06, 0, 0]))), V(h * .05, h * .07 * es, h * .24 * es)),
                                     ears(p) - .002)
    elif P.ears == "fan":
        e_c = H + h * np.array([-.42, .02, .92])
        ears = lambda p: S.ellipsoid(mirror_z(p), V(*e_c), V(h * .55 * es, h * .72 * es, h * .1))
        bb.add(e_c, h * .72 * es)
    if ears is not None:
        parts.append(Part(ears, ecol, k=h * .08, spec=P.spec, rough=P.rough, tex=P.tex))
        if inner is not None and P.inner_ear:
            parts.append(Part(inner, _ccol(P.inner_ear, col), spec=.15, rough=.7))

    # ---- tail
    tcol = _ccol(P.tail_col, col)
    t0 = R + np.array([-gr * .82, gr * .45, 0])
    tang = P.tail_ang if QZ is None or QZ["tail"] is None else QZ["tail"] + QZ["pitch"]
    td = _dir(180 - tang)
    tl, tr = P.tail, P.tail_r
    tail = tuft = None
    tpat = coat_pat if P.pat_tail else None
    wrap_tail = QZ is not None and QZ["sleep"] and P.tail_kind in ("thin", "tufted", "bushy") and tl > .12
    marks.append((len(parts), "w" if wrap_tail else "b"))
    if P.tail_kind in ("thin", "tufted", "bushy") and tl > 0:
        t_pts = _poly(t0, td, tl, P.tail_curl)
        if wrap_tail:
            # rule: a sleeping animal wraps its tail forward around its body on the near side
            t0w = QZ["Tb"].pt(t0)
            zt = -(g * w * .95 + tr)
            t_pts = [t0w, np.array([t0w[0] - tl * .15, max(tr, t0w[1] * .4), zt * .7]),
                     np.array([t0w[0] + tl * .2, tr * 1.2, zt * 1.15]), np.array([t0w[0] + tl * .65, tr * 1.1, zt * 1.2])]
        if P.tail_kind == "bushy":
            t_rs = [tl * .1, tl * .2, tl * .2, tl * .1]
            tail = lambda p: chain(p, t_pts, t_rs) * .9
        else:
            t_rs = [tr, tr * .85, tr * .7, tr * .55]
            tail = lambda p: chain(p, t_pts, t_rs)
        bb.pts(t_pts, t_rs)
        if P.tail_kind == "tufted":
            t_tc = t_pts[-1]
            tuft = lambda p: S.ellipsoid(p, V(*t_tc), V(tr * 2.2, tr * 3.2, tr * 2.2)) * .9 + .006 * (S.noise3(p * 40) - .5)
            bb.add(t_tc, tr * 3.2)
        if P.tip_col and P.tail_kind == "bushy":
            t_tc = t_pts[-1]
            tuft = _shell(tail, lambda p: S.sphere(p, V(*t_tc), tl * .3), .004)
    elif P.tail_kind == "stub":
        tail = lambda p: S.sphere(p, V(*t0), g * .28)
        bb.add(t0, g * .28)
    elif P.tail_kind == "hair":
        t_pts = [t0, t0 + np.array([-.05, -.02, 0]), t0 + np.array([-.1, -tl * .55, 0]), t0 + np.array([-.08, -tl, 0])]
        tail = lambda p: chain(p, t_pts, [tr, tr * 1.7, tr * 1.9, tr * 1.2]) * .85 + .008 * (S.noise3(p * 35) - .5)
        bb.pts(t_pts, tr * 1.9)
    elif P.tail_kind == "paddle":
        t_c = t0 + _dir(185) * tl * .55 + np.array([0, -g * .3, 0])
        tail = lambda p: S.smin(S.ellipsoid(p, V(*t_c), V(tl * .5, g * .14, tl * .24)), S.capsule(p, t0, t_c, g * .15), .03)
        bb.add(t_c - np.array([tl * .5, 0, 0]))
    elif P.tail_kind == "thick":
        t_e = t0 + td * tl
        t_e[1] = max(t_e[1], tl * .06)
        tail = lambda p: rcone(p, t0, t_e, g * .5, g * .14)
        bb.add(t_e, g * .14)
    if tail is not None:
        parts.append(Part(tail, tcol, k=g * .2, spec=P.spec, rough=P.rough, tex=P.tex, pat=tpat))
        if P.tail_rings:
            fr = math.pi * 2 * 5 / max(tl, .05)
            parts.append(Part(_shell(tail, lambda p: (np.sin(S.length(p - t0) * fr) - .1) * .02, .004), _ccol(P.tail_rings, col),
                              spec=P.spec, rough=P.rough, tex=P.tex))
    if tuft is not None:
        parts.append(Part(tuft, _ccol(P.tip_col or P.mane_col, col), k=.01, spec=P.spec, rough=P.rough, tex=P.tex))

    # ---- mane / beard
    marks.append((len(parts), "h"))
    mcol = _ccol(P.mane_col, col)
    if P.mane == "neck":
        top = np.array([-nd[1], nd[0], 0.0])
        mp = [nb + top * nr * .7 - nd * g * .35, ne + top * nr * .85, H + h * np.array([-.35, .78, 0])]
        parts.append(Part(lambda p: chain(p, mp, [nr * .35, nr * .42, h * .2]) * .85 + .01 * (S.noise3(p * 30) - .5),
                          mcol, k=.015, spec=P.spec, rough=P.rough, tex="fur"))
        bb.pts(mp, nr * .45)
    elif P.mane == "ruff":
        mc = H + h * np.array([-.4, -.1, 0])
        rad = V(h * 1.15, h * 1.45, h * 1.35)

        def ruff(p):
            d = S.ellipsoid(p, V(*mc), rad)
            d = S.smin(d, S.ellipsoid(p, V(*(nb + np.array([0, -g * .3, 0]))), V(g * .7, g * 1.1, g * .85)), .06)
            return d * .8 + .03 * (S.fbm(p * 14, 2) - .5)
        parts.append(Part(ruff, mcol, k=.02, spec=.08, rough=.9, tex="fur"))
        bb.add(mc, h * 1.45)
    elif P.mane == "crest":
        top = np.array([-nd[1], nd[0], 0.0])
        mp = [nb + top * nr * .8 - nd * g * .2, ne + top * nr * .9, H + h * np.array([-.4, .75, 0])]
        parts.append(Part(lambda p: chain(p, mp, [nr * .22, nr * .25, h * .12]) * .9, mcol, k=.01, spec=P.spec, rough=P.rough, tex="fur"))
    if P.beard > 0:
        bd_c = (sb + st) * .5 + np.array([-h * .1, -r1 * .75, 0])
        parts.append(Part(lambda p: rcone(p, bd_c + np.array([0, r1 * .4, 0]), bd_c - np.array([h * .08, h * .5 * P.beard, 0]), h * .16, h * .04),
                          mcol, k=.02, spec=P.spec, rough=P.rough, tex="fur"))
        bb.add(bd_c - np.array([0, h * .5 * P.beard, 0]))

    # ---- horns / antlers
    hl = P.horn_len
    hcol = _ccol(P.horn_col, col)
    horn = None
    if P.horns == "curved":       # cattle / buffalo: out sideways, then up and forward
        h_a = H + h * np.array([-.08, .6, .45])
        h_pts = [h_a, h_a + h * hl * np.array([.0, .1, .55]), h_a + h * hl * np.array([.1, .28, .85]), h_a + h * hl * np.array([.2, .62, .95])]
        horn = lambda p: chain(mirror_z(p), h_pts, [h * .15, h * .12, h * .085, h * .035])
        bb.pts(h_pts, h * .1)
    elif P.horns == "straight":   # antelope / oryx / goat: back and up
        h_a = H + h * np.array([-.1, .72, .22])
        h_tip = h_a + h * hl * np.array([-.85, 1.6, .12])
        h_mid = h_a + h * hl * np.array([-.3, .85, .08])
        horn = lambda p: chain(mirror_z(p), [h_a, h_mid, h_tip], [h * .1, h * .07, h * .025])
        bb.pts([h_a, h_mid, h_tip], h * .1)
    elif P.horns == "ram":        # curled horns at the side of the head
        cc = H + h * np.array([-.3, .2, .92])
        R0 = h * .55 * hl
        h_pts = [cc + np.array([R0 * (1 - .11 * i) * math.cos(math.radians(70 + 62 * i)),
                              R0 * (1 - .11 * i) * math.sin(math.radians(70 + 62 * i)), .035 * i * h]) for i in range(6)]
        h_rs = [h * .2 * (1 - .13 * i) for i in range(6)]
        horn = lambda p: chain(mirror_z(p), h_pts, h_rs)
        bb.pts(h_pts, h_rs)
    elif P.horns == "antlers":
        h_a = H + h * np.array([-.15, .75, .3])
        hk = h * hl
        beam = [h_a, h_a + hk * np.array([-.25, .9, .35]), h_a + hk * np.array([-.1, 1.7, .5]), h_a + hk * np.array([.25, 2.3, .55])]
        tines = [(beam[1], beam[1] + hk * np.array([.45, .45, .05])), (beam[2], beam[2] + hk * np.array([.4, .5, -.05])),
                 (beam[2] + hk * np.array([-.05, .25, .02]), beam[2] + hk * np.array([-.4, .9, .05]))]

        def horn(p):
            q = mirror_z(p)
            d = chain(q, beam, [h * .09, h * .075, h * .06, h * .04])
            for t0_, t1_ in tines:
                d = np.minimum(d, rcone(q, t0_, t1_, h * .055, h * .03))
            return d
        bb.pts(beam + [t[1] for t in tines], h * .06)
    elif P.horns == "palmate":    # moose: flat palms out to the sides
        h_a = H + h * np.array([-.15, .7, .35])
        hk = h * hl
        pc = h_a + hk * np.array([-.1, .55, .75])

        def horn(p):
            q = mirror_z(p)
            d = rcone(q, h_a, h_a + hk * np.array([-.05, .25, .45]), h * .1, h * .08)
            pal = S.ellipsoid(q, V(*pc), V(hk * .55, hk * .4, hk * .12))
            pal = np.maximum(pal, -(S.sphere(q, V(*(pc + hk * np.array([0, .55, 0]))), hk * .3)))
            return S.smin(d, pal, .02)
        bb.add(pc, hk * .55)
    elif P.horns == "ossicones":
        h_a = H + h * np.array([-.15, .8, .25])
        h_tip = h_a + h * hl * np.array([-.08, .5, .03])
        horn = lambda p: np.minimum(rcone(mirror_z(p), h_a, h_tip, h * .08, h * .07), S.sphere(mirror_z(p), V(*h_tip), h * .11))
        bb.add(h_tip, h * .11)
    elif P.horns == "nose":       # rhino: h_a big horn on the snout and h_a small one behind it
        h_a = st + np.array([-r2 * .2, r2 * .6, 0])
        h_tip = h_a + h * hl * np.array([.2, 1.25, 0])
        a2 = sb + np.array([0, r1 * .9, 0])
        tip2 = a2 + h * hl * np.array([.0, .4, 0])

        def horn(p):
            return np.minimum(rcone(p, h_a, h_tip, h * .32, h * .03), rcone(p, a2, tip2, h * .2, h * .03))
        bb.pts([h_tip, tip2], h * .02)
    if horn is not None:
        parts.append(Part(horn, hcol, k=.01, spec=.35, rough=.35))

    if P.tusks > 0:
        t = P.tusks * h
        k_a = sb + np.array([r1 * .2, -r1 * .5, r1 * .55])
        k_pts = [k_a, k_a + np.array([t * .55, -t * .35, t * .05]), k_a + np.array([t * 1.1, -t * .05, t * .02])]
        parts.append(Part(lambda p: chain(mirror_z(p), k_pts, [h * .09, h * .07, h * .025]), _ccol(P.tusk_col, col), spec=.7, rough=.2))
        bb.pts(k_pts, h * .07)

    # ---- hooves / toenails
    marks.append((len(parts), "w"))
    if QZ is not None:
        parts += _quad_feet(QZ, P, lr, hoofed, col)
    elif hoofed:
        parts.append(Part(lambda p: np.minimum(S.cylinder(mirror_z(p), V(fx + .012, .028, zl), lr * 1.08, .03, .01),
                                               S.cylinder(mirror_z(p), V(hx, .028, zl), lr * 1.0, .03, .01)),
                          _ccol(P.hoof_col, col), spec=.5, rough=.3))
    elif P.feet == "pads":
        parts.append(Part(lambda p: np.minimum.reduce([S.sphere(mirror_z(p), V(x + lr * .9, lr * .35, zl + dz), lr * .28)
                                                       for x in (fx, hx) for dz in (-lr * .45, lr * .45)]),
                          (225, 218, 200), spec=.4, rough=.35))

    # ---- spikes (hedgehog / porcupine) and armour (armadillo)
    marks.append((len(parts), "b"))
    if P.spikes > 0:
        sc = V(R[0] * .4 + C[0] * .1, by + g * .2, 0)
        sr = V(L * 1.02, g * 1.08, g * w * 1.15)
        sl = g * .5 * P.spikes

        def spikes(p):
            e = S.ellipsoid(p, sc, sr)
            f1, f2, _ = S.worley(p * 26, 11)
            d = e - sl * np.clip(1 - f1 * 1.6, 0, 1)
            d = np.maximum(d * .45, np.maximum(by - g * .45 - p[:, 1], p[:, 0] - (H[0] - h * .1)))
            return d
        parts.append(Part(spikes, _ccol(P.spike_col, col), spec=.25, rough=.5, pat=tuple(P.spike_pat) if P.spike_pat else None))
        bb.add(np.array(sc), g * 1.08 + sl)
    if P.armor > 0:
        ac = V(R[0] * .2, by + g * .08, 0)
        ar = V(L * 1.0, g * 1.06, g * w * 1.12)

        def armor(p):
            e = S.ellipsoid(p, ac, ar)
            band = .012 * np.abs(np.sin(p[:, 0] * 55))
            return np.maximum((e + band) * .7, by - g * .55 - p[:, 1])
        parts.append(Part(armor, _ccol(P.armor_col, col), spec=.45, rough=.35))
        # head shield
        marks.append((len(parts), "h"))
        parts.append(Part(lambda p: np.maximum(S.sphere(p, H + V(0, h * .1, 0), h * 1.04), H[1] + h * .1 - p[:, 1]),
                          _ccol(P.armor_col, col), spec=.45, rough=.35))
    if QZ is None:
        return _finish(parts, bb)
    # posed: move every part with its group, then scale like the standing animal (bb = the standing bounds)
    T = {"b": QZ["Tb"], "h": QZ["Th"], "w": None}
    for i, pt in enumerate(parts):
        grp = [g_ for k_, g_ in marks if k_ <= i][-1]
        pt.fn = posed(pt.fn, T[grp])
    anchors = {"mouth": QZ["Th"].pt(st + sd * r2 * .2 - np.array([0, r2 * (.55 if mouth else .35), 0])),
               "nose": QZ["Th"].pt(st + np.array([-r2 * .2, r2 * 1.0, 0])),
               "saddle": QZ["Tb"].pt(R * .4 + C * .6 + np.array([0, g * 1.0, 0])),
               "head": QZ["Th"].pt(H + np.array([0, h, 0])), "pivot": QZ["Tb"].pt(np.array([0, by, 0]))}
    # the seat: the lowest point of the posed rump / belly (where a sitting / riding animal touches what it is on)
    if QZ["mode"] in ("sit", "lie"):
        anchors["seat"] = QZ["Tb"].pt(R + np.array([g * .2, 0, 0])) - np.array([0, gr * .95, 0])
    out = finish_posed(parts, bb.y1, anchors, floor=QZ.get("floor"))
    return out, out.aspect


@family("quadruped", aspect=lambda P: _quad(P, None, None)[1], **QDEF)
def f_quadruped(P, col, inst=None):
    import os
    ev = os.environ.get("PYDRAW_EXP", "")
    if inst is not None and "crig3d=0" not in ev:
        # wave 15 (animals, knob crig3d): the pixel renderer's creature rig as SDF parts - on by default for horses, dogs and
        # bears (critic7 21:23: better than the hand models), crig3d=1 = every rig species, crig3d=0 = none
        try:
            from pydraw.rig.creature import to_parts, rig3d_default
            m = to_parts(inst, col) if ("crig3d=1" in ev or rig3d_default(inst)) else None
            if m is not None:
                return m
        except Exception:
            if os.environ.get("PYDRAW_RIG_DEBUG"):
                raise
    return _quad(P, col, inst)[0]


# ============================================================ primate / upright mammal
PDEF = dict(
    pose="sit", torso=.34, girth=.15, head=.15, snout=.03, snout_r=.6, face=None, face_size=1.0, muzzle=None,
    ears="round", ear_size=.8, ear_col=None, inner_ear=PINK, arm_len=.38, arm_r=.042, leg_r=.05, foot=.08,
    tail=.0, tail_kind="thin", tail_r=.025, tail_curl=40, tail_col=None, tail_rings=None, pat=None, pat_tail=1, belly=None,
    eye_size=1.0, eye_patch=None, nose_col=(40, 30, 30), nose_size=1.0, mane=None, mane_col="dark", hands=None,
    face_cam=1, spec=.1, rough=.8, tex="fur",
)


def _prim(P, col, inst):
    col = tuple(col) if col else (120, 85, 60)
    bb = _BB()
    g, h, T = P.girth, P.head, P.torso
    pose = P.pose
    want = pose_of(inst)
    hang = want == "hang"
    if want in ("sit", "ride", "lie", "sleep", "perch", "kneel", "balance") and pose != "hop":
        pose = "sit"
    elif want in ("stand", "upright", "hang", "walk", "run", "dance") and pose != "hop":
        pose = "stand"
    act = action_of(inst) or ""
    holding = getattr(inst, "holding", None)
    # rule: what the near hand does: food goes to the mouth, a wave / cheer goes up, anything else is held in front
    hand_do = "mouth" if (act in ("eat", "drink") or (holding and act in ("", "carry", "hold") and
                                                         (CONCEPTS_.get(holding, {}).get("setting") == "table"))) else \
        "up" if act in ("wave", "cheer") else "hold" if holding else None
    if pose == "sit":
        hip = np.array([0.0, g * .9, 0])
        sh = hip + np.array([.03, T, 0])
    elif pose == "hop":       # kangaroo: leaning forward on big hind legs, thick tail to the ground
        hip = np.array([-.05, P.foot * 2.2 + g * .6, 0])
        sh = hip + T * _dir(62)
    else:                     # stand
        hip = np.array([0.0, P.foot * 1.5 + T * .75, 0])
        sh = hip + np.array([.0, T, 0])
    H = sh + np.array([.02 + (.06 if pose == "hop" else 0), h * .95, 0])
    bb.pts([hip, sh, H], [g, g * .85, h])
    up = np.array([0, 1.0, 0])
    if P.face_cam:
        fd = np.array([.35, 0, -.94])
    else:
        fd = np.array([1.0, 0, 0])
    fd = fd / np.linalg.norm(fd)
    side = np.cross(up, fd)
    zl = g * .62

    def torso(p):
        d = rcone(p, hip, sh, g, g * .8)
        d = S.smin(d, S.sphere(p, V(*H), h), g * .35)
        return d

    if pose == "sit":
        knee = hip + np.array([g * 1.0, g * .25, 0])
        foot = np.array([g * 1.15, P.leg_r, 0])
        legs_pts = [hip + np.array([0, 0, 0]), knee, foot]
        lr = [g * .62, P.leg_r * 1.1, P.leg_r]
    elif pose == "hop":
        knee = hip + np.array([.14, -g * .25, 0])
        heel = np.array([-.02, P.leg_r, 0])
        foot = heel + np.array([P.foot * 2.6, 0, 0])
        legs_pts = [hip, knee, heel, foot]
        lr = [g * .8, P.leg_r * 1.3, P.leg_r, P.leg_r * .8]
    else:
        knee = hip + np.array([.01, -T * .4, 0])
        foot = np.array([0.0, P.leg_r, 0])
        legs_pts = [hip, knee, foot]
        lr = [g * .5, P.leg_r * 1.1, P.leg_r]
    legs_pts = [q + np.array([0, 0, zl]) for q in legs_pts]
    bb.pts(legs_pts, lr)
    fp = legs_pts[-1] + np.array([P.foot * .5 if pose != "hop" else 0, 0, 0])

    # arms: from shoulders; hanging to the ground for sitting apes, short and bent for kangaroos / meerkats
    sha = sh + np.array([0, -g * .1, g * .85])
    if pose == "sit":
        hand = np.array([g * 1.2 + .04, P.arm_r, g * .75])
        elbow = (sha + hand) * .5 + np.array([.05, 0, .03])
        if P.arm_len < .3:
            hand = sha + np.array([g * .8, -P.arm_len * .8, -.02])
            elbow = sha + np.array([g * .3, -P.arm_len * .55, .02])
    elif pose == "hop":
        elbow = sha + np.array([.04, -P.arm_len * .55, 0])
        hand = elbow + np.array([P.arm_len * .45, -P.arm_len * .1, -.03])
    else:
        elbow = sha + np.array([.05, -P.arm_len * .5, .0])
        hand = elbow + np.array([P.arm_len * .35, P.arm_len * .05, -.04]) if P.arm_len < .3 else sha + np.array([.03, -P.arm_len, .02])
    if hang:
        # rule: hanging upside down = the standing body flipped, so the arms (raised here) dangle below the head
        elbow = sha + np.array([.03, P.arm_len * .5, .02])
        hand = sha + np.array([.06, P.arm_len * .95, .04])
    arm_pts = [sha, elbow, hand]
    bb.pts(arm_pts, P.arm_r)
    near = None
    if hand_do:
        shn = sha * np.array([1, 1, -1])
        if hand_do == "mouth":
            tgt = H + fd * h * 1.05 - up * h * .35 + side * h * .15
        elif hand_do == "up":
            tgt = shn + np.array([-P.arm_len * .45, P.arm_len * .8, -.06])
        else:
            tgt = shn + np.array([P.arm_len * .55, -P.arm_len * .3, -.1])
        L_ = np.linalg.norm(tgt - shn)
        mid = (shn + tgt) * .5 + np.array([0, -max(P.arm_len * .5 - L_ * .5, 0) - .01, -.04])
        if hand_do == "up":
            mid = (shn + tgt) * .5 + np.array([.0, 0, -.1])
        near = [shn, mid, tgt]
        bb.pts(near, P.arm_r)

    def limbs(p):
        q = mirror_z(p)
        d = chain(q, legs_pts, lr)
        if pose != "hop":
            d = S.smin(d, S.ellipsoid(q, V(*fp), V(P.foot * .9, P.leg_r * .9, P.leg_r * 1.3)), .03)
        if near is None:
            d = np.minimum(d, chain(q, arm_pts, [P.arm_r * 1.2, P.arm_r, P.arm_r * .95]))
            d = np.minimum(d, S.sphere(q, V(*hand), P.arm_r * 1.25))
        else:
            d = np.minimum(d, chain(p, arm_pts, [P.arm_r * 1.2, P.arm_r, P.arm_r * .95]))
            d = np.minimum(d, S.sphere(p, V(*hand), P.arm_r * 1.25))
            d = np.minimum(d, chain(p, near, [P.arm_r * 1.2, P.arm_r, P.arm_r * .95]))
            d = np.minimum(d, S.sphere(p, V(*near[2]), P.arm_r * 1.25))
        return d

    def body(p):
        return S.smin(torso(p), limbs(p), g * .25)

    coat_pat = tuple(P.pat) if P.pat else None
    parts = [Part(body, col, spec=P.spec, rough=P.rough, tex=P.tex, pat=coat_pat)]
    if P.belly:
        mid = (hip + sh) * .5
        reg = lambda p: S.ellipsoid(p, V(*(mid + fd * g * .8)), V(g * .75, T * .45, g * .75))
        parts.append(Part(_shell(torso, reg), _ccol(P.belly, col), spec=P.spec, rough=P.rough, tex=P.tex))
    if P.hands:
        parts.append(Part(_shell(limbs, lambda p: np.minimum(S.sphere(mirror_z(p), V(*hand), P.arm_r * 1.6),
                                                            S.sphere(mirror_z(p), V(*fp), P.foot * 1.1)), .003),
                          _ccol(P.hands, col), spec=P.spec, rough=P.rough))

    # face disc, snout, nose
    fs = P.face_size
    face_col = _ccol(P.face, col)
    if P.face:
        reg = lambda p: S.ellipsoid(p, V(*(H + fd * h * .7)), V(h * .75 * fs, h * .8 * fs, h * .75 * fs))
        parts.append(Part(_shell(torso, reg), face_col, spec=.2, rough=.6))
    st = H + fd * (h * .75 + P.snout) - up * h * .25
    sr = h * P.snout_r * .75
    parts.append(Part(lambda p: rcone(p, H + fd * h * .3 - up * h * .2, st, sr, sr * .85), _ccol(P.muzzle or P.face, col),
                      k=h * .2, spec=.2, rough=.6))
    nc = st + fd * sr * .7 + up * sr * .3
    ns = P.nose_size
    parts.append(Part(lambda p: S.ellipsoid(p, V(*nc), V(sr * .4 * ns, sr * .28 * ns * ns, sr * .4 * ns)), _ccol(P.nose_col, col),
                      spec=.8, rough=.15))
    er = h * .2 * P.eye_size
    for sg in (-1, 1):
        ec = H + fd * h * .8 + side * h * .34 * sg + up * h * .2
        if P.eye_patch:
            parts.append(Part(_shell(torso, lambda p, ec=ec: S.sphere(p, V(*ec), er * 1.8)), _ccol(P.eye_patch, col),
                              spec=P.spec, rough=P.rough))
        parts += eyes(tuple(ec), er, tuple(fd), both=False, pupil=.66)
    # ears at the sides of the head (monkeys) or on top (kangaroo, meerkat)
    es = P.ear_size
    ecol = _ccol(P.ear_col, col)
    ear_parts = []
    for sg in (-1, 1):
        if P.ears == "round":
            c = H + side * h * .95 * sg + up * h * .15 - fd * h * .1
            ear_parts.append((lambda p, c=c: S.sphere(p, V(*c), h * .3 * es), c, h * .3 * es))
        elif P.ears == "long":
            b = H + side * h * .45 * sg + up * h * .75 - fd * h * .15
            tip = b + up * h * 1.1 * es + side * h * .25 * sg - fd * h * .25
            ear_parts.append((lambda p, b=b, tip=tip: rcone(p, b, tip, h * .2 * es, h * .08 * es), tip, h * .1))
        elif P.ears == "pointed":
            b = H + side * h * .5 * sg + up * h * .7 - fd * h * .1
            tip = b + up * h * .55 * es + side * h * .15 * sg
            ear_parts.append((lambda p, b=b, tip=tip: rcone(p, b, tip, h * .22 * es, h * .03), tip, h * .03))
        elif P.ears == "tufts":   # small tufts at the side (owl-monkey / marmoset style)
            c = H + side * h * .95 * sg + up * h * .3
            ear_parts.append((lambda p, c=c: S.ellipsoid(p, V(*c), V(h * .15, h * .3 * es, h * .15)), c, h * .3 * es))
    if ear_parts:
        fns = [e[0] for e in ear_parts]
        for e in ear_parts:
            bb.add(e[1], e[2])
        parts.append(Part(lambda p: np.minimum(fns[0](p), fns[1](p)), ecol, k=.02, spec=P.spec, rough=P.rough, tex=P.tex))
    if P.mane == "cape":   # baboon / gorilla silver back style shoulder cape
        parts.append(Part(lambda p: S.ellipsoid(p, V(*(sh - fd * g * .45 - up * g * .3)), V(g * 1.05, g * 1.0, g * 1.1)) * .8 + .02 * (S.fbm(p * 16, 2) - .5),
                          _ccol(P.mane_col, col), k=.03, spec=.08, rough=.9, tex="fur"))
    # tail
    if P.tail > 0:
        t0 = hip + np.array([-g * .8, -g * .3 if pose != "hop" else 0, 0])
        if P.tail_kind == "thick":
            e = t0 + np.array([-P.tail, 0, 0])
            e[1] = P.tail_r
            tail = lambda p: rcone(p, t0, e, g * .45, g * .1)
            bb.add(e, g * .1)
        else:
            d0 = _dir(200) if pose == "sit" else _dir(240)
            pts = _poly(t0, d0, P.tail, P.tail_curl, 4)
            for q in pts:
                q[1] = max(q[1], P.tail_r)
            rs = [P.tail_r * (1 - .1 * i) for i in range(len(pts))]
            if P.tail_kind == "bushy":
                rs = [P.tail * .1, P.tail * .17, P.tail * .17, P.tail * .14, P.tail * .08]
            tail = lambda p: chain(p, pts, rs)
            bb.pts(pts, rs)
        parts.append(Part(tail, _ccol(P.tail_col, col), k=.02, spec=P.spec, rough=P.rough, tex=P.tex,
                          pat=coat_pat if P.pat_tail else None))
        if P.tail_rings:
            fr = math.pi * 2 * 5 / max(P.tail, .05)
            parts.append(Part(_shell(tail, lambda p: (np.sin(S.length(p - t0) * fr) - .1) * .02, .004), _ccol(P.tail_rings, col),
                              spec=P.spec, rough=P.rough, tex=P.tex))
    if pose == "hop" and getattr(inst, "joey", False) and _joey_on():
        # night characters 3 (pouch): a joey's head and ears poke out of the pouch on the belly
        jc = hip + (sh - hip) * .5 + fd * g * .95 + up * g * .15
        jr = h * .58
        jcol = _light(col, .25) if isinstance(col, tuple) else col
        parts.append(Part(lambda p, c=jc, r=jr: S.smin(S.sphere(p, V(*c), r),
                                                     S.sphere(p, V(*(c + fd * r * .9 - up * r * .15)), r * .55), r * .3),
                          jcol, k=.02, spec=P.spec, rough=P.rough, tex=P.tex))
        for e_ in (-1, 1):
            ea = jc + up * jr * .7 + side * e_ * jr * .45
            eb = ea + up * jr * .9 - fd * jr * .2
            parts.append(Part(lambda p, a=ea, b=eb, r=jr * .22: rcone(p, a, b, r, r * .6), jcol, k=.01))
        bb.pts([jc], [jr * 1.4])
    hand_pt = near[2] if near is not None else hand * np.array([1, 1, -1])
    anchors = {"hand": hand_pt, "held": hand_pt, "seat": np.array([hip[0], max(hip[1] - g * .95, 0), 0]),
               "saddle": H + up * h, "head": H + up * h, "mouth": H + fd * h}
    if hang:
        return _hang(parts, bb, H[1] + h, legs_pts, P, anchors)
    hgt = max(bb.y1, 1e-3)
    sc = 1.0 / hgt
    cx = (bb.x0 + bb.x1) * .5
    parts, asp = _finish(parts, bb)
    return Model.of(parts, aspect=asp, height=1.0, anchors={k: tuple((np.asarray(v) - np.array([cx, 0, 0])) * sc) for k, v in anchors.items()}), asp


def _joey_on():
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("pouch", "1") != "0"


def _hang(parts, bb, ht, legs_pts, P, anchors):
    """a body hanging upside down by its feet from a branch: the body flipped about its middle and lifted, plus the
    branch it hangs from and the trunk that holds the branch up (the support is part of the picture)"""
    lift = ht * .75
    T = Rigid(t=(0, lift, 0)) @ about((0, ht * .5, 0), rot_axis("z", 180))
    for pt in parts:
        pt.fn = posed(pt.fn, T)
    feet = [T.pt(q) for q in legs_pts[-1:]]
    fy = max(f[1] for f in feet) + P.leg_r * 1.2
    fx = feet[0][0]
    br = max(.025, ht * .05)
    tx = fx - ht * .9
    wood = (112, 80, 52)
    parts.append(Part(lambda p: np.minimum(rcone(p, (tx, 0, .05), (tx, fy + ht * .25, .05), br * 2.2, br * 1.6),
                                           rcone(p, (tx, fy - br * .5, .05), (fx + ht * .35, fy, 0.0), br * 1.4, br * .8)),
                      wood, k=br, spec=.1, rough=.85, tex="bark"))
    parts.append(Part(lambda p: S.sphere(p, V(tx - ht * .1, fy + ht * .45, .05), ht * .42) * .9 + .02 * (S.noise3(p * 12) - .5),
                      (70, 140, 60), k=.02, spec=.05, rough=.9, tex="leaves"))
    anchors = {k: T.pt(v) for k, v in anchors.items()}
    return finish_posed(parts, ht, anchors, floor=0.0, max_h=1.7), None



@family("primate", aspect=lambda P: _prim(P, None, None)[1], **PDEF)
def f_primate(P, col, inst=None):
    return _prim(P, col, inst)[0]


def _primate_action(inst):
    return action_of(inst)


# ============================================================ bat
@family("bat", aspect=1.7, wing_col="dark", ear_size=1.0, face=None, belly=None)
def f_bat(P, col, inst=None):
    """front view: small furry body, big ears, wings spread with scalloped trailing edges (facing the camera)."""
    col = tuple(col) if col else (70, 55, 48)
    wcol = _ccol(P.wing_col, col)
    # wing outline (x, y) for the right wing; the left is mirrored through x
    wing = [(.06, .62), (.3, .82), (.55, .9), (.8, .78), (.85, .6), (.72, .48), (.62, .55), (.5, .38), (.38, .5),
            (.25, .32), (.13, .42), (.06, .4)]
    fingers = [((.3, .82), (.38, .5)), ((.3, .82), (.62, .55)), ((.55, .9), (.85, .6)), ((.3, .82), (.25, .32))]

    def wings(p):
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        return S.extrude2d(q, wing, .008) - .004

    def arms(p):
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        d = rcone(q, (.06, .6, 0), (.3, .82, 0), .025, .018)
        for a, b in fingers:
            d = np.minimum(d, rcone(q, (*a, 0), (*b, 0), .014, .007))
        return d

    def body(p):
        d = S.ellipsoid(p, V(0, .5, 0), V(.1, .18, .09))
        d = S.smin(d, S.sphere(p, V(0, .74, -.01), .1), .04)
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        d = S.smin(d, rcone(q, (.05, .36, 0), (.08, .2, 0), .03, .02), .03)
        return d

    es = P.ear_size

    def ears(p):
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        return rcone(q, (.06, .8, 0), (.12, .8 + .16 * es, .01), .05, .01)

    parts = [Part(body, col, spec=.1, rough=.85, tex="fur"),
             Part(wings, wcol, spec=.25, rough=.5),
             Part(arms, darker(wcol, .8), k=.01, spec=.2, rough=.5),
             Part(ears, col, k=.02, spec=.1, rough=.8, tex="fur"),
             Part(lambda p: S.sphere(p, V(0, .7, -.095), .025), (40, 30, 30), spec=.6, rough=.3)]
    if P.face:
        parts.append(Part(lambda p: S.ellipsoid(p, V(0, .72, -.06), V(.07, .06, .05)), _ccol(P.face, col), k=.02, rough=.7))
    for sg in (-1, 1):
        parts += eyes((sg * .04, .76, -.075), .022, (sg * .2, .1, -1), both=False, pupil=.7)
    return xform(parts, 1 / .98, (0, 0, 0))


# ============================================================ taxonomy
NAT = {"white": WHITE, "black": BLACK, "brown": (120, 80, 50), "grey": (140, 138, 135), "gray": (140, 138, 135),
       "golden": (212, 165, 85), "red": (190, 90, 45), "orange": (215, 120, 50), "yellow": (225, 190, 110),
       "blue": (120, 130, 150), "silver": (190, 190, 195)}

T = taxon
T("mammal.n.01", family="quadruped", animal=True, setting="field", height=.6, color=(150, 112, 78), natural_colors=NAT)
T("young_mammal.n.01", family="quadruped", animal=True, setting="field", natural_colors=NAT, color=(170, 130, 90), head=.19, leg_len=.24, body_len=.3, snout=.07, eye_size=1.25, height=.6)
T("placental.n.01", family="quadruped")
T("female_mammal.n.01", family="quadruped")

# ---- monotremes / marsupials
T("monotreme.n.01", height=.25, leg_len=.08, leg_r=.04, body_len=.32, girth=.13, neck_len=0, neck_ang=10, head=.11,
  snout=.12, snout_r=.4, ears="none", tail=.1, tail_kind="stub", color=(110, 85, 65))
T("platypus.n.01", nose="bill", nose_col=(55, 50, 50), snout=.06, tail_kind="paddle", tail=.24, color=(125, 85, 55), setting="water", height=.2)
T("echidna.n.01", "echidna.n.02", spikes=1.2, spike_col=(240, 228, 200), spike_pat=("bands", (40, 34, 30), 2.0), snout=.2, snout_r=.3, color=(70, 55, 45), nose="dot")
T("marsupial.n.01", height=.6, color=(140, 118, 95), ears="round", ear_size=.9, leg_len=.15, girth=.18, neck_len=.05,
  neck_ang=25, head=.16, snout=.08, belly="light", setting="field")
T("kangaroo.n.01", family="primate", pose="hop", torso=.36, girth=.16, head=.12, snout=.11, snout_r=.5, ears="long",
  ear_size=.85, arm_len=.2, arm_r=.03, leg_r=.06, foot=.1, tail=.6, tail_kind="thick", face_cam=0, belly="light",
  color=(185, 125, 80), height=1.6, setting="savanna")
T("wallaby.n.01", height=1.0, color=(150, 130, 115))
T("rat_kangaroo.n.01", height=.35, color=(140, 110, 80))
T("koala.n.01", family="primate", pose="sit", torso=.3, girth=.17, head=.19, snout=.02, ears="round", ear_size=1.5, tail=0,
  nose_size=1.8, muzzle="coat",
  ear_col="light", face=None, nose_col=(35, 32, 34), arm_len=.3, color=(150, 148, 150), belly="light", height=.7, setting="forest")
T("wombat.n.01", height=.45, leg_len=.1, body_len=.36, girth=.19, head=.17, snout=.05, snout_r=.7, ears="round",
  ear_size=.7, tail_kind="none", color=(130, 105, 80), nose_col=(45, 40, 40), belly=None)
T("opossum.n.02", "phalanger.n.01", height=.3, ears="round", ear_size=.8, snout=.13, snout_r=.42, tail=.4, tail_kind="thin",
  tail_curl=-35, tail_col=PINK, color=(150, 148, 150), mask=WHITE, ear_col=BLACK, sock=BLACK, sock_h=.6, nose_col=PINK)
T("dasyurid_marsupial.n.01", height=.35, snout=.1, ears="round", ear_size=.9, color=(80, 60, 50), tail=.3, tail_kind="thin")
T("tasmanian_devil.n.01", color=(35, 30, 30), bib=WHITE, ears="round", ear_size=1.0, inner_ear=(220, 120, 120), head=.18, snout=.07, snout_r=.7)
T("bandicoot.n.01", height=.3, snout=.15, snout_r=.4, ears="pointed", color=(140, 110, 80))

# ---- carnivores
T("carnivore.n.01", feet="paws", height=.6, color=(160, 120, 80))
T("feline.n.01", height=.5, leg_len=.27, body_len=.38, girth=.16, neck_len=.08, neck_ang=40, head=.15, snout=.05,
  snout_r=.6, ears="pointed", ear_size=.8, tail=.5, tail_kind="thin", tail_ang=10, tail_curl=30, tail_r=.03,
  muzzle="light", bib="light", nose_col=(200, 120, 120), color=(205, 155, 95))
T("cat.n.01", height=.3)
T("wildcat.n.03", color=(175, 145, 110), pat=("stripes", (80, 65, 50), 1.6), height=.4)
T("lynx.n.02", tail=.08, tail_kind="stub", ear_size=1.1, color=(195, 160, 120), pat=("spots", (110, 85, 60), 2.2), height=.6)
T("cougar.n.01", color=(190, 145, 95), height=.75, pat=None)
T("big_cat.n.01", height=1.0, head=.16, leg_len=.3, ear_size=.6, ears="round", girth=.17, color=(215, 165, 85))
T("tiger.n.02", "tiger_cat.n.01", color=(232, 130, 45), pat=("stripes", (30, 22, 18), 1.4), belly=WHITE, height=1.1)
T("lion.n.01", color=(210, 165, 95), mane="ruff", mane_col=(150, 90, 45), tail_kind="tufted", tail_r=.025, height=1.2,
  setting="savanna", belly="light")
T("leopard.n.02", color=(220, 175, 95), pat=("rosettes", (40, 30, 22), 1.6), belly="light", setting="savanna")
T("jaguar.n.01", color=(215, 165, 85), pat=("rosettes", (40, 30, 22), 1.3), setting="forest")
T("snow_leopard.n.01", color=(225, 222, 212), pat=("rosettes", (70, 70, 75), 1.4), tail_kind="bushy", tail=.5, setting="snow")
T("cheetah.n.01", color=(225, 185, 110), pat=("spots", (35, 28, 22), 2.0), leg_len=.36, girth=.14, head=.13, setting="savanna")
T("panther", color=(35, 32, 34), pat=None, muzzle=None, bib=None, eye_white=1)
T("ocelot.n.01", pat=("rosettes", (60, 45, 30), 2.2), height=.45)
T("canine.n.02", height=.7, leg_len=.3, body_len=.36, girth=.16, neck_len=.12, neck_ang=48, head=.15, snout=.13,
  snout_r=.5, ears="pointed", ear_size=.9, tail=.35, tail_kind="bushy", tail_ang=10, tail_curl=-10, color=(150, 120, 90),
  muzzle="light", belly="light")
T("dog.n.01", height=.6, color=(200, 145, 85), tail_kind="thin", tail_ang=45, tail_curl=20, ears="floppy", ear_col="dark",
  tail_r=.03, belly=None)
T("wolf.n.01", color=(135, 130, 125), height=.85, setting="forest", tail_ang=-10, tail_curl=-15, bib="light")
T("coyote.n.01", color=(165, 135, 100))
T("timber_wolf.n.01", "white_wolf.n.01", color=(200, 198, 195))
T("fox.n.01", color=(215, 105, 40), height=.4, head=.15, snout=.13, snout_r=.42, ear_size=1.15, tail=.45, tip_col=WHITE,
  bib=WHITE, sock=(45, 35, 30), sock_h=.55, setting="forest", leg_len=.24)
T("arctic_fox.n.01", color=WHITE, sock=None, setting="snow")
T("wild_dog.n.01", "dingo.n.01", "jackal.n.01", color=(195, 145, 90), ears="pointed", ear_size=1.0, tail_kind="bushy", height=.6)
T("african_hunting_dog.n.01", pat=("patches", (40, 32, 28), 1.4), color=(190, 150, 90), ear_size=1.3, ears="round")
T("hyena.n.01", color=(185, 160, 120), pat=("spots", (70, 55, 45), 1.6), slope=.08, ears="round", ear_size=.9, mane="crest",
  height=.85, setting="savanna", tail=.25)
T("terrier.n.01", ears="pointed", ear_size=.75, head=.16, snout=.09, height=.4, color=(225, 205, 170), bib=None)
T("hound.n.01", "beagle.n.01", ears="floppy", ear_size=1.2, color=(200, 150, 90), pat=("patches", (60, 45, 35), 1.0))
T("beagle.n.01", bib=WHITE, muzzle=WHITE, height=.4)
T("dachshund.n.01", leg_len=.12, body_len=.42, height=.3, color=(150, 80, 40), ear_size=1.2)
T("dalmatian.n.02", color=WHITE, pat=("spots", (25, 22, 22), 2.4), ears="floppy", ear_col=(40, 35, 35), muzzle=None)
T("poodle.n.01", fluffy=1.0, color=(240, 238, 230), ears="floppy", ear_size=1.2, tail_kind="tufted", height=.5, muzzle=None)
T("bulldog.n.01", "pug.n.01", snout=.04, snout_r=.85, head=.18, leg_len=.18, girth=.18, ears="round", ear_size=.6,
  tail_kind="stub", muzzle=(55, 45, 40), height=.4)
T("toy_dog.n.01", height=.25, head=.18, leg_len=.22, ear_size=1.2)
T("chihuahua.n.03", ears="pointed", ear_size=1.6, snout=.05, color=(215, 180, 130))
T("eskimo_dog.n.01", "malamute.n.01", "siberian_husky.n.01", ears="pointed", ear_col="coat", color=(120, 120, 125), belly=WHITE,
  mask=WHITE, muzzle=WHITE, tail_kind="bushy", tail_ang=60, tail_curl=60, setting="snow")
T("collie.n.01", "shetland_sheepdog.n.01", color=(190, 120, 60), bib=WHITE, muzzle=WHITE, snout=.16, snout_r=.4, ear_size=.7)
T("german_shepherd.n.01", ears="pointed", ear_size=1.1, color=(185, 130, 70), back_stripe=(40, 32, 28), muzzle=(50, 40, 35))
T("retriever.n.01", "golden_retriever.n.01", color=(220, 170, 95), ear_col="coat")
T("labrador_retriever.n.01", color=(225, 190, 130))
T("bear.n.01", height=1.2, color=(110, 72, 45), leg_len=.22, leg_r=.08, body_len=.42, girth=.22, neck_len=.06, neck_ang=25,
  head=.17, snout=.1, snout_r=.6, ears="round", ear_size=.7, tail=.0, tail_kind="stub", muzzle="light", hump=.6, hump_x=.25,
  setting="forest", inner_ear=None)
T("ice_bear.n.01", color=(242, 238, 225), muzzle=None, hump=.3, setting="snow", neck_len=.12)
T("american_black_bear.n.01", "asiatic_black_bear.n.01", color=(40, 36, 36), muzzle=(160, 125, 90))
T("procyonid.n.01", height=.35, leg_len=.16, body_len=.32, girth=.15, head=.15, snout=.08, snout_r=.5, ears="round",
  ear_size=.8, tail=.4, tail_kind="bushy", tail_ang=15, color=(130, 125, 120), setting="forest")
T("raccoon.n.02", eye_patch=(35, 32, 32), mask=WHITE, muzzle=WHITE, pat_tail=0, color=(135, 130, 125), tail_rings=(45, 40, 38))
T("giant_panda.n.01", color=WHITE, eye_patch=BLACK, ear_col=BLACK, sock=BLACK, sock_h=1.4, tail_kind="stub", tail=0, height=.9,
  body_len=.4, girth=.21, leg_r=.075, head=.19, snout=.06, snout_r=.65, ear_size=.75, muzzle=None, inner_ear=None, setting="forest")
T("lesser_panda.n.01", color=(200, 85, 40), mask=WHITE, ear_col=WHITE, sock=(45, 30, 25), sock_h=1.2, belly=(50, 35, 30),
  pat=None, tail=.45, height=.45)
T("kinkajou.n.01", color=(190, 130, 70), tail_kind="thin", tail_r=.04, tail=.5, tail_curl=-40)
T("numbat.n.01", color=(170, 85, 50), pat=("stripes", WHITE, 1.2), tail_kind="bushy", snout=.12, snout_r=.45, ears="pointed")
T("coati.n.01", snout=.15, snout_r=.35, tail_ang=70, tail_curl=10)
T("musteline_mammal.n.01", height=.25, leg_len=.08, body_len=.42, girth=.11, neck_len=.1, neck_ang=35, head=.12, snout=.07,
  snout_r=.55, ears="round", ear_size=.6, tail=.3, tail_kind="bushy", tail_ang=10, tail_curl=-10, color=(120, 80, 50),
  bib="light", setting="forest")
T("otter.n.02", color=(100, 70, 45), tail_kind="thick", tail=.35, muzzle="light", setting="water", height=.3)
T("badger.n.02", body_len=.4, girth=.15, leg_len=.08, color=(150, 148, 145), mask=WHITE, eye_patch=BLACK,
  sock=BLACK, sock_h=1.5, tail_kind="stub", head=.14, snout=.1, height=.3)
T("skunk.n.04", color=BLACK, back_stripe=WHITE, mask=WHITE, tail=.45, tail_ang=70, tail_curl=-30, tail_col=BLACK, height=.3, bib=None)
T("weasel.n.02", "ermine.n.02", "stoat.n.01", color=(160, 105, 55), bib=WHITE, belly=WHITE)
T("ermine.n.02", color=WHITE, tip_col=BLACK)
T("wolverine.n.03", "glutton.n.02", color=(75, 55, 40), leg_len=.14, girth=.15, back_stripe=None, belly=None, height=.4)
T("viverrine.n.01", height=.3, leg_len=.15, body_len=.38, girth=.12, snout=.12, snout_r=.45, ears="round", ear_size=.7,
  tail=.5, tail_kind="thin", tail_r=.03, color=(150, 135, 110), pat=("spots", (60, 50, 40), 1.8), setting="forest")
T("mongoose.n.01", pat=None, color=(150, 130, 100), tail_kind="bushy")
T("meerkat.n.01", family="primate", pose="stand", torso=.3, girth=.09, head=.1, snout=.06, snout_r=.5, ears="round",
  ear_size=.6, arm_len=.2, arm_r=.025, leg_r=.035, foot=.05, tail=.35, tail_kind="thin", tail_curl=10, face_cam=1,
  eye_patch=(60, 45, 35), color=(200, 170, 130), belly="light", height=.35, setting="desert", pat=None)

# ---- ungulates
T("ungulate.n.01", feet="hooves", height=1.4, leg_len=.42, leg_r=.04, body_len=.4, girth=.17, neck_len=.2, neck_ang=58,
  head=.13, snout=.12, snout_r=.6, snout_drop=35, ears="pointed", ear_size=.75, tail=.25, tail_kind="tufted", tail_ang=-60,
  tail_curl=-10, tail_r=.018, color=(150, 105, 65), spec=.18, rough=.65, inner_ear=PINK, muzzle="dark", nose="none")
T("equine.n.01", neck_len=.24, neck_ang=62, head=.13, snout=.16, snout_r=.55, snout_drop=60, mane="neck", tail_kind="hair",
  tail=.4, tail_r=.03, ear_size=.65, height=1.7, muzzle="dark", color=(140, 85, 45))
T("horse.n.01", color=(140, 85, 45), mask=WHITE)
T("pony.n.01", "pony.n.05", height=1.2, leg_len=.32, head=.15)
T("zebra.n.01", color=WHITE, pat=("stripes", (25, 22, 22), 1.9), mane_col=(30, 28, 28), tail_kind="tufted", muzzle=(40, 36, 36),
  setting="savanna", height=1.5)
T("ass.n.03", "domestic_ass.n.01", color=(135, 125, 120), ear_size=1.6, ears="long", muzzle=WHITE, belly="light", mane="crest",
  tail_kind="tufted", height=1.3)
T("mule.n.01", color=(115, 85, 60), ears="long", ear_size=1.3)
T("odd-toed_ungulate.n.01", color=(130, 125, 120))
T("rhinoceros.n.01", color=(140, 138, 136), horns="nose", horn_col=(175, 165, 150), leg_len=.24, leg_r=.07, body_len=.48,
  girth=.24, neck_len=.05, neck_ang=10, head=.17, snout=.14, snout_r=.65, snout_drop=25, ears="pointed", ear_size=.8,
  tail=.18, tail_kind="tufted", spec=.15, rough=.75, tex="stone", feet="pads", height=1.7, setting="savanna", muzzle=None)
T("tapir.n.01", color=(55, 50, 52), leg_len=.24, girth=.2, neck_len=.05, neck_ang=10, head=.15, snout=.14, snout_r=.45,
  snout_drop=30, ears="round", ear_size=.7, tail_kind="stub", feet="paws", height=1.0, setting="forest", muzzle=None,
  back_stripe=None, belly=None)
T("even-toed_ungulate.n.01", color=(160, 120, 80))
T("swine.n.01", "hog.n.03", height=.8, leg_len=.14, leg_r=.04, body_len=.42, girth=.21, neck_len=0, neck_ang=10, head=.17,
  snout=.1, snout_r=.5, snout_drop=5, nose="disc", nose_col=(225, 140, 140), ears="pointed", ear_size=.9, ear_col="coat",
  tail=.12, tail_kind="thin", tail_ang=40, tail_curl=150, tail_r=.015, color=(240, 175, 170), muzzle=None, spec=.3, rough=.45,
  tex=None, setting="farm", inner_ear=None)
T("wild_boar.n.01", "boar.n.02", color=(95, 75, 60), tusks=.9, mane="crest", tex="fur", nose_col=(70, 55, 50), spec=.1, rough=.8, setting="forest")
T("warthog.n.01", color=(120, 105, 95), tusks=1.4, mane="crest", head=.19, tex="fur", nose_col=(70, 55, 50), setting="savanna")
T("peccary.n.01", color=(80, 70, 65), tex="fur", nose_col=(60, 50, 50), mask=None)
T("hippopotamus.n.01", color=(130, 115, 125), leg_len=.12, leg_r=.08, body_len=.5, girth=.25, neck_len=0, neck_ang=10,
  head=.2, snout=.12, snout_r=.85, snout_drop=0, ears="round", ear_size=.4, eye_up=.9, eye_size=.8, tail=.1, tail_kind="thin", feet="pads",
  muzzle=(205, 160, 160), nose="dot", nose_col=(80, 60, 65), belly=(200, 150, 150), spec=.45, rough=.3, tex=None,
  height=1.5, setting="water")
T("ruminant.n.01", color=(165, 125, 85))
T("deer.n.01", color=(170, 115, 65), horns="antlers", horn_col=(200, 175, 140), horn_len=1.0, tail_kind="stub",
  tip_col=WHITE, belly="light", muzzle="dark", height=1.6, setting="forest", neck_len=.2, head=.13, snout=.12, snout_drop=30,
  ear_size=1.1, pat=None, eye_size=1.15)
T("fawn.n.02", "doe.n.02", horns="none", pat=("spots", WHITE, 2.2))
T("doe.n.02", pat=None)
T("elk.n.01", horns="palmate", horn_len=1.5, color=(95, 70, 50), girth=.2, hump=.4, hump_x=.3, height=2.4, snout=.18,
  snout_r=.6, beard=.5, belly=None)
T("caribou.n.01", horn_len=1.3, color=(150, 135, 120), bib=WHITE, setting="snow")
T("wapiti.n.01", horn_len=1.4, color=(160, 115, 70), height=2.2)
T("chevrotain.n.01", horns="none", height=.4)
T("giraffe.n.01", color=(245, 225, 180), pat=("patches", (190, 110, 45), 1.6), horns="ossicones", horn_col=(140, 100, 60),
  neck_len=.7, neck_ang=72, neck_r=.45, leg_len=.55, slope=.12, mane="crest", mane_col=(150, 95, 50), height=5.0, setting="savanna")
T("okapi.n.01", color=(75, 45, 40), pat=None, sock=WHITE, sock_h=.7, neck_len=.25, neck_ang=58, leg_len=.42, slope=.05,
  mane=None, horns="none", ears="round", ear_size=1.0, height=1.7, setting="forest")
T("camel.n.01", color=(200, 160, 105), hump=1.35, humps=2, body_len=.38, girth=.15, neck_len=.3, neck_ang=40, neck_r=.4, head=.12, snout=.13,
  snout_drop=10, leg_len=.48, ears="round", ear_size=.45, muzzle="coat", tail_kind="tufted", tail=.25, feet="paws",
  height=2.0, setting="desert", inner_ear=None)
T("arabian_camel.n.01", humps=1, hump=1.5)
T("llama.n.01", color=(225, 215, 195), hump=0, neck_len=.38, neck_ang=78, neck_r=.4, head=.13, snout=.1, snout_drop=10,
  ears="pointed", ear_size=1.2, fluffy=.8, tail_kind="stub", feet="paws", leg_len=.42, height=1.8, setting="field", muzzle=None)
T("alpaca.n.03", color=(235, 225, 205), fluffy=1.2, height=1.5)
T("guanaco.n.01", "vicuna.n.03", color=(185, 130, 80), belly=WHITE, fluffy=.3)
T("bovid.n.01", horns="straight", horn_col=(70, 60, 52), tail_kind="tufted", color=(170, 130, 85))
T("bovine.n.01", "cattle.n.01", "ox.n.02", horns="curved", horn_col=(230, 220, 195), leg_len=.32, body_len=.46, girth=.21,
  neck_len=.12, neck_ang=30, neck_r=.75, head=.16, snout=.08, snout_r=.75, snout_drop=40, ears="side", ear_size=1.0,
  muzzle=(230, 165, 165), nose="none", height=1.5, tail=.4, tail_ang=-75, color=(120, 80, 50), setting="farm")
T("cattle.n.01", color=WHITE, pat=("spots", (35, 32, 32), .6))
T("hereford.n.01", pat=None, color=(150, 70, 40), mask=WHITE, bib=WHITE, muzzle=(230, 170, 160))
T("bison.n.01", "american_bison.n.01", color=(85, 60, 40), hump=1.0, hump_x=.45, mane="ruff", mane_col=(60, 42, 30),
  horns="curved", horn_len=.6, horn_col=(40, 35, 32), beard=1.0, head=.17, muzzle=(50, 40, 35), setting="field", height=1.8)
T("yak.n.02", color=(55, 45, 40), fluffy=1.2, horns="curved", horn_len=1.2, hump=.4, hump_x=.3, muzzle=None, setting="snow")
T("water_buffalo.n.01", "old_world_buffalo.n.01", color=(65, 60, 60), horns="curved", horn_len=1.6, horn_col=(90, 80, 70),
  muzzle=(70, 64, 64), setting="water")
T("cape_buffalo.n.01", horn_len=1.3)
T("musk_ox.n.01", color=(60, 45, 35), fluffy=1.5, horns="curved", horn_len=.8, setting="snow")
T("goat.n.01", "goat_antelope.n.01", color=(240, 236, 226), horns="straight", horn_len=.8, horn_col=(150, 135, 115), beard=1.0,
  mane_col="coat", ears="side", ear_size=.9, tail_kind="stub", tail=.1, leg_len=.3, height=.8, muzzle=None, setting="farm")
T("wild_goat.n.01", "ibex.n.01", color=(150, 120, 90), horns="ram", horn_len=1.3, setting="mountains", beard=.6)
T("ibex.n.01", horns="straight", horn_len=1.9, horn_col=(110, 95, 75))
T("mountain_goat.n.01", color=WHITE, horn_col=(35, 32, 30), fluffy=.6, setting="mountains")
T("sheep.n.01", "wild_sheep.n.01", color=(240, 236, 226), fluffy=1.6, horns="none", ears="side", head=.14, muzzle=(55, 50, 50),
  leg_len=.26, tail_kind="stub", height=.9, setting="farm")
T("wild_sheep.n.01", "ram.n.05", horns="ram", horn_col=(200, 180, 140), fluffy=.4, color=(160, 125, 90), setting="mountains")
T("ram.n.05", fluffy=1.4, color=(240, 236, 226))
T("antelope.n.01", color=(195, 140, 80), horns="straight", horn_len=1.5, horn_col=(50, 42, 38), belly=WHITE, leg_len=.42,
  body_len=.36, girth=.15, tail_kind="thin", tail=.12, height=1.3, setting="savanna", mask=None, eye_size=1.15)
T("gazelle.n.01", horn_len=1.4, color=(200, 145, 85), height=1.0)
T("impala.n.01", horns="ram", horn_len=1.5)
T("oryx.n.01", color=(220, 205, 180), horns="straight", horn_len=2.6, horn_col=(40, 35, 32), mask=(35, 32, 30), height=1.6)
T("gnu.n.01", color=(105, 100, 100), horns="curved", horn_len=1.4, horn_col=(40, 35, 32), mane="crest", mane_col=BLACK,
  beard=1.0, slope=.07, height=1.5)
T("eland.n.01", horns="straight", horn_len=1.2, color=(190, 150, 105), hump=.3, hump_x=.4, beard=.5)
T("longhorn.n.01", horn_len=2.6, color=(175, 105, 60), pat=("spots", WHITE, .7))
T("zebu.n.01", "brahman.n.04", hump=.9, hump_x=.55, color=(200, 195, 185), ears="floppy", ear_size=1.2, mane=None)
T("kudu.n.01", horns="ram", horn_len=1.8, color=(150, 125, 100), pat=("bands", WHITE, .8))

# ---- elephants
T("proboscidean.n.01", "pachyderm.n.01", color=(145, 142, 148), leg_len=.3, leg_r=.085, body_len=.48, girth=.27, neck_len=0,
  neck_ang=20, head=.22, snout=.06, snout_r=.55, snout_drop=45, trunk=.55, tusks=1.1, ears="fan", ear_size=1.1,
  tail=.3, tail_kind="tufted", tail_ang=-70, feet="pads", nose="none", spec=.15, rough=.75, tex="stone", height=3.2,
  setting="savanna", muzzle=None, inner_ear=None)
T("mammoth.n.01", color=(120, 80, 50), fluffy=1.2, tusks=2.0, tex="fur", hump=.6, hump_x=.35, setting="snow", ear_size=.6)
T("hyrax.n.01", height=.3, leg_len=.08, body_len=.3, girth=.15, neck_len=0, head=.15, snout=.05, ears="round", ear_size=.5,
  tail_kind="none", color=(130, 110, 90))

# ---- rodents, lagomorphs, insectivores
T("rodent.n.01", height=.12, leg_len=.08, leg_r=.03, body_len=.32, girth=.17, neck_len=0, neck_ang=25, head=.17, snout=.07,
  snout_r=.55, snout_drop=10, ears="round", ear_size=1.0, tail=.45, tail_kind="thin", tail_r=.018, tail_ang=0, tail_curl=-15,
  tail_col=PINK, nose_col=PINK, color=(150, 140, 130), belly="light", setting="field")
T("mouse.n.01", ear_size=1.4, height=.08, color=(165, 160, 155))
T("rat.n.01", body_len=.36, ear_size=.95, snout=.1, snout_r=.45, color=(125, 115, 105), height=.15)
T("hamster.n.01", tail_kind="none", ear_size=.7, girth=.2, head=.19, snout=.03, color=(220, 160, 90), belly=WHITE, height=.1)
T("guinea_pig.n.02", "cavy.n.01", tail_kind="none", ear_size=.65, girth=.19, snout=.04, color=(200, 140, 80),
  pat=("patches", WHITE, 1.0), height=.15)
T("capybara.n.01", tail_kind="none", ear_size=.45, girth=.2, body_len=.42, head=.17, snout=.12, snout_r=.75, leg_len=.14,
  color=(150, 105, 70), belly=None, height=.6, setting="water")
T("squirrel.n.01", color=(190, 100, 45), tail=.5, tail_kind="bushy", tail_ang=75, tail_curl=-40, tail_col="coat",
  ears="pointed", ear_size=.8, leg_len=.1, belly=WHITE, height=.25, setting="forest", nose_col=(50, 40, 40), inner_ear=None)
T("chipmunk.n.01", color=(185, 120, 70), back_stripe=(60, 40, 30), mask=WHITE, tail=.35)
T("ground_squirrel.n.02", "marmot.n.01", "prairie_dog.n.01", tail=.18, tail_ang=10, tail_curl=0, color=(175, 140, 100))
T("marmot.n.01", "woodchuck.n.01", girth=.2, height=.35, color=(130, 100, 70))
T("beaver.n.07", tail_kind="paddle", tail=.3, tail_col=(60, 50, 45), color=(120, 80, 50), ears="round", ear_size=.4,
  girth=.2, body_len=.38, head=.17, snout=.05, height=.4, setting="water", nose_col=(40, 32, 30), tusks=0)
T("porcupine.n.01", spikes=1.5, spike_col=(75, 65, 58), spike_pat=("bands", (235, 225, 205), 2.5), color=(70, 58, 50), tail_kind="stub", ear_size=.5, height=.4, nose_col=BLACK)
T("gerbil.n.01", "jerboa.n.01", color=(215, 175, 120), ear_size=1.1, tail=.5, tail_col="coat", setting="desert")
T("lemming.n.01", "vole.n.01", tail=.08, ear_size=.6, color=(140, 105, 70))
T("chinchilla.n.03", color=(175, 175, 180), ear_size=1.4, tail_kind="bushy", tail=.25, height=.2)
T("lagomorph.n.01", color=(160, 135, 105), height=.3, leg_len=.07, leg_r=.035, body_len=.3, girth=.17, neck_len=0,
  neck_ang=40, head=.15, snout=.06, snout_r=.6, ears="long", ear_size=1.0, tail_kind="stub", tip_col=WHITE, tail_col=WHITE,
  belly=WHITE, nose_col=PINK, thigh=1.35, setting="field")
T("rabbit.n.01", color=(205, 190, 175))
T("hare.n.01", ear_size=1.25, leg_len=.12, color=(165, 130, 95))
T("pika.n.01", ears="round", ear_size=.8, height=.15)
T("insectivore.n.01", height=.1, leg_len=.05, leg_r=.03, body_len=.3, girth=.15, neck_len=0, head=.13, snout=.12,
  snout_r=.4, snout_drop=5, ears="none", tail=.15, tail_kind="thin", tail_r=.015, color=(110, 95, 85), nose_col=PINK, tail_col=PINK)
T("hedgehog.n.02", spikes=1.0, spike_col=(120, 95, 75), spike_pat=("bands", (225, 210, 185), 3.0), color=(210, 185, 160), height=.15, nose_col=BLACK, tail_kind="none",
  ears="round", ear_size=.5)
T("mole.n.06", color=(45, 42, 45), snout=.1, nose_col=PINK, ears="none", eye_size=.5, height=.1)
T("shrew.n.02", ears="round", ear_size=.5, color=(110, 100, 95))
T("tree_shrew.n.01", tail_kind="bushy", tail=.4, color=(130, 100, 70))

# ---- edentates, pangolin, aardvark
T("edentate.n.01", height=.5, color=(150, 120, 95))
T("armadillo.n.01", armor=1.0, armor_col=(175, 150, 130), color=(195, 165, 145), leg_len=.08, body_len=.34, girth=.15,
  neck_len=0, head=.11, snout=.12, snout_r=.45, ears="pointed", ear_size=.8, tail=.3, tail_kind="thin", tail_r=.025,
  tail_col=(175, 150, 130), height=.3, setting="desert")
T("anteater.n.02", color=(120, 100, 80), snout=.38, snout_r=.25, snout_drop=25, head=.11, ears="round", ear_size=.4,
  tail=.45, tail_kind="bushy", tail_ang=10, tail_curl=-25, back_stripe=None, bib=(40, 34, 30), height=1.0, leg_len=.25)
T("sloth.n.02", family="primate", pose="sit", torso=.32, girth=.17, head=.15, snout=.02, ears="none", face=(225, 210, 185),
  eye_patch=(70, 50, 40), arm_len=.42, arm_r=.04, color=(150, 130, 105), height=.6, setting="forest")
T("pangolin.n.01", pat=("scales", (0, 0, 0), 1.0), color=(150, 110, 75), armor=.6, armor_col=(150, 110, 75), leg_len=.07,
  body_len=.36, head=.1, snout=.1, snout_r=.4, ears="none", tail=.45, tail_kind="thick", height=.4)
T("aardvark.n.01", color=(170, 140, 120), snout=.22, snout_r=.4, ears="long", ear_size=.8, leg_len=.2, tail=.35,
  tail_kind="thin", tail_r=.04, nose_col=PINK, height=.7, setting="savanna")

# ---- primates
T("primate.n.02", family="primate", pose="sit", color=(120, 85, 60), face=(230, 190, 160), height=.6, setting="forest")
T("monkey.n.01", tail=.55, tail_kind="thin", tail_curl=45, arm_len=.32, ears="round", ear_size=.85, height=.55,
  color=(140, 95, 55), face=(235, 195, 160))
T("new_world_monkey.n.01", tail=.7)
T("capuchin.n.02", color=(70, 50, 40), face=(240, 215, 185), belly=(230, 205, 170))
T("marmoset.n.01", "tamarin.n.01", ears="tufts", ear_col=WHITE, color=(130, 125, 120), face=(60, 50, 45), pat=("bands", (60, 55, 50), .9),
  height=.25)
T("baboon.n.01", snout=.14, snout_r=.55, face=(80, 70, 70), color=(150, 120, 85), tail=.3, mane="cape", mane_col="light", height=.8,
  setting="savanna")
T("mandrill.n.01", face=(80, 120, 190), muzzle=(80, 120, 190), nose_col=(210, 40, 40), color=(95, 85, 60), mane="cape", mane_col="coat")
T("macaque.n.01", "rhesus.n.01", face=(235, 165, 150), color=(170, 140, 100), tail=.2)
T("ape.n.01", "anthropoid_ape.n.01", tail=0.0, arm_len=.45, arm_r=.055, color=(60, 45, 35), face=(120, 95, 80), ear_size=.6, height=1.3)
T("great_ape.n.01", height=1.5)
T("gorilla.n.01", color=(40, 38, 40), face=(35, 33, 35), girth=.2, head=.15, mane="cape", mane_col=(150, 150, 155), height=1.6,
  arm_r=.07, setting="forest")
T("chimpanzee.n.01", color=(45, 35, 30), face=(215, 175, 140), ear_size=1.0, height=1.2)
T("orangutan.n.01", color=(190, 90, 40), face=(120, 90, 70), ear_size=.4, arm_len=.5, height=1.3)
T("lesser_ape.n.01", "gibbon.n.02", color=(140, 120, 100), face=(95, 75, 65), arm_len=.5, arm_r=.035, girth=.12, height=.8)
T("lemur.n.01", snout=.08, snout_r=.45, ears="pointed", ear_size=.7, face=WHITE, eye_patch=(40, 35, 35), color=(145, 140, 140),
  tail=.75, tail_kind="bushy", tail_col=WHITE, tail_rings=(35, 32, 32), height=.5)
T("tarsier.n.01", eye_size=1.6, ears="round", ear_size=1.1, tail=.5, color=(165, 130, 95), height=.15, face=None)
T("slender_loris.n.01", "slow_loris.n.01", eye_size=1.5, eye_patch=(80, 55, 40), face=None, tail=0, height=.3)
T("hominid.n.01", pose="stand", tail=0, arm_len=.45, face=(220, 180, 150), color=(110, 80, 60), height=1.6)

# ---- bats
T("bat.n.01", family="bat", color=(80, 62, 50), height=.3, flying=True, setting="sky", animal=True)
T("fruit_bat.n.01", color=(150, 95, 50), face=(150, 95, 50), wing_col=(70, 50, 40), ear_size=.7)
T("vampire_bat.n.01", color=(70, 60, 55))
T("flying_lemur.n.01", family="bat", color=(120, 100, 80))

# ---- dev / common words that WordNet maps oddly
T("bronco.n.01", color=(120, 75, 45))
T("saddle_horse.n.01", color=(110, 70, 40))
T("sable.n.05", "marten.n.01", color=(90, 60, 40), bib=(220, 160, 90))


# ---- words WordNet lacks: a word-level taxon gets no inheritance, so merge its ancestors' entries explicitly
def _word(name, *bases, **kw):
    from . import TAXA
    d = {}
    for b in ("mammal.n.01",) + bases:
        d.update(TAXA.get(b, {}))
    d.update(kw)
    T(name, **d)


_word("sun bear", "carnivore.n.01", "bear.n.01", color=(40, 36, 36), muzzle=(200, 160, 100), bib=(220, 170, 90), height=1.0)
_word("loris", "primate.n.02", "slow_loris.n.01", height=.3)
_word("japanese macaque", "primate.n.02", "monkey.n.01", "macaque.n.01", color=(175, 160, 140), setting="snow")
_word("quokka", "marsupial.n.01", "wallaby.n.01", family="quadruped", height=.45, color=(150, 120, 90),
      ears="round", ear_size=.8, tail=.3, tail_kind="thin", tail_r=.03, leg_len=.1, snout=.06)

# words whose first WordNet sense is another animal or an artefact: the word-level entry is merged last
_word("anteater", "edentate.n.01", "anteater.n.02", family="quadruped")
_word("hedgehog", "insectivore.n.01", "hedgehog.n.02", family="quadruped", setting="field")
_word("wildcat", "carnivore.n.01", "feline.n.01", "cat.n.01", "wildcat.n.03", family="quadruped", root=False)
_word("quoll", "marsupial.n.01", "dasyurid_marsupial.n.01", color=(120, 85, 55), pat=("spots", WHITE, 2.2), tail=.35,
      ears="round", ear_size=.9, height=.35)
