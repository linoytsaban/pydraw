# Copy study, whole landscapes (round 19, lane "land")

Two free-licence landscapes were copied twice in pure code: Copy A with pydraw (prompt only), Copy B as a hand-placed
2D script (numpy + PIL, never reads the reference), then one Copy B decision was turned off at a time and everything was
measured against the reference. Work dir: out/copy19/land/ (ref/, code/, bier/, pix/, study/). References are study and
measurement data only. The coordinates and colours in code/copyB_*.py describe one picture each and must never ship;
only the METHODS and the numeric ranges below should.

| ref | licence | Copy A prompts | Copy B |
|---|---|---|---|
| Albert Bierstadt, Sierra Nevada Morning, 1870, oil, 512x329 | public domain | 16 renders, 11 wordings, "oil painting" | code/copyB_bier.py, 3.7 s |
| ansimuz, Mountain at Dusk Background, 272x160 pixel art | CC0 | 15 renders, 11 wordings, default pixel style | code/copyB_pix.py, < 1 s |

Sheets: out/copy19/land/bier/sheet.png and out/copy19/land/pix/sheet.png (reference | best Copy A | Copy B | ablations,
numbers under each tile). Copy A render time ~16 s each at 384 px.

Caveat (same as wave 17): Copy B shapes were typed after studying the image, so its placement scores are an upper bound.
The ablation deltas and the reference-free statistics are the fair evidence. pydraw renders square only, so Copy A is
stretched to the reference frame before measuring.

## Top 10 rules that would most improve our landscapes

1. L1 Value plan by depth layer first: sky, far, mid, near get fixed values before any object is drawn (far within
   about 10 L* of the sky, near 25-40 L* darker than far). No-value-plan ablation: squint L1 +14.9 (painted) and +7.2
   (pixel), the largest loss of any decision, about the whole Copy A gap.
2. L2 Full value range with a reserved dark: 5th percentile L* <= 15, 95th >= 80. Our renders sit at p5 = 33-40.
3. L3 Notan as two interlocking shapes: ONE connected light shape and ONE connected dark shape (both references: 1 and 1),
   light share 0.3-0.8, never 0.5 by default. Our renders give 2-8 light shapes.
4. L5 Aerial perspective as value first, chroma second: far layer light and low contrast; the most saturated 5% of
   pixels never in the sky (references: 0-1% in the sky; our renders 44-100%).
5. L6 One designed light: a light funnel or pool that leads to the focal point, where the lightest light meets the
   darkest dark on a third line. No-focal ablation: squint +2.4, light-centroid error 0.04 -> 0.28.
6. L8 Rhythm, never a comb: unequal peaks (dominant 1.15-1.5x the next), gaps with CV 0.3-0.6, overlapping silhouettes.
   Our mountains are equal triangles at equal spacing with identical snow caps.
7. L7 Asymmetry: mirror symmetry of the row-detrended value map <= 0.35 (references 0.13 and 0.06; our framing-pine scenes
   0.60-0.85). No mirrored repoussoir pairs.
8. L9 Sky perspective: clouds shrink and flatten toward the horizon (width 22-33% W high in the sky, 5-12% W near the
   horizon). Ablation: squint +2.2, notan3 -0.16, edge F1 -0.27.
9. L10 No outlines on landscape masses; separate by value. Outline ablation (pixel): squint +2.7, notan3 -0.11.
10. L15 Scene grammar must keep every named landscape element and bind adjectives to the right noun: "mountains" vanished
    in 13 of 15 pixel renders, "storm" turned a lake into a beach or night, "green" painted the clouds green.

## Rules (numbered L1..L15), grouped by topic

Sources: the two references (measured here); John F. Carlson, Carlson's Guide to Landscape Painting (1929/1958),
chapters on the angles (plane theory) and aerial perspective (from memory, not re-verified against the text this round);
Edgar Payne, Composition of Outdoor Painting (1941), the armature / "steelyard" and unequal-mass ideas (from memory);
Arthur Wesley Dow, Composition (1899), notan (from memory); the wave-17 rules C1-C9 (docs/research18/copy_rules.md),
which these extend from portraits to whole pictures. Numbers below come from the measurements in this study unless
marked otherwise.

### Value and notan

**L1 Value plan by depth layer (extends C1).** Before drawing objects, assign every depth layer a value band.
Measured: Bierstadt sky 60, far 61, mid 26, near 26 L*; ansimuz sky 64, far (mountains) 51, near (forest) 11.
Rule: far = sky +-12 L*; near = far - (25..40) L*; mid lies between or joins the near band. Within one layer the
value spread (std) stays 5-13 L*.
Measure: mean L* per depth label (dp_*_L in measure.py) or, reference-free, mean of the top / middle / bottom third
(ruleprobe.py). Ablation evidence: vplan off -> squint +14.9 / +7.2, notan3 -0.28 / -0.31, depth error +11.8 / +11.4,
palette dE +20 / +10.
Breaks it: w16_15 (mountain lake): thirds 62 / 55 / 46, only 16 L* from top to bottom; w16_17, w16_21, w16_55 similar
(top-bottom 17, 18, 21). Copy A of Bierstadt: far 49, mid 51, near 45 (no separation at all). Copy A of the pixel scene:
forest 39-44 L* where the reference forest is 11.
Fix in pydraw terms: a scene-level plan stage that sets per-layer L* targets from the time of day and mood, then shades
every object inside its layer's band (objects keep hue, the plan owns value).

**L2 Reserve the extremes.** p5 <= 15 L*, p95 >= 80 L*, range >= 60 (references: 14/81 and 10/100). The darkest darks
are in the near layer (tree trunks, forest base, under-bank shadow), the lightest light is at the light source or its
reflection on water. Exceptions by mood: fog keeps a high key but still has one near dark accent.
Measure: L* percentiles. Breaks it: w16_15 p5 38, w16_17 39, w16_19 35, w16_21 33, w16_45 33, w16_55 40, w16_54 52 (fog,
but no accent at all). Copy A pixel: p5 22-29 vs 10.

**L3 Notan: two interlocking shapes.** Blur 1.5% of width, threshold at the image's own Otsu: the light pattern is ONE
connected shape and the dark pattern is ONE connected shape (both references: exactly 1 and 1, largest = 100%). Light
share is unequal: 0.36 (low-key painting with a light funnel) or 0.77 (high-key pixel sky). Pick 0.3-0.4 or 0.6-0.8.
Measure: code/notancomp.py (shape count and largest-shape share at 128 px, blobs < 0.2% ignored).
Breaks it: Copy A Bierstadt 8 light shapes (largest 0.85); w16_15 5 light / 4 dark; w16_19 3 / 2 with largest 0.58 /
0.62; w16_20 5 light; w16_21 5 dark; w16_25 4 light; w16_55 3 / 4.
Fix: design the notan on a 32-64 px thumbnail first (big light shape, big dark shape, where they interlock), then fit
objects into it; merge stray lights into the main light or darken them a band.

**L4 Plane order inside a layer (Carlson).** Within one depth layer: sky > flat (ground, water) > slanted (slopes,
banks) > upright (trees, cliff faces). Measured in Bierstadt: mid layer flat 38 > upright 23; near layer flat 25 > slanted
20. Across layers, depth wins (far slanted valley 61 > near flat meadow 25). The one licensed exception is a lit accent
at the focal point (near red tree 41).
Measure: mean L* per plane label inside each depth label; pl_tau (Kendall order agreement) and pl_mae.
Breaks it: Copy A Bierstadt: upright 52 > slanted 48 > flat 45 (trees lighter than the ground; lollipop trees are lit
orange); mean pl_tau over 16 renders 0.06.
Fix: per-plane value offsets inside the layer band: flat -0, slanted -5..-10, upright -10..-20 L*; trees are never the
lightest thing in their layer unless they are the focal accent.

### Depth and light

**L5 Aerial perspective, value first.** Far layer: L* close to the sky, contrast (std) 6-12, chroma 0.7x the near
layer (painted: far C 12.6, near 17.1). In pixel art the far layer may keep chroma (mountains C 65) because the near
layer goes near-black (C 14): depth by value, not by greying. The most saturated 5% of pixels sit in the near or mid
layer (Bierstadt 96%, 77% in the near layer) and never in the sky.
Ablation: atmos off -> squint +1.5 (painted) / +4.4 (pixel), plane order tau 1.0 -> 0.67, depth error +2.5 / +4.8.
Breaks it: top-5% chroma in the top third of the frame: w16_16 0.87, w16_17 0.89, w16_20 1.00, w16_21 0.87, w16_28 0.99,
w16_55 0.80 (saturated blue skies); Copy A Bierstadt 0.42-0.58.
Fix: sky chroma capped below the near layer's chroma; far layer = lerp(object colour, sky colour, 0.4-0.7) by depth.

**L6 One designed light that leads to the focal point.** The light is a shape (funnel, shaft, pool on water), not an
even illumination. Bierstadt: the lightest 5% has its centroid at (0.36, 0.11) (the shaft) and the highest local
contrast at (0.32, 0.73) (deer on lit water), both on the left third line. The focal point is where the lightest light
meets the darkest dark; staffage stands there.
Ablation: no designed light -> squint +2.4, light-centroid error 0.04 -> 0.28, edge-hardness histogram L1 +0.22.
Breaks it: Copy A focal error 0.39 (mean), light error 0.36; the lake is a full-width stripe with no light pool.
Fix: choose a focal point on a third (x 0.30-0.38 or 0.62-0.70, y 0.62-0.75 for low horizons); paint a light wedge from
the source to it; put the subject's hardest edge and the reserved dark there.

**L13 Light planes on landforms.** Mountains get a lit ramp on the sun-facing slopes as 2-4 diagonal stripes that follow
the slope, the base colour elsewhere, one shadow notch, and (pixel) a 1 px middle step between lit and base.
Ablation: planes off -> squint +1.4, plane error +2.3, palette dE +3.1; ramp step off -> +0.04 (cheap, invisible to
global metrics, keep it for craft only).
Breaks it: w16_15, w16_17, w16_55, w16_20: two-tone triangles split exactly at the ridge plus identical snow caps.

### Composition

**L7 Asymmetry.** Row-detrended mirror correlation <= 0.35 (Bierstadt 0.13, ansimuz 0.06). Framing masses differ in
size, shape and value (Bierstadt: tall cliff + bank on the left, two oaks on the right, different heights and values).
Horizon off-centre: 0.18-0.30 or 0.70-0.80 of H (eye level at 0.78 in Bierstadt; the mountain base at about 0.75 in
the pixel scene).
Measure: ruleprobe.py (sym, horizon). Breaks it: Copy A pixel 0.85 (mirrored framing pines on both edges), w16_18 0.73,
w16_16 0.66, w16_25 0.60. Copy A Bierstadt horizon 0.41-0.90 depending on seed and wording.
Fix: framing elements on one side only or with a size ratio >= 1.5 between sides; no mirrored pairs.

**L8 Rhythm: unequal sizes and gaps.** Peaks, trees and clouds come in unequal sizes and irregular gaps. Measured:
pixel reference near pines at x 30, 84, 128, 186, 200, 216, 250 (gaps 54 44 58 14 16 34, CV 0.45); its four peaks have
heights 41, 47, 55, 47 px above the forest line (dominant 1.17x the next) and overlap (the middle peak sits behind the
big one); Bierstadt skyline gap CV 0.58. Rule: dominant element 1.15-1.5x the next, gap CV 0.3-0.6, at least one overlap,
clusters of 2-3 plus singles.
Measure: rh_gapcv, rh_hcv, rh_line_sd in measure.py (skyline of the lowest dark mass). IMPORTANT: the global metrics
are blind to this. The evenly-spaced ablation cost only +0.3 squint in the painting and scored BETTER in the pixel copy
(-0.6, partly a random-stream change), so rhythm needs its own critic.
Breaks it: w16_15, w16_17, w16_55, Copy A Bierstadt a02-a04, a08-a10: rows of equal triangles, equal spacing, identical
caps; Copy A Bierstadt a05-a14: two identical lollipop trees placed symmetrically.

**L9 Sky perspective.** Clouds are flat-bottomed, wider than tall (h/w 1/6-1/12), and shrink and flatten toward the
horizon: high clouds 60-90 px wide in a 272 px frame (22-33% W), clouds near the horizon 12-34 px (5-12% W), 8 high + 10
low in the reference. A cloud may pass in front of the sun.
Ablation: equal-size evenly spaced clouds -> squint +2.2, notan3 -0.16, palette dE +5.6, edge F1 -0.27 (the largest
non-value loss in the pixel copy).
Breaks it: our default pixel sky: 2-5 big puffy outlined clouds of similar size (w16_16, w16_17, w16_21, w16_55, Copy A
pixel all).

**L11 Staffage scale.** When the head noun is a landscape (lake, valley, meadow) and an animal or figure is a modifier,
it is a small accent at the focal point: Bierstadt deer about 15 px of 329 (4.5% of H), three of them, unequal spacing,
on the lit water. Rule: 3-8% of H, placed at the L6 focal point, hardest edges in the picture.
Breaks it: Copy A a01, a07, a11, a16 draw the deer as a medium-shot subject at 50-60% of H.

### Colour and edges

**L12 Palette by medium.** Painted landscape: low chroma, C*50 about 11 and C*99 about 30 (Copy A 23-26 and 49-70).
Pixel landscape: saturated (C*50 55, C*99 93) but few colours: 13 colours hold >= 0.1% of pixels (2 sky + dither, white,
sun, 4 mountain greens, 4 forest darks); Copy A has 23-46 at native size. Ramps share ends; the forest darks are the
deepest colours.
Measure: chroma percentiles, ncol, k-means palette dE.

**L10 Edges: no outlines, value separation, a hardness budget.** Painted reference edge pixels: 25% hard, 28% soft,
47% lost (ratio of fine to coarse gradient at the top 8% coarse edges); Copy A 39-47% hard. Hard edges go to the focal
area (lake line, deer, lit tree against the glow).
Ablation: outlined masses -> pixel squint +2.7, notan3 -0.11, light error +0.13; painted +0.24 only. No edge variation
-> edge F1 -0.10 and edge-histogram L1 +0.06, other numbers flat; lost edges off -> -0.05 edge F1. Edge decisions matter
for the look but are small next to value (honest result: global metrics barely see them).
Breaks it: our pixel clouds and sun carry a dark outline (Copy A pixel, w16_16/17/55); impasto marks everywhere give
the oil renders 39-47% hard edges.

### Marks

**L14 Marks follow the plane, after the masses.** Granite ribs along the slope, vertical reflection strokes plus a few
horizontal ripples on water, vertical grass strokes, billow strokes on clouds, needle dots on the lit side of pines.
Ablation: no marks -> +0.08 squint (painted), edge F1 -0.10; uniform texture -> +0.09; pixel no texture +0.28 squint,
depth error +1.3. Texture is the last 5% and must never decide value.

### Scene grammar (largest single source of Copy A loss, not a picture rule but blocking every other rule)

**L15 Keep every named element and bind adjectives.** Measured on 31 Copy A renders:
- "mountains ... pine forest": mountains absent in 13 of 15 pixel renders; the forest-edge meadow template (framing
  pines both sides, meadow 45% of the frame, light-shaft overlays) wins. Only a05 and a15 show mountains.
- "storm clouds" over a lake: a01 became a beach and sea ("layout: horizon ... (beach)", "scene: beach -> sea band"),
  a08-a10, a12 and a16 went to night-dark.
- colour binding: "green mountains ... clouds" painted green clouds (pixel a05); "blue sky, sun and clouds" painted blue
  clouds (pixel a14).
- "a mountain lake": the lake is always a full-width horizontal stripe; no shoreline shape, no bank, no reflection pool.

## Numbers: reference vs Copy A vs Copy B

Bierstadt (painted), 512x329. Lower is better for L1/err/dE; higher for r, agreement, IoU, tau, F1.

| metric | reference | Copy A best (a04) | Copy A mean of 16 | Copy B |
|---|---|---|---|---|
| squint L1, blur 1% / 2% / 5% | 0 | 19.8 / 19.3 / 18.1 | 24.5 / 23.6 / 21.6 | 7.2 / 6.5 / 5.3 |
| squint r (2%) | 1.00 | 0.43 | 0.18 | 0.92 |
| value-4 agreement | 1.00 | 0.30 | 0.29 | 0.70 |
| key (mean L*) / p5 / p95 | 42 / 14 / 81 | 52 / 39 / 70 | 48 / 24 / 78 | 40 / 16 / 79 |
| L* histogram intersection | 1.00 | 0.40 | 0.55 | 0.86 |
| notan 2-value IoU / 3-value mean IoU | 1 / 1 | 0.62 / 0.32 | 0.47 / 0.24 | 0.83 / 0.70 |
| plane order tau / plane mean error | 1 / 0 | 0.33 / 12.3 | 0.06 / 17.1 | 1.00 / 2.0 |
| depth-layer error (L, std, C) | 0 | 11.6 | 13.4 | 2.2 |
| horizon y/H | 0.78 | 0.82 | 0.72 | 0.91 |
| focal error / lightest-5% centroid error | 0 / 0 | 0.51 / 0.17 | 0.39 / 0.36 | 0.10 / 0.04 |
| palette dE (k=8) | 0 | 24.8 | 22.8 | 5.4 |
| chroma C50 / C99 | 11 / 30 | 23 / 49 | 26 / 70 | 12 / 34 |
| edges hard / lost share | 0.25 / 0.47 | 0.47 / 0.32 | 0.39 / 0.39 | 0.21 / 0.46 |
| edge-hardness histogram L1 | 0 | 0.44 | 0.28 | 0.09 |
| edge F1 (1% tolerance) | 1.00 | 0.48 | 0.47 | 0.67 |
| notan shapes light / dark | 1 / 1 | 8 / 3 | - | 1 / 1 |

ansimuz (pixel), 272x160 native (Copy A box-downscaled from 384 square).

| metric | reference | Copy A best (a08) | Copy A mean of 15 | Copy B |
|---|---|---|---|---|
| squint L1, blur 1% / 2% / 5% | 0 | 17.8 / 15.8 / 11.9 | 21.2 / 19.3 / 16.1 | 6.8 / 5.9 / 5.2 |
| squint r (2%) | 1.00 | 0.52 | 0.34 | 0.94 |
| value-4 agreement | 1.00 | 0.38 | 0.34 | 0.77 |
| key / p5 / p95 | 50 / 10 / 100 | 49 / 22 / 75 | 55 / 29 / 82 | 44 / 6 / 100 |
| notan 2 / 3 IoU | 1 / 1 | 0.42 / 0.32 | 0.31 / 0.27 | 0.83 / 0.72 |
| plane mean error / depth error | 0 / 0 | 14.0 / 14.4 | 18.5 / 17.8 | 5.2 / 5.9 |
| sky / mountains / forest L* | 64 / 51 / 11 | 55 / 46 / 39 | - | 59 / 42 / 10 |
| palette dE | 0 | 22.5 | 23.0 | 3.2 |
| chroma C50 / C99 | 55 / 93 | 38 / 58 | 39 / 64 | 55 / 93 |
| colours >= 0.1% (native) | 13 | 30 | 23-46 | 13 |
| exact-pixel agreement | 1.00 | 0.00 | 0.00 | 0.65 |
| edge F1 | 1.00 | 0.37 | 0.36 | 0.66 |
| mirror symmetry (row-detrended) | 0.06 | 0.85 | - | 0.04 |

Wording made little difference: all 16 painted renders sit at squint 19-34 and all 15 pixel renders at 16-35; the best
wording per ref only moved squint by about 3 (the gap is structural, not lexical).

## Ablations on Copy B (one decision off; value, then delta vs Copy B)

Bierstadt (painted):

| decision off | squint L1 (2%) | notan3 | plane err | plane tau | depth err | palette dE | edge hist L1 | light err | edge F1 |
|---|---|---|---|---|---|---|---|---|---|
| none (Copy B) | 6.49 | 0.70 | 1.97 | 1.00 | 2.20 | 5.38 | 0.09 | 0.04 | 0.67 |
| value plan (local colours) | 21.37 (+14.88) | 0.41 (-0.28) | 19.69 (+17.72) | 0.67 | 13.95 (+11.75) | 25.63 (+20.24) | 0.17 (+0.07) | 0.18 (+0.14) | 0.60 (-0.07) |
| designed light / focal | 8.85 (+2.37) | 0.64 (-0.05) | 3.46 (+1.49) | 1.00 | 1.91 (-0.29) | 6.15 (+0.76) | 0.31 (+0.22) | 0.28 (+0.24) | 0.63 (-0.04) |
| aerial perspective | 7.93 (+1.45) | 0.62 (-0.07) | 5.87 (+3.90) | 0.67 | 4.73 (+2.52) | 5.09 (-0.30) | 0.09 (-0.01) | 0.04 | 0.68 (+0.01) |
| irregular spacing (even trees) | 6.80 (+0.31) | 0.66 (-0.04) | 2.58 (+0.61) | 1.00 | 2.16 (-0.04) | 4.33 (-1.05) | 0.11 (+0.02) | 0.04 | 0.64 (-0.03) |
| no outlines (outlined) | 6.72 (+0.24) | 0.68 (-0.02) | 2.56 (+0.60) | 1.00 | 1.34 (-0.86) | 5.46 (+0.07) | 0.13 (+0.04) | 0.04 | 0.68 (+0.02) |
| texture variation (uniform) | 6.58 (+0.09) | 0.69 (-0.01) | 2.14 (+0.17) | 1.00 | 2.16 (-0.04) | 5.39 (+0.01) | 0.10 (+0.00) | 0.04 | 0.66 (-0.01) |
| marks (flat masses) | 6.56 (+0.08) | 0.68 (-0.02) | 2.22 (+0.25) | 1.00 | 2.21 (+0.01) | 5.29 (-0.09) | 0.14 (+0.05) | 0.04 | 0.57 (-0.10) |
| edge variation (all medium) | 6.47 (-0.01) | 0.70 (+0.00) | 1.87 (-0.10) | 1.00 | 2.05 (-0.16) | 5.02 (-0.37) | 0.15 (+0.06) | 0.04 | 0.57 (-0.10) |
| lost edges (made hard) | 6.49 (+0.00) | 0.69 (-0.00) | 1.94 (-0.03) | 1.00 | 2.09 (-0.11) | 5.08 (-0.30) | 0.06 (-0.03) | 0.04 | 0.61 (-0.05) |

ansimuz (pixel):

| decision off | squint L1 (2%) | notan3 | plane err | depth err | palette dE | edge hist L1 | light err | edge F1 | exact |
|---|---|---|---|---|---|---|---|---|---|
| none (Copy B) | 5.86 | 0.72 | 5.19 | 5.88 | 3.20 | 0.12 | 0.08 | 0.66 | 0.65 |
| value plan (one mid green) | 13.10 (+7.24) | 0.41 (-0.31) | 15.98 (+10.79) | 17.31 (+11.43) | 13.02 (+9.82) | 0.26 (+0.14) | 0.08 | 0.70 (+0.04) | 0.37 |
| aerial perspective (flat sky, dark far) | 10.27 (+4.41) | 0.55 (-0.17) | 11.05 (+5.86) | 10.66 (+4.79) | 8.19 (+4.99) | 0.23 (+0.11) | 0.07 | 0.67 (+0.01) | 0.51 |
| no outlines (outlined) | 8.52 (+2.66) | 0.62 (-0.11) | 7.46 (+2.27) | 6.85 (+0.98) | 3.83 (+0.63) | 0.18 (+0.06) | 0.21 (+0.13) | 0.61 (-0.05) | 0.62 |
| cloud perspective (equal, even) | 8.08 (+2.22) | 0.56 (-0.16) | 5.38 (+0.19) | 5.89 (+0.02) | 8.83 (+5.63) | 0.15 (+0.03) | 0.11 (+0.04) | 0.39 (-0.27) | 0.59 |
| light planes on mountains | 7.24 (+1.39) | 0.69 (-0.04) | 7.47 (+2.28) | 7.43 (+1.56) | 6.30 (+3.10) | 0.21 (+0.09) | 0.08 | 0.67 (+0.01) | 0.61 |
| needle / tier texture | 6.14 (+0.28) | 0.72 (-0.01) | 6.28 (+1.09) | 7.15 (+1.28) | 3.02 (-0.18) | 0.12 (+0.00) | 0.08 | 0.66 (+0.00) | 0.64 |
| dither band (hard step) | 5.92 (+0.06) | 0.72 (-0.00) | 5.20 (+0.01) | 5.88 (+0.01) | 3.16 (-0.04) | 0.12 (-0.00) | 0.08 | 0.66 (+0.00) | 0.68 |
| 1 px ramp step | 5.89 (+0.04) | 0.72 (-0.00) | 5.36 (+0.17) | 6.04 (+0.17) | 3.16 (-0.04) | 0.13 (+0.01) | 0.08 | 0.66 (+0.00) | 0.65 |
| irregular spacing (comb) | 5.26 (-0.60) | 0.74 (+0.02) | 4.29 (-0.89) | 4.89 (-0.99) | 3.10 (-0.10) | 0.05 (-0.07) | 0.08 | 0.67 (+0.01) | 0.63 |

Reading: value plan >> designed light, aerial perspective, sky perspective, outlines > light planes > marks, edges,
dither, ramp step. Spacing is invisible to every global metric (it even "improves" the pixel copy; the pixel ablations
also change the random stream, so deltas under about 0.6 squint are noise there). Rhythm needs the dedicated L8 critic.

## Measurement recipes (all pure numpy + PIL, in out/copy19/land/code)

- measure.py REF LABELS name=img ... [--pixel] [--json]: squint L1 at blur 1/2/5% of width and r; value-4 agreement;
  key and L* percentiles; histogram intersection; notan 2/3 IoU (own Otsu / own 3-level Otsu); mean L* per plane and per
  depth label with Kendall tau; depth-layer L/std/chroma error; horizon (row crossed by the longest horizontal boundary);
  focal point (max local contrast, 5% border excluded); lightest and darkest 5% centroids; k-means(8) palette dE;
  chroma percentiles and where the top-5% chroma sits by depth; edge hardness (gradient ratio at sigma 0.4% / 1.5% at the
  top-8% coarse edges: hard > 2.2, lost <= 1.4); edge F1; skyline rhythm (peaks, gap CV, prominence CV, line std);
  exact-pixel agreement and colour count.
- labels.py: hand-labelled plane (sky / flat / slanted / upright) and depth (sky / far / mid / near) masks for the two
  references (measurement data only).
- ruleprobe.py name=img ...: reference-free checks usable on any render: p5, p95, range, thirds, mirror symmetry
  (row-detrended), horizon, chroma C50/C99 and the sky share of the top-5% chroma, edge hard/lost shares, skyline gap CV.
- notancomp.py name=img ...: notan light share, number of light / dark shapes and largest-shape shares.
- Blind spots: focal-point detection jumps to cloud edges in pixel skies (focal error 0.6 for both copies); the horizon
  detector finds cloud bottoms in the pixel scene; the rhythm metric mixes near pines into the forest skyline.

Proposed critic gates for landscape prompts (reference-free, from the two references; widen with more refs before use):
p5 <= 20 and p95 >= 78 (unless fog); notan 1-2 light shapes and 1-2 dark shapes with the largest >= 0.9; top-to-bottom
thirds differ by >= 25 L* in either direction; sky share of the top-5% chroma <= 0.3; mirror symmetry <= 0.35; skyline gap
CV 0.3-0.6 and no repeated identical peak; cloud width falls by >= 2x from top to horizon; colour count <= 16 for pixel.

## Per-render diagnosis (w16 = current default renders, out/waves_page/img)

| render (prompt) | p5 / p95 | thirds top/mid/bot | notan shapes L / D | sky chroma share | sym | rules broken | fix in pydraw terms |
|---|---|---|---|---|---|---|---|
| w16_15 mountain lake at sunrise | 38 / 84 | 62 / 55 / 46 | 5 / 4 | 0.00 | -0.43 | L1 L2 L3 L8 L13 | layer value plan; comb of equal peaks -> unequal overlapping peaks; reserve a near dark (shore, trees) |
| w16_16 waterfall in a green forest | 21 / 96 | 60 / 50 / 41 | 1 / 2 | 0.87 | 0.66 | L5 L7 L9 L10 | drop mirrored framing pines; desaturate sky below near greens; smaller, flatter clouds without outline |
| w16_17 rolling hills, winding river | 39 / 89 | 67 / 61 / 50 | 2 / 2 | 0.89 | -0.13 | L1 L2 L5 L8 L13 L15 | "hills" drew a row of snow-capped triangles; hills = overlapping rounded masses, near one darkest |
| w16_18 pine forest in autumn | 20 / 69 | 44 / 51 / 43 | 2 / 3 | 0.57 | 0.73 | L2 L6 L7 | light wedge to one focal clearing, asymmetric trunks, a near dark |
| w16_19 beach with palms at sunset | 35 / 75 | 52 / 64 / 68 | 3 / 2 | 0.44 | -0.41 | L1 L2 L3 | sunset = backlit: palms and near sand become the dark mass, sky and sea the light |
| w16_20 snowy valley with cabin | 28 / 90 | 41 / 49 / 74 | 5 / 2 | 1.00 | -0.63 | L3 L5 L8 | merge sky lights; mountains unequal; saturation into the cabin, not the sky |
| w16_21 wildflowers, blue sky | 33 / 79 | 69 / 65 / 51 | 2 / 5 | 0.87 | 0.09 | L1 L2 L5 L8 | near flowers in a darker near band; flowers in clusters, unequal |
| w16_25 deer in misty forest | 23 / 78 | 62 / 62 / 41 | 4 / 1 | 0.00 | 0.60 | L3 L7 L11 | the deer is a medium-shot subject; for "in a misty forest" make it staffage at the focal light |
| w16_55 rainbow over green valley | 40 / 84 | 67 / 58 / 46 | 3 / 4 | 0.80 | -0.27 | L1 L2 L8 L9 L13 | same comb mountains as w16_15/17; valley = flat light plane between dark slopes |
| Copy A Bierstadt (a04) | 39 / 70 | - | 8 / 3 | 0.42 | 0.12 | L1 L2 L3 L4 L6 L8 L11 L12 L15 | see L15: lake as stripe, equal peaks, symmetric lollipop trees, chroma everywhere |
| Copy A pixel (a08) | 22 / 75 | 55 / 46 / 39 (planes) | 1 / 1 | - | 0.85 | L1 L2 L7 L9 L10 L12 L15 | mountains dropped; forest at 39-44 L* instead of 11; 30 colours; outlined puffy clouds |

## Gap list for pydraw (ordered by measured payoff)

1. Scene-level value plan by depth layer and plane (L1, L2, L4): per-layer L* bands set before any object renders;
   objects shade inside their band. Biggest measured lever (squint +7 to +15 when missing).
2. A notan thumbnail stage (L3): place one connected light shape and one dark shape at 32-64 px, then fit objects;
   reject layouts with > 2 light or dark shapes.
3. Designed light and focal point (L6, L11): pick a third, run a light wedge from the source to it, put staffage and the
   hardest edges there; scale modifier animals and figures to 3-8% of H.
4. Aerial perspective as a scene pass (L5): far layer pulled toward the sky value and colour; chroma ceiling for the sky
   below the near layer.
5. Rhythm generator plus critic (L8): unequal, overlapping peaks and tree groups (dominant 1.15-1.5x, gap CV 0.3-0.6);
   ban identical repeated peaks and snow caps; skyline-rhythm gate, since global metrics cannot see it.
6. Sky perspective for clouds (L9): flat-bottomed lobes, size and thickness shrinking toward the horizon, no outlines.
7. Remove outlines from landscape masses, clouds and sun (L10), keep hard edges for the focal area only.
8. Landform light planes (L13): sun-facing slope stripes, one shadow notch, 1 px ramp step in pixel art.
9. Palette discipline (L12): painted landscapes C*50 about 10-15; pixel <= 16 colours with shared ramp ends.
10. Scene grammar (L15): keep every named landscape noun (mountains with a forest), never turn "storm" over a lake into a
    beach or night, bind colour adjectives to their noun only, give lakes a shoreline shape instead of a full-width band.
11. Marks last (L14): plane-following marks are cheap and small; do them after 1-8.

## Files

- References and licences: out/copy19/land/ref/SOURCES.md (bierstadt_512.png, pixel_mountain.png)
- Copy A renders and the exact prompts / seeds: out/copy19/land/{bier,pix}/A/ (prompts.log, -v traces per render)
- Copy B: out/copy19/land/{bier,pix}/copyB.png from code/copyB_bier.py and code/copyB_pix.py (flags OFF=... for ablations)
- Ablations: out/copy19/land/{bier,pix}/abl/; all numbers: out/copy19/land/{bier,pix}/measure.json
- Sheets: out/copy19/land/bier/sheet.png, out/copy19/land/pix/sheet.png
- Reusable code: code/measure.py, code/ruleprobe.py, code/notancomp.py, code/labels.py, code/paintkit.py (the wave-17
  paint kit with a settable frame), code/sheet.py, code/abltable.py
- Study views: out/copy19/land/study/ (grids, notan, label overlays, contact sheets, ruleprobe.txt, notancomp.txt)

## Sources

- Albert Bierstadt, Sierra Nevada Morning, 1870, public domain:
  https://commons.wikimedia.org/wiki/File:Sierra_Nevada_Morning_oil_1870_Albert_Bierstadt.jpg
- ansimuz (Luis Zuno), Mountain at Dusk Background, CC0: https://opengameart.org/content/mountain-at-dusk-background
- John F. Carlson, Carlson's Guide to Landscape Painting (plane theory: sky, flat, slanted, upright; aerial
  perspective), from memory, not re-verified this round.
- Edgar Payne, Composition of Outdoor Painting (unequal masses, steelyard balance), from memory.
- Arthur Wesley Dow, Composition (notan), from memory.
- Wave-17 rules C1-C9: docs/research18/copy_rules.md; kits reused: out/copy17/painted/code/paint.py.
