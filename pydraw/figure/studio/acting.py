"""Adapt the figure expression grammar to a y-up bust in head-height units."""

import re
import numpy as np

from .. import face


def expression(text, person, seed):
    # Standalone Person instances may be posed without a prompt.
    if getattr(person, "face_spec", None) is not None:
        return person.face_spec
    # Explicitly showing the gap requires an open smile.
    text = re.sub(r"\bgap[ -]toothed smile\b", "toothy smile", text, flags=re.I)
    return face.spec_from_text(text or person.expression, person.age, person.sex, seed)


def pose_controls(text, pose, spec):
    """Point the head, then aim the eyes relative to it.

    Figure uses positive pitch for chin up and positive roll clockwise.
    The model uses right-handed rotations about its local axes.
    """
    yaw = pose.yaw
    # An explicit chin direction holds the pose even through expressions.
    held = re.search(r"\b(?:chin (?:tilted|up|down|level|raised|lowered|\d+)|level chin)\b", text, re.I)
    pitch = -pose.pitch if held else -pose.pitch - 0.65 * spec.p["head_pitch"]
    roll = -pose.roll
    gx, gy = spec.gaze
    # "Green eyes, left brow raised" does not direct the eyes to the
    # left. The general grammar tokenizes away the clause separator.
    cues = re.sub(r"\beyes\s*[,;]\s*", "eyes with ", text, flags=re.I)
    cues = re.sub(
        r"\beyes (?=(?:left|right|raised)[ -](?:eye|brow|cheek|profile|facing|hand))",
        "eyes with ",
        cues,
        flags=re.I,
    )
    cues = re.sub(
        r"\b(?:gaze|staring|glance|looking) (?:is )?(?=(?:to(?:wards?)? |the )?(?:left|right|up|down))",
        "looking ",
        cues,
        flags=re.I,
    )
    cues = re.sub(
        r"\b(looking|glancing|gazing|eyes) (?:to |towards? )?(?:her|his|their) (left|right)\b",
        r"\1 \2",
        cues,
        flags=re.I,
    )
    if cues != text:
        gx, gy = face.parse_gaze(cues)
    diagonal = re.search(
        r"\b(?:looking|glancing|gazing|eyes) (up|down)(?: and)?(?: to)?(?: the)? (left|right)\b", cues, re.I
    )
    if diagonal:
        gx = -0.47 if diagonal[2].lower() == "left" else 0.47
        gy = -0.41 if diagonal[1].lower() == "up" else 0.40
    follows_head = abs(yaw) > 43
    camera = re.search(r"\b(?:at|towards?) (?:the )?(camera|viewer|lens|us)\b|\beye contact\b", text, re.I)
    if camera:
        # The parabolic corneal cap is flatter than a complete eyeball.
        # Calibrate for the projected pupil within the visible lid opening.
        gain = 0.543
    elif follows_head:
        gain = 0.0
    else:
        gain = 0.272
    # A deliberate sideways glance can differ from a head turn. Limit
    # rotation to keep the pupil visible in a three-quarter portrait.
    horizontal = np.clip(-gain * yaw + 37 * gx, -23.5, 23.5)
    vertical = np.clip(0.62 * pitch - 41 * gy, -19, 19)
    if re.search(
        r"\b(?:looking|glancing|gazing|staring) (?:down )?at (?:his |her |their |the )?(?:raised )?(?:palm|hand|fingers|fingertips)\b",
        text,
        re.I,
    ):
        # The raised hand is to camera left and just below eye level.
        horizontal = np.clip(-21 - 0.43 * yaw, -22, 8)
        vertical = np.clip(0.53 * pitch - 4.2, -17, 10)
    a, b = np.radians([horizontal, vertical])
    gaze = np.tan(a), np.tan(b)
    return dict(yaw=yaw, pitch=pitch, roll=roll, gaze=gaze)


def wink_side(text, yaw):
    """Choose the nearer eye unless the sitter's left or right is specified."""
    if not re.search(r"\bwink(?:s|ed|ing)?\b", text, re.I):
        return 0.0
    eye = re.search(r"\b(left|right)[ -]eye\b", text, re.I)
    if eye:
        return 1.0 if eye[1].lower() == "left" else -1.0
    return -1.0 if yaw > 0 else 1.0


def accents(action, text, seed):
    """The side of a gesture belongs to the sitter, like the side of a wink."""
    default = 1.0 if seed % 2 else -1.0
    t = text.lower()
    if re.search(r"\b(?:crooked|uneven|lopsided|asymmetric(?:al)?|half)[ -](?:smile|grin)\b", t):
        action.crooked = default
        action.mouth_tilt += 0.012 * default
    action.tooth_gap = bool(
        re.search(
            r"\b(?:gap[ -]toothed|gapped teeth|(?:gap|space) between (?:the |her |his |their )?(?:two )?(?:front )?teeth)\b",
            t,
        )
    )
    if re.search(
        r"\b(?:no|without) (?:a )?(?:tooth gap|gap between|gap in (?:the |her |his |their )?teeth)\b", t
    ):
        action.tooth_gap = False
    # Local stage directions can override one part of an expression.
    # Keep the rest of the muscles from the underlying emotion.
    if re.search(
        r"\b(?:half[ -](?:shut|closed|open) eyes|eyes half[ -](?:shut|closed|open)|sleepy eyes)\b", t
    ):
        action.closure = 0.45
    elif re.search(
        r"\b(?:(?:closed|shut) eyes|eyes (?:gently |tightly )?(?:closed|shut)|sleeping|asleep|blinking)\b", t
    ):
        action.closure = 1.0
        action.wink = 0.0
    elif re.search(r"\b(?:wide[ -]eyed|wide[ -]open eyes|eyes (?:wide(?![ -]set)(?: open)?|open wide))\b", t):
        action.closure = 0.0
        action.upper = max(0.010, action.upper)
        action.lower = min(-0.002, action.lower)
        action.outer += 0.003
        action.inner += 0.005
    elif re.search(r"\b(?:intense|unblinking|steady|piercing|fixed) (?:gaze|stare|look)\b", t):
        action.closure = 0.0
        action.upper = max(0.0049, action.upper)
        action.lower = min(-0.0008, action.lower)
        action.squeeze += 0.002
    elif re.search(r"\b(?:open eyes|eyes open)\b", t):
        action.closure = 0.0
        action.upper = max(0.0, action.upper)
        action.lower = min(0.004, action.lower)
    elif re.search(r"\b(?:squint|squints|squinting|squinted|narrowed eyes)\b", t):
        action.closure = max(0.36, action.closure)
        action.lower = max(0.007, action.lower)
        action.inner -= 0.004
    if re.search(
        r"\b(?:(?:closed|shut)[ -](?:mouth(?:ed)?|lips)|(?:lips|mouth) (?:firmly )?(?:closed|shut)|"
        r"lips (?:pressed )?together|no (?:visible )?teeth|teeth (?:hidden|not (?:visible|showing))|"
        r"(?:without|not|never) (?:showing |baring )?(?:any |her |his |their )?(?:front )?teeth)\b",
        t,
    ):
        action.opening, action.teeth = 0.0, "none"
    elif parted := re.search(
        r"\b(?:(?:slightly )?parted lips|lips (?:slightly )?(?:open|parted)|mouth (?:slightly open|ajar)|slightly open mouth)\b",
        t,
    ):
        action.opening = 0.0081 if "slightly" in parted[0] else 0.0127
        action.teeth = "upper"
    elif re.search(
        r"\b(?:teeth (?:visible|showing)|(?:with|showing|baring) (?:(?:her|his|their|white|front) ){0,2}teeth|toothy)\b",
        t,
    ):
        action.teeth = "upper"
        action.opening = max(0.029, action.opening)
        action.shape = "wedge"
    elif opened := re.search(r"\b(?:(?:wide )?open[ -]mouth(?:ed)?|mouth (?:wide )?open)\b", t):
        action.opening = max(0.071 if "wide open" in opened[0] else 0.041, action.opening)
        if action.shape == "line":
            action.teeth = "upper"
    brow = re.search(
        r"\b(?:raised?|raising|lifted?) (?:one |a |her |his |their )?(?:(left|right) )?(?:eye)?brow\b"
        r"|\b(?:(left|right|one) )?(?:eye)?brow (?:raised|lifted)\b",
        t,
    )
    if re.search(r"\b(?:(?:lifted|raised) (?:eye)?brows|(?:eye)?brows (?:up|lifted|raised))\b", t):
        action.inner = max(action.inner, 0.015)
        action.outer = max(action.outer, 0.012)
    if brow:
        action.raised_brow = {"left": 1.0, "right": -1.0}.get(brow[1] or brow[2], default)


class Muscles:
    """Precompute offsets once per head. The 2D expression unit is one eye width."""

    def __init__(self, spec, identity, seed):
        p = spec.p if spec else face.params("neutral", 1)
        self.emotion = spec.emotion if spec else "neutral"
        self.level = spec.level if spec else 1
        self.marks = p["marks"]
        width = 0.118 * identity["eye_size"]
        lid = face.lid_offsets(p)
        self.upper = -width * 0.56 * lid["up"]
        self.lower = -width * 0.525 * lid["lo"]
        if spec is None:
            self.lower += 0.007 * max(0.0, identity["smile"])
        self.closure = lid["closure"]
        # Signed by the head's local horizontal axis. A full blink
        # takes precedence over the independent lid control.
        self.wink = self.crooked = self.raised_brow = 0.0
        brow = face.brow_offsets(p)
        self.inner = -width * brow["din"]
        self.outer = -width * brow["dout"]
        self.squeeze = width * brow["squeeze"]
        self.arch = brow["arch"]
        # Small stable differences between the two sides of the same person.
        rand = np.random.default_rng(seed + 211)
        self.brow_tilt = rand.uniform(-0.004, 0.004) + identity["brow_balance"]
        self.lid_tilt = rand.uniform(-0.0022, 0.0022)
        self.mouth_tilt = rand.uniform(-0.0028, 0.0028) + identity["mouth_bias"]
        if identity.get("symmetric"):
            self.brow_tilt = self.lid_tilt = self.mouth_tilt = 0.0
        self.corner = identity["smile"] * 0.026 if spec is None else -width * 1.38 * p["corner"]
        if p["corner_side"]:
            left, right = p["corner_side"]
            self.corner = -width * (left + right)
            self.mouth_tilt += width * (left - right)
        self.corner += identity["rest_curve"] * (0.42 if p["open"] else 1.0)
        self.corner -= 0.009 * identity["age"]
        self.press = p["press"]
        self.snarl = p["snarl"]
        self.shape = p["shape"]
        self.teeth = p["teeth"]
        self.opening = width * p["open"] if p["open"] >= 0.04 else 0.0
        self.lip_scale = identity["lip_full"] * (1 - 0.21 * identity["age"]) * (1 - 0.47 * self.press)
        self.cupid = identity["cupid"]
        self.upper_lip = self.lip_scale * (1 + identity["lip_balance"])
        self.lower_lip = self.lip_scale * (1 - 0.66 * identity["lip_balance"])
        self.mouth_y = identity["mouth_y"]
        # These belong to the person, not the expression. Change the
        # spacing of the crowns slightly without changing the jaw hinge.
        symmetric = identity.get("symmetric", False)
        self.tooth_gap = False
        self.tooth_width = rand.uniform(0.945, 1.062)
        self.dental_midline = 0.0 if symmetric else rand.uniform(-0.0041, 0.0041)
        self.dental_phase = rand.uniform(-np.pi, np.pi)
        self.dental_bias = 0.0 if symmetric else rand.uniform(-1.0, 1.0)
        self.enamel_value = rand.uniform(0.951, 1.069) - 0.134 * identity["age"]
        self.half_width = 0.110 * identity["mouth_w"]
        if self.shape == "oval":
            self.half_width *= 0.79

    @property
    def upper_lift(self):
        """Central lip elevation. A smile can only raise the lip so far."""
        if self.shape == "wedge":
            return min(0.027, 0.695 * self.opening)
        if self.shape == "oval":
            return 0.20 * self.opening
        return 0.28 * self.opening

    @property
    def drop(self):
        """The rest of the opening has to come from the lower jaw."""
        return self.opening - self.upper_lift

    @property
    def chin_fold(self):
        """Distance from the neutral mouth seam to the crease below its lower pad."""
        return self.drop + 0.047 * self.lower_lip**0.73 + 0.004

    def eye_closure(self, side):
        """Fraction of lid travel from open to shut at a given side."""
        if not self.wink:
            return self.closure
        return self.closure + (1.0 - self.closure) * np.maximum(0.0, side * self.wink)
