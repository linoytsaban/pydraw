"""Faces and hands at the size they are drawn (wave 16, glyphs lane; docs/research16/hands_faces_pixel.md).

Pixel artists do not shrink a realistic face: below a size they switch to a SYMBOL that fits the grid (pixnote, Slynyrd
PB22, Tuts+ 28 px tutorial; research rule 1). This module is that level-of-detail table plus the "font hinting" of it:
- lod(): rows keyed by on-screen figure height, each with its own eye / mouth / brow / hand symbol (rule 1);
- the feature positions come from the Slynyrd / Loomis proportions (rule 2), are rounded ONCE to the native grid and the
  near half is mirrored to the far half, so the face is exactly symmetric (idea 5: a 1 px eye error changes the expression);
- one expression table (rule 3, the CMU cartoon-emotion do / avoid list) drives every row; the neutral default is friendly
  (brows level or raised, mouth corners +1 px, never a lowered brow or a flat compressed mouth);
- face light (rule 4): tiny eyes are a colour ~15% darker than the skin (no black holes), a catchlight on the lit side from
  the 48 px row, and a fill floor: no face pixel keeps the darkest skin step (no brow-ridge / socket shadow = no stern face);
- hands (rule 6 + figures.md 20): end pixel / 1 px mitt / 2x2 mitt / palm + thumb, in the skin colour, so a hand is not lost
  inside the sleeve outline.
The drawers RECORD a glyph while drawing (face(), hand()); restamp() writes them after pixelart.finish on the final grid,
coloured from the finished skin under them, so the cel bands / orphan cleanup / palette cap cannot eat a 2x2 eye (the same
reason writing is restamped). Pixel only; knob glyph (default on; PYDRAW_EXP glyph=0 off), sub-knobs glyph_hand, glyph_fill,
glyph_catch, glyph_eexpr (on), glyph_heads, glyph_efill, glyph_selout, ggest (off).
"""
import math
from . import knob, knobf

SKIN, FACE, HAIR, HAT, PROP, ARM, TOP, COAT = 14, 100, 1, 11, 9, 15, 2, 8
MOUTH = ("lip", "lip_soft", "lip_dark", "open", "teeth")

# ---- rule 1: the level-of-detail table. (row, max figure height px, heads tall the guides use at that size, symbols)
# Our figures keep their own head size (the body canon is form's), so the SYMBOL is also fitted to the head actually drawn:
# a row never draws a feature smaller than its symbol - it steps down to the next row's symbol instead.
ROWS = [
    # row  fig_h  heads  head_h>=  eye (w, h)  gap  mouth  brows  catch  hand
    ("A", 16, 2.5, 0, (1, 1), 1, 0, 0, 0, "end"),
    ("B", 26, 3.0, 4.5, (1, 1), 1, 1, 0, 0, "mitt1"),
    ("C", 44, 3.5, 7.5, (1, 2), 2, 2, 1, 0, "mitt2"),
    ("D", 90, 5.0, 10.5, (2, 2), 2, 3, 1, 1, "palm"),
    ("D2", 140, 6.0, 15.5, (2, 3), 3, 4, 1, 1, "palm"),
    ("E", 1e9, 6.5, 22.0, None, 0, 0, 0, 0, "built"),
]


def on(cv=None):
    """glyphs are pixel-grid symbols: never while a G-buffer is captured for the media (watercolour, ink...), which paint the
    portrait-row features from the buffers and have no restamp (a symbol there would be a sticker - critic8 16:30)"""
    from ..canvas import CAPTURE
    return knob("glyph", "1") and not CAPTURE[0]   # default ON (critic8 17:13: BETTER - SHIP)


def lod(fig_h, head_h=None):
    """the row for a figure fig_h px tall whose head is head_h px tall (rule 1: switch symbol, never shrink geometry)"""
    i = 0
    while i < len(ROWS) - 1 and fig_h > ROWS[i][1]:
        i += 1
    if head_h is not None:
        while i > 0 and head_h < ROWS[i][3]:
            i -= 1
        while i < len(ROWS) - 1 and head_h >= ROWS[i + 1][3]:   # a big head on a short (sitting) figure
            i += 1
    r = ROWS[i]
    return dict(row=r[0], heads=r[2], eye=r[4], gap=r[5], mouth=r[6], brows=r[7], catch=r[8], hand=r[9], i=i)


def head_k(fig_h, heads_now=6.1):
    """rule 1 (pixnote / Slynyrd PB22: small sprites need bigger heads, "realistic proportions at that scale give a stick
    figure"): the head enlargement of the old drawer's adult figure for its size, as a factor on its head radius. The table's
    3-4 heads at 30-40 px is chibi; we go part of the way (critic8 16:30: the LOD heads only below row D, the age / build canon
    above): 4.6 heads at <= 30 px, 5.2 at 60, 5.8 at 100, the canon (6.1) from 140 px. Knob glyph_heads (default 0)."""
    if not knob("glyph_heads", "0"):
        return 1.0
    pts = [(30, 4.6), (60, 5.2), (100, 5.8), (140, heads_now)]
    if fig_h <= pts[0][0]:
        t = pts[0][1]
    elif fig_h >= pts[-1][0]:
        t = heads_now
    else:
        for (a, ha), (b, hb) in zip(pts, pts[1:]):
            if a <= fig_h <= b:
                t = ha + (hb - ha) * (fig_h - a) / (b - a)
                break
    return max(1.0, heads_now / t)


# ---- rule 3: the CMU do / avoid table as parameters. brow_in / brow_out: px down (+) or up (-) at the inner / outer brow end;
# brow_lift: whole brow up; mouth: shape; eye: open / wide / closed / happy (^ ^); tear.
EXPR = {
    "neutral": dict(brow_in=0, brow_out=0, brow_lift=0, mouth="soft", eye="open"),        # friendly: level brows, corners +1
    "happy": dict(brow_in=0, brow_out=0, brow_lift=-1, mouth="smile", eye="open"),        # grin; brows lifted, never lowered
    "laughing": dict(brow_in=0, brow_out=0, brow_lift=-1, mouth="laugh", eye="happy"),    # eyes as downward curves ^ ^
    "sad": dict(brow_in=-1, brow_out=1, brow_lift=0, mouth="frown", eye="open"),          # inner ends up, frown, no open mouth
    "crying": dict(brow_in=-1, brow_out=1, brow_lift=0, mouth="frown", eye="open", tear=True),   # tears: the strongest cue
    "angry": dict(brow_in=1, brow_out=-1, brow_lift=0, mouth="clench", eye="open"),       # inner ends down + together, no grin
    "scared": dict(brow_in=-1, brow_out=0, brow_lift=-1, mouth="ofrown", eye="wide"),     # eyes wide + frown, no nervous smile
    "surprised": dict(brow_in=0, brow_out=0, brow_lift=-1, mouth="o", eye="wide"),        # brows up WITHOUT frown, mouth open
    "shouting": dict(brow_in=1, brow_out=-1, brow_lift=0, mouth="o", eye="open"),
    "disgusted": dict(brow_in=0, brow_out=0, brow_lift=0, brow_asym=1, mouth="frown", eye="open"),   # one brow up one down
    "sleepy": dict(brow_in=0, brow_out=0, brow_lift=0, mouth="flat", eye="closed"),
    "asleep": dict(brow_in=0, brow_out=0, brow_lift=0, mouth="flat", eye="closed"),
    "winking": dict(brow_in=0, brow_out=0, brow_lift=-1, mouth="smile", eye="wink"),
}
ALIAS = {"smiling": "happy", "joyful": "happy", "cheerful": "happy", "grinning": "happy", "fearful": "scared",
         "afraid": "scared", "frightened": "scared", "shocked": "surprised", "astonished": "surprised", "furious": "angry",
         "mad": "angry", "grumpy": "angry", "unhappy": "sad", "disgust": "disgusted", "tired": "sleepy", "wink": "winking"}


def expr_params(expr):
    e = ALIAS.get(expr, expr) if expr else "neutral"
    return e if e in EXPR else "neutral", EXPR.get(e, EXPR["neutral"])


def _glist(cv):
    g = getattr(cv, "glyphs", None)
    if g is None:
        g = cv.glyphs = []
    return g


def _owner(cv, x, y):
    if 0 <= x < cv.w and 0 <= y < cv.h:
        p = cv.part[y][x] if getattr(cv, "part", None) is not None else SKIN
        return cv.ids[y][x], p
    return None, None


# ---- rule 2 + idea 5: positions from proportions, rounded once, mirrored
def _layout_face(cx, hy, ry, rx, row, ey=None, my=None):
    """integer pixel layout of one face. cx = face centre line x (3/4 shift already applied), hy = head centre y; the rig
    passes its projected eye line / mouth y (a bowed head slides them down)."""
    ew, eh = row["eye"]
    gap = row["gap"]
    if row["row"] == "C" and 2 * rx < 9:
        gap = 1          # a narrow head: one pixel between the eyes (Tuts+ 28 px figure; pixnote "1 px gap")
    # chibi rows put the eyes at .55-.6 of the head height from the top (Clip Studio); bigger rows at the middle (Slynyrd)
    ke = {"A": .2, "B": .2, "C": .18, "D": .12, "D2": .08}.get(row["row"], .12)
    my_in = my
    if ey is None:
        ey = hy + ry * ke
    total = 2 * ew + gap
    x0 = int(math.floor(cx - total / 2 + .5))
    y0 = int(math.floor(ey - eh / 2 + .5))
    eyes = [(x0, y0), (x0 + ew + gap, y0)]           # left eye; the right one is its mirror about the pair's centre
    axis2 = 2 * x0 + total                           # 2 x the mirror axis (integer: x' = axis2 - 1 - x)
    # nose bottom half-way eyes -> chin, mouth .4 of the way nose -> chin (Slynyrd PB17); the chin at hy + ry
    chin = hy + ry * .98
    ny = ey + .5 * (chin - ey)
    my = ny + .4 * (chin - ny)
    if my_in is not None:
        my = my_in
    if row["row"] in ("D", "D2"):
        # the 3/4 jaw tapers and the finish trims the chin: a mouth at the Slynyrd .4 point sat ON the chin line (an
        # angry farmer's clenched mouth read as a jaw); our heads' mouth line is at .6 of the half-height (people._face)
        my = min(my, hy + ry * .58)
    if row["row"] in ("B", "C"):
        my = min(my, y0 + eh + max(1, int(ry * .3)))   # chibi rows: the mouth sits close under the eyes (Clip Studio)
    my = int(math.floor(my + .5))
    return dict(eyes=eyes, ew=ew, eh=eh, axis2=axis2, my=my, ny=int(math.floor(ny + .5)), x0=x0, total=total)


def _mirror(axis2, pts):
    return [(axis2 - 1 - x, y, r) for x, y, r in pts]


def face(cv, hx, hy, rx, ry, f, fig_h, expr=None, cx=None, skin=None, hair=None, eye_c=None, old=False, fem=False,
         child=False, light_dx=None, ey=None, my=None, near_only=False):
    """record the face glyph of one head (old drawer or rig). Returns the row dict when the glyph draws the features (the
    caller then skips its own marks), None when the caller keeps its portrait drawing (row E) or the glyph is off."""
    if not on() or getattr(cv, "ss", 1) != 1:
        return None
    row = lod(fig_h, 2 * ry)
    if row["row"] == "E":
        if knob("glyph_efill", "0"):
            # the portrait row keeps its drawing, but its finished skin still gets the face-light fill floor (rule 4)
            oid, part = _owner(cv, int(hx), int(hy + ry * .3))
            if oid and part in (SKIN, FACE):
                _glist(cv).append(dict(kind="face", efill=True, px=[(-1, -1, "none", oid, part)], row="E", box=(hx, hy, rx, ry),
                                       expr=None, skin=skin, hair=hair, eye_c=eye_c, lit=1 if (getattr(cv, "light_dx", 0) or 0) >= 0 else -1, child=child))
        return None
    ename, E = expr_params(expr)
    if cx is None:
        cx = hx + f * rx * .2
    Lt = _layout_face(cx, hy, ry, rx, row, ey, my)
    ew, eh, axis2 = Lt["ew"], Lt["eh"], Lt["axis2"]
    ldx = light_dx if light_dx is not None else (getattr(cv, "light_dx", 0) or 0)
    lit = 1 if ldx >= 0 else -1
    P = []        # (x, y, role) for the LEFT half + centre; mirrored below
    ex, ey = Lt["eyes"][0]
    R = row["row"]
    # eyes
    eye = E["eye"]
    dark = skin is not None and _lum(skin) < 115
    top = ey                                         # the first row of the dark eye (D2: under a 1 px lid line)
    if R == "A":
        P.append((ex, ey, "eye_t"))
    elif eye in ("closed", "wink"):
        for i in range(ew):
            P.append((ex + i, ey + eh - 1, "lid"))
    elif eye == "happy":
        # laughing eyes as arches (CMU: "^ ^"): the top row plus the outer leg
        P += [(ex + i, ey, "lid") for i in range(ew)]
        if ew >= 2 and eh >= 2:
            P.append((ex, ey + 1, "lid"))
    else:
        if R == "D2":
            # the upper lid: a 1 px line over the eye, running 1 px past its outer corner (an eye shape, not a block)
            P += [(ex - 1 + i, ey, "lid") for i in range(ew + 1)]
            top = ey + 1
        for j in range(top - ey, eh):
            for i in range(ew):
                role = "eye_t" if R == "B" else "eye"
                if dark and R != "B" and j == top - ey and i == 0 and not (row["catch"] and fig_h >= 48):
                    role = "white"   # dark skin: a pale sclera pixel at the outer top keeps the eye readable
                P.append((ex + i, ey + j, role))
        if eye == "wide" and R not in ("A", "B"):
            # wide eyes: a white rim above (CMU: eyes wide for fear / surprise)
            for i in range(ew):
                P.append((ex + i, ey - 1, "white"))
    # brows (rows C+; at C only when the expression needs them - a small dark bar over a dot reads as a frown)
    if row["brows"] and (R != "C" or ename not in ("neutral", "happy", "sleepy", "asleep")):
        # keep a 1 px gap above the eye at the lowest brow pixel (a brow touching the eye reads as a bigger eye)
        by = ey - 2 - max(0, E["brow_in"], E["brow_out"]) + E["brow_lift"] - (1 if eye == "wide" and R not in ("A", "B") else 0)
        bw = max(2, ew)
        if R in ("D", "D2") and E["brow_in"] != E["brow_out"]:
            bw = 3          # a slanted brow needs 3 px to read as a slant (critic8 17:13: the angry chef was not yet angry)
        if bw == 2:
            # 2 px brow: the inner pixel (toward the centre line) takes brow_in, the outer brow_out
            bx_out, bx_in = ex - (1 if ew == 1 else 0), ex + ew - 1
            if ew == 1:
                bx_out, bx_in = ex - 1, ex
            P += [(bx_out, by + max(-1, min(1, E["brow_out"])), "brow"), (bx_in, by + E["brow_in"], "brow")]
        else:
            for i in range(bw):
                t = i / (bw - 1)
                dy = round((1 - t) * E["brow_out"] + t * E["brow_in"])
                P.append((ex - 1 + i, by + dy, "brow"))
    # mouth: symmetric about the eye-pair axis (its width takes the parity of the axis)
    mw = row["mouth"]
    my = Lt["my"]
    M = []
    m = E["mouth"]
    if m == "soft" and old:
        m = "warm"      # research 2 (age table): an elderly face reads stern unless the mouth curves up on purpose
    if R == "A":
        mw = 0
    if R == "B":
        mw = 1 if m in ("o", "laugh", "frown", "smile") else 0
    if mw:
        if m == "o" and ename == "shouting" and R in ("D", "D2"):
            # shouting (critic8 17:39, angry chef at 60 px): a wide open dark mouth, the upper teeth showing at D2
            xs = _span(axis2, 3 if R == "D" else 4)
            M = [(xx, my - 1, "teeth" if R == "D2" and 0 < k < len(xs) - 1 else "open") for k, xx in enumerate(xs)]
            M += [(xx, my, "open") for xx in xs[1:-1]]     # 2 rows: the 3/4 chin below is often trimmed by the finish
        elif m == "clench" and R in ("D", "D2"):
            # angry (CMU "teeth clenched"): a flat dark bar over a row of teeth, never a corner up
            xs = _span(axis2, 3 if R == "D" else 4)
            M = [(xx, my - 1, "lip_dark") for xx in xs] + [(xx, my, "teeth" if 0 < k < len(xs) - 1 else "lip_dark")
                                                           for k, xx in enumerate(xs)]
        elif m == "o" and ename == "shouting" and R == "C":
            # shouting at row C (critic8 18:06: the 60 px angry chef lands here): a 2 x 2 open dark mouth
            M = [(xx, my + j, "open") for xx in _span(axis2, 2) for j in range(2)]
        elif m == "clench" and R == "C":
            M = [(xx, my, "lip_dark") for xx in _span(axis2, 3)]
        elif m in ("o", "ofrown"):
            w_ = 1 if R in ("B", "C") else 2
            h_ = 1 if R == "B" else 2
            M = [(xx, my + j, "open") for xx in _span(axis2, w_) for j in range(h_)]
        elif m == "laugh":
            w_ = max(2, mw)
            xs = _span(axis2, w_ + (0 if R in ("C",) else 1))
            M = [(xx, my, "teeth" if R == "D2" else "open") for xx in xs] + [(xx, my + 1, "open") for xx in xs[1:-1] or xs]
        else:
            w_ = mw + (1 if m == "smile" and R != "C" or m == "frown" and R == "C" else 0)
            xs = _span(axis2, max(2, w_))
            if m == "smile" and R in ("C", "D", "D2") and len(xs) >= 3:
                # CMU: happy = a grin. Below the portrait rows a closed 1 px smile is too faint to read: corners up, an open
                # dark mouth between them
                M = [(xs[0], my - 1, "lip_dark"), (xs[-1], my - 1, "lip_dark")] + [(xx, my, "open") for xx in xs[1:-1]]
                xs = []
            n = len(xs)
            for k, xx in enumerate(xs if xs else ()):
                corner = k in (0, n - 1) and n >= 3
                if m in ("soft", "smile", "warm") and corner:
                    M.append((xx, my - 1, "lip_soft" if m == "soft" else "lip"))
                elif m in ("frown",) and corner:
                    M.append((xx, my + 1, "lip_dark" if R == "C" else "lip"))
                else:
                    M.append((xx, my, "lip_dark" if m == "clench" or (R == "C" and m == "frown")
                              else ("lip_soft" if m in ("flat",) else "lip")))
            if m == "soft" and n == 2 and xs:
                M = [(xx, my, "lip_soft") for xx in xs]
    # tear (crying): under the outer corner of the near-light eye
    if E.get("tear") and R not in ("A", "B"):
        P.append((ex, ey + eh, "tear"))
    # catchlight (rule 4: from the 48 px row up): the top pixel of the eye on the lit side
    catch = row["catch"] and fig_h >= 48 and eye in ("open", "wide") and knob("glyph_catch")
    # nose: one shadow pixel on the side away from the light (D2 only)
    if R == "D2":
        M.append(((axis2 // 2) - (1 if lit > 0 else 0) + (0 if lit > 0 else 0), Lt["ny"], "nose"))
    # mirror the left half -> the face is exactly symmetric (disgust breaks it on purpose)
    Pm = _mirror(axis2, P)
    if E.get("brow_asym"):
        Pm = [(x, y - 1 if r == "brow" else y, r) for x, y, r in Pm]
    if ename == "winking":
        Pm = [(x, y, r) for x, y, r in Pm if r != "lid"] + [(x, y, "eye") for x, y in _eye_px(axis2, ex, ey, ew, eh)]
    if catch:
        for e0 in (ex, axis2 - 1 - (ex + ew - 1)):
            cxp = e0 + (ew - 1 if lit > 0 else 0)
            P = [(x, y, "catch" if (x == cxp and y == top and r in ("eye", "white")) else r) for x, y, r in P]
            Pm = [(x, y, "catch" if (x == cxp and y == top and r in ("eye", "white")) else r) for x, y, r in Pm]
    if near_only:
        # a strongly turned head (rig): only the eye on the facing side (a far eye past the cheek reads as a third eye),
        # put where the camera projects it (near_only = its screen x)
        keep = P if f < 0 else Pm
        exs = [x for x, y, r in keep if r in ("eye", "eye_t", "lid", "white", "catch")]
        if exs and not isinstance(near_only, bool):
            dx = int(math.floor(near_only - (min(exs) + max(exs) + 1) / 2 + .5))
            keep = [(x + dx, y, r) for x, y, r in keep]
        P, Pm = keep, []
    pts = P + Pm + M
    # occlusion record: the owner (object id) at each glyph pixel now; restamp only where it is still the same skin
    own = []
    for x, y, r in pts:
        oid, part = _owner(cv, x, y)
        if oid is None or part not in (SKIN, FACE) or not oid:
            continue
        own.append((x, y, r, oid, part))
    if not own:
        return row
    _glist(cv).append(dict(kind="face", px=own, row=R, box=(hx, hy, rx, ry), expr=ename, skin=skin, hair=hair,
                           eye_c=eye_c, lit=lit, child=child))
    return row


def face_e(cv, hx, hy, rx, ry, f, skin, hair, expr, eyes=None):
    """row E (the portrait drawing): the CMU cues its expression overlay lacks (critic8 17:13: h1 laughing needs squinting
    eyes, h2 crying the inner brow up). eyes = [(x, y, half width, half height, inner direction)] (default: people._face's
    geometry). In the pixel path the cues are grid stamps written by the restamp (drawn before the finish they re-shaded the
    whole skin band: a laughing rig face went white); in the G-buffer media they are vectors."""
    if not knob("glyph", "1") or not knob("glyph_eexpr"):
        return
    ename, E = expr_params(expr)
    if ename not in ("laughing", "sad", "crying", "scared"):
        return
    if eyes is None:
        fx, ey = hx + f * rx * .2, hy + ry * .14
        eyes = [(fx + f * e * rx * k, ey, rx * .17 * sz, ry * .12, -f * e) for e, k, sz in ((1, .34, 1.0), (-1, .36, .86))]
    dark = (38, 26, 24)
    browc = tuple(v * .62 for v in hair) if sum(hair) < 560 else (150, 145, 145)
    lw = max(.55, ry * .035)
    covers, lines = [], []
    for ex, ey, ew, eh, inn in eyes:
        if ename == "laughing":
            # eyes as downward curves (^ ^): the open eye covered by the lid skin, an arch over it
            covers.append((ex, ey, ew * 1.25, eh * 1.25))
            pts = [(ex - ew * 1.05, ey + eh * .45), (ex - ew * .45, ey - eh * .45), (ex + ew * .45, ey - eh * .45),
                   (ex + ew * 1.05, ey + eh * .45)]
            lines += [(a, b, lw, "lid") for a, b in zip(pts, pts[1:])]
        else:
            # inner brow end raised (sad / crying / fear): a straight brow rising toward the nose, over the old arch
            inner, outer, by = ex + inn * ew * 1.05, ex - inn * ew * 1.1, ey - eh * 2.1
            lines.append(((outer, by + eh * .2), (inner, by - eh * .9), max(.6, ry * .055), "brow"))
    if not on() or getattr(cv, "ss", 1) != 1:
        for cx_, cy_, a_, b_ in covers:
            cv.ellipse(cx_, cy_, a_, b_, skin)
        for a, b, w, r in lines:
            cv.capsule(a[0], a[1], b[0], b[1], w, dark if r == "lid" else browc)
        return
    erase, pts = [], {}
    for cx_, cy_, a_, b_ in covers:
        for y in range(int(cy_ - b_) - 1, int(cy_ + b_) + 2):
            for x in range(int(cx_ - a_) - 1, int(cx_ + a_) + 2):
                if ((x + .5 - cx_) / a_) ** 2 + ((y + .5 - cy_) / b_) ** 2 <= 1:
                    erase.append((x, y))
    for (ax, ay), (bx, by), w, r in lines:
        for y in range(int(min(ay, by) - w) - 1, int(max(ay, by) + w) + 2):
            for x in range(int(min(ax, bx) - w) - 1, int(max(ax, bx) + w) + 2):
                px_, py_ = x + .5, y + .5
                dx, dy = bx - ax, by - ay
                t = max(0.0, min(1.0, ((px_ - ax) * dx + (py_ - ay) * dy) / max(1e-9, dx * dx + dy * dy)))
                if math.hypot(px_ - ax - t * dx, py_ - ay - t * dy) <= max(.6, w):
                    pts[(x, y)] = r
    own = []
    for (x, y), r in pts.items():
        oid, part = _owner(cv, x, y)
        if oid and part in (SKIN, FACE):
            own.append((x, y, r, oid, part))
    era = [(x, y) for x, y in erase if _owner(cv, x, y)[1] in (SKIN, FACE)]
    if own:
        _glist(cv).append(dict(kind="face", px=own, row="E", box=(hx, hy, rx, ry), expr=ename, skin=skin, hair=hair,
                               eye_c=None, lit=1, child=False, erase=era))


def _eye_px(axis2, ex, ey, ew, eh):
    out = []
    for j in range(eh):
        for i in range(ew):
            out.append((axis2 - 1 - (ex + i), ey + j))
    return out


def _span(axis2, w):
    """w integer pixel columns centred on the mirror axis (axis2 = 2 x axis); for a parity mismatch the extra pixel goes right"""
    c = axis2 / 2.0
    x0 = int(math.floor(c - w / 2 + .5))
    return list(range(x0, x0 + w))


def hand(cv, x, y, fig_h, ar=None, col=None, up=(0, -1), front=1, kind=None):
    """record a hand glyph at the hand centre (rule 6 + figures.md 20). Returns the row dict when the glyph draws the hand
    (rows A-D), None when the caller's built hand stays (row E) or the knob is off."""
    if not on() or not knob("glyph_hand") or getattr(cv, "ss", 1) != 1:
        return None
    row = lod(fig_h)
    if row["hand"] == "built":
        return None
    xi, yi = int(math.floor(x)), int(math.floor(y))
    k = row["hand"]
    pts = [(xi, yi, "hand")]
    if k == "mitt2":
        pts = [(xi, yi, "hand"), (xi + 1, yi, "hand"), (xi, yi + 1, "hand_sh"), (xi + 1, yi + 1, "hand_sh")]
        pts = [(px - (1 if x - xi < .5 else 0), py - (1 if y - yi < .5 else 0), r) for px, py, r in pts]
    elif k == "palm":
        x0, y0 = int(math.floor(x - .5)), int(math.floor(y - .5))
        pts = [(x0, y0, "hand"), (x0 + 1, y0, "hand"), (x0, y0 + 1, "hand_sh"), (x0 + 1, y0 + 1, "hand_sh")]
        # the thumb: one pixel on the front edge, toward "up" (the thumb wedge rides the top of the palm box)
        tx = x0 + (2 if front > 0 else -1)
        pts.append((tx, y0, "hand"))
    own = []
    oid0 = None
    for px, py, r in pts:
        oid, part = _owner(cv, px, py)
        if oid and part == SKIN:
            oid0 = oid
    for px, py, r in pts:
        oid, part = _owner(cv, px, py)
        if oid and part == SKIN:
            own.append((px, py, r, oid, part))
        elif oid0 is not None and oid == 0 and r == "hand" and k == "palm":
            # the thumb / palm edge may stand out of the silhouette (into the background only) - a hand that only
            # recolours the sleeve end never reads as a hand
            own.append((px, py, r, 0, part, oid0))
    if own:
        _glist(cv).append(dict(kind="hand", px=own, row=row["row"], col=col))
    return row


def grip(cv, L, inst, hand_pt, ar, skin, oid, part, f):
    """figures.md 20 + rule 6 (hands explain the pose; Proko: grouped fingers = ONE mitten): a hand that holds a thing wraps
    its fingers round the grip IN FRONT of it. The held thing is drawn after the person (compose places it in the hand), so
    the finger mitten is drawn after it (the host's after_riders hook) in the person's skin and id: the hand reads ON the
    prop instead of the prop swallowing the hand (critic8 HERO16: "mug with no hands"). Knob glyph_grip (under glyph)."""
    if not knob("glyph", "1") or not knob("glyph_grip", "0"):
        return
    hx, hy = hand_pt
    prev = inst.__dict__.get("after_riders")

    def _fingers():
        if prev:
            prev()
        from ..shading import lit_ellipse, lit_capsule
        old_id, old_part = cv.cur_id, cv.cur_part
        cv.cur_id = oid
        cv.set_part(part)
        r = max(.6, ar)
        # the four fingers as one mitten across the grip (a little below the palm centre), the thumb over the top
        lit_ellipse(cv, L, hx + f * r * .15, hy + r * .35, r * 1.05, r * .62, skin)
        if r >= 1.6:
            lit_capsule(cv, L, hx - f * r * .55, hy - r * .25, hx + f * r * .45, hy - r * .45, max(.5, r * .3), skin)
            if r >= 2.6:   # the finger splits only once the mitten is big enough (rule 6: mitten first)
                for k in (-.35, .3):
                    cv.capsule(hx + f * r * k, hy + r * .05, hx + f * r * k, hy + r * .75, max(.45, r * .06),
                               tuple(v * .8 for v in skin), alpha=.7)
        cv.cur_id = old_id
        cv.set_part(old_part)
    inst.after_riders = _fingers


def paw(cv, x, y, w, kind="paw", parts=(205, 206)):
    """record a paw / hoof glyph (for the tetrapod lane: call from the creature drawer with the screen bottom-centre of the
    foot and its width in px). Same LOD idea as hands (rule 1 + 6): a hoof is a dark 1-2 px cap on the leg end at every size
    (a hoofed leg that just stops reads as a stump); a paw gets toe-split pixels only once it is 4+ px wide (row D), never
    a shrunken toe drawing. Restamped after the finish from the finished colour under each pixel."""
    if not on() or not knob("glyph_paw") or getattr(cv, "ss", 1) != 1:
        return None
    xi, yb = int(math.floor(x)), int(math.floor(y - .5))
    wi = max(1, int(round(w)))
    x0 = int(math.floor(x - wi / 2 + .5))
    pts = []
    if kind == "hoof":
        hh = 2 if wi >= 4 else 1
        pts = [(x0 + i, yb - j, "hoof") for i in range(wi) for j in range(hh)]
    elif wi >= 4:
        n = 3 if wi < 7 else 4          # visible toes
        for k in range(1, n):
            xs = x0 + int(round(k * wi / n)) - (1 if k * wi / n == int(k * wi / n) else 0)
            pts += [(xs, yb, "toe"), (xs, yb - 1, "toe")] if wi >= 6 else [(xs, yb, "toe")]
    own = []
    for px, py, r in pts:
        oid, part = _owner(cv, px, py)
        if oid and (part in parts or getattr(cv, "part", None) is None):
            own.append((px, py, r, oid, part))
    if own:
        _glist(cv).append(dict(kind="paw", px=own))
    return bool(own)


# ---- the restamp after the pixel finish
def _lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def _interior(I, y0, y1, x0, x1):
    """pixels of the window whose 4 neighbours have the same object id (not the silhouette edge / outline)"""
    import numpy as np
    Ip = np.pad(I, 1, mode="edge")
    c = Ip[1 + y0:1 + y1, 1 + x0:1 + x1]
    m = (Ip[y0:y1, 1 + x0:1 + x1] == c) & (Ip[2 + y0:2 + y1, 1 + x0:1 + x1] == c)
    m &= (Ip[1 + y0:1 + y1, x0:x1] == c) & (Ip[1 + y0:1 + y1, 2 + x0:2 + x1] == c)
    return m


def _skin_tone(A, I, P, box, oids):
    """the finished face skin: the most common colour of interior skin pixels in the head box (= the lit skin step), and
    the skin ramp (its distinct interior colours, dark -> light)"""
    import numpy as np
    hx, hy, rx, ry = box
    x0, x1 = max(0, int(hx - rx)), min(A.shape[1], int(hx + rx) + 1)
    y0, y1 = max(0, int(hy - ry)), min(A.shape[0], int(hy + ry) + 1)
    if x1 <= x0 or y1 <= y0:
        return None, None
    m = np.isin(I[y0:y1, x0:x1], list(oids)) & _interior(I, y0, y1, x0, x1)
    if P is not None:
        pp = P[y0:y1, x0:x1]
        m &= pp == SKIN          # skin only: the face marks (part FACE) are not a shading step
    if m.sum() < 2:
        return None, None
    cols = A[y0:y1, x0:x1][m].astype(np.int64)
    key = (cols[:, 0] << 16) | (cols[:, 1] << 8) | cols[:, 2]
    u, cnt = np.unique(key, return_counts=True)
    keep = cnt >= max(2, int(.04 * m.sum()))      # a step of the ramp, not a stray mark pixel
    if not keep.any():
        keep = cnt == cnt.max()
    ramp = [tuple(float(v) for v in ((k >> 16) & 255, (k >> 8) & 255, k & 255)) for k in u[keep]]
    best = u[cnt.argmax()]
    tone = (float((best >> 16) & 255), float((best >> 8) & 255), float(best & 255))
    ramp.sort(key=_lum)
    return tone, ramp


def _mixc(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _col(role, S, g, ramp, local=None):
    dark = (38, 26, 24)
    ls = _lum(S)
    if role == "eye_t":
        # rule 4 (Tuts+): tiny eyes are a colour ~15% darker than the skin, not black; darker than the skin pixel it sits
        # on (a shadowed cheek too) by a readable step
        k = knobf("glyph_eyek", .85)
        base = local if local is not None and _lum(local) < ls else S
        lb = _lum(base)
        c = tuple(v * k for v in base)
        if lb - _lum(c) < 34:
            c = tuple(v * max(0.0, (lb - 34) / max(1.0, lb)) for v in base)
        return c
    if role in ("eye", "lid"):
        ec = g.get("eye_c") or (70, 45, 30)
        return _mixc(dark, ec, .25) if ls > 90 else (22, 16, 16)
    if role == "catch":
        return (250, 248, 240)
    if role == "white":
        return (238, 236, 230)
    if role == "brow":
        h = g.get("hair") or (60, 45, 35)
        c = tuple(v * .7 for v in h) if sum(h) < 560 else (150, 145, 145)
        # brows a touch softer than the eyes (a black bar over the eye is the "stern" cue) - never lighter than skin - 30
        c = _mixc(c, S, .2 if g.get("expr") not in ("angry", "shouting") else 0)   # angry: the full dark brow
        if ls - _lum(c) < 30:
            c = tuple(v * .6 for v in S)
        return c
    if role == "lip":
        return _mixc(S, (110, 36, 36), .75)
    if role == "lip_soft":
        return _mixc(S, (130, 50, 48), .5)
    if role == "lip_dark":
        return _mixc(S, (70, 28, 28), .75)
    if role == "open":
        return (70, 26, 28)
    if role == "teeth":
        return (246, 244, 236)
    if role == "tear":
        return (120, 190, 240)
    if role == "nose":
        return tuple(v * .86 for v in S)
    if role == "hand":
        return S
    if role == "hand_sh":
        i = ramp.index(S) if S in ramp else -1
        return ramp[i - 1] if i > 0 else tuple(v * .86 for v in S)
    return S


def restamp(cv, trace):
    """write the recorded glyphs on the finished pixel grid (call after pixelart.finish)"""
    G = getattr(cv, "glyphs", None)
    if not G or not on():
        return
    import numpy as np
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, np.int64)
    P = np.asarray(cv.part, np.int64) if getattr(cv, "part", None) is not None else None
    H, W = I.shape
    n = 0
    faces = {}
    for g in G:
        if g["kind"] != "face":
            continue
        oids = {e[3] for e in g["px"]}
        S, ramp = _skin_tone(A, I, P, g["box"], oids)
        if S is None:
            continue
        for o in oids:
            faces[o] = (S, ramp)
        if g["row"] != "E":
            _erase_marks(A, I, P, g["box"], oids, S)
        elif g.get("erase"):
            _erase_marks(A, I, P, g["box"], oids, S, only=set(g["erase"]))
        if knob("glyph_fill") and (g["row"] != "E" or g.get("efill")):
            _fill_floor(A, I, P, g["box"], oids, ramp)
        if knob("glyph_selout", "0"):
            _selout(A, I, P, g["box"], oids, ramp, g["lit"])
        def ok(x, y, o):
            return 0 <= x < W and 0 <= y < H and I[y, x] == o and (P is None or P[y, x] in (SKIN, FACE))
        px_ = list(g["px"])
        mouth = [e for e in px_ if e[2] in MOUTH]
        if mouth and not all(ok(e[0], e[1], e[3]) for e in mouth):
            # the finish trimmed the chin under the mouth (silhouette cleanup): move the whole mouth up one row rather
            # than leave a broken half mouth
            up = [(x, y - 1, r, o, pt) for x, y, r, o, pt in mouth]
            taken = {(e[0], e[1]) for e in px_ if e[2] not in MOUTH}
            if all(ok(e[0], e[1], e[3]) and (e[0], e[1]) not in taken for e in up):
                px_ = [e for e in px_ if e[2] not in MOUTH] + up
        for x, y, r, o, pt in px_:
            if not ok(x, y, o):
                continue
            A[y, x] = _col(r, S, g, ramp, local=tuple(A[y, x]))
            n += 1
    for g in G:
        if g["kind"] != "hand":
            continue
        own = [e[5] if len(e) > 5 else e[3] for e in g["px"]]
        S = ramp = None
        for o in own:
            if o in faces:
                S, ramp = faces[o]
        if g.get("col") is not None:
            S = tuple(float(v) for v in g["col"])
            ramp = [S]
        if S is None:
            # no face glyph on this figure (a turned head, a portrait-row face): the hand's own finished skin
            cols = [tuple(A[e[1], e[0]]) for e in g["px"] if len(e) == 5 and 0 <= e[0] < W and 0 <= e[1] < H
                    and I[e[1], e[0]] == e[3]]
            if not cols:
                continue
            S = max(set(cols), key=lambda c: (cols.count(c), _lum(c)))
            ramp = sorted(set(cols), key=_lum)
        for e in g["px"]:
            x, y, r, o, pt = e[:5]
            if not (0 <= x < W and 0 <= y < H) or I[y, x] != o:
                continue
            if P is not None and o and P[y, x] != pt:
                continue
            A[y, x] = _col(r, S, g, ramp)
            if not o:
                I[y, x] = e[5]
            n += 1
    for g in G:
        if g["kind"] != "paw":
            continue
        for x, y, r, o, pt in g["px"]:
            if not (0 <= x < W and 0 <= y < H) or I[y, x] != o or (P is not None and P[y, x] != pt):
                continue
            c = A[y, x]
            A[y, x] = _mixc(tuple(c * .45), (46, 36, 32), .5) if r == "hoof" else tuple(c * .68)
            n += 1
    cv.ids = I.tolist()
    cv.px = A.tolist()
    trace.append("glyphs: restamped %d face / hand glyph pixels (%d glyphs)" % (n, len(G)))


def _erase_marks(A, I, P, box, oids, S, only=None):
    """the drawer's own face marks (part FACE) under a glyph face: back to the skin around them (most common skin colour of
    the 8 neighbours, else the face's lit skin)"""
    import numpy as np
    if P is None:
        return
    hx, hy, rx, ry = box
    y0, y1 = max(0, int(hy - ry * 1.1)), min(A.shape[0], int(hy + ry * 1.1) + 1)
    x0, x1 = max(0, int(hx - rx * 1.2)), min(A.shape[1], int(hx + rx * 1.2) + 1)
    todo = [(y, x) for y in range(y0, y1) for x in range(x0, x1) if P[y, x] == FACE and I[y, x] in oids
            and (only is None or (x, y) in only)]
    for _ in range(3):
        left = []
        for y, x in todo:
            nb = [tuple(A[yy, xx]) for yy in range(max(0, y - 1), min(A.shape[0], y + 2))
                  for xx in range(max(0, x - 1), min(A.shape[1], x + 2)) if P[yy, xx] == SKIN and I[yy, xx] in oids]
            if nb:
                A[y, x] = max(set(nb), key=nb.count)
                P[y, x] = SKIN
            else:
                left.append((y, x))
        todo = left
    for y, x in todo:
        A[y, x] = S


def _fill_floor(A, I, P, box, oids, ramp):
    """rule 4 fill floor: inside the face (not its silhouette edge) no skin pixel keeps the darkest skin step - it takes the
    next one up (the brow-ridge / socket / under-nose shadow reads as a stern or dirty face at small sizes)"""
    import numpy as np
    if ramp is None or len(ramp) < 3:
        return
    hx, hy, rx, ry = box
    d0, d1 = np.array(ramp[0]), np.array(ramp[1])
    y0, y1 = max(0, int(hy - ry * .7)), min(A.shape[0], int(hy + ry * .9) + 1)
    x0, x1 = max(0, int(hx - rx)), min(A.shape[1], int(hx + rx) + 1)
    if y1 <= y0 or x1 <= x0:
        return
    m = np.isin(I[y0:y1, x0:x1], list(oids)) & _interior(I, y0, y1, x0, x1) & (A[y0:y1, x0:x1] == d0).all(-1)
    if P is not None:
        pp = P[y0:y1, x0:x1]
        m &= pp == SKIN          # skin only: the face marks (part FACE) are not a shading step
    sub = A[y0:y1, x0:x1]
    sub[m] = d1


def _selout(A, I, P, box, oids, ramp, lit):
    """rule 5 (Lospec, selective outlining): the face's outline is a darker shade of the skin, lighter on the lit side than
    on the shadow side - a near-black ring round a small face reads as a hard cut-out. Only on the lit half of the face's own
    skin silhouette, and only where the new colour still separates the face from what is behind it better than the skin does."""
    import numpy as np
    if ramp is None or not ramp:
        return
    hx, hy, rx, ry = box
    H, W = I.shape
    oc = np.array(ramp[0]) * .82
    ls = _lum(ramp[-1])
    for y in range(max(1, int(hy - ry)), min(H - 1, int(hy + ry) + 1)):
        for x in range(max(1, int(hx - rx * 1.2)), min(W - 1, int(hx + rx * 1.2) + 1)):
            if I[y, x] not in oids or (P is not None and P[y, x] not in (SKIN, FACE)):
                continue
            if (x - hx) * lit <= rx * .15:
                continue
            nb = [(y, x + 1), (y, x - 1), (y - 1, x), (y + 1, x)]
            out = [(yy, xx) for yy, xx in nb if I[yy, xx] != I[y, x] and I[yy, xx] not in oids]
            if not out or _lum(A[y, x]) >= _lum(ramp[0]) - 4:
                continue        # not an outline pixel (the finish's dark rim is darker than every skin step)
            bg = A[out[0]]
            if abs(_lum(oc) - _lum(bg)) > abs(ls - _lum(bg)):
                A[y, x] = oc
