"""Waterfall (wave 14, stage3d): the scenery feature "waterfall" drawn in 3D the way a landscape painter constructs it.

The parser keeps "a waterfall in a green forest" as a scenery FEATURE (no entity); the pixel renderer paints it, but
the 3D world ignored it - the picture was a forest with no water at all (critic6: 3D tile 8, keep 1).

Construction (big - medium - small): one big mass = a mossy rock cliff, wider than tall, its top edge broken into
two steps; one medium shape = the fall, a ribbon of water pouring from a notch in the cliff lip, widening as it falls;
small shapes = the white foam lip at the top, the churned foam at the foot, and a still pool in front that mirrors the
sky. Value plan: the dark cliff is the darkest mass so the pale fall is the lightest shape next to it (the focal
contrast); the water is drawn as vertical streaks (direction-aware texture following the flow), not noise.
Local frame: base at y=0, height 1, centred on x=z=0, front toward -z (the camera)."""
import numpy as np
from .models import Part, V
from . import sdf as S


def _streaks(q, base, seed):
    """water texture: long vertical streaks sliding past each other (high frequency across the flow, low along it)"""
    n1 = S.noise3(q * np.array([46.0, 2.2, 46.0]), seed + 3)
    n2 = S.noise3(q * np.array([90.0, 5.0, 90.0]), seed + 4)
    v = .72 + .34 * n1 + .2 * (n2 > .6)
    blue = np.array([.78, .9, 1.0])     # the darker streaks are the water's own blue-grey, the light ones near white
    return base * (v[:, None] * (blue + (1 - blue) * np.clip(v - .8, 0, 1)[:, None] * 3))


def _rock(q, base, seed):
    """rock: big fbm facets plus horizontal ledge lines; moss on the up-facing tops comes from its own part"""
    f = S.fbm(q * 5.0, 3, seed + 11)
    ledge = (np.abs(np.sin(q[:, 1] * 19 + 2 * f)) < .12).astype(float)
    return base * (.72 + .45 * f - .25 * ledge)[:, None]


def waterfall_parts(seed=0):
    sd = seed

    def top_of(x):
        # the skyline of the cliff: highest at the fall, stepping down and rounding off toward both ends (a mass,
        # not a wall), with a broken rim
        ax = np.abs(x) / .85
        return 1.0 - .22 * np.clip(ax, 0, 1) ** 3 - .07 * (x < -.2) + .05 * (S.noise3(np.stack([x * 6, x * 0, x * 0 + 3], -1), sd + 9) - .5)

    def cliff(p):
        # a wide rounded mass, front face bulging out at the middle, rough (noise displaced), a notch in the lip
        top = top_of(p[:, 0])
        bulge = .08 * (1 - np.clip(np.abs(p[:, 0]) / .85, 0, 1) ** 2)
        d = S.rbox(p - np.stack([p[:, 0] * 0, p[:, 1] * 0, -bulge], -1), V(0, .5, .32), (.85, .5, .3), .06)
        d = np.maximum(d, p[:, 1] - top)
        d = np.maximum(d, (np.abs(p[:, 0]) - (.86 - .22 * p[:, 1] - .05 * S.noise3(p * 6, sd + 8))) * .8)   # sloping, broken ends
        notch = S.rbox(p, V(0, .98, .02), (.13, .08, .12), .03)
        d = np.maximum(d, -notch)
        # the fall has worn a recess into the face: a channel a little wider than the water, the full height
        chan = S.rbox(p, V(0, .5, -.12), (.2, .55, .16), .05)
        d = np.maximum(d, -chan)
        d = d - .035 * S.fbm(p * np.array([7.0, 5.0, 7.0]), 3, sd + 1)
        return d

    def moss(p):
        top = top_of(p[:, 0])
        bulge = .08 * (1 - np.clip(np.abs(p[:, 0]) / .85, 0, 1) ** 2)
        d = S.rbox(p - np.stack([p[:, 0] * 0, p[:, 1] * 0, -bulge], -1), V(0, .5, .32), (.86, .5, .31), .06)
        d = np.maximum(d, top - .035 - p[:, 1])                 # only the top skin
        d = np.maximum(d, p[:, 1] - top - .03)
        d = np.maximum(d, (np.abs(p[:, 0]) - (.87 - .22 * p[:, 1] - .05 * S.noise3(p * 6, sd + 8))) * .8)
        notch = S.rbox(p, V(0, .98, .02), (.15, .1, .14), .03)
        return np.maximum(d, -notch) - .02 * S.fbm(p * 9, 2, sd + 2)

    def fall(p):
        # the ribbon: from the notch (half-width .11) widening to .17 at the foot, bowed slightly out from the face
        t = np.clip(p[:, 1], 0, 1)
        hw = .17 - .06 * t
        zc = -.02 - .06 * (1 - t) ** 2
        dx = np.abs(p[:, 0]) - hw
        dz = np.abs(p[:, 2] - zc) - .025
        dy = np.maximum(-p[:, 1] + .03, p[:, 1] - .99)
        q = np.stack([np.maximum(dx, 0), np.maximum(dy, 0), np.maximum(dz, 0)], -1)
        return np.sqrt((q ** 2).sum(-1)) + np.minimum(np.maximum(np.maximum(dx, dy), dz), 0)

    def lip(p):
        return S.capsule(p, (-.12, .975, .0), (.12, .975, .0), .03)

    def foam(p):
        d = S.ellipsoid(p, V(0, .03, -.06), (.32, .07, .16))
        return d - .03 * S.fbm(p * 14, 2, sd + 5)

    def pool(p):
        return S.ellipsoid(p, V(0, -.01, -.42), (.75, .02, .42))

    def rocks(p):
        d = S.ellipsoid(p, V(-.55, .05, -.3), (.18, .1, .14))
        d = np.minimum(d, S.ellipsoid(p, V(.62, .06, -.22), (.15, .09, .12)))
        d = np.minimum(d, S.ellipsoid(p, V(.38, .03, -.62), (.09, .05, .07)))
        return d - .02 * S.fbm(p * 10, 2, sd + 6)

    water = (210, 232, 240)
    return [Part(cliff, (96, 94, 90), spec=.05, rough=.9, tex=_rock),
            Part(moss, (74, 118, 52), spec=.02, rough=.95, tex="leaves"),
            Part(fall, water, spec=.5, rough=.2, tex=_streaks, emit=.12),
            Part(lip, (240, 248, 250), spec=.4, rough=.4, emit=.25),
            Part(foam, (238, 244, 246), spec=.1, rough=.8, emit=.15, tex="plaster"),
            Part(pool, (58, 104, 112), spec=.9, rough=.08),
            Part(rocks, (88, 86, 82), spec=.08, rough=.85, tex=_rock)]
