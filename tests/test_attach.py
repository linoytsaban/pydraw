"""Attachments, surface states and readable composite names (night round 1, scene lane). Layout-level, fast."""
import random

import pydraw  # noqa: F401  (loads the concept registry)
from pydraw.understanding import parse
from pydraw.layout import layout
from pydraw.variation import vary
from pydraw.physics import display_name


def _lay(text, R=192, seed=0):
    tr = []
    sc = parse(text, tr)
    vary(sc, tr, random.Random(seed * 7919 + 13), 1.0)
    insts, y0 = layout(sc, R, R, random.Random(seed), tr)
    return sc, insts, tr


def _by(insts, pred):
    return [it for it in insts if pred(it)][0]


def test_flag_flies_from_castle_top():
    sc, insts, tr = _lay("a majestic castle with a waving flag")
    castle = _by(insts, lambda i: i.concept == "castle")
    flag = _by(insts, lambda i: i.concept != "castle")
    assert flag.bound is castle and flag.rel == "on"
    assert flag.y < castle.y - castle.h * .5          # the pole base is high on the castle
    assert abs(flag.x - castle.x) < castle.w * .3     # over the castle, not beside it
    assert any(t.startswith("attach:") for t in tr)


def test_flag_on_pole_is_one_flagpole():
    sc, insts, tr = _lay("a flag on a pole in a field")
    assert [e["concept"] for e in sc["entities"]] == ["flag"]
    assert insts[0].h > 192 * .4


def test_sign_mounted_on_building_front():
    sc, insts, tr = _lay("a bakery with a sign that says BREAD")
    sign = _by(insts, lambda i: i.concept == "sign")
    host = sign.bound
    assert getattr(sign, "mounted", False)
    assert host.x - host.w / 2 < sign.x < host.x + host.w / 2
    assert host.y - host.h < sign.y - sign.h and sign.y < host.y


def test_lantern_hangs_from_limb():
    sc, insts, tr = _lay("a lantern hanging from a branch")
    lan = _by(insts, lambda i: i.concept == "lantern")
    assert lan.cord and getattr(lan.bound, "perch", False)
    assert lan.cord[1] < lan.y - lan.h          # the cord starts above the lantern


def test_cracked_surface_state():
    sc, insts, tr = _lay("a frog on a cracked rock")
    rock = _by(insts, lambda i: i.concept == "rock")
    assert getattr(rock, "surface", None) == "cracked"
    assert "cracked" not in sc["unknown"]
    sc2, insts2, _ = _lay("a cracked rock next to a frog")
    assert getattr(_by(insts2, lambda i: i.concept == "frog"), "surface", None) is None


def test_knob_off_keeps_side_by_side(monkeypatch):
    import pydraw.attach as A
    monkeypatch.setitem(A._EXP, "attach", "0")
    sc, insts, tr = _lay("a majestic castle with a waving flag")
    flag = _by(insts, lambda i: i.concept != "castle")
    assert flag.bound is None or flag.rel != "on"


def test_composite_names_are_readable():
    for text, want in (("a castle with a waving flag", "flag waving in the wind"), ("a pile of books", "pile of books"),
                       ("a house covered in ivy", "ivy-covered house")):
        sc = parse(text, [])
        names = [display_name(e["concept"]) for e in sc["entities"]]
        assert want in names, names
        assert not any(n.startswith("sim ") for n in names)


def test_animals_in_a_tree_sit_in_the_crown():
    sc, insts, tr = _lay("an owl teaching a class of baby owls in a tree")
    tree = _by(insts, lambda i: i.concept == "tree")
    owls = [i for i in insts if i.concept == "owl"]
    assert len(owls) == 2 and all(o.bound is tree and o.limb for o in owls)
    assert all(tree.y - tree.h < o.y < tree.y - tree.h * .3 for o in owls)   # up in the crown, not on the grass


def test_clock_mounted_on_tower_face():
    sc, insts, tr = _lay("a clock on a tower")
    clock, tower = _by(insts, lambda i: i.concept == "clock"), _by(insts, lambda i: i.concept == "tower")
    assert clock.y < tower.y and clock.y - clock.h > tower.y - tower.h   # inside the tower's box, not on top


def test_watcher_in_foreground_and_opponents_face():
    sc, insts, tr = _lay("a cat watching a bird on a fence")
    cat, bird = _by(insts, lambda i: i.concept == "cat"), _by(insts, lambda i: i.concept == "bird")
    assert cat.h > 192 * .3 and cat.y > bird.y
    assert (cat.facing == "right") == (bird.x > cat.x)
    sc, insts, tr = _lay("a knight facing a dragon")
    k, d = _by(insts, lambda i: i.concept == "person"), _by(insts, lambda i: i.concept != "person")
    assert d.pose != "flying" and abs(k.x - d.x) > (k.w + d.w) * .4
    assert (k.facing == "right") == (d.x > k.x) and (d.facing == "right") == (k.x > d.x)


def test_fed_birds_stand_on_the_ground():
    sc, insts, tr = _lay("an old man feeding pigeons")
    birds = [i for i in insts if i.concept == "bird"]
    man = _by(insts, lambda i: i.concept == "person")
    assert birds and all(b.pose != "flying" and b.y >= man.y - 1 for b in birds)


def test_ladder_tied_family_moon_restfly():
    sc, insts, tr = _lay("a treehouse with a rope ladder in a big oak tree")
    assert [e["concept"] for e in sc["entities"]].count("tree") == 0
    lad = _by(insts, lambda i: i.concept == "ladder")
    assert lad.bound.concept == "treehouse" and abs(lad.y - lad.bound.y) < 3
    sc, insts, tr = _lay("a bunch of balloons tied to a mailbox")
    mb = _by(insts, lambda i: i.concept == "mailbox")
    assert all(b.y <= mb.y - mb.h * .8 and abs(b.x - mb.x) < 192 * .3 for b in insts if b.concept == "balloon")
    sc, insts, tr = _lay("a family of snowmen")
    hs = sorted(i.h for i in insts)
    assert hs[0] < hs[-1] * .75
    sc, insts, tr = _lay("an owl on a branch under a full moon")
    moon, owl = _by(insts, lambda i: i.concept == "full moon"), _by(insts, lambda i: i.concept == "owl")
    assert abs(moon.x - owl.x) > (moon.w + owl.w) * .4 or moon.y < owl.y - owl.h
    sc, insts, tr = _lay("a sleeping dragon")
    assert sc["place"] != "sky" and insts[0].h > 192 * .3


def test_back_shop_field():
    sc, insts, tr = _lay("a turtle carrying a tiny house on its back")
    house, turtle = _by(insts, lambda i: i.concept == "house"), _by(insts, lambda i: i.concept == "turtle")
    assert house.bound is turtle and house.y < turtle.y and abs(house.x - turtle.x) < turtle.w * .3
    sc, insts, tr = _lay("a shop with a sign")
    assert sc["place"] == "street" and _by(insts, lambda i: i.concept == "sign").mounted
    sc, insts, tr = _lay("inside a toy store")
    assert sc["place"] in ("supermarket", "room") and (sc["place"] == "supermarket" or sc.get("setting2") == "shop")   # wave 13 world: shop interior
    sc, insts, tr = _lay("a field of tulips")
    ys = sorted({round(i.y) for i in insts if i.h > 1})
    # wave 13 world: a crop field is drawn as receding rows by the setting (scene["crop"]), not as standing objects
    assert sc.get("crop") == "tulip" or (len(insts) > 10 and len(ys) >= 4)


def test_inside_and_seat():
    sc, insts, tr = _lay("a ship in a bottle")
    ship, bot = _by(insts, lambda i: i.concept == "boat"), _by(insts, lambda i: i.concept == "bottle")
    assert ship.bound is bot and ship.h < bot.h and abs(ship.x - bot.x) < 2
    sc, insts, tr = _lay("a dog wearing goggles driving a red convertible")
    dog, car = _by(insts, lambda i: i.concept == "dog"), _by(insts, lambda i: i.concept == "car")
    assert dog.clip_below is not None and car.y - car.h < dog.clip_below < car.y


def test_round3_attachments():
    sc, insts, tr = _lay("a crown on top of a cake")
    crown, cake = _by(insts, lambda i: i.concept == "crown"), _by(insts, lambda i: i.concept == "cake")
    assert crown.bound is cake and crown.y <= cake.y - cake.h * .8
    sc, insts, tr = _lay("a bird nest in a tree with three eggs")
    nest = _by(insts, lambda i: i.concept == "bird nest")
    assert getattr(nest, "limb", None) and all(e.bound is nest for e in insts if e.concept == "egg")
    sc, insts, tr = _lay("a lamp hanging over a kitchen table")
    lamp, table = _by(insts, lambda i: i.concept == "lamp"), _by(insts, lambda i: i.concept == "dining table")
    assert lamp.cord and lamp.y < table.y - table.h and abs(lamp.x - table.x) < 2
    sc, insts, tr = _lay("a monkey hanging from a tree branch")
    monkey = _by(insts, lambda i: i.concept == "monkey")
    assert getattr(monkey.bound, "perch", False) and monkey.y - monkey.h < 192 * .35
    sc, insts, tr = _lay("a cat sleeping on top of a car")
    assert getattr(_by(insts, lambda i: i.concept == "cat"), "clip_below", None) is None


def test_companions_staggered_in_depth():
    sc, insts, tr = _lay("a fox and a rabbit in a meadow")
    fox, rab = _by(insts, lambda i: i.concept == "fox"), _by(insts, lambda i: i.concept == "rabbit")
    assert rab.y < fox.y and abs(rab.x - fox.x) > (rab.w + fox.w) * .3
    sc, insts, tr = _lay("a dog to the left of a cat")
    assert not any("staggered" in t for t in tr)


def test_round4_riders_climbers_roofs():
    sc, insts, tr = _lay("a girl flying on the back of a giant bird over the sea")   # used to crash (rider of a flyer)
    girl = _by(insts, lambda i: i.concept == "person")
    assert girl.bound is not None and abs(girl.x - girl.bound.x) < girl.bound.w * .3
    sc, insts, tr = _lay("a bear cub climbing a pine tree")
    bear = _by(insts, lambda i: i.concept == "bear")
    assert bear.bound.concept == "pine" and bear.y < bear.bound.y - bear.bound.h * .2
    sc, insts, tr = _lay("a cat stuck on a roof during a thunderstorm")
    assert [e["concept"] for e in sc["entities"]] == ["cat", "house"]
    sc, insts, tr = _lay("a girl blowing out candles on a birthday cake")
    assert _by(insts, lambda i: i.concept == "person").rel != "on"


def test_round5_perch_on_subject_indoor_lamp_peek():
    sc, insts, tr = _lay("a birdhouse on a pole with a bird")
    bird = _by(insts, lambda i: i.concept == "bird")
    assert bird.bound is not None and bird.bound.concept == "birdhouse"
    sc, insts, tr = _lay("a chandelier hanging over a dining table")
    assert sc["place"] not in ("field", "park")
    sc, insts, tr = _lay("a tall giraffe peeking into a second floor window")
    assert sc["place"] == "field" and any(i.concept == "house" for i in insts)
    sc, insts, tr = _lay("a fox peeking out from behind a tree")
    fox, tree = _by(insts, lambda i: i.concept == "fox"), _by(insts, lambda i: i.concept == "tree")
    assert fox.y < tree.y and fox.d > tree.d and abs(fox.x - tree.x) < tree.w * .6
    sc, insts, tr = _lay("a cracked old bell on a wooden post")
    bell = _by(insts, lambda i: i.concept == "bell")
    assert bell.h > bell.bound.h * .2
    sc, insts, tr = _lay("a dog waiting by the door")
    door, dog = _by(insts, lambda i: i.concept == "door"), _by(insts, lambda i: i.concept == "dog")
    assert door.y < dog.y and door.d > dog.d   # in the back wall, behind the dog
    sc, insts, tr = _lay("a melting clock on a tree branch")
    assert any(getattr(i, "perch", False) for i in insts)
    sc, insts, tr = _lay("a jaguar resting on a jungle branch")
    assert any(getattr(i, "perch", False) for i in insts)
    sc, insts, tr = _lay("a firefighter rescuing a kitten from a tree")
    assert sc["place"] not in ("room", "kitchen") and _by(insts, lambda i: i.concept == "cat").limb
    sc, insts, tr = _lay("an otter floating on its back holding a starfish")
    assert sc["place"] == "water" and _by(insts, lambda i: i.concept == "otter").pose != "flying"
    sc, insts, tr = _lay("a bunny reading a book under a mushroom in the rain")
    mush, bun = _by(insts, lambda i: i.concept == "mushroom"), _by(insts, lambda i: i.concept == "rabbit")
    assert mush.h > bun.h and mush.d > bun.d
    sc, insts, tr = _lay("an elephant balancing on a ball at the circus")
    ele, ball = _by(insts, lambda i: i.concept == "elephant"), _by(insts, lambda i: i.concept == "ball")
    assert ele.bound is ball and ball.h > ele.h * .3
    sc, insts, tr = _lay("a whale swimming through the clouds above a village")
    assert _by(insts, lambda i: i.concept == "whale").pose == "flying"
    for p in ("a pirate flying over a dragon in autumn", "a dragon jumping over a cake in the clouds",
              "a family of rabbits flying over a cloud in a kitchen"):   # crash sweep (critic)
        _lay(p)
