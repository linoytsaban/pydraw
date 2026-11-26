"""Landmark models (language shift 2): the lattice (Eiffel) tower. Local frame: base y=0, height 1."""
import numpy as np
from .models import model, Part, V, darker
from . import sdf as S


@model("eiffel tower", aspect=.5)
def m_eiffel(col, inst=None):
    """rule: four legs on a concave curve meeting at a needle, two platforms, an arch between the legs; the lattice is
    a grid of holes cut through each leg so the sky shows through"""
    iron = col or (120, 95, 72)
    hw = lambda t: .24 * (1 - t) ** 2.2 + .01

    def legs(p):
        t = np.clip(p[:, 1], 0, 1)
        h = hw(t)
        d = None
        for sx in (-1, 1):
            for sz in (-1, 1):
                q = np.stack([p[:, 0] - sx * h * .85, p[:, 2] - sz * h * .85], -1)
                e_ = np.sqrt((q ** 2).sum(-1)) - (.035 * (1 - t) + .006)
                d = e_ if d is None else np.minimum(d, e_)
        d = np.maximum(d, np.maximum(-p[:, 1], p[:, 1] - .97))
        holes = (np.abs(np.sin(p[:, 1] * 160)) < .35) & (p[:, 1] < .9)
        return d + .004 * holes
    plat = lambda p: np.minimum(S.rbox(p, V(0, .2, 0), (hw(.2) + .03, .012, hw(.2) + .03), .004),
                                S.rbox(p, V(0, .5, 0), (hw(.5) + .02, .01, hw(.5) + .02), .004))
    needle = lambda p: S.capsule(p, (0, .9, 0), (0, 1.0, 0), .008)
    return [Part(legs, iron, spec=.35, rough=.5, metal=.5), Part(plat, darker(iron, .85), spec=.3, rough=.5),
            Part(needle, darker(iron, .7), spec=.4, rough=.4)]
