"""Paint media (wave 15, paint lane) registered with the G-buffer hook: watercolour (pydraw/paint/watercolor.py).
Each renderer takes the G-buffer (pydraw/gbuf.py) and paints the medium; knob media_<name>=0 keeps the old filter."""
from . import gbuf


@gbuf.register("watercolor", phrases=("watercolor", "watercolour", "watercolors", "watercolours", "aquarelle",
                                      "wet on wet", "watercolor painting", "watercolour painting"))
def watercolor(G, seed, trace):
    from .paint import watercolor as _wc
    return _wc.render(G, seed, trace)
