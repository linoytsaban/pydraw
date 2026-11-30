"""Paint media (wave 15, paint lane) registered with the G-buffer hook: watercolour (pydraw/paint/watercolor.py).
Each renderer takes the G-buffer (pydraw/gbuf.py) and paints the medium; knob media_<name>=0 keeps the old filter."""
from . import gbuf


def _wx(out, G, mono=None):
    from .paint.common import weather
    return weather(out, G, mono)


@gbuf.register("watercolor", phrases=("watercolor", "watercolour", "watercolors", "watercolours", "aquarelle",
                                      "wet on wet", "watercolor painting", "watercolour painting"))
def watercolor(G, seed, trace):
    import re
    if re.search(r"\b(gouache|tempera)\b", (G.get("text") or "").lower()):
        return gouache(G, seed, trace)   # "gouache" parses to art watercolor; the phrase is more specific
    from .paint import watercolor as _wc
    return _wx(_wc.render(G, seed, trace), G)


@gbuf.register("oil", phrases=("oil painting", "oil on canvas", "oils", "impasto", "palette knife", "acrylic painting"))
def oil(G, seed, trace):
    from .paint import strokes
    return _wx(strokes.render(G, seed, trace, "oil"), G)


@gbuf.register("gouache", phrases=("gouache", "gouache painting", "poster paint", "tempera"))
def gouache(G, seed, trace):
    from .paint import strokes
    return _wx(strokes.render(G, seed, trace, "gouache"), G)


@gbuf.register("pencil", phrases=("pencil", "pencil drawing", "pencil sketch", "graphite", "graphite drawing",
                                  "sketch", "pencil sketched"), default=True)   # lead (critic8 17:34): pencil2 ships for the pencil word
def pencil(G, seed, trace):
    if gbuf.on16("pencil2", "1"):   # wave 16 plan lane: light-to-dark layered form strokes (illustration.md rules 6-8)
        from .paint import pencil2 as _p2
        return _wx(_p2.render(G, seed, trace, "pencil"), G, (52, 54, 60))
    from .paint import pencil as _p
    return _wx(_p.render(G, seed, trace, "pencil"), G, (52, 54, 60))


@gbuf.register("charcoal", phrases=("charcoal", "charcoal drawing", "charcoal sketch", "conte crayon"))
def charcoal(G, seed, trace):
    if gbuf.on16("charcoal2"):   # wave 16: the same light-to-dark passes with the charcoal stick (no dashed contours)
        from .paint import pencil2 as _p2
        return _wx(_p2.render(G, seed, trace, "charcoal"), G, (28, 26, 26))
    from .paint import pencil as _p
    return _wx(_p.render(G, seed, trace, "charcoal"), G, (28, 26, 26))


@gbuf.register("impressionist", phrases=("impressionist", "impressionism", "plein air", "en plein air"))
def impressionist(G, seed, trace):
    from .paint import strokes
    return _wx(strokes.render(G, seed, trace, "impressionist"), G)


@gbuf.register("vangogh", phrases=("van gogh", "post impressionist", "swirling brushstrokes"))
def vangogh(G, seed, trace):
    from .paint import strokes
    return _wx(strokes.render(G, seed, trace, "vangogh"), G)
