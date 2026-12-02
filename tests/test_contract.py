"""wave 19 content lane: the prompt is a contract (pydraw/language.py contract(), understanding.py fixes, bench/contract.py)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pydraw.understanding import parse  # noqa: E402


def P(text, exp=None, monkeypatch=None):
    if monkeypatch is not None:
        monkeypatch.setenv("PYDRAW_EXP", exp or "")
    return parse(text, [])


def ents(s):
    return [(e["concept"], e.get("word"), e.get("count"), e.get("color")) for e in s["entities"]]


def test_3d_is_a_style_not_a_count(monkeypatch):
    s = P("a 3d render of a cat", "", monkeypatch)
    assert s["style"] is None and [e["count"] for e in s["entities"]] == [1] and not s["unknown"]
    s = P("a 3d render of a cat", "ct_3droute=1", monkeypatch)
    assert s["style"] == "smooth"
    assert [e["count"] for e in s["entities"]] == [1]
    s = P("a 3d render of a cat", "ct_3d=0", monkeypatch)
    assert s["entities"][0]["count"] == 3   # the old bug, kept reachable by the knob


def test_colour_binds_to_setting(monkeypatch):
    s = P("a blue sky with the sun and clouds over a meadow", "", monkeypatch)
    assert all(e["color"] != "blue" for e in s["entities"])
    assert s["setting_colors"]["sky"] == "blue"
    s = P("green mountains under white clouds", "", monkeypatch)
    assert s["setting_colors"]["mountains"] == "green"
    assert ents(s)[0][3] == "white"


def test_door_is_an_object(monkeypatch):
    s = P("an empty room at night with moonlight through a window and a door", "", monkeypatch)
    assert "door" in [e["concept"] for e in s["entities"]]
    assert s.get("empty") and s.get("light_through") == "window" and not s["unknown"]
    s = P("a dim empty living room with grey walls and a white door", "", monkeypatch)
    assert ("door", "door", 1, "white") in ents(s)
    assert "wall" not in [e["concept"] for e in s["entities"]] and s["setting_colors"]["walls"] == "gray"
    s = P("a house with a red door", "", monkeypatch)
    assert [e["concept"] for e in s["entities"]] == ["house"]   # a house's door stays its part


def test_small_boat_is_a_rowing_boat(monkeypatch):
    s = P("a fisherman in a small boat on a calm lake", "", monkeypatch)
    assert [e["word"] for e in s["entities"] if e["concept"] == "boat"] == ["rowboat"]
    assert s.get("calm")
    s = P("a small sailboat on a lake", "", monkeypatch)
    assert all(e["word"] != "rowboat" for e in s["entities"])


def test_contract_rules_off_by_default(monkeypatch):
    s = P("a foggy morning on a farm", "", monkeypatch)
    assert not s["entities"]
    s = P("a lighthouse in a storm", "", monkeypatch)
    assert not (s["entities"][0].get("attrs") or {}).get("lit")


def test_contract_rules_on(monkeypatch):
    s = P("a foggy morning on a farm", "ct_contract=1", monkeypatch)
    assert [e["concept"] for e in s["entities"]] == ["red barn"]
    s = P("a bedroom at night lit by a bedside lamp", "ct_contract=1", monkeypatch)
    assert "bed" in [e["concept"] for e in s["entities"]]
    assert s["entities"][0]["attrs"]["lit"]
    s = P("a lighthouse in a storm", "ct_contract=1", monkeypatch)
    assert s["entities"][0]["attrs"]["lit"]
    s = P("a mountain lake with mountains and a pine forest", "ct_contract=1", monkeypatch)
    assert s["place"] == "mountains" and [e["concept"] for e in s["entities"]] == ["pine"]
    s = P("a rainbow over a green valley after the rain", "ct_contract=1", monkeypatch)
    assert s.get("sun_out_of_frame") and s.get("weather") is None
    s = P("a foggy morning on a farm", "ct_contract=1,ct_key=0", monkeypatch)
    assert not s["entities"]


def test_checklist_reads_the_prompt():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))
    from contract import checklist
    w = checklist("a cat sleeping on a windowsill")
    assert ("cat", "sleeping", "cat") in w["poses"]
    assert not checklist("a girl flying a kite on a windy hill")["poses"]
    w = checklist("a bedroom at night lit by a bedside lamp")
    assert w["keys"] and w["lit"] == ["lamp"]
    w = checklist("a fisherman in a small boat on a calm lake")
    assert w["rowboat"]
