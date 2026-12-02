"""figure.value: the value plan and palette helpers decided BEFORE anything is drawn (C1, X1-X3, P-R1, A3).

  plan(style, person, seed) -> ValuePlan: bands (luminance targets 0..1), the material base colours (skin, hair,
      eyes, cloth, background, ink) and per-material shadow tones. Style lanes may override any field.
  skin_rgb(tone) / hair_rgb(name) / eye_rgb(name): base colours from a 0..1 skin tone and colour words
  shadow(rgb, material, style) -> designed shadow tone per material (A3 multipliers; P-R9 olive/brown, never pink)
  ramp(rgb, n, hue_step, value_step) -> n tones dark..light with hue shift toward yellow when lighter (X2)
  pixel_palette(materials, ...) -> 7-9 colour pixel palette with one cool near-black and one near-white shared by
      every ramp (X1), dict of named keys
  luma(rgb), with_luma(rgb, L): Rec.709 luminance and a hue-keeping rescale to a target luminance

Base colours are generic anchors (my est., spread across the human range / common colour words), NOT sampled from any
reference picture; the per-seed jitter keeps two people of the same words apart.
"""
import colorsys
import numpy as np
from .canon import rng_for

F32 = np.float32

# skin: anchors along the Fitzpatrick-like range, tone 0 (very light) .. 1 (very dark); my est., 0..1 RGB
_SKIN = [(0.00, (0.98, 0.86, 0.78)), (0.20, (0.95, 0.79, 0.66)), (0.40, (0.86, 0.66, 0.50)),
         (0.60, (0.72, 0.50, 0.35)), (0.80, (0.50, 0.33, 0.22)), (1.00, (0.32, 0.21, 0.15))]
SKIN_WORDS = {"pale": 0.0, "fair": 0.08, "light": 0.15, "white": 0.12, "freckled": 0.12, "olive": 0.42, "tan": 0.45,
              "tanned": 0.45, "asian": 0.28, "latina": 0.45, "latino": 0.45, "hispanic": 0.45, "brown": 0.65,
              "indian": 0.6, "south asian": 0.6, "dark": 0.85, "black": 0.88, "african": 0.88, "ebony": 0.95}
HAIR = {"black": (0.10, 0.09, 0.09), "dark": (0.18, 0.13, 0.10), "brown": (0.40, 0.26, 0.16),
        "brunette": (0.36, 0.23, 0.14), "chestnut": (0.48, 0.27, 0.15), "auburn": (0.58, 0.25, 0.13),
        "red": (0.70, 0.27, 0.12), "ginger": (0.80, 0.42, 0.18), "copper": (0.75, 0.40, 0.20),
        "blonde": (0.90, 0.76, 0.45), "blond": (0.90, 0.76, 0.45), "golden": (0.88, 0.70, 0.30),
        "platinum": (0.93, 0.90, 0.80), "grey": (0.66, 0.66, 0.66), "gray": (0.66, 0.66, 0.66),
        "silver": (0.80, 0.80, 0.82), "white": (0.92, 0.92, 0.90), "blue": (0.36, 0.55, 0.78),
        "pink": (0.95, 0.58, 0.70), "purple": (0.52, 0.36, 0.70), "green": (0.36, 0.64, 0.42),
        "teal": (0.26, 0.60, 0.62), "orange": (0.95, 0.55, 0.20)}
EYES = {"blue": (0.30, 0.52, 0.75), "green": (0.32, 0.58, 0.38), "brown": (0.36, 0.22, 0.12),
        "hazel": (0.50, 0.40, 0.20), "grey": (0.50, 0.55, 0.58), "gray": (0.50, 0.55, 0.58),
        "amber": (0.75, 0.50, 0.15), "dark": (0.18, 0.12, 0.08), "red": (0.70, 0.15, 0.15),
        "purple": (0.45, 0.30, 0.65), "violet": (0.45, 0.30, 0.65)}
CLOTH = {"red": (0.72, 0.16, 0.16), "blue": (0.20, 0.32, 0.62), "navy": (0.12, 0.16, 0.32),
         "green": (0.22, 0.48, 0.28), "yellow": (0.92, 0.78, 0.25), "white": (0.93, 0.93, 0.91),
         "black": (0.10, 0.10, 0.11), "grey": (0.50, 0.50, 0.52), "gray": (0.50, 0.50, 0.52),
         "brown": (0.42, 0.28, 0.18), "purple": (0.42, 0.24, 0.56), "pink": (0.90, 0.55, 0.65),
         "orange": (0.90, 0.48, 0.16), "beige": (0.82, 0.74, 0.60), "teal": (0.16, 0.50, 0.52)}

# A3 shadow multipliers per material (anime study; ranges because they came from one picture: widened, my est.)
SHADOW_MUL = {
    "skin": ((0.90, 0.75, 0.62), (0.94, 0.80, 0.68)),     # warmer, never purple (A3); P-R9 olive/brown
    "hair": ((0.62, 0.68, 0.70), (0.70, 0.75, 0.78)),     # same hue (A3)
    "cloth": ((0.80, 0.80, 0.82), (0.86, 0.86, 0.88)),    # white cloth -> neutral grey x0.83 (A3)
    "eye": ((0.55, 0.55, 0.60), (0.65, 0.65, 0.70)),
}
INK_WARM = (50 / 255, 45 / 255, 35 / 255)                 # A3 ink a warm near-black


def luma(rgb):
    c = np.asarray(rgb, F32)
    return float(0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2])


def with_luma(rgb, L):
    """rescale toward a target luminance keeping the hue (mix toward white when it would clip)"""
    c = np.clip(np.asarray(rgb, F32), 1e-4, 1)
    l0 = luma(c)
    if L <= l0:
        return c * (L / l0)
    k = c * (L / l0)
    if k.max() <= 1:
        return k
    t = (L - l0) / max(1e-4, 1 - l0)          # blend to white
    return np.clip(c + (1 - c) * t, 0, 1)


def _interp(anchors, t):
    t = float(np.clip(t, 0, 1))
    for (a, ca), (b, cb) in zip(anchors, anchors[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            return np.array(ca, F32) * (1 - u) + np.array(cb, F32) * u
    return np.array(anchors[-1][1], F32)


def skin_rgb(tone, seed=0):
    r = rng_for(seed, "skin")
    c = _interp(_SKIN, tone)
    return np.clip(c * (1 + r.normal(0, 0.02, 3)), 0, 1).astype(F32)


def hair_rgb(name, seed=0, age=30.0, skin=0.3):
    r = rng_for(seed, "hair")
    if not name:
        pool = ["black", "dark", "brown", "brown", "chestnut", "blonde", "auburn"]
        if skin > 0.55 or r.random() < 0.3:        # unprompted: darker skin -> mostly black / dark brown hair (my est.)
            pool = ["black", "black", "dark", "dark", "brown"]
        name = pool[int(r.integers(0, len(pool)))]
        if age >= 62:
            name = "grey" if r.random() < .6 else "white"
    c = np.array(HAIR.get(name, HAIR["brown"]), F32)
    jit = r.normal(0, 0.04, 3)
    if name in ("grey", "gray", "white", "silver", "platinum"):
        from . import face as _face
        if _face.active("fx_age"):     # wave 20: neutral hair keeps one jitter for all channels (white went mint green)
            jit = np.full(3, jit[0] * 0.5)
    return np.clip(c * (1 + jit), 0, 1).astype(F32), name


def eye_rgb(name, seed=0):
    r = rng_for(seed, "eyes")
    if not name:
        name = ["brown", "brown", "dark", "hazel", "blue", "green", "grey"][int(r.integers(0, 7))]
    return np.array(EYES.get(name, EYES["brown"]), F32), name


def cloth_rgb(name, seed=0):
    r = rng_for(seed, "cloth")
    if not name:
        name = ["white", "navy", "grey", "black", "red", "green", "blue", "beige", "brown"][int(r.integers(0, 9))]
    return np.array(CLOTH.get(name, CLOTH["grey"]), F32), name


def shadow(rgb, material="skin", seed=0, t=None):
    """the designed shadow tone of a material (A3): one multiplier per channel inside the material's range"""
    lo, hi = SHADOW_MUL.get(material, SHADOW_MUL["cloth"])
    u = rng_for(seed, "shadow", material).random() if t is None else t
    m = np.array(lo, F32) + (np.array(hi, F32) - np.array(lo, F32)) * u
    c = np.asarray(rgb, F32)
    if material == "cloth" and np.ptp(c) < 0.06 and luma(c) > 0.7:     # white cloth -> neutral grey (A3)
        return np.full(3, luma(c) * 0.83, F32)
    return np.clip(c * m, 0, 1)


def ramp(rgb, n=3, hue_step=12.0, value_step=0.16, sat_step=0.04):
    """n tones dark -> light around rgb (index n//2 = rgb). Lighter steps shift hue toward yellow (60 deg) by
    hue_step deg, darker steps toward red/purple (X2: +8..+18 deg per step); returns list of float32 RGB"""
    h, l, s = colorsys.rgb_to_hls(*[float(v) for v in np.clip(rgb, 0, 1)])
    out = []
    mid = n // 2
    for i in range(n):
        k = i - mid
        hd = h * 360.0
        # move toward 60 deg (yellow) when lighter, away (toward red / purple) when darker
        tgt = 60.0
        diff = ((tgt - hd + 180) % 360) - 180
        step = np.sign(diff) * min(abs(diff), abs(hue_step) * abs(k)) if k > 0 else -np.sign(diff) * abs(hue_step) * abs(k)
        hh = ((hd + step) % 360) / 360.0
        ll = float(np.clip(l + value_step * k, 0.03, 0.97))
        ss = float(np.clip(s + sat_step * (-abs(k) if k > 0 else abs(k)), 0, 1))
        out.append(np.array(colorsys.hls_to_rgb(hh, ll, ss), F32))
    return out


def near_black(rgb_hint=(0.2, 0.2, 0.3)):
    """the one cool near-black for every outline and deepest shadow (X1)"""
    return np.array([0.04, 0.045, 0.07], F32)


def pixel_palette(skin, hair, cloth, bg=None, seed=0, n_skin=3, n_hair=2, n_cloth=2, hue_step=None):
    """X1 palette: K (cool near-black, shared outline + deepest shadow), W (near-white, shared highlight), skin
    ramp, hair ramp, cloth ramp, optional background. Ramps share the ends: their darkest step is K and their
    lightest W where the material allows (hair highlight may borrow W). Returns dict name -> RGB float32."""
    r = rng_for(seed, "pxpal")
    hs = float(hue_step if hue_step is not None else r.uniform(8, 18))
    P = {"K": near_black(), "W": np.array([0.98, 0.97, 0.94], F32)}
    for name, base, n in (("skin", skin, n_skin), ("hair", hair, n_hair), ("cloth", cloth, n_cloth)):
        R = ramp(base, n, hs, 0.14)
        for i, c in enumerate(R):
            P["%s%d" % (name, i)] = c
    if bg is not None:
        P["bg"] = np.asarray(bg, F32)
    return P


class ValuePlan:
    """luminance bands + materials. bands: {'light','mid','shadow','dark'} targets 0..1; materials: name -> base RGB;
    shadows: name -> designed shadow tone"""

    def __init__(self, style, bands, materials, shadows, notes=()):
        self.style, self.bands, self.materials, self.shadows = style, bands, materials, shadows
        self.notes = list(notes)

    def __repr__(self):
        return "ValuePlan(%s, bands=%s, materials=%s)" % (self.style, {k: round(v, 2) for k, v in self.bands.items()},
                                                          sorted(self.materials))


def plan(style, person, seed=0, bg=None):
    """the picture-level value plan (C1). Face = a middle value (painted: one band below the lightest light, P-R1);
    darkest dark beside the face's shadow side (hair / background); reserve the lightest light."""
    skin = skin_rgb(person.skin, seed)
    hair, _ = hair_rgb(person.hair_color, seed, person.age, person.skin)
    eyes, _ = eye_rgb(getattr(person, "eye_color", None), seed)
    cloth, _ = cloth_rgb(getattr(person, "cloth_color", None), seed)
    if bg is None:
        r = rng_for(seed, "bg", style)
        # background: a value band away from the skin so the head separates (C1); hue from a muted wheel
        h = r.uniform(0, 1)
        ls = luma(skin)
        L = 0.25 + 0.1 * r.random() if ls > 0.45 else 0.62 + 0.15 * r.random()
        bg = with_luma(np.array(colorsys.hls_to_rgb(h, 0.5, 0.25 + 0.2 * r.random()), F32), L)
    bands = {"light": 0.92, "mid": 0.55, "shadow": 0.30, "dark": 0.07}
    notes = []
    if style == "paint":
        bands = {"light": 0.88, "mid": 0.60, "shadow": 0.33, "dark": 0.08}
        notes.append("P-R1 face one band below the lightest light")
    elif style == "pixel":
        notes.append("X3 near-black 20-30% of the figure; lit skin darker than the hair highlight")
    elif style == "ink":
        bands = {"light": 0.93, "mid": 0.70, "shadow": 0.40, "dark": 0.07}
        notes.append("O2 about 60% of the face is paper")
    elif style == "anime":
        notes.append("A2 skin shadow fraction 0.3-0.4, one shadow tone per material")
    mats = {"skin": skin, "hair": hair, "eyes": eyes, "cloth": cloth, "bg": np.asarray(bg, F32),
            "ink": np.array(INK_WARM, F32), "lips": np.clip(skin * np.array([0.95, 0.72, 0.70], F32), 0, 1)}
    shd = {"skin": shadow(skin, "skin", seed), "hair": shadow(hair, "hair", seed), "cloth": shadow(cloth, "cloth", seed),
           "eyes": shadow(eyes, "eye", seed), "bg": np.asarray(bg, F32) * 0.8}
    # kit2: the beard material (Person.beard_color; else the hair colour, greyer with age: a beard greys first)
    if getattr(person, "beard", None):
        bc = getattr(person, "beard_color", None)
        if bc:
            beard, _ = hair_rgb(bc, seed + 1, person.age, person.skin)
        else:
            beard = hair.copy()
            if person.age >= 50 and luma(hair) < 0.6:
                beard = np.clip(hair + (np.array(HAIR["grey"], F32) - hair) * min(1.0, (person.age - 45) / 30), 0, 1)
        mats["beard"] = beard
        shd["beard"] = shadow(beard, "hair", seed)
    return ValuePlan(style, bands, mats, shd, notes)
