"""body lane study sheet (wave 17): one part alone, front / three-quarter / profile / back under one key light, plus
line art, cel and pixel art at three sizes. A stop-gap until depict's tools/unit_sheet.py lands (then this calls it).

  PYTHONPATH=$PWD OMP_NUM_THREADS=2 python tools/body_study.py torso m out/wave17_body/torso_m.png [size]

Pure numpy + PIL, CPU, sequential (one process)."""
import sys
import time
import numpy as np
from PIL import Image, ImageDraw

from pydraw.anatomy import core

MATC = {1: (.90, .70, .58), 12: (.36, .45, .62), 13: (.30, .28, .26), 14: (.18, .15, .13)}


def shade(G, cel=False):
    S = G["size"]
    hit = G["hit"]
    img = np.ones((S, S, 3), np.float32) * np.array([.93, .92, .90], np.float32)
    if not hit.any():
        return img
    N = G["Nv"][hit]
    L = G["light"]
    ndl = np.clip(N @ L, -1, 1)
    sh = G["shadow"][hit]
    ao = G["ao"][hit]
    mat = G["mat"][hit]
    base = np.array([MATC.get(int(m), (.7, .7, .7)) for m in range(20)], np.float32)[np.clip(mat, 0, 19)]
    alb = G["part"].albedo(G["P"][hit], G["N"][hit], mat) if hasattr(G["part"], "albedo") else None
    if alb is not None:
        ok = np.isfinite(alb[:, 0])
        base[ok] = alb[ok]
    if cel:
        lit = (np.clip(ndl, 0, 1) * sh > .28).astype(np.float32)
        k = .62 + .38 * lit
        col = base * k[:, None]
        col = col * np.where(lit[:, None] > 0, 1, np.array([.92, .9, 1.05]))
    else:
        key = np.clip(ndl, 0, 1) * sh
        wrap = np.clip((ndl + .35) / 1.35, 0, 1)        # a warm shadow edge
        sky = .5 + .5 * N[:, 1]
        rim = np.clip(1 - N[:, 2], 0, 1) ** 3 * .12
        col = base * (key[:, None] * np.array([1.0, .97, .92]) * .72 + .34 * sky[:, None] * np.array([.85, .9, 1.0])
                      + .10 * (wrap - key)[:, None] * np.array([1, .45, .35])) * (.72 + .28 * ao[:, None]) + rim[:, None]
    img[hit] = np.clip(col, 0, 1)
    return img


def lineart(G, thick=1):
    S = G["size"]
    hit = G["hit"]
    dep = np.where(hit, G["depth"], -1e3).astype(np.float32)
    N = G["Nv"]
    e = np.zeros((S, S), bool)
    scale = G["view"].scale
    for dy, dx in ((0, 1), (1, 0)):
        a = np.roll(np.roll(dep, dy, 0), dx, 1)
        b = np.roll(np.roll(N, dy, 0), dx, 1)
        h2 = np.roll(np.roll(hit, dy, 0), dx, 1)
        sil = hit != h2
        dz = np.abs(dep - a) * scale > 3.0
        nd = (1 - (N * b).sum(-1)) > .35
        mb = np.roll(np.roll(G["mat"], dy, 0), dx, 1) != G["mat"]
        e |= sil | (hit & h2 & (dz | nd | mb))
    img = np.ones((S, S, 3), np.float32) * .97
    img[e] = (.12, .1, .1)
    im = Image.fromarray((img * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for name, Lc, xy, vis in G["lines2d"]:
        pts = [tuple(map(float, p)) for p, v in zip(xy, vis) if v]
        if len(pts) > 1:
            dr.line(pts, fill=(60, 50, 50), width=1)
    return np.asarray(im).astype(np.float32) / 255


def pixel(img_lit, G, px_h):
    """reduce to px_h tall (the part's bbox), 3 tones per material, a selective dark outline; shown blown up"""
    hit = G["hit"]
    ys, xs = np.nonzero(hit)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    h = y1 - y0
    f = h / px_h
    W = max(1, int(round((x1 - x0) / f)))
    crop = img_lit[y0:y1, x0:x1]
    m = hit[y0:y1, x0:x1].astype(np.float32)
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize((W, px_h), Image.BOX)
    mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, px_h), Image.BOX)) > 110
    a = np.asarray(im).astype(np.float32) / 255
    # 4 luminance bands -> posterised tones
    lum = a.mean(-1, keepdims=True)
    q = np.round(np.clip(lum, 0, 1) * 4) / 4
    a = np.clip(a / np.maximum(lum, 1e-3) * (q * .85 + .12), 0, 1)
    out = np.ones((px_h + 2, W + 2, 3), np.float32) * .93
    out[1:-1, 1:-1][mm] = a[mm]
    M = np.zeros((px_h + 2, W + 2), bool)
    M[1:-1, 1:-1] = mm
    edge = ~M & (np.roll(M, 1, 0) | np.roll(M, -1, 0) | np.roll(M, 1, 1) | np.roll(M, -1, 1))
    out[edge] = (.2, .14, .14)
    return out


def blow(a, k):
    return np.kron(a, np.ones((k, k, 1), np.float32))


def sheet(part, path, size=384, views=((0, "front"), (35, "3/4"), (90, "profile"), (180, "back")), pitch=0.0):
    t0 = time.time()
    lit, Gs = [], []
    lo, hi = part.bounds()
    span = float(max(hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2]))
    scale = size * .88 / span
    centre = None
    for yaw, name in views:
        v = core.View(yaw=yaw, pitch=pitch, size=size, scale=scale)
        G = core.trace(part, v, size=size, steps=90, shadows=True, ao=True)
        Gs.append(G)
        lit.append(shade(G))
    row1 = np.concatenate(lit, 1)
    cel0 = shade(Gs[0], cel=True)
    cel1 = shade(Gs[1], cel=True)
    la = lineart(Gs[0])
    la1 = lineart(Gs[1])
    row2 = np.concatenate([la, la1, cel0, cel1], 1)
    # pixel art at three sizes, each blown up to fit a size x size cell
    cells = []
    for ph in (32, 64, 128):
        p = pixel(lit[0], Gs[0], ph)
        k = max(1, int(size * .9 // max(p.shape[0], p.shape[1])))
        b = blow(p, k)
        cell = np.ones((size, size, 3), np.float32) * .93
        hh, ww = min(size, b.shape[0]), min(size, b.shape[1])
        y0, x0 = (size - hh) // 2, (size - ww) // 2
        cell[y0:y0 + hh, x0:x0 + ww] = b[:hh, :ww]
        cells.append(cell)
    p1 = pixel(lit[1], Gs[1], 64)
    k = max(1, int(size * .9 // max(p1.shape)))
    b = blow(p1, k)
    cell = np.ones((size, size, 3), np.float32) * .93
    hh, ww = min(size, b.shape[0]), min(size, b.shape[1])
    cell[(size - hh) // 2:(size - hh) // 2 + hh, (size - ww) // 2:(size - ww) // 2 + ww] = b[:hh, :ww]
    cells.append(cell)
    row3 = np.concatenate(cells, 1)
    img = np.concatenate([row1, row2, row3], 0)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    labels = [n for _, n in views] + ["line front", "line 3/4", "cel front", "cel 3/4", "pixel 32", "pixel 64", "pixel 128",
                                     "pixel 64 3/4"]
    for i, t in enumerate(labels):
        dr.text(((i % 4) * size + 4, (i // 4) * size + 4), t, fill=(40, 40, 40))
    im.save(path, optimize=True)
    return time.time() - t0, Gs


def build(kind, typ, **kw):
    from pydraw.anatomy import person
    fem = 1.0 if typ == "f" else 0.0
    child = 1.0 if typ == "c" else 0.0
    if kind == "torso":
        T, J = person.torso_study(fem, child, **kw)
        return T
    if kind == "person":
        return person.Person(sex=("f" if typ == "f" else "m"), age=("child" if typ == "c" else "adult"), **kw)
    if kind in ("arm", "leg"):
        from pydraw.anatomy import limbs
        return limbs.study(kind, fem, child, **kw)
    raise SystemExit("unknown kind " + kind)


if __name__ == "__main__":
    kind, typ, path = sys.argv[1], sys.argv[2], sys.argv[3]
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 384
    kw = {}
    for a in sys.argv[5:]:
        k, v = a.split("=")
        try:
            kw[k] = float(v)
        except ValueError:
            kw[k] = v
    part = build(kind, typ, **kw)
    dt, _ = sheet(part, path, size)
    print(f"{path} {dt:.1f}s")


class Crop:
    """trace only a sub-box of a part (zoomed studies of one region of the assembled person)"""

    def __init__(self, part, lo, hi):
        self.part, self.lo, self.hi = part, np.asarray(lo, float), np.asarray(hi, float)
        self.name = getattr(part, "name", "crop")

    def eval(self, p, want_mat=False):
        return self.part.eval(p, want_mat)

    def bounds(self):
        return self.lo, self.hi

    def landmarks(self):
        return self.part.landmarks()

    def lines(self):
        return self.part.lines()

    def albedo(self, P, N, mat):
        return self.part.albedo(P, N, mat)


def zoom(part, path, y0, y1, size=512, views=((0, "front"), (35, "3/4"), (90, "profile"), (180, "back"))):
    lo, hi = part.bounds()
    c = Crop(part, (lo[0], y0, lo[2]), (hi[0], y1, hi[2]))
    imgs = []
    for yaw, name in views:
        G = core.trace(c, core.View(yaw=yaw, size=size), size=size, steps=90)
        imgs.append(shade(G))
    im = Image.fromarray((np.clip(np.concatenate(imgs, 1), 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for i, (_, n) in enumerate(views):
        dr.text((i * size + 4, 4), n, fill=(40, 40, 40))
    im.save(path, optimize=True)


def official(part, path, title=None, half=False, skin=None, lm_names=None):
    """depict's tools/unit_sheet.py sheet (the UNITS.md spec) + a 4th column: the front with the landmarks dotted and
    named (critic9's extra panel) and the BACK view (scapulae, spine furrow, glutes)"""
    sys.path.insert(0, "tools")
    import unit_sheet as us
    from pydraw.anatomy import render as R
    out = us.sheet(part, path, title=title, half=False, skin=skin)
    G0 = out["G"][0]
    T = us.T
    front = us._u8(R.shade(G0, skin))
    im = Image.fromarray(front)
    dr = ImageDraw.Draw(im)
    for n, (x, y, vis) in G0["lm2d"].items():
        if lm_names and n not in lm_names:
            continue
        c = (200, 30, 30) if vis else (60, 90, 200)
        dr.ellipse((x - 2, y - 2, x + 2, y + 2), fill=c)
        if vis:
            dr.text((x + 3, y - 5), n, fill=(90, 20, 20))
    lo, hi = part.bounds()
    span = float(np.max(np.asarray(hi) - np.asarray(lo)))
    Gb = core.trace(part, core.View(yaw=180, size=T, scale=T * .84 / span), size=T)
    back = us._u8(R.shade(Gb, skin))
    base = Image.open(path)
    W, Hh = base.size
    canvas = Image.new("RGB", (W + T, Hh), (238, 238, 238))
    canvas.paste(base, (0, 0))
    canvas.paste(im, (W, 28))
    canvas.paste(Image.fromarray(back), (W, 28 + T))
    d = ImageDraw.Draw(canvas)
    d.text((W + 6, 32), "landmarks (front)", fill=(60, 60, 60))
    d.text((W + 6, 28 + T + 4), "back yaw 180", fill=(60, 60, 60))
    if half:
        canvas = canvas.resize((canvas.width // 2, canvas.height // 2), Image.LANCZOS)
    canvas.save(path, optimize=True)
    return out
