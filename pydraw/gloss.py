"""Dictionary reader: appearance from WordNet's own text (glosses, examples, lemma names, part / substance meronyms).

rule: a word's look today comes from hand-written taxa on its WordNet path; a word with no taxon near it gets only its
ancestors' generic shape. But the dictionary already DESCRIBES most things: okapi = "a ruminant mammal ... with a dark
chestnut coat and stripes on the hindquarters and upper legs"; "small European warbler"; "a sandal with flat heels and
an upper of woven leather straps". This module reads that text with a small hand-written grammar (no learned NLP):

  tokens -> chunks  : a run of modifiers (colour, size, length, shape, pattern, material, count words) attaches to the
                      next region / part noun ("dark chestnut coat", "long neck", "two handles", "white flowers"); a
                      run that ends at any other word or a clause break describes the whole thing ("small warbler").
  compounds         : "red-breasted" (colour + region), "long-tailed" (length + part), "three-masted" (count + part),
                      "crimson-and-grey" (two colours), "cream-colored", "eel-shaped" / "dog-like" (borrow a shape),
                      "flat-bottomed", "web-footed", "tailless" / "hornless" / "flightless" (absence).
  phrases           : "with X", "having X", "bearing X" (presence), "without X" / "lacking X" / "no X" (absence),
                      "smaller than a X" / "larger than X" (height from X), "similar to X" / "resembling X" /
                      "like a X" (X's parameters when X is drawn by the same family).
  clause cuts       : text after "feeds on", "used for", "for", "related to", "parasitic on" ... is not about the
                      thing's own looks and is dropped ("feeds on red ants" must not make it red).

The features are then mapped to the family's parameters (per-family tables below): colour per body region, Part pat
(stripes / spots / bands / patches / rosettes / scales), part sizes and enums (neck_len, horns, tusks, crest, beak
shape, spout, lid, sails, chimney...), proportions (round / flat / elongate / tall / squat), material (wood / metal /
glass / stone / leather / fabric / wicker) and setting (aquatic, marine, arboreal, desert, arctic...).
Applied in open_vocab as a layer between the ancestors' taxa and the word's own hand-written taxon (hand wins).
"""
import re

ENABLED = [True]

# ------------------------------------------------------------------ lexicon
COLOURS = {
    "red": (200, 45, 40), "crimson": (170, 25, 45), "scarlet": (220, 40, 30), "vermilion": (225, 70, 40),
    "ruby": (175, 20, 55), "maroon": (115, 30, 35), "cherry": (190, 30, 50), "pink": (240, 155, 175),
    "rose": (230, 110, 140), "rosy": (230, 140, 150), "magenta": (200, 40, 150), "purple": (120, 55, 140),
    "violet": (140, 90, 200), "lavender": (190, 170, 225), "lilac": (200, 165, 215), "mauve": (190, 140, 180),
    "plum": (120, 50, 90), "blue": (55, 95, 195), "navy": (30, 40, 90), "azure": (70, 150, 230),
    "indigo": (60, 50, 130), "turquoise": (60, 190, 190), "cyan": (60, 200, 220), "teal": (40, 130, 130),
    "aqua": (100, 210, 210), "green": (70, 145, 60), "olive": (120, 120, 55), "emerald": (40, 150, 90),
    "lime": (160, 210, 60), "yellow": (240, 205, 45), "golden": (222, 172, 60), "gold": (222, 175, 60),
    "lemon": (245, 230, 80), "cream": (245, 235, 205), "creamy": (245, 235, 205), "ivory": (245, 240, 220),
    "buff": (222, 196, 150), "tan": (205, 165, 115), "beige": (220, 200, 165), "fawn": (200, 165, 120),
    "tawny": (196, 142, 75), "orange": (236, 130, 40), "amber": (225, 150, 40), "apricot": (245, 180, 120),
    "salmon": (240, 140, 115), "coral": (240, 120, 100), "rufous": (180, 85, 45), "russet": (150, 72, 38),
    "rust": (165, 75, 40), "chestnut": (125, 60, 32), "brown": (120, 80, 50), "bronze": (170, 120, 60),
    "copper": (185, 110, 60), "coppery": (185, 110, 60), "cinnamon": (170, 100, 55), "chocolate": (80, 50, 32),
    "sepia": (110, 75, 45), "ochre": (200, 140, 50), "khaki": (185, 175, 120), "sandy": (215, 190, 140),
    "grey": (138, 138, 136), "gray": (138, 138, 136), "silver": (195, 196, 200), "silvery": (195, 196, 200),
    "slate": (95, 105, 118), "ash": (170, 168, 160), "ashy": (170, 168, 160), "white": (246, 244, 238),
    "snowy": (248, 248, 250), "black": (32, 30, 30), "sooty": (55, 50, 50), "ebony": (35, 30, 28),
    "jet": (25, 25, 28), "dun": (175, 150, 110), "grizzled": (150, 145, 135), "hoary": (200, 200, 195),
    "straw": (225, 205, 130), "wine": (115, 25, 50), "burgundy": (115, 25, 45), "lemony": (245, 230, 80),
}
ISH = {"reddish": "red", "pinkish": "pink", "purplish": "purple", "bluish": "blue", "greenish": "green",
       "yellowish": "yellow", "orangish": "orange", "brownish": "brown", "greyish": "grey", "grayish": "grey",
       "whitish": "white", "blackish": "black", "tannish": "tan", "silverish": "silver", "violetish": "violet",
       "rusty": "rust", "golden-yellow": "golden", "dusky": "black"}
TONE = {"dark": .62, "deep": .7, "dusky": .6, "light": 1.45, "pale": 1.6, "bright": 1.12, "vivid": 1.1,
        "brilliant": 1.12, "dull": .85, "rich": .9, "soft": 1.15}

PATTERN_ADJ = {"striped": "stripes", "stripy": "stripes", "streaked": "stripes", "streaky": "stripes", "barred": "stripes",
               "lined": "stripes", "spotted": "spots", "spotty": "spots", "dotted": "spots", "speckled": "spots",
               "flecked": "spots", "freckled": "spots", "pied": "patches", "piebald": "patches", "skewbald": "patches",
               "mottled": "patches", "blotched": "patches", "blotchy": "patches", "dappled": "patches", "patchy": "patches",
               "variegated": "patches", "marbled": "patches", "banded": "bands", "ringed": "bands", "zoned": "bands",
               "checkered": "checker", "chequered": "checker", "checked": "checker", "plaid": "checker",
               "scaly": "scales", "scaled": "scales", "brindled": "stripes", "tabby": "stripes"}
PATTERN_NOUN = {"stripe": "stripes", "stripes": "stripes", "streak": "stripes", "streaks": "stripes", "bars": "stripes",
                "spot": "spots", "spots": "spots", "dots": "spots", "speckles": "spots", "flecks": "spots",
                "blotches": "patches", "blotch": "patches", "patches": "patches", "patch": "patches",
                "markings": "patches", "mottling": "patches", "bands": "bands", "band": "bands", "rings": "bands",
                "rosettes": "rosettes", "checks": "checker", "scales": "scales"}

SIZE = {"tiny": .45, "minute": .4, "miniature": .5, "dwarf": .55, "pygmy": .55, "diminutive": .5, "small": .72,
        "little": .75, "smallish": .8, "large": 1.38, "big": 1.35, "largish": 1.2, "great": 1.3, "huge": 1.9,
        "giant": 2.0, "gigantic": 2.1, "enormous": 2.0, "massive": 1.6, "immense": 2.0, "tall": 1.3, "towering": 1.7}
LENGTH = {"longer": "long", "shorter": "short", "long": "long", "elongate": "long", "elongated": "long", "lengthy": "long", "extended": "long",
          "short": "short", "shortened": "short", "stubby": "short", "stumpy": "short", "truncated": "short",
          "abbreviated": "short"}
BULK = {"larger": "big", "bigger": "big", "smaller": "small", "thicker": "thick", "stouter": "thick", "thinner": "thin",
        "slimmer": "thin", "broader": "broad", "wider": "broad", "narrower": "thin", "large": "big", "big": "big", "great": "big", "huge": "big", "enormous": "big", "prominent": "big",
        "conspicuous": "big", "massive": "big", "showy": "big", "broad": "broad", "wide": "broad",
        "small": "small", "tiny": "small", "minute": "small", "reduced": "small", "vestigial": "small",
        "rudimentary": "small", "inconspicuous": "small", "thick": "thick", "heavy": "thick", "stout": "thick",
        "robust": "thick", "sturdy": "thick", "thin": "thin", "slender": "thin", "slim": "thin", "narrow": "thin",
        "fine": "thin", "delicate": "thin"}
FORM = {"round": "round", "rounded": "round", "roundish": "round", "globular": "round", "globose": "round",
        "spherical": "round", "ball-shaped": "round", "plump": "round", "chubby": "round", "rotund": "round",
        "squat": "squat", "stocky": "thick", "thickset": "thick", "heavyset": "thick", "flat": "flat",
        "flattened": "flat", "depressed": "flat", "compressed": "deep", "deep-bodied": "deep",
        "curved": "curved", "curving": "curved", "recurved": "curved", "arched": "curved", "bent": "curved",
        "hooked": "hooked", "straight": "straight", "pointed": "pointed", "sharp": "pointed", "tapering": "pointed",
        "conical": "conical", "cone-shaped": "conical", "pyramidal": "conical", "columnar": "columnar",
        "cylindrical": "cylindrical", "tubular": "tubular", "trumpet-shaped": "tubular", "funnel-shaped": "tubular",
        "bell-shaped": "bell", "campanulate": "bell", "star-shaped": "star", "forked": "forked", "bifurcate": "forked",
        "bushy": "bushy", "fluffy": "fluffy", "shaggy": "fluffy", "woolly": "fluffy", "wooly": "fluffy",
        "long-haired": "fluffy", "hairy": "hairy", "furry": "hairy", "fuzzy": "hairy", "bristly": "hairy",
        "drooping": "drooping", "pendulous": "drooping", "pendent": "drooping", "floppy": "drooping",
        "weeping": "drooping", "erect": "erect", "upright": "erect", "spiral": "spiral", "twisted": "spiral",
        "spirally": "spiral", "spiraled": "spiral", "spiralled": "spiral", "corkscrew": "spiral", "coiled": "spiral", "spreading": "spreading", "umbrella-shaped": "spreading",
        "flat-topped": "spreading", "branched": "branched", "branching": "branched", "webbed": "webbed",
        "prehensile": "prehensile", "domed": "domed", "dome-shaped": "domed", "high-domed": "domed",
        "elongate": "elongate", "elongated": "elongate", "slender": "slender", "spiny": "spiny", "prickly": "spiny",
        "thorny": "spiny", "armored": "armored", "armoured": "armored", "warty": "warty", "fan-shaped": "fan",
        "palmate": "palmate", "crested": "crested", "tufted": "crested", "plumed": "crested", "horned": "horned",
        "winged": "winged", "luminous": "glow", "luminescent": "glow", "phosphorescent": "glow", "glowing": "glow",
        "bioluminescent": "glow", "wavy": "curved", "oval": "round", "ovoid": "round", "egg-shaped": "round",
        "disk-shaped": "flat", "disc-shaped": "flat", "saucer-shaped": "flat", "shallow": "flat", "squarish": "boxy",
        "square": "boxy", "rectangular": "boxy", "boxlike": "boxy", "cubical": "boxy", "upturned": "curved"}
MATERIAL = {"wooden": "wood", "wood": "wood", "timber": "wood", "oak": "wood", "pine": "wood", "bamboo": "bamboo",
            "metal": "metal", "metallic": "metal", "iron": "metal", "steel": "metal", "tin": "metal",
            "aluminum": "metal", "aluminium": "metal", "brass": "brass", "bronze": "bronze", "copper": "copper",
            "silver": "silver", "gold": "gold", "golden": "gold", "glass": "glass", "glassy": "glass", "crystal": "glass",
            "stone": "stone", "marble": "marble", "granite": "stone", "brick": "brick", "concrete": "concrete",
            "clay": "ceramic", "earthenware": "ceramic", "ceramic": "ceramic", "porcelain": "ceramic",
            "china": "ceramic", "terracotta": "terracotta", "pottery": "ceramic", "leather": "leather",
            "fabric": "fabric", "cloth": "fabric", "canvas": "canvas", "cotton": "fabric", "wool": "fabric",
            "woolen": "fabric", "woollen": "fabric", "silk": "fabric", "silken": "fabric", "linen": "fabric",
            "felt": "fabric", "velvet": "fabric", "woven": "wicker", "wicker": "wicker", "rattan": "wicker",
            "straw": "wicker", "plastic": "plastic", "paper": "paper", "cardboard": "paper", "rubber": "rubber",
            "ivory": "ivory", "bone": "ivory", "thatch": "thatch", "thatched": "thatch", "mud": "mud",
            "adobe": "mud", "log": "logs", "logs": "logs", "ice": "ice"}
# material -> (colour, spec, rough)
MAT_LOOK = {"wood": ((150, 100, 60), .25, .6), "bamboo": ((200, 175, 100), .3, .5), "metal": ((180, 184, 190), .85, .22),
            "brass": ((205, 165, 75), .9, .18), "bronze": ((170, 115, 60), .85, .25), "copper": ((190, 110, 65), .9, .2),
            "silver": ((200, 202, 208), .95, .12), "gold": ((222, 178, 65), .95, .12), "glass": ((185, 215, 230), 1.0, .05),
            "stone": ((175, 170, 160), .1, .85), "marble": ((238, 236, 230), .5, .3), "brick": ((168, 82, 62), .1, .85),
            "concrete": ((190, 190, 186), .1, .8), "ceramic": ((235, 232, 224), .75, .12), "terracotta": ((195, 105, 65), .35, .5),
            "leather": ((115, 65, 38), .45, .4), "fabric": ((120, 130, 160), .08, .9), "canvas": ((225, 212, 180), .05, .95),
            "wicker": ((200, 160, 100), .1, .85), "plastic": ((230, 230, 228), .5, .25), "paper": ((240, 236, 225), .05, .95),
            "rubber": ((45, 45, 48), .3, .7), "ivory": ((240, 232, 210), .5, .3), "thatch": ((196, 164, 96), .05, .95),
            "mud": ((178, 134, 92), .05, .9), "logs": ((132, 88, 52), .1, .85), "ice": ((215, 235, 245), .9, .1)}
NUM = {"one": 1, "single": 1, "two": 2, "double": 2, "twin": 2, "paired": 2, "three": 3, "triple": 3, "four": 4,
       "five": 5, "six": 6, "seven": 7, "eight": 8, "several": 4, "many": 6, "numerous": 6, "multiple": 4}

# region / part nouns -> canonical name
PARTS = {}
for _canon, _ws in {
    "body": "body coat fur pelage plumage skin hide feathers hair upperparts upperpart fleece wool",
    "under": "underparts underpart underside undersides belly bellies abdomen underbody",
    "breast": "breast breasts chest bib",
    "throat": "throat throats gorget chin",
    "head": "head heads crown cap hood nape",
    "face": "face faces cheeks cheek mask",
    "back": "back backs mantle",
    "rump": "rump rumps hindquarters haunches",
    "wings": "wing wings wingbars",
    "tail": "tail tails",
    "legs": "leg legs feet foot paws paw limbs",
    "bill": "bill bills beak beaks",
    "neck": "neck necks",
    "ears": "ear ears",
    "eyes": "eye eyes",
    "snout": "snout snouts muzzle muzzles nose noses rostrum",
    "horns": "horn horns",
    "antlers": "antler antlers",
    "tusks": "tusk tusks",
    "trunk": "trunk trunks proboscis",
    "mane": "mane manes ruff",
    "hump": "hump humps",
    "crest": "crest crests topknot tuft tufts comb plume plumes",
    "fins": "fin fins",
    "dorsal": "dorsal",
    "spines": "spines spine quills quill prickles bristles thorns thorn",
    "fspike": "spike spikes raceme racemes panicle panicles catkin catkins",
    "wood": "wood timber",
    "flesh": "flesh pulp juice sap",
    "shell": "shell shells carapace",
    "claws": "claws claw pincers pincer chelae talons",
    "antennae": "antennae antenna feelers",
    "stinger": "stinger sting",
    "beard": "beard",
    "whiskers": "whiskers barbels barbel",
    "teeth": "teeth tooth fangs",
    "hood": "hood",
    "frill": "frill",
    "dewlap": "dewlap",
    "flippers": "flippers flipper",
    "arms": "arms arm tentacles",
    # plants
    "flowers": "flower flowers blossom blossoms bloom blooms florets floret petals petal corolla inflorescence inflorescences flowerheads",
    "leaves": "leaf leaves foliage fronds frond needles needle leaflets",
    "fruit": "fruit fruits berry berries drupe drupes",
    "nuts": "nuts nut pods pod cones acorns seeds capsules",
    "bark": "bark",
    "stem": "stem stems stalk stalks",
    "centre": "center centre disk disc",
    "branches": "branches branch boughs",
    # artifacts
    "handle": "handle handles grip",
    "spout": "spout spouts nozzle",
    "lid": "lid lids cover stopper cork",
    "wheels": "wheel wheels casters",
    "sails": "sail sails",
    "masts": "mast masts",
    "oars": "oar oars paddles",
    "chimney": "chimney chimneys smokestack smokestacks funnel funnels stack",
    "tower": "tower towers turret turrets steeple steeples spire spires",
    "dome": "dome domes cupola",
    "columns": "column columns pillars pillar colonnade",
    "roof": "roof roofs",
    "door": "door doors",
    "windows": "window windows",
    "blade": "blade blades",
    "point": "point tip",
    "strings": "strings string",
    "keys": "keys keyboard",
    "drawers": "drawers drawer",
    "shelves": "shelves shelf",
    "backrest": "backrest",
    "armrests": "armrests",
    "cushion": "cushion cushions upholstery padding",
    "engine": "engine engines motor",
    "propeller": "propeller propellers",
    "tracks": "tracks treads",
    "deck": "deck decks",
    "cabin": "cabin",
    "barrel": "barrel barrels",
    "screen": "screen display",
    "dial": "dial dials",
    "knobs": "knobs knob buttons",
    "base": "base pedestal",
    "neckpart": "",
}.items():
    for _w in _ws.split():
        PARTS[_w] = _canon
# compound stems: "red-breasted" -> breast
ED_STEM = {"breasted": "breast", "chested": "breast", "tailed": "tail", "headed": "head", "billed": "bill",
           "beaked": "bill", "necked": "neck", "legged": "legs", "footed": "legs", "eared": "ears", "winged": "wings",
           "horned": "horns", "antlered": "antlers", "tusked": "tusks", "backed": "back", "bellied": "under",
           "throated": "throat", "crowned": "head", "capped": "head", "hooded": "head", "faced": "face",
           "toothed": "teeth", "nosed": "snout", "snouted": "snout", "finned": "fins", "crested": "crest",
           "maned": "mane", "haired": "body", "furred": "body", "coated": "body", "feathered": "body",
           "skinned": "body", "shelled": "shell", "leaved": "leaves", "leafed": "leaves", "flowered": "flowers",
           "flowering": "flowers", "fruited": "fruit", "barked": "bark", "rumped": "rump", "eyed": "eyes",
           "handled": "handle", "wheeled": "wheels", "masted": "masts", "sailed": "sails", "spouted": "spout",
           "lidded": "lid", "roofed": "roof", "domed": "dome", "towered": "tower", "stringed": "strings",
           "bladed": "blade", "barreled": "barrel", "barrelled": "barrel", "engined": "engine", "decked": "deck",
           "armed": "arms", "clawed": "claws", "spined": "spines", "stemmed": "stem", "bodied": "body",
           "shouldered": "body", "limbed": "legs", "keeled": "deck", "bottomed": "base"}
ABSENT = {"tailless": "tail", "hornless": "horns", "wingless": "wings", "flightless": "wings", "legless": "legs",
          "earless": "ears", "toothless": "teeth", "spineless": "spines", "handleless": "handle", "lidless": "lid",
          "windowless": "windows", "leafless": "leaves", "stemless": "stem", "finless": "fins", "backless": "backrest",
          "armless": "armrests", "maneless": "mane", "shell-less": "shell"}
HABITAT = [  # (words, setting) first match wins
    ("marine sea seas ocean oceans oceanic reef reefs coral pelagic offshore deep-sea seawater saltwater", "sea"),
    ("aquatic freshwater river rivers lake lakes pond ponds stream streams swamp swamps marsh marshes wetland "
     "wetlands water", "water"),
    ("coastal shore shores seashore seashores seacoast seacoasts beach beaches seaside littoral dunes", "beach"),
    ("arboreal forest forests woodland woodlands woods jungle jungles rainforest rainforests", "forest"),
    ("desert deserts arid", "desert"),
    ("arctic antarctic polar tundra alpine snowy", "snow"),
    ("mountain mountains montane cliffs highlands", "mountains"),
    ("savanna savannas savannah grassland grasslands plains prairie prairies steppe steppes veldt", "savanna"),
]
HAB = {w: s for ws, s in HABITAT for w in ws.split()}
COLOUR_NOUNS = set("orange plum rose cherry olive lime lemon salmon coral wine straw ash rust ivory chocolate cream "
                   "amber ruby emerald jet slate indigo lavender lilac mauve violet tan buff fawn copper gold silver "
                   "bronze cinnamon apricot sepia khaki navy teal aqua turquoise burgundy dun sandy".split())
LIKE_SHAPE = {"egg": "round", "ball": "round", "globe": "round", "pear": "round", "barrel": "round", "cone": "conical",
              "pyramid": "conical", "cylinder": "cylindrical", "tube": "tubular", "trumpet": "tubular",
              "funnel": "tubular", "bell": "bell", "star": "star", "disk": "flat", "disc": "flat", "saucer": "flat",
              "plate": "flat", "cup": "bell", "bowl": "round", "spindle": "elongate", "cigar": "elongate",
              "torpedo": "elongate", "rod": "elongate", "needle": "elongate", "thread": "elongate", "box": "boxy",
              "brick": "boxy", "umbrella": "spreading", "fan": "fan", "heart": "round", "button": "flat",
              "worm": "elongate", "snake": "elongate", "sausage": "elongate", "ribbon": "elongate", "daisy": "ray",
              "aster": "ray", "lily": "tubular", "whip": "elongate", "sword": "elongate", "dagger": "pointed"}
NEG = {"without", "lacking", "no", "lacks", "not", "never", "less", "non", "barely", "hardly"}
STOPW = set("of with having has have bearing bears in on at to from by that which who whose where when as or the a an "
            "its their his her is are was were be being been it this these those than also usually often sometimes "
            "chiefly mainly mostly especially typically very more most less somewhat rather into over under".split())
# words that start a clause about something else
CUTS = re.compile(r"\b(feeds? on|feeding on|preys? on|prey of|eats?|eating|parasitic on|parasite of|used (?:for|to|in|as|by)|"
                  r"for (?:\w+ing|use|the purpose)|related to|closely related|named (?:for|after)|in which|"
                  r"valued for|source of|yields?|producing|whose larvae|larvae of|host of|"
                  r"pollinated by|hunted for|kept as|not(?:ed|able) for|known for|famous for|resembles? that of|for (?:the|a|an|making|holding|carrying|storing|serving)|"
                  r"(?:that|which|who) (?!has|have|is|are|bears?|resembles?|looks?|grows? to)\w+|whose|where)\b[^;:.]*")
REF = re.compile(r"\b(?:similar to|resembling|resembles|resemble|like|related to|looks like)\s+(?:a |an |the )?([a-z][a-z\-]+(?: [a-z][a-z\-]+)?)")
CMP = re.compile(r"\b(smaller|larger|bigger|taller|shorter)\s+than\s+(?:a |an |the |most |other )?([a-z][a-z\-]+(?: [a-z][a-z\-]+)?)")
ALT = re.compile(r"\b(?:(\w+)ed|(\w+))-(and|or)-(\w+)\b")


def _tone(c, k):
    if k >= 1:
        t = min(1.0, k - 1.0)
        return tuple(int(v + (255 - v) * t * .55) for v in c)
    return tuple(int(v * k) for v in c)


def _mix(a, b, t=.5):
    return tuple(int(x * (1 - t) + y * t) for x, y in zip(a, b))


def _colour_word(w):
    """one colour word (incl. -ish, -colored) -> rgb or None"""
    w = w.replace("colored", "").replace("coloured", "").strip("-")
    if w in COLOURS:
        return COLOURS[w]
    if w in ISH:
        return COLOURS[ISH[w]]
    if "-" in w:   # reddish-brown, blue-grey, golden-yellow: mix, weighted to the last (head) colour
        cs = [_colour_word(x) for x in w.split("-")]
        if all(cs):
            c = cs[-1]
            for x in cs[:-1][::-1]:
                c = _mix(c, x, .38)
            return c
    return None


class Feats(dict):
    def __init__(self):
        super().__init__(size=1.0, sizes={}, cmp=[], like=[], col=[], pat=None, parts={}, form=set(), mat=None, hab=None,
                         trace=[], src="gloss")


def _note(F, s):
    if s not in F["trace"]:
        F["trace"].append(s)


def _part(F, part, mods):
    d = F["parts"].setdefault(part, set())
    d.update(mods)
    d.add("present")


def _tokens(text):
    # rule: a capitalised colour / size word inside a gloss is part of a proper name ("Black and Caspian seas",
    # "Red Sea", "Great Lakes", "White Nile"), not a description
    text = re.sub(r"(?<=\w[ (])([A-Z][a-z]+)\b",
                  lambda m: "propername" if (m.group(1).lower() in COLOURS or m.group(1).lower() in SIZE) else m.group(1), text)
    text = text.lower().replace("’", "'")
    text = CUTS.sub(" ; ", text)
    toks = re.findall(r"[a-z][a-z\-']*[a-z]|[a-z]|\d+|[;,.():]", text)
    return [t[:-4] + "-like" if t.endswith("like") and "-" not in t and t[:-4] in LIKE_SHAPE else t for t in toks]


def _flush(F, run, target):
    """attach a run of modifiers to a region / part (target) or to the whole thing (target None)"""
    cols, tone, mods, num = [], 1.0, set(), None
    pat, mat = None, None
    tint = None
    for w in run:
        if w in TONE:
            tone *= TONE[w]
            continue
        c = _colour_word(w)
        if c is not None:
            if w in ISH and w != "dusky":
                # rule: "brownish grey", "reddish brown": an -ish colour tints the next colour (one colour, not two)
                tint = c if tint is None else _mix(tint, c)
                continue
            if tint is not None:
                c, tint = _mix(c, tint, .38), None
            cols.append(_tone(c, tone) if tone != 1.0 else c)
            tone = 1.0
            continue
        if w in PATTERN_ADJ:
            pat = PATTERN_ADJ[w]
        if w in LENGTH:
            mods.add(LENGTH[w])
        if w in BULK:
            mods.add(BULK[w])
        if w in FORM:
            mods.add(FORM[w])
        if w in NUM:
            num = NUM[w]
        if w.isdigit():
            num = int(w)
        if w in MATERIAL:
            mat = MATERIAL[w]
        if w in SIZE and target is None:
            # rule: one size word per text (the strongest), not a product ("large ... large leaves")
            old = F["sizes"].get(F["src"], 1.0)
            if abs(SIZE[w] - 1) > abs(old - 1):
                F["sizes"][F["src"]] = SIZE[w]
            _note(F, "size:" + w)
    if tint is not None:
        cols.append(_tone(tint, tone) if tone != 1.0 else tint)
    if num is not None:
        mods.add("n=%d" % num)
    if target is None:
        if F["src"] == "name" and cols:
            # rule: a colour in the NAME with no region ("white oak", "black bear") is used only when the gloss names
            # no body colour; for trees it is the bark ("red pine", "white birch", "black walnut")
            F["col"].append(("namecol", cols[0]))
            cols = []
        if mat:
            _set_mat(F, mat)
        for c in cols:
            F["col"].append((None, c))
        if cols:
            _note(F, "colour:" + "/".join(w for w in run if _colour_word(w)))
        if pat:
            F["pat"] = (pat, None)
            _note(F, "pattern:" + pat)
        for m in mods & {"round", "flat", "deep", "elongate", "slender", "thick", "squat", "conical", "columnar",
                         "cylindrical", "tubular", "bell", "star", "spreading", "drooping", "fluffy", "hairy",
                         "spiny", "armored", "warty", "crested", "horned", "winged", "glow", "boxy", "domed",
                         "branched", "spiral", "long", "short", "thin", "broad"}:
            F["form"].add(m)
            _note(F, "form:" + m)
        return
    if target in ("pattern",):
        return
    if target.startswith("pat:"):
        F["pat"] = (target[4:], cols[0] if cols else None)
        _note(F, "pattern:%s%s" % (target[4:], " coloured" if cols else ""))
        return
    if cols:
        F["col"].append((target, cols[0]))
        _note(F, "colour:%s" % target)
        if len(cols) > 1 and target in ("body", "flowers"):
            F["col"].append(("second", cols[1]))
    if pat and target in ("body", "flowers", "tail", "wings", "legs", "shell"):
        F["pat"] = (pat, None) if target != "tail" else F["pat"]
        if target == "tail":
            mods.add("ringed")
        _note(F, "pattern:" + pat)
    if target == "wood":
        _set_mat(F, "wood")
    if mat and target in ("body", "handle", "blade", "base", "roof", "lid"):
        if target == "body":
            _set_mat(F, mat)
        mods.add("mat=" + mat)
    _part(F, target, mods)
    _note(F, "part:%s%s" % (target, ("(" + ",".join(sorted(m for m in mods if m != "present")) + ")") if mods else ""))


MAT_RANK = {"gloss": 3, "name": 2, "anc": 1, "parts": 0}


def _set_mat(F, mat):
    """rule: the first material word of a text wins within it; the word's own gloss beats its name, which beats an
    ancestor's gloss ("sabot: a shoe carved from a single block of wood" over footwear's leather)"""
    r = MAT_RANK.get(F["src"], 0)
    if F["mat"] is None or r > F.get("mat_rank", -1):
        F["mat"], F["mat_rank"] = mat, r
        _note(F, "material:" + mat)


def read(text, F=None, src="gloss"):
    """Parse one piece of dictionary text into appearance features (Feats). src: gloss (the word's own gloss),
    anc (a gloss of an ancestor below the nearest taxon), name (the lemma names), parts (meronyms)."""
    F = F if F is not None else Feats()
    F["src"] = src
    low = text.lower()
    for m in CMP.finditer(low):
        ws = m.group(2).split(" ")
        if len(ws) > 1 and (ws[1] in STOPW or ws[1] in ("but", "and", "with")):
            ws = ws[:1]
        F["cmp"].append((m.group(1), " ".join(ws)))
        _note(F, "%s than %s" % m.groups())
    for m in REF.finditer(CUTS.sub(lambda mm: mm.group(0) if mm.group(0).startswith("related") else " ; ", low)):
        ws = m.group(1).split(" ")
        while ws and (ws[-1] in STOPW or ws[-1] in ("but", "and", "in", "with", "except")):
            ws.pop()
        if ws:
            F["like"].append(" ".join(ws))
            # "similar to the giraffe but smaller": a comparison against the referent
            tail = low[m.end():m.end() + 40]
            mc = re.match(r"[^;.]*?\b(smaller|larger|bigger|taller)\b", tail)
            if mc and " than " not in tail[:mc.end() + 6]:
                F["cmp"].append((mc.group(1), ws[-1]))
                _note(F, "%s than %s" % (mc.group(1), ws[-1]))
    toks = _tokens(text)
    run, neg = [], False
    i = 0
    while i < len(toks):
        w = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        # ---- compounds
        if "-" in w and w not in FORM and w not in PATTERN_ADJ:
            ps = w.split("-")
            last = ps[-1]
            if last in ("shaped", "like", "form", "formed", "shape"):
                ref = "-".join(ps[:-1])
                if ref in LIKE_SHAPE:
                    F["form"].add(LIKE_SHAPE[ref])
                    _note(F, "form:%s(%s-%s)" % (LIKE_SHAPE[ref], ref, last))
                elif ref in FORM:
                    F["form"].add(FORM[ref])
                else:
                    F["like"].append(ref)
                i += 1
                continue
            if last in ED_STEM or last.rstrip("s") in PARTS and len(ps) == 2 and ps[0] in COLOURS:
                part = ED_STEM.get(last) or PARTS[last.rstrip("s")]
                head = ps[:-1]
                if "and" in head or "or" in head:
                    head = [h for h in head if h not in ("and", "or")]
                if part == "legs" and head == ["web"]:
                    _part(F, "legs", {"webbed"})
                    i += 1
                    continue
                if part == "base" and head == ["flat"]:
                    F["form"].add("flat_bottom")
                    i += 1
                    continue
                _flush(F, [h for h in head], part)
                i += 1
                continue
            if last in ("colored", "coloured", "tinted", "toned", "hued"):
                c = _colour_word("-".join(ps[:-1]))
                if c:
                    run.append("-".join(ps[:-1]))
                i += 1
                continue
            if "and" in ps or "or" in ps:   # crimson-and-grey, black-and-white
                cs = [x for x in ps if x not in ("and", "or")]
                if all(_colour_word(x) for x in cs):
                    run.extend(cs)
                    i += 1
                    continue
            if _colour_word(w):
                run.append(w)
                i += 1
                continue
            if ps[0] in NUM and last in PARTS:
                _flush(F, run + [ps[0]], PARTS[last])
                run = []
                i += 1
                continue
            # any other compound ("backward-curving", "much-branched", "slender-bodied"): its known pieces modify
            for x in ps:
                if x in TONE or x in PATTERN_ADJ or x in LENGTH or x in BULK or x in FORM or x in NUM or x in SIZE:
                    run.append(x)
            i += 1
            continue
        if w in ABSENT:
            F["parts"].setdefault(ABSENT[w], set()).add("absent")
            _note(F, "absent:" + ABSENT[w])
            i += 1
            continue
        if w in NEG:
            neg = True
            if run:
                _flush(F, run, None)
            run = []
            i += 1
            continue
        # ---- pattern nouns: "stripes", "black spots"
        if w in PATTERN_NOUN and not (w in ("band", "bands") and nxt in PARTS):
            _flush(F, run, "pat:" + PATTERN_NOUN[w])
            run = []
            i += 1
            continue
        if w in PARTS:
            # "tail feathers", "tail fin": the first part noun of a pair names the region
            part = PARTS[w]
            if neg:
                F["parts"].setdefault(part, set()).add("absent")
                _note(F, "absent:" + part)
                neg = False
                run = []
            else:
                if part == "body" and w in ("feathers", "hair") and i > 0 and toks[i - 1] in PARTS:
                    run = []
                    i += 1
                    continue
                _flush(F, run, part)
                run = []
            i += 1
            continue
        if w in HAB and F["src"] in ("gloss", "name") and (F["hab"] is None or F["src"] == "name"):
            F["hab"] = HAB[w]
            _note(F, "habitat:" + w)
        if w in (";", ",", ".", "(", ")", ":") or (w in STOPW and not (w in ("and", "or", "to") and run and _colour_word(run[-1]))):
            if run:
                _flush(F, run, None)
            run = []
            if w in (";", ".", ",", "(", ")", ":", "with", "having", "but", "has", "have", "bearing"):
                neg = False
            i += 1
            continue
        if w in ("and", "or", "to"):
            if w in ("or", "to") and run and _colour_word(run[-1]):
                # rule: "orange to scarlet", "blue or violet": alternatives, keep the first colour only
                j = i + 1
                while j < len(toks) and (toks[j] in TONE or _colour_word(toks[j]) or toks[j] in (
                        "or", "to", "sometimes", "occasionally", "often", "rarely", "usually", "else", "even")):
                    j += 1
                i = j
                continue
            i += 1
            continue
        if w in COLOUR_NOUNS and not (nxt in PARTS or nxt in PATTERN_NOUN or _colour_word(nxt) or nxt in ("and", "or")):
            # rule: orange / plum / rose / cherry / olive... are colours only right before a part, a pattern or another
            # colour ("olive back", "rose petals"); otherwise they name the fruit / flower ("osage orange")
            i += 1
            continue
        if F["src"] == "name" and i == len(toks) - 1 or F["src"] == "name" and nxt == ";":
            i += 1   # rule: the last word of a name is the thing itself ("ground cherry", "sea lavender")
            continue
        known = (w in TONE or _colour_word(w) or w in PATTERN_ADJ or w in LENGTH or w in BULK or w in FORM or w in NUM
                 or w.isdigit() or w in MATERIAL or w in SIZE)
        if known and neg:
            pass   # rule: "less prickly", "not spotted", "no long tail": negated modifiers are dropped
        elif known:
            run.append(w)
        elif run and len(run) > 6:
            _flush(F, run, None)
            run = []
        i += 1
    if run:
        _flush(F, run, None)
    return F


# ------------------------------------------------------------------ gathering text from WordNet
def texts_for(s, names, TAXA, lemma):
    """The dictionary text that describes the word beyond its nearest hand-written ancestor: the lemma names, and the
    gloss + examples + part / substance meronyms of every synset on the path below the deepest ancestor taxon."""
    from nltk.corpus import wordnet as wn
    deep = 0
    for i, n in enumerate(names[:-1]):
        if n in TAXA:
            deep = i
    out = []
    for n in names[deep + 1:]:
        try:
            syn = wn.synset(n)
        except Exception:
            continue
        own = n == names[-1]
        out.append(("gloss" if own else "anc", syn.definition()))
        if own:
            for e in syn.examples()[:2]:
                out.append(("example", e))
        mer = [m.lemma_names()[0].replace("_", " ") for m in syn.part_meronyms()]
        if mer:
            out.append(("parts", "with " + ", ".join(mer)))
        sub = [m.lemma_names()[0].replace("_", " ") for m in syn.substance_meronyms()]
        if sub:
            out.append(("made of", " ".join(x for x in sub if x in MATERIAL)))
    # rule: only the word's own name is read (synonyms such as "yellow locust" / "giant granadilla" contradict it)
    out.append(("name", (lemma or s.lemma_names()[0]).replace("_", " ")))
    return out


def features(s, names, TAXA, lemma):
    F = Feats()
    for src, t in texts_for(s, names, TAXA, lemma):
        if not t:
            continue
        if src == "example":
            # rule: example sentences only contribute what is attached to the word's own name ("the okapi's ...")
            continue
        read(t, F, src if src in ("gloss", "anc", "name") else "parts")
    return F


# ------------------------------------------------------------------ features -> family parameters
REGION = {
    "quadruped": dict(body="color", under="belly", breast="bib", throat="bib", head="mask", face="mask", snout="muzzle",
                      legs="sock", tail="tail_col", ears="ear_col", mane="mane_col", back="back_stripe", horns="horn_col",
                      antlers="horn_col", tusks="tusk_col", spines="spike_col", rump="back_stripe"),
    "primate": dict(body="color", face="face", head="face", under="belly", breast="belly", throat="belly", tail="tail_col",
                    ears="ear_col", mane="mane_col", snout="muzzle", second="belly"),
    "bat": dict(body="color", wings="wing_col", face="face", under="belly"),
    "bird": dict(body="color", back="color", under="color2", breast="color2", throat="color2", head="head_col",
                 face="mask_col", wings="wing_col", tail="tail_col", bill="beak_col", legs="leg_col", crest="crest_col",
                 second="color2", rump="tail_col"),
    "fish": dict(body="color", back="color", under="color2", fins="fin_col", tail="fin_col", second="color2"),
    "pinniped": dict(body="color", under="color2", second="color2"),
    "arthropod": dict(body="color", wings="wing_col", second="color2", under="color2", eyes="eye_col"),
    "mollusc": dict(body="color", shell="shell_col", second="color2"),
    "radial": dict(body="color", second="color2"),
    "worm": dict(body="color", second="color2"),
    "snake": dict(body="color", under="color2", second="color2", back="color"),
    "lizard": dict(body="color", under="color2", second="color2", back="color"),
    "frog": dict(body="color", under="color2", second="color2", back="color", eyes="eye_col"),
    "turtle": dict(body="shell_col", shell="shell_col", head="skin_col", legs="skin_col"),
    "dinosaur": dict(body="color", second="color2", under="color2"),
    "tree": dict(body="color", leaves="color", flowers="flowers", fruit="fruit", nuts="fruit", bark="bark", stem="bark"),
    "shrub": dict(body="color", leaves="color", fruit="berries", nuts="berries", flowers="berries"),
    "flower": dict(body="color", flowers="color", centre="centre", stem="stem_col", second="color2"),
    "cactus": dict(body="color", flowers="flower", spines="spines"),
    "vine": dict(body="color", leaves="color", fruit="fruit"),
    "mushroom": dict(body="color", head="color", stem="stem_col"),
    "grass": dict(body="color", leaves="color", flowers="head_col", fruit="head_col", head="head_col"),
    "rosette": dict(body="color", leaves="color", flowers="centre", centre="centre"),
    "building": dict(body="wall_col", roof="roof_col", door="door_col", tower="tower_col", dome="roof_col"),
    "vessel": dict(body="color", second="color2", base="base_col"),
    "vehicle": dict(body="color", roof="roof_col", second="stripe"),
    "boat": dict(body="color", deck="deck_col", sails="sail_col", second="hull2", chimney="funnel_col"),
    "aircraft": dict(body="color", second="accent"),
    "rocket": dict(body="color", second="body2"),
    "cycle": dict(body="color"),
    "furniture": dict(body="color", cushion="fabric_col"),
    "tool": dict(body="color", blade="head_col", handle="handle_col"),
    "instrument": dict(body="color"),
}
PATTERNED = {"turtle", "quadruped", "primate", "bird", "fish", "arthropod", "lizard", "snake", "frog", "worm", "mollusc", "radial",
             "dinosaur", "pinniped", "vessel"}
GREENISH = lambda c: c[1] > c[0] * 1.05 and c[1] > c[2] * 1.05


def _num(mods, default):
    for m in mods:
        if m.startswith("n="):
            return int(m[2:])
    return default


def _contrast(c):
    lum = .3 * c[0] + .59 * c[1] + .11 * c[2]
    return (35, 30, 28) if lum > 120 else (238, 232, 220)


def apply(fam, base, F, defaults, ref_params=None):
    """Map features to parameter overrides for family `fam`. base: merged ancestor parameters (incl. META facts).
    defaults: the family's defaults. Returns (overrides dict, notes list)."""
    cur = dict(defaults)
    cur.update({k: v for k, v in base.items()})
    out, notes = {}, []

    def g(k):
        return out.get(k, cur.get(k))

    def setp(k, v, why):
        if k in defaults or k in ("color", "height", "setting", "flying", "natural_colors"):
            if g(k) != v:
                out[k] = v
                notes.append("%s=%s (%s)" % (k, _short(v), why))

    def mul(k, f, why, lo=None, hi=None):
        v = g(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and k in defaults:
            nv = v * f
            if lo is not None:
                nv = max(lo, nv)
            if hi is not None:
                nv = min(hi, nv)
            setp(k, round(nv, 4), why)

    # 0. resemblance: "similar to a Pekingese", "eel-shaped": the referent's own parameters (same family only)
    if ref_params:
        for k, v in ref_params.items():
            if k in defaults or k == "color":
                setp(k, v, "like " + ref_params.get("_ref", "?"))
    parts, form = F["parts"], F["form"]
    animalish = fam in ("quadruped", "primate", "bat", "bird", "fish", "pinniped", "arthropod", "mollusc", "radial", "worm",
                        "snake", "lizard", "frog", "turtle", "dinosaur", "creature")
    plant = fam in ("tree", "shrub", "flower", "grass", "rosette", "cactus", "vine", "mushroom", "leaf", "bunch", "fruit")

    # 1. size / comparisons -> height
    h = float(base.get("height", 1.0))
    sz = F["sizes"]
    k = sz.get("gloss", sz.get("name", sz.get("anc", 1.0))) * F["size"]
    for d, ref in F["cmp"]:
        rh = _ref_height(ref)
        if rh:
            k_ = {"smaller": .6, "shorter": .6, "larger": 1.4, "bigger": 1.4, "taller": 1.4}[d] * rh / max(h, 1e-3)
            k = max(.2, min(5.0, k_))
            notes.append("height from '%s than %s'" % (d, ref))
    if abs(k - 1.0) > .03:
        k = max(.25, min(3.0, k))
        setp("height", round(h * k, 3), "size words x%.2f" % k)

    # 2. colours per region; first unregioned colour = main, second = 'second'
    regmap = REGION.get(fam, dict(body="color"))
    seen_main = False
    has_body = any(r in (None, "body") for r, c in F["col"])
    main_c = None
    best_pr = {}
    for reg, c in F["col"]:
        if reg == "namecol":
            if has_body:
                continue
            reg = "bark" if fam == "tree" else "body"
        if reg is None:
            reg = "second" if seen_main else "body"
        if reg == "second" and c == main_c:
            continue
        if reg in ("body",):
            seen_main, main_c = True, c
        key = regmap.get(reg)
        if key is None and reg in ("second",) and fam in PATTERNED and F["pat"] is None:
            F["pat"] = ("patches", c)
            continue
        if key is None:
            continue
        if plant and key == "color" and fam in ("tree", "shrub", "vine") and not GREENISH(c) and reg != "leaves":
            # rule: a tree's / shrub's leaves are green; a colour said of the whole plant ("bright red in autumn",
            # "black pulp") is too vague to place, except a name colour, which is the bark (handled above)
            continue
        if key in ("mask", "sock", "back_stripe", "bib", "belly", "muzzle", "ear_col", "tail_col", "horn_col", "mane_col",
                   "tusk_col", "spike_col", "face", "wing_col", "head_col", "color2", "tip_col", "beak_col", "leg_col",
                   "crest_col", "mask_col", "fin_col", "shell_col", "skin_col", "flowers", "fruit", "bark", "berries",
                   "centre", "stem_col", "head_col", "wall_col", "roof_col", "door_col", "tower_col", "base_col",
                   "deck_col", "sail_col", "hull2", "funnel_col", "accent", "body2", "fabric_col", "handle_col",
                   "eye_col", "flower", "stripe", "spines") or key == "color":
            if key in defaults or key == "color":
                # rule: a colour said of the named region ("white flowers") beats one said of the whole ("pink shading")
                pr = 2 if reg not in ("body", "second") else 1
                if pr >= best_pr.get(key, 0):
                    best_pr[key] = pr
                    setp(key, tuple(c), "colour of " + reg)
    if F["pat"] and fam in PATTERNED and "pat" in defaults:
        kind, c2 = F["pat"]
        main = g("color") or (150, 120, 90)
        sc = {"stripes": 1.5, "spots": 2.0, "patches": 1.2, "bands": 1.6, "rosettes": 1.5, "checker": 1.5, "scales": 2.0}[kind]
        setp("pat", (kind, tuple(c2) if c2 else _contrast(main), sc), "pattern words")

    # 3. habitat -> setting (animals and plants only; a hand setting is kept when it is already specific)
    if F["hab"] and (animalish or plant):
        st = F["hab"]
        if st == "sea":
            st = "underwater" if fam in ("fish", "radial", "mollusc", "worm") else "water" if fam in ("pinniped", "turtle") else "beach"
        if st == "water" and fam in ("fish",):
            st = "underwater"
        if st == "savanna" and plant:
            st = "field"
        if st == "forest" and fam in ("fish",):
            st = None
        if st and base.get("setting") in (None, "field", "garden", "table", "room", "savanna", "forest"):
            setp("setting", st, "habitat")

    # 4. material
    mat = F["mat"]
    if mat and not animalish and not plant:
        col0, spec, rough = MAT_LOOK.get(mat, (None, None, None))
        explicit_col = any(r in (None, "body") for r, c in F["col"])
        if fam == "building":
            m2 = {"wood": "wood", "logs": "logs", "stone": "stone", "marble": "marble", "brick": "brick",
                  "concrete": "concrete", "glass": "glass", "metal": "metal", "canvas": "canvas", "fabric": "canvas",
                  "thatch": "thatch", "mud": "mud", "gold": "gold", "bronze": "bronze", "ice": "snow"}.get(mat)
            if m2:
                setp("material", m2, "material word")
            if mat == "thatch":
                setp("roof", "thatch", "thatched")
        elif fam == "furniture":
            m2 = {"wood": "wood", "metal": "metal", "brass": "gold", "gold": "gold", "glass": "glass", "leather": "leather",
                  "fabric": "fabric", "wicker": "wicker", "bamboo": "wicker", "plastic": "plastic", "stone": "stone",
                  "marble": "stone"}.get(mat)
            if m2:
                setp("material", m2, "material word")
                if m2 in ("fabric", "leather"):
                    setp("upholstered", 1, "material word")
        elif fam in ("vehicle", "boat", "aircraft", "rocket"):
            m2 = {"wood": "wood", "bamboo": "wood", "metal": "metal", "brass": "metal", "copper": "metal", "silver": "metal",
                  "gold": "metal", "canvas": "matte", "fabric": "matte", "leather": "matte", "rubber": "matte",
                  "wicker": "wood", "paper": "matte"}.get(mat)
            if m2:
                setp("mat", m2, "material word")
        elif fam == "tool":
            m2 = {"wood": "wood", "bamboo": "wood", "metal": "metal", "leather": "leather", "plastic": "plastic"}.get(mat)
            if m2:
                setp("handle_mat", m2, "material word")
        elif fam == "vessel":
            if mat == "glass":
                setp("glass", 1, "glass")
            elif mat == "wicker":
                setp("weave", 1, "woven")
            elif "glass" in defaults and g("glass"):
                setp("glass", 0, "not glass")
        if spec is not None:
            if "spec" in defaults:
                setp("spec", spec, "material " + mat)
                setp("rough", rough, "material " + mat)
            if not explicit_col and fam not in ("building",) and col0:
                setp("color", col0, "material " + mat)

    # 5. parts and shape words, per family
    fn = PART_RULES.get(fam)
    if fn:
        fn(parts, form, g, setp, mul, defaults)
    return out, notes


def _short(v):
    if isinstance(v, tuple) and len(v) == 3 and all(isinstance(x, int) for x in v):
        return "#%02x%02x%02x" % v
    s = repr(v)
    return s if len(s) < 40 else s[:37] + "..."


def has(parts, p, *mods):
    m = parts.get(p)
    if not m or "absent" in m:
        return False
    return all(x in m for x in mods) if mods else True


def absent(parts, p):
    return "absent" in parts.get(p, ())


def _quad_rules(parts, form, g, setp, mul, D):
    if has(parts, "neck", "long"):
        mul("neck_len", 2.4, "long neck", hi=.5)
        setp("neck_ang", 68, "long neck")
    elif has(parts, "neck", "short"):
        mul("neck_len", .5, "short neck")
    if has(parts, "legs", "long"):
        mul("leg_len", 1.4, "long legs", hi=.6)
    elif has(parts, "legs", "short"):
        mul("leg_len", .6, "short legs")
    if "slender" in form or "thin" in form or "elongate" in form:
        mul("girth", .85, "slender")
    if "elongate" in form or ("long" in form and "body" not in parts):
        mul("body_len", 1.25, "elongate")
    if "thick" in form or "round" in form or has(parts, "body", "thick"):
        mul("girth", 1.18, "stout")
    if absent(parts, "tail"):
        setp("tail", 0.0, "tailless")
        setp("tail_kind", "stub", "tailless")
    elif parts.get("tail"):
        m = parts["tail"]
        if "long" in m:
            mul("tail", 1.7, "long tail", hi=.9)
            if g("tail_kind") == "stub":
                setp("tail_kind", "thin", "long tail")
        elif "short" in m or "small" in m:
            mul("tail", .4, "short tail")
        if "bushy" in m or "fluffy" in m or "thick" in m:
            setp("tail_kind", "bushy", "bushy tail")
        if "crested" in m:
            setp("tail_kind", "tufted", "tufted tail")
        if "ringed" in m:
            setp("tail_rings", (40, 35, 32), "ringed tail")
        if "prehensile" in m:
            setp("tail_curl", 60, "prehensile tail")
    if parts.get("ears"):
        m = parts["ears"]
        if "long" in m:
            setp("ears", "long", "long ears")
        elif "drooping" in m:
            setp("ears", "floppy", "drooping ears")
        elif "round" in m:
            setp("ears", "round", "rounded ears")
        elif "pointed" in m or "erect" in m:
            setp("ears", "pointed", "pointed ears")
        if "big" in m or "broad" in m:
            mul("ear_size", 1.5, "large ears")
        elif "small" in m or "short" in m:
            mul("ear_size", .6, "small ears")
    if parts.get("snout"):
        m = parts["snout"]
        if "long" in m or "elongate" in m or "pointed" in m:
            mul("snout", 1.6, "long snout", hi=.25)
            setp("snout_r", .42, "long snout")
        elif "short" in m or "flat" in m or "broad" in m:
            mul("snout", .5, "short snout")
    if has(parts, "antlers"):
        setp("horns", "palmate" if "palmate" in parts["antlers"] or "broad" in parts["antlers"] else "antlers", "antlers")
    elif has(parts, "horns") or "horned" in form:
        m = parts.get("horns", set())
        kind = "ram" if "spiral" in m else g("horns")
        if kind in (None, "none"):
            kind = "curved" if "curved" in m else "straight"
        setp("horns", kind, "horns")
        if "long" in m or "big" in m:
            mul("horn_len", 1.5, "long horns")
        elif "short" in m or "small" in m:
            mul("horn_len", .6, "short horns")
    elif absent(parts, "horns"):
        setp("horns", "none", "hornless")
    if has(parts, "tusks"):
        setp("tusks", max(.5, g("tusks") or 0), "tusks")
    if has(parts, "trunk") and not has(parts, "trunk", "small"):
        setp("trunk", max(.4, g("trunk") or 0), "trunk / proboscis")
    if has(parts, "hump"):
        setp("hump", max(.6, g("hump") or 0), "hump")
        if _num(parts["hump"], 1) == 2:
            setp("humps", 2, "two humps")
    if has(parts, "mane"):
        setp("mane", g("mane") or "neck", "mane")
    if has(parts, "crest"):
        setp("mane", g("mane") or "crest", "crest")
    if has(parts, "beard"):
        setp("beard", max(.5, g("beard") or 0), "beard")
    if has(parts, "spines") or "spiny" in form:
        setp("spikes", max(1.0, g("spikes") or 0), "spines / quills")
    if "armored" in form or has(parts, "shell"):
        setp("armor", max(1.0, g("armor") or 0), "armour")
    if "fluffy" in form or "hairy" in form and "fluffy" in form:
        setp("fluffy", max(.6, g("fluffy") or 0), "shaggy / woolly")
    if has(parts, "legs", "webbed"):
        setp("feet", "paws", "webbed")


def _prim_rules(parts, form, g, setp, mul, D):
    if parts.get("arms") and "long" in parts["arms"]:
        mul("arm_len", 1.3, "long arms", hi=.6)
    if absent(parts, "tail"):
        setp("tail", 0.0, "tailless")
    elif parts.get("tail"):
        m = parts["tail"]
        if "long" in m or "prehensile" in m:
            setp("tail", max(.6, g("tail") or 0), "long tail")
        elif "short" in m:
            setp("tail", .15, "short tail")
        if "bushy" in m:
            setp("tail_kind", "bushy", "bushy tail")
        if "ringed" in m:
            setp("tail_rings", (40, 35, 32), "ringed tail")
    if has(parts, "mane") or has(parts, "beard"):
        setp("mane", g("mane") or "cape", "mane / ruff")
    if has(parts, "snout", "long"):
        mul("snout", 3.0, "long muzzle", hi=.12)
    if parts.get("ears"):
        if "big" in parts["ears"] or "long" in parts["ears"]:
            mul("ear_size", 1.5, "large ears")
        if "crested" in parts["ears"]:
            setp("ears", "tufts", "ear tufts")
    if has(parts, "head", "big"):
        mul("head", 1.25, "large head")


def _bird_rules(parts, form, g, setp, mul, D):
    if has(parts, "neck", "long"):
        setp("neck", max(.3, g("neck") or 0), "long neck")
        setp("neck_s", .5, "long neck")
    if has(parts, "legs", "long"):
        mul("leg", 2.2, "long legs", hi=.6)
    elif has(parts, "legs", "short"):
        mul("leg", .6, "short legs")
    if has(parts, "legs", "webbed"):
        setp("feet", "webbed", "webbed feet")
    if parts.get("bill"):
        m = parts["bill"]
        if "hooked" in m or "curved" in m and "long" not in m:
            setp("beak_shape", "hook", "hooked bill")
        elif "flat" in m or "broad" in m:
            setp("beak_shape", "flat", "flat bill")
        elif "big" in m or "thick" in m:
            setp("beak_shape", "big", "heavy bill")
        if "long" in m:
            mul("beak", 1.9, "long bill", hi=.45)
            setp("beak_w", .045, "long bill")
            if "curved" in m:
                setp("droop", .5, "decurved bill")
        elif "short" in m or "small" in m:
            mul("beak", .6, "short bill")
        if "thick" in m or "big" in m:
            mul("beak_w", 1.4, "stout bill")
    if has(parts, "crest") or "crested" in form:
        setp("crest", max(.2, g("crest") or 0), "crest")
    if absent(parts, "wings"):
        setp("can_fly", 0, "flightless")
    if parts.get("tail"):
        m = parts["tail"]
        if "forked" in m:
            setp("tail_kind", "fork", "forked tail")
        elif "fan" in m or "round" in m and "long" not in m:
            setp("tail_kind", "fan", "fan / rounded tail")
        if "long" in m:
            mul("tail", 1.9, "long tail", hi=.7)
            if "crested" in m or "drooping" in m:
                setp("tail_kind", "streamers", "plumes")
        elif "short" in m:
            mul("tail", .5, "short tail")
    if "round" in form or "thick" in form:
        b = g("body")
        if isinstance(b, (tuple, list)):
            setp("body", (b[0], b[1] * 1.12, b[2] * 1.12), "plump")
    if "slender" in form or "elongate" in form:
        b = g("body")
        if isinstance(b, (tuple, list)):
            setp("body", (b[0] * 1.12, b[1] * .88, b[2] * .88), "slender")
    if "fluffy" in form:
        setp("fluffy", .6, "downy")


def _fish_rules(parts, form, g, setp, mul, D):
    if "elongate" in form or "slender" in form or "long" in form and "thin" in form:
        setp("shape", "eel" if "slender" in form and "elongate" in form else g("shape"), "eel-like")
        mul("depth", .7, "elongate", lo=.1)
    if "deep" in form:
        setp("shape", "deep", "compressed / deep-bodied")
    elif "flat" in form:
        setp("shape", "flat", "flattened")
    elif "round" in form:
        setp("shape", "round", "rounded / globular")
    if parts.get("snout"):
        m = parts["snout"]
        if "long" in m or "pointed" in m:
            setp("snout", "beak", "long snout")
        elif "flat" in m or "broad" in m or "short" in m:
            setp("snout", "blunt", "blunt snout")
    if has(parts, "bill"):
        setp("snout", "bill", "bill / beak")
    if has(parts, "whiskers"):
        setp("barbels", 1, "barbels")
    if has(parts, "spines") or "spiny" in form:
        setp("spikes", max(.5, g("spikes") or 0), "spines")
    if parts.get("dorsal") or parts.get("fins"):
        m = parts.get("dorsal", set()) | parts.get("fins", set())
        if "long" in m:
            setp("dorsal", "long", "long dorsal fin")
        elif "big" in m:
            setp("dorsal", "tall", "large fin")
    if parts.get("tail"):
        m = parts["tail"]
        if "forked" in m:
            setp("tail", "fork", "forked tail")
        elif "round" in m:
            setp("tail", "round", "rounded tail")
        elif "long" in m or "thin" in m:
            setp("tail", "whip", "whiplike tail")
    if has(parts, "teeth", "big"):
        setp("mouth", 1, "large teeth")
    if has(parts, "tusks"):
        setp("tusk", .5, "tusk")
    if "glow" in form:
        pass


def _lizard_rules(parts, form, g, setp, mul, D):
    if has(parts, "crest") or "crested" in form:
        setp("crest", max(.5, g("crest") or 0), "crest")
    if has(parts, "frill"):
        setp("frill", .6, "frill")
    if has(parts, "dewlap"):
        setp("dewlap", .6, "dewlap")
    if has(parts, "horns") or "horned" in form:
        setp("horns", max(.5, g("horns") or 0), "horns")
    if has(parts, "tail", "long"):
        mul("tail", 1.4, "long tail")
    elif has(parts, "tail", "short"):
        mul("tail", .5, "short tail")
    if has(parts, "tail", "prehensile"):
        setp("tail_curl", .6, "prehensile tail")
    if "spiny" in form or has(parts, "spines"):
        setp("scutes", 1, "spiny")
    if has(parts, "legs", "short"):
        mul("leg", .6, "short legs")
    elif has(parts, "legs", "long"):
        mul("leg", 1.4, "long legs")
    if "slender" in form or "elongate" in form:
        mul("girth", .8, "slender")
    if "thick" in form or "round" in form:
        mul("girth", 1.25, "stout")


def _snake_rules(parts, form, g, setp, mul, D):
    if has(parts, "hood") or has(parts, "head", "hood"):
        setp("hood", .6, "hood")
    if "thick" in form or has(parts, "body", "thick"):
        mul("thick", 1.35, "heavy-bodied")
    if "slender" in form or "thin" in form:
        mul("thick", .7, "slender")


def _arth_rules(parts, form, g, setp, mul, D):
    if has(parts, "wings") or "winged" in form:
        if g("wings") in (None, "none"):
            setp("wings", "clear", "winged")
        m = parts.get("wings", set())
        if "long" in m or "big" in m:
            mul("wing_size", 1.3, "large wings")
    elif absent(parts, "wings"):
        setp("wings", "none", "wingless")
    if parts.get("antennae"):
        m = parts["antennae"]
        if "long" in m:
            setp("antennae", "long", "long antennae")
            mul("ant_len", 1.8, "long antennae", hi=.6)
        elif "short" in m:
            mul("ant_len", .5, "short antennae")
        if "crested" in m or "branched" in m:
            setp("antennae", "feather", "feathery antennae")
    if has(parts, "horns") or "horned" in form:
        setp("horn", max(.3, g("horn") or 0), "horn")
    if has(parts, "claws"):
        mul("claws", 1.5, "pincers", hi=2.5)
    if has(parts, "stinger"):
        setp("stinger", 1, "sting")
    if has(parts, "trunk") or has(parts, "snout", "long"):
        setp("proboscis", max(.3, g("proboscis") or 0), "snout / proboscis")
    if has(parts, "legs", "long"):
        mul("leg", 1.6, "long legs", hi=.6)
    if "hairy" in form or "fluffy" in form:
        setp("fuzzy", 1, "hairy")
    if "glow" in form:
        setp("glow", .7, "luminous")


def _turtle_rules(parts, form, g, setp, mul, D):
    if has(parts, "flippers"):
        setp("flippers", 1, "flippers")
    if "domed" in form or has(parts, "shell", "domed"):
        mul("dome", 1.3, "domed shell", hi=1.0)
    if "flat" in form or has(parts, "shell", "flat"):
        mul("dome", .55, "flat shell")
    if has(parts, "neck", "long"):
        mul("neck", 2.0, "long neck")
    if "spiny" in form or has(parts, "spines"):
        setp("spikes", 1, "spiny")


def _frog_rules(parts, form, g, setp, mul, D):
    if "warty" in form:
        setp("warts", 1, "warty")


def _worm_rules(parts, form, g, setp, mul, D):
    if has(parts, "legs"):
        setp("legs", 1, "legs")
    if "hairy" in form or has(parts, "spines"):
        setp("hairs", 1, "bristles")


def _dino_rules(parts, form, g, setp, mul, D):
    if has(parts, "neck", "long"):
        mul("neck", 1.6, "long neck")
    if has(parts, "horns") or "horned" in form:
        setp("horns", max(1.2, g("horns") or 0), "horns")
    if has(parts, "tail", "long"):
        mul("tail", 1.4, "long tail")
    if has(parts, "body") and "feathers" in parts.get("body", ()):
        setp("feathers", 1, "feathered")


def _tree_rules(parts, form, g, setp, mul, D):
    if "conical" in form or "columnar" in form and g("shape") not in ("conifer", "spire"):
        setp("shape", "conifer" if "conical" in form else "oval", "conical / columnar")
        if "columnar" in form:
            mul("crown_w", .65, "columnar")
    elif "spreading" in form or has(parts, "branches", "spreading"):
        setp("shape", "umbrella" if g("shape") != "conifer" else "conifer", "spreading crown")
        mul("crown_w", 1.2, "spreading crown")
    elif "drooping" in form or has(parts, "branches", "drooping"):
        setp("shape", "weeping", "weeping / drooping branches")
    elif "round" in form and g("shape") not in ("conifer", "palm"):
        setp("shape", "round", "rounded crown")
    if parts.get("leaves") and ("needles" in parts["leaves"] or "thin" in parts["leaves"]) and g("shape") == "round":
        setp("shape", "conifer", "needles")
    if has(parts, "bark") or has(parts, "stem"):
        pass
    if "slender" in form or "thin" in form:
        mul("trunk_r", .75, "slender trunk")
    if "thick" in form:
        mul("trunk_r", 1.4, "stout trunk")
    if has(parts, "fruit") and not g("fruit"):
        setp("fruit", (200, 60, 40), "bears fruit")
    elif has(parts, "nuts") and not g("fruit"):
        setp("fruit", (125, 85, 45), "bears nuts / pods / cones")
    if has(parts, "flowers") and not g("flowers") and not g("fruit") and not has(parts, "flowers", "small"):
        m = parts["flowers"]
        if "big" in m or "showy" in m:
            setp("flowers", (250, 245, 240), "showy flowers")


def _shrub_rules(parts, form, g, setp, mul, D):
    if "spiny" in form or has(parts, "spines"):
        setp("thorny", 1, "spiny / thorny")
    if "drooping" in form:
        setp("shape", "spray", "arching branches")
    if "erect" in form or "columnar" in form:
        setp("shape", "spray", "erect stems")
    if "round" in form:
        setp("shape", "mound", "rounded")
    if has(parts, "fruit") and not g("berries"):
        setp("berries", (190, 40, 50), "bears berries")
    if has(parts, "flowers") and not g("berries"):
        m = parts["flowers"]
        if "big" in m:
            setp("berries", (250, 245, 245), "showy flowers")
            setp("berry_r", .05, "showy flowers")


def _flower_rules(parts, form, g, setp, mul, D):
    m = parts.get("flowers", set())
    allf = m | form
    if "ray" in allf:
        setp("bloom", "ray", "daisy-like flowers")
    elif "tubular" in allf:
        setp("bloom", "trumpet", "tubular / trumpet flowers")
    elif "bell" in allf:
        setp("bloom", "bell", "bell-shaped flowers")
    elif "star" in allf:
        setp("bloom", "star", "star-shaped flowers")
    elif "round" in m:
        setp("bloom", "ball", "globular flower heads")
    if "spike" in allf or has(parts, "fspike") or has(parts, "flowers", "elongate") or "long" in m and "thin" not in m and g("bloom") == "ray":
        setp("bloom", "spike", "flower spikes")
    if "big" in m or "showy" in m:
        mul("size", 1.3, "large flowers", hi=1.8)
    elif "small" in m:
        mul("size", .75, "small flowers")
    if "drooping" in allf:
        setp("face", .2, "nodding flowers")
    if has(parts, "stem", "long") or "tall" in form or "erect" in form:
        pass
    if _num(m, 0) > 1 and "petals" not in m:
        setp("stems", min(5, _num(m, 1)), "several flowers")


def _cactus_rules(parts, form, g, setp, mul, D):
    if "round" in form or "globular" in form:
        setp("form", "ball", "globular")
    elif "columnar" in form or "cylindrical" in form:
        setp("form", "column", "columnar")
    if has(parts, "flowers") and not g("flower"):
        setp("flower", (235, 80, 130), "flowers")


def _mushroom_rules(parts, form, g, setp, mul, D):
    if "conical" in form or "bell" in form:
        setp("cap", "cone" if "conical" in form else "bell", "cap shape")
    elif "flat" in form:
        setp("cap", "flat", "flat cap")
    elif "tubular" in form:
        setp("cap", "funnel", "funnel cap")
    if has(parts, "stem", "long") or has(parts, "stem", "thin"):
        mul("stem_h", 1.4, "long stalk")


def _building_rules(parts, form, g, setp, mul, D):
    if has(parts, "tower"):
        setp("towers", g("towers") or ("corners" if _num(parts["tower"], 1) > 1 else "end"), "towers")
        if "pointed" in parts["tower"] or "conical" in parts["tower"]:
            setp("tower_roof", "spire", "spire")
    if has(parts, "dome") or "domed" in form:
        setp("roof", "dome", "dome")
    if has(parts, "columns"):
        setp("columns", max(4, _num(parts["columns"], 6)), "columns")
    if has(parts, "chimney"):
        setp("chimney", 1, "chimney")
    if parts.get("roof"):
        m = parts["roof"]
        if "flat" in m:
            setp("roof", "flat", "flat roof")
        elif "pointed" in m or "conical" in m:
            setp("roof", "pyramid", "pointed roof")
        if any(x.startswith("mat=thatch") for x in m):
            setp("roof", "thatch", "thatched roof")
    if has(parts, "sails"):
        setp("sails", 1.0, "sails")
    if absent(parts, "windows"):
        setp("win_cols", 0, "windowless")
    if "tall" in form or "long" in form and "boxy" not in form:
        mul("storeys", 2.0, "tall")
    if "round" in form or "cylindrical" in form:
        setp("shape", "round", "round")


def _vessel_rules(parts, form, g, setp, mul, D):
    if has(parts, "handle"):
        n = _num(parts["handle"], 2 if "n=2" in parts["handle"] else 1)
        setp("handles", max(n, g("handles") or 0), "handle(s)")
        if "long" in parts["handle"]:
            setp("handle", "long", "long handle")
    elif absent(parts, "handle"):
        setp("handles", 0, "no handle")
    if has(parts, "spout"):
        setp("spout", g("spout") or ("tea" if "long" in parts["spout"] or "curved" in parts["spout"] else "lip"), "spout")
    if has(parts, "lid"):
        setp("lid", g("lid") or ("cork" if "stopper" in parts["lid"] else "dome"), "lid / cover")
        setp("knob", 1, "lid knob")
    elif absent(parts, "lid"):
        setp("lid", None, "open")
    if has(parts, "legs"):
        setp("legs", max(3, _num(parts["legs"], 3)), "legs / feet")
    if "tall" in form or "slender" in form or "cylindrical" in form or "elongate" in form or has(parts, "neck", "long"):
        mul("sx", .78, "tall / slender")
    if "flat" in form or "squat" in form or "broad" in form or "round" in form and "tall" not in form:
        mul("sx", 1.25, "wide / round")


def _vehicle_rules(parts, form, g, setp, mul, D):
    if has(parts, "tracks"):
        setp("tracks", 1, "tracks")
    if has(parts, "tower") or has(parts, "dome") and "turret" in D:
        setp("turret", 1, "turret")
    if has(parts, "barrel"):
        setp("gun", max(.5, g("gun") or 0), "gun")
    if has(parts, "chimney"):
        setp("boiler", 1, "smokestack")
    if "boxy" in form:
        setp("roof", max(.95, g("roof") or 0), "boxy")
    if "long" in form or "elongate" in form:
        mul("length", 1.25, "long")
    if has(parts, "wheels", "big"):
        mul("wheel_r", 1.3, "large wheels")
    if has(parts, "wheels"):
        n = _num(parts["wheels"], 0)
        if n == 2 and "axle_x" in D:
            pass


def _boat_rules(parts, form, g, setp, mul, D):
    if has(parts, "sails") or has(parts, "masts"):
        n = _num(parts.get("masts", set()) | parts.get("sails", set()), 1)
        setp("masts", max(g("masts") or 0, min(n, 4)), "sails / masts")
        if not g("sail"):
            setp("sail", "square" if "boxy" in parts.get("sails", ()) else "tri", "sails")
    if has(parts, "oars"):
        setp("oars", 1, "oars")
        setp("open", 1, "rowed boat")
    if has(parts, "chimney"):
        setp("funnels", max(1, _num(parts["chimney"], 1)), "funnel")
    if "flat" in form or "flat_bottom" in form:
        setp("flat", 1, "flat-bottomed")
    if "long" in form or "elongate" in form:
        mul("length", 1.2, "long")
    if "thin" in form:
        mul("beam", .8, "narrow")
    if has(parts, "cabin"):
        setp("wheelhouse", g("wheelhouse") or (.3, .3), "cabin")
    if has(parts, "deck"):
        n = _num(parts["deck"], 1)
        if n > 1:
            setp("decks", tuple([.3] * min(n - 1, 3)), "decks")


def _aircraft_rules(parts, form, g, setp, mul, D):
    if has(parts, "propeller"):
        setp("prop", 1, "propeller")
    if has(parts, "engine"):
        setp("engines", min(4, _num(parts["engine"], g("engines") or 2)), "engines")
    if has(parts, "wings") and _num(parts["wings"], 1) == 2:
        setp("biplane", 1, "two pairs of wings")


def _furniture_rules(parts, form, g, setp, mul, D):
    if has(parts, "cushion") or "fluffy" in form:
        setp("upholstered", 1, "upholstered / padded")
    if has(parts, "armrests") or has(parts, "arms"):
        setp("arms", 1, "arms")
    elif absent(parts, "armrests"):
        setp("arms", 0, "armless")
    if absent(parts, "backrest"):
        setp("back_h", 0.0, "backless")
    elif has(parts, "backrest", "long") or has(parts, "backrest", "tall"):
        mul("back_h", 1.6, "high back")
    if has(parts, "drawers"):
        setp("drawers", max(1, _num(parts["drawers"], 2)), "drawers")
    if has(parts, "shelves"):
        setp("shelves", max(2, _num(parts["shelves"], 3)), "shelves")
    if has(parts, "door"):
        setp("doors", max(1, _num(parts["door"], 2)), "doors")
    if "round" in form:
        setp("round_top", 1, "round")
    if has(parts, "legs"):
        n = _num(parts["legs"], 0)
        if n == 3:
            setp("legs", "three", "three legs") if False else None
        if "long" in parts["legs"] or "tall" in form:
            mul("seat_h", 1.4, "tall legs")
        elif "short" in parts["legs"] or "squat" in form:
            mul("seat_h", .6, "low")
            mul("top_h", .6, "low")


def _tool_rules(parts, form, g, setp, mul, D):
    if has(parts, "handle", "long"):
        mul("grip", 1.6, "long handle", hi=.8)
    elif has(parts, "handle", "short"):
        mul("grip", .6, "short handle")
    if parts.get("blade"):
        m = parts["blade"]
        if "curved" in m or "hooked" in m:
            setp("curve", max(.3, g("curve") or 0), "curved blade")
        if "long" in m:
            mul("tip", 1.4, "long blade")
        if "broad" in m or "big" in m:
            mul("bw", 1.5, "broad blade")
        if "thin" in m:
            mul("bw", .6, "narrow blade")
    if "curved" in form or "hooked" in form:
        setp("curve", max(.25, g("curve") or 0), "curved")
    if "pointed" in form or has(parts, "point", "pointed"):
        setp("point", max(.3, g("point") or 0), "pointed")
    if has(parts, "teeth"):
        setp("teeth", max(16, g("teeth") or 0), "teeth")


def _instrument_rules(parts, form, g, setp, mul, D):
    if has(parts, "strings"):
        n = _num(parts["strings"], 0)
        if n:
            setp("strings", n, "%d strings" % n)
    if has(parts, "neck", "long"):
        mul("body_len", .85, "long neck")


def _firearm_rules(parts, form, g, setp, mul, D):
    if has(parts, "barrel"):
        n = _num(parts["barrel"], 1)
        if n > 1:
            setp("bores", min(n, 3), "%d barrels" % n)
        if "long" in parts["barrel"]:
            mul("length", 1.3, "long barrel")
        elif "short" in parts["barrel"]:
            mul("length", .6, "short barrel")


def _device_rules(parts, form, g, setp, mul, D):
    if has(parts, "dial"):
        setp("dial", max(.25, g("dial") or 0), "dial")
    if has(parts, "knobs"):
        setp("knobs", max(2, _num(parts["knobs"], 3)), "knobs / buttons")
    if has(parts, "wheels"):
        setp("wheels", 1, "wheels")
    if has(parts, "legs"):
        setp("legs", 1, "legs")
    if "round" in form or "cylindrical" in form:
        setp("shape", "cyl", "round")


def _lathe_rules(parts, form, g, setp, mul, D):
    if has(parts, "handle"):
        setp("handle", 1, "handle")
    if has(parts, "spout"):
        setp("spout", 1, "spout")
    if has(parts, "lid"):
        setp("knob", 1, "lid")


PART_RULES = dict(quadruped=_quad_rules, primate=_prim_rules, bird=_bird_rules, fish=_fish_rules, lizard=_lizard_rules,
                  snake=_snake_rules, arthropod=_arth_rules, turtle=_turtle_rules, frog=_frog_rules, worm=_worm_rules,
                  dinosaur=_dino_rules, tree=_tree_rules, shrub=_shrub_rules, flower=_flower_rules, cactus=_cactus_rules,
                  mushroom=_mushroom_rules, building=_building_rules, vessel=_vessel_rules, vehicle=_vehicle_rules,
                  boat=_boat_rules, aircraft=_aircraft_rules, furniture=_furniture_rules, tool=_tool_rules,
                  instrument=_instrument_rules, firearm=_firearm_rules, device=_device_rules, lathe=_lathe_rules)


# ------------------------------------------------------------------ referents ("similar to X", "smaller than X")
_REF_CACHE = {}


def _ref_merged(word):
    """(family, merged params) for a referent word, from its taxa alone (no gloss: no recursion), or None."""
    if word in _REF_CACHE:
        return _REF_CACHE[word]
    _REF_CACHE[word] = None
    try:
        from nltk.corpus import wordnet as wn
        from pydraw3d.families import TAXA, FAMILIES
        from . import open_vocab as ov
        lemma = wn.morphy(word.replace(" ", "_"), wn.NOUN)
        if not lemma:
            return None
        ch = ov._pinned(wn, lemma, TAXA) or ov._choose(wn, lemma, TAXA)
        if ch is None:
            return None
        s, names, hits = ch
        merged = {}
        for n in names:
            if n in TAXA:
                merged.update(TAXA[n])
        if lemma in TAXA:
            merged.update(TAXA[lemma])
        # rule: only a referent the families really know (a taxon on the word or just above it) lends its looks
        if not any(n in TAXA and not TAXA[n].get("root") for n in names[-2:]) and lemma not in TAXA:
            merged["_vague"] = True
        fam = merged.get("family")
        if fam not in FAMILIES:
            return None
        _REF_CACHE[word] = (fam, merged)
    except Exception:
        return None
    return _REF_CACHE[word]


def _ref_height(word):
    r = _ref_merged(word)
    if r and not r[1].get("_vague") and "height" in r[1]:
        return float(r[1]["height"])
    try:
        from pydraw import CONCEPTS
        c = CONCEPTS.get(word) or CONCEPTS.get(word.rstrip("s"))
        if c and c.get("height"):
            return float(c["height"])
    except Exception:
        pass
    return None


def ref_params(fam, F, word):
    """Parameters lent by "similar to X" / "X-shaped" / "X-like" referents drawn by the same family."""
    for ref in F["like"]:
        ref = ref.strip()
        if ref == word or ref in STOPW:
            continue
        for cand in (ref, ref.split(" ")[0], ref.split(" ")[-1]):
            r = _ref_merged(cand)
            if r and r[0] == fam and not r[1].get("_vague"):
                p = {k: v for k, v in r[1].items() if k not in ("height", "setting", "row", "synset", "alias", "implied",
                                                                 "root", "natural_colors", "family", "animal", "flying",
                                                                 "on_top", "shadow", "_vague")}
                p["_ref"] = cand
                return p
            if r and r[0] == fam:
                break
    return None


# ------------------------------------------------------------------ entry point used by open_vocab
STATS = {"words": 0, "changed": 0}


def layer(word, s, names, TAXA, fam, base, defaults):
    """Gloss-derived overrides for `word` (synset s, hypernym path names) drawn by family `fam` on top of the
    ancestors' merged parameters `base`. Returns (overrides, notes, text)."""
    if not ENABLED[0]:
        return {}, [], []
    try:
        texts = texts_for(s, names, TAXA, word)
        F = Feats()
        for src, t in texts:
            if t and src != "example":
                read(t, F, src if src in ("gloss", "anc", "name") else "parts")
        rp = ref_params(fam, F, word)
        out, notes = apply(fam, base, F, defaults, rp)
    except Exception as e:   # the reader must never break resolution
        import sys
        print("pydraw.gloss: failed for %s: %r" % (word, e), file=sys.stderr)
        return {}, [], []
    STATS["words"] += 1
    STATS["changed"] += bool(out)
    return out, notes, texts
