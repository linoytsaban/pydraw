"""Medium renderers (wave 15): illustration media painted from the scene's G-buffer instead of filtering finished pixels.

Interface (shared with the paint lane):
  MEDIA        {name: render(gb, seed, knobs) -> SxSx3 float32 0..255}
  pick(scene, text) -> medium name or None (from style words; None = the old path: pixel art / style filters)
  render(name, gb, seed, trace) -> SxSx3 uint8
A G-buffer `gb` is a dict of SxS arrays (see adapt.py, to be replaced by pydraw/gbuf.py): rgb, obj, part, depth,
normal, height, light, tone, focal, sky, plus concept / key / horizon.
Knob: PYDRAW_EXP media=0 turns every medium renderer off (old styles.py filters), <name>=0 turns one off.
"""
import os
import re
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def _knobs():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


# (regex on the prompt, medium). First match wins; longer / more specific phrases first.
WORDS = [
    (r"\b(?:ink and wash|pen and wash|line and wash|ink wash drawing|ink and watercolou?r|pen and watercolou?r)\b", "inkwash"),
    (r"\b(?:line drawing|line art|lineart|contour drawing|outline drawing|coloring book|colouring book)\b", "lineart"),
    (r"\b(?:pen and ink|pen[- ]and[- ]ink|ink drawing|ink illustration|inked|cross[- ]?hatch\w*|hatching|hatched|etching|"
     r"engraving|engraved|ink sketch|pen drawing|pen sketch|ink)\b", "ink"),
]


def pick(scene, text):
    k = _knobs()
    if k.get("media", "1") == "0":
        return None
    t = " " + " ".join(re.findall(r"[a-z]+", text.lower())) + " "
    for rx, name in WORDS:
        if re.search(rx, t) and name in MEDIA and k.get(name, "1") != "0":
            return name
    return None


def render(name, gb, seed, trace):
    out = MEDIA[name](gb, seed, _knobs())
    trace.append("media: %s renderer from the G-buffer (%dpx)" % (name, gb["obj"].shape[0]))
    return np.clip(out, 0, 255).astype(np.uint8)


from .ink import render_ink, render_lineart, render_inkwash, render_comic, render_manga, render_flat, render_linocut, render_sumie   # noqa: E402

# direct use (sheets); plot() goes through pydraw/media_ink.py
MEDIA = {"ink": render_ink, "lineart": render_lineart, "inkwash": render_inkwash, "comicink": render_comic,
         "manga": render_manga, "flat": render_flat, "linocut": render_linocut, "sumie": render_sumie}
