"""figcritic (bench/figcritic, critic10 wave 18): metrics run on a synthetic portrait, missing features FAIL."""
import json
import os
import numpy as np
from PIL import Image, ImageDraw

from bench.figcritic import landmarks as LM
from bench.figcritic import metrics as MT
from bench.figcritic import cli

LMK = {"eye_a": [100, 120], "eye_b": [156, 120], "nose": [128, 150], "mouth": [128, 172], "chin": [128, 205],
       "crown": [128, 40], "face_a": [80, 150], "face_b": [176, 150]}


def face(eyes=True, mouth=True):
    im = Image.new("RGB", (256, 256), (200, 210, 230))
    d = ImageDraw.Draw(im)
    d.ellipse([60, 30, 196, 140], fill=(60, 40, 30))                 # hair
    d.ellipse([78, 70, 178, 210], fill=(235, 200, 170))              # face
    if eyes:
        for x in (100, 156):
            d.ellipse([x - 9, 113, x + 9, 127], fill=(30, 25, 30))
    if mouth:
        d.line([(114, 172), (142, 172)], fill=(120, 40, 40), width=3)
    return np.asarray(im, np.float32)


def test_tier2_runs_and_regions():
    st = MT.tier2(face(), LMK, None, "anime")
    assert "FAIL" not in st
    assert st["eye_a_rel"] > .5 and st["face_hair_dL"] > 20
    assert 0 <= st["skin_shadow_frac"] <= 1


def test_missing_landmark_fails():
    lm = dict(LMK, eye_b=None)
    assert "FAIL" in MT.tier2(face(), lm, None, "anime")
    assert "FAIL" in MT.tier1(face(), LMK, face(), lm)


def test_verify_catches_undrawn_eyes():
    ok, bad = LM.verify(face(), LMK), LM.verify(face(eyes=False), LMK)
    assert ok["eye_a"] > .5 and bad["eye_a"] < .1


def test_score_fails_placed_but_undrawn(tmp_path):
    p = str(tmp_path / "00.png")
    Image.fromarray(face(eyes=False).astype(np.uint8)).save(p)
    json.dump(LMK, open(p[:-4] + ".lm.json", "w"))
    rng = json.load(open(os.path.join(os.path.dirname(cli.__file__), "tier2_dev.json")))["anime"]["dev"]["ranges"]
    vmin = {"eye_a": .3, "eye_b": .3, "mouth": .2}
    st, lm, src, ver = cli.score_image(p, "anime", True, vmin)
    assert "FAIL" in st


def test_tier1_self_is_perfect():
    t = MT.tier1(face(), LMK, face(), LMK)
    assert t["val4_agree"] > .99 and t["landmark_err_H"] < .01 and t["squint_L1"] < .5


def test_pixel_block():
    from bench.figcritic.imgio import pixel_block
    a = np.random.default_rng(0).integers(0, 255, (32, 32, 3)).astype(np.float32)
    assert pixel_block(np.repeat(np.repeat(a, 3, 0), 3, 1)) == 3
