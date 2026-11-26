"""Flat and box-like everyday objects (open vocabulary).

book    : closed (standing) book, stack of books, open book, magazine, newspaper, spiral notebook
sheet   : paper things leaning toward the viewer: letter, envelope, card, ticket, map, poster, photo, banknote
framed  : a framed / boarded surface on a stand: paintings, photo frames, mirrors, signs, plaques, boards, emblems
flag    : flag on a pole (stripes / cross / canton / star / disc), pennant, banner, bunting
box     : carton, crate, gift box, chest, suitcase, briefcase, tin, toolbox
bag     : sack, duffel, tote / shopping bag, backpack, handbag, purse, wallet, satchel, sleeping bag
cushion : pillow, folded towels / blankets, rug, mattress, beanbag, yoga mat
ball    : balls of each sport (soccer, basket, tennis, base, foot, volley, golf, bowling, beach, billiard, marble)
gear    : racket, paddle, golf club, hockey stick, bat, dumbbell, barbell, kettlebell, boxing glove, puck, shuttlecock
toy     : building blocks, die, yo-yo, spinning top, doll, rubber duck, rattle, robot, jigsaw piece

Pure code: SDF geometry, hand-written parameters, WordNet as a dictionary.
"""
import math
import numpy as np
from . import family, taxon, TAXA
from ..models import Part, V, darker
from .. import sdf as S
from .food import Recorder, finalize, lighter, rot_x, rot_z, union, spheres, caps, bounded, tube, present, scale_parts, lumpy

PAPER = (248, 246, 238)
INK = (45, 45, 55)
PALETTE = [(200, 50, 50), (50, 100, 180), (240, 190, 50), (60, 150, 80), (130, 70, 160), (235, 120, 40)]


def slab(p, c, half, r=.01):
    return S.rbox(p, V(*c), half, r)


def lines_part(rows, x0, x1, z, th=.012, col=INK, rough=.6):
    """text lines on a face at depth z: rows = [(y, length_fraction), ...]"""
    segs = [((x0, y, z), (x0 + (x1 - x0) * f, y, z)) for y, f in rows]
    return Part(lambda p: caps(p, segs, th), col, spec=.1, rough=rough)


def face_region(base_fn, region_fn, grow=.003):
    """a coloured region painted on a surface: the surface dilated a hair, clipped to a 2D region (sdf)"""
    return lambda p: np.maximum(base_fn(p) - grow, region_fn(p))


def poly_region(verts, axis=(0, 1)):
    a, b = axis
    return lambda p: S.polygon2d(p[:, a], p[:, b], verts)


def star_pts(cx, cy, R, r, n=5, rot=math.pi / 2):
    out = []
    for i in range(2 * n):
        rr = R if i % 2 == 0 else r
        a = rot + i * math.pi / n
        out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out


# ================================================================ book
BOOK_ASPECT = dict(closed=.8, stack=1.15, open=1.9, magazine=.78, newspaper=1.0, notebook=.8, row=1.2)


@family("book", aspect=lambda P: BOOK_ASPECT.get(P.kind, .8), kind="closed", n=4, pages=(245, 240, 225), band=(235, 200, 90))
def f_book(P, col, inst=None):
    """kind: closed (standing, cover toward the viewer) stack open magazine newspaper notebook row (books on end).
    col: cover colour; pages: page-edge colour; band: title band / label colour."""
    c = tuple(col or (160, 40, 45))
    k = P.kind
    parts = []
    if k in ("closed", "notebook"):
        W, H, T = .38, .5, .09
        # rule: a standing book turned a little so the spine and the page edges both show
        fr = lambda p: S.rot_y(p - V(0, 0, 0), -.45)
        cover = lambda p: (lambda q: np.maximum(slab(q, (0, H, 0), (W, H, T), .02), -slab(q, (W, H, 0), (.03, H - .02, T - .018), .0)))(fr(p))
        pages = lambda p: slab(fr(p), (-.005, H, 0), (W - .01, H - .02, T - .016), .005)
        parts.append(Part(cover, c, spec=.35, rough=.45))
        parts.append(Part(pages, tuple(P.pages), spec=.1, rough=.8, pat=("bands", darker(P.pages, .9), 8)))
        if k == "closed":
            parts.append(Part(lambda p: (lambda q: slab(q, (.03, .72, -T - .002), (.26, .07, .006), .01))(fr(p)), tuple(P.band), spec=.6, rough=.3))
            parts.append(Part(lambda p: (lambda q: np.minimum(slab(q, (-W - .004, .85, 0), (.006, .025, T - .01), .004), slab(q, (-W - .004, .15, 0), (.006, .025, T - .01), .004)))(fr(p)),
                              tuple(P.band), spec=.6, rough=.3))
        else:   # spiral rings along the left edge
            rings = [(-W + .03, .12 + i * .08, 0) for i in range(11)]
            # rule: spiral-binding rings wrap around the left edge (loops in the horizontal plane)
            parts.append(Part(lambda p: (lambda q: union([S.torus(q - V(*r), V(0, 0, 0), T + .025, .012) for r in rings]))(fr(p)),
                              (190, 190, 200), spec=1.0, rough=.15))
            parts.append(Part(lambda p: (lambda q: slab(q, (.05, .78, -T - .002), (.22, .1, .006), .01))(fr(p)), PAPER, spec=.2, rough=.6))
        return scale_parts(parts, 1 / (2 * H))
    if k in ("stack", "row"):
        n = max(1, int(P.n))
        cols = [c] + [PALETTE[(i * 2 + 1) % len(PALETTE)] for i in range(n)]
        parts = []
        y = 0.0
        specs = []
        for i in range(n):
            th = .16 + .05 * ((i * 7) % 3) / 2
            w = .52 - .04 * ((i * 5) % 3)
            d = .36 - .03 * (i % 2)
            dx = .04 * math.sin(i * 2.3)
            a = .12 * math.sin(i * 1.7)
            specs.append((y, th, w, d, dx, a))
            y += th
        for i, (y0, th, w, d, dx, a) in enumerate(specs):
            fr = (lambda y0, dx, a: lambda p: S.rot_y(p - V(dx, y0, 0), a))(y0, dx, a)
            cover = (lambda fr, th, w, d: lambda p: (lambda q: np.maximum(slab(q, (0, th / 2, 0), (w, th / 2, d), .02),
                                                                          -slab(q, (0, th / 2, .03), (w - .02, th / 2 - .02, d), 0)))(fr(p)))(fr, th, w, d)
            pages = (lambda fr, th, w, d: lambda p: slab(fr(p), (0, th / 2, .01), (w - .015, th / 2 - .018, d - .01), .004))(fr, th, w, d)
            band = (lambda fr, th, w, d: lambda p: slab(fr(p), (0, th / 2, -d - .002), (w * .55, th * .18, .006), .004))(fr, th, w, d)
            parts.append(Part(cover, cols[i], spec=.35, rough=.45))
            parts.append(Part(pages, tuple(P.pages), spec=.1, rough=.8))
            parts.append(Part(band, tuple(P.band), spec=.6, rough=.3))
        return scale_parts(parts, 1 / y)
    if k == "open":
        # rule: an open book: two page blocks rising in a shallow V from the spine, page fan curving up
        def pagesf(p):
            ds = []
            for sx in (-1, 1):
                q = p.copy()
                q[:, 0] *= sx
                curve = .08 * np.sqrt(np.clip(q[:, 0], 0, 1) / .9) - .04 * (q[:, 0] / .9) ** 2
                q[:, 1] -= curve + .02
                ds.append(slab(q, (.47, .08, 0), (.45, .06, .62), .02) * .8)
            return union(ds)
        parts.append(Part(lambda p: slab(p, (0, .02, 0), (.98, .02, .66), .015), c, spec=.35, rough=.45))
        parts.append(Part(pagesf, tuple(P.pages), spec=.1, rough=.8))
        segs = []
        for sx in (-1, 1):
            for i in range(7):
                z = -.45 + i * .14
                segs.append(((sx * .15, .2, z), (sx * .8, .2, z)))
        parts.append(Part(lambda p: np.maximum(caps(p, segs, .018), pagesf(p) - .006), (120, 120, 125), spec=.1, rough=.7))
        return present(scale_parts(parts, 1 / .22), 1.05, .66 / .22, 1.0)
    if k == "magazine":
        W, H, T = .38, .5, .025
        fr = lambda p: rot_x(p - V(0, 0, .2), .2) + V(0, 0, .2)
        body = lambda p: slab(fr(p), (0, H, 0), (W, H, T), .01)
        parts.append(Part(body, c, spec=.8, rough=.15))
        parts.append(Part(face_region(body, lambda p: (lambda q: S.sphere(q * V(1, 1, 0), V(.05, .45, 0), .26))(fr(p)), .004), lighter(c, .55), spec=.8, rough=.15))
        parts.append(Part(face_region(body, lambda p: (lambda q: slab(q * V(1, 1, 0), (0, .88, 0), (.32, .07, 1)))(fr(p)), .005), tuple(P.band), spec=.8, rough=.15))
        parts.append(Part(face_region(body, lambda p: (lambda q: union([slab(q * V(1, 1, 0), (-.2, .25 - i * .07, 0), (.12, .015, 1)) for i in range(3)]))(fr(p)), .006), PAPER, spec=.6, rough=.3))
        return parts
    if k == "newspaper":
        # rule: a folded newspaper stands propped: grey-white page, a bold masthead, a photo block, text columns
        W, H, T = .48, .5, .03
        fr = lambda p: rot_x(p - V(0, 0, .2), .25) + V(0, 0, .2)
        body = lambda p: (slab(fr(p), (0, H, 0), (W, H, T), .01) + .006 * np.sin(fr(p)[:, 0] * 9)) * .9
        parts.append(Part(body, (232, 230, 222), spec=.1, rough=.8))
        parts.append(Part(face_region(body, lambda p: (lambda q: slab(q * V(1, 1, 0), (0, .88, 0), (.4, .055, 1)))(fr(p)), .004), (30, 30, 35), spec=.1, rough=.7))
        parts.append(Part(face_region(body, lambda p: (lambda q: slab(q * V(1, 1, 0), (-.18, .55, 0), (.2, .16, 1)))(fr(p)), .004), (120, 125, 135), spec=.1, rough=.7))
        rows = [(.36 - .07 * i) for i in range(5)]
        txt = lambda p: (lambda q: union([slab(q * V(1, 1, 0), (cx, y, 0), (.17, .012, 1)) for y in rows for cx in (-.2, .2)] +
                                         [slab(q * V(1, 1, 0), (.22, .72 - .06 * i, 0), (.17, .012, 1)) for i in range(4)]))(fr(p))
        parts.append(Part(face_region(body, txt, .004), (90, 90, 95), spec=.1, rough=.7))
        return parts
    return parts


# ================================================================ sheet
SHEET_ASPECT = dict(letter=.75, envelope=1.45, card=1.0, ticket=1.9, map=1.35, poster=.72, photo=1.2, banknote=2.0, note=1.0, certificate=1.35)


@family("sheet", aspect=lambda P: SHEET_ASPECT.get(P.kind, 1.0), kind="letter", c2=(200, 50, 50), lean=.3)
def f_sheet(P, col, inst=None):
    """Paper things standing / leaning toward the viewer. kind: letter envelope card (folded greeting card) ticket map
    poster photo banknote note (sticky note) certificate. col: the paper colour; c2: accent (stamp, band, seal)."""
    k = P.kind
    asp = SHEET_ASPECT.get(k, 1.0)
    paper = tuple(col or PAPER)
    W, H, T = asp / 2 - .02, .5, .012
    lean = P.lean
    fr = lambda p: rot_x(p - V(0, 0, 0), lean)
    sheet = lambda p: slab(fr(p), (0, H, 0), (W, H, T), .006)
    reg = lambda f: (lambda p: (lambda q: f(q[:, 0], q[:, 1]))(fr(p)))
    box2 = lambda cx, cy, hx, hy: (lambda x, y: np.maximum(np.abs(x - cx) - hx, np.abs(y - cy) - hy))
    parts = []
    if k == "card":
        # rule: a greeting card is folded and stands as a tent, the front panel toward the viewer
        front = lambda p: slab(rot_x(p - V(0, 0, -.12), .22), (0, H, 0), (W, H, T), .006)
        back = lambda p: slab(rot_x(p - V(0, 0, .12), -.22), (0, H, 0), (W, H, T), .006)
        parts.append(Part(lambda p: np.minimum(front(p), back(p)), paper, spec=.3, rough=.5))
        heart = lambda x, y: np.minimum(np.sqrt((x + .1) ** 2 + (y - .58) ** 2) - .13, np.sqrt((x - .1) ** 2 + (y - .58) ** 2) - .13)
        heart2 = lambda x, y: np.minimum(heart(x, y), S.polygon2d(x, y, [(-.22, .53), (.22, .53), (0, .25)]))
        parts.append(Part(lambda p: (lambda q: np.maximum(slab(q, (0, H, 0), (W, H, T), .006) - .004, heart2(q[:, 0], q[:, 1])))(rot_x(p - V(0, 0, -.12), .22)),
                          tuple(P.c2), spec=.5, rough=.3))
        return parts
    parts.append(Part(sheet, paper, spec=.3 if k != "photo" else .8, rough=.5 if k != "photo" else .15))
    def paint(f, colr, g=.004, **kw):
        parts.append(Part(lambda p: np.maximum(sheet(p) - g, reg(f)(p)), colr, spec=kw.get("spec", .2), rough=kw.get("rough", .6)))
    if k in ("letter", "certificate", "note"):
        if k == "certificate":
            paint(lambda x, y: np.maximum(np.maximum(np.abs(x) - W + .04, np.abs(y - H) - H + .04), -np.maximum(np.abs(x) - W + .07, np.abs(y - H) - H + .07)), (190, 150, 60))
            paint(lambda x, y: np.sqrt((x - W * .55) ** 2 + (y - .2) ** 2) - .09, tuple(P.c2), spec=.7, rough=.2)
            rows = [(.78, .8), (.62, .6), (.52, .7), (.42, .5)]
            paint(lambda x, y: union([np.maximum(np.abs(y - yy) - .014, np.abs(x) - W * f * .8) for yy, f in rows]), INK)
        elif k == "note":
            paint(lambda x, y: union([np.maximum(np.abs(y - (.7 - .15 * i)) - .014, np.abs(x + .05 * (i % 2)) - W * .65) for i in range(4)]), (60, 70, 140))
        else:
            rows = [(.85, .4)] + [(.72 - .08 * i, .9 - .25 * (i == 6)) for i in range(7)] + [(.12, .35)]
            paint(lambda x, y: union([np.maximum(np.abs(y - yy) - .012, np.maximum(-W + .06 - x, x - (-W + .06 + (2 * W - .12) * f))) for yy, f in rows]), INK)
        return parts
    if k == "envelope":
        # rule: the envelope's back: the V of the flap, a stamp in the corner
        paint(lambda x, y: np.abs(S.polygon2d(x, y, [(-W, 2 * H), (W, 2 * H), (0, H * .75)])) - .008, darker(paper, .75))
        paint(lambda x, y: np.abs(S.polygon2d(x, y, [(-W, 0), (0, H * .95), (W, 0)])) - .006, darker(paper, .85))
        paint(box2(W - .15, 2 * H - .15, .09, .1), tuple(P.c2), spec=.4, rough=.4)
        return parts
    if k == "ticket":
        paint(box2(-W + .32, H, .3, H - .06), tuple(P.c2), spec=.5, rough=.3)
        paint(lambda x, y: np.abs(x - (W - .45)) - .01 + 0 * y + (np.abs(((y + 10) % .08) - .04) < .02) * 1.0, darker(paper, .7))
        paint(lambda x, y: union([np.maximum(np.abs(y - (.7 - .15 * i)) - .02, np.abs(x - .2) - .25 + .08 * i) for i in range(3)]), INK)
        return parts
    if k == "map":
        # rule: a folded map: accordion panels (alternate shading), green land, blue water, a red route and a pin
        def folded(p):
            q = fr(p)
            tri = np.abs(((q[:, 0] + W + 10) % (2 * W / 3)) / (W / 3) - 1)
            q[:, 2] -= .05 * tri
            return slab(q, (0, H, 0), (W, H, T), .006) * .8
        parts[-1] = Part(folded, (240, 232, 205), spec=.2, rough=.6)
        shade = lambda p: np.maximum(folded(p) - .003, (lambda q: -np.sin((q[:, 0] + W) / (W / 3) * math.pi) * .05)(fr(p)))
        parts.append(Part(shade, (215, 205, 178), spec=.2, rough=.6))
        sheet2 = parts[-1].fn
        def paintm(f, colr):
            parts.append(Part(lambda p: np.maximum(sheet2(p) - .004, reg(f)(p)), colr, spec=.2, rough=.6))
        paintm(lambda x, y: (np.sqrt(((x + .15) / 1.3) ** 2 + (y - .55) ** 2) - .3 + .05 * np.sin(x * 14) * np.cos(y * 11)), (140, 190, 110))
        paintm(lambda x, y: np.sqrt((x - W + .1) ** 2 + (y - .15) ** 2) - .35 + .04 * np.sin(y * 17), (110, 165, 215))
        pts = [(-W + .1, .2), (-.3, .35), (-.1, .3), (.1, .6), (.3, .75)]
        paintm(lambda x, y: union([S.capsule(np.stack([x, y, 0 * x], -1), (a[0], a[1], 0), (b[0], b[1], 0), .015) for a, b in zip(pts[:-1], pts[1:])]), (210, 50, 50))
        parts.append(Part(lambda p: (lambda q: np.minimum(S.sphere(q, V(.3, .82, -.06), .05), S.capsule(q, (.3, .82, -.06), (.3, .75, -.01), .012)))(fr(p)), (220, 40, 40), spec=.8, rough=.2))
        return parts
    if k == "poster":
        paint(box2(0, H + .08, W - .05, H - .2), tuple(P.c2), spec=.3, rough=.5)
        paint(lambda x, y: np.sqrt(x ** 2 + (y - .62) ** 2) - .16, (250, 220, 80))
        paint(lambda x, y: np.maximum(np.abs(y - .12) - .04, np.abs(x) - W + .08), INK)
        return parts
    if k == "photo":
        paint(box2(0, H + .05, W - .05, H - .12), (120, 180, 230), spec=.8, rough=.15)
        paint(lambda x, y: np.maximum(np.maximum(np.abs(x) - W + .05, y - .45 - .08 * np.sin(x * 5)), .17 - y), (90, 160, 80), spec=.8, rough=.15)
        paint(lambda x, y: np.sqrt((x - .25) ** 2 + (y - .75) ** 2) - .07, (250, 230, 120), spec=.8, rough=.15)
        return parts
    if k == "banknote":
        paint(lambda x, y: np.maximum(np.maximum(np.abs(x) - W + .03, np.abs(y - H) - H + .05), -np.maximum(np.abs(x) - W + .06, np.abs(y - H) - H + .08)), darker(paper, .6))
        paint(lambda x, y: np.sqrt(((x) / .8) ** 2 + (y - H) ** 2) - .25, darker(paper, .75))
        paint(lambda x, y: union([np.sqrt((x - sx * (W - .2)) ** 2 + (y - .75) ** 2) - .08 for sx in (-1, 1)]), darker(paper, .5))
        return parts
    return parts


# ================================================================ framed surfaces
@family("framed", aspect=lambda P: P.w + (.0 if P.stand != "easel" else .1), w=1.2, h=.9, shape="rect", content="landscape",
        stand="lean", border=.07, c2=(250, 250, 250), panel=None)
def f_framed(P, col, inst=None):
    """A framed / boarded surface. shape: rect round oval arch shield diamond octagon. content: landscape portrait
    mirror text emblem chalk white abstract blank cork photo. stand: lean (on the floor/table, tilted back) easel post
    (one post: road / shop sign) posts (two: billboard) hang (upright, no support) kickstand. col: frame / board colour;
    c2: content accent (text, emblem); panel: override of the panel colour. w, h: panel size (h + stand = 1 in total)."""
    frame = tuple(col or (150, 105, 60))
    st = P.stand
    pw, ph = P.w / 2, P.h / 2
    if st in ("post", "posts"):
        top = 1.0
        cy = top - ph
    elif st == "easel":
        cy = .38 + ph
    elif st == "kickstand":
        cy = ph
    else:
        cy = ph
    tilt = {"lean": .14, "easel": .2, "kickstand": .2}.get(st, 0.0)
    piv = V(0, 0, 0) if st != "easel" else V(0, .38, 0)
    fr = lambda p: rot_x(p - piv, tilt) + piv
    sh = P.shape
    def outline(x, y, grow=0.0):
        X, Y = x, y - cy
        if sh == "round":
            return np.sqrt(X ** 2 + Y ** 2) - min(pw, ph) - grow
        if sh == "oval":
            return (np.sqrt((X / pw) ** 2 + (Y / ph) ** 2) - 1) * min(pw, ph) - grow
        if sh == "arch":
            return np.minimum(np.maximum(np.abs(X) - pw, np.maximum(Y - (ph - pw), -ph - Y)), np.maximum(np.sqrt(X ** 2 + (Y - (ph - pw)) ** 2) - pw, (ph - pw) - Y)) - grow
        if sh == "shield":
            return S.polygon2d(X, Y, [(-pw, ph), (pw, ph), (pw, -ph * .1), (0, -ph), (-pw, -ph * .1)]) - grow
        if sh == "diamond":
            return (np.abs(X) / pw + np.abs(Y) / ph - 1) * min(pw, ph) * .7 - grow
        if sh == "octagon":
            r = min(pw, ph)
            q = np.maximum(np.abs(X), np.abs(Y))
            return np.maximum(q - r, (np.abs(X) + np.abs(Y)) * .7071 - r * .9239 * 1.0) - grow
        return np.maximum(np.abs(X) - pw, np.abs(Y) - ph) - grow
    T = .04
    def plate(p, grow=0.0, t=T):
        q = fr(p)
        d2 = outline(q[:, 0], q[:, 1], grow)
        w = np.stack([d2, np.abs(q[:, 2]) - t], -1)
        return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + S.length(np.maximum(w, 0))
    b = P.border
    content = P.content
    pc = {"landscape": (125, 185, 235), "portrait": (70, 60, 55), "mirror": (200, 215, 225), "text": (250, 250, 248),
          "emblem": (40, 70, 140), "chalk": (40, 70, 55), "white": (250, 250, 250), "abstract": (245, 240, 230),
          "blank": (245, 242, 235), "cork": (190, 145, 95), "photo": (120, 170, 220)}.get(content, (240, 240, 235))
    pc = tuple(P.panel) if P.panel else (frame if b <= 0 and content in ("text", "blank") else pc)
    parts = []
    # frame ring (b > 0) or plain board (b == 0)
    if b > 0:
        parts.append(Part(lambda p: np.maximum(plate(p, 0, T + .015), -plate(p, -b, T + .1)), frame, spec=.6, rough=.3, tex="wood" if frame[0] > frame[2] + 30 else None))
    panel = lambda p: plate(p, -b * .8 if b > 0 else 0, T - (.005 if b > 0 else 0))
    mirror = content == "mirror"
    parts.append(Part(panel, pc, spec=1.0 if mirror else .2, rough=.03 if mirror else .7, tex="pores" if content == "cork" else None))
    zf = -(T - (.005 if b > 0 else 0))
    def paint(f, colr, **kw):
        parts.append(Part(lambda p: np.maximum(np.maximum(panel(p) - .004, -(fr(p)[:, 2] - zf + .01)), (lambda q: f(q[:, 0], q[:, 1] - cy))(fr(p))),
                          colr, spec=kw.get("spec", .2), rough=kw.get("rough", .6)))
    iw, ih = pw - b, ph - b
    if content in ("landscape", "photo"):
        paint(lambda x, y: y + ih * .1 - .1 * ih * np.sin(x / iw * 3.0), (95, 160, 80))
        paint(lambda x, y: np.maximum(y + ih * .45 - .12 * ih * np.cos(x / iw * 2 + 1), -y - ih), (60, 120, 60))
        paint(lambda x, y: np.sqrt((x - iw * .45) ** 2 + (y - ih * .5) ** 2) - min(iw, ih) * .16, (250, 220, 90))
    elif content == "portrait":
        paint(lambda x, y: (np.sqrt((x / .8) ** 2 + (y - ih * .15) ** 2) - ih * .32), (225, 180, 150))
        paint(lambda x, y: np.maximum((np.sqrt((x / .9) ** 2 + (y + ih * 1.05) ** 2) - ih * .75), -y - ih), (70, 90, 140))
        paint(lambda x, y: np.maximum(np.sqrt((x / .85) ** 2 + (y - ih * .3) ** 2) - ih * .36, -(y - ih * .3)), (90, 55, 35))
    elif content == "mirror":
        paint(lambda x, y: np.abs(x + y * .8 + iw * .2) - iw * .08, (235, 245, 250), spec=1.0, rough=.02)
    elif content in ("text", "white", "chalk"):
        colr = tuple(P.c2) if content == "text" else ((245, 245, 240) if content == "chalk" else (60, 90, 170))
        rows = [(ih * .45, .8), (ih * .15, .6), (-ih * .15, .7), (-ih * .45, .45)]
        if content == "text":
            rows = [(ih * .3, .75), (-ih * .25, .55)]
        th = .06 if content == "text" else .02
        th = min(th, ih * .12)
        paint(lambda x, y: union([np.maximum(np.abs(y - yy) - th, np.abs(x) - iw * f) for yy, f in rows]), colr)
    elif content == "emblem":
        paint(lambda x, y: S.polygon2d(x, y, star_pts(0, 0, min(iw, ih) * .65, min(iw, ih) * .27)), tuple(P.c2) if P.c2 != (250, 250, 250) else (240, 200, 60), spec=.8, rough=.2)
    elif content == "abstract":
        paint(lambda x, y: np.maximum(np.abs(x + iw * .4) - iw * .35, np.abs(y - ih * .3) - ih * .5), (215, 50, 45))
        paint(lambda x, y: np.sqrt((x - iw * .35) ** 2 + (y + ih * .2) ** 2) - min(iw, ih) * .4, (40, 90, 180))
        paint(lambda x, y: np.maximum(np.abs(x - iw * .1) - iw * .5, np.abs(y + ih * .7) - ih * .1), (245, 200, 50))
    elif content == "cork":
        pins = [(-iw * .5, ih * .4, (220, 50, 50)), (iw * .3, ih * .2, (50, 120, 220)), (-iw * .1, -ih * .4, (240, 200, 50))]
        paint(lambda x, y: union([np.maximum(np.abs(x - px) - iw * .25, np.abs(y - py + ih * .2) - ih * .25) for px, py, _ in pins]), PAPER)
    # stand
    if st == "easel":
        legs = [((-pw * .8, 0, -.25), (0, cy + ph + .08, .05)), ((pw * .8, 0, -.25), (0, cy + ph + .08, .05)), ((0, 0, .45), (0, cy + ph, .1))]
        parts.append(Part(lambda p: caps(p, legs, .025), (150, 105, 60), spec=.3, rough=.6, tex="wood"))
        parts.append(Part(lambda p: slab(p, (0, .36, -.12), (pw * .85, .025, .07), .01), (150, 105, 60), spec=.3, rough=.6, tex="wood"))
    elif st == "post":
        parts.append(Part(lambda p: S.cylinder(p, V(0, (cy - ph) / 2 + .01, .06), .035, (cy - ph) / 2 + .01, .01), (150, 155, 160), spec=.7, rough=.3))
    elif st == "posts":
        parts.append(Part(lambda p: union([S.cylinder(p, V(sx * pw * .6, (cy - ph) / 2 + .01, .06), .04, (cy - ph) / 2 + .01, .01) for sx in (-1, 1)]),
                          (110, 110, 115), spec=.6, rough=.4))
    elif st == "kickstand":
        parts.append(Part(lambda p: S.capsule(p, (0, cy * .9, .05), (0, 0, .45), .025), frame, spec=.4, rough=.4))
    top = cy + ph + (.08 if st == "easel" else 0)
    return scale_parts(parts, 1 / top) if top > 1.01 else parts


# ================================================================ flag
@family("flag", aspect=lambda P: .9 if P.kind != "bunting" else 2.4, kind="flag", pattern="hstripes", c2=(250, 250, 250),
        c3=(40, 70, 150), n=3)
def f_flag(P, col, inst=None):
    """kind: flag (cloth on a pole) pennant (triangle) banner (hanging from a crossbar) bunting (string of pennants).
    pattern: plain hstripes vstripes cross nordic canton star disc diagonal. col: main cloth colour; c2, c3:
    second / third colours; n: stripe count."""
    c = tuple(col or (200, 40, 45))
    k = P.kind
    parts = []
    if k == "bunting":
        n = 7
        pts = [(-1.15 + 2.3 * i / (n - 1), .9 - .18 * math.sin(math.pi * i / (n - 1)) * 1) for i in range(n)]
        cols = [c, tuple(P.c2), tuple(P.c3)]
        for j in range(3):
            tris = [(x, y) for i, (x, y) in enumerate(pts) if i % 3 == j]
            parts.append(Part((lambda tris: lambda p: union([S.extrude2d(p, [(x - .14, y), (x + .14, y), (x, y - .38)], .01) for x, y in tris]))(tris),
                              cols[j], spec=.2, rough=.7))
        segs = [((pts[i][0], pts[i][1] + .01, 0), (pts[i + 1][0], pts[i + 1][1] + .01, 0)) for i in range(n - 1)]
        parts.append(Part(lambda p: caps(p, [((-1.2, .98, 0), (pts[0][0], pts[0][1], 0))] + segs + [((pts[-1][0], pts[-1][1], 0), (1.2, .98, 0))], .008), (230, 225, 210)))
        parts.append(Part(lambda p: union([S.cylinder(p, V(sx * 1.2, .5, 0), .025, .5, .01) for sx in (-1, 1)]), (150, 110, 70), tex="wood"))
        return parts
    px = -.42
    pole = Part(lambda p: S.cylinder(p, V(px, .49, 0), .018, .49, .005), (200, 200, 205), spec=.8, rough=.2)
    knob = Part(lambda p: S.sphere(p, V(px, .985, 0), .03), (215, 180, 70), spec=.9, rough=.15)
    parts += [pole, knob]
    if k == "banner":
        x0, x1, y0, y1 = -.32, .32, .25, .92
        outline = lambda x, y: S.polygon2d(x, y, [(x0, y1), (x1, y1), (x1, y0), (0, y0 + .12), (x0, y0)])
        wave = lambda q: q[:, 2] - .02 * np.sin(q[:, 0] * 9)
        parts[0] = Part(lambda p: np.minimum(S.capsule(p, (x0 - .06, y1 + .02, 0), (x1 + .06, y1 + .02, 0), .015),
                                             S.capsule(p, (0, y1 + .02, 0), (0, 1.0, 0), .008)), (180, 150, 90), spec=.6, rough=.3)
        parts[1] = Part(lambda p: spheres(p, [(x0 - .06, y1 + .02, 0), (x1 + .06, y1 + .02, 0)], .025), (215, 180, 70), spec=.9, rough=.15)
    else:
        x0, x1 = px + .015, .45
        y1 = .97
        y0 = y1 - (.55 if k != "pennant" else .4)
        if k == "pennant":
            outline = lambda x, y: S.polygon2d(x, y, [(x0, y1), (x1, (y0 + y1) / 2), (x0, y0)])
        else:
            outline = lambda x, y: np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))
        # rule: cloth ripples more toward the free end
        wave = lambda q: q[:, 2] - .05 * np.sin((q[:, 0] - x0) * 9 - (q[:, 1]) * 2) * np.clip((q[:, 0] - x0) / (x1 - x0), 0, 1)
    def cloth(p, grow=0.0):
        z = wave(p)
        d2 = outline(p[:, 0], p[:, 1])
        w = np.stack([d2, np.abs(z) - .01 - grow], -1)
        return (np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + S.length(np.maximum(w, 0))) * .7
    parts.append(Part(cloth, c, spec=.25, rough=.6))
    def paint(region, colr, g=.003):
        parts.append(Part(lambda p: np.maximum(cloth(p, g), region(p[:, 0], p[:, 1])), colr, spec=.25, rough=.6))
    pat = P.pattern
    W, H = x1 - x0, y1 - y0
    c2, c3 = tuple(P.c2), tuple(P.c3)
    n = max(2, int(P.n))
    if pat == "hstripes":
        paint(lambda x, y: ((np.abs(((y - y0) / H * n) % 2 - 1.5) - .5) * H / n), c2)
    elif pat == "vstripes":
        paint(lambda x, y: np.abs(x - (x0 + W / 2)) - W / 6, c2)
    elif pat in ("cross", "nordic"):
        cx = x0 + W * (.5 if pat == "cross" else .36)
        paint(lambda x, y: np.minimum(np.abs(x - cx) - H * .09, np.abs(y - (y0 + H / 2)) - H * .09), c2)
    elif pat == "canton":
        paint(lambda x, y: ((np.abs(((y - y0) / H * 7) % 2 - 1.5) - .5) * H / 7), c2)
        paint(lambda x, y: np.maximum(np.maximum(x0 - x, x - (x0 + W * .42)), np.maximum(y0 + H * .46 - y, y - y1)), c3, .006)
    elif pat == "star":
        paint(lambda x, y: S.polygon2d(x, y, star_pts(x0 + W / 2, y0 + H / 2, H * .3, H * .12)), c2)
    elif pat == "disc":
        paint(lambda x, y: np.sqrt((x - x0 - W * .45) ** 2 + (y - y0 - H / 2) ** 2) - H * .28, c2)
    elif pat == "diagonal":
        paint(lambda x, y: np.abs((x - x0) / W - (y - y0) / H) * min(W, H) - H * .12, c2)
    return parts


# ================================================================ box
BOX_ASPECT = dict(carton=1.3, crate=1.3, gift=1.0, chest=1.5, suitcase=.72, briefcase=1.5, tin=1.3, toolbox=1.7, trunk=1.6, drawers=.9)


@family("box", aspect=lambda P: BOX_ASPECT.get(P.kind, 1.2), kind="carton", c2=(200, 40, 50), c3=(200, 170, 70))
def f_box(P, col, inst=None):
    """kind: carton (taped cardboard) crate (wooden slats) gift (ribbon + bow) chest (domed lid, bands, lock) trunk
    suitcase (upright, handle, wheels) briefcase tin (round lidded) toolbox. col: body; c2: ribbon / bands / trim;
    c3: metal (latches, lock)."""
    c = tuple(col or (195, 150, 100))
    k = P.kind
    asp = BOX_ASPECT.get(k, 1.2)
    W = asp / 2 - .01
    parts = []
    if k == "carton":
        D = .42
        body = lambda p: slab(p, (0, .5, 0), (W, .5, D), .02)
        parts.append(Part(body, c, spec=.15, rough=.8))
        parts.append(Part(lambda p: np.maximum(body(p) - .004, np.maximum(np.abs(p[:, 0]) - .14, .72 - p[:, 1])), lighter(c, .25), spec=.6, rough=.3))   # tape
        parts.append(Part(lambda p: np.maximum(body(p) - .002, np.abs(p[:, 0]) - .006 + 0 * (p[:, 1] < .98)), darker(c, .7), spec=.1, rough=.8))
        parts.append(Part(lambda p: np.maximum(body(p) - .003, np.maximum(np.abs(p[:, 0] + W * .5) - .14, np.abs(p[:, 1] - .45) - .1) + (p[:, 2] > -D + .02) * 1.0),
                          (245, 245, 240), spec=.2, rough=.6))   # shipping label
        return parts
    if k == "crate":
        D = .45
        def planks(p):
            d = 1e9
            for i in range(4):
                y = .13 + i * .25
                d = np.minimum(d, slab(p, (0, y, 0), (W - .04, .1, D - .04), .01))
            return d
        def frame(p):
            corners = [slab(p, (sx * (W - .05), .5, sz * (D - .05)), (.05, .5, .05), .01) for sx in (-1, 1) for sz in (-1, 1)]
            rims = [slab(p, (0, y, 0), (W, .05, D), .01) for y in (.05, .95)]
            return union(corners + rims)
        parts.append(Part(planks, c, spec=.15, rough=.75, tex="wood"))
        parts.append(Part(frame, darker(c, .8), spec=.15, rough=.75, tex="wood"))
        parts.append(Part(lambda p: slab(p, (0, .5, 0), (W - .06, .48, D - .06)), (60, 45, 30), rough=.9))
        return parts
    if k == "gift":
        D = .45
        H = .72
        body = lambda p: slab(p, (0, H / 2, 0), (W, H / 2, D), .02)
        lid = lambda p: slab(p, (0, H + .06, 0), (W + .03, .07, D + .03), .02)
        parts.append(Part(lambda p: np.minimum(body(p), lid(p)), c, spec=.6, rough=.25))
        rib = tuple(P.c2)
        parts.append(Part(lambda p: np.maximum(np.minimum(body(p), lid(p)) - .006, np.minimum(np.abs(p[:, 0]) - .07, np.abs(p[:, 2]) - .07)), rib, spec=.7, rough=.2))
        # rule: a bow = two loops leaning outward plus two tails
        def bow(p):
            d = 1e9
            for sx in (-1, 1):
                q = rot_z(p - V(sx * .16, H + .2, 0), sx * .6)
                d = np.minimum(d, S.torus(q[:, [0, 2, 1]], V(0, 0, 0), .12, .035) * 1.0)
            d = np.minimum(d, S.sphere(p, V(0, H + .15, 0), .06))
            return d
        parts.append(Part(bow, rib, spec=.7, rough=.2))
        return scale_parts(parts, 1 / (H + .34))
    if k in ("chest", "trunk"):
        D = .45
        H = .55
        body = lambda p: slab(p, (0, H / 2, 0), (W, H / 2, D), .02)
        if k == "chest":
            lid = lambda p: np.maximum(S.cylinder(np.stack([p[:, 2], p[:, 0], p[:, 1] - H], -1), V(0, 0, 0), D, W, .02), -(p[:, 1] - H))
        else:
            lid = lambda p: slab(p, (0, H + .12, 0), (W + .01, .12, D + .01), .03)
        parts.append(Part(lambda p: np.minimum(body(p), lid(p)), c, spec=.25, rough=.6, tex="wood"))
        bands = lambda p: np.maximum(np.minimum(body(p), lid(p)) - .012, np.minimum(np.abs(np.abs(p[:, 0]) - W * .6) - .05, np.abs(p[:, 1] - H) - .03))
        parts.append(Part(bands, tuple(P.c3), spec=.8, rough=.25))
        parts.append(Part(lambda p: slab(p, (0, H - .06, -D - .015), (.07, .09, .02), .015), tuple(P.c3), spec=.9, rough=.2))
        top = H + (D if k == "chest" else .24)
        return scale_parts(parts, 1 / top)
    if k == "suitcase":
        D = .2
        body = lambda p: slab(p, (0, .5, 0), (W, .44, D), .07)
        parts.append(Part(lambda p: body(p) + .004 * np.cos(p[:, 0] * 60) * (np.abs(p[:, 2]) > D - .02) * 0, c, spec=.7, rough=.25))
        parts.append(Part(lambda p: np.maximum(body(p) - .004, union([np.abs(p[:, 0] - x) - .012 for x in (-W * .5, 0, W * .5)])), darker(c, .8), spec=.7, rough=.25))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (-.12, 1.0, 0), (.12, 1.0, 0), .025), caps(p, [((-.12, .94, 0), (-.12, 1.0, 0)), ((.12, .94, 0), (.12, 1.0, 0))], .02)),
                          (40, 40, 45), spec=.5, rough=.4))
        parts.append(Part(lambda p: union([S.cylinder(p[:, [0, 2, 1]], V(sx * (W - .08), sz * (D - .05), .04), .04, .025) for sx in (-1, 1) for sz in (-1, 1)]), (30, 30, 32), rough=.6))
        return scale_parts(parts, 1 / 1.03)
    if k in ("briefcase", "toolbox"):
        D = .16 if k == "briefcase" else .3
        H = .7
        body = lambda p: slab(p, (0, H / 2, 0), (W, H / 2, D), .04)
        parts.append(Part(body, c, spec=.5, rough=.35))
        parts.append(Part(lambda p: np.maximum(body(p) - .004, np.abs(p[:, 1] - H * .72) - .012), darker(c, .7), spec=.5, rough=.35))
        hy = H + .1
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (-.18, hy, 0), (.18, hy, 0), .035), caps(p, [((-.2, H, 0), (-.18, hy, 0)), ((.2, H, 0), (.18, hy, 0))], .03)),
                          darker(c, .6) if k == "briefcase" else (40, 40, 45), spec=.5, rough=.35))
        parts.append(Part(lambda p: union([slab(p, (sx * W * .55, H * .72, -D - .01), (.06, .04, .02), .01) for sx in (-1, 1)]), tuple(P.c3), spec=.9, rough=.2))
        return scale_parts(parts, 1 / (hy + .04))
    if k == "tin":
        parts.append(Part(lambda p: S.cylinder(p, V(0, .4, 0), W, .4, .03), c, spec=.8, rough=.2))
        parts.append(Part(lambda p: S.cylinder(p, V(0, .86, 0), W + .02, .12, .03), tuple(P.c2), spec=.8, rough=.2))
        parts.append(Part(lambda p: np.maximum(S.cylinder(p, V(0, .4, 0), W + .004, .15), 0), tuple(P.c3), spec=.8, rough=.2))
        return scale_parts(parts, 1 / .98)
    if k == "drawers":
        D = .4
        body = lambda p: slab(p, (0, .5, 0), (W, .5, D), .02)
        parts.append(Part(body, c, spec=.3, rough=.5, tex="wood"))
        parts.append(Part(lambda p: np.maximum(body(p) - .004, union([np.abs(p[:, 1] - y) - .01 for y in (.33, .66)])), darker(c, .65)))
        parts.append(Part(lambda p: spheres(p, [(0, y, -D - .02) for y in (.17, .5, .83)], .04), tuple(P.c3), spec=.9, rough=.2))
        return parts
    parts.append(Part(lambda p: slab(p, (0, .5, 0), (W, .5, .4), .03), c, spec=.3, rough=.5))
    return parts


# ================================================================ bag
BAG_ASPECT = dict(sack=.75, duffel=2.0, tote=.85, backpack=.75, handbag=1.15, purse=1.2, wallet=1.4, satchel=1.2, sleeping=1.3, pouch=.9)


@family("bag", aspect=lambda P: BAG_ASPECT.get(P.kind, 1.0), kind="sack", c2=(60, 40, 30), c3=(200, 170, 70))
def f_bag(P, col, inst=None):
    """kind: sack (burlap, tied neck) duffel tote (paper / shopping bag) backpack handbag purse (kiss-lock) pouch
    (drawstring) wallet satchel sleeping (rolled sleeping bag). col: body; c2: straps / trim; c3: metal."""
    c = tuple(col or (190, 160, 110))
    k = P.kind
    parts = []
    if k in ("sack", "pouch"):
        prof = [(0, 0), (.3, 0), (.36, .1), (.37, .4), (.28, .62), (.13, .72), (.1, .76), (.16, .84), (.2, .95), (.14, 1.0), (0, .98)]
        if k == "pouch":
            prof = [(0, 0), (.32, 0), (.42, .15), (.42, .45), (.3, .62), (.12, .7), (.1, .74), (.2, .86), (.24, 1.0), (0, .96)]
        def body(p):
            ang = np.arctan2(p[:, 2], p[:, 0])
            d = S.lathe(p, prof) - .02 * np.sin(ang * 7) * (p[:, 1] > .7)
            return lumpy(d, p, .04, 5)
        parts.append(Part(body, c, spec=.1, rough=.9, tex="plaster" if k == "sack" else None))
        parts.append(Part(lambda p: S.torus(p, V(0, .74, 0), .11, .03), tuple(P.c2), spec=.2, rough=.8))
        return parts
    if k == "duffel":
        L, R = .95, .4
        body = lambda p: S.capsule(p, (-L + R * .8, R, 0), (L - R * .8, R, 0), R) * 1.0
        def body2(p):
            q = p.copy()
            return np.maximum(S.rbox(p, V(0, R, 0), (L, R * .95, R), R * .9), 0 * q[:, 0] - 1)
        parts.append(Part(body2, c, spec=.3, rough=.6))
        parts.append(Part(lambda p: np.maximum(body2(p) - .006, union([np.abs(p[:, 0] - sx * (L - .12)) - .03 for sx in (-1, 1)])), tuple(P.c2), spec=.3, rough=.6))
        parts.append(Part(lambda p: np.maximum(body2(p) - .006, np.maximum(np.abs(p[:, 2]) - .02, R - p[:, 1])), (60, 60, 65), spec=.6, rough=.3))   # zip
        handles = lambda p: union([S.torus(p[:, [0, 2, 1]] - V(sx * .25, sz * .1, 0) * 0 - V(sx * .25, 0, 2 * R - .02), V(0, 0, 0), .16, .025) for sx in (-1, 1) for sz in (0,)])
        parts.append(Part(lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, 0, 2 * R - .04), V(0, 0, 0), .2, .03), -(p[:, 1] - 2 * R + .04)), tuple(P.c2), spec=.3, rough=.6))
        return scale_parts(parts, 1 / (2 * R + .2))
    if k == "tote":
        W, D, H = .4, .2, .75
        body = lambda p: S.extrude2d(p[:, [0, 1, 2]], [(-W * .9, 0), (W * .9, 0), (W, H), (-W, H)], D) - .005
        parts.append(Part(body, c, spec=.15, rough=.75))
        parts.append(Part(lambda p: np.maximum(body(p) - .004, H - .12 - p[:, 1]), darker(c, .85), spec=.15, rough=.75))
        hd = lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, -D + .02, H), V(0, 0, 0), .16, .015), H - p[:, 1])
        hd2 = lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, D - .02, H), V(0, 0, 0), .16, .015), H - p[:, 1])
        parts.append(Part(lambda p: np.minimum(hd(p), hd2(p)), tuple(P.c2), spec=.2, rough=.7))
        return scale_parts(parts, 1 / (H + .18))
    if k == "backpack":
        body = lambda p: S.smin(slab(p, (0, .45, 0), (.33, .43, .17), .15), S.ellipsoid(p, V(0, .82, 0), V(.33, .15, .17)), .08)
        pocket = lambda p: slab(p, (0, .3, -.17), (.25, .2, .07), .07)
        parts.append(Part(body, c, spec=.3, rough=.6))
        parts.append(Part(pocket, darker(c, .85), spec=.3, rough=.6))
        parts.append(Part(lambda p: np.maximum(pocket(p) - .004, np.abs(p[:, 1] - .44) - .012), tuple(P.c2), spec=.6, rough=.3))
        parts.append(Part(lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, .02, .98), V(0, 0, 0), .08, .02), .98 - p[:, 1]), tuple(P.c2), spec=.3, rough=.6))
        parts.append(Part(lambda p: union([S.capsule(p, (sx * .2, .85, .17), (sx * .24, .2, .22), .035) for sx in (-1, 1)]), tuple(P.c2), spec=.3, rough=.6))
        return scale_parts(parts, 1 / 1.08)
    if k in ("handbag", "purse", "satchel"):
        W = .52 if k != "purse" else .5
        H = .62 if k != "purse" else .5
        D = .17
        body = lambda p: S.extrude2d(p, [(-W, .0), (W, .0), (W * .82, H), (-W * .82, H)], D - .06) - .06 if k == "handbag" else slab(p, (0, H / 2, 0), (W, H / 2, D), .08)
        parts.append(Part(body, c, spec=.55, rough=.3))
        if k == "satchel":
            flap = lambda p: slab(p, (0, H * .7, -D - .01), (W - .02, H * .32, .02), .03)
            parts.append(Part(flap, darker(c, .9), spec=.5, rough=.35))
            parts.append(Part(lambda p: union([slab(p, (sx * W * .45, H * .45, -D - .04), (.05, .06, .015), .01) for sx in (-1, 1)]), tuple(P.c3), spec=.9, rough=.2))
            parts.append(Part(lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, 0, H * .7), V(0, 0, 0), W + .03, .025), H * .7 - p[:, 1]), tuple(P.c2), spec=.4, rough=.4))
            return scale_parts(parts, 1 / (H * .7 + W + .06))
        if k == "purse":   # rule: a kiss-lock clasp: a metal bar along the top with two balls
            parts.append(Part(lambda p: np.minimum(S.capsule(p, (-W * .85, H, 0), (W * .85, H, 0), .03),
                                                   spheres(p, [(-.06, H + .07, 0), (.06, H + .07, 0)], .045)), tuple(P.c3), spec=.95, rough=.15))
            return scale_parts(parts, 1 / (H + .12))
        parts.append(Part(lambda p: slab(p, (0, H * .62, -D - .01), (W * .75, H * .2, .02), .03), darker(c, .85), spec=.5, rough=.35))
        parts.append(Part(lambda p: slab(p, (0, H * .45, -D - .035), (.05, .04, .015), .01), tuple(P.c3), spec=.95, rough=.15))
        parts.append(Part(lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, 0, H), V(0, 0, 0), W * .55, .03), H - p[:, 1]), tuple(P.c2), spec=.5, rough=.35))
        return scale_parts(parts, 1 / (H + W * .55 + .03))
    if k == "wallet":
        # rule: a wallet stands like a small book: stitched leather, cards poking out of the top, a snap tab
        W, H, T = .62, .4, .07
        body = lambda p: slab(p, (0, H, 0), (W, H, T), .06)
        parts.append(Part(body, c, spec=.45, rough=.35))
        parts.append(Part(lambda p: np.minimum(slab(p, (-.15, 2 * H + .02, .02), (.3, .1, .012), .02), slab(p, (.12, 2 * H, .035), (.3, .1, .012), .02)),
                          (70, 130, 210), spec=.7, rough=.2))
        parts.append(Part(lambda p: slab(p, (.05, 2 * H - .02, .0), (.3, .1, .012), .02), (230, 190, 70), spec=.7, rough=.2))
        parts.append(Part(lambda p: np.maximum(body(p) - .003, np.abs(np.maximum(np.abs(p[:, 0]) - W + .06, np.abs(p[:, 1] - H) - H + .06)) - .007), lighter(c, .45), spec=.3, rough=.5))
        parts.append(Part(lambda p: slab(p, (W - .12, H, -T - .01), (.14, .1, .02), .04), darker(c, .8), spec=.45, rough=.35))
        parts.append(Part(lambda p: S.sphere(p, V(W - .08, H, -T - .03), .035), tuple(P.c3), spec=.95, rough=.15))
        return scale_parts(parts, 1 / (2 * H + .12))
    if k == "sleeping":
        # rule: a rolled sleeping bag shows its spiral end; turned so the side shows too
        R = .5
        fr = lambda p: S.rot_y(p, .7)
        roll = lambda p: (lambda q: S.cylinder(np.stack([q[:, 0], q[:, 2], q[:, 1] - R], -1), V(0, 0, 0), R, .55, .15))(fr(p))
        parts.append(Part(roll, c, spec=.4, rough=.4))
        def spiral(p):
            q = fr(p)
            r = np.sqrt(q[:, 0] ** 2 + (q[:, 1] - R) ** 2)
            ang = np.arctan2(q[:, 1] - R, q[:, 0])
            sp = np.abs(((r - .09 * ang / math.pi) % .18) - .09)
            return np.maximum(roll(p) - .006, np.maximum(sp - .012, .5 - np.abs(q[:, 2])))
        parts.append(Part(spiral, darker(c, .55), spec=.4, rough=.4))
        parts.append(Part(lambda p: np.maximum(roll(p) - .01, (lambda q: union([np.abs(q[:, 2] - sz * .3) - .04 for sz in (-1, 1)]))(fr(p))), tuple(P.c2), spec=.3, rough=.5))
        return parts
    return parts


# ================================================================ soft things
CUSHION_ASPECT = dict(pillow=1.3, folded=1.4, rug=1.4, mattress=2.2, beanbag=1.2, mat=.6, blanket=1.4, quilt=1.4, spread=3.0)


@family("cushion", aspect=lambda P: CUSHION_ASPECT.get(P.kind, 1.3), kind="pillow", pattern=None, c2=(250, 250, 248), n=3)
def f_cushion(P, col, inst=None):
    """kind: pillow (upright, puffy, pinched corners) folded (stack of folded towels / blankets) blanket rug (hanging,
    fringed, medallion) quilt mattress beanbag mat (rolled exercise mat). col: fabric; c2: second colour; pattern:
    None stripes checker spots bands."""
    c = tuple(col or (220, 200, 170))
    k = P.kind
    c2 = tuple(P.c2)
    pat = (P.pattern, c2, 1.5) if P.pattern else None
    parts = []
    if k == "pillow":
        a, b, t = .6, .42, .2
        def pil(p):
            q = p - V(0, b + .02, 0)
            x, y = q[:, 0] / a, q[:, 1] / b
            # rule: a pillow is fat in the middle and pinched at the corners (thickness falls off toward the edges)
            sup = (np.abs(x) ** 4 + np.abs(y) ** 4) ** .25
            th = t * np.sqrt(np.clip(1 - x * x, 0, 1) * np.clip(1 - y * y, 0, 1)) + .02
            d2 = (sup - 1) * min(a, b)
            return np.maximum(d2, np.abs(q[:, 2]) - th) * .6
        parts.append(Part(lambda p: pil(rot_x(p - V(0, 0, 0), .08)), c, spec=.15, rough=.8, tex="fur" if not pat else None, pat=pat))
        return scale_parts(parts, 1 / (2 * b + .06))
    if k in ("folded", "blanket", "quilt"):
        n = max(1, int(P.n))
        H = .9 / n
        cols = [c, c2, c] if k == "folded" else [c] * n
        for i in range(n):
            y = H * (i + .5)
            w = .66 - .02 * (i % 2)
            fn = (lambda y, w: lambda p: slab(p, (0, y, 0), (w, H / 2 - .005, .45), H / 2 - .02))(y, w)
            pt = ("bands", lighter(cols[i], .5), 2.5) if k == "folded" and i % 2 == 0 else (("checker", c2, 2.2) if k == "quilt" else pat)
            parts.append(Part(fn, cols[i], spec=.1, rough=.85, tex="fur" if k != "quilt" else None, pat=pt))
        return scale_parts(parts, 1 / .9)
    if k == "spread":
        # rule (language shift 3): a picnic blanket spread flat on the grass: a thin cloth (model height 1 = the
        # sitting height above it, so the cloth is a sliver at the bottom), gingham bands of the colour over white
        W, D, T = 1.45, 1.1, .025
        cloth = lambda p: slab(p, (0, T, 0), (W, T, D), .01) - .006 * np.sin(p[:, 0] * 9) * np.sin(p[:, 2] * 7)
        parts.append(Part(cloth, (248, 246, 240), spec=.05, rough=.95, tex="fur"))
        parts.append(Part(lambda p: np.maximum(cloth(p) - .002, np.minimum(np.abs(np.sin(p[:, 0] * 8)), np.abs(np.sin(p[:, 2] * 8))) - .5),
                          c, spec=.05, rough=.95))
        return parts
    if k == "rug":
        # rule: a rug shown hanging / propped: patterned field, a border, a central medallion, fringe at the ends
        W, H, T = .62, .45, .02
        fr = lambda p: rot_x(p, .12)
        body = lambda p: slab(fr(p), (0, H + .06, 0), (W, H, T), .01)
        parts.append(Part(body, c, spec=.1, rough=.9, tex="fur"))
        paint = lambda f, colr: parts.append(Part(lambda p: np.maximum(body(p) - .003, (lambda q: f(q[:, 0], q[:, 1] - H - .06))(fr(p))), colr, spec=.1, rough=.9))
        paint(lambda x, y: -np.maximum(np.abs(x) - W + .07, np.abs(y) - H + .07) + 0 * x, c2 if c2 != (250, 250, 248) else (40, 50, 100))
        paint(lambda x, y: (np.abs(x) / .3 + np.abs(y) / .22 - 1) * .18, c2 if c2 != (250, 250, 248) else (40, 50, 100))
        paint(lambda x, y: (np.abs(x) / .16 + np.abs(y) / .11 - 1) * .1, (235, 200, 120))
        fringe = [((x, .06, 0), (x, 0, -.01)) for x in np.linspace(-W + .03, W - .03, 14)] + \
                 [((x, 2 * H + .06, .02 * 0), (x, 2 * H + .12, .03)) for x in np.linspace(-W + .03, W - .03, 14)]
        parts.append(Part(lambda p: caps(fr(p), fringe, .012), (240, 230, 210), rough=.9))
        return scale_parts(parts, 1 / (2 * H + .13))
    if k == "mattress":
        W, H, D = 1.08, .5, .7
        body = lambda p: slab(p, (0, H, 0), (W, H - .02, D), .12)
        parts.append(Part(body, c, spec=.2, rough=.7))
        tufts = [(x, y, -D - .0) for x in np.linspace(-.85, .85, 6) for y in (.35, .65)]
        parts.append(Part(lambda p: np.maximum(body(p) - .004, union([np.abs(p[:, 1] - y) - .015 for y in (.06, .94)])), c2, spec=.3, rough=.5))
        parts.append(Part(lambda p: spheres(p, tufts, .025), darker(c, .8), spec=.3, rough=.6))
        return scale_parts(parts, 1 / (2 * H))
    if k == "beanbag":
        parts.append(Part(lambda p: lumpy(S.smin(S.ellipsoid(p, V(0, .3, 0), V(.6, .32, .55)), S.ellipsoid(p, V(.05, .65, .12), V(.35, .35, .35)), .25), p, .06, 3),
                          c, spec=.4, rough=.4, pat=pat))
        return parts
    if k == "mat":
        R = .3
        roll = lambda p: S.cylinder(p, V(0, .5, 0), R, .5, .05)
        parts.append(Part(roll, c, spec=.3, rough=.6))
        def spiral(p):
            r = np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2)
            ang = np.arctan2(p[:, 2], p[:, 0])
            sp = np.abs(((r - .05 * ang / math.pi) % .1) - .05)
            return np.maximum(roll(p) - .005, np.maximum(sp - .008, .95 - p[:, 1]))
        parts.append(Part(spiral, darker(c, .65), spec=.3, rough=.6))
        parts.append(Part(lambda p: np.maximum(roll(p) - .008, union([np.abs(p[:, 1] - y) - .03 for y in (.25, .75)])), c2 if c2 != (250, 250, 248) else (40, 40, 45)))
        return parts
    return parts


# ================================================================ ball
@family("ball", aspect=lambda P: 1.0 if P.sport not in ("football", "rugby") else 1.5, sport="plain", c2=(250, 250, 250), tee=0)
def f_ball(P, col, inst=None):
    """sport: plain soccer basketball tennis baseball football rugby volleyball golf bowling beach billiard marble.
    col: main colour (leather, felt, rubber); c2: second colour (patches, seams, stripes)."""
    sp = P.sport
    defaults = dict(soccer=(250, 250, 250), basketball=(225, 110, 40), tennis=(205, 225, 60), baseball=(250, 248, 240),
                    football=(140, 75, 40), rugby=(245, 240, 230), volleyball=(250, 250, 250), golf=(250, 250, 250),
                    bowling=(40, 50, 110), beach=(250, 250, 250), billiard=(230, 190, 40), marble=(80, 150, 220), plain=(210, 60, 60))
    c = tuple(col or defaults.get(sp, (210, 60, 60)))
    R = .5
    C = V(0, R, 0)
    parts = []
    if sp in ("football", "rugby"):
        A = .75
        body = lambda p: S.ellipsoid(S.rot_y(p, .25), V(0, R, 0), V(A, R * .98, R * .98))
        parts.append(Part(body, c, spec=.4, rough=.5, tex="pores"))
        if sp == "football":   # white laces along the top
            segs = [((x, .99, -.06), (x, .99, .06)) for x in np.linspace(-.2, .2, 6)] + [((-.25, .985, 0), (.25, .985, 0))]
            parts.append(Part(lambda p: caps(S.rot_y(p, .25), segs, .02), (250, 250, 250), spec=.3, rough=.5))
            parts.append(Part(lambda p: np.maximum(body(p) - .004, (lambda q: np.abs(np.abs(q[:, 0]) - .5) - .035)(S.rot_y(p, .25))), (250, 250, 250), spec=.3, rough=.5))
        else:
            parts.append(Part(lambda p: np.maximum(body(p) - .004, (lambda q: np.abs(np.abs(q[:, 0]) - .3) - .06)(S.rot_y(p, .25))), tuple(P.c2) if P.c2 != (250, 250, 250) else (200, 40, 40), spec=.3, rough=.5))
        return parts
    ball = lambda p: S.sphere(p, C, R)
    tex = {"tennis": "fur", "golf": None, "basketball": "pores", "baseball": "pores"}.get(sp)
    sh = {"bowling": (1.0, .08), "billiard": (1.0, .05), "marble": (1.0, .03), "beach": (.7, .2), "golf": (.6, .3)}.get(sp, (.35, .5))
    if sp == "golf":
        ball = lambda p: S.sphere(p, C, R) + .012 * (np.sin(p[:, 0] * 60) * np.sin(p[:, 1] * 60) * np.sin(p[:, 2] * 60) > .3)
    parts.append(Part(ball, c, spec=sh[0], rough=sh[1], tex=tex))
    def paint(f, colr, **kw):
        parts.append(Part(lambda p: np.maximum(S.sphere(p, C, R + .004), (lambda q: f(q / R))(p - C)), colr, spec=kw.get("spec", sh[0]), rough=kw.get("rough", sh[1])))
    c2 = tuple(P.c2)
    if sp == "soccer":
        # rule: black pentagons at the 12 icosahedron vertices
        g = (1 + 5 ** .5) / 2
        vs = []
        for a, b in ((1, g), (-1, g), (1, -g), (-1, -g)):
            vs += [(0, a, b), (a, b, 0), (b, 0, a)]
        vs = np.array(vs, np.float32)
        vs /= np.linalg.norm(vs, axis=1, keepdims=True)
        vs = vs @ np.array([[math.cos(.4), 0, math.sin(.4)], [0, 1, 0], [-math.sin(.4), 0, math.cos(.4)]], np.float32)
        paint(lambda q: (.935 - (q / np.maximum(S.length(q), 1e-6)[:, None] @ vs.T).max(1)) * 1.5, (30, 30, 35), spec=.5, rough=.35)
    elif sp == "basketball":
        paint(lambda q: union([np.abs(q[:, 0]) - .025, np.abs(q[:, 1]) - .025, np.abs(np.abs(q[:, 0] + .0) - .75 + .45 * q[:, 1] ** 2) - .025 + (np.abs(q[:, 2]) < 0) * 1.0]),
              (35, 25, 20), spec=.3, rough=.6)
    elif sp in ("tennis", "baseball"):
        seam = lambda q: np.abs(q[:, 1] - .5 * np.cos(2 * np.arctan2(q[:, 2], q[:, 0]) + .6)) - (.04 if sp == "tennis" else .025)
        paint(seam, (250, 250, 250) if sp == "tennis" else (200, 40, 40), spec=.3, rough=.6)
    elif sp == "volleyball":
        ax = np.abs
        paint(lambda q: np.maximum(np.maximum(ax(q[:, 1]) - ax(q[:, 0]), ax(q[:, 2]) - ax(q[:, 0])), ax(q[:, 1]) - .33), (40, 90, 190))
        paint(lambda q: np.maximum(np.maximum(ax(q[:, 0]) - ax(q[:, 1]), ax(q[:, 2]) - ax(q[:, 1])), ax(q[:, 2]) - .33), (245, 200, 40))
    elif sp == "beach":
        cols = [(220, 50, 50), (245, 200, 40), (40, 110, 210)]
        for i, cc in enumerate(cols):
            paint((lambda i: lambda q: (np.abs(((np.arctan2(q[:, 2], q[:, 0]) - i * math.pi / 3) % (math.pi)) - math.pi / 6 - 0) - math.pi / 12) * .5 * 0 +
                   np.abs((((np.arctan2(q[:, 2], q[:, 0]) - i * 2 * math.pi / 6) % (2 * math.pi / 2))) - math.pi / 6) - math.pi / 12)(i), cc)
        paint(lambda q: np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - .15, (250, 250, 250))
    elif sp == "bowling":
        holes = [(-.12, .45), (.12, .45), (0, .2)]
        parts[0] = Part(lambda p: np.maximum(S.sphere(p, C, R), -union([S.capsule(p, (x * R, R + y * R, -R * .5), (x * R, R + y * R * 1.05, -R * 1.2), .075) for x, y in holes])),
                        c, spec=1.0, rough=.08, pat=("patches", lighter(c, .25), 1.2))
    elif sp == "billiard":
        paint(lambda q: np.sqrt(q[:, 0] ** 2 + (q[:, 1] - .15) ** 2) - .42 + (q[:, 2] > 0) * 2.0, (250, 250, 250), spec=1.0, rough=.05)
        paint(lambda q: np.maximum(np.abs(q[:, 0]) - .05, np.abs(q[:, 1] - .15) - .2) + (q[:, 2] > 0) * 2.0, (20, 20, 20), spec=1.0, rough=.05)
    elif sp == "marble":
        paint(lambda q: np.abs(q[:, 1] - .35 * np.sin(q[:, 0] * 3 + q[:, 2] * 2)) - .12, c2 if c2 != (250, 250, 250) else (250, 240, 120), spec=1.0, rough=.03)
    elif sp == "plain":
        paint(lambda q: np.abs(q[:, 1]) - .12, c2, spec=.4, rough=.4)
    return parts


# ================================================================ sports gear
GEAR_ASPECT = dict(racket=.5, paddle=.62, club=.45, stick=.55, bat=.3, dumbbell=1.9, barbell=3.5, kettlebell=.8, glove=.8,
                   puck=1.6, shuttlecock=.6, skates=1.2, hoop=1.0, weight=1.0, cue=.3, net=1.6, helmet=1.1)


@family("gear", aspect=lambda P: GEAR_ASPECT.get(P.kind, .6), kind="racket", c2=(240, 240, 240))
def f_gear(P, col, inst=None):
    """kind: racket paddle club (golf) stick (hockey) bat (cricket) dumbbell barbell kettlebell weight (plate) glove
    (boxing) puck shuttlecock cue. col: main colour (frame, plates, glove); c2: second (strings, grip, rubber)."""
    k = P.kind
    c = tuple(col or {"racket": (40, 90, 180), "paddle": (200, 40, 40), "club": (180, 185, 195), "stick": (190, 145, 90),
                      "bat": (225, 200, 150), "dumbbell": (60, 60, 65), "barbell": (40, 40, 45), "kettlebell": (45, 45, 50),
                      "glove": (200, 30, 35), "puck": (25, 25, 28), "shuttlecock": (250, 250, 250), "weight": (40, 40, 45),
                      "cue": (190, 140, 80)}.get(k, (120, 120, 130)))
    c2 = tuple(P.c2)
    parts = []
    if k == "racket":
        cy, a, b = .7, .2, .28
        ring = lambda p: (lambda q: np.maximum(np.abs((np.sqrt((q[:, 0] / a) ** 2 + ((q[:, 1] - cy) / b) ** 2) - 1) * a) - .025, np.abs(q[:, 2]) - .02))(p) * .9
        parts.append(Part(lambda p: np.minimum(ring(p), np.minimum(S.capsule(p, (0, cy - b, 0), (0, .22, 0), .025), S.capsule(p, (0, .22, 0), (0, .02, 0), .033))), c, spec=.7, rough=.25))
        def strings(p):
            inside = (np.sqrt((p[:, 0] / a) ** 2 + ((p[:, 1] - cy) / b) ** 2) - 1) * a
            g = np.minimum(np.abs(((p[:, 0] + 10) % .05) - .025), np.abs(((p[:, 1] + 10) % .05) - .025))
            return np.maximum(np.maximum(inside, np.abs(p[:, 2]) - .004), g - .004)
        parts.append(Part(strings, c2, spec=.3, rough=.5))
        parts.append(Part(lambda p: S.capsule(p, (0, .2, 0), (0, .01, 0), .036), (40, 40, 40), rough=.7))
        return scale_parts(parts, 1 / (cy + b + .03))
    if k == "paddle":
        parts.append(Part(lambda p: S.cylinder(p[:, [0, 2, 1]], V(0, 0, .62), .3, .02, .01), c, spec=.3, rough=.6))
        parts.append(Part(lambda p: S.cylinder(p[:, [0, 2, 1]], V(0, .025, .62), .3, .008, .005), (30, 30, 30), spec=.3, rough=.6))
        parts.append(Part(lambda p: slab(p, (0, .18, 0), (.045, .18, .03), .02), (190, 145, 90), spec=.3, rough=.6, tex="wood"))
        return scale_parts(parts, 1 / .92)
    if k in ("club", "stick", "cue"):
        if k == "club":
            parts.append(Part(lambda p: S.capsule(p, (.0, 1.0, 0), (.08, .08, 0), .014), c, spec=.9, rough=.15))
            parts.append(Part(lambda p: S.capsule(p, (.0, 1.0, 0), (.015, .75, 0), .024), (30, 30, 30), rough=.7))
            parts.append(Part(lambda p: slab(rot_z(p - V(.14, .05, 0), .1), (0, 0, 0), (.1, .045, .03), .03), c, spec=.9, rough=.15))
            return parts
        if k == "cue":
            parts.append(Part(lambda p: S.capsule(p, (0, .0, 0), (0, 1.0, 0), .012 + .02 * np.clip(1 - p[:, 1], 0, 1)), c, spec=.6, rough=.3, tex="wood"))
            parts.append(Part(lambda p: S.capsule(p, (0, .0, 0), (0, .3, 0), .034 - .01 * np.clip(p[:, 1] / .3, 0, 1)), (30, 30, 35), spec=.5, rough=.3))
            return parts
        parts.append(Part(lambda p: S.capsule(p, (-.08, 1.0, 0), (.0, .1, 0), .025), c, spec=.4, rough=.5, tex="wood"))
        parts.append(Part(lambda p: (lambda q: slab(q, (.12, .05, 0), (.17, .05, .015), .015))(rot_z(p - V(0, 0, 0), -.08)), c, spec=.4, rough=.5, tex="wood"))
        parts.append(Part(lambda p: S.capsule(p, (-.08, 1.0, 0), (-.065, .85, 0), .03), (30, 30, 35), rough=.7))
        return parts
    if k == "bat":
        parts.append(Part(lambda p: slab(p, (0, .32, 0), (.13, .32, .04), .03), c, spec=.4, rough=.5, tex="wood"))
        parts.append(Part(lambda p: S.capsule(p, (0, .62, 0), (0, 1.0, 0), .035), (40, 40, 45), rough=.7))
        return parts
    if k in ("dumbbell", "barbell"):
        L = .85 if k == "dumbbell" else 1.7
        R = .5
        bar = lambda p: S.capsule(p, (-L, R, 0), (L, R, 0), .05 if k == "dumbbell" else .035)
        parts.append(Part(bar, (190, 195, 200), spec=.9, rough=.15))
        xs = [.55, .7] if k == "dumbbell" else [1.15, 1.3, 1.42]
        rs = [R, R * .9] if k == "dumbbell" else [R, R, R * .8]
        def plates(p):
            ds = []
            for sx in (-1, 1):
                for x, r in zip(xs, rs):
                    ds.append(S.cylinder(np.stack([p[:, 1] - R, p[:, 0] - sx * x, p[:, 2]], -1), V(0, 0, 0), r, .065, .02))
            return union(ds)
        parts.append(Part(plates, c, spec=.5, rough=.35))
        return parts
    if k == "kettlebell":
        parts.append(Part(lambda p: np.maximum(S.sphere(p, V(0, .38, 0), .38), -p[:, 1] + .02), c, spec=.6, rough=.3))
        parts.append(Part(lambda p: np.maximum(S.torus(p[:, [0, 2, 1]] - V(0, 0, .66), V(0, 0, 0), .22, .05), .6 - p[:, 1]), c, k=.03, spec=.6, rough=.3))
        return scale_parts(parts, 1 / .94)
    if k == "weight":
        parts.append(Part(lambda p: np.maximum(S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), .5, .06, .03), -S.cylinder(p[:, [0, 2, 1]], V(0, 0, .5), .06, .2)), c, spec=.5, rough=.35))
        return parts
    if k == "glove":
        body = lambda p: S.smin(S.ellipsoid(p, V(0, .62, 0), V(.33, .36, .28)), S.ellipsoid(p, V(-.25, .55, -.12), V(.11, .17, .11)), .06)
        parts.append(Part(body, c, spec=.8, rough=.2))
        parts.append(Part(lambda p: S.cylinder(p, V(0, .17, 0), .22, .17, .06), c2 if c2 != (240, 240, 240) else (250, 250, 250), spec=.6, rough=.3))
        return scale_parts(parts, 1 / .98)
    if k == "puck":
        parts.append(Part(lambda p: S.cylinder(p, V(0, .5, 0), .78, .5, .06), c, spec=.4, rough=.5))
        return parts
    if k == "shuttlecock":
        parts.append(Part(lambda p: np.maximum(S.sphere(p, V(0, .15, 0), .15), p[:, 1] - .18), c2 if c2 != (240, 240, 240) else (240, 230, 210), spec=.3, rough=.6))
        cone = lambda p: (lambda r, y: np.maximum(np.abs(r - (.12 + .2 * (y - .18) / .8)) - .012, np.maximum(.18 - y, y - .98)))(np.sqrt(p[:, 0] ** 2 + p[:, 2] ** 2), p[:, 1]) * .8
        parts.append(Part(cone, c, spec=.2, rough=.7))
        return parts
    parts.append(Part(lambda p: S.capsule(p, (0, .05, 0), (0, .95, 0), .05), c))
    return parts


# ================================================================ toys
TOY_ASPECT = dict(blocks=1.0, die=1.0, yoyo=.6, top=.8, doll=.5, duck=1.1, rattle=.5, robot=.8, jigsaw=1.0, figure=.45,
                  pinwheel=.6, drum=1.0, tops=.8, dominoes=1.3)


@family("toy", aspect=lambda P: TOY_ASPECT.get(P.kind, 1.0), kind="blocks", c2=(250, 250, 250))
def f_toy(P, col, inst=None):
    """kind: blocks (stacked letter blocks) die yoyo top (spinning top) doll duck (rubber duck) rattle robot jigsaw
    (piece) figure (glossy figurine) drum dominoes. col: main colour; c2: second colour."""
    k = P.kind
    c = tuple(col or {"blocks": (200, 50, 50), "die": (250, 250, 250), "yoyo": (210, 40, 50), "top": (220, 60, 60),
                      "doll": (220, 90, 120), "duck": (250, 210, 40), "rattle": (240, 120, 160), "robot": (170, 175, 185),
                      "jigsaw": (70, 140, 210), "figure": (245, 245, 240), "drum": (210, 50, 50), "dominoes": (250, 248, 240)}.get(k, (200, 60, 60)))
    c2 = tuple(P.c2)
    parts = []
    if k == "blocks":
        cubes = [(-.27, .17, 0, .0, c), (.13, .17, -.05, .3, PALETTE[1]), (.42, .17, .2, -.2, PALETTE[2]), (-.08, .51, .0, .5, PALETTE[3]),
                 (.02, .85, -.02, .15, PALETTE[2] if c != PALETTE[2] else PALETTE[0])]
        for x, y, z, a, cc in cubes:
            fr = (lambda x, y, z, a: lambda p: S.rot_y(p - V(x, y, z), a))(x, y, z, a)
            cube = (lambda fr: lambda p: slab(fr(p), (0, 0, 0), (.16, .16, .16), .025))(fr)
            parts.append(Part(cube, cc, spec=.5, rough=.35, tex="wood"))
            # rule: each block has a raised letter-panel on its faces
            parts.append(Part((lambda fr, cube: lambda p: np.maximum(cube(p) - .006, (lambda q: np.maximum(np.minimum(np.abs(q[:, 0]), np.abs(q[:, 2])) - .1 + 0 * q[:, 1],
                                                                                                          np.abs(q[:, 1]) - .1))(fr(p))))(fr, cube),
                              lighter(cc, .6), spec=.5, rough=.35))
        return scale_parts(parts, 1 / 1.01)
    if k == "die":
        cube = lambda p: slab(S.rot_y(p, .5), (0, .5, 0), (.5, .5, .5), .1)
        parts.append(Part(cube, c, spec=.7, rough=.2))
        q0 = lambda p: S.rot_y(p, .5)
        pips = [(0, .5, -.5)] + [(sx * .25, .5 + sy * .25, .5 * 0 + -.0) for sx, sy in ()] + \
               [(.5, .5 + .25, .25), (.5, .5, 0), (.5, .25, -.25)] + [(x, 1.0, z) for x, z in ((-.25, -.25), (.25, .25), (-.25, .25), (.25, -.25))]
        pips = [(0, .5, -.5), (.5, .75, .25), (.5, .5, 0), (.5, .25, -.25), (-.25, 1.0, -.25), (.25, 1.0, .25), (-.25, 1.0, .25), (.25, 1.0, -.25)]
        parts.append(Part(lambda p: np.maximum(spheres(q0(p), pips, .09), cube(p) - .004), c2 if c2 != (250, 250, 250) else (25, 25, 30), spec=.6, rough=.3))
        return parts
    if k == "yoyo":
        disc = lambda p, z: S.cylinder(np.stack([p[:, 0], p[:, 2] - z, p[:, 1] - .3], -1), V(0, 0, 0), .28, .08, .06)
        parts.append(Part(lambda p: np.minimum(disc(p, -.1), disc(p, .1)), c, spec=.9, rough=.12))
        parts.append(Part(lambda p: S.cylinder(np.stack([p[:, 0], p[:, 2], p[:, 1] - .3], -1), V(0, 0, 0), .08, .05), c2, spec=.6, rough=.3))
        parts.append(Part(lambda p: S.capsule(p, (0, .3, 0), (0, 1.0, 0), .008), (240, 235, 220)))
        return parts
    if k == "top":
        prof = [(0, 0), (.08, .06), (.35, .32), (.4, .42), (.3, .5), (.06, .56), (.04, .9), (0, .92)]
        parts.append(Part(lambda p: S.lathe(p, prof), c, spec=.8, rough=.15, pat=("bands", c2 if c2 != (250, 250, 250) else (250, 220, 60), 1.4)))
        return scale_parts(parts, 1 / .92)
    if k in ("doll", "figure"):
        skin = (240, 205, 180) if k == "doll" else c
        dress = lambda p: S.cone(p, V(0, 0, 0), .24, .62) * .8
        parts.append(Part(lambda p: np.maximum(dress(p), p[:, 1] - .52), c, spec=.4, rough=.5))
        parts.append(Part(lambda p: np.minimum(S.sphere(p, V(0, .7, 0), .16), S.capsule(p, (-.13, .48, 0), (-.18, .3, -.03), .035)), skin, spec=.5, rough=.4))
        parts.append(Part(lambda p: S.capsule(p, (.13, .48, 0), (.18, .3, -.03), .035), skin, spec=.5, rough=.4))
        parts.append(Part(lambda p: np.maximum(S.sphere(p, V(0, .74, .03), .175), -(p[:, 1] - .72) + p[:, 2] * -.3) if k == "doll" else S.sphere(p, V(0, .7, 0), 0.0) + 10,
                          (110, 65, 35), spec=.3, rough=.7, tex="fur"))
        if k == "doll":
            parts.append(Part(lambda p: spheres(p, [(-.055, .72, -.145), (.055, .72, -.145)], .025), (30, 30, 40), spec=1.0, rough=.05))
        return scale_parts(parts, 1 / .88)
    if k == "duck":
        parts.append(Part(lambda p: S.smin(S.ellipsoid(p, V(-.05, .3, 0), V(.45, .3, .33)), S.sphere(p, V(.22, .72, 0), .22), .1), c, spec=.8, rough=.15))
        parts.append(Part(lambda p: S.ellipsoid(p, V(.45, .67, 0), V(.12, .05, .1)), (240, 120, 30), spec=.8, rough=.2))
        parts.append(Part(lambda p: spheres(p, [(.3, .8, -.17), (.3, .8, .17)], .035), (20, 20, 25), spec=1, rough=.05))
        parts.append(Part(lambda p: S.ellipsoid(p, V(-.42, .5, 0), V(.12, .12, .08)), c, k=.05, spec=.8, rough=.15))
        return scale_parts(parts, 1 / .95)
    if k == "rattle":
        parts.append(Part(lambda p: S.sphere(p, V(0, .76, 0), .23), c, spec=.8, rough=.15, pat=("bands", c2, 1.2)))
        parts.append(Part(lambda p: np.minimum(S.capsule(p, (0, .55, 0), (0, .08, 0), .05), S.torus(p[:, [0, 2, 1]] - V(0, 0, .06), V(0, 0, 0), .07, .03)), lighter(c, .4), spec=.7, rough=.2))
        return parts
    if k == "robot":
        parts.append(Part(lambda p: slab(p, (0, .38, 0), (.27, .22, .17), .04), c, spec=.9, rough=.15))
        parts.append(Part(lambda p: slab(p, (0, .76, 0), (.2, .14, .15), .04), c, spec=.9, rough=.15))
        parts.append(Part(lambda p: np.minimum(caps(p, [((-.13, .17, 0), (-.13, 0, 0)), ((.13, .17, 0), (.13, 0, 0)), ((-.3, .52, 0), (-.36, .25, 0)), ((.3, .52, 0), (.36, .25, 0)),
                                                           ((0, .9, 0), (0, .99, 0))], .045), S.sphere(p, V(0, .99, 0), .04)), darker(c, .7), spec=.8, rough=.2))
        parts.append(Part(lambda p: spheres(p, [(-.08, .78, -.15), (.08, .78, -.15)], .04), (90, 200, 250), spec=1, rough=.05, emit=.6))
        parts.append(Part(lambda p: slab(p, (0, .4, -.17), (.15, .1, .012), .01), (230, 60, 60), spec=.6, rough=.3))
        return scale_parts(parts, 1 / 1.03)
    if k == "jigsaw":
        def piece(p):
            d = S.rbox(p, V(0, .45, 0), (.36, .36, .04), .01)
            d = np.minimum(d, S.cylinder(np.stack([p[:, 0], p[:, 2], p[:, 1]], -1), V(0, 0, .9), .12, .04, .01))
            d = np.minimum(d, S.cylinder(np.stack([p[:, 0], p[:, 2], p[:, 1]], -1), V(.45, 0, .45), .12, .04, .01))
            d = np.maximum(d, -S.cylinder(np.stack([p[:, 0], p[:, 2], p[:, 1]], -1), V(-.3, 0, .45), .12, .2))
            return d
        parts.append(Part(lambda p: piece(rot_x(p, .15)), c, spec=.4, rough=.4))
        return scale_parts(parts, 1 / 1.03)
    if k == "drum":
        parts.append(Part(lambda p: S.cylinder(p, V(0, .4, 0), .48, .4, .02), c, spec=.6, rough=.3))
        parts.append(Part(lambda p: np.minimum(S.torus(p, V(0, .78, 0), .48, .03), S.torus(p, V(0, .03, 0), .48, .03)), c2 if c2 != (250, 250, 250) else (240, 200, 60), spec=.8, rough=.2))
        zig = [((.48 * math.cos(a), .06 if i % 2 == 0 else .74, .48 * math.sin(a)), (.48 * math.cos(a + .4), .74 if i % 2 == 0 else .06, .48 * math.sin(a + .4))) for i, a in enumerate(np.linspace(math.pi * .5, math.pi * 1.5, 8))]
        parts.append(Part(lambda p: caps(p, zig, .012), (240, 235, 220)))
        parts.append(Part(lambda p: caps(p, [((-.2, .82, -.1), (.35, 1.0, .1)), ((.2, .82, -.1), (-.3, 1.0, .15))], .02), (200, 160, 100), tex="wood"))
        return parts
    if k == "dominoes":
        for i in range(4):
            x = -.55 + i * .36
            a = .0 if i < 3 else .55
            parts.append(Part((lambda x, a: lambda p: slab(rot_z(p - V(x, 0, 0), a), (0, .45, 0), (.1, .45, .05), .02))(x, a), c, spec=.7, rough=.2))
            parts.append(Part((lambda x, a: lambda p: spheres(rot_z(p - V(x, 0, 0), a), [(0, .25, -.05), (0, .65, -.05), (0, .45, -.05)], .025))(x, a), (25, 25, 30), spec=.6, rough=.3))
        return parts
    return parts


# ================================================================ taxonomy
T = Recorder()
# --- publications
T("publication.n.01", "book.n.01", "book.n.02", "trade_book.n.01", "reference_book.n.01", family="book", kind="closed",
  height=.25, setting="table", color=(160, 40, 45), animal=False)
T("reissue.n.01", "edition.n.01", "best_seller.n.01", "paperback_book.n.01", "hardback.n.01", kind="stack", n=3)
T("dictionary.n.01", "encyclopedia.n.01", "atlas.n.02", "wordbook.n.01", kind="closed", color=(40, 60, 120))
T("catalog.n.01", "booklet.n.01", "brochure.n.01", "pamphlet.n.01", kind="magazine", color=(60, 140, 200), height=.28)
T("periodical.n.01", "magazine.n.02", "magazine.n.01", "journal.n.02", "weekly.n.01", "monthly.n.01", "comic_book.n.01", "print_media.n.01", "press.n.02",
  family="book", kind="magazine", color=(210, 60, 70), height=.28, setting="table")
T("comic_book.n.01", color=(240, 200, 50), band=(220, 40, 40))
T("newspaper.n.01", "tabloid.n.02", "daily.n.01", kind="newspaper", color=(232, 230, 222), height=.3)
T("notebook.n.01", "diary.n.02", "album.n.02", "scrapbook.n.01", "sketchbook.n.01", "ledger.n.01", "logbook.n.01",
  family="book", kind="notebook", color=(50, 110, 170))
T("prayer_book.n.01", "bible.n.01", "hymnal.n.01", kind="closed", color=(30, 30, 35), band=(220, 190, 90))

# --- paper & documents (only artifact-rooted senses reach here)
T("document.n.02", "letter.n.01", "record.n.07", family="sheet", kind="letter", height=.25, setting="table", animal=False)
T("map.n.01", "chart.n.02", family="sheet", kind="map", height=.25, setting="table", animal=False)
T("envelope.n.01", "envelope.n.02", "mailer.n.04", family="sheet", kind="envelope", color=(240, 230, 205), height=.12, setting="table", animal=False)
T("poster.n.01", family="sheet", kind="poster", color=(250, 248, 240), c2=(60, 120, 190), height=.6, setting="room", animal=False)
T("greeting_card.n.01", "postcard.n.01", "birthday_card.n.01", "christmas_card.n.01", family="sheet", kind="card", height=.15, setting="table", animal=False)

# --- framed surfaces: art, mirrors, signs, boards, plaques
T("graphic_art.n.01", "painting.n.01", "oil_painting.n.01", "canvas.n.02", "art.n.01", "picture.n.01", "fresco.n.01", "mural.n.01",
  family="framed", content="landscape", stand="lean", color=(175, 130, 60), height=.6, setting="room", animal=False)
T("portrait.n.02", content="portrait")
T("abstraction.n.04", "abstract_art.n.01", content="abstract")
T("canvas.n.02", stand="easel", height=1.6, color=(160, 115, 65))
T("picture_frame.n.01", "frame.n.10", family="framed", content="photo", stand="kickstand", color=(60, 45, 35), height=.25, setting="table", w=.9, h=1.0)
T("mirror.n.01", "looking_glass.n.01", "hand_glass.n.01", family="framed", content="mirror", stand="lean", shape="oval", w=.75, h=1.0, color=(200, 170, 80), height=1.0, setting="room")
T("signboard.n.01", "sign.n.02", "street_sign.n.01", "placard.n.01", family="framed", content="text", stand="post", shape="rect",
  w=1.0, h=.62, border=0, color=(30, 110, 60), c2=(250, 250, 250), height=2.2, setting="street", animal=False)
T("billboard.n.01", stand="posts", w=1.6, h=.7, height=6.0, color=(245, 245, 240), content="abstract", border=.03)
T("street_sign.n.01", color=(30, 110, 60))
T("shingle.n.03", "nameplate.n.01", stand="post")
T("sheet.n.06", "board.n.03", "panel.n.01", family="framed", content="blank", stand="lean", border=0, height=.8, setting="room", animal=False)
T("blackboard.n.01", "chalkboard.n.01", family="framed", content="chalk", stand="easel", color=(150, 105, 60), w=1.3, h=.8, height=1.5, setting="room")
T("whiteboard", family="framed", content="white", stand="easel", color=(190, 190, 195), height=1.5, setting="room", w=1.3, h=.8)
T("bulletin_board.n.02", "pegboard.n.01", family="framed", content="cork", stand="hang", color=(150, 105, 60), height=.8, setting="room")
T("drafting_board.n.01", "drawing_board.n.01", family="framed", content="white", stand="easel", border=.02, color=(200, 160, 110), height=1.2)
T("brass.n.07", family="framed", content="text", stand="kickstand", shape="rect", w=1.0, h=.75, color=(110, 70, 40),
  panel=(205, 165, 75), c2=(70, 50, 20), height=.3, setting="table", animal=False)
T("decoration.n.01", "design.n.04", "emblem.n.01", "motif.n.01", "marking.n.02", family="framed", content="emblem", shape="shield", stand="hang",
  w=.8, h=1.0, color=(200, 170, 70), height=.4, setting="room", animal=False)
T("tile.n.01", "slide.n.01", family="framed", content="blank", border=0, stand="kickstand", height=.15, setting="table")

# --- flags
T("flag.n.01", "national_flag.n.01", "standard.n.06", "battle_flag.n.01", "colors.n.02", family="flag", kind="flag", pattern="hstripes",
  color=(200, 40, 45), height=2.0, setting="field", animal=False)
T("banner.n.01", family="flag", kind="banner", pattern="plain", color=(150, 30, 45), c2=(240, 200, 70), height=1.6)
T("pennant.n.02", "pennon.n.01", family="flag", kind="pennant", pattern="plain", color=(40, 90, 180), height=1.0)
T("bunting flag", family="flag", kind="bunting", height=1.0, setting="field")
T("union_jack.n.01", pattern="cross", color=(30, 50, 130), c2=(220, 40, 45))
T("white_flag.n.01", "flag_of_truce.n.01", pattern="plain", color=(250, 250, 250))
T("american_flag.n.01", "old_glory.n.01", pattern="canton", color=(200, 35, 50), c2=(250, 250, 250), c3=(40, 55, 120))
T("jolly_roger.n.01", "pirate_flag.n.01", pattern="disc", color=(20, 20, 22), c2=(250, 250, 250))

# --- containers: boxes, bags, cases (container.n.01 itself stays with generic lathe)
T("box.n.01", "carton.n.02", "package.n.02", "bundle.n.02", "pack.n.03", "case.n.05", family="box", kind="carton",
  color=(195, 150, 100), height=.4, setting="room", animal=False)
T("crate.n.01", "bin.n.01", family="box", kind="crate", color=(205, 165, 110), height=.5)
T("present.n.02", "gift.n.01", family="box", kind="gift", color=(60, 120, 200), c2=(230, 40, 60), height=.3)
T("chest.n.02", "treasure_chest.n.01", "hope_chest.n.01", "strongbox.n.01", "casket.n.02", "jewel_casket.n.01", family="box",
  kind="chest", color=(130, 80, 45), c3=(200, 170, 70), height=.5)
T("trunk.n.02", "footlocker.n.01", kind="trunk", color=(70, 90, 120), height=.6)
T("baggage.n.01", "bag.n.06", "suitcase.n.01", "valise.n.01", family="box", kind="suitcase", color=(60, 70, 90), height=.7)
T("briefcase.n.01", "attache_case.n.01", "portfolio.n.01", "dispatch_case.n.01", family="box", kind="briefcase", color=(90, 55, 35), height=.35)
T("kit.n.01", "toolbox.n.01", "tool_chest.n.01", "first-aid_kit.n.01", "sewing_kit.n.01", family="box", kind="toolbox", color=(200, 40, 40), height=.3)
T("first-aid_kit.n.01", color=(245, 245, 240), c3=(220, 40, 40))
T("tin.n.02", "canister.n.02", "cookie_jar.n.01", "caddy.n.01", "tea_caddy.n.01", family="box", kind="tin", color=(200, 50, 50), c2=(200, 170, 70), height=.18)
T("cigar_box.n.01", "pencil_box.n.01", "matchbox.n.01", "music_box.n.01", "ballot_box.n.01", family="box", kind="carton", height=.2)
T("music_box.n.01", kind="chest", color=(200, 50, 50))
T("bag.n.01", "sack.n.01", "drawstring_bag.n.01", "gunnysack.n.01", "grocery_bag.n.01", family="bag", kind="sack", color=(190, 160, 110), height=.6, setting="room", animal=False)
T("duffel_bag.n.01", "kit_bag.n.01", "seabag.n.01", kind="duffel", color=(50, 80, 140), c2=(30, 30, 35), height=.4)
T("carryall.n.01", "shopping_bag.n.01", "tote_bag.n.01", "paper_bag.n.01", "grocery_bag.n.01", kind="tote", color=(200, 160, 110), c2=(150, 110, 70), height=.45)
T("shopping_bag.n.01", color=(220, 60, 80), c2=(240, 240, 240))
T("backpack.n.01", "rucksack.n.01", "knapsack.n.01", "haversack.n.01", kind="backpack", color=(40, 90, 160), c2=(35, 35, 40), height=.5)
T("bag.n.04", "handbag.n.01", "purse.n.01", "shoulder_bag.n.01", "clutch_bag.n.01", "evening_bag.n.01", kind="handbag", color=(160, 50, 60), c2=(110, 35, 40), height=.3)
T("clutch_bag.n.01", "evening_bag.n.01", kind="purse", color=(200, 40, 90))
T("pouch.n.01", "drawstring_bag.n.01", "sporran.n.01", "tobacco_pouch.n.01", kind="pouch", color=(150, 100, 60), c2=(90, 60, 35), height=.2)
T("satchel.n.01", "saddlebag.n.01", kind="satchel", color=(140, 80, 40), c2=(90, 50, 25), height=.35)
T("wallet.n.01", "billfold.n.01", "notecase.n.01", family="bag", kind="wallet", color=(100, 60, 35), height=.06, setting="table")
T("sleeping_bag.n.01", family="bag", kind="sleeping", color=(220, 90, 40), c2=(40, 40, 45), height=.4)
T("beanbag.n.01", family="cushion", kind="beanbag", color=(200, 60, 60), height=.7)

# --- soft furnishings
T("cushion.n.03", "pillow.n.01", "throw_pillow.n.01", "bolster.n.01", "pad.n.04", "padding.n.01", family="cushion", kind="pillow",
  color=(220, 200, 170), height=.4, setting="room", animal=False)
T("throw_pillow.n.01", color=(200, 80, 70))
T("mattress.n.01", "futon.n.01", "air_mattress.n.01", kind="mattress", color=(240, 238, 235), c2=(120, 150, 200), height=.3)
T("bedclothes.n.01", "blanket.n.01", "throw.n.04", "afghan.n.01", "duvet.n.01", "cloth_covering.n.01", family="cushion", kind="folded",
  color=(170, 60, 60), c2=(240, 230, 210), n=3, height=.3, setting="room", animal=False)
T("quilt.n.01", "patchwork.n.02", kind="quilt", color=(200, 70, 60), c2=(240, 220, 170))
T("linen.n.03", "table_linen.n.01", "bath_linen.n.01", "bath_towel.n.01", "tablecloth.n.01", "napkin.n.01", "sheet.n.03",
  family="cushion", kind="folded", color=(250, 250, 248), c2=(110, 160, 210), n=3, height=.3, setting="room", animal=False)
T("tablecloth.n.01", pattern="checker", color=(210, 50, 50))
T("floor_cover.n.01", "rug.n.01", "carpet.n.01", "prayer_rug.n.01", "doormat.n.02", "mat.n.01", "tapestry.n.02", family="cushion", kind="rug",
  color=(160, 40, 45), c2=(40, 50, 100), height=1.2, setting="room", animal=False)
T("doormat.n.02", color=(170, 130, 80), c2=(90, 60, 35), height=.5)
T("mat.n.03", family="cushion", kind="mat", color=(120, 80, 170), height=.6)

# --- balls
T("ball.n.01", "game_equipment.n.01", family="ball", sport="plain", height=.25, setting="field", animal=False)
T("football.n.02", "soccer_ball.n.01", sport="soccer", height=.22)
T("football.n.02", sport="football", color=(140, 75, 40), height=.2)
T("soccer_ball.n.01", sport="soccer", color=(250, 250, 250))
T("basketball.n.02", sport="basketball", height=.24)
T("tennis_ball.n.01", sport="tennis", height=.07)
T("baseball.n.02", "softball.n.01", sport="baseball", height=.075)
T("rugby_ball.n.01", sport="rugby", height=.2)
T("volleyball.n.02", sport="volleyball", height=.21)
T("golf_ball.n.01", sport="golf", height=.045)
T("bowling_ball.n.01", sport="bowling", height=.22)
T("beach_ball.n.01", sport="beach", height=.4)
T("billiard_ball.n.01", "pool_ball.n.01", "cue_ball.n.01", sport="billiard", height=.06, setting="table")
T("cue_ball.n.01", color=(250, 250, 248), sport="golf")
T("marble.n.02", sport="marble", height=.02, setting="table")
T("medicine_ball.n.01", "punching_bag.n.02", sport="plain", color=(120, 70, 40), height=.35)
T("croquet_ball.n.01", "squash_ball.n.01", "ping-pong_ball.n.01", "lacrosse_ball.n.01", "polo_ball.n.01", sport="plain", height=.07)
T("ping-pong_ball.n.01", color=(250, 250, 248), height=.04)

# --- sports gear
T("sports_equipment.n.01", family="gear", kind="racket", height=.7, setting="field", animal=False)
T("racket.n.04", "tennis_racket.n.01", "badminton_racket.n.01", "squash_racket.n.01", family="gear", kind="racket", height=.68)
T("badminton_racket.n.01", color=(200, 40, 50))
T("paddle.n.01", "table-tennis_racquet.n.01", family="gear", kind="paddle", height=.27)
T("golf_club.n.02", "golf_equipment.n.01", "driver.n.05", "putter.n.02", "iron.n.02", "wood.n.08", kind="club", height=1.0)
T("hockey_stick.n.01", "stick.n.06", kind="stick", height=1.5)
T("cricket_bat.n.01", "bat.n.05", kind="bat", height=.85)
T("weight.n.02", "dumbbell.n.01", "free_weight.n.01", kind="dumbbell", height=.12)
T("barbell.n.01", kind="barbell", height=.45)
T("kettlebell", family="gear", kind="kettlebell", height=.25, setting="room")
T("boxing_glove.n.01", "boxing_equipment.n.01", kind="glove", height=.3)
T("puck.n.02", "hockey_puck.n.01", family="gear", kind="puck", height=.025)
T("shuttlecock.n.01", "badminton_equipment.n.01", kind="shuttlecock", height=.09)
T("cue.n.04", "cue_stick.n.01", family="gear", kind="cue", height=1.45)

T("baseball_equipment.n.01", family="ball", sport="baseball", height=.075)
T("dressing.n.04", "bandage.n.01", "gauze.n.02", family="cushion", kind="mat", color=(250, 250, 245), c2=(250, 250, 245), height=.08, setting="table")

# --- toys and games
T("plaything.n.01", "toy.n.02", family="toy", kind="blocks", height=.25, setting="room", animal=False)
T("lego.n.01", kind="blocks")
T("die.n.01", "dice.n.01", "cube.n.05", family="toy", kind="die", height=.06, setting="table")
T("yo-yo.n.01", kind="yoyo", color=(210, 40, 50), height=.15)
T("top.n.08", "whirligig.n.01", "spinning_top.n.01", "teetotum.n.01", kind="top", height=.15)
T("doll.n.01", "rag_doll.n.01", "puppet.n.03", "marionette.n.01", "kachina.n.03", kind="doll", height=.3)
T("figurine.n.01", "statuette.n.01", "figure.n.04", family="toy", kind="figure", color=(245, 245, 240), height=.25, setting="table", animal=False)
T("rubber duck", family="toy", kind="duck", height=.12, setting="room")
T("rattle.n.02", kind="rattle", height=.2)
T("robot.n.01", "automaton.n.02", "android.n.01", family="toy", kind="robot", height=.35)
T("puzzle.n.02", "jigsaw_puzzle.n.01", family="toy", kind="jigsaw", height=.1, setting="table")
T("dominoes", "domino", family="toy", kind="dominoes", height=.06, setting="table")
T("chessman.n.01", "man.n.10", "chess_piece.n.01", "pawn.n.03", family="toy", kind="figure", color=(30, 30, 32), height=.08, setting="table")
T("noisemaker.n.01", family="toy", kind="rattle", color=(240, 200, 60), height=.2)


finalize(T)


# --- words WordNet lacks (word taxa must carry a family)
def _like(word, key, **kw):
    d = {}
    for k in key if isinstance(key, tuple) else (key,):
        d.update(TAXA.get(k, {}))
    d.update(kw)
    taxon(word, **d)


_like("lego", ("plaything.n.01",))
_like("tote bag", ("bag.n.01", "carryall.n.01"))
_like("beach ball", ("ball.n.01", "beach_ball.n.01"))
_like("pool ball", ("ball.n.01", "billiard_ball.n.01"))
_like("treasure chest", ("box.n.01", "chest.n.02"))
_like("comic", ("periodical.n.01", "comic_book.n.01"))
_like("throw pillow", ("cushion.n.03", "throw_pillow.n.01"))
_like("gift box", ("box.n.01", "present.n.02"))
_like("yoga mat", ("floor_cover.n.01", "mat.n.03"))
_like("road sign", ("signboard.n.01", "street_sign.n.01"))
_like("ping pong paddle", ("sports_equipment.n.01", "paddle.n.01"))
_like("jewelry box", ("box.n.01", "chest.n.02"), color=(150, 40, 60))
_like("lunchbox", ("box.n.01", "chest.n.02"), color=(200, 50, 50))
_like("gym bag", ("bag.n.01", "duffel_bag.n.01"))
_like("messenger bag", ("bag.n.01", "satchel.n.01"))
_like("matryoshka", ("plaything.n.01", "doll.n.01"), color=(210, 40, 45))
_like("dreidel", ("plaything.n.01", "top.n.08"), color=(60, 110, 200))

# --- words whose top WordNet sense is not the object: pin the sense (word taxa)
taxon("diary", synset="diary.n.02")
taxon("rattle", synset="rattle.n.02")
taxon("pennant", synset="pennant.n.02")
taxon("comforter", synset="quilt.n.01")
taxon("battle flag", family="flag", kind="flag", pattern="star", color=(150, 30, 40), c2=(240, 200, 60), height=2.0, setting="field", animal=False)
T("picnic blanket", family="cushion", kind="spread", height=.3, setting="field", color=(196, 44, 48))   # language shift 3
