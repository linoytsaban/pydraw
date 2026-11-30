"""Species tables for the creature rig (wave 15, animals lane). Numbers are the ones wildlife artists measure:
everything is in units of the WITHERS HEIGHT (top of the shoulder blades above the ground = 1), so a dachshund and a
horse share one skeleton with different proportions.

trunk     L      croup -> withers distance along the back (body length without head / neck)
          depth  chest depth (withers to the brisket / elbow line); the legs get the rest (1 - depth)
          wid    half width of the rib cage relative to depth; belly = 1 barrel (cow) .. 0 tucked (greyhound)
          croup  croup height relative to the withers (deer / rabbit > 1, bear / hyena < 1)
          haunch size of the hindquarter mass; chest = size of the forehand / brisket
legs      type   ungul (walks on the hoof tip: horse, deer, cow) | digi (on the toes: dog, cat, fox, rabbit) |
                 planti (on the whole sole: bear); bone = limb thickness factor
neck      len, ang (deg above level when standing), r (thickness at the base / depth), arch (deg crest curve)
head      len (poll -> nose), skull (cranium radius), muz (muzzle length / head length), mr0 / mr1 (muzzle radius at
          the stop / at the nose, / skull), stop (muzzle drop below the skull axis, / skull), hang (deg the head
          axis hangs below the neck line), jaw (cheek / jowl size), eye (radius / skull), eye_fwd (0 = on the side of
          the skull like prey, 1 = facing forward like a cat / owl)
ears      kind (point | long | flop | round | horse | cow | none), len (/ skull), w (/ skull), ang (deg back)
tail      kind (hair | brush | thin | whip | flag | stub | pom | curl | tuft), len, r, ang (deg below level), curl
coat      base, belly (countershading), points (lower leg colour, height as fraction of the leg), marks (see creature.paint)
"""

H = {}


def sp(name, **kw):
    H[name] = kw
    return kw


BASE = dict(L=1.0, depth=.48, wid=.55, belly=.4, croup=1.0, haunch=1.0, chest=1.0,
            legs="digi", bone=1.0,
            neck_len=.32, neck_ang=40, neck_r=.5, arch=10,
            head_len=.42, skull=.13, muz=.45, mr0=.62, mr1=.42, stop=.35, hang=20, jaw=.6, eye=.17, eye_fwd=.3,
            ears="point", ear_len=1.1, ear_w=.55, ear_ang=15,
            tail="thin", tail_len=.6, tail_r=.04, tail_ang=40, tail_curl=0,
            coat=dict(base=(150, 110, 70)), fur="medium", size=1.0)

sp("horse", L=1.08, depth=.48, wid=.46, belly=.55, croup=1.0, haunch=1.1, chest=1.08, legs="ungul", bone=.82,
   neck_len=.56, neck_ang=54, neck_r=.42, arch=16, head_len=.46, skull=.1, muz=.6, mr0=.8, mr1=.62, stop=.25, hang=55,
   jaw=1.35, eye=.2, eye_fwd=.15, ears="horse", ear_len=1.05, ear_w=.42, ear_ang=-5, tail="hair", tail_len=.72,
   tail_r=.085, tail_ang=74, coat=dict(base=(128, 76, 44), mane=(40, 28, 24), points=.22, pts_col=(46, 34, 30),
   hoof=(48, 40, 36), nose=(70, 52, 48)), fur="sleek")
sp("pony", parent="horse", L=1.05, depth=.52, neck_len=.42, head_len=.44, legs="ungul", ear_len=1.0)
sp("donkey", parent="horse", ears="long", ear_len=2.2, ear_w=.5, head_len=.62, neck_len=.4, neck_ang=40, tail="tuft",
   coat=dict(base=(130, 122, 116), belly=(222, 216, 206), nose=(220, 214, 204), hoof=(60, 50, 44), mane=(70, 64, 60)))
sp("deer", L=.95, depth=.4, wid=.45, belly=.3, croup=1.04, haunch=1.0, chest=.95, legs="ungul", bone=.72,
   neck_len=.5, neck_ang=58, neck_r=.42, arch=4, head_len=.36, skull=.1, muz=.5, mr0=.7, mr1=.45, stop=.3, hang=48,
   jaw=.6, eye=.24, eye_fwd=.12, ears="point", ear_len=1.75, ear_w=.72, ear_ang=35, tail="flag", tail_len=.16,
   tail_r=.035, tail_ang=-10, coat=dict(base=(160, 108, 64), belly=(236, 226, 208), rump=(240, 236, 228),
                                          hoof=(44, 36, 32), nose=(40, 32, 30), muzzle=(196, 160, 120)), fur="sleek",
   antlers=1)
sp("doe", parent="deer", antlers=0)     # (critic7 20:59: a bare "deer" reads best as the antlered stag; doe / fawn have none)
sp("stag", parent="deer", antlers=1, neck_r=.5, L=1.0)
sp("cow", L=1.25, depth=.55, wid=.62, belly=1.0, croup=1.0, haunch=1.1, chest=1.0, legs="ungul", bone=1.0,
   neck_len=.34, neck_ang=18, neck_r=.62, arch=-4, head_len=.44, skull=.14, muz=.5, mr0=.8, mr1=.72, stop=.15, hang=55,
   jaw=.9, eye=.2, eye_fwd=.15, ears="cow", ear_len=1.0, ear_w=.5, ear_ang=-80, tail="tuft", tail_len=.85,
   tail_r=.028, tail_ang=82, horns=.5, coat=dict(base=(246, 244, 238), patches=(36, 32, 34), nose=(220, 160, 160),
                                                  hoof=(56, 48, 44), udder=(236, 172, 170)), fur="sleek")
sp("bull", parent="cow", depth=.6, neck_r=.75, horns=1.25, coat=dict(base=(70, 46, 34), patches=None, nose=(60, 46, 44), hoof=(40, 32, 30)))
sp("dog", L=1.05, depth=.48, wid=.5, belly=.3, croup=.97, haunch=1.0, chest=1.0, legs="digi", bone=1.0,
   neck_len=.3, neck_ang=50, neck_r=.5, arch=8, head_len=.42, skull=.165, muz=.46, mr0=.7, mr1=.55, stop=.42, hang=18,
   jaw=.7, eye=.17, eye_fwd=.4, ears="flop", ear_len=1.15, ear_w=.6, ear_ang=0, tail="brush", tail_len=.6, tail_r=.045,
   tail_ang=-15, tail_curl=25, coat=dict(base=(160, 102, 56), belly=(232, 206, 160), nose=(34, 26, 26)), fur="medium",
   collar=True)
sp("retriever", parent="dog", coat=dict(base=(214, 164, 86), belly=(236, 206, 150), nose=(40, 30, 28)), tail="plume",
   tail_len=.62, tail_r=.06, fur="shaggy", ear_len=1.1)
sp("labrador", parent="dog", coat=dict(base=(226, 192, 126), belly=(236, 210, 160), nose=(40, 30, 28)), tail="thin",
   tail_r=.05, tail_len=.55)
sp("husky", parent="dog", collar=False, ears="point", ear_len=.95, ear_w=.6, ear_ang=8, tail="curl", tail_r=.06, tail_len=.55,
   tail_curl=200, eye_col=(110, 175, 235), fur="shaggy",
   coat=dict(base=(236, 236, 232), belly=(246, 246, 242), mask=(246, 246, 242), nose=(30, 28, 30), saddle=1,
             saddle_col=(96, 100, 112)))
sp("beagle", parent="dog", ears="hang", ear_len=1.25, ear_w=.7, tail="thin", tail_ang=-40, tail_curl=20, tail_len=.5,
   coat=dict(base=(196, 128, 60), belly=(246, 244, 238), mask=(246, 244, 238), saddle=1, saddle_col=(44, 36, 34),
             points=.45, pts_col=(246, 244, 238), tip=(246, 244, 238), nose=(30, 24, 24)))
sp("dalmatian", parent="dog", ears="flop", fur="sleek", coat=dict(base=(242, 240, 234), spots=(30, 28, 30),
                                                                     nose=(30, 24, 24)))
sp("dachshund", parent="dog", L=1.95, depth=.74, wid=.48, belly=.45, legs="digi", bone=1.15, neck_len=.38, neck_ang=40,
   head_len=.58, skull=.17, muz=.56, ears="hang", ear_len=1.5, ear_w=.75, tail="thin", tail_len=.75, tail_ang=15,
   coat=dict(base=(150, 72, 34), belly=(176, 94, 52), nose=(30, 24, 24)))
sp("corgi", parent="dog", collar=False, L=1.6, depth=.66, wid=.6, belly=.5, bone=1.2, head_len=.5, skull=.18, ears="point",
   ear_len=1.25, ear_w=.75, ear_ang=12, tail="stub", tail_len=.1,
   coat=dict(base=(214, 122, 52), belly=(250, 248, 240), mask=(250, 248, 240), nose=(30, 24, 24)))
sp("greyhound", parent="dog", collar=False, L=1.0, depth=.5, belly=0.0, wid=.42, bone=.8, neck_len=.44, neck_ang=42, head_len=.48,
   skull=.12, muz=.58, mr1=.35, stop=.15, ears="flop", ear_len=.8, tail="whip", tail_len=.8, tail_r=.025, tail_ang=60,
   tail_curl=-40, fur="sleek", coat=dict(base=(150, 150, 152), belly=(196, 196, 196), nose=(34, 30, 30)))
sp("terrier", parent="dog", L=.95, ears="fold", ear_len=.7, tail="stub", tail_len=.22, tail_ang=-70, fur="shaggy",
   coat=dict(base=(205, 172, 118), saddle=1, saddle_col=(60, 52, 48), nose=(30, 26, 26)))
sp("puppy", parent="dog", L=.9, depth=.52, head_len=.42, skull=.2, muz=.36, mr1=.5, eye=.22, ear_len=1.0, bone=1.2,
   tail_len=.4, coat=dict(base=(205, 150, 92), belly=(240, 218, 180), nose=(40, 30, 28)))
sp("wolf", parent="dog", collar=False, ears="point", ear_len=.9, ear_w=.6, tail="brush", tail_r=.07, tail_len=.62, tail_ang=55,
   tail_curl=0, fur="shaggy", coat=dict(base=(122, 116, 108), belly=(214, 208, 196), saddle=1,
                                         saddle_col=(70, 66, 62), mask=(214, 208, 196), nose=(30, 26, 26)))
sp("fox", L=1.25, depth=.5, wid=.45, belly=.25, croup=.98, haunch=.95, chest=.9, legs="digi", bone=.75,
   neck_len=.3, neck_ang=40, neck_r=.45, arch=6, head_len=.42, skull=.14, muz=.56, mr0=.55, mr1=.3, stop=.2, hang=15,
   jaw=.5, eye=.17, eye_fwd=.45, ears="point", ear_len=1.35, ear_w=.75, ear_ang=8, tail="brush", tail_len=.95,
   tail_r=.12, tail_ang=30, tail_curl=-12, fur="medium",
   coat=dict(base=(214, 104, 40), belly=(246, 240, 228), mask=(246, 240, 228), points=.42, pts_col=(46, 34, 30),
             tip=(248, 246, 240), ear_back=(46, 34, 30), nose=(30, 24, 24)))
sp("cat", L=1.15, depth=.46, wid=.5, belly=.35, croup=1.03, haunch=1.05, chest=.9, legs="digi", bone=.8,
   neck_len=.24, neck_ang=45, neck_r=.5, arch=6, head_len=.34, skull=.2, muz=.32, mr0=.6, mr1=.5, stop=.25, hang=10,
   jaw=.5, eye=.24, eye_fwd=.62, ears="point", ear_len=.85, ear_w=.75, ear_ang=4, tail="thin", tail_len=1.0, tail_r=.045,
   tail_ang=-20, tail_curl=70, eye_col=(160, 200, 70), fur="medium",
   coat=dict(base=(132, 126, 122), belly=(225, 218, 205), stripes=(70, 64, 62), nose=(226, 150, 150)))
sp("kitten", parent="cat", L=.95, depth=.52, skull=.25, eye=.27, ear_len=.95, tail_len=.8, bone=.95)
sp("bear", L=1.35, depth=.6, wid=.68, belly=.75, croup=.94, haunch=1.15, chest=1.1, legs="planti", bone=1.6,
   neck_len=.26, neck_ang=10, neck_r=.72, arch=-6, head_len=.42, skull=.19, muz=.48, mr0=.62, mr1=.5, stop=.25, hang=20,
   jaw=.75, eye=.11, eye_fwd=.5, ears="round", ear_len=.5, ear_w=.48, ear_ang=0, tail="stub", tail_len=.08,
   tail_r=.06, tail_ang=40, hump=1, fur="shaggy",
   coat=dict(base=(98, 66, 44), muzzle=(150, 116, 84), nose=(26, 22, 22), claw=(220, 210, 190)))
sp("polar bear", parent="bear", neck_len=.4, neck_ang=22, head_len=.46, skull=.16, hump=0,
   coat=dict(base=(242, 238, 226), muzzle=(236, 230, 214), nose=(26, 22, 22), claw=(90, 80, 70)))
sp("rabbit", L=1.0, depth=.62, wid=.6, belly=.6, croup=1.35, haunch=1.45, chest=.85, legs="digi", bone=.95,
   neck_len=.2, neck_ang=75, neck_r=.6, arch=0, head_len=.4, skull=.22, muz=.3, mr0=.72, mr1=.6, stop=.15, hang=5,
   jaw=.7, eye=.2, eye_fwd=.08, ears="long", ear_len=2.3, ear_w=.66, ear_ang=30, tail="pom", tail_len=.1, tail_r=.13,
   tail_ang=-20, hindfoot=1.0, fur="medium",
   coat=dict(base=(150, 120, 92), belly=(236, 228, 214), tail_col=(246, 244, 240), nose=(220, 150, 150)))

SYN = {"horse": "horse", "stallion": "horse", "mare": "horse", "foal": "pony", "pony": "pony", "donkey": "donkey",
       "mule": "donkey", "deer": "deer", "doe": "doe", "fawn": "doe", "hind": "doe", "stag": "stag", "elk": "stag", "reindeer": "stag",
       "cow": "cow", "calf": "cow", "bull": "bull", "ox": "bull", "dog": "dog", "puppy": "puppy", "pup": "puppy",
       "retriever": "retriever", "golden": "retriever", "labrador": "labrador", "lab": "labrador", "husky": "husky",
       "malamute": "husky", "dachshund": "dachshund", "wiener": "dachshund", "sausage": "dachshund", "corgi": "corgi",
       "greyhound": "greyhound", "whippet": "greyhound", "terrier": "terrier", "wolf": "wolf", "fox": "fox",
       "cat": "cat", "kitten": "kitten", "kitty": "kitten", "bear": "bear", "grizzly": "bear", "polar": "polar bear",
       "rabbit": "rabbit", "bunny": "rabbit", "hare": "rabbit", "beagle": "beagle", "dalmatian": "dalmatian",
       "siamese": "siamese", "tuxedo": "tuxedo"}
sp("siamese", parent="cat", coat=dict(base=(236, 222, 196), belly=(244, 236, 220), stripes=None, points=.55,
                                      pts_col=(78, 56, 44), face=(78, 56, 44), ear_back=(78, 56, 44), tip_dark=1,
                                      nose=(70, 50, 44)), eye_col=(90, 160, 235))
sp("tuxedo", parent="cat", coat=dict(base=(36, 34, 40), belly=(244, 242, 236), mask=(244, 242, 236), stripes=None,
                                     points=.25, pts_col=(244, 242, 236), nose=(226, 150, 150)))


# wave 16 (critic8 17:49: "a close-up of a lion's head" drew the whole lion side-on): big cats for HEAD close-ups only
# (their bodies stay on the old drawers - zz_creature routes only the portrait to the rig)
sp("lion", parent="cat", L=1.2, depth=.5, head_len=.44, skull=.19, muz=.48, mr0=.68, mr1=.6, stop=.18, hang=8, jaw=.75,
   eye=.2, eye_fwd=.62, ears="round", ear_len=.4, ear_w=.4, tail="tuft", tail_len=.8, tail_r=.04, ruff=1, fur="medium",
   eye_col=(200, 150, 50), coat=dict(base=(200, 152, 86), belly=(232, 208, 160), muzzle=(236, 220, 190), stripes=None,
                                      nose=(70, 46, 42), mane=(126, 72, 32)))
sp("lioness", parent="lion", ruff=0)
sp("tiger", parent="cat", L=1.25, depth=.5, head_len=.4, skull=.19, muz=.42, mr0=.72, mr1=.58, stop=.18, hang=8, jaw=.8,
   ruff=0, eye=.2, eye_fwd=.6, ears="round", ear_len=.6, ear_w=.6, fur="medium", eye_col=(210, 170, 60),
   coat=dict(base=(226, 128, 44), belly=(246, 240, 226), mask=(246, 240, 226), stripes=(28, 22, 22), nose=(200, 120, 110),
             ear_back=(30, 26, 26)))
SYN.update({"lion": "lion", "lioness": "lioness", "tiger": "tiger", "tigress": "tiger"})


def get(name):
    """species parameters with parent / BASE fallback (copy)"""
    kw = dict(H.get(name, {}))
    par = kw.pop("parent", None)
    out = dict(BASE)
    if par:
        out.update(get(par))
    coat = dict(out.get("coat", {}))
    out.update(kw)
    if "coat" in kw and par:
        coat.update(kw["coat"])
        out["coat"] = coat
    out["name"] = name
    return out


def lookup(concept, word):
    """the species row for a concept + the prompt noun ("golden retriever" -> retriever)"""
    w = (word or "").lower()
    for k in sorted(SYN, key=len, reverse=True):
        if k in w.split() or (len(k) > 4 and k in w):
            return SYN[k]
    return SYN.get(concept, concept if concept in H else None)


# ------------------------------------------------------------------------------------------------ wave 16 (tetrapod)
# rule (docs/research16/animals.md rule 7, artnerds "drawing horses general proportions"): proportions in HEAD units
# (head = muzzle tip to the front of the ear). The rig is built in withers units, so creature.fit_heads() turns each row
# into head_len / depth / L / neck_len by measuring the built standing skeleton (knob tprop). Keys:
#   withers  withers height            body   point of the shoulder (brisket) -> point of the buttock
#   girth    withers -> under the chest  neck   neck base -> poll
# horse: everything sourced (withers = body length, 1 head each for neck and girth depth; body 2.5-3 heads -> 2.6).
# dog / cat: my estimates from breed standards (Labrador / retriever "slightly longer than tall", chest to the elbow =
# half the height; a cat's body ~1.5 x its shoulder height) - starting values, not sourced.
HEADS = {
    "horse": dict(withers=2.6, body=2.6, girth=1.1, neck=1.05),
    "pony": dict(withers=2.4, body=2.5, girth=1.05, neck=.95),
    "dog": dict(withers=2.4, body=2.65, girth=1.2),
    "cat": dict(withers=2.95, body=4.4, girth=1.25),
}
# rows that inherit the parent's table (a breed that sets its own body length keeps it: dachshund, corgi ...)
HEADS_INHERIT = {"retriever", "labrador", "husky", "beagle", "dalmatian", "kitten", "siamese", "tuxedo"}

# rule (animals.md rules 12 + 14, vanat run/plate1 + gamedeveloper "Animating four-legged beasts"): spine flexibility is
# the main thing that separates species in motion - carnivores lengthen the stride with the trunk, horses and cattle
# keep a stiff back. 0 = rigid, 1 = a cat / greyhound (values my estimate)
FLEX = {"horse": .3, "pony": .3, "donkey": .25, "deer": .45, "doe": .45, "stag": .4, "cow": .15, "bull": .12,
        "dog": .8, "retriever": .75, "labrador": .75, "husky": .8, "beagle": .75, "dalmatian": .85, "dachshund": .5,
        "corgi": .55, "greyhound": 1.0, "terrier": .7, "puppy": .7, "wolf": .85, "fox": .9, "cat": 1.0, "kitten": .9,
        "siamese": 1.0, "tuxedo": 1.0, "bear": .4, "polar bear": .4, "rabbit": .7}


def heads_row(name):
    if name in HEADS:
        return HEADS[name]
    if name in HEADS_INHERIT:
        par = H.get(name, {}).get("parent")
        return HEADS.get(par)
    return None
