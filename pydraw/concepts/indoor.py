"""Indoor things: furniture, appliances, electronics and small household objects (GenEval/COCO indoor classes).
Every object is a parametric recipe of lit shapes. Small flat things are drawn from ~45 degrees above, chunky and
slightly angled, so their outline reads at 15 px; furniture and appliances use a 3/4 box view."""
from ..kit import *


# ---------------------------------------------------------------- helpers
def lit_side(ctx):
    # rule: boxes show the side face that faces the light, so the 3/4 view reads as volume, not a flat panel
    return 1 if ctx.L.d[0] >= 0 else -1


def unit(cv):
    return getattr(cv, "unit", cv.h / 128.0)


def fbox(cv, L, x0, y0, x1, y1, depth, col, side):
    """Box whose whole silhouette (front + receding top + side face) fits inside x0..x1, y0..y1.
    Returns the front face (fx0, fy0, fx1, fy1) and the receding offset (dx, dy)."""
    dx, dy = depth * .7, depth * .45
    if side > 0:
        fx0, fx1 = x0, x1 - dx
    else:
        fx0, fx1 = x0 + dx, x1
    lit_box(cv, L, fx0, y0 + dy, fx1, y1, depth, col, side)
    return (fx0, y0 + dy, fx1, y1), (dx * side, -dy)


def rrect(x0, y0, x1, y1, r, n=3):
    """Rounded rectangle polygon (clockwise in screen space)."""
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def vgrad(a, b, y0, y1):
    return lambda x, y: mix(a, b, (y - y0) / ((y1 - y0) or 1))


def screen(cv, ctx, x0, y0, x1, y1, seed=0, glow=True):
    """Screen content: a soft abstract landscape gradient, never text. Rule: screens glow at night."""
    night = ctx.time == "night"
    top, bot = ((70, 120, 220), (150, 215, 240)) if not night else ((90, 140, 255), (190, 235, 255))
    hill, hill2 = (60, 150, 110), (35, 105, 95)
    sunc = (255, 225, 150)
    W_, H_ = (x1 - x0) or 1, (y1 - y0) or 1

    def fn(x, y):
        u, t = (x - x0) / W_, (y - y0) / H_
        h1 = .62 + .1 * math.sin(u * 4.2 + seed)
        h2 = .78 + .07 * math.sin(u * 6.5 + 2 + seed)
        if t > h2:
            c = hill2
        elif t > h1:
            c = hill
        else:
            c = mix(top, bot, t / h1)
            if (u - .7) ** 2 * (W_ / H_) ** 2 + (t - .3) ** 2 < .022:
                c = sunc
        # rule: a diagonal glare band says "glass screen"
        g = (u + t * .6) % 1.0
        if .18 < g < .26:
            c = mix(c, (255, 255, 255), .22)
        return c
    cv.poly(quad(x0, y0, x1, y1), fn)
    if night and glow:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cv.ellipse(cx, cy, W_ * .75, H_ * .85, (150, 200, 255), alpha=.1)


class Flat:
    """Projection for things lying on a tabletop, seen from `elev` radians above, rotated `ang` in the table plane.
    Local coords: u along the object, v across it (+v toward the viewer), z up. The fit points are scaled to fill
    the instance box (centred, resting on the ground line)."""

    def __init__(self, inst, ang, elev, fit_pts, fill=1.0):
        self.co, self.si = math.cos(ang), math.sin(ang)
        self.se, self.ce = math.sin(elev), math.cos(elev)
        raw = [self.raw(*p) for p in fit_pts]
        xs, ys = [p[0] for p in raw], [p[1] for p in raw]
        xr, yr = (max(xs) - min(xs)) or 1, (max(ys) - min(ys)) or 1
        self.s = min(inst.w / xr, inst.h / yr) * fill
        self.ox = inst.x - (max(xs) + min(xs)) / 2 * self.s
        self.oy = inst.y - max(ys) * self.s

    def raw(self, u, v, z=0.0):
        X = u * self.co - v * self.si
        Y = u * self.si + v * self.co
        return X, Y * self.se - z * self.ce

    def p(self, u, v, z=0.0):
        X, Y = self.raw(u, v, z)
        return self.ox + X * self.s, self.oy + Y * self.s

    def poly(self, pts, z=0.0):
        return [self.p(u, v, z) for u, v in pts]


def slab(cv, L, fl, outline, z0, z1, top, side_col=None, edge_fn=None):
    """Extrude a convex local-coords outline from z0 to z1: side walls (shaded by their screen normal), then top."""
    side_col = side_col or scale(top, .8)
    bot = fl.poly(outline, z0)
    tp = fl.poly(outline, z1)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        ex, ey = bot[j][0] - bot[i][0], bot[j][1] - bot[i][1]
        ln = math.hypot(ex, ey) or 1
        nx, ny = ey / ln, -ex / ln          # outward normal for a clockwise polygon (screen y down)
        if ny <= -.05:
            continue                        # back walls are hidden under the top face
        c = edge_fn(i, side_col) if edge_fn else side_col
        cv.poly([tp[i], tp[j], bot[j], bot[i]], L.shade(c, nx * .7, .25, .6))
    cv.poly(tp, top)
    return tp


def ellipse_pts(cu, cv_, ru, rv, n=16, a0=0.0):
    return [(cu + ru * math.cos(a0 + 2 * math.pi * k / n), cv_ + rv * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def ring(cv, cx, cy, rx, ry, thick, color, n=18, rot=0.0):
    """A loop of capsules: a real ring with a see-through hole (scissor handles)."""
    pts = rot_pts(ellipse_pts(cx, cy, rx, ry, n), cx, cy, rot)
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        cv.capsule(a[0], a[1], b[0], b[1], thick, color)


# ---------------------------------------------------------------- furniture
def draw_chair(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    u = unit(cv)
    # rule: chairs are drawn front-3/4 (backrest facing the viewer, turned a little toward `facing`):
    # the backrest + seat are the two big colour masses that say "chair" at any size
    sk = f * w * .1                       # skew of the far (back) edge
    seat_f, seat_b = y - h * .47, y - h * .56
    fl, fr = x - w * .42, x + w * .42
    bl, br = x - w * .36 + sk, x + w * .36 + sk
    leg = max(u * .9, w * .055)
    dark = scale(c, .55)
    # rear legs: shorter, darker, further back
    for lx in (bl + leg, br - leg):
        lit_capsule(cv, L, lx, seat_b, lx, y - h * .1, leg * .85, dark)
    # backrest: two posts + a tall panel (rule: upholstered-looking panel keeps the colour readable)
    for lx in (bl + leg, br - leg):
        lit_capsule(cv, L, lx, seat_b, lx - sk * .25, y - h * .98, leg, scale(c, .85))
    panel = rrect(bl + leg * .2 - sk * .2, y - h, br - leg * .2 - sk * .2, y - h * .66, w * .07)
    cv.poly(panel, lambda px, py: L.shade(c, 0, -.4 + .8 * (py - (y - h)) / (h * .34), .85))
    cv.poly(rrect(bl + w * .12 - sk * .2, y - h * .93, br - w * .12 - sk * .2, y - h * .73, w * .04), L.shade(lighter(c, .12), 0, -.2, .95))
    # slats between panel and seat
    for t in (.33, .66):
        sx = bl + (br - bl) * t - sk * .15
        cv.capsule(sx, y - h * .67, sx + sk * .05, seat_b, max(u * .6, w * .03), L.shade(c, 0, 0, .8))
    # seat: top face + front band
    cv.poly([(fl, seat_f), (fr, seat_f), (br, seat_b), (bl, seat_b)], L.shade(lighter(c, .1), 0, -1, .4))
    band = h * .06
    cv.poly(quad(fl, seat_f, fr, seat_f + band), L.shade(c, 0, 0, 1))
    side_x = fr if f > 0 else fl
    # front legs, full colour, splayed slightly
    for lx, d in ((fl + leg, -1), (fr - leg, 1)):
        lit_capsule(cv, L, lx, seat_f + band * .5, lx + d * w * .02, y - leg * .3, leg, scale(c, .9))


def draw_couch(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    x0, x1 = x - w / 2, x + w / 2
    arm = w * .11
    dark, light = scale(c, .72), lighter(c, .14)
    # little dark legs
    for lx in (x0 + arm * .6, x1 - arm * .6, x0 + w * .35, x1 - w * .35):
        cv.poly(quad(lx - w * .012 - u * .3, y - h * .12, lx + w * .012 + u * .3, y), (60, 42, 30))
    # back block, slightly lighter at the top (rule: one shading gradient per big mass)
    bt = y - h
    cv.poly(rrect(x0 + arm * .5, bt, x1 - arm * .5, y - h * .4, h * .1),
            lambda px, py: L.shade(c, 0, -.6 + 1.1 * (py - bt) / (h * .6), .8))
    # back cushions: 3 rounded pillows with gaps (rule: cushion seams say "sofa", not "box")
    n = 3 if w / h > 1.8 else 2
    cw = (w - 2 * arm) / n
    for k in range(n):
        cx0 = x0 + arm + k * cw
        cv.poly(rrect(cx0 + cw * .04, bt + h * .07, cx0 + cw * .96, y - h * .43, h * .09),
                lambda px, py: L.shade(light, 0, -.5 + (py - bt) / (h * .5), .85))
    # seat: top face then front band, split in cushions
    st, sf = y - h * .48, y - h * .38
    cv.poly([(x0 + arm * .7, sf), (x1 - arm * .7, sf), (x1 - arm, st), (x0 + arm, st)], L.shade(light, 0, -1, .5))
    cv.poly(quad(x0 + arm * .7, sf, x1 - arm * .7, y - h * .12), L.shade(c, 0, .1, 1))
    for k in range(1, n):
        sx = x0 + arm + k * cw
        cv.capsule(sx, st, sx, y - h * .14, max(u * .45, h * .012), dark)
    cv.poly(quad(x0 + arm * .7, sf, x1 - arm * .7, sf + max(u * .6, h * .02)), L.shade(lighter(c, .2), 0, -.5, .8))
    # rule: two contrasting throw pillows propped in the corners: the cosiest "sofa" cue, and it survives at 15 px
    # where the cushion seams vanish
    pil = (238, 214, 150) if not (c[0] > 200 and c[1] > 170) else (200, 85, 70)
    ps = h * .2
    for px, s in ((x0 + arm + ps * .75, 1), (x1 - arm - ps * .75, -1)):
        pts = rot_pts(rrect(px - ps * .6, st - ps * 1.05, px + ps * .6, st + ps * .1, ps * .25), px, st - ps * .45, s * .3)
        cv.poly([(qx, qy + u * .4) for qx, qy in pts], scale(pil, .6))
        cv.poly(pts, L.shade(pil, -s * .3, -.2, .9))
    # arms: rounded tall blocks with a lit top
    for ax, s in ((x0, -1), (x1 - arm, 1)):
        lit = .95 if s == side else .65
        cv.poly(rrect(ax, y - h * .7, ax + arm, y - h * .1, arm * .45), L.flat(c, lit))
        cv.ellipse(ax + arm / 2, y - h * .66, arm * .5, h * .05, L.flat(lighter(c, .2), lit))


def draw_bed(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1     # foot end toward `facing`
    wood = (140, 92, 58)
    if inst.color:
        frame, duvet = scale(color_of(inst), .8), color_of(inst)
    else:
        frame, duvet = wood, (95, 140, 205)
    sheet = (240, 238, 232)
    x0, x1 = x - w / 2, x + w / 2
    # rule: 3/4 view from the side: the big duvet top face carries the colour, white pillows mark the head end
    D = w * .2                                  # receding offset along the depth
    dx, dy = D * f * -.0 + D, -h * .24          # far side up and to the right
    if f < 0:
        dx = -D
    # near long side spans [n0, n1], far side shifted by (dx, dy)
    n0, n1 = (x0, x1 - D) if dx > 0 else (x0 + D, x1)
    head = n0 if f > 0 else n1
    foot = n1 if f > 0 else n0
    top_y = y - h * .42
    # headboard (behind everything at the head end): tall panel from near-head corner to far-head corner
    hb_top = y - h
    cv.poly([(head, top_y + h * .05), (head + dx, top_y + dy), (head + dx, hb_top), (head, hb_top + h * .2)],
            L.shade(frame, -f * .6, -.2, .7))
    cv.poly([(head, hb_top + h * .2), (head + dx, hb_top), (head + dx + f * w * .02, hb_top), (head + f * w * .02, hb_top + h * .2)],
            L.shade(lighter(frame, .2), 0, -1, .5))
    # legs + frame band
    for lx in (n0 + w * .03, n1 - w * .03):
        cv.poly(quad(lx - w * .015, y - h * .14, lx + w * .015, y), scale(frame, .6))
    cv.poly(quad(n0, y - h * .26, n1, y - h * .1), L.shade(frame, 0, 0, 1))
    # mattress side (white sheet) + top face
    cv.poly(quad(n0, top_y, n1, y - h * .26), L.shade(sheet, 0, .1, 1))
    cv.poly([(n0, top_y), (n1, top_y), (n1 + dx, top_y + dy), (n0 + dx, top_y + dy)], L.shade(sheet, 0, -1, .5))
    # pillows near the head
    for t in (.3, .72):
        px_, py_ = head + dx * t + f * w * .08, top_y + dy * t - h * .03
        lit_ellipse(cv, L, px_, py_, w * .07, h * .07, (248, 246, 240))
    # duvet: top face + overhang down the near side, from the foot to ~70% of the bed
    dh = head + f * (n1 - n0) * .3
    cv.poly([(dh, top_y - h * .01), (foot, top_y - h * .01), (foot + dx, top_y + dy - h * .01), (dh + dx, top_y + dy - h * .01)],
            L.shade(duvet, 0, -1, .55))
    cv.poly([(dh, top_y - h * .01), (foot, top_y - h * .01), (foot, y - h * .2), (dh, y - h * .2)], L.shade(duvet, 0, .2, .95))
    # folded-back edge of the duvet (rule: a lighter fold line reads as fabric)
    cv.poly([(dh, top_y - h * .01), (dh + dx, top_y + dy - h * .01), (dh + dx + f * w * .04, top_y + dy - h * .01),
             (dh + f * w * .04, top_y - h * .01)], L.shade(lighter(duvet, .3), 0, -1, .6))
    cv.poly(quad(dh, top_y - h * .01, dh + f * w * .04, y - h * .2), L.shade(lighter(duvet, .3), 0, 0, 1))
    # footboard (low)
    cv.poly([(foot, y - h * .1), (foot + dx, y - h * .1 + dy), (foot + dx, top_y + dy - h * .06), (foot, top_y - h * .06)],
            L.shade(frame, f * .6, -.2, .7))


def draw_dining_table(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    # rule: table seen a little from above: a thin top face, a thick coloured edge band and four legs
    # (far legs shorter and darker); `on_top` .97 lands riders on the top face
    sk = w * .05 * lit_side(ctx)
    tf, tb = y - h * .82, y - h
    x0, x1 = x - w / 2, x + w / 2
    leg = max(u * 1.0, w * .035)
    dark = scale(c, .55)
    for lx in (x0 + w * .12 + sk, x1 - w * .12 + sk):
        lit_capsule(cv, L, lx, tf, lx, y - h * .1, leg * .9, dark)
    # apron under the top, between legs
    cv.poly(quad(x0 + w * .05, tf, x1 - w * .05, tf + h * .14), L.shade(scale(c, .75), 0, .3, .9))
    cv.poly([(x0, tf), (x1, tf), (x1 - w * .04 + sk, tb), (x0 + w * .04 + sk, tb)], L.shade(lighter(c, .12), 0, -1, .45))
    cv.poly(quad(x0, tf, x1, tf + h * .07), L.shade(c, 0, 0, 1))
    cv.poly(quad(x0, tf, x1, tf + max(u * .5, h * .012)), L.shade(lighter(c, .3), 0, -.5, .8))
    for lx in (x0 + w * .07, x1 - w * .07):
        lit_capsule(cv, L, lx, tf + h * .06, lx, y - leg * .3, leg, scale(c, .9))
    if not getattr(inst, "implicit", False):
        # rule: three set places (round plates with a rim) on the top face say DINING table, not desk or bench;
        # skipped on a support table the framework added under other things
        my = (tf + tb) / 2
        pc = (248, 248, 244) if sum(c) < 640 else (235, 205, 120)
        for t in (.22, .5, .78):
            px = x0 + w * t + sk * .5
            rx, ry = w * .1, (tf - tb) * .36
            cv.ellipse(px, my + ry * .15, rx * 1.08, ry * 1.15, scale(c, .45))
            cv.ellipse(px, my, rx, ry, pc)
            cv.ellipse(px, my + ry * .08, rx * .62, ry * .58, mix(pc, (200, 200, 195), .35))


def draw_toilet(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1
    sh = f * w * .04
    # rule: front-3/4 view: cistern behind, raised lid against it, and the oval seat ring with water inside
    # is the one shape everybody reads as "toilet"
    tx0, tx1 = x - w * .36 + sh, x + w * .36 + sh
    fbox(cv, L, tx0, y - h, tx1, y - h * .55, w * .12, c, lit_side(ctx))
    cv.ellipse(tx1 - w * .12 if f > 0 else tx0 + w * .12, y - h * .84, max(u, w * .035), max(u * .7, h * .02), (190, 195, 200))
    # raised lid, leaning on the tank: lighter edge + darker inside (it sits in the tank's shadow)
    lx0, lx1 = x - w * .3 + sh * .5, x + w * .3 + sh * .5
    cv.poly(rrect(lx0, y - h * .82, lx1, y - h * .45, w * .22), L.shade(lighter(c, .1), 0, -.5, .8))
    cv.poly(rrect(lx0 + w * .05, y - h * .78, lx1 - w * .05, y - h * .45, w * .17),
            lambda px, py: L.shade(scale(c, .82), 0, -.2 + .6 * (py - (y - h * .78)) / (h * .33), .85))
    # rule: bowl body bulges under the rim, pinches in, then flares into a foot: an S-curve, not a bucket
    rim_y = y - h * .46
    prof = [(0, .46), (.2, .44), (.42, .36), (.65, .25), (.85, .2), (1, .24)]
    pts = []
    for t, hw in prof:
        pts.append((x + w * hw, rim_y + (y - rim_y) * t))
    pts += [(2 * x - px, py) for px, py in reversed(pts)]
    cv.poly(pts, lambda px, py: L.shade(c, (px - x) / (w * .46), -.1 + .7 * (py - rim_y) / (y - rim_y), .75))
    cv.poly(quad(x - w * .24, y - max(u * .6, h * .015), x + w * .24, y), scale(c, .6))
    # seat ring + water
    lit_ellipse(cv, L, x, rim_y, w * .47, h * .12, lighter(c, .08))
    cv.ellipse(x, rim_y + h * .005, w * .32, h * .075, scale(c, .7))
    cv.ellipse(x, rim_y + h * .02, w * .26, h * .055, (150, 195, 220))
    cv.ellipse(x - w * .06, rim_y + h * .01, w * .08, h * .015, (215, 235, 245))
    # rule: glazed porcelain = bright specular streaks on the bowl and tank toward the light, plus a contact shadow
    sxd = 1 if ctx.L.d[0] >= 0 else -1
    cv.capsule(x + sxd * w * .28, rim_y + h * .12, x + sxd * w * .2, rim_y + h * .3, max(u * .6, w * .025), (255, 255, 255), alpha=.55)
    cv.capsule(x + sxd * w * .22 + sh, y - h * .95, x + sxd * w * .22 + sh, y - h * .62, max(u * .6, w * .02), (255, 255, 255), alpha=.4)
    cv.ellipse(x + w * .03, y, w * .36, max(u, h * .025), (0, 0, 0), alpha=.18)


# ---------------------------------------------------------------- electronics
def draw_tv(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    # rule: a flat TV on a pedestal stand; bezel + visible case depth carry the colour, the screen shows a soft scene
    ph = h * .84
    d = w * .05
    (fx0, fy0, fx1, fy1), _ = fbox(cv, L, x - w / 2, y - h, x + w / 2, y - h + ph, d, c, side)
    # stand: neck + oval foot
    cx = (fx0 + fx1) / 2
    cv.poly(quad(cx - w * .04, fy1 - 1, cx + w * .04, y - h * .05), L.shade(scale(c, .8), 0, 0, 1))
    lit_ellipse(cv, L, cx, y - h * .045, w * .2, h * .045, scale(c, .85))
    b = max(u * 1.2, (fx1 - fx0) * .045)
    screen(cv, ctx, fx0 + b, fy0 + b, fx1 - b, fy1 - b * 1.6, seed=inst.k)
    cv.ellipse(cx, fy1 - b * .8, max(u * .5, b * .25), max(u * .5, b * .25), (255, 80, 60) if ctx.time != "night" else (120, 255, 140))


def draw_laptop(cv, ctx, inst):
    L, u = ctx.L, unit(cv)
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: open laptop seen from the front and above, turned a third: the lid stands up behind a keyboard deck
    # that recedes as a wedge; the deck + lid rim carry the colour. The deck must be big and visible: lid alone = TV
    lid_back, lid_up = .14, .6
    fit = [(-.5, -.35, 0), (.5, -.35, 0), (.5, .35, 0), (-.5, .35, 0), (-.5, -.35 - lid_back, lid_up), (.5, -.35 - lid_back, lid_up), (.5, .35, -.035), (-.5, .35, -.035)]
    fl = Flat(inst, f * .2, math.radians(46), fit)
    deck = [(-.5, -.35), (.5, -.35), (.5, .35), (-.5, .35)]

    def lid(a, b, z=.0):
        return fl.p(-.5 + a, -.35 - lid_back * b, .02 + (lid_up - .02) * b)
    # lid: a thin edge (lid thickness, visible because the laptop is turned) then the coloured rim
    rim = [lid(0, 0), lid(1, 0), lid(1, 1), lid(0, 1)]
    off = (fl.s * .025 * f, -fl.s * .01)
    cv.poly([(px - off[0], py - off[1]) for px, py in rim], scale(c, .55))
    cv.poly(rim, L.shade(scale(c, .92), 0, -.2, 1))
    # rule: black bezel inside the rim, then a dark-blue desktop screen with a taskbar along the bottom and a couple
    # of window panes: says "computer screen"; a landscape picture made it read as a photo or a TV
    bz = [lid(.045, .05), lid(.955, .05), lid(.955, .95), lid(.045, .95)]
    cv.poly(bz, (22, 24, 30))
    sp = [lid(.09, .14), lid(.91, .14), lid(.91, .9), lid(.09, .9)]
    ys = [p[1] for p in sp]
    sy0, sy1 = min(ys), max(ys)
    night = ctx.time == "night"
    # rule: screen blues stay below ~.55 saturation so the colour-fidelity pass treats them as glass, not paint
    top_c, bot_c = ((100, 148, 212), (150, 200, 238)) if not night else ((110, 160, 240), (170, 220, 255))
    cv.poly(sp, lambda px, py: mix(top_c, bot_c, (py - sy0) / ((sy1 - sy0) or 1)))
    cv.poly([lid(.09, .14), lid(.91, .14), lid(.91, .24), lid(.09, .24)], (30, 40, 70))
    # one small window pane on the glowing blue desktop (big white panes made the lid read as a box of stuff)
    cv.poly([lid(.3, .45), lid(.62, .45), lid(.62, .75), lid(.3, .75)], (215, 230, 245))
    cv.poly([lid(.3, .68), lid(.62, .68), lid(.62, .75), lid(.3, .75)], (95, 125, 170))
    if night:
        xs = [p[0] for p in sp]
        cv.ellipse((min(xs) + max(xs)) / 2, (sy0 + sy1) / 2, (max(xs) - min(xs)) * .8, (sy1 - sy0) * .9, (170, 215, 255), alpha=.15)
    # deck slab
    slab(cv, L, fl, deck, -.035, 0, L.shade(c, 0, -1, .55), scale(c, .62))
    # rule: keyboard = one dark well with an aligned grid of keys (dark keys on a light deck, light on a dark one)
    dark_deck = sum(c) < 240
    well = (25, 25, 30) if not dark_deck else (15, 15, 18)
    keyc = (70, 72, 80) if not dark_deck else (95, 98, 108)
    cv.poly(fl.poly([(-.44, -.31), (.44, -.31), (.44, .06), (-.44, .06)]), well)
    for r in range(4):
        for k in range(11):
            u0 = -.425 + k * .078
            v0 = -.295 + r * .088
            if r == 3 and 3 <= k <= 7:
                continue
            cv.poly(fl.poly([(u0, v0), (u0 + .06, v0), (u0 + .06, v0 + .066), (u0, v0 + .066)]), keyc)
    cv.poly(fl.poly([(-.19, -.295 + 3 * .088), (.19, -.295 + 3 * .088), (.19, -.295 + 3 * .088 + .066), (-.19, -.295 + 3 * .088 + .066)]), keyc)
    # trackpad
    cv.poly(fl.poly([(-.15, .12), (.15, .12), (.15, .3), (-.15, .3)]), L.shade(scale(c, .8), 0, -1, .5))


def draw_mouse(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1
    # rule: computer mouse = low egg lying flat on the desk, seen from above at an angle: a visible dark side wall
    # (it is a flat device, not a standing egg), two buttons split by a dark line at the nose, a scroll wheel,
    # and a thin cable that lies FLAT on the desk and wanders off sideways (an arching cable reads as a fruit stem)
    bw, bh = h * .28, h * .4                      # half width, half length (foreshortened)
    bx, by = x - f * w * .2, y - bh - h * .14
    ang = f * .22
    ax, ay = math.sin(ang), -math.cos(ang)
    nose = (bx + ax * bh * .96, by + ay * bh * .96)
    cab = [nose]
    for k in range(1, 13):
        t = k / 12
        cab.append((nose[0] + ax * h * .12 * math.sin(t * 2) + f * w * .6 * t * t,
                    nose[1] + ay * h * .1 * math.sin(t * 2.5) + h * .04 * math.sin(t * 8)))
    cr = max(u * .5, h * .03)
    for a, b in zip(cab, cab[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], cr, (38, 38, 44))

    def egg(cx, cy, sx, sy, n=20):
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            # rule: narrower at the nose than at the palm end: the egg asymmetry is the mouse silhouette
            r = 1 - .1 * math.cos(t)
            lx, ly = math.sin(t) * sx * r, -math.cos(t) * sy
            pts.append((cx + lx * math.cos(ang) - ly * math.sin(ang), cy + lx * math.sin(ang) + ly * math.cos(ang)))
        return pts
    wall = h * .12
    cv.poly(egg(bx, by + wall, bw * 1.02, bh), scale(c, .5) if sum(c) > 150 else (18, 18, 22))   # side wall
    cv.poly(egg(bx, by, bw, bh), lambda px, py: L.shade(c, (px - bx) / (bw * 2.2), (py - by) / (bh * 2.6), .85))
    # buttons: lighter front third, a dark split line along the axis and a cross line closing the buttons
    line = scale(c, .3) if sum(c) > 200 else lighter(c, .5)
    lw = max(u * .5, h * .025)
    s0 = (bx + ax * bh * .98, by + ay * bh * .98)
    s1 = (bx + ax * bh * .05, by + ay * bh * .05)
    cv.capsule(s0[0], s0[1], s1[0], s1[1], lw, line)
    nx, ny = -ay, ax
    cv.capsule(s1[0] - nx * bw * .92, s1[1] - ny * bw * .92, s1[0] + nx * bw * .92, s1[1] + ny * bw * .92, lw, line)
    wx, wy = bx + ax * bh * .55, by + ay * bh * .55
    cv.capsule(wx - ax * bh * .13, wy - ay * bh * .13, wx + ax * bh * .13, wy + ay * bh * .13, max(u * .8, bw * .14), (35, 35, 40))


def draw_remote(cv, ctx, inst):
    L, u = ctx.L, unit(cv)
    c = color_of(inst)
    f = -1 if inst.facing == "left" else 1
    # rule: TV remote = long chunky bar lying at an angle, a red power button at the top end, a round d-pad
    # and a grid of light number keys (plain squares, no digits)
    out = rrect(-.5, -.12, .5, .12, .06, 2)
    fit = [(-.5, -.12, 0), (.5, -.12, 0), (.5, .12, 0), (-.5, .12, 0), (-.5, -.12, .07), (.5, -.12, .07), (.5, .12, .07), (-.5, .12, .07)]
    fl = Flat(inst, -f * .5, math.radians(55), fit)
    zt = .07
    slab(cv, L, fl, out, 0, zt, L.shade(c, 0, -1, .55), scale(c, .65))
    end = .5 * f                                   # top end (power button) is the end that points up
    btn = (225, 225, 228) if sum(c) < 400 else (60, 60, 66)

    def P(a, b):
        return fl.p(a * f, b, zt)
    px, py = P(.4, 0)
    rad = fl.s * .045
    cv.ellipse(px, py, rad, rad * .8, (230, 50, 45))
    dx, dy = P(.17, 0)
    cv.ellipse(dx, dy, fl.s * .085, fl.s * .075, btn)
    cv.ellipse(dx, dy, fl.s * .035, fl.s * .03, scale(btn, .7))
    for i in range(4):
        for j in (-1, 0, 1):
            a0 = -.05 - i * .1
            cv.poly([P(a0, j * .07 - .025), P(a0 - .06, j * .07 - .025), P(a0 - .06, j * .07 + .025), P(a0, j * .07 + .025)], btn)


def draw_keyboard(cv, ctx, inst):
    L, u = ctx.L, unit(cv)
    c = color_of(inst)
    f = 1 if inst.facing == "right" else -1
    # rule: keyboard = low slab seen steeply from above (so the key rows have room), keys on an ALIGNED grid with
    # dark gaps: staggered rows of light keys read as a brick wall at 20 px, an aligned grid of caps reads as keys
    fit = [(-.5, -.2, 0), (.5, -.2, 0), (.5, .2, 0), (-.5, .2, 0), (-.5, -.2, .06), (.5, -.2, .06)]
    fl = Flat(inst, -.04 * f, math.radians(58), fit)
    zt = .05
    dark_body = sum(c) < 200
    # rule: body = darker shade of the prompt colour, key caps = the prompt colour itself, so "a purple keyboard"
    # is purple where the eye lands (the caps) and the dark frame + gaps outline every key
    frame = scale(c, .55) if not dark_body else (22, 22, 26)
    gap = scale(c, .4) if not dark_body else (12, 12, 15)
    cap = c if not dark_body else mix(c, (110, 112, 120), .25)
    # rule: a cable leaving the middle of the back edge and wiggling away is the strongest "computer" cue
    b0 = fl.p(.2 * f, -.2, .02)
    pts = [b0]
    for k in range(1, 11):
        t = k / 10
        pts.append(fl.p(.2 * f + .45 * f * t, -.2 - .12 * math.sin(t * 2.2) + .05 * t, 0))
    for q0, q1 in zip(pts, pts[1:]):
        cv.capsule(q0[0], q0[1], q1[0], q1[1], max(u * .55, fl.s * .012), (35, 35, 40))
    out = rrect(-.5, -.2, .5, .2, .03, 2)
    slab(cv, L, fl, out, 0, zt, L.shade(frame, 0, -1, .55), scale(frame, .75))
    # key well (dark) then caps
    cv.poly(fl.poly([(-.465, -.165), (.465, -.165), (.465, .17), (-.465, .17)], zt), gap)
    kz = zt + .012
    capt = L.shade(cap, 0, -1, .6)
    capf = scale(cap, .62)
    hi = lighter(cap, .3)

    def key(u0, v0, u1, v1):
        # rule: each cap shows a darker front lip below its top face: tiny 3D keys, not flat tiles
        cv.poly(fl.poly([(u0, v1 - .012), (u1, v1 - .012), (u1, v1 + .012), (u0, v1 + .012)], kz - .012), capf)
        cv.poly(fl.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], kz), capt)
        cv.poly(fl.poly([(u0, v0), (u1, v0), (u1, v0 + .012), (u0, v0 + .012)], kz), hi)
    # main block: 4 aligned rows of 11 keys + a numpad block (3 cols) after a gap: the gap is a keyboard signature
    cols, kw, ku0 = 11, .062, -.45
    rv = [-.15, -.07, .01, .09]
    kh = .058
    for r in range(3):
        for k in range(cols):
            u0 = ku0 + k * kw
            key(u0, rv[r], u0 + kw * .78, rv[r] + kh)
    # bottom row: short keys + a long spacebar
    v0 = rv[3]
    key(ku0, v0, ku0 + kw * 1.7, v0 + kh)
    key(ku0 + kw * 2.2, v0, ku0 + kw * 8.2, v0 + kh)
    key(ku0 + kw * 8.7, v0, ku0 + kw * 10.8, v0 + kh)
    nu0 = ku0 + cols * kw + .045
    for r in range(4):
        for k in range(3):
            u0 = nu0 + k * kw
            if u0 + kw * .78 > .462:
                break
            key(u0, rv[r], u0 + kw * .78, rv[r] + kh)


def draw_phone(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    # rule: smartphone standing upright, slightly turned: coloured case edge + colour frame around a glowing
    # screen with a grid of app tiles (no text) and a camera dot
    d = w * .14
    x0, x1 = x - w / 2, x + w / 2
    fx0, fx1 = (x0, x1 - d) if side > 0 else (x0 + d, x1)
    r = (fx1 - fx0) * .2
    # case edge (thickness)
    edge = rrect(fx0 + d * side, y - h + h * .02, fx1 + d * side, y - h * .02, r)
    cv.poly(edge, L.shade(scale(c, .8), side, 0, .5))
    body = rrect(fx0, y - h, fx1, y, r)
    cv.poly(body, lambda px, py: L.shade(c, 0, -.3 + .6 * (py - (y - h)) / h, 1))
    m = max(u * 1.0, (fx1 - fx0) * .13)
    sx0, sy0, sx1, sy1 = fx0 + m, y - h + m * 1.6, fx1 - m, y - m * 1.6
    cv.poly(rrect(sx0 - u * .3, sy0 - u * .3, sx1 + u * .3, sy1 + u * .3, r * .6), (20, 20, 25))
    night = ctx.time == "night"
    top, bot = ((80, 90, 220), (220, 120, 200)) if not night else ((110, 120, 255), (255, 160, 230))
    cv.poly(rrect(sx0, sy0, sx1, sy1, r * .5), vgrad(top, bot, sy0, sy1))
    # app tiles
    sw, shh = sx1 - sx0, sy1 - sy0
    tiles = [(255, 205, 70), (90, 210, 120), (255, 110, 90), (110, 190, 255), (255, 255, 255), (250, 150, 60)]
    if sw > 5 * u:
        for i in range(4):
            for j in range(3):
                tx, ty = sx0 + sw * (.12 + j * .3), sy0 + shh * (.08 + i * .17)
                cv.poly(rrect(tx, ty, tx + sw * .2, ty + sw * .2, sw * .05), tiles[(i * 3 + j + inst.k) % len(tiles)])
    cv.ellipse((fx0 + fx1) / 2, y - h + m * .8, max(u * .5, m * .25), max(u * .5, m * .25), (30, 30, 35))
    if night:
        cv.ellipse((sx0 + sx1) / 2, (sy0 + sy1) / 2, sw * 1.1, shh * .8, (200, 170, 255), alpha=.15)


# ---------------------------------------------------------------- appliances
def draw_microwave(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    (fx0, fy0, fx1, fy1), _ = fbox(cv, L, x - w / 2, y - h, x + w / 2, y - h * .03, w * .16, c, side)
    for fx in (fx0 + w * .06, fx1 - w * .06):
        cv.poly(quad(fx - w * .025, y - h * .04, fx + w * .025, y), (50, 50, 55))
    fw, fh = fx1 - fx0, fy1 - fy0
    m = max(u, fh * .1)
    # rule: big dark glass door on the left 2/3 with the lit turntable glow inside, control panel on the right
    dx1 = fx0 + fw * .68
    cv.poly(rrect(fx0 + m, fy0 + m, dx1, fy1 - m, m * .6), (35, 35, 40))
    gx0, gy0, gx1, gy1 = fx0 + m * 1.8, fy0 + m * 1.8, dx1 - m * .8, fy1 - m * 1.8
    on = ctx.time == "night"
    inner = (255, 200, 110) if on else (95, 85, 70)
    cv.poly(quad(gx0, gy0, gx1, gy1), lambda px, py: mix(scale(inner, .7), inner, 1 - abs((px - (gx0 + gx1) / 2) / ((gx1 - gx0) / 2 or 1))))
    cv.poly([(gx0, gy0), (gx0 + (gx1 - gx0) * .35, gy0), (gx0, gy0 + (gy1 - gy0) * .7)], (255, 255, 255), alpha=.15)
    cv.capsule(dx1 - m * .3, fy0 + fh * .25, dx1 - m * .3, fy1 - fh * .25, max(u * .6, m * .35), (200, 200, 205))
    # control panel: dark display strip, button grid, dial
    px0, px1 = dx1 + m * .9, fx1 - m * .8
    cv.poly(quad(px0, fy0 + m, px1, fy0 + m + fh * .15), (30, 50, 45) if not on else (60, 200, 140))
    bw = (px1 - px0) / 3
    for i in range(3):
        for j in range(3):
            cv.poly(quad(px0 + j * bw + bw * .15, fy0 + fh * (.36 + i * .12), px0 + (j + 1) * bw - bw * .15, fy0 + fh * (.36 + i * .12) + fh * .08),
                    scale(c, .7))
    lit_ellipse(cv, L, (px0 + px1) / 2, fy1 - fh * .18, (px1 - px0) * .28, (px1 - px0) * .28, scale(c, .85))


def draw_oven(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    # rule: kitchen range: box with a cooktop of four dark burners on top, a knob strip, a big oven door
    # with a dark window and a long bar handle
    bs = h * .1   # backsplash height
    x0, x1 = x - w / 2, x + w / 2
    D = w * .3
    (fx0, fy0, fx1, fy1), (odx, ody) = fbox(cv, L, x0, y - h + bs, x1, y, D, c, side)
    # backsplash panel along the back edge of the top face
    bx0, bx1 = fx0 + odx, fx1 + odx
    by = fy0 + ody
    cv.poly(quad(bx0, by - bs, bx1, by + 1), L.shade(scale(c, .92), 0, 0, 1))
    cv.poly(quad(bx0, by - bs, bx1, by - bs + max(u * .5, bs * .15)), L.shade(lighter(c, .2), 0, -1, .5))
    fw, fh = fx1 - fx0, fy1 - fy0

    def top_pt(a, b):   # a across the width, b into the depth (0 = front edge)
        return fx0 + a * fw + b * odx, fy0 + b * ody
    for a in (.27, .73):
        for b in (.3, .72):
            px, py = top_pt(a, b)
            cv.ellipse(px, py, fw * .16, abs(ody) * .22 + u * .5, (35, 35, 38))
            cv.ellipse(px, py, fw * .09, abs(ody) * .12 + u * .3, (255, 110, 40) if ctx.time == "night" else (70, 70, 75))
    # knob strip
    ks = fy0 + fh * .13
    cv.poly(quad(fx0, fy0, fx1, ks), L.shade(scale(c, .8), 0, 0, 1))
    for k in range(4):
        kx = fx0 + fw * (.17 + k * .22)
        cv.ellipse(kx, (fy0 + ks) / 2, max(u * .8, fw * .045), max(u * .8, fw * .045), (45, 45, 50))
    # door + window + handle
    dm = fw * .07
    cv.capsule(fx0 + dm * 1.5, ks + fh * .07, fx1 - dm * 1.5, ks + fh * .07, max(u * .7, fh * .022), (205, 205, 210))
    wy0, wy1 = ks + fh * .16, fy1 - fh * .2
    cv.poly(rrect(fx0 + dm, wy0, fx1 - dm, wy1, dm * .5), (30, 30, 34))
    glow = (255, 160, 70) if ctx.time == "night" else (80, 70, 65)
    cv.poly(quad(fx0 + dm * 1.8, wy0 + dm * .8, fx1 - dm * 1.8, wy1 - dm * .8), vgrad(scale(glow, .6), glow, wy0, wy1))
    cv.poly([(fx0 + dm * 1.8, wy0 + dm * .8), (fx0 + fw * .4, wy0 + dm * .8), (fx0 + dm * 1.8, wy1 - dm * .8)], (255, 255, 255), alpha=.12)
    # drawer line
    cv.poly(quad(fx0 + dm, fy1 - fh * .13, fx1 - dm, fy1 - fh * .12), scale(c, .6))


def draw_toaster(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1
    # rule: rounded body with two slots on top and two slices of toast popping out: the toast makes it a toaster
    tb = y - h * .62          # body top
    x0, x1 = x - w * .45, x + w * .45
    # toast slices (behind the front of the body)
    for k, off in enumerate((-.17, .17)):
        sx = x + w * off
        cv.poly(rrect(sx - w * .14, y - h, sx + w * .14, tb + h * .1, w * .08), (190, 120, 55))
        cv.poly(rrect(sx - w * .11, y - h * .96, sx + w * .11, tb + h * .1, w * .06), (238, 200, 130))
    # body: rounded front with a chrome-like vertical gradient, top face lighter
    body = rrect(x0, tb, x1, y - h * .03, w * .14)
    shiny = sum(c) > 560 or inst.color in (None, "silver", "gray", "grey")

    def bodyfn(px, py):
        t = (py - tb) / (y - tb)
        k = L.shade(c, (px - x) / (w * .5), -.5 + t, .8)
        if shiny and .3 < t < .45:          # rule: chrome shows a bright reflection band
            k = mix(k, (255, 255, 255), .45)
        return k
    cv.poly(body, bodyfn)
    cv.poly(rrect(x0 + w * .05, tb, x1 - w * .05, tb + h * .1, w * .05), L.shade(lighter(c, .15), 0, -1, .5))
    # slots in front of the toast (the toast emerges from them)
    for off in (-.17, .17):
        sx = x + w * off
        cv.poly(rrect(sx - w * .15, tb + h * .02, sx + w * .15, tb + h * .07, h * .02), (40, 35, 32))
    # lever + feet
    lx = x1 - w * .02 if f > 0 else x0 + w * .02
    cv.poly(quad(lx - w * .06, tb + h * .2, lx + w * .06, tb + h * .27), (40, 40, 45))
    for fx in (x0 + w * .1, x1 - w * .1):
        cv.poly(quad(fx - w * .04, y - h * .04, fx + w * .04, y), (40, 40, 45))


def draw_sink(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    chrome = (200, 205, 212)
    # rule: bathroom pedestal sink: wide basin on a column, seen from above enough to show the bowl inside,
    # with a chrome tap at the back
    rim_y = y - h * .66
    # pedestal
    cv.poly([(x - w * .1, rim_y + h * .1), (x + w * .1, rim_y + h * .1), (x + w * .15, y), (x - w * .15, y)],
            lambda px, py: L.shade(c, (px - x) / (w * .15), .1, .85))
    cv.ellipse(x, y - h * .01, w * .17, h * .025, L.shade(scale(c, .85), 0, .5, .8))
    # basin front: only the lower half-ellipse hangs under the rim (rule: a bowl, not a lens)
    bowl = [(x + w * .48 * math.cos(math.pi * k / 16), rim_y + h * .22 * math.sin(math.pi * k / 16)) for k in range(17)]
    cv.poly(bowl, lambda px, py: L.shade(c, (px - x) / (w * .5), .2 + (py - rim_y) / (h * .25), .75))
    # top rim + bowl interior (darker toward the back wall of the bowl) + drain
    lit_ellipse(cv, L, x, rim_y, w * .5, h * .11, lighter(c, .06))
    cv.ellipse(x, rim_y + h * .01, w * .4, h * .075, lambda px, py: L.shade(scale(c, .88), 0, (py - rim_y) / (h * .075) - .6, .7))
    cv.ellipse(x, rim_y + h * .035, max(u * .7, w * .045), max(u * .5, h * .014), (70, 72, 78))
    # chrome tap standing on the back rim, spout arching over the bowl, two knobs
    ty = rim_y - h * .08
    tr = max(u * .9, w * .04)
    lit_capsule(cv, L, x, ty, x, ty - h * .2, tr, chrome)
    lit_capsule(cv, L, x, ty - h * .2, x, ty - h * .06, tr * .8, chrome)
    for s_ in (-1, 1):
        lit_ellipse(cv, L, x + s_ * w * .14, ty - h * .01, max(u, w * .05), max(u * .8, h * .03), chrome)


def draw_refrigerator(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    # rule: tall box with a freezer door on top (~1/3) and a fridge door below, long vertical handles
    # on the opening side, a dark kick plate
    (fx0, fy0, fx1, fy1), _ = fbox(cv, L, x - w / 2, y - h, x + w / 2, y - h * .02, w * .3, c, side)
    fw, fh = fx1 - fx0, fy1 - fy0
    cv.poly(quad(fx0 + fw * .03, y - h * .04, fx1 - fw * .03, y), (45, 45, 50))
    sy = fy0 + fh * .34
    cv.poly(quad(fx0, sy - max(u * .5, fh * .006), fx1, sy + max(u * .5, fh * .006)), scale(c, .55))
    cv.poly(quad(fx0, fy0, fx1, fy0 + max(u * .5, fh * .01)), L.shade(lighter(c, .25), 0, -1, .6))
    # rule: subtle vertical sheen so a big flat front doesn't look like a wall
    cv.poly(quad(fx0 + fw * .12, fy0 + fh * .02, fx0 + fw * .22, fy1 - fh * .03), (255, 255, 255), alpha=.1)
    hx = fx0 + fw * .1 if side > 0 else fx1 - fw * .1
    hr = max(u * .8, fw * .045)
    hc = (215, 218, 222) if sum(c) < 600 else (150, 152, 158)
    lit_capsule(cv, L, hx, sy - fh * .22, hx, sy - fh * .05, hr, hc)
    lit_capsule(cv, L, hx, sy + fh * .05, hx, sy + fh * .35, hr, hc)
    # a few fridge magnets (plain coloured shapes)
    rng = inst.rng
    for col in ((230, 70, 60), (60, 140, 230), (250, 200, 60)):
        mx, my = fx0 + fw * rng.uniform(.4, .85), fy0 + fh * rng.uniform(.42, .6)
        cv.poly(quad(mx, my, mx + fw * .08, my + fw * .08), col)


# ---------------------------------------------------------------- small household things
BOOK_COLORS = [(185, 50, 50), (45, 95, 170), (60, 140, 80), (220, 160, 40), (120, 70, 150), (30, 120, 130)]


def draw_book(cv, ctx, inst):
    L, u = ctx.L, unit(cv)
    # rule: uncoloured books in a group get distinct cover colours so each one is countable
    c = color_of(inst) if inst.color else BOOK_COLORS[inst.k % len(BOOK_COLORS)]
    f = -1 if inst.facing == "left" else 1
    # rule: closed hardcover lying flat at an angle: coloured cover on top, thick cream page block with page
    # lines on the visible edges, spine in the cover colour, a ribbon bookmark
    T = .16
    fit = [(-.36, -.5, 0), (.36, -.5, 0), (.36, .5, 0), (-.36, .5, 0), (-.36, -.5, T), (.36, -.5, T), (.36, .5, T), (-.36, .5, T)]
    fl = Flat(inst, f * (math.pi / 2 - .45), math.radians(48), fit)
    cover = [(-.36, -.5), (.36, -.5), (.36, .5), (-.36, .5)]
    pages = [(-.34, -.48), (.34, -.48), (.34, .48), (-.34, .48)]
    paper = (240, 232, 210)
    slab(cv, L, fl, cover, 0, .025, L.shade(c, 0, -1, .5), scale(c, .7))

    def page_edge(i, col):
        return paper if i != 3 else c        # edge 3 (u = -.34 side) is the spine
    tp = slab(cv, L, fl, pages, .025, T - .025, paper, paper, edge_fn=page_edge)
    # page lines on the edges (rule: thin stripes say "pages")
    for zz in (.055, .08, .105):
        for a, b in (((.34, -.48), (.34, .48)), ((.34, .48), (-.34, .48))):
            p0, p1 = fl.p(a[0], a[1], zz), fl.p(b[0], b[1], zz)
            cv.capsule(p0[0], p0[1], p1[0], p1[1], max(.3, u * .25), (200, 190, 170), alpha=.8)
    # spine wrap over the page block
    sp = [fl.p(-.36, -.5, .02), fl.p(-.36, .5, .02), fl.p(-.36, .5, T), fl.p(-.36, -.5, T)]
    cv.poly(sp, L.shade(scale(c, .85), -1, 0, .6))
    top = slab(cv, L, fl, cover, T - .025, T, L.shade(c, 0, -1, .6), scale(c, .75))
    # cover decoration: lighter inset frame (no title text)
    cv.poly(fl.poly([(-.26, -.4), (.28, -.4), (.28, .4), (-.26, .4)], T), L.shade(lighter(c, .15), 0, -1, .6))
    cv.poly(fl.poly([(-.21, -.34), (.23, -.34), (.23, .34), (-.21, .34)], T), L.shade(c, 0, -1, .6))
    cv.poly(fl.poly([(-.36, -.5), (-.29, -.5), (-.29, .5), (-.36, .5)], T), L.shade(scale(c, .75), 0, -1, .6))
    # ribbon
    r0, r1 = fl.p(.1, .48, T - .03), fl.p(.14, .64, 0)
    cv.capsule(r0[0], r0[1], r1[0], r1[1], max(u * .5, fl.s * .025), (210, 40, 50) if c[0] < 150 else (240, 200, 60))


def draw_clock(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    side = lit_side(ctx)
    # rule: round clock on two little feet: thick coloured rim, white face, 12 ticks (quarter ticks bigger),
    # two hands at ten past ten, no numerals
    r = min(w / 2.1, h / 2.2)
    cx, cy = x, y - h * .06 - r
    for s in (-1, 1):
        cv.capsule(cx + s * r * .45, cy + r * .8, cx + s * r * .62, y - u * .4, max(u * .8, r * .1), scale(c, .5))
    cv.ellipse(cx + side * r * .1, cy, r, r, L.shade(scale(c, .6), side, 0, .5))     # case depth
    lit_ellipse(cv, L, cx, cy, r, r, c)
    fr = r * .78
    cv.ellipse(cx, cy, fr, fr, lambda px, py: mix((250, 250, 246), (215, 215, 210), (py - cy + fr) / (2 * fr) * .6))
    ink = (35, 35, 40)
    for k in range(12):
        a = k * math.pi / 6
        big = k % 3 == 0
        r0 = fr * (.72 if big else .8)
        cv.capsule(cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * fr * .92, cy + math.sin(a) * fr * .92,
                   max(u * (.5 if big else .3), fr * (.06 if big else .03)), ink)
    for a, ln, wd in ((math.radians(-150), .5, .085), (math.radians(-30), .78, .055)):   # hour 10, minute 2
        cv.capsule(cx, cy, cx + math.cos(a) * fr * ln, cy + math.sin(a) * fr * ln, max(u * .55, fr * wd), ink)
    cv.ellipse(cx, cy, max(u * .7, fr * .09), max(u * .7, fr * .09), (200, 40, 40))
    cv.ellipse(cx - side * fr * .35, cy - fr * .45, fr * .35, fr * .16, (255, 255, 255), alpha=.25)


def draw_scissors(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1
    # rule: open scissors lying flat, blades pointing up-and-away, two chunky coloured finger rings with real
    # holes; the open V of the blades + the rings is the whole read
    th = math.radians(48)
    s = min(w, h) / 1.2
    ax, ay = f * math.cos(th), -math.sin(th)        # axis from rings toward the tips (up and toward `facing`)
    px, py = x - ax * s * .03, y - h / 2 - ay * s * .03   # pivot near the box centre
    steel, steel_d = (215, 220, 228), (140, 145, 155)
    sp = .25                                         # half opening angle of the blades
    rings = []
    for sgn in (-1, 1):
        ca, sa = math.cos(sgn * sp), math.sin(sgn * sp)
        bx, by = ax * ca - ay * sa, ax * sa + ay * ca
        q = (-by, bx)
        tip = (px + bx * s * .72, py + by * s * .72)
        # rule: blades are wide wedges (not lines) so they survive the 128 px grid
        mid0 = (px + bx * s * .25 + q[0] * s * .09, py + by * s * .25 + q[1] * s * .09)
        mid1 = (px + bx * s * .25 - q[0] * s * .06, py + by * s * .25 - q[1] * s * .06)
        back = (px - bx * s * .08, py - by * s * .08)
        cv.poly([back, mid0, tip, mid1], steel if sgn * f > 0 else steel_d)
        cv.capsule(px + bx * s * .05, py + by * s * .05, tip[0] - bx * s * .06, tip[1] - by * s * .06, max(u * .3, s * .012), (250, 252, 255), alpha=.6)
        rings.append((bx, by))
    # shanks + finger rings on the opposite side of the pivot; rule: rings are pushed apart so they read as two holes
    col = L.shade(c, 0, -.3, .9)
    cs = [(px - bx * s * .4, py - by * s * .4) for bx, by in rings]
    mx, my = (cs[0][0] + cs[1][0]) / 2, (cs[0][1] + cs[1][1]) / 2
    rr = s * .12
    for (bx, by), (rx, ry) in zip(rings, cs):
        ox, oy = rx - mx, ry - my
        on = math.hypot(ox, oy) or 1
        rx, ry = rx + ox / on * s * .1, ry + oy / on * s * .1
        cv.capsule(px, py, rx, ry, max(u * .9, s * .055), col)
        ring(cv, rx, ry, rr * 1.35, rr, max(u * .8, s * .04), col, rot=math.atan2(ry - py, rx - px))
    cv.ellipse(px, py, max(u * .9, s * .04), max(u * .9, s * .04), (90, 92, 100))


def draw_hair_drier(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    f = -1 if inst.facing == "left" else 1
    X = lambda d: x + f * d * w
    # rule: side view pistol shape: fat barrel, narrowing nozzle in front, round vented back, angled handle,
    # cord trailing from the handle
    by, br = y - h * .72, h * .2
    # cord
    pts = [(X(-.12), y - h * .06)]
    for k in range(1, 7):
        t = k / 6
        pts.append((X(-.12 - .3 * t), y - h * .06 + math.sin(t * 3.5) * h * .05))
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], max(u * .5, h * .025), (45, 45, 50))
    # handle
    lit_capsule(cv, L, X(-.03), by + br * .5, X(-.13), y - h * .1, max(u, w * .08), scale(c, .92))
    cv.capsule(X(-.04), by + br * 1.5, X(-.06), by + br * 2.2, max(u * .6, w * .03), (230, 230, 235))
    # nozzle
    cv.poly([(X(.22), by - br * .8), (X(.5), by - br * .55), (X(.5), by + br * .55), (X(.22), by + br * .8)],
            lambda px, py: L.shade(scale(c, .7), 0, (py - by) / br, .8))
    cv.poly(quad(min(X(.47), X(.5)), by - br * .58, max(X(.47), X(.5)), by + br * .58), (40, 40, 45))
    # barrel
    lit_capsule(cv, L, X(-.3), by, X(.22), by, br, c)
    # back vent cap with grille
    lit_ellipse(cv, L, X(-.34), by, w * .07, br * 1.05, scale(c, .7))
    for k in (-.5, 0, .5):
        cv.capsule(X(-.34), by + br * k - br * .05, X(-.34), by + br * k + br * .05, max(u * .4, w * .02), (40, 40, 45))
    cv.capsule(X(-.2), by - br * .55, X(.15), by - br * .55, max(u * .4, br * .12), (255, 255, 255), alpha=.3)


def draw_toothbrush(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    c = color_of(inst)
    u = unit(cv)
    # rule: toothbrushes always put the head on the right, so a group lies parallel instead of meeting head-to-head
    f = 1
    # rule: side view, tilted (head end up): fat coloured handle with a white grip inset, thin neck,
    # head with tall white/blue bristle tufts. The tufts are the read, so they are oversized.
    ang = -f * .3
    # rule: very wide things shrink to fit the frame instead of being cropped at the edge
    ln = min(w, cv.w * .9) * .9
    th = min(h * .2, ln * .065)
    cx, cy = x, y - th * 1.1 - ln * .5 * math.sin(.3)

    def P(t, o=0.0):           # t in [-.5, .5] along the brush (head at +.5 toward `facing`), o = offset up
        px, py = cx + f * t * ln, cy - o
        return rot_pts([(px, py)], cx, cy, ang)[0]
    a, b = P(-.5), P(.1)
    lit_capsule(cv, L, a[0], a[1], b[0], b[1], th, c)
    g0, g1 = P(-.38, th * .2), P(-.05, th * .2)
    cv.capsule(g0[0], g0[1], g1[0], g1[1], th * .45, (240, 240, 245))
    n0, n1 = P(.1), P(.34)
    lit_capsule(cv, L, n0[0], n0[1], n1[0], n1[1], th * .55, c)
    hd0, hd1 = P(.32), P(.48)
    lit_capsule(cv, L, hd0[0], hd0[1], hd1[0], hd1[1], th * .75, c)
    # bristle tufts
    for k in range(5):
        t = .32 + k * .04
        b0, b1 = P(t, th * .5), P(t, th * 2.6)
        col = (250, 250, 250) if k % 2 == 0 else (110, 200, 240)
        cv.capsule(b0[0], b0[1], b1[0], b1[1], max(u * .5, ln * .016), col)


# ---------------------------------------------------------------- registry
concept("chair", height=.9, aspect=.62, row="front", setting="room", on_top=.53, default_color=(150, 95, 55),
        synonyms=["stool", "dining chair", "office chair"])(draw_chair)
concept("couch", height=.85, aspect=2.4, row="front", setting="room", on_top=.5, default_color=(90, 120, 155),
        synonyms=["sofa", "settee", "loveseat", "love seat", "divan"])(draw_couch)
concept("bed", height=.75, aspect=2.0, row="front", setting="room", on_top=.5,
        synonyms=["double bed", "single bed", "bunk", "mattress"])(draw_bed)
concept("dining table", height=.75, aspect=1.8, row="front", setting="room", on_top=.97, default_color=(165, 108, 62),
        synonyms=["table", "kitchen table", "coffee table", "dinner table"])(draw_dining_table)
concept("toilet", height=.8, aspect=.78, row="front", setting="room", on_top=.55, default_color=(242, 242, 238),
        synonyms=["toilet bowl", "lavatory", "loo", "commode"])(draw_toilet)
concept("tv", height=.8, aspect=1.55, row="front", setting="room", on_top=1.0, default_color=(42, 42, 48),
        synonyms=["television", "tv set", "television set", "monitor", "computer monitor", "flat screen", "flatscreen"],
        plurals={"tv": "tvs"})(draw_tv)
concept("laptop", height=.24, aspect=1.3, row="front", setting="table", on_top=.3, default_color=(190, 193, 200),
        synonyms=["notebook computer", "laptop computer", "macbook", "computer", "laptop screen", "laptop computer screen"])(draw_laptop)
concept("computer mouse", height=.08, aspect=1.25, row="front", setting="table", on_top=.8, default_color=(222, 222, 228),
        synonyms=["mouse", "pc mouse"], plurals={"computer mouse": "computer mice", "mouse": "mice"})(draw_mouse)
concept("tv remote", height=.09, aspect=1.8, row="front", setting="table", on_top=.8, default_color=(48, 48, 54),
        synonyms=["remote", "remote control", "television remote"])(draw_remote)
concept("computer keyboard", height=.09, aspect=3.0, row="front", setting="table", on_top=.8, default_color=(55, 57, 64),
        synonyms=["keyboard"])(draw_keyboard)
concept("cell phone", height=.15, aspect=.56, row="front", setting="table", on_top=1.0, default_color=(38, 38, 44),
        synonyms=["phone", "cellphone", "smartphone", "smart phone", "mobile phone", "mobile", "iphone", "telephone"])(draw_phone)
concept("microwave", height=.3, aspect=1.65, row="front", setting="table", on_top=.95, default_color=(228, 228, 230),
        synonyms=["microwave oven"])(draw_microwave)
concept("oven", height=.95, aspect=.85, row="front", setting="room", on_top=.85, default_color=(205, 207, 212),
        synonyms=["stove", "cooker", "kitchen stove", "stovetop"])(draw_oven)
concept("toaster", height=.22, aspect=1.15, row="front", setting="table", on_top=.65, default_color=(200, 203, 210),
        synonyms=["toaster oven"])(draw_toaster)
concept("sink", height=.95, aspect=.75, row="front", setting="room", on_top=.66, default_color=(242, 242, 240),
        synonyms=["washbasin", "wash basin", "basin", "bathroom sink", "kitchen sink"])(draw_sink)
concept("refrigerator", height=1.8, aspect=.5, row="front", setting="room", on_top=1.0, default_color=(205, 208, 214),
        synonyms=["fridge", "freezer", "icebox"])(draw_refrigerator)
concept("book", height=.12, aspect=1.45, row="front", setting="table", on_top=.8,
        synonyms=["novel", "hardcover", "textbook", "notebook"])(draw_book)
concept("clock", height=.26, aspect=.92, row="front", setting="table", on_top=1.0, default_color=(55, 55, 62),
        synonyms=["wall clock", "alarm clock", "desk clock"])(draw_clock)
concept("scissors", height=.14, aspect=1.0, row="front", setting="table", on_top=.5, default_color=(235, 100, 40),
        synonyms=["pair of scissors", "scissor", "shears"], plurals={"scissors": "scissors"})(draw_scissors)
concept("hair drier", height=.24, aspect=1.15, row="front", setting="table", on_top=.8, default_color=(55, 55, 62),
        synonyms=["hair dryer", "hairdryer", "hairdrier", "blow dryer", "blowdryer", "blow drier"])(draw_hair_drier)
concept("toothbrush", height=.07, aspect=2.6, row="front", setting="table", on_top=.5, default_color=(55, 130, 225),
        synonyms=["tooth brush"], plurals={"toothbrush": "toothbrushs", "tooth brush": "tooth brushes"})(draw_toothbrush)
