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
from . import pixelart, styles

__all__ = ["plot", "Image", "CONCEPTS"]


def plot(text, seed=0, size=512, style="pixel", res=None):
    """Render `text` into an Image of size x size pixels. Same text + seed -> same image.
    style="pixel": drawn at `res` (default 128) with crisp edges, outlined, palette-snapped, then upscaled.
    style="smooth": anti-aliased drawing (at size/2, upscaled), used automatically for painterly prompt styles.
    Style words in the prompt ("watercolor", "sketch", "black and white", "neon", "sepia", "pastel", "oil painting")
    override the default renderer and add a finishing pass."""
    trace = []
    rng = random.Random(seed)
    scene = parse(text, trace)
    pstyle = scene.get("style")
    if pstyle == "neon":
        scene["time"] = "night"   # rule: neon only reads at night
    renderer = style
    if pstyle in styles.SMOOTH_STYLES:
        renderer = "smooth"
    elif pstyle == "pixel":
        renderer = "pixel"
    import os
    EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)   # dev-only A/B knobs
    if renderer == "pixel":
        R = res or int(EXP.get("res", 128))
        insts, y0 = layout(scene, R, R, rng, trace)
        cv, outline_ids = compose(scene, insts, y0, R, R, rng, trace, ss=1)
        pixelart.finish(cv, outline_ids if EXP.get("outline", "1") == "1" else set(), trace, dither=float(EXP.get("dither", 12.0)))
        styles.apply(pstyle, cv.px, seed, trace)   # rule: tone styles run after the palette snap so it can't undo them
        pixels = pixelart.upscale(cv.px, max(1, size // R))
    else:
        R = res or max(128, size // 2)
        insts, y0 = layout(scene, R, R, rng, trace)
        cv, _ = compose(scene, insts, y0, R, R, rng, trace, ss=2)
        styles.apply(pstyle, cv.px, seed, trace)
        pixels = styles.upscale_bilinear(cv.px, size) if R != size else cv.px
    return Image(pixels, scene, trace)
