"""Visual rhetoric: HOW a picture should feel, not WHAT is in it.

Mood / emotion / atmosphere / narrative words ("a lonely lighthouse", "a cozy cabin", "an eerie house", "a majestic
eagle", "a chaotic kitchen", "a tiny mouse in a huge library") become concrete art-direction rules of the kind a
cinematographer or illustrator uses:

  palette    warm   -1..1  colour temperature (cool blue shadows .. golden highlights)
             sat    -1..1  saturation (grey / muted .. vivid)
             tint   (r,g,b) a colour cast (eerie green, romantic rose, apocalyptic orange)
  light      con    -1..1  key/fill contrast (flat, soft fill .. hard low-key)
             bright -1..1  exposure (gloom .. airy)
             glow    0..1  warm practical lights: lit windows, lamps (cozy, festive)
  air        fog     0..1  atmospheric haze (depth fog in 3D, horizon fog band in pixel art)
             vig     0..1  vignette (closes the frame in: mystery, dread, intimacy)
  camera     cam     low / high   (low angle = majestic, powerful; high angle = small, vulnerable)
             tilt   -1..1  dutch angle (chaos, tension), 0 = level
  framing    scale  -1..1  subject size in the frame (tiny and lost .. towering, filling the frame)
             space   0..1  negative space: subject on a third, nothing else around it (lonely)
             sym     0..1  centred, level, symmetric (calm, majesty, formality)
             crowd   0..1  supporting objects added and scattered (chaotic, bustling, festive)
  time / weather votes ({"night": w, "sunset": w, "day": w}, {"fog": w, "rain": w, "snow": w})

Words come from a hand lexicon (LEX, ~170 head words in ~35 profiles), expanded through WordNet (synonyms in the same
synset, similar_to satellites, derivationally related nouns/adverbs, antonyms with a mirrored profile). Several moods
compose (numbers add and clamp, votes add), intensifiers scale ("very", "slightly"), negation drops a word, and
anything the prompt says explicitly (a time of day, weather, camera angle, a colour) wins over the mood.

Hooks: plot() and plot3d() call apply() after vary(); the pixel composer calls grade_px() after its colour grade;
plot3d calls grade_np() before its colour check and post_image() at the end. Everything here is rules + WordNet.
"""
import math
import re

# ---------------------------------------------------------------------------------------------------------------
# profiles: one art-direction recipe per family of feelings (numbers are intents, -1..1 / 0..1)
# ---------------------------------------------------------------------------------------------------------------
P = {
    # rule: lonely = a small subject on a third of the frame in a big empty space, muted cool palette, twilight
    "lonely": dict(scale=-.85, space=1, sat=-.4, warm=-.5, fog=.15, vig=.25, crowd=-1, weather={"fog": .45}),
    # rule: cozy = warm lit windows and lamps against the cold dark outside (evening), soft contrast, warm grade
    "cozy": dict(warm=.7, sat=.1, con=-.1, bright=-.1, glow=1, vig=.35, sym=.3, time={"night": .8}),
    # rule: eerie = night or dusk, cold green-grey cast, fog, crushed shadows, a slightly low and tilted camera
    "eerie": dict(warm=-.6, sat=-.6, tint=(120, 160, 140), con=.6, bright=-.45, fog=.65, vig=.8, tilt=.25, cam=("low", .4),
                  time={"night": .9}, weather={"fog": .5}),
    "scary": dict(warm=-.5, sat=-.5, tint=(110, 130, 160), con=.8, bright=-.5, fog=.5, vig=.9, tilt=.4, cam=("low", .6),
                  time={"night": 1.0}, weather={"fog": .3}),
    # rule: majestic = low angle, the subject towering and centred, warm golden light, long-lens clarity
    "majestic": dict(cam=("low", 1.0), scale=.6, sym=.7, con=.45, sat=.2, warm=.45, fog=.15, vig=.15, time={"sunset": .6}),
    "triumphant": dict(cam=("low", 1.0), scale=.5, sym=.6, con=.4, sat=.4, warm=.6, bright=.3, time={"sunset": .4, "day": .3}),
    "heroic": dict(cam=("low", .9), scale=.45, sym=.5, con=.55, sat=.25, warm=.35, time={"sunset": .5}),
    # rule: peaceful = soft, low contrast, gentle warmth, level and centred, a little haze, nothing crowding the frame
    "peaceful": dict(con=-.55, sat=-.2, warm=.25, bright=.2, fog=.3, sym=.8, crowd=-1, scale=-.2, space=.25, time={"sunset": .4}),
    # rule: chaotic = tilted horizon, many scattered supporting objects, saturated, hard light
    "chaotic": dict(tilt=.85, crowd=1, sat=.3, con=.45, sym=-1, scale=-.5),
    "busy": dict(crowd=.8, sat=.25, con=.2, tilt=.15),
    # rule: sad = cold, desaturated, rain or overcast, seen from slightly above, the subject smaller and off-centre
    "sad": dict(warm=-.6, sat=-.65, con=-.3, bright=-.3, cam=("high", .5), scale=-.35, space=.5, vig=.4,
                weather={"rain": .6}),
    "gloomy": dict(warm=-.5, sat=-.6, con=-.2, bright=-.45, fog=.35, vig=.5, weather={"fog": .4, "rain": .3}),
    "melancholy": dict(warm=-.4, sat=-.5, con=-.3, bright=-.2, fog=.35, space=.4, scale=-.25, time={"sunset": .5}, weather={"rain": .3}),
    # rule: joyful = bright, saturated, warm, daylight, a little playful tilt
    "joyful": dict(bright=.45, sat=.65, warm=.3, con=.1, tilt=.08, time={"day": .4}),
    "festive": dict(bright=.2, sat=.7, warm=.55, glow=.8, crowd=.5, time={"sunset": .5}),
    "whimsical": dict(sat=.5, bright=.3, warm=.2, tilt=.15, con=-.15, tint=(230, 190, 240)),
    # rule: mysterious = fog, dusk or night, dim, vignette, subject partly lost in negative space
    "mysterious": dict(fog=.75, bright=-.35, con=.3, warm=-.35, sat=-.25, vig=.6, space=.35, scale=-.2,
                       time={"night": .4, "sunset": .4}, weather={"fog": .6}),
    # rule: dreamy / magical = haze, pastel tint, low contrast, bright, dusk glow
    "dreamy": dict(fog=.55, con=-.6, bright=.3, sat=-.1, tint=(240, 200, 235), glow=.3, time={"sunset": .5}),
    "magical": dict(fog=.35, con=-.2, bright=.15, sat=.35, tint=(200, 170, 255), glow=.6, vig=.3, time={"sunset": .5, "night": .3}),
    "romantic": dict(warm=.7, tint=(255, 170, 170), sat=.15, con=-.3, fog=.25, glow=.5, vig=.3, time={"sunset": .9}),
    "nostalgic": dict(warm=.6, sat=-.4, con=-.3, fog=.2, vig=.3, tint=(240, 200, 150), time={"sunset": .5}),
    # rule: dramatic = hard contrast, deep shadows, low camera, stormy sky, heavy vignette
    "dramatic": dict(con=1.0, bright=-.2, sat=.1, cam=("low", .5), tilt=.2, vig=.6, weather={"rain": .3}, time={"sunset": .3}),
    "angry": dict(warm=.6, tint=(255, 110, 80), con=.8, sat=.4, tilt=.45, cam=("low", .5), vig=.4),
    "tense": dict(con=.6, sat=-.2, tilt=.4, vig=.6, bright=-.2, warm=-.2),
    # rule: abandoned / ancient = bleached, desaturated, faintly sepia, overcast haze, no warm lights
    "abandoned": dict(sat=-.55, warm=.05, tint=(190, 185, 165), con=-.1, bright=-.15, fog=.45, glow=-1, space=.3,
                      weather={"fog": .5}, time={"day": .3}),
    "ancient": dict(sat=-.35, warm=.3, tint=(220, 195, 150), con=-.1, fog=.3, time={"sunset": .3}),
    # rule: small / vulnerable = high angle looking down on a small subject with space around it
    "vulnerable": dict(cam=("high", .9), scale=-.6, space=.6, sat=-.2, warm=-.2, vig=.3),
    "vast": dict(scale=-.75, space=.5, fog=.35, cam=("low", .3), crowd=-.5),
    # rule: cold = blue-white palette, bright, crisp
    "cold": dict(warm=-.9, sat=-.25, bright=.15, con=.1),
    "hot": dict(warm=.85, bright=.4, sat=.25, con=.35, fog=.2, tint=(255, 220, 160), time={"day": .5}),
    "energetic": dict(tilt=.5, sat=.45, con=.4, cam=("low", .3)),
    # rule: elegant / minimal = centred, symmetric, nothing extra, a muted palette and soft light
    "minimal": dict(sym=1.0, crowd=-1, space=.4, sat=-.25, con=-.2, scale=-.1),
    "hopeful": dict(bright=.35, warm=.55, sat=.2, cam=("low", .3), fog=.2, time={"sunset": .7}),
    "apocalyptic": dict(warm=.5, tint=(230, 130, 70), sat=-.3, con=.45, fog=.7, bright=-.25, glow=-1, weather={"fog": .4}, time={"sunset": .7}),
    "sleepy": dict(warm=.45, con=-.45, bright=-.05, sat=-.2, fog=.15, time={"sunset": .5}),
    "brave": dict(cam=("low", .7), scale=.35, con=.45, sat=.15, warm=.2),
    "weary": dict(cam=("high", .6), sat=-.5, warm=-.25, con=-.2, scale=-.3, time={"sunset": .5}),
    "innocent": dict(bright=.55, sat=-.15, con=-.5, warm=.15, tint=(255, 235, 240)),
    "dark": dict(bright=-.55, con=.5, sat=-.25, warm=-.3, vig=.6, time={"night": .5}),
    "bright": dict(bright=.5, sat=.3, con=.1, warm=.15, time={"day": .4}),
    "stormy": dict(con=.6, bright=-.35, sat=-.35, warm=-.4, vig=.4, weather={"rain": .9}),
    "hazy": dict(fog=.7, con=-.4, bright=.1, sat=-.2, weather={"fog": .4}),
    "silent": dict(con=-.3, sat=-.3, fog=.3, crowd=-1, space=.5, scale=-.3, sym=.4),
    "holy": dict(bright=.5, warm=.5, tint=(255, 235, 190), fog=.4, con=-.1, cam=("low", .5), sym=.8, glow=.3),
    "hellish": dict(warm=.9, tint=(255, 90, 40), con=.7, sat=.3, bright=-.3, fog=.5, vig=.6, time={"night": .5}),
    "cute": dict(bright=.4, sat=.35, con=-.3, warm=.25, tint=(255, 220, 230), scale=.15),
    "grumpy": dict(warm=-.2, sat=-.25, con=.2, bright=-.15, cam=("low", .2)),
    "anxious": dict(tilt=.3, con=.3, sat=-.3, vig=.5, space=.3, scale=-.25, warm=-.2),
    "dignified": dict(sym=.8, cam=("low", .4), con=.3, sat=-.1, warm=.15),
    "cinematic": dict(con=.45, sat=-.05, warm=.15, vig=.4, fog=.2, time={"sunset": .4}),
    "dystopian_mood": dict(warm=-.3, tint=(150, 170, 150), sat=-.45, con=.5, fog=.5, glow=-.5),
    # rule (night pixel round 3): windy = crisp, a little brighter; it is drawn as gusts, never as rain
    "breezy": dict(con=.15, sat=.1, bright=.05),
}

# head words -> profile (and strength). The literal word list a director would use for each profile.
LEX = {}
for _prof, _words in {
    "lonely": "lonely lone solitary isolated alone forlorn deserted lonesome lost forsaken empty last stranded unaccompanied friendless",
    "cozy": "cozy cosy snug homey homely inviting welcoming comfortable comfy hygge warmhearted",
    "eerie": "eerie eery creepy spooky haunted uncanny ghostly sinister ominous foreboding menacing weird macabre gothic otherworldly cursed",
    "scary": "scary frightening terrifying horrifying horrific nightmarish dreadful fearsome terrible horror",
    "majestic": "majestic grand regal royal noble magnificent imposing monumental glorious awesome splendid stately lofty mighty colossal towering",
    "triumphant": "triumphant victorious jubilant exultant celebrating winning",
    "heroic": "heroic epic legendary valiant gallant powerful proud",
    "peaceful": "peaceful serene tranquil calm quiet still idyllic gentle restful placid harmonious relaxing soothing halcyon pastoral",
    "chaotic": "chaotic messy cluttered disorderly untidy hectic frantic wild frenzied crazy wrecked ransacked disorganized",
    "busy": "busy bustling crowded noisy packed lively teeming",
    "sad": "sad unhappy sorrowful mournful heartbroken tearful miserable grieving depressed downcast dejected",
    "gloomy": "gloomy dreary bleak dismal grim somber sombre depressing cheerless joyless murky",
    "melancholy": "melancholy melancholic wistful pensive bittersweet longing",
    "joyful": "joyful cheerful happy merry jolly delightful exuberant carefree playful fun gleeful sunny upbeat lighthearted",
    "festive": "festive celebratory partying",
    "whimsical": "whimsical quirky fanciful storybook fairytale curious",
    "mysterious": "mysterious enigmatic mystical cryptic secretive arcane shadowy veiled",
    "dreamy": "dreamy ethereal dreamlike surreal heavenly celestial soft",
    "magical": "magical enchanted enchanting fantastical mythical",
    "romantic": "romantic tender intimate loving passionate",
    "nostalgic": "nostalgic sentimental bygone wistfully",
    "dramatic": "dramatic intense theatrical climactic",
    "angry": "angry furious fierce violent aggressive raging enraged ferocious rampaging",
    "tense": "tense suspenseful nervous uneasy",
    "abandoned": "abandoned derelict neglected decaying crumbling ruined dilapidated forgotten rotting rusty overgrown lifeless dead desolate",
    "ancient": "ancient timeless archaic",
    "vulnerable": "vulnerable helpless frightened scared timid fragile shy small_and_alone defenseless meek",
    "vast": "vast immense endless boundless infinite expansive sprawling cavernous",
    "cold": "freezing frosty icy wintry chilly frigid frozen",
    "hot": "scorching sweltering blazing sultry torrid",
    "energetic": "energetic dynamic vibrant exciting thrilling explosive",
    "minimal": "minimal elegant sleek simple clean uncluttered zen",
    "hopeful": "hopeful uplifting inspiring optimistic radiant utopian",
    "apocalyptic": "apocalyptic postapocalyptic doomed",
    "sleepy": "sleepy drowsy lazy relaxed languid",
    "brave": "brave bold fearless determined confident courageous",
    "weary": "tired exhausted weary defeated beaten worn",
    "innocent": "innocent pure angelic",
    "dark": "dark brooding moody dim",
    "bright": "bright luminous",
    "stormy": "stormy tempestuous turbulent",
    "hazy": "hazy smoky",
    "silent": "silent hushed",
    "holy": "holy sacred divine",
    "hellish": "hellish infernal fiery",
    "cute": "cute adorable",
    "grumpy": "grumpy grouchy",
    "anxious": "anxious worried",
    "dignified": "dignified humble",
    "cinematic": "cinematic",
    "dystopian_mood": "bleakest",
    "breezy": "windy breezy blustery gusty windswept",
}.items():
    for _w in _words.split():
        LEX[_w.replace("_", " ")] = (_prof, 1.0)
# rule: some words are mild versions of a profile
for _w, _k in (("still", .6), ("quiet", .7), ("soft", .5), ("simple", .6), ("clean", .5), ("only", .6), ("last", .7),
               ("empty", .8), ("lost", .9), ("weird", .6), ("proud", .7), ("powerful", .8), ("dead", .7), ("worn", .5),
               ("dim", .6), ("glowing", .5), ("lively", .7), ("packed", .7), ("wild", .7), ("crazy", .6), ("fun", .7),
               ("sunny", .6), ("soft", .5), ("fiery", .7), ("humble", .5), ("winning", .6), ("terrible", .6),
               ("towering", .8), ("curious", .5), ("lofty", .7), ("hushed", .8), ("comfortable", .7), ("pure", .6), ("radiant", .7)):
    if _w in LEX:
        LEX[_w] = (LEX[_w][0], _k)

# words the parser already turns into facial expressions: they still set the scene's mood, at reduced strength
EXPRESSION_WORDS = {"smiling", "happy", "laughing", "grinning", "joyful", "cheerful", "angry", "furious", "mad", "grumpy",
                    "sad", "unhappy", "crying", "sobbing", "weeping", "surprised", "shocked", "scared", "frightened", "afraid"}
for _w, _p in (("crying", "sad"), ("sobbing", "sad"), ("weeping", "sad"), ("smiling", "joyful"), ("laughing", "joyful"),
               ("grinning", "joyful"), ("afraid", "vulnerable"), ("mad", "angry")):
    LEX.setdefault(_w, (_p, .8))

# narrative nouns (the story, not the look of a thing): "the last tree on earth", "a victory parade"
for _w, _p in (("loneliness", "lonely"), ("solitude", "lonely"), ("victory", "triumphant"), ("triumph", "triumphant"),
               ("celebration", "festive"), ("party", "festive"), ("festival", "festive"), ("carnival", "festive"),
               ("nightmare", "scary"), ("horror", "scary"), ("dread", "eerie"), ("mystery", "mysterious"), ("dream", "dreamy"),
               ("chaos", "chaotic"), ("mess", "chaotic"), ("rush", "busy"), ("crowd", "busy"), ("serenity", "peaceful"),
               ("peace", "peaceful"), ("tranquility", "peaceful"), ("sorrow", "sad"), ("grief", "sad"), ("farewell", "melancholy"),
               ("goodbye", "melancholy"), ("memories", "nostalgic"), ("memory", "nostalgic"), ("apocalypse", "apocalyptic"),
               ("doom", "apocalyptic"), ("glory", "majestic"), ("majesty", "majestic"), ("awe", "majestic"),
               ("romance", "romantic"), ("love", "romantic"), ("magic", "magical"), ("joy", "joyful"), ("fear", "scary"),
               ("ruins", "abandoned"), ("aftermath", "abandoned"), ("silence", "silent")):
    LEX.setdefault(_w, (_p, .8))

INTENSIFIERS = {"very": 1.35, "really": 1.3, "extremely": 1.5, "incredibly": 1.5, "so": 1.25, "super": 1.35,
                "deeply": 1.35, "utterly": 1.5, "truly": 1.3, "most": 1.3, "totally": 1.4,
                "slightly": .55, "somewhat": .65, "bit": .6, "little": 1.0, "mildly": .6, "faintly": .55, "kind": .7, "rather": .8}
NEGATORS = {"not", "never", "no", "without", "un", "isn't", "isnt", "wasn't", "nor"}

# words that WordNet expansion must never claim (they are colours, sizes, objects, ordinary adjectives, or senses
# that carry no mood in a prompt: "blue" is a colour first, "down" a direction, "close" a distance)
STOP = {"blue", "down", "low", "purple", "close", "dark", "sorry", "bad", "good", "fine", "great", "big", "large", "small",
        "little", "high", "deep", "heavy", "light", "open", "free", "full", "hard", "strong", "flat", "round", "round",
        "black", "white", "gray", "grey", "red", "green", "yellow", "golden", "brown", "silver", "rich", "fat", "thin",
        "long", "short", "tall", "old", "new", "young", "first", "real", "true", "right", "left", "plain", "level", "even",
        "smooth", "sweet", "sour", "dry", "wet", "nice", "fair", "clear", "loud", "slow", "fast", "quick", "well", "ill",
        "sick", "keen", "sharp", "blunt", "broken", "set", "fixed", "still life", "unaccompanied", "naked", "bare", "nude",
        "sole", "single", "one", "lone wolf", "only", "hot", "cold", "warm", "cool", "bright", "soft", "dim", "wild",
        "crazy", "mad", "quiet", "still", "simple", "clean", "pure", "dead", "worn", "fiery", "proud", "towering", "lofty",
        "busy", "packed", "lively", "lost", "empty", "last", "humble", "sunny", "glowing", "radiant", "powerful", "terrible",
        "weird", "winning", "hushed", "comfortable", "fun", "crowd", "mess", "rush", "party", "love", "memory", "memories",
        "dream", "magic", "fear", "peace", "doom", "glory", "awe", "joy", "chaos", "horror", "ruins", "silence", "low-spirited",
        "olympian", "imperial", "superior", "impressive", "strange", "unusual", "friendly", "informal",
        "passive", "nonviolent", "dejected", "undefeated", "nervous", "uneasy", "royal", "kingly", "emperor",
        "lord", "king", "queen", "prince", "princess", "crown", "noble", "nobleman", "hero", "heroine", "devil", "angel",
        "saint", "god", "goddess", "witch", "ghost", "monster", "beast", "giant", "dwarf", "child", "baby", "pet", "home",
        "house", "room", "fire", "storm", "rain", "snow", "fog", "mist", "smoke", "ice", "frost", "sun", "moon", "star",
        "night", "day", "morning", "evening", "dusk", "dawn", "winter", "summer", "autumn", "spring", "sea", "ocean",
        "drunk", "high", "tight", "loose", "dull", "cheap", "poor", "wicked", "evil", "ugly", "pretty", "beautiful",
        "lovely", "handsome", "fancy", "formal", "casual", "modern", "classic", "classical", "antique", "vintage", "retro",
        "wonder", "wonderful", "awful", "fearful", "careful", "careless", "slick", "glossy", "polished", "clumsy"}

# words that are mood words only when they describe the setting / time / weather, not an object
# ("a cold morning" vs "a cold drink", "a warm evening" vs "a warm blanket", "a dark forest" vs "dark hair")
CONTEXTUAL = {"cold": "cold", "warm": "cozy", "hot": "hot", "cool": "cold", "dark": "dark", "bright": "bright",
              "quiet": "peaceful", "still": "peaceful", "wild": "chaotic", "empty": "lonely", "silent": "silent",
              "soft": "dreamy", "dim": "dark", "golden": "nostalgic", "misty": "hazy", "foggy": "hazy", "rainy": "gloomy",
              "dead": "abandoned", "busy": "busy", "deep": "mysterious", "remote": "lonely", "glowing": "bright",
              "humid": "hot"}
SETTING_HEADS = {"morning", "evening", "night", "day", "afternoon", "dusk", "dawn", "sunset", "sunrise", "twilight",
                 "winter", "summer", "autumn", "spring", "fall", "street", "streets", "city", "town", "forest", "woods",
                 "room", "kitchen", "house", "village", "sea", "ocean", "lake", "sky", "field", "landscape", "valley",
                 "road", "alley", "cave", "library", "hallway", "corridor", "station", "desert", "beach", "harbor",
                 "harbour", "world", "place", "scene", "weather", "light", "glow", "hour", "season", "mountains",
                 "planet", "castle", "church", "cathedral", "graveyard", "cemetery", "swamp", "marsh", "jungle", "office",
                 "bedroom", "cabin", "shop", "cafe", "market", "garden", "park", "meadow", "fields", "hills", "island"}
PLACE_NOUNS = SETTING_HEADS | {"hall", "warehouse", "palace", "cathedral", "temple", "stadium", "canyon", "universe",
                               "space", "room", "museum", "church", "factory", "mall", "arena", "landscape", "ocean"}
BIG_WORDS = {"huge", "giant", "enormous", "massive", "vast", "immense", "gigantic", "colossal", "endless", "towering",
             "sprawling", "cavernous", "infinite", "boundless"}
SMALL_WORDS = {"tiny", "little", "small", "miniature", "mini", "teeny", "itty", "lone", "single"}

# WordNet relatives checked by eye and rejected (wrong sense for a picture)
DROP = {"inflatable", "distensible", "expandable", "expandible", "expansible", "erectile", "fast-growing", "strong-growing",
        "choleric", "demon-ridden", "ablaze", "aflame", "fanatic", "fanatical", "rabid", "overzealous", "wake", "zen buddhism",
        "blatant", "borderline", "mild", "convinced", "excessive", "profuse", "lush", "delicious", "rust-brown", "purdah",
        "marginal", "negligible", "tokenish", "reedy", "wheezy", "stertorous", "screaky", "swishy", "freeze", "grin", "smile",
        "good day", "hungriness", "scummy", "scurvy", "low-down", "fussy", "flighty", "skittish", "revelatory", "monolithic",
        "excellent", "first-class", "terrific", "utmost", "uttermost", "unabated", "profound", "severe", "penetrable",
        "nakedness", "lowness", "slightness", "informality", "formalness", "passiveness", "excessiveness", "profuseness",
        "lushness", "luxuriance", "drippiness", "sensual", "sensualness", "concupiscent", "lusty", "shitless", "fucked-up",
        "sluttish", "slatternly", "under attack", "under fire", "dandified", "dandyish", "foppish", "de luxe", "deluxe",
        "luxe", "ritzy", "high-class", "high-toned", "recherche", "soigne", "soignee", "brightness", "grandness",
        "massiveness", "loveliness", "preciosity", "rawness", "queasiness", "proportionateness", "riot", "snap", "lurid",
        "shadow", "shade", "sleep", "energy", "might", "distance", "autumnal", "vernal", "earthly", "guilty", "maximal",
        "finite", "scare", "shiver", "shudder", "quirk", "pity", "muss"}

_EXPANDED = None


def _wn_expand():
    """rule (WordNet as data): each hand word lends its profile to WordNet relatives that are not already hand
    words: synonyms in its first senses (x.85), satellites similar to it (x.7), derived nouns / adverbs (x.8:
    'loneliness', 'gloom', 'serenity'), antonyms (x.6, mirrored: numbers negated, camera flipped, votes dropped)."""
    global _EXPANDED
    if _EXPANDED is not None:
        return _EXPANDED
    out = {}
    try:
        from nltk.corpus import wordnet as wn
        wn.synsets("calm")
    except Exception:
        _EXPANDED = out
        return out
    from .understanding import COLORS, SETTINGS, SIZES, STYLES
    from .registry import SYNONYMS, CONCEPTS
    block = set(STOP) | set(COLORS) | set(SETTINGS) | set(SIZES) | set(STYLES) | set(SYNONYMS) | set(CONCEPTS)

    def put(w, prof, k, how, src, syn=None):
        w0 = w
        w = w.lower().replace("_", " ")
        if w in LEX or w in block or len(w) < 4 or not re.fullmatch(r"[a-z][a-z \-]*", w) or len(w.split()) > 2:
            return
        # rule: the shared sense must be one of the word's own two main senses ("blessed" is holy first, not
        # damned; "aerial" is a camera word first, not ethereal)
        if syn is not None and syn not in wn.synsets(w0)[:2]:
            return
        # rule: a derived noun counts only if it names a quality / state / feeling ("gloom", "serenity"), not a
        # thing that could be drawn ("shadow", "demon", "rust", "legend")
        if how == "derived" and syn is not None and syn.pos() == "n" and syn.lexname() not in ("noun.attribute", "noun.state", "noun.feeling"):
            return
        if w in DROP:
            return
        if w not in out or out[w][1] < k:
            out[w] = (prof, k, how, src)

    for head, (prof, k0) in sorted(LEX.items()):
        if " " in head or head in STOP:
            continue
        syns = [s for s in wn.synsets(head) if s.pos() in "as"][:3]
        if not syns:
            syns = [s for s in wn.synsets(head) if s.pos() == "n"][:1]
        for s in syns:
            if s not in wn.synsets(head)[:3]:
                continue   # rule: only the head word's own main senses lend their relatives
            sib = [l for l in s.lemmas()]
            for l in sib:
                put(l.name(), prof, .85 * k0, "synonym", head, s)
                for d in l.derivationally_related_forms():
                    if d.synset().pos() in "nr":
                        put(d.name(), prof, .8 * k0, "derived", head, d.synset())
                for a in l.antonyms():
                    put(a.name(), "-" + prof, .6 * k0, "antonym", head, a.synset())
            if s.pos() == "a":   # a head synset's satellites share its sense; a satellite's head is broader, skip it
                for t in s.similar_tos():
                    for l in t.lemmas():
                        put(l.name(), prof, .7 * k0, "similar", head, t)
    _EXPANDED = out
    return out


def lookup(word):
    """(profile name, strength, how) for one word, or None. A leading '-' on the profile name = mirrored."""
    if word in LEX:
        return LEX[word][0], LEX[word][1], "hand"
    w = _wn_expand().get(word)
    if w:
        return w[0], w[1], w[2]
    if word.endswith("ly") and word[:-2] in LEX and word not in ("lonely", "only", "homely", "jolly"):
        return LEX[word[:-2]][0], .8 * LEX[word[:-2]][1], "adverb"
    return None


def profile(name):
    neg = name.startswith("-")
    p = dict(P[name.lstrip("-")])
    if not neg:
        return p
    # rule (antonym): mirror the recipe - numbers flip sign, low<->high camera, time/weather votes are dropped
    q = {}
    for k, v in p.items():
        if k in ("time", "weather", "tint"):
            continue
        if k == "cam":
            q[k] = ("high" if v[0] == "low" else "low", v[1] * .7)
        elif k in ("space", "crowd", "glow", "fog", "vig", "sym"):
            q[k] = max(0.0, -v) if k != "crowd" else -v
        else:
            q[k] = -v
    return q


NUM = ("warm", "sat", "con", "bright", "fog", "vig", "tilt", "scale", "space", "sym", "crowd", "glow")
CLAMP = {"fog": (0, 1), "vig": (0, 1), "space": (0, 1), "sym": (-1, 1), "crowd": (-1, 1), "glow": (-1, 1)}


def detect(text):
    """[(word, profile, strength, how)] for the mood words in a prompt."""
    toks = re.findall(r"[a-z][a-z'\-]*", text.lower())
    found = []
    for i, t in enumerate(toks):
        cand = [t] + ([t.replace("-", "")] if "-" in t else []) + ([t + " " + toks[i + 1]] if i + 1 < len(toks) else [])
        hit = None
        for c in cand[::-1]:
            if c in CONTEXTUAL and c not in LEX:
                continue
            hit = lookup(c) if c not in CONTEXTUAL else None
            if hit:
                t = c
                break
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if not hit and t in CONTEXTUAL:
            # rule: atmosphere adjectives that also describe objects count only before a setting / time noun
            if nxt in SETTING_HEADS or (nxt == "and" and i + 2 < len(toks) and lookup(toks[i + 2])):
                hit = (CONTEXTUAL[t], .8, "context")
        if not hit:
            continue
        prof, k, how = hit
        prev = toks[max(0, i - 3):i]
        if any(p in NEGATORS for p in prev):
            continue   # rule: "not scary" names no mood we can draw
        for p in prev[-2:]:
            k *= INTENSIFIERS.get(p, 1.0)
        if t in EXPRESSION_WORDS:
            k *= .8    # rule: a creature's expression colours the scene, a little less than a word about the scene
        found.append((t, prof, k, how))
    return found


def _scale_contrast(text):
    """rule (narrative scale): 'a tiny X in a huge Y' - a size word on the PLACE noun makes the world tower over the
    subject: subject small in frame, camera low (the place looms), space around the subject"""
    toks = re.findall(r"[a-z]+", text.lower())
    big_place = any(t in BIG_WORDS and any(u in PLACE_NOUNS for u in toks[i + 1:i + 3]) for i, t in enumerate(toks))
    small_subj = any(t in SMALL_WORDS for t in toks[:4])
    if big_place:
        return dict(scale=-.9 if small_subj else -.6, cam=("low", .8), space=.4, fog=.2)
    return None


def compose_mood(text, renderer="pixel"):
    hits = detect(text)
    sc = _scale_contrast(text)
    if sc and renderer == "3d":
        sc.pop("cam", None)   # rule (3d): no library / hall interior to tower over the subject; low camera = macro shot
    if not hits and not sc:
        return None
    m = {k: 0.0 for k in NUM}
    votes = {"time": {}, "weather": {}, "cam": {}}
    tint, tint_w = [0.0, 0.0, 0.0], 0.0
    recipes = [(profile(p), k) for _, p, k, _ in hits] + ([(sc, 1.0)] if sc else [])
    for rec, k in recipes:
        for key in NUM:
            if key in rec:
                m[key] += rec[key] * k
        for key in ("time", "weather"):
            for v, w in rec.get(key, {}).items():
                votes[key][v] = votes[key].get(v, 0) + w * k
        if "cam" in rec:
            votes["cam"][rec["cam"][0]] = votes["cam"].get(rec["cam"][0], 0) + rec["cam"][1] * k
        if "tint" in rec:
            for i in range(3):
                tint[i] += rec["tint"][i] * k
            tint_w += k
    # rule: moods compose by adding and clamping (two sad words are sadder, not twice as dark); a profile's sign
    # wins over a weaker opposite (cozy + lonely = a warm window in a big empty frame)
    for key in NUM:
        lo, hi = CLAMP.get(key, (-1, 1))
        m[key] = max(lo, min(hi, m[key]))
    m["tint"] = tuple(c / tint_w for c in tint) if tint_w else None
    m["tint_k"] = min(1.0, tint_w)
    for key in ("time", "weather", "cam"):
        if votes[key]:
            v, w = max(votes[key].items(), key=lambda kv: kv[1])
            # opposite camera votes cancel
            if key == "cam":
                w -= votes["cam"].get("high" if v == "low" else "low", 0)
            m[key] = v if w >= .35 else None
            m[key + "_w"] = w
        else:
            m[key] = None
    m["words"] = [(w, p, round(k, 2), how) for w, p, k, how in hits] + ([("<scale contrast>", "vast", 1.0, "rule")] if sc else [])
    return m


# ---------------------------------------------------------------------------------------------------------------
# applying the recipe to the scene (both renderers): choices the layout and the 3D world read
# ---------------------------------------------------------------------------------------------------------------
CLUTTER = {
    "kitchen": ["cup", "bowl", "bottle", "plate", "banana", "apple", "knife", "spoon", "orange", "wine glass", "broccoli", "teapot"],
    "table": ["cup", "bowl", "bottle", "book", "apple", "spoon", "orange"],
    "room": ["book", "chair", "cup", "teddy bear", "backpack", "clock", "bottle", "suitcase"],
    "bedroom": ["book", "teddy bear", "backpack", "cup", "suitcase", "clock"],
    "office": ["book", "cup", "chair", "bottle", "backpack", "clock"],
    "library": ["book", "book", "chair", "cup", "backpack"],
    "street": ["person", "car", "person", "bicycle", "person", "umbrella"],
    "field": ["person", "dog", "balloon", "kite", "ball"],
    "park": ["person", "dog", "balloon", "bicycle", "ball"],
    "beach": ["person", "umbrella", "ball", "bucket", "person"],
}
FESTIVE = ["balloon", "gift", "cake", "ball"]
FESTIVE_BIG = ["balloon"]   # around a big subject (a house): balloons read at any scale (people / flags drag the place to a street)
INDOOR = {"kitchen", "room", "bedroom", "office", "bathroom", "library", "classroom", "cafe", "restaurant", "supermarket",
          "garage", "studio", "table", "throne room", "station", "cave"}


def _explicit(scene, trace, text):
    said = " ".join(trace)
    from .understanding import SETTINGS
    toks = set(re.findall(r"[a-z]+", text.lower()))
    ex_time = "time=" in said or any(SETTINGS.get(t, (None,))[0] == "time" for t in toks)
    if ex_time and toks & {"morning", "sunrise", "dawn", "daybreak"} and not toks & {"noon", "midday", "night", "afternoon"}:
        ex_time = "morning"   # rule: a morning may still take a mood's low golden light (dawn), but never night
    ex_weather = bool(scene.get("weather")) or bool(toks & {"rain", "rainy", "snow", "snowing", "fog", "foggy", "mist",
                                                             "misty", "storm", "stormy", "sunny", "clear", "overcast", "cloudy"})
    ex_cam = bool(scene.get("camera")) or scene.get("framing") == "close" or bool(re.search(
        r"close[- ]?up|portrait|macro|aerial|from above|top view|bird'?s[- ]eye|from below|low angle|high angle|eye level|isometric", text.lower()))
    return ex_time, ex_weather, ex_cam


def _night_hint(scene, text, trace):
    """rule (night pixel round 3, knob moonnight=0): a moon or stars in the picture mean night, unless the prompt
    names its time ("an owl under a full moon" was drawn at noon with no moon)"""
    from .pixelcraft import on
    if not on("moonnight") or not on("atmos") or scene.get("time") == "night":
        return
    toks = set(re.findall(r"[a-z]+", text.lower()))
    moon = any(e.get("concept") in ("full moon", "crescent moon", "moon") for e in scene.get("entities", ())) \
        or bool(toks & {"moonlight", "moonlit", "starlit", "starry", "moonrise"}) or "under the stars" in text.lower() \
        or (bool(toks & {"firefly", "fireflies"}) and on("fireflies"))   # (night pixel2) fireflies glow at night
    if not moon:
        return
    from .understanding import SETTINGS
    if "time=" in " ".join(trace) or any(SETTINGS.get(t, (None,))[0] == "time" for t in toks - {"moon", "moonlight", "stars", "starry"}):
        return
    scene["time"] = "night"
    trace.append("mood: a moon / stars in the prompt -> night")


BARE_PLACE = {"autumn": "forest", "fall": "forest", "winter": "snow", "snow": "snow", "spring": "park", "summer": "beach",
              "rain": "street", "rainy": "street", "night": "field", "fog": "forest", "mist": "field"}


def _bare_season_hint(scene, text, trace):
    """rule (night pixel2, bareseason): a prompt that is only a season / weather word ("autumn", "winter", "rain") with
    nothing to draw gets the setting that shows it best - autumn woods, a snowfield, a park in spring, a summer beach,
    a rainy street - instead of an empty generic meadow (critic3 round 17)"""
    from .pixelcraft import on
    if not on("bareseason") or not on("atmos") or scene.get("entities") or scene.get("place"):
        return
    toks = [t for t in re.findall(r"[a-z]+", text.lower()) if t not in ("a", "an", "the", "in", "at", "of", "day", "time")]
    if len(toks) > 2:
        return
    for t in toks:
        if t in BARE_PLACE:
            scene["place"] = BARE_PLACE[t]
            if t in ("autumn", "fall") and not scene.get("season"):
                scene["season"] = "autumn"
            if t == "spring" and not scene.get("season"):
                scene["season"] = "spring"
            trace.append("mood: bare '%s' -> %s" % (t, scene["place"]))
            return


def _after_rain_hint(scene, text, trace):
    """rule (night pixel2, afterrain): "after the rain / after the storm" is the clearing, not the rain - no falling
    rain, a rainbow by day after a storm, and the ground wet with puddles holding the sky (atmos.after_rain)"""
    from .pixelcraft import on
    if not on("afterrain") or not on("atmos"):
        return
    low = text.lower()
    m = re.search(r"\bafter (the |a )?(rain|storm|rainstorm|thunderstorm|shower|downpour)\b", low)
    if not m:
        return
    if scene.get("weather") == "rain":
        scene["weather"] = None
    scene["_after_rain"] = True
    if "storm" in m.group(2) and scene.get("time") in ("day", None, "sunset"):
        fs = scene.setdefault("features", [])
        if "rainbow" not in fs:
            fs.append("rainbow")
    trace.append("mood: after the rain -> clearing sky, wet ground, puddles")


def _frozen_hint(scene, text, trace):
    """rule (night pixel2, frozen): "a frozen lake / pond / river", "skating on a pond" = winter: the water is ice
    (atmos.ice_over) and the shore is snowy"""
    from .pixelcraft import on
    if not on("frozen") or not on("atmos"):
        return
    low = text.lower()
    if re.search(r"\b(frozen|icy|iced[- ]over|ice[- ]covered)\s+(lake|pond|river|sea|bay|harbou?r|canal|stream|waterfall)", low) \
            or re.search(r"\b(skating|skaters?|ice[- ]skat\w*)\b.*\b(lake|pond|river|canal)\b", low):
        scene["_frozen"] = True
        if not scene.get("season"):
            scene["season"] = "winter"
        trace.append("mood: frozen water -> ice, winter")


BURN_PRE = {"burning", "flaming", "blazing", "smouldering", "smoldering"}


def _burn_hint(scene, text, trace):
    """rule (night pixel2, burning): "a burning castle" / "a house on fire" / "a barn in flames" = that thing burns
    (atmos.burning draws the flames on it); the separate campfire that "on fire" used to add is dropped"""
    from .pixelcraft import on
    if not on("burning") or not on("atmos"):
        return
    w = re.findall(r"[a-z]+", text.lower())
    tg = set()
    stop = {"a", "an", "the", "is", "are", "and", "of", "with"}
    for i, t in enumerate(w):
        if t in BURN_PRE:
            for n in w[i + 1:i + 3]:
                if n in stop:
                    break
                tg |= {n, n[:-1] if n.endswith("s") else n}
        if (t in ("on", "in") and i + 1 < len(w) and w[i + 1] in ("fire", "flames", "flame")) or t == "ablaze":
            for n in w[max(0, i - 2):i]:
                if n not in stop:
                    tg |= {n, n[:-1] if n.endswith("s") else n}
            if t in ("on", "in"):
                ents = scene.get("entities") or []
                keep = [e for e in ents if not ((e.get("word") or "") in ("fire", "flames", "flame") or
                                                 (e.get("concept") in ("campfire", "fire") and (e.get("word") or "") in ("fire", "flames", "flame", "")))]
                if len(keep) < len(ents) and len(keep):
                    scene["entities"][:] = keep
    if w and set(w) & {"erupting", "erupts", "eruption", "erupt", "erupted"}:
        scene["_erupt"] = True   # (atmos.erupt draws the lava fountain + ash plume on the volcano)
    tg -= {"fire", "flames", "flame", "on", "in"}
    if tg:
        scene["_burning"] = tg
        trace.append("mood: burning -> flames on %s" % ",".join(sorted(tg)))


def _firefly_hint(scene, text, trace):
    """rule (night pixel2, fireflies): fireflies are a swarm of tiny lights the pixel renderer draws over the scene
    (atmos.fireflies), not a big beetle object (they were drawn as two giant black beetles)"""
    from .pixelcraft import on
    if not on("fireflies") or not on("atmos"):
        return
    ents = scene.get("entities") or []
    keep = [e for e in ents if (e.get("word") or "").lower() not in ("firefly", "fireflies")]
    if len(keep) < len(ents) and keep is not None:
        scene["entities"][:] = keep
        scene["_fireflies"] = True
        trace.append("mood: fireflies -> a swarm of lights, not beetle objects")


def _sunset_hint(scene, text, trace):
    """rule (night pixel2, setsun): "the setting sun / the rising sun / a sunset glow" means a low sun: sunset time
    unless the prompt names another time ("a couple against the setting sun" was drawn at noon)"""
    from .pixelcraft import on
    if not on("setsun") or not on("atmos") or scene.get("time") == "sunset":
        return
    low = text.lower()
    if not re.search(r"\b(setting|sinking|rising) sun\b", low):
        return
    toks = set(re.findall(r"[a-z]+", low))
    from .understanding import SETTINGS
    if any(SETTINGS.get(t, (None,))[0] == "time" for t in toks - {"sun", "setting", "rising", "sinking"}):
        return
    scene["time"] = "sunset"
    if "rising sun" in low:
        scene["_dawn"] = True
    trace.append("mood: a setting / rising sun -> low sun")


CANDLE_WORDS = {"candlelight", "candlelit", "lamplight", "lamplit"}


def _candle_hint(scene, text, trace):
    """rule (night pixel2, candlelit): "by candlelight / candlelit / lamplight" is a dark interior lit by a warm flame:
    night unless the prompt names its time, a room when it names no place, and a candle on hand if no light source
    is named (critic P13: "a wizard reading a giant spellbook by candlelight" was a bright street at noon)"""
    from .pixelcraft import on
    if not on("candlelit") or not on("atmos"):
        return
    low = text.lower()
    toks = set(re.findall(r"[a-z]+", low))
    if not (toks & CANDLE_WORDS or "candle light" in low or "lamp light" in low):
        return
    from .understanding import SETTINGS
    if not any(SETTINGS.get(t, (None,))[0] == "time" for t in toks - {"candlelight", "candlelit"}):
        scene["time"] = "night"
    if not scene.get("place"):
        scene["place"] = "room"
    if not any(e.get("concept") in ("candle", "lantern", "lamp", "torch", "campfire", "fireplace", "oil lamp")
               for e in scene.get("entities") or ()):
        scene["_candle"] = True   # pixel: atmos.candle_room draws a small candle by the subject and its light
    trace.append("mood: candlelight -> lamp-lit interior at night")


def _sky_show(scene, text):
    """rule (night pixel round 3, skyshow=0 off): a prompt that names something to see in the sky (northern lights,
    stars, a rainbow, fireworks) never gets a mood's fog / rain / snow vote that would hide it"""
    from .pixelcraft import on
    if not on("skyshow") or not on("atmos"):
        return False
    toks = set(re.findall(r"[a-z]+", text.lower()))
    return bool(set(scene.get("features") or ()) & {"aurora", "rainbow", "fireworks", "meteor"}) \
        or bool(toks & {"starry", "stars", "aurora", "milky", "constellation", "constellations", "starlit"})


def _fog_hint(scene, text, trace, renderer):
    """rule (night pixel round 3, knob mistfog=0): "misty / foggy" outdoors is fog weather in pixel art (the parser
    kept it only as a mood word, so the haze was a per-row band that posterised into stripes)"""
    from .pixelcraft import on
    if renderer != "pixel" or not on("mistfog") or not on("atmos") or scene.get("weather") or scene.get("place") in INDOOR | {"space", "underwater"}:
        return
    toks = set(re.findall(r"[a-z]+", text.lower()))
    if toks & {"misty", "foggy", "fog", "mist", "fogbound", "hazy"}:
        scene["weather"] = "fog"
        if not toks & {"foggy", "fog", "fogbound"}:
            scene["weather_src"] = "mist"   # rule: mist / haze is a lighter fog than "foggy" (atmos.fog2)
        trace.append("mood: misty / foggy -> fog weather")


def _season_hint(scene, text, trace):
    """rule (night pixel round 3, leafseason=0): fallen / autumn leaves, fall foliage, pumpkins in a field = autumn"""
    from .pixelcraft import on
    if not on("leafseason") or not on("atmos") or scene.get("season"):
        return
    t = text.lower()
    if re.search(r"(fallen|autumn|fall|falling|dry|dead|red|orange|golden) leaves|fall foliage|autumn foliage|pumpkin patch", t):
        scene["season"] = "autumn"
        trace.append("mood: fallen leaves -> autumn")


def apply(scene, text, trace, renderer="pixel"):
    """decide the mood's scene-level choices (time, weather, camera, framing, supporting objects) before layout,
    and store the grade recipe in scene['mood'] for the renderers' finishing passes. Returns the recipe or None."""
    import os
    _night_hint(scene, text, trace)
    _sunset_hint(scene, text, trace)
    _candle_hint(scene, text, trace)
    _firefly_hint(scene, text, trace)
    _burn_hint(scene, text, trace)
    _frozen_hint(scene, text, trace)
    _after_rain_hint(scene, text, trace)
    _bare_season_hint(scene, text, trace)
    if re.search(r"\b(spray[- ]?paint\w*|tags|tagged|graffit\w*|street art|murals?)\b", text.lower()):
        from .pixelcraft import on as _on2
        for e in scene.get("entities") or ():
            if e.get("concept") == "wall" and "graffiti" not in (e.get("word") or "") and _on2("graffiti2"):
                e["word"] = "graffiti " + (e.get("word") or "wall")   # (night pixel2) the wall carries the tags
                trace.append("mood: spray paint / tags -> graffiti on the wall")
    _fog_hint(scene, text, trace, renderer)
    _season_hint(scene, text, trace)
    if renderer == "pixel" and (scene.get("vary") or {}).get("mood", "neutral") in ("warm", "neutral"):
        from .pixelcraft import on as _on
        from .atmos import snowy as _snowy
        if _on("atmos") and _on("snowcool") and _snowy(scene) and scene.get("time") == "day":
            scene.setdefault("vary", {})["mood"] = "cool"   # rule: the warm day grade turns snow into sand; snow days grade cool
            trace.append("mood: snowy day -> cool grade (not warm)")
    if os.environ.get("PYDRAW_MOOD", "1") == "0":
        return None
    m = compose_mood(text, renderer)
    if m is None:
        return None
    scene["mood"] = m
    if renderer == "pixel" and m.get("warm", 0) > 0:
        from .pixelcraft import on as _on
        from .atmos import snowy as _snowy
        if _on("atmos") and _on("snowcool") and _snowy(scene) and scene.get("time") == "day":
            m["warm"] = 0.0   # rule: a warm mood grade on a snow day turns the snow to sand: keep it neutral
    trace.append("mood: %s" % ", ".join("%s->%s%s" % (w, p, "" if how == "hand" else "(%s)" % how) for w, p, _, how in m["words"]))
    if scene.get("unknown"):
        mw = {w for w, _, _, _ in m["words"]}
        scene["unknown"] = [u for u in scene["unknown"] if u not in mw]
    ex_time, ex_weather, ex_cam = _explicit(scene, trace, text)
    place = scene.get("place")
    indoor = place in INDOOR
    styled = scene.get("style") is not None
    named_colour = any(e.get("color") and e.get("color_explicit", True) for e in scene["entities"])
    v = scene.setdefault("vary", {})
    did = []
    # rule: time of day - only if the prompt names none; indoors only night (lamps) matters
    if m["time"] and (not ex_time or (ex_time == "morning" and m["time"] == "sunset")) and not styled:
        t = m["time"]
        if indoor and t == "sunset":
            t = "night" if m["glow"] > .3 else scene["time"]
        if t != scene["time"]:
            scene["time"] = t
            did.append("time=%s" % t)
    # rule: the mood's colour palette replaces the random colour mood of variation
    v["mood"] = "neutral"
    # rule: weather - only outdoors and only if the prompt names none
    wv = m["weather_w"] if m["weather"] else 0
    if m["weather"] == "fog" and renderer == "3d" and wv < .6:
        # rule (3d): the world's fog weather is a whiteout; a light mood fog becomes an overcast sky + depth haze
        if not ex_weather and not indoor:
            scene["overcast"] = True
            did.append("overcast sky")
    elif m["weather"] and not ex_weather and not indoor and place not in ("space", "underwater", "sky") and not styled \
            and not _sky_show(scene, text):
        scene["weather"] = m["weather"]
        scene["weather_src"] = "mood"   # read by atmos.fog2: a mood's fog is a light haze, not a fog bank
        did.append("weather=%s" % m["weather"])
    # rule: camera height - low angle for power, high angle for smallness; never against the prompt's own camera
    if m["cam"] and not ex_cam:
        scene["camera"] = m["cam"]
        did.append("camera=%s" % m["cam"])
    ents = scene["entities"]
    single = len(ents) == 1 and ents[0].get("count", 1) == 1 and not scene["relations"]
    # rule: subject size in frame: towering (majestic) .. small and lost (lonely); a close-up keeps its framing
    if abs(m["scale"]) > .05 and scene.get("framing") != "close":
        k = math.exp(.55 * m["scale"])
        if scene.get("camera") == "low":
            k = min(k, 1.12)   # rule: a low camera already makes the subject tower; bigger would crop its head
        v["size_k"] = v.get("size_k", 1.0) * k
        did.append("subject size x%.2f" % k)
    # rule: negative space puts a lone subject on a third, facing into the empty side
    if m["space"] > .45 and single and not ents[0].get("side"):
        import zlib
        side = "left" if zlib.crc32(text.encode()) % 2 else "right"
        ents[0]["side"] = side
        if not ents[0].get("facing"):
            ents[0]["facing"] = "right" if side == "left" else "left"
        did.append("subject on the %s third, facing the empty side" % side)
    if m["sym"] > .5 and single and not ents[0].get("side"):
        v["horizon_dy"] = 0.0
        did.append("level, centred")
    # rule: crowding - a chaotic / bustling scene gets supporting objects of its setting, scattered
    if m["crowd"] > .45 and not named_colour:
        pool = list(CLUTTER.get(place or "field", CLUTTER["field"]))
        if any(w[1] == "festive" for w in m["words"]):
            from .registry import CONCEPTS as _C
            big = ents and float(_C.get(ents[0]["concept"], {}).get("height", 1)) > 3
            pool = (FESTIVE_BIG if big else FESTIVE) + ([] if big else pool)
        from .registry import CONCEPTS
        have = {e["concept"] for e in ents}
        n_add = int(round(2 + 5 * m["crowd"])) - len(ents)
        import random as _r
        rr = _r.Random(len(text))
        rr.shuffle(pool)
        added = []
        for c in pool:
            if n_add <= 0:
                break
            if c not in CONCEPTS or c in have:
                continue
            cnt = 4 if c == "person" else 3 if (c == "balloon" and len(pool) == 1) else 1
            ents.append({"concept": c, "word": c, "count": cnt, "color": None,
                         "shade": 1.0, "size": 1.0, "pose": None, "facing": rr.choice(("left", "right")), "stack": False,
                         "material": None, "color2": None, "pattern": None, "hair": None, "beard": None, "expression": None,
                         "color_explicit": False, "mood_clutter": True})
            have.add(c)
            added.append(c)
            n_add -= 1
        if added and m["tilt"] > .5 and m["crowd"] > .7:
            # rule (cartoon chaos): a couple of the small things are mid-air, flung
            small = [e for e in ents if e.get("mood_clutter") and e["concept"] in ("plate", "cup", "spoon", "book", "bowl", "knife", "apple", "orange", "banana")]
            for e in small[:2]:
                e["pose"] = "flying"
            if small:
                did.append("%s flung into the air" % " and ".join(e["concept"] for e in small[:2]))
        if added:
            did.append("crowded with %s" % ", ".join(added))
            if all(e.get("mood_clutter") for e in ents) and place in INDOOR:
                # rule: a crowded room with no named subject is seen from further back (the mess, not one thing)
                scene["distance"] = "far"
                did.append("pulled back to show the whole room")
    if m["crowd"] < -.5:
        scene["sparse"] = True   # read by the pixel composer (no decorative flowers) and the 3D world (no hero trees)
        did.append("sparse dressing")
    trace.append("mood: scene <- %s" % ("; ".join(did) or "grade only"))
    trace.append("mood: grade warm=%+.2f sat=%+.2f con=%+.2f bright=%+.2f fog=%.2f vig=%.2f tilt=%+.2f glow=%+.2f" % (
        m["warm"], m["sat"], m["con"], m["bright"], m["fog"], m["vig"], m["tilt"], m["glow"]))
    return m


# ---------------------------------------------------------------------------------------------------------------
# finishing passes
# ---------------------------------------------------------------------------------------------------------------
def _gains(m):
    """per-channel gains for highlights and shadows from warmth + tint: warm = gold highlights, cool = blue shadows"""
    w = m["warm"]
    hi = [1 + .12 * w, 1 + .02 * w, 1 - .16 * w]
    lo = [1 + .06 * w, 1 + .0 * w, 1 - .12 * w]
    if m.get("tint"):
        t = m["tint"]
        mean = sum(t) / 3.0
        k = .22 * m.get("tint_k", 1.0)
        for i in range(3):
            g = 1 + k * (t[i] - mean) / max(mean, 1)
            hi[i] *= g
            lo[i] *= g
    return hi, lo


def grade_px(cv, scene, skip=(), y0=None):
    """pixel renderer: mood grade on the canvas before palette snap (so the palette is built from the moody colours).
    Objects whose colour the prompt named (skip) keep their hue; they still get exposure / contrast."""
    m = scene.get("mood")
    if not m:
        return
    lit_px = glow_find(cv, scene)
    hi, lo = _gains(m)
    sat = 1 + .55 * m["sat"]
    con = 1 + .45 * m["con"]
    br = m["bright"]
    gam = 2 ** (-.45 * br)   # rule: exposure as a gamma (keeps black and white points)
    fog = m["fog"] * (.3 if scene.get("weather") == "fog" else .55)   # rule: weather fog already hazes the horizon
    H, W = cv.h, cv.w
    hz = (205, 210, 215) if m["warm"] < .2 else (235, 215, 190)
    if m.get("tint") and fog:
        hz = tuple(.6 * hz[i] + .4 * m["tint"][i] for i in range(3))
    if scene.get("time") == "night":
        hz = tuple(c * .35 for c in hz)
    yh = y0 if y0 is not None else H * .5
    from .pixelcraft import on as _on
    floor = scene.get("time") == "night" and br < 0 and _on("nightfloor") and _on("atmos")
    near = getattr(cv, "near_bg", None)   # near scenery (framing pines) stays out of the haze like a subject
    if near is not None:
        near = near.tolist()
    import os as _os
    parts = getattr(cv, "part", None) if "pskingrade=0" not in _os.environ.get("PYDRAW_EXP", "") else None
    hi_s, lo_s = tuple(1 + (v - 1) * .4 for v in hi), tuple(1 + (v - 1) * .4 for v in lo)
    sat_s = 1 + (sat - 1) * .25
    for y in range(H):
        row, idr = cv.px[y], cv.ids[y]
        prow = parts[y] if parts is not None else None
        fy = max(0.0, 1 - abs(y - yh) / (H * .45)) if fog else 0.0   # rule (pixel): mood fog thickens toward the horizon
        for x in range(W):
            p = row[x]
            obj = idr[x]
            keep = skip and obj in skip
            r, g, b = p[0] / 255, p[1] / 255, p[2] / 255
            l = .3 * r + .59 * g + .11 * b
            if not keep:
                hi_, lo_, sat_ = hi, lo, sat
                if prow is not None and prow[x] in (14, 100):
                    # rule (wave 14 figures2, pskingrade): skin takes a quarter of the mood's saturation push and
                    # less of its colour cast - a joyful grade turned pale faces yellow-orange, a sad one grey
                    hi_, lo_, sat_ = hi_s, lo_s, sat_s
                s = l * l * (3 - 2 * l)
                r *= hi_[0] * s + lo_[0] * (1 - s)
                g *= hi_[1] * s + lo_[1] * (1 - s)
                b *= hi_[2] * s + lo_[2] * (1 - s)
                l2 = .3 * r + .59 * g + .11 * b
                r, g, b = l2 + (r - l2) * sat_, l2 + (g - l2) * sat_, l2 + (b - l2) * sat_
            r, g, b = (.5 + (r - .5) * con), (.5 + (g - .5) * con), (.5 + (b - .5) * con)
            r, g, b = max(0, r) ** gam, max(0, g) ** gam, max(0, b) ** gam
            if fog:
                a = fog * fy * (.2 if obj or (near is not None and near[y][x]) else 1.0)   # rule: subjects stand in front of the haze, the distance sinks into it
                r += (hz[0] / 255 - r) * a
                g += (hz[1] / 255 - g) * a
                b += (hz[2] / 255 - b) * a
            if floor and not obj and not (near is not None and near[y][x]):
                l3 = .3 * r + .59 * g + .11 * b
                if l3 < .14:   # rule (night pixel round 3, nightfloor): a dark night keeps a navy floor in the sky
                    f_ = .7 * (1 - l3 / .14)   # and ground, so near silhouettes (framing pines) still read against it
                    r += (.075 - r) * f_; g += (.085 - g) * f_; b += (.16 - b) * f_
            p[0], p[1], p[2] = min(255, r * 255), min(255, g * 255), min(255, b * 255)
    if m["vig"] > .05:
        # rule (pixel): a stepped vignette (3 flat rings) - smooth falloff would band into noise after the palette snap
        k = .32 * m["vig"]
        from .pixelcraft import on as _on
        if scene.get("time") == "night" and _on("nightvig"):
            k *= .45   # rule (night pixel round 3): night is already dark at the edges; a full vignette crushed the
            # frame to black with a hard stepped rectangle in the middle
        # rule (night pixel2, vigroom): in a room the rings fall on a flat painted wall and read as a big bright dome
        # over the window ("a cozy kitchen in the morning"): pixel rooms get no vignette (the light is in the room)
        from .scenes import INDOOR as _IN
        if scene.get("place") in _IN and _on("vigroom"):
            k = 0.0
        e0, e1, e2 = .38, .6, .8
        cv.vig_params = (k, e0, e1, e2)   # night pixel2: atmos.sky_ramp re-applies the same rings to its sky bands
        for y in range(H):
            row = cv.px[y]
            for x in range(W):
                d = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / ((W / 2) ** 2 * 2)
                step = 0 if d < e0 else 1 if d < e1 else 2 if d < e2 else 3
                if step and k:
                    f = 1 - k * step / 3
                    p = row[x]
                    p[0] *= f; p[1] *= f; p[2] *= f
    glow_paint(cv, lit_px)
    tilt_px(cv, scene)


BUILDINGS = {"house", "cabin", "cottage", "castle", "church", "lighthouse", "barn", "mansion", "hut", "tower", "temple",
             "skyscraper", "building", "shop", "school", "hotel", "palace", "windmill", "igloo", "chapel", "cathedral"}


def _is_building(concept):
    from .registry import CONCEPTS
    info = CONCEPTS.get(concept) or {}
    return concept in BUILDINGS or (info.get("open_vocab") or {}).get("family") == "building"


def glow_find(cv, scene):
    """rule (practical lights): cozy / festive evenings light every building's windows warm amber (glass pixels =
    light, low-saturation blues inside a building), with a faint warm spill around them; abandoned buildings get
    dark, dead windows instead"""
    m = scene.get("mood")
    idc = getattr(cv, "id_concept", None)
    if not m or not idc or abs(m["glow"]) < .3:
        return []
    lit = m["glow"] > 0
    if lit and scene.get("time") not in ("sunset", "night"):
        return []
    bids = {k for k, c in idc.items() if _is_building(c)}
    if not bids:
        return []
    H, W = cv.h, cv.w
    # rule: glass = pixels clearly bluer than their own building's average (at night every wall is bluish), and
    # only in buildings that don't already light their own windows
    stat = {}
    for y in range(H):
        row, idr = cv.px[y], cv.ids[y]
        for x in range(W):
            k = idr[x]
            if k in bids:
                r, g, b = row[x]
                s_ = stat.setdefault(k, [0, 0.0, 0])
                s_[0] += 1
                s_[1] += b - r
                s_[2] += r > 200 and 150 < g < 230 and b < 160
    hits = []
    for y in range(H):
        row, idr = cv.px[y], cv.ids[y]
        for x in range(W):
            k = idr[x]
            if k not in bids:
                continue
            r, g, b = row[x]
            n_, sbr, namber = stat[k]
            amber = r > 200 and 150 < g < 230 and b < 160
            if not lit:
                if amber:
                    row[x][0], row[x][1], row[x][2] = 48, 52, 60
                continue
            if namber > .01 * n_:
                if amber:
                    hits.append((x, y))   # the concept lit its own windows: keep them lit through the grade
                continue
            if (b - r) > sbr / n_ + 35 and b > 90:
                hits.append((x, y))
    if not lit:
        return []
    from collections import Counter
    per = Counter(cv.ids[y][x] for x, y in hits)
    return [(x, y) for x, y in hits if per[cv.ids[y][x]] < .3 * stat[cv.ids[y][x]][0]]


def glow_paint(cv, hits):
    if not hits:
        return
    H, W = cv.h, cv.w
    bids = {cv.ids[y][x] for x, y in hits}
    for x, y in hits:
        p = cv.px[y][x]
        p[0], p[1], p[2] = 255, 196, 100
    # warm spill: a few pixels around each lit window (wall and ground), not on other objects
    spill = {}
    for x, y in hits[::2]:
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and (cv.ids[yy][xx] in bids or not cv.ids[yy][xx]):
                    d = (dx * dx + dy * dy) ** .5
                    spill[(xx, yy)] = max(spill.get((xx, yy), 0), .35 * (1 - d / 4.3))
    for (x, y), a in spill.items():
        p = cv.px[y][x]
        if p[0] == 255 and p[1] == 196:
            continue
        p[0] += (255 - p[0]) * a; p[1] += (180 - p[1]) * a; p[2] += (90 - p[2]) * a


def _tilt_deg(m):
    return 9.0 * m["tilt"] if abs(m["tilt"]) > .12 else 0.0


def tilt_px(cv, scene):
    """rule (dutch angle): rotate the whole canvas (colours and object ids together, nearest neighbour so pixel
    art stays crisp) and zoom just enough that no empty corner shows"""
    m = scene.get("mood")
    deg = _tilt_deg(m) if m else 0.0
    if not deg:
        return
    H, W = cv.h, cv.w
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    z = 1.0 / (abs(ca) + abs(sa))   # rule: zoom so the rotated frame covers the canvas
    cx, cy = W / 2, H / 2
    src_px = [[list(p) for p in row] for row in cv.px]
    src_id = [list(r) for r in cv.ids]
    for y in range(H):
        for x in range(W):
            dx, dy = (x + .5 - cx) * z, (y + .5 - cy) * z
            sx = int(cx + dx * ca + dy * sa)
            sy = int(cy - dx * sa + dy * ca)
            sx = min(W - 1, max(0, sx))
            sy = min(H - 1, max(0, sy))
            q = src_px[sy][sx]
            p = cv.px[y][x]
            p[0], p[1], p[2] = q[0], q[1], q[2]
            cv.ids[y][x] = src_id[sy][sx]


def grade_np(out, n, tm, idm, scene, tod):
    """3D renderer: mood grade on the (n*n, 3) display-referred image, before the colour check (so named colours are
    restored afterwards). Fog uses the depth buffer: far things sink into the haze, the subject stays clear."""
    import numpy as np
    m = scene.get("mood")
    if not m:
        return out
    hi, lo = _gains(m)
    l = (out * np.array([.3, .59, .11])).sum(-1, keepdims=True).clip(0, 1)
    s = l * l * (3 - 2 * l)
    out = out * (np.array(hi)[None] * s + np.array(lo)[None] * (1 - s))
    l2 = (out * np.array([.3, .59, .11])).sum(-1, keepdims=True)
    out = l2 + (out - l2) * (1 + .6 * m["sat"])
    out = .5 + (out - .5) * (1 + .5 * m["con"])
    out = np.clip(out, 0, 1) ** (2 ** (-.5 * m["bright"]))
    if m["fog"] > .02:
        t = np.where(np.isfinite(tm), tm, 1e9)
        objt = t[idm >= 0] if (idm >= 0).any() else t[t < 1e8]
        tf = float(np.median(objt)) if objt.size else 10.0
        dens = 1 - np.exp(-np.maximum(t - .6 * tf, 0) / (tf * 2.2) * 1.6 * m["fog"])
        dens = np.minimum(dens, .85 * m["fog"] + .1)
        hz = np.array((205, 210, 215) if m["warm"] < .2 else (235, 215, 190), float) / 255
        if m.get("tint"):
            hz = .65 * hz + .35 * np.array(m["tint"]) / 255
        if tod == "night":
            hz = hz * .3
        elif tod == "sunset":
            hz = hz * np.array([1.0, .88, .8])
        out = out + (hz[None] - out) * dens[:, None]
    yy, xx = np.mgrid[0:n, 0:n]
    if m["vig"] > .05:
        d = (((xx - n / 2) ** 2 + (yy - n / 2) ** 2) / ((n / 2) ** 2 * 2)).reshape(-1, 1)
        out = out * (1 - .55 * m["vig"] * d ** 1.5)
    return np.clip(out, 0, 1)


def post_image(im, scene):
    """3D renderer: dutch angle on the final PIL image (bicubic rotate + zoom to cover)"""
    m = scene.get("mood")
    deg = _tilt_deg(m) if m else 0.0
    if not deg:
        return im
    from PIL import Image
    W, H = im.size
    a = math.radians(deg)
    z = abs(math.cos(a)) + abs(math.sin(a))
    r = im.rotate(deg, resample=Image.BICUBIC)
    big = r.resize((int(W * z + .5), int(H * z + .5)), Image.BICUBIC)
    ox, oy = (big.size[0] - W) // 2, (big.size[1] - H) // 2
    return big.crop((ox, oy, ox + W, oy + H))
