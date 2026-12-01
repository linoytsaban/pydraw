"""wave 18 pixel lane: pydraw/figure/style_pixel.py (rules X1-X11)"""
import numpy as np
import pytest
from pydraw.figure import style_pixel as sp

PROMPTS = ["portrait of a young woman with long blonde hair, three-quarter view",
           "close-up of an old man with short white hair", "a girl with a brown ponytail, front view",
           "a woman with black hair in a bun, brown skin", "portrait of a boy with curly black hair, deep skin",
           "bust of a bald old man", "a woman with a red bob, pale skin", "a man with a beard, three-quarter view"]


@pytest.mark.parametrize("n", [32, 48, 64, 96])
def test_sizes_and_palette(n):
    for i, t in enumerate(PROMPTS):
        img = sp.portrait(sp.person_from_text(t, i), n)
        assert img.shape == (n, n, 3) and img.dtype == np.uint8
        cols = {tuple(c) for c in img.reshape(-1, 3)}
        assert len(cols) <= (9 if n <= 64 else 11), (t, n, len(cols))     # X1 palette budget
        assert sp.NEAR_BLACK in cols                                       # X1 one cool near-black


def test_near_black_is_cool_and_ramps_hue_shift():
    h, s, v = sp._hsv(sp.NEAR_BLACK)
    assert v < 0.15 and 0.5 < h < 0.8
    base = (206, 142, 100)
    hl = sp._hsv(sp.ramp_step(base, +1))[0] * 360
    hd = sp._hsv(sp.ramp_step(base, -1))[0] * 360
    h0 = sp._hsv(base)[0] * 360
    assert 6 <= hl - h0 <= 20 and hd < h0                                    # X2


def test_no_doubled_corners():
    pts = sp.line_px([(0, 0), (9, 4), (12, 12)])
    S = set(pts)
    for x, y in pts:                                                         # X10: no L elbows
        assert not ((x + 1, y) in S and (x, y + 1) in S)


def test_deterministic_and_varies():
    P = sp.person_from_text("portrait of a woman with long red hair", 3)
    a, b = sp.portrait(P, 48), sp.portrait(P, 48)
    assert (a == b).all()
    c = sp.portrait(sp.person_from_text("portrait of a woman with long red hair", 4), 48)
    assert (a != c).any()


def test_value_plan_near_black_share():
    shares = []
    for i, t in enumerate(PROMPTS):
        img = sp.portrait(sp.person_from_text(t, i), 48)
        bg = img[0, 0]
        fig = (img != bg).any(-1)
        nb = (img == np.array(sp.NEAR_BLACK)).all(-1)
        shares.append(nb[fig].mean())
    assert 0.08 < float(np.mean(shares)) < 0.40                              # X3 (20-30% in the reference)


def test_knob_off_keeps_working(monkeypatch):
    monkeypatch.setenv("PYDRAW_EXP", "px_hairline=0,px_rampstep=0,px_cleanup=0")
    img = sp.portrait(sp.person_from_text("a man with short brown hair", 1), 48)
    assert img.shape == (48, 48, 3)


def test_render_contract():
    class Fig:
        text = "portrait of an old woman with curly grey hair"
        seed = 2
        person = None
        pose = None
        framing = "portrait"
    out = sp.render(Fig(), 64, 2, [])
    assert out.shape == (64, 64, 3)


def test_kit_figure_path():
    figure = pytest.importorskip("pydraw.figure")
    if not hasattr(figure, "build_figure"):
        pytest.skip("kit lane not merged")
    for i, t in enumerate(["portrait of a bearded old man with glasses, three-quarter view",
                           "a girl with a blonde ponytail, front view", "a woman with curly red hair"]):
        fig = figure.build_figure(t, "pixel", 64, i)
        tr = []
        img = sp.render(fig, 64, i, tr)
        assert img.shape == (64, 64, 3) and img.dtype == np.uint8
        assert len({tuple(c) for c in img.reshape(-1, 3)}) <= 9
        assert tr and "figure/pixel" in tr[-1]


@pytest.mark.parametrize("h", [32, 48, 64, 96])
def test_sprite_sizes(h):
    for i, t in enumerate(PROMPTS[:5]):
        a = sp.sprite(sp.person_from_text(t, i), h)
        assert a.shape[0] >= h and a.shape[2] == 4 and a.dtype == np.uint8
        ys = np.nonzero(a[..., 3].any(1))[0]
        assert h - 3 <= ys.max() - ys.min() + 1 <= h + 3          # the figure is h px tall
        cols = {tuple(c) for c in a[a[..., 3] > 0][:, :3]}
        assert len(cols) <= 13
