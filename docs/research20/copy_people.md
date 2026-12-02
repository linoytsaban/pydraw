# Copy lane "people" (research 20): four pictures of people doing everyday things, copied twice and taken apart

Work dir: out/copy20/people/ (ref/, code/, copyA/ (512 px), copyA384/ (first pass at 384, kept), copyB/, abl/, meas/,
study/, gleaners_sheet.png, ejiri_sheet.png, cald_sheet.png, town_sheet.png).
Method as in research 18/19: Copy A = pydraw from a prompt describing the picture (6 renders per reference, 512 px,
one worker); Copy B = a hand-placed pure-code 2D drawing (numpy + PIL, never reads the reference image) built the
artist's way: line of action through hand-annotated joints, then masses (head ellipse, torso swept along the gesture
spline with a width profile, tapered limb masses, garments anchored to joints), overlap order, a designed shadow
family from one light, key line / marks last. Then one decision off at a time on Copy B, measured against the
reference (code/measure.py: whole-picture value metrics from research 19 plus figure metrics from landmarks).

| ref | work (licence) | style | figures | figure height (fraction of H; px in a 512-px frame) | canonical Copy A prompt |
|---|---|---|---|---|---|
| gleaners | J.-F. Millet, Des glaneuses, 1857 (PD) | oil, genre | 3 women, 2 bent double, 1 bent at the waist | .32-.56 (165-285 px) | g01 "three women gleaning wheat in a harvested field, oil painting" |
| ejiri | Hokusai, Ejiri in Suruga Province, c. 1830-32 (Met, CC0) | woodblock | 3 travellers walking into the wind (of ~6) | .15-.22 (77-113 px) | e04 "a group of travellers bending against the wind on a country path, japanese woodblock print" |
| cald | R. Caldecott picture-book plate, collection p. 88, 1887 (PD) | children's book, ink + wash | boy standing, woman seated with mandolin | .50-.58 (256-297 px) | c04 "a boy standing next to his mother sitting on a bench, watercolor painting" |
| town | ansimuz, Gothicvania Town preview (OpenGameArt, CC0) | pixel art, side view | 4 villagers standing / one bent under a sack | .21-.24 (108-123 px; 54-61 px on pydraw's 256 working grid) | t04 "a baker, a man, an old man with a sack and a woman in a medieval street at dusk, pixel art" |

URLs, licences and the candidates not used: out/copy20/people/ref/SOURCES.md. All sizes in this report are absolute
pixels in a 512-px frame (pydraw --size 512); for pixel art the working grid is 256 (pydraw draws at size/2), so a
grid size is half the 512 size.

## Top 10 rules that would most improve our people (with the figure size each matters at)

1. P1 GESTURE FROM THE VERB, FIRST. Choose the line of action (torso tilt, spine bend, head drop, knee bend) from the
   verb before any mass is placed. Reference values: bending / gathering / picking up: torso tilt 60-120 deg from
   vertical, spine bend 30-80 deg, head 1-2 head lengths ahead of the feet with the rump as counterweight; walking into
   wind: tilt 6-80 deg, knees 6-36 deg, the two feet at different heights (0.09-0.14 of stature); standing 0-5 deg;
   seated: thigh near horizontal, knee about 90 deg. pydraw: tilt 0-3 deg and spine bend 0 on all 12 annotated
   figures, whatever the verb ("gleaning", "bending over", "bending against the wind" all give upright standing
   figures). Ablation "upright" (torso rotated to vertical, arms keep hanging): silhouette IoU -.38 (gleaners),
   -.22 (ejiri); gesture error +32 / +10 deg; value map -.044 (gleaners). Matters at every size measured, down to the
   77-px Hokusai travellers.
2. P2 FIGURES IN A GROUP OVERLAP AND STAGGER IN DEPTH. When the prompt has two or more people doing something
   together, overlap silhouettes by 0.3-0.4 of the smaller figure (Millet .36, Caldecott .41) or join them by a held
   object (Hokusai's pole), and spread their ground contacts over 0.08-0.9 of a stature in depth (.32 Millet,
   .86 Hokusai, .08 Caldecott). Exception: the side-scroller game scene puts everyone on one line (.02) with no overlap;
   that is the pixel GAME convention, not the illustration one. pydraw: no overlap in any of the 24 renders, ground
   lines within .05. Ablation "nooverlap": silhouette IoU -.35 / -.17 / -.58, value map -.063 (gleaners), -.054
   (cald). Matters at all sizes (it is a layout decision, 0 px of detail).
3. P3 FIGURE SCALE FROM THE PICTURE TYPE. Genre painting group: figure height .32-.56 H (165-285 px); landscape with
   travellers: .15-.22 H (77-113 px); picture-book plate: .50-.58 H (256-297 px); pixel game scene: .21-.24 H
   (108-123 px). pydraw: picture-book prompt c04 .21-.24 H (2.4x too small, c01/c02 about .12 H), landscape-with-
   travellers e04 .45 H (2.1x too big), town t04 .33-.36 H; t06 a single figure at .75 H with the head cut by the
   frame. Same finding as research 19 G1, now with the people classes.
4. P4 HEAD SIZE FROM STYLE AND FIGURE SIZE. Head length / chain length (head + spine + thigh + shin, pose invariant):
   painterly adults .13-.18; children's book adult .17, child .24 (boy 4.7 heads tall); woodblock .13-.30 (hats make
   the head mass); pixel figures of 108-123 px (54-61 grid px): .26-.34, i.e. 3.2-4.3 heads tall, head 14-19 grid px
   (28-38 px at 512). pydraw: .17-.21 everywhere, 5.5-6.5 heads tall: heads too big for the painterly bent adults and
   far too small for pixel figures (Copy A range .17-.25, mean .19). Ablation "canon" (pydraw's proportion table): silhouette IoU -.15 / -.17 / -.04 /
   -.16, proportion error +.32; "headcanon" (only the head to pydraw's size): IoU -.06 (ejiri, town), value map
   -.012 (town). Matters most below 130 px figure height (pixel), where the head carries the identity.
5. P5 VALUE PLAN AT THE FIGURE: the figure's median L differs from the ring around it by 35-75 of 255 (refs 75, 44, 34,
   35), and the figure is placed in front of the area that gives it: dark gleaners on the light field, lit villagers
   in front of the dark arches. Ablation "nofg" (figure colours at the ground's L): value map -.070 (gleaners),
   -.043 (town), -.021 (cald); squint L1 +9.3 (gleaners). pydraw reaches the dL by saturated local colour (orange,
   red, purple on green or grey; palette dE 17-28 vs Copy B 6-8), not by a value plan. Matters at all sizes; it is
   the only figure decision the global value metrics see at 77-113 px figures.
6. P6 LIMBS BEND AND THE TWO SIDES DIFFER. Reference elbows bend 30 deg on average (0-127), knees 27 (0-89), near and
   far limbs differ by 18 deg (up to 35). pydraw: 15, 14, 7 deg: nearly straight, nearly mirrored. Ablation "stiff"
   (elbows and knees on the straight line): silhouette IoU -.18 and value map -.033 on the seated woman (cald), angle
   error +12 deg; "twin" (far limbs copy near): IoU -.06 (cald), angle error +5 deg. Matters when a limb segment is at
   least ~30 px long (figures above ~120 px); below that it is 1-2 px.
7. P7 THE DESIGNED SHADOW FAMILY ON THE FIGURE: each part has a shadow shape covering 0.2-0.4 of its extent on the side
   away from one light (research 18 A2), the light side gets a narrow lit band; no rim stripe along every limb.
   Ablation "noshade": figure-ground dL 67 -> 45 (gleaners), 38 -> 11 (cald); value map moves only +-.01. pydraw: a
   vertical half-lit / half-dark split on the torso and a 1-2 px light stripe down the whole length of every arm and leg
   (t04, g05, t06). Matters above ~100 px figure height.
8. P8 OUTLINE BY STYLE AND SIZE (selective outline in pixel). Illustration and woodblock lay a dark key line with each
   shape (ablation "nooutline": notan IoU -.07 cald; figure-ground dL 81 -> 31 ejiri). But on a 54-61 grid-px pixel
   figure the 1-px contour ring is 22-37% of the figure's pixels, so a full near-black outline drags its value down:
   dL 15 with it, 77 without, reference 35. Measured on the contour ring: Copy B 100% of it darker than L 45, ansimuz
   2-30%; he outlines the lit side in a darker shade of the local colour and keeps the near-black line for the
   shadow side and the feet. Rule: pixel figures under 80 grid px use sel-out (dark line on the shadow
   side and the bottom, local-colour line on the lit side).
9. P9 ATTACH LIMBS WHERE THE ARTIST DOES, NOT AT A SYMMETRIC T. Shoulders sit on the torso's top contour and move with
   the gesture (the near shoulder drops and comes forward when the figure bends); hips are inside the pelvis mass and
   the thighs overlap it. Ablation "pjoints" (shoulders and hips at pydraw's canon offsets, symmetric about the
   spine): silhouette IoU -.02 to -.06, shape IoU -.02 to -.08. pydraw: arms hang outside the torso with a 1-2 px gap,
   legs are two tubes with background showing from the crotch down (t04, g01, g05). Matters above ~100 px.
10. P10 SIMPLIFY HANDS AND FACES BY SIZE. In all four references hands are a mitten mass at 4-19 px (at 512) and faces
   are symbols (town: 1-px eyes, no mouth, on a 14-19 grid-px head; Caldecott: 2-px eyes and a mouth stroke on a 50-px
   head). Ablation "fingers" (5 fingers drawn): no metric moved (|value map| <= .001; shape IoU -.03 at pixel, where
   five fingers in 3 px turned into noise); "nohands": shape IoU -.03 (gleaners) only. Rule: hand length < 16 px ->
   one skin blob 1.0-1.3x the wrist width; 16-40 px -> mitten + thumb; > 40 px -> finger groups as 2-4 strokes. Head
   < 24 px -> eye dots only; 24-60 px -> dots + mouth stroke + brows optional; detailed eyes only above ~60 px heads.

What turned out NOT to matter at these sizes (77-297 px figures): the curvature of the spine itself (ablation
"straight": silhouette +-.04, value map +-.007; only the gesture metric sees it, +12 deg), fingers, contact shadows
(value map +-.005; research 19 already found contact matters for the figure-ground of a boat, not here), and texture
on the figures. This agrees with WAVE16 (construction curves are 0-1 px at 40-100 px). What matters is the big tilt and
bend of the line of action, the grouping, the scale, the head size and the value plan, in that order.

## Ablation table (Copy B, one decision off at a time)

g / e / c / t = gleaners / ejiri / cald / town. d = ablation minus Copy B base. Pose errors are added error vs the
reference skeleton (Copy B base = 0 by construction, mean over the four pictures). Full rows: meas/<ref>_abl.txt (.json);
this table: meas/ablation_table.md.

| ablation | what changed | d value map b6 (g / e / c / t) | d silhouette IoU (g / e / c / t) | d shape IoU (g / e / c / t) | added error: angle deg / proportion / gesture deg | fig-ground dL (base 67 / 81 / 38 / 15; ref 75 / 44 / 34 / 35) |
|---|---|---|---|---|---|---|
| upright | torso rotated to vertical about the pelvis, arms keep hanging | -0.044 / -0.000 / -0.007 / -0.000 | -0.38 / -0.22 / -0.02 / -0.04 | -0.42 / -0.24 / -0.00 / -0.05 | 10.4 / 0.00 / 11.3 | 92 / 81 / 38 / 15 |
| nooverlap | figures moved apart until silhouettes do not touch | -0.063 / +0.001 / -0.054 / +0.000 | -0.35 / -0.17 / -0.58 / +0.00 | -0.19 / -0.17 / -0.39 / +0.00 | 0 / 0 / 0 | 77 / 81 / 28 / 15 |
| canon | bone lengths to pydraw's canon (rig/body.py), same angles | -0.030 / -0.004 / -0.001 / -0.016 | -0.15 / -0.17 / -0.04 / -0.16 | -0.15 / -0.15 / -0.01 / -0.16 | 0.0 / 0.32 / 2.5 | 79 / 82 / 38 / 3 |
| nofg | figure colours re-valued to the ground's L | -0.070 / -0.002 / -0.021 / -0.043 | 0 | 0 | 0 | 7 / 48 / 15 / 14 |
| stiff | elbows and knees straightened | -0.001 / -0.001 / -0.033 / -0.000 | -0.04 / -0.01 / -0.18 / -0.01 | -0.04 / -0.00 / -0.01 / -0.05 | 11.9 / 0.00 / 0.0 | 66 / 81 / 38 / 15 |
| headcanon | head only to pydraw's size (x head_k 1.3 for pixel) | +0.002 / -0.001 / -0.003 / -0.012 | -0.01 / -0.06 / -0.02 / -0.06 | -0.00 / -0.11 / +0.00 / -0.07 | 0.0 / 0.09 / 1.3 | 67 / 81 / 38 / 15 |
| pjoints | shoulder/hip joints at pydraw's symmetric offsets | +0.005 / -0.000 / -0.009 / -0.002 | -0.06 / -0.04 / -0.02 / -0.05 | -0.08 / -0.03 / -0.02 / -0.06 | 0.0 / 0.00 / 0.3 | 70 / 81 / 38 / 15 |
| twin | far limbs copy the near limbs' angles | +0.000 / +0.000 / -0.011 / -0.001 | +0.00 / +0.02 / -0.06 / -0.01 | +0.00 / +0.03 / -0.05 / +0.01 | 5.1 / 0.02 / 0.8 | 67 / 81 / 38 / 15 |
| straight | spine curve removed (back point on the chord) | +0.007 / -0.001 / -0.001 / -0.002 | +0.02 / -0.04 / +0.01 / +0.00 | +0.02 / -0.01 / +0.00 / -0.00 | 0.1 / 0.04 / 12.1 | 66 / 81 / 38 / 15 |
| noshade | no shadow family / lit band on the figures | +0.011 / -0.000 / -0.004 / +0.003 | 0 | 0 | 0 | 45 / 81 / 11 / 42 |
| nooutline | no key line (n/a for the oil) | +0.000 / -0.000 / -0.007 / +0.006 | 0 | 0 | 0 | 67 / 31 / 38 / 77 |
| notexture | no marks / wall weave / grass hatching | +0.007 / +0.003 / -0.061 / +0.000 | 0 | 0 | 0 | 66 / 81 / 38 / 15 |
| contact | contact shadow toggled (removed; ADDED for the woodblock, which has none) | +0.005 / -0.000 / -0.000 / +0.000 | 0 | 0 | 0 | 67 / 81 / 38 / 15 |
| nohands | hands removed | +0.005 / +0.000 / -0.001 / +0.001 | -0.00 | -0.03 / -0.00 / +0.00 / -0.01 | 0 | 69 / 81 / 38 / 15 |
| fingers | 5-finger hands instead of mittens | +0.000 / +0.000 / +0.000 / -0.001 | -0.00 | -0.00 / +0.00 / +0.00 / -0.03 | 0 | 67 / 81 / 38 / 15 |

Reading: (1) the whole-picture value metrics only see layout and value decisions (upright, overlap, canon, nofg); the
pose decisions are only visible in the figure metrics (silhouette IoU, angle, gesture). At 77-113 px (ejiri) and
108-123 px (town) no figure decision moves the value map by more than .016, so a critic for people MUST use figure
metrics. (2) "notexture" on the picture-book plate (-.061) is the wall weave and floor tiles, not the figures.
(3) twin / nooverlap are n/a where the reference has no far limbs (gleaners) or no overlap (town).

## Numbers: Copy A (pydraw, 512 px) vs Copy B vs reference

Copy A frames are square and are stretched to the reference frame for measurement. Copy A figure masks: generic
segmentation in hand-given boxes; Copy A joints: hand-annotated on the canonical render (code/annot_A.json). Copy B pose
errors are 0 by construction (built on the annotated joints) and its silhouette IoU is not 1 because its masses are
built from the joints (not traced): .70-.84 is what "the artist's construction" reaches.

| metric | gleaners A / B | ejiri A / B | cald A / B | town A / B |
|---|---|---|---|---|
| value map, quartile bands, blur 6 | .368 / .732 | .322 / .459 | .381 / .547 | .372 / .555 |
| value map, absolute bands | .360 / .544 | .499 / .686 | .496 / .733 | .358 / .777 |
| squint L1 (0-255) | 48.1 / 28.1 | 36.7 / 19.2 | 30.0 / 20.2 | 52.0 / 12.1 |
| notan IoU | .57 / .86 | .40 / .59 | .48 / .66 | .38 / .67 |
| figure silhouette IoU (frame) | .25 / .84 | .00 / .70 | .10 / .84 | .09 / .78 |
| shape IoU (bbox-normalised) | .32 / .86 | .14 / .66 | .20 / .68 | .20 / .77 |
| figure height / H (ref .43 / .21 / .56 / .24) | .55* / .45 | .45* / .21 | .21-.24* / .56 | .33-.36* / .24 |
| joint angle error (deg) | 36.8 / 0 | 50.5 / 0 | 19.5 / 0 | 17.0 / 0 |
| proportion error | .35 / 0 | .34 / 0 | .13 / 0 | .39 / 0 |
| gesture error (deg) | 84.1 / 0 | 41.6 / 0 | 7.1 / 0 | 16.1 / 0 |
| head / chain (ref .151 / .220 / .206 / .317) | .188 / .151 | .188 / .220 | .208 / .206 | .199 / .317 |
| figure-ground dL (ref 75 / 44 / 34 / 35) | 74 / 67 | 30 / 81 | 47 / 38 | 85 / 15 |
| palette dE | 28.1 / 5.7 | 27.7 / 6.5 | 23.0 / 8.2 | 17.1 / 5.7 |

\* from the annotated joints (crown to lowest ankle); the segmentation-based bbox under-reads Copy A gleaners (.35).
Copy B is a diagnostic drawing, not a finished copy (the seated woman's lap, the cats and Hokusai's trees are crude;
judge the sheets by eye). Copy B misses on two numbers: town figure-ground dL (15 vs 35: the full outline, rule P8) and ejiri dL (81 vs 44:
Copy B's robes are darker and flatter than Hokusai's mixed blue / teal / skin figures).

## Pose statistics behind the rules (meas/pose_stats.txt, code/stats.py)

| statistic (mean over figures) | references (13 figures) | Copy A (12 figures) |
|---|---|---|
| figure height / H | .32 (.15-.58) | .39 (.16-.57) |
| heads tall (bbox height / head length) | standing: 3.2-4.7 (pixel villagers, book child); bent or seated adults 5.4-5.6 | standing: 4.5-6.5 |
| head length / chain length | .23 (.13-.34) | .19 (.17-.25) |
| torso tilt from vertical (deg) | 34 (0-119) | 0.7 (0-2.9) |
| spine bend at the back (deg) | 37 (0-106) | 0 |
| head vs spine turn (deg) | 27 (0-115) | 6.8 |
| elbow bend (deg) | 30 (0-127) | 15 |
| knee bend (deg) | 27 (4-89) | 14 |
| near / far limb angle difference (deg) | 18 (5-35) | 7 |
| ankle height difference / stature | .04 (0-.14) | 0 |
| head over the feet (head lengths; bent figures) | 1.1-2.1 | - (no bent figures) |
| pair overlap (share of the smaller silhouette) | .36 Millet, .41 Caldecott, touching via a pole Hokusai, 0 game scene | 0 everywhere |
| ground-line spread / stature | .32 / .86 / .08 / .02 | about .05 |

## Rules learned, by topic (P1-P10 above, P11-P18 below), with measurement and the pydraw fix

Gesture and pose
- P1 (top). Measure: torso_tilt = angle(neck -> pelvis) vs vertical; spine_bend = turn(neck, back, pelvis); knee_bend =
  turn(hip, knee, ankle); from landmarks (pydraw has them in rig/human.py Body joints; dump them per figure with the id
  buffer). Fix: pydraw/rig/pose.py verb library: add BEND (gleaning, picking up, gathering, weeding, digging, tying a
  shoe, looking for something on the ground) with tilt 60-120, spine bend 30-80, knees 5-40, near arm hanging to the
  ground under the shoulder; WIND (walking in the wind, against the wind, holding a hat) with tilt 10-30 forward,
  head down 20-30, clothing masses streaming downwind; then IK keeps the feet planted.
- P11 LINE OF ACTION AS ONE CURVE: crown, neck, back, pelvis and the support foot lie on one C or S curve; the head
  continues the spine's direction (head vs spine turn 0-30 deg standing, up to 115 when the head hangs). pydraw turns
  the head (5-14 deg) on a vertical body, which reads as a person looking round, not acting. Measure: gesture_err
  (turn angles crown-neck-pelvis-feet). At 77-297 px the curvature of the spine itself is invisible (ablation
  "straight" +-.04 IoU); the TILT of each segment is what reads.
- P12 BALANCE: the head sits over the support (within .05-.33 head lengths) for standing figures; a bent figure puts
  the head 1-2 head lengths ahead of the feet and pushes the hips back as the counterweight (all three gleaners).
  Measure: head_over_feet. Fix: pose solver constraint: centre of mass (head, torso, hips weighted 1 / 3 / 2) over
  the support polygon; when the verb tilts the torso, translate the pelvis backwards until it holds.

Grouping, scale, overlap
- P2, P3 (top). Measure: pair overlap (intersection / smaller silhouette) and ground-line spread from figure masks
  and ankles; figure height from the mask bbox. Fix: stage.py / layout: a "group" placement that staggers figures in
  depth (feet y differ by .08-.9 stature, the farther smaller by perspective) and slides them into 0.3-0.4 overlap,
  near figure in front; figure scale class from the picture type (portrait / genre / landscape-with-figures / game
  scene) not from fill-the-frame. Game-scene (side-scroller) prompts keep one ground line.
- P13 PROPS ARE HELD, NOT PLACED: the lute is on the ground next to the boy (c01, c02), the hat on a table / stump
  (e06), the sack is bigger than the man (t04), the wheat is a separate plant (g01-g04). In the references every prop
  is attached to a hand or the back and sized to the body (sack about 1 torso, mandolin about 1.2 torso). Fix:
  attach.py / rig hand anchors: a prop named with the person goes into the hand / on the back at a body-relative size.

Proportion and construction
- P4 (top). Canon ranges per style and figure size (head length / stature): painterly adult 1/7 - 1/7.5 (keep pydraw's
  table); picture-book child 1/4.5 - 1/5 (pydraw child 1/6 is too long-legged), book adult 1/5.5 - 1/6.5; pixel
  figures 100-130 px (50-65 grid px): 1/3.2 - 1/4.3, i.e. pydraw's pixel head_k must reach 1.6-2.0 there, not cap at
  1.3 (rig/body.py canon(): head_k = 1 + min(.3, (220 - px) / 300) -> raise the cap and make it per style).
- P9 (top) joints. Measure: jpos_err and shape IoU under "pjoints". Fix: rig/human.py: shoulder joints placed on the
  torso contour along the gesture (rotate the shoulder line with the rib cage, drop the near shoulder in a bend); arm
  and thigh masses start inside the torso mass so the union has no gap (pixel path: person_px.py raster joins the
  masses before the outline).
- P6 (top) bend and asymmetry. Measure: elbow_bend, knee_bend, L/R asym. Fix: pose.py: never emit mirrored limbs;
  give the far arm / leg a different phase (weight leg straight, free leg bent 10-30 deg, arms 10-40 deg apart).
- P14 BUILD BY ROLE AT SMALL SIZE: the pixel baker is a round belly mass 1.5x the man's width with short legs; the old
  man is bent under the sack; the woman is a cone (skirt) with no legs. At 54-61 grid px the build is the silhouette.
  pydraw gives all four villagers the same build and stance (t01-t04). Fix: concepts/people role -> build (heavyset,
  stooped, skirt cone) already exists in body.BUILD; apply it in the pixel path at small sizes.

Value, light, line
- P5 (top), P7 (top), P8 (top). Measure: fg_dL (figure median L vs a 4-16 px ring), shadow share per part (pixels
  darker than the part's median by > 15 L / part area), outline darkness (share of the 1-px contour ring darker than
  L 45: ansimuz 2-30%, a full black outline 100%).
- P15 ONE SATURATION ACCENT ON THE FIGURES, THE REST GREYED: the references' palettes are earthy (palette dE of
  pydraw 17-28 against them); the accent is one small saturated patch (the gleaner's red scarf and blue bonnet; the
  pixel woman's red dress). pydraw paints every garment fully saturated on a saturated green field (g01-g06).
  Same as research 19 G10.
- P16 STYLE WORDS MUST SURVIVE THE FIGURE PATH: "japanese woodblock print" gave black-outlined pixel figures with
  sunglasses on a city street (e03), "children's book illustration" gave a pixel city at dusk with 0.12 H figures
  (c01, c02), "medieval street" gave a modern road with lane markings (t01-t04). The figure is drawn by the same rig
  whatever the medium. Fix: the medium renderer (gbuf.medium_for) must also own the figure's line, fill and canon.

Detail by size
- P10 (top). Measure: share of the figure's area in parts smaller than 3 px (noise); fingers ablation.
- P17 FACES AS SYMBOLS SIZED TO THE HEAD (research 18 C3 confirmed at full figures): town heads 14-19 grid px carry
  1-px eyes and a beard / hat silhouette, no mouth; Caldecott 50-px heads carry 2-px eyes and one mouth stroke.
  pydraw's g01 / e04 faces at 40-50 px have sunglasses-like dark eye bars (e03, e04), which at that size read as masks.
- P18 CONTACT: at these sizes and styles contact shadows did not move any metric (ablation +-.005); Hokusai draws none,
  Millet uses the long dark shadow to the right as part of the value plan. Keep pydraw's contact shadow but take its
  value from the value plan (dark under dark figures on light ground), not as a fixed dark ellipse.

## What pydraw does wrong on each copy (canonical renders; all 24 in copyA/, sheet top row)

- gleaners (g01-g06): no render bends; every woman stands upright facing the viewer (tilt 0-3 deg, gesture error 84 deg
  on g01), so "gleaning" becomes "three women posing in a field". Figures .55 H in a row, no overlap, all ankles on one
  line. Saturated orange / red / blue figures on a saturated green field under a blue sky with a sun disc (palette dE
  28); the wheat is a separate plant at the side. Heads .19 of the chain (Millet .15). Painterly marks are applied over
  hard pixel-like silhouettes.
- ejiri (e01-e06): no woodblock look (black-outlined pixel figures; e03 is two .6 H figures with sunglasses on a city
  street); no wind: figures walk or stand upright, clothes hang still; e06 puts the hat on a table instead of in the
  hand. Figures .45 H (Hokusai .15-.22). Joint angle error 51 deg.
- cald (c01-c06): the picture-book prompts give a pixel city street (c01, c02) or a kitchen / park with figures .12-.24 H
  (Caldecott .50-.58), boy and woman never overlap or interact, the lute lies on the ground (c01, c02), c03 has the
  woman standing with the mandolin and the boy far away, c06 draws a cat as big as the boy. c04's seated woman is the
  best pose of the lane (thighs horizontal, shins vertical, angle error 19.5 deg overall).
- town (t01-t06): "medieval street / stone house" becomes a modern city road with lane markings (t01, t02, t04, t06) or a
  field with a small house (t03); t05 drops the people. Figures .33-.36 H, 5.5-6.5 heads tall (ansimuz 3.2-4.3);
  same build for baker, man and old man; the old man is a small distant figure, the sack is larger than a person.
  t06's woman is .75 H with her head at the frame edge. Every figure: arms as tubes outside the torso with a rim
  stripe, legs two tubes with a gap, knees slightly inward, vertical half-lit / half-dark torso split.

## Per-render diagnosis table (Copy A, 512 px)

| render | prompt (short) | what is wrong for the figures | rules |
|---|---|---|---|
| g01 | three women gleaning, oil | upright row, frontal, no overlap, saturated, wheat as plant | P1 P2 P15 P13 |
| g02 | same, seed 2 | same at sunset, figures 0.5 H in a row | P1 P2 P15 |
| g03 | women bending to pick up wheat, oil | one tiny upright woman (.15 H) + plant | P1 P3 |
| g04 | women gathering grain at evening, oil | two upright women far apart | P1 P2 |
| g05 | three women working in a field (pixel) | upright, one hand on hip, tube limbs with rim stripes | P1 P7 P9 |
| g06 | a peasant woman bending over, oil | single upright frontal woman | P1 |
| e01 | travellers walking in the wind, woodblock | pixel style, upright walkers, no wind | P1 P16 |
| e02 | same, seed 2 | same | P1 P16 |
| e03 | rice fields, Fuji, windy, ukiyo-e | city street, two .6 H walkers with dark eye bars | P3 P16 P17 |
| e04 | travellers bending against the wind | three upright figures in a row on the path | P1 P2 P11 |
| e05 | people walking in the wind (pixel) | best stride of the set, still no lean | P1 P12 |
| e06 | man holding his hat in the wind, woodblock | hat on a stump / table, figure upright | P13 P16 |
| c01 | woman on bench with lute + boy, picture book | pixel city at dusk, .12 H figures, lute on the ground | P3 P13 P16 |
| c02 | same, seed 2 | same at night | P3 P13 P16 |
| c03 | mother with mandolin + boy, kitchen, storybook | woman stands, boy far, no overlap, big table | P1 P2 P3 |
| c04 | boy next to mother on a bench, watercolor | good seated pose; .21-.24 H; no overlap, boy far away | P2 P3 P4 |
| c05 | woman playing music for a child | two standing figures, no instrument, a book on the ground | P1 P13 |
| c06 | little boy in a kitchen with a cat | cat as big as the boy, boy upright with cap | P3 P13 |
| t01 | villagers in a town street at dusk, pixel | modern road, two upright figures | P14 P16 |
| t02 | same, seed 2 | same | P14 P16 |
| t03 | four people in front of a stone house | field + small house, four .15 H figures in a row | P2 P16 |
| t04 | baker, man, old man with sack, woman | modern road, same build for all, giant sack, no woman | P4 P13 P14 |
| t05 | townsfolk, cart, street lamp | no people | P16 |
| t06 | woman in a red dress in a town street | .75 H, head at the frame edge, tube arms | P3 P7 P9 |

Seen at 384 px in the first pass too (copyA384/): the same compositions, so these are decisions, not resolution.

## Measurement recipes (code/measure.py, code/stats.py)

- Landmarks per figure: crown, head, chin, neck, back (optional, the top of the spine curve), pelvis, sh / el / wr,
  hip / kn / an / toe, far side with suffix 2. Reference: hand-annotated (code/cfg_*.json). pydraw: these exist as
  rig joints (rig/human.py Body: head_c, neck_base, root, sho, elbows, wrists, hips, knees, ankles); exporting their
  projected 2D positions with the id buffer would make every number below automatic on pydraw's own renders.
- chain length L = |crown-chin| + spine (neck-back-pelvis) + |hip-kn| + |kn-an|: a pose-invariant stature; all
  proportions are bone / L.
- ang_err: mean |angle difference| over bones present in both (head axis, spine, upper / fore arm, thigh / shin, both
  sides). prop_err: mean relative error of bone / L. gest_err: mean |difference| of the turn angles crown-neck-pelvis-
  mid-ankle and neck-back-pelvis. head_ratio = |crown-chin| / L.
- Figure masks: union of the figure polygons (reference), exact masks (Copy B), generic segmentation in a box (Copy A).
  silhouette IoU in the frame and shape IoU after bbox normalisation; pair overlap = intersection / smaller area;
  ground-line spread = (max - min ankle y) / mean stature.
- Whole-picture value: research 19 measure_scene.py (value map at blur 6, squint L1, notan IoU, fig-ground dL against a
  4-16 px ring, contact dL, palette dE).
- Gates a critic could use on pydraw's own landmark dump (no reference needed): torso tilt in the verb's range (P1),
  head ratio in the style / size range (P4), elbow / knee bend > 10 deg for at least one limb and near / far
  difference > 8 deg (P6), pair overlap 0.2-0.45 for groups (P2), fig-ground dL >= 35 (P5), share of the contour
  ring darker than L 45 <= 30% for pixel figures (P8).

## Methods from Copy B that generalise (and what does not)

- The build order: line of action through joints -> masses from the joints (head ellipse, torso swept along the
  gesture spline with a width profile shoulders-waist-hips, tapered limbs, garments as polygons anchored to the nearest
  joint so they follow a re-posed skeleton) -> overlap order (far limbs, body, near limbs, head) -> shadow family as
  "part minus part shifted toward the light" with a shift of 0.2-0.4 of the part's extent -> line as laid -> features
  as symbols. This is figkit.py: 2-4 s per picture, and every ablation is a change of joints, not a redraw. It is the
  2D-first path research 18 asked for, extended from heads to whole figures; pydraw/figure/ could grow a "body" stage
  with the same data (joints + parts + anchors).
- What must not ship: the joint coordinates, polygons and hex colours in copyB_*.py and cfg_*.json; they describe four
  pictures. The ranges in this report come from 13 annotated figures in four pictures; widen them with the other copy
  lanes and the literature (Loomis canons) before using them as hard gates.

## Sources

- References and licences: out/copy20/people/ref/SOURCES.md (Millet PD, Hokusai Met CC0, Caldecott PD, ansimuz CC0).
- Line of action, gesture before construction, avoid twinning: Walt Stanchfield, Drawn to Life (Disney gesture
  class notes, Focal Press 2009); Preston Blair, Cartoon Animation (Walter Foster, 1994) (from memory, not verified
  this round).
- Canon by age (adult 7.5-8 heads, small children 4-5 heads; the head carries identity in small figures): Andrew Loomis,
  Figure Drawing for All It's Worth (1943), chapter on proportion (from memory; pydraw's rig/body.py already cites it).
- Balance (centre of gravity over the supporting foot), overlap and grouping of figures: Andrew Loomis, Creative
  Illustration (1947); Michael Hampton, Figure Drawing: Design and Invention (2009) (from memory, not verified).
- Selective outline (sel-out) and big heads on small sprites: pixel-art practice as taught in Pedro Medeiros' pixel art
  tutorials (https://saint11.org/blog/pixel-art-tutorials/) and Slynyrd's Pixelblog (https://www.slynyrd.com/pixelblog-catalogue)
  (from memory, URLs not re-fetched this round); measured here on the ansimuz scene.
- Designed shadow family and value plan: research 18 copy_rules.md (C1, C2, A2) and research 19 copy_scene.md (G7, G10).

## Files

- code/: figkit.py (2D figure kit: gesture -> masses -> shadow family -> line; joint ablations), kit.py (research 19
  painting kit), copyB_{gleaners,ejiri,cald,town}.py (flags OFF= / POSE= / SET=), measure.py (figure metrics) +
  measure_scene.py (research 19 whole-picture metrics), stats.py, sheet.py, ablate.sh, gridcrop.py / overlay.py
  (annotation helpers), cfg_*.json (annotations), annot_A.json (Copy A annotations), fetch*.py, run_copyA.sh,
  copyA_jobs.txt.
- copyA/<ref>/*.png + .log (24 renders, 512 px, -v traces), copyA384/ (first pass), copyB/, abl/ (64 ablations +
  .npz with masks and joints), meas/ (*_abl.txt/.json, *_AB.json, pose_stats.txt, ablation_table.md), study/
  (annotation overlays, comparisons, grids), *_sheet.png.
