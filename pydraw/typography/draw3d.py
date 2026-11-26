"""Writing in the 3D renderer (pydraw3d): carrier SDF models whose writing is part of the surface.

Hook: plot3d asks carrier_model(spec, inst, entity, existing_fn) for an entity that carries writing.
Each carrier has a writing FRAME on its surface: planar (sign board, poster, book cover...) or cylindrical (mug,
cake). A TextGrid samples the stroke font's distance field over that frame once (model units), and then:
  - printed / painted / chalk / marker / embroidered / ink: a decal = the part's texture function (Part.tex is
    called with local coordinates q, so the writing follows the model through yaw, perspective and lighting);
  - carved / engraved: real grooves - the board's SDF minus the extruded letters - plus a darker groove floor;
  - gold / embossed: raised letter parts (gold is a metal part: it mirrors the sky);
  - icing: piped tubes = an SDF tube along the stroke centre lines, lying on the cake's curved side;
  - neon: emissive glass tubes standing off a dark backboard; the backboard and brick wall are self-lit by the
    glow (distance-to-tube falloff) and the tubes become point lights at night.
"""
import math
import numpy as np
from pydraw3d import sdf as S
from pydraw3d.models import Part, V
from .field import TextBlock
from . import ink as INK
from .draw2d import _apply_case


def lin(c):
    return (np.asarray(c, float) / 255.0) ** 2.2


def srgb(a):
    return np.clip(np.asarray(a, float), 0, None) ** (1 / 2.2) * 255


# ------------------------------------------------------------------------------------------------ frames
class PlaneFrame:
    """writing on the plane z = zf (the face toward the camera is -z), x in [x0, x1], y in [y0, y1]"""

    def __init__(self, x0, x1, y0, y1, zf):
        self.x0, self.x1, self.y0, self.y1, self.zf = x0, x1, y0, y1, zf
        self.W, self.H = x1 - x0, y1 - y0

    def st(self, q):
        """-> s, t (surface coords, t down from the top), h (height above the surface toward the viewer)"""
        return q[:, 0] - self.x0, self.y1 - q[:, 1], self.zf - q[:, 2]


class ProjFrame(PlaneFrame):
    """projected straight along the view axis onto whatever surface is there (depth ignored)"""

    def st(self, q):
        return q[:, 0] - self.x0, self.y1 - q[:, 1], np.zeros(len(q))


class CylFrame:
    """writing on the front of a vertical cylinder (axis through (cx, cz)), radius R, between y0 and y1"""

    def __init__(self, cx, cz, R, y0, y1, arc=1.0):
        self.cx, self.cz, self.R, self.y0, self.y1, self.arc = cx, cz, R, y0, y1, arc
        self.W, self.H = 2 * R * arc, y1 - y0

    def st(self, q):
        dx, dz = q[:, 0] - self.cx, q[:, 2] - self.cz
        ph = np.arctan2(dx, -dz)          # 0 = facing the camera
        r = np.sqrt(dx * dx + dz * dz)
        return self.R * (ph + self.arc), self.y1 - q[:, 1], r - self.R


class TextGrid:
    """the text distance field sampled once over a frame (model units)"""

    def __init__(self, spec, frame, face=None, pad=.08, cells=36, reach_units=None):
        text = _apply_case(spec["text"], spec.get("case"))
        self.face = face or spec.get("face", "bold")
        self.blk = TextBlock(text, self.face, aspect=frame.W / max(frame.H, 1e-6), align=spec.get("align", "center"))
        self.sc, self.ox, self.oy = self.blk.fit(frame.W, frame.H, pad=pad)
        self.frame = frame
        self.cap = self.sc * 10.0
        # rule: ~36 samples per cap height: smooth letter edges at any size the camera shows them
        self.res = cells / max(self.cap, 1e-6)
        m = (reach_units if reach_units is not None else self.cap * .5)
        self.m = m
        nx = int(min(1600, max(16, (frame.W + 2 * m) * self.res)))
        ny = int(min(900, max(8, (frame.H + 2 * m) * self.res)))
        self.gx = np.linspace(-m, frame.W + m, nx)
        self.gy = np.linspace(-m, frame.H + m, ny)
        S_, T_ = np.meshgrid(self.gx, self.gy)
        u = (S_.ravel() - self.ox) / self.sc
        v = (self.oy - T_.ravel()) / self.sc
        sd, cd, ang, rad = self.blk.field(u, v, reach=m / self.sc + 1)
        self.sd = (sd * self.sc).reshape(ny, nx)
        self.cd = (cd * self.sc).reshape(ny, nx)
        self.ang = ang.reshape(ny, nx)
        self.rad = (rad * self.sc).reshape(ny, nx)

    def sample(self, s, t, arr="sd"):
        A = getattr(self, arr)
        fx = (s - self.gx[0]) / (self.gx[-1] - self.gx[0]) * (len(self.gx) - 1)
        fy = (t - self.gy[0]) / (self.gy[-1] - self.gy[0]) * (len(self.gy) - 1)
        out = (fx < 0) | (fy < 0) | (fx > len(self.gx) - 1) | (fy > len(self.gy) - 1)
        if arr == "ang":
            fx = np.clip(fx, 0, len(self.gx) - 1.001)
            fy = np.clip(fy, 0, len(self.gy) - 1.001)
            v = A[np.round(fy).astype(int), np.round(fx).astype(int)]
        else:
            # (night render3d: the same clamped bilinear lookup as one traceable table read, so carriers of writing
            # compile to C with the rest of the scene; pydraw3d/sim/fields.lerp2)
            from pydraw3d.sim.fields import lerp2
            v = lerp2(A, fx, fy)
        if arr in ("sd", "cd"):
            # rule: outside the sampled band the field is at least the band margin away (keeps the SDF conservative)
            dxo = np.maximum(np.maximum(self.gx[0] - s, s - self.gx[-1]), 0)
            dyo = np.maximum(np.maximum(self.gy[0] - t, t - self.gy[-1]), 0)
            v = np.where(out, np.maximum(v, self.m) + np.hypot(dxo, dyo), v)
        return v


def decal(grid, material, ink, base_tex=None, background=None, seed=0, light=(-.6, .7), off=False):
    """-> a Part.tex callable: base texture (or a background painting) with the writing composited on top"""
    from pydraw3d import texture as _texture
    fr = grid.frame
    px = grid.cap / 22.0   # rule: distances in 'pixels' of a typical close-up (cap ~22 px) for anti-aliasing
    lx, ly = light

    def tex(q, base, sd_=0):
        q = np.asarray(q, float)
        a = _texture(base_tex, q, base, seed) if not callable(base_tex) else base_tex(q, base, seed)
        s, t, hgt = fr.st(q)
        if background is not None:
            a = background(s, t, a)
        if off:
            return a
        front = (hgt > -grid.cap * 1.2) & (s > -grid.m) & (s < fr.W + grid.m) & (t > -grid.m) & (t < fr.H + grid.m)
        if isinstance(fr, PlaneFrame):
            front &= hgt > -grid.cap * .6
        if not front.any():
            return a
        i = np.nonzero(front)[0]
        ss, tt = s[i], t[i]
        f = {"sd": grid.sample(ss, tt) / px, "cd": grid.sample(ss, tt, "cd") / px, "ang": grid.sample(ss, tt, "ang"),
             "rad": grid.sample(ss, tt, "rad") / px, "x": ss / px, "y": tt / px}
        st_ = max(1.0, grid.cap / px * .07) * px
        f["sdl"] = grid.sample(ss + lx * st_, tt - ly * st_) / px
        f["sdd"] = grid.sample(ss - lx * st_, tt + ly * st_) / px
        b = srgb(a[i])
        out, al = INK.composite(material, f, b, ink, crisp=False, seed=seed)
        a = a.copy()
        a[i] = lin(out)
        return a
    return tex


def glow_tex(grid, color, dark, reach, wall=None):
    """self-lit backboard / wall: dark base + the coloured glow of the tubes (exponential falloff of the
    distance to the tube centre lines)"""
    col = lin(color)

    def tex(q, base, seed=0):
        q = np.asarray(q, float)
        s, t, h = grid.frame.st(q)
        cd = grid.sample(s, t, "cd")
        g = np.exp(-cd / (reach * .35)) * .9 + np.exp(-cd / reach) * .5
        b = np.tile(lin(dark), (len(q), 1)) if wall is None else wall(q)
        return b + col[None, :] * g[:, None] * .5
    return tex


def relief(grid, height, base_sdf=None):
    """raised letters standing `height` proud of the frame"""
    def fn(q):
        s, t, h = grid.frame.st(q)
        a = grid.sample(s, t)
        b = np.abs(h - height * .5) - height * .5
        w = np.stack([a, b], -1)
        return np.minimum(np.maximum(a, b), 0) + np.sqrt((np.maximum(w, 0) ** 2).sum(-1))
    return fn


def tube(grid, r, lift):
    """glass / icing tubes along the stroke centre lines, `lift` above the frame"""
    def fn(q):
        s, t, h = grid.frame.st(q)
        cd = grid.sample(s, t, "cd")
        return np.sqrt(cd * cd + (h - lift) ** 2) - r
    return fn


def grooved(board_fn, grid, depth):
    """the board with the letters cut `depth` into it (a V-ish groove: narrower at the bottom)"""
    def fn(q):
        d = board_fn(q)
        s, t, h = grid.frame.st(q)
        a = grid.sample(s, t) + np.clip(-h, 0, depth) * .6
        b = np.abs(h + depth * .5) - depth * .5 - .002
        w = np.stack([a, b], -1)
        g = np.minimum(np.maximum(a, b), 0) + np.sqrt((np.maximum(w, 0) ** 2).sum(-1))
        return np.maximum(d, -g)
    return fn


# ------------------------------------------------------------------------------------------------ carriers
def _ink(spec, surface, material=None):
    return INK.default_ink(material or spec.get("material", "painted"), surface, spec.get("color"))


def _write_parts(spec, grid, board_part, surface_rgb, extra_tex=None, background=None):
    """turn the board part into a written-on board according to the material; returns extra parts"""
    mat = spec.get("material", "painted")
    inkc = _ink(spec, surface_rgb, mat)
    extra = []
    import os
    if os.environ.get("PYDRAW_TEXT", "1") == "0":
        # (legibility bench: the same picture without its writing)
        if background is not None:
            board_part.tex = decal(grid, "printed", surface_rgb, base_tex=extra_tex if extra_tex is not None else board_part.tex,
                                   background=background, off=True)
        elif extra_tex is not None:
            board_part.tex = extra_tex
        return extra
    if mat in ("carved", "engraved"):
        depth = grid.cap * (.12 if mat == "carved" else .08)
        board_part.fn = grooved(board_part.fn, grid, depth)
        groove_col = tuple(np.asarray(surface_rgb) * (.42 if mat == "carved" else .3))   # rule: engraving is filled dark so it reads on pale stone
        board_part.tex = decal(grid, "printed", groove_col if mat == "engraved" else _mix(groove_col, inkc, .5),
                               base_tex=extra_tex if extra_tex is not None else board_part.tex, background=background)
        _only_inside(board_part, grid)
    elif mat in ("gold", "embossed"):
        board_part.tex = decal(grid, "printed", surface_rgb, base_tex=extra_tex if extra_tex is not None else board_part.tex,
                               background=background) if background is not None else board_part.tex
        h = grid.cap * .05
        p = Part(relief(grid, h), (226, 178, 70) if mat == "gold" else surface_rgb, spec=.9 if mat == "gold" else .3,
                 rough=.18 if mat == "gold" else .5)
        if mat == "gold":
            p.metal = 1.0
        extra.append(p)
    elif mat == "neon":
        pass
    elif mat == "icing":
        board_part.tex = decal(grid, "printed", surface_rgb, base_tex=extra_tex if extra_tex is not None else board_part.tex,
                               background=background) if background is not None else board_part.tex
        r = max(grid.cap * .07, float(np.median(grid.rad[grid.rad > 0])) if (grid.rad > 0).any() else grid.cap * .07)
        extra.append(Part(tube(grid, r, r * .6), inkc, spec=.45, rough=.3, sss=.5))
    else:
        board_part.tex = decal(grid, mat, inkc, base_tex=extra_tex if extra_tex is not None else board_part.tex,
                               background=background)
    return extra


def _only_inside(part, grid):
    pass


def _mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def _col(e, default):
    from pydraw.understanding import COLORS
    c = e.get("color")
    return COLORS[c] if c in COLORS else default


def m_sign(spec, e, aspect):
    hw = aspect / 2
    wood = (176, 120, 70)
    # rule: the sign's own material word ("a stone plaque", "a brass plaque") colours the board
    mat_col = {"stone": (165, 162, 155), "marble": (232, 230, 225), "concrete": (170, 170, 165), "brass": (200, 160, 80),
               "bronze": (170, 115, 60), "metal": (180, 184, 190), "steel": (180, 184, 190), "slate": (70, 75, 80)}
    c = _col(e, mat_col.get(str(e.get("material")), wood))
    zf = -.04
    board = Part(lambda p: S.rbox(p, V(0, .7, 0), (hw, .29, .04), .015), c, spec=.15, rough=.7, tex="wood" if c == wood else "stone")
    post = (115, 78, 45)
    parts = [board,
             Part(lambda p: S.rbox(p, V(-hw * .62, .45, .03), (.035, .45, .03), .01), post, tex="wood"),
             Part(lambda p: S.rbox(p, V(hw * .62, .45, .03), (.035, .45, .03), .01), post, tex="wood")]
    if e.get("mounted"):
        parts = [board]   # rule (night, pydraw/attach.py): a sign mounted on a building front has no posts
    fr = PlaneFrame(-hw + .06, hw - .06, .45, .95, zf)
    grid = TextGrid(spec, fr)
    if spec.get("material") not in ("carved", "engraved"):
        board.tex = "wood" if c == wood else None
    parts += _write_parts(spec, grid, board, c, extra_tex="wood" if c == wood else "stone")
    return parts


def m_street(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (30, 120, 70))
    blade_h = .13
    zf = -.012
    fr = PlaneFrame(-hw + .04, hw - .04, 1 - 2 * blade_h + .03, 1 - .03, zf)

    def bg(s, t, a):
        # rule: a street sign = green blade with a white reflective border
        edge = (s < .012) | (s > fr.W - .012) | (t < .012) | (t > fr.H - .012)
        out = np.where(edge[:, None], lin((245, 245, 240)), a)
        return out
    blade = Part(lambda p: S.rbox(p, V(0, 1 - blade_h, 0), (hw, blade_h, .012), .02), c, spec=.35, rough=.4)
    pole = Part(lambda p: S.cylinder(p, V(0, .45, .02), .025, .45, .005), (150, 156, 166), spec=.6, rough=.3)
    fr2 = PlaneFrame(-hw + .02, hw - .02, 1 - 2 * blade_h + .01, 1 - .01, zf)
    grid = TextGrid(spec, fr2, pad=.14)
    parts = [blade, pole]
    parts += _write_parts(spec, grid, blade, c, background=bg)
    return parts


def _brick(q, zf=0.0):
    bw, bh = .14, .055
    row = np.floor(q[:, 1] / bh)
    off = (row % 2) * bw * .5
    mort = ((q[:, 1] % bh) < .008) | (((q[:, 0] + off) % bw) < .008)
    k = np.where(mort, .45, .8 + .2 * S._hash(np.floor((q[:, 0] + off) / bw).astype(np.int64), row.astype(np.int64),
                                                np.zeros(len(q), np.int64), 3))
    return lin((95, 50, 44)) * k[:, None]


def m_neon(spec, e, aspect):
    hw = aspect / 2
    inkc = INK.default_ink("neon", (0, 0, 0), spec.get("color"))
    bcol = (90, 220, 255) if (inkc[2] < 200 or inkc[0] > 200) else (255, 90, 160)
    zb = -.02
    fr = PlaneFrame(-hw * .78, hw * .78, .27, .73, zb - .004)
    grid = TextGrid(spec, fr, pad=.06, reach_units=.35)
    r = max(.007, grid.cap * .045)
    lift = r * 2.2
    # a border tube: a rounded rectangle around the writing
    bx0, bx1, by0, by1 = -hw * .86, hw * .86, .17, .83

    def border(q):
        cx, cy = 0.0, (by0 + by1) / 2
        hx, hy = (bx1 - bx0) / 2, (by1 - by0) / 2
        rr = hy * .35
        qx, qy = np.abs(q[:, 0] - cx) - (hx - rr), np.abs(q[:, 1] - cy) - (hy - rr)
        d2 = np.abs(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr)
        return d2
    import os
    letters_on = os.environ.get("PYDRAW_TEXT", "1") != "0"

    def wall(q):
        return _brick(q) * .22

    def glow(q, base, seed=0):
        s, t, h = fr.st(q)
        cd = grid.sample(s, t, "cd")
        bd = border(q)
        g1 = np.exp(-np.maximum(cd - r, 0) / .05) * .8 + np.exp(-np.maximum(cd - r, 0) / .18) * .35 if letters_on else 0 * cd
        g2 = np.exp(-np.maximum(bd - r, 0) / .05) * .6 + np.exp(-np.maximum(bd - r, 0) / .18) * .25
        b = wall(q) if not getattr(glow, "board", False) else np.tile(lin((14, 12, 20)), (len(q), 1))
        return b + lin(inkc)[None, :] * g1[:, None] * .22 + lin(bcol)[None, :] * g2[:, None] * .16

    def glow_board(q, base, seed=0):
        glow.board = True
        try:
            return glow(q, base, seed)
        finally:
            glow.board = False
    wallp = Part(lambda p: S.rbox(p, V(0, .5, .05), (hw, .5, .05), .005), (95, 50, 44), spec=.05, rough=.9, emit=1.0)
    wallp.tex = glow
    boardp = Part(lambda p: S.rbox(p, V(0, .5, zb + .01), (hw * .9, .37, .01), .02), (14, 12, 20), spec=.3, rough=.4, emit=1.0)
    boardp.tex = glow_board
    tubes = Part(tube(grid, r, lift + .004), inkc, spec=.8, rough=.1, emit=1.0)
    tubes.is_light = True
    tubes.tex = _hot_core(inkc)

    def btube(q):
        return np.sqrt(border(q) ** 2 + (q[:, 2] - (zb - lift)) ** 2) - r
    bt = Part(btube, bcol, spec=.8, rough=.1, emit=1.0)
    bt.tex = _hot_core(bcol)
    if not letters_on:
        return [wallp, boardp, bt]   # (legibility bench: the border tube is decoration, the letters are the writing)
    return [wallp, boardp, tubes, bt]


def _hot_core(c):
    """rule: a neon tube is brighter (whiter) than its colour; emission makes it read as lit glass"""
    h = lin(tuple(min(255, v * .55 + 140) for v in c))

    def tex(q, base, seed=0):
        return np.tile(h, (len(q), 1))
    return tex


def m_banner(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (200, 40, 50))
    zf = -.012

    def cloth(p):
        q = p.copy()
        q[:, 2] -= .02 * np.sin(q[:, 0] * 9)
        return S.rbox(q, V(0, .72, 0), (hw * .93, .2, .008), .004) * .8
    cl = Part(cloth, c, spec=.1, rough=.8)
    fr = PlaneFrame(-hw * .9, hw * .9, .53, .91, zf - .02)
    # rule: the cloth waves, so the decal is projected straight on (frame plane in front of the waves)
    grid = TextGrid(spec, fr, pad=.08)
    parts = [cl,
             Part(lambda p: S.cylinder(p, V(-hw * .96, .5, 0), .018, .5, .005), (120, 85, 50), tex="wood"),
             Part(lambda p: S.cylinder(p, V(hw * .96, .5, 0), .018, .5, .005), (120, 85, 50), tex="wood"),
             Part(lambda p: S.sphere(p, V(-hw * .96, 1.0, 0), .03), (225, 185, 70), spec=.8, rough=.2),
             Part(lambda p: S.sphere(p, V(hw * .96, 1.0, 0), .03), (225, 185, 70), spec=.8, rough=.2)]
    parts += _write_parts(spec, grid, cl, c)
    return parts


def m_billboard(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (250, 205, 60))
    zf = -.03
    panel = Part(lambda p: S.rbox(p, V(0, .72, 0), (hw, .27, .03), .01), c, spec=.2, rough=.6)
    fr = PlaneFrame(-hw + .04, hw - .04, .49, .95, zf)
    grid = TextGrid(spec, fr)
    parts = [panel,
             Part(lambda p: S.rbox(p, V(0, .72, .02), (hw + .02, .29, .02), .005), (230, 230, 228), spec=.3),
             Part(lambda p: S.rbox(p, V(-hw * .5, .23, .03), (.03, .23, .03), .005), (120, 126, 136), spec=.5),
             Part(lambda p: S.rbox(p, V(hw * .5, .23, .03), (.03, .23, .03), .005), (120, 126, 136), spec=.5)]
    parts += _write_parts(spec, grid, panel, c)
    return parts


def m_poster(spec, e, aspect):
    hw = aspect / 2
    movie = any(k in (e.get("word") or "") for k in ("movie", "film", "cinema"))
    c = _col(e, (25, 22, 48) if movie else (240, 234, 220))
    zf = -.012
    paper = Part(lambda p: S.rbox(p, V(0, .52, 0), (hw * .96, .47, .012), .004), (245, 243, 236), spec=.15, rough=.7)
    band_t = .66
    fr_all = PlaneFrame(-hw * .96, hw * .96, .05, .99, zf)
    seed = sum(map(ord, spec["text"]))
    top, bot = (c, tuple(v * .45 for v in c)) if movie else ((110, 170, 225), (245, 190, 120))

    def art(s, t, a):
        # rule: the same poster design as the pixel renderer: sky gradient, stars, a comet, hills, a title band
        W, H = fr_all.W, fr_all.H
        u, v = s / W, t / H
        g = lin(top)[None, :] * (1 - v[:, None]) + lin(bot)[None, :] * v[:, None]
        border = (u < .035) | (u > .965) | (v < .025) | (v > .975)
        if movie:
            st = (S._hash(np.floor(s * 160).astype(np.int64), np.floor(t * 160).astype(np.int64), np.zeros(len(s), np.int64), seed) > .985) & (v < .55)
            g[st] = lin((255, 250, 225))
            cx, cy = .68, .3
            ax, ay = cx - .55, cy - .17
            dx, dy = u - cx, v - cy
            L = math.hypot(ax, ay)
            tt = np.clip(-(dx * ax / L + dy * ay / L) / L, 0, 1)
            dd = np.hypot(dx + tt * ax, dy + tt * ay)
            tail = dd < .045 * (1 - tt) + .004
            g[tail] = g[tail] * .3 + lin((200, 225, 255)) * .9
            g[np.hypot(dx, dy) < .045] = lin((255, 252, 235)) * 1.2
            hill = v > .58 - .07 * np.sin(u * 5 + 1) * (u > .0)
            g[hill] = lin((12, 10, 25))
        else:
            g[np.hypot(u - .5, v - .4) < .18] = lin((255, 225, 120))
            g[v > .6 - .06 * np.sin(u * 7)] = lin((70, 110, 90))
        band = v > band_t
        g[band] = lin((12, 10, 25)) if movie else lin((250, 248, 240))
        g[border] = lin((245, 243, 236))
        return g
    fr = PlaneFrame(-hw * .86, hw * .86, .05 + .03, .05 + (1 - band_t) * .94 - .01, zf)
    grid = TextGrid(spec, fr)
    sp = dict(spec)
    if not sp.get("color"):
        sp["color"] = None
    parts = [paper, Part(lambda p: S.capsule(p, (0, .9, .02), (0, 0, .35), .012), (120, 90, 60), tex="wood")]
    band_rgb = (12, 10, 25) if movie else (250, 248, 240)
    paper.tex = None
    inkc = _ink(sp, band_rgb, sp.get("material", "printed"))

    def full(q, base, seed=0):
        s, t, h = fr_all.st(q)
        a = art(s, t, base)
        return np.where((h > -.02)[:, None], a, base)
    import os
    paper.tex = decal(grid, sp.get("material", "printed"), inkc, base_tex=full, off=os.environ.get("PYDRAW_TEXT", "1") == "0")
    return parts


def m_chalkboard(spec, e, aspect):
    hw = aspect / 2
    white = spec.get("kind") == "whiteboard"
    slate = (245, 246, 244) if white else (38, 58, 50)
    zf = -.03
    frame = Part(lambda p: S.rbox(p, V(0, .55, .005), (hw * .92, .44, .022), .01), (150, 100, 58), tex="wood", spec=.2)
    board = Part(lambda p: S.rbox(p, V(0, .55, 0), (hw * .84, .38, .03), .002), slate, spec=.1 if not white else .6,
                 rough=.9 if not white else .2)
    legs = [Part(lambda p: S.capsule(p, (-hw * .82, .2, .01), (-hw * .92, 0, .01), .022), (130, 88, 50), tex="wood"),
            Part(lambda p: S.capsule(p, (hw * .82, .2, .01), (hw * .92, 0, .01), .022), (130, 88, 50), tex="wood"),
            Part(lambda p: S.capsule(p, (-hw * .7, .95, .03), (-hw * .7, 0, .35), .016), (130, 88, 50), tex="wood"),
            Part(lambda p: S.capsule(p, (hw * .7, .95, .03), (hw * .7, 0, .35), .016), (130, 88, 50), tex="wood")]
    fr = PlaneFrame(-hw * .8, hw * .8, .2, .9, zf)
    grid = TextGrid(spec, fr, pad=.07)
    sp = dict(spec)
    if white and sp.get("material") == "chalk":
        sp["material"] = "marker"

    def smudge(q, base, seed=0):
        if white:
            return base * np.ones((len(q), 1))
        n = S.fbm(q * 6, 3, 11)
        return base * (0.88 + .25 * n)[:, None]
    parts = [frame, board] + legs
    parts += _write_parts(sp, grid, board, slate, extra_tex=smudge)
    return parts


def m_mug(spec, e, aspect):
    c = _col(e, (240, 238, 232))
    R, cx = .4, -.1
    hh = .45

    def body(p):
        outer = S.cylinder(p, V(cx, hh, 0), R, hh, .03)
        inner = S.cylinder(p, V(cx, hh + .08, 0), R - .045, hh, .02)
        return np.maximum(outer, -inner)

    def handle(p):
        q = p - V(cx + R + .02, .5, 0)
        # torus in the x-y plane
        x = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - .17
        d = np.sqrt(x * x + q[:, 2] ** 2) - .05
        return np.maximum(d, -(q[:, 0] + .02))
    bd = Part(body, c, spec=.6, rough=.2)
    coffee = Part(lambda p: S.cylinder(p, V(cx, .82, 0), R - .05, .02, 0), (70, 42, 28), spec=.7, rough=.1)
    fr = CylFrame(cx, 0.0, R, .12, .82, arc=.9)
    grid = TextGrid(spec, fr, pad=.06)
    parts = [bd, Part(handle, c, spec=.6, rough=.2), coffee]
    parts += _write_parts(spec, grid, bd, c)
    return parts


def m_cake(spec, e, aspect):
    c = _col(e, (250, 232, 236))
    R = .56
    top = .62
    trim = (240, 110, 150) if sum(c) > 600 else (255, 250, 250)
    cake = Part(lambda p: S.cylinder(p, V(0, top / 2 + .04, 0), R, top / 2, .04), c, spec=.25, rough=.5, sss=.4)
    plate = Part(lambda p: S.cylinder(p, V(0, .02, 0), R * 1.18, .02, .01), (235, 238, 242), spec=.7, rough=.15)
    rim = Part(lambda p: S.torus(p, V(0, top + .04, 0), R - .03, .04), trim, spec=.4, rough=.3)
    base_rim = Part(lambda p: S.torus(p, V(0, .08, 0), R + .005, .035), trim, spec=.4, rough=.3)
    parts = [plate, cake, rim, base_rim]
    cols = [(250, 120, 160), (120, 190, 250), (250, 220, 90), (150, 220, 140)]
    for k, (dx, dz) in enumerate(((-.28, -.1), (-.09, .12), (.12, -.08), (.3, .1))):
        parts.append(Part((lambda dx, dz: lambda p: S.cylinder(p, V(dx, top + .17, dz), .022, .12, .005))(dx, dz), cols[k], spec=.3))
        fl = Part((lambda dx, dz: lambda p: S.ellipsoid(p, V(dx, top + .33, dz), V(.022, .04, .022)))(dx, dz), (255, 190, 80), emit=1.0)
        fl.is_light = True
        parts.append(fl)
    fr = CylFrame(0, 0, R, .14, top - .0, arc=1.05)
    grid = TextGrid(spec, fr, pad=.07)
    parts += _write_parts(spec, grid, cake, c)
    return parts


def m_book(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (30, 80, 120))
    d = .07
    zf = -d
    cover = Part(lambda p: S.rbox(p, V(0, .5, 0), (hw, .5, d), .012), c, spec=.25, rough=.5)
    pages = Part(lambda p: S.rbox(p, V(.01, .5, 0), (hw - .005, .485, d * .8), .002), (240, 232, 210), tex="speckle")
    sp = dict(spec)
    if sp.get("material", "printed") == "printed" and not sp.get("color"):
        sp["material"] = "gold"   # rule: hardback titles are gold-blocked unless a colour is asked for
    fr = PlaneFrame(-hw + .12, hw - .06, .56, .9, zf)
    grid = TextGrid(sp, fr, pad=.1)
    tl = spec["text"].lower()
    waves = any(k in tl for k in ("ocean", "sea", "wave", "water", "tide"))
    fr_all = PlaneFrame(-hw, hw, 0, 1, zf)

    def art(s, t, a):
        u, v = s / fr_all.W, t / fr_all.H
        g = a.copy()
        g[u < .12] *= .7   # spine shadow
        frame = ((np.abs(u - .12 - .82 / 2 + .41) < 10) & (((np.abs(v - .1) < .006) | (np.abs(v - .44) < .006)) & (u > .16) & (u < .95)
                 | ((np.abs(u - .16) < .006) | (np.abs(u - .95) < .006)) & (v > .1) & (v < .44)))
        g[frame] = lin((225, 185, 90))
        if waves:
            for k in range(3):
                wv = np.abs(v - (.68 + .07 * k) - .018 * np.sin(u * 30)) < .008
                g[wv & (u > .18) & (u < .93)] = lin((150, 200, 230))
        else:
            rr = np.hypot((u - .55) * fr_all.W, (v - .7) * fr_all.H)
            g[(rr < .1) & (rr > .07)] = lin((225, 185, 90))
        return g
    parts = [cover, pages]
    parts += _write_parts(sp, grid, cover, c, background=art)
    if sp["material"] == "gold":
        cover.tex = decal(grid, "printed", c, background=art, base_tex=None)
        cover.tex = _bg_only(art, fr_all)
    return parts


def _bg_only(art, fr):
    def tex(q, base, seed=0):
        s, t, h = fr.st(q)
        a = np.tile(np.asarray(base, float).reshape(-1, 3)[:1], (len(q), 1)) if np.ndim(base) == 1 else np.asarray(base, float)
        a = a * (0.96 + .08 * S.noise3(q * 12, seed)[:, None])
        out = art(s, t, a)
        return np.where((h > -.03)[:, None], out, a)
    return tex


def m_shirt(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (245, 245, 242))
    d = .04

    def shirt(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        body = S.rbox(p, V(0, .47, 0), (hw * .58, .45, d), .03)
        # sleeves: boxes rotated in the x-y plane
        out = body
        for sgn in (-1, 1):
            cx, cy = sgn * hw * .74, .76
            a = sgn * .65
            ca, sa = math.cos(a), math.sin(a)
            qx, qy = (x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca
            q = np.stack([qx, qy, z], -1)
            out = S.smin(out, S.rbox(q, V(0, 0, 0), (.2, .12, d * .9), .03), .03)
        neck = np.sqrt(x ** 2 + ((y - .95) * 1.3) ** 2) - .11
        return np.maximum(out, -neck)
    sh = Part(shirt, c, spec=.05, rough=.9)
    hanger = Part(lambda p: np.minimum(S.capsule(p, (-hw * .55, .9, .0), (0, .99, 0), .012),
                                       np.minimum(S.capsule(p, (hw * .55, .9, 0), (0, .99, 0), .012),
                                                  S.capsule(p, (0, .99, 0), (0, 1.06, 0), .01))), (150, 150, 160), spec=.8, rough=.2)
    fr = PlaneFrame(-hw * .48, hw * .48, .35, .78, -d)
    grid = TextGrid(spec, fr)
    parts = [sh, hanger]
    parts += _write_parts(spec, grid, sh, c)
    return parts


def m_storefront(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (180, 70, 60))
    zf = -.05
    wall = Part(lambda p: S.rbox(p, V(0, .5, .05), (hw, .5, .05), .005), c, tex="stone", spec=.1, rough=.8)
    board = Part(lambda p: S.rbox(p, V(0, .82, -.01), (hw * .86, .1, .04), .01), (35, 45, 40), spec=.3, rough=.4)

    def awning(p):
        q = p - V(0, .62, -.12)
        # a slab tilted down toward the viewer
        a = .55
        ca, sa = math.cos(a), math.sin(a)
        y2 = q[:, 1] * ca + q[:, 2] * sa
        z2 = -q[:, 1] * sa + q[:, 2] * ca
        return S.rbox(np.stack([q[:, 0], y2, z2], -1), V(0, 0, 0), (hw * .92, .012, .13), .006)

    def stripes(q, base, seed=0):
        k = (np.floor((q[:, 0] + hw) / (aspect / 10)) % 2).astype(bool)
        return np.where(k[:, None], lin((245, 242, 235)), lin((200, 50, 60)))
    aw = Part(awning, (200, 50, 60), spec=.1, rough=.8)
    aw.tex = stripes
    glass = Part(lambda p: S.rbox(p, V(-hw * .3, .27, -.005), (hw * .5, .22, .01), .004), (60, 90, 115), spec=1.0, rough=.05)
    door = Part(lambda p: S.rbox(p, V(hw * .55, .25, -.005), (hw * .22, .25, .012), .004), (90, 55, 40), tex="wood")
    fr = PlaneFrame(-hw * .82, hw * .82, .73, .91, zf)
    grid = TextGrid(spec, fr, pad=.1)
    sp = dict(spec)
    if sp.get("material") in (None, "painted") and not sp.get("color"):
        sp["material"] = "gold"
    parts = [wall, board, aw, glass, door]
    parts += _write_parts(sp, grid, board, (35, 45, 40))
    return parts


def m_gravestone(spec, e, aspect):
    hw = aspect / 2
    stone = _col(e, (150, 150, 148))
    d = .09

    def slab(p):
        b = S.rbox(p, V(0, .35, 0), (hw * .9, .35, d), .02)
        q = p - V(0, .66, 0)
        cyl = np.maximum(np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - hw * .9, np.abs(q[:, 2]) - d)
        return np.minimum(b, cyl)
    st = Part(slab, stone, tex="stone", spec=.15, rough=.7)
    mound = Part(lambda p: S.ellipsoid(p, V(0, 0, 0), V(hw * 1.3, .06, .3)), (80, 120, 60), tex="leaves")
    fr = PlaneFrame(-hw * .75, hw * .75, .25, .8, -d)
    grid = TextGrid(spec, fr, pad=.08)
    parts = [st, mound]
    parts += _write_parts(spec, grid, st, stone, extra_tex="stone")
    return parts


def m_card(spec, e, aspect):
    hw = aspect / 2
    c = _col(e, (252, 248, 236))
    card = Part(lambda p: S.rbox(p, V(0, .5, 0), (hw, .5, .006), .002), c, spec=.1, rough=.8)
    leg = Part(lambda p: S.rbox(S.rot_y(p - V(0, .45, .2), 0) if False else p, V(0, .45, .22), (hw * .9, .45, .004), .002), tuple(v * .9 for v in c))
    fr = PlaneFrame(-hw * .85, hw * .85, .1, .9, -.006)
    grid = TextGrid(spec, fr, pad=.08)
    parts = [card]
    parts += _write_parts(spec, grid, card, c)
    return parts


BUILDERS = {"sign": m_sign, "plaque": m_sign, "generic": m_sign, "street": m_street, "neon": m_neon, "banner": m_banner,
            "billboard": m_billboard, "poster": m_poster, "chalkboard": m_chalkboard, "whiteboard": m_chalkboard,
            "mug": m_mug, "cake": m_cake, "book": m_book, "shirt": m_shirt, "storefront": m_storefront,
            "gravestone": m_gravestone, "card": m_card}


def carrier_model(spec, inst, ent, existing, trace=None):
    """-> (fn(col, inst) -> parts, aspect) for pydraw3d"""
    from .understand import KIND_INFO
    kind = spec.get("kind", "generic")
    if kind in BUILDERS and (kind != "generic" or inst.concept == "sign" or existing is None):
        aspect = KIND_INFO.get(kind, KIND_INFO["generic"])[1]

        def fn(col, it=None):
            return BUILDERS[kind](spec, ent, aspect)
        if trace is not None:
            trace.append("typography(3d): %s carrier for %r (%s)" % (kind, spec["text"], spec.get("material")))
        return fn, aspect
    # rule: any other object gets the writing as a decal projected straight onto its front (all parts)
    efn, aspect = existing

    def fn2(col, it=None):
        parts = efn(col, it)
        hw = aspect / 2
        fr = ProjFrame(-hw * .7, hw * .7, .3, .75, 0.0)
        grid = TextGrid(spec, fr)
        mat = spec.get("material", "painted")
        if mat in ("carved", "engraved", "neon", "icing", "gold", "embossed"):
            mat = "painted"
        for pt in parts:
            inkc = _ink(spec, tuple(pt.color), mat)
            pt.tex = decal(grid, mat, inkc, base_tex=pt.tex)
        return parts
    if trace is not None:
        trace.append("typography(3d): projected %r onto %s" % (spec["text"], inst.concept))
    return fn2, aspect
