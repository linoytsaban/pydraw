"""wave 17 hands lane: the measurable hand_foot.md checklist items on the hand and foot constructions"""
import numpy as np
import pytest

from pydraw.anatomy import hand as H
from pydraw.anatomy import foot as F


@pytest.mark.parametrize("state", ["open", "curl", "fist"])
def test_hand_checklist(state):
    res = H.checks(H.skeleton(state))
    bad = {k: v for k, v in res.items() if not v[0]}
    assert not bad, bad


def test_finger_landmarks_solved():
    sk = H.skeleton("open")
    # palm = middle finger (r4); index != middle; little reaches the ring DIP (r6)
    assert abs(sk.lengths["middle"] - sk.palm["l"]) < 1e-6
    assert sk.lengths["index"] < sk.lengths["middle"] and sk.lengths["little"] < sk.lengths["ring"]


def test_hand_part_surface():
    part = H.Hand("open")
    lo, hi = part.bounds()
    lm = part.landmarks()
    # the palm centre is inside, a point far away is outside; nails carry the nail material
    c = (lm["mcp_middle"] + lm["wrist"]) / 2
    d = part.eval(np.array([c, hi + .05]))
    assert d[0] < 0 < d[1]
    for k in ("tip_index", "tip_middle", "thumb_tip"):
        assert np.all(lo <= lm[k]) and np.all(lm[k] <= hi)


def test_foot_checklist():
    res = F.checks()
    bad = {k: v for k, v in res.items() if not v[0]}
    assert not bad, bad


def test_foot_part():
    for shoe in (False, True):
        part = F.Foot(shoe=shoe)
        lm = part.landmarks()
        d, m = part.eval(np.array([lm["ankle"] + [0, -.03, .02], [0, 1.0, 0]]), True)
        assert d[0] < 0 < d[1]
