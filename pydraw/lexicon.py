"""Fallback lexicon: nouns we have no concept for, mapped to the nearest drawable concept (hypernym/lookalike),
with an optional implied colour. Used only when no registered concept matches. Every use is logged."""
LEXICON = {
    # animals -> nearest lookalike
    "leopard": ("tiger", "yellow"), "cheetah": ("tiger", "yellow"), "jaguar": ("tiger", "yellow"), "panther": ("cat", "black"),
    "cougar": ("lion", None), "puma": ("lion", None), "lynx": ("cat", "tan"), "bobcat": ("cat", "tan"),
    "hyena": ("wolf", "tan"), "coyote": ("wolf", "tan"), "jackal": ("wolf", "tan"), "dingo": ("dog", "tan"),
    "donkey": ("horse", "gray"), "mule": ("horse", "brown"), "burro": ("horse", "gray"),
    "goat": ("sheep", "white"), "llama": ("sheep", "cream"), "alpaca": ("sheep", "cream"),
    "buffalo": ("cow", "brown"), "bison": ("cow", "brown"), "yak": ("cow", "brown"), "moose": ("deer", "brown"),
    "elk": ("deer", "brown"), "antelope": ("deer", "tan"), "gazelle": ("deer", "tan"), "reindeer": ("deer", "brown"),
    "hippo": ("elephant", "gray"), "hippopotamus": ("elephant", "gray"), "rhino": ("elephant", "gray"), "rhinoceros": ("elephant", "gray"),
    "mammoth": ("elephant", "brown"), "raccoon": ("fox", "gray"), "badger": ("fox", "gray"), "otter": ("fox", "brown"),
    "beaver": ("fox", "brown"), "weasel": ("fox", "brown"), "ferret": ("fox", "cream"), "meerkat": ("squirrel", "tan"),
    "hamster": ("rabbit", "tan"), "gerbil": ("rabbit", "tan"), "guinea pig": ("rabbit", "brown"), "rat": ("rabbit", "gray"),
    "mouse": ("rabbit", "gray"), "hedgehog": ("rabbit", "brown"), "chipmunk": ("squirrel", None),
    "seal": ("dolphin", "gray"), "walrus": ("dolphin", "brown"), "sea lion": ("dolphin", "brown"), "orca": ("whale", "black"),
    "shark": ("dolphin", "gray"), "octopus": ("fish", "red"), "squid": ("fish", "pink"), "jellyfish": ("fish", "pink"),
    "crab": ("fish", "red"), "lobster": ("fish", "red"), "starfish": ("fish", "orange"), "seahorse": ("fish", "yellow"),
    "eagle": ("bird", "brown"), "hawk": ("bird", "brown"), "falcon": ("bird", "brown"), "vulture": ("bird", "black"),
    "swan": ("duck", "white"), "goose": ("duck", "white"), "pelican": ("bird", "white"), "heron": ("bird", "gray"),
    "stork": ("bird", "white"), "crane": ("bird", "white"), "peacock": ("bird", "blue"), "hummingbird": ("bird", "green"),
    "toucan": ("bird", "black"), "woodpecker": ("bird", "red"), "magpie": ("bird", "black"), "bat": ("bird", "black"),
    "turkey": ("chicken", "brown"), "rooster": ("chicken", None), "ostrich": ("bird", "black"), "emu": ("bird", "brown"),
    "bee": ("butterfly", "yellow"), "wasp": ("butterfly", "yellow"), "ladybug": ("butterfly", "red"), "ladybird": ("butterfly", "red"),
    "beetle": ("butterfly", "black"), "dragonfly": ("butterfly", "blue"), "moth": ("butterfly", "brown"), "insect": ("butterfly", None),
    "bug": ("butterfly", None), "spider": ("butterfly", "black"), "ant": ("butterfly", "black"),
    "lizard": ("snake", "green"), "gecko": ("snake", "green"), "iguana": ("snake", "green"), "chameleon": ("snake", "green"),
    "crocodile": ("snake", "green"), "alligator": ("snake", "green"), "toad": ("frog", "brown"), "tortoise": ("turtle", None),
    "t rex": ("dinosaur", None), "trex": ("dinosaur", None), "raptor": ("dinosaur", None), "godzilla": ("dinosaur", "gray"),
    "gorilla": ("monkey", "black"), "chimpanzee": ("monkey", None), "ape": ("monkey", None), "orangutan": ("monkey", "orange"),
    "lemur": ("monkey", "gray"), "sloth": ("monkey", "brown"), "puppy dog": ("dog", None), "animal": ("dog", None), "pet": ("dog", None),
    "creature": ("dragon", None), "monster": ("dragon", None), "griffin": ("dragon", None), "phoenix": ("bird", "orange"),
    "pegasus": ("unicorn", None), "tophat": ("hat", "black"), "top hat": ("hat", "black"), "cane": ("baseball bat", "brown"),
    "cocktail": ("wine glass", "pink"), "martini": ("wine glass", None), "porsche": ("car", "silver"), "ferrari": ("car", "red"),
    "lamborghini": ("car", "yellow"), "tesla": ("car", "white"), "capybara": ("pig", "brown"), "harp": ("violin", "gold"),
    "tuba": ("bell", "gold"), "trumpet": ("bell", "gold"), "saxophone": ("bell", "gold"), "flute": ("toothbrush", "silver"),
    "cello": ("violin", None), "daikon": ("carrot", "white"), "radish": ("carrot", "red"), "turnip": ("carrot", "white"),
    "stump": ("rock", "brown"), "tree stump": ("rock", "brown"), "napkin": ("plate", "white"), "towel": ("plate", "white"),
    "bamboo": ("potted plant", "green"), "fan": ("clock", None), "diamond": ("star", "white"), "gem": ("star", "blue"),
    "jewel": ("star", "red"), "crystal": ("star", "white"), "suit": ("tie", "black"), "tuxedo": ("tie", "black"),
    "cards": ("book", "white"), "card": ("book", "white"), "brain": ("heart", "pink"), "cash": ("book", "green"),
    "money": ("book", "green"), "poster": ("book", None), "painting": None, "photo": None, "picture": None, "sun": None, "police car": ("police cruiser", None), "red panda": ("fox", "red"), "polar bear": ("bear", "white"),
    # vehicles
    "van": ("truck", "white"), "jeep": ("car", "green"), "suv": ("car", None), "limousine": ("car", "black"), "limo": ("car", "black"),
    "convertible": ("car", "red"), "sports car": ("car", "red"), "race car": ("car", "red"), "racecar": ("car", "red"),
    "vehicle": ("car", None), "tank": ("truck", "green"), "trolley": ("train", None), "tram": ("train", None),
    "spacecraft": ("rocket", None), "shuttle": ("rocket", "white"), "zeppelin": ("hot air balloon", "gray"), "blimp": ("hot air balloon", "gray"),
    "glider": ("airplane", "white"), "drone": ("helicopter", "gray"), "raft": ("boat", "brown"), "gondola": ("boat", "black"),
    "carriage": ("car", "black"), "cart": ("truck", "brown"), "wagon": ("truck", "brown"), "tricycle": ("bicycle", "red"),
    # plants / nature
    "bush": ("potted plant", "green"), "shrub": ("potted plant", "green"), "plant": ("potted plant", None),
    "fern": ("potted plant", "green"), "bonsai": ("potted plant", None), "succulent": ("cactus", None),
    "orchid": ("flower", "purple"), "lavender": ("flower", "purple"), "poppy": ("flower", "red"), "dandelion": ("flower", "yellow"),
    "lotus": ("flower", "pink"), "hibiscus": ("flower", "red"), "flowers": ("flower", None), "willow": ("tree", None),
    "birch": ("tree", None), "cherry blossom": ("tree", "pink"), "sakura": ("tree", "pink"), "oak": ("tree", None),
    "redwood": ("pine", None), "sequoia": ("pine", None), "cedar": ("pine", None), "forest": None, "boulder": ("rock", None),
    "stone": ("rock", None), "pebble": ("rock", None), "log": ("rock", "brown"),
    # buildings
    "hotel": ("skyscraper", None), "apartment": ("skyscraper", None), "tower block": ("skyscraper", None),
    "temple": ("church", None), "mosque": ("church", "white"), "shrine": ("church", "red"), "pagoda": ("tower", "red"),
    "mansion": ("house", "white"), "villa": ("house", "white"), "shed": ("house", "brown"), "farmhouse": ("house", None),
    "shop": ("house", None), "store": ("house", None), "cafe": ("house", None), "restaurant": ("house", None), "school": ("house", "red"),
    "hospital": ("skyscraper", "white"), "factory": ("skyscraper", "gray"), "fortress": ("castle", None),
    # objects
    "table": ("dining table", None), "desk": ("dining table", "brown"), "stool": ("chair", None), "bookshelf": ("book", None),
    "notebook": ("book", None), "magazine": ("book", None), "newspaper": ("book", "white"), "pillow": ("bed", None),
    "computer": ("laptop", None), "pc": ("laptop", None), "tablet": ("cell phone", None), "ipad": ("cell phone", None),
    "screen": ("tv", None), "telephone": ("cell phone", None), "radio": ("microwave", None), "speaker": ("microwave", "black"),
    "jar": ("vase", None), "pot": ("vase", None), "jug": ("vase", None), "pitcher": ("vase", None), "urn": ("vase", None),
    "can": ("cup", None), "soda": ("bottle", None), "beer": ("bottle", "brown"), "wine": ("wine glass", None), "drink": ("juice", None),
    "salad": ("bowl", "green"), "soup": ("bowl", None), "cereal": ("bowl", None), "rice": ("bowl", "white"),
    "steak": ("pizza", "brown"), "meat": ("pizza", "brown"), "pancake": ("cookie", None), "waffle": ("cookie", "yellow"),
    "bagel": ("donut", "brown"), "muffin": ("cupcake", None), "fruit": ("apple", None), "vegetable": ("carrot", None),
    "potato": ("egg", "brown"), "onion": ("apple", "white"), "pepper": ("carrot", "red"), "eggplant": ("banana", "purple"),
    "mango": ("peach", None), "plum": ("apple", "purple"), "kiwi": ("lemon", "green"), "coconut": ("orange", "brown"),
    "avocado": ("pear", "green"), "lime": ("lemon", "green"), "berry": ("cherry", None), "blueberry": ("cherry", "blue"),
    "bag": ("handbag", None), "purse": ("handbag", None), "luggage": ("suitcase", None), "briefcase": ("suitcase", "brown"),
    "box": ("gift", "brown"), "package": ("gift", "brown"), "parcel": ("gift", "brown"), "present": ("gift", None),
    "ball": ("ball", None), "toy": ("teddy bear", None), "doll": ("teddy bear", "pink"), "kettlebell": ("bucket", "black"),
    "hammer": ("baseball bat", "gray"), "axe": ("baseball bat", "brown"), "stick": ("baseball bat", "brown"),
    "pen": ("toothbrush", "blue"), "pencil": ("toothbrush", "yellow"), "brush": ("toothbrush", None), "paintbrush": ("toothbrush", "brown"),
    "flashlight": ("hair drier", "black"), "torch": ("lantern", None), "lamp post": ("traffic light", "black"), "streetlight": ("traffic light", "black"),
    "sign": ("stop sign", None), "signpost": ("stop sign", None), "mailbox": ("parking meter", "blue"), "postbox": ("parking meter", "red"),
    "chest": ("treasure chest", None), "coin": ("frisbee", "yellow"), "plate": ("frisbee", "white"), "dish": ("bowl", None),
    "coat": ("tie", None), "shirt": ("tie", None), "dress": ("tie", None), "scarf": ("tie", "red"), "jacket": ("tie", None),
    # people
    "family": ("person", None), "crowd": ("person", None), "couple": ("person", None), "friends": ("person", None),
    "musician": ("person", None), "artist": ("person", None), "singer": ("person", None), "teacher": ("person", None),
    "worker": ("person", None), "athlete": ("person", None), "runner": ("person", None), "surfer": ("person", None),
    "skier": ("person", None), "hiker": ("person", None), "traveler": ("person", None), "fisherman": ("person", None),
    "superhero": ("person", "red"), "angel": ("person", "white"), "zombie": ("person", "green"), "vampire": ("person", "black"),
    "elf": ("person", "green"), "fairy": ("person", "pink"), "mermaid": ("person", "teal"), "samurai": ("person", "red"),
    "viking": ("person", "brown"), "monk": ("person", "orange"), "cyborg": ("robot", None), "android": ("robot", None),
}


def lookup(word, concepts):
    hit = LEXICON.get(word)
    if hit is None and word.endswith("s"):
        hit = LEXICON.get(word[:-1]) or (LEXICON.get(word[:-2]) if word.endswith("es") else None)
        plural = hit is not None
    else:
        plural = False
    if hit and hit[0] in concepts:
        return hit[0], hit[1], plural
    return None
