"""Dictionary reader (pydraw.gloss): the grammar on fixed strings, and the layer on a few real WordNet words."""
from pydraw import gloss


def test_region_colours_and_parts():
    F = gloss.read("a ruminant mammal with a dark chestnut coat and stripes on the hindquarters and upper legs")
    assert F["pat"][0] == "stripes"
    assert any(r == "body" for r, c in F["col"])
    F = gloss.read("common European chat with black plumage and a reddish-brown breast")
    regs = dict(F["col"])
    assert "body" in regs and "breast" in regs


def test_compounds_and_absence():
    F = gloss.read("crimson-and-grey songbird; red-breasted, long-tailed and tailless")
    assert len([1 for r, c in F["col"] if r is None]) == 2
    assert "breast" in dict(F["col"])
    assert "long" in F["parts"]["tail"] and "absent" in F["parts"]["tail"]


def test_not_descriptions():
    # proper names, colour nouns, alternatives, clauses about something else
    assert not gloss.read("valuable source of caviar; found in Black and Caspian seas")["col"]
    assert not gloss.read("bird that feeds on red ants")["col"]
    F = gloss.read("having fragrant yellow or sometimes purple flowers")
    assert len(F["col"]) == 1
    F = gloss.read("osage orange", src="name")
    assert not F["col"]


def test_layer_on_wordnet_words():
    from pydraw import CONCEPTS
    from pydraw.open_vocab import resolve
    for word, key in (("edelweiss", "setting"), ("wall creeper", "color"), ("avocet", "leg"), ("loggia", "columns")):
        r = resolve(word, CONCEPTS)
        assert r, word
        notes = CONCEPTS[r[0]]["open_vocab"]["gloss"]
        assert any(n.startswith(key + "=") for n in notes), (word, notes)
