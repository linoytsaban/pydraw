"""wave 16 tetrapod: the research rules (docs/research16/animals.md) asserted on the rig itself."""
import numpy as np
from pydraw.rig import creature as C, silhouette as SI


def test_horse_head_units_rule7():
    S = C.species_row("horse")
    m = C.measure(C.build(S, "stand"))
    u = S["head_len"]
    assert abs(m["body"] / m["withers"] - 1) < .08            # the body fits a square
    assert .85 < m["girth"] / u < 1.25                          # girth depth ~ 1 head
    assert .85 < m["hock"] / u < 1.2                            # ground to hock ~ 1 head
    assert m["hock"] > m["carpus"]                              # hock just above the front knee
    assert abs(m["elbow"] - m["stifle"]) < .15 * u              # elbow and stifle line up
    assert m["buttock"] > m["shoulder"]                         # buttock above the shoulder joint


def test_lightning_bolt_hind_leg_rule5():
    for name in ("dog", "cat", "horse"):
        B = C.build(C.species_row(name), "stand")
        j = B.legs["hn"].j
        dz = [j[i + 1][2] - j[i][2] for i in range(3)]
        assert dz[0] > 0 and dz[1] < 0 and dz[2] > 0, (name, dz)   # hip->stifle fwd, stifle->hock back, hock->fetlock fwd


def test_walk_never_airborne_rule9():
    S = C.species_row("horse")
    for i in range(32):
        B = C.build(S, "walk", i / 32)
        assert len(B.P["stance"]) >= 2


def test_trot_diagonal_pairs_rule10():
    S = C.species_row("dog")
    for i in range(32):
        st = C.build(S, "trot", i / 32).P["stance"]
        assert ("hn" in st) == ("ff" in st) and ("hf" in st) == ("fn" in st)


def test_no_flying_gallop_for_horses_rule13():
    S = C.species_row("horse")
    t, yaw, _ = C.choose_view(S, "gallop")
    B = C.build(S, "gallop", t)
    ok, _ = C.frame_ok(S, "gallop", B.P, B)
    assert ok
    hr = B.legs["fn"].hr
    fore_out = all(B.legs[k].j[-1][2] - B.legs[k].j[0][2] > .22 * hr for k in ("fn", "ff"))
    hind_out = all(B.legs[k].j[-1][2] - B.legs[k].j[0][2] < -.32 * hr for k in ("hn", "hf"))
    # rule 13: never all four stretched IN THE AIR; a stretched frame must be the single-hind push-off
    assert not (fore_out and hind_out) or len(B.P["stance"]) == 1


def test_silhouette_counts_legs_rule15():
    S = C.species_row("dog")
    t, yaw, _ = C.choose_view(S, "stand", yaws=(58, 66, 74))
    B = C.build(S, "stand", t)
    cam = C._cam(yaw, 1, 9, 1.0, (0, 0))
    M, L, info = SI.mask(B.prims, cam)
    sc = SI.score(M, L, info, cam)
    assert max(sc["legs"]) >= 3 and sc["head"] > .5


def test_flap_cycle_rule21():
    from pydraw.rig import bird
    sp = [bird.flap_state(i / 100)[1] for i in range(100)]
    el = [bird.flap_state(i / 100)[0] for i in range(100)]
    assert min(sp[:58]) == 1.0                       # downstroke fully spread
    assert abs(min(sp) - .4) < .02                   # upstroke folds to .4
    assert el[0] > 30 and min(el) < -25              # top-back to front-down
    assert sum(1 for s in sp if s == 1.0) > 50       # the downstroke is the longer half
