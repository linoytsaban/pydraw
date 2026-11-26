"""wave 12 simulators: parse hooks, physical sanity, SDF field correctness (fast, CPU)."""
import numpy as np

from pydraw.understanding import parse
import pydraw3d  # noqa: F401
from pydraw3d.sim import fields as Fd, rigid, growth as G
from pydraw3d.sim.composites import KINDS


def _concepts(p):
    return [e["concept"] for e in parse(p, [])["entities"]]


def test_parse_composites():
    assert _concepts("a pile of books")[0].startswith("sim ") and "kind=pile" in _concepts("a pile of books")[0]
    assert "kind=drape" in _concepts("a towel draped over a chair")[0] and len(_concepts("a towel draped over a chair")) == 1
    assert "kind=spill" in _concepts("apples spilling out of a basket")[0]
    assert _concepts("a dog on a chair") == ["dog", "chair"]   # nothing to simulate -> untouched


def test_heap_is_a_heap():
    r = np.full(12, .04)
    X, _ = rigid.settle_spheres(r, lambda i, g: np.array([g.normal(0, .01), .12, g.normal(0, .01)]), seed=0)
    assert X[:, 1].max() > 2.5 * .04          # something rests on top of others
    assert (X[:, 1] >= .04 - 1e-3).all()      # nothing sinks into the ground
    d = np.linalg.norm(X[:, None] - X[None], axis=-1) + np.eye(12)
    assert d.min() > 2 * .04 * .9             # no deep interpenetration


def test_drape_hangs():
    P = KINDS["drape"].prepare(dict(host="chair", cloth="towel", seed=0, host_color=None))
    X = P["res"]["X"]
    assert np.isfinite(X).all() and X[:, 1].max() - X[:, 1].min() > .2   # it hangs down, not flat


def test_instance_field_matches_brute_force():
    rng = np.random.default_rng(0)
    C = rng.uniform(-1, 1, (40, 3))
    sph = lambda p: np.linalg.norm(p, axis=1) - .5
    f = Fd.instances([sph] * 40, [np.eye(3)] * 40, C, np.full(40, .3))
    p = rng.uniform(-1.3, 1.3, (3000, 3))
    brute = (np.linalg.norm(p[:, None] - C[None], axis=-1) - .15).min(1)
    got = f(p)
    assert (got <= brute + 1e-9).all()                         # never over-estimates (safe marching)
    assert np.abs(got[brute < .05] - brute[brute < .05]).max() < 1e-9   # exact near the surface


def test_growth_runs():
    cells, parent, main = G.dbm_lightning(W=40, H=60, seed=1, relax=10)
    assert cells[:, 0].max() >= 58 and len(main) > 20
    M, _ = G.drying_cracks(res=128)
    assert .03 < (M > .5).mean() < .4


def test_compiled_sim_field_exact_near_surface():
    """night wave: a tube field compiled to C (runtime.c pd_sim over a grid) equals the brute-force union where it
    is below M, and is never above it (a lower bound) elsewhere"""
    import pydraw3d as P3
    from pydraw3d.models import Part
    from pydraw3d import compile as C
    rng = np.random.default_rng(0)
    lines = [np.cumsum(rng.normal(0, .05, (30, 3)), 0) + np.array([0, .5, 0]) for _ in range(6)]
    f = Fd.tubes(lines, .012, k=6)
    o = P3.Obj([Part(f, (200, 200, 200))], (0, 0, 0), 1.0, 0.0, "t", 1.0)
    old = P3._COMPILE[0]
    P3._COMPILE[0] = True
    try:
        cs = C.get(P3.Scene3D([o], ground=False), P3._accel, True)
    finally:
        P3._COMPILE[0] = old
    if cs is None:   # no gcc on this machine: nothing to check
        return
    A, B, RA, RB = f.segments
    q = np.concatenate([np.concatenate(lines)]) + rng.normal(0, .03, (180, 3))
    pa, ba = q[:, None] - A[None], (B - A)[None]
    h = np.clip((pa * ba).sum(-1) / np.maximum((ba * ba).sum(-1), 1e-12), 0, 1)
    ex = (np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (RA * (1 - h) + RB * h)).min(1)
    got = np.empty(len(q))
    cs.lib.pd_eval_part(int(cs.pt[0, 0]), len(q), C._ptr(np.ascontiguousarray(q)), C._ptr(got))
    M = cs.sims[0]["M"]
    assert (got <= ex + 1e-9).all()
    assert np.allclose(got[ex < M], ex[ex < M], atol=1e-9)
