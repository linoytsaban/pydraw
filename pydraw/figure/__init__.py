"""pydraw.figure: people drawn 2D-first from a style canon (wave 18). Pure code, CPU only, no models / images.

Pipeline (the artist's order, WAVE18.md):
  Person + Pose (layout.Person / layout.Pose, from the prompt + seed)
  -> layout.build(person, pose, style, size, framing)       named 2D landmarks + face / neck / torso / ear shapes
  -> hairlayout.build(layout)                                parting, cap, bangs, side locks, back mass, tips, flow
  -> value.plan(style, person, seed)                         value bands + material colours + designed shadow tones
  -> style module render(fig, size, seed, trace) -> HxWx3 uint8

STYLE MODULE CONTRACT (style_anime.py, style_ink.py, style_paint.py, style_pixel.py, each owned by its lane):
    def render(fig, size, seed, trace):       # fig = Figure below; return an HxWx3 uint8 array (any H = W)
    optional: def work_size(size, framing):   # the size the layout is built at (pixel: e.g. 64); the result is
                                              # upscaled to `size` (nearest for pixel, Lanczos otherwise)
    optional: KNOB = "fig2d_px"               # PYDRAW_EXP <KNOB>=0 sends that style back to the old path
  Missing module / no render -> figure.flat.render (the kit's demo drawer).

  fig.text, fig.style ('anime'|'ink'|'paint'|'pixel'), fig.variant (the matched style word, e.g. 'watercolor',
  'pencil', 'manga'), fig.person, fig.pose, fig.layout (L), fig.hair (HL), fig.plan (V), fig.canon (= L.canon),
  fig.framing, fig.seed, fig.rebuild(size=..., style=...) -> a new Figure for the same person and pose

plot() wiring: pydraw.plot calls figure.try_portrait(text, scene, seed, size, style, trace) first when the knob
fig2d is on (PYDRAW_EXP fig2d=1; default OFF this wave). It returns None (old path) unless the prompt asks for a
portrait of one person: portrait / close-up / headshot / head-and-shoulders / bust / half-body words + one person.
"""
import os
import re
import numpy as np

STYLES = ("anime", "ink", "paint", "pixel")

# style words -> (style, variant). Longest phrase wins. Parser styles (scene['style'] / scene['art']) map below.
STYLE_WORDS = {
    "anime": "anime", "manga": "anime", "cel shaded": "anime", "cel-shaded": "anime", "cel": "anime",
    "cartoon": "anime", "comic": "anime", "comic book": "anime", "toon": "anime", "chibi": "anime",
    "pen and ink": "ink", "ink": "ink", "pencil": "ink", "graphite": "ink", "charcoal": "ink", "engraving": "ink",
    "etching": "ink", "sketch": "ink", "line drawing": "ink", "drawing": "ink", "crosshatch": "ink",
    "cross-hatched": "ink", "woodcut": "ink", "pen": "ink",
    "painted": "paint", "painting": "paint", "oil": "paint", "oil painting": "paint", "watercolor": "paint",
    "watercolour": "paint", "gouache": "paint", "acrylic": "paint", "realistic": "paint", "realistic portrait": "paint",
    "impressionist": "paint", "pastel": "paint",
    "pixel": "pixel", "pixel art": "pixel", "8-bit": "pixel", "16-bit": "pixel", "sprite": "pixel", "retro": "pixel",
}
PARSER_STYLE = {"comic": "anime", "sketch": "ink", "oil": "paint", "watercolor": "paint", "pixel": "pixel",
                "pastel": "paint", "ink": "ink", "pencil": "ink", "charcoal": "ink", "anime": "anime",
                "painting": "paint", "gouache": "paint"}

PORTRAIT_WORDS = ("portrait", "close-up", "closeup", "close up", "headshot", "head shot", "head-and-shoulders",
                  "head and shoulders", "bust", "half-body", "half body", "upper body", "waist-up", "waist up",
                  "half-length", "selfie", "mugshot", "profile picture", "avatar")
PERSON_WORDS = ("man", "woman", "girl", "boy", "person", "lady", "child", "kid", "baby", "teenager", "teen", "guy",
                "gentleman", "grandmother", "grandfather", "grandma", "grandpa", "mother", "father", "king", "queen",
                "prince", "princess", "warrior", "knight", "wizard", "witch", "soldier", "nurse", "doctor", "farmer",
                "student", "elder", "toddler", "infant", "people", "character", "self", "someone", "monk", "nun",
                "pirate", "sailor", "chef", "student", "scientist", "artist", "musician", "dancer", "athlete")
NOT_PERSON = ("dog", "cat", "horse", "bird", "lion", "tiger", "fox", "wolf", "bear", "rabbit", "owl", "robot",
              "alien", "skull", "statue", "car", "house", "building", "landscape", "flower", "tree")


def knob(name, default="1"):
    for kv in os.environ.get("PYDRAW_EXP", "").split(","):
        if "=" in kv:
            k, v = kv.split("=", 1)
            if k.strip() == name:
                return v.strip()
    return default


def _norm(text):
    return " " + " ".join(re.findall(r"[a-z0-9/\-]+", text.lower())) + " "


def style_for(text, scene=None, style_arg=None):
    """(style, variant) for a prompt: the longest style phrase in the text, else the parser's style, else pixel
    (pixel art stays the default output)"""
    t = _norm(text)
    best = None
    for w in sorted(STYLE_WORDS, key=len, reverse=True):
        if (" " + w + " ") in t:
            best = (STYLE_WORDS[w], w)
            break
    if best:
        return best
    if scene is not None:
        for k in ("art", "style"):
            v = scene.get(k)
            if v in PARSER_STYLE:
                return PARSER_STYLE[v], v
    if style_arg in PARSER_STYLE:
        return PARSER_STYLE[style_arg], style_arg
    return "pixel", "pixel"


def portrait_framing(text, scene=None):
    """the framing ('closeup', 'portrait', 'bust', 'half') when the prompt asks for a portrait of ONE person, else
    None. One person = a person word, no plural / count, no animal or object subject named as the subject."""
    t = _norm(text)
    if not any((" " + w + " ") in t for w in PORTRAIT_WORDS):
        return None
    if not any(re.search(r"\b" + w + r"\b", t) for w in PERSON_WORDS):
        # "a portrait in oil" with no person word: still a person if the parser found one
        if not (scene and any(e.get("concept") == "person" for e in scene.get("entities", []))):
            return None
    if any(re.search(r"\b" + w + r"s?\b", t) for w in NOT_PERSON):
        return None
    t = re.sub(r"three[ -]quarters?|3/4", " ", t)
    if re.search(r"\b(two|three|four|five|couple|group|family|crowd|pair|people|men|women|children|kids|friends)\b", t):
        return None
    from .layout import framing_from_text
    return framing_from_text(text)


class Figure:
    def __init__(self, text, style, variant, person, pose, layout, hair, plan, framing, seed):
        self.text, self.style, self.variant = text, style, variant
        self.person, self.pose, self.layout, self.hair, self.plan = person, pose, layout, hair, plan
        self.canon, self.framing, self.seed = layout.canon, framing, seed

    def rebuild(self, size=None, style=None):
        return build_figure(self.text, style or self.style, size or self.layout.size, self.seed, framing=self.framing,
                            person=self.person, pose=self.pose, variant=self.variant)

    def __repr__(self):
        return "Figure(%s/%s, %r, %r, %s, %dpx)" % (self.style, self.variant, self.person, self.pose, self.framing,
                                                    self.layout.size)


def build_figure(text, style="pixel", size=512, seed=0, framing=None, person=None, pose=None, variant=None,
                 scene=None):
    """person + pose + layout + hair layout + value plan for one prompt"""
    from .layout import Person, Pose, build as build_layout, framing_from_text
    from .hairlayout import build as build_hair
    from .value import plan as value_plan
    person = person or Person.from_text(text, seed, scene)
    pose = pose or Pose.from_text(text, seed)
    framing = framing or framing_from_text(text)
    L = build_layout(person, pose, style, size, framing, seed)
    HL = build_hair(L, style, seed)
    V = value_plan(style, person, seed)
    return Figure(text, style, variant or style, person, pose, L, HL, V, framing, seed)


def style_module(style):
    import importlib
    try:
        mod = importlib.import_module("pydraw.figure.style_" + style)
    except ImportError:
        return None
    return mod if hasattr(mod, "render") else None


def render_figure(text, style="pixel", size=512, seed=0, framing=None, variant=None, scene=None, trace=None,
                  allow_flat=True):
    """draw one portrait figure: returns (HxWx3 uint8 at size x size, Figure) or (None, None)"""
    from . import flat
    from .kit import resize_to
    trace = [] if trace is None else trace
    mod = style_module(style)
    kn = getattr(mod, "KNOB", None) if mod is not None else None
    if mod is not None and kn and knob(kn) == "0":
        mod = None
    if mod is None and not allow_flat:
        return None, None
    ws = size
    if mod is not None and hasattr(mod, "work_size"):
        ws = int(mod.work_size(size, framing or "portrait"))
    fig = build_figure(text, style, ws, seed, framing=framing, variant=variant, scene=scene)
    if mod is not None:
        img = mod.render(fig, ws, seed, trace)
        trace.append("figure: %s drew %r" % (style, fig))
    else:
        img = flat.render(fig, ws, seed, trace)
        trace.append("figure: flat demo drew %r (no style module for %s)" % (fig, style))
    img = np.asarray(img)
    if img.dtype != np.uint8:
        img = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8) if img.max() <= 1.0 else np.clip(img, 0, 255).astype(np.uint8)
    from .face import active as _fx_active
    if _fx_active("fx_attr"):          # wave 20 faces lane: hats, helmets, scarves, freckles (fx_face, default OFF)
        from .attire import render as _attire
        img = _attire(np.ascontiguousarray(img[..., :3]), fig, style, variant)
    if img.shape[0] != size:
        img = resize_to(img[..., :3], size, nearest=(style == "pixel"))
    return img[..., :3], fig


def studio_cue(text):
    """An explicit renderer request typed into the regular prompt field."""
    return re.search(r"\b(?:pydraw )?studio(?P<hq>[ -]hq)? (?:portrait|head[ -]?shot|close[ -]?up|bust)\b"
                     r"|\bpydraw studio\b", text, re.I)


def try_portrait(text, scene, seed, size, style_arg, trace):
    """the plot() hook (knob fig2d, default OFF): a pydraw Image for a one-person portrait prompt, else None"""
    # "Studio portrait" is an explicit opt-in through the text box.
    # studio=0 still disables this route, and a direct style wins as before.
    studio = knob("studio", None)
    cue = studio_cue(text)
    if style_arg in ("studio", "studio-hq") or studio == "1" or (studio is None and cue):
        samples = 4 if style_arg == "studio-hq" or (cue and cue.group("hq")) else 1
        if style_arg in ("studio", "studio-hq"):
            style_arg = "pixel"
        from .studio import try_studio

        result = try_studio(text, scene, seed, size, style_arg, trace, samples=samples)
        if result is not None:
            return result
    if knob("fig2d", "0") == "0":
        return None
    framing = portrait_framing(text, scene)
    if framing is None:
        return None
    style, variant = style_for(text, scene, style_arg)
    if knob("fig2d_" + style, "1") == "0":
        return None
    img, fig = render_figure(text, style, size, seed, framing, variant, scene, trace,
                             allow_flat=knob("fig2d_flat", "1") != "0")
    if img is None:
        return None
    from ..canvas import Image
    trace.append("fig2d: portrait path (%s, %s, framing %s)" % (style, variant, framing))
    return Image(img.astype(np.float64).tolist(), scene, trace)


def fig_masks(fig, aa=True):
    """coverage masks (HxW float32, 0..1) of the figure's regions at the layout size, computed once:
    face, neck, torso, chest_skin, ear_L, ear_R, hair_back (behind the head), hair_front (cap + front locks + bangs),
    hair (union), bangs, beard, eye_L, eye_R, figure (union of everything). Front hair already excludes nothing:
    z order is the style's job; these are the raw shapes."""
    from . import kit as K
    L, HL = fig.layout, fig.hair
    S = L.size
    M = {}
    sm = lambda P: K.shape_mask(P, S, S, aa)
    M["face"] = sm(L.face)
    M["neck"] = sm(L.neck)
    M["torso"] = sm(K.crv(L.torso, closed=True, n=8, sharp=L.torso_sharp))
    M["chest_skin"] = sm(K.crv(L.chest_skin, closed=True, n=6)) * M["torso"]
    for s, e in L.ears.items():
        M["ear_" + s] = sm(K.crv(e["outline"])) if e["visible"] else np.zeros((S, S), np.float32)
    for s, e in L.eyes.items():
        M["eye_" + s] = sm(K.crv(e["outline"], n=6))
    z = np.zeros((S, S), np.float32)
    back, front, bangs = z.copy(), z.copy(), z.copy()
    if HL.back is not None:
        back = sm(HL.back)
    if HL.bun is not None:
        (back if HL.bun["z"] < 0 else front)[:] = np.maximum(back if HL.bun["z"] < 0 else front, sm(HL.bun["outline"]))
    if HL.cap is not None:
        front = np.maximum(front, sm(HL.cap))
    for lk in HL.locks:
        m = sm(lk.poly())
        if lk.z < -1:
            back = np.maximum(back, m)
        else:
            front = np.maximum(front, m)
            if lk.group == "bang":
                bangs = np.maximum(bangs, m)
    M["hair_back"], M["hair_front"], M["bangs"] = back, front, bangs
    M["hair"] = np.maximum(back, front)
    M["beard"] = sm(K.crv(L.beard["outline"])) if L.beard is not None else z.copy()
    fig_ = np.zeros((S, S), np.float32)
    for s, a in fig.layout.arms.items():
        M["arm_" + s] = sm(K.crv(a["outline"], closed=True, n=6, sharp=a["sharp"]))
    for k in ["face", "neck", "torso", "ear_L", "ear_R", "hair"] + ["arm_" + s for s in fig.layout.arms]:
        fig_ = np.maximum(fig_, M[k])
    M["figure"] = fig_
    return M
