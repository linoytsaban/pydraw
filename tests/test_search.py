"""pydraw3d.search: previews return buffers, the critic flags a hidden subject, the search fixes it."""


def test_critic_and_search():
    from pydraw3d.search import Searcher, critic, Ctx, classify, CLASSES
    import numpy as np
    assert CLASSES[int(classify(np.array([.8, .1, .1])))] == "red"
    assert CLASSES[int(classify(np.array([.1, .2, .8])))] == "blue"
    S = Searcher("a red cup to the left of a blue bowl")
    r = S.evaluate({})
    assert r is not None and not any(f.hard for f in r["findings"])
    S = Searcher("a cat behind a fence")
    base, best = S.run(evals=12)
    assert any(f.hard and f.term == "presence" for f in base["findings"])   # the default hides the cat
    assert best["score"] < base["score"]
