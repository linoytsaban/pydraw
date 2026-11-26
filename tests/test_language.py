"""Night wave (language): counts in words, clauses, conditions, places / people from WordNet, negated parts."""
import os

from pydraw.understanding import parse


def ents(p):
    return parse(p, [])["entities"]


def test_counts_in_words():
    assert ents("a dozen eggs in a basket")[0]["count"] == 12
    assert ents("half a dozen cupcakes on a plate")[0]["count"] == 6
    assert ents("a trio of ducks in a pond")[0]["count"] == 3
    assert ents("two or three apples")[0]["count"] == 3


def test_article_of_setting_does_not_leak():
    assert ents("a street with lanterns")[0]["count"] == 2


def test_clauses():
    s = parse("a boy whose kite is stuck in a tree", [])
    c = [e["concept"] for e in s["entities"]]
    assert c[:3] == ["person", "kite", "tree"]
    assert (0, "next_to", 1) in s["relations"] or (0, "holding", 1) in s["relations"]


def test_conditions():
    e = ents("a tattered flag on a pole")[0]
    assert "torn" in e["attrs"]["cond"]
    e = ents("the fence is weathered")[0]
    assert "weathered" in e["attrs"]["cond"]
    # a word inside a noun is not an adjective; a stuff word that became the material gets no second pass
    assert not (ents("a hair drier and a cake")[1].get("attrs") or {}).get("cond")
    assert not ents("a rusty tractor")[0]["attrs"]["cond"]


def test_places_and_people():
    s = parse("a ghost holding a lantern in an abandoned hallway", [])
    assert s["place"] == "room" and "hallway" not in [e["concept"] for e in s["entities"]]
    assert ents("a gardener pushing a wheelbarrow")[0]["concept"] == "person"


def test_stars_and_absent():
    s = parse("a fox by a campfire under the stars", [])
    assert s["time"] == "night" and "star" not in [e["concept"] for e in s["entities"]]
    assert [e["concept"] for e in ents("a dog waiting for its owner by the door")] == ["dog", "door"]


def test_negated_part_and_young():
    assert "leaves" in ents("a tree without leaves")[0]["attrs"]["absent"]
    e = ents("three ducklings following their mother")
    assert e[0]["size"] < 1 and e[1]["concept"] == "duck"


def test_knob_off():
    os.environ["PYDRAW_LANG"] = "0"
    try:
        assert ents("a dozen eggs")[0]["count"] != 12
    finally:
        del os.environ["PYDRAW_LANG"]


def test_round2_verbs_parts_inside():
    s = parse("Three crows perch on a power line", [])
    assert s["entities"][0]["count"] == 3 and "perch" not in [e["concept"] for e in s["entities"]]
    s = parse("A dragon guards a pile of gold coins inside a dark cave.", [])
    assert len(s["entities"]) == 2 and s["place"] == "cave"
    assert parse("birds fly over a lake", [])["entities"][0]["pose"] == "flying"
    assert "torn" in parse("a pirate ship with tattered sails", [])["entities"][0]["attrs"]["cond"]
    assert ents("a dozen candles on a cake")[0]["count"] == 12   # a counted noun is never read as a verb


def test_round3_colours_accents():
    assert ents("a burgundy car")[0]["color"] == "burgundy"
    assert ents("a sky blue bicycle")[0]["color"] == "skyblue"
    assert ents("a rose colored balloon")[0]["color"] == "rosehue"
    assert ents("a rose in a vase")[0]["concept"] == "flower"      # a rose is still a rose
    assert [e["concept"] for e in ents("a photo of a white wine glass and a brown giraffe")] == ["wine glass", "giraffe"]
    assert parse("a cat in a café", [])["place"] == "cafe"


def test_round3_critic_fixes():
    s = parse("four geese crossing a bridge", [])
    assert [e["concept"] for e in s["entities"]] == ["goose", "bridge"] and (0, "on", 1) in s["relations"]
    assert parse("seagulls circle over a fishing boat", [])["entities"][0]["pose"] == "flying"
    assert ents("a mouse family in a tree stump")[0]["concept"] == "field mouse"
    assert ents("a lantern festival at night")[0]["count"] == 8


def test_round4_old_pier_strands():
    assert ents("an old fisherman on a pier")[0]["attrs"]["age"] == "old"
    assert "twisted" in ents("an old oak tree")[0]["attrs"]["cond"]
    assert parse("a fisherman on a pier", [])["place"] == "water"
    # shift 2: ropes / nets have a model now (strands family: a coil), so they are drawn again
    assert [e["concept"] for e in ents("two dogs playing tug of war with a rope")] == ["dog", "rope"]
    assert [e["concept"] for e in ents("an abacus on a desk")] == ["abacus"]


def test_round5_partof_pack_transitive():
    assert [e["concept"] for e in ents("a koala asleep in the fork of a eucalyptus tree")] == ["koala", "tree"]
    assert ents("a wolf howling with its pack under a full moon")[0]["count"] == 4
    s = parse("a snail racing a tortoise", [])
    assert (0, "toward", 1) in s["relations"]
    assert parse("two people walking a dog on a city street", [])["relations"] == []


def test_round5_fruit_tree_swans():
    e = ents("a plum tree with a bench")[0]
    assert e["concept"] == "tree" and e["attrs"]["fruit"]
    s = parse("three swans gliding under a stone bridge", [])
    assert s["entities"][0]["pose"] == "swimming" and s["place"] == "water"


def test_round6_holes_christmas_village():
    assert "torn" in ents("a sweater with holes in the elbows")[0]["attrs"]["cond"]
    assert ents("a chair carved out of a tree trunk")[0]["material"] == "wood"
    s = parse("a quiet snowy village at christmas with lights in the windows", [])
    assert s["place"] == "snow" and s["time"] == "sunset" and s["entities"][0]["concept"] == "house"
    assert parse("a cottage with lit windows at night", [])["time"] == "night"


def test_round7_critic():
    assert parse("a sign above a door that says NO DRAGONS ALLOWED", [])["entities"][0]["attrs"]["text"]["text"] == "NO DRAGONS ALLOWED"
    assert not any((e.get("attrs") or {}).get("text") for e in ents("a girl in a white shirt reading in her bedroom"))
    assert ents("a pumpkin carriage")[0]["concept"] == "carriage shaped like pumpkin"
    assert parse("two penguins sliding down an icy hill", [])["place"] == "snow"
    assert parse("a surfer riding a big wave", [])["place"] == "beach"
    assert [e["concept"] for e in ents("a sweater on a hanger")] == ["t shirt", "hanger"]
    assert ents("campers telling stories around a fire")[0]["concept"] == "person"


def test_shift2_strands_counts_bridges():
    from pydraw.registry import CONCEPTS
    from pydraw.understanding import parse as _p
    e = ents("a cat sleeps on a coil of rope")
    assert [x["concept"] for x in e] == ["cat", "rope"] and CONCEPTS["rope"]["open_vocab"]["family"] == "coil"
    assert "net" in [x["concept"] for x in ents("a fisherman mending nets on a pier")]
    s = _p("two kittens playing with a dozen balls of yarn", [])
    y = [x for x in s["entities"] if x["concept"] == "yarn"][0]
    assert y["count"] == 12 and y["attrs"].get("small_count") and CONCEPTS["yarn"]["open_vocab"]["family"] == "yarnball"
    assert ents("a crystal chandelier in a ballroom")[0]["concept"] == "chandelier"
    assert CONCEPTS[ents("a bird feeder in a garden")[0]["concept"]]["open_vocab"]["family"] == "feeder"
    assert ents("a frayed rope bridge over a canyon")[0]["attrs"]["bridge_kind"] == "rope"
    assert ents("two ducks on a wooden bridge")[1]["attrs"]["bridge_kind"] == "plank"


def test_shift2_figures_royal_frames_sharing():
    from pydraw.understanding import parse as _p
    assert [e["concept"] for e in ents("the last tree on earth")] == ["tree"]
    assert [e["concept"] for e in ents("the loneliest lighthouse in the world")] == ["lighthouse"]
    assert ents("a frog prince on a lily pad")[0]["concept"] == "frog"
    assert "island" not in [e["concept"] for e in ents("a pendant lamp above a kitchen island")]
    assert "castle" not in [e["concept"] for e in ents("a kid hiding under a blanket fort")]
    assert ents("a classroom with wooden floors") == []
    assert _p("a postcard of the eiffel tower", [])["frame"] == "postcard"
    assert ents("a postcard of the eiffel tower")[0]["concept"] == "eiffel tower"
    s = _p("a cat and a dog sharing a bowl of milk", [])
    assert (0, "next_to", 2) in s["relations"] and (1, "next_to", 2) in s["relations"]
    assert (0, "on", 2) in _p("a fox and a rabbit sharing a bench", [])["relations"]


def test_shift3_tethers_marbles_picnic_ice_hollow():
    from pydraw.registry import CONCEPTS
    from pydraw.understanding import parse as _p
    s = _p("a boat tied to a dock with a rope", [])
    assert [e["concept"] for e in s["entities"]] == ["boat", "marina"]
    assert s["entities"][0]["attrs"]["tether"] == {"to": 1, "kind": "rope"} and (0, "toward", 1) in s["relations"]
    assert ents("a dog on a leash tied to a lamppost")[0]["attrs"]["tether"]["kind"] == "leash"
    assert "tether" not in (ents("a balloon tied to a mailbox")[0].get("attrs") or {})
    s = _p("a boy playing marbles on the sidewalk", [])
    m = s["entities"][1]
    assert m["concept"] == "marble" and m["count"] == 5 and CONCEPTS["marble"]["open_vocab"]["family"] == "marble"
    assert s["entities"][0]["pose"] == "kneeling" and (0, "next_to", 1) in s["relations"]
    assert ents("three blue marbles")[0]["count"] == 3
    assert ents("a horse made of marble")[0]["concept"] == "horse"
    y = ents("a kitten with a ball of yarn")[1]
    assert y["concept"] == "yarn" and y["attrs"].get("small_count")
    s = _p("a family having a picnic on a picnic blanket", [])
    assert s["place"] == "field" and s["entities"][1]["concept"] == "picnic blanket"
    s = _p("a penguin sliding on the ice", [])
    assert [e["concept"] for e in s["entities"]] == ["penguin"] and s["place"] == "arctic"
    assert ents("an owl in a tree hole")[0]["attrs"]["hollow"]
