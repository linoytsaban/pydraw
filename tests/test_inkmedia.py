"""wave 15 ink lane: line / shape media route from style words and paint from the G-buffer"""
import numpy as np
from pydraw import plot
from pydraw.understanding import parse


def test_medium_words_are_not_objects():
    for p in ("a fox, pen and ink", "a fox, cross hatching", "a fox, editorial illustration", "a fox, lino print",
              "a fox, block print"):
        assert [e["concept"] for e in parse(p, [])["entities"]] == ["fox"], p


def test_media_route_and_render():
    for word, name in (("pen and ink", "ink"), ("line art", "lineart"), ("ink and wash", "lineandwash"),
                       ("comic book", "comicink"), ("manga", "manga"), 
                       ("linocut print", "linocut"), ("sumi e ink painting", "inkwash")):
        im = plot("a dog under a tree, " + word, size=96)
        assert any(("medium '%s'" % name) in t for t in im.trace), (word, im.trace[-3:])
        a = np.asarray(im.pixels, float)
        assert a.shape == (96, 96, 3) and a.std() > 5


def test_default_stays_pixel():
    im = plot("a dog under a tree", size=64)
    assert not any(t.startswith("gbuf: medium") for t in im.trace)


def test_flat_off_by_default_but_reachable():
    im = plot("a dog under a tree, flat vector illustration", size=64)
    assert not any("medium 'flat'" in t for t in im.trace)
    im = plot("a dog under a tree, flat vector illustration", size=64, style="flat")
    assert any("medium 'flat'" in t for t in im.trace)
