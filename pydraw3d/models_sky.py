"""Sky things for the 3D renderer (wave 11: "a wolf howling at the moon" used to drop to the pixel renderer because
the moon had no 3D model): a full moon (a glowing ball with soft crater patches), a crescent moon (a ball minus an
offset ball), a star (a puffy five-pointed star). Emissive so they read at night. Pure SDFs."""
import math
import numpy as np
from .models import model, Part, V
from . import sdf as S


@model("full moon", "moon", aspect=1.0)
def m_moon(col, inst=None):
    col = col or (246, 238, 205)
    c = V(0, .5, 0)

    def craters(p):
        f1, f2, _ = S.worley(p * 4.0, 7)
        return np.maximum(S.sphere(p, c, .502), (f1 - .28) * .3)
    return [Part(lambda p: S.sphere(p, c, .5), col, spec=.05, rough=.9, emit=.85),
            Part(craters, tuple(v * .86 for v in col), spec=.05, rough=.9, emit=.75)]


@model("crescent moon", aspect=.8)
def m_crescent(col, inst=None):
    col = col or (250, 236, 170)
    return [Part(lambda p: np.maximum(S.sphere(p, V(0, .5, 0), .5), -S.sphere(p, V(.24, .58, -.05), .44)), col,
                 spec=.1, rough=.8, emit=.85)]


@model("star", aspect=1.0)
def m_star(col, inst=None):
    col = col or (255, 222, 90)
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = .5 if i % 2 == 0 else .22
        pts.append((r * math.cos(a), .5 + r * math.sin(a)))
    return [Part(lambda p: S.extrude2d(p, pts, .05) - .04, col, spec=.4, rough=.3, emit=.5)]
