"""Plan the picture before drawing it (wave 19, plan lane; docs/research19/SYNTHESIS.md rules A1-A6, C12-C13).

pydraw draws objects first and lights them afterwards; artists plan the whole picture's values first. This module holds
the picture-level plan and executes it on the finished id + colour buffers, before the palette snap (pixel), the style
filter (smooth) or the medium (G-buffer media). Every step works in CIELAB L* (0 black .. 100 white) and keeps each
pixel's hue: the plan owns value, the vocabulary owns local colour.

  key        (R1) one light key record per picture from the prompt's own time and weather words (key_record). With the
             knob on, the variation layer may no longer invent a sunset, dawn or night the prompt did not ask for
             (prepare() calls hold_time). Families and numbers: value_light_colour.md table 3.2.
  values     (R2) per region (sky, ground rows far/mid/near, backdrop features above the horizon, scenery objects by depth)
             the squinted median L* is moved into the key's plane band (Carlson: sky > flat ground > slants > uprights);
             far things toward the sky value (aerial perspective, copy_land L1/L4, nature 1/3).
  notan      (R3) squinted to two values (Otsu): gap >= 25 L* by day, 20 at night; extremes reserved (p5 <= 15,
             p95 >= 80 by day); a 42-58% split is tipped toward the key's dominant family (composition 2/4, copy_graphic P1/P3).
  break      (R4) the subject sits on a value break: the ground round it is pushed against it (light subject -> darker
             surround, dark subject -> lighter) until >= 60/255 luma along most of the outline (copy_room S2, copy_scene G3).
  winner     (R5) no squint-contrast spot outside the subject reaches 0.7 of the subject's; emitters yield unless they
             are the subject (composition 1, compute R1).
  chroma     (R6) C* > 45 is an accent: big masses capped at the key's chroma ceiling, the share outside the subject and
             the lights kept <= 12%; night is low value AND low chroma (value_light_colour 6, copy_room S8-S9).
  practical  (R12/R13) a room at night lit by a lamp / fire / candle: the room first goes to the dark band, then 4 flat
             rings at r0, r0 sqrt2, 2 r0, 2 sqrt2 r0 add the light back (inverse square: 1, 1/2, 1/4, 1/8) in the light's
             colour (value_light_colour L5/L6, copy_room S6/S7). atmos.night_room's blue multiply becomes low value + low
             chroma under this knob.
  claim      PYDRAW_CLAIM=1: Image.save(path) writes <path>.claim.json (schema v1 on the board, out/night/BOARD.md
             10:41 UTC 2026-12-02); PYDRAW_CLAIM=2 adds <path>.ids.png (8-bit id map at the output size).

Knobs (PYDRAW_EXP, all default OFF): pp_key, pp_values, pp_notan, pp_break, pp_winner, pp_chroma, pp_practical; pp=1 turns
every one on (an explicit pp_<name>=0 still wins). Numbers are ranges from several sources, cited at each table.
"""
import json
import math
import os
import re

import numpy as np

KNOBS = ("pp_key", "pp_values", "pp_notan", "pp_break", "pp_winner", "pp_chroma", "pp_practical")


def _exp():
    return dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name):
    E = _exp()
    if name in E:
        return E[name] != "0"
    return E.get("pp", "0") != "0"


def any_on():
    return any(on(k) for k in KNOBS)


def claim_level():
    try:
        return int(os.environ.get("PYDRAW_CLAIM", "0") or 0)
    except ValueError:
        return 0


# ------------------------------------------------------------------------------------------------ colour (numpy)
_M = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
_MI = np.linalg.inv(_M)
_WP = np.array([.95047, 1.0, 1.08883])


def rgb2lab(rgb):
    c = np.clip(np.asarray(rgb, np.float64) / 255.0, 0, 1)
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    xyz = (c @ _M.T) / _WP
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116.)
    L = 116 * f[..., 1] - 16
    return np.stack([L, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab2rgb(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16) / 116.
    f = np.stack([fy + a / 500., fy, fy - b / 200.], -1)
    xyz = np.where(f > .206893, f ** 3, (f - 16 / 116.) / 7.787) * _WP
    c = xyz @ _MI.T
    c = np.clip(c, 0, 1)
    c = np.where(c <= .0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - .055)
    return np.clip(c * 255.0, 0, 255)


def _blur(x, s):
    from scipy import ndimage
    return ndimage.gaussian_filter(x, s, mode="nearest")


def _otsu(x, nb=64):
    x = x[np.isfinite(x)].ravel()
    if x.size < 4 or x.max() - x.min() < 1e-6:
        return float(np.median(x)) if x.size else 50.0
    h, e = np.histogram(x, nb)
    c = (e[:-1] + e[1:]) / 2
    w0 = np.cumsum(h)
    w1 = w0[-1] - w0
    m0 = np.cumsum(h * c) / np.maximum(w0, 1)
    m1 = ((h * c).sum() - np.cumsum(h * c)) / np.maximum(w1, 1)
    v = w0 * w1 * (m0 - m1) ** 2
    return float(c[int(np.argmax(v))])


# ------------------------------------------------------------------------------------------------ R1 light key
# value_light_colour.md table 3.2 (Carlson's plane order, Gurney's key notes, Speed's compression); copy_land L1-L4 and
# copy_scene G4-G9 measured the same orders on the Bierstadt, ansimuz, Liljefors and Corot copies. L* bands are the
# light-family value of each plane at mid depth; "key" is the target median, "rng" the minimum p2..p98 span,
# "cmax" the chroma ceiling of big masses, "dark" whether the dark family should dominate the notan (V2 unequal measure).
FAMILIES = {
    "clear_day":    dict(key=(55, 70), rng=75, sky=(65, 85), ground=(55, 70), slant=(45, 60), upright=(25, 45), cmax=40, dark=False,
                         light=(255, 246, 230), shadow=(120, 140, 190)),
    "overcast":     dict(key=(50, 65), rng=55, sky=(75, 90), ground=(45, 60), slant=(38, 50), upright=(25, 40), cmax=45, dark=False,
                         light=(228, 232, 238), shadow=(130, 138, 150)),
    "golden":       dict(key=(45, 60), rng=70, sky=(60, 85), ground=(35, 55), slant=(45, 65), upright=(30, 60), cmax=50, dark=False,
                         light=(255, 200, 130), shadow=(110, 100, 170)),
    "sunset":       dict(key=(30, 50), rng=80, sky=(45, 90), ground=(22, 42), slant=(15, 30), upright=(8, 25), cmax=55, dark=True,
                         light=(255, 170, 100), shadow=(70, 50, 90)),
    "dawn":         dict(key=(45, 62), rng=65, sky=(60, 88), ground=(35, 55), slant=(35, 55), upright=(25, 45), cmax=35, dark=False,
                         light=(255, 214, 190), shadow=(120, 125, 175)),
    "dusk":         dict(key=(25, 40), rng=60, sky=(30, 65), ground=(10, 25), slant=(10, 25), upright=(8, 20), cmax=25, dark=True,
                         light=(255, 200, 140), shadow=(60, 60, 110)),
    "night_moon":   dict(key=(20, 35), rng=50, sky=(15, 40), ground=(10, 25), slant=(10, 22), upright=(6, 18), cmax=20, dark=True,
                         light=(200, 210, 220), shadow=(40, 50, 75)),
    "fog":          dict(key=(65, 80), rng=30, sky=(70, 85), ground=(55, 75), slant=(50, 70), upright=(20, 40), cmax=12, dark=False,
                         light=(225, 225, 220), shadow=(150, 152, 158)),
    "storm":        dict(key=(25, 45), rng=55, sky=(20, 45), ground=(15, 40), slant=(15, 35), upright=(10, 30), cmax=15, dark=True,
                         light=(190, 196, 206), shadow=(70, 80, 100)),
    "snow_day":     dict(key=(70, 85), rng=75, sky=(65, 85), ground=(85, 96), slant=(75, 90), upright=(15, 35), cmax=35, dark=False,
                         light=(255, 250, 240), shadow=(140, 160, 210)),
    "snow_night":   dict(key=(25, 45), rng=65, sky=(10, 35), ground=(40, 65), slant=(35, 55), upright=(5, 20), cmax=25, dark=True,
                         light=(200, 210, 230), shadow=(60, 75, 120)),
    "rain_day":     dict(key=(40, 55), rng=55, sky=(60, 75), ground=(35, 55), slant=(30, 45), upright=(20, 40), cmax=25, dark=False,
                         light=(200, 204, 210), shadow=(100, 110, 130)),
    "city_night_rain": dict(key=(15, 35), rng=75, sky=(15, 30), ground=(8, 25), slant=(8, 22), upright=(8, 20), cmax=30, dark=True,
                            light=(255, 200, 130), shadow=(40, 40, 70)),
    "interior_practical": dict(key=(15, 35), rng=80, sky=(10, 30), ground=(8, 50), slant=(8, 50), upright=(8, 50), cmax=40, dark=True,
                               light=(255, 186, 110), shadow=(60, 44, 36)),
    "interior_night": dict(key=(15, 30), rng=50, sky=(10, 30), ground=(8, 25), slant=(8, 25), upright=(8, 25), cmax=18, dark=True,
                           light=(190, 200, 220), shadow=(40, 42, 56)),
    "interior_window": dict(key=(45, 60), rng=70, sky=(85, 98), ground=(30, 50), slant=(30, 50), upright=(30, 50), cmax=35, dark=False,
                            light=(240, 242, 246), shadow=(150, 130, 110)),
    "interior_day": dict(key=(45, 62), rng=65, sky=(70, 90), ground=(35, 55), slant=(35, 55), upright=(30, 50), cmax=35, dark=False,
                         light=(250, 240, 225), shadow=(140, 125, 115)),
}
PRACTICALS = {"lamp": ("lamp", .11), "lantern": ("lamp", .10), "oil lamp": ("lamp", .10), "street lamp": ("lamp", .12),
              "streetlight": ("lamp", .12), "lamppost": ("lamp", .12), "candle": ("candle", .08), "torch": ("fire", .10),
              "campfire": ("fire", .15), "fire": ("fire", .15), "bonfire": ("fire", .15), "fireplace": ("fire", .15),
              "fire pit": ("fire", .15), "jack-o-lantern": ("candle", .08), "lightbulb": ("lamp", .10),
              "light bulb": ("lamp", .10)}
# r0 as a fraction of the picture width: value_light_colour L5 (1.5-3x a candle's height, 3-5x a lamp's, 4-8x a fire's)
# and copy_room S6 (the Hammershoi pool, r0 .08-.15 W), merged.
SKY_EMITTERS = {"sun": "sun", "moon": "moon", "full moon": "moon", "crescent moon": "moon", "half moon": "moon",
                "harvest moon": "moon", "blood moon": "moon"}
SCREENS = {"tv", "television", "monitor", "computer", "laptop", "screen"}
_TIME_WORDS = {"night", "nighttime", "midnight", "moonlit", "moonlight", "starry", "stars", "sunset", "sunrise", "dusk",
               "dawn", "twilight", "evening", "nightfall", "gloaming", "daybreak", "morning", "noon", "afternoon",
               "golden", "dark", "moon"}
_WEATHER_WORDS = {"fog", "foggy", "mist", "misty", "rain", "rainy", "raining", "storm", "stormy", "thunderstorm", "snow",
                  "snowy", "snowing", "overcast", "cloudy", "blizzard", "haze", "hazy", "drizzle", "wet"}


def _words(text):
    return set(re.findall(r"[a-z]+", (text or "").lower()))


def hold_time(scene, trace, parsed):
    """pp_key (R1, no unasked sunset or night): undo the variation layer's time-of-day / dawn pick when the prompt named
    none (value_light_colour rule 1: w16_0/2/11 got a sunset sky over noon-lit land). parsed = (time, weather) after
    parse(). Mood words are prompt words, so mood.apply may still set them afterwards."""
    if not on("pp_key"):
        return
    v = scene.get("vary") or {}
    t0, w0 = parsed
    if v.get("time") and scene.get("time") != t0:
        trace.append("picplan: key - the prompt named no time; varied %s undone -> %s" % (scene["time"], t0))
        scene["time"] = t0
        v["time"] = None
        scene.pop("_dawn", None)
    if scene.get("weather") != w0 and not (_words(scene.get("text")) & _WEATHER_WORDS):
        scene["weather"] = w0


def expose_key(scene):
    """pp_key: the key record on the scene before the layout (compose lane's thumbs.py reads sky_v / ground_v /
    thing_v, 0..1 values = the middle of each plane band)"""
    if not on("pp_key"):
        return
    try:
        k = key_record(scene)
    except Exception:
        return
    d = {kk: k[kk] for kk in ("family", "source", "key", "sky", "ground", "slant", "upright", "cmax", "dark", "light", "shadow")}
    d.update(sky_v=sum(k["sky"]) / 200.0, ground_v=sum(k["ground"]) / 200.0, thing_v=sum(k["upright"]) / 200.0)
    scene["_light_key"] = d


def key_record(scene):
    """R1: the light key record of this picture (a dict; FAMILIES row + family name + where it came from)"""
    from .scenes import INDOOR
    tw = _words(scene.get("text"))
    t = scene.get("time") or "day"
    w = scene.get("weather")
    place = scene.get("place")
    if place is None and scene.get("entities"):
        try:   # the still-life painter runs before the layout names the place: ask the layout's own rule
            from .layout import choose_place
            place = choose_place(scene, [])
        except Exception:
            place = None
    indoor = place in INDOOR
    concepts = {e.get("concept") for e in scene.get("entities", ())}
    prac = sorted(c for c in concepts if c in PRACTICALS)
    snowy = bool(tw & {"snow", "snowy", "snowing", "snowfall", "winter", "wintry", "blizzard", "snowcovered"}) or place == "snow"
    if indoor:
        if t == "night" or scene.get("_candle"):
            fam = "interior_practical" if (prac or scene.get("_candle")) else "interior_night"
        elif tw & {"window", "windowsill", "sunlit", "sunlight"} or "window" in concepts:
            fam = "interior_window"
        else:
            fam = "interior_day"
    elif t == "night":
        fam = "snow_night" if snowy else ("city_night_rain" if w == "rain" else "night_moon")
    elif t == "sunset":
        from .scenes import _dawn
        if _dawn(scene):
            fam = "dawn"
        elif tw & {"dusk", "twilight", "evening", "nightfall", "gloaming"}:
            fam = "dusk"
        elif tw & {"golden"}:
            fam = "golden"
        else:
            fam = "sunset"
    elif w == "fog":
        fam = "fog"
    elif w == "storm" or tw & {"storm", "stormy", "thunderstorm"}:
        fam = "storm"
    elif w == "rain":
        fam = "rain_day"
    elif snowy:
        fam = "snow_day"
    elif tw & {"cloudy", "overcast", "grey", "gray"}:
        fam = "overcast"
    else:
        fam = "clear_day"
    src = "prompt" if tw & (_TIME_WORDS | _WEATHER_WORDS) else ("mood" if (scene.get("mood") or {}).get("words") else "default")
    rec = dict(FAMILIES[fam])
    if snowy and fam in ("dawn", "golden", "sunset", "dusk"):
        # lit snow is the lightest ground there is and takes the light's colour (value_light_colour L11)
        rec["ground"], rec["slant"] = (70, 92), (60, 85)
    elif fam == "sunset" and place in ("desert", "beach"):
        # sand under a low sun mirrors the sky's glow (table 3.2: "except a sky-mirroring band (water, wet sand)")
        rec["ground"] = (30, 50)
    rec.update(family=fam, source=src, indoor=indoor, practicals=prac, time=t, weather=w)
    return rec


# ------------------------------------------------------------------------------------------------ the frame's facts
class Frame:
    """what the plan needs from any renderer: colours, ids, layer tags, horizon, instances, scene"""

    def __init__(self, rgb, ids, layer, y0, inst, scene, sun=None):
        self.rgb = np.asarray(rgb, np.float64)
        self.ids = np.asarray(ids, np.int64)
        H, W = self.ids.shape
        self.H, self.W = H, W
        self.layer = np.asarray(layer, np.int64) if layer is not None else None
        self.y0 = float(y0) if y0 is not None else None
        self.inst = inst or {}
        self.scene = scene
        self.sun = sun
        self.concept = {k: getattr(v, "concept", "?") for k, v in self.inst.items()}
        self._subject = None

    def subject(self):
        """(subject id set, main instance): craft._subject_ids, minus big supports (a tree it sleeps under)"""
        if self._subject is None:
            ids, main = set(), None
            try:
                from .craft import _subject_ids
                from .gbuf import _bound_to

                class _C:
                    pass
                c = _C()
                c.id_inst = self.inst
                S, main = _subject_ids(c)
                ids = {o for o in S if self.inst.get(o) is main or _bound_to(self.inst.get(o), main)}
            except Exception:
                pass
            present = set(int(v) for v in np.unique(self.ids) if v)
            self._subject = (ids & present, main)
        return self._subject

    def emitters(self):
        out = []
        for k, c in self.concept.items():
            if c in PRACTICALS:
                out.append((PRACTICALS[c][0], k, PRACTICALS[c][1]))
            elif c in SKY_EMITTERS:
                out.append((SKY_EMITTERS[c], k, 0))
            elif c in SCREENS:
                out.append(("screen", k, .08))
        return out

    def sky(self):
        if self.layer is not None:
            m = (self.ids == 0) & (self.layer == 1)
            if m.sum() > 10:
                return m
        if self.y0 is None:
            return np.zeros(self.ids.shape, bool)
        rows = np.arange(self.H)[:, None] < self.y0
        return (self.ids == 0) & rows


def _bbox(m):
    ys, xs = np.nonzero(m)
    if not len(ys):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _depth_of(it, H, y0):
    """0 near .. 1 far, from where the thing stands (gbuf._ground_depth: eps / (row - horizon))"""
    if it is None or y0 is None:
        return .5
    from .director import _root
    r = _root(it)
    gy = getattr(r, "ground_y", None) or getattr(r, "y", None)
    if getattr(it, "pose", None) == "flying" and getattr(it, "bound", None) is None:
        return .5
    if gy is None or gy <= y0:
        return 1.0
    eps = max(1.0, H * .02)
    return float(np.clip(eps / max(gy - y0, eps), 0, 1)) ** .5


def _layer_name(d):
    return "far" if d > .55 else ("mid" if d > .3 else "near")


# ------------------------------------------------------------------------------------------------ the plan passes
def apply(F, trace):
    """run every knob that is on over Frame F; returns the new rgb (float64 HxWx3)"""
    if not any_on():
        return F.rgb
    key = key_record(F.scene)
    F.key = key
    lab = rgb2lab(F.rgb)
    done = []
    if on("pp_practical"):
        if practical(F, lab, key):
            done.append("practical")
    if on("pp_values") and not key["indoor"]:
        n = values(F, lab, key)
        if n:
            done.append("values(%d regions)" % n)
    if on("pp_notan"):
        r = notan(F, lab, key)
        if r:
            done.append("notan(%s)" % r)
    if on("pp_break"):
        r = value_break(F, lab, key)
        if r:
            done.append("break(%s)" % r)
    if on("pp_winner"):
        r = winner(F, lab, key)
        if r:
            done.append("winner(%s)" % r)
    if on("pp_chroma"):
        r = chroma(F, lab, key)
        if r:
            done.append("chroma(%s)" % r)
    if done:
        trace.append("picplan: key %s (%s); %s" % (key["family"], key["source"], ", ".join(done)))
    else:
        trace.append("picplan: key %s (%s); nothing to change" % (key["family"], key["source"]))
    lab[..., 0] = np.clip(lab[..., 0], 0, 100)
    out = lab2rgb(lab)
    # only pixels the plan actually moved are re-encoded (round trips through Lab would shift the rest by a hair)
    moved = np.abs(lab - F._lab0).max(-1) > .25 if hasattr(F, "_lab0") else np.ones(F.ids.shape, bool)
    res = F.rgb.copy()
    res[moved] = out[moved]
    return res


def _move(lab, m, target, strength=.8, squeeze=1.0):
    if m.sum() < 8:
        return False
    L = lab[..., 0]
    med = float(np.median(L[m]))
    lo, hi = target
    tgt = min(max(med, lo), hi)
    if abs(tgt - med) < 1.5 and squeeze >= .999:
        return False
    new = med + (L[m] - med) * squeeze + (tgt - med) * strength
    L[m] = new
    return True


def values(F, lab, key):
    """R2: plane and depth bands. Sky, then the ground in three depth rows, backdrop features above the horizon (far:
    within ~10 L* of the sky, copy_land L1), then scenery objects by depth (uprights, pulled toward the sky value with
    distance). The subject and emitters are left to break / winner. Returns how many regions moved."""
    if F.y0 is None:
        return 0
    H, W = F.H, F.W
    I = F.ids
    n = 0
    sky = F.sky()
    if sky.sum() > 20:
        # the sun / moon disc and its glow (the lightest light, V7) keep their value when the sky band moves
        core = sky & (lab[..., 0] > 88)
        n += _move(lab, sky & ~core, key["sky"], .75)
    sky_L = float(np.median(lab[..., 0][sky])) if sky.sum() > 20 else float(np.mean(key["sky"]))
    rows = np.arange(H)[:, None] * np.ones((1, W))
    y0 = F.y0
    bg = I == 0
    if F.layer is not None:
        bg_ground = bg & ~sky & (F.layer != 7) & (rows > y0)
        bg_feat = bg & ~sky & (F.layer != 7) & (rows <= y0 + 1)
    else:
        bg_ground = bg & ~sky & (rows > y0)
        bg_feat = bg & ~sky & (rows <= y0 + 1)
    span = max(1.0, H - y0)
    g_lo, g_hi = key["ground"]
    # depth rows of the ground: far row toward the sky value (veil law, value_light_colour rule 8)
    for a, b, k in ((0, .2, .55), (.2, .55, .25), (.55, 1.01, 0.0)):
        m = bg_ground & (rows >= y0 + a * span) & (rows < y0 + b * span)
        lo, hi = g_lo + (sky_L - g_lo) * k * .6, g_hi + (sky_L - g_hi) * k * .6
        n += _move(lab, m, (min(lo, hi), max(lo, hi)), .7)
    # backdrop features above the horizon (mountains, tree lines, far hills): near the sky value, darker than it
    # (far layer within ~10-20 L* of the sky: copy_land L1/L4; nature 3)
    if bg_feat.sum() > 20 and key["family"] not in ("sunset", "dusk"):
        n += _move(lab, bg_feat, (sky_L - 22, sky_L - 6), .6)
    S, _main = F.subject()
    em = {k for _, k, _ in F.emitters()}
    for k, it in F.inst.items():
        if k in S or k in em:
            continue
        m = I == k
        if m.sum() < 12:
            continue
        d = _depth_of(it, H, y0)
        lo, hi = key["upright"]
        # aerial perspective: an upright at depth d is veiled toward the sky value (Koschmieder: L = L0 e^-bd + Lair (1-e^-bd))
        v = 1 - math.exp(-1.6 * d)
        lo, hi = lo + (sky_L - 8 - lo) * v, hi + (sky_L - 4 - hi) * v
        if (getattr(it, "info", None) or {}).get("animal") or getattr(it, "concept", "") == "person":
            lo, hi = lo - 5, hi + 15   # figures keep their local colour more than scenery does
        n += _move(lab, m, (min(lo, hi), max(lo, hi)), .55, squeeze=1 - .25 * v)
    F._sky_L = sky_L
    return n


def notan(F, lab, key):
    """R3: the squinted two-value read. Widen the gap between the families round the Otsu split, reserve the extremes,
    tip a 50/50 split toward the key's dominant family. Monotone per pixel, so shapes never swap families."""
    L = lab[..., 0]
    s = max(1.0, F.W / 80.0)   # squint (critic.py uses sigma 2 at 256 px)
    Ls = _blur(L, s)
    t = _otsu(Ls)
    dark = Ls < t
    share = float(dark.mean())
    if share < .02 or share > .98:
        return None
    ml, md = float(Ls[~dark].mean()), float(Ls[dark].mean())
    gap = ml - md
    night = key["dark"]
    need = 20.0 if night else 25.0
    if key["family"] == "fog":
        need = 12.0
    did = []
    if gap < need:
        k = min(1.8, need / max(gap, 4.0))
        # stretch round t; detail inside each family keeps its own spread (the offset, not the detail, is scaled)
        off = np.where(L >= t, 1.0, -1.0) * (k - 1) * gap / 2
        w = np.clip(np.abs(L - t) / 6.0, 0, 1)   # pixels right at the split move less: no new hard contour
        L += off * w
        did.append("gap %.0f->%.0f" % (gap, gap * k))
    # unequal measure: 42-58% dark -> tip the near-split band toward the dominant family (Dow via composition 4)
    if .42 <= share <= .58:
        band = np.abs(Ls - t) < 7
        L[band] += (-4.0 if night else 4.0)
        did.append("tip %.2f" % share)
    # reserve the extremes (copy_land L3, composition 2): darkest p5 <= 15, lightest p95 >= 80 by day
    # only the top / bottom 15% move (the accents), so a low-key design keeps its dark field and a high-key one its light
    p5, p15, p85, p95 = np.percentile(L, (5, 15, 85, 95))
    if p5 > 15 and key["family"] != "fog" and p15 > p5 + 1:
        lo = L < p15
        tgt5 = max(12.0, p5 - 12.0)   # at most 12 L* deeper: a bigger stretch blackened shadow shapes (desert, snowy valley)
        L[lo] = p15 - (p15 - L[lo]) * (p15 - tgt5) / max(1.0, p15 - p5)
        did.append("p5 %.0f" % p5)
    if not night and p95 < 80 and p95 > p85 + 1:
        hi = L > p85
        L[hi] = p85 + (L[hi] - p85) * (82.0 - p85) / max(1.0, p95 - p85)
        did.append("p95 %.0f" % p95)
    np.clip(L, 0, 100, out=L)
    return ", ".join(did) if did else None


def _ring(m, r):
    from scipy import ndimage
    return ndimage.binary_dilation(m, iterations=max(1, int(r))) & ~m


def value_break(F, lab, key):
    """R4: the subject's outline sits on a value break. Measure the squinted luma just inside vs just outside the
    outline; if fewer than 65% of the outline points differ by >= 60/255, the surround is pushed against the subject
    with a soft falloff (a light subject gets a darker ground round it, a dark one a lighter ground)."""
    from scipy import ndimage
    S, _ = F.subject()
    if not S:
        return None
    Sm = np.isin(F.ids, list(S))
    if Sm.sum() < 20:
        return None
    em = np.isin(F.ids, [k for _, k, _ in F.emitters() if k not in S])
    r = max(2, int(F.W * .015))
    L = lab[..., 0]
    Ls = _blur(L, max(1.0, F.W / 160.0))
    inner = Sm & ~ndimage.binary_erosion(Sm, iterations=r)
    outer = _ring(Sm, r) & ~em
    if inner.sum() < 8 or outer.sum() < 8:
        return None
    # pair each outer pixel with the subject's mean value nearby (box mean of the inner ring)
    k = 2 * r + 3
    num = ndimage.uniform_filter(np.where(inner, Ls, 0.), k)
    den = ndimage.uniform_filter(inner.astype(float), k)
    Lin = np.where(den > 1e-3, num / np.maximum(den, 1e-3), np.nan)
    dif = Ls - Lin   # outside minus inside, L* units
    ok = outer & np.isfinite(dif)
    # 60/255 luma ~ 24 L* in the mid tones (copy_room S2, copy_scene G3: difference >= 60 of 255 on 60-70% of the outline)
    need = 24.0
    frac = float((np.abs(dif[ok]) >= need).mean()) if ok.any() else 1.0
    if frac >= .65:
        return "ok %.2f" % frac
    s_mean = float(np.median(L[Sm]))
    o_mean = float(np.median(Ls[outer]))
    # direction: away from the subject's own value; at night / sunset a light subject on dark keeps a dark ground
    sign = -1.0 if s_mean >= o_mean else 1.0
    if abs(s_mean - o_mean) < 4:
        sign = -1.0 if s_mean > 45 else 1.0
    delta = np.clip(need - np.abs(dif[ok]), 0, None)
    amt = float(min(20.0, np.percentile(delta, 60)))
    if amt < 2:
        return "ok %.2f" % frac
    # region-level shift (pixel art bands a smooth halo into rings): every region the outline touches - each object,
    # and the backdrop split into sky / features above the horizon / ground below - moves as one flat value step,
    # weighted by its share of the outline ring. The ground takes about two thirds, the subject a third (its hue kept).
    reg = np.where(F.ids > 0, F.ids, 0).astype(np.int64)
    sky = F.sky()
    rows = np.arange(F.H)[:, None] * np.ones((1, F.W))
    y0 = F.y0 if F.y0 is not None else F.H
    bgm = F.ids == 0
    reg[bgm & sky] = -1
    reg[bgm & ~sky & (rows <= y0)] = -2
    reg[bgm & ~sky & (rows > y0)] = -3
    named_em = _named_ids(F) & {k for _, k, _ in F.emitters()}
    tot = float(outer.sum())
    for r_ in np.unique(reg[outer]):
        if r_ in S or r_ in named_em or (r_ > 0 and r_ in {k for _, k, _ in F.emitters()}):
            continue
        share = float((reg[outer] == r_).sum()) / tot
        if share < .05:
            continue
        w = min(1.0, share * 2.0) * (.4 if r_ == -1 else 1.0)
        L[reg == r_] += sign * amt * w
    # the subject itself is not moved: darkening a white horse dirtied it and dimmed the fire inside a fireplace (512 sheet)
    np.clip(L, 0, 100, out=L)
    return "%.2f %s%.0f" % (frac, "+" if sign > 0 else "-", amt)


def _named_ids(F):
    """ids of things the prompt named (entities), and of emitters whose word is in the prompt (an owl 'under the moon')"""
    tw = _words(F.scene.get("text"))
    out = set()
    for k, it in F.inst.items():
        c = getattr(it, "concept", "")
        if getattr(it, "ent", None) is not None or set(c.split()) & tw:
            out.add(k)
    return out


def winner(F, lab, key):
    """R5: one winner. Squint contrast (|L - local mean|) outside the subject is capped at 0.7 of the subject's own.
    Each competing shape (a connected over-cap spot, only its pixels on the competing side of the local mean) is moved
    toward the colour of its own surround, so it keeps its shape and hue family and loses contrast; emitters that are
    not the subject yield too (the sun, lit windows, glitter), unless the prompt names them."""
    from scipy import ndimage
    S, _ = F.subject()
    if not S:
        return None
    Sm = np.isin(F.ids, list(S))
    if Sm.sum() < 20:
        return None
    L = lab[..., 0]
    s1, s2 = max(1.0, F.W / 40.0), max(2.0, F.W / 10.0)
    Ls = _blur(L, s1)
    Lb = _blur(L, s2)
    C = np.abs(Ls - Lb)
    near = ndimage.binary_dilation(Sm, iterations=max(2, int(F.W * .03)))
    cs = float(np.percentile(C[near], 95))
    if cs < 4:
        return None
    cap = .7 * cs
    prot = near | np.isin(F.ids, list(_named_ids(F)))
    prot |= F.sky() & (L > 80)   # the sun / moon disc: a grey sun reads as a moon; it keeps its value (V7 lightest light)
    over = (~prot) & (C > cap)
    if over.mean() < .002:
        return "ok"
    lbl, n = ndimage.label(ndimage.binary_dilation(over, iterations=1))
    moved = 0
    for i in range(1, n + 1):
        comp = (lbl == i) & ~prot
        if comp.sum() < 4:
            continue
        sgn = 1.0 if Ls[comp].mean() >= Lb[comp].mean() else -1.0
        shape = comp & ((L - Lb) * sgn > 0)
        ring = ndimage.binary_dilation(comp, iterations=max(2, int(F.W * .02))) & ~comp & ~prot
        if shape.sum() < 2 or ring.sum() < 4:
            continue
        f = float(np.clip(cap / max(C[comp].max(), 1e-3), .55, 1.0))   # dimmed, never erased
        ref = np.median(lab[ring], 0)
        lab[shape] = ref + (lab[shape] - ref) * f
        moved += int(shape.sum())
    return "%d px in %d spots toward their surround (cap %.0f)" % (moved, n, cap)


def chroma(F, lab, key):
    """R6: saturation is an accent. Big masses outside the subject and the lights are capped at the key's ceiling;
    the sky at min(ceiling, 35) by day; the share of C* > 45 outside the subject is pulled under 12%."""
    a, b = lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    S, _ = F.subject()
    keep = np.isin(F.ids, list(S) + [k for _, k, _ in F.emitters()])
    cmax = float(key["cmax"])
    # big masses (backdrop, scenery the prompt did not name) get the key's ceiling; things the prompt named keep their
    # local colour up to C* 55 (objects keep their hue: SYNTHESIS A2), the subject and the lights are free
    named = [k for k, it in F.inst.items() if getattr(it, "ent", None) is not None]
    ceil = np.where(np.isin(F.ids, named), max(cmax, 55.0), cmax)
    sky = F.sky()
    ceil[sky] = min(cmax, 35.0 if not key["dark"] else cmax)
    if F.scene.get("flower_field") or not S:   # the prompt's subject is the field itself (a field of sunflowers)
        ceil[(F.ids == 0) & ~sky] = max(cmax, 60.0)
    if key["family"] in ("sunset", "dusk", "dawn", "golden"):
        keep = keep | sky   # a low-sun sky is the light source: its colour is the light's (R6 "on the subject or the light")
    k = np.where(keep, 1.0, np.where(C > ceil, (ceil + (C - ceil) * .45) / np.maximum(C, 1e-3), 1.0))
    share0 = float((C > 45).mean())
    big = ~keep & (ceil <= cmax)   # only the big masses the key caps (not named things, not a named field)
    out_share = float(((C * k) > 45)[big].sum()) / C.size
    if out_share > .12:
        k2 = np.where(big & (C * k > 45), 44.0 / np.maximum(C * k, 1e-3), 1.0)
        k = k * k2
    if np.all(k > .999):
        return None
    lab[..., 1] = a * k
    lab[..., 2] = b * k
    share1 = float((np.hypot(lab[..., 1], lab[..., 2]) > 45).mean())
    return "C45 %.2f->%.2f" % (share0, share1)


def practical(F, lab, key):
    """R12/R13: practical lights light the room. Indoors at night with a lamp / fire / candle: everything but the
    light goes to the dark band (warm dark, not blue: value_light_colour L6), then 4 flat rings at r0 * sqrt2^k add the
    lit colour back with intensities 1, 1/2, 1/4, 1/8 (L5), tinted by the light's colour (local x light, R13)."""
    if key["family"] != "interior_practical":
        return False
    em = [(kind, k, r0) for kind, k, r0 in F.emitters() if kind in ("lamp", "fire", "candle")]
    H, W = F.H, F.W
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    srcs = []
    for kind, k, r0 in em:
        bb = _bbox(F.ids == k)
        if bb is None:
            continue
        x0, y0_, x1, y1 = bb
        h = y1 - y0_
        cy = y0_ + h * (.35 if kind == "lamp" else .5)
        # r0 from the source's size (L5: 1.5-3x a candle's height, 3-5x a lamp shade's, 4-8x a fire's; the shade is about
        # a third of a lamp's drawn height) clamped to copy_room S6's .08-.3 W
        rr = {"candle": 2.2, "lamp": 1.3, "fire": 1.8}.get(kind, 1.3) * h
        srcs.append(((x0 + x1) / 2, cy, float(np.clip(rr, r0 * W, .3 * W)), kind, k))
    if not srcs:
        cand = getattr(F, "candle_xy", None)   # atmos.candle_room drew its own candle (no id)
        if cand is None:
            return False
        srcs.append((cand[0], cand[1], .12 * W, "candle", None))
    L = lab[..., 0]
    emm = np.isin(F.ids, [s[4] for s in srcs if s[4] is not None])
    core = emm
    I = np.zeros((H, W))
    for cx, cy, r0, kind, k in srcs:
        d = np.hypot(xx - cx, (yy - cy) * 1.15)
        # inverse square with the source's own size as the softening radius: 1 inside r0, 1/2 at r0 sqrt2, 1/4 at 2 r0
        # (L5); the palette snap / medium quantises it into flat rings
        I = np.maximum(I, np.minimum(1.0, (r0 / np.maximum(d, 1e-3)) ** 2))
    # dark band first (interior lamp at night: walls by falloff 8-50, key 15-35: table 3.2)
    dark_L = 8.0 + .15 * L
    lit_L = L
    newL = dark_L + (lit_L - dark_L) * I
    lc = rgb2lab(np.array(key["light"], float)[None, None, :])[0, 0]
    tint = .35 * I   # local x light: lit surfaces take the light's hue
    na = lab[..., 1] * (.55 + .45 * I) + lc[1] * tint
    nb = lab[..., 2] * (.55 + .45 * I) + lc[2] * tint
    # warm dark in the shadow family (umber, not blue)
    nb = np.where(I < .1, np.maximum(nb, 2.0), nb)
    L[~core] = newL[~core]
    lab[..., 1] = np.where(core, lab[..., 1], na)
    lab[..., 2] = np.where(core, lab[..., 2], nb)
    return True


# ------------------------------------------------------------------------------------------------ entry points
def run_canvas(cv, scene, trace):
    """pixel / smooth path: plan cv.px in place (cv.ids, cv.layer, cv.id_inst, cv.y0 from compose)"""
    if not any_on():
        return
    try:
        F = Frame(cv.px, cv.ids, getattr(cv, "layer", None), getattr(cv, "y0", None), getattr(cv, "id_inst", None),
                  scene, getattr(cv, "sun", None))
        F.candle_xy = getattr(cv, "pp_candle", None)
        F._lab0 = rgb2lab(F.rgb)
        out = apply(F, trace)
        cv.px = out.tolist()
        cv.pp_key = F.key
    except Exception as ex:   # a planning pass must never take the picture down
        trace.append("picplan: failed (%s)" % str(ex)[:100])


def run_gbuf(G, trace):
    """G-buffer media: plan G.rgb before the medium paints (and before plan.py's wave-16 hook)"""
    if not any_on():
        return G
    try:
        inst = {k: o.get("inst") for k, o in (G.objects or {}).items()}
        F = Frame(G.rgb, G.obj, G.layer, G.horizon, inst, G.scene)
        F._lab0 = rgb2lab(F.rgb)
        out = apply(F, trace)
        G.rgb = np.clip(out, 0, 255).astype(np.float32)
        G.value = (G.rgb @ np.array([.3, .59, .11], np.float32)) / 255.0
    except Exception as ex:
        trace.append("picplan: failed (%s)" % str(ex)[:100])
    return G


# ------------------------------------------------------------------------------------------------ claim file
def claim(scene, renderer, ids=None, inst=None, y0=None, sun=None, size=None, seed=None, text=None, key=None):
    """the claim record (schema v1, board 10:41 UTC 2026-12-02). ids/inst may be None (still life, figures)."""
    rec = {"v": 1, "prompt": text if text is not None else scene.get("text"), "seed": seed, "size": size,
           "renderer": renderer, "place": scene.get("place"), "time": scene.get("time"), "weather": scene.get("weather")}
    k = key or key_record(scene)
    rec["light_key"] = {"family": k["family"], "source": k["source"], "key": list(k["key"]), "range": k["rng"],
                        "light_rgb": list(k["light"]), "shadow_rgb": list(k["shadow"]), "chroma_max": k["cmax"],
                        "planes": {p: list(k[p]) for p in ("sky", "ground", "slant", "upright")}, "sun": None}
    rec["grid"], rec["horizon"], rec["subject"], rec["objects"], rec["emitters"] = None, None, None, [], []
    if ids is None:
        return rec
    I = np.asarray(ids, np.int64)
    H, W = I.shape
    rec["grid"] = [H, W]
    rec["horizon"] = round(float(y0) / H, 4) if y0 is not None else None
    if sun is not None and scene.get("time") in ("day", "sunset") and scene.get("place") not in _indoor():
        rec["light_key"]["sun"] = [round(float(sun[0]) / W, 4), round(float(sun[1]) / H, 4)]
    F = Frame(np.zeros((H, W, 3)), I, None, y0, inst or {}, scene, sun)
    S, main = F.subject()
    em = {k: kind for kind, k, _ in F.emitters()}
    n = I.size

    def nb(bb):
        return [round(bb[0] / W, 4), round(bb[1] / H, 4), round(bb[2] / W, 4), round(bb[3] / H, 4)]
    seen = {}
    for k in sorted(int(v) for v in np.unique(I) if v):
        it = (inst or {}).get(k)
        m = I == k
        bb = _bbox(m)
        c = getattr(it, "concept", "?")
        d = _depth_of(it, H, y0)
        role = "subject" if k in S else ("emitter" if k in em else (
            "prop" if it is not None and getattr(it, "ent", None) is not None else "scenery"))
        seen[c] = seen.get(c, -1) + 1
        rec["objects"].append({"id": k, "concept": c, "word": getattr(it, "word", c) if it is not None else c,
                               "role": role, "layer": _layer_name(d), "depth": round(d, 3), "bbox": nb(bb),
                               "share": round(float(m.sum()) / n, 5), "pose": getattr(it, "pose", None),
                               "count_index": seen[c]})
        if k in em:
            rec["emitters"].append({"kind": em[k], "id": k, "xy": [round((bb[0] + bb[2]) / 2 / W, 4),
                                                                  round((bb[1] + bb[3]) / 2 / H, 4)]})
    # wave 20 (critic13 15:22): figure landmarks of 2D-first people / animals / birds (body2d_claim, c2d), json-safe
    figs, seen_i = [], set()
    for it in (inst or {}).values():
        if it is None or id(it) in seen_i:
            continue
        seen_i.add(id(it))
        for d in (getattr(it, "c2d", None), getattr(it, "body2d_claim", None)):
            if isinstance(d, dict):
                try:
                    figs.append(json.loads(json.dumps(d, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))))
                except Exception:
                    pass
    if figs:
        rec["figures"] = figs
    if S:
        Sm = np.isin(I, list(S))
        bb = _bbox(Sm)
        if bb is not None:
            rec["subject"] = {"ids": sorted(int(s) for s in S), "bbox": nb(bb), "share": round(float(Sm.sum()) / n, 5),
                              "concept": getattr(main, "concept", None)}
    return rec


def _indoor():
    from .scenes import INDOOR
    return INDOOR


def write_claim(img, path):
    """called by Image.save when PYDRAW_CLAIM >= 1"""
    rec = getattr(img, "claim", None)
    if rec is None:
        rec = {"v": 1, "prompt": (img.scene or {}).get("text"), "renderer": "unknown", "objects": [], "emitters": []}
    rec = dict(rec)
    ids = rec.pop("_ids", None)
    with open(str(path) + ".claim.json", "w") as f:
        json.dump(rec, f, indent=1)
    if claim_level() >= 2 and ids is not None:
        I = np.asarray(ids, np.int64)
        H = img.height
        rep = max(1, H // I.shape[0])
        I = np.repeat(np.repeat(I, rep, 0), rep, 1)[:H, :img.width]
        from .canvas import png_bytes
        G = np.clip(I, 0, 255).astype(int)
        with open(str(path) + ".ids.png", "wb") as f:
            f.write(png_bytes([[(int(v), int(v), int(v)) for v in row] for row in G], G.shape[1], G.shape[0]))
