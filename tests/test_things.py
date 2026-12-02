"""wave 19 things lane: knobs default OFF, odd-count rule, pile-word scope (bug fix)."""
from pydraw import stilllife


def test_knobs_default_off():
    for k in ("th_ground", "th_table", "th_group", "th_board"):
        assert k in stilllife.TH_OFF_BY_DEFAULT
        assert stilllife.on_th(k) is (stilllife._EXP.get(k) not in (None, "0"))


def test_odd_group():
    P = {"text": "a jug and lemons on a table", "objects": [
        {"kind": "pitcher", "count": 1, "contents": None, "word": "jug"},
        {"kind": "lemon", "count": 2, "contents": None, "word": "lemons"}]}
    tr = []
    stilllife._odd_group(P, tr)
    assert P["objects"][1]["count"] == 3
    P = {"text": "two lemons and a jug", "objects": [{"kind": "lemon", "count": 2, "contents": None, "word": "lemons"}]}
    stilllife._odd_group(P, tr)
    assert P["objects"][0]["count"] == 2   # a number the prompt names is kept
    P = {"text": "a bowl of oranges", "objects": [{"kind": "bowl", "count": 1, "contents": {"kind": "orange"}, "word": "bowl"}]}
    stilllife._odd_group(P, tr)
    assert len(P["objects"]) == 2 and P["objects"][1]["count"] == 2


def test_pile_word_stops_at_and():
    from pydraw import plot
    im = plot("a stack of books and a candle on a desk", seed=0, size=64)
    assert not any("stack of candle" in t for t in im.trace)


def test_night_windows_off_is_noop():
    from pydraw import craft

    class CV:
        pass
    cv = CV()
    cv.ids = [[1] * 4 for _ in range(4)]
    cv.px = [[[0, 0, 0] for _ in range(4)] for _ in range(4)]
    hits = [(0, 0), (1, 0)]
    if not craft.on("th_windows"):
        assert craft.night_windows(cv, hits, []) == hits


def test_blobs():
    from pydraw import craft
    b = craft._blobs([(0, 0), (1, 1), (5, 5), (6, 5), (9, 0)])
    assert sorted(len(x) for x in b) == [1, 2, 2]
