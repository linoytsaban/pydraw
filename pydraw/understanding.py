"""Understanding rules: text -> scene graph (entities with count/colour/size/facing, relations, setting).
Nouns come from the concept registry, so a new concept module is understood without touching this file."""
import re
from .registry import SYNONYMS, CONCEPTS
from .materials import MATERIAL_WORDS

NUMBERS = {"a": 1, "an": 1, "one": 1, "single": 1, "two": 2, "pair": 2, "couple": 2, "three": 3, "four": 4,
           "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "few": 3, "several": 4, "some": 3,
           "many": 6, "both": 2}

COLORS = {"red": (200, 45, 45), "blue": (55, 95, 205), "green": (60, 150, 60), "yellow": (238, 200, 50),
          "orange": (238, 130, 40), "purple": (135, 65, 175), "violet": (135, 65, 175), "pink": (238, 140, 175),
          "black": (40, 38, 40), "white": (236, 234, 230), "brown": (140, 88, 48), "gray": (130, 130, 136),
          "grey": (130, 130, 136), "golden": (215, 165, 80), "gold": (215, 165, 80), "silver": (185, 190, 198),
          "tan": (200, 160, 110), "cream": (240, 225, 200), "teal": (40, 150, 150), "turquoise": (60, 190, 190),
          "beige": (220, 200, 165), "navy": (35, 50, 110), "maroon": (120, 30, 40), "cyan": (60, 200, 220),
          "magenta": (200, 50, 160), "lime": (150, 210, 60), "crimson": (180, 25, 50), "scarlet": (220, 40, 30)}
COLOR_SHADES = {"light": 1.25, "pale": 1.3, "dark": .65, "bright": 1.1, "deep": .75}

SIZES = {"tiny": .6, "small": .8, "little": .8, "baby": .7, "big": 1.25, "large": 1.25, "huge": 1.5,
         "giant": 1.6, "tall": 1.3, "enormous": 1.6, "massive": 1.5, "short": .85, "mini": .65}

RELATIONS = [
    (("to", "the", "left", "of"), "left_of"), (("on", "the", "left", "of"), "left_of"), (("left", "of"), "left_of"),
    (("to", "the", "right", "of"), "right_of"), (("on", "the", "right", "of"), "right_of"), (("right", "of"), "right_of"),
    (("in", "front", "of"), "in_front_of"), (("on", "top", "of"), "on"), (("next", "to"), "next_to"),
    (("beside",), "next_to"), (("near",), "next_to"), (("by",), "next_to"), (("with",), "next_to"), (("alongside",), "next_to"),
    (("under",), "under"), (("underneath",), "under"), (("below",), "below"), (("beneath",), "under"),
    (("behind",), "behind"), (("on",), "on"), (("atop",), "on"), (("upon",), "on"), (("onto",), "on"),
    (("above",), "above"), (("over",), "above"), (("inside",), "in"), (("in",), "in"), (("at",), "at"),
    (("holding",), "holding"), (("riding",), "riding"), (("carrying",), "holding"), (("wearing",), "wearing"), (("in", "a"), "in_a"),
    (("with", "a"), "next_to"), (("curled", "around"), "around"), (("wrapped", "around"), "around"), (("around",), "around"),
    (("coiled", "around"), "around"), (("leaning", "against"), "next_to"), (("leaning", "on"), "next_to"), (("against",), "next_to"),
    (("catching",), "toward"), (("grabbing",), "toward"), (("hunting",), "toward"), (("chasing",), "toward"), (("playing",), "uses"), (("reading",), "uses"),
    (("drinking",), "uses"), (("using",), "uses"), (("throwing",), "toward"), (("kicking",), "toward"),
    (("flying", "a"), "holding"), (("flying", "an"), "holding"), (("flying", "kites"), "holding"), (("looking", "at"), "toward"), (("watching",), "toward"),
    (("following",), "toward"), (("running", "toward"), "toward"), (("running", "towards"), "toward"),
    (("walking", "toward"), "toward"), (("walking", "towards"), "toward"), (("playing", "with"), "toward"),
    (("staring", "at"), "toward"), (("barking", "at"), "toward"), (("eating",), "toward"), (("hugging",), "toward"),
    (("feeding",), "toward"), (("petting",), "toward"), (("talking", "to"), "toward"), (("sniffing",), "toward"),
    (("sitting", "on"), "on"), (("standing", "on"), "on"), (("lying", "on"), "on"), (("sleeping", "on"), "on"),
    (("perched", "on"), "on"), (("sitting", "in"), "on"), (("sitting", "under"), "under"), (("standing", "under"), "under"),
    (("lying", "under"), "under"), (("hiding", "behind"), "behind"), (("standing", "next", "to"), "next_to"),
    (("sitting", "next", "to"), "next_to"), (("flying", "over"), "above"), (("flying", "above"), "above"),
    (("hanging", "above"), "above"), (("jumping", "over"), "above"),
]

# rule: third-person verbs after a subject are relations, even when they look like plural nouns ("watches")
VERB_RELATIONS = [(("watches",), "toward"), (("chases",), "toward"), (("eats",), "toward"), (("holds",), "holding"),
                  (("rides",), "riding"), (("carries",), "holding"), (("looks", "at"), "toward"), (("sits", "on"), "on"),
                  (("stands", "on"), "on"), (("sleeps", "on"), "on"), (("plays", "with"), "toward"), (("hugs",), "toward"),
                  (("feeds",), "toward"), (("follows",), "toward"), (("plays",), "uses"), (("reads",), "uses"),
                  (("uses",), "uses"), (("throws",), "toward"), (("flies", "a"), "holding"), (("jumps", "over"), "above"), (("flies", "over"), "above"),
                  (("sits", "under"), "under"), (("stands", "under"), "under"), (("sits", "next", "to"), "next_to"),
                  (("stands", "next", "to"), "next_to"), (("hides", "behind"), "behind"), (("faces",), "toward"), (("catches",), "toward"), (("leans", "against"), "next_to"),
                  (("drinks",), "toward"), (("kicks",), "toward"), (("catches",), "toward"), (("pulls",), "toward"),
                  (("pushes",), "toward"), (("wears",), "wearing"), (("sits", "in"), "on"), (("lies", "on"), "on")]
# rule: action verbs between two entities (wave 9). Giving / pouring / sipping = holding the thing; fighting / attacking /
# banging on = facing the target; driving = sitting in the vehicle; "full of" / "filled with" = the second thing is inside the first
for _ph, _r in (("gives",), "holding"), (("hands",), "holding"), (("passes",), "holding"), (("offers",), "holding"), (("serves",), "holding"), \
        (("pours",), "holding"), (("sips",), "holding"), (("lifts",), "holding"), (("fights",), "toward"), (("attacks",), "toward"), \
        (("kisses",), "toward"), (("bites",), "toward"), (("licks",), "toward"), (("punches",), "toward"), (("climbs",), "on"), \
        (("bangs", "on"), "toward"), (("knocks", "on"), "toward"), (("points", "at"), "toward"), (("waves", "at"), "toward"), \
        (("drives", "a"), "driving"), (("drives", "an"), "driving"), (("drives", "the"), "driving"), (("enters",), "toward"):
    VERB_RELATIONS.append((_ph, _r))
for _ph, _r in (("giving",), "holding"), (("handing",), "holding"), (("passing",), "holding"), (("offering",), "holding"), \
        (("serving",), "holding"), (("pouring",), "holding"), (("sipping",), "holding"), (("lifting",), "holding"), \
        (("fighting",), "toward"), (("battling",), "toward"), (("attacking",), "toward"), (("punching",), "toward"), \
        (("boxing",), "toward"), (("wrestling",), "toward"), (("fencing",), "toward"), (("kissing",), "toward"), (("biting",), "toward"), \
        (("licking",), "toward"), (("touching",), "toward"), (("patting",), "toward"), (("comforting",), "toward"), \
        (("pushing",), "toward"), (("pulling",), "toward"), (("entering",), "toward"), (("approaching",), "toward"), \
        (("to", "catch"), "toward"), (("to", "enter"), "toward"), (("to", "hug"), "toward"), (("to", "eat"), "toward"), \
        (("to", "kiss"), "toward"), (("to", "grab"), "toward"), (("to", "reach"), "toward"), (("to", "feed"), "toward"), \
        (("to", "chase"), "toward"), (("to", "pet"), "toward"), (("to", "greet"), "toward"), \
        (("looking", "into"), "toward"), (("peering", "into"), "toward"), (("gazing", "at"), "toward"), (("singing", "into"), "holding"), (("speaking", "into"), "holding"), (("talking", "into"), "holding"), (("sings", "into"), "holding"), \
        (("banging", "on"), "toward"), (("knocking", "on"), "toward"), (("pounding", "on"), "toward"), (("pointing", "at"), "toward"), \
        (("waving", "at"), "toward"), (("blowing", "into"), "uses"), (("climbing",), "on"), (("climbing", "up"), "on"), \
        (("driving", "a"), "driving"), (("driving", "an"), "driving"), (("driving", "the"), "driving"), (("driving", "his"), "driving"), \
        (("driving", "her"), "driving"), (("driving", "their"), "driving"), \
        (("full", "of"), "contains"), (("filled", "with"), "contains"), (("packed", "with"), "contains"), (("stuffed", "with"), "contains"), \
        (("loaded", "with"), "contains"), (("piled", "with"), "contains"), (("overflowing", "with"), "contains"), \
        (("covered", "in"), "contains"), (("covered", "with"), "contains"), \
        (("landing", "on"), "on"), (("lands", "on"), "on"), (("crashing", "into"), "toward"), (("crashes", "into"), "toward"), \
        (("dressed", "in"), "wearing"), (("dressed", "as"), "wearing"), (("dressed", "up", "as"), "wearing"), (("dressed", "like"), "wearing"), \
        (("clad", "in"), "wearing"), (("costumed", "as"), "wearing"), (("disguised", "as"), "wearing"):
    RELATIONS.append((_ph, _r))
VERB_RELATIONS.sort(key=lambda r: -len(r[0]))
RELATIONS.sort(key=lambda r: -len(r[0]))
FIGHT_VERBS = {"fighting", "battling", "boxing", "wrestling", "fencing", "fights", "sparring", "dueling", "duelling"}

# rule: body garments are attributes of their wearer, not objects of their own ("a man in a red jacket" = a red-jacketed man).
# word -> (garment kind, slot). Accessories with their own concept (hat, tie, sunglasses, crown...) stay objects.
GARMENTS = {
    "shirt": ("shirt", "top"), "shirts": ("shirt", "top"), "t shirt": ("shirt", "top"), "tshirt": ("shirt", "top"), "tee": ("shirt", "top"),
    "blouse": ("shirt", "top"), "sweater": ("sweater", "top"), "jumper": ("sweater", "top"), "hoodie": ("sweater", "top"),
    "sweatshirt": ("sweater", "top"), "cardigan": ("sweater", "top"), "turtleneck": ("sweater", "top"), "jersey": ("shirt", "top"),
    "tank top": ("shirt", "top"), "crop top": ("shirt", "top"), "polo": ("shirt", "top"),
    "jacket": ("jacket", "outer"), "jackets": ("jacket", "outer"), "coat": ("coat", "outer"), "coats": ("coat", "outer"),
    "raincoat": ("coat", "outer"), "overcoat": ("coat", "outer"), "trenchcoat": ("coat", "outer"), "lab coat": ("labcoat", "outer"),
    "blazer": ("jacket", "outer"), "parka": ("coat", "outer"), "vest": ("vest", "outer"), "waistcoat": ("vest", "outer"),
    "cape": ("cape", "outer"), "cloak": ("cape", "outer"), "poncho": ("coat", "outer"),
    "dress": ("dress", "full"), "dresses": ("dress", "full"), "gown": ("dress", "full"), "gowns": ("dress", "full"),
    "robe": ("robe", "full"), "robes": ("robe", "full"), "kimono": ("robe", "full"), "toga": ("robe", "full"),
    "suit": ("suit", "full"), "suits": ("suit", "full"), "tuxedo": ("suit", "full"), "tux": ("suit", "full"),
    "costume": ("costume", "full"), "costumes": ("costume", "full"), "uniform": ("uniform", "full"), "uniforms": ("uniform", "full"),
    "outfit": ("outfit", "full"), "outfits": ("outfit", "full"), "clothes": ("outfit", "full"), "clothing": ("outfit", "full"),
    "attire": ("outfit", "full"), "overalls": ("overalls", "full"), "pajamas": ("outfit", "full"), "pyjamas": ("outfit", "full"),
    "jumpsuit": ("outfit", "full"), "onesie": ("outfit", "full"), "armor": ("armor", "full"), "armour": ("armor", "full"),
    "apron": ("apron", "full"), "spacesuit": ("spacesuit", "full"), "space suit": ("spacesuit", "full"), "wetsuit": ("outfit", "full"),
    "swimsuit": ("outfit", "full"), "bathing suit": ("outfit", "full"), "bikini": ("outfit", "full"), "tutu": ("tutu", "full"),
    "jeans": ("jeans", "bottom"), "pants": ("pants", "bottom"), "trousers": ("pants", "bottom"), "shorts": ("shorts", "bottom"),
    "skirt": ("skirt", "bottom"), "skirts": ("skirt", "bottom"), "leggings": ("pants", "bottom"),
}
# rule: adjectives that change what a garment is ("formal clothes" = a suit, "elegant dress" = a gown, "jogging clothes" = sportswear)
GARMENT_ADJ = {"formal": "suit", "business": "suit", "elegant": "gown", "evening": "gown", "ball": "gown", "wedding": "gown",
               "long": "long", "jogging": "sport", "running": "sport", "sports": "sport", "workout": "sport", "gym": "sport",
               "athletic": "sport", "karate": "karate", "judo": "karate", "martial": "karate", "studded": "studded",
               "denim": "denim", "steampunk": "steampunk", "fancy": "suit", "hawaiian": "hawaiian", "floral": "floral",
               "superhero": "superhero", "halloween": "costume", "military": "soldier", "army": "soldier", "police": "police",
               "school": "student", "sailor": "sailor", "lab": "labcoat", "race": "racer", "racing": "racer"}
# rule: a costume / uniform named after a role ("a clown costume", "dressed as a pirate") turns the wearer into that role
COSTUME_ROLES = {"clown": "clown", "pirate": "pirate", "wizard": "wizard", "witch": "witch", "knight": "knight", "ninja": "ninja",
                 "chef": "chef", "doctor": "doctor", "nurse": "nurse", "police": "police", "policeman": "police", "cop": "police",
                 "firefighter": "firefighter", "fireman": "firefighter", "soldier": "soldier", "military": "soldier", "army": "soldier",
                 "cowboy": "cowboy", "king": "king", "queen": "queen", "princess": "princess", "prince": "prince",
                 "superhero": "superman", "superman": "superman", "batman": "batman", "spiderman": "spiderman", "karate": "karate",
                 "astronaut": "astronaut", "sailor": "sailor", "student": "student", "scientist": "scientist", "farmer": "farmer",
                 "santa": "santa", "ballerina": "dancer", "dancer": "dancer", "business": "business", "racer": "racer",
                 "napoleon": "king", "emperor": "king", "vampire": "vampire", "dinosaur": "dinosaur", "bunny": "bunny"}
# colour a role's costume shows when it is drawn on something that has no costume of its own (an animal's shirt)
ROLE_COLOR = {"clown": "yellow", "pirate": "black", "wizard": "blue", "witch": "black", "knight": "silver", "ninja": "black",
              "chef": "white", "doctor": "white", "nurse": "teal", "police": "navy", "firefighter": "yellow", "soldier": "green",
              "cowboy": "brown", "king": "red", "queen": "purple", "princess": "pink", "prince": "blue", "superman": "blue",
              "batman": "black", "spiderman": "red", "karate": "white", "astronaut": "white", "sailor": "white", "santa": "red",
              "dancer": "pink", "business": "black", "racer": "red", "scientist": "white", "farmer": "blue", "student": "navy",
              "vampire": "black", "dinosaur": "green", "bunny": "pink"}
GARMENT_DEFAULT_COLOR = {"suit": "black", "jeans": "blue", "labcoat": "white", "spacesuit": "white", "armor": "silver",
                         "apron": "white", "overalls": "blue"}
# rule: things that can wear clothes / have hair: people, animals and person-like figures
WEARER_CONCEPTS = {"person", "robot", "statue", "teddy bear", "snowman", "alien", "astronaut", "scarecrow", "ghost"}
# rule: accessories that continue a "wearing a ..., a ... and a ..." list
WEARABLE_CONCEPTS = {"hat", "tie", "sunglasses", "crown", "helmet", "scarf", "headphones", "watch", "backpack", "t shirt", "shoe",
                     "boot", "baseball glove", "graduation cap", "handbag"}
# rule: hair words: length / texture adjectives, and colours that only make sense for hair
HAIR_ADJ = {"long": "long", "short": "short", "curly": "curly", "wavy": "curly", "frizzy": "curly", "straight": "long",
            "braided": "long", "flowing": "long", "messy": "short", "spiky": "short", "shaggy": "long", "cropped": "short",
            "buzzed": "short", "shoulder": "long", "length": None, "afro": "curly", "big": "curly", "bushy": "curly", "thick": None,
            "slicked": "short", "back": None, "wild": "curly", "unkempt": "curly", "tousled": "curly", "neat": "short",
            "ponytail": "long", "pigtails": "long", "dreadlocks": "long", "dyed": None, "bright": None, "dark": None, "light": None, "pale": None}
# rule: body parts named with "with" / "has" / "its" are attributes of their owner ("a cat with black ears"), never objects
BODY_PARTS = {"ear": "ears", "ears": "ears", "eye": "eyes", "eyes": "eyes", "eyed": "eyes", "tail": "tail", "tails": "tail",
              "paw": "paws", "paws": "paws", "nose": "nose", "beak": "beak", "mane": "mane", "feet": "feet", "foot": "feet",
              "legs": "legs", "leg": "legs", "arms": "arms", "arm": "arms", "hands": "hands", "hand": "hands", "claws": "claws",
              "whiskers": "whiskers", "fur": "fur", "feathers": "feathers", "teeth": "teeth", "fangs": "teeth", "tongue": "tongue",
              "cheeks": "cheeks", "lips": "lips", "hooves": "hooves", "snout": "nose", "belly": "belly", "horns": "horns",
              "horn": "horns", "wings": "wings", "wing": "wings", "antennae": "antennae", "head": "head", "face": "face",
              "skin": "skin", "skinned": "skin", "neck": "neck", "trunk": "trunk", "shell": "shell", "spots": None,
              # rule: parts of objects work the same way ("a car with yellow rims", "a fan with five brown blades")
              "tire": "tires", "tires": "tires", "tyres": "tires", "rims": "rims", "rim": "rims", "hubcaps": "rims",
              "blades": "blades", "blade": "blades", "spokes": "spokes", "sails": "sails", "sail": "sails",
              "handle": "handle", "handles": "handle", "lid": "lid", "strings": "strings", "keys": "keys", "buttons": "buttons",
              "shutters": "shutters", "chimney": "chimney", "doors": "door", "door": "door", "windows": "windows", "roof": "roof",
              "frame": "frame", "stem": "stem", "petals": "petals", "trim": "trim", "stripe": "stripe", "base": "base"}
PART_ADJ = {"big", "large", "small", "little", "tiny", "long", "short", "pointy", "pointed", "floppy", "sharp", "huge", "giant",
            "glowing", "bright", "fluffy", "furry", "bushy", "curly", "spotted", "striped", "two", "four", "six", "eight", "many",
            "fat", "thin", "round", "spread", "open", "outstretched", "colorful", "shiny", "fair", "dark", "light", "pale",
            "tan", "tanned", "deep", "rosy", "bare"}
OBJECT_PARTS = {"tire", "tires", "tyres", "rims", "rim", "hubcaps", "blades", "blade", "spokes", "sails", "sail", "handle",
                "handles", "lid", "strings", "keys", "buttons", "shutters", "chimney", "doors", "door", "windows", "roof", "frame",
                "stem", "petals", "trim", "stripe", "base"}
DOOR_OWNERS = {"wardrobe", "cabinet", "cupboard", "closet", "fridge", "refrigerator", "oven", "microwave", "dollhouse", "stove",
               "dishwasher", "washing machine", "bookcase", "dresser", "locker", "safe", "cage"}   # indoor things with their own doors
SKIN_WORDS = {"dark": "dark", "black": "dark", "brown": "brown", "deep": "dark", "tan": "brown", "tanned": "brown", "olive": "brown",
              "fair": "light", "light": "light", "pale": "light", "white": "light", "rosy": "light"}
# rule: "in the shape of X" / "shaped like X": shapeless stuff takes X's form; a solid object keeps its kind and gets X's look
SHAPE_PHRASES = [("in", "the", "shape", "of"), ("in", "the", "form", "of"), ("in", "shape", "of"), ("shaped", "like"),
                 ("shaped", "as"), ("molded", "into"), ("sculpted", "into"), ("carved", "into"),
                 ("looks", "like"), ("look", "like"), ("looking", "like"), ("resembling",), ("resembles",), ("that", "looks", "like"),
                 ("that", "look", "like")]
SHAPE_WORDS = {"pentagon", "hexagon", "octagon", "circle", "square", "triangle", "heart", "star", "diamond", "rectangle",
               "oval", "crescent", "spiral", "cube", "sphere", "pyramid", "ring", "cone", "cylinder", "letter", "number"}
AMORPHOUS = {"cloud": "cloudstuff", "smoke": "cloudstuff", "steam": "cloudstuff", "fog": "cloudstuff", "cake": None,
             "cookie": None, "bread": None, "pancake": None, "waffle": None, "cheese": None, "chocolate": "chocolate",
             "candy": None, "ice cream": None, "balloon": None, "hot air balloon": None, "bush": "leafy", "potted plant": "leafy",
             "hedge": "leafy", "pool": "water", "lake": "water", "fire": "fire", "rock": None, "pillow": None, "bed": None,
             "pizza": None, "sandwich": None, "egg": None, "sushi": None, "toast": None, "pie": None, "cupcake": None,
             "smiley": "keep", "noodles": None, "meal": None, "salad": None}   # (emoji / soup that "looks like" X = X)
STUFF_COLOR = {"rope": "tan", "straw": "tan", "hay": "tan", "yarn": "red", "string": "cream", "wire": "silver", "twigs": "brown",
               "sticks": "brown", "branches": "brown", "bamboo": "lime", "moss": "green", "grass": "green", "vines": "green",
               "spaghetti": "cream", "noodles": "cream", "pasta": "cream", "bubbles": "cyan", "jello": "red", "jelly": "red",
               "cotton": "white", "felt": "red", "denim": "blue", "corn": "yellow", "lava": "orange"}
JELLY_WORDS = {"jello", "jelly", "gelatin", "jellos"}
# rule: activity verbs that imply a prop in the hands ("a robot cooking" holds a pan, "a man giving a lecture" stands at a podium)
IMPLIED_PROPS = {"cooking": ("frying pan", "holding"), "cooks": ("frying pan", "holding"), "frying": ("frying pan", "holding"),
                 "singing": ("microphone", "holding"), "sings": ("microphone", "holding"), "writing": ("pen", "holding"),
                 "typing": ("laptop", "uses"), "teaching": ("chalkboard", "next_to"), "lecturing": ("podium", "next_to"),
                 "sweeping": ("broom", "holding"), "texting": ("cell phone", "holding"), "photographing": ("camera", "holding"),
                 "reading": ("book", "holding"), "reads": ("book", "holding"), "drinking": ("cup", "holding"),
                 "painting": ("paintbrush", "holding"), "baking": ("cake", "next_to")}
LECTURE_WORDS = {"lecture", "speech", "talk", "presentation", "sermon", "lesson", "toast"}

SETTINGS = {
    "night": ("time", "night"), "nighttime": ("time", "night"), "midnight": ("time", "night"), "moon": ("time", "night"),
    "moonlight": ("time", "night"), "moonlit": ("time", "night"), "starry": ("time", "night"), "stars": ("time", "night"),
    "sunset": ("time", "sunset"), "dusk": ("time", "sunset"), "sunrise": ("time", "sunset"), "dawn": ("time", "sunset"),
    "evening": ("time", "sunset"), "twilight": ("time", "sunset"),
    "day": ("time", "day"), "daytime": ("time", "day"), "sunny": ("time", "day"), "sun": ("time", "day"), "noon": ("time", "day"),
    "beach": ("place", "beach"), "sea": ("place", "beach"), "ocean": ("place", "beach"), "seaside": ("place", "beach"),
    "shore": ("place", "beach"), "sand": ("place", "beach"),
    "snow": ("place", "snow"), "snowy": ("place", "snow"), "winter": ("place", "snow"),
    "field": ("place", "field"), "meadow": ("place", "field"), "park": ("place", "park"), "grass": ("place", "field"),
    "garden": ("place", "field"), "yard": ("place", "field"), "farm": ("place", "farm"), "countryside": ("place", "field"),
    "outdoors": ("place", "field"), "outside": ("place", "field"),
    "kitchen": ("place", "kitchen"), "desk": ("place", "table"), "counter": ("place", "table"), "tabletop": ("place", "table"),
    "room": ("place", "room"), "bedroom": ("place", "bedroom"), "indoors": ("place", "room"), "inside": ("place", "room"),
    "office": ("place", "office"), "bathroom": ("place", "bathroom"), "house": None,
    "street": ("place", "street"), "road": ("place", "street"), "city": ("place", "street"), "town": ("place", "street"),
    "highway": ("place", "street"), "downtown": ("place", "street"), "sidewalk": ("place", "street"),
    "sky": ("place", "sky"), "clouds": ("place", "sky"),
    "lake": ("place", "water"), "river": ("place", "water"), "pond": ("place", "water"), "harbor": ("place", "water"),
    "water": ("place", "water"), "mountains": ("place", "mountains"), "mountain": ("place", "mountains"), "hills": ("place", "mountains"),
    "forest": ("place", "forest"), "woods": ("place", "forest"), "jungle": ("place", "jungle"),
    "desert": ("place", "desert"), "dunes": ("place", "desert"),
    "space": ("place", "space"), "galaxy": ("place", "space"), "planet": ("place", "space"), "cosmos": ("place", "space"),
    "orbit": ("place", "space"), "underwater": ("place", "underwater"), "reef": ("place", "underwater"),
    "seabed": ("place", "underwater"), "aquarium": ("place", "underwater"),
    "savanna": ("place", "savanna"), "savannah": ("place", "savanna"), "safari": ("place", "savanna"), "africa": ("place", "savanna"),
    "landscape": ("place", "mountains"), "valley": ("place", "mountains"), "cityscape": ("place", "street"),
    "skyline": ("place", "street"), "island": ("place", "beach"), "marina": ("place", "water"), "lakeside": ("place", "water"),
    "lakeshore": ("place", "water"), "seascape": ("place", "beach"), "coast": ("place", "beach"), "canyon": ("place", "desert"),
    "prairie": ("place", "field"), "hillside": ("place", "field"), "orchard": ("place", "field"), "vineyard": ("place", "field"),
    "ceiling": ("place", "room"), "floor": ("place", "room"), "stage": ("place", "room"), "theater": ("place", "room"), "theatre": ("place", "room"), "studio": ("place", "studio"), "backdrop": ("place", "studio"), "living": ("room", "living"), "livingroom": ("room", "living"), "autumn": ("season", "autumn"), "fall": ("season", "autumn"), "spring": ("season", "spring"),
    "stormy": ("weather", "rain"), "storm": ("weather", "rain"), "thunderstorm": ("weather", "rain"),
    "cloudy": ("weather", "fog"), "overcast": ("weather", "fog"), "misty": ("weather", "fog"), "mist": ("weather", "fog"),
    "snowing": ("place", "snow"), "snowfall": ("place", "snow"), "blizzard": ("place", "snow"),
    "morning": ("time", "day"), "afternoon": ("time", "day"), "daylight": ("time", "day"), "golden": None,
    "restaurant": ("place", "restaurant"), "restaurants": ("place", "restaurant"), "diner": ("place", "restaurant"),
    "bistro": ("place", "restaurant"), "cafe": ("place", "cafe"), "caf\u00e9": ("place", "cafe"), "cafeteria": ("place", "cafe"),
    "coffeehouse": ("place", "cafe"), "coffeeshop": ("place", "cafe"), "library": ("place", "library"), "bookstore": ("place", "library"),
    "classroom": ("place", "classroom"), "schoolroom": ("place", "classroom"), "supermarket": ("place", "supermarket"),
    "grocery": ("place", "supermarket"), "store": ("place", "supermarket"), "shop": ("place", "supermarket"),
    "garage": ("place", "garage"), "workshop": ("place", "garage"), "cave": ("place", "cave"), "cavern": ("place", "cave"),
    "rainforest": ("place", "jungle"), "tropics": ("place", "jungle"), "swamp": ("place", "swamp"), "marsh": ("place", "swamp"),
    "bog": ("place", "swamp"), "wetland": ("place", "swamp"), "wetlands": ("place", "swamp"), "bayou": ("place", "swamp"),
    "arctic": ("place", "arctic"), "antarctic": ("place", "arctic"), "antarctica": ("place", "arctic"), "tundra": ("place", "arctic"),
    "glacier": ("place", "arctic"), "iceberg": ("place", "arctic"), "polar": ("place", "arctic"),
    "rooftop": ("place", "rooftop"), "rooftops": ("place", "rooftop"), "alley": ("place", "alley"), "alleyway": ("place", "alley"),
    "farmyard": ("place", "farm"), "barnyard": ("place", "farm"), "ranch": ("place", "farm"),
    "throne": ("place", "throne room"), "stadium": ("place", "stadium"), "arena": ("place", "stadium"),
    "station": ("place", "station"), "platform": ("place", "station"), "railway": ("place", "station"),
    "airport": ("place", "airport"), "runway": ("place", "airport"), "airfield": ("place", "airport"),
    "volcanic": ("place", "volcanic"), "lava": ("place", "volcanic"),
    "rain": ("weather", "rain"), "rainy": ("weather", "rain"), "raining": ("weather", "rain"), "foggy": ("weather", "fog"), "fog": ("weather", "fog"),
}
# wave 11 (worlds): setting nouns that used to be dropped; the coarse place here, the 3D world (pydraw3d/world.py)
# reads the word itself for the fine biome (cliff, cornfield, lagoon, village, harbour...)
for _k, _v in {"cliff": "mountains", "cliffs": "mountains", "clifftop": "mountains", "ledge": "mountains",
               "precipice": "mountains", "summit": "mountains", "mountaintop": "mountains", "gorge": "mountains",
               "fjord": "mountains", "cornfield": "farm", "cornfields": "farm", "wheatfield": "farm", "farmland": "farm",
               "pasture": "field", "grassland": "field", "village": "field", "hamlet": "field", "woodland": "forest",
               "grove": "forest", "lagoon": "beach", "atoll": "beach", "harbour": "water", "dock": "water", "docks": "water",
               "pier": "water", "quay": "water", "wharf": "water", "stream": "water", "creek": "water", "brook": "water",
               "riverbank": "water", "mesa": "desert", "badlands": "desert", "icefield": "arctic", "seafloor": "underwater",
               "aurora": None, "underwater": "underwater"}.items():
    if _k not in SETTINGS:
        SETTINGS[_k] = ("place", _v) if _v else ("time", "night")
SETTINGS = {k: v for k, v in SETTINGS.items() if v}
from .language import colors_add as _colors_add   # night wave: rare colour names (mauve, ochre, "a rose dress")
_colors_add(COLORS)
from .language import settings_add as _settings_add   # night wave: singular / missing setting nouns (hill, market...)
_settings_add(SETTINGS)
SETTINGS.pop("golden", None)

STYLES = {"watercolor": "watercolor", "watercolour": "watercolor", "sketch": "sketch", "pencil": "sketch",
          "charcoal": "sketch", "lineart": "sketch", "ink": "sketch", "monochrome": "bw", "grayscale": "bw",
          "greyscale": "bw", "noir": "bw", "sepia": "sepia", "vintage": "sepia", "retro": "sepia", "antique": "sepia",
          "pastel": "pastel", "neon": "neon", "cyberpunk": "neon", "synthwave": "neon", "vaporwave": "neon",
          "oil": "oil", "impressionist": "oil", "impressionism": "oil", "painted": "oil", "realistic": "smooth",
          "photorealistic": "smooth", "hyperrealistic": "smooth", "smooth": "smooth", "vector": "smooth",
          "pixel": "pixel", "8bit": "pixel", "16bit": "pixel", "retro game": "pixel",
          "comic": "comic", "comics": "comic", "manga": "comic", "cartoon": "comic", "cel": "comic", "ukiyo": "comic",
          "woodblock": "comic", "anime": "comic", "stained": "comic", "popart": "pop", "warhol": "pop", "lichtenstein": "pop",
          "gogh": "oil", "monet": "oil", "renoir": "oil", "rembrandt": "oil", "vermeer": "oil", "cezanne": "oil",
          "turner": "watercolor", "hokusai": "comic", "picasso": "pop", "dali": "oil", "klimt": "pop",
          "silhouette": "silhouette", "silhouetted": "silhouette", "shadow puppet": "silhouette", "futuristic": "neon", "scifi": "neon", "dystopian": "neon", "abstract": "abstract", "geometric": "abstract", "cubism": "pop", "cubist": "pop", "minimalist": "abstract",
          "painting": "oil", "drawing": "sketch", "doodle": "sketch", "crayon": "pastel", "chalk": "pastel",
          "threed": "smooth"}   # wave 19: "3d render" -> the smooth-shading path until a 3D medium registers the phrase

# Art styles / media / artists -> a painting algorithm in pydraw3d/paint.py (scene["art"]) plus the nearest style the
# pixel renderer knows (scene["style"]). "m" = the word is also an object or material ("a clay pot", "a crayon"),
# so it names a style only as a medium: followed by drawing/art/style..., or after in/of/with/on ("made of clay").
ART_STYLES = [
    # ukiyo-e woodblock
    ("ukiyo e", "ukiyoe", "comic", ""), ("ukiyoe", "ukiyoe", "comic", ""), ("ukiyo", "ukiyoe", "comic", ""),
    ("japanese woodblock", "ukiyoe", "comic", ""), ("woodblock", "ukiyoe", "comic", ""), ("woodcut", "ukiyoe", "comic", ""),
    ("linocut", "ukiyoe", "comic", ""), ("hokusai", "ukiyoe", "comic", ""), ("hiroshige", "ukiyoe", "comic", ""),
    ("utamaro", "ukiyoe", "comic", ""), ("great wave", "ukiyoe", "comic", ""), ("japanese print", "ukiyoe", "comic", ""),
    # wave 15 (ink lane): pen-and-ink / line / print / flat-vector media words, so they pick a medium renderer
    # (pydraw/media_ink.py) and never become objects ("pen", "hatching", "editorial", "lino", "engraving", "block")
    ("pen and ink", "sketch", "sketch", ""), ("pen ink", "sketch", "sketch", ""), ("pen drawing", "sketch", "sketch", ""),
    ("pen sketch", "sketch", "sketch", ""), ("cross hatching", "sketch", "sketch", ""), ("crosshatching", "sketch", "sketch", ""),
    ("cross hatched", "sketch", "sketch", ""), ("crosshatched", "sketch", "sketch", ""), ("hatching", "sketch", "sketch", ""),
    ("hatched", "sketch", "sketch", ""), ("etching", "sketch", "sketch", ""), ("etched", "sketch", "sketch", "m"),
    ("wood engraving", "ukiyoe", "comic", ""), ("engraving", "sketch", "sketch", ""), ("lino print", "ukiyoe", "comic", ""),
    ("linoleum print", "ukiyoe", "comic", ""), ("block print", "ukiyoe", "comic", ""), ("relief print", "ukiyoe", "comic", ""),
    ("coloring book", "sketch", "sketch", ""), ("colouring book", "sketch", "sketch", ""),
    ("flat vector", "flat", "smooth", ""), ("vector illustration", "flat", "smooth", ""), ("vector art", "flat", "smooth", ""),
    ("flat illustration", "flat", "smooth", ""), ("flat design", "flat", "smooth", ""), ("flat colors", "flat", "smooth", ""),
    ("flat colours", "flat", "smooth", ""), ("flat style", "flat", "smooth", ""), ("editorial illustration", "flat", "smooth", ""),
    ("editorial", "flat", "smooth", ""),
    # stained glass
    ("stained glass window", "stainedglass", "comic", ""), ("stained glass", "stainedglass", "comic", ""),
    ("church window", "stainedglass", "comic", ""), ("leaded glass", "stainedglass", "comic", ""),
    ("tiffany", "stainedglass", "comic", ""), ("leadlight", "stainedglass", "comic", ""),
    # mosaic
    ("roman mosaic", "mosaic", "comic", ""), ("byzantine mosaic", "mosaic", "comic", ""), ("mosaic", "mosaic", "comic", ""),
    ("mosaics", "mosaic", "comic", ""), ("tessellated", "mosaic", "comic", ""), ("byzantine", "mosaic", "comic", ""),
    ("tile art", "mosaic", "comic", ""), ("gaudi", "mosaic", "comic", ""),
    # pointillism
    ("pointillism", "pointillism", "oil", ""), ("pointillist", "pointillism", "oil", ""), ("pointillistic", "pointillism", "oil", ""),
    ("seurat", "pointillism", "oil", ""), ("signac", "pointillism", "oil", ""), ("stippled", "pointillism", "oil", ""),
    ("stipple", "pointillism", "oil", ""), ("stippling", "pointillism", "oil", ""), ("dot painting", "pointillism", "oil", ""),
    # low poly
    ("low poly", "lowpoly", "comic", ""), ("lowpoly", "lowpoly", "comic", ""), ("polygonal", "lowpoly", "comic", ""),
    ("faceted", "lowpoly", "comic", ""), ("triangulated", "lowpoly", "comic", ""), ("low polygon", "lowpoly", "comic", ""),
    # cut paper
    ("layered paper", "papercut", "comic", ""), ("paper cut", "papercut", "comic", ""), ("papercut", "papercut", "comic", ""),
    ("paper cutout", "papercut", "comic", ""), ("cut paper", "papercut", "comic", ""), ("papercraft", "papercut", "comic", ""),
    ("paper craft", "papercut", "comic", ""), ("paper art", "papercut", "comic", ""), ("kirigami", "papercut", "comic", ""),
    ("paper collage", "papercut", "comic", ""), ("collage", "papercut", "comic", ""), ("matisse", "papercut", "comic", ""),
    ("paper diorama", "papercut", "comic", ""), ("made of paper", "papercut", "comic", ""),
    # claymation
    ("claymation", "clay", "smooth", ""), ("plasticine", "clay", "smooth", ""), ("play doh", "clay", "smooth", ""),
    ("playdough", "clay", "smooth", ""), ("stop motion", "clay", "smooth", ""), ("aardman", "clay", "smooth", ""),
    ("wallace and gromit", "clay", "smooth", ""), ("clay", "clay", "smooth", "m"),
    # charcoal / graphite
    ("charcoal", "charcoal", "sketch", "m"), ("conte crayon", "charcoal", "sketch", ""), ("graphite", "sketch", "sketch", "m"),
    # ink wash
    ("sumi e", "inkwash", "sketch", ""), ("sumie", "inkwash", "sketch", ""), ("sumi", "inkwash", "sketch", ""),
    ("ink wash", "inkwash", "sketch", ""), ("ink painting", "inkwash", "sketch", ""), ("chinese painting", "inkwash", "sketch", ""),
    ("chinese ink", "inkwash", "sketch", ""), ("japanese ink", "inkwash", "sketch", ""), ("brush painting", "inkwash", "sketch", ""),
    ("shan shui", "inkwash", "sketch", ""), ("guohua", "inkwash", "sketch", ""), ("calligraphic", "inkwash", "sketch", ""),
    # crayon / child's drawing
    ("drawn by a child", "crayon", "pastel", ""), ("child drawing", "crayon", "pastel", ""), ("children drawing", "crayon", "pastel", ""),
    ("kid drawing", "crayon", "pastel", ""), ("kids drawing", "crayon", "pastel", ""), ("childlike", "crayon", "pastel", ""),
    ("childish", "crayon", "pastel", ""), ("kindergarten", "crayon", "pastel", ""), ("oil pastel", "crayon", "pastel", ""),
    ("wax crayon", "crayon", "pastel", ""), ("crayons", "crayon", "pastel", "m"), ("crayon", "crayon", "pastel", "m"),
    ("naive art", "crayon", "pastel", ""), ("fridge drawing", "crayon", "pastel", ""),
    # blueprint
    ("blueprint", "blueprint", "sketch", ""), ("blueprints", "blueprint", "sketch", ""), ("technical drawing", "blueprint", "sketch", ""),
    ("engineering drawing", "blueprint", "sketch", ""), ("schematic", "blueprint", "sketch", ""), ("cyanotype", "blueprint", "sketch", ""),
    ("patent drawing", "blueprint", "sketch", ""), ("architectural drawing", "blueprint", "sketch", ""),
    # neon
    ("neon sign", "neon", "neon", ""), ("neon lights", "neon", "neon", ""), ("neon line", "neon", "neon", ""),
    ("glowing lines", "neon", "neon", ""), ("light painting", "neon", "neon", ""), ("tron", "neon", "neon", ""),
    # cross-stitch / embroidery
    ("cross stitch", "crossstitch", "pixel", ""), ("crossstitch", "crossstitch", "pixel", ""), ("cross stitched", "crossstitch", "pixel", ""),
    ("embroidery", "crossstitch", "pixel", ""), ("embroidered", "crossstitch", "pixel", ""), ("needlepoint", "crossstitch", "pixel", ""),
    ("needlework", "crossstitch", "pixel", ""), ("tapestry", "crossstitch", "pixel", ""), ("stitched", "crossstitch", "pixel", ""),
    # van Gogh
    ("vincent van gogh", "vangogh", "oil", ""), ("van gogh", "vangogh", "oil", ""), ("gogh", "vangogh", "oil", ""),
    ("starry night", "vangogh", "oil", ""), ("swirling brushstrokes", "vangogh", "oil", ""), ("swirly", "vangogh", "oil", ""),
    ("post impressionist", "vangogh", "oil", ""), ("post impressionism", "vangogh", "oil", ""), ("munch", "vangogh", "oil", ""),
    ("expressionist", "vangogh", "oil", ""), ("expressionism", "vangogh", "oil", ""),
    # impressionism
    ("impressionist", "impressionist", "oil", ""), ("impressionism", "impressionist", "oil", ""), ("monet", "impressionist", "oil", ""),
    ("renoir", "impressionist", "oil", ""), ("pissarro", "impressionist", "oil", ""), ("sisley", "impressionist", "oil", ""),
    ("degas", "impressionist", "oil", ""), ("morisot", "impressionist", "oil", ""), ("cassatt", "impressionist", "oil", ""),
    ("en plein air", "impressionist", "oil", ""), ("plein air", "impressionist", "oil", ""), ("sorolla", "impressionist", "oil", ""),
    # oil (old masters)
    ("old master", "oil", "oil", ""), ("old masters", "oil", "oil", ""), ("rembrandt", "oil", "oil", ""), ("vermeer", "oil", "oil", ""),
    ("caravaggio", "oil", "oil", ""), ("velazquez", "oil", "oil", ""), ("baroque", "oil", "oil", ""), ("impasto", "oil", "oil", ""),
    ("palette knife", "oil", "oil", ""), ("acrylic", "oil", "oil", ""), ("acrylics", "oil", "oil", ""), ("canvas painting", "oil", "oil", ""),
    ("classical painting", "oil", "oil", ""), ("renaissance", "oil", "oil", ""), ("bob ross", "oil", "oil", ""), ("sargent", "oil", "oil", ""),
    # watercolour
    ("aquarelle", "watercolor", "watercolor", ""), ("gouache", "watercolor", "watercolor", ""), ("wet on wet", "watercolor", "watercolor", ""),
    ("turner", "watercolor", "watercolor", ""), ("ink and wash", "watercolor", "watercolor", ""),
    # art nouveau
    ("art nouveau", "nouveau", "pop", ""), ("nouveau", "nouveau", "pop", ""), ("alphonse mucha", "nouveau", "pop", ""),
    ("mucha", "nouveau", "pop", ""), ("jugendstil", "nouveau", "pop", ""), ("klimt", "nouveau", "pop", ""),
    ("belle epoque", "nouveau", "pop", ""), ("art deco", "nouveau", "pop", ""), ("vintage poster", "nouveau", "pop", ""),
    ("travel poster", "nouveau", "pop", ""), ("toulouse lautrec", "nouveau", "pop", ""), ("lautrec", "nouveau", "pop", ""),
    # risograph / halftone
    ("risograph", "riso", "pop", ""), ("riso", "riso", "pop", ""), ("screen print", "riso", "pop", ""), ("screenprint", "riso", "pop", ""),
    ("silkscreen", "riso", "pop", ""), ("halftone", "riso", "pop", ""), ("zine", "riso", "pop", ""), ("letterpress", "riso", "pop", ""),
    # pop art
    ("roy lichtenstein", "pop", "pop", ""), ("ben day", "pop", "pop", ""), ("andy warhol", "pop", "pop", ""),
    # chalkboard
    ("chalkboard", "chalkboard", "pastel", "m"), ("blackboard", "chalkboard", "pastel", "m"), ("sidewalk chalk", "chalkboard", "pastel", ""),
    ("chalk", "chalkboard", "pastel", "m"),
]
ART_MEDIUM_NEXT = {"drawing", "drawings", "sketch", "sketches", "art", "artwork", "style", "styled", "painting", "paintings",
                   "print", "prints", "illustration", "portrait", "picture", "poster", "version", "rendering", "work",
                   "piece", "technique", "effect", "look", "aesthetic", "animation", "animated", "figure", "figurine",
                   "sculpture", "model", "image", "design", "pattern", "window", "panel", "mural", "tiles", "tile",
                   "sign", "signs", "lights", "doodle", "doodles", "scribble", "of", "inspired", "drawn", "character"}
ART_GLUE_L = {"in", "the", "style", "of", "by", "like", "inspired", "a", "an", "as", "made", "out", "drawn", "painted",
              "rendered", "done", "with", "using", "on", "styled", "type", "kind"}
ART_GLUE_R = ART_MEDIUM_NEXT - {"portrait"}
_ART_SORTED = sorted(ART_STYLES, key=lambda e: -len(e[0].split()))


def art_prepass(toks, scene, trace):
    """Rule: art media / art movements / artist names pick a painting algorithm (scene["art"]) and are removed from the
    token stream with their glue words ("in the style of hokusai", "a stained glass window of", "made of clay",
    "a crayon drawing of"), so they never become objects."""
    out = list(toks)
    i = 0
    while i < len(out):
        hit = None
        for ph, art, coarse, cond in _ART_SORTED:
            p = ph.split()
            if out[i:i + len(p)] != p:
                continue
            j = i + len(p)
            if cond == "m":
                prev = [t for t in out[max(0, i - 3):i] if t not in ("a", "an", "the")]
                nxt = out[j] if j < len(out) else None
                # a material / object word is a medium only next to drawing/art/... or after in/of/with/on
                if not (nxt in ART_MEDIUM_NEXT or (prev and prev[-1] in ("in", "of", "with", "using", "on"))):
                    continue
            hit = (len(p), art, coarse, ph)
            break
        if not hit:
            i += 1
            continue
        n, art, coarse, ph = hit
        a, b = i, i + n
        while b < len(out) and out[b] in ART_GLUE_R:
            b += 1
        while a > 0 and out[a - 1] in ART_GLUE_L:
            a -= 1
        if not scene.get("art"):
            scene["art"] = art
            if not scene.get("style"):
                scene["style"] = coarse
            trace.append("understand: art style '%s' -> %s (pixel renderer: %s)" % (ph, art, coarse))
        if ph == "starry night":
            scene["time"] = "night"   # rule: "starry night" names the painting and the time of day
        out = out[:a] + out[b:]
        i = a
    return out


POSES = {"flying": "flying", "sitting": "sitting", "running": "running", "sleeping": "sleeping", "perched": "perched",
         "standing": "standing", "lying": "lying", "jumping": "jumping", "walking": "walking", "floating": "flying", "hovering": "flying", "levitating": "flying", "soaring": "flying",
         "parked": "standing", "sailing": "floating", "airborne": "flying", "resting": "lying", "laying": "lying", "napping": "sleeping",
         "lounging": "lying", "asleep": "sleeping", "curled": "sleeping", "seated": "sitting", "crouching": "sitting",
         "leaping": "jumping", "jumps": "jumping", "hopping": "jumping", "bouncing": "jumping",
         "posing": "standing", "poses": "standing", "posed": "standing"}   # rule: posing (for a photo) = standing, facing us
FACING = {"left": "left", "right": "right"}
STOP = {"the", "of", "and", "is", "are", "its", "it", "their", "there", "picture", "photo", "image", "drawing",
        "painting", "illustration", "showing", "scene", "view", "together", "next", "each", "other", "very", "cute",
        "lovely", "beautiful", "nice", "front", "top", "to", "facing", "looking", "toward", "towards",
        "photograph", "realistic", "detailed", "high", "quality", "art", "style", "pixel", "cartoon", "render", "that",
        "this", "has", "have", "who", "which", "while", "standing", "his", "her", "them", "they", "out", "from", "into",
        "for", "made", "old", "new", "small", "pretty", "colorful", "colourful"}
TYPOS = {"dgo": "dog", "dogg": "dog", "cta": "cat", "hous": "house", "tre": "tree", "flwoer": "flower", "brid": "bird",
         "colour": "color", "grey": "gray", "teh": "the", "adn": "and", "ont": "on", "sandwichs": "sandwiches", "knifes": "knives",
         "couchs": "couches", "busses": "buses", "toothbrushs": "toothbrushes", "benchs": "benches", "glasss": "glasses"}

GENERIC_IRREGULAR = {"knife": "knives", "sheep": "sheep", "mouse": "mice", "person": "people", "man": "men",
                     "woman": "women", "child": "children", "deer": "deer", "fish": "fish", "goose": "geese",
                     "foot": "feet", "skis": "skis", "leaf": "leaves", "wolf": "wolves", "shelf": "shelves",
                     "cactus": "cacti", "moose": "moose", "bison": "bison"}

_INDEX = None
FLAVOR_COLORS = {"chocolate": "brown", "strawberry": "pink", "lemon": "yellow", "orange": "orange", "cherry": "red",
                 "banana": "yellow", "apple": "red", "blueberry": "blue", "grape": "purple", "grapes": "purple",
                 "watermelon": "pink", "coffee": "brown", "pumpkin": "orange", "carrot": "orange", "cheese": "yellow",
                 "tomato": "red", "milk": "white", "pineapple": "yellow", "peach": "orange", "corn": "yellow"}


def plural_forms(word):
    last = word.split(" ")[-1]
    head = word[: len(word) - len(last)]
    forms = set()
    if last in GENERIC_IRREGULAR:
        forms.add(head + GENERIC_IRREGULAR[last])
    if last.endswith("y") and last[-2:-1] not in "aeiou":
        forms.add(head + last[:-1] + "ies")
    elif last.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(head + last + "es")
    else:
        forms.add(head + last + "s")
    return forms


def index():
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    idx = {}
    for word, (name, col) in SYNONYMS.items():
        idx[tuple(word.split())] = (name, col, False)
        for p in plural_forms(word):
            idx.setdefault(tuple(p.split()), (name, col, True))
    for name, c in CONCEPTS.items():
        for sing, pl in c["plurals"].items():
            if pl != sing:   # rule: an invariant plural ("sunglasses", "sheep") keeps its singular reading
                idx[tuple(pl.split())] = (name, None, True)
    _INDEX = idx
    return idx


def _open_ok(toks, i, ln, idx):
    """rule: guards for open-vocabulary nouns: not "black cat" (colour + known noun as a WordNet compound), not
    "horned owl" when the head noun is a concept, not "a glass of wine" / "a set of" (quantity and container
    phrases), not things being worn, not a possessive's owner."""
    if ln == 2 and (toks[i] in COLORS or (toks[i + 1],) in idx):
        return False
    if i + ln < len(toks) and toks[i + ln] == "of":
        return False
    if any(t in ("wearing", "wears", "wear", "dressed") for t in toks[max(0, i - 4):i]):
        return False
    return True


def _word_family(word):
    try:
        from .open_vocab import resolve, _wn
        from pydraw3d.families import TAXA, load_all
        load_all()
        wn = _wn()
        lem = (wn.morphy(word.replace(" ", "_"), wn.NOUN) or word).replace("_", " ") if wn else word
        if lem not in TAXA or not TAXA[lem].get("family"):
            return None
        return resolve(word, CONCEPTS)
    except Exception:
        return None


def _compound_first(toks, i, idx):
    """rule: a two-word WordNet compound ("rock python", "worker bee", "boa constrictor") beats a one-word concept
    match on its first word, when the first word is a noun (not an adjective like "horned" / "polar") and the
    compound reaches a specific generator family."""
    if i + 1 >= len(toks) or (toks[i], toks[i + 1]) in idx or toks[i] in COLORS or toks[i] in SETTINGS:
        return None
    try:
        from .open_vocab import resolve, _wn
        wn = _wn()
        if wn is None or not wn.synsets(toks[i] + "_" + toks[i + 1], "n") or wn.synsets(toks[i], "a") or wn.synsets(toks[i], "s"):
            return None
        return resolve(toks[i] + " " + toks[i + 1], CONCEPTS, strict=True)
    except Exception:
        return None


def match_noun(toks, i, fallback=True):
    # A prompt may end on a quantifier ("a pair of") while editing.
    if i >= len(toks):
        return None, 0
    idx = index()
    if fallback and (toks[i],) in idx:
        hit = _compound_first(toks, i, idx)
        if hit:
            return hit, 2
    for ln in (3, 2, 1):
        key = tuple(toks[i:i + ln])
        if len(key) == ln and key in idx:
            hit = idx[key]
            if fallback and " ".join(key) != hit[0] and " ".join(key) not in CONCEPTS:
                # rule: a synonym that is really a stand-in (canoe -> sailboat, van -> truck) yields to a generator
                # family that has an explicit entry for this very word
                ov = _word_family(" ".join(key))
                if ov:
                    return ov, ln
            return hit, ln
    if fallback:
        # rule: unknown nouns borrow the nearest drawable concept from the fallback lexicon
        from .lexicon import lookup
        from .open_vocab import resolve
        # night wave (language): a noun whose main sense is a person (gardener, violinist) is a person
        from .language import person_noun
        if toks[i] not in SETTINGS and (toks[i],) not in idx and not (i > 0 and (toks[i - 1],) in idx and toks[i - 1] not in COLORS
                                                                     and (idx[(toks[i - 1],)][0] == "person"
                                                                          or CONCEPTS.get(idx[(toks[i - 1],)][0], {}).get("animal")
                                                                          or idx[(toks[i - 1],)][0] in ("robot", "snowman", "alien"))):
            ph = person_noun(toks[i], acting=i + 1 < len(toks) and toks[i + 1].endswith("ing")
                             and toks[i + 1] not in ("building", "ceiling", "wedding", "clothing", "painting", "morning", "evening"))
            if ph:
                return ph, 1
        # rule: a noun without a concept: a specific generator family (WordNet taxon near the word) first, then the
        # stand-in lexicon, then any family that knows an ancestor of the word
        for strict in (True, None, False):
            for ln in (2, 1):
                key = " ".join(toks[i:i + ln])
                if len(toks[i:i + ln]) == ln and key not in SETTINGS and key not in COLORS:
                    if strict is not None and not _open_ok(toks, i, ln, idx):
                        continue
                    hit = lookup(key, CONCEPTS) if strict is None else resolve(key, CONCEPTS, strict=strict)
                    if hit:
                        return hit, ln
    return None, 0


def _attrs(ent):
    """Wave-9 attribute bag on an entity (documented in parse())."""
    return ent.setdefault("attrs", {})


def _is_wearer(ent):
    c = CONCEPTS.get(ent["concept"], {})
    return ent["concept"] in WEARER_CONCEPTS or bool(c.get("animal"))


def _actor(scene):
    """The entity doing an action named after it: the last entity, or its holder / wearer when it is a held / worn thing."""
    e = scene["entities"][-1]
    return e["_held_by"] if e.get("_held_by") is not None else len(scene["entities"]) - 1


def _owner(scene, toks, i, j_end, pre_ok=True):
    """Who an attribute phrase at toks[i:j_end] belongs to: the last wearer-like entity, or None when the phrase sits
    between an article and its own noun ("a long-haired woman")."""
    ents = scene["entities"]
    if not ents:
        return None
    if pre_ok and i > 0 and (toks[i - 1] in ("a", "an", "the") or toks[i - 1] in NUMBERS) and j_end < len(toks) and match_noun(toks, j_end)[0]:
        return None
    for e in reversed(ents[-3:]):
        if _is_wearer(e) and not e.get("_worn"):
            return e
    return ents[-1]


def _merge_aliases(scene, trace):
    """Fold every 'the X' alias entity into the entity it refers to: attributes merge, relations are re-pointed."""
    ents = scene["entities"]
    while any("alias" in e for e in ents):
        a = next(k for k, e in enumerate(ents) if "alias" in e)
        e, tgt = ents[a], ents[ents[a]["alias"]]
        for key in ("pose", "hair", "beard", "expression", "facing", "side", "depth", "material", "pattern", "color2"):
            if e.get(key) and not tgt.get(key):
                tgt[key] = e[key]
        if e.get("color_explicit") and e.get("color") and not tgt.get("color"):
            tgt["color"], tgt["color_explicit"] = e["color"], True
        for key, v in (e.get("attrs") or {}).items():
            ta = tgt.setdefault("attrs", {})
            if key == "outfit":
                ta.setdefault("outfit", []).extend(v)
            elif key == "parts":
                ta.setdefault("parts", {}).update(v)
            else:
                ta.setdefault(key, v)
        t_ = e["alias"]
        remap = lambda k: t_ if k == a else (k - 1 if k > a else k)
        scene["relations"] = [(remap(x), r, remap(y)) for x, r, y in scene["relations"] if remap(x) != remap(y)]
        for act in scene.get("actions", []):
            act["subject"] = remap(act["subject"])
            if act.get("object") is not None:
                act["object"] = remap(act["object"])
        for e2 in ents:
            if e2.get("alias", -1) > a:
                e2["alias"] -= 1
        del ents[a]
        trace.append("understand: merged repeated mention into entity %d" % t_)
    seen = set()
    scene["relations"] = [r for r in scene["relations"] if not (r in seen or seen.add(r))]


def parse(text, trace):
    """text -> scene dict. Wave-9 keys (layout / concepts may read them; all optional):
    entity["attrs"]: {"outfit": [{"kind", "slot" (top/outer/full/bottom), "word", "color", "material", "role", "adj"}],
                      "role": costume role ("clown", "pirate", "karate"...), "hair_len": long/short/curly,
                      "eyes": colour, "skin": dark/brown/light, "face": "eyepatch",
                      "parts": {part: colour | adjective | True}, "part_counts": {part: n},
                      "shape": geometric shape or concept it is shaped like, "shape_of": original concept of reshaped stuff,
                      "action": verb (drive, fight, lecture, cooking...)}
      -> layout should copy it onto every Inst as inst.attrs (people.py reads it).
    scene["actions"]: [{"subject": entity, "verb": str, "object": entity | None}] for verbs between entities
      ("drive": the subject sits INSIDE the object vehicle at the driver's seat; "fight": the two face off)."""
    raw = text
    # rule (wave 12): writing in the prompt ('a sign that says "OPEN"') is cut out and rendered by pydraw/typography
    from .typography.understand import extract as _tx_extract, attach as _tx_attach
    text, _texts = _tx_extract(text, trace)
    # rule: any other quoted text is ignored (not objects to draw)
    quoted = re.findall(r'"[^"]*"|\u201c[^\u201d]*\u201d', text)
    if quoted:
        trace.append("understand: ignoring quoted text %s (pydraw draws no letters)" % ", ".join(quoted))
        text = re.sub(r'"[^"]*"|\u201c[^\u201d]*\u201d', " ", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'")   # rule: curly apostrophes are apostrophes
    from . import language as _language
    if _language.on("accents"):   # night wave: "pi\u00f1ata", "caf\u00e9", "cr\u00e8me br\u00fbl\u00e9e": accented letters are plain letters
        import unicodedata as _ud
        text = "".join(c for c in _ud.normalize("NFKD", text) if not _ud.combining(c))
    # rule: a sentence end closes any open relation ("... on a race track. The sloth ..." must not put the track on the sloth)
    text = re.sub(r"[.!?;]+(\s|$)", " zzeos ", text)
    text = text.lower().replace("-", " ").replace("'s", "")
    if _language.ct("ct_3d"):
        # wave 19 (content, bug fix, default on): "3d render" / "3-d" / "3 d model" is one style word, not the count 3 and
        # a stray "d" ("a 3d render of a cat" drew three cats; research19 media R1/T1)
        # routing "3d" to the smooth path is a behaviour change (ct_3droute, default off: the smooth path drops the mountain
        # lake, scenes.py draws it in pixel only); by default the word is just no longer misread
        text = re.sub(r"\b3\s?d\b", " threed " if _language.ct("ct_3droute") else " ", text)
    if _language.ct("ct_words"):
        text = re.sub(r"\bnight ?stands?\b", "bedside table", text)   # wave 19: one word for the bedside table (see language.contract)
    toks = re.findall(r"[a-z]+|\d+", text)
    toks = [TYPOS.get(t, t) for t in toks]
    # rule: imaginative phrases (made of / shaped like / chimeras / surreal scale) are rewritten first (pydraw/imagine.py)
    from . import language as _language   # night wave: counts in words, relative clauses (pydraw/language.py)
    toks = _language.pre(toks, trace)
    toks = _language.places(toks, trace, SETTINGS, lambda w: (w,) in index() and not CONCEPTS.get(index()[(w,)][0], {}).get("open_vocab"))
    from . import imagine as _imagine
    toks, _iplan = _imagine.pre(toks, trace)
    trace.append("understand: tokens=%s" % " ".join(toks))
    scene = {"text": raw, "entities": [], "relations": [], "time": "day", "place": None, "season": None,
             "weather": None, "unknown": [], "style": None, "room": None, "art": None}
    FEATURES = {"rainbow": "rainbow", "rainbows": "rainbow", "river": "river", "stream": "river", "creek": "river",
                "path": "path", "trail": "path", "pathway": "path", "dirt road": "path", "clouds": "clouds", "cloud": "clouds",
                "cloudy": "clouds", "aurora": "aurora", "northern lights": "aurora", "shooting star": "meteor",
                "comet": "meteor", "waterfall": "waterfall", "waterfalls": "waterfall", "cascade": "waterfall", "meteor": "meteor", "meteors": "meteor", "meteor shower": "meteor", "lightning": "lightning", "fireworks": "fireworks", "firework": "fireworks"}
    scene["features"] = []
    for k_ in range(len(toks) - 1):   # rule: "stone path" / "brick path" = a paved walkway object, not the dirt-path feature
        if toks[k_ + 1] in ("path", "pathway", "walkway") and toks[k_] in ("stone", "brick", "cobblestone", "paved", "garden", "flagstone", "concrete"):
            toks[k_], toks[k_ + 1] = "_", "walkway"
    toks = [t for t in toks if t != "_"]
    for w, f in FEATURES.items():
        if tuple(w.split()) in index() and f not in ("rainbow", "river", "path"):
            continue   # rule: a registered concept with this name wins over the scenery feature
        jt_ = " ".join(toks)
        if any(len(k) > 1 and k[0] == w and (" ".join(k) in jt_) for k in index()):
            continue   # rule: "lightning bolt" is an object, not the lightning feature
        if (" " + w + " ") in (" " + " ".join(toks) + " ") and f not in scene["features"] and not (w in ("rainbow",) and "unicorn" in toks):
            scene["features"].append(f)
            trace.append("understand: scenery feature '%s'" % f)
            if f in ("aurora", "fireworks", "meteor"):
                scene["time"] = "night"
            toks = [t for t in toks if t not in w.split()]
    toks = art_prepass(toks, scene, trace)
    joined = " ".join(toks)
    # rule: multi-word style / setting phrases are read before the word loop
    for phrase, key, val in (("black and white", "style", "bw"), ("oil painting", "style", "oil"),
                             ("line drawing", "style", "sketch"), ("pencil drawing", "style", "sketch"),
                             ("pixel art", "style", "pixel"), ("pop art", "style", "pop"), ("comic book", "style", "comic"),
                             ("van gogh", "style", "oil"), ("vincent van gogh", "style", "oil"), ("starry night", "style", "oil"),
                             ("graphic novel", "style", "comic"), ("cartoon style", "style", "comic"), ("stained glass", "style", "comic"),
                             ("low poly", "style", "comic"), ("a painting of", "style", "oil"), ("a drawing of", "style", "sketch"), ("outer space", "place", "space"),
                             ("on the moon", "place", "moon"), ("on moon", "place", "moon"), ("lunar", "place", "moon"),
                             ("under the sea", "place", "underwater"), ("under water", "place", "underwater"),
                             ("under the ocean", "place", "underwater"), ("bottom of the ocean", "place", "underwater"),
                             ("ocean floor", "place", "underwater"), ("living room", "place", "room"),
                             ("throne room", "place", "throne room"), ("space station", "place", "space"),
                             ("gas station", "place", "street"), ("fire station", "place", "street"), ("police station", "place", "street"),
                             ("train station", "place", "station"), ("railway station", "place", "station"), ("bus station", "place", "street"),
                             ("coffee shop", "place", "cafe"), ("coffeeshop", "place", "cafe"), ("ice cream shop", "place", "cafe"),
                             ("volcanic landscape", "place", "volcanic"), ("in space", "place", "space"), ("tennis court", "place", "court"), ("basketball court", "place", "court"), ("at night", "time", "night")):
        if phrase in joined:
            if phrase == "black and white":
                after = joined.split("black and white", 1)[1].split()
                if after and match_noun(after, 0)[0]:
                    continue   # rule: "a black and white cat" = colours of the cat, not a monochrome picture
            scene[key] = val
            trace.append("understand: phrase '%s' -> %s=%s" % (phrase, key, val))
            # remove only this occurrence of the phrase, not every copy of its words ("tennis ball on a tennis court")
            pw = phrase.split()
            for k_ in range(len(toks) - len(pw), -1, -1):
                if toks[k_:k_ + len(pw)] == pw:
                    toks = toks[:k_] + [w if w in ("the", "on", "in", "at", "of", "and", "a") else "_" for w in pw] + toks[k_ + len(pw):]
                    break
    jt = " " + " ".join(toks) + " "
    # rule: arrangement / camera / distance phrases
    for phrase, key, val in ((" facing each other ", "arrange", "facing"), (" looking at each other ", "arrange", "facing"),
                             (" on top of each other ", "arrange", "stack"), (" stacked ", "arrange", "stack"),
                             (" from above ", "camera", "high"), (" top view ", "camera", "high"), (" aerial view ", "camera", "high"),
                             (" bird s eye view ", "camera", "high"), (" aerial ", "camera", "high"), (" drone shot ", "camera", "high"), (" satellite ", "camera", "high"), (" birds eye view ", "camera", "high"), (" overhead ", "camera", "high"),
                             (" from below ", "camera", "low"), (" low angle ", "camera", "low"), (" worm s eye view ", "camera", "low"),
                             (" far away in the distance ", "distance", "far")):
        if phrase in jt:
            scene[key] = val
            trace.append("understand: '%s' -> %s=%s" % (phrase.strip(), key, val))
            jt = jt.replace(phrase, " ")
    toks = jt.split()
    for w in ("portrait", "closeup", "close", "headshot", "macro", "face"):
        if w in toks and (w != "close" or "up" in toks):
            scene["framing"] = "close"
            trace.append("understand: '%s' -> close-up framing" % w)
            toks = [t for t in toks if t not in (w, "up")] if w == "close" else [t for t in toks if t != w]
            break
    n = len(toks)
    for k_, t in enumerate(toks):
        # rule: "vintage car" / "retro radio": a tone-style word right before a noun is an adjective, not a style
        if t in ("vintage", "retro", "antique") and k_ + 1 < len(toks) and match_noun(toks, k_ + 1)[0]:
            continue
        # rule: style words that are also objects ("a pencil", "a crayon") are objects unless used as a medium
        if t in STYLES and (t,) in index() and not (k_ + 1 < len(toks) and toks[k_ + 1] in ("drawing", "drawings", "sketch", "art", "style", "painting", "illustration", "portrait")):
            continue
        if t in STYLES and not scene["style"]:
            scene["style"] = STYLES[t]
            trace.append("understand: style word '%s' -> %s" % (t, STYLES[t]))
    toks = [t for k_, t in enumerate(toks) if t != "_" and (t not in STYLES or (t in ("vintage", "retro", "antique") and k_ + 1 < len(toks) and match_noun(toks, k_ + 1)[0])
            or ((t,) in index() and not (k_ + 1 < len(toks) and toks[k_ + 1] in ("drawing", "drawings", "sketch", "art", "style", "painting", "illustration", "portrait"))))]
    # rule: adverbs ("singing soulfully into", "dashes confidently") are dropped so the verb meets its preposition
    adv = [t for t in toks if len(t) > 6 and t.endswith("ly") and t not in COLORS and t not in SETTINGS and not match_noun([t], 0)[0]]
    if adv:
        toks = [t for t in toks if t not in adv]
        trace.append("understand: adverbs dropped: %s" % ", ".join(adv))
    n = len(toks)
    mods = {}
    pending_rel = None
    pending_phrase = ()
    attr_end = -1          # end of the last attribute phrase (hair, body part, garment)
    give_actor = None      # who gave / poured the thing just named ("gives an apple TO a squirrel")
    deferred = []          # (entity, relation, owner index): implied props and animal garments, appended after the loop
    with_anchor = None     # the thing a "with ..." phrase hangs off ("a truck with a horse on its left")
    chain_end = None       # end of the last worn / held item (continues "wearing a hat, a scarf and a red jacket")
    rel_subject = None
    group_start = 0
    last_noun_end = -1
    last_rel = None
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if t == "zzeos":
            pending_rel, mods, give_actor, chain_end = None, {}, None, None
            group_start = len(scene["entities"])
            last_rel = None
            i += 1
            continue
        # rule: "a truck with a horse on its left and two dogs on its right": sides relative to the thing named first
        if t in ("on", "to") and toks[i + 1:i + 2] in (["its"], ["his"], ["her"], ["their"]) and i + 2 < n and toks[i + 2] in ("left", "right") \
                and len(scene["entities"]) >= 2:
            anchor_ = with_anchor if with_anchor is not None and with_anchor < len(scene["entities"]) - 1 else len(scene["entities"]) - 2
            scene["relations"].append((len(scene["entities"]) - 1, toks[i + 2] + "_of", anchor_))
            trace.append("understand: 'on its %s' -> entity %d %s of entity %d" % (toks[i + 2], len(scene["entities"]) - 1, toks[i + 2], anchor_))
            if pending_rel == "next_to" and pending_phrase[:1] == ("with",):
                pending_rel = None
            i += 3
            continue
        if scene["entities"] and last_noun_end == i:
            vm = next(((ph, r) for ph, r in VERB_RELATIONS if tuple(toks[i:i + len(ph)]) == ph), None)
            if vm:
                pending_rel, rel_subject = vm[1], len(scene["entities"]) - 1
                pending_phrase = vm[0]
                if vm[1] in ("on", "next_to", "under", "behind") and scene["entities"][-1].get("_held_by") is not None:
                    rel_subject = scene["entities"][-1]["_held_by"]   # rule: "holds a cup and sits on a bench": the holder sits
                trace.append("understand: verb '%s' -> %s" % (" ".join(vm[0]), vm[1]))
                i += len(vm[0])
                continue
        # rule: hair colour words ("blonde hair", "a redhead", "grey-haired") go to the last person-like entity
        HAIR = {"blonde": "blonde", "blond": "blonde", "brunette": "brown", "redhead": "red", "ginger": "red",
                "auburn": "red", "silver": "gray", "gray": "gray", "grey": "gray", "white": "white", "black": "black",
                "brown": "brown", "red": "red", "pink": "pink", "blue": "blue", "purple": "purple", "green": "green",
                "orange": "orange", "golden": "blonde", "yellow": "blonde"}
        # rule: a full hair phrase ("long orange hair", "short curly black hair", "long-haired") sets colour AND length/texture
        if t in HAIR or t in HAIR_ADJ:
            j, hcol, hlen = i, None, None
            while j < n and j - i < 5 and (toks[j] in HAIR or toks[j] in HAIR_ADJ or toks[j] in COLOR_SHADES or toks[j] == "and"):
                if toks[j] in HAIR:
                    hcol = HAIR[toks[j]]
                elif HAIR_ADJ.get(toks[j]) and not hlen:
                    hlen = HAIR_ADJ[toks[j]]
                j += 1
            if j < n and toks[j] in ("hair", "haired", "hairs", "hairdo", "hairstyle") and not match_noun(toks, j, fallback=False)[0] and (hcol or hlen or j > i):
                if hcol is None and any(w in ("dark",) for w in toks[i:j]):
                    hcol = "black"     # rule: "dark hair" = black, "light/pale hair" = blonde
                elif hcol is None and any(w in ("light", "pale") for w in toks[i:j]):
                    hcol = "blonde"
                owner = _owner(scene, toks, i, j + 1)
                if owner is not None:
                    if hcol:
                        owner["hair"] = hcol
                    if hlen:
                        _attrs(owner)["hair_len"] = hlen
                else:
                    if hcol:
                        mods["hair"] = hcol
                    if hlen:
                        mods.setdefault("attrs", {})["hair_len"] = hlen
                trace.append("understand: hair phrase '%s' -> colour %s, style %s" % (" ".join(toks[i:j + 1]), hcol, hlen))
                if pending_rel == "next_to" and pending_phrase[:1] == ("with",):
                    pending_rel = None
                i = j + 1
                attr_end = i
                continue
        # rule: body parts after "with" / "has" / "its" are attributes of their owner ("a cat with black ears", "brown eyes",
        # "dark skin", "an eye patch"), never new objects; their colour must not leak onto the next noun
        if scene["entities"]:
            j, pc, padj = i, None, []
            while j < n and j - i < 4 and (toks[j] in COLORS or toks[j] in COLOR_SHADES or toks[j] in PART_ADJ or toks[j] in HAIR
                                           or toks[j] in NUMBERS or toks[j].isdigit() or toks[j] in ("its", "his", "her", "their", "and")):
                if toks[j] in COLORS:
                    pc = toks[j]
                elif toks[j] in PART_ADJ or toks[j] in COLOR_SHADES:
                    padj.append(toks[j])
                j += 1
            patch = toks[j:j + 2] == ["eye", "patch"] or (j < n and toks[j] in ("eyepatch", "eyepatches"))
            part = "eyepatch" if patch else (BODY_PARTS.get(toks[j]) if j < n else None)
            ctx_ok = (pending_rel == "next_to" and pending_phrase[:1] == ("with",)) or attr_end in (i, i - 1) or last_noun_end == i \
                or (i > 0 and toks[i - 1] in ("with", "has", "have", "its", "his", "her", "their", "and", "of")) or toks[i] in ("its", "his", "her", "their")
            if part == "door" and _language.ct("ct_door"):
                _down = _owner(scene, toks, i, j + 1, pre_ok=False) or scene["entities"][-1]
                if CONCEPTS.get(_down["concept"], {}).get("setting") == "room" and _down["concept"] not in DOOR_OWNERS:
                    # wave 19 (content, bug fix, default on; copy_room G4): "a window and a door" - a window, lamp or bed has no
                    # door of its own, so the door is an object on the wall (it was dropped as a feature of the window)
                    part = None
            if part and ctx_ok and not (j + 1 < n and toks[j + 1] == "of") and (not match_noun(toks, j, fallback=False)[0] or (
                    toks[j] in OBJECT_PARTS and not _is_wearer(scene["entities"][-1]) and (pc or len(toks[i:j]) > 0 or ctx_ok))):
                # (an object's own part word wins over a same-named concept: "a fan with brown blades" are not swords)
                owner = _owner(scene, toks, i, j + 1, pre_ok=False) or scene["entities"][-1]
                a = _attrs(owner)
                if part == "eyepatch":
                    a["face"] = "eyepatch"
                elif part == "skin":
                    sk = next((SKIN_WORDS[w] for w in toks[i:j] if w in SKIN_WORDS), None)
                    if sk:
                        a["skin"] = sk
                elif part == "eyes" and pc:
                    a["eyes"] = pc
                else:
                    a.setdefault("parts", {})[part] = pc or (padj[-1] if padj else True)
                    cnt_ = next((NUMBERS[w] for w in toks[i:j] if w in NUMBERS and w not in ("a", "an")), None) or \
                        next((int(w) for w in toks[i:j] if w.isdigit() and int(w) < 50), None)
                    if cnt_:
                        a.setdefault("part_counts", {})[part] = cnt_
                trace.append("understand: '%s' is a feature of %s (%s), not an object" % (" ".join(toks[i:j + (2 if toks[j:j + 2] == ["eye", "patch"] else 1)]), owner["concept"], part))
                if pending_rel == "next_to" and pending_phrase[:1] == ("with",):
                    pending_rel = None
                i = j + (2 if toks[j:j + 2] == ["eye", "patch"] else 1)
                attr_end = i
                continue
        if t in ("blonde", "blond", "brunette", "redhead", "ginger"):
            if scene["entities"] and last_noun_end <= i:
                scene["entities"][-1]["hair"] = HAIR[t]
                trace.append("understand: hair %s -> entity %d" % (HAIR[t], len(scene["entities"]) - 1))
            else:
                mods["hair"] = HAIR[t]
            i += 2 if (i + 1 < n and toks[i + 1] in ("hair", "haired", "hairs")) else 1
            if t in ("redhead",) and not (scene["entities"] and last_noun_end <= i - 1):
                pass
            continue
        # rule: "with a beard" / "bearded" / "with a long white beard" -> beard on the last person
        if t in ("beard", "bearded", "beards", "moustache", "mustache", "goatee") and scene["entities"]:
            long_ = "long" in toks[max(0, i - 3):i]
            scene["entities"][-1]["beard"] = "long" if long_ else "short"
            if pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1:
                pending_rel = None
            trace.append("understand: beard on entity %d" % (len(scene["entities"]) - 1))
            i += 1
            continue
        if t == "bearded":
            mods["beard"] = "short"
            i += 1
            continue
        # rule: emotion words become a facial expression on the next / last creature
        EMO = {"smiling": "happy", "happy": "happy", "laughing": "laughing", "grinning": "happy", "joyful": "happy",
               "cheerful": "happy", "angry": "angry", "furious": "angry", "mad": "angry", "grumpy": "angry",
               "sad": "sad", "unhappy": "sad", "crying": "crying", "sobbing": "crying", "weeping": "crying",
               "surprised": "surprised", "shocked": "surprised", "shouting": "shouting", "screaming": "shouting",
               "yelling": "shouting", "scared": "scared", "frightened": "scared", "afraid": "scared"}
        if t in EMO:
            if scene["entities"] and last_noun_end <= i and last_noun_end >= i - 1:
                scene["entities"][-1]["expression"] = EMO[t]
            else:
                mods["expression"] = EMO[t]
            trace.append("understand: expression %s" % EMO[t])
            if i + 1 < n and toks[i + 1] in ("into", "in", "through") and scene["entities"] and t in ("shouting", "screaming", "yelling", "laughing"):
                # rule: "shouting into a microphone" = holding it
                pending_rel, rel_subject, pending_phrase = "holding", len(scene["entities"]) - 1, (t, toks[i + 1])
                i += 1
            i += 1
            continue
        # rule: "well" before an adjective is an adverb ("a well-dressed raccoon"), not a water well
        if t == "well" and i + 1 < n and toks[i + 1] in ("dressed", "lit", "known", "made", "kept", "fed", "groomed", "worn", "used", "built", "behaved"):
            i += 2
            continue
        # rule: "and one blue one" / "two green ones" = more of the last-named thing, in a new colour
        if t in ("one", "ones") and scene["entities"] and mods.get("color") and (i + 1 >= n or not match_noun(toks, i + 1)[0]):
            last = scene["entities"][-1]
            scene["entities"].append(dict(last, color=mods["color"], count=mods.get("count") or 1, color_explicit=True))
            trace.append("understand: '%s %s' -> another %s" % (mods["color"], t, last["concept"]))
            mods = {}
            i += 1
            continue
        # rule: negation ("no cars", "without a hat", "not a dog", "zero people") leaves that noun out
        if t in ("no", "without", "not", "zero", "never", "nor", "neither") and i + 1 < n:
            j = i + 1
            while j < n and (toks[j] in ("a", "an", "any", "the", "single") or toks[j] in COLORS or toks[j] in SIZES):
                j += 1
            nh, nl = match_noun(toks, j)
            if nh:
                scene.setdefault("negated", []).append(nh[0])
                trace.append("understand: negation -> no %s" % nh[0])
                i = j + nl
                continue
            i += 1
            continue
        # rule: material words ("wooden", "made of brick") give an entity a material
        if t == "made" and i + 2 < n and toks[i + 1] in ("of", "from", "out") and scene["entities"]:
            j = i + 2 if toks[i + 1] != "out" else i + 3
            while j < n and toks[j] in ("a", "an", "the", "some", "many", "lots"):
                j += 1
            mh_, ml_ = match_noun(toks, j)
            while mh_ and j + ml_ < n and match_noun(toks, j + ml_)[0] and not MATERIAL_WORDS.get(toks[j + ml_]):
                # rule: "made of flower petals": the last noun of a compound is the stuff (petals, not flower)
                j += ml_
                mh_, ml_ = match_noun(toks, j)
            if j < n and toks[j] in STUFF_COLOR:
                # rule: "made of rope / straw / yarn": stuff with no concept of its own tints the subject its colour
                scene["entities"][-1]["material"] = "tint|%d,%d,%d" % COLORS[STUFF_COLOR[toks[j]]]
                trace.append("understand: 'made of %s' -> tinted %s" % (toks[j], STUFF_COLOR[toks[j]]))
                i = j + 1
                continue
            if j < n and toks[j] in ("water", "fire", "flames", "clouds", "smoke", "light", "sand", "leaves", "flowers") or (mh_ and not MATERIAL_WORDS.get(toks[j])):
                # rule: "made of water / pancakes / flowers": tint the subject with that stuff's colour, don't draw it separately
                stuff = {"water": "water", "fire": "fire", "flames": "fire", "clouds": "cloudstuff", "smoke": "cloudstuff",
                         "light": "neon", "sand": "sand", "leaves": "leafy", "flowers": "rainbow"}.get(toks[j])
                if stuff is None and mh_:
                    dc = COLORS.get(mh_[1]) or CONCEPTS[mh_[0]].get("default_color") or (200, 150, 100)   # rule: the stuff's implied colour first (petals = pink)
                    stuff = "tint|%d,%d,%d" % tuple(int(v) for v in dc)
                scene["entities"][-1]["material"] = stuff
                trace.append("understand: 'made of %s' -> material %s" % (toks[j], stuff))
                i = j + max(1, ml_)
                continue
            if j < n and MATERIAL_WORDS.get(toks[j]):
                scene["entities"][-1]["material"] = MATERIAL_WORDS[toks[j]]
                trace.append("understand: 'made of %s' -> material %s" % (toks[j], MATERIAL_WORDS[toks[j]]))
                i = j + 1
                continue
        _mh, _ml = match_noun(toks, i, fallback=False)
        if MATERIAL_WORDS.get(t) and not (_mh and _ml >= 2) and t not in FLAVOR_COLORS and t not in ("gold", "golden", "silver") and i + 1 < n and (match_noun(toks, i + 1)[0] or toks[i + 1] in COLORS):
            mods["material"] = MATERIAL_WORDS[t]
            trace.append("understand: '%s' -> material %s" % (t, MATERIAL_WORDS[t]))
            i += 1
            continue
        # rule: quantity phrases ("a herd of", "a stack of") set the count of the next noun
        QUANT = {"herd": 4, "group": 3, "flock": 5, "pack": 4, "bunch": 4, "lot": 6, "lots": 6, "pile": 4, "stack": 3,
                 "row": 4, "crowd": 5, "family": 3, "pair": 2, "couple": 2, "dozen": 8, "handful": 3, "school": 5,
                 "swarm": 6, "line": 4, "set": 3, "number": 4, "collection": 4, "fleet": 4, "team": 4, "litter": 4}
        if t in ("family", "crowd", "team", "couple", "group") and i + 2 < n and toks[i + 1] == "of" and (toks[i + 2] in NUMBERS or toks[i + 2].isdigit()) \
                and "person" in CONCEPTS:
            # rule: "a family of four" = four people (the number belongs to the group, not to the next noun)
            cnt = NUMBERS.get(toks[i + 2]) or min(12, int(toks[i + 2]) if toks[i + 2].isdigit() else 3)
            scene["entities"].append({"concept": "person", "word": "person", "count": cnt, "color": None, "shade": 1.0,
                                      "size": 1.0, "pose": None, "facing": None, "color_explicit": False})
            trace.append("understand: '%s of %s' -> %d people" % (t, toks[i + 2], cnt))
            mods = {}
            i += 3
            last_noun_end = i
            continue
        if t in QUANT and i + 1 < n and toks[i + 1] == "of":
            nxt_hit, _ = match_noun(toks, i + 2)
            if not (t == "pair" and nxt_hit and nxt_hit[0] in ("skis", "sunglasses", "scissors", "shoe", "boot")):
                mods["count"] = QUANT[t]
                if t in ("stack", "pile"):
                    mods["stack"] = True
                trace.append("understand: '%s of' -> count %d" % (t, QUANT[t]))
            i += 2
            continue
        # rule: a pronoun after a relation points back at the previous other entity ("a dragon flying above it")
        if t in ("it", "them", "him", "her") and pending_rel is not None and rel_subject is not None and rel_subject > 0:
            scene["relations"].append((rel_subject, pending_rel, rel_subject - 1))
            trace.append("understand: pronoun '%s' -> entity %d" % (t, rel_subject - 1))
            pending_rel = None
            i += 1
            continue
        # rule: "with a ball stuck in it" / "a rhino in its flatbed": "in it" / "in its <part>" = inside the thing named before
        if t == "in" and i + 1 < n and toks[i + 1] in ("it", "its", "them", "their") and len(scene["entities"]) >= 2:
            a_, b_ = len(scene["entities"]) - 1, len(scene["entities"]) - 2
            scene["relations"].append((a_, "on", b_))
            trace.append("understand: 'in it' -> entity %d inside entity %d" % (a_, b_))
            i += 2
            if i < n and toks[i - 1] == "its" and not match_noun(toks, i)[0]:
                i += 1
            continue
        # rule: "on the left" / "on the right" / "in the middle" (no "of") pin the last entity to that side of the frame
        if t in ("on", "in", "at") and i + 2 < n + 1 and toks[i + 1:i + 2] == ["the"] and i + 2 < n and toks[i + 2] in ("left", "right", "middle", "center", "centre") \
                and not (i + 3 < n and toks[i + 3] == "of") and scene["entities"]:
            side = {"middle": "center", "centre": "center"}.get(toks[i + 2], toks[i + 2])
            scene["entities"][-1]["side"] = side
            trace.append("understand: '%s the %s' -> entity %d on the %s" % (t, toks[i + 2], len(scene["entities"]) - 1, side))
            i += 3
            continue
        # rule: "in the background" / "in the distance" / "far away" push back the entity named just before;
        # "in the foreground" brings it forward
        if t in ("in", "far") and scene["entities"] and (toks[i:i + 3] in (["in", "the", "background"], ["in", "the", "distance"]) or toks[i:i + 2] == ["far", "away"] or toks[i:i + 3] == ["in", "the", "foreground"]):
            fg = toks[i:i + 3] == ["in", "the", "foreground"]
            ln_ = 2 if toks[i] == "far" else 3
            if scene["entities"]:
                scene["entities"][-1]["depth"] = "near" if fg else "far"
                trace.append("understand: entity %d -> %s" % (len(scene["entities"]) - 1, "foreground" if fg else "background"))
            elif not fg:
                scene["distance"] = "far"
            i += ln_
            continue
        # rule: "on the wall" hangs the subject on the back wall
        if t == "on" and toks[i + 1:i + 3] in (["the", "wall"], ["a", "wall"]) and scene["entities"] and scene["entities"][-1]["concept"] != "wall":
            scene["entities"][-1]["wall"] = True
            if scene["place"] is None:
                scene["place"] = "room"
            trace.append("understand: 'on the wall' -> entity %d hangs on the wall" % (len(scene["entities"]) - 1))
            i += 3
            continue
        # rule: "the keys of a piano" / "the eye of Jupiter": a part of something = a close-up of that thing
        PART_WORDS = {"key", "keys", "eye", "eyes", "face", "wheel", "wheels", "petals", "petal", "leaf", "leaves", "door",
                      "roof", "wing", "wings", "tail", "head", "paw", "paws", "screen", "window", "windows", "handle",
                      "surface", "top", "inside", "interior", "detail", "details", "texture", "fur", "feathers", "scales"}
        if t == "of" and scene["entities"] and last_noun_end == i and scene["entities"][-1]["word"] in PART_WORDS and i + 1 < n:
            j = i + 1
            while j < n and toks[j] in ("a", "an", "the", "planet"):
                j += 1
            if j < n and match_noun(toks, j)[0]:
                gone = scene["entities"].pop()
                scene["framing"] = "close"
                trace.append("understand: '%s of ...' is a part -> close-up of the whole" % gone["word"])
                i = j
                continue
        # rule: "<container> of <contents>" is one object; contents give its colour ("a glass of red wine")
        if t == "of" and scene["entities"] and last_noun_end == i:
            j = i + 1
            col = None
            while j < n and (toks[j] in COLORS or toks[j] in COLOR_SHADES or toks[j] in ("hot", "cold", "fresh", "iced")):
                col = toks[j] if toks[j] in COLORS else col
                j += 1
            (h2, l2) = match_noun(toks, j)
            word2 = " ".join(toks[j:j + l2]) if h2 else (toks[j] if j < n else "")
            prev = scene["entities"][-1]
            ovf = CONCEPTS.get(h2[0], {}).get("open_vocab", {}).get("family") if h2 else None
            if ovf in ("dish", "drink") and prev["concept"] in ("bowl", "plate", "cup", "mug", "teacup", "coffee cup", "pot", "cooking pot", "dish", "tray"):
                # rule: "a bowl of soup" / "a cup of espresso": a dish / drink family model already includes its vessel,
                # so the contents become the object
                trace.append("understand: '%s of %s' -> the %s (dish family, vessel included)" % (prev["word"], word2, h2[0]))
                prev["concept"], prev["word"] = h2[0], word2
                if col and prev.get("color") is None:
                    prev["color"] = col
                i = j + max(1, l2)
                last_noun_end = i
                continue
            if prev["concept"] not in ("person",) and (h2 or word2 in FLAVOR_COLORS or word2 in ("wine", "water", "coffee", "tea", "milk", "juice", "soup", "flowers", "fruit")):
                if prev.get("color") is None:
                    prev["color"] = col or FLAVOR_COLORS.get(word2) or ({"wine": "red"}.get(word2) if not col else col)
                trace.append("understand: '%s of %s' -> one %s" % (prev["word"], word2, prev["concept"]))
                i = j + max(1, l2)
                last_noun_end = i
                continue
        # rule: "gives an apple TO a squirrel" / "pouring milk INTO a cup": the giver turns to the receiver
        if t in ("to", "into", "towards") and give_actor is not None and last_noun_end == i and pending_rel is None:
            pending_rel, rel_subject, pending_phrase = "toward", give_actor, (t,)
            give_actor = None
            trace.append("understand: '%s' after a given / poured thing -> giver faces the receiver" % t)
            i += 1
            continue
        # rule: "giving a lecture / speech" = standing at a podium; "a robot cooking" = holding a frying pan (implied props)
        if t in ("giving", "delivering", "gives", "delivers", "presenting") and scene["entities"]:
            j = i + 1
            while j < n and j - i < 4 and toks[j] not in LECTURE_WORDS and not match_noun(toks, j)[0]:
                j += 1   # "giving a long campaign speech"
            if j < n and toks[j] in LECTURE_WORDS:
                actor = _actor(scene)
                if "podium" in CONCEPTS and not any(e["concept"] == "podium" for e in scene["entities"]):
                    deferred.append(({"concept": "podium", "word": "podium", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                      "pose": None, "facing": None, "color_explicit": False}, "next_to", actor))
                _attrs(scene["entities"][actor])["action"] = "lecture"
                scene.setdefault("actions", []).append({"subject": actor, "verb": "lecture", "object": None})
                trace.append("understand: '%s a %s' -> standing at a podium" % (t, toks[j]))
                i = j + 1
                if i + 1 < n and toks[i] == "hall":
                    i += 1
                continue
        if t in IMPLIED_PROPS and scene["entities"] and (last_noun_end >= i - 2 or scene["entities"][-1].get("_held_by") is not None) \
                and _is_wearer(scene["entities"][_actor(scene)]):
            j = i + 1
            while j < n and toks[j] in ("a", "an", "the", "some", "his", "her", "their"):
                j += 1
            prop, prel = IMPLIED_PROPS[t]
            while j < n and j - i < 5 and not match_noun(toks, j)[0] and toks[j] not in ("in", "on", "at", "with", "while", "and", "next", "near", "by", "under"):
                j += 1   # rule: "reading a large open book": adjectives before the object don't hide it
            if not (j < n and match_noun(toks, j)[0] and toks[j] not in SETTINGS) and prop in CONCEPTS \
                    and not any(e["concept"] == prop for e in scene["entities"]):
                actor = _actor(scene)
                deferred.append(({"concept": prop, "word": prop, "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                                  "pose": None, "facing": None, "color_explicit": False}, prel, actor))
                _attrs(scene["entities"][actor])["action"] = t
                scene.setdefault("actions", []).append({"subject": actor, "verb": t, "object": None})
                trace.append("understand: '%s' implies a %s" % (t, prop))
                i += 1
                continue
        # rule: "in the shape of X" / "shaped like X": see SHAPE_PHRASES
        sp_ = next((ph for ph in sorted(SHAPE_PHRASES, key=len, reverse=True) if tuple(toks[i:i + len(ph)]) == ph), None)
        if sp_ and sp_[0] in ("looks", "look", "looking", "resembling", "resembles", "that") and not (last_noun_end in (i, i - 1) or attr_end == i):
            sp_ = None   # rule: "looks like" only reshapes the noun right before it
        if sp_ and scene["entities"]:
            j = i + len(sp_)
            while j < n and toks[j] in ("a", "an", "the", "giant", "big", "huge", "small", "little"):
                j += 1
            th, tl = match_noun(toks, j)
            subj = scene["entities"][-1]
            if "alias" in subj:
                subj = scene["entities"][subj["alias"]]   # "the icons look like pandas": reshape the thing referred to
            tw = toks[j] if j < n else ""
            stuff = AMORPHOUS.get(subj["concept"], "") if subj["concept"] in AMORPHOUS else ("glass" if subj["word"] in JELLY_WORDS else "")
            if subj["word"] in JELLY_WORDS and subj.get("color") in COLORS:
                stuff = "tint|%d,%d,%d" % COLORS[subj["color"]]   # rule: coloured jello keeps its colour all over (skin included)
            if th and (stuff != "" or subj["word"] in JELLY_WORDS):
                # rule: shapeless stuff (cloud, jello, cake, smoke) takes the form of X, keeping its own stuff / colour
                old_c = subj["concept"]
                if stuff == "keep":
                    stuff = None   # rule: an emoji / icon that looks like X is simply X (no tint)
                elif not subj.get("color") and stuff in (None, ""):
                    dc = CONCEPTS[old_c].get("default_color") or (200, 150, 100)
                    stuff = "tint|%d,%d,%d" % tuple(int(v) for v in dc)
                subj.update(concept=th[0], word=" ".join(toks[j:j + tl]), material=stuff or subj.get("material"))
                _attrs(subj)["shape_of"] = old_c
                if CONCEPTS[old_c].get("flying") or CONCEPTS[old_c].get("setting") == "sky":
                    subj["pose"] = "flying"   # rule: a cloud shaped like X is still up in the sky
                    if not scene.get("place"):
                        scene["place"] = "sky"
                trace.append("understand: %s in the shape of %s -> a %s made of %s" % (old_c, th[0], th[0], stuff or old_c))
            elif tw in SHAPE_WORDS or th:
                # rule: a solid thing keeps its kind, gets the shape as an attribute and the shape-giver's colour
                _attrs(subj)["shape"] = tw if tw in SHAPE_WORDS else th[0]
                if th and tw not in SHAPE_WORDS and not subj.get("color") and not subj.get("material"):
                    dc = COLORS.get(th[1]) or CONCEPTS[th[0]].get("default_color")
                    if dc:
                        subj["material"] = "tint|%d,%d,%d" % tuple(int(v) for v in dc)
                trace.append("understand: %s shaped like %s (attribute)" % (subj["concept"], _attrs(subj)["shape"]))
            i = j + max(1, tl)
            last_noun_end = i
            continue
        # rule: body garments (see GARMENTS) are absorbed into their wearer
        g_role, gj = None, i
        if t in COSTUME_ROLES and i + 1 < n and toks[i + 1] in GARMENTS and GARMENTS[toks[i + 1]][0] in ("costume", "uniform", "outfit", "suit", "robe", "dress"):
            g_role, gj = COSTUME_ROLES[t], i + 1
        gw = " ".join(toks[gj:gj + 2]) if " ".join(toks[gj:gj + 2]) in GARMENTS else (toks[gj] if toks[gj] in GARMENTS else None)
        if not gw and pending_rel == "wearing" and pending_phrase[:1] in (("dressed",), ("costumed",), ("disguised",)) and t in COSTUME_ROLES:
            g_role, gw = COSTUME_ROLES[t], "costume"   # rule: "dressed as a pirate" = in a pirate costume (not a second figure)
        wearer = None
        if gw and scene["entities"]:
            if pending_rel in ("wearing", "in_a") and rel_subject is not None:
                wearer = rel_subject
            elif pending_rel in ("next_to", "on") and pending_phrase[:1] in (("with",), ("in",)) and rel_subject is not None:
                wearer = rel_subject
            elif pending_rel is None:
                if last_rel and last_rel[1] in ("wearing", "in_a") and _is_wearer(scene["entities"][last_rel[0]]):
                    wearer = last_rel[0]
                else:
                    cand = _owner(scene, toks, i, gj + len(gw.split()), pre_ok=False)
                    wearer = scene["entities"].index(cand) if cand is not None and _is_wearer(cand) else None
            if wearer is not None and not _is_wearer(scene["entities"][wearer]):
                wearer = None
        if gw and wearer is not None:
            kind, slot = GARMENTS[gw]
            lo = max(last_noun_end, attr_end, 0, i - 4)
            look = toks[lo:i]
            adjs = [GARMENT_ADJ[w] for w in look if w in GARMENT_ADJ]
            col = mods.get("color") or next((w for w in reversed(look) if w in COLORS), None)
            mat = mods.get("material") or next((MATERIAL_WORDS[w] for w in look if MATERIAL_WORDS.get(w)), None)
            if g_role is None:
                g_role = next((COSTUME_ROLES[a] for a in adjs if a in COSTUME_ROLES), None) if kind in ("costume", "uniform", "outfit", "suit") else None
            if kind == "outfit" and "suit" in adjs:
                kind = "suit"
            if kind == "dress" and ("gown" in adjs or "long" in adjs):
                kind = "gown"
            if "sport" in adjs and kind in ("outfit", "shirt", "suit", "uniform"):
                kind = "sportswear"
            if "denim" in adjs:
                col = col or "blue"
            if mat == "leather" and not col:
                col_def = "black"
            else:
                col_def = None
            ent = scene["entities"][wearer]
            garment = {"kind": kind, "slot": slot, "word": gw, "color": col, "material": mat, "role": g_role,
                       "adj": [a for a in adjs if a not in ("long",)]}
            a = _attrs(ent)
            a.setdefault("outfit", []).append(garment)
            if g_role:
                a["role"] = g_role
            if ent["concept"] in ("person", "statue", "scarecrow", "ghost"):
                # rule: a person's top / outer / full garment colour is the person's colour (the outfit carries it)
                if slot != "bottom" and col and not ent.get("color_explicit"):
                    ent["color"], ent["color_explicit"] = col, True
            elif slot != "bottom":
                # rule: an animal (or robot) in clothes wears a shirt-shaped garment in the garment's colour
                wc = col or (ROLE_COLOR.get(g_role) if g_role else None) or GARMENT_DEFAULT_COLOR.get(kind) or col_def
                if "t shirt" in CONCEPTS and not any(d[2] == wearer and d[0]["concept"] == "t shirt" for d in deferred):
                    deferred.append(({"concept": "t shirt", "word": gw, "count": 1, "color": wc, "shade": mods.get("shade", 1.0),
                                      "size": 1.0, "pose": None, "facing": None, "color_explicit": bool(col),
                                      "material": mat if mat in ("leather", "fur", "metal") else None, "_worn": True}, "wearing", wearer))
            trace.append("understand: garment '%s' (%s, colour %s, material %s%s) worn by entity %d" %
                         (" ".join(toks[i:gj + len(gw.split())]), kind, col, mat, ", role " + g_role if g_role else "", wearer))
            scene["unknown"] = [u for u in scene["unknown"] if u not in look]
            mods = {}
            last_rel = (wearer, "wearing")
            pending_rel = None
            i = gj + (1 if gw == "costume" and gj == i and toks[i] != "costume" else len(gw.split()))
            last_noun_end = attr_end = i
            chain_end = i
            continue
        # nouns first, so "hot dog" beats "hot" and "dining table" beats "table" as a setting
        (hit, ln) = match_noun(toks, i)
        # rule: "diamond-shaped sign" / "heart shaped balloon": the noun before "shaped" only describes the next noun
        if hit and i + ln < n and toks[i + ln] in ("shaped", "shape", "like") and toks[i + ln] != "like":
            trace.append("understand: '%s-shaped' describes the next noun" % " ".join(toks[i:i + ln]))
            i += ln + 1
            continue
        # rule: parts named after "with" ("a fan with four blades", "a car with yellow wheels") describe the last thing
        PARTS = {"blade", "blades", "wheel", "wheels", "wing", "wings", "leg", "legs", "window", "windows", "door", "doors",
                 "eye", "eyes", "ear", "ears", "horn", "horns", "tail", "tails", "handle", "handles", "roof", "sail", "sails",
                 "petal", "petals", "button", "buttons", "tire", "tires", "rims", "keys", "strings", "spokes", "fins", "paws",
                 "teeth", "antlers", "feathers", "branches", "spikes", "scales"}
        if hit and toks[i] in PARTS and scene["entities"] and pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1 \
                and pending_phrase[:1] == ("with",):   # rule: only "with <part>" is a part ("next to a door" is a door)
            pending_rel = None
            trace.append("understand: '%s' are parts of entity %d, not new objects" % (toks[i], len(scene["entities"]) - 1))
            mods = {}
            i += ln
            continue
        # rule: "crane" near bird words is the bird
        if hit and toks[i] in ("crane", "cranes") and any(w in toks for w in ("flying", "bird", "birds", "lake", "pond", "wings", "marsh", "river")) and "stork" in CONCEPTS:
            hit = ("stork", None, toks[i] == "cranes")
        # "octopus underwater" locates the animal. Unlike "pine forest",
        # the second word is an adverb and the subject must survive.
        if hit and i + ln < n and toks[i + ln] in SETTINGS and SETTINGS[toks[i + ln]][0] == "place" and not match_noun(toks, i + ln, fallback=False)[0] \
                and not (toks[i + ln] == "underwater" and _language.on("underwater")) \
                and not (toks[i + ln] in ("inside", "outside", "indoors", "outdoors") and _language.on("inside")) \
                and not (hit[0] in ("windmill", "wind turbine", "cow", "sheep", "horse", "chicken", "pig", "tent", "house", "boat") and toks[i + ln] in ("farm", "field", "camp", "village", "harbor", "marina")):
            if hit[0] in ("flower",):
                scene["flower_field"] = mods.get("color") or hit[1] or "mixed"
            elif hit[0] in ("pine", "tree") and toks[i + ln] in ("forest", "woods"):
                pass
            trace.append("understand: '%s %s' -> describes the place" % (" ".join(toks[i:i + ln]), toks[i + ln]))
            mods = {k: v for k, v in mods.items() if k != "color"}
            i += ln
            continue
        # rule: a colour word that is also a noun ("orange") is a colour when another noun follows it
        if hit and ln == 1 and t in COLORS:
            nxt = i + 1
            while nxt < n and (toks[nxt] in SIZES or toks[nxt] in COLORS or toks[nxt] in COLOR_SHADES):
                nxt += 1
            if nxt < n and match_noun(toks, nxt)[0]:
                hit = None
        # rule: a noun directly followed by another noun modifies it ("chocolate ice cream", "apple tree"):
        # for foods it gives a flavour colour, otherwise it is dropped
        if hit and i + ln < n:
            nxt_hit, nln = match_noun(toks, i + ln)
            if nxt_hit and nxt_hit[0] == hit[0]:
                # rule: two nouns for the same thing in a row ("smiley face emoji", "planet jupiter") are one thing
                # keep the more specific word: "planet jupiter" -> "jupiter", "corgi puppy" -> "corgi"
                second = " ".join(toks[i + ln:i + ln + nln])
                if second == nxt_hit[0] or second in ("puppy", "pup", "kitten", "kitty", "baby", "cub", "puppies", "kittens"):
                    toks = toks[:i + ln] + toks[i + ln + nln:]
                else:
                    toks = toks[:i] + toks[i + ln:]
                n = len(toks)
                hit, ln = match_noun(toks, i)
                trace.append("understand: merged repeated noun for %s" % hit[0])
                nxt_hit = None
            if nxt_hit and nxt_hit[0] != hit[0] and not (nxt_hit[2] and not hit[2]):
                head = CONCEPTS[nxt_hit[0]]
                word = " ".join(toks[i:i + ln])
                if head["setting"] == "table" and word in FLAVOR_COLORS and "color" not in mods:
                    mods["color"] = FLAVOR_COLORS[word]
                trace.append("understand: '%s' modifies '%s'" % (word, " ".join(toks[i + ln:i + ln + nln])))
                i += ln
                continue
        if hit and not (t in SETTINGS and ln == 1 and scene["entities"] and pending_rel is None and toks[i - 1] in ("in", "at", "on", "the")):
            concept, implied_color, plural = hit
            # rule: "mouse" is the animal unless the prompt is about computers
            if concept == "computer mouse" and toks[i] in ("mouse", "mice") and "field mouse" in CONCEPTS and not any(
                    w in toks for w in ("computer", "keyboard", "laptop", "desk", "office", "pc", "monitor", "screen", "cursor", "click")):
                concept = "field mouse"
                trace.append("understand: 'mouse' without computer context -> field mouse")
            count = mods.get("count")
            GROUPS = {"family": 3, "crowd": 5, "couple": 2, "friends": 3, "group": 3, "herd": 4, "flock": 5,
                      "pack": 4, "team": 4, "families": 6, "crowds": 7}
            gw = " ".join(toks[i:i + ln])
            if gw in GROUPS and (count is None or count == 1):   # rule: group nouns imply a count ("a family" = 3)
                count = GROUPS[gw]
            if count is None:
                count = 2 if plural else 1
                if plural:
                    trace.append("understand: plural '%s' with no number -> 2" % " ".join(toks[i:i + ln]))
            color = mods.get("color") or implied_color
            color_explicit = bool(mods.get("color"))
            ent = {"concept": concept, "word": " ".join(toks[i:i + ln]), "count": count, "color": color,
                   "shade": mods.get("shade", 1.0), "size": mods.get("size", 1.0), "pose": mods.get("pose"),
                   "facing": None, "stack": mods.get("stack", False), "material": mods.get("material"),
                   "color2": mods.get("color2"), "pattern": mods.get("pattern"), "hair": mods.get("hair"), "beard": mods.get("beard"), "expression": mods.get("expression"),
                   "color_explicit": color_explicit}
            if mods.get("attrs"):
                ent["attrs"] = dict(mods["attrs"])
            if ent["word"] in JELLY_WORDS and not ent["material"]:
                ent["material"] = "glass"   # rule: jello / jelly is a translucent, glassy dessert in its colour
            # rule: "the <noun>" naming something already in the scene is that same thing (coreference across sentences:
            # "A raccoon wearing a hat. The raccoon is holding a bag." = one raccoon)
            k_ = i - 1
            while k_ >= 0 and (toks[k_] in COLORS or toks[k_] in COLOR_SHADES or toks[k_] in SIZES):
                k_ -= 1
            if k_ >= 0 and toks[k_] in ("the", "this", "that", "these", "those") and mods.get("count") is None:
                prev_ = [k for k, e in enumerate(scene["entities"]) if e["concept"] == concept and "alias" not in e]
                if prev_:
                    ent["alias"] = prev_[-1]
                    ent["count"] = scene["entities"][prev_[-1]]["count"]
                    trace.append("understand: 'the %s' refers back to entity %d" % (ent["word"], prev_[-1]))
            scene["entities"].append(ent)
            idx = len(scene["entities"]) - 1
            if not match_noun(toks, i, fallback=False)[0]:
                trace.append("understand: '%s' is not a concept -> drawn as nearest lookalike %s" % (ent["word"], concept))
            trace.append("understand: entity %d = %s x%d color=%s size=%.2f pose=%s" %
                         (idx, concept, count, color, ent["size"], ent["pose"]))
            gap_ = toks[chain_end:i] if chain_end is not None else []
            if pending_rel is None and last_rel and last_rel[1] in ("wearing", "holding") and i >= 2 and (
                    ("and" in toks[max(0, i - 4):i] and scene["relations"] and scene["relations"][-1][2] == idx - 1)
                    # rule: a list after "wearing" lost its commas ("glasses, white t-shirt and a hat"): a wearable right after
                    # the last worn thing continues the list
                    or (chain_end is not None and len(gap_) <= 4 and last_rel[1] == "wearing" and concept in WEARABLE_CONCEPTS
                        and all(w in ("and", "a", "an", "the", "with", "his", "her", "their") or w in COLORS or w in COLOR_SHADES
                                or w in SIZES or w in MATERIAL_WORDS or w in GARMENT_ADJ or w in scene["unknown"] for w in gap_))):
                # rule: "wearing a bowtie and a party hat" - the and-list continues the same relation
                scene["relations"].append((last_rel[0], last_rel[1], idx))
                ent["_held_by"] = last_rel[0]
                ent["_worn"] = last_rel[1] == "wearing"
                chain_end = i + ln
                trace.append("understand: '%s' also applies to entity %d" % (last_rel[1], idx))
            if concept in WEARABLE_CONCEPTS and concept != "handbag" and scene["entities"][:-1]:
                if pending_rel == "next_to" and pending_phrase[:1] == ("with",) and _is_wearer(scene["entities"][rel_subject]):
                    pending_rel = "wearing"   # rule: "a woman with sunglasses" = wearing them
                elif pending_rel is None and attr_end >= i - 3 and attr_end > 0 and all(w in ("and", "a", "an", "some") or w in COLORS for w in toks[attr_end:i]):
                    own_ = _owner(scene, toks, attr_end, i, pre_ok=False)
                    if own_ is not None and _is_wearer(own_) and own_ is not ent:
                        pending_rel, rel_subject, pending_phrase = "wearing", scene["entities"].index(own_), ("with",)
                        group_start = rel_subject   # rule: "with long curly hair and sunglasses": the list after "with" continues
            if pending_rel == "next_to" and pending_phrase[:1] == ("with",) and scene["entities"][rel_subject]["concept"] == "person" \
                    and rel_subject == idx - 1 and not CONCEPTS[concept].get("animal") and CONCEPTS[concept]["height"] < .8 \
                    and concept not in WEARABLE_CONCEPTS and concept != "person":
                pending_rel = "holding"   # rule: "a man with a puppet / an umbrella": a person "with" a small thing holds it
            if pending_rel == "contains" and plural and mods.get("count") is None:
                ent["count"] = max(ent["count"], 4)   # rule: "a bowl full of cherries" = several of them
            if pending_rel == "driving":
                # rule: "a dog driving a red truck": sits in the vehicle (scene["actions"] tells layout who drives)
                scene.setdefault("actions", []).append({"subject": rel_subject, "verb": "drive", "object": idx})
                if scene["entities"][rel_subject].get("pose") is None:
                    scene["entities"][rel_subject]["pose"] = "sitting"
                _attrs(scene["entities"][rel_subject])["action"] = "drive"
                pending_rel = "in_a"
                group_start = rel_subject
            elif pending_rel is not None and pending_phrase and pending_phrase[0] not in ("with", "in", "on", "at", "by", "near", "next", "under",
                                                                                       "above", "behind", "below", "beside", "over", "to", "left", "right", "inside", "into", "towards"):
                scene.setdefault("actions", []).append({"subject": rel_subject, "verb": " ".join(pending_phrase), "object": idx})
            if pending_rel in ("holding", "wearing", "in_a"):
                ent["_held_by"] = rel_subject
                if pending_rel == "wearing" or (pending_rel == "in_a" and concept in WEARABLE_CONCEPTS):
                    ent["_worn"] = True
                chain_end = i + ln
                if pending_rel == "holding" and pending_phrase[:1] and pending_phrase[0] in ("giving", "gives", "handing", "hands", "passing", "passes",
                                                                                        "offering", "offers", "serving", "serves", "pouring", "pours"):
                    give_actor = rel_subject
            if pending_rel is not None:
                last_rel = (rel_subject, pending_rel)
                # rule: "a dog and a cat under a tree" -> the whole and-group before the relation gets it
                # rule: a relation from an earlier entity than the current and-group ("a dog chasing a cat under a tree":
                # the cat is under the tree) applies to that entity alone
                for k in (range(group_start, rel_subject + 1) if group_start <= rel_subject else [rel_subject]):
                    scene["relations"].append((k, pending_rel, idx))
                    if k != rel_subject:
                        trace.append("understand: relation %s also applies to entity %d (and-group)" % (pending_rel, k))
                pending_rel = None
                group_start = idx + 1
            mods = {}
            i += ln
            last_noun_end = i
            continue
        matched = None
        for phrase, rel in RELATIONS:
            if tuple(toks[i:i + len(phrase)]) == phrase:
                matched = (phrase, rel)
                break
        if matched:
            phrase, rel = matched
            j = i + len(phrase)
            while j < n and toks[j] in ("the", "a", "an", "some", "middle", "his", "her", "their"):
                j += 1
            # rule: "on the beach" / "in the snow" / "at night" are settings, not object relations
            if j < n and toks[j] in SETTINGS and not match_noun(toks, j)[0] and not (toks[j] == "moon" and phrase[0] != "on" and "full moon" in CONCEPTS):
                k, v = SETTINGS[toks[j]]
                scene[k] = v
                trace.append("understand: '%s %s' -> setting %s=%s" % (" ".join(phrase), toks[j], k, v))
                i = j + 1
                continue
            if rel in ("in", "at"):
                # "a cat in a box" style containment is treated as 'on' when the next word is an object
                gj = j
                while gj < n and gj - j < 4 and (toks[gj] in COLORS or toks[gj] in COLOR_SHADES or toks[gj] in GARMENT_ADJ
                                                 or toks[gj] in MATERIAL_WORDS or toks[gj] in COSTUME_ROLES):
                    gj += 1
                if rel == "in" and scene["entities"] and ((toks[gj] if gj < n else "") in GARMENTS or " ".join(toks[gj:gj + 2]) in GARMENTS):
                    # rule: "in his red jacket" / "in jeans" = wearing it
                    pending_rel, rel_subject, pending_phrase = "wearing", len(scene["entities"]) - 1, phrase
                    i += len(phrase)
                    continue
                if j < n and match_noun(toks, j)[0] and scene["entities"]:
                    pending_rel, rel_subject = ("on" if rel == "in" else "next_to"), len(scene["entities"]) - 1   # rule: "at a blackboard" = beside it
                    pending_phrase = phrase
                    if scene["entities"][-1].get("_worn"):
                        rel_subject = scene["entities"][-1]["_held_by"]   # rule: "wearing a beret ... at a blackboard": the wearer is there
                    trace.append("understand: '%s <object>' -> on" % phrase[0])
                i += len(phrase)
                continue
            if scene["entities"]:
                pending_rel = rel
                pending_phrase = phrase
                rel_subject = len(scene["entities"]) - 1
                if phrase[0] == "with":
                    with_anchor = rel_subject
                if ((phrase[0] in POSES or phrase[0].endswith("ing")) and scene["entities"][-1].get("_held_by") is not None) \
                        or scene["entities"][-1].get("_worn"):
                    # rule: "shouting into a microphone while standing on a stump" / "wearing a hat and holding a cane":
                    # a verb after a held / worn thing (or any relation after a worn thing) belongs to its holder / wearer
                    rel_subject = scene["entities"][-1]["_held_by"]
                elif phrase[0].endswith("ing") and rel in ("holding", "uses", "toward", "wearing", "riding", "driving") and last_noun_end < i \
                        and not _is_wearer(scene["entities"][-1]):
                    # rule: "a wombat sits in a chair, while sipping a martini": a detached action verb belongs to the last
                    # creature, not to the furniture named just before it
                    cr_ = [k for k, e in enumerate(scene["entities"]) if _is_wearer(e) and not e.get("_worn")]
                    if cr_:
                        rel_subject = cr_[-1]
                if phrase[0] in FIGHT_VERBS and not (j < n and match_noun(toks, j)[0]):
                    # rule: "two chameleons fighting" (no object): the group faces each other
                    if scene["entities"][-1]["count"] > 1 or group_start < rel_subject:
                        scene["arrange"] = "facing"
                    for k in range(group_start, rel_subject + 1):
                        _attrs(scene["entities"][k])["action"] = "fight"
                    scene.setdefault("actions", []).append({"subject": rel_subject, "verb": phrase[0], "object": None})
                    trace.append("understand: '%s' with no object -> they face each other" % phrase[0])
                    pending_rel = None
                    i += len(phrase)
                    continue
                if phrase[0] in POSES and scene["entities"][rel_subject].get("pose") is None:
                    scene["entities"][rel_subject]["pose"] = POSES[phrase[0]]   # rule: "sleeping on" also sets the pose
                trace.append("understand: relation '%s' -> %s" % (" ".join(phrase), rel))
            i += len(phrase)
            continue
        if t == "and":
            i += 1
            continue
        if t in ("facing", "looking", "heading", "driving", "walking", "pointing", "turned", "flying", "swimming", "running") and i + 1 < n and toks[i + 1] in FACING and scene["entities"]:
            scene["entities"][-1]["facing"] = FACING[toks[i + 1]]
            trace.append("understand: facing %s -> entity %d" % (toks[i + 1], len(scene["entities"]) - 1))
            i += 2
            continue
        if t == "moon" and "full moon" in CONCEPTS and not any(e["concept"] in ("full moon", "crescent moon") for e in scene["entities"]) \
                and scene.get("place") != "moon" and i > 0 and toks[i - 1] in ("the", "a", "big", "giant", "huge", "bright", "red", "orange"):
            # rule: "a cow jumping over the moon" / "the moon with a smiling face": the moon is a thing in the sky
            if not any(w in toks for w in ("day", "daytime", "sunny", "noon", "afternoon", "morning")):
                scene["time"] = "night"
            scene["entities"].append({"concept": "full moon", "word": "moon", "count": 1, "color": mods.get("color"), "shade": 1.0,
                                      "size": 1.0, "pose": None, "facing": None, "color_explicit": bool(mods.get("color"))})
            if pending_rel is not None:
                scene["relations"].append((rel_subject, pending_rel, len(scene["entities"]) - 1))
                pending_rel = None
            mods = {}
            last_noun_end = i + 1
            i += 1
            continue
        if t in SETTINGS:
            k, v = SETTINGS[t]
            if mods.get("color") and i > 0 and toks[i - 1] in COLORS and _language.ct("ct_color"):
                # wave 19 (content, bug fix, default on; copy_land L15): "green mountains and white clouds" / "blue sky, sun and
                # clouds": a colour right before a setting noun is that setting's colour (scene["setting_colors"]), never the
                # next object's (it painted green clouds and blue clouds)
                scene.setdefault("setting_colors", {})[t] = mods.pop("color")
                mods.pop("color2", None)
                trace.append("understand: colour '%s' binds to the setting '%s'" % (scene["setting_colors"][t], t))
            # rule: a generic place word ("landscape", "scenery", "room") never overrides a specific one
            if k == "place" and scene.get("place") and t in ("landscape", "scenery", "room", "outdoors", "outside", "inside", "indoors", "hills"):
                i += 1
                continue
            if k == "place" and scene.get("place") == "snow" and v in ("field", "mountains") and i > 0 and t not in ("mountains", "mountain") \
                    and toks[i - 1] in ("snowy", "snow", "covered", "frozen", "wintry", "icy") and _language.on("snowy"):
                # night wave: "a snowy valley" / "a snow covered field": the snow is the look of that place; keep snow
                trace.append("understand: '%s %s' -> stays snow" % (toks[i - 1], t))
                i += 1
                continue
            scene[k] = v
            trace.append("understand: '%s' -> setting %s=%s" % (t, k, v))
            if mods.get("count") == 1 and any(x in ("a", "an") for x in toks[max(0, i - 3):i]) and _language.on("article"):
                mods.pop("count")   # night wave: "a street with lanterns": the article was the street's, not the lanterns'
            i += 1
            continue
        if t.isdigit():
            v_ = int(t)
            if v_ > 20:   # rule: "a 2017 Ford", "a 1997 Corvette", "F 150": years and model numbers are not counts
                i += 1
                continue
            mods["count"] = max(1, min(12, v_))
            i += 1
            continue
        if t in NUMBERS:
            if t == "one" and mods.get("color") and scene["entities"]:
                pass   # handled by the "one blue one" rule above
            if t in ("a", "an") and mods.get("count"):
                i += 1
                continue
            mods["count"] = NUMBERS[t]
            i += 1
            continue
        if t in COLORS:
            # rule: "black and white cat" / "blue and red stripes" = two colours: the second becomes a pattern
            if i + 2 < n and toks[i + 1] == "and" and toks[i + 2] in COLORS and not mods.get("color"):
                mods["color"], mods["color2"] = t, toks[i + 2]
                trace.append("understand: two colours %s + %s" % (t, toks[i + 2]))
                i += 3
                continue
            mods["color"] = t
            i += 1
            continue
        PATTERNS = {"striped": "stripes", "stripes": "stripes", "stripy": "stripes", "spotted": "spots", "spots": "spots",
                    "dotted": "spots", "dots": "spots", "polka": "spots", "checkered": "checks", "checkerboard": "checks",
                    "checked": "checks", "plaid": "checks", "tartan": "checks", "chequered": "checks"}
        if t in PATTERNS:
            if scene["entities"] and last_noun_end <= i and not (i + 1 < n and match_noun(toks, i + 1)[0]):
                # rule: a pattern word after its noun ("a zebra with blue and red stripes") applies to that noun
                e = scene["entities"][-1]
                e["pattern"] = PATTERNS[t]
                if mods.get("color2"):
                    e["color"], e["color2"], e["color_explicit"] = mods["color"], mods["color2"], True
                elif mods.get("color") and e.get("color") != mods["color"]:
                    e["color2"] = mods["color"]
                if pending_rel == "next_to" and rel_subject == len(scene["entities"]) - 1:
                    pending_rel = None
                trace.append("understand: pattern %s on entity %d" % (PATTERNS[t], len(scene["entities"]) - 1))
                mods = {k: v for k, v in mods.items() if k not in ("color", "color2")}
            else:
                mods["pattern"] = PATTERNS[t]
            i += 1
            continue
        if t in COLOR_SHADES and i + 1 < n and toks[i + 1] in COLORS:
            mods["shade"] = COLOR_SHADES[t]
            i += 1
            continue
        if t in ("baby", "babies") and not (i + 1 < n and match_noun(toks, i + 1)[0]) and "person" in CONCEPTS:
            # rule: "baby" is a size word before a noun ("baby elephant") and a person on its own
            cnt = mods.get("count") or (2 if t == "babies" else 1)
            scene["entities"].append({"concept": "person", "word": "baby", "count": cnt, "color": mods.get("color"),
                                      "shade": 1.0, "size": 1.0, "pose": "sitting", "facing": None, "stack": False})
            trace.append("understand: '%s' alone -> a baby (person)" % t)
            if pending_rel is not None:
                scene["relations"].append((rel_subject, pending_rel, len(scene["entities"]) - 1))
                pending_rel = None
            mods = {}
            i += 1
            last_noun_end = i
            continue
        if t in SIZES:
            mods["size"] = SIZES[t]
            i += 1
            continue
        if t in POSES:
            if mods or not scene["entities"]:
                mods["pose"] = POSES[t]
            else:
                scene["entities"][-1]["pose"] = POSES[t]
            i += 1
            continue
        if t not in STOP and t not in NUMBERS and len(t) > 2:
            scene["unknown"].append(t)
        i += 1
    # implied props and animal garments come last, so they never became "the last entity" for later rules
    for ent, rel, owner in deferred:
        if ent["concept"] != "t shirt" and any(e["concept"] == ent["concept"] for e in scene["entities"]):
            continue   # rule: an implied prop the prompt names anyway ("teaching ... at a blackboard") is not added twice
        scene["entities"].append(ent)
        scene["relations"].append((owner, rel, len(scene["entities"]) - 1))
    _merge_aliases(scene, trace)
    # rule: "A full of B" = B inside / on A
    scene["relations"] = [(b, "on", a) if r == "contains" else (a, r, b) for a, r, b in scene["relations"]]
    for e in scene["entities"]:
        for k in [k for k in e if k.startswith("_")]:
            del e[k]
    ents_ = scene["entities"]
    if len(ents_) == 1 and ents_[0]["concept"] == "person" and ents_[0]["count"] == 1 and ents_[0].get("expression") \
            and not ents_[0].get("body_emotion") \
            and not scene.get("framing") and not scene.get("place") and not scene["relations"]:
        # rule: a lone person whose point is an emotion ("an angry man") is shown close up, or the face is a few pixels
        scene["framing"] = "close"
        trace.append("understand: lone %s person -> close-up so the expression reads" % ents_[0]["expression"])
    # rule: if two relations link the same pair both ways, the later one wins
    rels = scene["relations"]
    keep = []
    for k, (a, r, b) in enumerate(rels):
        if any((b2, a2) == (a, b) for a2, r2, b2 in rels[k + 1:]):
            trace.append("understand: dropped %s(%d,%d), a later relation links them the other way" % (r, a, b))
            continue
        keep.append((a, r, b))
    scene["relations"] = keep
    from .actions import apply as _actions   # wave 11: verbs -> poses, actions, holding in mouth / beak, facing
    _actions(scene, trace)
    from .characters import apply as _characters   # wave 12: expressions, wearables, anthro animals, chibi
    _characters(scene, trace)
    # rule: layout binds each thing to its FIRST relation, so what it stands / sits on comes before what it holds or faces
    # ("a frog shouting into a microphone while standing on a stump" = on the stump, holding the microphone)
    scene["relations"].sort(key=lambda r: 0 if r[1] in ("on", "in_a", "riding", "under") else 1)
    _language.post(scene, trace)   # night wave: rare adjectives -> conditions, WordNet verbs, negated parts
    try:
        _language.contract(scene, trace)   # wave 19 (content): the prompt is a contract (ct_* knobs)
    except Exception as ex_:
        trace.append("content: contract pass skipped (%s)" % ex_)
    if scene["unknown"]:
        trace.append("understand: not drawn, unknown words: %s" % ", ".join(scene["unknown"]))
    _imagine.post(scene, _iplan, trace)
    _language.after_imagine(scene, trace)
    _tx_attach(scene, _texts, trace)
    from .physics import apply as _physics   # wave 12: piles, spills, drapes, flags... as simulated composites
    _physics(scene, trace)
    return scene
