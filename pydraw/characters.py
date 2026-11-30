"""Characters (wave 12): expressions, wearables, anthropomorphic animals and cute / chibi proportions.

A parser post-pass (apply, hooked at the end of understanding.parse) turns the scene's creature entities into
CHARACTER specs that both renderers read:

  entity["expression"]        happy sad angry surprised sleepy scared laughing winking crying (+ the parser's shouting)
  entity["attrs"]["wear"]     [{"item": hat | glasses | bowtie | tie | scarf | cape | apron | jacket | shirt | dress |
                                robe | vest | overalls | backpack | headphones, "style": ..., "color": rgb or None}]
                              worn ENTITIES (a hat, a bow tie, the parser's "t shirt" stand-in for a suit / costume /
                              apron) are absorbed into their wearer (entity["worn_on"] = wearer), so a wearer draws its
                              own clothes on its own anchors (head top, eyes, neck, torso, back)
  entity["attrs"]["anthro"]   True: the animal stands on its hind legs, has arms and hands (clothes, roles, playing an
                              instrument, reading, holding with paws, "mascot", "anthropomorphic")
  entity["attrs"]["chibi"]    True: big head, short body, big eyes (cute / kawaii / chibi / mascot / adorable)
  entity["attrs"]["char"]     the drawing mode: "biped" (anthro), "sit" (an animal shown as a character, facing
                              the viewer: it has a face to read or clothes to wear), or None (the normal model)

look(concept, color) describes a species for the character drawers (fur, ears, snout, markings, tail ...), read from
the 3D generator families' taxon parameters (WordNet is-a), so every mammal / bird / frog gets a character.
Rules only; no learned anything.
"""
import re

EXPR_WORDS = {
    "happy": "happy", "smiling": "happy", "smile": "happy", "grinning": "happy", "joyful": "happy", "cheerful": "happy",
    "glad": "happy", "delighted": "happy", "excited": "happy", "friendly": "happy",
    "sad": "sad", "unhappy": "sad", "gloomy": "sad", "lonely": "sad", "sorrowful": "sad", "depressed": "sad", "melancholy": "sad",
    "angry": "angry", "furious": "angry", "mad": "angry", "grumpy": "angry", "annoyed": "angry", "fierce": "angry", "cranky": "angry",
    "surprised": "surprised", "shocked": "surprised", "astonished": "surprised", "amazed": "surprised", "startled": "surprised",
    "sleepy": "sleepy", "tired": "sleepy", "drowsy": "sleepy", "yawning": "sleepy", "exhausted": "sleepy",
    "scared": "scared", "frightened": "scared", "afraid": "scared", "terrified": "scared", "nervous": "scared", "fearful": "scared",
    "laughing": "laughing", "giggling": "laughing",
    "winking": "winking", "wink": "winking", "winks": "winking",
    "crying": "crying", "sobbing": "crying", "weeping": "crying", "tearful": "crying",
}
CUTE_WORDS = {"cute", "kawaii", "chibi", "mascot", "adorable", "cuddly", "cutesy"}
ANTHRO_WORDS = {"anthropomorphic", "humanoid", "bipedal", "mascot", "anthro"}
# role word -> the kit an animal wears for it (people draw their own roles)
ROLE_KIT = {
    "chef": [("hat", "chef", (250, 250, 248)), ("apron", None, (250, 250, 248))],
    "baker": [("hat", "chef", (250, 250, 248)), ("apron", None, (250, 250, 248))],
    "cook": [("hat", "chef", (250, 250, 248)), ("apron", None, (250, 250, 248))],
    "wizard": [("hat", "wizard", (70, 60, 170)), ("robe", None, (70, 60, 170))],
    "witch": [("hat", "witch", (40, 34, 50)), ("robe", None, (40, 34, 50))],
    "king": [("hat", "crown", (240, 195, 60)), ("cape", None, (175, 30, 45))],
    "queen": [("hat", "crown", (240, 195, 60)), ("cape", None, (120, 50, 150))],
    "prince": [("hat", "crown", (240, 195, 60)), ("jacket", None, (50, 90, 175))],
    "princess": [("hat", "tiara", (240, 195, 60)), ("dress", None, (242, 140, 190))],
    "pirate": [("hat", "pirate", (35, 30, 34)), ("scarf", None, (200, 40, 45))],
    "cowboy": [("hat", "cowboy", (140, 90, 50)), ("scarf", None, (200, 45, 45))],
    "sheriff": [("hat", "cowboy", (140, 90, 50)), ("vest", None, (120, 80, 45))],
    "detective": [("hat", "fedora", (120, 95, 70)), ("jacket", "coat", (170, 140, 100))],
    "superman": [("cape", None, (210, 35, 40)), ("shirt", None, (50, 90, 200))],
    "superhero": [("cape", None, (210, 35, 40)), ("shirt", None, (50, 90, 200))],
    "batman": [("cape", None, (35, 35, 40)), ("shirt", None, (60, 60, 66))],
    "business": [("jacket", "suit", (45, 48, 58)), ("tie", None, (190, 35, 45))],
    "businessman": [("jacket", "suit", (45, 48, 58)), ("tie", None, (190, 35, 45))],
    "doctor": [("jacket", "labcoat", (248, 248, 246))],
    "scientist": [("jacket", "labcoat", (248, 248, 246)), ("glasses", None, None)],
    "police": [("hat", "cap", (35, 45, 90)), ("jacket", None, (45, 70, 140))],
    "firefighter": [("hat", "helmet", (210, 40, 35)), ("jacket", None, (225, 180, 40))],
    "astronaut": [("shirt", "spacesuit", (240, 240, 240))],
    "sailor": [("hat", "sailor", (250, 250, 250)), ("shirt", None, (250, 250, 250)), ("scarf", None, (40, 50, 110))],
    "farmer": [("hat", "straw", (225, 195, 120)), ("overalls", None, (60, 95, 160))],
    "student": [("backpack", None, (200, 60, 50))],
    "explorer": [("hat", "straw", (200, 175, 120)), ("backpack", None, (120, 95, 60))],
    "santa": [("hat", "santa", (210, 35, 40)), ("jacket", None, (210, 35, 40))],
    "clown": [("hat", "party", (240, 200, 40)), ("bowtie", None, (220, 40, 50))],
    "ninja": [("hat", "headband", (35, 32, 36)), ("shirt", None, (35, 32, 36))],
    "knight": [("hat", "helmet", (190, 192, 200)), ("shirt", "armor", (190, 192, 200))],
    "graduate": [("hat", "grad", (30, 30, 36))],
    "dancer": [("dress", "tutu", (242, 160, 200))],
    "ballerina": [("dress", "tutu", (242, 160, 200))],
    "rockstar": [("jacket", None, (35, 32, 36)), ("glasses", "sun", None)],
    "gentleman": [("hat", "top", (30, 28, 32)), ("bowtie", None, (30, 28, 32)), ("jacket", "suit", (45, 48, 58))],
    "painter": [("hat", "beret", (180, 40, 50)), ("apron", None, (240, 235, 220))],
    "artist": [("hat", "beret", (180, 40, 50)), ("apron", None, (240, 235, 220))],
    "musician": [("hat", "fedora", (40, 38, 44))],
    "magician": [("hat", "top", (30, 28, 32)), ("cape", None, (35, 30, 40)), ("bowtie", None, (200, 40, 45))],
    "vampire": [("cape", None, (30, 26, 32))],
    "nurse": [("hat", "nurse", (250, 250, 250)), ("shirt", None, (120, 200, 205))],
    "soldier": [("hat", "helmet", (100, 112, 62)), ("shirt", None, (100, 112, 62))],
}
HAT_STYLE = {"top": "top", "tophat": "top", "wizard": "wizard", "wizards": "wizard", "witch": "witch", "witches": "witch",
             "party": "party", "birthday": "party", "chef": "chef", "chefs": "chef", "toque": "chef", "baseball": "cap",
             "cap": "cap", "caps": "cap", "trucker": "cap", "cowboy": "cowboy", "stetson": "cowboy", "straw": "straw", "sun": "straw",
             "santa": "santa", "christmas": "santa", "beanie": "beanie", "woolly": "beanie", "wool": "beanie", "winter": "beanie",
             "knit": "beanie", "knitted": "beanie", "bobble": "beanie", "pirate": "pirate", "tricorn": "pirate", "bowler": "bowler",
             "derby": "bowler", "fedora": "fedora", "trilby": "fedora", "detective": "fedora", "graduation": "grad", "mortarboard": "grad",
             "beret": "beret", "sombrero": "sombrero", "helmet": "helmet", "crown": "crown", "tiara": "tiara", "sailor": "sailor",
             "nurse": "nurse", "headband": "headband", "jester": "party", "propeller": "cap"}
# garment kind (parser GARMENTS) -> wearable item for a character that is not a person
GARMENT_ITEM = {"suit": ("jacket", "suit"), "jacket": ("jacket", None), "coat": ("jacket", "coat"), "labcoat": ("jacket", "labcoat"),
                "vest": ("vest", None), "cape": ("cape", None), "apron": ("apron", None), "shirt": ("shirt", None),
                "sweater": ("shirt", "sweater"), "dress": ("dress", None), "tutu": ("dress", "tutu"), "robe": ("robe", None),
                "overalls": ("overalls", None), "spacesuit": ("shirt", "spacesuit"), "armor": ("shirt", "armor"),
                "uniform": ("jacket", None), "outfit": ("shirt", None), "costume": ("shirt", None), "jeans": ("overalls", None),
                "pants": ("overalls", None)}
# garments that make an animal stand up like a person (a cape or a scarf alone does not)
ANTHRO_GARMENTS = {"jacket", "shirt", "dress", "robe", "vest", "overalls", "apron"}
HOLD_VERBS = {"holding", "holds", "hold", "playing", "plays", "strumming", "reading", "reads", "waving", "waves", "cheering",
              "drinking", "sipping", "dancing", "dances", "painting", "juggling", "cooking", "typing", "pointing", "hugging", "carrying"}
INSTRUMENTS = {"guitar", "violin", "cello", "drum", "drums", "flute", "trumpet", "saxophone", "piano", "ukulele", "banjo",
               "harp", "accordion", "clarinet", "trombone", "harmonica", "microphone", "keyboard", "tuba", "bass"}
PAW_FAMILIES = {"quadruped", "primate", "frog", "bird", "lizard", "turtle", "dinosaur", "pinniped"}
NO_CHAR_POSES = {"running", "swimming", "flying", "sleeping", "lying", "jumping", "crawling", "grazing", "hanging", "rearing",
                 "howling", "walking", "perched", "coiled", "riding", "upright"}


DET_WALK = {"a", "the", "her", "his", "their", "my", "our", "its"}
HUG_VERBS = {"hugging", "hugs", "hug", "cuddling", "cuddles", "embracing", "embraces", "snuggling", "snuggles"}
GIVE_VERBS = {"handing", "hands", "giving", "gives", "passing", "passes", "offering", "offers"}
DANCE_VERBS = {"dancing", "dances", "dance", "waltzing", "waltzes"}
MAIL_WORDS = {"mail", "letters", "letter", "post", "parcels", "parcel", "packages", "package", "newspapers"}
MAIL_ROLES = {"mailman", "postman", "postwoman", "mailwoman", "courier"}


def _activity_props(scene, ents, toks, pos, crea, trace):
    """rule (night, props): an activity verb puts its tool in the hands - knitting = needles + yarn (sitting), stirring
    a pot = a long ladle into it, delivering mail (or a postman) = a satchel, a cap and a letter held up. People get a
    hand prop; animals stand up as characters with the satchel / cap and hold the letter."""
    for i, t in enumerate(toks):
        kind = None
        if t in ("knitting", "knits", "knit"):
            kind = "knitting"
        elif t in ("stirring", "stirs", "stir"):
            kind = "ladle"
        elif t in ("fishing", "fishes", "angling"):
            kind = "rod"
        elif t == "pillow" and i + 1 < len(toks) and toks[i + 1] in ("fight", "fights", "fighting"):
            kind = "pillow"
        elif t in ("blowing", "blows", "blow") and any(w in ("bubbles", "bubble") for w in toks[i + 1:i + 4]):
            kind = "bubbles"
        elif t in ("lasso", "lassoing", "lassos", "lariat"):
            kind = "lasso"
        elif t in ("kicking", "kicks", "kick") and any(w in ("ball", "football", "soccer") for w in toks[i + 1:i + 4]):
            kind = "kick"
        elif t in ("jumping", "skipping") and i + 1 < len(toks) and toks[i + 1] == "rope":
            kind = "jumprope"
        elif t in ("climbing", "climbs", "climb"):
            kind = "climb"
        elif t == "yoga" or t in ("meditating", "meditates"):
            kind = "yoga" if t == "yoga" else "meditate"
        elif t in ("paper",) and i + 1 < len(toks) and toks[i + 1] in ("airplane", "plane", "aeroplane"):
            kind = "paperplane"
        elif t in ("picnic", "picnicking"):
            kind = "picnic"
        elif t in ("delivering", "delivers", "deliver", "carrying", "bringing") and any(w in MAIL_WORDS for w in toks[i + 1:i + 3]):
            kind = "mail"
        elif t in MAIL_ROLES:
            kind = "mail"
        elif t in ("pipe", "pipes") and _night_on("ppipe") and i > 0 and toks[i - 1] in ("a", "his", "her", "the", "smoking", "smokes") \
                and any(w in ("with", "smoking", "smokes") for w in toks[max(0, i - 3):i]):
            kind = "pipe"
        if kind is None:
            continue
        prv = [k for k in crea if pos[k] is not None and pos[k] <= i]
        if not prv:
            continue
        k = max(prv, key=lambda k: pos[k])
        if kind in ("lasso", "bubbles", "rod"):   # tools people use: the nearest PERSON before (not the horse)
            pp = [j for j in prv if ents[j]["concept"] == "person"]
            k = max(pp, key=lambda j: pos[j]) if pp else k
        e = ents[k]
        at = e.setdefault("attrs", {})
        person = e["concept"] == "person"
        if kind == "pipe":
            # rule (wave 14 figures2, ppipe): "an old sailor with a pipe" / "a man smoking a pipe" = a tobacco pipe in his
            # mouth (the word made a giant grey canister beside him); the pipe entity is worn = drawn by its wearer
            if not person:
                continue
            at["prop"] = "pipe"
            for j, e2 in enumerate(ents):
                if j != k and (e2.get("word") == "pipe" or e2["concept"] == "pipe" or "host=pipe" in str(e2["concept"])) and e2.get("worn_on") is None:
                    e2["worn_on"] = k
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if j not in (a_, b_)]
            trace.append("characters: %s smokes a pipe" % e.get("word", "person"))
            continue
        if kind == "pillow":
            # rule (night): a pillow fight = everyone swings a pillow overhead, face to face, feathers flying
            ppl = [j for j in crea if ents[j]["concept"] == "person"]
            for j in ppl:
                ents[j].setdefault("attrs", {})["prop"] = "pillow"
                ents[j]["expression"] = ents[j].get("expression") or "laughing"
            for j, e2 in enumerate(ents):
                if e2["concept"] in ("pillow", "cushion") and ppl:
                    e2["worn_on"] = ppl[0]
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if j not in (a_, b_)]
                    scene["relations"].append((ppl[0], "wearing", j))
            if len(ppl) >= 2 or (ppl and ents[ppl[0]].get("count", 1) >= 2):
                a_, b_ = (ppl[0], ppl[1]) if len(ppl) >= 2 else (ppl[0], ppl[0])
                for x_, o_ in ((a_, b_), (b_, a_)):
                    ents[x_]["attrs"]["inter"] = {"kind": "argue", "with": o_, "lead": x_ == a_}
            trace.append("characters: pillow fight (%d people)" % len(ppl))
            continue
        if kind in ("kick", "jumprope", "climb", "yoga", "meditate", "paperplane") and person:
            if kind == "kick":
                e["pose"] = "kicking"
                ball = next((j for j in range(len(ents)) if ents[j]["concept"] == "ball" and pos[j] is not None and pos[j] > i), None)
                if ball is not None:
                    at["kick"] = ball
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if ball not in (a_, b_)]
            elif kind == "jumprope":
                e["pose"] = "jumping"
                at["prop"] = "jumprope"
            elif kind == "climb":
                tr_ = next((b_ for a_, r_, b_ in scene["relations"] if a_ == k and "tree" in ents[b_]["concept"]), None)
                if tr_ is not None:
                    e["pose"] = "climbing"
                    at["climb"] = tr_
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if not (a_ == k and b_ == tr_)]
                    scene["relations"].append((k, "next_to", tr_))
            elif kind == "yoga":
                e["pose"] = "yoga"
            elif kind == "meditate":
                e["pose"] = "meditating"
            else:
                at["prop"] = "paperplane"
                if e.get("pose") == "flying":
                    e["pose"] = None
            for j, e2 in enumerate(ents):   # the rope / the paper airplane are the drawn prop
                w2 = (e2.get("word") or e2["concept"]).split()
                if j != k and ((kind == "jumprope" and w2[-1:] == ["rope"]) or (kind == "paperplane" and e2["concept"] == "airplane"
                                                                              and "paper" in toks)):
                    e2["worn_on"] = k
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if j not in (a_, b_)]
                    scene["relations"].append((k, "wearing", j))
            trace.append("characters: %s %s (activity)" % (e["concept"], kind))
            continue
        if kind == "picnic":
            ppl = [j for j in crea if ents[j]["concept"] == "person"]
            for j in ppl:
                ents[j]["pose"] = "sitting"
                ents[j].setdefault("attrs", {})["picnic"] = True
            if ppl and not any(e2["concept"] == "basket" for e2 in ents):
                from .registry import CONCEPTS as _C
                if "basket" in _C:
                    ents.append({"concept": "basket", "word": "picnic basket", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                 "pose": None, "facing": None, "implicit": True})
            trace.append("characters: picnic (%d people sit on a blanket)" % len(ppl))
            continue
        if kind in ("bubbles", "lasso"):
            if person:
                at["prop"] = kind
                for j, e2 in enumerate(ents):   # the named lasso / bubbles are the drawn prop (a lasso was a grey box)
                    if j != k and (e2.get("word") or e2["concept"]).split()[-1:] in (["lasso"], ["lariat"], ["bubbles"], ["bubble"]):
                        e2["worn_on"] = k
                        scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if j not in (a_, b_)]
                        scene["relations"].append((k, "wearing", j))
            trace.append("characters: %s %s (activity prop)" % (e["concept"], kind))
            continue
        if kind == "rod":
            # "a boy and his grandfather fishing": every person of the and-group fishes
            grp_ = [k] + [j for j in prv if j != k and ents[j]["concept"] == "person" and "and" in toks[pos[j]:pos[k]]]
            for j in grp_:
                if ents[j]["concept"] == "person":
                    ents[j].setdefault("attrs", {})["prop"] = "rod"
            trace.append("characters: %s fishing (rod)" % ", ".join(ents[j]["concept"] for j in grp_))
            continue
        if kind == "knitting":
            if person:
                at["prop"] = "knitting"
                e["pose"] = "sitting"
                for j, (a_, r_, b_) in enumerate(scene["relations"]):
                    if a_ == k and r_ in ("in_a", "in") and "chair" in ents[b_]["concept"]:
                        scene["relations"][j] = (a_, "on", b_)   # "knitting in a rocking chair" sits ON it
        elif kind == "ladle":
            if person:
                at["prop"] = "ladle"
                pot = next((j for j, e2 in enumerate(ents) if j != k and (e2["concept"] in ("cauldron", "pot", "pan", "bowl", "soup")
                                                                       or (e2.get("word") or "").split()[-1:] in (["cauldron"], ["pot"]))), None)
                if pot is not None:
                    at["stir"] = pot
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if not ({a_, b_} == {k, pot})]
                    scene["relations"].append((k, "next_to", pot))
        elif (kind == "mail" or not _night_on("mailonly")) and _night_on("birdmail") and family_of(e["concept"]) == "bird":
            # (night characters 2, birdmail; critic C24): "an owl delivering a letter" = the bird flies with the letter
            # in its beak (it was dressed as a mail carrier - cap and satchel on an owl)
            from .registry import CONCEPTS as _CM
            env = next((j for j, e2 in enumerate(ents) if j != k and (e2["concept"] in ("envelope", "letter", "mail") or
                        (e2.get("word") or "").split()[-1:] in [[w] for w in MAIL_WORDS])), None)
            if env is None and "envelope" in _CM:
                ents.append({"concept": "envelope", "word": "letter", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "implicit": True})
                env = len(ents) - 1
            if env is not None:
                ents[env]["concept"] = "envelope" if "envelope" in _CM else ents[env]["concept"]
                scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if env not in (a_, b_)]
                scene["relations"].append((k, "holding", env))
            if e.get("pose") in (None, "standing", "perched"):
                e["pose"] = "flying"
        elif kind == "mail" or not _night_on("mailonly"):   # night characters 3: only mail dresses as a mail carrier (a goat climbing a mountain got cap + satchel)
            wear = at.setdefault("wear", [])
            if not any(w["item"] == "satchel" for w in wear):
                wear.append({"item": "satchel", "style": None, "color": (125, 82, 45)})
            if not any(w["item"] == "hat" for w in wear):
                wear.append({"item": "hat", "style": "cap", "color": (40, 70, 150)})
            if not person:
                at["anthro"] = True
            at["prop"] = "letter"
            for j, e2 in enumerate(ents):
                if j != k and (e2["concept"] in ("envelope", "letter", "mail") or (e2.get("word") or "").split()[-1:] in
                               [[w] for w in MAIL_WORDS]) and e2.get("worn_on") is None:
                    # the letters are the one in the hand and the ones in the satchel (they were giant envelopes on the road)
                    e2["worn_on"] = k
                    scene["relations"] = [(a_, r_, b_) for a_, r_, b_ in scene["relations"] if j not in (a_, b_)]
                    scene["relations"].append((k, "wearing", j))
        trace.append("characters: %s %s (activity prop)" % (e["concept"], kind))


TABLE_GAMES = {"chess": "chessboard", "checkers": "chessboard", "draughts": "chessboard", "backgammon": "chessboard",
               "dominoes": "chessboard"}
TABLE_DRINKS = {"tea", "coffee"}
TABLE_MEALS = {"dinner", "lunch", "breakfast", "supper", "brunch", "meal", "feast"}


def _table_scene(scene, ents, toks, pos, crea, trace):
    """rule (night, table): "two old friends playing chess", "a knight and a dragon having tea": the two sit at a
    table facing each other, the board / teapot + cups on it (the board used to be held up, the cup lay on the grass).
    Adds a dining table (unless one is named) and the things on it; marks the pair attrs["inter"] = table."""
    from .registry import CONCEPTS
    for i, t in enumerate(toks):
        item = None
        if t in ("playing", "play", "plays"):
            w = next((toks[j] for j in range(i + 1, min(len(toks), i + 4)) if toks[j] in TABLE_GAMES), None)
            item = TABLE_GAMES.get(w)
        elif t in ("having", "drinking", "sharing", "sipping", "enjoying") and any(toks[j] in TABLE_DRINKS for j in range(i + 1, min(len(toks), i + 3))):
            item = "tea"
        elif t in ("having", "eating", "sharing", "enjoying") and _night_on("meal2") and \
                any(toks[j] in TABLE_MEALS for j in range(i + 1, min(len(toks), i + 4))):
            item = "meal"   # night characters 2 (meal2): "a couple having dinner by candlelight" = two at a laid table
        if not item:
            continue
        anim = [k for k, e in enumerate(ents) if k in crea or CONCEPTS.get(e["concept"], {}).get("animal")
                or e["concept"] in ("robot", "teddy bear", "alien", "astronaut", "snowman")]
        prv = [k for k in anim if pos[k] is not None and pos[k] < i]
        if not prv:
            continue
        a = max(prv, key=lambda k: pos[k])
        grp = [k for k in prv if k != a and "and" in toks[pos[k]:pos[a]]]
        b = grp[-1] if grp else (a if ents[a].get("count", 1) >= 2 else None)
        if b is None or any((ents[k].get("attrs") or {}).get("inter") for k in (a, b)):
            continue
        tab = next((k for k, e in enumerate(ents) if e["concept"] in ("dining table", "table", "picnic table")), None)
        if tab is None:
            ents.append({"concept": "dining table", "word": "table", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                         "pose": None, "facing": None, "implicit": True})
            tab = len(ents) - 1
        things = []
        if item == "chessboard":
            old = next((k for k, e in enumerate(ents) if (e.get("word") or "").split()[-1:] in (["chess"], ["checkers"])
                        or e["concept"] in ("chess", "chessboard")), None)
            if old is not None and "chessboard" in CONCEPTS:
                ents[old]["concept"] = "chessboard"
                things.append(old)
            elif "chessboard" in CONCEPTS:
                ents.append({"concept": "chessboard", "word": "chessboard", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "implicit": True})
                things.append(len(ents) - 1)
        elif item == "meal":
            # a plate each (the named meal is one of them), a candle when it is candlelit / romantic
            ml = next((k for k, e in enumerate(ents) if e["concept"] in ("meal", "plate", "food")), None)
            if ml is not None:
                ents[ml]["count"] = 2
                things.append(ml)
            elif "plate" in CONCEPTS:
                ents.append({"concept": "plate", "word": "plate", "count": 2, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "implicit": True})
                things.append(len(ents) - 1)
            if set(toks) & {"candlelight", "candlelit", "candle", "candles", "romantic"} and "candle" in CONCEPTS:
                cd = next((k for k, e in enumerate(ents) if e["concept"] == "candle"), None)
                if cd is None:
                    ents.append({"concept": "candle", "word": "candle", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                 "pose": None, "facing": None, "implicit": True})
                    cd = len(ents) - 1
                things.append(cd)
        else:
            have = {e["concept"] for e in ents}
            for c in ("teapot", "cup"):
                if c in CONCEPTS and c not in have:
                    ents.append({"concept": c, "word": c, "count": 2 if c == "cup" else 1, "color": None, "shade": 1.0, "size": 1.0,
                                 "pose": None, "facing": None, "implicit": True})
                    things.append(len(ents) - 1)
            things += [k for k, e in enumerate(ents) if e["concept"] in ("cup", "tea", "teapot", "mug") and k not in things]
        rels = [(x, r, y) for x, r, y in scene["relations"] if not (x in (a, b) and y in things) and not (y in (a, b) and x in things)
                and not (x in things and r in ("on", "next_to", "above"))]
        for k in things:
            rels.append((k, "on", tab))
        for k in {a, b}:
            rels.append((k, "next_to", tab))   # pinned beside the table (a dragon does not fly off)
            if ents[k].get("pose") == "flying":
                ents[k]["pose"] = None
        scene["relations"] = rels
        for k, o in ((a, b), (b, a)):
            e = ents[k]
            at = e.setdefault("attrs", {})
            at["inter"] = {"kind": "table", "with": o, "lead": k == a, "table": tab, "things": list(things)}
            if at.get("action") in ("play", "drink", "carry"):
                at.pop("action", None)
            if e["concept"] == "person":
                e["pose"] = "sitting"
            elif family_of(e["concept"]) == "quadruped":
                e["pose"] = "sitting"   # a pet at the table sits up (drawn as the sitting character)
        trace.append("characters: %s and %s sit at a table (%s)" % (ents[a]["concept"], ents[b]["concept"] if b != a else "each other", item))
        return


ARGUE_VERBS = {"arguing", "argue", "argues", "fighting", "fight", "fights", "quarrelling", "quarreling", "bickering",
               "squabbling", "squabble", "squabbles", "tussling"}


def _interactions(scene, ents, toks, pos, crea, trace):
    """rule (night): a verb that two creatures do TOGETHER (hug, dance, hand something over) marks both with
    attrs["inter"] = {kind, with (the partner's entity index, itself for "two X"), lead}; the layout stage puts
    them in contact and the drawers pose arms / heads toward the partner. Animals that hug or dance stand up as
    characters (arms to hug with) unless their partner is a person (then they sit and get hugged); hugs are happy."""
    for i, t in enumerate(toks):
        kind = "hug" if t in HUG_VERBS else "give" if t in GIVE_VERBS else "dance" if t in DANCE_VERBS else \
            "argue" if t in ARGUE_VERBS else None
        if kind == "give" and _night_on("highfive") and any(toks[j] == "high" and j + 1 < len(toks) and toks[j + 1] in ("five", "fives")
                                                            for j in range(i + 1, min(len(toks), i + 6))):
            kind = None   # "giving each other a high five": the "high five" words carry it (not a hand-over)
        if t in ("holding", "hold", "holds") and i + 1 < len(toks) and toks[i + 1] in ("hands", "paws"):
            kind = "hands"
        elif _night_on("highfive") and (t in ("fiving", "fives", "highfiving", "highfive") or
                                        (t == "high" and i + 1 < len(toks) and toks[i + 1] in ("five", "fiving", "fives"))):
            kind = "hands"   # night characters 2 (highfive): a high five = the hands-together staging, palms up high
            if t == "high" and toks[i + 1] != "five" and toks[i + 1] != "fives":
                continue   # the "fiving" token right after carries it
        elif t in ("sharing", "share", "shares", "under") and any(w == "umbrella" for w in toks[i + 1:i + 4]) and _night_on("share"):
            kind = "share"
        elif t in ("walking", "walks", "walk") and i + 2 < len(toks) and toks[i + 1] in DET_WALK and toks[i + 2] in ("dog", "puppy", "dogs") \
                and _night_on("leash"):
            kind = "walk"
        elif t in ("reading", "reads", "read") and "to" in toks[i + 1:i + 6] and _night_on("readto"):
            kind = "readto"
        elif t in ("petting", "pets", "pet", "stroking", "strokes", "patting", "pats", "scratching", "brushing", "grooming") \
                and _night_on("petting"):
            kind = "pet"
        if kind is None and t in ("whispering", "whispers", "whisper") and _night_on("whisper"):
            kind = "whisper"   # night characters 3: one leans to the other's ear, a hand cupped at the mouth
        if kind is None:
            continue
        prv = [k for k in crea if pos[k] is not None and pos[k] < i]
        nxt = [k for k in crea if pos[k] is not None and pos[k] > i]
        if not prv:
            continue
        a = max(prv, key=lambda k: pos[k])
        b = None
        if kind == "walk":
            b = next((k for k in nxt if pos[k] <= i + 3), None)
        elif kind == "pet":
            b = next((k for k in nxt if pos[k] <= i + 4 and ents[k]["concept"] != "person"), None)
            if b is None or ents[a]["concept"] != "person":
                continue
        elif kind in ("hands", "share"):
            grp = [k for k in prv if k != a and "and" in toks[pos[k]:pos[a]]]
            b = grp[-1] if grp else None
            if b is None and t in ("fiving", "fives", "highfiving", "high", "highfive"):
                b = next((k for k in nxt if pos[k] <= i + 4), None)   # "a bear high-fiving a raccoon"
        elif kind == "whisper":
            b = next((k for k in nxt if "to" in toks[i:pos[k]] or "in" in toks[i:pos[k]]), None)
            if b is None:
                grp = [k for k in prv if k != a and "and" in toks[pos[k]:pos[a]]]
                b = grp[-1] if grp else None
            if b is not None:
                # the secret / words are not things to draw
                scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if not ({x_, y_} == {a, b})]
        elif kind == "give":
            b = next((y for x, r, y in scene["relations"] if x == a and r == "toward" and y in crea), None)
            if b is None:
                b = next((k for k in nxt if "to" in toks[i:pos[k]]), None)
        elif kind == "hug":
            b = min(nxt, key=lambda k: pos[k]) if nxt else None
        elif kind == "readto":
            # "a grandpa reading a book to his grandson", "a mother reading a story to her children"
            ti = i + 1 + toks[i + 1:i + 6].index("to")
            b = next((k for k in nxt if ti < pos[k] <= ti + 3), None)
            if b is None or ents[a]["concept"] != "person":
                continue
        else:
            # "a cat and a dog dancing" (the and-group before the verb), "a cat dancing with a dog"
            grp = [k for k in prv if k != a and "and" in toks[pos[k]:pos[a]]]
            b = grp[-1] if grp else next((k for k in nxt if "with" in toks[i:pos[k]]), None)
        prize = None
        if kind == "argue" and i + 1 < len(toks) and toks[i + 1] in ("over", "about"):
            # rule (night): "arguing over a fish" = the fish lies BETWEEN the two (it was "above" them: the two cats
            # stood stacked behind it, one hidden)
            pb = b if b is not None else (a if ents[a].get("count", 1) >= 2 else None)
            prize = next((k for k, e in enumerate(ents) if k not in (a, pb) and pos[k] is not None and pos[k] > i), None)
            if prize is not None:
                scene["relations"] = [(x, r, y) for x, r, y in scene["relations"] if not (y == prize and r in ("above", "over"))]
        if b is None and ents[a].get("count", 1) >= 2:
            b = a
        if b is None or any((ents[k].get("attrs") or {}).get("inter") for k in (a, b)):
            continue
        if kind == "walk":
            # "walking her dog on a leash": the leash is the drawn line (it became a box the dog stood on)
            for j, e2 in enumerate(ents):
                if j not in (a, b) and ((e2.get("word") or e2["concept"]).split()[-1:] in (["leash"], ["lead"]) or e2["concept"] == "leash"):
                    e2["worn_on"] = a
                    scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if j not in (x_, y_)]
                    scene["relations"].append((a, "wearing", j))
            scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if not ({x_, y_} == {a, b} and r_ in ("on", "above", "in"))]
        if kind == "readto":
            # rule (night characters 2, readto): the reader sits with the book held up, the listener sits close
            # beside, turned to the reader (the grandpa held a book out at arm's length across an empty field)
            from .registry import CONCEPTS as _CR
            bk = next((j for j, e2 in enumerate(ents) if e2["concept"] == "book" and j not in (a, b)), None)
            if bk is None and "book" in _CR:
                ents.append({"concept": "book", "word": "storybook", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "implicit": True})
                bk = len(ents) - 1
            if bk is not None:
                scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if bk not in (x_, y_)]
                scene["relations"].append((a, "holding", bk))
            scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if not ({x_, y_} == {a, b})]
            for k_ in (a, b):
                if ents[k_].get("pose") in (None, "standing"):
                    ents[k_]["pose"] = "sitting"
            if not ents[b].get("expression"):
                ents[b]["expression"] = "happy"
            trace.append("characters: %s reads to the %s" % (ents[a].get("word") or "person", ents[b].get("word") or ents[b]["concept"]))
        for k, o in ((a, b), (b, a)):
            e = ents[k]
            at = e.setdefault("attrs", {})
            at["inter"] = {"kind": kind, "with": o, "lead": k == a}
            if prize is not None:
                at["inter"]["prize"] = prize
            if kind == "argue" and not e.get("expression"):
                e["expression"] = "angry"
            animal = e["concept"] != "person"
            if kind == "hands" and _night_on("otterhands") and e["concept"] in ("otter", "beaver") and \
                    ents[o]["concept"] in ("otter", "beaver") and set(toks) & {"river", "sea", "lake", "water", "ocean", "pond",
                                                                             "bay", "stream", "floating", "swimming"}:
                # (night characters 3, otterhands; critic): "two otters holding hands in a river" float on their backs
                # holding paws (they stood up as a bear-like pair on the bank)
                e["pose"] = "swimming"
                e["paw_float"] = True
                if scene.get("place") in (None, "field", "park"):
                    scene["place"] = "water"   # (as "two otters swimming in a river": the scene is the water)
                continue
            if kind in ("hands", "share") and animal and family_of(e["concept"]) in PAW_FAMILIES and ents[o]["concept"] != "person":
                at["anthro"] = True   # holding hands / sharing an umbrella = standing up side by side
                if at.get("action") == "carry":
                    at.pop("action", None)
            if kind in ("hug", "dance") and animal and family_of(e["concept"]) in PAW_FAMILIES:
                if ents[o]["concept"] != "person" or kind == "dance":
                    at["anthro"] = True
                if kind == "hug" and not e.get("expression"):
                    e["expression"] = "happy"
            if kind == "hug" and not animal and not e.get("expression"):
                e["expression"] = "happy"
        trace.append("characters: %s %s %s (interaction)" % (ents[a]["concept"], kind, ents[b]["concept"] if b != a else "each other"))


def cape_default(fur):
    """rule (night, cape2): a cape with no colour named is red, unless the wearer is red / orange itself - then royal
    blue, so the cape never melts into the fur (pixel palette) or reads as more fur (3D)"""
    import os
    import colorsys
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    if fur and ev.get("cape2", "1") != "0":
        h, s_, v = colorsys.rgb_to_hsv(*[q / 255 for q in fur])
        if s_ > .35 and (h < .11 or h > .94) and v > .3:
            return (55, 80, 185)
    return (200, 35, 40)


def _rgb(name):
    if not name:
        return None
    if isinstance(name, (tuple, list)):
        return tuple(name)
    from .understanding import COLORS
    return tuple(COLORS[name]) if name in COLORS else None


def family_of(concept):
    from .actions import family_of as _f
    return _f(concept)


def is_creature(e):
    from .registry import CONCEPTS
    c = CONCEPTS.get(e["concept"], {})
    return e["concept"] == "person" or (bool(c.get("animal")) and family_of(e["concept"]) in PAW_FAMILIES | {"fish", "snake"})


def _hat_style(word, toks, at):
    """style of a worn hat from its own word and the words right before it in the prompt"""
    ws = (word or "").split()
    for w in ws:
        if w in HAT_STYLE and w not in ("cap", "caps"):
            return HAT_STYLE[w]
    if at is not None:
        for j in range(max(0, at - 3), at):
            if toks[j] in HAT_STYLE:
                return HAT_STYLE[toks[j]]
    if ws and ws[-1] in ("cap", "caps"):
        return "cap"
    if ws and ws[-1] in ("crown", "tiara", "helmet", "beanie", "beret", "sombrero", "fedora", "bowler"):
        return HAT_STYLE.get(ws[-1], ws[-1])
    if _night_on("party") and any(t in ("party", "birthday", "celebrating", "celebration") for t in toks):
        return "party"   # rule (night): plain "hats" at a party / birthday are party hats (a hamster got a fedora)
    return "fedora"


def _worn_item(e, toks, at):
    """worn entity -> wearable item dict, or None (keep it as an object)"""
    c, w = e["concept"], (e.get("word") or e["concept"]).lower()
    col = _rgb(e.get("color")) if e.get("color_explicit", True) else None
    if c in ("hat", "crown", "helmet", "graduation cap"):
        st = "crown" if c == "crown" else "helmet" if c == "helmet" else "grad" if c == "graduation cap" else _hat_style(w, toks, at)
        if "tiara" in w:
            st = "tiara"
        return {"item": "hat", "style": st, "color": col}
    if "monocle" in w:
        return {"item": "glasses", "style": "monocle", "color": col}
    if c == "sunglasses":
        return {"item": "glasses", "style": "sun" if "sun" in w or "shades" in w else "clear", "color": col}
    if c == "tie":
        if "bow" in w:
            return {"item": "bowtie", "style": None, "color": col}
        if "scarf" in w or "bandana" in w:
            return {"item": "scarf", "style": None, "color": col}
        return {"item": "tie", "style": None, "color": col}
    if c == "scarf":
        return {"item": "scarf", "style": None, "color": col}
    if c == "backpack":
        return {"item": "backpack", "style": None, "color": col}
    if c == "headphones":
        return {"item": "headphones", "style": None, "color": col}
    if c == "t shirt":
        return {"item": "_garment", "style": None, "color": col}
    if c == "boot" and _night_on("outfit2"):
        # rule (night): boots are worn on the feet (they used to stand beside the wearer as giant objects)
        return {"item": "boots", "style": "rain" if "rain" in w or "wellington" in w else None, "color": col}
    return None


def _hung_support(scene, k):
    """(night characters 2, sit2) True when entity k sits on a wall-hung / flying thing (a window, a shelf): the layout
    turns such riders into 'flying' riders, so the side-view sitting pose is lost there - keep the sit character."""
    from .registry import CONCEPTS
    for a_, r_, b_ in scene["relations"]:
        if a_ == k and r_ in ("on", "in", "in_a"):
            cb = scene["entities"][b_]["concept"]
            if CONCEPTS.get(cb, {}).get("flying") or cb in ("window", "shelf", "windowsill"):
                return True
    return False


def _indoor_sit(scene):
    """(night characters 3, sitroom) True when the scene is indoors (a named room, or room furniture such as a sofa /
    fireplace / bed is in it): a sitting dog / cat there is the bigger front-facing sit character (cosier, reads better
    at small size); the side-view sit (sit2) stays for outdoor perches (a black cat on a fence, a dog in the garden)."""
    if not _night_on("sitroom"):
        return False
    from .registry import CONCEPTS
    from .scenes import INDOOR
    if scene.get("place") in INDOOR:
        return True
    return any(CONCEPTS.get(e["concept"], {}).get("setting") == "room" and not CONCEPTS.get(e["concept"], {}).get("animal")
               for e in scene["entities"])


WORK_AT = {"grill", "barbecue", "oven", "sink", "easel", "chalkboard"}   # wave 16 gesture: things worked at standing


def apply(scene, trace):
    """the character post-pass (see the module doc)"""
    from .registry import CONCEPTS
    from .actions import _toks, _locate
    ents = scene["entities"]
    if not ents:
        return scene
    toks = _toks(scene.get("text", ""))
    tset = set(toks)
    pos = _locate(toks, ents)
    if _night_on("potter") and (tset & {"potter", "potters", "pottery", "clay"} or
                                any(e["concept"] == "potter's wheel" for e in ents)):
        # (wave 16 gesture, F20 hands on the thing): "a potter at the wheel" / "shaping a clay pot on a potter's wheel" -
        # the wheel is a potter's wheel, the potter SITS AT it with both hands on the clay (the potter stood on top of
        # a car wheel), and the clay pot is the clay on the wheel head, not a cooking pot beside it
        from .physics import _drop
        textile = tset & {"wool", "yarn", "spinner", "thread", "flax", "spindle", "spin", "spins"}
        wi = [i for i, e in enumerate(ents) if e["concept"] in ("wheel", "potter's wheel")
              or (e["concept"] == "spinning wheel" and not textile and tset & {"potter", "potters", "pottery", "clay"})]
        if wi and "potter's wheel" in CONCEPTS:
            w_ = wi[0]
            ents[w_]["concept"] = "potter's wheel"
            for i in [i for i, e in enumerate(ents) if e["concept"] in ("cooking pot", "pot", "vase", "bowl")][::-1]:
                if any(b == w_ for a, r, b in scene["relations"] if a == i) or "clay" in tset:
                    _drop(scene, i)
                    w_ = w_ - (w_ > i)
            scene["relations"] = [(a, ("next_to" if (r == "on" and b == w_ and ents[a]["concept"] == "person") else r), b)
                                  for a, r, b in scene["relations"]]
            if not any(e["concept"] == "person" for e in ents) and tset & {"potter", "potters"}:
                ne = dict(ents[w_], concept="person", word="potter", size=1.0, attrs={})   # "a potter at the wheel"
                ents.append(ne)
            for i, e in enumerate(ents):
                if e["concept"] == "person":
                    e.setdefault("attrs", {})["action"] = "potter"
                    if not any(a == i and b == w_ for a, r, b in scene["relations"]):
                        scene["relations"].append((i, "next_to", w_))
                    break
            trace.append("characters: the potter sits at the potter's wheel, hands on the clay")
    if _night_on("workat"):
        # (wave 16 gesture, F20 hands on the thing): "a man cooking burgers on a grill" put the cook ON the grill; a
        # person working at a grill / barbecue / stove / sink / easel / chalkboard stands AT it, hands on its working point
        WORKV = {"cooking", "cooks", "grilling", "grills", "barbecuing", "frying", "fries", "flipping", "stirring", "stirs",
                 "washing", "washes", "painting", "paints", "drawing", "draws", "writing", "writes", "baking", "bakes",
                 "roasting", "toasting", "scrubbing", "sketching"}
        for a_, r_, b_ in scene["relations"]:
            if r_ == "on" and ents[b_]["concept"] in ("grill",) and ents[a_]["concept"] != "person" and \
                    not (ents[a_].get("attrs") or {}).get("_grill_size"):
                ents[a_]["size"] = ents[a_].get("size", 1.0) * .5    # food on the grate is grill-sized, not a sofa
                ents[a_].setdefault("attrs", {})["_grill_size"] = True
        for i, e in enumerate(ents):
            if e["concept"] != "person":
                continue
            for a_, r_, b_ in list(scene["relations"]):
                if a_ == i and ents[b_]["concept"] in WORK_AT and (r_ == "on" or tset & WORKV or
                                                                   (e.get("attrs") or {}).get("action") == "work"):
                    scene["relations"] = [(a, ("next_to" if (a == i and b == b_ and r == "on") else r), b)
                                          for a, r, b in scene["relations"]]
                    e.setdefault("attrs", {})["action"] = "work_at"
                    trace.append("characters: the %s works at the %s (hands on it)" % (e.get("word") or "person", ents[b_]["concept"]))
                    break
    if _night_on("horseback") and set(toks) & {"horseback", "horse-back"} and not any(e["concept"] == "horse" for e in ents):
        # (night characters 3, horseback; critic4): "a knight on horseback", "a cowboy on horseback in the desert" - the
        # rider gets a horse to ride (there was no horse: "horseback" was an unknown word)
        rid = [k for k, e in enumerate(ents) if e["concept"] == "person" and e.get("count", 1) == 1]
        if rid:
            ents.append({"concept": "horse", "word": "horse", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                         "pose": None, "facing": None, "implicit": True})
            pos.append(None)
            scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if not (x_ == rid[0] and r_ == "on")]
            scene["relations"].append((rid[0], "riding", len(ents) - 1))
            scene["unknown"] = [u for u in scene.get("unknown", []) if u not in ("horseback", "horse-back")]
            trace.append("characters: on horseback -> the %s rides a horse" % (ents[rid[0]].get("word") or "person"))
    crea = [k for k, e in enumerate(ents) if is_creature(e)]
    if not crea and not (tset & {"watering", "waters"} and any(e["concept"] == "robot" for e in ents)):
        return scene   # (night characters 2: a robot watering a flower still gets its watering can)

    def owner(i):
        nxt = [k for k in crea if pos[k] is not None and i < pos[k] <= i + 4]
        prv = [k for k in crea if pos[k] is not None and pos[k] < i]
        if nxt:
            return min(nxt, key=lambda k: pos[k])
        return max(prv, key=lambda k: pos[k]) if prv else None

    def near(i):
        """the creature an adjective at token i describes: the next one within 3 words, else the one just before"""
        nxt = [k for k in crea if pos[k] is not None and i < pos[k] <= i + 3]
        if nxt:
            return min(nxt, key=lambda k: pos[k])
        prv = [k for k in crea if pos[k] is not None and i - 4 <= pos[k] < i]
        return max(prv, key=lambda k: pos[k]) if prv else None

    # ---- expressions the main parser does not know (sleepy, winking ...) and its own ones on animals
    for i, t in enumerate(toks):
        if _night_on("body") and t in ("cheering", "celebrating", "cheers", "celebrates", "ecstatic", "overjoyed", "thrilled",
                                       "elated", "triumphant", "jubilant", "victorious"):
            k = near(i)   # (night characters 3, body): joy words throw a person's arms up (people.JOY_WORDS)
            if k is not None:
                ents[k]["expression"] = ents[k].get("expression") or "happy"
                ents[k].setdefault("expr_word", t)
                ents[k]["body_emotion"] = True   # (integ5) shown by the whole body: no face close-up, mood camera stays
        if t in EXPR_WORDS:
            k = near(i)
            if k is not None and _night_on("body"):
                ents[k].setdefault("expr_word", t)
            if k is not None and (not ents[k].get("expression") or t in ("winking", "wink", "sleepy", "tired", "drowsy", "yawning")):
                if ents[k].get("expression") != EXPR_WORDS[t]:
                    ents[k]["expression"] = EXPR_WORDS[t]
                    trace.append("characters: '%s' -> %s expression %s" % (t, ents[k]["concept"], EXPR_WORDS[t]))
    # ---- cute / chibi / mascot (adjective: the next creature, else every creature)
    for i, t in enumerate(toks):
        if t in CUTE_WORDS:
            k = owner(i)
            ks = [k] if k is not None else crea
            for k in ks:
                at = ents[k].setdefault("attrs", {})
                at["chibi"] = True
                if t == "mascot" and ents[k]["concept"] != "person":
                    at["anthro"] = True
                trace.append("characters: '%s' -> %s drawn chibi%s" % (t, ents[k]["concept"], " + anthro" if t == "mascot" else ""))
    for i, t in enumerate(toks):
        if t in ANTHRO_WORDS - {"mascot"}:
            k = owner(i)
            if k is not None and ents[k]["concept"] != "person":
                ents[k].setdefault("attrs", {})["anthro"] = True
    # ---- a role word right before an animal ("a chef cat", "a pirate parrot", "a wizard frog")
    for k in crea:
        e = ents[k]
        if e["concept"] == "person" or pos[k] is None:
            continue
        at = e.setdefault("attrs", {})
        j = pos[k] - len((e.get("word") or e["concept"]).split())
        for jj in range(j, max(-1, j - 3), -1):
            if 0 <= jj < len(toks) and toks[jj] in ROLE_KIT:
                if not at.get("role"):
                    at["role"] = toks[jj]
                    trace.append("characters: role '%s' on %s" % (toks[jj], e["concept"]))
                break
            if 0 <= jj < len(toks) and toks[jj] in ("a", "an", "the", "and", "with", "of"):
                break
    # ---- absorb worn things into their wearer
    rels = scene["relations"]
    absorbed = []
    owner_of = {}
    for a, r, b in list(rels):
        if r == "on" and a in crea and b not in crea and ents[b]["concept"] == "boot" and _night_on("outfit2"):
            r = "wearing"   # "a man in rain boots" parses as 'on'
        if r not in ("wearing", "in_a") or a not in crea or b in crea:
            continue
        item = _worn_item(ents[b], toks, pos[b])
        if item is None:
            continue
        at = ents[a].setdefault("attrs", {})
        if item["item"] != "_garment":
            at.setdefault("wear", []).append(item)
            trace.append("characters: %s wears %s (%s)" % (ents[a]["concept"], item["item"], item["style"] or "-"))
        absorbed.append(b)
        owner_of[b] = a
    # rule: a wearable the parser left unrelated ("a man in a top hat and a bow tie") belongs to the creature named
    # before it when a wearing word ("wearing", "in", "with", "dressed") stands between them
    WEAR_C = {"hat", "crown", "helmet", "graduation cap", "sunglasses", "tie", "scarf", "backpack", "headphones", "boot"}
    related = {x for a_, r_, b_ in rels for x in (a_, b_)}
    for b_, e_ in enumerate(ents):
        if b_ in absorbed or b_ in related or b_ in crea or pos[b_] is None:
            continue
        if e_["concept"] not in WEAR_C and "monocle" not in (e_.get("word") or ""):
            continue
        prev = [k for k in crea if pos[k] is not None and pos[k] < pos[b_]]
        if not prev:
            continue
        a_ = max(prev, key=lambda k: pos[k])
        if not set(toks[pos[a_]:pos[b_]]) & {"wearing", "wears", "in", "with", "dressed", "has", "sporting"}:
            continue
        item = _worn_item(e_, toks, pos[b_])
        if item:
            ents[a_].setdefault("attrs", {}).setdefault("wear", []).append(item)
            absorbed.append(b_)
            owner_of[b_] = a_
            trace.append("characters: %s also wears %s" % (ents[a_]["concept"], item["item"]))
    # rule: wearables the dictionary has no object for (beanie, beret, monocle, bandana, scarves) after a wearing word
    DROPPED = {"beanie": ("hat", "beanie"), "beanies": ("hat", "beanie"), "beret": ("hat", "beret"), "berets": ("hat", "beret"),
               "sombrero": ("hat", "sombrero"), "fedora": ("hat", "fedora"), "bowler": ("hat", "bowler"), "toque": ("hat", "chef"),
               "tiara": ("hat", "tiara"), "monocle": ("glasses", "monocle"), "bandana": ("scarf", None), "scarves": ("scarf", None),
               "scarf": ("scarf", None), "bowtie": ("bowtie", None), "bowties": ("bowtie", None), "earmuffs": ("headphones", None),
               "goggles": ("glasses", "clear"), "spectacles": ("glasses", "clear"), "eyeglasses": ("glasses", "clear"),
               "mittens": ("mittens", None), "mitten": ("mittens", None), "gloves": ("mittens", None)}
    from .understanding import COLORS
    for i, t in enumerate(toks):
        if t not in DROPPED:
            continue
        prev = [k for k in crea if pos[k] is not None and pos[k] < i]
        if not prev:
            continue
        a_ = max(prev, key=lambda k: pos[k])
        if not set(toks[pos[a_]:i]) & {"wearing", "wears", "in", "with", "dressed", "has", "sporting"}:
            continue
        item, style = DROPPED[t]
        at_ = ents[a_].setdefault("attrs", {})
        if any(w["item"] == item for w in at_.get("wear") or []):
            continue
        col = next((tuple(COLORS[w]) for w in toks[max(0, i - 2):i] if w in COLORS), None)
        if t in ("monocle",):
            style = "monocle"
        at_.setdefault("wear", []).append({"item": item, "style": style, "color": col})
        for k in [k for k, e_ in enumerate(ents) if k not in absorbed and (e_.get("word") or "").split()[-1:] == [t]]:
            absorbed.append(k)
            owner_of[k] = a_
        trace.append("characters: %s wears %s (%s, a word with no object)" % (ents[a_]["concept"], item, t))
    # rule: an absorbed thing stays in the scene (it is in the picture, on its wearer) but is drawn by the wearer:
    # entity["worn_on"] = the wearer's index; the renderers make no separate object for it
    for b in set(absorbed):
        ents[b]["worn_on"] = owner_of.get(b)
        if owner_of.get(b) is not None and not any(r_ in (("wearing",) if _night_on("outfit2") else ("wearing", "in_a")) and b_ == b for a_, r_, b_ in scene["relations"]):
            scene["relations"].append((owner_of[b], "wearing", b))
    # ---- clothes (parser outfits) and roles -> items; anthro triggers
    for k, e in enumerate(ents):
        if not is_creature(e):
            continue
        at = e.setdefault("attrs", {})
        person = e["concept"] == "person"
        fam = None if person else family_of(e["concept"])
        wear = at.setdefault("wear", [])
        have = {w["item"] for w in wear}
        if not person:
            for g in at.get("outfit") or []:
                it = GARMENT_ITEM.get(g.get("kind"))
                if g.get("kind") in ("costume", "uniform", "outfit") and (at.get("role") or g.get("role")) in ROLE_KIT:
                    continue   # rule: a role's costume is its kit (a chef = toque + apron), not a plain shirt
                if it and it[0] not in have:
                    col = _rgb(g.get("color"))
                    if it[1] == "suit" and col is None:
                        col = (45, 48, 58)
                    wear.append({"item": it[0], "style": it[1], "color": col})
                    have.add(it[0])
                    if it[1] == "suit" and "tie" not in have and "bowtie" not in have:
                        wear.append({"item": "tie", "style": None, "color": (190, 35, 45)})
                        have.add("tie")
            role = at.get("role")
            for item, style, col in ROLE_KIT.get(role, []):
                if item not in have and not (item == "shirt" and have & {"jacket", "robe", "dress"}):
                    wear.append({"item": item, "style": style, "color": col})
                    have.add(item)
            if role:
                trace.append("characters: %s dressed as %s (%s)" % (e["concept"], role, ", ".join(w["item"] for w in wear)))
        else:
            # rule: a person named by a role ("a wizard", "a chef") wears the role's hat (3D; people.py draws its own)
            role = (e.get("word") or "").split()[-1] if e.get("word") else None
            role = role if role in ROLE_KIT else at.get("role")
            for item, style, col in ROLE_KIT.get(role, []):
                if item == "hat" and "hat" not in have:
                    wear.append({"item": "hat", "style": style, "color": col, "role": True})
                    have.add("hat")
            # rule (night, cape2): a caped role (superhero, king, vampire, magician) wears its cape in 3D too
            if role in ROLE_KIT and "cape" not in have:
                import os as _os
                if dict(kv.split("=") for kv in _os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv).get("cape2", "1") != "0":
                    for item, style, col in ROLE_KIT[role]:
                        if item == "cape":
                            wear.append({"item": "cape", "style": None, "color": col, "role": True})
                            have.add("cape")
            # rule: a person's cape (an "outer" garment) is drawn as a cape, not as a jacket
            for g in at.get("outfit") or []:
                if g.get("kind") == "cape" and "cape" not in have:
                    wear.append({"item": "cape", "style": None, "color": _rgb(g.get("color")) or (200, 35, 40)})
                    have.add("cape")
        if not wear:
            at.pop("wear", None)
        if person or fam not in PAW_FAMILIES:
            continue
        why = None
        if at.get("anthro"):
            why = "asked"
        elif have & ANTHRO_GARMENTS or "backpack" in have:
            why = "clothes"
        elif at.get("role"):
            why = "role"
        else:
            # rule: hands at work (playing an instrument, reading, holding up something with paws) = stands like a person
            held = [b for a, r, b in scene["relations"] if a == k and r in ("holding", "uses", "toward")]
            verbs = {t for t in toks[(pos[k] or 0):] if t in HOLD_VERBS}
            act = at.get("action")
            for b in held:
                oc = ents[b]["concept"]
                if act == "play" and (oc in INSTRUMENTS or family_of(oc) == "instrument"):
                    why = "plays %s" % oc
                elif act == "read" and (oc in ("book", "newspaper", "map", "magazine", "letter", "notebook") or family_of(oc) in ("book", "sheet")) \
                        if _night_on("mouth2") else \
                        act == "read" and oc in ("book", "newspaper", "map", "magazine", "letter", "notebook") or family_of(oc) in ("book", "sheet"):
                    why = "reads %s" % oc
                elif verbs & {"holding", "holds", "hold"} and fam != "bird" and (CONCEPTS.get(oc, {}).get("height", 9) < 1.2
                                                                               or oc in ("balloon", "umbrella", "kite", "flag", "sign")):
                    why = "holds %s" % oc
                elif act in ("drink", "eat") and oc in ("cup", "mug", "coffee", "tea", "wine glass", "ice cream", "donut",
                                                       "pizza", "sandwich", "hot dog", "cake", "popcorn", "bottle", "burger"):
                    why = "%ss %s" % (act, oc)
            if act in ("wave", "cheer", "dance", "point"):
                why = why or act
        if why or at.get("anthro"):
            # rule: an anthro character holds what it plays / reads / uses in its paws, like a person
            for j, (a_, r_, b_) in enumerate(scene["relations"]):
                if a_ == k and r_ in ("uses", "toward") and at.get("action") in ("play", "read", "carry", "hold", "drink", "eat") \
                        and not CONCEPTS.get(ents[b_]["concept"], {}).get("animal") and CONCEPTS.get(ents[b_]["concept"], {}).get("height", 9) < 2.2:
                    scene["relations"][j] = (a_, "holding", b_)
        if why:
            at["anthro"] = True
            trace.append("characters: %s stands like a person (%s)" % (e["concept"], why))
    # ---- peeking / hiding behind something (night, peek)
    if _night_on("peek"):
        for i, t in enumerate(toks):
            if t not in ("peeking", "peeks", "peek", "peeping", "peeps", "hiding", "hides", "lurking", "lurks", "spying"):
                continue
            prv = [k for k in crea if pos[k] is not None and pos[k] < i]
            if not prv:
                continue
            k = max(prv, key=lambda k: pos[k])
            cov = next((b for a_, r_, b in scene["relations"] if a_ == k and r_ == "behind"), None)
            if cov is not None:
                ents[k].setdefault("attrs", {})["peek"] = cov
                trace.append("characters: %s peeks out from behind %s" % (ents[k]["concept"], ents[cov]["concept"]))
    # ---- activity props (night, props): knitting, stirring, delivering mail
    if _night_on("props"):
        _activity_props(scene, ents, toks, pos, crea, trace)
    # ---- interactions between two creatures (night): hug / dance / hand over / quarrel / a table between them
    if _night_on("inter") and _night_on("table"):
        _table_scene(scene, ents, toks, pos, crea, trace)
    if _night_on("inter"):
        _interactions(scene, ents, toks, pos, crea, trace)
    # rule (night, reperch): "an owl reading a newspaper on a branch" - the parser hangs "on a branch" on the held
    # thing; the reader is the one on the branch (it stood on the grass with the branch lying beside it)
    if _night_on("reperch"):
        from .registry import CONCEPTS as _C
        SUPPORTS = {"branch", "bough", "limb", "twig", "stick", "perch", "tree branch", "chair", "bench", "sofa", "couch",
                    "armchair", "log", "rock", "fence", "roof", "stool", "lily pad", "cloud", "tree"}
        rels = scene["relations"]
        for j, (y_, r_, z_) in enumerate(list(rels)):
            if r_ != "on" or ents[z_]["concept"] not in SUPPORTS or y_ in crea:
                continue
            hold = [x_ for x_, r2, y2 in rels if y2 == y_ and r2 in ("holding", "uses", "toward") and x_ in crea]
            held_ = [x_ for x_, r2, y2 in rels if y2 == y_ and r2 == "holding" and x_ in crea]
            if not hold or (_C.get(ents[y_]["concept"], {}).get("height", 9) > .8 and not held_):
                continue
            x_ = hold[0]
            if any(a_ == x_ and r3 in ("on", "in", "in_a", "under") for a_, r3, b_ in rels if b_ != y_):
                continue
            rels[j] = (x_, "on", z_)
            for jj, (a4, r4, b4) in enumerate(rels):
                if a4 == x_ and b4 == y_ and r4 == "toward" and (ents[x_].get("attrs") or {}).get("action") == "eat":
                    rels[jj] = (x_, "holding", y_)   # eating up there = holding the food in its paws / beak
            trace.append("characters: %s is the one on the %s (not the %s it holds)" % (ents[x_]["concept"], ents[z_]["concept"], ents[y_]["concept"]))
    # rule (night, asleep): a person dozing / sleeping in a seat sits in it with closed eyes and z's
    if _night_on("asleep"):
        SEATS = {"chair", "armchair", "sofa", "couch", "bench", "rocking chair", "hammock", "recliner", "deck chair"}
        for k, e in enumerate(ents):
            if e["concept"] != "person" or e.get("pose") not in ("sleeping",):
                continue
            seat = [b_ for a_, r_, b_ in scene["relations"] if a_ == k and r_ in ("on", "in", "in_a", "next_to") and ents[b_]["concept"] in SEATS]
            if not seat:
                continue
            scene["relations"] = [(a_, ("on" if (a_ == k and b_ == seat[0]) else r_), b_) for a_, r_, b_ in scene["relations"]]
            e["pose"] = "sitting"
            e["expression"] = "asleep"
            trace.append("characters: %s dozes in the %s" % (e.get("word") or "person", ents[seat[0]]["concept"]))
    # rule (night, asleep): a sleeping mammal / bird whose side-view drawer has no sleeping pose (only dogs and cats
    # have one) dozes as a sitting character with its eyes shut and z's (a hamster asleep in a teacup sat awake)
    if _night_on("asleep"):
        for k, e in enumerate(ents):
            if e.get("pose") == "sleeping" and e["concept"] not in ("dog", "cat", "person") and family_of(e["concept"]) in \
                    ("quadruped", "primate", "bird") and not (e.get("attrs") or {}).get("char"):
                # (night characters 2, doze2): a bigger four-legged animal (bear, fox, wolf, deer, lion ...) on the
                # ground keeps its side-view drawing lying sunk in the grass (eyes shut + z's drawn by Frame.dot); it
                # read better than a dozing teddy sitting up. Small ones / ones in a container still sit and doze.
                from .registry import CONCEPTS
                held = any(a_ == k and r_ in ("in", "in_a", "inside") for a_, r_, b_ in scene["relations"])
                if _night_on("doze2") and family_of(e["concept"]) == "quadruped" and not held and \
                        CONCEPTS.get(e["concept"], {}).get("height", 0) >= .3 and not e.get("expression"):
                    trace.append("characters: %s sleeps lying down (side view, eyes shut)" % e["concept"])
                    continue
                e["expression"] = "asleep"
                e["pose"] = "sitting"
                trace.append("characters: %s dozes (asleep, sitting character)" % e["concept"])
    # rule (night characters 2, smallball): a dog / cat chasing / playing with / fetching a ball plays with a small ball
    # (a beach ball twice the dog's size rolled beside it)
    if _night_on("smallball"):
        for k, e in enumerate(ents):
            if e["concept"] == "ball" and not e.get("color_explicit") and not (set((e.get("word") or "").split()) & {"beach", "exercise", "yoga"}) \
                    and any(ents[j]["concept"] in ("dog", "cat") for j in crea):
                yp_ = _night_on("smallball2") and any((ents[j].get("word") or "").split()[-1:] in (["puppy"], ["puppies"], ["kitten"], ["kittens"], ["pup"], ["pups"]) for j in crea)
                e["size"] = min(e.get("size", 1), .26 if yp_ else .4)   # (night characters 3, smallball2: a puppy's ball is smaller still)
                e.setdefault("attrs", {})["fixed_scale"] = True
                trace.append("characters: a pet's ball is a small ball")
    # rule (night characters 2, watering): "a robot watering a single flower", "a girl watering the plants": the
    # waterer holds a watering can tipped at the plant, drops falling from the rose (no can was drawn: critic C23)
    if _night_on("watering") and set(toks) & {"watering", "waters", "water"}:
        wi = next((j for j, t in enumerate(toks) if t in ("watering", "waters")), None)
        if wi is not None:
            w_ = [k for k in range(len(ents)) if (is_creature(ents[k]) or ents[k]["concept"] == "robot") and pos[k] is not None and pos[k] < wi]
            tg = [k for k in range(len(ents)) if not is_creature(ents[k]) and ents[k]["concept"] != "robot" and pos[k] is not None and pos[k] > wi]
            if w_:
                a_ = max(w_, key=lambda k: pos[k])
                can = next((k for k, e2 in enumerate(ents) if e2["concept"] == "watering can"), None)
                from .registry import CONCEPTS as _CW
                if can is None and "watering can" in _CW:
                    ents.append({"concept": "watering can", "word": "watering can", "count": 1, "color": None, "shade": 1.0,
                                 "size": 1.0, "pose": None, "facing": None, "implicit": True})
                    can = len(ents) - 1
                    pos.append(None)
                if can is not None:
                    scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if can not in (x_, y_)]
                    scene["relations"].append((a_, "holding", can))
                    ents[can].setdefault("attrs", {})["pour"] = True
                    if ents[a_]["concept"] == "robot":
                        ents[a_].setdefault("attrs", {})["anthro"] = True   # (the layout lets it hold things in a hand)
                    if tg:
                        t_ = min(tg, key=lambda k: pos[k])
                        scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if not (x_ == a_ and y_ == t_)]
                        scene["relations"].append((a_, "next_to", t_))
                    trace.append("characters: %s waters with a watering can" % ents[a_]["concept"])
    # rule (night characters 2, emoover): "crying over a broken toy", "laughing over a joke", "fretting over a vase": over
    # is the reason, not a place - the creature is next to the thing, sitting by it (the boy stood on a pile of blocks)
    if _night_on("emoover"):
        EMO_V = {"crying", "cries", "weeping", "sobbing", "sulking", "pouting", "fretting", "worrying", "laughing", "giggling",
                 "gushing", "cooing", "puzzling", "pondering", "grieving", "mourning", "moping"}
        if any(t in EMO_V and j + 1 < len(toks) and toks[j + 1] in ("over", "about") for j, t in enumerate(toks)):
            for j, (a_, r_, b_) in enumerate(scene["relations"]):
                if r_ in ("above", "over", "on") and is_creature(ents[a_]) and not is_creature(ents[b_]):
                    scene["relations"][j] = (a_, "next_to", b_)
                    if ents[a_]["concept"] == "person" and ents[a_].get("pose") in (None, "standing"):
                        ents[a_]["pose"] = "sitting"
                    trace.append("characters: %s is next to the %s it feels about (not above it)" % (ents[a_]["concept"], ents[b_]["concept"]))
    # rule (night characters 2, puddle): "a duck in a puddle", "a dog splashing in a muddy puddle": the creature stands
    # in the middle of the puddle (ripple rings), a splasher throws up a crown of drops (it stood beside a white box)
    if _night_on("puddle"):
        for j, (a_, r_, b_) in enumerate(scene["relations"]):
            if ents[b_]["concept"] == "puddle" and r_ in ("in", "in_a", "into", "on", "next_to", "toward") and is_creature(ents[a_]):
                scene["relations"][j] = (a_, "on", b_)
                atp = ents[b_].setdefault("attrs", {})
                atp["stood_in"] = True
                if set(toks) & {"splashing", "splashes", "splash", "jumping", "jumps", "stomping", "stomps", "playing", "plays"}:
                    atp["splash"] = True
                    if ents[a_].get("pose") in (None, "standing", "jumping"):
                        ents[a_]["pose"] = None
                    (ents[a_].get("attrs") or {}).pop("action", None)
                if "muddy" in toks or "mud" in toks:
                    atp["muddy"] = True
                from .registry import CONCEPTS
                ca, cb = CONCEPTS[ents[a_]["concept"]], CONCEPTS["puddle"]
                wa = max(ca["height"] * ca["aspect"], ca["height"] * .6) * ents[a_].get("size", 1)
                ents[b_]["size"] = max(.5, min(3.0, 1.25 * wa / (cb["height"] * cb["aspect"])))   # sized to its stander
                atp["fixed_scale"] = True   # (illustration-scale compression blew a puddle up to the stander's size)
                ents[a_].setdefault("attrs", {})["fixed_scale"] = True
                trace.append("characters: %s stands in the puddle%s" % (ents[a_]["concept"], " (splashing)" if atp.get("splash") else ""))
                break
    # rule (night, cradle): "a boy holding a puppy", "a girl with a cat in her arms", "a man carrying a lamb": the pet is
    # cradled at the chest as a small sitting character (it stood beside the person, as big as a calf)
    if _night_on("cradle"):
        SMALL = {"dog", "cat", "rabbit", "sheep", "pig", "fox", "hamster", "mouse", "squirrel", "duck", "chicken", "bird",
                 "penguin", "owl", "teddy bear", "koala", "panda", "raccoon", "hedgehog", "monkey", "frog", "goat", "otter"}
        CUDDLE = {"hugging", "hugs", "hug", "cuddling", "cuddles", "cradling", "cradles", "carrying", "carries", "holding", "holds"}
        BABY = {"puppy", "kitten", "bunny", "lamb", "chick", "duckling", "hamster", "piglet", "cub", "teddy"}
        if set(toks) & CUDDLE:
            for j, (a_, r_, b_) in enumerate(scene["relations"]):
                # "a kid hugging a teddy bear / a kitten": a small one is hugged up in the arms
                if r_ in ("toward", "next_to") and ents[a_]["concept"] == "person" and ents[b_]["concept"] in SMALL and \
                        (ents[b_]["concept"] == "teddy bear" or set((ents[b_].get("word") or "").split()) & BABY):
                    scene["relations"][j] = (a_, "holding", b_)
                    for k_ in (a_, b_):
                        (ents[k_].get("attrs") or {}).pop("inter", None)
        for a_, r_, b_ in scene["relations"]:
            if r_ == "on" and _night_on("shoulders2") and ents[a_]["concept"] == "person" and ents[b_]["concept"] == "person" \
                    and set(toks) & {"shoulders", "shoulder"}:
                a_, b_ = b_, a_   # wave 16 gesture: "a mother carrying her son on her shoulders" parses as (son, on, mother)
                r_ = "holding"
            if r_ == "holding" and ents[a_]["concept"] == "person" and ents[b_]["concept"] == "person" and \
                    _night_on("shoulders") and set(toks) & {"shoulders", "shoulder"}:
                # (night characters 3, shoulders): "a father carrying his daughter on his shoulders" = the child sits
                # astride the carrier's shoulders, legs hanging over his chest, his hands on her shins (she was held
                # out at arm's length like a bag)
                atb = ents[b_].setdefault("attrs", {})
                atb["shoulder_ride"] = True
                ents[b_]["pose"] = "sitting"
                if not atb.get("age"):
                    atb["age"] = "child"
                ents[b_]["expression"] = ents[b_].get("expression") or "happy"
                trace.append("characters: child rides on the carrier's shoulders")
                continue
            babyp = ents[b_]["concept"] == "person" and _night_on("babyarms") and \
                set((ents[b_].get("word") or "").split()) & {"baby", "infant", "newborn", "babies"}
            if babyp and r_ == "holding" and ents[a_]["concept"] == "person":
                # (night characters 2, babyarms): "a mother holding her baby" = the baby in her arms at the chest (it was
                # held out at the side like a bag)
                ents[b_].setdefault("attrs", {})["cradled"] = True
                ents[b_]["pose"] = "sitting"
                trace.append("characters: baby cradled in the arms")
                continue
            if r_ != "holding" or ents[a_]["concept"] != "person" or ents[b_]["concept"] not in SMALL:
                continue
            eb = ents[b_]
            atb = eb.setdefault("attrs", {})
            atb["cradled"] = True
            if family_of(eb["concept"]) in PAW_FAMILIES and not atb.get("anthro"):
                eb["pose"] = None
                eb["expression"] = eb.get("expression") or "happy"
            trace.append("characters: %s cradled in the arms" % eb["concept"])
    # (wave 13 figures, plean): "an old farmer leaning on a fence", "a woman leaning against a tree": the person leans
    # back against the thing (it stood beside it, upright). attrs lean_on = the thing; staged in stage().
    if _night_on("plean"):
        for i, t in enumerate(toks):
            if t not in ("leaning", "leans", "lean", "leant", "propped", "resting") or i + 1 >= len(toks):
                continue
            if toks[i + 1] not in ("on", "against") and t != "propped":
                continue
            if t == "resting" and toks[i + 1] != "against":
                continue
            prv = [k for k in range(len(ents)) if pos[k] is not None and pos[k] < i and ents[k]["concept"] == "person"]
            nxt = [k for k in range(len(ents)) if pos[k] is not None and i < pos[k] <= i + 4 and not is_creature(ents[k])]
            if not prv or not nxt:
                continue
            a_, b_ = max(prv, key=lambda k: pos[k]), min(nxt, key=lambda k: pos[k])
            if ents[a_].get("count", 1) > 1:
                continue
            ents[a_].setdefault("attrs", {})["lean_on"] = b_
            trace.append("characters: %s leans against the %s" % (ents[a_].get("word") or "person", ents[b_]["concept"]))
    # (wave 13 figures, pguitar): "a man playing guitar", "a street musician playing the banjo": a person who PLAYS a
    # guitar / banjo holds it across the body and strums it (it stood on the floor beside him: too tall to be "held").
    # The person draws it (attrs prop "guitar"); the instrument's own place relations move to the player.
    if _night_on("pguitar"):
        for a_, r_, b_ in list(scene["relations"]):
            if r_ not in ("uses", "toward", "holding", "next_to") or ents[a_]["concept"] != "person":
                continue
            if ents[b_]["concept"] not in ("guitar", "banjo") or ents[b_].get("count", 1) > 1 or ents[a_].get("count", 1) > 1:
                continue
            at_ = ents[a_].setdefault("attrs", {})
            if at_.get("action") != "play" and r_ != "holding" and "with" not in toks:
                continue
            if at_.get("prop"):
                continue
            at_["prop"] = "guitar" if ents[b_]["concept"] == "guitar" else "banjo"
            if ents[b_].get("color"):
                at_["prop_color"] = ents[b_]["color"]
            ents[b_]["worn_on"] = a_
            rel_ = []
            for x_, r2, y_ in scene["relations"]:
                if (x_, y_) in ((a_, b_), (b_, a_)):
                    continue
                rel_.append((a_ if x_ == b_ else x_, r2, a_ if y_ == b_ else y_))
            scene["relations"] = rel_
            trace.append("characters: %s plays the %s (held across the body)" % (ents[a_].get("word") or "person", ents[b_]["concept"]))
    # (night characters 3, holdwith): "a pirate with a sword", "a girl with a lantern": a person WITH a hand-sized
    # thing holds it (the parser's next_to stood a giant sword in the grass beside the pirate)
    if _night_on("holdwith"):
        HELD = {"sword", "staff", "umbrella", "balloon", "flower", "book", "cane", "lantern", "torch", "wand", "flag",
                "fishing rod", "frying pan", "cup", "ice cream", "bouquet", "teddy bear", "guitar", "violin", "trumpet",
                "microphone", "baseball bat", "tennis racket", "lollipop", "candle", "map", "camera", "phone",
                "cell phone", "magnifying glass", "spear", "axe", "shield", "basket", "bow", "letter", "kite", "broom"}
        for j, (a_, r_, b_) in enumerate(scene["relations"]):
            if r_ != "next_to" or ents[a_]["concept"] != "person" or ents[a_].get("count", 1) != 1:
                continue
            if ents[b_]["concept"] not in HELD or ents[b_].get("count", 1) > 1 or pos[b_] is None or pos[a_] is None:
                continue
            w_ = toks[max(pos[a_] + 1, pos[b_] - 3):pos[b_]]
            if "with" not in w_ or any(r2 == "holding" and x2 == a_ for x2, r2, y2 in scene["relations"]):
                continue
            if ents[b_]["concept"] == "shield" and _night_on("pshield") and \
                    (ents[a_].get("word") or "").split()[-1:] in (["knight"], ["knights"]):
                # (wave 13 figures): a knight already carries his own kite shield on the far arm - "a knight with a
                # shield" drew a second, free-standing shield beside him
                ents[b_]["worn_on"] = a_
                rel_ = []
                for x_, r2, y_ in scene["relations"]:      # the shield's own place relations become the knight's
                    if (x_, y_) in ((a_, b_), (b_, a_)):
                        continue
                    rel_.append((a_ if x_ == b_ else x_, r2, a_ if y_ == b_ else y_))
                scene["relations"] = rel_
                trace.append("characters: the knight carries the shield")
                break
            if ents[b_]["concept"] == "sword" or (ents[b_]["concept"] == "cane" and _night_on("pcane")):
                # a sword is drawn by the person itself, raised in the hand (a held box stood it in the grass)
                # (wave 13 figures, pcane): so is a cane - the person's own walking cane with its tip on the ground
                # (the held cane box floated at chest height, hook up, like a raised club)
                kind_ = ents[b_]["concept"]
                ents[b_]["worn_on"] = a_
                ents[a_].setdefault("attrs", {})["prop"] = kind_
                scene["relations"] = [(x_, r2, y_) for x_, r2, y_ in scene["relations"] if b_ not in (x_, y_)]
                trace.append("characters: %s holds the %s" % (ents[a_].get("word") or "person", kind_))
                break
            scene["relations"][j] = (a_, "holding", b_)
            trace.append("characters: %s holds the %s (with)" % (ents[a_].get("word") or "person", ents[b_]["concept"]))
    # (night characters 3, fetch): "a dog bringing a stick to its owner", "a dog fetching a ball", "a cat bringing a mouse
    # to a girl": the pet carries the thing in its mouth and faces the one it brings it to (the stick stood as a pole
    # in the road beside it)
    if _night_on("fetch"):
        FETCH = {"fetching", "fetches", "fetch", "bringing", "brings", "retrieving", "retrieves", "delivering", "returning",
                 "returns", "carrying", "carries"}
        if _night_on("pcatch"):
            # (wave 13 figures, pcatch; critic5): "a bear catching a fish", "a cat that caught a mouse" = the catch is
            # held in the mouth (the bear just stood there with the fish far off)
            FETCH = FETCH | {"catching", "catches", "caught", "catch", "grabbing", "grabs"}
        PETS = {"dog", "cat", "fox", "wolf", "lion", "tiger", "bear", "otter", "raccoon"}
        for i, t in enumerate(toks):
            if t not in FETCH:
                continue
            prv = [k for k in range(len(ents)) if pos[k] is not None and pos[k] < i and ents[k]["concept"] in PETS]
            nxt = [k for k in range(len(ents)) if pos[k] is not None and i < pos[k] <= i + 3 and
                   (not is_creature(ents[k]) or ents[k]["concept"] in ("field mouse", "mouse", "fish", "rat"))]
            if not prv or not nxt:
                continue
            a_, b_ = max(prv, key=lambda k: pos[k]), min(nxt, key=lambda k: pos[k])
            from .registry import CONCEPTS as _C
            hb_ = _C.get(ents[b_]["concept"], {}).get("height", 1)
            if hb_ > .8 and ents[b_]["concept"] != "stick":
                continue
            if hb_ * ents[b_].get("size", 1) > .5:
                ents[b_]["size"] = .45 / hb_   # a stick to fetch is a short branch (the lookalike was a tall pole)
                ents[b_]["mouth_size"] = True
            if any(x_ == a_ and r_ == "holding" and y_ == b_ for x_, r_, y_ in scene["relations"]):
                continue
            to_ = next((k for k in range(len(ents)) if pos[k] is not None and pos[k] > pos[b_] and is_creature(ents[k])
                        and "to" in toks[pos[b_]:pos[k]]), None)
            scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if b_ not in (x_, y_)
                                  and not (to_ is not None and {x_, y_} == {a_, to_})]
            scene["relations"].insert(0, (a_, "holding", b_))
            if to_ is not None:
                scene["relations"].append((a_, "toward", to_))
            ents[a_].setdefault("attrs", {})["action"] = "carry"
            if ents[b_]["concept"] == "ball":
                ents[b_]["mouth_size"] = True   # a ball in the mouth is mouth-sized
            trace.append("characters: %s carries the %s in its mouth%s" % (ents[a_]["concept"], ents[b_]["concept"],
                                                                         " to the %s" % ents[to_]["concept"] if to_ is not None else ""))
    # (night characters 3, restpose): "a knight resting under an oak tree", "a hiker relaxing by a lake": a resting
    # person sits on the ground (stood at attention); "two kids building a sandcastle", "digging in the sand",
    # "planting flowers": kneels at the work (stood beside it)
    if _night_on("restpose"):
        REST = {"resting", "rests", "relaxing", "relaxes", "lounging", "lounges", "unwinding", "sunbathing"}
        WORK = {"building", "builds", "digging", "digs", "planting", "plants", "gardening", "weeding", "sculpting"}
        for i, t in enumerate(toks):
            if t not in REST and t not in WORK:
                continue
            prv = [k for k in range(len(ents)) if pos[k] is not None and pos[k] < i and ents[k]["concept"] == "person"]
            if not prv:
                continue
            k = max(prv, key=lambda k: pos[k])
            e = ents[k]
            if e.get("pose") not in ((None, "standing", "lying") if t in REST else (None, "standing")) or (e.get("attrs") or {}).get("inter"):
                continue
            if t in WORK and not set(toks[i + 1:i + 5]) & {"sandcastle", "sandcastles", "sand", "garden", "flowers", "flower",
                                                         "snowman", "snow", "hole", "seeds", "tree", "trees", "vegetables"}:
                continue
            e["pose"] = "sitting" if t in REST else "kneeling"
            trace.append("characters: '%s' -> %s %s" % (t, e.get("word") or "person", e["pose"]))
    # (night characters 3, nestfeed): "a bird feeding its chicks in a nest", "a robin feeding her babies": the chicks sit
    # IN the nest, heads up and beaks wide open, the parent perched on the rim with a worm (the chicks stood on the
    # grass round a nest full of eggs, the parent on the ground beside it)
    if _night_on("nestfeed") and set(toks) & {"feeding", "feeds", "feed"}:
        CHICK = {"chick", "chicks", "baby", "babies", "young", "nestlings", "nestling", "hatchlings", "hatchling",
                 "fledglings", "fledgling", "birdies"}
        par = next((k for k, e in enumerate(ents) if family_of(e["concept"]) == "bird" and e.get("count", 1) == 1
                    and not set((e.get("word") or "").split()) & CHICK), None)
        kids = [k for k, e in enumerate(ents) if k != par and (set((e.get("word") or e["concept"]).split()) & CHICK or
                                                               (family_of(e["concept"]) == "bird" and e.get("count", 1) >= 2))]
        nest = next((k for k, e in enumerate(ents) if e["concept"] == "bird nest"), None)
        if par is not None and kids and (nest is not None or "nest" in toks or family_of(ents[kids[0]]["concept"]) == "bird"):
            if nest is None:
                from .registry import CONCEPTS as _CN
                if "bird nest" in _CN:
                    ents.append({"concept": "bird nest", "word": "nest", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                 "pose": None, "facing": None, "implicit": True})
                    pos.append(None)
                    nest = len(ents) - 1
            if nest is not None:
                n_ = sum(ents[k].get("count", 1) for k in kids)
                ents[nest]["chicks_in"] = max(3, min(4, n_))
                for k in kids:
                    ents[k]["worn_on"] = nest
                scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"]
                                      if x_ not in kids + [par] and y_ not in kids + [par]]
                scene["relations"].append((par, "on", nest))
                ents[par]["pose"] = None
                ents[par]["feeds_nest"] = True
                trace.append("characters: %s feeds %d chicks in the nest" % (ents[par]["concept"], ents[nest]["chicks_in"]))
    # (night characters 3, pouch; critic C34): "a kangaroo with a joey in her pouch" - the joey peeks out of the
    # mother's pouch (it was a second full-size kangaroo standing on her head); the joey / baby / pouch entities are
    # drawn by the mother (worn_on), draw_kangaroo adds the little head and paws at the pouch
    if _night_on("pouch") and "pouch" in toks:
        kk = [k for k, e in enumerate(ents) if e["concept"] == "kangaroo"]
        if kk:
            mom = max(kk, key=lambda k: (ents[k].get("size", 1), -k))
            hid = []
            for j, e2 in enumerate(ents):
                w2 = (e2.get("word") or e2["concept"]).split()[-1:]
                if j != mom and (e2["concept"] in ("kangaroo", "pouch") or w2 in (["joey"], ["joeys"], ["baby"], ["babies"], ["pouch"])):
                    e2["worn_on"] = mom
                    hid.append(j)
            if hid:
                scene["relations"] = [(x_, r_, y_) for x_, r_, y_ in scene["relations"] if x_ not in hid and y_ not in hid]
                ents[mom]["joey"] = True
                trace.append("characters: joey peeks out of the kangaroo's pouch")
    # ---- drawing mode
    for k, e in enumerate(ents):
        if not is_creature(e) or e["concept"] == "person":
            continue
        fam = family_of(e["concept"])
        if fam not in PAW_FAMILIES:
            continue
        at = e.setdefault("attrs", {})
        if at.get("anthro"):
            at["char"] = "biped"
        elif _night_on("duckboots") and e["concept"] == "duck" and not e.get("expression") and at.get("wear") and \
                all(w_["item"] == "boots" for w_ in at["wear"]) and e.get("count", 1) <= 3:
            # (night characters 2, duckboots): a duck that only wears boots stays the side-view mallard with the boots
            # drawn on its legs (draw_duck); as a sit character it lost every duck cue (a brown penguin)
            at["profile_boots"] = True
            trace.append("characters: duck keeps its side view, boots on its legs")
            continue
        elif (e.get("expression") or at.get("wear") or at.get("chibi")
              or (e.get("pose") == "sitting" and fam == "quadruped" and _night_on("sitchar")
                  and not (e["concept"] in ("dog", "cat") and _night_on("sit2") and not _hung_support(scene, k)
                           and not _indoor_sit(scene)))) \
                and e.get("pose") in (None, "standing", "sitting") and not at.get("action") and e.get("count", 1) <= (6 if (at.get("wear") and _night_on("crowd")) else 3):
            # (night, sitchar): a sitting four-legged animal is drawn as the sitting character - the side-view
            # drawers had no sitting pose (a sitting dog stood, sunk into the grass)
            at["char"] = "sit"
        else:
            continue
        if e.get("pose") in NO_CHAR_POSES and at["char"] == "biped" and e.get("pose") not in ("walking", "upright", "dancing"):
            pass
        e["pose"] = None if at["char"] == "sit" or e.get("pose") in ("upright", "rearing") else e.get("pose")
        if fam == "bird" and e["pose"] in (None, "flying"):
            e["pose"] = "standing"   # rule: a bird character stands on the ground (it is not a speck in the sky)
        trace.append("characters: %s drawn as a %s character" % (e["concept"], at["char"]))
    # rule: only a wearer that draws its own clothes keeps them absorbed: a posed animal drawn by its normal model
    # (a dog running in a hat) keeps the hat as a thing on its head (the layout's worn-thing anchors); a person's
    # backpack stays the backpack object the person renderers already carry on the back
    for b_, e_ in enumerate(ents):
        a_ = e_.get("worn_on")
        if a_ is None:
            continue
        w8 = ents[a_]
        keep = w8.get("joey") or w8.get("chicks_in") or (w8.get("attrs") or {}).get("char") or (w8.get("attrs") or {}).get("profile_boots") or (w8["concept"] == "person" and (e_["concept"] != "backpack" or _night_on("pbackpack")))
        # (night, pbackpack): a person's worn backpack is drawn by people.py on the back (the layout anchor put it at
        # head height on a child)
        if not keep:
            del e_["worn_on"]
            it_ = _worn_item(e_, toks, None)
            wl = (w8.get("attrs") or {}).get("wear") or []
            if it_ and w8["concept"] == "person":
                for j, w in enumerate(wl):
                    if w["item"] == it_["item"]:
                        del wl[j]
                        break
            trace.append("characters: %s stays a separate %s (its wearer has no character drawing)" % (e_["concept"], e_["concept"]))
    shown = [e for e in ents if e.get("worn_on") is None]
    if len(shown) == 1 and shown[0]["concept"] == "person" and shown[0]["count"] == 1 and shown[0].get("expression") \
            and not shown[0].get("body_emotion") \
            and not scene.get("framing") and not scene.get("place") \
            and not [r_ for r_ in scene["relations"] if ents[r_[2]].get("worn_on") is None]:
        # rule: a lone person whose point is a face (an expression, now that worn things are absorbed) is a close-up
        scene["framing"] = "close"
        trace.append("characters: lone %s person -> close-up" % ents[0]["expression"])
    return scene


# ---------------------------------------------------------------- species look (shared by 2D and 3D)
_LOOK = {}


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _light(c, k=.55):
    return tuple(int(v + (250 - v) * k) for v in c)


def look(concept, color=None, word=None):
    """species description for the character drawers: dict with kind (mammal / primate / bird / frog / reptile),
    colours and the parts that make the species readable (ears, snout, markings, tail, beak, mane, horns ...)."""
    key = (concept, tuple(color) if color else None)
    if key in _LOOK:
        return dict(_LOOK[key])
    fam, P = None, {}
    try:
        from .open_vocab import family_params
        from pydraw3d.families import _params
        fp = family_params(concept)
        if fp:
            fam, merged = fp
            P = dict(_params(fam, merged))
            P["color"] = merged.get("color", P.get("color"))
            P["natural_colors"] = merged.get("natural_colors") or {}
    except Exception:
        fam, P = None, {}
    base = tuple(P.get("color") or (160, 120, 85))
    fur = tuple(color) if color else base

    def cc(v, default=None):
        if v is None:
            return default
        if v == "light":
            return _light(fur, .6)
        if v == "dark":
            return _shade(fur, .55)
        if v == "coat":
            return fur
        if isinstance(v, (tuple, list)) and len(v) == 3:
            return tuple(v)
        return default
    L = dict(kind="mammal", fam=fam, fur=fur, belly=None, muzzle=None, ears="pointed", ear_size=1.0, ear_col=fur,
             inner_ear=(236, 160, 160), snout=.08, nose_col=(40, 32, 32), eye_patch=None, mask=None, stripes=None, spots=None,
             tail="thin", tail_len=.4, tail_col=fur, tail_tip=None, tail_rings=None, mane=None, horns=False, trunk=False,
             tusks=False, spikes=None, beak=None, beak_shape=None, crest=None, face_disc=None, wing_col=None, iris=(40, 30, 26),
             feet="paws", whiskers=False, fluffy=False, hooves=None)
    if fam == "quadruped":
        L.update(ears=P.get("ears", "pointed"), ear_size=float(P.get("ear_size", 1.0) or 1.0), snout=float(P.get("snout", .08)),
                 belly=cc(P.get("belly")), muzzle=cc(P.get("muzzle")), ear_col=cc(P.get("ear_col"), fur),
                 nose_col=cc(P.get("nose_col"), (40, 32, 32)), eye_patch=cc(P.get("eye_patch")), mask=cc(P.get("mask")),
                 tail=P.get("tail_kind", "thin"), tail_len=float(P.get("tail", .3) or 0), tail_col=cc(P.get("tail_col"), fur),
                 tail_tip=cc(P.get("tip_col")), tail_rings=cc(P.get("tail_rings")), horns=P.get("horns", "none") != "none", horn_kind=P.get("horns", "none"),
                 trunk=float(P.get("trunk", 0) or 0) > 0, tusks=float(P.get("tusks", 0) or 0) > 0,
                 spikes=(cc(P.get("spike_col"), _shade(fur, .6)) if float(P.get("spikes", 0) or 0) > 0 else None),
                 fluffy=float(P.get("fluffy", 0) or 0) > .5, hooves=cc(P.get("hoof_col")) if P.get("feet") == "hooves" else None,
                 bib=cc(P.get("bib")), neck=float(P.get("neck_len", .14) or 0))
        if P.get("mane"):
            L["mane"] = cc(P.get("mane_col") if P.get("mane_col") != "dark" else None, _shade(fur, .62))
        pat = P.get("pat")
        if pat and isinstance(pat, (tuple, list)) and pat[0] == "stripes":
            L["stripes"] = tuple(pat[1])
        elif pat and isinstance(pat, (tuple, list)) and pat[0] in ("spots", "rosettes", "patches"):
            L["spots"] = tuple(pat[1])
        L["whiskers"] = concept in ("cat", "kitten", "tiger", "lion", "mouse", "field mouse", "rat", "rabbit", "leopard", "otter", "seal")
        if L["snout"] < .055 and L["ears"] == "pointed":
            L["whiskers"] = True
    elif fam == "primate":
        L.update(kind="primate", ears=P.get("ears", "round"), ear_size=float(P.get("ear_size", 1.0) or 1.0), snout=float(P.get("snout", .03)),
                 muzzle=cc(P.get("muzzle"), _light(fur, .55)), belly=cc(P.get("belly")), tail=P.get("tail_kind", "thin"),
                 tail_len=float(P.get("tail", .3) or 0), nose_col=cc(P.get("nose_col"), (50, 38, 34)), eye_patch=cc(P.get("eye_patch")),
                 ear_col=cc(P.get("ear_col"), fur))
        if L["muzzle"] == fur:
            L["muzzle"] = _light(fur, .45)
    elif fam == "bird":
        bc = cc(P.get("beak_col"), (240, 170, 50)) if P.get("beak_col") else (240, 170, 50)
        L.update(kind="bird", ears="none", beak=bc, beak_shape=P.get("beak_shape", "cone"), tail="none", feet="bird",
                 belly=(_light(fur, .8) if float(P.get("belly", 0) or 0) > .5 else None), wing_col=cc(P.get("wing_col"), _shade(fur, .85)),
                 crest=("ears" if P.get("crest_kind") == "ears" and float(P.get("crest", 0) or 0) > 0 else
                        "tuft" if float(P.get("crest", 0) or 0) > .05 else None),
                 face_disc=(_light(fur, .45) if P.get("face") == "front" else None))
        if P.get("crest_kind") == "comb" or concept in ("chicken", "hen", "rooster", "cock"):
            L["comb"] = (215, 40, 40)
        if float(P.get("neck", 0) or 0) > .4:
            L["neck"] = float(P.get("neck"))
        if concept == "penguin" or (word or "").endswith("penguin"):
            L.update(belly=(246, 244, 238), beak=(240, 150, 50))
        if L["beak_shape"] == "flat":
            L["beak"] = (240, 160, 45)
    elif fam == "frog":
        L.update(kind="frog", ears="none", snout=0, tail="none", belly=_light(fur, .55), feet="webbed", nose_col=_shade(fur, .5))
    elif fam in ("lizard", "turtle", "dinosaur"):
        L.update(kind="reptile", ears="none", snout=.1, tail="thick", tail_len=.5, belly=_light(fur, .5), nose_col=_shade(fur, .5))
        if fam == "turtle":
            L.update(tail="stub", shell=_shade(fur, .7))
    elif fam == "pinniped":
        L.update(ears="none", tail="none", snout=.06, whiskers=True)
    # small fixes that make a species read in a front view
    if concept in ("field mouse", "mouse", "rat", "hamster"):
        L.update(ears="round", ear_size=1.6, inner_ear=(240, 170, 175))
    if concept in ("bear", "teddy bear", "brown bear", "polar bear", "giant panda", "panda", "koala"):
        L["ears"] = "round"
    if concept == "pig":
        L.update(snout=.02, nose_col=(236, 150, 160), ears="pointed", tail="curly", pig=True)
    if concept in ("cat", "kitten", "tiger", "lion", "leopard", "cheetah"):
        L["iris"] = (120, 170, 60) if concept in ("cat", "kitten") else (200, 150, 40)
    if concept == "tiger" and not L.get("belly"):
        L["belly"] = (246, 244, 238)
    if concept == "rabbit":
        L.update(ears="long", ear_size=1.2)
    if concept == "fox":
        L.update(tail_tip=(246, 244, 238))
    if concept in ("dog", "puppy"):
        L.update(ears="floppy", ear_col=_shade(fur, .7))
    nat = P.get("natural_colors") or {}
    _LOOK[key] = L
    return dict(L)


def char_info(e, info):
    """layout hook: a character's box (height in metres, aspect) differs from the animal's side-view box"""
    at = e.get("attrs") or {}
    mode = at.get("char")
    if e["concept"] == "person":
        if at.get("chibi"):
            return dict(info, height=info["height"] * .8)
        return info
    if not mode:
        return info
    h = info["height"]
    if mode == "biped":
        # rule: an anthropomorphic animal is a small person: tall enough for its props (a guitar, a book) to read
        hh = max(.85, min(1.5, h * 1.6)) * (.85 if at.get("chibi") else 1.0)
        return dict(info, height=hh, aspect=.62 if not at.get("chibi") else .72, on_top=.5)
    # sitting front view: as tall as the animal's head when sitting; small animals are drawn bigger so the face reads
    hh = max(.3, min(1.6, h * 1.05))
    return dict(info, height=hh, aspect=.8 if not at.get("chibi") else .86, on_top=.8)


def _night_on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def stage(scene, insts, W, H, trace):
    """layout hook (night): two characters doing something TOGETHER are staged so the action reads -
    chase: the chased runs ahead, heading away from the chaser (both face the same way)"""
    by_ent = {}
    for it in insts:
        by_ent.setdefault(it.ent, []).append(it)
        ew_ = scene["entities"][it.ent].get("expr_word") if 0 <= it.ent < len(scene["entities"]) else None
        if ew_:
            it.expr_word = ew_   # (night characters 3, body): the emotion word, for people.py's body language
        if 0 <= it.ent < len(scene["entities"]) and scene["entities"][it.ent].get("joey"):
            it.joey = True       # (night characters 3, pouch)
        if 0 <= it.ent < len(scene["entities"]) and scene["entities"][it.ent].get("paw_float"):
            it.paw_float = True  # (night characters 3, otterhands)
        if 0 <= it.ent < len(scene["entities"]) and scene["entities"][it.ent].get("chicks_in"):
            it.chicks_in = scene["entities"][it.ent]["chicks_in"]   # (night characters 3, nestfeed)
    for it in insts:
        N_ = it.bound if (0 <= it.ent < len(scene["entities"]) and scene["entities"][it.ent].get("feeds_nest")) else None
        if N_ is None or not getattr(N_, "chicks_in", None) or not hasattr(it, "x"):
            continue
        # the parent perches on the rim, turned in to the open beaks
        k_ = min(1.0, N_.h * 1.6 / max(it.h, 1e-6))
        it.h *= k_
        it.w *= k_
        side = -1 if N_.x > W / 2 else 1
        it.x = N_.x + side * N_.w * .42
        it.y = N_.y - N_.h * .5
        it.facing = "left" if side > 0 else "right"
        N_.feed_side = side
        trace.append("characters: the %s perches on the nest rim" % it.concept)
    if _night_on("chase2"):
        for it in insts:
            fl = (getattr(it, "attrs", None) or {}).get("flee_from")
            if fl is None or fl not in by_ent or not hasattr(it, "x") or not hasattr(by_ent[fl][0], "x"):
                continue
            ch = by_ent[fl][0]
            if abs(it.x - ch.x) < 1:
                continue
            it.facing = ch.facing = "right" if it.x > ch.x else "left"
            it.face_target = None
            trace.append("characters: %s flees from %s (both head %s)" % (it.concept, ch.concept, it.facing))
    if _night_on("inter"):
        _stage_pairs(scene, insts, W, H, trace)
    if _night_on("pplay"):
        # (wave 13 figures, pplay): "three children playing in the snow", "kids playing in the park": a group that
        # plays with nothing named is caught mid-game - one runs, one jumps, one waves - instead of standing in a row
        groups = {}
        for it in insts:
            if it.concept != "person" or not hasattr(it, "x") or getattr(it, "pose", None) not in (None, "standing"):
                continue
            e_ = scene["entities"][it.ent] if 0 <= it.ent < len(scene["entities"]) else {}
            if (e_.get("attrs") or {}).get("action") != "play" or e_.get("count", 1) < 2:
                continue
            if any(it.ent in (a2, b2) for a2, r2, b2 in scene["relations"]):
                continue
            groups.setdefault(it.ent, []).append(it)
        for ent_, its in groups.items():
            its.sort(key=lambda o: o.x)
            cx_ = sum(o.x for o in its) / len(its)
            for k_, it in enumerate(its):
                role_ = ("running", "jumping", "wave")[k_ % 3]
                if role_ == "wave":
                    it.play_wave = True
                else:
                    it.pose = role_
                if role_ == "running":
                    it.facing = "right" if it.x < cx_ else "left"   # running in toward the others
            trace.append("characters: %d players caught mid-game (run / jump / wave)" % len(its))
    if _night_on("plean"):
        for it in insts:
            at_ = getattr(it, "attrs", None) or {}
            if at_.get("lean_on") is None or it.concept != "person" or not hasattr(it, "x"):
                continue
            T_ = next((o for o in insts if o.ent == at_["lean_on"] and hasattr(o, "x")), None)
            if T_ is None or T_.h < it.h * .2:
                continue
            # the thing is behind the person's back: the person faces away from it, stands right at its edge (narrow
            # things: trees, posts, lamps) or in front of it (wide things: fences, walls, cars), and the back hand
            # rests on its top when that is below the shoulders
            if T_.concept in ("tree", "pine", "palm tree", "oak", "birch") and T_.h < it.h * 2.0:
                k_ = it.h * 2.3 / T_.h    # a tree you lean on towers over you (size compression made it a shrub)
                T_.h *= k_
                T_.w *= k_
            wide = T_.w > it.w * 1.6 and T_.concept not in ("tree", "pine", "palm tree", "oak", "birch")
            if wide:
                it.x = min(max(it.x, T_.x - T_.w * .3), T_.x + T_.w * .3)
                side = 1 if it.x >= T_.x else -1
                it.facing = "right" if side > 0 else "left"
                it.d = min(it.d, T_.d * .98)
                it.y = max(it.y, T_.y + it.h * .02)
                contact_x = it.x - (1 if side > 0 else -1) * it.h * .13
            else:
                side = 1 if it.x >= T_.x else -1
                it.facing = "right" if side > 0 else "left"
                it.x = T_.x + side * (T_.w * .1 + it.h * .1)
                it.y = T_.y + it.h * .01
                it.d = min(it.d, T_.d * .98)
                contact_x = it.x - side * it.h * .1
            top = T_.y - T_.h * T_.info.get("on_top", 1.0)
            it.lean = dict(side=side, pt=(contact_x, top) if (it.y - it.h * .78) < top < (it.y - it.h * .35) else None)
            it.face_target = None
            trace.append("characters: %s leans back against the %s" % (it.concept, T_.concept))
    if _night_on("ppose"):
        for it in insts:
            at_ = getattr(it, "attrs", None) or {}
            if at_.get("kick") is not None and hasattr(it, "x"):
                B_ = next((o for o in insts if o.ent == at_["kick"] and hasattr(o, "x")), None)
                if B_ is not None:
                    # the ball (about 1/8 of a person) on the ground right at the kicking foot
                    f_ = -1 if it.facing == "left" else 1
                    k_ = it.h * .13 / max(B_.h, 1e-6)
                    B_.h *= k_
                    B_.w *= k_
                    B_.x, B_.y, B_.d = it.x + f_ * it.h * .3, it.y, it.d * .99
                    B_.bound, B_.rel, B_.pose = None, None, None
            if at_.get("climb") is not None and hasattr(it, "x"):
                T_ = next((o for o in insts if o.ent == at_["climb"] and hasattr(o, "x")), None)
                if T_ is not None:
                    # half way up the trunk, hugging it, drawn in front of it
                    side = 1 if it.x >= T_.x else -1
                    if T_.h < it.h * 2.2:
                        k_ = it.h * 2.4 / T_.h
                        T_.h *= k_
                        T_.w *= k_
                    it.x = T_.x + side * (T_.w * .07 + it.h * .08)
                    it.y = T_.y - T_.h * .28
                    it.facing = "left" if side > 0 else "right"
                    it.d = T_.d * .99
                    trace.append("characters: %s climbs the %s" % (it.concept, T_.concept))
    if _night_on("picnic"):
        pic = [it for it in insts if (getattr(it, "attrs", None) or {}).get("picnic") and hasattr(it, "x")]
        if pic:
            # the picnickers sit round a blanket in the middle, the basket on it; the farthest-drawn one draws the blanket
            n = len(pic)
            hm = max(it.h for it in pic)
            g_ = max(it.y for it in pic)
            span = min(W * .8, hm * (.55 + .32 * n))
            x0 = W / 2 - span / 2
            for j, it in enumerate(sorted(pic, key=lambda o: o.x)):
                it.x = x0 + span * (j + .5) / n
                it.y = g_ - (hm * .04 if j % 2 else 0)
                it.facing = "right" if it.x < W / 2 else "left"
                it.d = min(o.d for o in pic) * (1.0 + .003 * (j % 2))
            first = max(pic, key=lambda o: (o.d, -o.y))
            first.picnic_blanket = (W / 2 - span * .58, W / 2 + span * .58, g_ - hm * .03, hm * .16)
            for o in insts:
                if o.concept == "basket" and (o.word or "").startswith("picnic") and hasattr(o, "x"):
                    o.h = hm * .2
                    o.w = o.h * o.info["aspect"]
                    o.x, o.y, o.d = W / 2, g_ + hm * .02, min(it.d for it in pic) * .98
                    o.bound, o.rel = None, None
            trace.append("characters: %d picnickers round a blanket" % n)
    if _night_on("cradle"):
        for it in insts:
            if not (getattr(it, "attrs", None) or {}).get("cradled"):
                continue
            hold = it.bound if (it.bound is not None and it.bound.concept == "person") else None
            if hold is None:
                continue
            k_ = hold.h * (.3 if it.concept != "person" else .36) / max(it.h, 1e-6)   # a pet in the arms is about a third of the holder's height
            it.h *= k_
            it.w *= k_
            it.x = hold.x
            hold.holding = "baby"   # people.py: both hands at the chest
    for it in insts:
        if not (getattr(it, "attrs", None) or {}).get("shoulder_ride") or not hasattr(it, "x"):
            continue
        hold = it.bound if (it.bound is not None and it.bound.concept == "person") else None
        if hold is None:
            continue
        # the rider: ~.55 of the carrier, hips on his shoulders just behind the head (the carrier's face stays in
        # front), drawn after him so the legs hang over his chest; his hands reach up to hold her shins
        k_ = hold.h * .9 / max(it.h, 1e-6)
        it.h *= k_
        it.w *= k_
        fh = -1 if hold.facing == "left" else 1
        it.facing = hold.facing
        it.x = hold.x - fh * hold.h * .05
        it.y = hold.y - hold.h * .83
        it.d = hold.d * 1.001
        it.shoulder_ride = True
        if _night_on("shoulders2"):
            it._carrier = hold   # wave 16 gesture: layout re-anchors the rider after later framing moves the carrier
        it.world_h = getattr(hold, "world_h", it.h) * it.h / max(hold.h, 1e-6)   # (3D: same depth as the carrier)
        it.held_by = None   # (compose would snap a held thing into the hand)
        # drawn BEFORE the carrier (his head in front of her body); the carrier redraws her near leg over his chest
        it.pose = "flying"
        it.bound, it.rel = None, None
        hold._rider = it
        hold.holding = None
        hold.reach = {"front": (it.x + fh * hold.h * .08, hold.y - hold.h * .7),
                      "back": (it.x - fh * hold.h * .03, hold.y - hold.h * .7)}
        trace.append("characters: shoulder ride staged")
    if _night_on("peek"):
        for it in insts:
            cv_ = (getattr(it, "attrs", None) or {}).get("peek")
            C_ = next((o for o in insts if o.ent == cv_ and hasattr(o, "x")), None) if cv_ is not None else None
            if C_ is None or not hasattr(it, "x"):
                continue
            # rule (night): peeking from behind X = right behind X at its depth (drawn just before it), half the body
            # showing past its edge; the pair is the subject, framed big (the clown was a speck far behind the tree)
            it.h *= it.d / max(C_.d, 1e-6)
            it.w *= it.d / max(C_.d, 1e-6)
            it.d, it.y = C_.d * 1.01, C_.y - .5
            it.bound, it.rel = None, None
            treeish = "tree" in C_.concept or C_.concept in ("pine", "oak", "palm tree")
            k_ = min(H * .5 / max(it.h, 1e-6), H * (1.15 if treeish else .55) / max(C_.h, 1e-6), 4.0)
            if k_ > 1:
                for o in (it, C_):
                    o.h *= k_
                    o.w *= k_
                C_.y = it.y = max(C_.y, H * .9)
                it.y -= .5
            if not treeish and C_.h > it.h * 1.6:   # a cover far bigger than the peeker shrinks to ~its size
                r_ = it.h * 1.2 / C_.h
                C_.h *= r_
                C_.w *= r_
            C_.x = min(max(C_.x, W * .3), W * .7)
            side = -1 if C_.x > W * .5 else 1   # peek out on the side toward the middle of the frame
            if treeish:
                it.x = C_.x + side * (C_.w * .09 + it.w * .05)
            else:   # a rock / wall / sofa: the head and shoulders show past its edge
                it.x = C_.x + side * (C_.w * .5 - it.w * .05)
            it.facing = "right" if side > 0 else "left"   # looking out, away from the cover
            trace.append("characters: %s peeks from behind %s" % (it.concept, C_.concept))
    if _night_on("props"):
        for it in insts:
            pot = (getattr(it, "attrs", None) or {}).get("stir")
            P_ = next((o for o in insts if o.ent == pot and hasattr(o, "x")), None) if pot is not None else None
            if P_ is None or not hasattr(it, "x"):
                continue
            # rule (night): stirring = standing right at the pot, turned to it, the ladle in it
            side = 1 if P_.x >= it.x else -1
            it.x = P_.x - side * (P_.w * .5 + it.h * .1)
            it.facing = "right" if side > 0 else "left"
            P_.y = it.y = max(P_.y, it.y)
            if P_.h < it.h * .4:
                k_ = it.h * .42 / P_.h
                P_.h *= k_
                P_.w *= k_
                it.x = P_.x - side * (P_.w * .5 + it.h * .1)
            trace.append("characters: %s stirs the %s" % (it.concept, P_.concept))


def frame(scene, insts, W, H, trace):
    """layout hook: characters framed big enough to read, then two-character interactions staged"""
    h0 = {id(it): it.h for it in insts if hasattr(it, "h")}
    _frame(scene, insts, W, H, trace)
    if _night_on("group"):
        _group(scene, insts, W, H, trace)
    if _night_on("watering"):
        _stage_watering(insts, W, trace)
    if _night_on("audience"):
        _stage_audience(scene, insts, W, H, trace)
    if _night_on("inter"):
        for a, b, kind in _pairs(insts):
            # rule (night): a pair keeps its size relation when framed (a hugged rabbit stays smaller than the bear)
            big, small = (a, b) if h0.get(id(a), a.h) >= h0.get(id(b), b.h) else (b, a)
            k_big = big.h / max(1e-6, h0.get(id(big), big.h))
            k_small = small.h / max(1e-6, h0.get(id(small), small.h))
            if abs(k_small - k_big) > .02:
                r = k_big / k_small
                small.h *= r
                small.w *= r
    stage(scene, insts, W, H, trace)


PERFORM_VERBS = {"playing", "plays", "performing", "performs", "singing", "sings", "juggling", "juggles", "dancing",
                 "dances", "telling", "tells", "reading", "reads", "busking", "entertaining", "entertains", "showing",
                 "shows", "preaching", "speaking", "speaks", "lecturing", "teaching", "teaches", "drumming", "strumming"}
AUDIENCE_WORDS = {"crowd", "audience", "children", "kids", "people", "friends", "students", "fans", "spectators",
                  "onlookers", "villagers", "passersby", "tourists", "family", "class"}


def _stage_audience(scene, insts, W, H, trace):
    """(night characters 3, audience): "a street musician playing guitar for a small crowd", "a clown juggling for a
    crowd of kids": the performer stands in the middle, a little back, facing out; the audience splits into two wings
    in front of it, turned toward it, the nearer ones lower and closer (a ring of listeners). Before: one row of specks
    with the performer squeezed in at the far edge."""
    from .actions import _toks
    toks = _toks(scene.get("text", ""))
    if not toks:
        return
    ents = scene["entities"]
    fi = next((i for i, t in enumerate(toks) if t in ("for", "to") and i > 0 and
               any(u in PERFORM_VERBS for u in toks[max(0, i - 4):i])), None)
    if fi is None or not set(toks[fi + 1:fi + 6]) & (AUDIENCE_WORDS | {"crowd"}):
        return
    by = {}
    for it in insts:
        if hasattr(it, "x") and (it.bound is None or it.rel in ("next_to", "left_of", "right_of")) and getattr(it, "pose", None) != "flying":
            by.setdefault(it.ent, []).append(it)
    perf = [k for k, v in by.items() if len(v) == 1 and is_creature(ents[k])]
    aud = [k for k, v in by.items() if len(v) >= 2 and is_creature(ents[k])]
    if not perf or not aud:
        return
    P = by[perf[0]][0]
    A = by[aud[0]]
    ga = max(o.y for o in [P] + A)
    sp = max(o.w for o in A) * 1.05
    gap = P.h * .3
    n = len(A)
    ranks = (n + 1) // 2
    need = 2 * (gap + ranks * sp)
    if need > W * .9:
        k_ = W * .9 / need
        for o in A + [P]:
            o.h *= k_
            o.w *= k_
        sp *= k_
        gap *= k_
    P.x, P.y = W / 2, ga - P.h * .04
    P.facing = "right" if P.rng.random() < .5 else "left"
    d0 = P.d
    for j, o in enumerate(sorted(A, key=lambda o: o.x)):
        side = -1 if j % 2 == 0 else 1
        rank = j // 2
        o.x = W / 2 + side * (gap + sp * (rank + .5))
        o.y = ga + P.h * (.03 + .05 * rank)
        o.d = d0 * (.985 - .015 * rank)
        o.facing = "right" if side < 0 else "left"
    for it in insts:   # the performer's prop (a guitar beside it) goes with it
        if it is not P and it.ent not in (perf[0], aud[0]) and hasattr(it, "x") and (it.bound is None or it.bound is P) \
                and getattr(it, "pose", None) != "flying" and abs(it.d - d0) < d0 * .1 and it.h < P.h:
            it.x = P.x + (P.h * .2 if P.facing == "right" else -P.h * .2)
            it.y, it.d = P.y + 1, P.d * .99
    trace.append("characters: %d listeners gather in front of the %s" % (n, P.word or P.concept))


GROUP_TIGHT = {"huddled", "huddle", "huddling", "cuddled", "together", "snuggled", "snuggling", "crowded", "packed"}


def _group(scene, insts, W, H, trace):
    """rule (night characters 2, group): 3-6 of the same creature ("four kids", "a group of penguins", "a family of
    four") stand as ONE group instead of an evenly spaced row of specks: shoulder to shoulder with a little overlap,
    the middle ones a step nearer (a shallow arc, drawn last), the side ones turned in, a little height variety, and
    the whole group framed to ~70% of the width. A family = the two tallest at the ends, the children between them
    (smaller). "huddled / together" = packed tighter."""
    toks = set(scene.get("text", "").lower().replace(",", " ").split())
    by_ent = {}
    for it in insts:
        if hasattr(it, "x") and hasattr(it, "h"):
            by_ent.setdefault(it.ent, []).append(it)
    ents = scene["entities"]
    for k, grp in by_ent.items():
        n = len(grp)
        hosts0 = {getattr(it, "bound", None) for it in grp}
        pair_round = n == 2 and len(hosts0) == 1 and None not in hosts0 and \
            all(getattr(it, "rel", None) == "next_to" for it in grp)   # "two friends around a campfire"
        if not (3 <= n <= 6 or pair_round) or k >= len(ents):
            continue
        e = ents[k]
        from .registry import CONCEPTS
        info = CONCEPTS.get(e["concept"], {})
        if not (e["concept"] == "person" or info.get("animal")) or info.get("flying") and e.get("pose") == "flying":
            continue
        at = e.get("attrs") or {}
        on_host = None
        if len(hosts0) == 1 and None not in hosts0 and all(getattr(it, "rel", None) == "on" for it in grp) and \
                not CONCEPTS.get(next(iter(hosts0)).concept, {}).get("animal") and next(iter(hosts0)).concept != "person" and \
                float(next(iter(hosts0)).info.get("aspect", 1) or 1) >= 1.4 and next(iter(hosts0)).pose != "flying" and \
                getattr(next(iter(hosts0)), "bound", None) is None and next(iter(hosts0)).info.get("row") != "sky":
            on_host = next(iter(hosts0))   # "four penguins huddled together on the ice": all stood stacked on one spot
        if at.get("inter") or (on_host is None and any(getattr(it, "bound", None) is not None and getattr(it, "rel", None) not in ("next_to", "left_of", "right_of")
                                  for it in grp)) or any(getattr(it, "stagger", False) for it in grp):
            continue
        if any(o.bound in grp for o in insts if hasattr(o, "x") and o not in grp and getattr(o, "rel", None) in ("on", "riding")
               and getattr(o, "held_by", None) is None):
            continue
        if e.get("pose") in ("flying", "swimming", "running"):
            continue
        grp.sort(key=lambda it: it.x)
        ga = max(it.y for it in grp)
        d = min(it.d for it in grp)
        cx = sum(it.x for it in grp) / n
        family = "family" in toks and e["concept"] == "person"
        hs = [it.h for it in grp]
        h0 = sorted(hs)[n // 2]
        # size variety (and a family: parents tall at the ends, kids in the middle)
        import random
        rng = random.Random(k * 31 + n)
        for j, it in enumerate(grp):
            s = 1.0 + rng.uniform(-.06, .06) if e["concept"] == "person" else 1.0 + rng.uniform(-.04, .04)
            if family:
                s = (1.0 if j in (0, n - 1) else .74 - .06 * (j % 2)) * (1.0 if j != n - 1 else .95)
                if j not in (0, n - 1):
                    it.age_hint = "child"
            it.h, it.w = h0 * s, it.w / it.h * h0 * s
        tight = bool(toks & GROUP_TIGHT)
        wm = sum(it.w for it in grp) / n
        step = wm * ((.5 if tight else .78) if e["concept"] == "person" else (.55 if tight else .82))
        span = step * (n - 1) + wm
        # frame the group: ~70% of the width, never taller than 70% of the frame
        kz = min(1.6, W * .7 / span, H * .7 / max(it.h for it in grp))
        if kz > 1.05:
            for it in grp:
                it.h *= kz
                it.w *= kz
            step *= kz
            span *= kz
        elif span > W * .92:
            kz = W * .92 / span
            for it in grp:
                it.h *= kz
                it.w *= kz
            step *= kz
            span *= kz
        if on_host is not None and hasattr(on_host, "x"):
            # side by side across the support's top; a support too small for the group grows under it
            b = on_host
            if span > b.w * .9:
                kb = span * 1.1 / b.w
                b.w *= kb
                b.h *= kb
            b.x = min(max(b.x, b.w / 2), W - b.w / 2)
            top = b.y - b.h * b.info.get("on_top", 1.0)
            mid = (n - 1) / 2
            for j, it in enumerate(grp):
                it.x = b.x + (j - mid) * step
                it.y = top + (1 - abs(j - mid) / max(mid, 1)) * b.h * .05
                if e["concept"] != "person" and j != mid:
                    it.facing = "right" if j < mid else "left"
            trace.append("characters: %d %s stand together on the %s%s" % (n, e.get("word") or e["concept"], b.concept,
                                                                          " (huddled)" if tight else ""))
            continue
        hosts = {getattr(it, "bound", None) for it in grp}
        host = next(iter(hosts)) if len(hosts) == 1 else None
        if host is not None and hasattr(host, "x") and getattr(host, "bound", None) is None:
            # gathered round one thing ("three friends around a campfire": all three stood on the same spot):
            # members split to both sides of it, facing it; with 3+ one stands just behind it
            hx = min(max(host.x, W * .3), W * .7)
            host.x, host.y, host.d = hx, ga + H * .01, d * .99
            behind = grp[n // 2] if n >= 3 and n % 2 == 1 else None
            sides = [it for it in grp if it is not behind]
            gapc = host.w * .55 + wm * .45
            if _night_on("pround") and n == 2:
                # rule (wave 14 figures2, pround): gathered round a thing = staged in depth with overlap, the way an
                # illustrator avoids "bookends" (one figure each side, a gap, mirror poses): the first stands IN FRONT of
                # the thing's near corner (overlapping it, nearer = lower and a little bigger), the second stands BEHIND
                # its far corner (partly hidden by it, smaller, higher), both turned in toward it
                hx = min(max(host.x, W * .38), W * .62)
                host.x = hx
                hm_ = max(it.h for it in sides) if sides else 1
                low_ = host.h < hm_ * .45 or host.concept in ("campfire", "fire", "bonfire", "fireplace", "bowl", "pond")
                for j, it in enumerate(sides):
                    sd = -1 if j % 2 == 0 else 1
                    front = j % 2 == 0
                    kz = 1.04 if front else .9
                    it.h *= kz
                    it.w *= kz
                    rank = j // 2
                    if low_:   # a low / hot thing (campfire, bowl): depth staging without standing in it
                        it.x = hx + sd * (gapc * (.95 if front else .85) + rank * step)
                    elif front:
                        it.x = hx + sd * (host.w * .32 + wm * .25 + rank * step * .8)
                    else:
                        # the one behind is never hidden by the thing (critic6: a counted dog vanished behind the kennel):
                        # it stands just past the far corner, at most a quarter of its width overlapped
                        it.x = hx + sd * (host.w * .5 + it.w * .3 + rank * step * .8)
                    it.y = ga + (H * .035 if front else -H * .03) + rank * H * .02
                    it.d = d * (.97 if front else 1.03)
                    it.facing = "right" if sd < 0 else "left"
                    it.turn_to = True
                if behind is not None:
                    behind.h *= .86
                    behind.w *= .86
                    behind.x, behind.y, behind.d = hx + host.w * .05, ga - H * .055, d * 1.05
                trace.append("characters: %d %s gather round the %s in depth (front / behind)" % (n, e.get("word") or e["concept"], host.concept))
                continue
            for j, it in enumerate(sides):
                sd = -1 if j % 2 == 0 else 1
                rank = j // 2
                it.x = hx + sd * (gapc + rank * step)
                it.y = ga + rank * H * .02
                it.d = d * (1 - .01 * rank)
                it.facing = "right" if sd < 0 else "left"
                it.turn_to = True
            if behind is not None:
                behind.h *= .9
                behind.w *= .9
                behind.x, behind.y, behind.d = hx, ga - H * .05, d * 1.03
            trace.append("characters: %d %s gather round the %s" % (n, e.get("word") or e["concept"], host.concept))
            continue
        cx = min(max(cx, span / 2 + W * .04), W - span / 2 - W * .04)
        mid = (n - 1) / 2
        for j, it in enumerate(grp):
            it.x = cx + (j - mid) * step
            depth = 1 - abs(j - mid) / max(mid, 1)   # 1 in the middle, 0 at the ends
            it.y = ga + depth * H * .025 - (1 - depth) * H * .005   # middle a step nearer (drawn later)
            it.d = d * (1 - .02 * depth)
            if e["concept"] != "person" and j != mid:
                it.facing = "right" if j < mid else "left"   # the side ones turn in
        trace.append("characters: %d %s stand as a group%s%s" % (n, e.get("word") or e["concept"], " (family)" if family else "",
                                                                 " (huddled)" if tight else ""))


def _stage_watering(insts, W, trace):
    """(night characters 2, watering): the waterer stands beside the plant facing it, so the can's rose is over it"""
    for can in insts:
        if not (getattr(can, "attrs", None) or {}).get("pour") or getattr(can, "held_by", None) is None:
            continue
        hold = next((o for o in insts if o.ent == can.held_by and hasattr(o, "x")), None)
        if hold is None:
            continue
        tgt = getattr(hold, "bound", None)
        if tgt is None or not hasattr(tgt, "x") or getattr(hold, "rel", None) != "next_to":
            continue
        # the plant goes to the side of the holding hand (a robot's hand is always its right side)
        side = 1 if (hold.concept != "person" or hold.facing != "left") else -1
        span_ = hold.w * .5 + tgt.w * .3 + hold.h * .1
        cx_ = min(max((hold.x + tgt.x) / 2, span_ / 2 + hold.w * .5), W - span_ / 2 - hold.w * .5)
        hx0 = hold.x
        hold.x, tgt.x = cx_ - side * span_ / 2, cx_ + side * span_ / 2
        if getattr(can, "x", None) is not None:
            can.x += hold.x - hx0
        hold.facing = can.facing = "right" if side > 0 else "left"
        can.pour_to = (tgt.x, tgt.y - tgt.h * .75, tgt.w)   # the streams land on the plant
        trace.append("characters: %s faces the %s it waters" % (hold.concept, tgt.concept))


def _pairs(insts):
    """(a, b, kind) instance pairs from attrs["inter"] (a = the lead)"""
    by_ent = {}
    for it in insts:
        if hasattr(it, "x"):
            by_ent.setdefault(it.ent, []).append(it)
    out, seen = [], set()
    for k, grp in by_ent.items():
        inter = (getattr(grp[0], "attrs", None) or {}).get("inter")
        if not inter or not inter.get("lead"):
            continue
        o = inter["with"]
        if o == k:
            if len(grp) >= 2:
                out.append((grp[0], grp[1], inter["kind"]))
        elif o in by_ent:
            out.append((grp[0], by_ent[o][0], inter["kind"]))
    return out


def _stage_pairs(scene, insts, W, H, trace):
    """rule (night): hug = in contact (side by side overlapping, cheek to cheek; a much smaller partner is hugged from
    behind, in front of the bigger one); dance = side by side close enough to hold paws; hand over = facing each other
    an arm's reach apart, the given thing between them. The second one drawn is set a hair nearer (painter order)."""
    for a, b, kind in _pairs(insts):
        if any(o.bound is not None and o.rel not in ("next_to", "left_of", "right_of") for o in (a, b)):
            continue
        ga = max(a.y, b.y)
        cx = (a.x + b.x) / 2
        cx = min(max(cx, W * .3), W * .7)
        d = min(a.d, b.d)
        big, small = (a, b) if a.h >= b.h else (b, a)
        pa = a.concept == "person" or (a.attrs or {}).get("char") == "biped"
        pb = b.concept == "person" or (b.attrs or {}).get("char") == "biped"
        a.y = b.y = ga
        a.d = b.d = d
        left, right = (a, b) if a.x <= b.x else (b, a)
        if kind == "hug" and (a.concept == "person") != (b.concept == "person"):
            # a person hugs an animal: the animal sits right beside, in front; the person's near arm goes round
            # behind it and the hand shows on its far shoulder
            per, ani = (a, b) if a.concept == "person" else (b, a)
            side = 1 if ani.x >= per.x else -1
            ani.x = per.x + side * (per.h * .17 + ani.h * .22)
            mid = (per.x + ani.x) / 2
            shift = min(max(mid, W * .35), W * .65) - mid
            per.x += shift
            ani.x += shift
            ani.d, ani.y, per.d = d * .995, ga + .5, d
            per.facing = "right" if side > 0 else "left"
            ani.facing = "left" if side > 0 else "right"
            tgt = (ani.x + side * ani.h * .24, ani.y - ani.h * .5)
            per.reach = {"front": tgt}
            per.hug_hand_on = (ani, tgt)
            if ani.h < per.h * .8 and per.pose in (None, "standing") and _night_on("kneel"):
                per.pose = "kneeling"   # rule: hugging a small animal = kneel down to it
            trace.append("characters: %s puts an arm round %s" % (per.concept, ani.concept))
        elif kind == "hug" and a.concept == "person" and b.concept == "person":
            sep = .17 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            right.d, right.y = d * .995, ga + .5
            left.facing, right.facing = "right", "left"
            right.reach = {"front": (left.x - left.h * .07, left.y - left.h * .76)}
            left.reach = {"front": (right.x + right.h * .03, right.y - right.h * .74)}
            KIDW = {"child", "kid", "boy", "girl", "son", "daughter", "grandson", "granddaughter", "toddler", "baby",
                    "children", "kids"}

            def _eh(o):    # drawn height: children are ~.64 of their box (people.py age proportions)
                e_ = scene["entities"][o.ent] if 0 <= o.ent < len(scene["entities"]) else {}
                w_ = (e_.get("word") or "").split()[-1:]
                kid_ = (w_ and w_[0] in KIDW) or (e_.get("attrs") or {}).get("age") == "child" or getattr(o, "age_hint", None) == "child"
                return o.h * (.64 if kid_ else 1.0)
            tall, short = (a, b) if _eh(a) >= _eh(b) else (b, a)
            if _night_on("phug") and _eh(short) < _eh(tall) * .8 and getattr(tall, "pose", None) in (None, "standing"):
                # (wave 13 figures, phug): an adult hugging a child kneels down to the child's height (her arm shot out
                # over the child's head at shoulder height) and both reach the other's near shoulder
                tall.pose = "kneeling"
                sep = .2 * _eh(short) + .12 * tall.h
                left.x, right.x = cx - sep / 2, cx + sep / 2
                kh = tall.h * .72            # a kneeling person's shoulder height ~ .72 of standing
                for p_, q_ in ((left, right), (right, left)):
                    qh = kh if q_ is tall else _eh(q_)
                    sg_ = 1 if p_ is left else -1
                    p_.reach = {"front": (q_.x + sg_ * q_.h * .04, q_.y - qh * .78)}
                trace.append("characters: the taller one kneels to hug")
            elif _night_on("phug"):
                # (phug) grown-ups hug CLOSE - bodies overlapping, each arm wrapping round the other's back - not two
                # stiff arms stretched across a gap
                sep = .1 * (a.h + b.h)
                left.x, right.x = cx - sep / 2, cx + sep / 2
                right.reach = {"front": (left.x - left.h * .1, left.y - left.h * .66)}
                left.reach = {"front": (right.x + right.h * .08, right.y - right.h * .68)}
            trace.append("characters: two people hug")
        elif kind == "hug":
            if small.h < big.h * .72 and small.concept != "person":
                # hugged from behind: the small one stands in front of the big one's belly
                big.x = small.x = cx
                small.x = cx + (W * .0)
                small.d, small.y = d * .995, ga + .5
                big.hug, big.hug_role, small.hug, small.hug_role = small, "back", big, "front"
                trace.append("characters: %s hugs %s from behind" % (big.concept, small.concept))
            else:
                sep = .2 * (a.h + b.h) * (1.0 if (pa and pb) else 1.1)
                left.x, right.x = cx - sep / 2, cx + sep / 2
                right.d, right.y = d * .995, ga + .5
                left.hug, left.hug_role, right.hug, right.hug_role = right, "first", left, "second"
                trace.append("characters: %s and %s hug side by side" % (left.concept, right.concept))
            left.facing, right.facing = "right", "left"
        elif kind == "hands" and getattr(a, "paw_float", False):
            # (night characters 3, otterhands): two otters float on their backs head to head, paws joined between them
            sep = .5 * (a.w + b.w) * .92
            left.x, right.x = cx - sep / 2, cx + sep / 2
            left.facing, right.facing = "right", "left"
            left.paw_to, right.paw_to = right, left
            trace.append("characters: %s and %s float holding paws" % (left.concept, right.concept))
        elif kind == "hands":
            # rule (night): holding hands = side by side, the inner hands joined between them
            sep = .26 * (a.h + b.h) if not (a.concept == "person" and b.concept == "person") else .22 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            right.d, right.y = d * .995, ga + .5
            left.dance, right.dance = (right, 0), (left, 0)   # the dance arms without the kick / note (see character2d)
            left.hands_only = right.hands_only = True
            my = ga - min(a.h, b.h) * .45
            txt_ = " " + scene.get("text", "").lower().replace("-", " ") + " "
            if _night_on("highfive") and (" high five" in txt_ or " fiving " in txt_ or "highfiv" in txt_):
                # (highfive) the joined hands go up high above the heads, palm to palm
                my = ga - min(a.h, b.h) * 1.02
                left.high_five = right.high_five = True
            for it_ in (left, right):
                if it_.concept == "person":
                    it_.reach = {"front": (cx, my)}
            left.facing, right.facing = "right", "left"
            trace.append("characters: %s and %s hold hands" % (left.concept, right.concept))
        elif kind == "readto":
            # (night characters 2, readto): reader and listener sit close side by side, turned to each other; the
            # listener is set a hair nearer
            reader, lis = a, b
            sep = .2 * (a.h + b.h)
            side = 1 if lis.x >= reader.x else -1
            reader.x, lis.x = cx - side * sep / 2, cx + side * sep / 2
            lis.d, lis.y = d * .995, ga + .5
            reader.facing = "right" if side > 0 else "left"
            lis.facing = "left" if side > 0 else "right"
            reader.turn_to = lis.turn_to = True
            trace.append("characters: %s reads to %s" % (reader.concept, lis.concept))
        elif kind == "share":
            # rule (night): sharing an umbrella = close together under one canopy held up between them
            sep = .24 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            right.d, right.y = d * .995, ga + .5
            left.facing, right.facing = "right", "left"
            U_ = next((o for o in insts if o.concept == "umbrella" and hasattr(o, "x")), None)
            if U_ is not None:
                hm = max(a.h, b.h)
                U_.h = hm * .75
                U_.w = max(U_.h * U_.info["aspect"], sep + hm * .5)
                U_.bound, U_.rel, U_.d = a, "on", a.d
                U_.held_by = a.ent
                U_.pose = None
                a.holding = "umbrella"
                if a.concept == "person":
                    a.reach = {"front": (cx, ga - hm * .62)}
                else:
                    a.reach = {"front": (cx, ga - a.h * .78)}
            trace.append("characters: %s and %s share an umbrella" % (left.concept, right.concept))
        elif kind == "pet":
            # rule (night): petting = the person right at the animal's head, facing it, the near hand on its head / neck
            per, ani = (a, b) if a.concept == "person" else (b, a)
            char_ = (ani.attrs or {}).get("char")
            side = 1 if per.x <= ani.x else -1          # the person stands on this side of the animal
            if char_:
                head = (ani.x - side * ani.h * .12, ani.y - ani.h * .72)
                per.x = ani.x - side * (ani.h * .3 + per.h * .12)
            else:
                ani.facing = "left" if side > 0 else "right"   # its head end points at the person
                head = (ani.x - side * ani.w * .36, ani.y - ani.h * .8)
                per.x = head[0] - side * per.h * .2
            mid = (per.x + ani.x) / 2
            sh_ = min(max(mid, W * .3), W * .7) - mid
            per.x += sh_
            ani.x += sh_
            head = (head[0] + sh_, head[1])
            per.facing = "right" if side > 0 else "left"
            per.y = ani.y = ga
            per.d, ani.d = d * .995, d
            per.reach = {"front": head}
            if ani.h < per.h * .55 and per.pose in (None, "standing") and _night_on("kneel"):
                per.pose = "kneeling"
            trace.append("characters: %s pets the %s" % (per.concept, ani.concept))
        elif kind == "walk":
            # rule (night): walking a dog = the dog trots ahead on a leash from the walker's hand to its collar
            walker, dog = (a, b) if a.concept == "person" else (b, a)
            side = 1 if dog.x >= walker.x else -1
            dog.x = walker.x + side * (walker.h * .25 + dog.w * .55)
            mid = (walker.x + dog.x) / 2
            sh_ = min(max(mid, W * .3), W * .7) - mid
            walker.x += sh_
            dog.x += sh_
            walker.facing = dog.facing = "right" if side > 0 else "left"
            dog.d, dog.y = d * 1.005, ga
            walker.d, walker.y = d, ga + .5
            walker.reach = {"front": (walker.x + side * walker.h * .2, ga - walker.h * .45)}
            walker.leash_to = dog
            trace.append("characters: %s walks %s on a leash" % (walker.concept, dog.concept))
        elif kind == "dance":
            sep = .26 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            right.d, right.y = d * .995, ga + .5
            left.dance, right.dance = (right, -1), (left, 1)
            left.facing, right.facing = "right", "left"
            for it_ in (left, right):
                if it_.concept == "person":   # people: the near hands meet between them, the far arm flung up
                    it_.reach = {"front": (cx, ga - it_.h * .6)}
                    it_.dance_up = True
            trace.append("characters: %s and %s dance together" % (left.concept, right.concept))
        elif kind == "table":
            tk = (a.attrs or {}).get("inter", {}).get("table")
            T = next((o for o in insts if o.ent == tk and hasattr(o, "x")), None)
            if T is None:
                continue
            # the table between them, both seated on stools (people) and turned to it, hands on the tabletop
            tx0 = T.x
            T.x = W / 2
            T.y, T.d = ga, d * .99
            hmax = max(a.h, b.h)
            if T.h < hmax * .4:
                k_ = hmax * .42 / T.h
                T.h *= k_
                T.w *= k_
            span = T.w + 2 * hmax * .3
            if span > W * .92:   # the whole group fits the frame: shrink the table first
                k_ = max(.55, (W * .92 - 2 * hmax * .3) / T.w)
                T.w *= k_
                T.h *= max(k_, .85)
            for it_, sd in ((left, -1), (right, 1)):
                it_.x = T.x + sd * (T.w * .5 + it_.h * (.1 if it_.concept == "person" else .16))
                it_.y, it_.d = ga, d
                it_.facing = "right" if sd < 0 else "left"
                if it_.concept == "person":
                    it_.pose = "sitting"
                    it_.stool = True
                    it_.reach = {"front": (T.x + sd * T.w * .22, T.y - T.h * .98)}
            th_ = set((a.attrs or {}).get("inter", {}).get("things") or [])
            for it_ in (a, b):
                if it_.concept != "person" and it_.h < T.h * 1.3:
                    k_ = T.h * 1.3 / it_.h   # an animal at the table is big enough to be seen over it
                    it_.h *= k_
                    it_.w *= k_
            for o in insts:
                if ((o.bound is T and o.rel == "on") or o.ent in th_) and hasattr(o, "x"):
                    # things on the table: centred on it, at most a third of its width (a giant teacup hid the
                    # drinkers)
                    board = o.concept == "chessboard"
                    k_ = min(1.0, T.w * (.5 if board else .2) / max(o.w, 1e-6), T.h * (.22 if board else .3) / max(o.h, 1e-6))
                    o.w *= k_
                    o.h *= k_
                    o.x = T.x + (o.x - tx0) * .4
                    if o.bound is T and o.rel == "on":   # sit on the (moved / resized) table top
                        o.y = T.y - T.h * T.info.get("on_top", .97) + o.h * 0
            trace.append("characters: %s and %s seated at the table" % (left.concept, right.concept))
        elif kind == "argue":
            # rule (night): a quarrel = face to face, leaning in, the thing they fight over on the ground between them
            sep = .5 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            left.facing, right.facing = "right", "left"
            pz = (a.attrs or {}).get("inter", {}).get("prize")
            for o in insts:
                if pz is not None and o.ent == pz and hasattr(o, "x") and o.bound is None:
                    k_ = min(1.0, min(a.h, b.h) * .45 / max(o.h, 1e-6))
                    o.h *= k_
                    o.w *= k_
                    o.x, o.y, o.d = cx, ga + 1, d * .99
                    break
            trace.append("characters: %s and %s quarrel face to face" % (left.concept, right.concept))
        elif kind == "whisper":
            # (night characters 3, whisper): close together, the whisperer leans in to the listener's ear with a hand
            # cupped at the mouth; the listener turns half away (ear to the whisperer), eyebrows up
            wh, ls = (a, b) if (a.attrs or {}).get("inter", {}).get("lead", True) else (b, a)
            sep = .15 * (a.h + b.h)
            side = 1 if ls.x >= wh.x else -1
            wh.x = cx - side * sep / 2
            ls.x = cx + side * sep / 2
            ls.d, ls.y = d * .995, ga + .5
            wh.facing = "right" if side > 0 else "left"
            ls.facing = wh.facing   # ear toward the whisperer
            wh.reach = {"front": (wh.x + side * wh.h * .1, wh.y - wh.h * .83)}
            if ls.concept == "person" and not getattr(ls, "expression", None):
                ls.expression = "surprised"
            trace.append("characters: %s whispers in %s's ear" % (wh.concept, ls.concept))
        elif kind == "give":
            sep = .3 * (a.h + b.h) if (a.concept == "person" and b.concept == "person") else .36 * (a.h + b.h)
            left.x, right.x = cx - sep / 2, cx + sep / 2
            left.facing, right.facing = "right", "left"
            mx = cx
            my = ga - min(a.h, b.h) * .5
            for it in (a, b):
                it.reach = {"front": (mx + (-1 if it is left else 1) * min(a.h, b.h) * .03, my)}
            for o in insts:
                if getattr(o, "held_by", None) == a.ent or (o.bound is a and o.rel == "on"):
                    if o.concept in ("balloon", "kite"):
                        o.x = mx
                        o.y = min(o.y, my - min(a.h, b.h) * .35)
            trace.append("characters: %s hands over to %s (an arm's reach apart)" % (a.concept, b.concept))


def _frame(scene, insts, W, H, trace):
    """layout hook: a scene that is about one or two characters shows them big enough for a face to read
    (the layout sizes animals by their real height: a mouse would be 20 px)."""
    free = [it for it in insts if hasattr(it, "h") and it.bound is None and getattr(it, "pose", None) != "flying"]
    chars = [it for it in free if (getattr(it, "attrs", None) or {}).get("char")
             or (it.concept == "person" and (any(not w.get("role") for w in (getattr(it, "attrs", None) or {}).get("wear") or [])
                                             or (getattr(it, "attrs", None) or {}).get("chibi")))]
    if not chars or len(free) > 2 or len(chars) < len(free) and len(free) > 1 and len(chars) < 1:
        return
    close = scene.get("framing") == "close"
    for it in chars:
        at = it.attrs
        if close and it.concept == "person":
            # rule: a portrait with a hat leaves room above the head for the hat
            tall = any(w["item"] == "hat" and w.get("style") in ("wizard", "witch", "chef", "top", "party", "santa", "crown")
                       for w in at.get("wear") or [])
            if any(w["item"] == "hat" for w in at.get("wear") or []):
                k = .74 if tall else .88
                it.h *= k
                it.w *= k
                it.y = H + it.h * .55
                trace.append("characters: portrait lowered for the hat")
            continue
        mode = at.get("char") or "person"
        for o in insts:
            if getattr(o, "held_by", None) == it.ent and (o.concept in INSTRUMENTS or family_of(o.concept) == "instrument") \
                    and mode == "biped" and o.h < it.h * .5:
                # rule: an instrument played by a character is about half its height (a guitar, not a toy)
                k2 = it.h * .5 / o.h
                o.h *= k2
                o.w *= k2
        for o in insts:
            if getattr(o, "held_by", None) == it.ent and mode == "biped" and not (o.concept in INSTRUMENTS or family_of(o.concept) == "instrument") \
                    and o.concept not in ("balloon", "kite", "umbrella", "flag") and o.h > it.h * .32:
                # rule: what a character holds in a paw is at most about a third of its height (a strawberry, not a beach ball)
                k2 = it.h * .32 / o.h
                o.h *= k2
                o.w *= k2
        tgt = H * {"sit": .5, "biped": .6, "person": .62}[mode] * (1.0 if len(free) == 1 else .78)
        if it.h >= tgt:
            continue
        k = min(tgt / it.h, W * .8 / max(it.w, 1))
        if k <= 1.02:
            continue
        held = [o for o in insts if getattr(o, "held_by", None) == it.ent or (o.bound is it and o.rel == "on")]
        it.h *= k
        it.w *= k
        it.y = max(it.y, min(H * .92, it.y + it.h * .25))
        for o in held:
            o.h *= k
            o.w *= k
        trace.append("characters: %s framed as the subject (x%.2f)" % (it.concept, k))
