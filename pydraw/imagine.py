"""Imagination rules (parser side): impossible pictures by composing what the system already knows.

Hooks in parse(): pre(toks) rewrites imaginative phrases into plain ones and remembers a PLAN; post(scene) attaches
the plan to the entities (entity["imagine"]) or swaps in DERIVED concepts that are registered on the fly (a model
built from other models by pydraw3d/imagine.py, drawn by both renderers). Rules, not prompts:

  material   "X made of Y", "X carved from Y", "a Y X" (Y a stuff word: chocolate house, glass elephant, ice dragon)
             -> X keeps its shape, takes Y's material. Unlisted stuff words get a material from their WordNet kind
             (food / plant / mineral / metal / gem / fabric / animal) and their own model's colour and pattern.
  shape      "X shaped like Y", "X in the shape of Y", "a Y-shaped X": shapeless stuff (cloud, hedge, cake, jelly)
             becomes Y made of that stuff; a solid thing becomes a MORPH: Y's body with X's function parts.
  chimeras   named mythical creatures are recipes over family models (griffin = lion body + eagle head + wings);
             "X with (Y) wings / legs / horn / tail / fins / tentacles", "winged X", "two-headed X",
             "X with a Y for a head" graft parts.
  surreal    tiny X on a small Y (X shrinks to Y's scale), lone giant small things (+ a person for scale),
             floating islands, "X with a garden on its back" / "trees growing on X", upside-down and melting things.
Every decision is logged in the trace with the prefix "imagine:".
"""
import os
import re

from .registry import CONCEPTS

# ---------------------------------------------------------------- vocabulary
# stuff word -> skin (pydraw3d/imagine.py SKINS); adjective forms included
STUFF = {
    "cheese": "cheese", "cheddar": "cheese", "chocolate": "chocolate", "cocoa": "chocolate", "fudge": "chocolate",
    "cake": "cake", "sponge": "cake", "frosting": "frosting", "icing": "frosting", "candy": "candy", "candies": "candy",
    "lollipop": "candy", "lollipops": "candy", "sweets": "candy", "gingerbread": "gingerbread", "bread": "bread",
    "toast": "bread", "dough": "bread", "pastry": "bread", "cookie": "cookie", "cookies": "cookie", "biscuit": "cookie",
    "jelly": "jelly", "jello": "jelly", "gummy": "jelly", "gelatin": "jelly", "honey": "honey", "sugar": "sugar",
    "marshmallow": "marshmallow", "marshmallows": "marshmallow", "ice cream": "ice cream",
    "glass": "glass", "glassy": "glass", "crystal": "crystal", "crystals": "crystal", "crystalline": "crystal",
    "diamond": "crystal", "diamonds": "crystal", "ruby": "crystal", "emerald": "crystal", "sapphire": "crystal", "amethyst": "crystal",
    "quartz": "crystal", "ice": "ice", "icy": "ice", "water": "water", "bubbles": "bubble", "bubble": "bubble",
    "gold": "gold", "silver": "silver", "metal": "metal", "metallic": "metal", "steel": "metal", "iron": "metal",
    "tin": "metal", "aluminum": "metal", "aluminium": "metal", "chrome": "chrome", "bronze": "bronze", "brass": "bronze",
    "copper": "copper", "rusty": "rust", "rust": "rust",
    "stone": "stone", "rock": "stone", "rocks": "stone", "granite": "stone", "concrete": "stone", "marble": "marble",
    "jade": "jade", "clay": "clay", "terracotta": "clay", "ceramic": "porcelain", "porcelain": "porcelain",
    "wood": "wood", "wooden": "wood", "timber": "wood", "bamboo": "bamboo", "wicker": "wicker", "straw": "straw",
    "hay": "straw", "paper": "paper", "origami": "paper", "papercraft": "paper", "cardboard": "cardboard",
    "plastic": "plastic", "lego": "lego", "legos": "lego", "voxel": "voxel", "voxels": "voxel", "pixelated": "voxel",
    "minecraft": "voxel", "blocky": "voxel", "balloon": "balloon", "balloons": "balloon", "inflatable": "balloon",
    "rubber": "rubber", "knitted": "knit", "knit": "knit", "crocheted": "knit", "crochet": "knit", "wool": "knit",
    "woolen": "knit", "woollen": "knit", "yarn": "knit", "felt": "felt", "plush": "plush", "stuffed": "plush",
    "leather": "leather", "denim": "denim", "fur": "fur",
    "cloud": "cloud", "clouds": "cloud", "cloudy": "cloud", "smoke": "smoke", "snow": "snow", "sand": "sand",
    "leaves": "leaves", "leafy": "leaves", "hedge": "leaves", "hedges": "leaves", "topiary": "leaves", "moss": "moss",
    "mossy": "moss", "grass": "moss", "flowers": "flowers", "flower": "flowers", "floral": "flowers", "petals": "flowers",
    "fire": "fire", "flames": "fire", "flame": "fire", "flaming": "fire", "fiery": "fire", "burning": "fire",
    "lava": "lava", "magma": "lava", "molten": "lava", "neon": "neon", "light": "light", "glowing": "light",
    "rainbow": "rainbow", "brick": "brick", "bricks": "brick", "bone": "bone", "bones": "bone", "coral": "coral",
}
GEM_COLOR = {"ruby": (200, 30, 60), "emerald": (40, 170, 90), "sapphire": (40, 80, 210), "amethyst": (150, 80, 200),
             "diamond": (225, 240, 250), "diamonds": (225, 240, 250), "quartz": (240, 230, 240)}
# adjective-style use ("a Y X") is allowed for these only when X is an animal or a building (elementals)
ELEMENTAL = {"ice", "icy", "water", "fire", "flames", "flame", "flaming", "fiery", "burning", "lava", "magma", "molten",
             "cloud", "clouds", "cloudy", "smoke", "snow", "sand", "light", "glowing", "rainbow", "bubble", "bubbles",
             "grass", "flower", "flowers", "leaves", "rock", "rocks", "bone", "bones", "honey", "sugar", "neon", "light"}
# these stuff words are colours / ordinary attributes before a noun; only "made of" turns them into materials
NOT_ADJUNCT = {"gold", "silver", "golden", "tin", "iron", "toast", "sponge", "light", "fur", "rock", "cake", "flower",
               "petals", "hay", "straw", "honey", "bubble", "bubbles", "felt", "sugar", "crystal", "diamond", "diamonds",
               "water", "cookie", "cookies", "biscuit", "stuffed", "grass", "leaves", "bone", "bones"}
# frequent compounds that are things of their own, not "a thing made of stuff"
COMPOUNDS = set("""
ice_cream ice_cube ice_skate ice_skates ice_rink ice_hockey ice_pop ice_bucket ice_pack ice_berg ice_age ice_tea
fire_truck fire_engine fire_hydrant fire_place fire_fighter fire_man fire_station fire_pit fire_works fire_alarm
fire_extinguisher fire_escape fire_wood fire_ant fire_fly fire_ball fire_department fire_hose
water_bottle water_lily water_tower water_fountain water_park water_gun water_buffalo water_melon water_balloon
paper_towel paper_towels paper_plate paper_cup paper_bag paper_clip paper_weight paper_lantern
cheese_grater cheese_board cheese_knife chocolate_chip chocolate_milk chocolate_bar candy_bar candy_store candy_shop
candy_cane candy_apple candy_floss bread_knife bread_basket bread_box cookie_jar cookie_cutter cookie_monster
cake_stand cake_pan cake_tin glass_ceiling stone_age rock_band rock_star rock_climber snow_globe snow_leopard
snow_plow snow_man snow_mobile snow_owl snow_boots sand_dune sand_box sand_paper lava_lamp light_bulb light_house
light_saber light_switch light_post metal_detector wood_pecker wood_stove rubber_duck rubber_band rubber_boots
balloon_animal bubble_wrap bubble_tea neon_sign neon_lights brick_wall brick_road grass_hopper flower_pot
flower_vase flower_bed flower_shop flower_field leather_jacket leather_boots plastic_bag plastic_bottle
crystal_ball glass_slipper glass_bottle glass_jar honey_bee honey_pot honey_comb jelly_fish jelly_bean jelly_beans
bone_marrow coral_reef cloud_nine smoke_detector smoke_stack wool_hat sugar_cane sugar_cube
""".split())
FOODISH = ("food.n.01", "food.n.02", "foodstuff.n.02", "beverage.n.01", "dish.n.02", "baked_goods.n.01", "edible_fruit.n.01")
# shapeless stuff: "a cloud shaped like a sheep" is a sheep made of cloud
AMORPHOUS = {"cloud": "cloud", "clouds": "cloud", "smoke": "smoke", "steam": "smoke", "fog": "smoke", "jelly": "jelly",
             "jello": "jelly", "gelatin": "jelly", "bush": "leaves", "hedge": "leaves", "shrub": "leaves", "topiary": "leaves",
             "cake": "cake", "cheese": "cheese", "chocolate": "chocolate", "cookie": "cookie", "bread": "bread",
             "ice": "ice", "snow": "snow", "sand": "sand", "balloon": "balloon", "fire": "fire", "flames": "fire",
             "water": "water", "candy": "candy", "ice cream": "ice cream", "lava": "lava", "pancake": "bread",
             "marshmallow": "marshmallow", "moss": "moss", "flowers": "flowers", "light": "light", "neon": "neon",
             "crystal": "crystal", "glass": "glass", "rock": "stone", "stone": "stone", "clay": "clay", "paper": "paper",
             "yarn": "knit", "wool": "knit", "lego": "lego", "legos": "lego", "bubble": "bubble", "bubbles": "bubble"}
SHAPE_PHRASES = [("shaped", "like"), ("shaped", "as"), ("in", "the", "shape", "of"), ("in", "the", "form", "of"),
                 ("in", "shape", "of"), ("that", "looks", "like"), ("that", "look", "like"), ("looking", "like"),
                 ("resembling",), ("sculpted", "into"), ("carved", "into"), ("molded", "into"), ("moulded", "into"),
                 ("built", "in", "the", "shape", "of"), ("made", "in", "the", "shape", "of")]
GEOM_SHAPES = {"pentagon", "hexagon", "octagon", "circle", "square", "triangle", "heart", "star", "diamond", "rectangle",
               "oval", "crescent", "spiral", "cube", "sphere", "pyramid", "ring", "cone", "cylinder", "letter", "number",
               "round", "box", "ball", "egg", "u", "v", "s", "x", "l", "t"}
MADE_VERBS = {"made", "built", "carved", "sculpted", "crafted", "formed", "constructed", "molded", "moulded", "woven",
              "knitted", "shaped", "cast", "assembled", "composed", "fashioned"}
PART_WORDS = {"wings": "wings", "wing": "wings", "legs": "legs", "leg": "legs", "tail": "tail", "horn": "horn",
              "horns": "horns", "antlers": "antlers", "fins": "fins", "fin": "fins", "tentacles": "tentacles",
              "arms": "arms", "head": "head", "heads": "heads", "face": "head", "trunk": "trunk", "mane": "mane",
              "shell": "shell"}
STOP_REL = {"on", "in", "at", "with", "next", "near", "under", "above", "below", "beside", "behind", "inside", "and", "while",
            "flying", "sitting", "standing", "floating", "zzeos", "by", "over", "under", "into", "holding", "that", "which", "who"}
CREATURES = {   # word -> (recipe, stand-in noun for the parser)
    "griffin": "griffin", "griffins": "griffin", "gryphon": "griffin", "griffon": "griffin", "hippogriff": "hippogriff",
    "centaur": "centaur", "centaurs": "centaur", "mermaid": "mermaid", "mermaids": "mermaid", "merman": "mermaid",
    "pegasus": "pegasus", "unicorn": "unicorn", "unicorns": "unicorn", "alicorn": "alicorn", "minotaur": "minotaur",
    "sphinx": "sphinx", "dragon": "dragon", "dragons": "dragon", "wyvern": "dragon", "fairy": "fairy", "fairies": "fairy",
    "angel": "angel", "angels": "angel", "faun": "faun", "satyr": "faun", "manticore": "manticore", "chimera": "chimera",
    "jackalope": "jackalope", "cerberus": "cerberus", "werewolf": "werewolf", "harpy": "harpy",
    "kraken": "kraken", "phoenix": "phoenix", "mercat": "mercat", "winged horse": "pegasus", "sea serpent": "seaserpent",
    "selkie": "mermaid", "naga": "naga",
}
CREATURE_FLYING = {"griffin", "hippogriff", "pegasus", "dragon", "fairy", "angel", "harpy", "phoenix", "alicorn"}
TOP_STUFF = {"garden": "garden", "gardens": "garden", "forest": "forest", "trees": "forest", "tree": "tree", "flowers": "flowers",
             "flower": "flowers", "plants": "garden", "plant": "garden", "house": "house", "houses": "village", "castle": "castle",
             "village": "village", "town": "village", "city": "city", "skyscrapers": "city", "buildings": "city", "moss": "moss",
             "grass": "meadow", "meadow": "meadow", "mushrooms": "mushrooms", "mushroom": "mushrooms", "palm tree": "palm",
             "lighthouse": "lighthouse", "windmill": "windmill", "temple": "temple", "pagoda": "pagoda", "church": "church",
             "cottage": "house", "hut": "house", "island": "meadow", "volcano": "volcano", "waterfall": "garden",
             "bonsai": "tree", "jungle": "forest", "park": "garden", "farm": "village", "lake": "meadow", "pond": "meadow"}
TOP_PLACES = ("back", "shell", "head", "roof", "top", "body", "hump", "nose", "belly", "tail")
GIANT_WORDS = {"giant": 6.0, "gigantic": 7.0, "enormous": 6.0, "huge": 4.0, "colossal": 8.0, "massive": 4.0,
               "towering": 6.0, "titanic": 8.0, "monstrous": 5.0, "humongous": 7.0, "mammoth": 6.0, "oversized": 4.0,
               "kaiju": 9.0, "mega": 5.0, "supersized": 5.0}
TINY_WORDS = {"tiny", "miniature", "mini", "little", "small", "teeny", "teensy", "itty", "minuscule", "microscopic",
              "pocket", "baby", "dollhouse", "toy"}


def _vocab():
    from . import understanding as U
    return U


def _concept_kind(name, word=None):
    """animal / food / structure / plant / object for a concept (from its registry facts and WordNet)."""
    c = CONCEPTS.get(name) or {}
    if c.get("animal"):
        return "animal"
    ov = c.get("open_vocab") or {}
    fam = ov.get("family")
    if fam in ("building", "monument", "bridge", "barrier") or (c.get("height", 1) > 3.5 and not c.get("flying")):
        return "structure"
    if fam in ("baked", "dish", "sandwich", "sweet", "drink", "fooditem", "fruit", "bunch"):
        return "food"
    k = _wn_kind(word or name)
    if k == "food":
        return "food"
    if k == "plant":
        return "plant"
    return "object"


def _wn_kind(word):
    """WordNet kind of a word's main noun sense: food / plant / mineral / metal / gem / fabric / animal / None."""
    try:
        from .open_vocab import _wn
        wn = _wn()
        ss = wn.synsets(word.replace(" ", "_"), "n")[:2] if wn else []
    except Exception:
        ss = []
    order = (("gem", ("gem.n.02", "crystal.n.01", "gem.n.01", "precious_stone.n.01")),
             ("metal", ("metallic_element.n.01", "metal.n.01", "alloy.n.01")),
             ("food", FOODISH), ("animal", ("animal.n.01",)),
             ("plant", ("plant.n.02", "plant_part.n.01", "plant_organ.n.01", "vegetation.n.01")),
             ("fabric", ("fabric.n.01", "yarn.n.01", "fiber.n.01")),
             ("mineral", ("mineral.n.01", "rock.n.01", "stone.n.02", "building_material.n.01", "material.n.01")))
    sets = [{x.name() for path in s.hypernym_paths() for x in path} for s in ss]
    for kind, roots in order:   # rule: a food sense wins over a plant sense (watermelon = the fruit, not the vine)
        if any(any(r in names for r in roots) for names in sets):
            return kind
    return None


def _noun_before(toks, i):
    """(start, length, hit) of the noun ending exactly at token i (exclusive), scanning back up to 3 tokens."""
    U = _vocab()
    for ln in (3, 2, 1):
        s = i - ln
        if s < 0:
            continue
        h, l = U.match_noun(toks, s)
        if h and l == ln:
            return s, ln, h
    return None


def _noun_after(toks, j, skip_adj=True):
    """(start, length, hit, colour) of the first noun after j, skipping articles / colours / sizes."""
    U = _vocab()
    col = None
    while j < len(toks) and (toks[j] in ("a", "an", "the", "some", "its", "their", "his", "her", "of", "pure", "solid", "entirely", "completely", "real")
                             or (skip_adj and (toks[j] in U.COLORS or toks[j] in U.SIZES or toks[j] in U.COLOR_SHADES))):
        if toks[j] in U.COLORS:
            col = toks[j]
        j += 1
    if j >= len(toks):
        return None
    h, l = U.match_noun(toks, j)
    if not h:
        return None
    return j, l, h, col


# ---------------------------------------------------------------- pre-pass on tokens
def pre(toks, trace):
    """Rewrite imaginative phrases into plain ones; returns (tokens, plan). plan = list of dicts with "head" (the X
    noun's tokens as they remain) and what to do with it."""
    plan = []
    try:
        toks = _pre(toks, plan, trace)
    except Exception as ex:   # rule: imagination never breaks an ordinary parse
        trace.append("imagine: pre-pass skipped (%s)" % ex)
        return toks, []
    return toks, plan


def _mark(plan, head_toks, pos, **kw):
    d = dict(head=" ".join(head_toks), pos=pos)
    d.update(kw)
    plan.append(d)
    return d


def _stuff_at(toks, j, made=True):
    """(skin, word, length) of a stuff phrase at j ("ice cream", "swiss cheese", "white chocolate", "lego bricks").
    made=False (adjective use): two-word stuff phrases are left to the parser ("stained glass window" is a style)."""
    two = " ".join(toks[j:j + 2])
    if made and two in ("white chocolate", "dark chocolate", "milk chocolate", "ice cream", "cotton candy", "swiss cheese",
               "stained glass", "sea glass", "lego bricks", "lego blocks", "candy canes", "gummy bears", "jelly beans",
               "playing cards", "fallen leaves", "autumn leaves", "pure gold", "solid gold"):
        sk = {"white chocolate": "white chocolate", "dark chocolate": "chocolate", "milk chocolate": "chocolate",
              "ice cream": "ice cream", "cotton candy": "candy", "swiss cheese": "cheese", "stained glass": "glass",
              "sea glass": "glass", "lego bricks": "lego", "lego blocks": "lego", "candy canes": "candy",
              "gummy bears": "jelly", "jelly beans": "candy", "playing cards": "paper", "fallen leaves": "leaves",
              "autumn leaves": "leaves", "pure gold": "gold", "solid gold": "gold"}[two]
        return sk, two, 2
    if j < len(toks) and toks[j] in STUFF:
        return STUFF[toks[j]], toks[j], 1
    return None


def _pre(toks, plan, trace):
    U = _vocab()
    n = len(toks)
    out = list(toks)

    # --- (1a) "X made of Y" / "X carved from Y" / "X built out of Y"
    i = 0
    while i < len(out) - 2:
        t = out[i]
        if t in MADE_VERBS and out[i + 1] in ("of", "from", "out", "with", "entirely", "completely", "purely", "only") and i > 0:
            j = i + 1
            while j < len(out) and out[j] in ("of", "from", "out", "with", "entirely", "completely", "purely", "only"):
                j += 1
            nb = _noun_before(out, i) or (_noun_before(out, i - 1) if out[i - 1] in ("is", "was", "all") else None)
            if nb and out[nb[0] + nb[1] - 1] in PART_WORDS or (nb and out[nb[0] + nb[1] - 1] in U.OBJECT_PARTS):
                nb = None   # rule: "a mane made of rope" describes a part; the parser's part rules handle it
            if t == "shaped" or not nb:
                i += 1
                continue
            k = j
            col = None
            while k < len(out) and (out[k] in ("a", "an", "the", "some", "pure", "solid", "real", "many", "lots", "tiny", "small") or out[k] in U.COLORS):
                if out[k] in U.COLORS:
                    col = out[k]
                k += 1
            st = _stuff_at(out, k)
            skin, word, ln = (st if st else (None, None, 0))
            kind = None
            if not st:
                h = _noun_after(out, k, skip_adj=False)
                if not h:
                    i += 1
                    continue
                k, ln, hit, _ = h
                # rule: "made of flower petals": the last noun of a compound is the stuff
                while k + ln < len(out):
                    h2 = _noun_after(out, k + ln, skip_adj=False)
                    if h2 and h2[0] == k + ln:
                        k, ln, hit = h2[0], h2[1], h2[2]
                    else:
                        break
                word = " ".join(out[k:k + ln])
                kind = _wn_kind(word) or _wn_kind(hit[0]) or _concept_kind(hit[0], word)
                skin = "derived"
            s0, l0, xh = nb
            d = _mark(plan, out[s0:s0 + l0], s0, op="skin", skin=skin, skin_word=word, skin_kind=kind,
                      skin_color=U.COLORS.get(col) if col else (GEM_COLOR.get(word)))
            trace.append("imagine: '%s made of %s' -> %s skin%s" % (" ".join(out[s0:s0 + l0]), word, skin,
                                                                   " (%s, from WordNet)" % kind if kind else ""))
            out = out[:i] + out[k + ln:]
            continue
        i += 1

    # --- (2) shapes: "X shaped like Y", "a Y-shaped X"
    i = 0
    while i < len(out):
        ph = next((p for p in sorted(SHAPE_PHRASES, key=len, reverse=True) if tuple(out[i:i + len(p)]) == p), None)
        if ph:
            nb = _noun_before(out, i)
            na = _noun_after(out, i + len(ph))
            if nb and na and out[na[0]] not in GEOM_SHAPES:
                s0, l0, xh = nb
                ys, yl, yh, ycol = na
                xw = " ".join(out[s0:s0 + l0])
                xkind = _concept_kind(xh[0], xw)
                if ph[0] in ("that", "looking") and xkind == "animal":
                    i += 1
                    continue   # rule: "a cat that looks like a lion" stays the parser's business (a look, not a morph)
                stuff = AMORPHOUS.get(xw) or AMORPHOUS.get(out[s0 + l0 - 1])
                yw = out[ys:ys + yl]
                if stuff:
                    # rule: shapeless stuff takes Y's form and keeps its own stuff
                    out = out[:s0] + yw + out[ys + yl:]
                    _mark(plan, yw, s0, op="skin", skin=stuff, skin_word=xw, fly=stuff in ("cloud", "smoke"))
                    trace.append("imagine: %s shaped like %s -> a %s made of %s" % (xw, " ".join(yw), " ".join(yw), stuff))
                else:
                    out = out[:s0 + l0] + out[ys + yl:]
                    _mark(plan, out[s0:s0 + l0], s0, op="morph", shape=yh[0], shape_word=" ".join(yw))
                    trace.append("imagine: %s shaped like %s -> morph" % (xw, " ".join(yw)))
                i = s0 + 1
                continue
        if out[i] == "shaped" and i > 0 and i + 1 < len(out):
            nb = _noun_before(out, i)
            na = _noun_after(out, i + 1)
            if nb and na and out[i - 1] not in GEOM_SHAPES and na[0] == i + 1 + sum(1 for t in out[i + 1:na[0]] if t in U.COLORS or t in U.SIZES):
                s0, l0, yh = nb
                xs, xl, xh, _ = na
                yw = out[s0:s0 + l0]
                xw = " ".join(out[xs:xs + xl])
                stuff = AMORPHOUS.get(xw)
                if stuff:
                    out = out[:s0] + out[i + 1:xs] + yw + out[xs + xl:]
                    _mark(plan, yw, s0, op="skin", skin=stuff, skin_word=xw, fly=stuff in ("cloud", "smoke"))
                    trace.append("imagine: %s-shaped %s -> a %s made of %s" % (" ".join(yw), xw, " ".join(yw), stuff))
                else:
                    out = out[:s0] + out[i + 1:]
                    _mark(plan, xw.split(), s0, op="morph", shape=yh[0], shape_word=" ".join(yw))
                    trace.append("imagine: %s-shaped %s -> morph" % (" ".join(yw), xw))
                i = s0 + 1
                continue
        i += 1

    # --- (1b) "a Y X": stuff adjunct before a noun
    i = 0
    while i < len(out) - 1:
        st = _stuff_at(out, i, made=False)
        if st and out[i] not in NOT_ADJUNCT and not (i > 0 and out[i - 1] in ("stained", "sea", "cotton", "milk", "dark", "white")) and not (i + 1 < len(out) and " ".join(out[i:i + 2]) in ("ice cream", "stained glass", "cotton candy")) and not (i > 0 and out[i - 1] in ("of", "with", "made", "and")):
            skin, word, ln = st
            na = _noun_after(out, i + ln)
            if na and na[0] == i + ln:
                xs, xl, xh, _ = na
                xw = " ".join(out[xs:xs + xl])
                comp = "_".join([word.replace(" ", "_"), out[xs]])
                h_all, l_all = U.match_noun(out, i)
                xkind = _concept_kind(xh[0], xw)
                ok = comp not in COMPOUNDS and not (h_all and l_all > ln)
                if ok and word in ELEMENTAL and xkind not in ("animal", "structure"):
                    ok = False   # rule: "ice X" / "fire X" as adjectives only for elemental creatures and buildings
                if ok and skin in ("cheese", "chocolate", "cake", "candy", "bread", "cookie", "jelly", "ice cream", "frosting",
                                   "gingerbread", "honey", "sugar", "marshmallow", "white chocolate") and xkind == "food":
                    ok = False   # rule: a cheese pizza / chocolate cake is just food
                if ok and xh[0] in ("person",) and skin not in ("knit", "plush", "felt", "lego", "voxel", "paper", "stone", "marble",
                                                                "gold", "bronze", "glass", "ice", "wood", "clay", "chocolate", "cloud"):
                    ok = False
                if ok:
                    _mark(plan, out[xs:xs + xl], i, op="skin", skin=skin, skin_word=word, skin_color=GEM_COLOR.get(word),
                          adjunct=True)
                    trace.append("imagine: '%s %s' -> %s skin" % (word, xw, skin))
                    out = out[:i] + out[i + ln:]
                    continue
        i += 1

    # --- (3) chimeras by name; "winged X"; "N-headed X"; "X with (Y) PART"; "X with a Y for a head"
    i = 0
    while i < len(out):
        t = out[i]
        two = " ".join(out[i:i + 2])
        cw = two if two in CREATURES else (t if t in CREATURES else None)
        if cw and not (cw in ("dragon", "dragons") and i + 1 < len(out) and out[i + 1] in ("fly", "flies", "fruit")):
            ln = len(cw.split())
            rec = CREATURES[cw]
            plural = cw.endswith("s") and not cw.endswith("ss") and rec + "s" == cw or cw in ("fairies", "mermaids", "centaurs", "griffins", "angels", "unicorns", "dragons")
            stand = "dragons" if plural else "dragon"
            out = out[:i] + [stand] + out[i + ln:]
            _mark(plan, [stand], i, op="creature", recipe=rec, word=cw)
            trace.append("imagine: creature '%s' -> recipe %s" % (cw, rec))
            i += 1
            continue
        if t in ("winged", "flying") and i + 1 < len(out) and t == "winged":
            na = _noun_after(out, i + 1)
            if na:
                out = out[:i] + out[i + 1:]
                _mark(plan, out[na[0] - 1:na[0] - 1 + na[1]], i, op="graft", grafts=[("wings", None, 2)])
                trace.append("imagine: winged %s -> graft wings" % " ".join(out[na[0] - 1:na[0] - 1 + na[1]]))
                continue
        if t in ("headed",) and i > 0 and i + 1 < len(out):
            num = U.NUMBERS.get(out[i - 1]) if out[i - 1] in U.NUMBERS else None
            na = _noun_after(out, i + 1)
            if num and num > 1 and na:
                out = out[:i - 1] + out[i + 1:]
                _mark(plan, out[na[0] - 2:na[0] - 2 + na[1]], i - 1, op="graft", grafts=[("heads", None, min(num, 9))])
                trace.append("imagine: %d-headed -> extra heads" % num)
                continue
            nb = _noun_before(out, i)
            if nb and na:
                # "a lion-headed eagle", "a fish-headed man": head swap
                s0, l0, yh = nb
                yw = " ".join(out[s0:s0 + l0])
                out = out[:s0] + out[i + 1:]
                _mark(plan, out[s0 + (na[0] - i - 1):s0 + (na[0] - i - 1) + na[1]], s0, op="graft", grafts=[("head", yh[0], 1)])
                trace.append("imagine: %s-headed -> head of %s" % (yw, yh[0]))
                continue
        if t == "with" and i > 0:
            nb = _noun_before(out, i)
            if nb:
                g, end = _graft_clause(out, i + 1, nb)
                if g:
                    s0, l0, xh = nb
                    _mark(plan, out[s0:s0 + l0], s0, op="graft", grafts=g)
                    trace.append("imagine: %s with %s -> graft" % (" ".join(out[s0:s0 + l0]), ", ".join("%s%s" % (p, " of " + y if y else "") for p, y, c in g)))
                    out = out[:i] + out[end:]
                    continue
        i += 1

    # --- (4) things on an animal's back: "X with a garden on its back", "trees growing on (the back of) a X",
    #         "a city on the back of a turtle"
    i = 0
    while i < len(out):
        if out[i] == "with" and i > 0:
            nb = _noun_before(out, i)
            j = i + 1
            while j < len(out) and out[j] in ("a", "an", "the", "some", "tiny", "little", "small", "lush", "whole", "entire", "beautiful", "little"):
                j += 1
            tw = " ".join(out[j:j + 2]) if " ".join(out[j:j + 2]) in TOP_STUFF else (out[j] if j < len(out) and out[j] in TOP_STUFF else None)
            if nb and tw:
                k = j + len(tw.split())
                if k + 2 < len(out) + 1 and k < len(out) and out[k] in ("on", "growing", "atop", "upon") :
                    m = k
                    while m < len(out) and out[m] in ("on", "growing", "atop", "upon", "its", "their", "his", "her", "the", "top", "of", "a"):
                        m += 1
                    if m < len(out) and out[m] in TOP_PLACES:
                        s0, l0, xh = nb
                        _mark(plan, out[s0:s0 + l0], s0, op="top", top=TOP_STUFF[tw], top_word=tw)
                        trace.append("imagine: %s with a %s on its %s -> grown on top" % (" ".join(out[s0:s0 + l0]), tw, out[m]))
                        out = out[:i] + out[m + 1:]
                        continue
        tw = " ".join(out[i:i + 2]) if " ".join(out[i:i + 2]) in TOP_STUFF else (out[i] if out[i] in TOP_STUFF else None)
        if tw:
            k = i + len(tw.split())
            m = k
            while m < len(out) and out[m] in ("growing", "built", "sitting", "standing", "resting", "on", "upon", "atop", "the", "of", "top", "back", "shell", "a", "an", "giant", "huge"):
                m += 1
            if m > k and "on" in out[k:m] + ["x"] and any(w in out[k:m] for w in ("on", "upon", "atop")) and \
                    (any(w in out[k:m] for w in ("back", "shell", "growing")) ):
                na = _noun_after(out, m - 0)
                if na and na[0] == m and _concept_kind(na[2][0], " ".join(out[na[0]:na[0] + na[1]])) == "animal":
                    s = i
                    while s > 0 and out[s - 1] in ("a", "an", "the", "some", "tiny", "little", "small", "lush", "whole"):
                        s -= 1
                    xw = out[na[0]:na[0] + na[1]]
                    out = out[:s] + out[m - 1:m - 1] + ["a"] + xw + out[na[0] + na[1]:]
                    _mark(plan, xw, s, op="top", top=TOP_STUFF[tw], top_word=tw)
                    trace.append("imagine: %s on the back of %s -> grown on top" % (tw, " ".join(xw)))
                    i = s + 1
                    continue
        i += 1

    # --- (5) upside down / melting / floating islands
    i = 0
    while i < len(out):
        if out[i:i + 2] == ["upside", "down"]:
            na = _noun_after(out, i + 2)
            nb = _noun_before(out, i)
            tgt = (na[0], na[1]) if na and na[0] <= i + 3 else ((nb[0], nb[1]) if nb else None)
            if tgt:
                head = out[tgt[0]:tgt[0] + tgt[1]]
                out = out[:i] + out[i + 2:]
                _mark(plan, head, i, op="flip")
                trace.append("imagine: upside down %s" % " ".join(head))
                continue
        if out[i] in ("melting", "melted", "melty", "dripping"):
            na = _noun_after(out, i + 1)
            nb = _noun_before(out, i)
            tgt = (na[0], na[1]) if na and na[0] <= i + 3 else ((nb[0], nb[1]) if nb else None)
            if tgt:
                head = out[tgt[0]:tgt[0] + tgt[1]]
                out = out[:i] + out[i + 1:]
                _mark(plan, head, i, op="melt")
                trace.append("imagine: melting %s" % " ".join(head))
                continue
        if out[i] in ("floating", "flying", "sky", "levitating", "hovering") and i + 1 < len(out) and out[i + 1] in ("island", "islands", "rock", "rocks", "castle", "house", "city", "mountain", "mountains", "garden", "temple", "village"):
            w = out[i + 1]
            if w in ("island", "islands"):
                out = out[:i] + out[i + 1:]
                _mark(plan, [w], i, op="island")
                trace.append("imagine: floating island")
                continue
            if out[i] != "flying" or w not in ("rock", "rocks"):
                out = out[:i] + out[i + 1:]
                _mark(plan, [w], i, op="floating")
                trace.append("imagine: floating %s -> on a floating island chunk" % w)
                continue
        i += 1
    return out


def _graft_clause(out, j, nb):
    """Parse a "with ..." clause into grafts [(part, donor concept or None, count)]; returns (grafts, end)."""
    U = _vocab()
    s0, l0, xh = nb
    xw = " ".join(out[s0:s0 + l0])
    grafts = []
    k = j
    while True:
        m = k
        cnt = None
        while m < len(out) and (out[m] in ("a", "an", "the", "big", "large", "huge", "giant", "small", "tiny", "little", "long", "short",
                                            "beautiful", "colorful", "colourful", "shiny", "sparkly", "golden", "feathered", "feathery", "two", "four", "six", "eight", "many", "three")
                                or out[m] in U.COLORS):
            if out[m] in U.NUMBERS and out[m] not in ("a", "an"):
                cnt = U.NUMBERS[out[m]]
            m += 1
        donor = None
        # "the wings of a butterfly"
        if m < len(out) and out[m] in PART_WORDS and m + 1 < len(out) and out[m + 1] == "of":
            na = _noun_after(out, m + 2)
            if na:
                donor = na[2][0]
                part = PART_WORDS[out[m]]
                grafts.append((part, donor, cnt))
                k = na[0] + na[1]
            else:
                break
        else:
            na = None
            h, l = (U.match_noun(out, m) if m < len(out) else (None, 0))
            if h and m + l < len(out) and out[m + l] in PART_WORDS and h[0] not in ("person",):
                donor, part = h[0], PART_WORDS[out[m + l]]
                k = m + l + 1
            elif m < len(out) and out[m] in PART_WORDS:
                part = PART_WORDS[out[m]]
                k = m + 1
            else:
                break
            # "with a fish for a head" handled below; here plain parts
            grafts.append((part, donor, cnt))
        if k < len(out) and out[k] == "and" and k + 1 < len(out):
            k2 = k + 1
            mm = k2
            while mm < len(out) and (out[mm] in ("a", "an", "the", "long", "big", "small", "two", "four") or out[mm] in U.COLORS):
                mm += 1
            h, l = (U.match_noun(out, mm) if mm < len(out) else (None, 0))
            if (mm < len(out) and out[mm] in PART_WORDS) or (h and mm + l < len(out) and out[mm + l] in PART_WORDS):
                k = k2
                continue
        break
    # "X with a Y for a head / face"
    if not grafts:
        na = _noun_after(out, j)
        if na and na[0] + na[1] + 2 < len(out) + 1 and out[na[0] + na[1]:na[0] + na[1] + 1] == ["for"]:
            m = na[0] + na[1] + 1
            while m < len(out) and out[m] in ("a", "an", "its", "his", "her", "the"):
                m += 1
            if m < len(out) and out[m] in ("head", "face"):
                return [("head", na[2][0], 1)], m + 1
        return None, j
    # keep only grafts that change something: a named donor, or a part the subject does not have
    keep = []
    xk = _concept_kind(xh[0], xw)
    for part, donor, cnt in grafts:
        if donor and donor != xh[0]:
            keep.append((part, donor, cnt))
        elif not donor and not _has_part(xh[0], xw, part):
            keep.append((part, None, cnt))
    if not keep or len(keep) != len(grafts):
        return None, j
    return keep, k


NATIVE = {   # part -> concept words / families that already have it
    "wings": {"bird", "bat", "dragon", "butterfly", "bee", "insect", "airplane", "aircraft", "angel", "fairy", "moth",
              "dragonfly", "fly", "wasp", "ladybug", "owl", "eagle", "duck", "parrot", "chicken", "pegasus", "griffin"},
    "legs": {"quadruped", "primate", "bird", "lizard", "dinosaur", "frog", "turtle", "arthropod", "person", "furniture",
             "dog", "cat", "horse", "chair", "table", "bed", "spider", "ant", "elephant", "cow", "sheep", "giraffe", "bear", "zebra"},
    "horn": {"rhino", "rhinoceros", "unicorn", "goat", "narwhal"}, "horns": {"bull", "cow", "goat", "ram", "dragon", "devil", "buffalo"},
    "antlers": {"deer", "moose", "elk", "reindeer", "stag"}, "tentacles": {"octopus", "squid", "jellyfish", "mollusc", "radial"},
    "fins": {"fish", "shark", "whale", "dolphin", "pinniped"}, "arms": {"person", "primate", "robot", "octopus"},
    "trunk": {"elephant", "tree", "mammoth"}, "tail": set(), "mane": {"horse", "lion", "zebra", "unicorn"}, "shell": {"turtle", "snail", "tortoise"},
    "head": set(), "heads": set(),
}


def _has_part(concept, word, part):
    nat = NATIVE.get(part)
    if nat is None:
        return True
    if part in ("tail", "head"):
        return True   # rule: without a donor, "with a tail / head" is an ordinary attribute
    c = CONCEPTS.get(concept) or {}
    fam = (c.get("open_vocab") or {}).get("family")
    try:
        from pydraw3d.models import MODELS
        fam = fam or getattr(MODELS.get(concept, (None,))[0], "family", None)
    except Exception:
        pass
    return concept in nat or word in nat or (fam in nat) or (word.rstrip("s") in nat)


# ---------------------------------------------------------------- post-pass on the scene
def post(scene, plan, trace):
    if not plan:
        _surreal_scale(scene, trace)
        return
    try:
        _post(scene, plan, trace)
    except Exception as ex:
        import traceback
        trace.append("imagine: post-pass failed (%s)" % ex)
        if __import__("os").environ.get("PYDRAW_IMAGINE_DEBUG"):
            traceback.print_exc()
    try:
        _surreal_scale(scene, trace)
    except Exception as ex:
        trace.append("imagine: scale rules failed (%s)" % ex)


def _find(scene, head, used):
    hl = head.split()
    for k, e in enumerate(scene["entities"]):
        if k in used:
            continue
        w = (e.get("word") or "").split()
        if (w and (w[-len(hl):] == hl or w[-1] == hl[-1] or e["concept"] == head or
                   w[-1].rstrip("s") == hl[-1].rstrip("s"))) or e.get("stand_in") == head:
            used.add(k)
            return k
    return None


def _post(scene, plan, trace):
    from . import derived as D
    used_by = {}
    ents = scene["entities"]
    # night wave (language): creature ops first, so "a mermaid made of seaweed" finds the mermaid (its token was a stand-in)
    for p in sorted(plan, key=lambda d: (0 if d["op"] == "creature" else 1, d["pos"])):
        used = used_by.setdefault(p["op"], set())
        k = _find(scene, p["head"], set(used))
        if k is None and p["op"] == "skin" and p.get("adjunct"):
            # rule: "a wooden toy horse": the stuff word belongs to the next drawn thing even if the noun right after
            # it was folded into a compound
            k = next((j for j, e in enumerate(ents) if j not in used and not (e.get("imagine") or {}).get("skin")), None)
        if k is None:
            trace.append("imagine: no entity for '%s' (%s)" % (p["head"], p["op"]))
            continue
        e = ents[k]
        im = e.setdefault("imagine", {})
        op = p["op"]
        if op == "skin":
            if e["concept"] in ("person",) and p["skin"] in ("cloud",):
                pass
            im.update(skin=p["skin"], skin_word=p.get("skin_word"), skin_kind=p.get("skin_kind"))
            if p.get("skin_color"):
                im["skin_color"] = tuple(p["skin_color"])
            if p.get("fly"):
                e["pose"] = "flying"
                if not scene.get("place"):
                    scene["place"] = "sky" if "sky" in _settings() else None
            # pixel renderer: the closest of its own materials
            e["material"] = _pixel_material(p["skin"], e, p.get("skin_color"))
        elif op == "morph":
            name = D.morph(e["concept"], p["shape"], trace)
            if name:
                e["concept"] = name
        elif op == "creature":
            name = D.creature(p["recipe"], trace)
            if name:
                e["stand_in"] = e.get("word")   # night wave: later ops on this creature still find it by its stand-in token
                e["concept"] = name
                e["word"] = p["word"]
                if p["recipe"] in CREATURE_FLYING and e.get("pose") is None and p["recipe"] not in ("dragon",) and False:
                    e["pose"] = "flying"
        elif op == "graft":
            name = D.graft(e["concept"], p["grafts"], trace)
            if name:
                e["concept"] = name
                e.pop("attrs", None) if not (e.get("attrs") or {}).get("outfit") else None
        elif op == "top":
            name = D.on_top(e["concept"], p["top"], trace)
            if name:
                e["concept"] = name
        elif op in ("flip", "melt"):
            name = D.transform(e["concept"], op, trace)
            if name:
                e["concept"] = name
                if op == "flip" and CONCEPTS[name].get("height", 1) > 2 and not CONCEPTS[name].get("animal"):
                    pass
        elif op == "island":
            name = D.island(trace)
            if name:
                e["concept"] = name
                e["pose"] = "flying"
        elif op == "floating":
            name = D.on_island(e["concept"], trace)
            if name:
                e["concept"] = name
                e["pose"] = "flying"
        used.add(k)
    # things standing on a floating island float with it
    for a, r, b in scene["relations"]:
        if r == "on" and ents[b]["concept"].startswith("floating island"):
            ents[b]["pose"] = "flying"


def _settings():
    from .understanding import SETTINGS
    return SETTINGS


def _pixel_material(skin, e, color):
    from .materials import MATERIAL_WORDS
    direct = {"wood": "wood", "glass": "glass", "metal": "metal", "chrome": "metal", "silver": "metal", "gold": "gold",
              "bronze": "bronze", "copper": "bronze", "stone": "stone", "marble": "marble", "brick": "brick", "ice": "ice",
              "paper": "paper", "cardboard": "paper", "plastic": "plastic", "lego": "plastic", "rust": "rust", "clay": "clay",
              "porcelain": "clay", "chocolate": "chocolate", "neon": "neon", "rainbow": "rainbow", "leather": "leather",
              "jade": "jade", "knit": "fur", "felt": "fur", "plush": "fur", "fur": "fur", "jelly": "glass", "crystal": "glass",
              "water": "glass", "bubble": "glass", "cloud": "cloudstuff", "smoke": "cloudstuff", "fire": "fire",
              "lava": "fire", "sand": "sand", "leaves": "leafy", "moss": "leafy", "flowers": "rainbow", "candy": "plastic",
              "balloon": "plastic", "rubber": "plastic"}
    if skin in direct and (direct[skin] in MATERIAL_WORDS.values() or direct[skin] in ("cloudstuff", "fire", "sand", "leafy", "water")):
        return direct[skin]
    tints = {"cheese": (246, 196, 72), "cake": (238, 205, 150), "frosting": (248, 190, 210), "ice cream": (250, 200, 215),
             "gingerbread": (175, 105, 55), "bread": (200, 130, 62), "cookie": (205, 150, 85), "honey": (235, 160, 30),
             "sugar": (250, 250, 250), "marshmallow": (252, 240, 245), "snow": (245, 248, 252), "bone": (232, 222, 196),
             "coral": (245, 120, 110), "bamboo": (200, 190, 110), "wicker": (200, 160, 100), "straw": (220, 190, 110),
             "white chocolate": (240, 228, 205), "voxel": (110, 170, 80), "denim": (60, 90, 150), "light": (255, 235, 160)}
    c = color or tints.get(skin)
    if c:
        return "tint|%d,%d,%d" % tuple(int(v) for v in c)
    return e.get("material")


# ---------------------------------------------------------------- scale rules (work on any parse)
def _surreal_scale(scene, trace):
    """rule: relative scale is the point of "a tiny X on a Y" and "a giant X": a tiny thing on a smaller support
    shrinks to the support's scale; a giant small thing becomes building-sized (with a person for scale if alone)."""
    ents = scene["entities"]
    text = " " + scene.get("text", "").lower().replace("-", " ") + " "
    for a, r, b in scene["relations"]:
        if r not in ("on", "in_a", "inside", "in") or a >= len(ents) or b >= len(ents):
            continue
        ea, eb = ents[a], ents[b]
        ha = CONCEPTS[ea["concept"]]["height"] * ea.get("size", 1)
        hb = CONCEPTS[eb["concept"]]["height"] * eb.get("size", 1)
        _last = (ea.get("word") or "").split()[-1] if ea.get("word") else ""
        _tw = [w for w in TINY_WORDS if (" %s %s" % (w, _last)) in text]
        if ea["concept"] == "person" and _tw and all(w in ("little", "young") for w in _tw) and "littlekid=0" not in os.environ.get("PYDRAW_EXP", ""):
            continue   # (wave 16 form) a little boy / girl on a rug is a child, not a doll-sized person
        tiny = ea.get("size", 1) < 1 or any((" %s %s" % (w, (ea.get("word") or "").split()[-1] if ea.get("word") else "")) in text for w in TINY_WORDS)
        if tiny and ha > .8 * hb and CONCEPTS[eb["concept"]]["height"] < 3 and eb["concept"] != "puddle":   # a little girl IN a puddle
            new = .55 * hb / CONCEPTS[ea["concept"]]["height"]
            ea["size"] = new
            from .understanding import _attrs
            _attrs(ea)["fixed_scale"] = True
            _attrs(eb)["fixed_scale"] = True
            ea["pose"] = None if ea.get("pose") == "flying" else ea.get("pose")
            trace.append("imagine: tiny %s on a %s -> scaled to %.2fm" % (ea["concept"], eb["concept"], new * CONCEPTS[ea["concept"]]["height"]))
    for k, e in enumerate(ents):
        w = (e.get("word") or "").split()
        if not w:
            continue
        gw = next((g for g in GIANT_WORDS if (" %s %s " % (g, w[0])) in text or (" %s %s" % (g, " ".join(w))) in text), None)
        if not gw:
            continue
        h = CONCEPTS[e["concept"]]["height"]
        if h > 3.0:
            continue   # rule: a giant house is just a big house
        others = [o for j, o in enumerate(ents) if j != k]
        from .understanding import _attrs
        if others:
            hmax = max(CONCEPTS[o["concept"]]["height"] * o.get("size", 1) for o in others)
            if hmax >= 8:
                continue   # rule: next to a tower / lighthouse the layout's own size compression already reads as giant
            target = max(GIANT_WORDS[gw] * .6, 2.5 * hmax if hmax < 8 else 1.2 * hmax)
            for o in others:
                _attrs(o)["fixed_scale"] = True
        else:
            target = GIANT_WORDS[gw]
            if "person" in CONCEPTS and not scene.get("place") in ("table", "studio", "room", "kitchen", "bedroom", "bathroom", "office"):
                ents.append({"concept": "person", "word": "person", "count": 1, "color": None, "shade": 1.0, "size": 1.0,
                             "pose": None, "facing": None, "color_explicit": False, "attrs": {"fixed_scale": True}})
                scene["relations"].append((len(ents) - 1, "next_to", k))
                trace.append("imagine: giant %s alone -> a person next to it for scale" % e["concept"])
        if scene.get("place") in ("room", "kitchen", "bedroom", "bathroom", "office") or " room " in text:
            target = 2.2   # rule (Magritte): a giant thing in a room fills the room
        e["size"] = target / h
        _attrs(e)["fixed_scale"] = True
        if CONCEPTS[e["concept"]].get("setting") == "table" and not scene.get("place"):
            scene["place"] = "field"   # rule: a giant teacup / apple stands outdoors, not on a table
        trace.append("imagine: %s %s -> %.1fm tall" % (gw, e["concept"], target))
