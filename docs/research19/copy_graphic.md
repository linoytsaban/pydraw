# Copy lane "graphic" (research 19): copying two whole graphic-media pictures

Work dir: out/copy19/graphic/ (ref/ downloads + SOURCES.md, code/ scripts, out/ renders, sheet_kanbara.png,
sheet_brehat.png, out/final_numbers.json). Method as in wave 17: Copy A = pydraw from a prompt, Copy B = hand-placed
2D script (numpy/PIL, no image input), then one decision off at a time on Copy B, everything measured by
code/measure.py. Copy B coordinates were typed after studying each picture, so Copy B placement scores are an upper
bound; the ablations are the fair evidence. Hand-typed coordinates and palettes in code/copy_b_*.py describe one
picture each and must never be shipped. The reusable parts are code/kit.py (Painter with ablation switches, dab marks,
ruled hatch), the line-screen engraving function `lines()` in code/copy_b_brehat.py, and code/measure.py.

| ref | what | licence |
|---|---|---|
| kanbara.png | Hiroshige, Evening Snow at Kanbara (Tokaido, Hoeido), c. 1833-34, colour woodblock, Met DP109333 | PD, Met Open Access CC0 |
| brehat.png | anonymous wood engraving "Le phare de Brehat", Magasin Pittoresque, 19th c., Rijksmuseum RP-P-2018-2950 | PD, Rijksmuseum CC0 |

Vocab prompts these stand for: "a cottage in the woods on a snowy night" / "a full moon over a quiet village"
(w16_50, w16_53, w16_7) and "a lighthouse in a storm" (w16_52). URLs are in ref/SOURCES.md.

## Top rules (most improvement first)

1. P1 Notan before anything: 2-3 designed value masses. Turning the designed darks off is the biggest single loss
   (Kanbara notan2 .67 -> .42, notan3 .58 -> .39; Brehat .71 -> .55, .52 -> .32).
2. P6/P7 In line media, tone is LINE WIDTH on a fixed spacing. One weight everywhere destroys the picture
   (Brehat notan2 .71 -> .39, notan3 .52 -> .25, structural edge F1 .41 -> .18). In woodblock, heavy even outlines
   cost notan3 .58 -> .34.
3. P2 Darkest dark directly behind / beside the lit subject; the subject is a light silhouette. Without it the focal
   window leaves the subject (focal distance .31 -> .86).
4. P4 A shared limited palette: at most 4 colours with >= 1% area, near-neutral steps of one hue, saturated accents
   under 1% each and only on figures. Too many colours: notan3 .58 -> .37, palette dE 2.0 -> 9.8.
5. P3 Night and weather are a value DISTRIBUTION, not a darker image: night snow print = 4% dark, 71% mid, 25% light
   (squinted); storm engraving = 29% dark. Our night renders are 53-97% dark.
6. P10 Hero scale: the subject of "<building> in <weather>" fills 50-80% of the height (tower 77%); ours 30-35%.
7. P11 Frame with a mass: a diagonal repoussoir wedge (Kanbara bank, ~25% of the area) or a vignette fade.
8. P5 Flat steps for shapes, a gradient only for the one designed sky band (bokashi). Gradients everywhere: notan3
   .58 -> .46 (but squint L1 improves .101 -> .079, see caveats).
9. P8 One mark direction per surface; it matters on curved forms (cylinder), barely on flat sky and sea.
10. P13 The medium sets the paper share: an engraving keeps only ~18% of the picture at paper value; our pen and
   engraving renders leave 79-80% paper, so they read as sketches.

## Numbers table (Copy A vs Copy B vs controls)

notan IoU = mean class IoU of 2- and 3-value maps (Otsu / multi-Otsu on the squinted, self-normalised value).
squint = mean |value difference| after blur at 2% width. edgeS = structural edge F1 (Canny at 1.2% width, 4 px).
Mirror control = the reference flipped left-right (same style, wrong layout).

| Kanbara (woodblock) | notan2 | notan3 | squint L1 | black share | colours | palette dE | line width L1 | focal dist | edgeS F1 |
|---|---|---|---|---|---|---|---|---|---|
| reference | 1 | 1 | 0 | .080 | 4 | 0 | 0 | 0 | 1 |
| Copy A median of 16 renders | .305 | .202 | .258 | .111 | 9 | 32.3 | 1.20 | .69 | .28 |
| Copy A best (k5 s2 / k7 s1) | .30-.33 | .22-.33 | .17-.26 | .06-.11 | 6-11 | 18-51 | 1.2-1.3 | .69-.71 | .24-.29 |
| Copy A linocut (k8 s1) | .321 | .207 | .316 | .500 | 5 | 13.5 | .71 | .67 | .37 |
| Copy B hand 2D | .670 | .576 | .101 | .046 | 4 | 2.0 | .15 | .63 | .59 |
| mirror control | .461 | .355 | .094 | .080 | 4 | 0 | .01 | .46 | .49 |

| Brehat (wood engraving) | notan2 | notan3 | squint L1 | black share | colours | palette dE | line width L1 | focal dist | edgeS F1 |
|---|---|---|---|---|---|---|---|---|---|
| reference | 1 | 1 | 0 | .112 | 4 | 0 | 0 | 0 | 1 |
| Copy A median of 14 renders | .298 | .173 | .343 | .050 | 3 | 8.9 | .44 | .62 | .19 |
| Copy A best (b3 s2, pen and ink) | .395 | .278 | .343 | .048 | 5 | 7.3 | .46 | .57 | .19 |
| Copy A "wood engraving" (b2 s2) | .344 | .179 | .301 | .088 | 4 | 7.5 | .42 | .70 | .32 |
| Copy B hand 2D | .714 | .520 | .099 | .187 | 4 | 4.8 | .61 | .31 | .41 |
| mirror control | .695 | .556 | .089 | .112 | 4 | 0 | .01 | .71 | .50 |

Squinted value band shares (light > .75, dark < .4 of self-normalised value):

| image | light | mid | dark |
|---|---|---|---|
| Kanbara ref | .25 | .71 | .04 |
| Kanbara Copy B | .62 | .37 | .01 (too clean / too white, see caveats) |
| Kanbara Copy A k7 / k8 linocut / k2 | .15 / .07 / .31 | .73 / .45 / .44 | .12 / .48 / .25 |
| Brehat ref | .18 | .53 | .29 |
| Brehat Copy B | .15 | .54 | .31 |
| Brehat Copy A b3 / b2 | .79 / .80 | .21 / .17 | .01 / .03 |
| w16_7 cabin snowy night / w16_50 cottage snowy night / w16_51 street rain night | .03 / .19 / .00 | .08 / .28 / .03 | .89 / .53 / .97 |
| w16_52 lighthouse storm / w16_53 moon village / w16_54 foggy farm | .42 / .12 / .66 | .16 / .10 / .26 | .43 / .77 / .07 |

## Ablation table (Copy B, one decision at a time)

| ablation | Kanbara notan2 / notan3 / squint | Kanbara other | Brehat notan2 / notan3 / squint | Brehat other |
|---|---|---|---|---|
| Copy B (all on) | .670 / .576 / .101 | colours 4, dE 2.0 | .714 / .520 / .099 | edgeS .41, focal .31 |
| no designed blacks (darks lifted to light grey) | .421 / .388 / .146 | black .046 -> .021 | .546 / .320 / .140 | edgeS .29, line width L1 .95 |
| no silhouette massing (Kanbara: each shape its own value; Brehat: tower and spray take the ground value) | .561 / .281 / .124 | black grid L1 .62 -> .76 | .656 / .474 / .112 | focal dist .31 -> .86, focal ratio 1.77 -> 2.53 |
| outline everything at one heavy weight (Brehat: one line width, no swelling) | .641 / .340 / .108 | edge density .74 -> .89 | .390 / .250 / .153 | edgeS .18, focal ratio 3.6 |
| too many colours (per-shape jitter / tints) | .649 / .369 / .086 | colours 9, dE 9.8 | .677 / .503 / .116 | colours 11, dE 11.3 |
| gradients instead of flat steps (Brehat: smooth tone, no marks) | .559 / .460 / .079 | | .703 / .513 / .133 | line width L1 .61 -> 1.14, edge F1 .64 -> .52, edge density .54 -> .36 |
| ruled even hatching (one straight direction, even marks) | .650 / .553 / .086 | (marks are small here) | .711 / .517 / .113 | fine-scale hatch agreement: tower .05 -> -.05, sky .24 -> .23, sea .48 -> .50; smooth tone sky .05 |

## Rules learned (P1..P13)

Sources: the two studies here (measured), plus the method rules C1-C9 from docs/research18/copy_rules.md which these
whole-picture studies confirm (C1 value plan first, C2 designed shapes, C6 selection, C7 medium marks, C9 2D in 2D).
Notan practice from Arthur Wesley Dow, Composition (1899), from memory, not verified this round.

- P1 NOTAN FIRST. Before any object geometry, lay out 2-3 value masses as big flat shapes and only then cut details into
  them. Measured band shares (squinted): light 18-25%, mid 53-71%, dark 4-29%. No band above ~75% (fog may go mid-heavy,
  never all-light or all-dark). Measure: notan2/notan3 IoU vs a reference; reference-free, the three band shares.
- P2 CONTRAST AT THE SUBJECT. The darkest large mass sits directly behind or beside the subject, and the subject is a
  light silhouette on it (tower lit side darkness ~.17 against storm ~.74, a value gap >= .45 of the range). Measure:
  the max-contrast window (1/12 of the picture, on the squinted value) must contain the subject; focal ratio 1.5-1.8.
- P3 NIGHT / WEATHER = DISTRIBUTION, NOT DARKENING. Night snow in a print: a graded dark band across the top 8% of the
  picture height (value falls with t^0.55 into the sky), the sky one step below paper, snow = paper, darks only 4%
  of the area (key lines, foliage, walls). Storm: one big dark band (25-30% of the area) behind the subject, light
  cloud tops above it, rain as a sparse diagonal veil on one side only (darkness ~.12).
- P4 SHARED LIMITED PALETTE. 4 colours with >= 1% area (6 steps of one warm grey hue incl. paper and key black) plus
  saturated accents under 1% each, placed on the figures/people only (they become the focal accents). Measure:
  colour count after median-cut + merge within Lab dE 12; share-weighted palette dE.
- P5 FLAT STEPS. Shapes are flat; shadow sides are a separate flat shape one step darker (the mountain's shaded face,
  the bank's grey wedge). One designed gradient per picture is allowed (bokashi sky band, horizon).
- P6 KEY LINE = ONE THIN WEIGHT ON BIG CONTOURS. About 0.18% of the picture width (~0.9 px at 512), near-black, only on
  roofs, ridges, the framing bank and figures; never on sky/cloud/snowflake shapes. Heavy uniform outlines turn mid
  values dark (notan3 -.24).
- P7 LINE MEDIA: TONE BY WIDTH. Fixed spacing (~0.47% of width; 4 px at 848), line width = spacing x darkness^0.9,
  zero-width lines must vanish (anti-alias weight proportional to width). Paper share in engraving ~18%.
- P8 ONE DIRECTION FAMILY PER SURFACE. Sky horizontal with a slight wave, cylinder vertical with arcsin-foreshortened
  spacing plus horizontal masonry courses on the shadow half only, sea rows bent over wave humps with the row period
  growing from ~0.8% of height at the horizon to ~6.5% at the bottom (perspective), rain diagonal. Measured payoff is
  real only on curved forms (tower agreement sign flips when ruled); on flat sky/sea straight horizontals are fine.
- P9 PERSPECTIVE BY REPETITION AND WEDGES. Receding repeated elements (roofs) shrink ~0.6-0.8x per step toward the
  vanishing side; the road is a wedge whose far edge rises toward the background. (Not ablated; from the Kanbara layout.)
- P10 HERO SCALE. A single-subject weather prompt puts the subject at 50-80% of the picture height (tower 77%),
  slightly off centre horizontally with the horizon in the lower third (here 73% down).
- P11 FRAMING MASS. One side carries a diagonal repoussoir (Kanbara bank: 25% of the area, darkest values at its lower
  outside corner) or the picture fades into paper with an irregular vignette (engraving).
- P12 MARKS ARE SMALL, CLUSTERED, ON CRESTS. Foliage/snow dabs 0.3-0.8% of width long, in clusters along ridges and
  the bank crest; snowflakes 1-2 px dots (~240 per sky at 960 px). Spray = broken arcs crowded where water meets the
  building.
- P13 MEDIUM DECIDES PAPER SHARE. Woodblock: paper is the snow/light value (25% light); engraving: paper 15-20%;
  never 80% paper unless the prompt says sketch.

## Measurement recipes (code/measure.py, run with python -I)

- value v: luminance normalised by the image's own p1 (ink) and p98 (paper). notan2/notan3: Otsu / multi-Otsu on v
  blurred at 2% of width, mean class IoU vs reference. Band shares: v > .75, .4-.75, < .4 after the same blur.
- black share v < .2, its centroid and 3x3 grid share (grid L1).
- colours: median-cut 24 on a median-3 image, greedy merge within Lab dE 12, count >= 1%; palette dE share-weighted
  symmetric nearest distance.
- complexity: area-weighted P^2/(4 pi A) of connected colour regions >= 0.2% of the picture.
- line width: 2 x EDT on the skeleton of v < .45, histogram bins <1.5/2.5/4/6/10/more px.
- hatch direction: structure tensor cos(2 dtheta), coherence-weighted over the reference's inked area; per region and at
  848 px in code/fine_hatch.py (at 424 px it measures shape edges, not hatch lines).
- focal: max squinted RMS-contrast window of 1/12 area; ratio to the median window; position.
- edges: Canny sigma 1.5 F1 at 3 px (lenient) and structural edgeS F1; edge density ratio.

## Diagnosis: why Copy A is far off, by decision

Kanbara ("a snowy village at night, japanese woodblock print" and 7 other wordings, 16 renders):
- Value plan: none. The "woodblock" path paints a pink or teal sky and violet ground (k7: dark 12%, mid 73% but the wrong
  masses); linocut wording turns the whole sky black (k8: dark 48% vs 4%). Notan IoU stays at .30/.20, below the
  mirrored reference (.46/.36).
- Composition: three identical houses in a centred row, no road wedge, no framing bank, no foreground; the reference
  is a diagonal bank, a receding row and a road leading to two small figures.
- Palette: 6-13 colours, palette dE 13-51 (saturated sky colours) vs 4 near-neutral steps.
- Medium: woodblock routes to a dithered, pixel-like ukiyoe renderer (speckle, line width median 4-16 px vs 2 px);
  no flat cut shapes, no single key-line weight.
- Snow reads as dark blue ground instead of paper-white planes under a grey sky.

Brehat ("a lighthouse in a storm, pen and ink drawing" / "wood engraving" / "etching" and 4 more, 14 renders):
- Value plan: none. 79-80% of the picture is paper, the storm sky is white, black share .05 (ref .11), squint L1 .30-.39.
- Subject: a candy-striped cartoon lighthouse at 30-35% of the height standing on a shore line; no light-against-dark
  silhouette (focal window lands on the waves or the empty sea, focal distance .57-.71).
- Marks: dashed ruled horizontals for water, even outline weight, no width modulation; waves are two curl glyphs.
- The same failures appear in the defaults: w16_52 (lighthouse on a sand beach, tower 35% of height, sea flat),
  w16_51 (97% dark, one value), w16_7 (89% dark), w16_54 (fog fine as a value but no focal mass).

## Methods from Copy B that generalise (rules for any night / weather / building prompt in graphic media)

1. A per-picture tone plan d(x, y) built from a few designed masses (sky band, ground, framing wedge, subject
   silhouette, dark-behind-subject), with the band shares of P1 and the weather modifiers of P3, decided BEFORE the
   object renderers run.
2. A shared palette made from that plan: N value steps on one hue (paper = lightest), accents on figures/lights only.
3. Media renderers read the plan: woodblock = flat polygons per step + one thin key line; engraving / pen = the
   line-screen `lines(phase, d, spacing)` with one phase field per surface (P7, P8); linocut = the same with spacing
   ~2x and white-line cutting.
4. A composition template: hero 50-80% height for single subjects, horizon in a third, framing wedge or vignette,
   receding repeats 0.6-0.8x.
5. Gates in the critic (reference-free): band shares, colour count <= 6 for flat/woodblock, paper share per medium,
   focal window on the subject, key-line width 0.15-0.25% of width.

## Gap list for pydraw

- G1 No picture-level notan planner: values come from per-object colours and a global night darkening (night renders
  53-97% dark). Add a plan stage that outputs the mass layout + band targets per prompt and weather.
- G2 No subject-vs-ground contrast rule; add P2 with the focal-window check.
- G3 Graphic palettes are not shared steps; woodblock/flat renders show 6-14 colours with saturated skies.
- G4 "woodblock" routes to a dithered pixel-like path; it needs flat cut shapes with clean edges and a 0.18%-width key
  line.
- G5 Pen / engraving / etching renderers draw outlines + dashes; they need tone by line width from the tone plan
  (the `lines()` pattern, about 40 lines of numpy) and per-surface direction fields.
- G6 Hero subject too small and on the wrong ground (lighthouse on sand); building-in-weather prompts need P10 scale and
  the right ground (sea, rocks).
- G7 No framing / leading devices: add a repoussoir wedge or vignette and a road/shore diagonal.
- G8 Critic: add the reference-free gates above; known blind spots below.

## Caveats and measurement blind spots

- Copy B scores are an upper bound (coordinates typed after studying). Kanbara Copy B is too clean and too light
  (light share .62 vs .25): the print's paper grain and the grey of every inked area are not reproduced. Brehat Copy B
  is too dark in the storm band (black share .19 vs .11).
- The Brehat picture is near-symmetric, so the mirror control scores as high as Copy B on notan (.70/.56); notan IoU
  there only separates a right layout from a wrong one, not fine design.
- Fine edge F1 is lenient on dense texture (mirror .70-.83); use the structural edgeS F1 and the density ratio.
- Shape complexity (P^2/A) is unstable on engraved textures (Copy B 416 vs ref 152, from line moire after
  quantisation); it is meaningful only for flat-colour media.
- Gradient ablation improved squint L1 on Kanbara (.101 -> .079): the real print has soft printed gradients and paper
  texture that flat fills miss. Flat steps are still the rule for notan (notan3 -.12), but a light paper/print texture
  is worth adding.
- Hatch direction at 424 px measures shape edges; use code/fine_hatch.py at 848 px. Even there the payoff of
  form-following hatching was small except on the cylinder.
- Two references only; rules with numbers are ranges from these two plus the wave-17 rules, to be checked on a held-out
  set before shipping any constant.
