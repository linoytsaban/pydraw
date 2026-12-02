# Copy lane "room" (research 19): copying a still life and a night interior as whole pictures

Work dir: out/copy19/room/ (ref/, code/, copyA/, copyB/, ann/, scores_*.json, sheet_still.png, sheet_room.png).
Method: the wave-17 master-copy method (docs/research18/copy_rules.md) applied to WHOLE pictures. Copy A = pydraw
renders of the closest prompts (32 renders over 2 sweeps). Copy B = a hand-placed numpy/PIL script that never reads the
reference, built in the painter's order, with every decision behind a switch. Then one decision off at a time and measure.
Copy B coordinates and palettes were typed after studying the reference: its absolute scores are an upper bound and its
numbers must never be shipped. The ablation deltas and the Copy A diagnosis are the evidence.

| ref | reference (licence) | Copy A (pydraw) | Copy B (2D) |
|---|---|---|---|
| still | Henri Fantin-Latour, Still Life with Roses and Fruit, 1863 (Met 436292, Open Access CC0) | val4@6 .224 (closest wording), .597 best of 16 | .841 |
| room | Vilhelm Hammershoi, Moonlight, Strandgade 30, 1900-06 (Met 441933, Open Access CC0) | val4@6 .553 (closest wording), .731 best of 16 | .826 |

Copy B renders in about 4 s (still) and 3 s (room); Copy A takes 8-11 s per render.

## Top 10 rules that would most improve our still lifes and interiors

1. S1 VALUE PLAN FIRST, for the whole picture. Choose the key and 4 bands before any object. Turning this off is the
   biggest drop for both references: val4@6 .841 -> .096 (still), .826 -> .090 (room). No other single decision drops more
   than .19. Turning everything off gives the same result as turning off the plan alone (.154 / .067).
2. S2 THE GROUND OPPOSES THE SUBJECT. A light subject (white roses) sits on a ground 2 bands darker. Flipping only the
   wall to a light value costs .841 -> .310 and notan .834 -> .312. pydraw picks a dark backdrop at random (45%). Adding
   "against a dark background" to the prompt moved Copy A from .224 to .488.
3. S3 FILL THE FRAME AND GROUP. The group spans 0.75-0.95 of the frame width. The largest mass is 3-5x the next one.
   1-2 pairs overlap, and the gaps are uneven. Copy A's group is 0.31 wide with a 10.7:1 mass ratio. Shrinking Copy B's
   group to 0.4x and centring it costs .841 -> .649, notan .834 -> .400, bright_err .07 -> .49. An even row with no
   overlap costs .841 -> .700, notan .656.
4. S6 IN A WINDOW-LIT INTERIOR, THE LIGHT POOL IS THE BRIGHTEST SHAPE, and it is the window projected onto the floor
   (sheared, foreshortened, panes ~10% larger, 2-3 px penumbra). Removing the pool sends bright_err .04 -> .43 (the eye
   lands on the wrong place) and the pool-window L1 11 -> 26. A rectangle under the window instead of the projection
   gives bright_err .17. Copy A's brightest thing is the white window frame (bright_err .46).
5. S8 NIGHT IS VALUE AND LOW CHROMA, NOT BLUE. The reference has chroma95 13.6. Copy A has 33-43. A blue cast on Copy B
   leaves every value metric unchanged (.827) but moves palette dE 3.1 -> 38.9 and chroma95 10 -> 58.
6. S4 PUT THE PLANE BREAK LOW AND THE EYE LEVEL IN THE MIDDLE. For an upright still life, the table back edge sits at
   0.65-0.75 H (reference .70; pydraw yb_target .40-.50 gave .48). For a wall-facing interior, the floor line sits at
   ~0.8 H with the eye at ~0.5 H (reference .79; Copy A .56, a horizon at 0.55).
7. S5 DRAW ELLIPSES FROM THE EYE LEVEL: ry/rx = |y - eye| / D with D = 1.6 H. Copy A draws no ellipses (the vase is a
   silhouette). Value metrics cannot see this (val4 unchanged when the foot is wrong), so it needs its own check (ell_err
   0 -> .34).
8. S7 THE LIGHT GRADIENT FOLLOWS WHERE THE LIGHT LANDS. In the moonlit room, the lower walls are lighter than the upper
   walls because the floor pool bounces light up: background dL/dy is +20 L per frame height. The radial-from-window
   falloff I typed was wrong: removing it improved global val4 .826 -> .847, although the door got worse (5.9 -> 7.4).
   Copy A has the opposite sign (-5).
9. S9 KEEP COLOUR CONCENTRATED. Median chroma is <= 15 in all 4 public-domain references I measured (13, 1, 14, 10).
   Copy A spends its chroma on the centre (purple grapes, a blue vase, a blue night).
10. S10 MASSES, THEN MARKS SCALED TO THE PAINTER. Marks are the third-biggest decision for the oil still life
    (.841 -> .804, pear L1 8.7 -> 11.5). In the soft Hammershoi, oil-amplitude marks hurt (removing them gave
    .826 -> .833). Set the mark amplitude by the picture's own local value variation.

## Full rule list (S1-S12)

Sources: the two references (measured), two more PD still lifes measured for ranges (Willem Kalf, Still Life with Fruit,
Glassware, and a Wanli Bowl, 1659, Met 436805; Renoir, Still Life with Peaches, 1881, Met 437429; both CC0). The atelier
practice of thumbnail / notan / value study before colour (Loomis, Creative Illustration; Carlson, Guide to Landscape
Painting, from memory). Ellipse construction relative to eye level (standard perspective texts, from memory). Wave-17
rules C1-C9.

### Value and planning
- S1 Value plan first. Before placing objects: (a) choose the key (median L); (b) choose 4 bands; (c) give the top band
  to the focal shape only, and the bottom band to the ground or floor. Reference numbers (Lab L, 384 px): still median
  19, L2 5, L98 82, dark notan share .82; room median 33, L2 18, L98 66 (a night interior compresses the range to ~48 L),
  dark notan share .60. Across the 3 still lifes the median is 8-51 and the dark notan share .55-.84: the darks are the
  majority and the lights are reserved. Measure: val4@s (s = 2, 6, 12), squint L1, value histogram intersection, notan
  IoU, and the share of the top-3% L pixels inside the focal object's mask (aim >= .7). Ablation: no_plan
  .841 -> .096 / .826 -> .090. This extends C1 to whole pictures.
- S2 Figure-ground by value. The subject's local value decides the ground: a pale subject gets a ground of L 10-25 with
  >= 40 L separation; a dark subject gets a light ground. Measure: |median L(subject mask) - median L(ground)| and the
  notan IoU. Ablation: lightground .841 -> .310; wall-shadow window L1 5 -> 41.
- S9 Colour is concentrated. Median chroma <= 15. The saturated accent is <= 5% of the area. chroma95 / chroma50 is
  about 3-4 in the oil still lifes (52/13, 41/14). The most saturated object need NOT be the lightest one: the
  bright-to-saturated centroid distance is .64 / .02 / .31 / .07 across the 4 references, so there is no rule there.
  Measure: chroma percentiles, the centroid of the top-5% chroma pixels (sat_err).
- S8 Night = low key + low chroma. A night interior keeps chroma95 <= 20 and a near-neutral, warm-grey palette (the
  reference is warm violet-brown). Measure: chroma95, palette dE. Ablation: bluecast leaves val4 unchanged and moves
  pal_dE 3 -> 39, chroma95 10 -> 58.

### Composition and space
- S3 Fill and group. Group width 0.75-0.95 W. The group's bottom (its contact line) sits 0.85-0.93 H. Ratio of the
  largest mass to the next: 3-5 (reference 4.3, B 2.9, A 10.7). 1-2 overlapping pairs. Gap CV > .05 (no even rhythm).
  One light mass made of the grouped roses (the light notan shape) instead of separate blobs. Measure: annotated or
  segmented boxes give group_w, size ratio, overlaps, gap_cv; the notan IoU. Ablations: small .649 / notan .400;
  no_overlap .700 / notan .656 / roses window 8.6 -> 19.6.
- S4 Plane break and eye level. Still life (upright subject): table back edge 0.62-0.75 H; eye level ~0.40 H, read from
  the ellipses. Wall-facing interior: floor line 0.75-0.8 H, eye ~0.5 H, the far wall frontal (one-point). Measure: the
  hand-read plane_y (the automatic row-median detector was unreliable on the soft table edge: .84 against a true .70),
  plane_err. Copy A: .48 (still), .56 (room).
- S5 Ellipses from one eye level. ry/rx = clip(|y_center - eye| / D, 0, 1) with D = 1.6 H. Lower ellipses are rounder
  (monotone). Every opening, foot, plate, cup and the grapes' plate gets one. Measure: ell_err and ell_monotone on the
  annotated ellipses. Ablation: no_ellipse ell_err .34, every value metric unchanged (a structural check is needed).

### Light
- S6 The light pool. A window-lit interior has one pool: (a) it is the brightest region, with peak minus median about
  +34 L (reference 33.7); (b) it is the window projected along the light onto the floor plane; (c) the pane rows
  foreshorten (y step ~0.55 per unit of window height in this view) and shear away from the light; (d) the panes cast
  ~10% larger than the glass (light wraps the bars); (e) the penumbra is 2-3 px; (f) a scattered glow of ~20 px goes
  around it. Measure: bright_err (centroid of the top-3% L), pool window L1, pool_half (the radial half-distance: 40 px
  in the reference, 16 in B, too tight). Ablations: no_pool bright_err .43, pool L1 26, notan .45; no_project pool L1
  13.6, bright_err .17, pool_half 8.
- S7 The gradient follows the light's landing place. Lower walls are lighter near a floor pool (bounce); the ceiling and
  upper corners are dark. Background dL/dy: reference +20, B +12, Copy A -5 (room) and -11 (still, lighter at the top).
  In the still life the wall falloff is weak (+11 down, +1 across). A radial falloff from the window is the wrong model:
  no_falloff improved val4 (.847) and the left wall, but worsened the door and the window. Measure: a linear fit of
  sigma-12 L over (x, y) in the background region (grad_dir).
- S11 Local light decisions (cast shadows, reflected light, form ramps, accents). At 384 px they are small and local.
  Cast shadows: the wall-shadow window L1 goes 5.0 -> 6.6 when they are off; all of them point away from one light
  (spread < 30 deg; reference 28, B 25, Copy A 8 but toward the other side). Reflected light: delta ~0. Form ramps:
  val4 .841 -> .836, pal_dE 5.7 -> 7.0. Lit sill and bay return accents: removing them slightly IMPROVED the window
  (7.9 -> 7.2), so I typed them too bright. Priority is far below S1-S6.

### Edges and marks
- S10 Marks after masses, scaled to the painter. Oil still life: no_marks .841 -> .804, roses window 8.6 -> 10.6, pear
  8.7 -> 11.5. Hammershoi: oil-like strokes and grain at 3.5% amplitude hurt slightly (no_marks .833). Rule: mark
  amplitude <= the reference style's local value std in flat regions (measure: sqL1@2 in a flat wall window).
- S12 Edges. The edge plan as typed did not move any metric (edge_hard_L1 .197 planned vs .158 uniform). But the
  reference's focal lit edges are HARDER than ours (hard_d_roses -0.33, hard_d_pear -0.18). Rule: on the focal object's
  lit side, g1/g4 >= 1.6 (a step edge); lost edges (g1/g4 < 1.15) only in the darkest band (the vase glass against the
  wall). Measure: per-window hardness (mean g1/g4 on the window's top-20% gradients).

## Measurement recipes (out/copy19/room/code/measure.py)
All at 384x384, Lab L. Image-only: val4@2/6/12 (4 equal L bands after a sigma blur), sqL1@6/12, hist_int (16 bins),
key (median, L2, L98), notan_iou (each image cut at its own Otsu after sigma 4; mean IoU of the dark and light sets),
focal (max of |L_s4 - L_s24| blurred), bright_c (centroid of the top 3% L), sat_top_c (top 5% chroma), pal_dE
(8-colour k-means), edge_hard (g1/g4 on the top-10% gradients: hard >= 1.6, soft 1.15-1.6, lost < 1.15), edge_f1,
grad_dir (background linear fit), pool (radial profile around the brightest blob). Windowed (--win, never diluted by
area): wL1_<name>, whard_<name>, hard_d_<name>. From the annotation JSON (hand-read for the reference and Copy A,
emitted by the Copy B scripts): eye_y, plane_y, ellipses -> ell_err and monotone, objects -> overlaps, gap_cv, group_w,
size ratio, shadows -> direction and spread.
Blind spots: global value metrics cannot see ellipses, hue casts, edge plans or shadows, so each needs its own check
(ell_err, pal_dE and chroma95, the windowed hardness, the shadow spread). The notan metric is weak in low-contrast
pictures (the room's B reaches only .52). The automatic plane detector failed on a soft table edge.

## Numbers (copy vs reference)

Still life (Fantin-Latour). A01 = "white roses in a glass vase with grapes and a pear on a wooden table, oil painting"
seed 1; A11 = "a vase of white roses against a dark background, oil painting"; A10 = "a vase of roses on a table"
(the best val4 of 16, pixel default).

| copy | val4@2 | val4@6 | val4@12 | sqL1@6 | hist_int | key | notan | focal_err | bright_err | plane_err | pal_dE | chroma95 | sat_err | edge_f1 | group_w | mass ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference | 1 | 1 | 1 | 0 | 1 | 19 | 1 | 0 | 0 | 0 | 0 | 52.0 | 0 | 1 | .945 | 4.3 |
| Copy B | .813 | .841 | .875 | 4.6 | .889 | 19 | .834 | .029 | .066 | 0 | 5.7 | 51.5 | .005 | .775 | .805 | 2.9 |
| A01 | .211 | .224 | .232 | 27.2 | .503 | 43 | .316 | .521 | .073 | .221 | 12.8 | 29.3 | .564 | .323 | .312 | 10.7 |
| A11 | .492 | .488 | .483 | 17.0 | .699 | 23 | .355 | .367 | .226 | .349 | 12.7 | 40.9 | .217 | .284 | - | - |
| A10 | .622 | .597 | .561 | 14.0 | .683 | 20 | .436 | .376 | .202 | .078 | 11.3 | 12.9 | .439 | .307 | - | - |

Room (Hammershoi). A03 = "an empty room at night with moonlight through a window and a door, oil painting" seed 3;
A12 = "a dim empty living room with grey walls and a white door, moonlight through the window, muted colours, oil
painting" (the best val4 of 16).

| copy | val4@2 | val4@6 | val4@12 | sqL1@6 | hist_int | key | notan | focal_err | bright_err | plane_err | pal_dE | chroma95 | pool_contrast | pool_half | grad (dx, dy) | edge_f1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference | 1 | 1 | 1 | 0 | 1 | 33 | 1 | 0 | 0 | 0 | 0 | 13.6 | 33.7 | 40 | -7, +20 | 1 |
| Copy B | .790 | .826 | .836 | 6.2 | .845 | 32 | .518 | .153 | .043 | 0 | 3.1 | 10.3 | 28.3 | 16 | +4, +12 | .680 |
| A03 | .479 | .553 | .661 | 11.5 | .735 | 32 | .349 | .324 | .461 | .234 | 25.4 | 42.5 | 49.2 | 16 | -6, -5 | .395 |
| A12 | .663 | .731 | .807 | 8.5 | .702 | 37 | .331 | .614 | .403 | .109 | 13.0 | 36.7 | 28.6 | 8 | -1, +14 | .293 |

Copy A sweep (val4@6 over 16 renders each): still .185-.597 (the light-wall renders .19-.31, the dark-ground renders
.47-.60); room .267-.731. Prompts and seeds are in out/copy19/room/copyA/prompts.txt, all scores in scores_*.json.

## Ablations (Copy B, one decision off)

Still life. The window columns are per-region squint L1 (lower is better).

| variant | val4@6 | sqL1@6 | notan | pal_dE | bright_err | roses | vase | contact | pear | wall shadow | other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Copy B | .841 | 4.6 | .834 | 5.7 | .066 | 8.6 | 6.5 | 8.9 | 8.7 | 5.0 | |
| no value plan | .096 | 36.1 | .344 | 22.8 | .022 | 35.0 | 37.1 | 22.0 | 28.8 | 43.9 | |
| light wall only | .310 | 29.0 | .312 | 11.4 | .073 | 29.4 | 20.1 | 8.9 | 21.8 | 41.1 | |
| small centred group (0.4x) | .649 | 12.1 | .400 | 5.6 | .492 | 22.8 | 11.7 | 13.8 | 19.7 | 7.9 | group_w .32 |
| even row, no overlap | .700 | 8.7 | .656 | 6.0 | .075 | 19.6 | 10.0 | 11.2 | 9.7 | 9.0 | gap_cv .08 |
| no marks | .804 | 5.7 | .841 | 6.3 | .069 | 10.6 | 6.7 | 10.3 | 11.5 | 4.9 | |
| flat local colour (no form) | .836 | 4.6 | .823 | 7.0 | .024 | 8.7 | 7.0 | 8.4 | 9.1 | 4.9 | pear hardness +.12 |
| no cast shadows | .840 | 4.7 | .836 | 5.6 | .066 | 8.6 | 6.9 | 8.8 | 8.7 | 6.6 | |
| wrong ellipse (foot 0.6) | .843 | 4.6 | .834 | 5.7 | .066 | 8.6 | 6.5 | 8.9 | 8.7 | 5.0 | ell_err .34 |
| uniform edges | .842 | 4.6 | .834 | 5.8 | .066 | 8.5 | 6.4 | 8.8 | 8.5 | 4.9 | edge_hard_L1 .158 vs .197 |
| no reflected light | .841 | 4.6 | .838 | 5.7 | .066 | 8.6 | 6.5 | 8.9 | 8.6 | 5.0 | |
| flat wall (no gradient) | .848 | 4.4 | .833 | 5.8 | .066 | 8.4 | 6.7 | 8.8 | 8.8 | 4.8 | |
| everything off | .154 | 37.0 | .262 | 22.6 | .125 | 37.4 | 42.2 | 21.8 | 28.5 | 47.7 | |

Room.

| variant | val4@6 | sqL1@6 | notan | pal_dE | chroma95 | bright_err | pool | window | door | left wall | floor | pool_half |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Copy B | .826 | 6.2 | .518 | 3.1 | 10.3 | .043 | 11.1 | 7.9 | 5.9 | 6.8 | 7.8 | 16 |
| no value plan | .090 | 37.0 | .340 | 16.1 | 21.5 | .244 | 12.4 | 39.5 | 44.6 | 39.8 | 16.9 | 16 |
| no light pool | .789 | 8.0 | .450 | 3.2 | 10.1 | .426 | 26.3 | 7.9 | 5.8 | 7.1 | 14.5 | 16 |
| pool not projected (rectangle) | .811 | 6.5 | .511 | 3.1 | 10.4 | .169 | 13.6 | 7.9 | 5.9 | 6.8 | 8.9 | 8 |
| no falloff / bounce | .847 | 6.1 | .486 | 3.3 | 10.7 | .070 | 9.7 | 8.5 | 7.4 | 5.8 | 6.4 | 24 |
| no light accents | .827 | 6.1 | .511 | 3.0 | 10.3 | .058 | 11.1 | 7.2 | 5.9 | 6.8 | 7.8 | 16 |
| uniform edges | .829 | 6.2 | .514 | 3.4 | 10.3 | .035 | 10.8 | 7.7 | 6.0 | 6.7 | 7.7 | 16 |
| no marks | .833 | 6.0 | .520 | 3.2 | 10.3 | .062 | 9.5 | 8.0 | 6.2 | 6.6 | 6.9 | 16 |
| blue night cast | .827 | 6.2 | .516 | 38.9 | 58.3 | .042 | 10.9 | 7.9 | 6.0 | 6.6 | 7.6 | 16 |
| everything off | .067 | 39.7 | .309 | 18.3 | 21.5 | .449 | 14.3 | 37.5 | 50.6 | 44.0 | 20.3 | 32 |

Decision ranking by measured damage (both pictures): value plan >> figure-ground ground value > frame fill and grouping >
light pool (as the brightest shape) > marks > projection of the pool > form ramps / cast shadows > reflected light, edge
plan. Structural decisions that value metrics cannot see (ellipses, hue cast) need their own checks.

## Why Copy A is far off, by decision

Still life (A01, the closest wording):
- Value plan: the key is 43 vs 19. The wall is the lightest large area (light-wall backdrop chosen at random in
  stilllife._bg_colours, 55% light). The white roses sit on a near-white wall, so there is no figure-ground (notan
  .316).
- Frame and group: group width .31, centred. The pear and grapes are 1/10 of the bouquet. The framing
  `s = min(W*.74/gw, H*.66/gh)` lets the tall bouquet set the scale.
- Plane and eye: the table back edge is at .48 (yb_target uniform(.4, .5)), the camera elevation 19-25 deg. The vase
  neck sits exactly on the table edge (a tangent).
- Ellipses: none drawn. The vase is a silhouette with no opening or foot ellipse.
- Colour: local colours at full chroma in the centre (purple grapes, light-blue vase); chroma95 29 vs 52. The pear,
  which carries the reference's chroma, is tiny.
- Light: a window on the left, so the cast shadows go right (consistent, spread 8 deg, opposite the reference's).
- Marks: a uniform oil-stroke texture over the wall at the same amplitude as the objects. The wall is busier than
  the subject.
- Vocab: "against a dark background" fixes the key (.488) but not the scale or the plane. "in a dark room" turns the
  still life into a room scene with a tiny table (.185).

Room (A03):
- Parsing: "and a door" is read as a feature of the window and dropped. The entity "window" is drawn as a big
  free-standing white window (left) beside the room's own window with the moon; "empty" and "through" are unknown
  words. In other seeds "white door" became a beige brick slab (A12) or a second window.
- Value plan: the white window frame is the brightest shape (bright_err .46). The floor pool is a 30% blend of
  (150, 170, 230) in atmos.night_room, drawn over the living-room rug trapezoid, so the pool reads as a rug.
- Colour: night_room multiplies the backdrop by (.74, .8, 1.0) and adds (4, 8, 26): chroma95 42 vs 14.
- Camera: horizon at y=213 (.55). The floor takes 45% of the frame; the reference's floor takes 21%. Mood "lonely"
  shrinks the subject x0.69.
- Light shape: the pool is a soft, rug-sized trapezoid without the pane pattern's foreshortening, and no bounce
  lightens the lower walls (grad dy -5 vs +20).

## What generalises (methods for any still life / interior prompt in our vocab)
Never ship the hand-typed coordinates or palettes from still_b.py / room_b.py. What carries over are these
procedures, run before rendering:
1. Plan values from the prompt: identify the focal subject and its local value; set the key and 4 bands; give the top
   band to the focal shape (the subject in a still life, the pool or the lamp in an interior) and the ground to the
   opposite end of the scale (S1, S2). Check: top-3% L share in the focal mask >= .7.
2. Frame: group width 0.75-0.95 W, contact line 0.85-0.93 H, mass ratio 3-5, 1-2 overlaps, uneven gaps; let a tall
   bouquet crop or reach 0.05 H from the top rather than shrink the group (S3).
3. Camera: still life table back edge 0.62-0.75 H, eye ~0.4 H; wall-facing interior floor line 0.75-0.8 H, eye ~0.5 H;
   every ellipse from the one eye level with D = 1.6 H (S4, S5).
4. Light shape: one light pool per light; the window pool is the brightest shape, projected (shear, foreshortening,
   pane growth ~10%, penumbra 2-3 px, ~20 px glow); lamp pools fall off with radius; the walls get the bounce near the
   pool (S6, S7).
5. Colour last and concentrated: median chroma <= 15, night chroma95 <= 20, the accent <= 5% of the area (S8, S9).
6. Marks scaled to the style's local value variation, after the masses (S10); hard edges only on the focal lit side
   (S12).
7. Measure every render with the recipes above, including the structural checks that value metrics miss.

## Gap list for pydraw (in code terms)
- G1 stilllife._bg_colours: the dark backdrop is a coin flip (45%, 40% with a window). Decide it from the subject's
  value: pale subjects (white roses, lemons, porcelain) get a dark ground (L 10-25); dark subjects get a light one.
- G2 stilllife framing: yb_target uniform(.4, .5) -> .62-.72 for upright subjects; the group scale lets the tallest
  object set s, so the group ends up 0.31 W. Allow the group to reach 0.85-0.9 H and scale the small things up to a
  3-5 mass ratio.
- G3 Still-life vessels: draw opening, rim and foot ellipses from the eye level (ry/rx = |y - eye| / 1.6 H). Avoid
  the vase-neck / table-edge tangent.
- G4 The language layer: "door" is a feature of a window and is dropped; make it an object (a panelled leaf with a
  casing on the wall). "empty" (= no dressing), "through" (light through a window = the pool) are unknown.
- G5 atmos.night_room: drop the blue multiply (keep chroma95 <= 20, warm grey); make the window patch the brightest
  shape (the top band, not a 30% blend), projected from the actual window panes with penumbra and glow, and never
  drawn on top of the rug (or omit the rug under a pool).
- G6 Room camera: the horizon at .55 gives 45% floor. For a wall-facing room, put the floor line at .75-.8 and the eye
  at ~.5.
- G7 Light gradients: add bounce from a floor pool to the lower walls and darken the ceiling corners, instead of a
  radial falloff from the window.
- G8 Mood "lonely/empty" shrinks the subject x0.69. That conflicts with S3 when the room itself is the subject.
- G9 Oil marks: one stroke amplitude for every scene. Scale it to the planned value variation per region (quiet in the
  ground, active on the focal).
- G10 Critic: add the structural checks (ell_err, plane_y, pool brightness rank, chroma95 by time of day, top-3% L
  share in the focal mask). Value metrics alone missed ellipses, hue casts and edges in every ablation here.

## Caveats
- One reference per category. Ranges come from the two references plus two more measured still lifes (Kalf, Renoir),
  and they are provisional until a held-out set is measured.
- Copy B was hand-tuned while looking at the difference grids, so its absolute scores are an upper bound.
- Some typed decisions were wrong and the numbers show it (the radial falloff, the accents too bright, oil-amplitude
  grain on a Hammershoi). I report them as measured; they are part of the lesson (S7, S10, S11).
- Edge and shadow decisions are below the resolution of the global metrics at 384 px. Their windowed effects are
  small but real.

## Files
- References and licences: out/copy19/room/ref/SOURCES.md (Met Open Access CC0; Wikimedia and AIC IIIF were
  unreachable from this box).
- Code: out/copy19/room/code/ (kit.py = the wave-17 paint kit at 384 px plus form_light / grain / ell_mask; still_b.py,
  room_b.py = Copy B with switches; measure.py; ablate.sh; small.py, cast.py = post ablations; sheet.py; study.py,
  ruler.py, diffgrid.py = study tools; render_a.sh, render_a2.sh = the Copy A sweeps).
- Annotations: out/copy19/room/ann/. Scores: out/copy19/room/scores_still.json, scores_room.json.
- Sheets: out/copy19/room/sheet_still.png, out/copy19/room/sheet_room.png.
