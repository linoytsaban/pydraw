"""wave 16 glyphs lane: LOD rows, mirrored grid-fit faces, occlusion-safe restamp."""
import os
from pydraw.canvas import Canvas
from pydraw.rig import glyphs


def _cv(skin=(230, 180, 150)):
    cv = Canvas(64, 64, bg=(120, 160, 220), ss=1)
    cv.cur_id = 3
    cv.set_part(glyphs.SKIN)
    cv.ellipse(32, 30, 9, 10, skin)
    cv.set_part(None)
    return cv


def test_lod_rows():
    assert glyphs.lod(12)["row"] == "A"
    assert glyphs.lod(60, 12)["row"] == "D"
    assert glyphs.lod(60, 6)["row"] == "B"         # a small head steps down: the symbol must fit (rule 1)
    assert glyphs.lod(60, 30)["row"] == "E"        # a big head steps up to the portrait drawing


def test_face_mirrored_and_restamped():
    os.environ["PYDRAW_EXP"] = "glyph=1"
    try:
        cv = _cv()
        row = glyphs.face(cv, 32, 30, 9, 7, 1, 70, expr=None, skin=(230, 180, 150), hair=(60, 40, 30))
        assert row and row["row"] in ("C", "D")
        g = cv.glyphs[0]
        eyes = sorted((x, y) for x, y, r, o, p in g["px"] if r in ("eye", "catch"))
        xs = sorted({x for x, y in eyes})
        assert xs[0] + xs[-1] == 2 * 32 - 1 or abs((xs[0] + xs[-1]) / 2 - (32 + 9 * .2 - .5)) <= 1   # symmetric pair
        # occlusion: something drawn over one eye after recording keeps it
        x0, y0 = eyes[0]
        cv.ids[y0][x0] = 9
        before = list(cv.px[y0][x0])
        glyphs.restamp(cv, [])
        assert list(cv.px[y0][x0]) == before
        x1, y1 = eyes[-1]
        assert sum(cv.px[y1][x1]) < sum((230, 180, 150))        # the other eye is darker than the skin
    finally:
        os.environ["PYDRAW_EXP"] = ""


def test_knob_off():
    os.environ["PYDRAW_EXP"] = "glyph=0"
    try:
        cv = _cv()
        assert glyphs.face(cv, 32, 30, 9, 7, 1, 70) is None
        assert getattr(cv, "glyphs", None) is None
    finally:
        os.environ["PYDRAW_EXP"] = ""


def test_expression_table_cmu():
    # the CMU "avoid" list: angry never raises the mouth corners, sad never opens the mouth, surprise never lowers the brows
    assert glyphs.EXPR["angry"]["mouth"] not in ("smile", "soft", "laugh")
    assert glyphs.EXPR["sad"]["mouth"] not in ("o", "laugh")
    assert glyphs.EXPR["surprised"]["brow_in"] <= 0 and glyphs.EXPR["surprised"]["brow_lift"] <= 0
    assert glyphs.EXPR["neutral"]["brow_in"] <= 0


def test_not_in_gbuffer_capture():
    from pydraw import canvas
    os.environ["PYDRAW_EXP"] = "glyph=1"
    canvas.CAPTURE[0] = True
    try:
        cv = _cv()
        assert glyphs.face(cv, 32, 30, 9, 7, 1, 70) is None
    finally:
        canvas.CAPTURE[0] = False
        os.environ["PYDRAW_EXP"] = ""
