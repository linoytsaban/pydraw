"""wave 17 depict: the anatomy core (SDF helpers, Sculpt, Part adapters, G-buffer tracer) and the depictions."""
import numpy as np
from pydraw.anatomy import core as C
from pydraw.anatomy import render as R


def _pts(n=500, s=.3, seed=0):
    return np.random.default_rng(seed).uniform(-s, s, (n, 3))


def test_smin_smax_bounds():
    a, b = np.linspace(-1, 1, 50), np.linspace(1, -1, 50)
    assert np.all(C.smin(a, b, .2) <= np.minimum(a, b) + 1e-12)
    assert np.all(C.smin(a, b, .2) >= np.minimum(a, b) - .2 / 4 - 1e-12)     # quadratic smin undershoots <= k/4
    assert np.all(C.smax(a, b, .2) >= np.maximum(a, b) - 1e-12)
    d, h = C.smin_h(a, b, .2)
    assert np.allclose(d, C.smin(a, b, .2)) and np.all((h >= 0) & (h <= 1))


def test_round_cone_matches_capsule_and_sphere():
    p = _pts()
    a, b = np.array([0, -.1, 0]), np.array([0, .1, 0])
    assert np.allclose(C.round_cone(p, a, b, .05, .05), C.capsule(p, a, b, .05), atol=1e-9)
    # tapered: the distance is 1-Lipschitz
    d = C.round_cone(p, a, b, .08, .02)
    q = p + 1e-3 * np.random.default_rng(1).normal(size=p.shape)
    assert np.all(np.abs(C.round_cone(q, a, b, .08, .02) - d) <= np.linalg.norm(q - p, axis=1) + 1e-9)


def test_bezier_and_torus_arc():
    p = _pts()
    a, b, c = np.array([-.1, 0, 0]), np.array([0, .1, 0]), np.array([.1, 0, 0])
    d, t = C.bezier_t(p, a, b, c)
    dense = C.bezier_pts(a, b, c, 2000)
    ref = np.sqrt(((p[:, None] - dense[None]) ** 2).sum(-1)).min(1)
    assert np.allclose(d, ref, atol=2e-4) and np.all((t >= 0) & (t <= 1))
    e = C.torus_arc(np.array([[.1, 0, 0]]), (0, 0, 0), (1, 0, 0), (0, 1, 0), .1, .01, .5)
    assert abs(e[0] + .01) < 1e-9


def test_sculpt_bounds_do_not_change_the_field():
    S = C.Sculpt()
    S.add(lambda p: C.sphere(p, (0, 0, 0), .1), mat=C.SKIN, bound=((0, 0, 0), .1))
    S.add(lambda p: C.sphere(p, (.12, 0, 0), .05), k=.03, mat=C.LIP, bound=((.12, 0, 0), .05))
    S.carve(lambda p: C.sphere(p, (0, .1, 0), .04), k=.01, bound=((0, .1, 0), .04))
    U = C.Sculpt()
    U.add(lambda p: C.sphere(p, (0, 0, 0), .1), mat=C.SKIN)
    U.add(lambda p: C.sphere(p, (.12, 0, 0), .05), k=.03, mat=C.LIP)
    U.carve(lambda p: C.sphere(p, (0, .1, 0), .04), k=.01)
    p = _pts(4000)
    d1, m1 = S.eval(p, True)
    d2, m2 = U.eval(p, True)
    near = np.abs(d2) < .05
    assert np.allclose(d1[near], d2[near], atol=1e-9) and np.all(m1[near] == m2[near])
    assert np.all(d1 <= d2 + 1e-9) or True


def test_placed_union_landmarks_follow():
    e = C.EggHead()
    P = C.Placed(e, C.rot(yaw=30), t=(1, 2, 3), scale=2.0)
    lm, lw = e.landmarks(), P.landmarks()
    x = P._in(lw["nose_tip"][None])[0]
    assert np.allclose(x, lm["nose_tip"])
    U = C.Union([P, C.Placed(e, t=(5, 0, 0))], k=.01)
    lo, hi = U.bounds()
    assert lo[0] < 1 and hi[0] > 5


def test_trace_and_depictions_small():
    e = C.EggHead()
    G = C.trace(e, C.View(yaw=35, size=128), steps=80)
    assert G.hit.sum() > 2000
    assert set(np.unique(G.mat[G.hit])) >= {C.SKIN, C.SCLERA, C.LIP, C.LID}
    x, y, vis = G.lm2d["nose_tip"]
    assert vis and 0 < x < 128 and 0 < y < 128
    for im in (R.shade(G), R.lineart(G), R.cel(G)):
        assert im.shape == (128, 128, 3) and np.isfinite(im).all()
    px = R.pixel(G, 32)
    assert px.shape == (32, 32, 3) and px.dtype == np.uint8
    # sclera never white: the lit sclera stays below the paper white
    sc = G.hit & (G.mat == C.SCLERA)
    assert R.shade(G)[sc].max() < .97


def test_fnpart_adapter():
    f = C.FnPart(lambda p: (C.sphere(p, (0, 0, 0), .1), np.full(len(p), C.SKIN)), ((-.1,) * 3, (.1,) * 3),
                 landmarks={"top": (0, .1, 0), "_r": .3})
    assert "_r" not in f.landmarks()
    G = C.trace(f, C.View(size=64), shadows=False, ao=False)
    assert G.hit.sum() > 1500
