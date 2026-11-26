"""Find the writing in a prompt and the thing it is written on.

    'a wooden sign that says "OPEN"'            -> OPEN on the sign (carved into the wood)
    'a neon sign reading "Late Night Diner"'    -> neon tubes, night
    'a birthday cake with "Happy Birthday Mia" written on it' -> piped icing on the cake
    'a t-shirt that says hello'                 -> unquoted writing after says / reads / titled / with the word ...
    'a street sign for Elm Street'              -> "sign for" + Capitalised words
    'the word "love"'                           -> no carrier named -> a default sign

extract(text) runs before the main parser: it returns the prompt with the writing (and its lead-in / trailing
phrases) removed - so "reading", "says", "Monday" never become poses or objects - plus a list of text specs.
attach(scene, specs) runs after it: each spec goes onto the entity of its carrier noun (entity["attrs"]["text"]),
or a carrier entity is added. Prompts without writing are returned unchanged (parses stay bit-identical).
"""
import re

# carrier noun (last word or two of the noun phrase) -> carrier kind
CARRIERS = {
    "neon sign": "neon", "neon": "neon", "street sign": "street", "road sign": "street", "street name sign": "street",
    "sign": "sign", "signboard": "sign", "signpost": "sign", "placard": "sign", "plaque": "plaque", "shop sign": "sign",
    "banner": "banner", "flag": "banner", "billboard": "billboard", "poster": "poster", "flyer": "poster",
    "chalkboard": "chalkboard", "blackboard": "chalkboard", "menu board": "chalkboard", "menu": "chalkboard",
    "sandwich board": "chalkboard", "whiteboard": "whiteboard",
    "mug": "mug", "cup": "mug", "coffee cup": "mug", "teacup": "mug", "tumbler": "mug",
    "cake": "cake", "cupcake": "cake", "cookie": "cake",
    "book": "book", "novel": "book", "book cover": "book", "cover": "book", "notebook": "book", "journal": "book",
    "t shirt": "shirt", "tshirt": "shirt", "shirt": "shirt", "tee": "shirt", "hoodie": "shirt", "sweater": "shirt",
    "sweatshirt": "shirt", "jersey": "shirt",
    "storefront": "storefront", "shop": "storefront", "store": "storefront", "bakery": "storefront", "cafe": "storefront",
    "diner": "storefront", "restaurant": "storefront", "bar": "storefront", "pub": "storefront", "bookstore": "storefront",
    "gravestone": "gravestone", "tombstone": "gravestone", "headstone": "gravestone", "monument": "gravestone",
    "pillow": "generic", "cushion": "generic", "truck": "generic", "van": "generic", "bus": "generic", "bottle": "generic",
    "jar": "generic", "box": "generic", "door": "generic", "wall": "generic", "bag": "generic", "tote bag": "generic",
    "card": "card", "greeting card": "card", "birthday card": "card", "postcard": "card", "note": "card",
    "sticky note": "card", "letter": "card", "envelope": "card", "label": "card", "ticket": "card",
}
# rule: the material of the writing follows from what it is written on (overridden by explicit words)
KIND_MATERIAL = {"neon": "neon", "street": "reflective", "sign": "carved", "plaque": "engraved", "banner": "painted",
                 "billboard": "printed", "poster": "printed", "chalkboard": "chalk", "whiteboard": "marker", "mug": "printed",
                 "cake": "icing", "book": "printed", "shirt": "printed", "storefront": "painted", "gravestone": "engraved",
                 "card": "ink", "generic": "painted"}
KIND_FACE = {"neon": "sans", "street": "sans", "sign": "bold", "plaque": "serif", "banner": "bold", "billboard": "bold",
             "poster": "bold", "chalkboard": "hand", "whiteboard": "hand", "mug": "script", "cake": "script", "book": "serif",
             "shirt": "bold", "storefront": "serif", "gravestone": "serif", "card": "script", "generic": "bold"}
# rule: a carrier the prompt implies but does not name becomes this concept (only if registered)
KIND_CONCEPT = {"neon": "sign", "street": "sign", "sign": "sign", "plaque": "sign", "banner": "sign", "billboard": "sign",
                "poster": "poster", "chalkboard": "chalkboard", "whiteboard": "chalkboard", "mug": "cup", "cake": "cake",
                "book": "book", "shirt": "t shirt", "storefront": "sign", "gravestone": "sign", "card": "envelope",
                "generic": "sign"}
# rule: real proportions of the carrier as drawn (height in metres, width / height) - layout sizes it from these
KIND_INFO = {"neon": (1.0, 1.7), "street": (2.7, .85), "sign": (1.4, 1.2), "plaque": (.5, 1.4), "banner": (2.2, 2.4),
             "billboard": (6.0, 1.8), "poster": (.9, .72), "chalkboard": (1.15, .95), "whiteboard": (1.3, 1.45),
             "mug": (.1, 1.25), "cake": (.16, 1.3), "book": (.24, .72), "shirt": (.72, 1.05), "storefront": (4.2, 1.15),
             "gravestone": (1.0, .78), "card": (.16, .74), "generic": (1.4, 1.2)}

LEAD = {"that", "which", "says", "say", "said", "saying", "reads", "read", "reading", "spells", "spelling", "spelled",
        "spelt", "out", "shows", "showing", "displays", "displaying", "with", "bearing", "has", "having", "titled",
        "entitled", "called", "named", "labeled", "labelled", "marked", "printed", "written", "inscribed", "engraved",
        "carved", "stamped", "lettered", "featuring", "the", "word", "words", "text", "phrase", "title", "name",
        "letters", "number", "slogan", "message", "caption", "writing", "tagline", "and", "is", "embroidered", "stitched",
        "sewn", "piped", "painted", "chalked", "etched", "scrawled", "scribbled", "handwritten", "embossed", "burned"}
VERB_TRIG = r"(?:says|say|saying|reads|reading|read|spells|spelling|spelled out|spelling out|shows the words?|that reads|" \
            r"titled|entitled|labeled|labelled|marked|printed with|inscribed with|engraved with|carved with|stamped with|" \
            r"lettered with|bearing the words?|with the words?|with the text|with the phrase|with the slogan|with the message|" \
            r"the words?|the text|the phrase|the slogan)"
NAME_TRIG = r"(?:called|named|titled|entitled)"
STOP = {"on", "in", "at", "next", "near", "beside", "under", "below", "above", "behind", "with", "while", "that", "which",
        "hanging", "standing", "sitting", "lying", "against", "by", "from", "written", "painted", "printed", "carved",
        "engraved", "stitched", "embroidered", "piped", "glowing", "lit", "inside", "outside", "over", "across", "of",
        "into", "onto", "during", "is", "are", "and", "made"}
TRAIL_VERBS = r"(?:written|painted|printed|carved|engraved|stitched|embroidered|scrawled|spelled out|lettered|piped|" \
              r"drawn|etched|chalked|scribbled|stamped|inscribed|embossed|sewn|burned|glowing)"
TRAIL_PLACE = r"(?:on it|on top|on the top|on its side|on the side|on the front|on the cover|across it|across the front|" \
              r"across the top|along the side|in icing|in frosting|into it|on its front|on the board|on the wall|above it|" \
              r"over the door|above the door|on the awning)"
COLOR_WORDS = {"red", "blue", "green", "yellow", "orange", "purple", "pink", "white", "black", "gold", "golden", "silver",
               "brown", "grey", "gray", "cyan", "teal", "turquoise", "magenta", "violet", "navy", "cream", "neon"}
STYLE_NOUNS = r"(?:letters|lettering|letter|font|type|typeface|text|writing|script|icing|frosting|chalk|neon|ink|paint|" \
              r"capitals|caps|cursive|handwriting|calligraphy|marker|crayon|lights|thread|glitter)"
STYLE_ADJ = r"(?:big|large|small|tiny|bold|thick|thin|fancy|elegant|curly|cursive|handwritten|capital|block|uppercase|" \
            r"lowercase|serif|sans|serif|gothic|retro|vintage|glowing|shiny|sparkly|bright|dark|light|" + "|".join(COLOR_WORDS) + r")"



def _readact():
    """night knob (PYDRAW_EXP readact=0 restores the old reading-as-writing rule)"""
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("readact", "1") != "0"

def _style_from(words, spec, colors=True):
    """read writing-style words ("in red cursive letters", "handwritten", "in gold") into the spec"""
    w = " ".join(words).lower()
    for c in COLOR_WORDS:
        if colors and re.search(r"\b%s\b" % c, w) and c != "neon":
            spec["color"] = "gold" if c == "golden" else ("gray" if c == "grey" else c)
    if re.search(r"\b(cursive|script|calligraphy|fancy|elegant|curly)\b", w):
        spec["face"] = "script"
    if re.search(r"\b(handwritten|handwriting|scrawled|scribbled|marker|crayon)\b", w):
        spec["face"] = "hand"
    if re.search(r"\b(bold|block|thick|big|large)\b", w) and spec.get("face") not in ("script",):
        spec["face"] = "bold"
    if re.search(r"\b(serif|gothic|vintage|retro|classic)\b", w):
        spec["face"] = "serif"
    if re.search(r"\b(capital|capitals|caps|uppercase|block)\b", w):
        spec["case"] = "upper"
    if re.search(r"\blowercase\b", w):
        spec["case"] = "lower"
    for kw, mat in ((("neon", "neon"), ("glowing", "neon")) if colors else ()) + ( ("lights", "neon"), ("chalk", "chalk"), ("chalked", "chalk"),
                    ("icing", "icing"), ("frosting", "icing"), ("piped", "icing"), ("carved", "carved"), ("etched", "engraved"),
                    ("engraved", "engraved"), ("inscribed", "engraved"), ("embroidered", "embroidered"), ("stitched", "embroidered"),
                    ("sewn", "embroidered"), ("thread", "embroidered"), ("painted", "painted"), ("embossed", "embossed"),
                    ("gold", "gold"), ("golden", "gold"), ("burned", "carved"), ("printed", "printed"))[0 if colors else 0:]:
        if not colors and kw in ("gold", "golden"):
            continue
        if re.search(r"\b%s\b" % kw, w):
            spec["material"] = mat


def _carrier_before(text, pos):
    """nearest carrier noun ending before `pos` in the same clause -> (noun, kind) or None"""
    head = text[:pos].lower().replace("-", " ")
    head = re.split(r"[.;!?]", head)[-1]
    words = re.findall(r"[a-z]+", head)
    # rule: walk back over the lead-in ("that says", "with the word") to the noun phrase it belongs to
    best = None
    for i in range(len(words) - 1, -1, -1):
        for n in (3, 2, 1):
            if i - n + 1 < 0:
                continue
            ph = " ".join(words[i - n + 1:i + 1])
            if ph in CARRIERS:
                best = (ph, CARRIERS[ph])
                break
            if ph.endswith("s") and ph[:-1] in CARRIERS and n == 1:
                best = (ph[:-1], CARRIERS[ph[:-1]])
                break
        if best:
            if best[1] == "generic" and _lang_on("carrier"):
                # night wave (language): "a sign above a door that says X" - a real carrier a little further back wins
                # over a generic surface right before the verb
                for i2 in range(i - 1, max(-1, i - 7), -1):
                    for n2 in (2, 1):
                        ph2 = " ".join(words[max(0, i2 - n2 + 1):i2 + 1])
                        if ph2 in CARRIERS and CARRIERS[ph2] != "generic":
                            return (ph2, CARRIERS[ph2])
            return best
        if len(words) - i > 9:
            break
    return None


def _carrier_after(text, pos):
    tail = text[pos:].lower().replace("-", " ")
    words = re.findall(r"[a-z]+", tail)[:4]
    for i in range(len(words)):
        for n in (3, 2, 1):
            ph = " ".join(words[i:i + n])
            if len(words[i:i + n]) == n and ph in CARRIERS:
                return (ph, CARRIERS[ph])
    return None


def _trailing(text, pos, spec):
    """consume ' written on it', ' in red letters', ' in pink icing' after the writing; returns the new end"""
    end = pos
    while True:
        m = re.match(r"\s*,?\s*(?:" + TRAIL_VERBS + r")(?:\s+(?:in|with)\s+(?:" + STYLE_ADJ + r"\s+){0,3}" + STYLE_NOUNS + r")?"
                     r"(?:\s+" + TRAIL_PLACE + r")?", text[end:], re.I)
        if m and m.group(0).strip(" ,"):
            _style_from(m.group(0).split(), spec)
            end += m.end()
            continue
        m = re.match(r"\s*,?\s*(?:in|with|using)\s+(?:(?:" + STYLE_ADJ + r")\s+){0,3}" + STYLE_NOUNS + r"\b", text[end:], re.I)
        if m:
            _style_from(m.group(0).split(), spec)
            end += m.end()
            continue
        m = re.match(r"\s*,?\s*(?:in|with)\s+(?:" + STYLE_ADJ + r")\b(?!\s+[a-z]+\s)", text[end:], re.I)
        if m and re.match(r"\s*(?:in|with)\s+(?:gold|golden|neon|cursive|chalk|bold|capitals)\b", m.group(0).strip(" ,"), re.I):
            _style_from(m.group(0).split(), spec)
            end += m.end()
            continue
        m = re.match(r"\s*,?\s*" + TRAIL_PLACE, text[end:], re.I)
        if m:
            end += m.end()
            continue
        return end


def _leadin_start(text, qs):
    """walk back over lead-in words before a quote; returns the start index of the lead-in"""
    i = qs
    while True:
        m = re.search(r"([A-Za-z]+)[\s,:]*$", text[:i])
        if not m or m.group(1).lower() not in LEAD:
            return i
        if m.group(1).lower() in ("the", "and", "is") and not re.search(r"(word|words|text|phrase|title|name|says|reads)\s*$", text[:qs].lower()):
            return i
        i = m.start(1)


def _lang_on(rule):
    from ..language import on
    return on(rule)


def extract(text, trace=None):
    """-> (text with writing removed, [spec]). spec: text, kind, noun, material, face, color, case, span"""
    specs = []
    if not re.search(r'["“”]|\b(says|say|saying|reads|reading|spells|spelling|titled|entitled|called|named|'
                     r'labeled|labelled|the words?|the text|the phrase|menu|sign for|inscribed|engraved with|carved with)\b', text, re.I):
        return text, specs
    cuts = []
    # 1) quoted writing
    for m in re.finditer(r'"([^"]*)"|“([^”]*)”', text):
        s = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        if not s:
            continue
        spec = {"text": s, "quoted": True}
        a = _leadin_start(text, m.start())
        lead = text[a:m.start()].lower()
        _style_from(lead.split(), spec)
        b = _trailing(text, m.end(), spec)
        car = _carrier_before(text, a) or _carrier_after(text, b)
        spec["noun"], spec["kind"] = car if car else (None, None)
        cuts.append((a, b))
        specs.append(spec)
    # 2) unquoted writing after a trigger
    work = text
    for a, b in sorted(cuts, reverse=True):
        work = work[:a] + " " * (b - a) + work[b:]   # rule: blank the quoted parts, keep indices
    for m in re.finditer(r"\b(?:(?:that|which)\s+)?" + VERB_TRIG + r"\s+(?=[A-Za-z0-9])", work, re.I):
        rest = work[m.end():]
        toks = re.findall(r"[A-Za-z0-9'!?&$#%]+|[,.;:]", rest)
        words = []
        caps = bool(toks) and toks[0].isupper() and len(toks[0]) > 1
        for t in toks:
            if caps and t.isupper() and words and _lang_on("capsrun"):
                words.append(t)   # night wave: "DONT FORGET THE MILK" - an all-caps run is one piece of writing
                continue
            if t in ",.;:" or (t.lower() in STOP and words) or (t.lower() in ("a", "an", "the") and words):
                break
            words.append(t)
        if not words or (words[0].lower() in ("a", "an", "the") and len(words) == 1):
            continue
        if re.match(r"\s*(?:(?:that|which)\s+)?(?:reads|reading|read)\b", m.group(0), re.I) and words[0].lower() in STOP \
                and _lang_on("reading"):
            continue   # night wave (language): "a girl reading in her bedroom" - a preposition after reading is not writing
        if re.match(r"\s*(?:(?:that|which)\s+)?(?:reads|reading|read)\b", m.group(0), re.I) and not words[0][:1].isupper() \
                and not words[0][:1].isdigit() and not _carrier_before(work, m.start()) and _lang_on("reading"):
            continue   # night wave (language): "a fox reading a book", "a reading nook" = the activity, not writing
        trig = m.group(0).lower().split()
        if trig and trig[-1] == "reading" and re.search(r"\b(?:a|an|the|my|his|her|their|our)\s+$", work[:m.start()], re.I) and _readact():
            continue   # rule (night): "a reading lamp / reading glasses / a reading nook" - an adjective, not writing
        READABLE = {"book", "books", "newspaper", "newspapers", "magazine", "map", "letter", "comic", "comics", "novel",
                    "poem", "story", "stories", "storybook", "scroll", "manga", "paper", "note"}
        if trig and trig[-1] in ("read", "reads", "reading") and words[0].lower() in ("a", "an", "the", "his", "her", "its",
                                                                                   "their", "my", "some", "this") \
                and (not _carrier_before(work, m.start()) or any(w.lower() in READABLE for w in words[1:3])) and _readact():
            continue   # rule (night): "a girl reading a book" is the activity of reading, not writing that reads "a book"
        if m.group(0).lower().strip().endswith(("the word", "with the word")):
            words = words[:1]   # rule: "the word X" = one word
        endpos = m.end() + len(" ".join(words))
        # find where those words end in the original text
        mm = re.match(r"\s*" + r"\W+".join(re.escape(w) for w in words), rest)
        endpos = m.end() + (mm.end() if mm else len(" ".join(words)))
        spec = {"text": " ".join(words), "quoted": False}
        b = _trailing(work, endpos, spec)
        car = _carrier_before(work, m.start()) or _carrier_after(work, b)
        spec["noun"], spec["kind"] = car if car else (None, None)
        cuts.append((m.start(), b))
        specs.append(spec)
    # 3) names: "a book called Ocean Tales", "a bakery named Sweet Crumbs" (carrier must precede, words Capitalised)
    for m in re.finditer(r"\b" + NAME_TRIG + r"\s+((?:[A-Z0-9][\w'&!]*\s*)+)", work):
        if any(a <= m.start() < b for a, b in cuts):
            continue
        car = _carrier_before(work, m.start())
        if not car:
            continue   # rule: "a cat named Tom" names the cat, it is not writing
        spec = {"text": m.group(1).strip(), "quoted": False, "noun": car[0], "kind": car[1]}
        b = _trailing(work, m.end(), spec)
        cuts.append((m.start(), b))
        specs.append(spec)
    # 4) "a street sign for Elm Street"
    for m in re.finditer(r"\bsign\s+for\s+((?:[A-Z0-9][\w'&]*\s*)+)", work):
        if any(a <= m.start() < b for a, b in cuts):
            continue
        car = _carrier_before(work, m.start() + 4)
        spec = {"text": m.group(1).strip(), "quoted": False, "noun": car[0] if car else "sign", "kind": car[1] if car else "street"}
        if spec["kind"] == "sign" and re.search(r"\b(street|avenue|road|lane|drive|boulevard|st|ave|rd)\b", spec["text"], re.I):
            spec["kind"] = "street"   # rule: a sign for a street name is a street sign
        cuts.append((m.start() + 4, m.end()))
        specs.append(spec)
    # 5) a menu with no writing given gets a menu
    if not specs and re.search(r"\bmenu\b", text, re.I):
        car = _carrier_before(text, re.search(r"\bmenu\b", text, re.I).end())
        specs.append({"text": "MENU\nCoffee $3\nTea $2\nCake $4", "quoted": False, "noun": car[0] if car else "menu",
                      "kind": "chalkboard" if not car or car[1] in ("chalkboard", "sign") else car[1], "invented": True,
                      "align": "left"})
    if not specs:
        return text, specs
    for sp in specs:
        if sp.get("kind") == "neon" and not sp.get("color"):
            # rule: "a blue neon sign" - the colour of a neon sign is the colour of its tubes
            m = re.search(r"\b(" + "|".join(sorted(COLOR_WORDS - {"neon"})) + r")\s+neon\b", text, re.I)
            if m:
                c = m.group(1).lower()
                sp["color"] = "gold" if c == "golden" else ("gray" if c == "grey" else c)
        if sp.get("noun"):
            # rule: style words in the carrier's own noun phrase ("a handwritten note", "an embroidered pillow")
            # describe the writing too (colour words there colour the carrier, not the ink)
            m = re.search(r"((?:[A-Za-z]+[\s-]+){0,3})" + re.escape(sp["noun"].split()[-1]), text, re.I)
            if m:
                before = dict(sp)
                _style_from(m.group(1).split(), sp, colors=False)
    out = text
    for a, b in sorted(cuts, reverse=True):
        out = out[:a] + " " + out[b:]
    out = re.sub(r"\s+", " ", out).strip()
    lowfull = text.lower()
    for sp in specs:
        # rule: writing with no carrier named goes on a sign (a neon sign if the prompt says neon)
        k = sp["kind"] or ("neon" if re.search(r"\bneon\b", lowfull) else "sign")
        sp["kind"] = k
        if re.search(r"\bwhiteboard\b", lowfull) and k == "chalkboard":
            sp["kind"] = k = "whiteboard"
        sp.setdefault("material", KIND_MATERIAL[k])
        if k == "sign" and sp.get("material") == "carved" and not re.search(r"\b(wood|wooden|carved|rustic|log|timber|oak|pine)\b", lowfull):
            sp["material"] = "painted"   # rule: only wooden signs are carved by default; others are painted
        if k == "neon":
            sp["material"] = "neon"
        sp.setdefault("face", KIND_FACE[k])
        if sp["material"] == "neon" and sp["face"] in ("bold", "serif"):
            sp["face"] = "sans"   # rule: neon tubes are single strokes; contrast faces do not bend in glass
        if sp["material"] == "chalk" and sp["face"] in ("bold",):
            sp["face"] = "hand"
        if trace is not None:
            trace.append("typography: writing %r on %s (%s, %s %s)" % (sp["text"], sp.get("noun") or "a default " + k,
                                                                      k, sp["material"], sp["face"]))
    return out, specs


def attach(scene, specs, trace):
    """put each spec on its carrier entity; add a carrier when the prompt names none"""
    if not specs:
        return
    from ..registry import CONCEPTS
    ents = scene["entities"]
    for sp in specs:
        k = sp["kind"]
        target = None
        noun = (sp.get("noun") or "").split()
        if noun:
            for i, e in enumerate(ents):
                ew = (e.get("word") or e["concept"]).replace("-", " ").split()
                if noun[-1] in ew or noun[-1].rstrip("s") in [w.rstrip("s") for w in ew] or \
                        (k == "mug" and e["concept"] == "cup") or (k == "shirt" and e["concept"] == "t shirt") or \
                        (k == "book" and e["concept"] == "book") or (k == "cake" and e["concept"] in ("cake", "cupcake")) or \
                        (k == "chalkboard" and e["concept"] == "chalkboard"):
                    target = i
                    break
        if target is None:
            for i, e in enumerate(ents):
                if KIND_CONCEPT.get(k) == e["concept"]:
                    target = i
                    break
        if target is None:
            c = KIND_CONCEPT.get(k, "sign")
            if c not in CONCEPTS:
                c = "sign"
            ents.append({"concept": c, "word": sp.get("noun") or ("neon sign" if k == "neon" else "sign"), "count": 1,
                         "color": None, "shade": 1.0, "size": 1.0, "pose": None, "facing": None, "color_explicit": False})
            target = len(ents) - 1
            trace.append("typography: added a %s to carry %r" % (c, sp["text"]))
        e = ents[target]
        at = e.setdefault("attrs", {})
        if at.get("text"):
            at["text"]["text"] += "\n" + sp["text"]
        else:
            at["text"] = dict(sp)
        at["text"]["entity"] = target
        h, a = KIND_INFO.get(k, KIND_INFO["generic"])
        if k in KIND_INFO and k != "generic":
            e["info_override"] = {"height": h, "aspect": a}
        if k == "neon":
            if scene.get("style") == "neon":
                scene["style"] = None   # rule: a neon SIGN is an object at night, not the whole picture in neon style
            if scene.get("art") == "neon":
                scene["art"] = None
            scene["time"] = "night"
        trace.append("typography: %r -> entity %d (%s)" % (sp["text"], target, e["concept"]))
    scene["texts"] = [e["attrs"]["text"] for e in ents if (e.get("attrs") or {}).get("text")]
    if len(ents) == 1 and ents[0]["count"] == 1 and not scene.get("framing") and not scene["relations"]:
        # rule: a lone carrier of writing is framed close, so the writing is big enough to read
        scene["framing"] = "close"
        scene["text_close"] = True   # (pydraw3d lets its own camera director frame it: a 3D close-up crops tall carriers)
        trace.append("typography: lone carrier -> close-up")
