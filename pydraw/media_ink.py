"""wave 15 ink lane: line and shape media registered with the G-buffer hook (pydraw/gbuf.py). The renderers live in
pydraw/inkmedia/ (lines.py contours, hatch.py form hatching + ground marks, ink.py the media). Knobs (PYDRAW_EXP):
media_<name>=0 turns one medium off (back to the old styles.py filter); ink_w (line weight), ink_sp (hatch spacing),
ink_spot, ink_ground, wash, flat_line=1 (coloured outlines on flat), flat_k, lino_sp, lino_color=0 (black only)."""
from . import gbuf
from .inkmedia import adapt, ink as _ink


def _wrap(fn, name):
    def paint(G, seed, trace):
        gb = adapt.from_gbuf(G)
        if name == "flat" and gbuf.on16("flat2"):   # wave 16 plan lane: illustration.md rule 13
            from .inkmedia.flat2 import render_flat2
            trace.append("ink: flat painted as shapes + 5 hue families + Multiply shadow (rule 13)")
            return render_flat2(gb, seed, gbuf._EXP)
        out = fn(gb, seed, gbuf._EXP)
        trace.append("ink: %s painted from the G-buffer" % name)
        if name in ("ink", "comicink", "manga", "lineart") and gbuf.on16("ink_wx"):
            # wave 16 (critic8 16:30: comic / manga drop the storm): the scene's rain / snow survives as ink marks
            import numpy as np
            from .paint.common import weather
            out = weather(np.asarray(out, np.float32), G, mono=(22, 20, 24))
        return out
    paint.__name__ = "paint_" + name
    return paint


MEDIA = {
    "ink": (_ink.render_ink, ("pen and ink", "ink drawing", "ink illustration", "ink sketch", "pen drawing", "pen sketch",
                              "cross hatching", "crosshatching", "cross hatched", "crosshatched", "hatching", "hatched",
                              "etching", "etched", "engraving", "inked", "ink")),
    "lineart": (_ink.render_lineart, ("line drawing", "line art", "lineart", "contour drawing", "outline drawing",
                                      "coloring book", "colouring book")),
    "lineandwash": (_ink.render_inkwash, ("ink and wash", "pen and wash", "line and wash", "ink and watercolor",
                                          "ink and watercolour", "pen and watercolor", "pen and watercolour")),
    "comicink": (_ink.render_comic, ("comic", "comics", "comic book", "comic strip", "graphic novel", "cartoon",
                                     "inked comic")),
    "manga": (_ink.render_manga, ("manga", "screentone", "black and white manga")),
    "flat": (_ink.render_flat, ("flat vector", "vector illustration", "vector art", "flat illustration", "flat design",
                                "flat colors", "flat colours", "flat style", "editorial illustration", "editorial")),
    "linocut": (_ink.render_linocut, ("linocut", "lino cut", "lino print", "linoleum print", "woodcut", "wood cut",
                                      "block print", "relief print", "wood engraving")),
    # art "inkwash" (sumi e, ink painting, chinese ink, brush painting, shan shui, guohua) resolves to this by name
    "inkwash": (_ink.render_sumie, ("sumi e", "sumie", "ink painting", "chinese ink painting", "brush and ink", "shan shui")),
}
OFF_BY_DEFAULT = {"flat"}   # critic7 19:45: flat reads below the old smooth render's floor - on with media_flat=1
for _name, (_fn, _ph) in MEDIA.items():
    gbuf.register(_name, phrases=_ph, default=_name not in OFF_BY_DEFAULT)(_wrap(_fn, _name))
