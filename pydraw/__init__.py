"""pydraw: text -> image with rules only. No weights, no training, no image files.

    from pydraw import plot
    img = plot("two dogs under a big tree at sunset")
    img.save("out.png")
    print("\\n".join(img.trace))   # every rule that fired
"""
import random
from .registry import load_all, CONCEPTS
load_all()
from .understanding import parse
from .layout import layout
from .compose import compose
from .canvas import Image
from . import pixelart

__all__ = ["plot", "Image", "CONCEPTS"]


def plot(text, seed=0, size=512, style="pixel", res=None):
    """Render `text` into an Image of size x size pixels. Same text + seed -> same image.
    style="pixel": drawn at `res` (default 128) with crisp edges, outlined, palette-snapped, then upscaled.
    style="smooth": drawn directly at `size` with anti-aliasing."""
    trace = []
    rng = random.Random(seed)
    scene = parse(text, trace)
    if style == "pixel":
        res = res or 128
        R = res
        insts, y0 = layout(scene, R, R, rng, trace)
        cv, outline_ids = compose(scene, insts, y0, R, R, rng, trace, ss=1)
        pixelart.finish(cv, outline_ids, trace)
        k = max(1, size // R)
        pixels = pixelart.upscale(cv.px, k)
    else:
        insts, y0 = layout(scene, size, size, rng, trace)
        cv, _ = compose(scene, insts, y0, size, size, rng, trace, ss=2)
        pixels = cv.px
    return Image(pixels, scene, trace)
