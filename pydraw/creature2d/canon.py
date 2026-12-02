"""Species canon for the 2D quadruped drawer (wave 20, quad lane).

Every length is in WITHERS HEIGHTS (W = ground to the top of the shoulder blades = 1) unless it says heads. Each value
is a RANGE (lo, hi); resolve() picks one value per instance from the seed, so two foxes are not clones and no number is
typed from one picture. Sources are research 21 rules (docs/research21/rules/animal.jsonl) and research 20
(docs/research20/animals.md, copy_animals.md):

  head    head length (poll -> nose) / W            animal-006 (horse, cow, sheep, deer, wolf, cat 0.40; big dog 0.33;
                                                     bear 0.50), copy_animals A4
  body    point of shoulder -> point of buttock / W  animal-007 (square 0.95-1.05 .. fox 1.4-1.6)
  clear   ground -> belly at the girth / W           animal-009; depth (withers -> brisket) = 1 - clear (animal-008)
  croup   croup height / W                           animal-093
  neck    withers point -> poll in HEADS, as built   animal-010 gives the neck proper (horse 1.0-1.05 heads); measured
                                                     from the WITHERS point it is longer (copy_animals A3: Stubbs'
                                                     walking horse 0.76 W = 1.9 heads, dog 0.32 W, cat 0.38 W)
  nang    neck angle above level, standing (deg)     animal-019 (poll height per species)
  hang    head axis below level, standing (deg)      animal-019 / 020
  hock    hock height / W                            animal-011
  carpus  front wrist height / W                     animal-011
  fore    forearm half-width / W; cannon = lower leg half-width / W   copy_animals leg widths (forearm 15-20, cannon
          7-9 per 100 px W -> half widths .075-.1 / .035-.045)
  tail    (kind, length / body length, carriage deg below level)      animal-012, key shapes 051-057
  ears    (kind, length / head, angle back deg)
  legs    ungul | digi | planti                      animal-023
  marks   identity marks (key shapes, animal-051..058, 098): drawn by quad.py
  coat    colours (base, belly, points, ...); fur sleek | medium | shaggy | wool (animal-072)
"""
import random
import zlib

R = {}


def sp(name, parent=None, **kw):
    row = dict(R[parent]) if parent else {}
    if parent:
        row["coat"] = dict(R[parent]["coat"])
        row["marks"] = list(R[parent].get("marks", ()))
    coat = kw.pop("coat", None)
    if coat:
        row["coat"].update(coat) if "coat" in row else row.__setitem__("coat", dict(coat))
    row.update(kw)
    row["name"] = name
    R[name] = row
    return row


# ---- ungulates
sp("horse", legs="ungul", head=(.38, .42), body=(1.02, 1.15), clear=(.55, .59), croup=(.98, 1.01), neck=(1.5, 1.75),
   nang=(32, 40), hang=(40, 50), hock=(.37, .41), carpus=(.27, .3), fore=(.08, .09), cannon=(.034, .038), tuck=(.0, .03),
   tail=("hair", (.55, .65), 75), ears=("horse", .3, -5), fur="sleek",
   head_shape=dict(skull=.23, muzzle=.15, jaw=.25, jaw_at=.34, stop=.0, muz_drop=.02),
   marks=["mane", "points", "hoof"],
   coat=dict(base=(122, 74, 44), belly=None, points=(40, 30, 28), mane=(36, 26, 22), hoof=(44, 38, 34),
             nose=(70, 54, 50)))
sp("pony", "horse", head=(.42, .46), body=(1.0, 1.1), clear=(.52, .56), neck=(1.3, 1.5), fore=(.09, .1),
   cannon=(.04, .045))
sp("foal", "horse", head=(.45, .52), body=(.85, .92), clear=(.63, .68), neck=(1.3, 1.4), fore=(.06, .07),
   cannon=(.03, .033), hock=(.4, .44), tail=("hair", (.3, .35), 60), marks=["mane", "hoof"])
sp("zebra", "horse", head=(.42, .45), body=(1.0, 1.08), ears=("horse", .38, -5), tail=("tuft", (.5, .55), 80),
   marks=["mane_short", "stripes", "hoof"], coat=dict(base=(238, 236, 228), stripes=(26, 24, 26), mane=(30, 28, 30),
                                                      points=None, nose=(30, 28, 30)))
sp("donkey", "horse", head=(.46, .5), body=(1.0, 1.08), clear=(.52, .56), neck=(1.25, 1.4), nang=(30, 40), hang=(45, 55),
   ears=("long", .62, 10), tail=("tuft", (.5, .58), 80), fore=(.075, .085),
   marks=["mane_short", "muzzle_pale", "belly_pale", "hoof", "eye_ring"],
   coat=dict(base=(128, 120, 114), belly=(214, 208, 198), points=None, mane=(64, 58, 56), muzzle=(222, 216, 206),
             nose=(60, 52, 50)))
sp("cow", legs="ungul", head=(.42, .45), body=(1.2, 1.35), clear=(.38, .42), croup=(.99, 1.02), neck=(1.0, 1.15),
   nang=(8, 18), hang=(42, 50), hock=(.3, .34), carpus=(.24, .27), fore=(.085, .095), cannon=(.042, .048),
   tuck=(-.035, -.01), tail=("tuft", (.55, .62), 88), ears=("cow", .32, -85), fur="sleek",
   head_shape=dict(skull=.23, muzzle=.2, jaw=.2, jaw_at=.38, stop=.0, muz_drop=.04),
   marks=["horns", "udder", "hips", "patches", "muzzle_pink", "hoof", "dewlap"],
   coat=dict(base=(244, 242, 236), patches=(34, 30, 32), muzzle=(228, 170, 168), hoof=(56, 48, 44),
             udder=(232, 168, 166), horn=(226, 216, 190), nose=(214, 150, 150)))
sp("calf", "cow", head=(.5, .55), body=(.95, 1.05), clear=(.5, .56), fore=(.07, .08), cannon=(.036, .04),
   marks=["patches", "muzzle_pink", "hoof"])
sp("bull", "cow", clear=(.36, .4), neck=(.9, 1.0), fore=(.1, .11), cannon=(.05, .055),
   marks=["horns", "hips", "muzzle_pink", "hoof", "dewlap", "hump_neck"],
   coat=dict(base=(64, 44, 34), patches=None, muzzle=(80, 62, 56), nose=(60, 46, 44), horn=(220, 210, 180)))
sp("bison", "bull", head=(.46, .5), clear=(.4, .44), croup=(.82, .88), nang=(-5, 5), hang=(55, 65),
   marks=["horns_short", "hump", "beard", "hoof", "shag_front"], fur="shaggy",
   coat=dict(base=(84, 60, 42), front=(52, 38, 28), muzzle=(40, 30, 26), horn=(40, 34, 30)))
sp("sheep", legs="ungul", head=(.38, .42), body=(1.0, 1.1), clear=(.45, .5), croup=(.99, 1.02), neck=(.95, 1.1),
   nang=(25, 35), hang=(45, 58), hock=(.29, .32), carpus=(.23, .26), fore=(.04, .045), cannon=(.028, .032),
   tuck=(-.02, 0), tail=("stub", (.12, .16), 70), ears=("side", .3, -80), fur="wool",
   head_shape=dict(skull=.24, muzzle=.15, jaw=.16, jaw_at=.4, stop=.0, muz_drop=.03),
   marks=["wool", "dark_face", "hoof"],
   coat=dict(base=(236, 230, 214), face=(52, 46, 46), legs=(60, 54, 52), hoof=(36, 32, 32), nose=(40, 34, 34)))
sp("lamb", "sheep", head=(.46, .52), body=(.9, .98), clear=(.52, .56), coat=dict(face=(230, 222, 206),
                                                                                 legs=(220, 210, 196)))
sp("goat", legs="ungul", head=(.4, .44), body=(1.0, 1.08), clear=(.48, .52), croup=(1.0, 1.03), neck=(1.1, 1.25),
   nang=(40, 50), hang=(40, 50), hock=(.3, .33), carpus=(.24, .27), fore=(.05, .055), cannon=(.03, .034),
   tuck=(0, .02), tail=("up", (.14, .18), -60), ears=("side", .4, -60), fur="medium",
   head_shape=dict(skull=.22, muzzle=.13, jaw=.15, jaw_at=.4, stop=.0, muz_drop=.02),
   marks=["horns_back", "beard", "hoof"],
   coat=dict(base=(232, 226, 214), horn=(150, 136, 116), hoof=(52, 46, 42), nose=(120, 100, 96)))
sp("pig", legs="ungul", head=(.36, .4), body=(1.3, 1.45), clear=(.27, .32), croup=(1.0, 1.03), neck=(.5, .6),
   nang=(0, 10), hock=(.2, .23), carpus=(.16, .19), fore=(.085, .095), cannon=(.06, .066),
   tuck=(-.04, -.01), tail=("curl", (.12, .16), 0), ears=("flop_fwd", .38, 0), fur="sleek", hang=(14, 22),
   head_shape=dict(skull=.36, muzzle=.22, jaw=.32, jaw_at=.42, stop=.02, muz_drop=.0),
   marks=["snout", "hoof"],
   coat=dict(base=(238, 178, 170), belly=(240, 190, 182), hoof=(150, 110, 100), nose=(236, 140, 146),
             ear=(214, 140, 140)))
sp("deer", legs="ungul", head=(.4, .44), body=(1.05, 1.15), clear=(.5, .55), croup=(1.0, 1.04), neck=(1.0, 1.15),
   nang=(45, 55), hang=(32, 42), hock=(.4, .45), carpus=(.27, .3), fore=(.055, .062), cannon=(.025, .028),
   tuck=(.02, .05), tail=("flag", (.12, .15), -20), ears=("deer", .48, 30), fur="sleek",
   head_shape=dict(skull=.22, muzzle=.11, jaw=.15, jaw_at=.38, stop=.0, muz_drop=.03),
   marks=["antlers", "rump", "belly_pale", "hoof", "nose_dark", "throat_pale"],
   coat=dict(base=(150, 100, 60), belly=(228, 214, 190), rump=(240, 234, 222), hoof=(40, 34, 30),
             nose=(30, 26, 24), antler=(196, 172, 136)))
sp("doe", "deer", marks=["rump", "belly_pale", "hoof", "nose_dark", "throat_pale"])
sp("fawn", "doe", head=(.46, .52), body=(.9, .98), clear=(.58, .62), marks=["rump", "belly_pale", "hoof", "nose_dark",
                                                                          "fawn_spots"])
sp("reindeer", "deer", clear=(.45, .5), fore=(.065, .072), cannon=(.032, .036), neck=(.95, 1.05),
   marks=["antlers_big", "mane_throat", "hoof", "belly_pale"],
   coat=dict(base=(120, 100, 84), belly=(214, 206, 190), mane=(222, 214, 198)))
sp("moose", "deer", head=(.48, .52), body=(.95, 1.05), clear=(.55, .6), croup=(.9, .94), neck=(.75, .85), nang=(25, 35),
   hang=(40, 50), fore=(.07, .08), cannon=(.034, .038), ears=("deer", .38, 20), tail=("stub", (.06, .08), 60),
   head_shape=dict(skull=.2, muzzle=.2, jaw=.18, jaw_at=.4, stop=.0, muz_drop=.08),
   marks=["palmate", "hump", "bell", "hoof"],
   coat=dict(base=(64, 48, 38), belly=None, legs=(150, 130, 110), antler=(176, 156, 126)))

# ---- digitigrade
sp("dog", legs="digi", head=(.36, .4), body=(1.0, 1.1), clear=(.5, .54), croup=(.97, 1.0), neck=(1.0, 1.15),
   nang=(38, 48), hang=(20, 32), hock=(.25, .29), carpus=(.15, .18), fore=(.07, .078), cannon=(.04, .045),
   tuck=(.06, .1), tail=("sabre", (.5, .6), 20), ears=("drop", .38, 10), fur="medium",
   head_shape=dict(skull=.27, muzzle=.15, jaw=.16, jaw_at=.45, stop=.08, muz_drop=.04),
   marks=["paw", "collar"],
   coat=dict(base=(170, 112, 62), belly=(226, 196, 150), nose=(30, 24, 24)))
sp("puppy", "dog", head=(.48, .55), body=(.85, .95), clear=(.46, .5), fore=(.085, .095), cannon=(.055, .06),
   tail=("sabre", (.35, .4), 0), head_shape=dict(skull=.32, muzzle=.13, jaw=.16, jaw_at=.45, stop=.1, muz_drop=.04))
sp("retriever", "dog", fur="shaggy", tail=("plume", (.55, .62), 25), coat=dict(base=(212, 160, 84),
                                                                              belly=(232, 200, 140)))
sp("labrador", "dog", coat=dict(base=(220, 186, 120), belly=(232, 204, 150)), tail=("otter", (.5, .55), 25))
sp("husky", "dog", ears=("prick", .34, 8), tail=("curl_up", (.5, .55), -40), fur="shaggy",
   marks=["paw", "mask_pale", "saddle"],
   coat=dict(base=(236, 236, 232), saddle=(92, 96, 108), belly=(244, 244, 240), mask=(246, 246, 242),
             eye=(110, 175, 235)))
sp("german shepherd", "dog", ears=("prick", .38, 12), tail=("brush", (.55, .6), 35), croup=(.92, .95),
   marks=["paw", "saddle"], coat=dict(base=(176, 118, 60), saddle=(36, 30, 28), belly=(200, 150, 90)))
sp("dalmatian", "dog", fur="sleek", marks=["paw", "spots", "collar"], coat=dict(base=(242, 240, 234), spots=(28, 26, 28),
                                                                       belly=None))
sp("beagle", "dog", clear=(.46, .5), ears=("drop", .48, 0), tail=("sabre", (.45, .5), -40),
   marks=["paw", "saddle", "tail_tip"], coat=dict(base=(196, 128, 60), saddle=(40, 32, 30), belly=(246, 244, 238),
                                                  tip=(246, 244, 238)))
sp("dachshund", "dog", head=(.55, .62), body=(1.9, 2.1), clear=(.2, .25), hock=(.18, .2), carpus=(.1, .12),
   fore=(.1, .11), cannon=(.07, .075), ears=("drop", .5, 0), tail=("sabre", (.35, .4), 10),
   coat=dict(base=(146, 70, 34), belly=(170, 92, 50)))
sp("corgi", "dog", head=(.5, .55), body=(1.55, 1.7), clear=(.28, .32), hock=(.18, .2), carpus=(.1, .12),
   fore=(.1, .11), cannon=(.07, .075), ears=("prick", .42, 10), tail=("stub", (.06, .08), 0),
   marks=["paw", "mask_pale"], coat=dict(base=(214, 122, 52), belly=(250, 248, 240), mask=(250, 248, 240)))
sp("greyhound", "dog", body=(1.0, 1.08), clear=(.5, .55), tuck=(.2, .25), fore=(.055, .06), cannon=(.03, .033),
   tail=("whip", (.65, .75), 60), fur="sleek", head_shape=dict(skull=.22, muzzle=.11, jaw=.13, jaw_at=.45, stop=.03,
                                                               muz_drop=.03),
   ears=("rose", .3, 40), coat=dict(base=(150, 150, 152), belly=(190, 190, 190)))
sp("poodle", "dog", fur="wool", ears=("drop", .45, 0), tail=("pom", (.3, .35), -50), coat=dict(base=(240, 236, 228),
                                                                                              belly=None))
sp("terrier", "dog", head=(.4, .44), clear=(.46, .5), ears=("fold", .3, 0), tail=("up", (.25, .3), -70),
   fur="shaggy", marks=["paw", "saddle", "beard"], coat=dict(base=(206, 172, 118), saddle=(60, 52, 48)))
sp("wolf", "dog", head=(.39, .42), body=(1.1, 1.2), clear=(.52, .56), nang=(25, 35), hang=(22, 32),
   ears=("prick", .3, 8), tail=("brush", (.45, .5), 60), fur="shaggy", tuck=(.05, .08),
   head_shape=dict(skull=.25, muzzle=.14, jaw=.15, jaw_at=.45, stop=.05, muz_drop=.04),
   marks=["paw", "saddle", "mask_pale", "ruff"],
   coat=dict(base=(128, 120, 108), saddle=(70, 66, 62), belly=(212, 204, 190), mask=(214, 208, 196),
             eye=(200, 170, 80)))
sp("fox", legs="digi", head=(.4, .44), body=(1.35, 1.5), clear=(.5, .54), croup=(.97, 1.0), neck=(.7, .8),
   nang=(20, 30), hang=(25, 35), hock=(.25, .29), carpus=(.15, .18), fore=(.052, .058), cannon=(.028, .032),
   tuck=(.03, .06), tail=("brush", (.6, .7), 30), ears=("prick", .42, 6), fur="medium",
   head_shape=dict(skull=.26, muzzle=.11, jaw=.17, jaw_at=.42, stop=.05, muz_drop=.04),
   marks=["paw", "stockings", "bib", "tail_tip", "ear_backs"],
   coat=dict(base=(210, 102, 40), belly=(246, 240, 228), mask=(246, 240, 228), points=(40, 30, 28),
             tip=(248, 246, 240), ear_back=(40, 30, 28), nose=(30, 24, 24), eye=(200, 140, 40)))
sp("cat", legs="digi", head=(.42, .47),       # Muybridge cat 0.47 (research 20 table)
   body=(1.3, 1.42), clear=(.45, .5), croup=(1.02, 1.06), neck=(.7, .85),
   nang=(22, 32), hang=(15, 25), hock=(.25, .28), carpus=(.15, .17), fore=(.055, .06), cannon=(.032, .036),
   tuck=(.07, .1), tail=("cat", (.68, .75), 40), ears=("cat", .38, 4), fur="medium",
   head_shape=dict(skull=.36, muzzle=.13, jaw=.2, jaw_at=.5, stop=.1, muz_drop=.03),
   marks=["paw", "stripes_tabby", "whiskers"],
   coat=dict(base=(140, 132, 126), belly=(222, 214, 202), stripes=(74, 68, 66), nose=(222, 148, 148),
             eye=(170, 196, 70)))
sp("kitten", "cat", head=(.5, .56), body=(1.05, 1.15), clear=(.47, .52), fore=(.065, .072), cannon=(.042, .046),
   tail=("cat", (.55, .6), 30))
sp("lion", "cat", head=(.36, .4), body=(1.28, 1.38), clear=(.47, .52), croup=(.96, 1.0), nang=(18, 28), hang=(10, 20),
   fore=(.085, .095), cannon=(.055, .06), ears=("round", .2, 0), tail=("tuftc", (.62, .7), 70),
   head_shape=dict(skull=.34, muzzle=.21, jaw=.22, jaw_at=.5, stop=.08, muz_drop=.04),
   marks=["paw", "lion_mane", "tail_tuft", "muzzle_pale"],
   coat=dict(base=(198, 150, 86), belly=(228, 204, 158), mane=(130, 82, 40), muzzle=(236, 222, 196),
             tuft=(70, 46, 30), nose=(150, 90, 80), eye=(200, 150, 50)))
sp("lioness", "lion", marks=["paw", "tail_tuft", "muzzle_pale"])
sp("tiger", "lion", body=(1.4, 1.52), tail=("cat", (.6, .68), 50),
   marks=["paw", "stripes_tiger", "muzzle_pale", "belly_pale"],
   coat=dict(base=(222, 120, 40), belly=(246, 238, 222), stripes=(30, 24, 22), muzzle=(246, 240, 228),
             nose=(200, 120, 110), eye=(220, 180, 60)))
sp("leopard", "lion", body=(1.35, 1.45), fore=(.075, .085), cannon=(.048, .052), tail=("cat", (.7, .78), 30),
   marks=["paw", "rosettes", "belly_pale"], coat=dict(base=(214, 168, 96), belly=(240, 228, 200), spots=(40, 32, 26)))
sp("cheetah", "leopard", clear=(.55, .6), tuck=(.15, .2), fore=(.06, .066), cannon=(.034, .038),
   marks=["paw", "spots", "belly_pale", "tear_line"], coat=dict(base=(222, 180, 110)))
sp("panther", "leopard", marks=["paw"], coat=dict(base=(34, 32, 36), belly=None, spots=None, eye=(210, 190, 70)))
sp("hyena", "dog", croup=(.82, .87), head=(.44, .48), ears=("round", .3, 0), tail=("tuft", (.3, .35), 70),
   marks=["paw", "spots"], coat=dict(base=(170, 146, 108), spots=(60, 48, 40), belly=None))
sp("rabbit", legs="digi", head=(.48, .54), body=(1.05, 1.15), clear=(.3, .36), croup=(1.25, 1.35), neck=(.3, .4),
   nang=(55, 70), hang=(10, 20), hock=(.06, .08), carpus=(.1, .12), fore=(.05, .055), cannon=(.035, .04),
   tuck=(-.05, 0), tail=("pom", (.12, .14), -30), ears=("rabbit", 1.05, 25), fur="medium",
   head_shape=dict(skull=.33, muzzle=.16, jaw=.2, jaw_at=.45, stop=.05, muz_drop=.03),
   marks=["paw", "tail_white", "belly_pale"],
   coat=dict(base=(150, 120, 92), belly=(232, 222, 206), tail=(246, 244, 240), nose=(214, 150, 150),
             eye=(60, 40, 30)))
sp("raccoon", "dog", head=(.42, .46), body=(1.2, 1.3), clear=(.38, .42), croup=(1.05, 1.1), ears=("round", .3, 0),
   tail=("brush", (.45, .5), 30), legs="planti", marks=["paw", "mask_bandit", "tail_rings"], fur="shaggy",
   coat=dict(base=(128, 124, 118), belly=(176, 170, 160), mask=(30, 28, 30), muzzle=(230, 226, 218)))

# ---- plantigrade
sp("bear", legs="planti", head=(.48, .52), body=(1.0, 1.1), clear=(.38, .42), croup=(.92, .96), neck=(.9, 1.0),
   nang=(-8, 2), hang=(18, 28), hock=(.09, .12), carpus=(.12, .14), fore=(.13, .145), cannon=(.1, .11),
   tuck=(-.03, 0), tail=("none", (.0, .0), 40), ears=("round", .2, 0), fur="shaggy",
   head_shape=dict(skull=.3, muzzle=.16, jaw=.22, jaw_at=.42, stop=.05, muz_drop=.03),
   marks=["hump", "claws", "muzzle_pale"],
   coat=dict(base=(96, 64, 42), muzzle=(150, 118, 86), nose=(26, 22, 22), claw=(214, 204, 186), eye=(40, 28, 20)))
sp("polar bear", "bear", head=(.42, .46), neck=(1.2, 1.3), nang=(10, 18), marks=["claws"],
   head_shape=dict(skull=.24, muzzle=.13, jaw=.15, jaw_at=.45, stop=.0, muz_drop=.02),
   coat=dict(base=(240, 236, 222), muzzle=(236, 230, 214), claw=(90, 80, 70)))
sp("panda", "bear", head=(.5, .55), marks=["panda"], coat=dict(base=(244, 242, 236), patch=(28, 26, 30),
                                                                muzzle=(244, 242, 236)))

sp("elephant", legs="pillar", head=(.4, .44), body=(1.0, 1.1), clear=(.45, .5), croup=(.88, .92), neck=(.35, .45),
   nang=(5, 15), hang=(62, 70), hock=(.25, .28), carpus=(.22, .25), fore=(.11, .12), cannon=(.095, .105),
   tuck=(-.04, 0), tail=("tuft", (.35, .4), 85), ears=("elephant", .75, 0), fur="sleek",
   head_shape=dict(skull=.34, muzzle=.16, jaw=.18, jaw_at=.5, stop=.0, muz_drop=.0),
   marks=["trunk", "tusks", "toenails"],                               # animal-098: 2.5 heads high, angular, trunk
   coat=dict(base=(138, 132, 128), tusk=(236, 228, 206), nose=(120, 112, 108), hoof=(170, 162, 150)))
sp("calf elephant", "elephant", head=(.5, .55), body=(.9, 1.0), marks=["trunk", "toenails"])

# ---- words -> rows (concept names, breeds, young)
SYN = {"horse": "horse", "stallion": "horse", "mare": "horse", "pony": "pony", "foal": "foal", "colt": "foal",
       "zebra": "zebra", "donkey": "donkey", "mule": "donkey", "burro": "donkey",
       "cow": "cow", "cattle": "cow", "calf": "calf", "bull": "bull", "ox": "bull", "oxen": "bull", "bison": "bison",
       "buffalo": "bison", "yak": "bison",
       "sheep": "sheep", "ram": "sheep", "ewe": "sheep", "lamb": "lamb", "goat": "goat", "kid": "goat",
       "pig": "pig", "piglet": "pig", "hog": "pig", "boar": "pig", "swine": "pig",
       "deer": "deer", "stag": "deer", "buck": "deer", "doe": "doe", "hind": "doe", "fawn": "fawn", "elk": "deer",
       "reindeer": "reindeer", "caribou": "reindeer", "moose": "moose",
       "dog": "dog", "puppy": "puppy", "pup": "puppy", "retriever": "retriever", "golden": "retriever",
       "labrador": "labrador", "lab": "labrador", "husky": "husky", "malamute": "husky", "shepherd": "german shepherd",
       "dalmatian": "dalmatian", "beagle": "beagle", "dachshund": "dachshund", "corgi": "corgi",
       "greyhound": "greyhound", "whippet": "greyhound", "poodle": "poodle", "terrier": "terrier",
       "wolf": "wolf", "coyote": "wolf", "fox": "fox", "hyena": "hyena", "raccoon": "raccoon",
       "cat": "cat", "kitten": "kitten", "kitty": "kitten", "lion": "lion", "lioness": "lioness", "tiger": "tiger",
       "leopard": "leopard", "jaguar": "leopard", "cheetah": "cheetah", "panther": "panther", "cougar": "lioness",
       "puma": "lioness",
       "bear": "bear", "grizzly": "bear", "polar bear": "polar bear", "panda": "panda",
       "rabbit": "rabbit", "bunny": "rabbit", "hare": "rabbit", "elephant": "elephant"}

# concepts (registry names) whose drawer this package can replace
CONCEPTS = ("horse", "zebra", "donkey", "cow", "sheep", "goat", "pig", "deer", "moose", "bison", "dog", "wolf", "fox",
            "cat", "lion", "tiger", "leopard", "hyena", "rabbit", "bear", "polar bear", "raccoon", "panda", "unicorn", "elephant")


def lookup(concept, word):
    """species row name for a parsed instance (word first: breeds live in the word), or None"""
    w = (word or "").lower()
    toks = w.replace("-", " ").split()
    for n in (2, 1):
        for i in range(len(toks) - n + 1):
            k = " ".join(toks[i:i + n])
            if k in SYN:
                return SYN[k]
            if k.endswith("s") and k[:-1] in SYN:
                return SYN[k[:-1]]
    c = (concept or "").lower()
    if c == "unicorn":
        return "horse"
    return SYN.get(c)


def resolve(name, seed=0, cute=False):
    """one instance of the species: every range resolved from the seed. cute=True walks the cute ladder
    (animal-081: bigger head, shorter body and legs) for cartoon / chibi / children's book styles only (animal-099)"""
    row = R[name]
    rng = random.Random(zlib.crc32(name.encode()) * 7919 + int(seed))
    out = {}
    for k, v in row.items():
        if isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            out[k] = v[0] + (v[1] - v[0]) * rng.random()
        else:
            out[k] = v
    out["coat"] = dict(row["coat"])
    out["marks"] = list(row.get("marks", ()))
    out["head_shape"] = dict(row.get("head_shape") or dict(skull=.25, muzzle=.14, jaw=.16, jaw_at=.42, stop=.04,
                                                           muz_drop=.03))
    t = row["tail"]
    out["tail"] = (t[0], t[1][0] + (t[1][1] - t[1][0]) * rng.random() if isinstance(t[1], tuple) else t[1], t[2])
    if cute:
        # bigger, ROUNDER head (not a longer one): a bigger cranium, a shorter muzzle (animal-081)
        out["head"] *= 1.25
        out["body"] *= .85
        out["clear"] = out["clear"] * .9
        out["fore"] *= 1.2
        out["cannon"] *= 1.25
        hs = out["head_shape"]
        hs["skull"] = min(.42, hs["skull"] * 1.35)
        hs["muzzle"] *= .75
        hs["jaw"] *= 1.1
    out["rng"] = rng
    return out
