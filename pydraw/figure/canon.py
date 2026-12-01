"""figure.canon: per-style proportion canons WITH RANGES (wave 18, kit lane; rule C4 "style canon before geometry").

Every value is (lo, hi) in head units H = crown to chin (hair excluded), vertical positions measured DOWN from the
crown (0) to the chin (1), widths as fractions of H. A per-character seed picks a point inside each range
(resolve()), so two people of one style never share a face. Sources, abbreviated in the comments:
  RULES  docs/research18/copy_rules.md (A*, I*, P-R*, X*, C*)      H17  docs/research17/units/head2_structure.md (N*, S*, A*)
  HD     pydraw/anatomy/head.py _AGE_KEYS (Loomis / Reilly / Bridgman / Glocker tables, wave-17 research)
  HAIR   docs/research17/units/hair2.md (H2-*)
"my est." = an estimate widened around a single study, to be narrowed by critic10's DEV statistics; such values are
ranges on purpose (never one picture's number).

Age: canons are for adults. Children / babies apply the anatomical age DELTA from pydraw.anatomy.head (feature lines
drop, face narrows, neck shortens) on top of the style values, then clamp to the style range widened by 15 %.
"""
import numpy as np

# realistic anchor: Loomis / Reilly adult values from pydraw.anatomy.head._AGE_KEYS (age 25)
_REAL = dict(hairline=0.143, brow=0.429, eye=0.50, nose=0.714, mouth=0.81)

CANON = {
    # --------------------------------------------------------------------------------------- realistic (ink, paint)
    "real": {
        "hairline_y": (0.13, 0.16, "HD Loomis top sixth ~0.143-0.167 (H17 S6)"),
        "brow_y": (0.41, 0.44, "HD 0.429; female brows a little higher (H17 S7)"),
        "eye_y": (0.48, 0.52, "HD 0.50 (R1 eyes at half the head)"),
        "nose_y": (0.70, 0.73, "HD 0.714"),
        "mouth_y": (0.79, 0.83, "HD 0.81"),
        "eye_spacing": (0.25, 0.28, "HD Reilly fifths: centres 2/5 of face width ~0.25-0.27 H"),
        "eye_w": (0.11, 0.135, "HD eye width = face width / 5"),
        "eye_h": (0.035, 0.055, "my est.: an open adult eye ~1/3 of its width"),
        "face_w": (0.60, 0.66, "H17 S2 bizygomatic 0.63 H (ANSUR II)"),
        "jaw_w": (0.42, 0.56, "HD jaw_angle x (0.66..0.87 of half width by sex)"),
        "chin_w": (0.10, 0.18, "H17 S7 female v-shaped narrow, male square broad"),
        "neck_w": (0.43, 0.56, "H17 N4 neck diameter 0.49 H f / 0.56 H m"),
        "neck_len": (0.27, 0.36, "kit2: chin -> pit = 0.85 neck_len + 0.02 = 0.25-0.33 H (Loomis 8-head chart: the pit 1/4-1/3 H under the chin, my reading); was 0.30-0.42 = paint lane 15:02 'long necks'"),
        "neckline_depth": (0.00, 0.12, "kit2 my est.: crew neck at the pit (0-0.04 H) .. scoop ~0.12 H below it; replaces the seeded 0.08-0.24 (paint lane 15:02 'chest reads as a bib')"),
        "neckline_w": (1.15, 1.55, "kit2 my est.: neckline half width = neck half width x 1.15-1.55 (crew hugs the neck; boat/scoop wider)"),
        "trap_rise": (0.10, 0.14, "kit2: the trapezius meets the side of the neck 0.10-0.14 H above the pit (H17 N3/N7 'well above the pit'; was a fixed 0.09)"),
        "shoulder_w": (1.65, 1.90, "H17 N8 biacromial 1.71 f / 1.84 m"),
        "deltoid_w": (2.05, 2.30, "H17 N8 bideltoid 2.11 f / 2.25 m"),
        "waist_w": (1.15, 1.45, "my est. (ANSUR-scale waist breadth ~1.3 H); half-body only"),
        "nose_w": (0.13, 0.17, "my est.: nose width ~ eye width (Reilly)"),
        "mouth_w": (0.17, 0.22, "HD mouth corners ~0.82-0.86 eye_w each side"),
        "ear_h": (0.26, 0.30, "HD ear between brow and nose lines"),
        "head_in_frame": (0.52, 0.64, "my est. for painted/ink head-and-shoulders; critic10 head-in-frame stat refines"),
    },
    # --------------------------------------------------------------------------------------- ink: illustration ideal
    "ink": {
        "eye_spacing": (0.29, 0.32, "RULES illustration idealisation ~0.31 H (Gibson; wider than anatomical 0.27)"),
        "brow_y": (0.39, 0.43, "RULES brows higher"),
        "neck_len": (0.36, 0.48, "RULES neck longer"),
        "jaw_w": (0.40, 0.50, "RULES jaw narrower"),
        "line_accent": (0.0073, 0.0122, "RULES I2 accents/hair 3-5 px at H ~410"),
        "line_form": (0.0020, 0.0037, "RULES I2 form lines 0.8-1.5 px at H ~410"),
        "line_hatch": (0.0012, 0.0024, "RULES I2 hatching 0.5-1 px at H ~410"),
        "face_paper": (0.55, 0.65, "RULES O2 about 60% of the face is paper"),
        "neck_fade": (0.15, 0.25, "RULES O1 bottom of the neck fades over ~0.2 H"),
    },
    # --------------------------------------------------------------------------------------- painted
    "paint": {
        "edge_soft": (0.013, 0.035, "RULES P-R5 3-8 px at H ~230 (Sargent copy head height; paint lane 14:37)"),
        "head_cc_in_frame": (0.42, 0.52, "kit2: paint lane 14:37 asked CROWN-CHIN 0.42-0.52 of the frame (Sargent copy17 ~0.45); head_in_frame below counts the hair, which left paint heads at 0.36-0.43"),
        "head_in_frame": (0.42, 0.52, "paint lane 14:37: painted head-and-shoulders keeps shoulders + ground in (Sargent copy17 crown-chin ~0.45 of the frame; P-R8 needs the torso)"),
        "bands": (3, 4, "RULES P-R1 3-4 value bands"),
    },
    # --------------------------------------------------------------------------------------- anime / cel
    "anime": {
        "hairline_y": (0.30, 0.40, "my est.: hidden under bangs; RULES A6 spike gaps peak at 0.30-0.36 H"),
        "brow_y": (0.50, 0.56, "my est.: brows just above the eye opening, drawn over the bangs (A5)"),
        "eye_y": (0.585, 0.665, "RULES A1 0.66 = the child end; research16 faces.md anime 0.50-0.55 of the head incl. hair ~0.58-0.62 from the crown for adults (anime lane 14:34)"),
        "nose_y": (0.78, 0.82, "RULES A1 nose 0.80"),
        "mouth_y": (0.88, 0.92, "RULES A1 mouth 0.91"),
        "eye_spacing": (0.30, 0.36, "RULES A1 spacing 0.33"),
        "eye_w": (0.175, 0.24, "faces.md anime ~0.2 of head width (adult end), RULES A1 0.24 (child end)"),
        "eye_h": (0.09, 0.24, "derived: eye_w x eye_h_ratio (resolve() sets it)"),
        "eye_h_ratio": (0.55, 1.0, "RULES A1 0.24x0.24 child-like = 1.0; styles.md shounen eye_h .12 vs eye_w ~.2 = 0.55"),
        "face_w": (0.70, 0.82, "my calc from A1: outer eye corners at +-(0.33+0.24)/2 need half width >= 0.35"),
        "jaw_w": (0.42, 0.62, "anime lane 14:34: jaw half 0.21-0.31 H (child/teen at the low end)"),
        "chin_w": (0.07, 0.20, "anime lane 14:34: chin half 0.035-0.10 H"),
        "neck_w": (0.15, 0.21, "RULES A1 neck width 0.17"),
        "neck_len": (0.22, 0.34, "my est."),
        "shoulder_w": (1.10, 1.76, "anime lane 14:34: shoulder half 0.55-0.88 H; RULES A1 head:shoulders ~1.2:1"),
        "deltoid_w": (1.35, 1.65, "my est. from shoulder_w + arm"),
        "waist_w": (0.85, 1.10, "my est.: slim anime torso"),
        "nose_w": (0.02, 0.04, "RULES A1 nose a 0.03 H mark"),
        "mouth_w": (0.08, 0.12, "RULES A1 closed mouth width 0.10"),
        "bang_end_y": (0.40, 0.60, "RULES A1/A6 0.56-0.60 long-hair end; short male cuts ~0.40-0.45 (HAIR H2-25)"),
        "line": (0.0065, 0.0090, "RULES A5 outline 0.0076 H"),
        "line_inner": (0.65, 0.75, "RULES A5 interior lines 0.7x"),
        "far_eye": (0.55, 0.65, "RULES A4 far eye 0.6x width in three-quarter"),
        "shadow_shift": (0.04, 0.06, "RULES A2a far-contour band ~0.05 H"),
        "shadow_shift_jaw": (0.07, 0.09, "RULES A2a widening to ~0.08 H at the jaw"),
        "hair_rim": (0.015, 0.025, "RULES A2b 0.02 H rim under hair"),
        "bang_cast": (0.015, 0.025, "RULES A2c bang silhouette shifted ~0.02 H"),
        "skin_shadow_frac": (0.30, 0.40, "RULES A2 skin shadow fraction"),
        "highlight_y": (0.30, 0.36, "RULES A6 zigzag highlight ~0.33 H"),
        "head_in_frame": (0.62, 0.74, "my est.: anime busts frame like X9 (~70%)"),
    },
    # --------------------------------------------------------------------------------------- pixel
    "pixel": {
        "eye_y": (0.50, 0.56, "my calc: RULES X9 eye line ~60% down the head-with-hair = ~0.52 H below the crown"),
        "eye_spacing": (0.28, 0.34, "my est.: big eye glyphs (X8 near eye 41% of face width) need room"),
        "eye_w": (0.20, 0.28, "RULES X8 near eye 7 px of a 17 px face (0.41 face width ~0.26 H)"),
        "eye_h": (0.14, 0.22, "RULES X8 near eye 7x6"),
        "face_w": (0.62, 0.72, "my est.: H17 S2 0.63 widened for glyph room"),
        "neck_len": (0.20, 0.30, "RULES X9 shoulders start at the jaw line"),
        "shoulder_w": (1.40, 1.80, "my est. from H17 N8 compressed for the bust crop"),
        "head_in_frame": (0.66, 0.74, "RULES X9 head with hair ~70% of a portrait frame"),
        "colours": (7, 9, "RULES X1 7-9 colours for a 32-64 px portrait"),
        "near_black": (0.20, 0.30, "RULES X3 near-black 20-30% of the figure"),
        "hue_step": (8, 18, "RULES X2 +8..+18 deg toward yellow per lighter step"),
    },
}
# the realistic canon is the base of ink and paint (they override a few keys)
_BASE = {"ink": "real", "paint": "real", "anime": "real", "pixel": "real", "real": None}

# hair (HAIR H2-3: lift of the hair shell above the skull, H units)
HAIR_LIFT = {
    "short": (0.06, 0.12, "HAIR H2-3 short hair lots of volume on top"),
    "curly": (0.12, 0.20, "HAIR H2-3 / H2-23 curly up to 0.15+, volume rises with curl type"),
    "long": (0.04, 0.07, "HAIR H2-3 long hair sits closer"),
    "bob": (0.05, 0.09, "my est. between short and long"),
    "ponytail": (0.03, 0.06, "my est.: pulled back, tight to the skull"),
    "bun": (0.03, 0.06, "my est.: pulled back, tight to the skull"),
    "bald": (0.0, 0.005, ""),
    "buzz": (0.01, 0.025, "HAIR H2-25 fades tight to the scalp"),
}
HAIR_TEMPLE = (0.02, 0.04, "HAIR H2-3 temples 0.02-0.04")


def table(style):
    """the merged canon dict for a style: base 'real' values overridden by the style's own"""
    s = style if style in CANON else "real"
    out = dict(CANON["real"])
    if s != "real":
        out.update(CANON[s])
    return out


def rng_for(seed, *salt):
    import zlib
    return np.random.default_rng((int(seed) * 7919 + zlib.crc32(" ".join(map(str, salt)).encode())) % (2 ** 32))


def resolve(style, seed=0, sex=0.5, age=30.0, spread=1.0):
    """one character's canon: a value inside each range. sex (0 f .. 1 m) moves sexed keys toward the end the source
    names (jaw, neck, shoulders wider for men; female eyes a little larger, brows higher, H17 S7); the seed picks the
    rest. spread 0 = the range middle (a stable 'canon mean')."""
    T = table(style)
    r = rng_for(seed, "canon", style)
    sexed_up = {"jaw_w", "chin_w", "neck_w", "shoulder_w", "deltoid_w", "face_w", "nose_w", "mouth_w"}
    sexed_dn = {"eye_w", "eye_h", "brow_y", "eye_h_ratio"}
    out = {}
    for k, v in T.items():
        lo, hi = float(v[0]), float(v[1])
        u = 0.5 + (r.random() - 0.5) * spread
        if k in sexed_up:
            u = 0.35 * u + 0.65 * sex
        elif k in sexed_dn:
            u = 0.35 * u + 0.65 * (1 - sex)
        out[k] = lo + (hi - lo) * float(np.clip(u, 0, 1))
    if "eye_h_ratio" in out:            # anime: eye height as a ratio of its width (lane request 14:34)
        out["eye_h"] = out["eye_w"] * out["eye_h_ratio"]
    _age_adjust(out, style, age)
    return out


def _age_adjust(c, style, age):
    """children / babies: apply the anatomical age delta (pydraw.anatomy.head) to the style values"""
    from pydraw.anatomy.head import _age_row
    if age >= 18:
        if age > 50:      # elder: same construction (HD), the neck thins a touch
            c["neck_w"] *= 0.97
        return
    kid = _age_row(age)
    adult = _age_row(25.0)
    names = ["hairline_y", "brow_y", "eye_y", "nose_y", "mouth_y"]
    for i, k in enumerate(names):
        c[k] = float(np.clip(c[k] + (kid[i] - adult[i]), 0.05, 0.95))
    wf = kid[5] / adult[5]                                    # face width relative to H
    c["face_w"] *= 1.0 + 0.5 * (wf - 1)        # Loomis: a child's face seems quite wide (H17 A2)
    c["jaw_w"] *= kid[7]                                      # jaw scale
    c["chin_w"] *= kid[7]
    c["neck_w"] *= kid[8]
    c["neck_len"] *= kid[8] ** 1.6
    for k in ("shoulder_w", "deltoid_w"):
        c[k] *= 0.55 + 0.45 * float(np.clip((age - 1) / 17.0, 0, 1))   # a child's shoulders ~ 1.0-1.3 H (my est.)
    big = float(np.clip((14.0 - age) / 12.0, 0, 1))          # H17 A1/A4 baby schema: larger eyes, wide set
    c["eye_w"] *= 1.0 + 0.15 * big
    c["eye_h"] *= 1.0 + 0.20 * big
    c["eye_spacing"] *= 1.0 + 0.05 * big


def hair_lift(style_name, seed=0):
    lo, hi, _ = HAIR_LIFT.get(style_name, HAIR_LIFT["short"])
    r = rng_for(seed, "lift", style_name)
    return lo + (hi - lo) * float(r.random())


def cite(style, key):
    T = table(style)
    return T[key][2] if key in T else ""
