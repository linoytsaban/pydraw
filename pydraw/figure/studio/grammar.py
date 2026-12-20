"""Restrict the opt-in renderer to one sitter, keeping scene prompts intact."""

import re

from .. import portrait_framing

# A colour list in the general scene parser can create multiple objects
# ("a blue and a red kite"). In a portrait it may instead modify a beard,
# hair or makeup. Recheck only ambiguous repeat detections.
SWATCH = re.compile(
    r"\b(?:red|scarlet|crimson|pink|rose|black|grey|gray|white|blonde?|brunette|brown|"
    r"fair|chestnut|blue|hazel|gold|silver|green|auburn|dark|light|purple|teal|navy|maroon|"
    r"yellow|orange|copper|ginger|platinum)\b(?=(?:[ -]\w+){0,2}[ -](?:lipstick|lips|hair|"
    r"bob|mustache|moustache|stubble|beard|eyes|glasses|ponytail|curls|bun|skin|suit|shirt|"
    r"jacket|coat|turtleneck|sweater|dress|scarf|top)\b)",
    re.I,
)


# Expand only in age phrases. "Two people" and "twenty degrees" must
# keep their own meanings throughout scene and camera parsing.
NUMBERS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
AGES = {w: i for i, w in enumerate(NUMBERS)}
AGES.update({w: 10 * i for i, w in enumerate(TENS, 2)})
AGE_WORDS = r"(" + "|".join(AGES) + r")(?:[ -](" + "|".join(NUMBERS[1:10]) + r"))?"
SPOKEN_AGE = re.compile(r"\b" + AGE_WORDS + r"[ -](?:years?|yrs?)[ -]old\b", re.I)
AGED = re.compile(r"\baged? " + AGE_WORDS + r"\b", re.I)


def ages(text):
    """Map common ways of specifying age onto the ordinary age grammar."""

    def spoken(m):
        n = AGES[m[1].lower()]
        return f"{n + (AGES[m[2].lower()] if m[2] else 0)} years old"

    def decade(m):
        n = int(m[2]) + {"early": 2, "mid": 5, "late": 8}[m[1].lower()]
        return f"{n} years old"

    text = AGED.sub(spoken, SPOKEN_AGE.sub(spoken, text))
    text = re.sub(r"\bin (?:his|her|their) (early|mid|late)[ -]([2-9]0)s\b", decade, text, flags=re.I)
    text = re.sub(r"\bage[ :]+(\d{1,3})\b", r"aged \1", text, flags=re.I)
    return re.sub(
        r"\b(man|woman|person|actress|actor|model|engineer|artist|singer|doctor|scientist|founder|"
        r"lady|gentleman|brunette|blonde|redhead|female|male)\s*,\s*(\d{1,3})(?=\s*[,.;]|\s*$)",
        r"\1, aged \2",
        text,
        flags=re.I,
    )


def normalize(text):
    """Expand compact ages and kinship terms before primary scene parsing."""
    text = ages(text)
    text = re.sub(r"\b5 (?:o['’ ]?clock|oclock) shadow\b", "five o'clock shadow", text, flags=re.I)
    # Connecting words can separate a feature from its local direction.
    # Restrict these substitutions to the named part, not an entire clause.
    text = re.sub(r"\b(eyes|lips|eyebrows|brows) are\b", r"\1", text, flags=re.I)
    text = re.sub(r"\b(chin|head|mouth|gaze|left eye|right eye|one eye) is\b", r"\1", text, flags=re.I)
    text = re.sub(r"\b(?:one|one of (?:his|her|their)) eyes? (?:closed|shut)\b", "winking", text, flags=re.I)
    text = re.sub(r"\b(left|right) eye (?:closed|shut)\b", r"winking with the \1 eye", text, flags=re.I)
    text = re.sub(
        r"\blooking off (?:to |towards? )?(?:the |his |her |their )?(left|right)\b",
        r"looking \1",
        text,
        flags=re.I,
    )
    text = re.sub(r"\b(?:in )?gr[ae]yscale\b", "black and white", text, flags=re.I)
    text = re.sub(r"\b(leaning|tilting) (?:his|her|their|the) head\b", "head tilted", text, flags=re.I)
    text = re.sub(r"\b(red)[ -]head(?:ed)?\b", "redhead", text, flags=re.I)
    text = re.sub(r"\b(curly|wavy|straight|long|short|coily)[ -]haired\b", r"\1 hair", text, flags=re.I)
    text = re.sub(r"\bplait(s|ed)?\b", r"braid\1", text, flags=re.I)
    text = re.sub(r"\bbraided (?:pigtails|bunches)\b", "braids", text, flags=re.I)
    text = re.sub(r"\b(?:no|without)(?: a| any| two)? (?:braids?|braided hair)\b", "", text, flags=re.I)
    text = re.sub(r"\bpixie[ -]cut\b", "short hair", text, flags=re.I)
    text = re.sub(r"\b(?:hair (?:worn|tied|pulled|swept) up|hair up)\b", "hair in a bun", text, flags=re.I)
    text = re.sub(r"\b(?:chin is |chin slightly )(?=raised|lowered|up|down)", "chin ", text, flags=re.I)
    text = re.sub(r"\b(\d{1,3})[ -]?(?:yo|y/o|y\.o)\b", r"\1 years old", text, flags=re.I)
    text = re.sub(r"\bhead-shot\b", "headshot", text, flags=re.I)
    text = re.sub(r"\bgrandma\b", "grandmother", text, flags=re.I)
    text = re.sub(r"\bgrandpa\b", "grandfather", text, flags=re.I)
    return text


def individuals(scene):
    return [e for e in scene.get("entities", []) if e.get("concept") == "person"]


def framing_for(text, scene):
    """Return the requested crop and whether the still likeness was named."""
    if re.search(
        r"\b(?:full[ -](?:body|length)|head[ -]to[ -]toe|(?:whole|entire) body|waist[ -]up|half[ -]body|upper body)\b",
        text,
        flags=re.I,
    ):
        return None, False
    # A "long face" describes a shape. It does not ask for a tighter crop.
    t = re.sub(
        r"\b(?:round|long|slender|narrow|full|square|angular|oval|heart.shaped|diamond.shaped|wide|broad|clean.shaven) face\b",
        "",
        text,
        flags=re.I,
    )
    # A numeric age like "20-year-old" can look like twenty people to
    # the scene counter. Leave the original phrase for Person.from_text.
    t = re.sub(r"\b(?:\d{1,3}[ -]?(?:year|yr)s?[ -]old|aged \d{1,3})\b", " ", t, flags=re.I)
    from .direction import DEGREES

    t = re.sub(DEGREES, " ", t, flags=re.I)
    # Counts of features and pairs of spectacles belong to one sitter.
    t = re.sub(
        r"\b(?:two|2|a pair of)(?=(?:[ -]\w+){0,3} (?:teeth|incisors|dimples|eyebrows|eyes|ears|glasses|eyeglasses|spectacles|sunglasses|braids|plaits)\b)",
        " ",
        t,
        flags=re.I,
    )
    # Counts of fingers and "five o'clock shadow" do not count people.
    t = re.sub(
        r"\b(?:(?:five|seven|5|7)[ -]finger(?:s|ed)?|high[ -]five|five o['’]clock shadow)\b",
        "",
        t,
        flags=re.I,
    )
    # Professional titles are enough to name a person in a portrait.
    t = re.sub(
        r"\b(?:ceo|entrepreneur|founder|programmer|software engineer|male|female|actress|actor|model|singer|barista|photographer|philosopher)\b",
        "person",
        t,
        flags=re.I,
    )
    if re.search(
        r"\b(?:man|woman|person) (?:with|and|beside|next to) (?:(?:a|an|the|his|her|their) )?(?:man|woman|person|boy|girl|child|daughter|son|mother|father)\b",
        t,
        re.I,
    ):
        return None, False
    if re.search(
        r"\b(?:with|and|beside|next to) (?:\w+ )?(?:friend|partner|colleague|coworker|sibling|spouse)\b",
        t,
        re.I,
    ):
        return None, False
    # One named prompt abbreviation. Do not absorb a second subject.
    t, named = re.subn(r"\belizabeth holmes\b", "woman", t, flags=re.I)
    # Dropping an age before a noun like "brunette" leaves extra spaces.
    t = " ".join(t.split())
    people = individuals(scene)
    # If an optional vocabulary recognizes the name itself as a person,
    # ignore just those entries when checking for other sitters.
    other = [
        p for p in people if str(p.get("word", "")).lower() not in {"elizabeth", "holmes", "elizabeth holmes"}
    ]
    if named > 1 or (named and other):
        return None, False
    framing = portrait_framing(t, scene)
    if not framing and re.search(
        r"\b(?:of |a |an )(?:\w+ ){0,3}(?:brunette|blonde|redhead)\b(?! (?:hair|curls|beard|locks))", t, re.I
    ):
        framing = portrait_framing(re.sub(r"\b(?:brunette|blonde|redhead)\b", "person", t, flags=re.I), scene)
    if not framing:
        return None, False
    if not named and sum(e.get("count", 1) for e in people) > 1:
        if len({p.get("word") for p in people}) > 1:
            return None, False
        from ...understanding import parse

        # The scene counter interprets "a woman, fair skin" as a
        # festival of eight women. Mask that adjective only when it
        # belongs to a feature. Explicit groups still stay in the scene.
        narrow = SWATCH.sub(" ", t)
        if narrow == text or sum(p.get("count", 1) for p in individuals(parse(narrow, []))) != 1:
            return None, False
    return framing, bool(named)


def hand_pose(text):
    """A normal raised palm unless the prompt explicitly asks for the gag."""
    if re.search(r"\b(?:no|without) (?:a )?(?:raised )?hands?\b", text, re.I):
        return 0
    count = re.search(r"\b(five|seven|5|7)[ -]finger(?:s|ed)?\b", text, re.I)
    if count:
        return 7 if count[1].lower() in ("seven", "7") else 5
    if re.search(
        r"\b(?:(?:rais(?:e[ds]?|ing)|holding up|waving) (?:\w+ )?(?:hand|palm)|"
        r"(?:hand|palm) (?:up|raised)|raised (?:hand|palm)|high[ -]five)\b",
        text,
        re.I,
    ):
        return 5
    return 0


# Expand "a short, slightly upturned nose" into two independent local
# controls. Stop at a different noun so that hair and shirt colours cannot
# move an eye or change a nose. The original words still feed expression.
EYE_ALIASES = {"chestnut": "brown", "chocolate": "brown", "emerald": "green", "black": "dark"}
EYE_COLOR = r"chestnut|chocolate|emerald|black|blue|green|brown|hazel|grey|gray|amber|dark|red|purple|violet"
FEATURES = {
    "nose": r"wide|broad|big|large|narrow|slender|small|button|short|long|flat|round|rounded|bulbous|straight|roman|strong|prominent|aquiline|hooked|"
    r"upturned|snub|downturned|drooping|turned up|turned down",
    "eyes": r"wide set|close set|deep set|tired|sleepy|downturned|upturned|almond shaped|almond|hooded|round|large|big|small|narrow|"
    + EYE_COLOR,
    "brows": r"straight|arched|bushy|low|high|heavy|thick|thin|fine",
    "eyebrows": r"straight|arched|bushy|low|high|heavy|thick|thin|fine",
    "lashes": r"thick|thin|short|long",
    "eyelashes": r"thick|thin|short|long",
    "eyelids": r"short|long|heavy|thin|double|single",
    "lids": r"heavy|thin",
    "chin": r"short|long|wide|broad|strong|prominent|receding|small|pointed|narrow|delicate",
    "ears": r"small|delicate|tiny|large|big|prominent",
    "upper lip": r"short|long|thin|plump",
    "lower lip": r"short|long|thin|plump",
    "philtrum": r"short|long",
    "forehead": r"short|low|high|long",
    "lips": r"full|thick|thin|plump|red|scarlet|crimson|maroon|rose|pink|purple|black",
}
MODIFIERS = {
    noun: re.compile(r"\b((?:(?:" + terms + r"|slightly|very|and) ){1,6})" + noun + r"\b")
    for noun, terms in FEATURES.items()
}


def build_description(text):
    """Remove modifiers of local features before parsing the sitter's build.

    Leave 'large man' and 'thin woman' alone. In particular the seeded
    skeleton should survive adding heavy freckles or thin wire glasses.
    """
    text = re.sub(r"\bfreckled\b", "freckles", text)
    text = re.sub(r"\b(?:short|long|thin|plump) (?:upper|lower) lip\b", "lip", text)
    return re.sub(
        r"\b(?:slim|thin|slender|petite|heavy|fat|chubby|stocky|plump|large)[ -]+"
        r"(?=(?:(?:red|gold(?:en)?|silver|copper|black|white|dark|blue|brass|metal|thick|"
        r"grey|gray|brown|blond|blonde|salt-and-pepper|auburn|ginger|rimmed|wire|round|circular|"
        r"rimless|rectangular|wire-rimmed|oval|square|cat-eye|tinted|long|short|full)[ -]+){0,4}"
        r"(?:freckles|cheeks?|beard|stubble|moustache|mustache|goatee|glasses|spectacles|"
        r"eyeglasses|sunglasses|frames?|hoops?|eyeliner|brow|eyebrow|lip|lashes|hair|curls|braids?)\b)",
        "",
        text,
    )


def feature_phrases(text):
    """Return the remaining portrait words and each explicit local modifier."""
    rules = []

    def expand(match, noun):
        words = match[1]
        found = re.findall(r"\b(?:" + FEATURES[noun] + r")\b", words)
        rules.extend(f"{word} {noun}" for word in found)
        if noun == "eyes":
            color = re.findall(r"\b(?:" + EYE_COLOR + r")\b", words)
            if color:
                return EYE_ALIASES.get(color[-1], color[-1]) + " eyes"
        return noun

    text = re.sub(r"[, ]+", " ", text.lower())
    text = re.sub(r"\b(deep|close|wide|almond)-(set|shaped)\b", r"\1 \2", text)
    for noun, pattern in MODIFIERS.items():
        text = pattern.sub(lambda match: expand(match, noun), text)
    return text, " ".join(rules)


# A garment or a pair of glasses ends a colour phrase. Leave a
# separator even after the general tokenizer has removed the commas.
END_COLOR = re.compile(
    r"\b(?:eyes?|eyed|lipstick|eyebrows?|brows?|shirt|jacket|skin|complexion|glasses|spectacles|"
    r"scarf|coat|suit|blouse|top|dress|hoodie|sweater|turtle[ -]?neck|jumper|cardigan)\b"
)


# The two coats age independently. A silver beard shouldn't bleach
# the hair on top of the head, or the other way around.
MIXED = r"(?:salt[ -](?:and|&)[ -]pepper|gr[ae]ying|grizzled)"
COAT = r"(?:beard|stubble|moustache|mustache|goatee)"
SCALP = r"(?:hair|curls|locks|bob|braids|waves|buzz cut)"


def silvering(text):
    beard = bool(
        re.search(
            rf"\b{MIXED} (?:(?:long|short|thick|thin|full|curly|trimmed|heavy|light)[ -]){{0,2}}{COAT}\b",
            text,
            re.I,
        )
    )
    hair = (
        "mixed"
        if re.search(
            rf"\b{MIXED} (?:(?:long|short|thick|thin|dark|curly|wavy|coily|straight)[ -]){{0,2}}{SCALP}\b",
            text,
            re.I,
        )
        else None
    )
    if re.search(
        r"\b(?:(?:gr[ae]y(?:ing)?|silver|white) (?:at (?:the |his |her |their )?)?temples|silver sideburns)\b",
        text,
        re.I,
    ):
        hair = "temples"
    return hair, beard


def braid_sides(text, seed):
    """Use the sitter's left and right, consistent with winks and moles."""
    braid = re.search(r"\b(braids|braid|braided hair)\b", text, re.I)
    if not braid:
        return ()
    if braid[1].lower() == "braids":
        return (-1, 1)
    side = re.search(r"\b(left|right)(?: side)? (?:braid|shoulder)\b", text, re.I)
    if side:
        return (1,) if side[1].lower() == "left" else (-1,)
    return (1,) if seed % 2 else (-1,)


def hair_description(text):
    """Protect colour and length from neighbouring clothing and beard cues."""
    text = END_COLOR.sub("|", text)
    text = re.sub(r"\b(?:dark|light) (blonde?|brown|red|auburn|grey|gray)\b", r"\1", text)
    text = re.sub(r"\b(?:long|short)[ -]sleeve(?:s|d)?\b", "|", text)
    return re.sub(r"\b(?:long|short|full) (?:\w+ )?(?:beard|goatee|moustache|mustache)\b", "beard", text)


def expand_name(text):
    """An editable description of the editorial still, using ordinary words.

    Explicit subject, pose and wardrobe cues replace their own defaults.
    This shortcut never supplies geometry, a photograph or a private seed.
    """
    from ..face import parse_age, spec_from_text

    base = re.sub(r"\belizabeth holmes\b", "a woman", text, flags=re.I)
    base = re.sub(r"\b(?:a|the) a woman\b", "a woman", base, flags=re.I)
    from .photography import BACKDROP, NOIR

    t = BACKDROP.sub(" ", NOIR.sub(" ", base)).lower()
    from .direction import TORSO

    words = [base]
    if parse_age(t) is None and not re.search(r"\b(?:young|elderly|mature|old|teenage|teen)\b", t):
        words.append("33 years old")
    if spec_from_text(t).neutral and not re.search(
        r"\b(?:neutral|unsmiling|serious|expressionless|not smiling|no smile|frowning|without a smile|pouting)\b",
        t,
    ):
        words.append("a warm smile")
        if not re.search(r"\b(?:mouth|teeth|grin|smile|parted|closed lips|lips (?:closed|open))\b", t):
            words.append("showing her teeth")
    defaults = (
        ("fair skin", r"skin|complexion|skinned"),
        (
            "wavy blonde hair in a ponytail with a side part",
            r"hair|pony[ -]?tail|braids?|bun|bob|curls|bald|blonde?|brunette|redhead|haired",
        ),
        ("blue eyes", rf"(?:{EYE_COLOR})[ -](?:eyes|eyed)"),
        (
            "large round eyes",
            r"(?:small|large|narrow|almond|downturned|upturned|round|hooded|big)(?: \w+){0,2} eyes",
        ),
        (
            "intense gaze",
            r"gaze|stare|looking (?:up|down)|sleepy|closed|half.closed|wide.eyed|eyes (?:wide|shut)|squinting|wink|winking|laughing|surprised|shocked|angry|sad|unhappy|worried",
        ),
        ("arched brows", r"(?:eye)?brows?"),
        ("high cheekbones", r"cheekbones|round face"),
        ("long straight nose", r"nose"),
        (
            "square jaw, broad chin",
            r"(?:weak|broad|strong|narrow|wide|small|pointed|receding|square) chin|jaw|jawline",
        ),
        ("wide mouth", r"(?:small|narrow|wide|broad) mouth"),
        (
            "crimson lipstick",
            r"lipstick|(?:red|rose|scarlet|crimson|pink|black|purple|maroon|bare|natural) lips|barefaced|makeup",
        ),
        ("black turtleneck", r"sweater|shirt|dress|top|jacket|suit|coat|turtle[ -]?neck|jumper"),
        (
            "facing 3 degrees left",
            r"facing|turned|turning|angled|profile|three.quarters?|front|side view|straight.on|over (?:her |the )?shoulder",
        ),
        (
            "chin down 2 degrees",
            r"chin (?:up|down|raised|lowered|tilted|level|\d+)|level chin|looking (?:up|down)",
        ),
        ("head upright", r"head tilt(?:ed)?|tilted|leaning|tilting|upright|head level|no tilt"),
        ("shoulders turned 10 degrees right", r"shoulders?|body|torso"),
        ("looking at the camera", r"looking|gazing|glancing|eyes (?:to|left|right|up|down)"),
        (
            "light from the left",
            r"(?:light|lit|lighting|sunlight) (?:from|on|to)|(?:left|right)[ -](?:lit|lighting|light)|soft[ -]?box|lamp",
        ),
        (
            "press lighting",
            r"lighting|photo|daylight|soft[ -]?box|lamp|window light|neon|golden hour|editorial",
        ),
    )
    for phrase, replaces in defaults:
        if phrase == "press lighting" and (BACKDROP.search(base) or NOIR.search(base)):
            continue
        cues = TORSO.sub(" ", t) if phrase.startswith("facing") else t
        if not re.search(r"\b(?:" + replaces + r")\b", cues):
            words.append(phrase)
    return ", ".join(words)
