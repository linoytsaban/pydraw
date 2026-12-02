"""Birds drawn 2D-first, the way bird illustrators build them (wave 20, bird lane). Pure code, CPU only.

Knob PYDRAW_EXP c2d=1 (the creature2d package, default OFF; c2d_bird=0 turns this lane off): every bird the vocabulary draws (owl, duck, goose, swan, pigeon, heron /
egret / stork, crow, songbirds, gull, chicken / rooster / chick, parrot, eagle / hawk perched, flamingo) goes through
draw() below instead of the tube rig (pydraw/rig/bird.py) or the old sprites. c2d_bird_ground (on with the lane):
a bird stands or perches unless the prompt says it flies (animal-086, pydraw/layout.py hook).

The artist's order (John Muir Laws' method, research 21 animal-064, 065, 021, 067, 069; Seton's feather tracts,
animal-068; Sibley's parts of a bird, animal-095), each step one function:
  1. canon row   ROWS[name]: proportions as RANGES in body-egg lengths (the seed picks inside them)
  2. posture     pose_for(): the verb and the place pick perch / stand / walk / peck / swim / wade / fly / land /
                 sleep (animal-086); posture line at the species' rest angle (animal-064)
  3. layout      build_*(): named 2D landmarks (crown, eye, gape, bill tip, wrist, primary tip, tail tip, leg exit,
                 feet) and closed outlines per mass, in unit coords (body egg length 1, y up, facing +x, origin =
                 the feet's contact point / the water line / the flight centre). 3D is used only for an open wing.
  4. value plan  Plan: one light, a lit and a shadow value per local colour from the scene's light (ctx.L)
  5. masses      painted back to front (far leg, far wing, tail, body, near leg, folded wing, neck, head, bill, near
                 wing), then DESIGNED shadow shapes: a crescent on the side away from the light per mass, the wing's
                 cast shadow on the flank, the head's on the breast (not lighting computed on tubes)
  6. features    eye (dark, one catch-light upper front), eye ring, gape line, nostril, wing bars, markings, toes and
                 talons, sized by the bird's pixel size (size ladder animal-078..080)
  7. marks last  feather-group edges (covert scallops, tertial and primary edges) only when the bird is big enough
Writes cv.px / ids / part / nbuf (designed pseudo-normals) / zbuf / fdir like the rig, so the pixel finish and every
G-buffer medium read it. Landmarks of the last drawn birds: LAST[cv.cur_id] (critic13)."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw

KNOB = "c2d_bird"
LAST = {}

# --------------------------------------------------------------------------------------------------------- knobs
def _exp():
    return dict(kv.split("=", 1) for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def on(name=KNOB, default="1"):
    """the package knob c2d (default OFF) gates everything (creature2d/__init__.py); c2d_bird=0 turns the bird lane
    off; each c2d_bird_* sub-knob is on with the lane unless set to 0 (or given another default)"""
    ev = _exp()
    if ev.get("c2d", "0") == "0" or ev.get(KNOB, "1") == "0":
        return False
    return ev.get(name, default) != "0"


# --------------------------------------------------------------------------------------------------------- canon
# Units: the body egg's length (breast to vent, no tail) = 1. Every proportion is a RANGE (lo, hi); the seed picks
# inside it. Sources: research 21 animal.md (rule ids in comments), Sibley parts-of-a-bird, Laws' head size check.
# keys: dep body depth / length; head head diameter; neck neck length; bill (length / head diameter, base depth /
# head diameter, shape); tail (length, angle to the body axis deg, + = up); leg visible tarsus; tib visible bare
# tibia (waders); toe type; wing folded wing length; proj primary projection past the body; span flying span;
# post posture deg above horizontal (perch, stand, swim); eye radius / head diameter; hang neck carriage.
R0 = dict(dep=(.58, .64), head=(.40, .46), neck=(0, 0), bill=(.42, .38, "cone"), tail=(.45, .58), tail_ang=(-6, 4),
          tail_shape="wedge", leg=(.26, .32), tib=0, toe="perch", wing=(.95, 1.05), proj=(.15, .25), span=(2.0, 2.3),
          post=dict(perch=(40, 58), stand=(28, 38), swim=(5, 8)), eye=(.11, .13), hang=60, fly="flap",
          wingshape="round", fam="passerine")
ROWS = {
    # songbirds (animal-063: head .40-.50 body, cone / thin bill .3-.5 head, wingtip 1/3-1/2 down the tail)
    "songbird": dict(col=dict(back=(122, 98, 74), belly=(226, 214, 190), wing=(104, 82, 62), prim=(70, 56, 46),
                              tail=(86, 68, 54), bill=(60, 52, 46), leg=(120, 92, 76))),
    "robin": dict(bill=(.5, .26, "thin"), leg=(.32, .38), tail=(.55, .65), post=dict(perch=(38, 50), stand=(30, 40), swim=(5, 8)),
                  col=dict(back=(112, 100, 88), head=(70, 64, 60), belly=(236, 230, 218), breast=(222, 106, 46),
                           wing=(96, 86, 76), prim=(66, 60, 56), tail=(62, 58, 56), bill=(226, 178, 60),
                           leg=(110, 90, 80), eyering=(240, 236, 224))),
    "sparrow": dict(bill=(.4, .46, "cone"), col=dict(back=(150, 106, 66), head=(130, 112, 100), cap=(122, 82, 50),
                                                   belly=(214, 206, 188), wing=(140, 96, 58), prim=(84, 60, 42),
                                                   tail=(110, 80, 56), bill=(70, 62, 56), leg=(170, 130, 110),
                                                   bar=(240, 232, 212), streak=(70, 48, 32), cheek=(214, 206, 188))),
    "finch": dict(parent="sparrow", col=dict(back=(150, 120, 80), head=(200, 70, 60), belly=(232, 210, 190),
                                             breast=(206, 80, 70), streak=(130, 96, 70))),
    "goldfinch": dict(parent="sparrow", col=dict(back=(238, 200, 40), head=(238, 200, 40), cap=(24, 22, 24),
                                                 belly=(246, 220, 80), wing=(30, 28, 30), prim=(20, 20, 22),
                                                 tail=(26, 24, 26), bill=(232, 170, 130), bar=(246, 242, 232),
                                                 streak=None)),
    "bluebird": dict(col=dict(back=(64, 110, 206), head=(64, 110, 206), belly=(236, 230, 222), breast=(214, 124, 70),
                              wing=(58, 100, 196), prim=(40, 70, 150), tail=(50, 86, 180), bill=(36, 34, 36))),
    "blue jay": dict(dep=(.56, .6), tail=(.95, 1.1), crest=.55, bill=(.5, .4, "thin"),
                     col=dict(back=(88, 136, 206), head=(98, 146, 214), belly=(232, 234, 238), wing=(66, 120, 206),
                              prim=(44, 86, 170), tail=(70, 120, 200), bill=(30, 30, 34), leg=(40, 40, 46),
                              bar=(246, 246, 246), necklace=(26, 26, 30), face=(236, 238, 242))),
    "cardinal": dict(crest=.6, bill=(.45, .52, "cone"), col=dict(back=(196, 36, 40), head=(214, 40, 44),
                                                                belly=(214, 52, 52), wing=(170, 32, 36),
                                                                prim=(140, 28, 32), tail=(160, 30, 34),
                                                                bill=(238, 120, 60), mask=(28, 22, 24), leg=(150, 110, 100))),
    "canary": dict(col=dict(back=(240, 206, 60), belly=(250, 228, 110), wing=(226, 190, 54), prim=(190, 160, 50),
                            tail=(210, 176, 52), bill=(232, 190, 150), leg=(220, 170, 150))),
    "swallow": dict(dep=(.5, .55), tail=(1.1, 1.3), tail_shape="fork", wing=(1.35, 1.5), proj=(.6, .8),
                    leg=(.12, .16), span=(2.5, 2.8), wingshape="point",
                    col=dict(back=(36, 56, 112), belly=(240, 228, 214), throat=(190, 82, 52), wing=(30, 44, 92),
                             prim=(24, 32, 70), tail=(30, 44, 92), bill=(26, 24, 24), leg=(40, 36, 36))),
    "wren": dict(parent="sparrow", tail=(.4, .5), tail_ang=(40, 60), streak=None),
    "kingfisher": dict(head=(.5, .56), bill=(1.1, .4, "dagger"), tail=(.35, .45), leg=(.1, .13),
                       col=dict(back=(30, 150, 190), head=(30, 120, 170), belly=(226, 120, 50), wing=(28, 110, 160),
                                prim=(20, 80, 120), tail=(30, 130, 180), bill=(30, 28, 30), leg=(220, 100, 70),
                                cheek=(226, 120, 50), throat=(240, 236, 224))),
    "hummingbird": dict(dep=(.5, .55), head=(.42, .46), bill=(1.3, .18, "thin"), tail=(.5, .6), leg=(.05, .07),
                        wing=(1.1, 1.2), span=(2.2, 2.4), wingshape="point",
                        col=dict(back=(60, 150, 90), belly=(220, 226, 216), throat=(200, 30, 70), wing=(50, 60, 64),
                                 prim=(40, 46, 50), tail=(50, 90, 70), bill=(30, 30, 30), leg=(40, 40, 40))),
    "woodpecker": dict(bill=(.8, .4, "dagger"), post=dict(perch=(70, 80), stand=(60, 70), swim=(5, 8)),
                       col=dict(back=(30, 30, 32), head=(240, 238, 232), cap=(200, 30, 36), belly=(236, 232, 222),
                                wing=(34, 34, 36), prim=(26, 26, 28), tail=(30, 30, 32), bill=(50, 50, 54),
                                bar=(242, 242, 238), leg=(90, 90, 96))),
    "magpie": dict(tail=(1.3, 1.5), bill=(.55, .42, "thin"),
                   col=dict(back=(24, 26, 32), head=(22, 24, 30), belly=(244, 244, 242), wing=(30, 40, 80),
                            prim=(24, 30, 50), tail=(30, 50, 80), bill=(26, 26, 28), leg=(30, 30, 32),
                            scap=(244, 244, 242))),
    # crows (stout bill, all black with a blue sheen)
    "crow": dict(dep=(.52, .58), head=(.36, .4), bill=(.78, .4, "crow"), tail=(.65, .75), leg=(.32, .38),
                 post=dict(perch=(30, 42), stand=(22, 30), swim=(5, 8)), eye=(.08, .09),
                 col=dict(back=(34, 34, 42), belly=(40, 40, 48), wing=(32, 32, 44), prim=(26, 26, 34),
                          tail=(30, 30, 38), bill=(28, 28, 32), leg=(32, 32, 36), sheen=(90, 100, 150))),
    # pigeon (animal-061: head .25-.3 body length, two dark wing bars, dark tail band, green-purple neck,
    # short red legs .08-.12 of standing height, body 15-30 deg up, tail .35 of total length)
    "pigeon": dict(dep=(.58, .64), head=(.28, .31), neck=(.08, .1), bill=(.42, .2, "pigeon"), tail=(.55, .62),
                   leg=(.13, .16), post=dict(perch=(20, 30), stand=(15, 28), swim=(5, 8)), eye=(.1, .11),
                   wing=(.95, 1.0), proj=(.05, .1), span=(2.3, 2.5), wingshape="point", hang=55,
                   col=dict(back=(150, 152, 166), head=(122, 124, 142), belly=(156, 154, 170), wing=(160, 162, 176),
                            prim=(86, 88, 100), tail=(132, 134, 150), tailband=(50, 50, 60), bill=(56, 52, 56),
                            cere=(232, 228, 226), leg=(214, 96, 96), bar=(48, 48, 58), neck=(96, 140, 128),
                            neck2=(140, 96, 150), iris=(230, 120, 40))),
    "dove": dict(parent="pigeon", col=dict(back=(196, 180, 164), head=(200, 186, 172), belly=(216, 202, 190),
                                           wing=(190, 172, 152), prim=(120, 108, 98), tail=(170, 156, 142),
                                           tailband=None, neck=None, neck2=None, bar=None, iris=(40, 30, 30))),
    "parrot": dict(head=(.52, .56), bill=(.55, .7, "parrot"), tail=(1.1, 1.3), tail_ang=(-8, 0),
                   post=dict(perch=(62, 72), stand=(55, 65), swim=(5, 8)), toe="zygo", leg=(.14, .18),
                   col=dict(back=(52, 166, 70), head=(70, 184, 80), belly=(84, 190, 90), wing=(48, 150, 64),
                            prim=(40, 90, 196), tail=(48, 140, 70), bill=(226, 220, 206), leg=(120, 110, 110),
                            face=(240, 240, 236))),
    "macaw": dict(parent="parrot", tail=(1.6, 1.9), col=dict(back=(206, 40, 40), head=(214, 46, 44),
                                                             belly=(210, 44, 44), wing=(236, 196, 50),
                                                             prim=(40, 90, 200), tail=(200, 50, 46),
                                                             bill=(230, 226, 214), face=(246, 244, 240))),
    "cockatoo": dict(parent="parrot", crest=.8, col=dict(back=(242, 242, 236), head=(244, 244, 240),
                                                        belly=(242, 242, 236), wing=(236, 236, 230),
                                                        prim=(230, 226, 200), tail=(236, 234, 226), bill=(44, 44, 48),
                                                        crestc=(246, 222, 80), face=None)),
    "toucan": dict(parent="parrot", bill=(1.5, .7, "toucan"), head=(.42, .46),
                   col=dict(back=(26, 24, 28), head=(26, 24, 28), belly=(24, 22, 26), throat=(246, 230, 150),
                            wing=(26, 24, 28), prim=(20, 20, 22), tail=(22, 22, 26), bill=(246, 160, 40),
                            leg=(60, 90, 150), face=None)),
    # gull (long angled wings, black primaries with white spots, yellow bill with a red spot, pink legs)
    "gull": dict(dep=(.48, .52), head=(.32, .35), neck=(.08, .1), bill=(.68, .28, "gull"), tail=(.35, .4),
                 leg=(.3, .34), toe="web", wing=(1.35, 1.45), proj=(.45, .6), span=(3.2, 3.5), wingshape="gull",
                 post=dict(perch=(15, 22), stand=(10, 18), swim=(2, 5)), eye=(.08, .09), hang=60,
                 col=dict(back=(180, 188, 200), head=(246, 246, 244), belly=(246, 246, 244), wing=(176, 184, 198),
                          prim=(30, 30, 34), tail=(246, 246, 244), bill=(240, 204, 70), billspot=(214, 50, 40),
                          leg=(232, 170, 140), mirror=(246, 246, 244), iris=(236, 226, 160))),
    # owls (animal-059: head .9-1.0 of body width, facial disc, eyes forward .2-.25 head width each, hooked beak low
    # between the eyes, tufts on horned owls, upright 75-90 deg, short tail, feathered feet; 3/4 head reads better)
    "owl": dict(fam="owl", dep=(.74, .8), head=(.9, .98), bill=(.18, .22, "hook"), tail=(.28, .34), leg=(.08, .1),
                toe="zygo", wing=(.85, .95), proj=(.05, .1), span=(2.4, 2.7), wingshape="owl", tufts=1,
                post=dict(perch=(78, 88), stand=(72, 82), swim=(5, 8)), eye=(.105, .12),
                col=dict(back=(128, 94, 64), head=(140, 104, 70), belly=(214, 192, 156), wing=(118, 86, 58),
                         prim=(96, 70, 48), tail=(110, 80, 56), disc=(206, 176, 136), rim=(70, 50, 36),
                         bill=(60, 54, 52), leg=(206, 186, 156), iris=(250, 196, 40), streak=(84, 58, 38),
                         bar=(220, 200, 164), brow=(232, 220, 196))),
    "barn owl": dict(parent="owl", tufts=0, disc="heart", eye=(.085, .095),
                     col=dict(back=(204, 160, 98), head=(208, 168, 106), belly=(246, 240, 226), wing=(198, 154, 92),
                              prim=(186, 150, 104), tail=(206, 170, 116), disc=(250, 246, 238), rim=(170, 120, 70),
                              bill=(224, 206, 186), leg=(240, 232, 216), iris=(22, 18, 20), streak=(120, 100, 90),
                              bar=(150, 140, 136), brow=None)),
    "snowy owl": dict(parent="owl", tufts=0, col=dict(back=(236, 234, 228), head=(244, 243, 238),
                                                      belly=(246, 245, 240), wing=(232, 230, 224), prim=(222, 220, 214),
                                                      tail=(236, 234, 228), disc=(250, 250, 246), rim=(200, 198, 192),
                                                      bill=(40, 36, 40), leg=(246, 245, 240), iris=(250, 206, 40),
                                                      streak=(70, 66, 66), bar=(80, 76, 74), brow=None)),
    "owlet": dict(parent="owl", head=(1.0, 1.08), tufts=0, eye=(.12, .13)),
    # eagle / hawk perched (soaring raptors keep the old iconic silhouette unless c2d_bird_soar=1)
    "eagle": dict(fam="raptor", dep=(.55, .6), head=(.34, .38), neck=(.08, .1), bill=(.6, .5, "hook"), tail=(.6, .7),
                  leg=(.24, .28), toe="raptor", wing=(1.05, 1.15), proj=(.1, .2), span=(3.0, 3.3), wingshape="finger",
                  post=dict(perch=(55, 65), stand=(45, 55), swim=(5, 8)), eye=(.08, .09), fly="soar",
                  col=dict(back=(88, 60, 40), head=(244, 242, 236), belly=(80, 54, 36), wing=(84, 58, 38),
                           prim=(46, 34, 28), tail=(244, 242, 236), bill=(240, 196, 60), leg=(240, 196, 60),
                           iris=(236, 206, 70), trousers=(84, 58, 38))),
    "hawk": dict(parent="eagle", col=dict(back=(120, 84, 56), head=(124, 90, 62), belly=(236, 224, 204),
                                          wing=(116, 80, 54), prim=(70, 50, 38), tail=(190, 96, 52), bill=(54, 52, 56),
                                          cere=(236, 200, 60), streak=(110, 76, 50), trousers=(226, 210, 186))),
    # waterfowl (animal-060: boat hull, flat back, short upturned tail point, round head on a short upright neck,
    # flat bill .45-.6 head; mallard drake green head, white collar, chestnut breast, blue speculum;
    # animal-097: walking tilted 10-25 deg, legs set far back; swan S-neck, bill down 30-60 deg)
    "duck": dict(fam="duck", dep=(.48, .54), head=(.28, .31), neck=(.16, .2), bill=(.55, .3, "spatula"),
                 tail=(.2, .26), tail_ang=(18, 28), tail_shape="point", leg=(.14, .17), toe="web", wing=(.8, .85),
                 proj=(.02, .06), span=(2.3, 2.5), wingshape="point", post=dict(perch=(12, 18), stand=(12, 22),
                                                                                 swim=(2, 5)), eye=(.08, .09),
                 hang=80, legback=.12,
                 col=dict(back=(130, 116, 100), head=(36, 104, 64), belly=(200, 196, 190), breast=(122, 72, 52),
                          wing=(150, 140, 130), prim=(110, 102, 96), tail=(60, 56, 56), bill=(232, 200, 60),
                          leg=(240, 140, 50), collar=(246, 246, 240), spec=(64, 70, 196), sheen=(60, 160, 90),
                          flank=(196, 192, 186))),
    "female duck": dict(parent="duck", col=dict(back=(140, 106, 70), head=(150, 120, 86), belly=(176, 140, 100),
                                                breast=None, wing=(150, 116, 80), prim=(100, 80, 60),
                                                tail=(130, 100, 70), bill=(200, 130, 60), collar=None, sheen=None,
                                                flank=(170, 132, 92), streak=(90, 66, 44), eyestripe=(70, 52, 40))),
    "white duck": dict(parent="duck", col=dict(back=(244, 242, 236), head=(246, 244, 240), belly=(244, 242, 236),
                                               breast=None, wing=(236, 234, 228), prim=(222, 220, 214),
                                               tail=(240, 238, 232), bill=(240, 170, 50), collar=None, spec=None,
                                               sheen=None, flank=(240, 238, 232))),
    "duckling": dict(fam="duck", dep=(.62, .7), head=(.55, .62), neck=(.05, .08), bill=(.36, .3, "spatula"),
                     tail=(.08, .1), tail_ang=(20, 30), tail_shape="point", leg=(.18, .22), toe="web",
                     wing=(.35, .4), proj=(0, 0), span=(1.4, 1.6), post=dict(perch=(15, 20), stand=(15, 22),
                                                                            swim=(4, 8)), eye=(.09, .1), hang=85,
                     col=dict(back=(246, 210, 80), head=(248, 216, 90), belly=(252, 232, 140), wing=(240, 200, 70),
                              prim=(236, 196, 70), tail=(240, 204, 76), bill=(236, 136, 40), leg=(236, 146, 50))),
    "goose": dict(fam="duck", dep=(.5, .56), head=(.26, .29), neck=(.5, .6), bill=(.6, .38, "goose"), tail=(.22, .28),
                  tail_ang=(10, 20), tail_shape="point", leg=(.24, .28), toe="web", wing=(.9, 1.0), proj=(.05, .1),
                  span=(2.6, 2.8), wingshape="point", post=dict(perch=(12, 18), stand=(10, 18), swim=(2, 5)),
                  eye=(.08, .09), hang=86, legback=.06,
                  col=dict(back=(130, 112, 92), head=(34, 30, 32), belly=(214, 206, 192), breast=(196, 186, 170),
                           wing=(122, 104, 86), prim=(70, 62, 56), tail=(40, 36, 36), bill=(36, 32, 32),
                           leg=(40, 36, 36), cheek=(246, 244, 238), neck=(34, 30, 32), vent=(244, 242, 236),
                           scallop=(176, 160, 140))),
    "white goose": dict(parent="goose", col=dict(back=(244, 242, 236), head=(246, 244, 240), belly=(244, 242, 236),
                                                 breast=None, wing=(234, 232, 226), prim=(216, 214, 208),
                                                 tail=(240, 238, 232), bill=(240, 150, 50), leg=(240, 150, 60),
                                                 cheek=None, neck=None, vent=None, scallop=None)),
    "swan": dict(fam="duck", dep=(.46, .52), head=(.2, .23), neck=(.85, .95), bill=(.7, .4, "swan"), tail=(.16, .2),
                 tail_ang=(14, 22), tail_shape="point", leg=(.2, .24), toe="web", wing=(.95, 1.05), proj=(0, .04),
                 span=(2.6, 2.8), wingshape="point", post=dict(perch=(8, 12), stand=(8, 14), swim=(0, 3)),
                 eye=(.08, .09), hang=88, legback=.06, arch=1,
                 col=dict(back=(246, 245, 240), head=(246, 245, 240), belly=(246, 245, 240), wing=(240, 239, 234),
                          prim=(232, 231, 226), tail=(244, 243, 238), bill=(236, 116, 46), knob=(28, 26, 26),
                          leg=(40, 36, 36), lore=(28, 26, 26))),
    "black swan": dict(parent="swan", col=dict(back=(40, 38, 42), head=(42, 40, 44), belly=(40, 38, 42),
                                               wing=(46, 44, 48), prim=(236, 236, 232), tail=(40, 38, 42),
                                               bill=(206, 40, 46), knob=(240, 236, 232), lore=None)),
    # waders (animal-062: legs .45-.5 of standing height, body 30-45 deg, S-neck at rest, dagger bill 1.1-1.3 skull,
    # black crown stripe and plumes; IN FLIGHT the neck is pulled back into an S, legs trail past the tail)
    "heron": dict(fam="wader", dep=(.4, .44), head=(.22, .25), neck=(1.05, 1.2), bill=(1.25, .36, "dagger"),
                  tail=(.22, .28), tail_ang=(-12, -4), tail_shape="wedge", leg=(.75, .85), tib=(.32, .38), toe="long",
                  wing=(1.0, 1.1), proj=(.0, .05), span=(3.2, 3.5), wingshape="broad", fly="heron",
                  post=dict(perch=(30, 40), stand=(30, 42), swim=(5, 8)), eye=(.08, .09), hang=70,
                  col=dict(back=(140, 150, 168), head=(236, 236, 232), belly=(214, 216, 220), wing=(132, 142, 160),
                           prim=(60, 64, 78), tail=(124, 132, 150), bill=(232, 196, 70), leg=(170, 150, 90),
                           neck=(196, 196, 204), crown=(30, 30, 36), streak=(40, 40, 48), plume=(36, 36, 40),
                           iris=(240, 214, 60), shoulder=(40, 40, 46))),
    "egret": dict(parent="heron", col=dict(back=(246, 246, 242), head=(248, 248, 244), belly=(246, 246, 242),
                                           wing=(240, 240, 236), prim=(234, 234, 230), tail=(242, 242, 238),
                                           bill=(236, 200, 50), leg=(30, 30, 34), neck=(248, 248, 244), crown=None,
                                           streak=None, plume=None, shoulder=None, iris=(236, 214, 70))),
    "stork": dict(parent="heron", neck=(.55, .65), bill=(1.3, .5, "dagger"), fly="stork",
                  col=dict(back=(244, 244, 240), head=(246, 246, 242), belly=(244, 244, 240), wing=(244, 244, 240),
                           prim=(30, 30, 34), tail=(244, 244, 240), bill=(216, 60, 44), leg=(216, 80, 60),
                           neck=(246, 246, 242), crown=None, streak=None, plume=None, shoulder=None,
                           iris=(40, 30, 30))),
    "flamingo": dict(parent="heron", dep=(.5, .56), neck=(1.4, 1.55), bill=(.9, .55, "flamingo"), leg=(1.15, 1.25),
                     tib=(.6, .7), fly="stork",
                     col=dict(back=(244, 140, 160), head=(246, 150, 170), belly=(246, 160, 176), wing=(240, 120, 146),
                              prim=(30, 26, 30), tail=(236, 130, 150), bill=(30, 26, 28), billbase=(240, 220, 220),
                              leg=(236, 120, 140), neck=(246, 150, 170), crown=None, streak=None, plume=None,
                              shoulder=None, iris=(240, 210, 80))),
    # chickens (animal-093: comb, wattles, upright tail fan)
    "chicken": dict(fam="fowl", dep=(.66, .72), head=(.3, .33), neck=(.2, .26), bill=(.38, .42, "fowl"),
                    tail=(.38, .46), tail_ang=(48, 62), tail_shape="fan", leg=(.32, .38), toe="ground", wing=(.6, .7),
                    proj=(0, 0), span=(1.8, 2.0), post=dict(perch=(20, 28), stand=(14, 24), swim=(5, 8)),
                    eye=(.09, .1), hang=78, comb=1,
                    col=dict(back=(176, 96, 46), head=(184, 104, 52), belly=(160, 86, 42), wing=(150, 80, 40),
                             prim=(110, 64, 36), tail=(140, 76, 38), bill=(236, 196, 90), leg=(236, 196, 80),
                             comb=(214, 40, 40), hackle=(210, 140, 70))),
    "white chicken": dict(parent="chicken", col=dict(back=(246, 244, 236), head=(246, 244, 238),
                                                     belly=(244, 242, 234), wing=(238, 236, 228), prim=(226, 224, 216),
                                                     tail=(240, 238, 230), hackle=None)),
    "rooster": dict(parent="chicken", tail=(.8, .95), tail_shape="sickle", comb=2, dep=(.62, .68),
                    col=dict(back=(150, 50, 30), head=(200, 120, 50), belly=(40, 36, 34), wing=(130, 50, 34),
                             prim=(90, 56, 36), tail=(26, 40, 36), hackle=(226, 150, 60), sheen=(40, 110, 90))),
    "chick": dict(fam="fowl", dep=(.78, .86), head=(.62, .7), neck=(0, .02), bill=(.28, .36, "cone"), tail=(.06, .08),
                  tail_ang=(10, 20), tail_shape="point", leg=(.2, .24), toe="ground", wing=(.3, .36), proj=(0, 0),
                  span=(1.2, 1.4), post=dict(perch=(20, 30), stand=(16, 26), swim=(5, 8)), eye=(.1, .11), hang=80,
                  col=dict(back=(250, 218, 96), head=(252, 224, 110), belly=(252, 234, 150), wing=(244, 206, 80),
                           prim=(240, 200, 76), tail=(246, 210, 86), bill=(236, 150, 50), leg=(236, 160, 60))),
    "penguin": dict(fam="penguin", dep=(.42, .46), head=(.3, .34), neck=(.04, .06), bill=(.6, .26, "dagger"),
                    tail=(.1, .14), tail_ang=(-10, 0), leg=(.04, .05), toe="web", wing=(.6, .7), proj=(0, 0),
                    post=dict(perch=(82, 88), stand=(82, 88), swim=(4, 8)), eye=(.07, .08),
                    col=dict(back=(30, 32, 40), head=(28, 30, 38), belly=(244, 244, 240), wing=(30, 32, 40),
                             prim=(30, 32, 40), tail=(30, 32, 40), bill=(36, 34, 38), leg=(60, 56, 60),
                             throat=(246, 200, 80))),
}
# words -> rows (the longest phrase wins; whole words; a plural s / es allowed)
SYN = {"bird": "songbird", "songbird": "songbird", "robin": "robin", "sparrow": "sparrow", "finch": "finch",
       "house finch": "finch", "goldfinch": "goldfinch", "wren": "wren", "bluebird": "bluebird", "blue jay": "blue jay",
       "jay": "blue jay", "bluejay": "blue jay", "cardinal": "cardinal", "canary": "canary", "swallow": "swallow",
       "swift": "swallow", "martin": "swallow", "kingfisher": "kingfisher", "hummingbird": "hummingbird",
       "woodpecker": "woodpecker", "magpie": "magpie", "crow": "crow", "raven": "crow", "blackbird": "crow",
       "rook": "crow", "jackdaw": "crow", "starling": "crow", "pigeon": "pigeon", "dove": "dove",
       "turtle dove": "dove", "parrot": "parrot", "parakeet": "parrot", "budgie": "parrot", "macaw": "macaw",
       "cockatoo": "cockatoo", "toucan": "toucan", "gull": "gull", "seagull": "gull", "sea gull": "gull",
       "tern": "gull", "owl": "owl", "great horned owl": "owl", "horned owl": "owl", "hoot owl": "owl",
       "scops owl": "owl", "eagle owl": "owl", "barn owl": "barn owl", "snowy owl": "snowy owl", "owlet": "owlet",
       "eagle": "eagle", "bald eagle": "eagle", "golden eagle": "hawk", "hawk": "hawk", "falcon": "hawk",
       "kestrel": "hawk", "buzzard": "hawk", "red tailed hawk": "hawk", "duck": "duck", "mallard": "duck",
       "drake": "duck", "ducky": "duck", "duck bird": "duck", "hen duck": "female duck", "female duck": "female duck",
       "white duck": "white duck", "pekin duck": "white duck", "duckling": "duckling", "baby duck": "duckling",
       "goose": "goose", "geese": "goose", "canada goose": "goose", "gander": "goose", "gosling": "duckling",
       "white goose": "white goose", "domestic goose": "white goose", "swan": "swan", "mute swan": "swan",
       "cygnet": "duckling", "black swan": "black swan", "heron": "heron", "grey heron": "heron",
       "gray heron": "heron", "great blue heron": "heron", "egret": "egret", "great egret": "egret", "stork": "stork",
       "crane bird": "heron", "flamingo": "flamingo", "pink flamingo": "flamingo", "chicken": "chicken",
       "hen": "chicken", "poultry": "chicken", "rooster": "rooster", "cockerel": "rooster", "cock": "rooster",
       "chick": "chick", "baby chick": "chick", "penguin": "penguin", "emperor penguin": "penguin",
       "king penguin": "penguin"}
WRAP = ("stork", "flamingo", "penguin")      # registered concepts the rig never wrapped (quad's _wrap2d loop)
CONCEPT_ROW = {"bird": "songbird", "owl": "owl", "eagle": "eagle", "duck": "duck", "goose": "goose", "swan": "swan",
               "chicken": "chicken", "stork": "heron", "flamingo": "flamingo", "penguin": "penguin"}
WATERFOWL = ("duck", "female duck", "white duck", "duckling", "goose", "white goose", "swan", "black swan")
WADERS = ("heron", "egret", "stork", "flamingo")
GROUND = WATERFOWL + ("pigeon", "dove", "gull", "chicken", "white chicken", "rooster", "chick", "penguin", "crow")
PART = dict(body=203, head=204, leg=205, feather=213, primary=214, secondary=215, covert=216, beak=217, face=218,
            tail=213, wing=216, neck=203, comb=219, eye=220)


def lookup(concept, word):
    w = " %s " % " ".join((word or "").lower().replace("-", " ").split())
    for k in sorted(SYN, key=len, reverse=True):
        if (" %s " % k) in w or (" %ss " % k) in w or (" %ses " % k) in w:
            return SYN[k]
    return CONCEPT_ROW.get(concept)


def get(name):
    kw = dict(ROWS.get(name, {}))
    par = kw.pop("parent", None)
    out = dict(R0) if not par else get(par)
    col = dict(out.get("col", {}))
    for k, v in (kw.pop("col", {}) or {}).items():
        if v is None:
            col.pop(k, None)
        else:
            col[k] = v
    out.update(kw)
    out["col"] = col
    out["name"] = name
    return out


def pick(row, rng):
    """the seed picks every range of the canon row once (canon = ranges, never one typed picture)"""
    P = {}
    for k, v in row.items():
        if isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            P[k] = rng.uniform(v[0], v[1])
        else:
            P[k] = v
    return P


# ---------------------------------------------------------------------------------------------------- geometry
def V(x, y):
    return np.array([x, y], float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def perp(u):
    return V(-u[1], u[0])


def rot(v, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def dirv(deg):
    return V(math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def crv(pts, closed=True, n=8):
    """Catmull-Rom through the decided contour points"""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return P
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([P[:1], P, P[-1:]])
    out = []
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                         + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1:])
    return np.vstack(out)


def ell(c, rx, ry, ang=0.0, n=36):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    E = np.stack([rx * np.cos(t), ry * np.sin(t)], 1)
    if ang:
        a = math.radians(ang)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        E = E @ R.T
    return E + np.asarray(c, float)


def egg(C, u, L, dep, full=.14, n=44):
    """the body egg: fuller at the breast end (+u), tapering to the vent (animal-064 posture line first)"""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    p = .5 * L * np.cos(t)
    q = .5 * L * dep * np.sin(t) * (1 + full * np.cos(t))
    return np.asarray(C, float) + p[:, None] * u + q[:, None] * perp(u)


def hull(P):
    """convex hull (monotone chain): head + body hull = Laws' carved straight angles at nape and throat (no snowman)"""
    P = sorted(map(tuple, np.round(np.asarray(P, float), 6)))
    if len(P) < 3:
        return np.asarray(P)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def ribbon(spine, widths, n=6):
    """closed outline round a spine (root -> tip) with a width per spine point (smoothed)"""
    S = crv(spine, closed=False, n=n)
    w = np.interp(np.linspace(0, 1, len(S)), np.linspace(0, 1, len(widths)), widths)
    d = np.gradient(S, axis=0)
    N = np.stack([-d[:, 1], d[:, 0]], 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    return np.vstack([S + N * (w / 2)[:, None], (S - N * (w / 2)[:, None])[::-1]])


def outline_at(P, C, deg):
    """the outline point of P seen from C in world direction deg"""
    d = np.asarray(P) - np.asarray(C)
    a = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    i = int(np.argmin(np.abs((a - deg + 180) % 360 - 180)))
    return np.asarray(P)[i]


# ----------------------------------------------------------------------------------------------------- the bird
class Bird:
    """the decided drawing: masses (name -> list of (outline, colour key, part, z)), strokes, features, landmarks,
    all in unit coords (y up, facing +x)"""

    def __init__(self, name, row, pose, P):
        self.name, self.row, self.pose, self.P = name, row, pose, P
        self.masses = []       # dict(name, pts, col, part, z, fd (deg), shade (bool), clip (mass name or None))
        self.strokes = []      # dict(pts, w, col, z, part)
        self.dots = []         # dict(c, r, col, z, kind)
        self.lm = {}
        self.water = None      # y of the water line (swim / wade)
        self.ground = 0.0

    def mass(self, name, pts, col, part="body", z=0.0, fd=180.0, shade=True, clip=None, line=True):
        self.masses.append(dict(name=name, pts=np.asarray(pts, float), col=col, part=part, z=z, fd=fd, shade=shade,
                                clip=clip, line=line))

    def stroke(self, pts, w, col, z=0.0, part="leg", fd=-90.0, cap=True):
        self.strokes.append(dict(pts=np.asarray(pts, float), w=w, col=col, z=z, part=part, fd=fd))

    def dot(self, c, r, col, z=9.0, kind="dot", ry=None, ang=0.0, part="eye"):
        self.dots.append(dict(c=np.asarray(c, float), r=r, ry=ry if ry is not None else r, col=col, z=z, kind=kind,
                              ang=ang, part=part))


def _bill_shape(shape, bl, bd, open_=0.0):
    """the bill in its own frame (x along the eye-bill line from the gape, y up), as (upper, lower) outlines.
    animal-095: bill length and shape (cone, dagger, hook, spatula) is the first ID mark after the silhouette"""
    h = bd / 2
    if shape == "cone":
        up = [(0, h), (bl * .5, h * .55), (bl, 0), (0, 0)]
        lo = [(0, 0), (bl * .96, -.02 * bd), (bl * .5, -h * .45), (0, -h * .9)]
    elif shape == "thin":
        up = [(0, h * .8), (bl * .5, h * .45), (bl, 0), (0, 0)]
        lo = [(0, 0), (bl * .97, -.02 * bd), (bl * .5, -h * .4), (0, -h * .75)]
    elif shape in ("dagger",):
        up = [(0, h), (bl * .45, h * .55), (bl, 0), (0, 0)]
        lo = [(0, 0), (bl, -.01), (bl * .45, -h * .5), (0, -h * .85)]
    elif shape == "crow":
        up = [(0, h), (bl * .45, h * .8), (bl * .85, h * .3), (bl, -h * .15), (0, 0)]
        lo = [(0, 0), (bl * .9, -h * .1), (bl * .5, -h * .5), (0, -h * .85)]
    elif shape == "pigeon":
        up = [(0, h), (bl * .35, h * .9), (bl * .55, h * .45), (bl, -h * .1), (0, 0)]
        lo = [(0, 0), (bl * .95, -h * .15), (bl * .5, -h * .45), (0, -h * .7)]
    elif shape == "hook":
        up = [(0, h), (bl * .5, h * .9), (bl * .9, h * .35), (bl, -h * .5), (bl * .82, -h * .9), (bl * .7, -h * .1),
              (0, -h * .1)]
        lo = [(0, -h * .1), (bl * .66, -h * .2), (bl * .45, -h * .6), (0, -h * .8)]
    elif shape == "parrot":
        up = [(0, h), (bl * .55, h * 1.0), (bl * .95, h * .4), (bl, -h * .5), (bl * .82, -h * 1.15), (bl * .7, -h * .5),
              (bl * .35, -h * .1), (0, -h * .1)]
        lo = [(0, -h * .1), (bl * .45, -h * .2), (bl * .5, -h * .7), (bl * .25, -h * 1.0), (0, -h * .85)]
    elif shape == "toucan":
        up = [(0, h), (bl * .5, h * 1.05), (bl * .9, h * .55), (bl, h * .05), (bl * .6, -h * .05), (0, -h * .05)]
        lo = [(0, -h * .05), (bl * .6, -h * .1), (bl * .98, h * .02), (bl * .75, -h * .45), (bl * .3, -h * .75),
              (0, -h * .9)]
    elif shape in ("spatula", "goose", "swan"):
        # a flat broad bill with a slight dip in the culmen, a rounded tip and a dark nail (duck: .45-.6 head)
        up = [(0, h * .9), (bl * .25, h * .55), (bl * .7, h * .42), (bl * .98, h * .2), (bl, -h * .05), (0, -h * .05)]
        lo = [(0, -h * .05), (bl * .97, -h * .1), (bl * .75, -h * .4), (bl * .3, -h * .5), (0, -h * .7)]
        if shape == "swan":
            up = [(0, h * 1.1), (bl * .3, h * .75), (bl * .7, h * .45), (bl * .98, h * .2), (bl, -h * .1),
                  (0, -h * .1)]
    elif shape == "gull":
        up = [(0, h), (bl * .6, h * .55), (bl * .88, h * .45), (bl, h * .05), (bl * .96, -h * .25), (0, -h * .05)]
        lo = [(0, -h * .05), (bl * .92, -h * .3), (bl * .72, -h * .75), (bl * .4, -h * .5), (0, -h * .75)]
    elif shape == "fowl":
        up = [(0, h), (bl * .5, h * .7), (bl * .95, h * .05), (bl, -h * .3), (0, -h * .05)]
        lo = [(0, -h * .05), (bl * .85, -h * .25), (bl * .4, -h * .55), (0, -h * .8)]
    elif shape == "flamingo":
        up = [(0, h), (bl * .45, h * .85), (bl * .6, h * .2), (bl * .85, -h * .9), (bl, -h * 1.6), (bl * .9, -h * 1.7),
              (bl * .55, -h * .3), (0, -h * .05)]
        lo = [(0, -h * .05), (bl * .5, -h * .45), (bl * .82, -h * 1.55), (bl * .6, -h * 1.0), (bl * .4, -h * .8),
              (0, -h * .8)]
    else:
        return _bill_shape("cone", bl, bd)
    up, lo = np.array(up, float), np.array(lo, float)
    if open_:
        lo = lo @ np.array([[math.cos(math.radians(-open_)), -math.sin(math.radians(-open_))],
                            [math.sin(math.radians(-open_)), math.cos(math.radians(-open_))]]).T
    return up, lo


def _frame(o, ang):
    """local (x, y) in a frame at o rotated by ang deg -> world"""
    R = np.array([[math.cos(math.radians(ang)), -math.sin(math.radians(ang))],
                  [math.sin(math.radians(ang)), math.cos(math.radians(ang))]])
    o = np.asarray(o, float)
    return lambda pts: np.asarray(pts, float) @ R.T + o


# ------------------------------------------------------------------------------------------------ head features
def add_head(B, H, hr, gaze, zbase=5.0, open_=0.0, closed=False, lod=3):
    """head circle at H (radius hr), eye-bill line at `gaze` deg (animal-021: set the eye-bill line first, the eye
    on top of it just behind the gape), bill by family, eye, crest / comb / cap / markings by species"""
    P, col = B.P, B.row["col"]
    name = B.name
    u = dirv(gaze)
    n = perp(u)
    head = ell(H, hr * 1.04, hr, gaze)
    hc = col.get("head", col["back"])
    B.mass("head", head, hc, "head", zbase, fd=gaze + 180)
    # bill (from the gape, slightly below the eye line), its length and depth by the canon row
    bl_, bd_, shape = P["bill"]
    bl, bd = bl_ * hr * 2, bd_ * hr * 2
    gape = H + u * hr * .86 - n * hr * (.14 if shape not in ("hook", "parrot") else .3)
    if shape in ("hook",):
        gape = H + u * hr * .78 - n * hr * .28
    up, lo = _bill_shape(shape, bl, bd, open_)
    F = _frame(gape, gaze)
    bc = col.get("bill", (60, 50, 46))
    B.mass("bill_lo", F(lo), _mix(bc, (0, 0, 0), .12), "beak", zbase + .3, fd=gaze, shade=False)
    B.mass("bill", F(up), bc, "beak", zbase + .4, fd=gaze, shade=True)
    tip = F([(bl, 0)])[0]
    B.lm.update(gape=gape, bill_tip=tip, head_c=H, head_r=hr, gaze=gaze)
    if lod >= 2 and shape not in ("hook", "parrot", "flamingo"):
        B.stroke(F([(0, -.02 * bd), (bl * .6, -.03 * bd)]), max(.012 * hr * 2, .002), _mix(bc, (0, 0, 0), .55), zbase + .5,
                 part="beak")
    if shape == "spatula" and lod >= 2:
        B.mass("nail", F(ell((bl * .93, .02 * bd), bl * .07, bd * .22)), _mix(bc, (0, 0, 0), .5), "beak", zbase + .45,
               shade=False, line=False)
    if shape == "swan":
        knob = col.get("knob")
        if knob:
            B.mass("knob", F(ell((bl * .07, bd * .5), bl * .1, bd * .3)), knob, "beak", zbase + .45, shade=False,
                   line=False)
        if col.get("lore"):
            B.mass("lore", F([(0, bd * .45), (0, -bd * .25), (-hr * .5, hr * .12), (-hr * .45, hr * .3)]), col["lore"],
                   "face", zbase + .35, shade=False, line=False)
    if shape == "gull" and col.get("billspot") and lod >= 2:
        B.mass("billspot", F(ell((bl * .72, -bd * .35), bl * .08, bd * .2)), col["billspot"], "beak", zbase + .45,
               shade=False, line=False)
    if shape == "flamingo" and col.get("billbase"):
        B.mass("billbase", F([(0, bd * .5), (bl * .45, bd * .42), (bl * .5, -bd * .4), (0, -bd * .4)]), col["billbase"],
               "beak", zbase + .45, shade=False, line=False)
    if shape == "pigeon" and col.get("cere") and lod >= 2:
        B.mass("cere", F(ell((bl * .2, bd * .45), bl * .2, bd * .28)), col["cere"], "beak", zbase + .45, shade=False,
               line=False)
    # eye: on top of the eye-bill line, just behind the gape (songbird); further back and higher on waterfowl
    back = {"duck": .42, "wader": .3, "owl": .3, "fowl": .32, "raptor": .32}.get(B.row["fam"], .36)
    E = gape - u * hr * (back + .28) + n * hr * (.24 if B.row["fam"] != "duck" else .3)
    er = P["eye"] * hr * 2
    B.lm["eye"] = E
    # face markings before the eye
    if col.get("cap"):
        B.mass("cap", F(ell((-hr * .9, hr * .5), hr * .75, hr * .5)), col["cap"], "head", zbase + .1, shade=False,
               clip="head", line=False)
    if col.get("crown"):          # heron: black crown stripe from above the eye to the nape, then plumes
        B.mass("crown", F([(-hr * .1, hr * .55), (-hr * .6, hr * 1.1), (-hr * 1.6, hr * .7), (-hr * 1.4, hr * .3),
                           (-hr * .2, hr * .3)]), col["crown"], "head", zbase + .1, shade=False, clip="head",
               line=False)
        if col.get("plume") and lod >= 2:
            B.stroke(F([(-hr * .8, hr * .5), (-hr * 1.9, hr * .25), (-hr * 2.9, -hr * .1)]), hr * .09, col["plume"],
                     zbase - .1, part="feather")
    if col.get("mask"):
        B.mass("mask", F([(hr * .95, hr * .25), (-hr * .05, hr * .25), (-hr * .3, -hr * .1), (hr * .2, -hr * .75),
                          (hr * .9, -hr * .45)]), col["mask"], "face", zbase + .1, shade=False, clip="head", line=False)
    if col.get("face"):
        B.mass("face", F(ell((hr * .25, hr * .02), hr * .55, hr * .42)), col["face"], "face", zbase + .1, shade=False,
               clip="head", line=False)
    if col.get("cheek"):
        if B.row["fam"] == "duck":   # canada goose chinstrap: white from the cheek round the throat
            B.mass("cheek", F([(-hr * .2, hr * .1), (hr * .3, -hr * .05), (hr * .2, -hr * .95), (-hr * .6, -hr * .9),
                               (-hr * .55, -hr * .2)]), col["cheek"], "face", zbase + .1, shade=False, clip="head",
                   line=False)
        else:
            B.mass("cheek", F(ell((-hr * .3, -hr * .25), hr * .45, hr * .32)), col["cheek"], "face", zbase + .1,
                   shade=False, clip="head", line=False)
    if col.get("eyestripe") and lod >= 2:
        B.stroke(F([(hr * .55, hr * .2), (-hr * .9, hr * .1)]), hr * .14, col["eyestripe"], zbase + .15, part="face")
    if col.get("throat") and B.row["fam"] != "penguin":
        B.mass("throatH", F(ell((hr * .2, -hr * .75), hr * .6, hr * .45)), col["throat"], "face", zbase + .1,
               shade=False, clip="head", line=False)
    if col.get("sheen") and B.row["fam"] == "duck" and lod >= 2:
        B.mass("sheenH", F(ell((-hr * .1, hr * .35), hr * .55, hr * .3, 10)), _mix(hc, col["sheen"], .55), "head",
               zbase + .1, shade=False, clip="head", line=False)
    if P.get("crest"):
        c = P["crest"] * hr * 2
        cc = col.get("crestc", hc)
        B.mass("crest", F([(-hr * .1, hr * .8), (-hr * .5, hr * .8 + c * .9), (-hr * .95, hr * .6 + c * .55),
                           (-hr * .9, hr * .3)]), cc, "head", zbase - .05, fd=gaze + 120)
    if P.get("comb"):
        cm = col.get("comb", (210, 40, 40))
        k = 1.0 if P["comb"] == 1 else 1.5
        pts = [(hr * .55, hr * .55)]
        for i in range(5):
            a = -hr * .2 * k + (-i * hr * .28)
            pts += [(a + hr * .55 + hr * .1, hr * (.95 + .35 * k)), (a + hr * .44, hr * .78)]
        pts += [(-hr * .75, hr * .55)]
        B.mass("comb", F(pts), cm, "comb", zbase - .05, fd=90, shade=True)
        # wattles under the bill
        B.mass("wattle", F(ell((-hr * .05, -hr * (.42 + .15 * k)), hr * .17, hr * (.26 + .12 * k))), cm, "comb",
               zbase + .2, fd=-90)
    # the eye: dark, one catch-light upper front (animal-095); eye ring as a species mark
    if col.get("eyering") and lod >= 3:
        B.dot(E, er * 1.45, col["eyering"], zbase + .6, kind="ring")
    if closed:
        B.stroke([E - u * er * 1.1, E + n * er * .25, E + u * er * 1.1], max(er * .5, .004), (30, 24, 24),
                 zbase + .7, part="eye")
    else:
        B.dot(E, er, col.get("iris", (22, 18, 18)), zbase + .7, kind="eye")
    return head


# ----------------------------------------------------------------------------------------------- perched / ground
def build_ground(B, rng, lod):
    """perch / stand / walk / peck / sleep / swim / wade: the side view built from the posture line (animal-064)"""
    P, col, pose, fam = B.P, B.row["col"], B.pose, B.row["fam"]
    posts = B.row["post"]
    key = "swim" if pose == "swim" else "perch" if pose in ("perch", "sleep") else "stand"
    a = rng.uniform(*posts[key])
    if pose == "walk":
        a = a * .8 + 4
    if pose == "peck":
        a = rng.uniform(-14, -4) if fam != "fowl" else rng.uniform(-6, 4)
    if pose == "wade" and fam == "wader":
        a = rng.uniform(28, 38)
    if pose == "sleep":
        a = a * .7
    fluff = pose == "sleep"
    dep = P["dep"] * (1.18 if fluff else 1.0)        # animal-070: fluffed body height/length .55-.65
    u = dirv(a)
    n = perp(u)
    L = 1.0
    # body egg at the origin first, then lifted so the leg exit stands on the ground
    body0 = egg(V(0, 0), u, L, dep, full=.16 if fam != "duck" else .05)
    leg = P["leg"] * (.55 if pose in ("perch", "sleep", "peck") and fam not in ("wader",) else 1.0)
    if fluff and fam not in ("wader",):
        leg *= .3     # animal-070: fluffed, the belly feathers hide the legs
    tib = P.get("tib", 0) or 0
    if pose == "swim":
        leg, tib = 0.0, 0.0
    # leg exit: below the centre of mass, a little behind it (legs set far back on waterfowl, animal-097)
    lx = -P.get("legback", .02) * L
    bot = body0[np.abs(body0[:, 0] - lx) < .09]
    bottom = bot[:, 1].min() if len(bot) else body0[:, 1].min()
    if pose == "swim":
        # animal-0xx swimming: the water line at .3-.4 of body height
        ys = body0[:, 1]
        C = V(0, -(ys.min() + (ys.max() - ys.min()) * .35))
        B.water = 0.0
    else:
        C = V(0, leg + tib - bottom * .97)
    body = body0 + C
    B.lm.update(posture_deg=a, body_c=C, body_len=L)
    # --- tail (from inside the body, animal-066): the wedge / fan / point leaves the rump
    rump = C - u * L * .42 + n * L * dep * .08
    ta = a + 180 - P["tail_ang"] if fam != "fowl" else 180 - P["tail_ang"] * (1 if pose != "peck" else .5)
    if pose == "swim":
        ta = 180 - max(P["tail_ang"], 12)
    if fam == "duck":
        ta = 180 - P["tail_ang"] if pose != "peck" else a + 180 - P["tail_ang"]
    td = dirv(ta)
    tl = P["tail"] * L
    tw = dep * L * .42
    shape = B.row.get("tail_shape", "wedge")
    tn = perp(td)
    if shape == "fork":
        tail = [rump + tn * tw * .5, rump + td * tl * 1.05 + tn * tw * .45, rump + td * tl * .62,
                rump + td * tl * 1.05 - tn * tw * .2, rump - tn * tw * .5]
    elif shape == "point":
        tail = [rump + tn * tw * .6, rump + td * tl * .8 + tn * tw * .2, rump + td * tl, rump + td * tl * .7 - tn * tw * .25,
                rump - tn * tw * .6]
    elif shape == "fan":
        # hen: a short upright fan that grows out of the back line (no paddle on a stalk)
        rump = rump + u * .12 + n * dep * .1
        tail = [rump + tn * tw * .9, rump + td * tl * .7 + tn * tw * .55, rump + td * tl * 1.02 + tn * tw * .05,
                rump + td * tl * .75 - tn * tw * .3, rump - tn * tw * 1.0]
    elif shape == "sickle":
        tail = [rump + tn * tw * .4, rump + td * tl * .7 + tn * tw * 1.2, rump + td * tl * 1.1 + tn * tw * .4,
                rump + td * tl * 1.0 - tn * tw * .6, rump + td * tl * .55 - tn * tw * .7, rump - tn * tw * .6]
    else:
        tail = [rump + tn * tw * .5, rump + td * tl * .98 + tn * tw * .38, rump + td * tl * 1.02 - tn * tw * .05,
                rump + td * tl * .98 - tn * tw * .4, rump - tn * tw * .5]
    tcol = col.get("tail", col["back"])
    B.mass("tail", crv(tail, n=5), tcol, "tail", 1.0, fd=ta)
    B.lm["tail_tip"] = rump + td * tl
    if col.get("tailband") and lod >= 2:
        B.mass("tailband", [rump + td * tl * .78 + tn * tw * .6, rump + td * tl * 1.1 + tn * tw * .6,
                            rump + td * tl * 1.1 - tn * tw * .6, rump + td * tl * .78 - tn * tw * .6], col["tailband"],
               "tail", 1.05, clip="tail", shade=False, line=False)
    if shape == "sickle" and lod >= 2:
        for i in range(3):
            s0 = rump + tn * tw * (.2 - .25 * i)
            B.stroke(crv([s0, s0 + td * tl * .5 + tn * tw * (1.3 - .3 * i), s0 + td * tl * (1.05 - .1 * i)
                          - tn * tw * (.2 + .3 * i)], closed=False, n=6), tw * .22, _mix(tcol, col.get("sheen", tcol), .4),
                     1.1, part="feather", fd=ta)
    # --- body (undertail angle carved by the hull of the rear body and the tail base, animal-065)
    bcol = col["back"]
    # --- head + neck: the clock trick (animal-021): the head sits on top and forward of the breast
    hr = P["head"] * L * .5
    neck = P["neck"] * L
    gaze = rng.uniform(-8, 4)
    if pose == "peck":
        gaze = rng.uniform(-80, -60)
    if pose == "crow":
        gaze = 35
    open_ = 28 if pose == "crow" else 0.0
    sleep = pose == "sleep"
    front = C + u * L * .5
    if pose == "peck":
        # the head goes down to the ground ahead of the feet, bill touching the ground
        bl_ = P["bill"][0] * hr * 2
        Hh = V(front[0] + hr * .15 + neck * .45, hr * .45 + bl_ * .85)
        nb = C + u * L * .3 + n * dep * L * .25
        spine = [nb, (nb + Hh) * .5 + V(.05 * neck, .04), Hh]
        if neck > .02:
            B.mass("neck", ribbon(spine, [dep * L * .55, hr * 1.5]), col.get("neck", bcol), "neck", 4.0, fd=-90)
    elif neck <= .12 or fam in ("fowl", "raptor") and neck < .3:
        phi = B.row.get("hang", 60) + rng.uniform(-6, 6)
        if fam in ("owl",):
            phi = 90
        top = outline_at(body, C, phi)
        Hh = top + dirv(phi) * hr * (.15 + neck * 4.0) + V(0, neck * .55)
        if sleep:
            Hh = top + dirv(phi) * hr * -.25
        if neck > .02:
            # a short neck: the hull of the shoulder arc of the body and the head (straight carved nape and throat
            # lines, animal-065); the hackles / neck patch colour it
            d = body - C
            ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
            arc = body[np.abs((ang - phi + 180) % 360 - 180) < 38]
            npts = hull(np.vstack([arc, ell(Hh, hr * .92, hr * .9)]))
            B.mass("neck", npts, col.get("hackle", col.get("neck", bcol)) if fam == "fowl" else col.get("neck", bcol),
                   "neck", 4.0, fd=-90)
    else:
        # a long neck is an S (goose, swan, heron): up from the breast, forward under the head (animal-062, 097)
        nb = outline_at(body, C, a + 38) - u * .04
        if fam == "wader":
            if pose in ("perch", "stand", "sleep") or sleep:
                # at rest the heron's neck folds into an S kink, the head sunk on the shoulders
                Hh = nb + V(.06, neck * .32 + hr * .4)
                m1 = nb + V(.18, neck * .08)
                m2 = nb + V(-.02, neck * .22)
                spine = [nb, m1, m2, Hh]
            else:
                # wading / hunting: the neck stretched up and forward in an open S, ready to strike
                Hh = nb + V(neck * .38, neck * .72)
                m1 = nb + V(neck * .16, neck * .22)
                m2 = nb + V(neck * .1, neck * .5)
                spine = [nb, m1, m2, Hh]
            if B.name == "flamingo":
                Hh = nb + V(neck * .22, neck * .78)
                spine = [nb, nb + V(neck * .25, neck * .2), nb + V(-neck * .05, neck * .5), Hh]
            gaze = rng.uniform(-14, -4) if B.name != "flamingo" else -30
        elif B.name in ("swan", "black swan"):
            # swan: a smooth S, the bill pointing down 30-60 deg (animal-097)
            Hh = nb + V(neck * .2, neck * .86)
            spine = [nb, nb + V(neck * .16, neck * .2), nb + V(neck * .14, neck * .42), nb + V(.0, neck * .62),
                     nb + V(.04, neck * .78), Hh]
            gaze = rng.uniform(-50, -34)
        else:
            Hh = nb + V(neck * .2, neck * .9)
            spine = [nb, nb + V(neck * .14, neck * .35), nb + V(neck * .06, neck * .7), Hh]
            gaze = rng.uniform(-10, 2)
        w0 = dep * L * (.46 if fam == "wader" else .5)
        ws = [w0, hr * 1.25, hr * 1.1, hr * 1.25] if len(spine) == 4 else [w0, w0 * .62, hr * 1.2, hr * 1.1,
                                                                             hr * 1.15, hr * 1.3]
        B.mass("neck", ribbon(spine, ws, n=10), col.get("neck", bcol), "neck", 4.0, fd=-90)
        if fam == "wader" and col.get("streak") and lod >= 2:
            # heron: a dark streak line down the front of the neck
            fr = crv(spine, closed=False, n=6)
            d = np.gradient(fr, axis=0)
            Nn = np.stack([d[:, 1], -d[:, 0]], 1)
            Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
            seg = fr[len(fr) // 4: -2] + Nn[len(fr) // 4: -2] * hr * .35
            B.stroke(seg, hr * .16, col["streak"], 4.2, part="neck", fd=-90)
    # the silhouette: hull of the body egg and the head (carved angles), the rear hull with the tail base
    headpts = ell(Hh, hr * 1.04, hr)
    if neck <= .12 or pose == "peck":
        sil = hull(np.vstack([body, headpts]))
    else:
        sil = body
    rear = hull(np.vstack([body[np.dot(body - C, u) < -.1], np.array(tail[:1] + tail[-1:])]))
    B.mass("body", sil, bcol, "body", 2.0, fd=a + 180)
    B.mass("rear", rear, bcol, "body", 1.9, fd=a + 180)
    B.lm.update(body=body, rump=rump)
    # underparts: belly / breast colours on the lower half of the body (Seton's tracts: throat, breast, belly)
    lowc = col.get("belly")
    if lowc:
        under = [C + u * .62 - n * .02 * dep, C + u * .2 - n * dep * .12, C - u * .25 - n * dep * .06,
                 C - u * .6 + n * dep * .05, C - u * .6 - n * dep * 1.2, C + u * .62 - n * dep * 1.2]
        if fam == "duck":
            under = [C + u * .7 + V(0, -dep * .1), C + V(.1, -dep * .12), C + V(-.62, -dep * .05), C + V(-.62, -dep),
                     C + V(.7, -dep)]
        B.mass("belly", under, lowc, "body", 2.1, clip="body", shade=False, line=False)
    if col.get("breast"):
        br = [C + u * .62 + n * dep * .5, C + u * .05 + n * dep * .2, C - u * .05 - n * dep * .2,
              C + u * .1 - n * dep * .9, C + u * .7 - n * dep * .9]
        if fam == "duck":
            br = [C + V(.75, dep * .4), C + V(.18, dep * .3), C + V(.1, -dep * .6), C + V(.75, -dep * .6)]
        B.mass("breast", br, col["breast"], "body", 2.15, clip="body", shade=False, line=False)
    if col.get("flank") and pose != "swim":
        pass
    if col.get("vent"):
        B.mass("vent", [rump + V(.05, .1), rump + V(.3, -.2), rump + V(-.1, -.3), rump + V(-.2, 0)], col["vent"], "body",
               2.12, clip="rear", shade=False, line=False)
    if col.get("throat") and fam == "passerine":
        B.mass("throat", ell(C + u * .48 + n * dep * .12, .14, .12), col["throat"], "body", 2.16, clip="body",
               shade=False, line=False)
    if col.get("necklace") and lod >= 2:
        B.stroke(crv([Hh + V(-hr * .7, -hr * .2), Hh + V(hr * .1, -hr * 1.05), Hh + V(hr * .8, -hr * .55)],
                     closed=False), hr * .14, col["necklace"], 2.3, part="body")
    if col.get("streak") and lod >= 3 and fam in ("passerine", "raptor"):
        for i in range(11):
            p = C + u * rng.uniform(-.25, .45) - n * dep * rng.uniform(.05, .38)
            B.stroke([p, p - u * .07 - n * .01], .022, col["streak"], 2.2, part="body", fd=a + 180)
    if fam == "duck" and col.get("collar") and lod >= 2 and neck > .1:
        nb_ = outline_at(body, C, a + 38) if neck > .12 else Hh
        cpt = (nb_ + Hh) * .5 + V(0, -.02)
        B.mass("collar", [cpt + V(-hr * 2, hr * .1), cpt + V(hr * 2, -hr * .02), cpt + V(hr * 2, -hr * .26),
                          cpt + V(-hr * 2, -hr * .14)], col["collar"], "neck", 4.3, clip="neck", shade=False,
               line=False)
    if col.get("neck") and B.name in ("pigeon",) and lod >= 2:
        B.mass("neckshine", ell(Hh + V(-hr * .2, -hr * 1.35), hr * .95, hr * .8), col["neck"], "neck", 4.5,
               clip="body", shade=False, line=False)
        if col.get("neck2"):
            B.mass("neckshine2", ell(Hh + V(hr * .1, -hr * 1.6), hr * .7, hr * .5), col["neck2"], "neck", 4.55,
                   clip="body", shade=False, line=False)
    if col.get("scallop") and lod >= 3:
        for i in range(4):
            y = C + V(-.15 - .1 * i, dep * (.12 - .08 * i))
            B.stroke(crv([y + V(-.12, 0), y + V(0, -.04), y + V(.12, 0)], closed=False), .015, col["scallop"], 2.25,
                     part="body")
    # --- legs (animal-069: the visible 'knee' is the ankle; the leg exit by the clock trick, below the body centre)
    exit_ = V(lx + C[0] * 0, C[1] + bottom * .97)
    legc = col.get("leg", (120, 100, 80))
    lw = max(.035 * (P["dep"] / .6), .022) * (1.6 if fam == "raptor" else 1.0)
    if fam == "wader":
        lw = .03
    if fam == "duck":
        lw = .05
    if fam == "fowl":
        lw = .06 if B.name != "chick" else .05
    feet = []
    if pose != "swim":
        sp = .1 if pose != "walk" else .22
        stances = [(-1, -sp * .5), (1, sp * .5)]
        if pose == "wade" and fam == "wader" and rng.random() < .35 or pose == "one_leg":
            stances = [(1, 0.0)]
        for far, dx in stances:
            fz = .5 if far < 0 else 3.0
            fx = exit_[0] + dx + (.04 if pose == "perch" else 0)
            lc = legc if far > 0 else _mix(legc, (0, 0, 0), .25)
            top = exit_ + V(dx * .3, .06)
            if fam == "wader" or tib:
                knee = V(fx - .02 + dx * .2, tib + leg * .02)
                if pose == "walk" and far < 0:
                    knee = V(fx + .12, tib + leg * .25)
                    B.stroke([top, V(top[0] + .02, tib + leg * .6), knee, V(fx - .1, 0.0)], lw, lc, fz, part="leg")
                    feet.append((V(fx - .1, 0.0), far, lc, True))
                    continue
                B.stroke([top, V(top[0] + .01, leg + tib * .55), V(fx, leg), V(fx, 0.0)], lw, lc, fz, part="leg")
            elif pose == "perch":
                # perched: a short slanting tarsus from the heel under the belly feathers forward to the toes
                B.stroke([top + V(-.04, 0), V(fx - .02, leg * .4), V(fx, 0.0)], lw, lc, fz, part="leg")
            else:
                heel = V(fx - .04, leg * .55)
                B.stroke([top, heel, V(fx, 0.0)], lw, lc, fz, part="leg")
            feet.append((V(fx, 0.0), far, lc, False))
            if fam == "raptor" and col.get("trousers"):
                B.mass("trouser%d" % far, ell(top + V(0, -.06), .12, .14), col["trousers"], "body", fz + .1, fd=-90)
            if fam == "owl":
                B.mass("fleg%d" % far, ell(V(fx, .05), .09, .08), col.get("leg", col["belly"]), "leg", 2.5 + fz * .1,
                       fd=-90)
    B.lm["feet"] = [f[0] for f in feet]
    toe = B.row.get("toe", "perch")
    for F_, far, lc, lifted in feet:
        zt = 2.6 if pose == "perch" and far > 0 else (.55 if far < 0 else 3.05)
        tl_ = {"web": .2, "long": .3, "ground": .2, "raptor": .14, "zygo": .1}.get(toe, .13)
        tw_ = lw * .7
        if toe == "web" and pose != "perch":
            B.mass("web%d" % far, [F_ + V(-.02, .01), F_ + V(tl_ * .9, .03), F_ + V(tl_, -.005), F_ + V(tl_ * .55, -.01),
                                   F_ + V(-.04, -.005)], lc, "leg", zt, fd=0, shade=False)
            continue
        if pose == "perch":
            # toes wrap the branch: 3 forward over the top and down its front, 1 back (animal-069)
            for dx in ((.0, .04) if lod >= 2 else (.02,)):
                B.stroke([F_ + V(-.02, .01), F_ + V(tl_ * .6 + dx, .0), F_ + V(tl_ * .75 + dx, -tl_ * .5)], tw_, lc, zt,
                         part="leg")
            B.stroke([F_ + V(0, .01), F_ + V(-tl_ * .55, -.01), F_ + V(-tl_ * .6, -tl_ * .4)], tw_, lc, zt, part="leg")
        else:
            for ang in ((-4, 8) if lod >= 2 else (2,)):
                d = dirv(ang)
                B.stroke([F_ + V(-.01, .01), F_ + d * tl_], tw_, lc, zt, part="leg")
            B.stroke([F_ + V(.01, .01), F_ + V(-tl_ * .5, .0)], tw_, lc, zt, part="leg")
    # --- folded wing: feather GROUPS (animal-067: wrist at the shoulder, leading edge, secondaries edge, tertials,
    # primary projection past the tertials toward the tail)
    if fam != "penguin":
        wl = P["wing"] * L
        wrist = C + u * L * .26 + n * dep * L * .3
        if fam == "duck":
            wrist = C + u * .22 + n * dep * .22
        proj = P["proj"] * L
        back_edge = C + n * dep * L * .46 - u * .05
        tipw = C - u * (L * .44 + proj) + n * dep * L * (.05 if fam != "duck" else .3)
        if fam == "duck":
            tipw = C - u * (L * .38 + proj) + n * dep * .28
        sec = C - u * L * .18 - n * dep * L * .12
        low = C + u * L * .08 - n * dep * L * .1
        wing = [wrist, back_edge, (back_edge + tipw) * .5 + n * .02, tipw, (tipw + sec) * .5 - n * .01, sec, low]
        if fam == "duck":
            wing = [wrist, C + n * dep * .44 - u * .05, tipw + u * .2 + n * .04, tipw, C - u * .3 + n * dep * .06,
                    C + u * .05 + n * dep * .04]
        wcol = col.get("wing", _mix(bcol, (0, 0, 0), .1))
        wpts = crv(wing, n=6)
        B.mass("wing", wpts, wcol, "covert", 3.0, fd=a + 180)
        B.lm.update(wrist=wrist, wing_tip=tipw)
        pc = col.get("prim", _mix(wcol, (0, 0, 0), .3))
        # primaries: the rear third, darker
        pr = [C - u * L * .12 + n * dep * .44, tipw + u * .02, C - u * L * .22 - n * dep * .1,
              C - u * L * .1 - n * dep * .02]
        B.mass("prim", crv(pr + [pr[0] + V(0, 0)], n=4), pc, "primary", 3.1, clip="wing", shade=False, line=False)
        if col.get("spec") and lod >= 2:
            B.mass("spec", [C - u * .08 - n * dep * .02, C - u * .38 + n * dep * .14, C - u * .4 + n * dep * .02,
                            C - u * .1 - n * dep * .14], col["spec"], "secondary", 3.2, clip="wing", shade=False,
                   line=False)
        if col.get("scap") and lod >= 2:
            B.mass("scap", ell(C + u * .1 + n * dep * .15, .28, .1, a), col["scap"], "covert", 3.15, clip="wing",
                   shade=False, line=False)
        if col.get("mirror") and lod >= 3:
            B.dot(tipw + u * .08 + n * .01, .025, col["mirror"], 3.3, kind="flat", part="primary")
        if col.get("bar") and lod >= 2 and fam not in ("owl",):
            # wing bars: rows of covert tips (pigeon: two dark bars; sparrow / jay: pale)
            for i, t in enumerate((.42, .58)[:2 if B.name in ("pigeon", "sparrow", "goldfinch", "blue jay", "woodpecker")
                                                else 1]):
                p0 = wrist * (1 - t) + sec * t
                q0 = back_edge * (1 - t) + tipw * t * .6 + C * .0
                mid = (p0 * .55 + q0 * .45)
                B.stroke([mid + n * dep * .12 + u * .05, mid - n * dep * .08 - u * .01], .03, col["bar"], 3.25,
                         part="covert", fd=a + 180)
        if lod >= 3:
            # covert scallops and tertial / primary edges: feather GROUPS, not single feathers (animal-067, 068)
            edge = _mix(wcol, (255, 250, 240), .16)
            for i in range(3):
                t = .25 + .14 * i
                p = wrist * (1 - t) + sec * t
                B.stroke(crv([p + n * dep * .2, p + n * dep * .02 - u * .05, p - n * dep * .12 - u * .02],
                             closed=False, n=4), .012, edge, 3.35, part="covert")
            for i in range(3):
                q = tipw + u * (.18 + .1 * i) + n * dep * (.03 + .02 * i)
                B.stroke([q, q - u * .2 - n * .015 * i], .01, _mix(pc, (255, 250, 240), .14), 3.36, part="primary")
    else:
        flip = [C + u * .3 + n * dep * .2, C - u * .25 + n * dep * .25, C - u * .4 - n * dep * .2,
                C + u * .1 - n * dep * .05]
        B.mass("wing", crv(flip, n=5), col["wing"], "covert", 3.0, fd=a + 180)
        B.mass("bellyP", [C + u * .7 - n * dep * .05, C - u * .6 - n * dep * .05, C - u * .6 - n, C + u * .7 - n],
               col["belly"], "body", 2.1, clip="body", shade=False, line=False)
        if col.get("throat"):
            B.mass("throatP", ell(C + u * .42 - n * dep * .2, .1, .08, a), col["throat"], "body", 2.2, clip="body",
                   shade=False, line=False)
    # --- head on top
    add_head(B, Hh, hr, gaze, zbase=5.0, open_=open_, closed=sleep, lod=lod)
    return B


# ----------------------------------------------------------------------------------------------------- the owl
def build_owl(B, rng, lod, f=1):
    """animal-059: big round head .9-1.0 of body width, facial disc, forward eyes .2-.25 head width, hooked beak
    low between them, tufts on horned owls, upright 75-90 deg, short tail just below the perch, feathered feet.
    The head is THREE-QUARTER with the eye line tilted (animal-059: reads less like an emoji; Koson copy r20)."""
    P, col = B.P, B.row["col"]
    a = rng.uniform(*B.row["post"]["perch"])
    sleep = B.pose == "sleep"
    u = dirv(a)
    n = perp(u)
    dep = P["dep"]
    L = 1.0
    C = V(0, L * .48)
    body = egg(C, u, L, dep, full=-.08)        # an owl's egg is fuller below (the belly), pear-shaped
    hw = P["head"] * dep * L                   # head width = .9-1.0 of the body width
    hr = hw * .5
    H = C + u * L * .5 + V(0, hr * .25)
    tilt = rng.uniform(8, 22) * rng.choice((-1, 1))      # head tilt: eye line not level
    turn = rng.uniform(.45, .62)                          # how far the face turns toward the viewer (3/4)
    B.lm.update(posture_deg=a, body_c=C, body_len=L, head_c=H, head_r=hr, tilt=tilt)
    # tail (short, just below the perch)
    tb = C - u * L * .4
    tail = [tb + V(-.08, .05), tb + V(-.14, -.28), tb + V(-.02, -.32), tb + V(.08, -.02)]
    B.mass("tail", crv(tail, n=4), col["tail"], "tail", 1.0, fd=-100)
    # body + head hull (no neck: the head sits in the shoulders)
    headpts = ell(H, hr * 1.06, hr * .94, tilt * .3)
    sil = hull(np.vstack([body, headpts]))
    B.mass("body", sil, col["back"], "body", 2.0, fd=-90)
    # breast: the pale front half of the body (the bird turns toward +x), with streaks / bars
    br = [C + V(dep * .5 * .95, .45), C + V(-dep * .12, .38), C + V(-dep * .2, -.1), C + V(-dep * .05, -.6),
          C + V(dep * .7, -.6)]
    B.mass("belly", br, col["belly"], "body", 2.1, clip="body", shade=False, line=False)
    if lod >= 2 and col.get("streak"):
        rows = 5 if lod >= 3 else 3
        for i in range(rows):
            y = C[1] + .32 - i * (.62 / rows)
            for j in range(3 if lod >= 3 else 2):
                x = C[0] - dep * .05 + j * dep * .2 + (i % 2) * dep * .08
                if B.name == "owl":       # horned owl: fine bars across the breast
                    B.stroke([V(x - .05, y), V(x + .05, y - .01)], .02, col["streak"], 2.2, part="body", fd=0)
                else:                     # barn / snowy: sparse spots
                    B.dot(V(x, y), .016, col["streak"], 2.2, kind="flat", part="body")
    # folded wing: the near wing covers the back half of the body (the side away from the turn)
    wing = [C + V(-dep * .06, .42), C + V(-dep * .52, .2), C + V(-dep * .55, -.28), C + V(-dep * .25, -.6),
            C + V(-.02, -.5), C + V(dep * .02, .05)]
    B.mass("wing", crv(wing, n=6), col["wing"], "covert", 3.0, fd=-100)
    if lod >= 2:
        for i in range(4 if lod >= 3 else 2):
            y = C[1] + .25 - i * .19
            B.stroke(crv([V(C[0] - dep * .48, y), V(C[0] - dep * .25, y - .04), V(C[0] - dep * .02, y + .01)],
                         closed=False, n=4), .022, col.get("bar", _mix(col["wing"], (255, 255, 255), .3)), 3.2,
                     part="covert")
    # feathered feet on the perch, toes over the front, dark talons
    for dx, zf in ((-.07, 1.8), (.09, 3.0)):
        F_ = V(C[0] + dx, 0.0)
        B.mass("foot%d" % int(zf), ell(F_ + V(0, .04), .075, .06), col.get("leg", col["belly"]), "leg", zf, fd=-90)
        if lod >= 2:
            for k in ((-.03, .03) if lod >= 3 else (0,)):
                B.stroke([F_ + V(k + .03, .0), F_ + V(k + .06, -.035), F_ + V(k + .045, -.06)], .018, (36, 30, 28), zf + .1,
                         part="leg")
    B.lm["feet"] = [V(C[0] - .07, 0), V(C[0] + .09, 0)]
    # head + three-quarter face
    hc = col.get("head", col["back"])
    B.mass("head", headpts, hc, "head", 5.0, fd=90)
    ex = H + V(hr * turn * .55, -hr * .05)
    dc = ex
    drx, dry = hr * (.62 + .2 * (1 - turn)), hr * .66
    Fh = _frame(dc, tilt)
    disc = col.get("disc", col["belly"])
    if B.row.get("disc") == "heart":
        dpts = Fh([(0, dry * .55), (drx * .7, dry * .95), (drx * 1.02, dry * .3), (drx * .7, -dry * .7), (0, -dry * 1.1),
                   (-drx * .7, -dry * .7), (-drx * .95, dry * .3), (-drx * .6, dry * .95)])
        dpts = crv(dpts, n=5)
    else:
        dpts = ell(dc, drx, dry, tilt)
    B.mass("disc", dpts, disc, "face", 5.2, fd=90, shade=False)
    if lod >= 2:
        B.stroke(np.vstack([dpts, dpts[:1]]), hr * (.07 if lod >= 3 else .05), col.get("rim", _mix(hc, (0, 0, 0), .4)),
                 5.25, part="face")
    # eyes: near eye bigger and further from the disc rim; far eye foreshortened toward the far rim
    er = P["eye"] * hw * 2 * .5
    e_near = Fh([(drx * .38, dry * .12)])[0]
    e_far = Fh([(-drx * .42, dry * .1)])[0]
    if col.get("brow") and lod >= 3:
        for e_, s_ in ((e_near, 1), (e_far, .8)):
            B.stroke(Fh([(0, -dry * .05)]).tolist() + [e_ + rot(V(er * .1, er * 1.25), tilt)], er * .4 * s_, col["brow"],
                     5.3, part="face")
    for e_, s_ in ((e_far, .8), (e_near, 1.0)):
        if sleep:
            B.stroke([e_ - rot(V(er * s_, 0), tilt), e_ + rot(V(0, -er * .25), tilt), e_ + rot(V(er * s_, 0), tilt)],
                     er * .35, (40, 30, 26), 5.6, part="eye")
            continue
        B.dot(e_, er * s_ * 1.32, _mix(col.get("rim", (60, 40, 30)), (0, 0, 0), .4), 5.4, kind="flat", ry=er * 1.32,
              ang=tilt, part="eye")
        B.dot(e_, er * s_, col.get("iris", (240, 200, 40)), 5.5, kind="eye", ry=er, ang=tilt)
    bill = Fh([(-drx * .02, -dry * .05), (drx * .14, -dry * .12), (drx * .06, -dry * .52), (-drx * .02, -dry * .6),
               (-drx * .1, -dry * .12)])
    B.mass("bill", bill, col["bill"], "beak", 5.6, fd=-90, shade=False)
    B.lm.update(eye=e_near, eye_far=e_far, bill_tip=bill[3], gape=bill[0])
    if B.row.get("tufts"):
        for sx, s_ in ((.55, 1.0), (-.35, .8)):
            base = H + rot(V(hr * sx, hr * .72), tilt)
            tp = base + rot(V(hr * .12 * np.sign(sx), hr * .62 * s_), tilt)
            B.mass("tuft", [base + rot(V(-hr * .2, 0), tilt), tp, base + rot(V(hr * .22, -hr * .05), tilt)], hc, "head",
                   4.95, fd=90)
    return B


# ----------------------------------------------------------------------------------------------------- flight
FLAP = ("up", "down", "mid", "glide", "up2")


def build_fly(B, rng, lod, k=0, land=False):
    """flight: body, head and tail built as the side view in the body plane, the wings as arms in 3D (shoulder, wrist,
    hand; primaries from the hand; animal-071 flight silhouettes by family; animal-096 owl broad rounded wings
    2.3-2.8x body length), all seen through one camera: a beating wing (up / down stroke) from the side, the wing
    raised or lowered in the picture plane; a glide from below and to the side so the span shows. The flap phase
    comes from the instance number (a flock is never in one phase, animal-080)."""
    P, col, fam = B.P, B.row["col"], B.row["fam"]
    L = 1.0
    dep = P["dep"] * .9
    style = B.row.get("fly", "flap")
    phase = FLAP[k % len(FLAP)] if style not in ("soar",) else "glide"
    if fam in ("owl", "raptor") or B.name in ("gull",):
        phase = ("glide", "up", "down")[k % 3]      # broad / long wings read best spread (animal-096, 071)
    if land:
        phase = "land"
    if style == "heron" or fam == "wader":
        phase = ("glide", "up", "down")[k % 3]
    tilt = rng.uniform(-4, 6) if not land else rng.uniform(26, 36)
    below = phase in ("glide", "mid") or style == "soar"
    if below:
        yaw, pitch = math.radians(rng.uniform(18, 34)), math.radians(rng.uniform(50, 62))
    else:
        yaw, pitch = math.radians(rng.uniform(12, 22)), math.radians(rng.uniform(4, 10))
    cy_, sy_, cp_, sp_ = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

    def pj(p3):
        x, y, z = p3
        x1, z1 = x * cy_ + z * sy_, -x * sy_ + z * cy_
        return V(x1, y * cp_ + z1 * sp_), -y * sp_ + z1 * cp_

    wview = np.array([pj((1, 0, 0))[1], pj((0, 1, 0))[1], pj((0, 0, 1))[1]])   # toward the camera
    u = dirv(tilt)
    n = perp(u)
    C = V(0, 0)
    body = egg(C, u, L, dep, full=.12)
    # tail (fanned when soaring or landing)
    rump = C - u * L * .42
    ta = tilt + 180 - (0 if not land else -35)
    td = dirv(ta)
    tl = P["tail"] * L * (1.0 if fam not in ("duck",) else 1.2)
    fanw = dep * .5 * (1.7 if land or style == "soar" or below else 1.0)
    tn = perp(td)
    if B.row.get("tail_shape") == "fork":
        tail = [rump + tn * fanw * .5, rump + td * tl * 1.05 + tn * fanw * .6, rump + td * tl * .6,
                rump + td * tl * 1.05 - tn * fanw * .3, rump - tn * fanw * .5]
    else:
        tail = [rump + tn * fanw * .45, rump + td * tl + tn * fanw * .55, rump + td * tl * 1.06,
                rump + td * tl - tn * fanw * .45, rump - tn * fanw * .45]
    B.mass("tail", crv(tail, n=4), col.get("tail", col["back"]), "tail", 1.0, fd=ta)
    B.lm["tail_tip"] = rump + td * tl
    # head + neck by family (animal-071 / 062: heron neck tucked in an S and legs trailing; stork / crane / swan /
    # goose / duck neck straight out)
    hr = P["head"] * L * .5
    neck = P["neck"] * L
    if style == "heron":
        Hh = C + u * (L * .5 + hr * .3) + n * dep * .4
        spine = [C + u * .35 + n * dep * .1, C + u * .64 - n * dep * .38, Hh]
        B.mass("neck", ribbon(spine, [dep * .55, hr * 1.7, hr * 1.4]), col.get("neck", col["back"]), "neck", 4.0)
        gaze = tilt - 4
    elif neck > .12:
        Hh = C + u * (L * .5 + neck * .85 + hr * .3)
        spine = [C + u * L * .35, C + u * (L * .5 + neck * .4), Hh]
        B.mass("neck", ribbon(spine, [dep * .55, hr * 1.3, hr * 1.2]), col.get("neck", col["back"]), "neck", 4.0)
        gaze = tilt + rng.uniform(-6, 2)
    else:
        Hh = C + u * (L * .5 + hr * (.45 if fam != "owl" else .1)) + n * dep * (.12 if fam != "owl" else .18)
        gaze = tilt + rng.uniform(-6, 0)
    sil = hull(np.vstack([body, ell(Hh, hr, hr)])) if neck <= .12 and style != "heron" else body
    B.mass("body", sil, col["back"], "body", 2.0, fd=tilt + 180)
    if col.get("belly"):
        B.mass("belly", [C + u * .7 - n * dep * .05, C - u * .6 - n * dep * .05, C - u * .6 - n, C + u * .7 - n],
               col["belly"], "body", 2.1, clip="body", shade=False, line=False)
    if col.get("breast"):
        B.mass("breast", [C + u * .7 + n * dep * .5, C + u * .2 + n * dep * .5, C + u * .2 - n, C + u * .7 - n],
               col["breast"], "body", 2.15, clip="body", shade=False, line=False)
    if fam == "wader":
        lc = col.get("leg", (150, 130, 90))
        a0 = rump - n * dep * .1
        ll = (P["leg"] + P.get("tib", 0)) * .95
        B.stroke([a0, a0 - u * ll - n * .02], .035, lc, 1.2, part="leg")
        B.stroke([a0 - n * .03, a0 - u * ll * .95 - n * .06], .03, _mix(lc, (0, 0, 0), .2), .9, part="leg")
    elif land:
        lc = col.get("leg", (150, 130, 90))
        for dx in (-.04, .04):
            a0 = C - n * dep * .35 + u * dx
            ft = a0 + V(.18, -.3)
            B.stroke([a0, ft], .04, lc, 3.2, part="leg")
            for ang in (-50, -20, 10):
                B.stroke([ft, ft + dirv(ang) * .1], .025, lc, 3.25, part="leg")
    if fam == "owl":
        _owl_head_fly(B, Hh, hr, lod)
    else:
        add_head(B, Hh, hr, gaze, zbase=5.0, lod=lod)
    # everything so far lies in the body plane: through the camera (from below the body shows its width, so its
    # depth is kept at ~.8 instead of shrinking with the pitch)
    kb = (.85 / max(cp_, .3)) if below else 1.0

    def T2(q):
        q = np.asarray(q, float)
        if q.ndim == 1:
            return pj((q[0], q[1] * kb, 0))[0]
        return np.array([pj((a_, b_ * kb, 0))[0] for a_, b_ in q])
    for m in B.masses:
        m["pts"] = T2(m["pts"])
    for st in B.strokes:
        st["pts"] = T2(st["pts"])
    for d in B.dots:
        d["c"] = T2(d["c"])
    for k_, v in list(B.lm.items()):
        if isinstance(v, np.ndarray) and v.shape == (2,):
            B.lm[k_] = T2(v)
    # wings: arm + hand in 3D (animal-067 / 071), the trailing edge from the chord profile of the family
    span = P["span"] * L * .5
    shape = B.row.get("wingshape", "round")
    chord = {"point": .5, "gull": .42, "finger": .6, "owl": .52, "broad": .56, "round": .52}.get(shape, .52) * L
    el1, el2, fold, sweep = {"up": (66, 52, .0, -6), "up2": (44, 58, .45, -16), "down": (-42, -54, .0, 8),
                             "mid": (14, 4, .0, 2), "glide": (6, 0, .0, 0), "land": (66, 50, .08, 8)}[phase]
    if style == "soar":
        el1, el2 = 8, 3
    if style == "heron" or fam == "wader":
        el1, el2, fold, sweep = {"up": (34, 18, .1, 4), "down": (-24, -40, .05, 8), "glide": (-4, -12, 0, 4)}[phase]
    if shape == "gull" and phase in ("glide", "mid"):
        el1, el2, fold, sweep = 20, -16, .05, -12     # the gull's M: arm up, the hand angled down at the wrist
    sh0 = C + u * L * .12 + n * dep * .22
    under = col.get("under", _mix(col.get("belly", col["back"]), col.get("wing", col["back"]), .35))
    if B.name in ("gull",):
        under = (236, 238, 240)
    back3 = np.array([-1.0, 0, 0])
    order = []
    for side in (1, -1):
        sh = np.array([sh0[0], sh0[1] * kb, side * dep * .22])
        e1, e2 = math.radians(el1), math.radians(el2)
        arm = span * .46 * (1 - .35 * fold)
        hand = span * .58 * (1 - .55 * fold)
        sw = math.radians(sweep)
        d1 = np.array([math.sin(sw) * .3 + .08, math.sin(e1), side * math.cos(e1)])
        d1 /= np.linalg.norm(d1)
        wr = sh + d1 * arm
        d2 = np.array([-.32 - .9 * fold, math.sin(e2), side * math.cos(e2) * (1 - .5 * fold)])
        d2 /= np.linalg.norm(d2)
        tip = wr + d2 * hand
        fwd = np.array([chord * .1, 0, 0])      # the leading edge bows forward at the wrist (the patagium)
        lead = [sh, sh + d1 * arm * .5 + fwd * .6, wr + fwd, wr + d2 * hand * .4 + fwd * .5, wr + d2 * hand * .75, tip]
        if shape in ("point", "gull"):
            cs = [.95, .92, .8, .55, .3, 0.0]
        elif shape in ("owl", "round", "broad"):
            cs = [.95, .92, .85, .72, .55, .25]
        else:      # finger
            cs = [.95, .95, .92, .85, .75, .5]
        cs = [c_ * chord * (1 - .3 * fold) for c_ in cs]
        trail = [lead[i] + back3 * cs[i] for i in range(len(lead))]
        if shape == "finger":
            # fingered primaries: slots at the hand's tip (5-7 on eagles, animal-071; owls rounded, 3-4 shallow)
            nf, deep = (5, .26) if shape == "finger" else (4, .1)
            fing = []
            for j in range(nf):
                t = j / (nf - 1)
                base_ = tip * (1 - t * .5) + (wr + d2 * hand * .5) * (t * .5)
                q = base_ + back3 * (cs[-1] * t * .9)
                fing.append(q + d2 * hand * deep * (1 - .4 * t))
                fing.append(q + back3 * chord * .06 - d2 * hand * .02)
            trail = trail[:3] + fing[::-1]
            outline = lead + fing + trail[:3][::-1]
        else:
            tr = trail[::-1]
            if lod >= 2:
                # the trailing edge is a row of feather tips (primaries, then secondaries): a scalloped edge, the
                # notches deeper on the hand where the primaries part (animal-067 / 071 groups, not a paddle)
                sc_ = []
                for i in range(len(tr) - 1):
                    a_, b_ = tr[i], tr[i + 1]
                    for t_ in (.33, .66):
                        q = a_ * (1 - t_) + b_ * t_
                        li = lead[len(lead) - 1 - i] * (1 - t_) + lead[max(0, len(lead) - 2 - i)] * t_
                        sc_.append(q + (li - q) * (.12 if i < 2 else .06) * (1 if t_ < .5 else 0))
                    sc_.append(b_)
                tr = [tr[0]] + sc_
            outline = lead + tr
        P2 = np.array([pj(p)[0] for p in outline])
        zc = float(np.mean([pj(p)[1] for p in outline]))
        top = -side * np.cross(d1 + d2, back3)
        see_top = float(np.dot(top, wview)) > 0
        wc = col.get("wing", col["back"])
        wcol = wc if see_top or fam == "owl" else under
        order.append((zc, side, P2, wcol, see_top, sh, wr, tip, d2, hand, lead, trail, cs))
    order.sort(key=lambda o: o[0])
    for rank, (zc, side, P2, wcol, see_top, sh, wr, tip, d2, hand, lead, trail, cs) in enumerate(order):
        nearw = rank == 1
        z = 6.5 if (nearw and zc > -.05) else 0.3
        nm = "wingN" if nearw else "wingF"
        wc_ = wcol if nearw else _mix(wcol, (0, 0, 0), .12)
        B.mass(nm, P2 if shape in ("finger",) else crv(P2, n=3), wc_, "covert", z, fd=tilt + 180)
        pc = col.get("prim", _mix(col.get("wing", col["back"]), (0, 0, 0), .3))
        if see_top or B.name in ("gull", "stork", "flamingo", "heron") or fam in ("wader",):
            hp = [pj(p)[0] for p in (wr, wr + d2 * hand * .4, wr + d2 * hand * .75, tip)] + \
                 [pj(p)[0] for p in (wr + d2 * hand * .75 + back3 * cs[4], wr + d2 * hand * .4 + back3 * cs[3],
                                     wr + back3 * cs[2])]
            if shape in ("finger",):
                hp = [pj(p)[0] for p in (wr, tip)] + [pj(p)[0] for p in trail[3:]] + [pj(wr + back3 * cs[2])[0]]
            B.mass(nm + "_p", hp, pc if nearw else _mix(pc, (0, 0, 0), .12), "primary", z + .05, clip=nm,
                   shade=False, line=False)
        if lod >= 2 and fam not in ("owl",) and see_top:
            cov = [pj(p)[0] for p in (sh, wr, wr + back3 * cs[2] * .4, sh + back3 * cs[0] * .45)]
            B.mass(nm + "_c", cov, _mix(wc_, (255, 250, 240), .1), "covert", z + .04, clip=nm, shade=False,
                   line=False)
        if fam == "owl" and lod >= 2:
            for i in range(4):
                t = .2 + .2 * i
                a_ = pj(sh * (1 - t) + tip * t)[0]
                b_ = pj(sh * (1 - t) + tip * t + back3 * chord * .55)[0]
                B.stroke([a_, b_], .03, col.get("streak", (90, 60, 40)), z + .06, part="covert")
        if col.get("spec") and lod >= 2 and see_top:
            B.mass(nm + "_s", [pj(p)[0] for p in (sh + back3 * cs[0] * .6, wr + back3 * cs[2] * .6,
                                                   wr + back3 * cs[2] * .95, sh + back3 * cs[0] * .95)],
                   col["spec"], "secondary", z + .06, clip=nm, shade=False, line=False)
        if nearw:
            B.lm.update(wing_tip=pj(tip)[0], wrist=pj(wr)[0])
        else:
            B.lm.update(wing_tip_far=pj(tip)[0], wrist_far=pj(wr)[0])
    B.lm.update(posture_deg=tilt, body_c=T2(C), body_len=L, phase=phase, view="below" if below else "side")
    return B


def _owl_head_fly(B, H, hr, lod):
    col = B.row["col"]
    B.mass("head", ell(H, hr * 1.05, hr), col.get("head", col["back"]), "head", 5.0, fd=90)
    dc = H + V(hr * .35, -hr * .05)
    B.mass("disc", ell(dc, hr * .62, hr * .7), col.get("disc", col["belly"]), "face", 5.2, shade=False)
    er = B.P["eye"] * hr * 2 * .9
    for dx, s_ in ((-.3, .8), (.3, 1.0)):
        e = dc + V(dx * hr, hr * .08)
        B.dot(e, er * s_, col.get("iris", (240, 200, 40)), 5.5, kind="eye")
    B.mass("bill", [dc + V(-hr * .06, -hr * .05), dc + V(hr * .08, -hr * .05), dc + V(0, -hr * .4)], col["bill"], "beak",
           5.6, shade=False)
    B.lm.update(eye=dc + V(.3 * hr, hr * .08), head_c=H, head_r=hr)


# --------------------------------------------------------------------------------------------- the value plan
def _mix(a, b, t):
    return tuple(float(a[i]) * (1 - t) + float(b[i]) * t for i in range(3))


class Plan:
    """value plan before drawing (WAVE20 step 4): the light direction from the scene, a lit and a shadow value per
    local colour through the scene's light (so night / sunset grade the bird like everything else)"""

    def __init__(self, ctx, style):
        L = getattr(ctx, "L", None)
        self.L = L
        d = getattr(L, "d", (-.5, -.6, .6)) if L is not None else (-.5, -.6, .6)
        ld = V(d[0], d[1])
        if np.linalg.norm(ld) < .15:
            ld = V(-.5, -.6)
        self.ld = unit(ld)          # screen direction toward the light (y down)
        z = abs(d[2]) if len(d) > 2 else .6
        self.nl = unit(np.array([d[0] * .55, d[1] * .55, .8 + z * .2]))
        self.ns = unit(np.array([-d[0] * .8, -d[1] * .8, .35]))
        self.style = style
        self.cache = {}

    def ratios(self, c):
        k = tuple(int(v) for v in c)
        if k in self.cache:
            return self.cache[k]
        if self.L is None:
            r = (np.ones(3), np.full(3, .62))
        else:
            b = np.maximum(np.array(c, float), 1.0)
            lit = np.array(self.L.shade(tuple(b), *self.nl), float) / b
            sh = np.array(self.L.shade(tuple(b), *self.ns), float) / b
            # designed values: keep the shadow a clear step (.55-.72 of the lit value), never black
            lit = np.clip(lit, .55, 1.35)
            sh = np.clip(np.minimum(sh, lit * .74), lit * .5, None)
            r = (lit, sh)
        self.cache[k] = r
        return r


# -------------------------------------------------------------------------------------------------- the raster
class Plate:
    """the bird's own local raster (bbox + margin): colour, coverage, owner mass, part, feather direction"""

    def __init__(self, x0, y0, w, h, aa):
        self.x0, self.y0, self.w, self.h, self.aa = x0, y0, w, h, aa
        self.ss = 4 if aa else 1
        self.col = np.zeros((h, w, 3), np.float32)
        self.a = np.zeros((h, w), np.float32)
        self.own = np.full((h, w), -1, np.int32)
        self.part = np.zeros((h, w), np.int32)
        self.fd = np.zeros((h, w, 2), np.float32)

    def cover(self, pts):
        s = self.ss
        if len(pts) < 3:
            return np.zeros((self.h, self.w), np.float32)
        im = Image.new("L", (self.w * s, self.h * s), 0)
        Q = (np.asarray(pts, float) - [self.x0, self.y0]) * s - .5 * (s > 1) - (.5 if s == 1 else 0)
        ImageDraw.Draw(im).polygon([tuple(map(float, q)) for q in Q], fill=255)
        A = np.asarray(im, np.float32) / 255.0
        if s > 1:
            A = A.reshape(self.h, s, self.w, s).mean((1, 3))
        return A

    def cover_line(self, pts, w):
        s = self.ss
        im = Image.new("L", (self.w * s, self.h * s), 0)
        Q = (np.asarray(pts, float) - [self.x0, self.y0]) * s - (.5 if s == 1 else .5)
        W_ = max(1, int(round(w * s)))
        dr = ImageDraw.Draw(im)
        dr.line([tuple(map(float, q)) for q in Q], fill=255, width=W_, joint="curve")
        r = W_ / 2.0
        if W_ >= 3:
            for q in (Q[0], Q[-1]):
                dr.ellipse([q[0] - r + .5, q[1] - r + .5, q[0] + r - .5, q[1] + r - .5], fill=255)
        A = np.asarray(im, np.float32) / 255.0
        if s > 1:
            A = A.reshape(self.h, s, self.w, s).mean((1, 3))
        if w < 1.0 and s == 1:
            A = A * 0 + A      # pixel mode keeps a full 1 px line
        return A

    def put(self, cov, c, own, part, fd):
        if not self.aa:
            cov = (cov >= .5).astype(np.float32)
        m = cov > 0
        if not m.any():
            return
        c = np.asarray(c, np.float32)
        self.col[m] = self.col[m] * (1 - cov[m, None]) + c * cov[m, None]
        self.a[m] = self.a[m] + cov[m] * (1 - self.a[m])
        k = cov >= .5
        self.own[k] = own
        self.part[k] = part
        self.fd[k] = fd


def _shift(m, dx, dy):
    """mask moved by (dx, dy) px (fractional, bilinear)"""
    from scipy import ndimage
    return ndimage.shift(m, (dy, dx), order=1, mode="constant", cval=0.0)


def _blur(m, r):
    from scipy import ndimage
    return ndimage.gaussian_filter(m, r) if r > .3 else m


# ------------------------------------------------------------------------------------------------------- pose
FLY_WORDS = ("flying", "fly ", "flies", "in flight", "soaring", "soars", "gliding", "glides", "in the sky",
             "overhead", "migrating", "circling", "swooping", "hovering", "taking off", "takes off", "flapping",
             "wings spread", "spread wings", "spreading its wings", "in mid air", "mid-air", "midair", "flock of birds",
             "across the sky", "through the sky", "against the sky", "flying over", "flew")
REST_WORDS = {"perched": "perch", "perching": "perch", "sitting": "perch", "standing": "stand", "walking": "walk",
              "running": "walk", "swimming": "swim", "floating": "swim", "sleeping": "sleep", "asleep": "sleep",
              "pecking": "peck", "eating": "peck", "feeding": "peck", "grazing": "peck", "drinking": "peck",
              "foraging": "peck", "wading": "wade", "fishing": "wade", "hunting": "wade", "crowing": "crow",
              "howling": "crow", "calling": "crow", "singing": "crow", "one_leg": "one_leg", "resting": "sleep",
              "landing": "land", "lands": "land"}
PERCH_THINGS = ("branch", "bough", "limb", "twig", "stick", "perch", "fence", "post", "fence post", "wire", "pole",
                "railing", "rail", "gate", "stump", "log", "tree", "birdhouse", "feeder", "bird feeder", "chair",
                "mailbox", "lamp post", "lamppost", "signpost", "statue", "rock", "boulder", "roof", "rooftop",
                "chimney", "windowsill", "sill", "bench", "shoulder", "hand", "arm", "pumpkin", "barrel", "crate",
                "cage", "nest")


def text_says_fly(text):
    t = " %s " % " ".join((text or "").lower().replace(",", " ").split())
    return any(w in t for w in FLY_WORDS) or " fly " in t


RAPTOR_SKY = ("eagle", "hawk")


def grounded(scene, it):
    """animal-086 (layout hook, knob c2d_bird_ground): a bird is drawn flying only when the prompt says so; otherwise
    it stands or perches (pose 'standing'; pose_for picks perch / stand / swim / wade at draw time). Raptors keep the
    sky (an eagle with no verb soars), and a flock of birds over a place flies."""
    if not on("c2d_bird_ground"):
        return False
    g = it.get if isinstance(it, dict) else (lambda k_, d=None: getattr(it, k_, d))
    try:
        name = lookup(g("concept"), g("word", "") or "")
    except Exception:
        return False
    if name is None or name in RAPTOR_SKY:
        return False
    text = str((scene or {}).get("text", ""))
    if text_says_fly(text) or g("pose") == "flying":
        return False
    words = " " + " ".join(text.lower().split()) + " "
    if any(w in words for w in (" over the ", " over a ", " above the ", " above a ", " flock")):
        return False
    return True


def pose_for(ctx, inst, name):
    sc = getattr(ctx, "scene", None) or {}
    text = str(sc.get("text", "")).lower()
    p = getattr(inst, "pose", None)
    fam = get(name)["fam"]
    bound = getattr(inst, "bound", None)
    rel = getattr(inst, "rel", None)
    if fam == "wader" and p in (None, "walking", "standing", "hunting", "fishing") and \
            any(w in text for w in (" wading", " wades", " fishing", " in the river", " in a river", " in the water",
                                     " in the shallows", " in a pond", " in the pond", " in the marsh", " in a marsh",
                                     " in a lake", " in the lake", " standing in")):
        return "wade"
    if p in REST_WORDS:
        q = REST_WORDS[p]
        if q == "perch" and bound is None and name in GROUND:
            q = "stand"
        if q == "swim" and name not in WATERFOWL + ("gull", "penguin"):
            q = "stand"
        if q == "wade" and fam != "wader":
            q = "stand"
        if q == "crow" and fam != "fowl":
            q = "stand"
        return q
    if " landing" in text or " lands " in text:
        return "land"
    if p == "flying" and (bound is None or rel == "above"):
        return "fly"
    if any(w in text for w in (" wading", " wades", " fishing")) and fam == "wader":
        return "wade"
    setting = (getattr(inst, "info", None) or {}).get("setting")
    place = sc.get("place")
    watery = setting == "water" or place in ("water", "lake", "pond", "river", "sea", "beach", "ocean", "marsh")
    words = " ".join((text or "").split())
    if name in WATERFOWL and (" swim" in words or " on the lake" in words or " on a lake" in words or " pond" in words
                              or " on the water" in words or " river" in words) and _on_water(ctx, inst):
        return "swim"
    if fam == "wader" and (watery or any(w in words for w in (" river", " marsh", " pond", " lake", " water",
                                                                " shore", " swamp", " creek", " stream"))):
        return "wade"
    if bound is not None and rel == "on":
        bc = (getattr(bound, "concept", "") or "") + " " + (getattr(bound, "word", "") or "")
        if any(k in bc for k in PERCH_THINGS) or getattr(bound, "perch", False):
            if name in ("chicken", "white chicken", "rooster", "pigeon", "dove", "gull", "crow") and \
                    not any(k in bc for k in ("branch", "twig", "wire", "bough", "limb")):
                return "stand" if fam != "fowl" or "fence" not in bc else "perch"
            return "perch"
    if fam == "owl" or name in ("parrot", "macaw", "cockatoo", "toucan"):
        return "perch"
    if name in WATERFOWL and _on_water(ctx, inst):
        return "swim"
    return "stand"


def _on_water(ctx, inst):
    try:
        from ..concepts.animals2 import on_water
        return bool(on_water(ctx, inst))
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------------- draw
def _style(ctx, cv):
    sc = getattr(ctx, "scene", None) or {}
    pixel = cv.ss == 1 and not sc.get("_gbuf")
    st = (sc.get("art") or sc.get("style") or "") or ""
    text = str(sc.get("text", "")).lower()
    anime = any(w in text for w in ("anime", "manga", "cartoon", "comic", "cel shaded", "chibi")) or st in ("comic",
                                                                                                              "anime")
    return ("pixel" if pixel else "anime" if anime else "paint"), st


def recolour(row, c):
    """a colour word in the prompt ('a red bird', 'a blue owl') recolours the plumage masses; the identity marks (bill,
    legs, eyes, comb, owl disc rim) stay"""
    col = dict(row["col"])
    lum = .3 * c[0] + .59 * c[1] + .11 * c[2]
    for k_ in ("back", "head", "neck", "crest"):
        if k_ in col or k_ in ("back",):
            col[k_] = c
    col["wing"] = _mix(c, (0, 0, 0), .1)
    col["tail"] = _mix(c, (0, 0, 0), .18)
    col["prim"] = _mix(c, (0, 0, 0), .32)
    col["belly"] = _mix(c, (248, 242, 230), .45 if lum < 170 else .2)
    if "disc" in col:
        col["disc"] = _mix(c, (248, 242, 230), .55)
    for k_ in ("breast", "sheen", "spec", "cap", "streak", "neck2", "tailband", "scap", "mask", "cheek", "throat",
               "necklace", "hackle", "trousers", "flank", "crown", "plume", "shoulder", "scallop", "vent", "bar"):
        col.pop(k_, None)
    if row["fam"] == "owl":
        col["streak"] = _mix(c, (0, 0, 0), .45)
    row = dict(row)
    row["col"] = col
    return row


def build(name, pose, rng, lod, k=0, f=1, recol=None):
    row = get(name)
    if recol is not None:
        row = recolour(row, recol)
    P = pick(row, rng)
    B = Bird(name, row, pose, P)
    if pose in ("fly", "land"):
        if row["fam"] == "penguin":
            B.pose = "stand"
            return build_ground(B, rng, lod)
        return build_fly(B, rng, lod, k, land=pose == "land")
    if row["fam"] == "owl" and pose in ("perch", "stand", "sleep", "walk", "peck", "wade", "swim", "crow", "one_leg"):
        B.pose = "perch" if pose != "sleep" else "sleep"
        return build_owl(B, rng, lod, f)
    return build_ground(B, rng, lod)


def lod_for(hpx):
    """size ladder (animal-078..080): 0 = silhouette (< 14 px), 1 = major masses (14-40), 2 = groups (40-110),
    3 = groups + marks (>= 110)"""
    return 0 if hpx < 14 else 1 if hpx < 40 else 2 if hpx < 110 else 3


def _bbox(B):
    pts = [m["pts"] for m in B.masses] + [s["pts"] for s in B.strokes] + [d["c"][None] for d in B.dots]
    A = np.vstack(pts)
    return A[:, 0].min(), A[:, 1].min(), A[:, 0].max(), A[:, 1].max()


def covers(inst):
    """a bird this module draws (the creature2d dispatcher asks first)"""
    info = getattr(inst, "info", None) or {}
    if not info.get("animal", True):
        return False
    c = getattr(inst, "concept", None)
    if c not in CONCEPT_ROW and (info.get("open_vocab") or {}).get("family") not in ("bird", None) and \
            not _is_ov_bird(c):
        return False
    return lookup(c, getattr(inst, "word", "") or "") is not None


def _is_ov_bird(c):
    try:
        from ..registry import CONCEPTS
        return (CONCEPTS.get(c, {}).get("open_vocab") or {}).get("family") == "bird"
    except Exception:
        return False


def draw(cv, ctx, inst):
    """draw the bird of `inst` on cv; False = not a bird this module draws (the caller falls back)"""
    name = lookup(getattr(inst, "concept", None), getattr(inst, "word", "") or "")
    if name is None:
        return False
    sc = getattr(ctx, "scene", None) or {}
    text = str(sc.get("text", "")).lower()
    if name == "duck" and any(w in text for w in ("female duck", "hen duck", "female mallard")):
        name = "female duck"
    if name in ("chicken",) and getattr(inst, "color", None) in ("white",):
        name = "white chicken"
    if name == "goose" and getattr(inst, "color", None) in ("white",):
        name = "white goose"
    if name == "duck" and getattr(inst, "color", None) in ("white",):
        name = "white duck"
    pose = pose_for(ctx, inst, name)
    recol = None
    if getattr(inst, "color", None) and getattr(inst, "color_explicit", False) and \
            not (name.startswith("white") and inst.color == "white"):
        try:
            from ..kit import color_of
            c = tuple(float(v) for v in color_of(inst))
            if np.ptp(c) > 1 or np.mean(c) != 150:
                recol = c
        except Exception:
            recol = None
    if pose == "fly" and get(name).get("fly") == "soar" and not on("c2d_bird_soar", "0"):
        return False      # a soaring raptor keeps the old iconic spread-eagle silhouette
    style, st = _style(ctx, cv)
    k = getattr(inst, "k", 0) or 0
    seed = (hash((name, k, int(getattr(inst, "x", 0)), int(getattr(inst, "y", 0)))) & 0xffff)
    rng = np.random.default_rng(seed)
    f = -1 if getattr(inst, "facing", "right") == "left" else 1
    hbox = max(float(getattr(inst, "h", 20)), 2.0)
    lod = lod_for(hbox)
    B = build(name, pose, rng, lod, k, f, recol)
    if style == "anime" and B.row["fam"] != "owl":
        for d in B.dots:
            if d["kind"] == "eye":
                d["r"] *= 1.35
                d["ry"] *= 1.35
    x0, y0, x1, y1 = _bbox(B)
    bw_u, bh_u = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3)
    wbox = float(getattr(inst, "w", None) or hbox * (inst.info.get("aspect", 1.3) if hasattr(inst, "info") else 1.3))
    if B.pose in ("fly", "land"):
        # a flier's box was laid out for its folded silhouette: the open bird spans ~1.2x the box's larger side
        s = min(max(wbox, hbox) * 1.2 / bw_u, max(wbox, hbox) * 1.1 / bh_u)
    else:
        s = min(hbox / bh_u, wbox * 1.25 / bw_u)
        if B.pose == "swim":
            s = min(hbox * 1.1 / (y1 - 0), wbox * 1.2 / bw_u)
    if name in ("duckling", "chick") and B.pose != "fly":
        s *= .8
    lod2 = lod_for(bh_u * s)
    if lod2 != lod:
        rng = np.random.default_rng(seed)
        B = build(name, pose, rng, lod2, k, f, recol)
        lod = lod2
        x0, y0, x1, y1 = _bbox(B)
    cx = (x0 + x1) * .5
    if B.pose in ("fly", "land"):
        oy = inst.y - hbox * .5 + (y0 + y1) * .5 * s
    else:
        oy = inst.y
    ox = inst.x - f * cx * s

    def S(p):
        p = np.asarray(p, float)
        return np.stack([ox + f * s * p[..., 0], oy - s * p[..., 1]], -1)

    if B.pose in ("perch", "sleep") and getattr(inst, "bound", None) is None and lod >= 1 and \
            (B.row["fam"] == "owl" or name in ("parrot", "macaw", "cockatoo", "toucan")) and on("c2d_bird_limb") and \
            (sc.get("place") or "") not in ("room", "studio", "table", "kitchen", "bedroom", "office", "bathroom"):
        _limb(cv, ctx, inst, S, s, f)
    _render(cv, ctx, inst, B, S, s, f, style, lod)
    def _px(v):
        if isinstance(v, np.ndarray) and v.shape == (2,):
            return [round(float(q), 2) for q in S(v)]
        if isinstance(v, list) and v and isinstance(v[0], np.ndarray):
            return [_px(q) for q in v]
        if isinstance(v, (float, int, str)) or v is None:
            return v
        return None
    rec = dict(name=name, pose=B.pose, lod=lod, scale=s, facing=f)
    for k_, v in B.lm.items():
        if k_ in ("head_r", "body_len"):
            rec[k_ + "_px"] = float(v) * s
        elif k_ != "body":
            q = _px(v)
            if q is not None:
                rec[k_] = q
    if len(LAST) > 256:
        LAST.clear()
    LAST[getattr(cv, "cur_id", None) or id(inst)] = rec
    try:
        rec = LAST[getattr(cv, "cur_id", None) or id(inst)]
        inst.c2d = dict(kind="bird", species=name, pose=B.pose, facing=f, canvas_w=cv.w, lod=lod,
                        ground=float(inst.y) if B.pose not in ("fly", "land") else None,
                        perch_y=float(inst.y) if B.pose == "perch" else None,
                        water_y=float(oy) if B.water is not None else None,
                        pts={k_: v for k_, v in rec.items() if isinstance(v, list) and len(v) == 2
                             and not isinstance(v[0], list)},
                        feet=rec.get("feet"), head_r_px=float(B.lm.get("head_r", 0) * s), scale=s)
    except Exception:
        pass
    try:
        inst.form_kind = "keep"     # our shading is designed; formlight keeps it (contact + key tint only)
    except Exception:
        pass
    return True


def _render(cv, ctx, inst, B, S, s, f, style, lod):
    pixel = style == "pixel"
    plan = Plan(ctx, style)
    # screen-space geometry, z-sorted
    items = []
    for i, m in enumerate(B.masses):
        items.append(("m", m["z"], i, m))
    for i, st in enumerate(B.strokes):
        items.append(("s", st["z"], i, st))
    for i, d in enumerate(B.dots):
        items.append(("d", d["z"], i, d))
    items.sort(key=lambda t: (t[1], t[0] != "m", t[2]))
    allp = np.vstack([S(m["pts"]) for m in B.masses] + [S(st["pts"]) for st in B.strokes])
    pad = 4 + int(s * .05)
    X0 = int(math.floor(allp[:, 0].min())) - pad
    Y0 = int(math.floor(allp[:, 1].min())) - pad
    X1 = int(math.ceil(allp[:, 0].max())) + pad
    Y1 = int(math.ceil(allp[:, 1].max())) + pad
    if B.water is not None:
        Y1 = max(Y1, int(S(V(0, 0))[1]) + int(s * .5) + 4)
    W_, H_ = max(1, X1 - X0), max(1, Y1 - Y0)
    if W_ * H_ > 4_000_000:
        return
    pl = Plate(X0, Y0, W_, H_, not pixel)
    full = {}
    names = [m["name"] for m in B.masses]
    from ..rig.bird import PART_IDS as RP
    for kind, z, i, it in items:
        if kind == "m":
            Q = S(it["pts"])
            if f < 0:
                Q = Q[::-1]
            cov = pl.cover(Q)
            full[it["name"]] = np.maximum(full.get(it["name"], 0), cov)
            if it["clip"] and it["clip"] in full:
                cov = cov * full[it["clip"]]
                if it["clip"] == "body" and "rear" in full:
                    cov = np.maximum(cov, pl.cover(Q) * full["rear"]) if it["name"] in ("belly",) else cov
            fd = dirv(it["fd"])
            pid = RP.get(it["part"], PART.get(it["part"], 203))
            pl.put(cov, it["col"], i, pid, (fd[0] * f, -fd[1]))
        elif kind == "s":
            Q = S(it["pts"])
            w = max(it["w"] * s, .6 if not pixel else 1.0)
            cov = pl.cover_line(Q, w)
            fd = dirv(it["fd"])
            pl.put(cov, it["col"], -2 - i, RP.get(it["part"], PART.get(it["part"], 205)), (fd[0] * f, -fd[1]))
        else:
            c = S(it["c"])
            r = it["r"] * s
            ry = it["ry"] * s
            if it["kind"] == "eye":
                r, ry = max(r, .5), max(ry, .5)
                if pixel:
                    r, ry = max(r, .6), max(ry, .6)
            if r < .35 and it["kind"] != "eye":
                continue
            E = ell(c, max(r, .5), max(ry, .5), -it["ang"] * f)
            cov = pl.cover(E)
            if it["kind"] == "ring":
                inner = pl.cover(ell(c, r * .62, ry * .62))
                cov = np.clip(cov - inner, 0, 1)
            pl.put(cov, it["col"], -1000 - i, RP.get(it["part"], PART.get(it["part"], 220)), (0, 0))
            if it["kind"] == "eye":
                # pupil for coloured irises (owl, gull), then the catch-light upper front
                if np.mean(it["col"]) > 90 and r > 1.4:
                    pc = pl.cover(ell(c, r * .52, ry * .55))
                    pl.put(pc, (18, 14, 14), -1000 - i, RP.get("eye", 220), (0, 0))
                if r >= 1.3:
                    hp = c + np.array([f * r * .3, -ry * .35])
                    hc = pl.cover(ell(hp, max(r * .3, .5), max(ry * .3, .5)))
                    pl.put(hc, (250, 248, 240), -1000 - i, RP.get("eye", 220), (0, 0))
    # ---------------- designed shadow shapes (step 5): per mass, a crescent on the side away from the light
    ld = plan.ld
    ldx, ldy = ld[0], ld[1]
    out = pl.col.copy()
    shadow = np.zeros((H_, W_), np.float32)
    for i, m in enumerate(B.masses):
        if not m["shade"] or m["name"] not in full:
            continue
        M = full[m["name"]]
        if M.sum() < 2:
            continue
        ys, xs = np.nonzero(M > .5)
        if not len(ys):
            continue
        from scipy import ndimage
        # the shadow's depth follows the mass's THICKNESS (largest inscribed disc), so an S-neck or a long tail gets
        # a band along its shadow side, not slabs across it
        size = max(2.0, float(ndimage.distance_transform_edt(M > .5).max()) * 2)
        kk = size * (.3 if m["name"] not in ("bill", "comb") else .22)
        if m["name"].startswith("wing") and B.pose in ("fly", "land"):
            kk = size * .1      # an open wing is a thin plane: a narrow value step at its trailing side only
        Mx = M
        if m["name"] in ("neck", "head", "tail") and "body" in full:
            Mx = np.maximum(M, full["body"])   # a mass that grows out of the body: no shadow band along its cut root
        Msh = _shift(Mx, ldx * kk, ldy * kk)
        S_ = np.clip(M - Msh, 0, 1)
        if not pixel:
            S_ = _blur(S_, max(.6, size * .03)) * M
        mine = pl.own == i
        shadow = np.where(mine, np.maximum(shadow, S_), shadow)
    # cast shadows: the folded wing on the flank below it, the head on the breast (designed, short)
    for caster, recv, k_ in (("wing", ("body", "rear", "belly", "breast"), .1), ("head", ("body", "belly", "breast"), .12),
                             ("wingN", ("body", "belly", "breast", "tail"), .08)):
        if caster not in full:
            continue
        M = full[caster]
        ys, xs = np.nonzero(M > .5)
        if not len(ys):
            continue
        size = max(2.0, min(xs.max() - xs.min(), ys.max() - ys.min()) + 1)
        cs = np.clip(_shift(M, -ldx * size * k_, -ldy * size * k_) - M, 0, 1)
        if not pixel:
            cs = _blur(cs, max(.6, size * .03))
        recv_mask = np.isin(pl.own, [j for j, m in enumerate(B.masses) if m["name"] in recv])
        shadow = np.where(recv_mask, np.maximum(shadow, cs * .85), shadow)
    if pixel:
        shadow = (shadow >= .5).astype(np.float32)
    # apply the plan's lit / shadow values per pixel's own colour
    covered = pl.a > 0
    ys, xs = np.nonzero(covered)
    if not len(ys):
        return
    cols = out[ys, xs]
    keys = np.round(cols / 8).astype(np.int32)
    uk, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    lit_r = np.zeros((len(uk), 3), np.float32)
    sh_r = np.zeros((len(uk), 3), np.float32)
    for j, kk_ in enumerate(uk):
        lr, sr = plan.ratios(kk_ * 8)
        lit_r[j], sh_r[j] = lr, sr
    sv = shadow[ys, xs][:, None]
    newc = cols * (lit_r[inv] * (1 - sv) + sh_r[inv] * sv)
    eye_px = (pl.own[ys, xs] <= -1000)[:, None]
    eyek = 1.25 if getattr(ctx, "time", "day") == "night" else 1.0    # night: an owl's eyes are the brightest marks
    newc = np.where(eye_px, cols * np.clip(lit_r[inv], .8, 1.1) * eyek, newc)    # an eye keeps its colour
    # value-edge line between masses in AA styles (an illustrator's overlap line, light, on the shadow side only)
    if not pixel and lod >= 1:
        own = pl.own
        edge = np.zeros_like(covered)
        edge[:-1] |= (own[:-1] != own[1:]) & (own[:-1] >= 0) & (own[1:] >= 0)
        edge[:, :-1] |= (own[:, :-1] != own[:, 1:]) & (own[:, :-1] >= 0) & (own[:, 1:] >= 0)
        line_ok = np.zeros(len(B.masses) + 1, bool)
        for j, m in enumerate(B.masses):
            line_ok[j] = m["line"]
        oj = np.where(own >= 0, own, len(B.masses))
        edge &= line_ok[oj]
        ev = edge[ys, xs][:, None]
        newc = np.where(ev, newc * (.78 if style != "anime" else .55), newc)
    if style == "anime" and lod >= 1:
        # anime / cartoon: a clean dark outline round the whole silhouette
        sil = (pl.a > .5).astype(np.float32)
        from scipy import ndimage
        ring = sil - ndimage.binary_erosion(sil > 0, iterations=1).astype(np.float32)
        rv = ring[ys, xs][:, None] > 0
        newc = np.where(rv, newc * .35, newc)
    hz = float(getattr(inst, "haze", 0) or 0)
    if hz > 0:
        hc = np.array(getattr(ctx, "haze_color", (200, 220, 240)), np.float32)
        newc = newc * (1 - hz) + hc * hz
    out[ys, xs] = np.clip(newc, 0, 255)
    # pseudo-normals for the G-buffer (designed domes per mass, light-agnostic)
    owner_mask = pl.own
    nb = np.zeros((H_, W_, 3), np.float32)
    nb[..., 2] = 1.0
    for i, m in enumerate(B.masses):
        if m["name"] not in full:
            continue
        mine = owner_mask == i
        if not mine.any():
            continue
        hgt = _blur(full[m["name"]], max(1.0, math.sqrt(mine.sum()) * .25))
        gy, gx = np.gradient(hgt)
        nx, ny = -gx * 6, -gy * 6
        nz = np.ones_like(nx)
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        nb[mine] = np.stack([nx / nn, ny / nn, nz / nn], -1)[mine]
    # ---------------- ground contact: a small soft shadow under standing feet (not perched / swimming / flying)
    if B.pose in ("stand", "walk", "peck", "crow", "one_leg") and lod >= 1:
        g = S(V(0, 0))
        fx = [S(p)[0] for p in B.lm.get("feet", [])] or [g[0]]
        cxs = (min(fx) + max(fx)) * .5
        rx = max(2.0, (max(fx) - min(fx)) * .5 + s * .22)
        _ground_shadow(cv, ctx, cxs, g[1], rx, max(1.0, rx * .22), pixel)
    if B.water is not None:
        _water(cv, ctx, B, S, s, pixel, out, pl)
    # ---------------- blit to the canvas
    wl = S(V(0, B.water))[1] if B.water is not None else None
    if B.pose == "wade":
        wl = _wade_line(cv, ctx, B, S)
    _blit(cv, pl, out, nb, wl, pixel)
    if B.pose == "wade" and wl is not None:
        _wade(cv, ctx, B, S, s, pixel, wl)


def _limb(cv, ctx, inst, S, s, f):
    """an owl (or parrot) with nothing to perch on is given a limb under its feet, reaching in from the nearer frame
    edge (perch.py's rule: never a bird standing on the lawn or floating; animal-0xx perched toes wrap the branch)"""
    from ..shading import lit_capsule
    g = S(V(0, 0))
    r = max(1.5, s * .045)
    side = -1 if g[0] <= cv.w / 2 else 1
    x0 = -4 if side < 0 else cv.w + 4
    x1 = g[0] - side * s * .45
    y = g[1] + r * .7
    old = cv.cur_id
    cv.cur_id = None
    try:
        c = (104, 80, 58)
        n = 6
        for k in range(n):
            a, bb = k / n, (k + 1) / n
            xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * bb
            ya, yb = y + r * .6 * a * a, y + r * .6 * bb * bb
            lit_capsule(cv, ctx.L, xa, ya, xb, yb, r * (1 - .4 * a), c)
        fx = x0 + (x1 - x0) * .55
        lit_capsule(cv, ctx.L, fx, y + r * .2, fx - side * r * 3.5, y - r * 3.2, r * .45, c)
    finally:
        cv.cur_id = old


def _ground_shadow(cv, ctx, cx, cy, rx, ry, pixel):
    old = cv.cur_id
    cv.cur_id = None
    try:
        cv.ellipse(cx, cy + ry * .2, rx, ry, (20, 22, 26), 0.0, .22 if not pixel else .3)
    finally:
        cv.cur_id = old


def _water(cv, ctx, B, S, s, pixel, out, pl):
    """swimming (animal-0xx): the water line cuts the body at .3-.4 of its height; a ripple ring at the water line, a
    short V-wake from the breast and a broken dark reflection under the bird"""
    wl = S(V(0, 0))
    x0 = S(V(-.7, 0))[0]
    x1 = S(V(.9, 0))[0]
    cx, cy = (x0 + x1) * .5, wl[1]
    rx = abs(x1 - x0) * .62
    old = cv.cur_id
    cv.cur_id = None
    try:
        if 0 <= int(cy) < cv.h and 0 <= int(cx) < cv.w:
            w0 = cv.px[min(cv.h - 1, int(cy) + 2)][int(cx)]
        else:
            w0 = (90, 120, 150)
        dark = tuple(max(0, v * .6) for v in w0)
        light = tuple(min(255, v * 1.25 + 25) for v in w0)
        # reflection: the bird's own colour, darker, in broken horizontal strokes below the line
        ys, xs = np.nonzero(pl.a > .5)
        if len(ys):
            body_col = np.median(out[ys, xs], 0)
            rc = tuple(float(v) * .55 + w0[i] * .45 for i, v in enumerate(body_col))
            hgt = (S(V(0, B.lm.get("body_c", V(0, .3))[1] * 2))[1] - cy)
            nrow = max(1, int(abs(hgt) * .6 / max(1.0, s * .03)))
            for r in range(nrow):
                y = cy + 1 + r * abs(hgt) * .6 / nrow
                frac = 1 - r / max(nrow, 1)
                ww = rx * .75 * frac
                cv.capsule(cx - ww + (r % 2) * s * .04, y, cx + ww * .8, y, max(.5, s * .012), rc, .55 * frac)
        cv.ellipse(cx, cy + .5, rx, max(1.0, rx * .1), dark, 0.0, .45)
        cv.capsule(cx - rx * .9, cy - .2, cx + rx * .9, cy - .2, max(.5, s * .008), light, .7)
        if "swim" in str((getattr(ctx, "scene", None) or {}).get("text", "")) or B.pose == "swim":
            bx = S(V(.75, 0))
            for sd in (-1, 1):
                cv.capsule(bx[0], cy + .5, bx[0] - B_f(S) * rx * 1.1, cy + .5 + sd * rx * .12, max(.5, s * .01), light,
                           .45)
    finally:
        cv.cur_id = old


def B_f(S):
    a = S(V(0, 0))
    b = S(V(1, 0))
    return 1 if b[0] > a[0] else -1


def _wade_line(cv, ctx, B, S):
    """the water line in canvas y when the bird stands in water (the ground at its feet reads as water, or the scene
    is a water place); None = stand on the ground"""
    feet = B.lm.get("feet") or []
    if not feet:
        return None
    sc = getattr(ctx, "scene", None) or {}
    place = str(sc.get("place") or "")
    watery = place in ("water", "lake", "pond", "river", "sea", "beach", "ocean", "marsh", "swamp")
    p = S(feet[0])
    y, x = int(min(cv.h - 1, max(0, p[1] + 1))), int(min(cv.w - 1, max(0, p[0])))
    c = cv.px[y][x]
    if c[2] > c[0] + 8 and c[2] >= c[1] - 12:
        watery = True
    if not watery:
        return None
    leg = B.P["leg"]
    B.lm["water_y"] = float(leg * .45)
    return float(S(V(0, leg * .45))[1])


def _wade(cv, ctx, B, S, s, pixel, wl):
    """animal-043 wading: the water line cuts the tarsus at .3-.6 of its length; a ripple ring round each leg and a
    broken reflection of the legs and body below it"""
    feet = B.lm.get("feet") or []
    old = cv.cur_id
    cv.cur_id = None
    try:
        for F_ in feet:
            p = S(F_)
            x = int(min(cv.w - 1, max(0, p[0])))
            y = int(min(cv.h - 1, max(0, wl + 2)))
            w0 = cv.px[y][x]
            light = tuple(min(255, v * 1.2 + 30) for v in w0)
            dark = tuple(v * .7 for v in w0)
            rx = max(2.0, s * .1)
            cv.ellipse(p[0], wl, rx * 1.5, max(.8, rx * .3), dark, 0.0, .45)
            cv.ellipse(p[0], wl - .4, rx, max(.7, rx * .22), light, 0.0, .55)
            # the leg's reflection: a broken dark stroke below the line
            lc = B.row["col"].get("leg", (120, 100, 80))
            rc = tuple(lc[i] * .45 + w0[i] * .55 for i in range(3))
            seg = max(1.5, s * .06)
            yy = wl + 2
            k = 0
            while yy < wl + s * B.P["leg"] * .5 and k < 6:
                cv.capsule(p[0] + (k % 2) * .6, yy, p[0] + (k % 2) * .6, yy + seg, max(.5, s * .012), rc, .6)
                yy += seg * 1.7
                k += 1
    finally:
        cv.cur_id = old


def _blit(cv, pl, out, nb, clip_wl, pixel):
    from ..rig.bird import PART_IDS as _RP   # noqa: F401 (the part table is shared with the rig)
    a = pl.a
    if clip_wl is not None:
        yy = np.arange(pl.h)[:, None] + pl.y0
        a = np.where(yy > clip_wl, 0, a)
    if cv.clip_y is not None:
        yy = np.arange(pl.h)[:, None] + pl.y0
        a = np.where(yy > cv.clip_y, 0, a)
    if pixel:
        a = (a >= .5).astype(np.float32)
    ys, xs = np.nonzero(a > .02)
    if not len(ys):
        return
    Y = ys + pl.y0
    X = xs + pl.x0
    ok = (Y >= 0) & (Y < cv.h) & (X >= 0) & (X < cv.w)
    ys, xs, Y, X = ys[ok], xs[ok], Y[ok], X[ok]
    cid = cv.cur_id
    if cid is not None and getattr(cv, "part", None) is None:
        cv.part = [[0] * cv.w for _ in range(cv.h)]
    nbuf = getattr(cv, "nbuf", None)
    if nbuf is None:
        nbuf = np.zeros((cv.h, cv.w, 3), np.float32)
        cv.nbuf = nbuf
    zb = getattr(cv, "zbuf", None)
    if zb is None:
        zb = np.zeros((cv.h, cv.w), np.float32)
        cv.zbuf = zb
    fd = getattr(cv, "fdir", None)
    if fd is None:
        fd = np.zeros((cv.h, cv.w, 2), np.float32)
        cv.fdir = fd
    from scipy import ndimage
    depth = ndimage.distance_transform_edt(pl.a > .5).astype(np.float32)
    lay = getattr(cv, "layer", None)
    av = a[ys, xs].tolist()
    cl = out[ys, xs].tolist()
    pt = pl.part[ys, xs].tolist()
    for y, x, al, c, p in zip(Y.tolist(), X.tolist(), av, cl, pt):
        px = cv.px[y][x]
        px[0] += (c[0] - px[0]) * al
        px[1] += (c[1] - px[1]) * al
        px[2] += (c[2] - px[2]) * al
        if al >= .5 and cid is not None:
            cv.ids[y][x] = cid
            cv.part[y][x] = int(p)
            if lay is not None:
                lay[y, x] = 0
    k = a[ys, xs] >= .5
    nbuf[Y[k], X[k]] = nb[ys[k], xs[k]]
    zb[Y[k], X[k]] = depth[ys[k], xs[k]] + 1.0
    fd[Y[k], X[k]] = pl.fd[ys[k], xs[k]]


# --------------------------------------------------------------------------------------------- owl branch stub
def draw_limb(cv, ctx, inst, s_unit=None):
    """an owl with nothing to perch on gets a limb under its feet from the nearer frame edge (perch.py's rule)"""
    pass
