"""figure.hairlayout: the hair LAYOUT as data, shared by every style (wave 18, kit lane; C5, A6, R1-R3, P-R4, X4).

    from pydraw.figure.hairlayout import build as build_hair
    hl = build_hair(layout, style="anime")       # layout = figure.layout.build(...)
    hl.cap, hl.back, hl.locks, hl.guides, hl.troughs, hl.crests, hl.silhouette()

Every style draws the SAME layout its own way (WAVE18 step 6): anime ribbons with a dark half + zigzag highlight,
ink flow-field streamlines with a value field, painted value masses + lit-side strokes, pixel 2-3 locks with seams.

Built the artist's way (HAIR H2-1..H2-26 = docs/research17/units/hair2.md): volume first (a shell lifted off the skull,
H2-3: crown 0.04-0.20 H by style, temples 0.02-0.04), a root spot / parting the locks radiate from (H2-4), masses ->
clumps (H2-2), the silhouette made of lock tips (H2-5, C5), bangs / side locks / back hair as separate sections
(H2-10), ponytail tied slightly to one side (H2-15), bun partly hidden behind the head (H2-16), curly hair an
irregular cloud of lobes, never a circle (H2-23).

Fields (2D pixel arrays, image y down):
  style ('short','long','bob','ponytail','curly','bun','buzz','bald'), fringe ('none','full','side','spiky')
  cap        closed outline of the hair over the skull (outer silhouette over the top + the hairline across the
             forehead); None when bald
  back       closed outline of the hair BEHIND the head / neck / shoulders (draw before the face and torso), or None
  hairline   open curve where hair meets the forehead skin (temple R -> centre -> temple L)
  parting    dict(root (2D), line (open curve hairline -> crown), side (-1 left, 0 centre, +1 right in image))
  crown      2D point of the whorl
  locks      list of Lock (root -> tip spines with widths) in draw order; lock.group in
             'back' (behind the head), 'side' (beside the face, in front), 'bang' (over the forehead), 'top' (on the
             cap), 'tail' (ponytail), 'bun'
  tips       2D points where the silhouette breaks (lock tips)
  guides     open curves for an ink flow field (R1): the lock spines + radiating cap arcs
  troughs    [(curve, amp, sigma_px)] darkness ridges (seams between locks, the turning side, under bangs, the nape)
  crests     [(curve, amp, sigma_px)] the highlight band (A6 ~0.33 H from the crown; H2-7 a band following the skull)
  highlight  open curve of the highlight band (same as crests[0][0])
  tie        2D point (ponytail) or None;  bun  dict(c, rx, ry, outline) or None
  lift       hair lift at the crown (H units);  light_side copied from the layout
Lock: spine (Nx2), w0 (root width px), w1 (tip width px), tip ('point','round','flat'), group, side (-1/+1 image side
  of the parting), dark (fraction of the length after which the lock is dark on one side, A6 ~0.35), z (draw order),
  .outline() -> (closed polygon, sharp idx) via kit.ribbon
"""
import math
import numpy as np
from . import canon as C
from .kit import ribbon, resample, crv, offset

F32 = np.float32


class Lock:
    def __init__(self, spine, w0, w1=0.0, tip="point", group="top", side=0, dark=0.35, z=0.0, bulge=0.0):
        self.spine = np.asarray(spine, F32)
        self.w0, self.w1, self.tip, self.group, self.side = float(w0), float(w1), tip, group, side
        self.dark, self.z, self.bulge = float(dark), float(z), float(bulge)

    def outline(self):
        return ribbon(self.spine, self.w0, self.w1, self.tip, bulge=self.bulge)

    def poly(self, n=6):
        """the smooth closed outline (Catmull-Rom with sharp tips) as one polygon"""
        P, sh = self.outline()
        return crv(P, closed=True, n=n, sharp=sh)

    def __repr__(self):
        return "Lock(%s, %d pts, w %.1f->%.1f, %s)" % (self.group, len(self.spine), self.w0, self.w1, self.tip)


class HairLayout:
    def silhouette(self):
        """polygons whose union is the whole hair silhouette (for masks)"""
        out = []
        if self.cap is not None:
            out.append(self.cap)
        if self.back is not None:
            out.append(self.back)
        if self.bun is not None:
            out.append(self.bun["outline"])
        out += [lk.poly() for lk in self.locks]
        return out

    def __repr__(self):
        return "HairLayout(%s, fringe=%s, %d locks, lift %.2f)" % (self.style, self.fringe, len(self.locks), self.lift)


def _shell_pt(L, theta, phi, lift):
    """a 3D point on the hair shell (the cranium ellipsoid grown by lift; more on top than at the temples, H2-3)"""
    c, r = L.cranium_c, L.cranium_r
    tl = C.HAIR_TEMPLE[0] + 0.5 * (C.HAIR_TEMPLE[1] - C.HAIR_TEMPLE[0])
    lf = tl + (lift - tl) * max(0.0, math.sin(phi)) ** 1.5 if lift > tl else lift
    d = np.array([math.cos(phi) * math.sin(theta), math.sin(phi), math.cos(phi) * math.cos(theta)], F32)
    p = c + d * (r + lf)
    p[1] = float(L.Y(np.array([p[1]], F32))[0])
    return p


def _phi_at(L, theta, y_canon):
    """phi on the bare cranium where (canon) height = y_canon, for a given theta"""
    ph = np.linspace(-0.9, 1.5, 200)
    ys = np.array([L.skull(theta, p)[1] for p in ph])
    return float(np.interp(y_canon, ys, ph))


def _pick_fringe(style, hs, r, sex, age):
    if hs in ("bald", "buzz"):
        return "none"
    if style == "anime":
        return "full" if r.random() < .8 else "side"
    if hs == "short":
        return ["none", "side", "spiky"][int(r.integers(0, 3))] if sex > .5 else ["side", "full", "none"][int(r.integers(0, 3))]
    if hs in ("ponytail", "bun"):
        return ["none", "side", "full"][int(r.integers(0, 3))]
    if hs == "curly":
        return "none" if r.random() < .6 else "full"
    return ["none", "side", "full", "side"][int(r.integers(0, 4))]


def build(L, style=None, seed=None, fringe=None):
    """the hair layout for a figure.layout Layout (see the module docstring)"""
    P = L.person
    style = style or L.style
    seed = P.seed if seed is None else seed
    r = C.rng_for(seed, "hair", P.hair_style)
    hs = P.hair_style
    HL = HairLayout()
    HL.style, HL.lift, HL.light_side = hs, L.hair_lift, L.light_side
    HL.locks, HL.tips, HL.guides, HL.troughs, HL.crests = [], [], [], [], []
    HL.cap = HL.back = HL.bun = HL.tie = None
    cn = L.canon
    H = L.H
    yf = lambda f: 0.5 - f
    HL.fringe = fringe or _pick_fringe(style, hs, r, P.sex, P.age)
    lift = L.hair_lift
    proj = L.proj

    def sp(theta, phi, lf=None):
        return _shell_pt(L, theta, phi, lift if lf is None else lf)

    # ---- parting and crown (H2-4) -------------------------------------------------------------------------------
    if hs in ("ponytail", "bun") and r.random() < .5:
        part_th = 0.0
    else:
        part_th = math.radians(r.choice([-1, 1]) * r.uniform(12, 28)) if r.random() < .7 else 0.0
    HL.crown = proj(sp(math.pi * 0.9, math.radians(70)))[0]
    hair_f = cn["hairline_y"]
    if P.age > 55 and P.sex > .5:
        hair_f = min(hair_f + 0.04 * r.random(), 0.3)        # H2-26 mild recession
    # ---- the hairline across the forehead (temple R -> centre -> temple L) ---------------------------------------
    th = np.radians(np.linspace(-82, 82, 17))
    ys = []
    for t in th:
        a = abs(math.degrees(t)) / 82.0
        ys.append(yf(hair_f) * (1 - a ** 2) + yf(cn["brow_y"] - 0.02) * a ** 2 + 0.03 * math.sin(math.pi * a) * a)
    hl3 = np.array([L.skull(t, _phi_at(L, t, y)) for t, y in zip(th, ys)], F32)
    hl3 = hl3 * np.array([1.0, 1.0, 1.0]) + np.array([0, 0, 0.004])
    HL.hairline = proj(hl3)
    # the parting line: from the hairline at part_th back over the top
    phis = np.linspace(_phi_at(L, part_th, yf(hair_f)), math.radians(85), 8)
    HL.parting = dict(line=proj(np.array([sp(part_th, p, lift * 0.3) for p in phis])),
                      root=proj(sp(part_th, phis[0], lift * 0.3))[0],
                      side=0 if part_th == 0 else int(np.sign(math.sin(part_th + math.radians(L.yaw)) or 1)))
    if hs == "bald":
        HL.highlight = None
        HL.lift = 0.0
        _bald_fringe(L, HL, r, sp)
        return HL

    # ---- the cap: hull of the shell over the hair region, closed by the hairline -------------------------------
    pts3 = []
    for t in np.radians(np.arange(-180, 180, 10)):
        front = abs(math.degrees(t)) < 84
        y_lo = (np.interp(abs(math.degrees(t)), np.degrees(np.abs(th[8:])), ys[8:]) if front
                else yf(cn["nose_y"]) if hs not in ("bald",) else yf(cn["brow_y"]))
        p_lo = _phi_at(L, t, y_lo)
        for ph in np.linspace(p_lo, math.pi / 2, 9):
            pts3.append(sp(t, ph))
    pts3 = np.array(pts3, F32)
    from .layout import _hull
    hullP = _hull(proj(pts3) * np.array([1, -1])) * np.array([1, -1])
    hullP = resample(hullP, max(2.0, H / 70), closed=True)
    # cut the hull between the two hairline ends and close it with the hairline
    eR, eL = HL.hairline[0], HL.hairline[-1]
    iR = int(np.argmin(np.hypot(*(hullP - eR).T)))
    iL = int(np.argmin(np.hypot(*(hullP - eL).T)))
    itop = int(np.argmin(hullP[:, 1]))
    n = len(hullP)

    def arc(i, j):
        return [hullP[(i + k) % n] for k in range(((j - i) % n) + 1)]
    a1 = arc(iL, iR)
    a2 = arc(iR, iL)
    top_arc = a1 if any(np.allclose(p, hullP[itop]) for p in a1) else a2[::-1]
    # orient top_arc from R end to L end
    if np.hypot(*(np.asarray(top_arc[0]) - eR)) > np.hypot(*(np.asarray(top_arc[0]) - eL)):
        top_arc = top_arc[::-1]
    HL.cap = np.vstack([np.array(top_arc), HL.hairline[::-1][1:-1]])
    HL.cap_outer = np.array(top_arc)

    # ---- the highlight band (A6 ~0.33 H from the crown; H2-7 follows the skull) --------------------------------
    hy = cn.get("highlight_y", 0.33)
    band3 = [sp(t, _phi_at(L, t, yf(hy)), lift * 0.95) for t in np.radians(np.linspace(-70, 70, 13))]
    HL.highlight = proj(np.array(band3))
    HL.crests.append((HL.highlight, 0.8, 0.05 * H))

    # ---- sections per hair style ---------------------------------------------------------------------------------
    length = {"short": yf(cn["eye_y"]), "buzz": yf(cn["brow_y"]), "bob": -0.5 - 0.10 * r.uniform(0.5, 1.5),
              "long": -0.5 - r.uniform(1.0, 1.6), "curly": (-0.5 - r.uniform(0.0, 0.8)) if P.sex < .5 else yf(0.75),
              "ponytail": yf(cn["eye_y"]), "bun": yf(cn["eye_y"])}[hs]
    HL.length = length
    _back_mass(L, HL, r, sp, hs, length)
    _side_locks(L, HL, r, sp, hs, length, style)
    _top_locks(L, HL, r, sp, hs, part_th)
    _bangs(L, HL, r, sp, hs, style, part_th)
    if hs == "ponytail":
        _ponytail(L, HL, r, sp)
    if hs == "bun":
        _bun(L, HL, r, sp)
    if hs == "curly":
        _curly_lobes(L, HL, r)
    # ---- value structure: troughs (dark) -------------------------------------------------------------------------
    sh = 1 if L.light_side < 0 else -1          # image side away from the light
    for a, b in zip(HL.locks, HL.locks[1:]):
        if a.group == b.group and a.group in ("bang", "side", "back", "top"):
            m = min(len(a.spine), len(b.spine))
            seam = (resample(a.spine, 1.0)[:m] + resample(b.spine, 1.0)[:m]) / 2 if m > 1 else None
            if seam is not None and len(seam) > 2:
                HL.troughs.append((seam, 0.35, 0.02 * H))
    # the turning / shadow side of the mass and the nape (H2-6: under layers, behind ears, at the nape)
    cx = L.pt["head_c"][0]
    side_pts = HL.cap_outer[(HL.cap_outer[:, 0] - cx) * sh > 0]
    if len(side_pts) > 2:
        HL.troughs.append((side_pts, 0.5, 0.08 * H))
    if HL.back is not None:
        HL.troughs.append((np.array([L.pt["neck_top_L"], L.pt["neck_top_R"]]), 0.6, 0.12 * H))
    if HL.fringe != "none":
        HL.troughs.append((HL.hairline, 0.45, 0.04 * H))
    # guides for flow (R1): every lock spine + radiating arcs over the cap
    HL.guides += [lk.spine for lk in HL.locks]
    for t in np.radians(np.linspace(-150, 150, 9)):
        HL.guides.append(proj(np.array([sp(part_th + t * 0.0 + (t if abs(t) < 3 else 0), p) for p in
                                        np.linspace(math.radians(80), _phi_at(L, t, yf(0.45)), 5)])))
    HL.tips = [lk.spine[-1] for lk in HL.locks if lk.tip != "flat"]
    HL.locks.sort(key=lambda k: k.z)
    return HL


def _bald_fringe(L, HL, r, sp):
    """Norwood 6-7 (H2-26): only a band at the back and sides, above the ears"""
    if L.person.age < 40:
        return
    yf = lambda f: 0.5 - f
    cn = L.canon
    band = []
    for t in np.radians(np.linspace(70, 290, 23)):
        band.append(sp(t, _phi_at(L, t, yf(cn["brow_y"] - 0.02)), 0.02))
    up = [sp(t, _phi_at(L, t, yf(cn["brow_y"] - 0.12)), 0.02) for t in np.radians(np.linspace(290, 70, 23))]
    poly = L.proj(np.array(band + up))
    HL.back = poly


def _back_mass(L, HL, r, sp, hs, length):
    """hair behind the head (draw before the face): follows the head at a small distance, then widens behind the
    shoulders (H2-10); its bottom is a row of tips, never a flat cut (H2-5)"""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    proj = L.proj
    if hs in ("ponytail", "bun", "buzz") or (hs == "curly" and length > -0.5):
        HL.back = None            # tied-back / cropped hair: nothing hangs behind the neck
        return
    # sides of the head at the ears, outward a little
    top = [sp(t, math.radians(20)) for t in np.radians(np.linspace(100, 260, 9))]
    topP = proj(np.array(top))
    hc = L.pt["head_c"]
    hw = L.cranium_r[0] * H + L.hair_lift * H
    bottom_y = L.pt["crown"][1] + (0.5 - length) * H
    if hs == "short":
        bottom_y = L.pt["crown"][1] + (0.5 - yf(cn["nose_y"] + 0.05)) * H
    widen = {"short": 0.0, "bob": 0.12, "long": 0.35, "curly": 0.28}.get(hs, 0.1)
    n_tip = {"short": 3, "bob": 5, "long": 7, "curly": 7}.get(hs, 5)
    face_dir = math.sin(math.radians(L.yaw))
    cx = hc[0] - face_dir * 0.18 * H                # the back of the head sits behind the face
    xl = cx - hw * (1 + widen)
    xr = cx + hw * (1 + widen)
    # left / right outer edges from the ear level down, then a ragged bottom of tips
    yl = hc[1]
    tips = []
    for i in range(n_tip + 1):
        u = i / n_tip
        x = xl + (xr - xl) * u
        dy = (0.05 + 0.06 * r.random()) * H * (1 if i % 2 == 0 else -0.6)
        bow = -0.10 * H * math.sin(math.pi * u) if hs in ("bob",) else 0.04 * H * math.sin(math.pi * u)
        tips.append((x, bottom_y + bow + dy))
    edgeL = [(cx - hw * 1.02, yl - 0.05 * H), (cx - hw * (1 + widen * 0.5), (yl + bottom_y) / 2)]
    edgeR = [(cx + hw * (1 + widen * 0.5), (yl + bottom_y) / 2), (cx + hw * 1.02, yl - 0.05 * H)]
    pts = [tuple(p) for p in topP] if topP[0][0] > topP[-1][0] else [tuple(p) for p in topP[::-1]]
    poly = np.array(pts + edgeL + tips + edgeR, F32)
    # order: top goes R->L (x decreasing), then down the left edge, tips L->R, up the right
    if poly[0][0] < poly[len(pts) - 1][0]:
        pts = pts[::-1]
        poly = np.array(pts + edgeL + tips + edgeR, F32)
    HL.back = crv(poly, closed=True, n=6, sharp=list(range(len(pts) + 2, len(pts) + 2 + len(tips), 2)))
    # back locks: a few clumps in the back mass (for seams and dark pockets)
    nb = {"short": 0, "bob": 4, "long": 5, "curly": 0}.get(hs, 3)
    for i in range(nb):
        u = (i + 0.5) / nb
        x0 = cx + (u - 0.5) * 1.4 * hw
        x1 = xl + (xr - xl) * u + r.normal(0, 0.03 * H)
        spine = [(x0, hc[1] - 0.25 * H), ((x0 + x1) / 2, (hc[1] + bottom_y) / 2), (x1, bottom_y + r.normal(0, .03) * H)]
        HL.locks.append(Lock(spine, 0.30 * H, 0.0, "point", "back", int(np.sign(u - .5)), z=-2 + 0.01 * i))


def _side_locks(L, HL, r, sp, hs, length, style):
    """locks beside the face, in front of the ears / shoulders (H2-10); short hair: small temple locks"""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    proj = L.proj
    if hs in ("buzz",):
        return
    for s, sx in (("L", 1.0), ("R", -1.0)):
        far = (s == L.far) and abs(L.yaw) > 8
        root = sp(sx * math.radians(78), _phi_at(L, sx * math.radians(78), yf(cn["brow_y"] - 0.06)))
        if hs in ("short", "ponytail", "bun"):
            if hs != "short" and r.random() < .5:
                continue
            tip_y = yf(cn["eye_y"] + 0.05) if hs == "short" else yf(cn["nose_y"] + 0.05)
            tip = root + np.array([sx * 0.01, 0, 0.0])
            tip[1] = tip_y
            mid = (root + tip) / 2 + np.array([sx * 0.03, 0, 0.02])
            w0, tipk = 0.10 * H, "point"
        else:
            # the lock grows from INSIDE the cap (upper temple) and hugs the head over the ear row, so cap and side
            # lock read as one mass (paint lane 14:37: no ear-muff gap), then falls (H2-10)
            th0 = sx * math.radians(68)
            root = sp(th0, _phi_at(L, th0, yf(cn["hairline_y"] + 0.10)))
            ear = sp(sx * math.radians(80), _phi_at(L, sx * math.radians(80), yf(cn["brow_y"] + 0.10)))
            yend = length if hs != "bob" else -0.5 - 0.05
            if hs == "curly":
                yend = max(length, -0.75)
            tip = np.array([sx * (L.cranium_r[0] + 0.02 + (0.10 if hs == "long" else 0.04)), yend, 0.05])
            mid = np.array([sx * (L.cranium_r[0] + 0.05), (ear[1] + yend) / 2, 0.08])
            w0, tipk = (0.16 if hs != "long" else 0.20) * H, "point"
            if hs == "bob":
                tip[0] = sx * (L.cranium_r[0] - 0.03)            # a bob curls in under the jaw
            spine = proj(np.array([root, ear, mid, tip]))
        if hs in ("short", "ponytail", "bun"):
            spine = proj(np.array([root, mid, tip]))
        # side locks in front of the shoulders: split into 2 clumps whose tips differ (H2-5)
        nsplit = 2 if hs in ("long", "bob", "curly") else 1
        for k in range(nsplit):
            off = (k - (nsplit - 1) / 2) * 0.07 * H
            sp2 = spine + np.array([off * sx, 0])
            sp2[-1] = sp2[-1] + np.array([r.normal(0, .03) * H, -abs(r.normal(0, .06)) * H * k])
            # far side in a turned view: the lock hangs BEHIND the far cheek (z < -1 = draw before the face)
            HL.locks.append(Lock(sp2, w0 * (0.8 if k else 1.0), 0.0, tipk, "side", int(sx),
                                 z=(-1.5 if far else 1.0) + 0.01 * k))


def _top_locks(L, HL, r, sp, hs, part_th):
    """clumps on the cap radiating from the parting (H2-4); they make the seams and the top silhouette breaks"""
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    if hs in ("buzz",):
        n = 0
    else:
        n = {"short": 5, "curly": 0, "long": 4, "bob": 4, "ponytail": 4, "bun": 4}[hs]
    for i in range(n):
        side = -1 if i < n / 2 else 1
        u = (i + 0.5) / n
        t_end = math.radians(-80 + 160 * u)
        ph0 = math.radians(80)
        root = sp(part_th, ph0)
        tip = sp(t_end, _phi_at(L, t_end, yf(cn["hairline_y"] + 0.12 + 0.1 * abs(u - .5))))
        if hs in ("ponytail", "bun"):         # gathering lines run from the hairline to the tie (H2-15)
            root, tip = tip, sp(math.pi * 0.95, math.radians(35 if hs == "ponytail" else 60))
        mid = sp((part_th + t_end) / 2, math.radians(60))
        HL.locks.append(Lock(L.proj(np.array([root, mid, tip])), 0.22 * H, 0.02 * H, "point", "top", side,
                             z=0.5 + 0.01 * i, bulge=0.15))


def _bangs(L, HL, r, sp, hs, style, part_th):
    """bang ribbons from the parting to the forehead (A6: 4-6 ribbons ending at eye level in anime, rounded or
    pointed tips with V gaps; P-R4: 4-6 clumps with uneven tips; H2-12 parting recipe)"""
    fr = HL.fringe
    if fr == "none":
        return
    H = L.H
    yf = lambda f: 0.5 - f
    cn = L.canon
    if style == "anime":
        end_f = cn.get("bang_end_y", 0.58)
    else:
        end_f = cn["brow_y"] + (0.02 if fr == "full" else -0.03)
    n = int(r.integers(4, 7))
    if fr == "spiky":
        n = int(r.integers(5, 8))
    span = 0.85 if fr == "full" else 0.65
    for i in range(n):
        u = (i + 0.5) / n
        if fr == "side":                       # swept from the parting to one side
            t_tip = math.radians(-70 * span + 140 * span * u) + (math.radians(10) * np.sign(part_th or 1))
        else:
            t_tip = math.radians(-75 * span + 150 * span * u)
        ef = end_f - (0.05 + 0.06 * r.random()) * (1 if (i % 2) else 0) - (0.06 * abs(u - .5) if fr == "side" else 0)
        if fr == "spiky":
            ef = cn["hairline_y"] + 0.06 + 0.06 * r.random()
        tip = L.skull(t_tip, _phi_at(L, t_tip, yf(ef))) + np.array([0, 0, 0.012])
        root_t = part_th + (t_tip - part_th) * 0.25
        root = sp(root_t, math.radians(68))
        mid = sp((root_t + t_tip) / 2, _phi_at(L, (root_t + t_tip) / 2, yf(cn["hairline_y"] - 0.02)), L.hair_lift * 0.8)
        spine = L.proj(np.array([root, mid, tip]))
        w = (1.9 * L.cranium_r[0] * span / n) * H * 1.25
        HL.locks.append(Lock(spine, w, 0.0 if style != "anime" or i % 2 else 0.12 * w,
                             "point" if (style != "anime" or r.random() < .6) else "round", "bang",
                             int(np.sign(u - .5)), z=2.0 + 0.01 * i))


def _ponytail(L, HL, r, sp):
    """tie behind the head slightly to one side; a question-mark tail with a split tip (H2-15)"""
    H = L.H
    side = r.choice([-1, 1])
    tie3 = sp(math.pi + side * math.radians(25), math.radians(15))
    HL.tie = L.proj(tie3[None])[0]
    face_dir = math.sin(math.radians(L.yaw))
    back = -1 if face_dir > 0.05 else (1 if face_dir < -0.05 else side)
    t0 = HL.tie
    spine = [t0, t0 + np.array([back * 0.25 * H, 0.25 * H]), t0 + np.array([back * 0.30 * H, 0.65 * H]),
             t0 + np.array([back * 0.18 * H, 0.95 * H])]
    zt = -2.5 if abs(L.yaw) < 50 else 1.0
    HL.locks.append(Lock(spine, 0.24 * H, 0.0, "point", "tail", back, z=zt, bulge=0.25))
    sp2 = [p + np.array([back * 0.04 * H, 0]) for p in spine]
    sp2[-1] = sp2[-1] + np.array([back * 0.06 * H, -0.08 * H])
    HL.locks.append(Lock(sp2, 0.12 * H, 0.0, "point", "tail", back, z=zt + 0.01))


def _bun(L, HL, r, sp):
    """a bun partly hidden behind the head (H2-16)"""
    H = L.H
    c3 = sp(math.pi * 0.92, math.radians(52), L.hair_lift + 0.14)
    c = L.proj(c3[None])[0]
    rx, ry = 0.24 * H * (0.9 + 0.2 * r.random()), 0.20 * H * (0.9 + 0.2 * r.random())
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    wob = 1 + 0.04 * np.sin(3 * t + r.uniform(0, 6))
    out = np.stack([c[0] + rx * np.cos(t) * wob, c[1] + ry * np.sin(t) * wob], 1)
    HL.bun = dict(c=c, rx=rx, ry=ry, outline=out, z=-1.0 if abs(L.yaw) < 50 else 0.5)
    for k in range(3):     # inner curves like a ball of yarn
        a0 = r.uniform(0, 2 * np.pi)
        arc = np.stack([c[0] + rx * 0.7 * np.cos(a0 + np.linspace(0, 2.2, 6)), c[1] + ry * 0.7 * np.sin(a0 + np.linspace(0, 2.2, 6))], 1)
        HL.guides.append(arc)


def _curly_lobes(L, HL, r):
    """curly hair: the cap and back silhouettes become an irregular cloud of lobes (H2-23: never a circle)"""
    H = L.H

    def lobify(P, amp, n_lobes):
        P = resample(P, 2.0, closed=True)
        m = len(P)
        k = np.arange(m) / m * n_lobes
        ph = r.uniform(0, 1, n_lobes + 1)
        a = np.abs(np.sin(np.pi * (k + ph[(k.astype(int)) % len(ph)] * 0.3)))
        amp_i = amp * (0.6 + 0.8 * r.random(n_lobes + 1))[(k.astype(int)) % (n_lobes + 1)]
        return offset(P, a ** 0.6 * amp_i, closed=True)
    if HL.cap is not None:
        # lobes on the outer arc only (the hairline stays)
        arc = resample(HL.cap_outer, 2.0)
        m = len(arc)
        nl = 9
        k = np.linspace(0, nl, m)
        amp = (0.035 + 0.03 * r.random(nl + 1))[np.minimum(k.astype(int), nl)] * H
        bump = np.abs(np.sin(np.pi * k)) ** 0.7 * amp
        nrm = offset(arc, 1.0, closed=False) - arc
        c = arc.mean(0)
        sgn = np.sign(((arc - c) * nrm).sum(1).mean()) or 1
        arc2 = arc + nrm * bump[:, None] * sgn
        HL.cap = np.vstack([arc2, HL.hairline[::-1][1:-1]])
        HL.cap_outer = arc2
    if HL.back is not None:
        HL.back = lobify(HL.back, 0.05 * H, 11)
