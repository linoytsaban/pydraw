"""pydraw: text -> image with rules only. No weights, no training, no image files.

    from pydraw import plot
    img = plot("two dogs under a tree at sunset")
    img.save("out.png")
    print("\\n".join(img.trace))   # every rule that fired
"""
import random
from .understanding import parse
from .layout import layout
from .compose import compose
from .canvas import Image

__all__ = ["plot", "Image"]


def plot(text, seed=0, size=384):
    """Render `text` into an Image (size x size). Same text + seed -> same image."""
    trace = []
    rng = random.Random(seed)
    scene = parse(text, trace)
    insts, y0 = layout(scene, size, size, rng, trace)
    cv = compose(scene, insts, y0, size, size, rng, trace)
    return Image(cv, scene, trace)
