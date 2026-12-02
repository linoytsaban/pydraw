"""wave 15 ink lane: line and shape media registered with the G-buffer hook (pydraw/gbuf.py). The renderers live in
pydraw/inkmedia/ (lines.py contours, hatch.py form hatching + ground marks, ink.py the media). Knobs (PYDRAW_EXP):
media_<name>=0 turns one medium off (back to the old styles.py filter); ink_w (line weight), ink_sp (hatch spacing),
ink_spot, ink_ground, wash, flat_line=1 (coloured outlines on flat), flat_k, lino_sp, lino_color=0 (black only)."""
import numpy as np
from . import gbuf
from .inkmedia import adapt, ink as _ink


def _md(name):
    return gbuf._EXP.get(name, "0") != "0"


def _wrap(fn, name):
    def paint(G, seed, trace):
        gb = adapt.from_gbuf(G)
        if name == "flat" and (gbuf.on16("flat2") or _md("md_flat")):   # wave 16 plan lane: illustration.md rule 13
            from .inkmedia.flat2 import render_flat2
            trace.append("ink: flat painted as shapes + 5 hue families + Multiply shadow (rule 13)")
            out = render_flat2(gb, seed, gbuf._EXP)
            if _md("md_flat"):
                # (wave 19 media, md_flat; media.md F1) quantise LAST: soft region edges and the Multiply shadow blend
                # left n95 39-140; flat vector is 3-5 key colours plus tints (n95 <= 16)
                from . import ramps
                out = ramps.cap(np.asarray(out, np.float32), int(float(gbuf._EXP.get("md_flatn", 16))), trace)
            return out
        out = fn(gb, seed, gbuf._EXP)
        trace.append("ink: %s painted from the G-buffer" % name)
        if name in ("ink", "comicink", "manga", "lineart") and gbuf.on16("ink_wx"):
            # wave 16 (critic8 16:30: comic / manga drop the storm): the scene's rain / snow survives as ink marks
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
def _woodblock(gb, seed, knobs):
    from .inkmedia.woodblock import render_woodblock
    return render_woodblock(gb, seed, knobs)


# wave 19 media (md_wood; R18): "woodblock" parsed to the ukiyoe pixel filter (a dithered pixel picture); it gets its own
# renderer. "woodcut" stays linocut (a black-and-white relief print).
MEDIA["woodblock"] = (_woodblock, ("woodblock", "woodblock print", "japanese woodblock", "japanese woodblock print",
                                   "ukiyo e", "ukiyoe", "ukiyo", "japanese print", "hiroshige", "hokusai", "moku hanga"))
OFF_BY_DEFAULT = {"flat", "woodblock"}   # critic7 19:45: flat reads below the old smooth render's floor - on with media_flat=1
if _md("md_flat"):
    OFF_BY_DEFAULT.discard("flat")   # (wave 19 media, md_flat; R18 routing) "flat vector" reaches the flat renderer
if _md("md_wood"):
    OFF_BY_DEFAULT.discard("woodblock")
for _name, (_fn, _ph) in MEDIA.items():
    gbuf.register(_name, phrases=_ph, default=_name not in OFF_BY_DEFAULT)(_wrap(_fn, _name))
