"""Seeded head proportions and independent overrides for named facial features.

Identity is specified before muscles move. None of the coefficients uses a
picture, an external mesh or statistics learned from a dataset.
"""

import re
import numpy as np
from .grammar import feature_phrases

# Values are deltas from neutral or multipliers of the named feature.
# Each change stays inside the range tested for stable sphere tracing.
TRAITS = (
    (
        r"(?:round|full) face|round faced",
        dict(face_w=1.078, face_len=0.93, jaw_w=1.01, weight=0.40, chin=-0.38),
    ),
    (r"(?:narrow|slender|long) face|long faced", dict(face_w=0.925, face_len=1.06, jaw_w=0.965)),
    (r"(?:wide|broad) face", dict(face_w=1.092)),
    (r"diamond shaped face", dict(face_w=0.97, cheek=1.28, cheek_width=0.065, jaw_w=0.92, chin_width=0.85)),
    (r"(?:oval|egg shaped) face", dict(face_w=0.98, face_len=1.035, jaw_w=0.95)),
    (r"heart shaped face", dict(face_w=1.02, jaw_w=0.895, chin_width=0.77, cheek=1.19)),
    (
        r"(?:square|strong|angular|broad) (?:jaw|jawline|face)|square jawed",
        dict(jaw_w=1.115, chin_width=1.23, angle=1.0),
    ),
    (
        r"(?:pointy|pointed|narrow|delicate) (?:jaw|chin|jawline)",
        dict(jaw_w=0.915, chin_width=0.72, angle=-0.55),
    ),
    (r"(?:broad|wide) chin", dict(chin_width=1.18, chin=0.28, jaw_w=1.029)),
    (r"long chin", dict(chin_length=0.022)),
    (r"short chin", dict(chin_length=-0.025)),
    (r"(?:large|prominent|big) ears?", dict(ear_size=1.151)),
    (r"(?:small|tiny|delicate) ears?", dict(ear_size=0.834)),
    (r"downturned eyes", dict(eye_tilt=-0.64)),
    (r"upturned eyes", dict(eye_tilt=0.75)),
    (r"(?:large|big|strong) nose", dict(nose_proj=1.14, nose_w=1.11, nose_hump=0.42)),
    (r"(?:strong|prominent|projecting) chin", dict(chin=0.84)),
    (r"(?:weak|receding|small) chin", dict(chin=-0.769, chin_width=0.861)),
    (r"(?:high|prominent|sharp|defined) cheekbones", dict(cheek=1.26, cheek_y=0.022)),
    (r"(?:large|big) eyes", dict(eye_size=1.10, eye_open=1.14)),
    (r"(?:small|narrow) eyes", dict(eye_size=0.92, eye_open=0.82)),
    (r"almond(?: shaped)? eyes", dict(eye_shape=-0.797, eye_tilt=0.52, eye_open=0.916)),
    (r"round eyes", dict(eye_shape=0.90, eye_tilt=-0.11, eye_open=1.13)),
    (r"hooded eyes|heavy (?:eyelids|lids)", dict(hood=0.95)),
    (r"monolids?|single (?:eyelids|lids)", dict(crease=0.10, hood=0.80)),
    (r"double eyelids?", dict(crease=1.1, hood=-0.24)),
    (r"(?:tired|sleepy) eyes", dict(bag=0.66, under_eye=0.66, hood=0.51)),
    (r"bags under (?:the |his |her |their )?eyes|under eye bags|eye bags", dict(bag=1.0)),
    (r"dark circles|dark under eyes", dict(under_eye=1.0)),
    (r"high brow ridge|prominent brow ridge", dict(brow=1.29)),
    (r"(?:rosy|red|pink|flushed) cheeks|(?:rosy|flushed) complexion", dict(blush=1.0)),
    (r"dewy (?:skin|complexion)|glossy skin|oily skin", dict(gloss=1.0)),
    (r"matte (?:skin|complexion)|dry skin", dict(gloss=-1.0)),
    (r"heavy freckles|many freckles|covered (?:with|in) freckles|heavily freckled", dict(freckles=4.6)),
    (r"(?:light|faint|subtle|a few) freckles|lightly freckled", dict(freckles=1.13)),
    (r"long (?:eyelashes|lashes)", dict(lash=1.43)),
    (r"short (?:eyelashes|lashes)", dict(lash=0.69)),
    (r"high (?:eyebrows|brows)", dict(brow_height=0.013)),
    (r"low (?:eyebrows|brows)", dict(brow_height=-0.009)),
    (r"arched (?:eyebrows?|brows?)", dict(brow_arch=1.47)),
    (r"straight (?:eyebrows|brows)", dict(brow_arch=0.39)),
    (r"wide set eyes", dict(eye_sep=1.11)),
    (r"close set eyes", dict(eye_sep=0.906)),
    (r"deep set eyes", dict(eye_depth=-0.012, brow=0.90)),
    (r"(?:heavy|bushy|thick) (?:eyebrows|brows)", dict(brow_thickness=1.45)),
    (r"(?:thin|fine) (?:eyebrows|brows)", dict(brow_thickness=0.68)),
    (r"(?:wide|broad) nose", dict(nose_w=1.29)),
    (r"(?:narrow|slender) nose", dict(nose_w=0.80)),
    (r"(?:small|button|short) nose", dict(nose_len=0.89, nose_proj=0.80, nose_tip=0.89, nose_turn=0.68)),
    (r"(?:bulbous|round|rounded) (?:nose|nose tip)", dict(nose_tip=1.209)),
    (r"flat nose|low (?:nose|nasal) bridge", dict(nose_hump=-1.1, nose_proj=0.759, nose_w=1.13)),
    (r"(?:straight|roman) nose", dict(nose_hump=0.16, nose_turn=-0.15, nose_proj=1.077)),
    (r"cleft chin|chin dimple|dimpled chin", dict(cleft=True)),
    (r"long nose", dict(nose_len=1.09)),
    (r"high forehead|receding hairline", dict(hairline=0.041)),
    (r"short forehead|low hairline", dict(hairline=-0.036)),
    (r"full cheeks|chubby cheeks", dict(cheek_pad=1.0)),
    (r"hollow cheeks|sunken cheeks", dict(cheek_pad=-1.0)),
    (r"short philtrum", dict(mouth_y=0.016)),
    (r"long philtrum", dict(mouth_y=-0.018)),
    (r"defined cupid'?s bow|bow shaped lips", dict(cupid=1.56)),
    (r"downturned (?:lips|mouth)", dict(rest_curve=-0.011)),
    (r"upturned (?:lips|mouth)", dict(rest_curve=0.011)),
    (
        r"(?:prominent|aquiline|hooked) nose",
        dict(nose_proj=1.20, nose_hump=1.0, nose_len=1.06, nose_turn=-0.56),
    ),
    (r"(?:upturned|snub|turned up) nose", dict(nose_turn=1.0)),
    (r"(?:downturned|drooping|turned down) nose", dict(nose_turn=-1.0)),
    (r"(?:full|thick|plump) lips", dict(lip_full=1.34)),
    (r"thin lips", dict(lip_full=0.68)),
    (r"(?:wide|broad) mouth", dict(mouth_w=1.15)),
    (r"(?:small|narrow) mouth", dict(mouth_w=0.85)),
)


def proportions(person, seed, text):
    # Broad and narrow faces also vary in chin breadth and depth. The bridge,
    # mouth and eye spacing still have their own independent variation.
    rng = np.random.default_rng(seed)
    wide, square, bridge, orbital = rng.uniform(-1.0, 1.0, 4)
    male = person.sex > 0.5
    age = float(np.clip((person.age - 28) / 54, 0, 1)) ** 0.88
    params = dict(
        age=age,
        weight=person.build - 0.5,
        face_w=0.986 + 0.071 * wide + 0.018 * male,
        face_len=0.966 - 0.038 * wide + 0.039 * male + rng.uniform(-0.020, 0.020),
        jaw_w=0.947 + 0.084 * square + 0.128 * male,
        angle=0.73 * square + 0.63 * male,
        cheek=rng.uniform(0.82, 1.20),
        cheek_y=rng.uniform(-0.014, 0.014),
        chin=rng.uniform(-0.54, 0.45) + 0.39 * male,
        chin_width=0.934 + 0.211 * square + 0.204 * male,
        brow=0.52 * orbital + 0.94 * male,
        brow_thickness=rng.uniform(0.72, 1.165) + 0.231 * male,
        eye_depth=-0.006 * orbital - 0.0045 * male,
        eye_size=rng.uniform(0.951, 1.093) - 0.017 * male,
        eye_sep=rng.uniform(0.942, 1.063),
        eye_open=rng.uniform(0.936, 1.104) - 0.099 * male,
        eye_tilt=rng.uniform(-0.52, 0.51),
        nose_len=0.967 + 0.094 * bridge + 0.048 * male,
        nose_w=rng.uniform(0.905, 1.135) + 0.16 * male,
        nose_proj=0.931 + 0.129 * bridge + 0.099 * male,
        nose_tip=rng.uniform(0.84, 1.11),
        nose_hump=0.58 * bridge + 0.22 * male,
        lip_full=rng.uniform(0.914, 1.257) - 0.157 * male,
        mouth_w=rng.uniform(0.958, 1.146) + 0.076 * male,
        mouth_y=rng.uniform(-0.012, 0.013) - 0.005 * bridge - 0.004 * male,
        freckles=2.2 if getattr(person, "freckles", False) else 0.45,
    )
    # Independent cartilage and soft tissue. Leave the original seed stream
    # alone so a new trait does not change the underlying bone structure.
    detail = np.random.default_rng(seed + 807)
    params["nose_turn"] = detail.uniform(-0.74, 0.84) - age * 0.19 - 0.105 * male
    params["eye_shape"] = detail.uniform(-0.82, 0.75)
    params["hood"] = detail.uniform(-0.66, 0.84)
    params["brow_arch"] = detail.uniform(0.52, 1.4) - 0.207 * male
    params["lip_balance"] = detail.uniform(-0.255, 0.181)
    params["cupid"] = detail.uniform(0.42, 1.23)
    # Keep the silhouette, brows and lip curvature independent of pose
    # and of each other. The corners retain a little of the resting shape
    # even when the mouth opens.
    params.update(
        hairline=detail.uniform(-0.021, 0.025),
        cheek_pad=detail.uniform(-0.43, 0.57) + 0.78 * (person.build - 0.50),
        brow_height=detail.uniform(-0.006, 0.012) - 0.0064 * male,
        brow_tail=detail.uniform(-0.010, 0.013),
        brow_peak=detail.uniform(1.04, 1.79),
        brow_spread=detail.uniform(-0.013, 0.011),
        crease=detail.uniform(0.63, 1.18),
        lash=detail.uniform(0.863, 1.124),
        rest_curve=detail.uniform(-0.008, 0.008),
        lip_tint=detail.uniform(-0.89, 0.91),
        pout=detail.uniform(0.67, 1.21),
    )
    anatomy = np.random.default_rng(seed + 9401)
    params.update(
        ear_size=anatomy.uniform(0.892, 1.044) + 0.037 * male,
        chin_length=anatomy.uniform(-0.019, 0.008) + 0.011 * male,
        ramus=-0.001 + 0.005 * male + 0.007 * square + anatomy.uniform(-0.006, 0.006),
        fold_depth=anatomy.uniform(0.72, 1.21),
        cheek_width=anatomy.uniform(-0.020, 0.019) - 0.014 * wide,
    )
    # The soft lower lid and the pigment beneath it vary independently.
    orbit = np.random.default_rng(seed + 1733)
    surface = np.random.default_rng(seed + 3458)
    params.update(
        blush=surface.uniform(-0.161, 0.136),
        gloss=surface.uniform(-0.24, 0.26),
        bag=orbit.uniform(0.043, 0.266) + 0.59 * age,
        under_eye=orbit.uniform(0.054, 0.347) + 0.346 * age,
        inner_fold=orbit.uniform(0.04, 0.86),
        lid_arc=orbit.uniform(-0.95, 1.0),
    )
    # Independent asymmetries in the bony midline and soft tissue.
    # Typical displacements are about a millimetre on a full-size face.
    asym = np.random.default_rng(seed + 851)
    params.update(
        axis_bend=asym.uniform(-0.0065, 0.0065),
        chin_shift=asym.uniform(-0.0075, 0.0075),
        side_balance=asym.uniform(-0.038, 0.038),
        socket_tilt=asym.uniform(-0.0027, 0.0027),
        mouth_bias=asym.uniform(-0.004, 0.004),
        brow_balance=asym.uniform(-0.0035, 0.0035),
    )
    norm = re.sub("[ -]+", " ", text.lower()) + " " + feature_phrases(text)[1]
    for pattern, changes in TRAITS:
        if re.search(r"\b(?:" + pattern + r")\b", norm):
            params.update(changes)
    if re.search(r"\b(?:symmetric(?:al)?|even) (?:face|features)\b", norm):
        params["symmetric"] = True
        for key in ("axis_bend", "chin_shift", "socket_tilt", "side_balance", "mouth_bias", "brow_balance"):
            params[key] = 0.0
    details = re.sub(r"\b(?:no|without)(?: a| any)? (?:dimples?|beauty mark|mole)\b", "", norm)
    params["dimples"] = bool(re.search(r"\b(?:dimples|dimpled cheeks?|cheek dimples?)\b", details))
    if re.search(r"\b(?:without|no)(?: any)? freckles\b", norm):
        params["freckles"] = 0.0
    mark = re.search(
        r"\b(?:beauty (?:mark|spot)|mole)\b(?: (?:on|below|under|by|beside|above|near)"
        r"(?: (?:the|her|his|their|my))?(?: (left|right))?(?: upper| lower)? (cheek|eye|lip|mouth))?",
        details,
    )
    if mark:
        # This is anatomical left/right, so the spot stays put through
        # a pose change. No artist-supplied image-space location is used.
        side = -1 if mark[1] == "right" else 1
        params["beauty_mark"] = (side, mark[2] or "cheek")
    # Age moves soft tissue on the seeded skeleton. Feature words still
    # choose the underlying proportions before these changes.
    params["nose_len"] += 0.043 * age
    params["nose_w"] *= 1 + 0.046 * age
    params["cheek_y"] -= 0.020 * age
    params["eye_tilt"] -= 0.39 * age
    params["brow_thickness"] *= 1 - 0.17 * age
    params["mouth_y"] -= 0.006 * age
    return params
