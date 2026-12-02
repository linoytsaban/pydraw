"""wave 19 media lane (R17-R19): knob-gated rules, default OFF. Synthetic buffers only (fast)."""
import numpy as np


def _still_buffers(S=96, seed=0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    A = np.zeros((S, S, 3), np.float32)
    wall = yy < S * .5
    A[wall] = (200, 180, 150)
    A[~wall] = (120, 80, 50)
    A *= (1 + .08 * rng.standard_normal((S, S, 1))).astype(np.float32)      # painted noise
    A *= (.7 + .5 * xx / S)[..., None]                                        # light falloff
    I = np.zeros((S, S), np.int64)
    for k, (cx, col) in enumerate(((.3, (230, 120, 30)), (.65, (90, 170, 60)))):
        d = np.hypot(xx - cx * S, yy - S * .6) / (S * .14)
        m = d < 1
        I[m] = k + 2
        A[m] = np.asarray(col, np.float32) * (1.15 - .6 * d[m])[:, None]      # smooth shading
    return np.clip(A, 0, 255), I


def test_still_px_palette_and_hues():
    from pydraw import ramps
    A, I = _still_buffers()
    n0 = len(np.unique(np.round(A).reshape(-1, 3), axis=0))
    out = ramps._still_px(A, I, [])
    n1 = len(np.unique(out.reshape(-1, 3), axis=0))
    assert n0 > 500 and n1 <= 40
    # the green ball keeps green as its dominant hue (no global k-means merge into orange)
    g = out[I == 3].mean(0)
    assert g[1] > g[0] and g[1] > g[2]


def test_orphans_never_cross_ids():
    from pydraw.ramps import _orphans
    out = np.zeros((5, 5, 3)); out[2, 2] = 255
    I = np.zeros((5, 5), np.int64)
    assert _orphans(out.copy(), I)[2, 2].sum() == 0
    I[2, 2] = 7   # a one-pixel object is its own silhouette: kept
    assert _orphans(out.copy(), I)[2, 2].sum() == 765


def test_knobs_default_off():
    from pydraw import ramps
    assert not ramps.on("md_pxramp") and not ramps.on("mr_still")
    from pydraw.inkmedia import lines, ink
    assert not lines._md("md_contour") and not ink._md("md_lino") and not ink._md("md_comic")
    from pydraw import media_ink, gbuf
    assert "woodblock" in gbuf.OFF_BY_DEFAULT or not media_ink._md("md_wood")


def _gb(S=64):
    from pydraw.gbuf import MAT
    obj = np.zeros((S, S), np.int32)
    mat = np.full((S, S), MAT["sky"], np.int64)
    layer = np.ones((S, S), np.int64)
    mat[S // 2:] = MAT["rock"]; layer[S // 2:] = 2
    K = np.where(np.arange(S)[:, None] < S // 2, 1, 2) * np.ones((1, S), np.int64)
    cap = (np.abs(np.arange(S)[None, :] - S // 2) < 5) & (np.arange(S)[:, None] >= S // 2) & (np.arange(S)[:, None] < S // 2 + 5)
    K = np.where(cap, 3, K)
    tone = np.where(K == 1, .7, np.where(K == 3, .95, .45)).astype(np.float32)
    sky = np.arange(S)[:, None] < S // 2
    sky = sky * np.ones((1, S), bool)
    return {"obj": obj, "mat": mat, "layer": layer, "tone": tone, "sky": sky, "sky0": sky,
            "shadow": np.zeros((S, S), np.float32)}, K, cap


def test_tonal_off_drops_cap_border_keeps_sky_edge():
    from pydraw.inkmedia.lines import tonal_off
    gb, K, cap = _gb()
    S = K.shape[0]
    inner = np.zeros((S, S), np.float32)
    inner[S // 2 + 4, S // 2 - 3:S // 2 + 3] = .5        # the cap's lower border (inside the rock)
    inner[S // 2 + 12, 5:S - 5] = .5                     # an unrelated edge far from the cap
    out = tonal_off(gb, inner, K)
    assert out[S // 2 + 4, S // 2 - 3:S // 2 + 3].max() == 0
    assert out[S // 2 + 12, 5:S - 5].min() > 0
