"""Woodblock print (ukiyo-e / moku hanga) from the G-buffer (wave 19 media lane, knob md_wood; R18, copy_graphic P4-P6).

Measured on the Hiroshige night-snow copy (copy_graphic.md): a shared limited palette of at most 4 colours with >= 1% area
(near-neutral steps of one hue plus key black and paper), flat steps for every shape (a shadow side is its own flat shape
one step darker), ONE designed gradient band (bokashi) at the top of the sky, and a key line of ONE thin weight (about
0.18% of the width) on the big contours only. Turning the designed blacks off moved notan .67 -> .42; one heavy outline
weight was the next loss.
  shapes    the flat-vector shape pass (flat2: simplified regions, hue families, one shadow shape per object)
  palette   md_woodn (6) colours in all: the shapes are merged with the ramps budget (hue-safe), so 4 main colours plus
            the key line and the paper survive
  bokashi   the sky's top md_wbk (.22) of the frame darkens smoothly toward the top in the sky's own darkest hue
  key line  silhouettes only, one weight, no taper (a cut line, not a brush), near-black of the palette's darkest hue
  paper     a uniform print grain (std ~1.5 levels) multiplied in, no per-region noise
"""
import numpy as np
from scipy import ndimage

from .common import paper
from .lines import field_lines


def render_woodblock(gb, seed=0, knobs=None):
    from .flat2 import render_flat2
    from .. import ramps
    k = dict(knobs or {})
    k.setdefault("flat2_k", "4")
    S = gb["obj"].shape[0]
    out = np.asarray(render_flat2(gb, seed, k), np.float32)
    out = np.asarray(ramps.cap(out, int(float(k.get("md_woodn", 6))), []), np.float32)
    # bokashi: one designed gradient band at the top of the sky
    sky = gb["sky0"] | gb["sky"]
    if sky.mean() > .05:
        yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
        band = float(k.get("md_wbk", .22)) * S
        t = np.clip(1 - yy / band, 0, 1) ** 1.3
        sc = out[sky]
        dark = np.percentile(sc, 10, axis=0) * .55
        a = (t * sky)[..., None]
        out = out * (1 - a) + dark[None, None, :] * a
    # key line: silhouettes, one thin weight, no taper or lost edges
    lines, _ = field_lines(gb, seed, weight=float(k.get("md_wkw", .9)), lost=0, wobble=.3, pressure=0,
                           classes=(1, .6, 0), light_side=False)
    key = np.percentile(out.reshape(-1, 3), 1, axis=0) * .6
    a = np.clip(lines, 0, 1)[..., None]
    out = out * (1 - a) + key[None, None, :] * a
    pap, tooth = paper(S, S, seed, tone=(242, 236, 222), tooth=.8)
    grain = ndimage.gaussian_filter(tooth, .8) - .5
    out = out * (1 + .012 * grain[..., None]) * (pap.mean(-1, keepdims=True) / 240.0)
    return np.clip(out, 0, 255)
