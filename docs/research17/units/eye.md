<!-- wave 17 unit research (web, 2026-12-01) -->
# Unit study: THE EYE

Goal: draw one eye (and the pair, the socket, the brow) correctly before adding any pose or expression.
All lengths below are given in mm (adult, real anatomy) and then as a fraction of W = horizontal lid-fissure
width (inner corner to outer corner), which is the unit pydraw should use. Fractions marked "derived" are my
arithmetic on sourced mm values; anything marked "my estimate" has no source.

## Sources and how deeply each was read

| id | source | access |
|---|---|---|
| BOSCH | van den Bosch, Leenders, Mulder, "Topographic anatomy of the eyelids, and the effects of sex and age", Br J Ophthalmol 1999;83:347-352 (320 subjects) | PDF read in full (results + discussion) |
| LOOMIS | Andrew Loomis, Drawing the Head and Hands (1956), archive.org djvu OCR text | eye passages read in full (Plates 8, 19, 24, baby head) |
| BRIDG | George Bridgman, Constructive Anatomy, archive.org OCR, chapter "The Eye" | read in full |
| PROKO-A | Stan Prokopenko, "How to Draw Eyes - Anatomy and Structure" (proko.com) | page text read (video not watched) |
| PROKO-S | Proko, "How to Draw an Eye - Step by Step" lesson notes | notes read in full |
| VITRU | Vitruvian Studio, "How To Draw Eyes - A Detailed Guide" | read (fetched summary of full page) |
| LDA | Life Drawing Academy, "How to draw eyes" | public part read; members section not accessible |
| DACAD | Drawing Academy, "Lesson 5 part 5 - How to Draw an Eye" | read (fetched summary) |
| RFA | RapidFireArt, "How to draw eyes from the side - 10 steps" | read (fetched summary) |
| BCSC | ophthalmologyreview.org BCSC fundamentals, eyelid measurements | read |
| TUTS | Daisy E., "How to Draw Cartoon Eyes", Envato Tuts+ | read (fetched summary) |
| PIXN | pixnote.net "How to Draw Pixel Art Characters", eye section | read |
| SNIP | search-result snippets only (not opened): brow landmarks (Westmore, Facial Plast Surg 2013, PubMed 25348339), MRD1 3.5 mm (PMC study of 380 participants), lid apex "just nasal to pupil centre" (Scribd eyelid anatomy notes), lashes counts (StatPearls NBK537278), anime lash-line tutorials (Clip Studio tips, Udemy, wikiHow), photonstorm 16x16 tutorial, BPS research digest on eyes drawn too high | summary only |
| NOACCESS | Peter Han, Marc Folly, Slynyrd eye specifics (Pixelblog 29 text has no eye numbers), saint11 pixel articles (404), Preston Blair eye pages, Proko video transcript | could not access |

## Numbered rules (each: rule, source, code sketch)

### A. Anatomy, form and placement

1. **The eye is a ball in a socket; lids are slits wrapped on it.** Loomis: "the eyes are round, though most of the
   time we see them drawn flatly, like a slit in a piece of paper"; "we see only a little more than a quarter of the
   eyeball between the lids. But the curve of the eyeball is very evident from corner to corner of the lids" (LOOMIS
   Plate 24). Eyeball approx 24 mm, "just under one inch" (LDA, DACAD) = 0.94 W (derived).
   `ball = Sphere(c=eye_c, r=0.47*W)`; every lid curve is computed ON this sphere, never drawn free-hand in 2D.
2. **Lids are cross-contours of that sphere, like latitude lines** (VITRU); "The eyelids operate much like the lips
   in closing over a rounded surface" (LOOMIS Plate 8). Lid margin = intersection of sphere(r + lid_t) with a plane
   hinged on the canthal axis. `upper = sphere_plane_curve(c, R+t_u, hinge=canthal_axis, angle=+a_up)`.
3. **Fissure size.** Horizontal fissure width W: mean 25.8 mm men, 25.1 mm women; 26.7-27.2 mm at age 25 (BOSCH).
   Fissure height 8-11 mm (BCSC) = 0.31-0.43 W (derived). `H_open = 0.37*W` default.
4. **Iris diameter.** Horizontal corneal diameter 11.8 mm women, 11.9 mm men, not changed by age or sex (BOSCH)
   = 0.44-0.47 W (derived). The common art rule "iris about half the visible eye opening" (tutorial snippet) is
   close; VITRU's "iris about 1/3 of the eyeball" conflicts with 11.8/24 = 0.49 (derived), so do not use it.
   `iris_r = 0.23*W`. An iris that is much larger reads "infantile" or anime (VITRU); babies show large "buttony"
   irises because only the iris is fully developed (LOOMIS).
5. **Pupil centre sits above the corner line.** Pupil centre is 3.7 mm above the line through both medial canthi
   (BOSCH) = 0.145 W (derived). LDA agrees: pupil "just above the horizontal line through the eye corners".
   `pupil_c = inner + (0.5*W, 0.145*W)` (x at the middle is my estimate; BOSCH measures only vertical).
6. **Outer corner higher than inner corner.** Lateral canthus 2.0 mm above the medial-canthal line, stable with
   age and sex (BOSCH): tilt = atan(2/25.5) = 4.5 deg (derived). VITRU: "one corner - often the outside corner -
   is higher". LDA teaches level corners as a simplification; prefer BOSCH. `outer = inner + (W, 0.078*W)`.
7. **Upper lid apex toward the nose, lower lid nadir toward the ear.** Upper peak about 1/3 of the way from the
   inner corner, lower low point about 1/3 from the outer corner (DACAD, LDA); "just nasal / just temporal to the
   pupil centre" (SNIP); "a diagonal angle between the peaks" (PROKO-A). Upper lid reads rounder, lower lid
   flatter (VITRU). `ul_apex_x = W/3; ll_nadir_x = 2*W/3`.
8. **Upper lid covers the top of the iris; lower lid touches or nearly touches its bottom.** "The top lid usually
   covers more of the iris than the bottom lid" (PROKO-S); lower lid margin "rests at the level of the lower
   limbus" (SNIP); a small gap is allowed (LDA, DACAD). MRD1 (pupil centre to upper margin) mean 3.5 mm (SNIP)
   = 0.137 W; iris radius 0.232 W, so the upper lid hides about 0.095 W = 2.4 mm of iris (derived).
   `ul_apex_y = pupil_y + 0.137*W; ll_nadir_y = pupil_y - 0.23*W`.
9. **Lids have thickness: draw the planes, not one line.** Show the bottom plane of the top lid and the top plane
   of the bottom lid (PROKO-A, PROKO-S, VITRU: "a single line is often inadequate"). Upper lid approx 3.5 mm,
   lower approx 2.5 mm (LDA; other tutorials say 1-2 mm, so treat as range). Bridgman: "the upper lid is always
   thicker along its margin". Top lid built from 3 planes, bottom lid from 2 (PROKO-A).
   `lid_t_up = 0.10*W` (my estimate inside the sourced 0.06-0.14 W range), `lid_t_lo = 0.07*W`.
10. **The cornea bulges the upper lid.** "The transparent cornea ... is always curtained by the upper lid, in part,
    so that it always makes a slight bulge in the lid, whatever the position, and whether open or closed" (BRIDG);
    "a slight bulge of the lens ... which travels around under the upper lid" (LOOMIS); "as the cornea moves it will
    push the lids out" (PROKO-A). `ul_apex_x = lerp(W/3, iris_cx, 0.5)` when gazing sideways (my estimate).
11. **Upper lid fold (crease).** Visible skin fold sits 3.0 mm (women) / 2.1 mm (men) above the upper lid margin
    on average, SD about 2 mm, rising with age (BOSCH) = 0.08-0.12 W. Upper lid "folding in beneath the upper part
    ... leaving a wrinkle to mark the fold" (BRIDG). It is the darkest line of the eye with the pupil (VITRU).
    `crease = offset(upper_margin, 0.10*W)` on the sphere, ending before both corners.
12. **Brow height.** Upper lid margin to lower brow edge: 11.8 mm women, 9.4 mm men, rising with age (BOSCH)
    = 0.37-0.46 W; Loomis: women's brows "a little higher above the eyes than men's". Brow head on the vertical
    of the inner canthus, peak above the lateral limbus or between lateral limbus and lateral canthus, tail on the
    line from the nose wing through the outer canthus (Westmore, SNIP). Brow is the upper rim of the orbit:
    "The upper part of the eye socket or orbit is marked by the brow" (BRIDG). `brow_y = ul_apex_y + 0.4*W`.
13. **Socket planes.** Below the brow "three planes, wedging into each other": nose-bridge to eye, brow to
    cheekbone (split in two, one toward the nose root, one toward the cheekbone) (BRIDG). VITRU blocks the socket
    as "a rhombus with rounded corners". Lower socket rim is level with the middle of the nose (LDA).
    `socket = rounded_rhombus(center=eye_c, w=1.6*W, h=1.3*W)` (sizes my estimate).
14. **Inner corner: caruncle / tear duct.** "At the inner corner of the lids is a narrow pit (canthus), floored by a
    pinkish membrane" (BRIDG); reddish caruncle (LDA); "usually lower than center" (PROKO-A).
    `caruncle = small_wedge(at=inner, len=0.06*W, color=skin*pink)` (size my estimate).
15. **Lashes are masses.** Group lashes "into dark chunks" (PROKO-A); lashes "as groups or masses"; they project
    roughly perpendicular to the eyeball surface, so angle changes toward the corners; upper lashes curve upward
    (VITRU). Counts 90-160 upper, 75-80 lower (SNIP StatPearls). Brow hairs divert moisture outward (BRIDG).
    `lash_band = offset_strip(upper_margin, thick=0.04*W, flare_outer=1.6)` (my estimate), never per-hair spikes.
16. **Pair spacing and head placement.** Gap between eyes = one eye width (PROKO-A, LDA, TUTS). Loomis: face
    about two units wide, eyes at "the quarter points". Eyes halfway between skull top and chin; over 95% of
    amateurs put them too high (BPS research digest, SNIP). Nasion level with the upper lids (LDA).
17. **Eye movement.** Eyeball has "about half a right angle of movement in two planes" (BRIDG), i.e. +-22.5 deg
    each way (my reading). In a turned pair one iris sits at the inner corner while the other is at the outer
    corner (LOOMIS). `gaze = clamp(gaze, -22.5, 22.5)`; both eyes share one target point.

### B. Construction order (as taught)

18. **Proko order (PROKO-S):** (1) socket as the biggest shape; (2) lids + sclera + iris as ONE shape placed in the
    socket; (3) plane-change angles of the lids incl. lid thickness planes; (4) iris circle, check brow thickness
    and brow-to-lid gap; (5) two values (light / shadow, shadow about 4 on the scale); (6) dark accents: upper lid
    crease, pupil, brow; (7) halftones and highlights; (8) sharpen the upper-lid cast shadow so it wraps the ball;
    (9) fuzzy lashes last.
19. **Vitruvian order (VITRU):** socket rhombus -> lids -> iris/pupil/cornea -> darkest and lightest reference values
    -> tune neighbours -> model form -> lashes, highlights, wrinkles last "if at all".
20. **LDA order:** asymmetric outline from the 1/3 and 2/3 points -> pair one eye-width apart -> quadrilateral lid
    thickness marks -> align nasion and nose bridge -> brows and nose -> iris -> shading.
    pydraw pipeline = `socket() -> ball() -> lids(planes) -> crease() -> iris_pupil() -> values() -> lashes() -> brow()`.

### C. Views

21. **Front:** iris a full circle ("only a perfect circle from front view", PROKO-A); both eyes mirror images.
22. **Three-quarter:** "Except in the front view of the face the drawing of one eye is never an exact duplicate of
    the drawing of the other" (LOOMIS). Far eye narrower because it wraps around the ball (RFA 3/4 snippet); the
    nose bridge can overlap the far eye's inner corner, so build the whole eye then occlude (SNIP); upper lid is
    longer and overlaps the lower at the outer corner (LDA). Code: rotate the 3D eye frame, project, then clip by
    the nose SDF/silhouette; never scale a front eye in x.
23. **Iris ellipse rule:** off-centre iris is an ellipse whose minor axis lies on the line from the eyeball centre to
    the pupil (LDA, PROKO-A: "the further the iris is from center, the narrower the oval"). Code: iris is a disk with
    normal n = normalize(pupil - ball_c); project the disk.
24. **Profile:** start with a circle plus a cornea bump, then an obtuse triangle from near the ball centre that
    contains the cornea; the lid opening is that wedge (RFA). Iris becomes a narrow vertical oval (DACAD); upper lid
    protrudes slightly forward of the lower (DACAD, LDA); caruncle not visible (DACAD); the upper lid is the
    thicker one in profile (LDA). Eye sits back from the front plane under the brow (Draw magazine snippet).
25. **Looking up / down:** looking up foreshortens the upper lid and shows the full lower lid; seen from below the
    lower lid thickness may vanish (LDA). Blinking: the lower lid stays, the upper lid moves (LDA, BRIDG: "The
    lower lid is quite stable. It is the upper lid that moves"). Code: upper-lid hinge angle follows gaze pitch,
    lower lid follows at about 0.3x (my estimate).

### D. Light and value

26. **Sclera is not white.** "a common mistake is to actually make it white. This will cause it to look flat";
    give it "a soft gradation" (PROKO-A); never pure white because it is a sphere (LDA); yellowish, greyish or
    bluish off-white (DACAD). `sclera = mix(skin_light, cool_grey, .5)`, value 0.70-0.85 of paper (my estimate).
27. **Upper lid casts a shadow on the ball; thickness planes flip.** Light from above: upper lid thickness in shadow,
    lower lid thickness lit, upper lid shadow on the sclera (LDA, PROKO-A). Cast-shadow band wraps the ball (PROKO-S).
    `shadow_band = ball ∩ offset(upper_margin, -0.08*W)` (width my estimate).
28. **Value plan:** darkest = upper lid crease and pupil; lightest = upturned lid surfaces and cornea highlights
    (VITRU). Two-value stage first (PROKO-S).
29. **Catchlight:** on the cornea "just above the pupil" (VITRU), and "on the dark side of the iris" (PROKO-A:
    the iris is lit opposite the light, the highlight sits toward the light). Smaller dim highlights at the inner
    canthus and along the top of the lower lid (VITRU). Highlight shared by both eyes (same light) is implied.
    `catch = pupil_c + 0.12*W*light_dir_2d` (offset my estimate), drawn over the pupil/iris boundary.

## Mistakes checklist (critic)

Each item = one check the critic can run on geometry or pixels.

- [ ] M1 Flat almond / "football" / fish outline: symmetric lens shape (PROKO-A, VITRU). Check apex at about W/3, nadir at about 2W/3.
- [ ] M2 Full circle iris inside the outline: iris not clipped by the upper lid (PROKO-S, rule 8). Check >= 0.05 W of iris hidden.
- [ ] M3 Pure white sclera (PROKO-A, LDA). Check sclera value < skin highlight and has a gradient.
- [ ] M4 Eyes too high on the head (BPS snippet, LOOMIS). Check eye line within +-4% of head height from the midpoint.
- [ ] M5 Eyes too big (PROKO-A). Check W vs face width (face about 5 W wide, tutorial rule; LOOMIS quarter points).
- [ ] M6 Iris too big leaving no sclera (VITRU). Check iris_d / W in 0.40-0.50 (realistic tier).
- [ ] M7 Lid as a single line, no thickness plane (PROKO-S, VITRU).
- [ ] M8 Lashes as individual spikes / hairs (PROKO-A, VITRU). Check lashes are one filled band.
- [ ] M9 Both corners level or inner corner higher (BOSCH). Check outer corner 0-0.1 W higher.
- [ ] M10 Identical eye drawings in a turned head (LOOMIS). Check far eye narrower in 3/4.
- [ ] M11 Iris drawn as a circle in 3/4 / profile, or ellipse with wrong axis (PROKO-A, LDA).
- [ ] M12 No upper-lid cast shadow on the ball (LDA, PROKO-S).
- [ ] M13 Catchlight missing, in different places in the two eyes, or not near the pupil (VITRU).
- [ ] M14 Eye pasted on the face: no socket, no brow-ridge overhang, no shadow under the brow (Draw magazine snippet, BRIDG).
- [ ] M15 Pupil off-centre in the iris (PROKO-S commenters).
- [ ] M16 Eyes too close or too far apart (gap != about 1 W) (PROKO-A, LOOMIS baby note).
- [ ] M17 Brow glued to the lid or floating: brow gap outside 0.3-0.5 W (BOSCH).
- [ ] M18 Missing upper-lid crease, or crease running into the corners (BOSCH, BRIDG).
- [ ] M19 Lower lid as dark as upper lash line (anime and realistic both keep the lower line lighter/thinner; snippet tutorials).
- [ ] M20 Details before big shapes (PROKO-S, VITRU): in code, detail layers drawn when the base shape check failed.

## Stylisation ladder

| tier | keep | drop / change | sources |
|---|---|---|---|
| realistic | all of rules 1-29 | nothing | above |
| semi-realistic | sphere lids, lid thickness on upper only, crease, iris clipped, lash band, catchlight | separate lower lashes, caruncle detail, iris texture | PROKO-A "simplify" lashes; my estimate |
| cartoon (Disney-ish) | "two circles on the face" readability, lids wrapping a sphere, brows carry emotion | lower lid optional, iris/pupil distinction optional, more white shown for surprise | TUTS; Preston Blair pages not accessed |
| anime / manga | heavy upper lash line thick in the middle, thin at ends, C-shape with a short outer tail; tall oval iris touching both lids; one large + one small highlight; minimal lower line | lid thickness, crease (often a single thin line), nose-side detail | SNIP (Clip Studio, Udemy, wikiHow); Slynyrd: "positioning of features follows accurate anatomy" even when eyes are big |
| chibi | anime eye, larger relative to head, placed lower | crease, lower lashes, brow detail | my estimate |
| pixel 12 px wide | lash-line row (dark, 1-2 px), iris 4-5 px with 1 px pupil column + 1 px catchlight, 1-2 px sclera each side, lower line 1 px lighter colour, brow 1-2 px | crease (or 1 px hint), caruncle | my estimate following PIXN "3x3+ pupil, iris, eyelid" |
| pixel 8 px | lash row, 3 px iris with 1 px catchlight, sclera 1-2 px, no lower line (skin shade instead) | crease, caruncle | my estimate |
| pixel 5 px | 1 dark lash row on top, 2-3 px iris, 1 px catchlight, 1 px sclera at outer side | lower line | my estimate |
| pixel 3 px | 3x3: pupil, iris, eyelid representable (PIXN "48x48+ portraits") | sclera mostly | PIXN |
| pixel 2 px | 2x2 "1-dot highlight + pupil, best for 32x32" | everything else | PIXN |
| pixel 1 px | 1x1 "color only" (8x8-16x16 chars); or 1x2 / 1x3 dark column, "nearly black" (photonstorm); or only slightly darker than skin at tiny sizes (Tuts+ pixel snippet); a 1 px shift changes the impression (PIXN) | all | PIXN, SNIP |

## How to code it

### 2D vector (named control points, all in units of W, eye-local frame, x toward the ear)

```python
def eye2d(W, side=+1, gaze=(0,0), open_=1.0, p=P):   # p = parameter dict below
    I  = (0, 0)                                    # inner canthus (medial)
    O  = (W, p.tilt*W)                              # outer canthus, tilt 0.078 (rule 6)
    C  = (0.5*W, p.pupil_y*W)                       # ball / pupil centre (rule 5)
    R  = p.ball_r*W                                 # 0.47 W (rule 1)
    UA = (p.ul_apex_x*W, C[1] + open_*p.mrd1*W)     # upper apex (rules 7, 8)
    LN = (p.ll_nadir_x*W, C[1] - open_*p.mrd2*W)    # lower nadir
    upper = cubic(I, ctrl_from_sphere(I, UA, C, R), ctrl_from_sphere(UA, O, C, R), O)
    lower = cubic(I, ..., LN, ..., O)               # flatter: control handles 0.6x upper (my estimate)
    lid_plane_up = offset(upper, +p.lid_t_up*W)     # thickness band, shaded dark (rule 27)
    lid_plane_lo = offset(lower, -p.lid_t_lo*W)     # thickness band, lit
    crease = offset(upper, +p.crease*W)[0.15:0.9]   # rule 11, trimmed at the ends
    iris  = ellipse_from_disk(C + R*gaze_dir, normal=gaze_dir, r=p.iris_r*W)   # rule 23
    clip(iris, polygon(upper + reversed(lower)))    # rule 8
    pupil = scale(iris, p.pupil_frac); catch = pupil.c + p.catch_off*W*light2d
    lashes = band(upper, p.lash_t*W, flare_outer=p.lash_flare)
    brow = cubic(head=(0, ...), peak=(p.brow_peak_x*W, ...), tail=line(nose_wing, O))  # rule 12
    return mirror_x(all, side)
```
`ctrl_from_sphere`: place the Bezier handles at the projection of the sphere tangent at each end, so the lid
reads as a latitude line on the ball (rule 2), instead of free curves.

### 3D SDF (pydraw3d)

```python
ball   = sd_sphere(p - c, R)                                     # R = 0.47 W
cornea = sd_sphere(p - (c + n*R*0.35), 0.65*R)                   # bump; 0.65 and 0.35 my estimate
eye    = smin(ball, cornea, k=0.02*R)
def lid(p, angle, t):                                            # shell of the sphere, cut by a hinged plane
    shell = abs(sd_sphere(p - c, R + t/2)) - t/2
    cut   = dot(p - c, rot(canthal_axis, angle) @ up)            # half-space on the lid side
    return max(shell, -cut - edge_round)
upper  = lid(p, +a_up, lid_t_up);  lower = lid(p, -a_lo, lid_t_lo)
upper  = skew_apex(upper, toward=-x, amount=W/6)                 # rule 7: twist the hinge plane about z
skin   = smin(head_sdf, smin(upper, lower, k_lid), k=0.03*W)     # lids blend into the face (rule 9)
socket = smax(skin, -sd_sphere(p - c, R*1.15), k=0.05*W)         # carve orbit before adding lids
brow   = smin(skin, sd_capsule(p, brow_a, brow_b, 0.12*W), k=0.08*W)  # brow ridge overhang (rule 13, 14)
```
Lids as rotated sphere shells is the same trick as the Montana State cartoon-eye rig (UV sphere duplicated,
scaled, rotated about 45 deg per lid to open the eye); sclera / iris / pupil are material zones on the ball
selected by angle from n (iris half-angle = asin(iris_r/R) = 29.6 deg, derived).

## Parameter table (defaults for the realistic tier, unit = W)

| name | default | range | source |
|---|---|---|---|
| W (fissure width) | 1.0 | 25.1-27.2 mm real | BOSCH |
| tilt (outer corner rise) | 0.078 | 0-0.12 | BOSCH (2.0 mm); range my estimate |
| ball_r | 0.47 | 0.45-0.48 | 24 mm, LDA/DACAD, derived |
| pupil_y (above corner line) | 0.145 | 0.10-0.19 | BOSCH 3.7 mm (SD 1.1) |
| iris_r | 0.232 | 0.20-0.25 | BOSCH 11.8-11.9 mm |
| pupil_frac (of iris) | 0.35 | 0.2-0.55 | my estimate (light dependent) |
| open height H | 0.37 | 0.31-0.43 | BCSC 8-11 mm |
| mrd1 (pupil to upper margin) | 0.137 | 0.10-0.18 | SNIP 3.5 mm |
| mrd2 (pupil to lower margin) | 0.23 | 0.20-0.27 | derived H - mrd1 |
| ul_apex_x | 0.33 | 0.30-0.45 | DACAD, LDA |
| ll_nadir_x | 0.67 | 0.55-0.70 | DACAD, LDA |
| lid_t_up | 0.10 | 0.06-0.14 | LDA 3.5 mm vs others 1-2 mm |
| lid_t_lo | 0.07 | 0.04-0.10 | LDA 2.5 mm |
| crease (above margin) | 0.10 | 0.04-0.20 | BOSCH 2.1-3.0 mm, SD 2 |
| brow_gap (margin to brow) | 0.40 | 0.30-0.50 | BOSCH 9.4 / 11.8 mm |
| brow_peak_x | 0.75 | 0.70-0.95 | Westmore (SNIP): over lateral limbus to lateral canthus |
| eye_gap (between eyes) | 1.0 | 0.9-1.1 | PROKO-A, LDA |
| gaze limit | 22.5 deg | | BRIDG "half a right angle" |
| lash_t | 0.04 | 0.02-0.08 | my estimate |
| catch_off | 0.12 | 0.05-0.2 | my estimate; VITRU "just above the pupil" |
| sclera value | 0.78 | 0.70-0.85 | my estimate; PROKO-A/LDA "not white" |
| anime iris_r | 0.35-0.45 | | my estimate (tall oval, touches both lids per SNIP) |
