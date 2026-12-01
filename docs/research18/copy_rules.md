<!-- wave 18 input: the rules learned from the wave-17 master-copy studies (out/copy17/). Condensed by the lead from the four study reports. -->

# Rules from the master-copy studies

Four free-licence portraits were copied twice in pure code: once with pydraw (always far off) and once as a hand-placed 2D
drawing (close). Turning one decision off at a time showed which methods matter. These are METHODS. Never reuse the
hand-typed coordinates in out/copy17/*/code/copy*_b.py: they describe one picture each. The 2D kits there
(anime/code/kit2d.py, painted/code/paint.py, ink/code/copy_b.py primitives, pixel/code/copyB.py primitives) and the
measure.py scripts are reusable code.

| study | reference (licence) | Copy A (pydraw) | Copy B (hand-placed 2D) |
|---|---|---|---|
| pixel | Luis Zuno, Warped portraits1, 48 px (CC0) | exact .135, 25 colours, value map .21 | .634, 7 colours, .70 |
| painted | Sargent, Carmela Bertagna (PD) | value-4 .487, squint 14.9, edge F1 .33 | .615, 8.0, .57 |
| ink | Gibson, Gibson Girl head (PD) | line F@3 .28, chamfer 19 px, direction .04 | .86, 1.8 px, .31 |
| anime | Kasuga, Wikipe-tan head (CC BY-SA 3.0) | class IoU .07, ink F1 .07, eyes not found | .37, .50 |

## Common method rules (all styles)
- C1 VALUE PLAN FIRST. Decide 3-4 value bands before rendering. The face is a middle value unless the style says
  otherwise; the darkest dark touches the face's shadow side (hair, background); reserve the lightest light; never make
  the face the brightest region (automatic fail in painted). Big masses alone beat our whole 3D system.
- C2 DESIGN SHADOWS AND LINES AS SHAPES, not N.L terminators or edge detection.
- C3 FEATURES ARE STYLE SYMBOLS SIZED FOR THE SCALE. Enlarge and simplify; never shrink anatomy below readability.
- C4 STYLE CANON BEFORE GEOMETRY. Proportions come from the style, with ranges and a per-character seed, not the
  anatomical mean.
- C5 HAIR = MASSES + LOCKS/STROKES WITH A VALUE STRUCTURE; the silhouette is made of tips and breaks.
- C6 SELECTION. An edge budget of 3-4 hard edges; leave out the lit contour, seams, the nose bridge, inner lower lids.
- C7 MEDIUM MARKS. Tapered pen strokes, brush marks, deliberate 1-2 px pixel clusters; per-material shadow tones.
- C8 MEASURE. Numbers per region before any verdict.
- C9 Draw 2D styles in 2D, in z order (ink each shape as it is laid; later layers hide lines). 3D only for pose and
  occlusion in turned views. 2D copies render in 2-13 s vs 5-9 min.

## Anime / cel (Wikipe-tan study)
- A1 Canon (H from crown): eyes centred 0.66, opening 0.24 x 0.24, spacing 0.33; nose 0.80 as a 0.03 H mark; mouth
  0.91 (closed width 0.10, open height up to 0.15); chin 1.0; neck width 0.17; bangs end 0.56-0.60; head:shoulders
  about 1.2:1. Features in the lower 35% of the head. One example: other anime references set ranges.
- A2 Designed shadows, hard-edged, one shadow tone per material: (a) far-contour band = face minus face shifted toward the
  light ~0.05 H, widening to ~0.08 H at the jaw; (b) 0.02 H rim under hair that overlaps the face; (c) the bang
  silhouette shifted ~0.02 H down and away from the light, clipped to the face; (d) neck fully shaded except a small lit
  wedge; (e) nose wedge on the dark side; (f) ear in shadow tone. Skin shadow fraction 0.3-0.4.
- A3 Shadow tones per material: skin x(0.92,0.77,0.64) (warmer, never purple); hair x(0.66,0.72,0.74) same hue; white
  cloth -> neutral grey x0.83; ink a warm near-black (50,45,35).
- A4 Eye glyph: iris fills 3/4 of the opening, nearly ink-dark; colour only in a bottom crescent (2 tones); highlight in
  the upper inner quarter plus an outer sliver; a grey lid-shadow band; upper lash wedge 3-4x the outline weight; short
  lower stroke under the iris; sclera only as an inner crescent; parameters gaze and roll (shared axis); far eye 0.6x
  width in three-quarter.
- A5 Ink pass: every shape outlined at 0.0076 H as laid, in z order; interior lines 0.7x; tapered lock tips; brows drawn
  over the bangs.
- A6 Hair: cap + 4-6 bang ribbons ending at eye level with rounded tips; spike gaps peaking at 0.30-0.36 H; each lock dark
  on one side from ~35% of its length; big dark masses on the turning side and under accessories; a zigzag highlight at
  ~0.33 H plus thin streaks; light/dark about 50/50.
- A7 Expression = glyph parameters (mouth wedge with tongue disc and extended top line; gaze; roll; blush oval + 3 hatches).
  Not this wave's focus: neutral and a gentle smile only.

## Pen and ink (Gibson study)
- I1 Light decides weight. Shadow-side contour firm; lit-side contour omitted or broken at 0.3-0.5 weight.
- I2 Three weights only: accents and hair 3-5 px, form lines 0.8-1.5 px, hatching 0.5-1 px (at H ~410 px). Hair/face
  width ratio >= 3.
- I3 Every stroke is a pen stroke: tapered ends, hair strokes swell, hatch lines start firm at the dark edge and lift off.
- I4 A line ends where the light hits; paper is a value.
- O1 Do not draw: the lit contour, the inner half of the lower lid, the nose bridge, the far side of the nose, the lower-lip
  outline, construction seams, the bottom of the neck (fade over ~0.2 H).
- O2 About 60% of the face is paper (face ink .10-.18 vs hair .32).
- O3 No isolated accent: every dark spot sits inside a hatched transition, otherwise it reads as a cartoon.
- H1 Hatch along the form (cheek lines parallel to the jaw, neck rings sagging with the cylinder, lip lines along the
  lip, cast shadows parallel to the casting edge). H2 Shadow side only; bands narrow away from the dark edge;
  cross-hatch only the darkest 5%. H3 Never ruled: spacing jitter ~15%, staggered ends, slight bow. Even identical short
  strokes read as a comb.
- R1 Hair = a flow field (a few guide curves) + a value field (trough and crest curves); strokes are streamlines with a
  minimum spacing (no crossing), width from value, length 50-170 px. R2 Blacks come from stroke density (ragged edges).
  R3 Break the silhouette: long broken wavy outer line plus wisps. This one decision moved chamfer 7.4 -> 1.8 px.
- F1 The eye is the upper lid: heavy, arched, thickest at the outer corner, running into the lashes; iris partly under
  the lid; only the outer half of the lower lid; a hatched crease band and socket shadow. F2 The mouth is the upper lip
  in shadow (hatched) plus the slit, darkest at the corners; the lower lip gets shading only. F3 The nose is its shadow
  side and nostrils, no bridge line.
- Illustration idealisation: eye spacing ~0.31 H (wider than the anatomical ~0.27), brows higher, neck longer, jaw
  narrower.

## Painted (Sargent study)
- P-R1 Value plan: 3-4 bands; the face one band below the lightest light; darkest darks in the hair beside the face's
  shadow side and the eye masses only. Check: face holds < 5% of the picture's top-3% values.
- P-R2 Two families in the face: one lit-plane shape and one shadow shape split by a designed boundary (side of the nose,
  under the cheekbone, around the mouth, under the chin).
- P-R3 Features as value masses at portrait scale: the eye = one soft dark mass with the lower white dimmed to the skin
  halftone, no brows under bangs; nose = shadow side + under-plane + one light stroke; mouth = dark upper lip, lit lower
  lip, shadow below, corners fade.
- P-R4 Hair = 2-3 value masses (dark pocket beside the shadow-side cheek, lit-side mass in mid value), bangs as 4-6 clumps
  with uneven tips, curl strokes on the lit side only, silhouette broken and partly lost.
- P-R5 Edge budget: 3-4 hard edges (lit contour, eyes, strongest cloth edge); soften shadow-side and hair-to-ground edges
  by 3-8 px; a light garment may lose its edge into a light ground.
- P-R6 Hair overlaps the face: the top edge is never straight. P-R7 The chin cast shadow follows the jaw diagonally;
  the lower face is lit on the light side down to the chin. P-R8 Contrapposto: separate head and torso yaw.
- P-R9 Saturated colour only as small accents away from the face; skin shadows go olive/brown, never pink.
- P-R10 Strokes follow form and carry edges; without paint texture the render looks plastic.

## Pixel (Warped portrait study, 48 px)
- X1 Palette: 7-9 colours for a 32-64 px portrait: one cool near-black for every outline and deepest shadow, one
  near-white for every highlight, 3-tone ramps sharing those ends; mid tones may be shared.
- X2 Hue shift +8 to +18 deg toward yellow per lighter step; darker steps toward red; the cool near-black at the bottom.
- X3 Value plan first: fill the hair silhouette with the near-black and light only the locks; near-black 20-30% of the
  figure; lit skin darker than the hair highlight. (This alone took exact agreement .11 -> .53.)
- X4 Hair: 2-3 big locks from the parting, one seam each; tips overlap the shoulders; highlights as broken clusters
  2-3 px thick, ~10% of the hair.
- X5 Ramp step: a lit colour touching the near-black goes through the shadow tone (1 px).
- X6 Hair over skin: a 1 px near-black line on the hair side; skin keeps its rim tones.
- X7 Face shading: light core, 1-2 px mid rim on both sides (near-frontal key), shadow tone at the far edge and jaw, 1-2 px
  cast band under the fringe; 3 skin tones.
- X8 Glyph sizes for a 17 px wide face: near eye 7x6, far eye 4x5; brows 2 rows, inner end lower; nose a mid-tone stroke
  + 2 px shadow inside the contour; mouth 4 near-black px in steps with shadow caps, no lips; ear 3x7 in a notch of the
  hair. Scale the set by face width (32 px portrait: near eye ~4x4).
- X9 Proportions: head with hair ~70% of a portrait frame; eye line ~60% down it; shoulders start at the jaw line; neck in
  shadow; three-quarter: far contour straight, chin pointed.
- X10 Every 1 px line pixel-perfect (no doubled corners); polygons without anti-aliasing.
- X11 Cleanup only on flat masses; feature and highlight zones keep their 1-2 px clusters.

## The measuring critic (proposals from all four studies)
- Tier 1, copy bench: align by landmarks, then per-region numbers: value-map agreement + squint L1, region relations
  (face vs ground value, face's share of top-3% values, where the darkest 3% sits), feature windows (eyes, nose, mouth)
  weighted heavily and never diluted by area, ink F1/chamfer per region, stroke-direction agreement, stroke width per
  region, false ink on the lit side (width-aware), silhouette IoU, palette dE, landmark error, missing landmark = fail.
- Tier 2, reference-free style statistics from a corpus of licensed references per style (measured once, numbers only):
  colour count, value anchors (2nd/98th percentile), near-black share, face/hair separation, eye-window darkness and size
  relative to face width, ink coverage per region, hair/face line-width ratio, lit-side ink < 0.5 shadow-side ink, hatch
  direction vs form, comb detector, isolated-accent detector, skin-shadow fraction, head-in-frame ratio for portraits.
- Known blind spots: global metrics are lenient (a mask-like face can score like a good one); palette dE rewards less
  detail; position metrics cannot tell a drawn contour from a tone edge (use width-aware false ink or edge profiles).
