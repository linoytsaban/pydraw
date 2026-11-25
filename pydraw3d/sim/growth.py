"""Growth and pattern-forming processes (wave 12). Pure numpy / scipy, each runs in about a second.

  dla2d            diffusion-limited aggregation with many simultaneous walkers (frost dendrites, sea fans)
  dbm_lightning    dielectric-breakdown model: a channel grows into the cell with the highest electric potential
                   gradient (Laplace solved by relaxation each step), probability ~ phi^eta (Niemeyer et al. 1984)
  space_colonize   Runions et al. 2007 space colonisation: branches grow towards free attraction points
                   (ivy on a wall, coral, roots)
  gray_scott       reaction-diffusion (brain-coral grooves, labyrinths, spots)
  drying_cracks    a shrinking spring lattice with random strengths: the most strained bonds break first, the
                   network relaxes, more break -> the hierarchical T-junction cracks of drying mud (periodic)
  werner_dunes     Werner (1995) slab model of wind-blown sand with shadow zones and avalanching (periodic)

Trees come back as (points (n, d), parent (n,) with -1 for roots), so callers can turn them into tubes whose
radius follows the pipe model (r^2 = sum of children's r^2).
"""
import math
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage

N4 = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]])
N8 = np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]])


def pipe_radii(parent, r_tip=1.0, exp=2.0):
    """radius per node from the pipe model: tips r_tip, each node's r^exp is the sum over its children"""
    n = len(parent)
    order = np.argsort(-depth_of(parent))
    w = np.zeros(n)
    nchild = np.bincount(parent[parent >= 0], minlength=n)
    w[nchild == 0] = r_tip ** exp
    for i in order:
        if nchild[i] == 0 and w[i] == 0:
            w[i] = r_tip ** exp
        p = parent[i]
        if p >= 0:
            w[p] += w[i]
    return w ** (1 / exp)


def depth_of(parent):
    n = len(parent)
    d = np.full(n, -1)
    d[parent < 0] = 0
    for _ in range(n):
        m = (d < 0) & (parent >= 0)
        if not m.any():
            break
        ok = m & (d[np.maximum(parent, 0)] >= 0)
        if not ok.any():
            break
        d[ok] = d[parent[ok]] + 1
    return d


def chains(parent):
    """split a tree into polylines (lists of node indices) that run from a branch point to a tip"""
    n = len(parent)
    kids = [[] for _ in range(n)]
    for i, p in enumerate(parent):
        if p >= 0:
            kids[p].append(i)
    out = []
    starts = [i for i in range(n) if parent[i] < 0]
    stack = [(s, [s]) for s in starts]
    while stack:
        i, path = stack.pop()
        ks = kids[i]
        if not ks:
            out.append(path)
            continue
        # rule: the heaviest child continues the current line, the others start new lines at the branch point
        for j, k in enumerate(ks):
            if j == 0:
                stack.append((k, path + [k]))
            else:
                stack.append((k, [i, k]))
    return out


# ------------------------------------------------------------------------------------------------ DLA
def dla2d(seed_mask, target, walkers=3000, stick=1.0, seed=0, bias=(0.0, 0.0), spawn=None, max_iter=4000):
    """grow from seed_mask (H, W bool) until `target` cells stuck. bias: drift per step (dy, dx) probability.
    spawn(rng, k) -> (k, 2) int start cells (default: uniform over free cells).
    Returns (cells (n, 2) in stick order, parent (n,), age (H, W) with -1 = empty)."""
    rng = np.random.default_rng(seed)
    H, W = seed_mask.shape
    occ = seed_mask.copy()
    age = np.where(occ, 0, -1)
    owner = np.full((H, W), -1)
    cells = [tuple(c) for c in np.argwhere(occ)]
    for k, c in enumerate(cells):
        owner[c] = k
    parent = [-1] * len(cells)

    def new(k):
        if spawn is not None:
            return spawn(rng, k)
        return np.stack([rng.integers(0, H, k), rng.integers(0, W, k)], 1)
    P = new(walkers)
    it = 0
    n0 = len(cells)
    while len(cells) - n0 < target and it < max_iter:
        it += 1
        mv = N4[rng.integers(0, 4, len(P))]
        if bias[0] or bias[1]:
            b = rng.random(len(P))
            mv[b < abs(bias[0])] = [int(np.sign(bias[0])), 0]
            mv[(b >= abs(bias[0])) & (b < abs(bias[0]) + abs(bias[1]))] = [0, int(np.sign(bias[1]))]
        P = P + mv
        P[:, 0] = np.clip(P[:, 0], 0, H - 1)
        P[:, 1] %= W
        bad = occ[P[:, 0], P[:, 1]]
        if bad.any():
            P[bad] = new(int(bad.sum()))
        # neighbours occupied?
        hit = np.zeros(len(P), bool)
        nb_owner = np.full(len(P), -1)
        for d in N8:
            y = np.clip(P[:, 0] + d[0], 0, H - 1)
            x = (P[:, 1] + d[1]) % W
            o = occ[y, x]
            nb_owner = np.where(o & (nb_owner < 0), owner[y, x], nb_owner)
            hit |= o
        hit &= rng.random(len(P)) < stick
        if hit.any():
            idx = np.nonzero(hit)[0]
            for j in idx:
                y, x = P[j]
                if occ[y, x]:
                    continue
                occ[y, x] = True
                age[y, x] = it
                owner[y, x] = len(cells)
                cells.append((y, x))
                parent.append(int(nb_owner[j]))
            P[idx] = new(len(idx))
    return np.array(cells), np.array(parent), age


# ------------------------------------------------------------------------------------------------ lightning
def dbm_lightning(W=90, H=150, eta=2.6, seed=0, relax=30, x0=None):
    """a lightning channel from the top row to the ground (bottom row). Returns (cells (n,2) [y, x], parent,
    main path indices from the strike point back to the cloud)."""
    rng = np.random.default_rng(seed)
    phi = np.tile(np.linspace(0, 1, H)[:, None], (1, W))
    ch = np.zeros((H, W), bool)
    x0 = W // 2 if x0 is None else x0
    ch[0, x0] = True
    cells, parent = [(0, x0)], [-1]
    owner = -np.ones((H, W), int)
    owner[0, x0] = 0
    for step in range(H * 6):
        for _ in range(relax):
            # Jacobi relaxation of Laplace's equation; the channel is at the cloud's potential 0, the ground 1
            p = phi.copy()
            phi[1:-1, 1:-1] = .25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
            phi[1:-1, 0] = phi[1:-1, 1]
            phi[1:-1, -1] = phi[1:-1, -2]
            phi[-1] = 1
            phi[0] = 0
            phi[ch] = 0
        dil = ndimage.binary_dilation(ch, structure=np.ones((3, 3))) & ~ch
        cand = np.argwhere(dil)
        w = np.maximum(phi[cand[:, 0], cand[:, 1]], 0) ** eta
        if w.sum() <= 0:
            break
        j = rng.choice(len(cand), p=w / w.sum())
        y, x = cand[j]
        # attach to a neighbouring channel cell (prefer the one above)
        best = None
        for dy, dx in ((-1, 0), (-1, -1), (-1, 1), (0, -1), (0, 1), (1, 0), (1, -1), (1, 1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and ch[yy, xx]:
                best = owner[yy, xx]
                break
        ch[y, x] = True
        owner[y, x] = len(cells)
        cells.append((y, x))
        parent.append(best)
        if y >= H - 2:
            break
    parent = np.array(parent)
    main = [len(cells) - 1]
    while parent[main[-1]] >= 0:
        main.append(parent[main[-1]])
    return np.array(cells), parent, main


# ------------------------------------------------------------------------------------------------ space colonisation
def space_colonize(attractors, roots, step=.02, influence=.12, kill=.03, iters=300, seed=0, tropism=None, jitter=.15):
    """attractors (m, d) free points; roots (r, d) starting nodes. Returns (nodes (n, d), parent (n,))."""
    rng = np.random.default_rng(seed)
    A = np.asarray(attractors, float).copy()
    nodes = [np.asarray(r, float) for r in roots]
    parent = [-1] * len(nodes)
    d = A.shape[1]
    for it in range(iters):
        if len(A) == 0:
            break
        N = np.array(nodes)
        tree = cKDTree(N)
        dist, near = tree.query(A, k=1)
        ok = dist < influence
        if not ok.any():
            # rule: nothing in reach -> the tips creep forward along their last direction (ivy keeps climbing)
            break
        grow = {}
        for a, n_ in zip(A[ok], near[ok]):
            v = a - N[n_]
            v /= np.linalg.norm(v) + 1e-12
            grow.setdefault(n_, []).append(v)
        for n_, vs in grow.items():
            v = np.mean(vs, 0)
            if tropism is not None:
                v = v + tropism
            v = v + rng.normal(0, jitter, d)
            v /= np.linalg.norm(v) + 1e-12
            nodes.append(N[n_] + v * step)
            parent.append(int(n_))
        N = np.array(nodes)
        dist2, _ = cKDTree(N).query(A, k=1)
        A = A[dist2 > kill]
    return np.array(nodes), np.array(parent)


# ------------------------------------------------------------------------------------------------ reaction-diffusion
def gray_scott(n=160, F=.037, k=.06, steps=3000, seed=0, Du=.16, Dv=.08, wrap=True):
    """Gray-Scott reaction-diffusion; returns V (n, n) in 0..~.5 (labyrinth stripes for F=.037/k=.06)"""
    rng = np.random.default_rng(seed)
    U = np.ones((n, n))
    V = np.zeros((n, n))
    for _ in range(25):
        y, x = rng.integers(0, n, 2)
        U[max(0, y - 3):y + 3, max(0, x - 3):x + 3] = .5
        V[max(0, y - 3):y + 3, max(0, x - 3):x + 3] = .25
    V += rng.random((n, n)) * .02
    for _ in range(steps):
        Lu = np.roll(U, 1, 0) + np.roll(U, -1, 0) + np.roll(U, 1, 1) + np.roll(U, -1, 1) - 4 * U
        Lv = np.roll(V, 1, 0) + np.roll(V, -1, 0) + np.roll(V, 1, 1) + np.roll(V, -1, 1) - 4 * V
        uvv = U * V * V
        U += Du * Lu - uvv + F * (1 - U)
        V += Dv * Lv + uvv - (F + k) * V
    return V


# ------------------------------------------------------------------------------------------------ drying cracks
def drying_cracks(n_cells=26, seed=0, lloyd=4, res=384, second=.55):
    """mud cracks as a relaxed Voronoi network (periodic): drying mud splits into plates of similar size because
    each crack relieves the stress within about one layer thickness of itself -> Lloyd-relaxed (evenly spaced)
    seeds. Big plates then split again by a younger, thinner crack set (the hierarchy of T-junctions).
    Crack width grows with the size of the plates it separates (more shrinkage to take up).
    Returns a periodic crack map (res, res) in 0..1 (1 = deep open crack) and the plate id map."""
    rng = np.random.default_rng(seed)
    P = rng.random((n_cells, 2))
    yy, xx = np.mgrid[0:res, 0:res] / res
    G = np.stack([yy.ravel(), xx.ravel()], 1)
    off = np.array([[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)], float)
    for _ in range(lloyd):
        T = (P[None] + off[:, None]).reshape(-1, 2)
        _, i = cKDTree(T).query(G[::7])
        lab = i % n_cells
        for k in range(n_cells):
            m = lab == k
            if m.any():
                # mean on the torus
                ang = G[::7][m] * 2 * np.pi
                P[k] = (np.arctan2(np.sin(ang).mean(0), np.cos(ang).mean(0)) / (2 * np.pi)) % 1
    T = (P[None] + off[:, None]).reshape(-1, 2)
    d, i = cKDTree(T).query(G, k=2)
    edge = d[:, 1] - d[:, 0]
    plate = i[:, 0] % n_cells
    area = np.bincount(plate, minlength=n_cells) / len(G)
    w1 = .006 + .012 * np.sqrt(area[plate] * n_cells)
    M = np.clip(1 - edge / w1, 0, 1)
    # second, finer generation: only inside plates, thinner, and only where it is not already cracked
    n2 = int(n_cells * 3.5)
    Q = rng.random((n2, 2))
    T2 = (Q[None] + off[:, None]).reshape(-1, 2)
    d2, i2 = cKDTree(T2).query(G, k=2)
    e2 = d2[:, 1] - d2[:, 0]
    keep = (rng.random(n2) < second)[i2[:, 0] % n2] & (rng.random(n2) < second)[i2[:, 1] % n2]
    M2 = np.clip(1 - e2 / .005, 0, 1) * keep * .55
    M = np.maximum(M, M2)
    return M.reshape(res, res), plate.reshape(res, res)


# ------------------------------------------------------------------------------------------------ dunes
def werner_dunes(n=128, seed=0, sweeps=60, hop=5, ps=.6, pns=.4, slabs=6, shadow=.27):
    """Werner slab model on a periodic grid, wind along +x. Returns heights (n, n) in slab units."""
    rng = np.random.default_rng(seed)
    Hh = rng.poisson(slabs, (n, n)).astype(float)
    for sw in range(sweeps):
        for sub in range(8):
            # pick a random batch of cells and move one slab each (asynchronous update in batches)
            m = n * n // 8
            ys, xs = rng.integers(0, n, m), rng.integers(0, n, m)
            # shadow zone: a cell lies in the lee of an upwind crest if the crest rises above a 15-degree line
            sh = _shadow(Hh, shadow)
            ok = (Hh[ys, xs] > 0) & ~sh[ys, xs]
            ys, xs = ys[ok], xs[ok]
            np.subtract.at(Hh, (ys, xs), 1)
            x = xs.copy()
            live = np.ones(len(ys), bool)
            for _ in range(12):
                x = (x + hop) % n
                p = np.where(sh[ys, x], 1.0, np.where(Hh[ys, x] > 0, ps, pns))
                dep = live & (rng.random(len(ys)) < p)
                np.add.at(Hh, (ys[dep], x[dep]), 1)
                live &= ~dep
                if not live.any():
                    break
            if live.any():
                np.add.at(Hh, (ys[live], x[live]), 1)
            Hh = _avalanche(np.maximum(Hh, 0))
    return Hh


def _shadow(Hh, slope):
    n = Hh.shape[1]
    sh = np.zeros_like(Hh, bool)
    run = Hh.copy()
    for k in range(1, 40):
        run = np.maximum(run, np.roll(Hh, k, 1) - slope * k)
    return run - Hh > .5


def _avalanche(Hh, maxd=2.0, it=6):
    for _ in range(it):
        moved = False
        for ax, sgn in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nb = np.roll(Hh, sgn, ax)
            d = Hh - nb
            m = d > maxd
            if m.any():
                moved = True
                t = np.where(m, np.floor((d - maxd) / 2 + 1), 0)
                Hh = Hh - t + np.roll(t, -sgn, ax)
        if not moved:
            break
    return Hh
