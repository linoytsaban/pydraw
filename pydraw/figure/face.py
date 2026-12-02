"""figure.face: what a face DOES (wave 20, faces lane): expression x intensity, age marks, gaze, from prompt words.

Pure code (numbers from the research 21 rule tables, no images). Everything here is GEOMETRY IN EYE-WIDTH UNITS (ew)
so each style can call it in its own head frame: anime, ink, paint and pixel each keep their own face model and draw
the result with their own marks (style marks last).

    from pydraw.figure import face
    spec = face.spec_from_text("portrait of a laughing old man", age=74, sex=1, seed=0)
    spec.emotion, spec.level, spec.p            # 'joy', 4, the parameter dict below
    face.brow_offsets(spec.p)                    # inner / mid / outer dy and the inner squeeze (ew, +y down)
    face.lid_offsets(spec.p)                     # upper-lid and lower-lid moves (ew), closure 0..1
    face.mouth_geom(spec.p, hw0=0.75)            # slit or open shape, teeth, tongue, lips (ew, mouth-centred)
    face.creases(spec, lm, ew_px)                # wrinkle / fold polylines in PIXELS from a landmark dict

Parameter dict (the ew-unit expression table, human-319..324; dy positive = DOWN):
  brow_in, brow_out   inner / outer brow end dy;  squeeze  inward dx of each inner brow end
  upper_lid           upper lid margin relative to the IRIS TOP (positive covers the iris; neutral +0.05;
                      negative = white above the iris)
  lower_lid           rise of the lower lid (positive up);  opening  None or the eye opening in ew (squeezed eyes)
  mouth_w             x neutral mouth width;  open  lip gap (ew);  corner  mouth-corner dy (negative = up)
  teeth               'none' | 'upper' | 'lower' | 'both';  shape  closed mouth: 'line' | 'press';
                      open mouth: 'wedge' (joy) | 'oval' (surprise) | 'stretch' (fear) | 'square' (shout, bawl) |
                      'snarl' (disgust)
  marks               crease kinds with strength 0..1 (nasolabial, crow, lowerlid, forehead, forehead_c, glabella,
                      nose_root, nose_side, chin, tears, flush, bag, marionette)
  head_pitch          deg added to the head pitch (sad looks down, contempt lifts the chin)
Sources: Faigin ladders human-305..312, FACS / EMFACS human-315/316/318, area blends human-325, Hamm laugh triangle
human-270, smile creases human-057/058, wrinkle policy human-061, aging human-327/329/330/289, children
human-288/331, gaze human-084.
"""
import math
import re
import numpy as np

# --------------------------------------------------------------------------------------------- the expression table
_N = dict(brow_in=0.0, brow_out=0.0, squeeze=0.0, upper_lid=0.05, lower_lid=0.0, opening=None, mouth_w=1.0, open=0.0,
          corner=0.0, teeth="none", shape="line", marks={}, head_pitch=0.0, arch=1.0, corner_side=None, snarl=0.0,
          press=0.0, chin_up=0.0)


def _e(**kw):
    d = dict(_N)
    d["marks"] = dict(kw.pop("marks", {}))
    d.update(kw)
    return d


# levels per emotion, mildest first. Numbers: human-319..324 (directions sourced, magnitudes the rule's own estimates)
LADDER = {
    "neutral": [_e()],
    "joy": [
        _e(lower_lid=0.03, mouth_w=1.08, corner=-0.08, marks={"corner": .5}),                                  # 12B
        _e(brow_out=0.03, upper_lid=0.08, lower_lid=0.10, mouth_w=1.2, corner=-0.15,
           marks={"nasolabial": .55, "bag": .35, "crow": .5}),                                                  # 6+12C
        _e(brow_out=0.05, upper_lid=0.10, lower_lid=0.15, mouth_w=1.35, open=0.25, corner=-0.22, teeth="upper",
           shape="wedge", marks={"nasolabial": .8, "bag": .5, "crow": .7}),                                     # 6+12D+25
        _e(brow_in=-0.05, brow_out=0.03, upper_lid=0.20, lower_lid=0.20, opening=0.15, mouth_w=1.4, open=0.6,
           corner=-0.25, teeth="upper", shape="wedge", tongue=True,
           marks={"nasolabial": 1.0, "bag": .7, "crow": 1.0}),                                                  # laugh
    ],
    "sad": [
        _e(brow_in=-0.12, brow_out=0.02, squeeze=0.03, upper_lid=0.15, corner=0.06, arch=.6, head_pitch=-6),     # 1B+15B
        _e(brow_in=-0.22, brow_out=0.05, squeeze=0.08, upper_lid=0.20, lower_lid=0.05, mouth_w=0.95, corner=0.12,
           arch=.4, chin_up=.6, head_pitch=-8, marks={"forehead_c": .6, "chin": .6}),                           # distraught
        _e(brow_in=-0.28, brow_out=0.06, squeeze=0.12, upper_lid=0.25, lower_lid=0.15, opening=0.10, mouth_w=1.25,
           open=0.3, corner=0.10, teeth="lower", shape="square", arch=.3, head_pitch=-6,
           marks={"forehead_c": .8, "tears": 1.0, "flush": .7, "nasolabial": .7, "bag": .5}),                   # crying
        _e(brow_in=-0.30, brow_out=0.08, squeeze=0.12, upper_lid=0.30, lower_lid=0.20, opening=0.0, mouth_w=1.35,
           open=0.8, corner=0.10, teeth="both", shape="square", arch=.3, tongue=True,
           marks={"forehead_c": 1.0, "tears": 1.0, "flush": 1.0, "nasolabial": .9, "bag": .7}),                 # bawling
    ],
    "anger": [
        _e(brow_in=0.15, brow_out=0.03, squeeze=0.12, upper_lid=0.0, lower_lid=0.05, arch=.5,
           marks={"glabella": .6}),                                                                             # annoyed
        _e(brow_in=0.22, brow_out=0.05, squeeze=0.15, upper_lid=-0.03, lower_lid=0.10, mouth_w=0.92, corner=0.03,
           shape="press", press=.6, arch=.4, marks={"glabella": .8}),                                           # mad
        _e(brow_in=0.28, brow_out=0.05, squeeze=0.18, upper_lid=-0.08, lower_lid=0.12, mouth_w=0.92, corner=0.05,
           shape="press", press=.7, arch=.3, marks={"glabella": 1.0}),                                          # angrier
        _e(brow_in=0.30, brow_out=0.05, squeeze=0.20, upper_lid=-0.10, lower_lid=0.12, mouth_w=0.95, corner=0.10,
           shape="press", press=.6, chin_up=1.0, arch=.3, marks={"glabella": 1.0, "chin": .8}),                 # + chin
        _e(brow_in=0.33, brow_out=0.05, squeeze=0.20, upper_lid=-0.12, lower_lid=0.12, mouth_w=1.2, open=0.7,
           corner=0.05, teeth="upper", shape="square", snarl=0.06, arch=.3, head_pitch=-3,
           marks={"glabella": 1.0, "nose_root": .8, "nasolabial": .7}),                                         # shouting
        _e(brow_in=0.35, brow_out=0.08, squeeze=0.22, upper_lid=-0.15, lower_lid=0.12, mouth_w=1.35, open=0.7,
           corner=-0.05, teeth="both", shape="square", snarl=0.15, arch=.3, head_pitch=-3,
           marks={"glabella": 1.0, "nose_root": 1.0, "nose_side": .8, "nasolabial": .9}),                       # enraged
    ],
    "surprise": [
        _e(brow_in=-0.15, brow_out=-0.15, arch=1.4, marks={"forehead": .5}),                                    # questioning
        _e(brow_in=-0.30, brow_out=-0.30, upper_lid=-0.06, lower_lid=-0.02, mouth_w=0.65, open=0.5, shape="oval",
           arch=1.6, marks={"forehead": .8}),                                                                   # surprised
        _e(brow_in=-0.40, brow_out=-0.40, upper_lid=-0.12, lower_lid=-0.04, mouth_w=0.7, open=0.9, shape="oval",
           arch=1.7, marks={"forehead": 1.0}),                                                                  # astonished
    ],
    "fear": [
        _e(brow_in=-0.15, brow_out=-0.03, squeeze=0.08, upper_lid=0.0, lower_lid=0.03, mouth_w=1.08, open=0.05,
           corner=0.02, shape="stretch", arch=.35, marks={"forehead_c": .5}),                                  # worried
        _e(brow_in=-0.28, brow_out=-0.15, squeeze=0.12, upper_lid=-0.10, lower_lid=0.06, mouth_w=1.25, open=0.25,
           corner=0.03, shape="stretch", arch=.3, marks={"forehead_c": .8}),                                   # afraid
        _e(brow_in=-0.38, brow_out=-0.20, squeeze=0.15, upper_lid=-0.18, lower_lid=0.05, mouth_w=1.4, open=0.55,
           corner=0.08, teeth="lower", shape="stretch", arch=.3, marks={"forehead_c": 1.0}),                   # terrified
    ],
    "disgust": [
        _e(brow_in=0.08, brow_out=0.02, squeeze=0.05, upper_lid=0.10, lower_lid=0.08, mouth_w=0.98, corner=0.03,
           snarl=0.05, marks={"nose_side": .6}),                                                                # dislike
        _e(brow_in=0.15, brow_out=0.05, squeeze=0.08, upper_lid=0.15, lower_lid=0.15, mouth_w=0.95, open=0.12,
           corner=0.08, teeth="upper", shape="snarl", snarl=0.12, chin_up=.6,
           marks={"nose_side": 1.0, "nasolabial": .8, "lowerlid": .7, "chin": .5}),                             # disgust
        _e(brow_in=0.20, brow_out=0.05, squeeze=0.10, upper_lid=0.25, lower_lid=0.20, mouth_w=1.1, open=0.35,
           corner=0.10, teeth="upper", shape="snarl", snarl=0.15,
           marks={"nose_side": 1.0, "nasolabial": 1.0, "lowerlid": 1.0}),                                       # repulsion
    ],
    "contempt": [
        _e(upper_lid=0.10, corner_side=(-0.06, 0.0), head_pitch=4, marks={"dimple": .8}),                        # R12A+R14A
    ],
}
LEVELS = {k: len(v) for k, v in LADDER.items()}

# words -> (emotion, default level 1-based). Longest phrase first. Faigin ladders: the word picks the rung.
WORDS = [
    ("hysterical laughter", "joy", 4), ("laughing hysterically", "joy", 4), ("laughing", "joy", 4), ("laughs", "joy", 4),
    ("laugh", "joy", 4), ("laughter", "joy", 4), ("giggling", "joy", 4), ("cackling", "joy", 4),
    ("big smile", "joy", 3), ("broad smile", "joy", 3), ("beaming", "joy", 3), ("grinning", "joy", 3), ("grin", "joy", 3),
    ("joyful", "joy", 3), ("delighted", "joy", 3), ("overjoyed", "joy", 4), ("ecstatic", "joy", 4), ("toothy", "joy", 3),
    ("slight smile", "joy", 1), ("faint smile", "joy", 1), ("gentle smile", "joy", 1), ("soft smile", "joy", 1),
    ("subtle smile", "joy", 1), ("smirk", "contempt", 1), ("smirking", "contempt", 1),
    ("smiling", "joy", 2), ("smile", "joy", 2), ("smiles", "joy", 2), ("happy", "joy", 2), ("cheerful", "joy", 2),
    ("glad", "joy", 2), ("pleased", "joy", 1), ("content", "joy", 1), ("friendly", "joy", 1), ("kind", "joy", 1),
    ("sobbing", "sad", 4), ("bawling", "sad", 4), ("wailing", "sad", 4), ("weeping", "sad", 3), ("crying", "sad", 3),
    ("cries", "sad", 3), ("in tears", "sad", 3), ("tearful", "sad", 3), ("tears", "sad", 3), ("grieving", "sad", 3),
    ("heartbroken", "sad", 2), ("sorrowful", "sad", 2), ("mournful", "sad", 2), ("depressed", "sad", 2),
    ("distraught", "sad", 2), ("sad", "sad", 1), ("unhappy", "sad", 1), ("melancholy", "sad", 1), ("gloomy", "sad", 1),
    ("downcast", "sad", 1), ("pensive", "sad", 1), ("lonely", "sad", 1), ("sulking", "sad", 1), ("pouting", "sad", 1),
    ("enraged", "anger", 6), ("raging", "anger", 6), ("in a rage", "anger", 6), ("livid", "anger", 6),
    ("furious", "anger", 5), ("shouting", "anger", 5), ("yelling", "anger", 5), ("screaming in anger", "anger", 6),
    ("roaring", "anger", 5), ("snarling", "anger", 6), ("angry", "anger", 3), ("mad", "anger", 2), ("cross", "anger", 2),
    ("scowling", "anger", 2), ("glaring", "anger", 3), ("frowning", "anger", 1), ("grumpy", "anger", 1),
    ("annoyed", "anger", 1), ("irritated", "anger", 1), ("stern", "anger", 1), ("fierce", "anger", 2),
    ("astonished", "surprise", 3), ("astounded", "surprise", 3), ("amazed", "surprise", 3), ("shocked", "surprise", 3),
    ("stunned", "surprise", 3), ("in awe", "surprise", 2), ("awestruck", "surprise", 3), ("surprised", "surprise", 2),
    ("startled", "surprise", 2), ("curious", "surprise", 1), ("questioning", "surprise", 1), ("puzzled", "surprise", 1),
    ("terrified", "fear", 3), ("horrified", "fear", 3), ("petrified", "fear", 3), ("panicked", "fear", 3),
    ("screaming", "fear", 3), ("frightened", "fear", 2), ("scared", "fear", 2), ("afraid", "fear", 2),
    ("fearful", "fear", 2), ("alarmed", "fear", 2), ("worried", "fear", 1), ("anxious", "fear", 1),
    ("nervous", "fear", 1), ("uneasy", "fear", 1), ("timid", "fear", 1),
    ("repulsed", "disgust", 3), ("revolted", "disgust", 3), ("grossed out", "disgust", 3), ("nauseated", "disgust", 3),
    ("disgusted", "disgust", 2), ("disgust", "disgust", 2), ("sneering", "disgust", 2), ("distaste", "disgust", 1),
    ("contemptuous", "contempt", 1), ("disdainful", "contempt", 1), ("scornful", "contempt", 1),
    ("haughty", "contempt", 1), ("arrogant", "contempt", 1),
    ("serious", "neutral", 1), ("calm", "neutral", 1), ("neutral", "neutral", 1), ("expressionless", "neutral", 1),
    ("stoic", "neutral", 1), ("blank", "neutral", 1),
]
# human-325 compound expressions: (brow + upper lid from A, mouth + lower lid from B), rung of each
BLENDS = [
    ("bittersweet", ("sad", 2), ("joy", 2)), ("sad smile", ("sad", 2), ("joy", 2)),
    ("smiling through tears", ("sad", 3), ("joy", 2)), ("happily surprised", ("surprise", 2), ("joy", 3)),
    ("pleasantly surprised", ("surprise", 1), ("joy", 3)), ("sulky", ("anger", 2), ("sad", 1)),
    ("smug", ("contempt", 1), ("joy", 1)), ("awed", ("surprise", 2), ("surprise", 2)),
    ("angrily surprised", ("anger", 2), ("surprise", 2)), ("fearfully surprised", ("surprise", 2), ("fear", 2)),
]
UP = ("very", "extremely", "really", "so", "deeply", "wildly", "utterly", "absolutely", "incredibly", "intensely",
      "hysterically", "totally", "super", "terribly", "visibly")
DOWN = ("slightly", "a little", "a bit", "faintly", "mildly", "somewhat", "barely", "gently", "softly", "a touch",
        "subtly", "quietly", "a hint of", "hint of")


def knob(name, default="0"):
    from . import knob as _k
    return _k(name, default)


def active(name="fx_face"):
    """the faces lane switch: fx_face=1 turns the lane on; each part also has its own sub-knob (default on under it)"""
    if knob("fx_face", "0") == "0":
        return False
    return name == "fx_face" or knob(name, "1") != "0"


def _norm(text):
    return " " + " ".join(re.findall(r"[a-z0-9'\-]+", (text or "").lower())) + " "


class Spec:
    """one face's expression + age + gaze. p = the merged parameter dict (see the module docstring)"""

    def __init__(self, emotion="neutral", level=1, p=None, age=30.0, sex=0.5, gaze=(0.0, 0.0), blend=None, words=""):
        self.emotion, self.level, self.blend = emotion, int(level), blend
        self.p = p if p is not None else dict(_N)
        self.age, self.sex, self.gaze, self.words = float(age), float(sex), gaze, words
        self.age_p = age_params(self.age)

    @property
    def neutral(self):
        return self.emotion == "neutral" and self.blend is None

    def intensity(self):
        """0..1 position on the emotion's ladder (0 = neutral)"""
        if self.neutral:
            return 0.0
        n = LEVELS.get(self.emotion, 1)
        return self.level / float(n)

    def __repr__(self):
        return "Spec(%s%s L%d/%d, age %g)" % (self.emotion, "+" + self.blend if self.blend else "", self.level,
                                             LEVELS.get(self.emotion, 1), self.age)


def params(emotion, level):
    lad = LADDER.get(emotion, LADDER["neutral"])
    lv = int(np.clip(level, 1, len(lad)))
    d = dict(lad[lv - 1])
    d["marks"] = dict(d["marks"])
    return d


def blend(a, b):
    """human-325: brow + upper lid from A, mouth + lower lid (+ cheek marks) from B; each capped at ~0.7 of its own"""
    pa, pb = params(*a), params(*b)
    out = dict(pb)
    for k in ("brow_in", "brow_out", "squeeze", "upper_lid", "arch", "head_pitch"):
        out[k] = pa[k] * (0.85 if k != "arch" else 1.0) if k != "upper_lid" else 0.05 + (pa[k] - 0.05) * 0.85
    m = {}
    for k, v in pa["marks"].items():
        if k in ("forehead", "forehead_c", "glabella", "tears", "flush"):
            m[k] = v * .8
    for k, v in pb["marks"].items():
        if k not in ("forehead", "forehead_c", "glabella"):
            m[k] = max(m.get(k, 0), v * .85)
    out["marks"] = m
    return out


def parse_emotion(text):
    """(emotion, level, blend name or None) from prompt words"""
    t = _norm(text)
    for name, a, b in BLENDS:
        if (" " + name + " ") in t:
            return a[0], a[1], (name, a, b)
    best = None
    for w, emo, lv in sorted(WORDS, key=lambda x: -len(x[0])):
        i = t.find(" " + w + " ")
        if i >= 0:
            # a negation in front ("not smiling", "no smile") keeps the face neutral
            if re.search(r"\b(not|no|never|without)\s+(?:\w+\s+)?$", t[:i + 1]):
                continue
            best = (emo, lv, i)
            break
    if best is None:
        return "neutral", 1, None
    emo, lv, i = best
    pre = t[max(0, i - 24):i + 1]
    if any((" " + u + " ") in pre for u in UP):
        lv += 1
    if any((" " + d + " ") in pre for d in DOWN):
        lv -= 1
    if emo == "neutral":
        return "neutral", 1, None
    return emo, int(np.clip(lv, 1, LEVELS[emo])), None


def parse_age(text):
    """an explicit age in years ('80 year old', '80-year-old', 'aged 80', 'in her 70s') or None"""
    t = _norm(text)
    m = re.search(r"\b(\d{1,3})[ -]?(?:year|yr)s?[ -]old\b", t) or re.search(r"\baged (\d{1,3})\b", t)
    if m:
        return float(np.clip(int(m.group(1)), 0, 105))
    m = re.search(r"\bin (?:his|her|their) (?:early |late |mid )?(\d)0s\b", t)
    if m:
        return float(int(m.group(1)) * 10 + 5)
    m = re.search(r"\b(?:twenties|thirties|forties|fifties|sixties|seventies|eighties|nineties)\b", t)
    if m:
        return float({"twenties": 25, "thirties": 35, "forties": 45, "fifties": 55, "sixties": 65, "seventies": 75,
                      "eighties": 85, "nineties": 93}[m.group(0)])
    if re.search(r"\b(?:very old|ancient|wizened|centenarian)\b", t):
        return 86.0
    return None


def parse_gaze(text, framing="portrait"):
    """(gx, gy) iris offset in iris radii (+x = the viewer's right, +y = down). Portraits look at the viewer by
    default (direct appeal, human-084); words move the gaze."""
    t = _norm(text)
    gx = gy = 0.0
    if re.search(r"\blooking (?:up|upward|skyward)|\bgazing up|\beyes (?:raised|up)\b|\blooks up\b", t):
        gy = -0.45
    if re.search(r"\blooking down|\bgazing down|\beyes (?:lowered|down|downcast)\b|\blooks down\b|\bdowncast\b", t):
        gy = 0.4
    m = re.search(r"\b(?:looking|glancing|gazing|eyes)\s+(?:to(?:wards?)?\s+)?(?:the\s+)?(left|right|sideways|away|aside)\b", t)
    if m:
        gx = {"left": -0.5, "right": 0.5}.get(m.group(1), 0.5)
    return (gx, gy)


def spec_from_text(text, age=30.0, sex=0.5, seed=0, framing="portrait"):
    emo, lv, bl = parse_emotion(text)
    if bl is not None:
        name, a, b = bl
        p = blend(a, b)
        sp = Spec(a[0], a[1], p, age, sex, parse_gaze(text, framing), blend=name, words=text)
        return sp
    p = params(emo, lv)
    if emo == "sad" and lv <= 2 and re.search(r"\b(?:tear|tears|teary|tearful)\b", _norm(text)):
        p["marks"]["tears"] = 0.8
    # EMFACS variants (human-318): the seed drops one optional cue so two angry people differ
    rv = np.random.default_rng(int(seed) * 31 + LEVELS.get(emo, 1) * 7 + lv)
    if emo == "anger" and lv >= 2 and rv.random() < .3:
        p["lower_lid"] *= 0.5
    if emo == "fear" and lv >= 2 and rv.random() < .3:
        p["mouth_w"] = 1.0 + (p["mouth_w"] - 1.0) * .6
    sp = Spec(emo, lv, p, age, sex, parse_gaze(text, framing), words=text)
    if sp.age < 13:                                    # children: no forehead / glabella lines, big clear irises
        for k in ("forehead", "glabella", "forehead_c", "nasolabial", "crow", "bag", "nose_side", "lowerlid"):
            if k in p["marks"]:
                p["marks"][k] *= 0.0 if k in ("forehead", "glabella", "forehead_c", "crow", "lowerlid") else 0.35
    return sp


# --------------------------------------------------------------------------------------------------- age (wrinkles)
def _ramp(a, a0, a1):
    return float(np.clip((a - a0) / max(1e-6, a1 - a0), 0, 1))


def age_params(age):
    """human-327/329/330/289: cumulative age deltas. Strengths 0..1 per wrinkle set (at most 1 line per set and side
    below 60, human-327 / Loomis human-061), morph factors for features."""
    a = float(age)
    m = {
        "crow": 0.6 * _ramp(a, 32, 50) + 0.4 * _ramp(a, 55, 80),
        "lowerlid": 0.5 * _ramp(a, 32, 50) + 0.5 * _ramp(a, 55, 80),
        "nasolabial": 0.55 * _ramp(a, 36, 50) + 0.45 * _ramp(a, 52, 72),
        "forehead": 0.5 * _ramp(a, 42, 58) + 0.5 * _ramp(a, 60, 82),
        "glabella": 0.6 * _ramp(a, 45, 65),
        "marionette": 0.7 * _ramp(a, 48, 68) + 0.3 * _ramp(a, 70, 85),
        "bag": 0.8 * _ramp(a, 62, 82),
        "cheek_hollow": _ramp(a, 64, 84),
        "neck": _ramp(a, 52, 80),
        "lip_lines": _ramp(a, 70, 88),
        "spots": _ramp(a, 68, 88),
    }
    return dict(
        marks=m,
        lines_per_set=1 if a < 60 else (2 if a < 78 else 3),
        lip_scale=1.0 - 0.35 * _ramp(a, 25, 65),             # vermilion thins (human-329)
        philtrum=1.0 + 0.4 * _ramp(a, 25, 65),
        ear_scale=1.0 + 0.10 * _ramp(a, 50, 65) + 0.08 * _ramp(a, 65, 82),   # human-330: x1.10 at 60, x1.18 at 80
        nose_scale=1.0 + 0.07 * _ramp(a, 45, 62) + 0.03 * _ramp(a, 62, 82),
        hood=0.05 * _ramp(a, 50, 65) + 0.05 * _ramp(a, 65, 82),              # upper-lid hooding (ew)
        jowl=0.10 * _ramp(a, 55, 72) + 0.05 * _ramp(a, 72, 85),             # jaw-line bulge (H fraction of jaw w)
        eye_open=1.0 - 0.15 * _ramp(a, 62, 82),
        grey=float(np.clip((a - 35) / 45.0, 0, 1)),                          # human-329 grey fraction
        brow_out_droop=0.03 * _ramp(a, 50, 80),                              # only the outer tail (human-329)
        old=_ramp(a, 55, 75),
        child=float(np.clip((13.0 - a) / 11.0, 0, 1)),
    )


def marks_for(spec, ew_px=20.0, style="real"):
    """the crease strengths to draw: the expression's marks + the age set (max), dropped by size first (human-305:
    wrinkles go first, then the outer brow; mouth corners, upper-lid arc and inner brow stay to the last pixel)"""
    m = dict(spec.age_p["marks"])
    for k, v in spec.p.get("marks", {}).items():
        m[k] = max(m.get(k, 0.0), v)
    # expression folds deepen with age; a young face shows only the moving folds, lighter
    young = 1.0 - 0.45 * _ramp(30 - spec.age, 0, 15)
    for k in ("nasolabial", "crow", "bag", "forehead", "forehead_c", "glabella", "lowerlid", "nose_side"):
        if k in m and k in spec.p.get("marks", {}):
            m[k] = max(spec.age_p["marks"].get(k, 0.0), spec.p["marks"][k] * young)
    # human-061: forehead lines only with raised brows, unless old
    if spec.p["brow_in"] > -0.08 and spec.p["brow_out"] > -0.08:
        m["forehead"] = min(m.get("forehead", 0.0), spec.age_p["marks"]["forehead"] * 0.8)
    if ew_px < 7:
        m = {k: v for k, v in m.items() if k in ("tears", "flush")}
    elif ew_px < 12:
        m = {k: v for k, v in m.items() if k in ("tears", "flush", "nasolabial", "corner", "dimple") and v > .45}
    return {k: float(v) for k, v in m.items() if v > 0.08}


# ----------------------------------------------------------------------------------------- geometry in ew units
def brow_offsets(p, age_p=None):
    """dy (ew, +down) for the inner / mid / outer brow points and the inner squeeze (ew toward the midline).
    The arch scales the mid point's height above the inner-outer chord (surprise curves high, fear straightens:
    human-311/310/315)."""
    din, dout = float(p["brow_in"]), float(p["brow_out"])
    if age_p:
        dout += age_p.get("brow_out_droop", 0.0)
    return dict(din=din, dout=dout, dmid=0.5 * (din + dout) + 0.25 * min(din, dout) * (din < 0) * (dout < 0),
                squeeze=float(p["squeeze"]), arch=float(p.get("arch", 1.0)))


def apply_brow(pts, ew, p, inner_dir, up=(0.0, -1.0), age_p=None):
    """move a brow polyline (inner -> outer, pixels) by the spec. inner_dir = unit vector toward the face midline,
    up = the face's up vector. Points in between follow the inner/outer weights; the arch is rescaled about the
    inner-outer chord."""
    P = np.asarray(pts, np.float64).copy()
    o = brow_offsets(p, age_p)
    n = len(P)
    up = np.asarray(up, np.float64)
    ind = np.asarray(inner_dir, np.float64)
    a, b = P[0].copy(), P[-1].copy()
    ch = b - a
    L = np.linalg.norm(ch) + 1e-9
    nrm = np.array([-ch[1], ch[0]]) / L
    if np.dot(nrm, up) < 0:
        nrm = -nrm
    t = np.linspace(0, 1, n)
    for i in range(n):
        q = P[i]
        # height above the chord, rescaled (arch)
        s = float(np.dot(q - a, ch) / L ** 2)
        base = a + ch * s
        h = float(np.dot(q - base, nrm))
        P[i] = base + nrm * h * o["arch"]
    dy = (1 - t) * o["din"] + t * o["dout"]
    if n >= 3:
        dy += np.sin(np.pi * t) * (o["dmid"] - 0.5 * (o["din"] + o["dout"]))
    P += (-up[None, :]) * (dy[:, None] * ew)
    P += ind[None, :] * ((1 - t) ** 2)[:, None] * (o["squeeze"] * ew)
    # surprise curves the whole brow up: lift the middle a little more than the ends
    if o["arch"] > 1.05:
        P += up[None, :] * (np.sin(np.pi * t) * (o["arch"] - 1.0) * 0.08 * ew)[:, None]
    return P


def lid_offsets(p, age_p=None):
    """upper-lid move at its apex (ew, +down: covers more iris), lower-lid move (ew, +down), closure 0..1 (1 = shut),
    and the squint kind: 'smile' (laugh: lower lid pushed up into an arch, human-319 joy4) or 'squeeze' (crying)"""
    up = float(p["upper_lid"]) - 0.05
    lo = -float(p["lower_lid"])
    if age_p:
        up += age_p.get("hood", 0.0) * 0.6
    closure, kind = 0.0, None
    if p.get("opening") is not None:
        closure = float(np.clip(1.0 - p["opening"] / 0.33, 0, 1))
        kind = "smile" if p["corner"] < -0.1 else "squeeze"
    return dict(up=up, lo=lo, closure=closure, kind=kind)


def mouth_geom(p, hw0=0.75, lip_up=0.10, lip_lo=0.14, age_p=None, n=17):
    """the mouth in mouth-frame ew units: x right, y DOWN, origin = the neutral slit centre.
    Returns dict(kind 'closed'|'open', hw, corners [(x,y) left, right], slit (n,2) for closed mouths,
    top/bot (n,2) the opening edges L->R, open_poly, teeth_up, teeth_lo, tongue (polys or None), lip_up / lip_lo
    (vermilion polygons), chin_dy (how far the chin drops, ew), press 0..1, dimple (x,y) or None)."""
    hw = hw0 * float(p["mouth_w"])
    if age_p:
        lip_up *= age_p.get("lip_scale", 1.0)
        lip_lo *= 0.5 + 0.5 * age_p.get("lip_scale", 1.0)
    cs = p.get("corner_side")
    cL = cR = float(p["corner"])
    if cs is not None:
        cL, cR = float(cs[0]), float(cs[1])
    op = float(p["open"])
    shape = p.get("shape", "line")
    u = np.linspace(-1, 1, n)
    x = u * hw
    cy = np.where(u < 0, cL, cR) * np.abs(u) ** 1.6                        # corner lift follows a soft curve
    press = float(p.get("press", 0.0))
    out = dict(hw=hw, corners=[(-hw, cL), (hw, cR)], press=press, chin_dy=0.0, dimple=None, teeth_up=None,
               teeth_lo=None, tongue=None, open_poly=None, slit=None, top=None, bot=None)
    if cs is not None:                                                     # contempt: one dimple at the raised corner
        k = 0 if cL < cR else 1
        out["dimple"] = (out["corners"][k][0] * 1.08, out["corners"][k][1] - 0.01)
    if op < 0.04:
        # closed: slit; a smile is a U (centre stays, corners up), sadness an inverted U (human-308 / 309)
        dip = 0.025 * (1 - press)                                         # the tubercle dip
        slit = np.stack([x, cy + dip * np.cos(u * np.pi / 2) ** 2 + float(p.get("snarl", 0)) * -0.3 * np.cos(u * np.pi / 2) ** 4], 1)
        out.update(kind="closed", slit=slit)
        lu = lip_up * (1 - 0.6 * press)
        ll = lip_lo * (1 - 0.6 * press) * (1 + 0.3 * float(p.get("chin_up", 0)))
        top_lip = np.stack([x, slit[:, 1] - lu * np.sin(np.pi * (u + 1) / 2) ** 0.7 * (1 - 0.25 * np.cos(u * np.pi * 2.5) ** 2 * (np.abs(u) < .4))], 1)
        bot_lip = np.stack([x * 0.92, slit[:, 1] + ll * np.sin(np.pi * (u + 1) / 2) ** 0.8], 1)
        out["lip_up"] = np.vstack([slit, top_lip[::-1]])
        out["lip_lo"] = np.vstack([slit, bot_lip[::-1]])
        return out
    # ---- open shapes: top and bottom edges of the lip gap
    env = np.clip(1 - u ** 2, 0, 1)
    if shape == "wedge":       # joy: a straight upper edge, a deeper narrower curved lower edge, angular corners
        cc = np.where(u < 0, cL, cR)
        top = cc + op * 0.06 * env                             # nearly straight between the raised corners
        bot = cc + op * env ** 0.85
        out["chin_dy"] = op * 0.3                              # Hamm: a laugh barely moves the chin (human-270)
    elif shape == "oval":      # surprise: a relaxed oval, taller than wide, no corners; the jaw drops
        ang = np.linspace(np.pi, 0, n)
        ex, ey = np.cos(ang), np.sin(ang)
        x = ex * hw
        c = op * 0.42
        top = c - ey * op * 0.5
        bot = c + ey * op * 0.5
        out["chin_dy"] = op * 0.75
    elif shape == "stretch":   # fear: pulled sideways, wider than tall, the upper lip thinned flat
        top = cy - op * 0.15 * env ** 0.3
        bot = cy + op * 0.85 * env ** 0.45
        out["chin_dy"] = op * 0.45
    elif shape == "snarl":     # disgust: upper lip centre raised square (AU10), lower lip down and out
        sn = float(p.get("snarl", 0.1))
        top = cy - (op * 0.3 + sn) * np.clip(1.25 - np.abs(u) * 1.25, 0, 1) ** 0.4
        bot = cy + op * 0.7 * env ** 0.6
        out["chin_dy"] = op * 0.3
    else:                      # square (shout, crying): wider than tall, flattened top and bottom, rounded corners
        sn = float(p.get("snarl", 0.0))
        top = cy - (op * 0.42 + sn * 0.6) * env ** 0.25 - sn * 0.5 * env ** 3
        bot = cy + op * 0.58 * env ** 0.3
        if p["corner"] > 0.05:                                 # crying: corners pulled down, upper edge an arch
            top = top - op * 0.15 * env
        out["chin_dy"] = op * 0.6
    T = np.stack([x, top], 1)
    B = np.stack([x, bot], 1)
    out.update(kind="open", top=T, bot=B, open_poly=np.vstack([T, B[::-1][1:-1]]))
    gap = bot - top
    # teeth (human-058): upper teeth more than lower; they stop 0.1-0.2 mouth width short of each corner
    inner = np.abs(u) < (0.78 if shape != "oval" else 0.6)
    if p.get("teeth") in ("upper", "both") and inner.sum() > 2:
        th = np.minimum(gap * (0.42 if p.get("teeth") == "upper" else 0.32), 0.16)
        ti = np.where(inner)[0]
        up_edge = T[ti]
        lo_edge = np.stack([T[ti, 0], T[ti, 1] + th[ti] * np.clip(1 - u[ti] ** 2 * 0.4, 0, 1)], 1)
        out["teeth_up"] = np.vstack([up_edge, lo_edge[::-1]])
    if p.get("teeth") in ("lower", "both") and inner.sum() > 2:
        th = np.minimum(gap * 0.28, 0.12)
        ti = np.where(inner)[0]
        lo_edge = B[ti]
        up_edge = np.stack([B[ti, 0], B[ti, 1] - th[ti] * np.clip(1 - u[ti] ** 2 * 0.5, 0, 1)], 1)
        out["teeth_lo"] = np.vstack([up_edge, lo_edge[::-1]])
    if p.get("tongue") and op >= 0.3:
        a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        bc = float(B[n // 2, 1])
        out["tongue"] = np.stack([np.cos(a) * hw * 0.42, bc - gap.max() * 0.22 + np.sin(a) * gap.max() * 0.24], 1)
    # lips around the gap: thinned by stretch (human-310 fear: upper lip almost gone)
    k_up = {"stretch": 0.35, "wedge": 0.55, "square": 0.5, "oval": 0.6, "snarl": 0.6}.get(shape, 0.6)
    lu = lip_up * k_up
    ll = lip_lo * {"stretch": 0.6, "wedge": 0.75, "square": 0.7, "oval": 0.8, "snarl": 1.1}.get(shape, 0.8)
    env2 = np.clip(1 - (T[:, 0] / max(hw, 1e-6)) ** 2, 0, 1) ** 0.5
    out["lip_up"] = np.vstack([T, (T + np.stack([np.zeros(n), -lu * env2], 1))[::-1]])
    out["lip_lo"] = np.vstack([B, (B + np.stack([np.zeros(n), ll * env2], 1))[::-1]])
    return out


def transform(pts, c, ex, ey):
    """mouth / eye frame (ew units) -> pixels: c = the frame origin in px, ex = the px vector of +1 ew along x,
    ey = the px vector of +1 ew down"""
    if pts is None:
        return None
    P = np.asarray(pts, np.float64)
    return np.asarray(c, np.float64)[None, :] + P[:, :1] * np.asarray(ex)[None, :] + P[:, 1:2] * np.asarray(ey)[None, :]


def mouth_px(p, c, ex, ey, hw0=0.75, lip_up=0.10, lip_lo=0.14, age_p=None, n=17):
    """mouth_geom mapped to pixels (every polygon / polyline key transformed; scalars kept in ew)"""
    g = mouth_geom(p, hw0, lip_up, lip_lo, age_p, n)
    out = dict(g)
    for k in ("slit", "top", "bot", "open_poly", "teeth_up", "teeth_lo", "tongue", "lip_up", "lip_lo"):
        out[k] = transform(g.get(k), c, ex, ey)
    out["corners"] = transform(np.array(g["corners"]), c, ex, ey)
    out["dimple"] = None if g["dimple"] is None else transform(np.array([g["dimple"]]), c, ex, ey)[0]
    out["ew"] = float(np.linalg.norm(ex))
    return out


# --------------------------------------------------------------------------------------------- creases (pixels)
def _bez(P, n=12):
    P = np.asarray(P, np.float64)
    t = np.linspace(0, 1, n)[:, None]
    if len(P) == 3:
        return (1 - t) ** 2 * P[0] + 2 * (1 - t) * t * P[1] + t ** 2 * P[2]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def creases(spec, lm, ew, strengths=None):
    """wrinkle and fold marks as pixel polylines: list of dict(kind, pts, s (0..1 strength), w (width in ew),
    side ('L'/'R'/None)). lm: landmarks in px: eye_L, eye_R (centres), eye_out_L/R, eye_in_L/R (corners),
    brow_in_L/R, brow_out_L/R, nose_wing_L/R, nose_root, mouth_L, mouth_R (corners), mouth_c, chin, top (forehead
    top: hairline or brow + 1.6 ew), vis_L / vis_R (0..1 how much of that side shows). L/R = the SUBJECT's sides.
    Faint by design: human-061 wrinkles are delicate shadow lines, at most 1 per set and side below 60."""
    S = strengths if strengths is not None else marks_for(spec, ew)
    nl = spec.age_p["lines_per_set"]
    g = lambda k: np.asarray(lm[k], np.float64)
    eL, eR = g("eye_L"), g("eye_R")
    xv = eL - eR
    xv = xv / (np.linalg.norm(xv) + 1e-9)        # unit toward the subject's LEFT
    yv = np.array([-xv[1], xv[0]])                # down
    if yv[1] < 0:
        yv = -yv
    out = []

    def add(kind, pts, s, w=0.05, side=None):
        if s > 0.05:
            out.append(dict(kind=kind, pts=np.asarray(pts, np.float64), s=float(min(1.0, s)), w=w, side=side))

    for sd, sx in (("L", 1.0), ("R", -1.0)):
        vis = float(lm.get("vis_" + sd, 1.0))
        if vis < 0.25:
            continue
        o = xv * sx                               # outward on this side
        mc = g("mouth_" + sd)
        wing = g("nose_wing_" + sd)
        if S.get("nasolabial"):
            s = S["nasolabial"]
            a = wing + o * 0.12 * ew - yv * 0.05 * ew
            b = mc + o * (0.14 + 0.06 * s) * ew - yv * 0.05 * ew
            c = mc + o * (0.10 + 0.04 * s) * ew + yv * (0.25 + 0.15 * s) * ew
            add("nasolabial", _bez([a, a + (b - a) * 0.5 + o * 0.12 * ew, b, c], 14)[: int(10 + 4 * s)], s * vis, 0.06, sd)
        if S.get("marionette"):
            s = S["marionette"]
            add("marionette", _bez([mc + o * 0.06 * ew + yv * 0.06 * ew, mc + o * 0.08 * ew + yv * 0.3 * ew,
                                     mc + o * 0.02 * ew + yv * 0.55 * ew]), s * vis * .8, 0.05, sd)
        eo = g("eye_out_" + sd)
        if S.get("crow"):
            s = S["crow"]
            k = 1 + int(s > 0.55) + int(s > 0.85 and nl > 1)
            for i in range(k):
                ang = (-0.35 + 0.35 * i) if k > 1 else 0.0
                d = o * math.cos(ang) + yv * math.sin(ang)
                st = eo + o * 0.12 * ew
                add("crow", [st, st + d * (0.28 + 0.08 * s) * ew + yv * 0.03 * ew], s * vis * .85, 0.04, sd)
        ec = g("eye_" + sd)
        if S.get("lowerlid") or S.get("bag"):
            s = max(S.get("lowerlid", 0), S.get("bag", 0))
            dd = 0.30 + 0.15 * S.get("bag", 0)
            p0 = ec - o * 0.15 * ew + yv * dd * ew
            p2 = eo + o * 0.02 * ew + yv * (dd - 0.12) * ew
            add("lowerlid", _bez([p0, (p0 + p2) / 2 + yv * 0.10 * ew, p2]), s * vis * .8, 0.045, sd)
        if S.get("flush"):
            add("flush", [ec + yv * 0.7 * ew + o * 0.1 * ew], S["flush"] * vis, 0.55, sd)
        if S.get("tears"):
            ei = g("eye_in_" + sd)
            st = ei + o * 0.15 * ew + yv * 0.18 * ew
            add("tear", _bez([st, st + yv * 0.6 * ew + o * 0.08 * ew, st + yv * 1.25 * ew + o * 0.02 * ew]),
                S["tears"] * vis, 0.09, sd)
        if S.get("cheek_hollow") and S["cheek_hollow"] > .3:
            z = g("eye_" + sd) + yv * 1.25 * ew + o * 0.45 * ew
            add("cheek", _bez([z - yv * 0.25 * ew, z + o * 0.05 * ew, z + yv * 0.35 * ew - o * 0.08 * ew]),
                S["cheek_hollow"] * vis * .6, 0.05, sd)
        if S.get("nose_side"):
            nr = g("nose_root")
            st = nr + o * 0.12 * ew + yv * 0.2 * ew
            for i in range(2):
                q = st + yv * 0.12 * i * ew
                add("nose_side", [q, q + o * 0.14 * ew + yv * 0.06 * ew], S["nose_side"] * vis * .8, 0.035, sd)
    bi = (g("brow_in_L") + g("brow_in_R")) / 2
    top = g("top") if "top" in lm else bi - yv * 1.6 * ew
    if S.get("forehead"):
        s = S["forehead"]
        k = max(1, min(3, int(round(1 + 2 * s)))) if nl > 1 or s > .7 else 1 + int(s > .6)
        bo_L, bo_R = g("brow_out_L"), g("brow_out_R")
        span = float(np.dot(bi - top, yv))
        for i in range(k):
            f = 0.28 + 0.2 * i
            if f * 1.0 > 0.85:
                break
            yoff = -yv * span * f
            a, b = bo_R + yoff - xv * 0.0, bo_L + yoff
            m = (a + b) / 2 - yv * 0.08 * ew
            add("forehead", _bez([a + (b - a) * 0.1, m, b - (b - a) * 0.1]), s * (1 - 0.2 * i), 0.04)
    if S.get("forehead_c"):
        s = S["forehead_c"]
        for i in range(1 + int(s > .6)):
            c = bi - yv * (0.42 + 0.22 * i) * ew
            add("forehead_c", _bez([c - xv * 0.45 * ew + yv * 0.08 * ew, c - yv * 0.06 * ew,
                                     c + xv * 0.45 * ew + yv * 0.08 * ew]), s, 0.04)
    if S.get("glabella"):
        s = S["glabella"]
        for sx in ((-1, 1) if s > .5 else (1,)):
            c = bi + xv * sx * 0.09 * ew
            add("glabella", [c - yv * 0.05 * ew, c - yv * 0.35 * ew + xv * sx * 0.03 * ew], s, 0.045)
    if S.get("nose_root"):
        nr = g("nose_root")
        add("nose_root", _bez([nr - xv * 0.22 * ew, nr - yv * 0.04 * ew, nr + xv * 0.22 * ew]), S["nose_root"], 0.04)
    if S.get("chin"):
        ch, mcc = g("chin"), g("mouth_c")
        z = mcc + (ch - mcc) * 0.55
        add("chin", _bez([z - xv * 0.28 * ew, z + yv * 0.06 * ew, z + xv * 0.28 * ew]), S["chin"] * .8, 0.04)
    if S.get("lip_lines"):
        mcc = g("mouth_c")
        for k in (-0.25, 0.0, 0.22):
            q = mcc + xv * k * ew - yv * 0.12 * ew
            add("lip_line", [q, q - yv * 0.12 * ew], S["lip_lines"] * .7, 0.03)
    if S.get("dimple") and spec.p.get("corner_side") is not None:
        cs = spec.p["corner_side"]
        sd = "R" if cs[0] < cs[1] else "L"
        sx = 1.0 if sd == "L" else -1.0
        mc = g("mouth_" + sd)
        add("dimple", _bez([mc + xv * sx * 0.06 * ew - yv * 0.06 * ew, mc + xv * sx * 0.12 * ew,
                             mc + xv * sx * 0.06 * ew + yv * 0.07 * ew]), S["dimple"], 0.05, sd)
    if S.get("corner"):
        for sd, sx in (("L", 1.0), ("R", -1.0)):
            if float(lm.get("vis_" + sd, 1.0)) < 0.3:
                continue
            mc = g("mouth_" + sd)
            add("corner", _bez([mc + xv * sx * 0.03 * ew - yv * 0.07 * ew, mc + xv * sx * 0.10 * ew - yv * 0.01 * ew,
                                 mc + xv * sx * 0.07 * ew + yv * 0.05 * ew]), S["corner"] * .8, 0.04, sd)
    return out


def frame_from_eyes(eye_L, eye_R):
    """(xv, yv): the unit vector toward the subject's LEFT eye and the face's down vector"""
    xv = np.asarray(eye_L, np.float64) - np.asarray(eye_R, np.float64)
    xv = xv / (np.linalg.norm(xv) + 1e-9)
    yv = np.array([-xv[1], xv[0]])
    if yv[1] < 0:
        yv = -yv
    return xv, yv


def spec_for(fig):
    """the Spec for a Figure (cached on the person)"""
    P = fig.person
    sp = getattr(P, "face_spec", None)
    if sp is None:
        sp = spec_from_text(fig.text or "", P.age, P.sex, fig.seed, fig.framing)
        P.face_spec = sp
    return sp
