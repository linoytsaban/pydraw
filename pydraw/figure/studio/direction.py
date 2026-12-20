"""Plain-language camera directions, all in the viewer's coordinates."""

import re

from ..layout import Pose

# Separate the head, shoulders and key light. In particular a shoulder turn
# shouldn't change the head's seeded pose, nor should an angle count sitters.
DEGREES = r"(\d{1,3}(?:\.\d+)?)\s*(?:°|[ -]?(?:degrees?|deg)\b)"
SIDE = r"(?:\s+(?:to|from|on|towards?))?(?:\s+(?:the|her|his|their))?\s*(left|right)\b"
AMOUNT = rf"(?:\s+(?:by|at))?\s+{DEGREES}"
HORIZONTAL = rf"(?:{AMOUNT}{SIDE}|{SIDE}{AMOUNT})"
YAW = re.compile(r"\b(?:facing|faces|turned|turning|rotated|angled|head turn|turn|yaw)" + HORIZONTAL, re.I)
ROLL = re.compile(r"\b(?:head tilt(?:ed)?|tilted|tilting|leaning)" + HORIZONTAL, re.I)
TORSO = re.compile(r"\b(?:torso|shoulders|body)(?:\s+(?:turned|angled|facing))?" + HORIZONTAL, re.I)
LAMP = re.compile(r"\b(?:soft[ -]?box|key light|lamp|light)" + HORIZONTAL, re.I)
PITCH = re.compile(rf"\bchin(?: tilted| raised| tipped)?(?:{AMOUNT}\s*(up|down)|( up| down){AMOUNT})", re.I)


def bearing(match, limit):
    degrees, side, reverse_side, reverse_degrees = match.groups()
    value = min(limit, float(degrees or reverse_degrees))
    return -value if (side or reverse_side).strip().lower() in ("left", "down") else value


THIRD = re.compile(r"\b(?:(?:on|in) (?:the )?)?(left|right) third(?: of the frame)?\b", re.I)


def composition(text):
    """Return the requested off-centre position in the camera frame."""
    match = THIRD.search(text)
    if match:
        return -1 if match[1].lower() == "left" else 1
    return 0


def lamp_angle(text):
    """Angle in the horizontal plane. Zero puts the lamp over the lens."""
    lamp = LAMP.search(text)
    if lamp:
        return bearing(lamp, 90)
    if re.search(r"\b(?:cent(?:ered|red)|front|on.axis) soft[ -]?box\b", text, re.I):
        return 0.0
    return None


def pose_for(text, seed):
    """Use the existing pose vocabulary, then resolve precise directions."""
    t = THIRD.sub("", text).lower()
    t = re.sub(r"\b(braid|hair) over (?:her |his |their |the )?(?:left |right )?shoulder\b", r"\1", t)
    over = re.search(r"\bover (?:her |his |their |the )?(?:(left|right) )?shoulder\b", t)
    # "Front teeth" and "in front of a wall" do not turn a head.
    t = re.sub(
        r"\bin front of\b|\bfront (?=teeth|tooth|incisors|fringe|bangs|light|lighting|soft[ -]?box)", " ", t
    )
    t = re.sub(r"\b(?:light|lighting|lit) from the side\b", "side lighting", t)
    shoulders = TORSO.search(t)
    stripped = TORSO.sub("", LAMP.sub("", t))
    yaw, roll, pitch = YAW.search(stripped), ROLL.search(stripped), PITCH.search(stripped)
    remaining = PITCH.sub("", YAW.sub("", ROLL.sub("", stripped)))
    remaining = re.sub(r"\blight (?=(?:brown|blue|skin|hair|green|grey|gray)\b)", "", remaining)
    pose = Pose.from_text(remaining, seed, stable=True)
    turn = pose.yaw
    if yaw:
        turn = bearing(yaw, 85.0)
    elif re.search(
        r"\b(?:straight[ -]on|facing (?:straight ahead|forward|(?:directly )?(?:the )?(?:camera|viewer|lens))|front[ -](?:on|facing|view)|frontal)\b",
        t,
    ):
        turn = 0.0
    elif over:
        turn = 42.0 if over[1] == "left" else -42.0
    elif side := re.search(r"\b(left|right)(?:[ -]facing)? profile\b", t):
        turn = -70.0 if side[1] == "left" else 70.0
    elif re.search(r"\b(?:facing|turned|angled|turning) (?:slightly|a little|a bit)\b", stripped):
        turn = -13.0 if turn < 0 else 13.0
    if roll:
        pose.roll = bearing(roll, 25.0)
    elif re.search(r"\b(?:upright|head level|no tilt)\b", t):
        pose.roll = 0.0
    elif tilt := re.search(r"\b(?:tilted|head tilt|tilting)" + SIDE, stripped):
        pose.roll = -9.0 if tilt[1] == "left" else 9.0
    if pitch:
        pose.pitch = bearing(pitch, 25.0)
    elif re.search(r"\b(?:level chin|chin level)\b", t):
        pose.pitch = 0.0
    elif chin := re.search(r"\bchin (up|down|raised|lowered)\b", t):
        pose.pitch = 9.0 if chin[1] in ("raised", "up") else -9.0
    torso = bearing(shoulders, 70.0) if shoulders else None
    if torso is None and over:
        torso = -turn
    return Pose(turn, pose.pitch, pose.roll, torso_yaw=torso, light_side=pose.light_side)
