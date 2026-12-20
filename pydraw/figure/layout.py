"""figure.layout: Person + Pose + style canon -> a named 2D landmark layout (wave 18, kit lane; C4, C9, X9).

    from pydraw.figure.layout import Person, Pose, build
    P = Person.from_text("portrait of an old woman with curly grey hair", seed=3)
    pose = Pose.from_text("... three-quarter view", seed=3)
    L = build(P, pose, style="anime", size=512, framing="portrait")
    L.pt["eye_L"]            # 2D pixel point; L.eyes["L"]["outline"] etc.

How it is built (2D-first, 3D-assisted):
 1 the wave-17 head landmarks (pydraw.anatomy.head.landmarks, H = 1 crown->chin, y up, z = face direction, x = the
   subject's left) for the person's age and sex;
 2 the STYLE CANON (figure.canon.resolve) remaps them: feature heights piecewise-linearly (anime eyes at 0.62-0.68 H),
   widths per height band (face, jaw, chin), eye spacing / size, nose and mouth width;
 3 the head is rotated by yaw / pitch / roll and projected orthographically (so three-quarter views are right: the
   near cheek widens, the far eye foreshortens, the nose moves toward the turned side); the face plate silhouette
   is the hull of the projected cranium cap + cheeks + jaw + chin (X9: far contour straight, chin pointed in 3/4);
 4 the neck rises from behind the jaw under the ear (H17 N2) and the shoulders turn with the TORSO yaw, which is a
   fraction of the head yaw (P-R8 contrapposto), so head and torso separate;
 5 framing: head with hair ~70% of a portrait frame (X9; canon head_in_frame range per style), looking room on the
   side the face points to.

Prompt words (kit2): "<colour> skin|skinned|complexion" beats hair words; bare colour words count as skin only before a
person noun; "wavy" = Person.wavy (any length); beard colour words -> Person.beard_color (and L.beard['color'],
V.materials['beard']); "bangs / fringe / side-swept / slicked back" -> Person.fringe; Pose.light_side from "light /
lit / window light from the (upper) left|right" (-1 / +1, viewer's frame); "turned / facing / looking (to the) left".

Sign conventions: yaw > 0 = the face turns toward the viewer's RIGHT (+x in the image); then the subject's LEFT side
(+x, names *_L) is the FAR side. pitch > 0 = looking up. roll > 0 = the head tilts clockwise on screen.
Image coordinates: pixels, x right, y DOWN.

Layout fields (all 2D arrays in pixels unless said):
  size, H (head height crown->chin in px), style, framing, yaw/pitch/roll (deg), torso_yaw, near ('L'/'R'), far,
  light_side (-1 light from the viewer's left, +1 right), light (3-vector toward the light, image frame)
  pt[name]   points: crown, hairline, stoss, nose_root, nose_tip, nose_base, nose_wing_L/R, mouth_L/R, mouth_c,
             lip_top, lip_bot, chin, chin_front, jaw_angle_L/R, cheekbone_L/R, zygion_L/R, ear_top_L/R, ear_bot_L/R,
             eye_L/R, brow_in_L/R, brow_mid_L/R, brow_out_L/R, neck_top, pit, c7, shoulder_L/R (acromion),
             deltoid_L/R, head_c (centre of the face plate)
  z[name]    depth toward the viewer in head units (bigger = nearer), for z order
  face       closed outline of the face plate (skin silhouette of the head without ears)
  neck       closed outline;  torso  closed outline of shoulders / chest down past the frame;  chest_skin  the skin
             inside the neckline;  neckline  open curve;  clavicle_L/R  open curves;  midline  open curve
             (stoss -> nose -> mouth -> chin); jaw_L/R open curves (jaw angle -> chin)
  ears[s]    dict(outline, visible (bool), over_face (bool: draw after the face plate), c)
  eyes[s]    dict(c, outline (closed), upper (open lid curve inner->outer), lower, w, h (px), fs (foreshortening 0..1),
             far (bool), roll (rad), inner, outer)
  brows[s]   open curve inner->outer;   mouth: dict(line (open, L->R), upper (closed upper lip), lower, w)
  nose: dict(tip, base, wing_L, wing_R, bridge (open curve), side (open curve on the shadow side))
  cranium    closed outline of the skull cap silhouette (for the hair shell);   canon (the resolved canon dict)
  proj(p3)   project head-frame 3D points (canon-remapped) to pixels;  skull(theta, phi) a 3D point on the cranium
"""
import math
import re
import numpy as np
from . import canon as C

F32 = np.float32


# ------------------------------------------------------------------------------------------------ person and pose
class Person:
    """who is drawn: age (years), sex (0 female .. 1 male), build (0 slim .. 1 heavy), skin (0 very light .. 1 very
    dark), hair_style (short, long, bob, ponytail, curly, bun, buzz, bald), hair_color (a word or None = seeded),
    eye_color, cloth_color, beard (None/'short'/'full'/'mustache'), beard_color (a word or None = the hair colour),
    glasses, wavy (bool: a wave in the locks, any length; 'curly' stays its own style), seed"""

    def __init__(self, age=30.0, sex=0.0, build=0.5, skin=0.25, hair_style="long", hair_color=None, eye_color=None,
                 cloth_color=None, beard=None, glasses=False, seed=0, expression="neutral", wavy=False,
                 beard_color=None, fringe=None):
        self.age, self.sex, self.build, self.skin = float(age), float(sex), float(build), float(skin)
        self.hair_style, self.hair_color, self.eye_color = hair_style, hair_color, eye_color
        self.cloth_color, self.beard, self.glasses, self.seed = cloth_color, beard, glasses, int(seed)
        self.expression = expression
        self.wavy, self.beard_color = bool(wavy), beard_color      # kit2: added fields (API stays: nothing renamed)
        self.fringe = fringe                                        # None | 'none' | 'full' | 'side' | 'spiky' (asked)

    def __repr__(self):
        return ("Person(age=%g, sex=%g, build=%g, skin=%.2f, hair=%s %s, beard=%s, seed=%d)"
                % (self.age, self.sex, self.build, self.skin, self.hair_color, self.hair_style, self.beard, self.seed))

    @classmethod
    def from_text(cls, text, seed=0, scene=None, *, stable=False):
        """Studio can hold unspecified features fixed while posing a character."""
        t = " " + " ".join(re.findall(r"[a-z0-9/\-]+", text.lower())) + " "
        r = C.rng_for(seed, "person", "studio" if stable else t)
        has = lambda *ws: any((" " + w + " ") in t for w in ws)
        # sex
        if has("bearded", "beard", "mustache", "moustache") and not has("woman", "girl", "lady"):
            sex = 1.0
        elif has("woman", "women", "girl", "lady", "female", "mother", "grandmother", "queen", "she", "her", "princess",
               "actress", "daughter", "wife", "bride", "nun"):
            sex = 0.0
        elif has("man", "men", "boy", "male", "father", "grandfather", "king", "he", "his", "gentleman", "prince",
                 "son", "husband", "monk", "guy"):
            sex = 1.0
        else:
            sex = float(r.random() < .5)
        # age
        if stable:
            r = C.rng_for(seed, "studio-age")
        age = float(r.uniform(24, 42))
        for words, a in ((("baby", "infant", "newborn"), 1.0), (("toddler",), 3.0),
                         (("child", "kid", "little girl", "little boy", "schoolgirl", "schoolboy"), 7.0),
                         (("teen", "teenage", "teenager", "adolescent"), 15.0), (("boy", "girl"), 10.0),
                         (("young",), 23.0), (("middle-aged", "middle aged", "mature"), 50.0),
                         (("old", "elderly", "aged", "grandmother", "grandfather", "grandma", "grandpa", "senior"), 74.0)):
            if has(*words):
                age = a
                break
        if has("young woman", "young man", "young lady"):
            age = 23.0
        if stable:
            from .face import parse_age
            explicit_age = parse_age(text)
            if explicit_age is not None:
                age = explicit_age
        # In a portrait, "thin lips" or a "long nose" are local modifiers.
        if stable:
            from .studio.grammar import feature_phrases, hair_description, build_description
            # Join strings such as "long upturned nose" before deciding
            # whether "long" refers to the hair.
            t, _ = feature_phrases(t)
            t = build_description(t)
            t = re.sub(r"\b(?:short|long|slender|thin|heavy|large|plump)[ -]+"
                       r"(?:nose|lips|eyes|eyebrows|brows|face|faced|mouth|jaw|chin)\b", "", t)
            # Keep lipstick colour separate when "red lipstick, blonde
            # hair" loses its comma during tokenization.
            t = re.sub(r"\b(?:red|scarlet|crimson|maroon|rose|pink|purple|black) "
                       r"(?:lipstick|lips)\b", "", t)
            t = " " + " ".join(t.split()) + " "
        # build
        build = 0.5
        if has("slim", "thin", "skinny", "slender", "petite"):
            build = 0.2
        elif has("heavy", "fat", "chubby", "stocky", "plump", "muscular", "burly", "large"):
            build = 0.85
        # skin. A colour word written right before "skin / skinned / complexion / skin tone" wins outright (anime lane
        # 15:02: "a white bun and brown skin" read as light skin, because 'white' came first); otherwise a skin word
        # counts only when it is not the colour of a hair / beard / garment noun.
        skin = None
        m = re.search(r"\b(very dark|very light|very pale|dark brown|deep brown|light brown|medium brown|golden brown|"
                      r"olive|tan|tanned|brown|dark|deep|black|ebony|light|fair|pale|white|medium|beige|bronze|"
                      r"caramel|porcelain|ivory|freckled)[ -](?:skin|skinned|complexion|skin tone|toned)\b", t)
        if m:
            skin = _SKIN_PHRASE.get(m.group(1), _skin_words().get(m.group(1)))
        if skin is None:
            for w, v in sorted(_skin_words().items(), key=lambda kv: -len(kv[0])):
                if not has(w) or re.search(r"\b" + re.escape(w) + r"[ -]+(?:[\w-]+[ -]+)?" + _NOT_SKIN_NOUN, t):
                    continue
                # a bare colour / light word ('light', 'dark', 'white', 'brown', ...) is a skin word only when it
                # describes the person ("a black woman", "a pale young man"), never "light from the left"
                if w in _AMBIG_SKIN and not re.search(r"\b" + re.escape(w) + r"[ -]+(?:[\w-]+[ -]+)?" + _PERSON_NOUN, t):
                    continue
                skin = v
                break
        if skin is None:
            if stable:
                r = C.rng_for(seed, "studio-skin")
            skin = float(np.clip(r.choice([0.05, 0.15, 0.25, 0.35, 0.5, 0.65, 0.8, 0.9]) + r.normal(0, .03), 0, 1))
        # hair colour
        hair_text = hair_description(t) if stable else t
        hc = None
        m = re.search(r"\b(black|dark|brown|brunette|chestnut|auburn|red|ginger|copper|blonde|blond|golden|platinum|"
                      r"grey|gray|silver|white|blue|pink|purple|green|teal|orange)(?:[ -]haired|\s+(?:(?!beard|bearded|skin|eyes|eyed|"
                      r"moustache|mustache|stubble|and|with)[\w-]+\s+){0,2}(?:hair|bob|bun|"
                      r"ponytail|curls|braid|braids|afro|locks|mane))", hair_text)
        if m:
            hc = m.group(1)
        elif has("blonde", "blond"):
            hc = "blonde"
        elif has("redhead", "red-haired"):
            hc = "red"
        elif has("brunette"):
            hc = "brunette"
        # hair style
        hs = None
        for words, s in ((("bald",), "bald"), (("ponytail", "pony tail", "pony-tail"), "ponytail"),
                         (("bun", "topknot", "updo", "chignon"), "bun"),
                         (("curly", "curls", "afro", "coily", "frizzy", "ringlets"), "curly"),
                         (("bob", "shoulder-length", "shoulder length", "bobbed"), "bob"),
                         (("buzz", "buzzcut", "buzz cut", "crew cut", "shaved"), "buzz"),
                         (("long",), "long"), (("short",), "short")):
            if any(" "+w+" " in hair_text for w in words):
                hs = s
                break
        # wavy is its own texture (ink lane 14:58: "wavy" drew curls): a length style + Person.wavy
        wavy = has("wavy", "waves", "wavy-haired", "beach waves", "tousled")
        if hs is None and wavy:
            hs = "short" if sex > .5 else "long"
        if hs is None:
            if stable:
                r = C.rng_for(seed, "studio-hair")
            if sex > .5:
                # Keep the same draw order when just the colour changes.
                bald = age > 60 and r.random() < .25
                if stable and (hc or has("hair", "haired")):
                    bald = False
                hs = "bald" if bald else ("short" if r.random() < .85 else "curly")
            else:
                hs = ["long", "long", "bob", "ponytail", "bun", "curly", "short"][int(r.integers(0, 7))]
        if age < 2.5 and hs not in ("bald",):
            hs = "short"
        # eyes, clothes, beard, glasses
        ec = None
        m = re.search(r"\b(blue|green|brown|hazel|grey|gray|amber|dark|red|purple|violet)[ -]eyed|\b(blue|green|brown|"
                      r"hazel|grey|gray|amber|dark|red|purple|violet)\s+eyes", t)
        if m:
            ec = m.group(1) or m.group(2)
        cc = None
        if stable:
            t = re.sub(r"\b(?:turtle[ -]?neck|roll[ -]?neck|polo neck|mock neck|knit)\b","sweater",t)
        m = re.search(r"\b(red|blue|navy|green|yellow|white|black|grey|gray|brown|purple|pink|orange|beige|teal)\s+"
                      r"(?:\w+\s+)?(shirt|t-shirt|dress|sweater|jacket|top|coat|hoodie|blouse|suit|jumper|cardigan|"
                      r"robe|tunic|uniform|scarf|kimono)", t)
        if m:
            cc = m.group(1)
        beard, beard_color = None, None
        if sex > .5 and age >= 16:
            if has("stubble", "goatee", "short beard", "stubbled", "five o'clock shadow"):
                beard = "short"
            elif has("beard", "bearded", "beards"):
                beard = "full"
            elif has("mustache", "moustache", "mustached", "moustached"):
                beard = "mustache"
        # A colour attached to a neighbouring noun ("grey sweater,
        # stubble") belongs only to that noun in the Studio grammar.
        beard_words = t
        if stable:
            from .studio.grammar import END_COLOR
            beard_words = re.sub(r"\b(?:hair|bob|curls|braids?|locks|bun|ponytail)\b", "|", END_COLOR.sub("|", t))
        m = re.search(r"\b(black|dark|brown|red|ginger|auburn|blonde|blond|golden|grey|gray|silver|white|salt-and-pepper)"
                      r"\s+(?:[\w-]+\s+)?(?:beard|mustache|moustache|stubble|goatee)", beard_words)
        if beard and m:
            beard_color = {"salt-and-pepper": "grey", "gray": "grey", "blond": "blonde", "ginger": "red"}.get(m.group(1), m.group(1))
        if not stable and hc is None and beard_color is not None and hs != "bald":
            hc = beard_color          # unprompted hair follows the beard ("an old man with a grey beard")
        # fringe asked for in words (None = the hair layout's style / seed rule decides)
        fringe = None
        if re.search(r"\b(no bangs|no fringe|without bangs|slicked[ -]back|swept[ -]back|bare forehead|high forehead)\b", t):
            fringe = "none"
        elif re.search(r"\b(side[ -]swept|side bangs|side fringe|swept bangs|side part(?:ed)?)\b", t):
            fringe = "side"
        elif re.search(r"\b(spiky|spikey|spiked)\b", t):
            fringe = "spiky"
        elif re.search(r"\b(bangs|fringe|blunt bangs)\b", t):
            fringe = "full"
        glasses = has("glasses", "spectacles", "eyeglasses", "bespectacled")
        expr = "smile" if has("smile", "smiling", "happy", "cheerful", "grin", "grinning") else "neutral"
        fxs = None
        from . import face as _face
        if _face.active("fx_face"):
            # wave 20 faces lane (knob fx_face, default OFF): an explicit age ("80 year old", "in her 70s") beats the
            # age word (fx_age); the expression spec (emotion x intensity, human-305..325) rides on the person
            if _face.active("fx_age"):
                ea = _face.parse_age(text)
                if ea is not None:
                    age = ea
                    if age < 2.5 and hs not in ("bald",):
                        hs = "short"
                if age >= 60 and hc is None and r.random() < .85:
                    # human-329: grey fraction ~ clamp((age-35)/45): unnamed hair goes grey / white with age
                    hc = "white" if age >= 78 or r.random() < .35 else "grey"
            if _face.active("fx_expr"):
                fxs = _face.spec_from_text(text, age, sex, seed)
                expr = "smile" if fxs.emotion == "joy" else ("neutral" if fxs.neutral else fxs.emotion)
            else:
                fxs = _face.Spec(age=age, sex=sex)
        P = cls(age=age, sex=sex, build=build, skin=skin, hair_style=hs, hair_color=hc, eye_color=ec,
                cloth_color=cc, beard=beard, glasses=glasses, seed=seed, expression=expr, wavy=wavy,
                beard_color=beard_color, fringe=fringe)
        from . import knob
        if glasses and knob("astra", "0") == "1":
            if has("round glasses", "round spectacles", "round frames"):
                P.round_glasses = True
            elif has("square glasses", "rectangular glasses", "square frames"):
                P.round_glasses = False
        P.face_spec = fxs
        P.freckles = has("freckles", "freckled", "freckle")
        return P


_SKIN_PHRASE = {"very dark": 0.95, "very light": 0.04, "very pale": 0.0, "dark brown": 0.8, "deep brown": 0.85,
                "light brown": 0.5, "medium brown": 0.6, "golden brown": 0.5, "deep": 0.92, "medium": 0.35,
                "beige": 0.2, "bronze": 0.5, "caramel": 0.55, "porcelain": 0.02, "ivory": 0.05}
_NOT_SKIN_NOUN = (r"(?:hair|haired|hat|shirt|eyes|eyed|dress|coat|jacket|sweater|background|top|hoodie|suit|cap|scarf|"
                  r"beard|bearded|bun|bob|ponytail|curls|braid|braids|locks|mane|moustache|mustache|stubble|goatee|"
                  r"light|lighting|ground|wall|backdrop|glasses|robe|cloak|tunic|blouse|clothes|clothing)\b")
_AMBIG_SKIN = {"light", "dark", "white", "black", "brown", "pale", "fair", "tan"}
_PERSON_NOUN = (r"(?:man|woman|men|women|girl|boy|person|lady|child|kid|guy|gentleman|teen|teenager|grandmother|"
                r"grandfather|grandma|grandpa|mother|father|baby|toddler|king|queen|prince|princess|elder|nun|monk)\b")


def _skin_words():
    from .value import SKIN_WORDS
    return SKIN_WORDS


class Pose:
    """head yaw / pitch / roll in degrees (see the module docstring for signs); torso_yaw defaults to a fraction of
    the head yaw (P-R8: separate head and torso yaw)"""

    def __init__(self, yaw=0.0, pitch=0.0, roll=0.0, torso_yaw=None, light_side=None):
        self.yaw, self.pitch, self.roll = float(yaw), float(pitch), float(roll)
        self.torso_yaw = 0.35 * self.yaw if torso_yaw is None else float(torso_yaw)
        self.light_side = light_side       # kit2: -1 light from the viewer's left, +1 right, None = layout picks

    def __repr__(self):
        return "Pose(yaw=%.0f, pitch=%.0f, roll=%.0f, torso=%.0f)" % (self.yaw, self.pitch, self.roll, self.torso_yaw)

    @classmethod
    def from_text(cls, text, seed=0, *, stable=False):
        t = " " + " ".join(re.findall(r"[a-z0-9/\-]+", text.lower())) + " "
        r = C.rng_for(seed, "pose", "studio" if stable else t)
        has = lambda *ws: any((" " + w + " ") in t for w in ws)
        sgn = 1.0 if r.random() < .5 else -1.0
        # the turn direction in the viewer's frame ("turned left" = the face points to the image left), with the
        # little words people put in between (ink lane 14:58: "turned to the left" was ignored)
        md = re.search(r"\b(?:turned|turning|turns|facing|faces|looking|looks|glancing|gazing|angled|head turned)\s+"
                       r"(?:slightly\s+|a little\s+|a bit\s+|partly\s+)?(?:to(?:wards?)?\s+|toward\s+)?"
                       r"(?:the\s+|her\s+|his\s+|their\s+)?(left|right)\b", t)
        dirn = None
        if md:
            dirn = -1.0 if md.group(1) == "left" else 1.0
            sgn = dirn
        # light direction (viewer's frame): "light from the left", "lit from the right", "window light from the
        # upper left", "left lighting", "lit on the right side"
        ml = re.search(r"\b(?:light|lit|lighting|lighted|illuminated|sunlight|sunlit|lamplight|candlelight|window|"
                       r"lamp|sun|key light)\b(?:\s+[\w-]+){0,3}?\s+(?:from|on)\s+(?:the\s+)?(?:viewer'?s?\s+)?"
                       r"(?:upper\s+|top\s+|lower\s+|far\s+)?(left|right)\b", t)
        if not ml:
            ml = re.search(r"\b(left|right)[ -](?:lit|lighting|light|side lighting|side light)\b", t)
        light_side = None
        if ml:
            light_side = -1 if ml.group(1) == "left" else 1
        if has("three-quarter", "three quarter", "3/4", "three-quarters", "quarter view", "turned", "angled"):
            yaw = sgn * r.uniform(28, 38)
        elif has("profile", "side view", "side-view", "from the side"):
            yaw = sgn * 70.0           # outside this wave's scope; drawn as a strong turn
        elif stable and dirn is not None and md.group(0).startswith(("fac", "turn", "head turn", "angled")):
            yaw = sgn * r.uniform(22, 32)
        elif has("front", "frontal", "facing the viewer", "facing the camera", "front view", "straight on",
                  "looking at the viewer", "looking at the camera", "symmetrical"):
            yaw = r.uniform(-4, 4)
        elif dirn is not None:
            yaw = sgn * r.uniform(22, 32)
        else:
            yaw = r.uniform(-6, 6) if r.random() < .45 else sgn * r.uniform(22, 36)
        pitch = r.uniform(-4, 3)
        if has("looking up"):
            pitch = 14.0
        if has("looking down"):
            pitch = -12.0
        roll = r.normal(0, 2.5)
        if has("tilted", "tilting", "head tilt"):
            roll = sgn * 9.0
        return cls(yaw, pitch, roll, light_side=light_side)


# ------------------------------------------------------------------------------------------------ rotation helpers
def _rot(yaw, pitch, roll):
    a, b, c = math.radians(yaw), math.radians(pitch), math.radians(roll)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]], F32)
    Rx = np.array([[1, 0, 0], [0, math.cos(b), math.sin(b)], [0, -math.sin(b), math.cos(b)]], F32)   # +pitch: chin up
    Rz = np.array([[math.cos(c), math.sin(c), 0], [-math.sin(c), math.cos(c), 0], [0, 0, 1]], F32)   # +roll: clockwise on screen
    return Rz @ Ry @ Rx


def _hull(P):
    """convex hull (monotone chain) of 2D points, counter-clockwise in a y-up frame"""
    P = sorted(map(tuple, np.asarray(P, float)))
    if len(P) < 3:
        return np.array(P)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


# ------------------------------------------------------------------------------------------------ the layout
FRAMINGS = ("closeup", "portrait", "bust", "half")


class Layout:
    pass


def _remap_y(y, real, canon_f):
    """y (head frame, up) -> remapped y: from-crown fractions moved piecewise-linearly from the anatomical feature
    heights to the canon's (crown 0 and chin 1 fixed; below the chin the offset is kept)"""
    f = 0.5 - np.asarray(y, F32)
    kx = np.array([0.0] + list(real) + [1.0], F32)
    ky = np.array([0.0] + list(canon_f) + [1.0], F32)
    g = np.interp(f, kx, ky)
    g = np.where(f > 1.0, f, g)
    g = np.where(f < 0.0, f, g)
    return (0.5 - g).astype(F32)


def build(person, pose=None, style="real", size=512, framing="portrait", seed=None, hair_lift=None):
    """the 2D landmark layout of one person in one pose for one style canon. See the module docstring."""
    from pydraw.anatomy.head import landmarks as head_landmarks, HeadParams, _age_row
    pose = pose or Pose()
    seed = person.seed if seed is None else seed
    cn = C.resolve(style, seed, person.sex, person.age)
    A = head_landmarks(HeadParams(sex=person.sex, age=person.age))
    hr = _age_row(person.age)
    real_f = [hr[0], hr[1], hr[2], hr[3], hr[4]]
    can_f = [cn["hairline_y"], cn["brow_y"], cn["eye_y"], cn["nose_y"], cn["mouth_y"]]
    can_f = list(np.maximum.accumulate(np.clip(can_f, 0.05, 0.97)))     # keep the order
    Y = lambda y: _remap_y(y, real_f, can_f)
    yf = lambda f: 0.5 - f                                                # canon from-crown fraction -> head y

    # ---- widths (canon) ----------------------------------------------------------------------------------------
    hw_face = cn["face_w"] / 2                      # zygion half width
    hw_cran = hw_face / 0.92 * (1.0 + 0.04 * (1 - person.sex))   # braincase wider than the cheekbones (H17 S2)
    hw_jaw = cn["jaw_w"] / 2
    hw_chin = cn["chin_w"] / 2
    fat = float(A["_fat"])
    build_k = 1.0 + 0.10 * (person.build - 0.5)
    hw_jaw *= build_k
    dep = 1.0
    ez = float(A["eye_L"][2])
    fz = float(A["stoss"][2])
    eye_f, nose_f, mouth_f, brow_f, hair_f = cn["eye_y"], cn["nose_y"], cn["mouth_y"], cn["brow_y"], cn["hairline_y"]

    # ---- 3D points in the canon head frame -------------------------------------------------------------------
    P3 = {}
    P3["crown"] = (0, 0.5, -0.04)
    P3["hairline"] = (0, yf(hair_f), fz * 0.80)
    P3["stoss"] = (0, yf(brow_f), fz)
    P3["nose_root"] = (0, yf(eye_f) + 0.02, fz - 0.025)
    nose_len = (nose_f - eye_f)
    P3["nose_tip"] = (0, yf(nose_f) + 0.04 * nose_len / 0.21, float(A["nose_tip"][2]) * (0.85 if style == "anime" else 1.0))
    P3["nose_base"] = (0, yf(nose_f), float(A["nose_base"][2]) * (0.8 if style == "anime" else 1.0))
    P3["mouth_c"] = (0, yf(mouth_f), float(A["mouth_c"][2]))
    lip = 0.035 if style != "anime" else 0.015
    P3["lip_top"] = (0, yf(mouth_f) + lip, float(A["mouth_c"][2]) + 0.01)
    P3["lip_bot"] = (0, yf(mouth_f) - lip * 1.2, float(A["mouth_c"][2]) - 0.01)
    chin_front_f = mouth_f + 0.62 * (1 - mouth_f)
    P3["chin_front"] = (0, yf(chin_front_f), float(A["chin_front"][2]))
    P3["chin"] = (0, -0.5, float(A["chin"][2]))
    P3["occiput"] = (0, 0.04, -0.45)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ex = sx * cn["eye_spacing"] / 2
        P3["eye_" + s] = (ex, yf(eye_f), ez)
        P3["brow_in_" + s] = (ex - sx * cn["eye_w"] * 0.45, yf(brow_f) + 0.0, fz - 0.03)
        P3["brow_mid_" + s] = (ex + sx * cn["eye_w"] * 0.05, yf(brow_f) + 0.022, fz - 0.06)
        P3["brow_out_" + s] = (ex + sx * cn["eye_w"] * 0.62, yf(brow_f) + 0.005, fz - 0.13)
        P3["zygion_" + s] = (sx * hw_face, yf(eye_f) - 0.06, 0.11)
        P3["cheekbone_" + s] = (sx * hw_face * 0.80, yf(eye_f) - 0.08, fz * 0.55)
        jy = yf(mouth_f + 0.06) if style != "anime" else yf(0.5 * (mouth_f + nose_f))
        P3["jaw_angle_" + s] = (sx * hw_jaw, jy, 0.015 + 0.04 * fat)
        P3["chin_" + s] = (sx * hw_chin, -0.5 + 0.035, float(A["chin"][2]) * 0.92)
        P3["mouth_" + s] = (sx * cn["mouth_w"] / 2, yf(mouth_f), float(A["mouth_c"][2]) - 0.05)
        P3["nose_wing_" + s] = (sx * cn["nose_w"] / 2, yf(nose_f) + 0.01, float(A["nose_base"][2]) - 0.08)
        ex_ = sx * hw_cran * 0.90
        P3["ear_top_" + s] = (ex_, yf(brow_f) + 0.01, -0.035)
        P3["ear_bot_" + s] = (ex_ * 0.97, yf(nose_f), 0.0)
        P3["temple_" + s] = (sx * hw_cran * 0.93, yf(brow_f) + 0.06, fz * 0.45)
    # neck (head part: the top of the neck turns with the head, behind the jaw under the ear: H17 N2)
    nw = cn["neck_w"] * (1.0 + 0.12 * (person.build - 0.5))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        P3["neck_top_" + s] = (sx * nw / 2, yf(nose_f) - 0.06, -0.10)

    # ---- the cranium cap and jaw as 3D samples (for the silhouette) ------------------------------------------
    c_cr = np.array([0.0, 0.10, -0.03], F32)
    r_cr = np.array([hw_cran, 0.40, 0.46], F32)
    th = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    ph = np.linspace(-0.75, np.pi / 2, 16)
    TH, PH = np.meshgrid(th, ph)
    cap = np.stack([np.cos(PH) * np.sin(TH), np.sin(PH), np.cos(PH) * np.cos(TH)], -1).reshape(-1, 3) * r_cr + c_cr
    # the front of the cap down to just below the eyes; the back and sides of the skull down toward the nape (the
    # near-side silhouette of a turned head is the back of the skull behind the ear, H17 S1-S2)
    back = np.cos(TH.reshape(-1)) < 0.35
    cap = cap[(cap[:, 1] > yf(min(0.98, 0.52)) - 0.0) | (back & (cap[:, 1] > -0.22))]
    jaw = []
    _fxs = getattr(person, "face_spec", None)
    from . import face as _face
    _jowl = float(_fxs.age_p["jowl"]) if (_fxs is not None and _face.active("fx_age")) else 0.0
    _far = ("L" if pose.yaw > 0 else "R") if abs(pose.yaw) > 8 else None
    _tq = math.sin(math.radians(min(60.0, abs(pose.yaw)))) if (_far and _fxs is not None and _face.active("fx_jaw")) else 0.0
    for s in ("L", "R"):
        z0, za, zc = P3["zygion_" + s], P3["jaw_angle_" + s], P3["chin_" + s]
        if s == _far and _tq > 0:
            # fx_jaw (wave 20): in a turned head the far jaw angle hides behind the cheek-to-chin line (X9: far
            # contour straight, chin pointed; human-335); left where it is it pokes out as a bulge under the cheek
            za = (za[0] * (1 - 0.45 * _tq), za[1] + 0.03 * _tq, za[2] - 0.05 * _tq)
        _bk = (1 - 0.8 * _tq) if s == _far else 1.0
        for t in np.linspace(0, 1, 7):         # cheek: zygion -> jaw angle, a slight outward bulge (young / fat)
            p = (1 - t) * np.array(z0) + t * np.array(za)
            p[0] *= 1.0 + (0.05 + 0.08 * fat) * math.sin(math.pi * t) * _bk
            jaw.append(p)
        for t in np.linspace(0, 1, 9):         # jaw line: angle -> chin corner, convex
            p = (1 - t) * np.array(za) + t * np.array(zc)
            p[0] *= 1.0 + (0.06 + 0.10 * fat) * math.sin(math.pi * t) * _bk
            p[1] -= (0.02 + 0.02 * fat) * math.sin(math.pi * t)
            if _jowl > 0:                      # fx_age (human-330/289): the jowl sags below the jaw line mid-way
                k = math.sin(math.pi * min(1.0, t * 1.6)) ** 2
                p[0] *= 1.0 + _jowl * 0.6 * k
                p[1] -= _jowl * 0.35 * k
            jaw.append(p)
    jaw += [np.array(P3["chin"]), np.array(P3["chin_front"])]
    jaw = np.array(jaw, F32)
    # remap only the anatomical-height parts? P3 is already in canon heights; the cap's y is stretched by Y()
    cap[:, 1] = Y(cap[:, 1])
    cap[:, 1] = np.clip(cap[:, 1], -0.5, 0.5)

    # ---- rotation + projection -------------------------------------------------------------------------------
    fxs = getattr(person, "face_spec", None)
    hp = float(fxs.p.get("head_pitch", 0.0)) if fxs is not None else 0.0
    R = _rot(pose.yaw, pose.pitch + hp, pose.roll)
    Rt = _rot(pose.torso_yaw, 0.0, pose.roll * 0.3)
    piv = np.array([0.0, -0.30, -0.05], F32)

    def rot_head(p):
        p = np.asarray(p, F32).reshape(-1, 3)
        return (p - piv) @ R.T + piv

    # hair lift for framing
    if hair_lift is None:
        hair_lift = C.hair_lift(person.hair_style, seed)
    extra_top = hair_lift + (0.22 if person.hair_style == "bun" else 0.0)
    framing = framing if framing in FRAMINGS else "portrait"
    hif = cn["head_in_frame"]
    hif = {"closeup": min(0.86, hif * 1.18), "portrait": hif, "bust": hif * 0.84, "half": hif * 0.48}[framing]
    Hpx = hif * size / (1.0 + extra_top)
    if "head_cc_in_frame" in cn:          # kit2: a canon that states crown-chin (no hair) per frame (paint)
        Hpx = cn["head_cc_in_frame"] * {"closeup": 1.18, "portrait": 1.0, "bust": 0.84, "half": 0.48}[framing] * size
    # the shoulders must start inside the frame (X9: shoulders start at the jaw line): cap H so the acromion line
    # lands at <= 0.92 of the frame (portrait), 0.82 (bust)
    nb_est = -0.5 - cn["neck_len"] * 0.85 - 0.10
    sh_target = {"closeup": 9.0, "portrait": 0.92, "bust": 0.80, "half": 0.42}[framing if framing in FRAMINGS else "portrait"]
    # vertical placement: the top of the hair at a margin; horizontal: looking room on the facing side
    allh = rot_head(np.vstack([cap, jaw]))
    top_y = allh[:, 1].max() + extra_top
    margin = size * (0.5 * (1 - hif)) * (0.55 if framing != "half" else 0.35)
    margin = max(size * 0.03, min(margin, size * 0.08))
    Hpx = min(Hpx, (sh_target * size - margin) / max(0.5, top_y - nb_est))
    oy = margin + top_y * Hpx                     # image y of head-frame y = 0
    face_dir = math.sin(math.radians(pose.yaw))
    ox = size * 0.5 - face_dir * 0.10 * Hpx * (1.0 if framing != "half" else 0.6)

    def proj(p):
        p = rot_head(p)
        return np.stack([ox + p[:, 0] * Hpx, oy - p[:, 1] * Hpx], 1).astype(F32)

    def projz(p):
        return rot_head(p)[:, 2]

    Lo = Layout()
    Lo.size, Lo.H, Lo.style, Lo.framing, Lo.canon = size, float(Hpx), style, framing, cn
    Lo.yaw, Lo.pitch, Lo.roll, Lo.torso_yaw = pose.yaw, pose.pitch, pose.roll, pose.torso_yaw
    Lo.person, Lo.pose, Lo.hair_lift = person, pose, float(hair_lift)
    Lo.far = "L" if pose.yaw > 0 else "R"
    Lo.near = "R" if pose.yaw > 0 else "L"
    if abs(pose.yaw) < 1e-3:
        Lo.far, Lo.near = "L", "R"
    rl = C.rng_for(seed, "light")
    # light: short lighting by default (from the side the face turns toward) unless frontal, where the seed picks
    if getattr(pose, "light_side", None) in (-1, 1):
        Lo.light_side = int(pose.light_side)            # asked for in the prompt
    elif abs(pose.yaw) > 8:
        Lo.light_side = 1 if pose.yaw > 0 else -1
        if rl.random() < 0.3:
            Lo.light_side = -Lo.light_side
    else:
        Lo.light_side = 1 if rl.random() < .5 else -1
    Lo.light = np.array([0.55 * Lo.light_side, -0.55, 0.63], F32)
    Lo.proj, Lo.projz, Lo.rot = proj, projz, R
    Lo.Y = Y

    def skull(theta, phi):
        """a 3D point on the cranium (theta round the vertical axis, 0 = the face direction; phi up from the
        equator), in the canon head frame"""
        p = np.array([math.cos(phi) * math.sin(theta), math.sin(phi), math.cos(phi) * math.cos(theta)], F32) * r_cr + c_cr
        p[1] = float(Y(np.array([p[1]]))[0])
        return p
    Lo.skull = skull
    Lo.cranium_c, Lo.cranium_r = c_cr, r_cr

    pt, z = {}, {}
    for k, v in P3.items():
        pt[k] = proj(v)[0]
        z[k] = float(projz(v)[0])
    for s in ("L", "R"):
        pt["eye_" + s] = pt["eye_" + s]
    Lo.pt, Lo.z = pt, z
    pt["head_c"] = proj((0, yf(eye_f) - 0.05, 0.1))[0]

    # ---- face plate: hull of the cap + jaw ---------------------------------------------------------------------
    pts2 = proj(np.vstack([cap, jaw]))
    hull = _hull(pts2 * np.array([1, -1]))           # hull in a y-up frame
    hull = hull * np.array([1, -1])
    from .kit import resample
    Lo.face = resample(hull, max(2.0, Hpx / 60.0), closed=True)
    capP = proj(cap)
    Lo.cranium = resample(_hull(capP * np.array([1, -1])) * np.array([1, -1]), max(2.0, Hpx / 60.0), closed=True)

    # ---- features --------------------------------------------------------------------------------------------
    Lo.eyes = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        c3 = np.array(P3["eye_" + s], F32)
        w, h = cn["eye_w"], cn["eye_h"]
        far = (s == Lo.far) and abs(pose.yaw) > 8
        if far and style == "anime":
            w = w * cn.get("far_eye", 0.6) / max(0.3, math.cos(math.radians(pose.yaw)))   # A4 far eye 0.6x after projection
        inner = c3 + np.array([-sx * w / 2, -0.004, 0.018], F32)
        outer = c3 + np.array([sx * w / 2, 0.004, -0.045], F32)
        tt = np.linspace(0, 1, 9)
        up, lo_ = [], []
        for t in tt:
            b = (1 - t) * inner + t * outer
            k = math.sin(math.pi * t)
            up.append(b + np.array([0, h / 2 * k ** 0.8 * (1.0 + 0.15 * (t - 0.5)), 0.012 * k], F32))
            lo_.append(b + np.array([0, -h / 2 * k ** 0.9 * 0.9, 0.008 * k], F32))
        U, D = proj(np.array(up)), proj(np.array(lo_))
        cc = proj(c3)[0]
        wpx = float(np.linalg.norm(U[-1] - U[0]))
        Lo.eyes[s] = dict(c=cc, upper=U, lower=D, outline=np.vstack([U, D[::-1][1:-1]]), w=wpx,
                          h=float(np.linalg.norm(U[4] - D[4])), fs=wpx / max(1e-6, w * Hpx), far=bool(far),
                          roll=math.atan2(float(U[-1][1] - U[0][1]), float(U[-1][0] - U[0][0])) * (1 if s == "L" else -1) * 0
                          + math.radians(pose.roll), inner=U[0], outer=U[-1], z=float(projz(c3)[0]))
    Lo.brows = {s: proj(np.array([P3["brow_in_" + s], P3["brow_mid_" + s], P3["brow_out_" + s]])) for s in ("L", "R")}
    ml = proj(np.array([P3["mouth_R"], (0, yf(mouth_f) + 0.004, P3["mouth_c"][2]), P3["mouth_L"]]))
    Lo.mouth = dict(line=ml, w=float(np.linalg.norm(ml[-1] - ml[0])), c=pt["mouth_c"], top=pt["lip_top"],
                    bot=pt["lip_bot"],
                    upper=proj(np.array([P3["mouth_R"], (0, yf(mouth_f) + lip, P3["lip_top"][2]), P3["mouth_L"],
                                         (0, yf(mouth_f), P3["mouth_c"][2])])),
                    lower=proj(np.array([P3["mouth_R"], (0, yf(mouth_f), P3["mouth_c"][2]), P3["mouth_L"],
                                         (0, yf(mouth_f) - lip * 1.3, P3["lip_bot"][2])])))
    nb = proj(np.array([P3["nose_root"], P3["nose_tip"], P3["nose_base"]]))
    shadow_side = "L" if Lo.light_side < 0 else "R"       # light from -x: the +x (subject's left) side is in shadow
    Lo.shadow_side = shadow_side
    ws = 1.0 if shadow_side == "L" else -1.0
    Lo.nose = dict(tip=pt["nose_tip"], base=pt["nose_base"], wing_L=pt["nose_wing_L"], wing_R=pt["nose_wing_R"],
                   bridge=nb[:2], side=proj(np.array([(ws * 0.03, yf(eye_f) - 0.02, fz - 0.03),
                                                       (ws * 0.045, yf(0.5 * (eye_f + nose_f)), fz + 0.01),
                                                       (ws * cn["nose_w"] / 2, yf(nose_f) + 0.015, P3["nose_wing_L"][2])])))
    Lo.midline = proj(np.array([P3["stoss"], P3["nose_root"], P3["nose_tip"], P3["nose_base"], P3["lip_top"],
                                P3["mouth_c"], P3["lip_bot"], P3["chin_front"], P3["chin"]]))
    Lo.jaw = {s: proj(np.array([P3["jaw_angle_" + s], (np.array(P3["jaw_angle_" + s]) + np.array(P3["chin_" + s])) / 2
                                - np.array([0, 0.03, 0]), P3["chin_" + s], P3["chin"]])) for s in ("L", "R")}

    # ears: an outline in the side plane; visible when it faces the viewer enough
    Lo.ears = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        top, bot = np.array(P3["ear_top_" + s]), np.array(P3["ear_bot_" + s])
        c3 = (top + bot) / 2 + np.array([sx * 0.02, 0, -0.01])
        ry = (top[1] - bot[1]) / 2 * 1.05
        if _jowl > 0 or (_fxs is not None and _face.active("fx_age")):
            ry *= float(_fxs.age_p["ear_scale"])          # human-330: ears x1.10 at 60, x1.18 at 80 (pendant lobe)
            c3 = c3 - np.array([0, ry * (float(_fxs.age_p["ear_scale"]) - 1.0) * 0.8, 0])
        rz = ry * 0.52
        t = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        o3 = np.stack([np.full_like(t, c3[0]) + sx * 0.012 * (1 - np.cos(t)) * 0.5,
                       c3[1] + ry * np.sin(t) * (1 - 0.15 * (np.sin(t) < 0)),
                       c3[2] - 0.01 + rz * np.cos(t) * (0.8 + 0.25 * np.sin(t))], 1)
        n3 = rot_head(np.array([[sx, 0, 0]], F32) + piv)[0] - rot_head(piv[None])[0]
        vis = n3[2] > -0.45
        Lo.ears[s] = dict(outline=proj(o3), c=proj(c3)[0], visible=bool(vis),
                          over_face=bool(vis and abs(pose.yaw) > 14 and s == Lo.near))
        if not vis:
            Lo.ears[s]["visible"] = False

    # ---- neck and torso (torso frame turns by torso_yaw) -----------------------------------------------------
    sw = cn["shoulder_w"] * (1.0 + 0.10 * (person.build - 0.5))
    dw = cn["deltoid_w"] * (1.0 + 0.14 * (person.build - 0.5))
    nl = cn["neck_len"]
    nb_y = -0.5 - nl * 0.85                            # neck base (pit level) height, head frame
    tpiv = np.array([0.0, nb_y, -0.05], F32)
    # the torso hangs under the head: shift it so the pit stays under the rotated neck
    hd_neck = rot_head(np.array([[0, yf(nose_f) - 0.06, -0.10]], F32))[0]
    t_off = np.array([hd_neck[0] * 0.6, 0, 0], F32)

    def projT(p):
        p = np.asarray(p, F32).reshape(-1, 3)
        q = (p - tpiv) @ Rt.T + tpiv + t_off
        return np.stack([ox + q[:, 0] * Hpx, oy - q[:, 1] * Hpx], 1).astype(F32)
    Lo.projT = projT
    for s, sx in (("L", 1.0), ("R", -1.0)):
        # the trapezius meets the side of the neck well above the pit (H17 N3, N7: lower in front, higher behind)
        pt["neck_base_" + s] = projT((sx * nw / 2 * 1.08, nb_y + cn.get("trap_rise", 0.09), -0.08))[0]
        pt["shoulder_" + s] = projT((sx * sw / 2, nb_y - 0.10 - 0.03 * person.sex, -0.06))[0]
        pt["deltoid_" + s] = projT((sx * dw / 2, nb_y - 0.34, -0.02))[0]
        pt["neck_top_" + s] = proj(P3["neck_top_" + s])[0]
    pt["pit"] = projT((0, nb_y - 0.02, 0.12))[0]
    pt["c7"] = projT((0, nb_y + 0.08, -0.25))[0]
    pt["neck_top"] = (pt["neck_top_L"] + pt["neck_top_R"]) / 2
    Lo.neck = np.vstack([pt["neck_top_R"] + np.array([0, -0.12 * Hpx]), pt["neck_top_R"], pt["neck_base_R"],
                         pt["pit"] + np.array([0, 0.01 * Hpx]), pt["neck_base_L"], pt["neck_top_L"],
                         pt["neck_top_L"] + np.array([0, -0.12 * Hpx])])
    bottom = 1.9 if framing != "half" else 3.8       # torso runs past the frame bottom
    torso_side = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        trap = projT((sx * (nw / 2 + (sw / 2 - nw / 2) * 0.45), nb_y - 0.01, -0.08))[0]
        arm = projT((sx * dw / 2 * 0.99, nb_y - 0.80, 0.0))[0]
        if framing == "half":
            low = projT((sx * dw / 2 * 0.96, nb_y - bottom, 0.0))[0]
        else:
            low = projT((sx * dw / 2 * 1.0, nb_y - bottom, 0.0))[0]
        torso_side[s] = [pt["neck_base_" + s], trap, pt["shoulder_" + s], pt["deltoid_" + s], arm, low]
    Lo.torso = np.vstack([torso_side["R"][::-1], torso_side["L"]])
    Lo.torso_sharp = [0, len(Lo.torso) - 1]
    # clothes: a crew / scoop neckline below the pit, chest skin above it
    rn = C.rng_for(seed, "neckline")
    # kit2: depth and width from canon ranges (neckline_depth / neckline_w); men's necklines sit higher (my est.)
    dlo, dhi = C.table(style).get("neckline_depth", (0.0, 0.12))[:2]
    wlo, whi = C.table(style).get("neckline_w", (1.15, 1.55))[:2]
    depth = dlo + (dhi - dlo) * rn.random() * (1 - person.sex * 0.5)
    wid = nw / 2 * (wlo + (whi - wlo) * rn.random())
    nlL = projT((wid, nb_y - 0.04, 0.02))[0]
    nlR = projT((-wid, nb_y - 0.04, 0.02))[0]
    nlC = projT((0, nb_y - 0.04 - depth, 0.14))[0]
    Lo.neckline = np.array([nlR, (nlR + nlC) / 2 + np.array([0, 0.02 * Hpx]), nlC,
                            (nlL + nlC) / 2 + np.array([0, 0.02 * Hpx]), nlL])
    Lo.chest_skin = np.vstack([pt["neck_base_R"], Lo.neckline, pt["neck_base_L"]])
    for s, sx in (("L", 1.0), ("R", -1.0)):
        Lo.__dict__["clavicle_" + s] = np.array([projT((sx * 0.06, nb_y - 0.05, 0.12))[0],
                                                 projT((sx * sw * 0.25, nb_y - 0.08, 0.08))[0],
                                                 projT((sx * sw / 2 * 0.92, nb_y - 0.12, 0.0))[0]])
    Lo.arms = {}
    if framing == "half":
        # half body: arms hang at the sides as their own shapes (shoulder cap -> elbow at the waist -> wrist), the
        # torso core runs armpit -> waist; Loomis 8-head figure: elbow at the waist ~1.5 H below the acromion, wrist
        # at the crotch ~2.6 H (my est. from the canon chart); waist breadth canon waist_w
        ww = cn.get("waist_w", 1.3) * (1.0 + 0.2 * (person.build - 0.5))
        core = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            pit_a = projT((sx * sw / 2 * 0.80, nb_y - 0.55, 0.02))[0]
            waist = projT((sx * ww / 2, nb_y - 1.75, 0.0))[0]
            hip = projT((sx * ww / 2 * (1.08 + 0.08 * (1 - person.sex)), nb_y - bottom, 0.0))[0]
            core[s] = [pt["neck_base_" + s], torso_side[s][1], pt["shoulder_" + s], pit_a, waist, hip]
            sh_ = pt["shoulder_" + s]
            outer = [sh_, projT((sx * dw / 2, nb_y - 0.30, -0.02))[0], projT((sx * dw / 2 * 0.98, nb_y - 0.95, 0.0))[0],
                     projT((sx * (dw / 2 * 0.97), nb_y - 1.55, 0.02))[0], projT((sx * (dw / 2 * 0.95), nb_y - 2.4, 0.12))[0],
                     projT((sx * (dw / 2 * 0.95), nb_y - bottom, 0.16))[0]]
            inner = [projT((sx * (dw / 2 * 0.95 - 0.26), nb_y - bottom, 0.16))[0],
                     projT((sx * (dw / 2 * 0.95 - 0.22), nb_y - 2.4, 0.12))[0],
                     projT((sx * (dw / 2 * 0.97 - 0.30), nb_y - 1.55, 0.04))[0],
                     projT((sx * (dw / 2 * 0.98 - 0.32), nb_y - 0.95, 0.02))[0], pit_a]
            Lo.arms[s] = dict(outline=np.array(outer + inner), sharp=[len(outer) - 1, len(outer)],
                              elbow=projT((sx * dw / 2 * 0.97 - 0.15 * sx, nb_y - 1.55, 0.03))[0],
                              wrist=projT((sx * dw / 2 * 0.95 - 0.12 * sx, nb_y - 2.4, 0.12))[0])
            pt["elbow_" + s], pt["wrist_" + s], pt["waist_" + s] = Lo.arms[s]["elbow"], Lo.arms[s]["wrist"], waist
        Lo.torso = np.vstack([core["R"][::-1], core["L"]])
        Lo.torso_sharp = [0, len(Lo.torso) - 1]
    # ---- beard / moustache region (Person.beard) and glasses: shapes in the face's 3D frame, projected -----------
    Lo.beard = None
    if person.beard:
        mz = float(A["mouth_c"][2])
        up_y = yf(mouth_f) + lip + 0.03
        rb = C.rng_for(seed, "beard")
        if person.beard == "mustache":
            pts = [(-cn["mouth_w"] * 0.62, yf(mouth_f) + 0.005, mz - 0.07), (-cn["mouth_w"] * 0.3, up_y + 0.01, mz),
                   (0, up_y + 0.005, mz + 0.02), (cn["mouth_w"] * 0.3, up_y + 0.01, mz),
                   (cn["mouth_w"] * 0.62, yf(mouth_f) + 0.005, mz - 0.07), (cn["mouth_w"] * 0.3, yf(mouth_f) + lip * 0.6, mz + 0.01),
                   (0, yf(mouth_f) + lip * 0.8, mz + 0.03), (-cn["mouth_w"] * 0.3, yf(mouth_f) + lip * 0.6, mz + 0.01)]
            Lo.beard = dict(kind="mustache", outline=proj(np.array(pts)), mouth_hole=None)
        else:
            drop = 0.02 if person.beard == "short" else 0.06 + 0.10 * rb.random()
            # upper edge: sideburn R -> cheek R -> moustache -> cheek L -> sideburn L (the cheek line, Loomis)
            upper = [(-hw_face * 0.92, yf(brow_f + 0.12), -0.02), (-hw_face * 0.80, yf(nose_f) - 0.01, 0.16),
                     (-cn["mouth_w"] * 0.75, up_y, mz - 0.06), (0, up_y + 0.01, mz + 0.03),
                     (cn["mouth_w"] * 0.75, up_y, mz - 0.06), (hw_face * 0.80, yf(nose_f) - 0.01, 0.16),
                     (hw_face * 0.92, yf(brow_f + 0.12), -0.02)]
            lower = []
            for t in np.linspace(0, 1, 9):     # under the jaw, L -> R, swelling below the chin by `drop`
                a = (1 - t) * np.array(P3["jaw_angle_L"]) + t * np.array(P3["jaw_angle_R"])
                k = math.sin(math.pi * t)
                lower.append((a[0] * (1.05 + 0.10 * k), a[1] - (abs(-0.5 - a[1]) + drop) * k ** 0.7,
                              a[2] + (float(A["chin"][2]) - a[2]) * k))
            Lo.beard = dict(kind=person.beard, outline=proj(np.array(upper + lower)),
                            mouth_hole=Lo.mouth["lower"], drop=drop)
        Lo.beard["color"] = getattr(person, "beard_color", None)       # kit2: the beard's colour word (None = hair)
    Lo.glasses = None
    if person.glasses:
        rg = C.rng_for(seed, "glasses")
        rnd = getattr(person, "round_glasses", rg.random() < .5)
        lens = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            c3 = np.array(P3["eye_" + s], F32) + np.array([sx * 0.005, -0.005, 0.07], F32)
            rx = max(cn["eye_w"] * 0.72, 0.075)
            ry = rx * (0.85 if rnd else 0.62)
            t = np.linspace(0, 2 * np.pi, 28, endpoint=False)
            sq = 1.0 if rnd else 0.45
            cx_, cy_ = np.cos(t), np.sin(t)
            ex = np.sign(cx_) * np.abs(cx_) ** sq
            ey = np.sign(cy_) * np.abs(cy_) ** sq
            o3 = np.stack([c3[0] + rx * ex, c3[1] + ry * ey, c3[2] - 0.06 * (sx * ex) ** 2 * (sx * ex > 0)], 1)
            lens[s] = proj(o3)
        br = proj(np.array([np.array(P3["eye_R"]) + np.array([cn["eye_w"] * 0.6, 0.01, 0.06]),
                            (0, yf(eye_f) + 0.02, fz + 0.03),
                            np.array(P3["eye_L"]) + np.array([-cn["eye_w"] * 0.6, 0.01, 0.06])]))
        arms = {s: proj(np.array([np.array(P3["eye_" + s]) + np.array([sx * max(cn["eye_w"] * 0.72, 0.075), 0.01, 0.04]),
                                  np.array(P3["ear_top_" + s]) + np.array([0, -0.03, 0.02])]))
                for s, sx in (("L", 1.0), ("R", -1.0))}
        Lo.glasses = dict(lens=lens, bridge=br, arms=arms, round=bool(rnd))
    Lo.fx = None
    if fxs is not None:
        from .face_apply import apply as _fx_apply
        _fx_apply(Lo, person, fxs, cn, Hpx)
    return Lo


def framing_from_text(text):
    t = " " + " ".join(re.findall(r"[a-z0-9\-]+", text.lower())) + " "
    if any(w in t for w in (" close-up ", " closeup ", " close up ", " headshot ", " head shot ", " face ")):
        return "closeup"
    if any(w in t for w in (" half-body ", " half body ", " upper body ", " waist-up ", " waist up ", " half-length ",
                            " half length ")):
        return "half"
    if " bust " in t:
        return "bust"
    return "portrait"
