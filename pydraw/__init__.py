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
from . import pixelart, styles, frames
from .variation import vary

from .physics import display_name   # readable concept names for summaries (simulated composites have internal keys)

__all__ = ["plot", "Image", "CONCEPTS", "display_name", "gbuffer"]


def gbuffer(text, seed=0, size=512, variation=1.0, **kw):
    """the scene as per-pixel buffers for medium renderers (pydraw/gbuf.py)"""
    from .gbuf import gbuffer as _g
    return _g(text, seed=seed, size=size, variation=variation, **kw)


def plot(text, seed=0, size=512, style="pixel", res=None, variation=1.0):
    """Render `text` into an Image of size x size pixels. Same text + seed -> same image.
    style="pixel": drawn at `res` (default size/2) with crisp edges, outlined, palette-snapped, then upscaled 2x.
    style="smooth": anti-aliased drawing (at size/2, upscaled), used automatically for painterly prompt styles.
    Style words in the prompt ("watercolor", "sketch", "black and white", "neon", "sepia", "pastel", "oil painting")
    override the default renderer and add a finishing pass.
    variation (0..1): how much the seed may vary what the prompt leaves open (breed, time of day, setting, framing, mood)."""
    trace = []
    scene, rng, pstyle = prepare(text, seed, variation, trace)
    # wave 18 (fig2d, default OFF): a one-person portrait prompt is drawn 2D-first by pydraw/figure/ in its style
    from .figure import try_portrait as _fig_portrait
    _fig = _fig_portrait(text, scene, seed, size, style, trace)
    if _fig is not None:
        return _fig
    # wave 15 (gbuf): a medium renderer registered for the style word paints from the G-buffer (pydraw/gbuf.py;
    # knob media=0 / media_<name>=0 keeps the old styles.py filter)
    from . import gbuf as _gbuf
    _med = _gbuf.medium_for(text, scene, style)
    if _med is not None:
        return _gbuf.render_medium(_med, text, scene, rng, trace, seed, size)
    return _render(text, scene, rng, pstyle, trace, seed, size, style, res)


def prepare(text, seed, variation, trace):
    """parse + vary + mood + style rules + the director's pre-pass: the scene every renderer draws (plot, gbuffer)"""
    rng = random.Random(seed)
    scene = parse(text, trace)
    import os as _os
    _ev = dict(kv.split("=") for kv in _os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    _vseed = seed * 7919 + 13
    if _ev.get("varytext", "1") != "0" and _ev.get("atmos", "1") != "0" and _ev.get("craft", "1") != "0":
        # rule (night pixel2, varytext): the open choices (breed, time, light, setting, mood) are drawn from the seed AND
        # the prompt, so different prompts at the same seed don't all get the same noon meadow (critic3 round 17)
        import zlib as _zlib
        _vseed += _zlib.crc32(" ".join(text.lower().split()).encode()) % 100003
    vary(scene, trace, random.Random(_vseed), float(_ev.get("vary", variation)), light=True)
    from . import mood as _mood
    _mood.apply(scene, text, trace)   # wave 12: visual rhetoric (mood words -> time, weather, camera, framing, grade)
    pstyle = scene.get("style")
    if pstyle == "abstract":
        import re as _re
        from .understanding import COLORS
        cols = [w for w in _re.findall(r"[a-z]+", text.lower()) if w in COLORS] or ["red", "blue", "yellow", "black"]
        if not scene["entities"]:
            # rule: an abstract picture of nothing nameable = a composition of bold shapes in the prompt's colours
            shapes = ["sphere", "cube", "triangle", "cylinder", "cone", "star"]
            for k in range(rng.randint(4, 6)):
                scene["entities"].append({"concept": shapes[rng.randrange(len(shapes))], "word": "shape", "count": 1,
                                          "color": cols[k % len(cols)], "shade": 1.0, "size": rng.uniform(.6, 1.4),
                                          "pose": None, "facing": None, "color_explicit": True})
            scene["place"] = scene["place"] or "studio"
            scene["abstract_comp"] = True
            trace.append("abstract: composed %d shapes in %s" % (len(scene["entities"]), "/".join(cols)))
        pstyle = scene["style"] = None
    if pstyle == "neon":
        scene["time"] = "night"   # rule: neon only reads at night
    if pstyle == "pop" and len(scene["entities"]) == 1 and scene["entities"][0]["count"] == 1:
        scene["framing"] = "close"   # rule: pop art is a bold single-subject print
    if pstyle == "silhouette" and scene["time"] == "day":
        scene["time"] = "sunset"   # rule: silhouettes read best against a sunset sky
    from .director import pre as _direct_pre   # wave 13: shot decisions that change the setting (tabletop close-up)
    _direct_pre(scene, trace)
    scene["_director"] = {"seed": seed}   # wave 13: the 2D director frames the shot (pydraw/director.py); 3D has its own camera
    return scene, rng, pstyle


def _render(text, scene, rng, pstyle, trace, seed, size, style, res):
    renderer = style
    if pstyle in styles.SMOOTH_STYLES:
        renderer = "smooth"
    elif pstyle == "pixel":
        renderer = "pixel"
    import os
    EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)   # dev-only A/B knobs
    # wave 14 (stilllife): a still life is painted the way a still-life painter builds it (pydraw/stilllife.py, knob still=0)
    _R = res or (int(EXP.get("res", size // 2 if size >= 256 else size)) if renderer == "pixel" else max(128, size // 2))
    from .stilllife import paint as _still_paint
    _A = _still_paint(scene, text, _R, seed, renderer, trace)
    if _A is not None:
        px = [[[float(v) for v in p] for p in row] for row in _A]
        styles.apply(pstyle, px, seed, trace)
        frames.apply_px(scene, px, trace)
        if renderer == "pixel":
            pixels = pixelart.upscale(px, max(1, size // _R))
        else:
            pixels = styles.upscale_bilinear(px, size) if _R != size else px
        return Image(pixels, scene, trace)
    if renderer == "pixel":
        # rule: draw at half the output size (512 -> 256): more detail scored better on every benchmark than 128
        R = res or int(EXP.get("res", size // 2 if size >= 256 else size))
        insts, y0 = layout(scene, R, R, rng, trace)
        if scene.get("abstract_comp"):
            # rule: abstract shapes float and overlap across the whole frame at varied sizes
            for it in insts:
                it.h = R * rng.uniform(.28, .5)
                it.w = it.h * it.info["aspect"]
                it.x = R * rng.uniform(.2, .8)
                it.y = R * rng.uniform(.4, .95)
                it.pose, it.bound, it.rel = "flying", None, None
        cv, outline_ids = compose(scene, insts, y0, R, R, rng, trace, ss=1)
        pixelart.finish(cv, outline_ids if EXP.get("outline", "1") == "1" else set(), trace, dither=float(EXP.get("dither", 12.0)))
        if getattr(cv, "glyphs", None):   # wave 16 (glyphs): face / hand symbols written on the finished grid
            from .rig.glyphs import restamp as _gly_restamp
            _gly_restamp(cv, trace)
        if getattr(cv, "text_stamps", None):   # rule (wave 12): writing survives the pixel finish untouched
            from .typography.draw2d import restamp
            restamp(cv, trace)
        styles.apply(pstyle, cv.px, seed, trace)   # rule: tone styles run after the palette snap so it can't undo them
        frames.apply_px(scene, cv.px, trace)       # language shift 2: "a postcard of X"
        pixels = pixelart.upscale(cv.px, max(1, size // R))
    else:
        R = res or max(128, size // 2)
        insts, y0 = layout(scene, R, R, rng, trace)
        cv, _ = compose(scene, insts, y0, R, R, rng, trace, ss=2)
        styles.apply(pstyle, cv.px, seed, trace, ids=cv.ids)
        frames.apply_px(scene, cv.px, trace)
        pixels = styles.upscale_bilinear(cv.px, size) if R != size else cv.px
    return Image(pixels, scene, trace)
