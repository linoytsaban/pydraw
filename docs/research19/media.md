<!-- research 19, lane "media" (2026-12-02): medium and mark-making per style word. Pure code only. -->

# Medium and mark-making: rules per style word

Scope: every style word pydraw already supports. For each medium this lists the marks that make it read at a glance, the
order an artist works in, what our renders get wrong, and how to fake each mark in pure code. Every rule has a
measurement. This lane does not cover composition or value planning in general. Those are covered by research16
illustration.md rules 1-4 and copy_rules C1-C9, and are cited here only where a medium changes them.

Evidence I produced (all in `out/research19/media/`):
- 39 renders at 384 px: `lake_*`, `fruit_*`, `fisher_*` and `cabin_*` across 13 style words, plus `lake_flatON` and
  `fruit_flatON` with `PYDRAW_EXP=media_flat=1`. Contact sheets: `sheet_lake.png`, `sheet_fruit.png`, `sheet_fisher.png`,
  `sheet_cabin.png`, `sheet_extra.png`.
- Four measuring scripts (study tools, not pydraw code):
  - `fingerprint.py`: colour count, paper share, value anchors, grain, edge hardness, ink width, orientation coherence,
    orphans.
  - `edgeprofile.py`: the luminance profile across the strongest edges.
  - `inkstats.py`: Otsu ink share, stroke widths, gaps, specks, largest black blob.
  - `pixel_stats.py`: for pixel art at the native grid.
- `pixel_stats_w16.md`: the pixel fingerprint of all 56 default renders.
- `pixel_fix_demo.py` and `sheet_px_fix.png`: a study-only demo showing that global k-means is the wrong palette fix.
- `refs/`: 5 public-domain or CC BY-SA references, used only for measurement. Each was centre-cropped and resized to
  384 px. Their sources are listed at the end.

## Top 10 rules that would most improve our pictures

1. **Contour only silhouettes and occlusions, never value boundaries inside one object (rule X1).** Every line medium
   draws a closed outline round each snowcap triangle (lake: pen, pencil, charcoal, ink and wash, comic, manga, sumi-e,
   watercolor pencil). Pencil and charcoal ring the fruit highlights with circles (`fruit_pencil`, `fruit_charcoal`).
   Snow, highlights, shadow shapes and reflections are tone, not form, so they get no contour.
2. **Pixel art: one ramp per material, at most 32 colours in a scene, no orphan noise (rule PX1).**
   - The default pixel renders of the kitchen and still lifes are not pixel art: w16_31, 36, 37, 38, 39 and 41 have
     319-1366 colours and 19-26% one-pixel clusters. The other 50 renders have 32-58 colours and 0.1-5%.
   - Naive global k-means to 16 colours fixes the counts but eats the small hue accents (`sheet_px_fix.png`: the green
     apples turn pear-yellow). The palette has to be built from per-material ramps.
3. **Watercolour: the paper is the lightest value, and the strongest edges are hard, with a dark deposit or a dark brush
   accent (rule W2).**
   - Our watercolours keep no paper inside the picture: the sky of `lake_watercolor` is a mid-value wash.
   - Their strongest edges are soft blurred ramps. Dark-side recovery is -12 to -26, against +21 to +28 for Homer and
     Sargent (edge-profile table).
   - Fix: reserve the paper (10-25% of the picture), lay glazes that dry with hard edges and pigment rims, and paint the
     2-3% darkest "honey" accents last.
4. **Linocut is designed in black masses and carved into, not ruled (rule L1).**
   - Today's linocut reads as wood engraving (fine contour lines over every form) plus barcode dashes (`lake_lino`) or
     salt-and-pepper speckle (`cabin_lino` sky).
   - Measured on `lake_lino`: ink share .24, largest connected black only 3.9% of the picture.
   - Target: about 35-60% black, with one connected black mass of 15% or more, and white gouge marks that follow the form.
5. **Every line medium needs a weight hierarchy (rule P2).** `lake_pen` strokes are all hairlines: p90 width 1.0 px,
   against 3.0 px for Booth. Silhouettes and accents go 2-4x the hatch weight on the shadow side; the lit side breaks
   off.
6. **Comic: spot the blacks (rule K1).**
   - `lake_comic` has 2.6% black and `fruit_comic` 10%.
   - Spotted blacks at 15-35% of the figure area on the side away from the light are the comic signature.
   - Without them, flat colour plus outlines reads as a colouring book.
   - The water reflection gets squiggle outlines (`lake_comic`, `lake_manga`). Reflections are tone, not form.
7. **Mass first in the dry media (rule D1).**
   - Charcoal and pencil block in the tone, then lift the lights and add the accents last.
   - Ours draw outlines first and hatch everywhere, including the whole background (`fruit_pencil`), while the lit fruit
     stays bare paper ringed by lines (`fruit_charcoal`).
   - Charcoal should be mid-grey dominant with soft edges and only a few lines.
8. **Medium routing is broken for two style words (rule R1).**
   - "flat vector" falls back to the smooth render: `fisher_flat` and `cabin_flat` have about 400 colours covering 95%
     of the area. The cause is `OFF_BY_DEFAULT = {"flat"}` in `pydraw/media_ink.py`.
   - "3d render" is tokenised to "3 d" and silently ignored, so the output is pixel art at a 2 px grid
     (`lake_3d`, `fruit_3d`).
   - Fix both, or say so in the trace.
9. **Brush economy for sumi-e and the oil block-in (rule S1).**
   - Sumi-e is a countable number of loaded strokes: tip dark, heel light, no outline ("boneless"), dry-brush breaks.
     Ours is outlines plus a smooth grey fill and mist (`fisher_sumie` is a grey blob).
   - Oil and gouache need a stroke-size hierarchy: big strokes in the background, small ones only at the focus. Ours
     use one stroke size everywhere, so `lake_gouache` is mottled all over.
10. **Portrait backgrounds lose the horizon (rule X3).** `fisher_comic`, `fisher_lino`, `fisher_pen` and `fisher_sumie`
    all draw a ruled horizon line straight through the bust at shoulder height. A portrait backdrop is one tone or a
    soft gradient, and the line stops at the figure, or better is never drawn.

---

## Part 1. Cross-medium rules

**X1. Contours are for form edges only.**
- Rule: draw a contour where the depth or the object id changes: silhouettes, occlusion (T-junctions) and big creases.
  Never draw one on an edge that exists only in the albedo or the light. That covers snow on rock, a specular highlight,
  a shadow terminator, a cast shadow, a reflection in water and a colour band in the sky.
- The 1905 *Elements of Pen-and-Ink Rendering* goes further: "outlines are ignored in pen drawing and ... the pen is
  used simply to express masses of light and shade".
- Code: in `inkmedia/lines.py`, keep edges from depth and object-id discontinuities. Drop the region boundaries whose
  two sides share an object id and differ only by material or lighting: the snowcap material on mountain, highlight
  regions, reflection regions.
- Measure, false contour: dark line pixels (in the Otsu ink mask, width 3 px or less) lying on a G-buffer boundary that
  is not a depth or id edge, as a share of all contour pixels. Target below 5%. The lake renders fail visibly in 7 of
  the 13 media.

**X2. The order of operations decides the medium.**

| medium | first marks | then | last |
|---|---|---|---|
| watercolour | pencil lines, reserve the whites | tea wash over all, wet-in-wet sky | milk glazes on the shadows; honey accents (2-3%) |
| oil alla prima | thin toned ground, a thin dark block-in | the masses at full value, big brush | thick lights; a few edge decisions; highlights |
| gouache | big flat shapes, dark to light | opaque lights over darks, flat | crisp details, a few dry-brush textures |
| pencil | light contour and envelope | H tone over everything except the whites; 2B shadows | 4B accents at the focus; eraser lifts |
| charcoal | a mid-grey tone over the page (rubbed) | darks massed in; lights lifted with the eraser | a few sharp lines and accents |
| pen and ink | pencil layout (not printed) | contours on the shadow side; hatching by plane | spotted accents; break the lit lines |
| ink and wash | pen line | one or two flat washes per shape | darkest wash accents only |
| linocut | design in black and white (a notan) | V-gouge outlines | U-gouge clearing with directional marks; leave textured peaks only where wanted |
| sumi-e | grind the ink; plan the empty space | main strokes, light ink loaded, tip dipped dark | dry-brush texture dots and lines; darkest accents; seal |
| flat vector | shape design (silhouettes) | 3-5 key colours, flat fills | one shadow shape per object; small detail shapes |
| comic | pencils | weighted ink line; spotted blacks | flat colours; one cel shadow per form |
| manga | pencils | ink line; blacks | screentone (1-3 tones); speed or effect lines |
| pixel | silhouette and value blocks | per-material ramps, clusters | selective outline; AA only on interior curves; remove orphans |

- Sources:
  - watercolour: Holmes's tea, milk and honey method (artistsnetwork); Curtis et al. 1997 for glazing.
  - linocut: research16 rule 12.
  - pixel: Derek Yu.
  - sumi-e: oriental-art and clip-studio pages, from snippets.
  - oil: thick over thin, from a Skillshare snippet; the rest from memory.
- Code: every medium renderer should be a list of passes in that order. A later pass may only darken, add marks or lift.
- Measure: render each pass separately and check that pass k changes only the pixels its rule allows. For example, the
  watercolour honey pass may touch at most 3% of the pixels, and only the darkest 5% of the value plan.

**X3. A portrait backdrop is not a landscape.**
- Rule: when the subject fills more than 40% of the frame, the ground and horizon are dropped. The backdrop is one or
  two tones (a gradient or vignette), lighter behind the shadow side of the head and darker behind the lit side
  (counterchange).
- Seen in: the `fisher_*` comic, lino, pen and sumi-e renders, where the horizon line cuts the bust.
- Measure: a long horizontal ink line (more than 15% of the width) crossing the figure's bounding box at shoulder
  height is a fail.

**X4. Paper and ground are a value, decided first.**
- Rule: every medium on paper has a reserved-paper share. Watercolour has 10-25% of the picture area in the lightest
  value, ink and line 50-80%, and sumi-e 40-70%. Oil and gouache on a toned ground show the ground in only 0-10%,
  mostly at the edges.
- Measure: `fingerprint.py` paper share, the area within 12 levels of the 99th-percentile luminance and near neutral.
  Measure it inside the picture after cropping the deckle or vignette border.

**R1. Routing check.**
- Rule: every style word in the vocab must reach its renderer, or the trace must say why it did not.
- Measure: for each word, render one probe and check its fingerprint:
  - flat: n95 of 16 or less and grain under 1.5;
  - 3d: native grid 1, no ink, smooth gradients;
  - pixel: native grid of at least 2.
- This round found two failures:
  - "flat vector" gives n95 of 399-529 (`fisher_flat`, `lake_flat`, `cabin_flat`), because the flat renderer is off by
    default.
  - "3d render" gives native grid 2 (`lake_3d`, `fruit_3d`). The tokens are "3 d render", and no style fires.
- With `media_flat=1`, `lake_flatON` has n95 39 and `fruit_flatON` 140. Better, but still above the flat canon (R1 for
  flat vector below).

---

## Part 2. Per-medium rules

### Pixel art (the default)

Marks that read at a glance:
- 1 px lines with regular step runs;
- clusters, never noise;
- a few colours in hue-shifted ramps;
- value separation instead of black lines;
- selective outlines (selout);
- AA only inside the sprite;
- dither sparingly or not at all;
- no pillow shading or banding.

Order of work (Derek Yu, "Pixel Art Tutorial"; corroborated by Saint11 and Brandon James Greer from memory):
1. silhouette;
2. 1 px clean-up of the lines;
3. flat colours;
4. shading from one light ("top and front bright, bottom and back dark");
5. selout;
6. AA;
7. optional dither.

**PX1. Palette.**
- Rule: per material, a 3-5 colour ramp. Ramps share the darkest colour (a cool near-black) and the near-white.
  Copy-rule X1 used 7-9 colours for a 48 px portrait.
- Scene totals: 16-32 colours (Derek Yu: "32 colors is a popular choice ... 16 colors is also common"). Lospec
  palettes cluster at 16 (PICO-8), 32 (DB32, Endesga 32) and 64 (from memory). For our 128 px native frames, set
  n95 to 32 or less and the total to 48 or less.
- Hue shift per step: Slynyrd uses +20 degrees between swatches of a 9-swatch ramp and says "20 is about as high as I
  go". Copy rule X2 uses 8-18 degrees toward yellow per lighter step. Saturation peaks mid-ramp and drops at both ends.
  Brightness steps shrink toward the top.
- Seen in: 50 of the 56 w16 renders sit at 32-58 colours with n95 15-34. That is fine, slightly high.
- Failures: w16_31 (kitchen, 1230 colours), w16_36 (fruit bowl, 772), w16_37 (roses, 452), w16_38 (teapot, 319),
  w16_39 (books and candle, 1366) and w16_41 (bottle and lemons, 1271). The still-life path (`pydraw/stilllife.py`,
  with the `mr_still` ramp snap) leaves smooth gradients un-snapped. The kitchen goes through the same painter.
- Fix in pydraw terms:
  - after the still-life shading, snap every object's pixels to its material ramp: 3-4 tones chosen by its value plan,
    plus the shared near-black and near-white;
  - snap the backdrop wall and table to 2-3 tones each, with the band edges placed by PX4.
  - Do not use global k-means. In `sheet_px_fix.png`, k=16 fixed the counts (16 colours, 0.02% orphans) but merged the
    green apples into the pear colour and the leaves into the stem colour.
- Measure: `pixel_stats.py` colours and n95 at the native grid; hue families present before vs after (no family of 1%
  area or more may vanish).

**PX2. Clusters, not noise.**
- Rule: "Noise and needlessly orphaned pixels is what you get when you try to cram too many details in." Make "little
  islands of detail" (androidarts). Texture is "a few simple clusters" repeated with variation, in selected areas only
  (Slynyrd, cited in research16).
- Measure: one-pixel clusters per pixel. Good renders sit at 0.1-1.5% (w16_30 living room .13%, w16_54 foggy farm
  .10%). Grass and leaf scenes reach 3-5% (w16_25 deer 5.2%, w16_53 moon village 4.2%, w16_16 waterfall 3.5%).
- Target: at most 1.5% globally, and at most 4% inside texture-allowed masks (foliage, grass) near the focus.

**PX3. Lines and jaggies.**
- Rule:
  - every line is 1 px with no doubles;
  - curve segment lengths grow or shrink monotonically ("jaggies crop up when the length of the line segments don't
    grow or shrink in a consistent manner", Derek Yu);
  - regular steps such as 1,1,2,3 or 2,1,2 (androidarts).
- Code: rasterise contours with a run-length rasteriser that quantises the slope sequence to monotone runs, then delete
  "L" corner doubles.
- Measure, jaggy score: chain-code each 1 px outline, take the run lengths along each monotone arc, and count sign
  changes of the run-length difference sequence per 10 runs. Target 1 or fewer.
- Measure, doubles: count 2x2 blocks with 3 outline pixels. Target 0.

**PX4. Banding and pillow shading.**
- Rule:
  - banding is "thick, uniform bands of color" parallel to an edge (Derek Yu);
  - fix it by compressing the bands so the change is quick, putting band edges on the shadow terminator, or breaking the
    gradient into clumps (androidarts);
  - pillow shading (a gradient toward the centre of each form) makes forms flat; "make the gradient sculpt something".
- Code: shade from one light direction with the ramp step on the terminator, not by distance to the silhouette. Never
  add a rim band that follows the outline at constant width on all sides.
- Measure:
  - Banding: for each pair of ramp tones, compute the share of their shared boundary that lies parallel (within 2 px) to
    an outer silhouette AND has a constant width along it. Target below 0.3.
  - Pillow: the correlation between tone index and distance-to-silhouette inside an object. Above 0.7 is pillow
    shading; good shading correlates with N.L instead.

**PX5. Outlines and selout.**
- Rule:
  - outline only the exterior;
  - the outline is darker than both sides;
  - selout lightens the outline on the lit side, or removes it where the sprite meets empty space (Derek Yu);
  - no outline under grounded shapes (androidarts);
  - interior lines use each section's one-darker tone (research17 rule 30).
- Measure: outline luminance on the light-facing half vs the dark-facing half of each silhouette. Target lit at least
  15 levels lighter.

**PX6. Anti-aliasing.**
- Rule: in-between colours go only at the corners where two segments meet, and the AA run length scales with the
  segment length. Never AA the outside of a sprite. "Excessive anti-aliasing can make a piece look blurry" (androidarts).
- Measure: the between-run share in `pixel_stats.py` (a pixel whose luminance lies between its two neighbours, all
  three distinct).
  - Good default renders sit at 0.5-2.5%.
  - The un-snapped still lifes sit at 27-37%, which is a smooth-gradient signature.
  - Target at most 3%.

**PX7. Dithering.**
- Rule:
  - "rarely, if ever, necessary in modern contexts";
  - fill dithering only for 1-bit or very low colour counts;
  - transitional dithering sparingly;
  - never on small character sprites, especially animated ones;
  - it "softens edge definition and may disrupt the integrity of forms";
  - it is "not primarily a texture tool" (Pixel Parmesan).
- Allowed in pydraw: sky gradients and large flat areas only, with patterns of at most 2 tones at a time.
- Measure: the checkerboard share (2x2 blocks alternating two colours). Target below 2% of the image, and 0 on figures.

**PX8. Readability at size.**
- Rule: at 128 px native, each subject must read as a silhouette when filled solid. "Only color intensity (value) is
  important and you can do a lot with just 3 values" (androidarts).
- Measure: threshold the native frame at the subject's mean value and compute the IoU of the subject mask with its
  G-buffer mask. Target 0.85 or more.

### Watercolour

Marks that read at a glance:
- reserved white paper;
- flat washes with hard dried edges and a darker rim (edge darkening);
- soft wet-in-wet passages;
- granulation in the paper's valleys;
- glazes that stay transparent (a glaze over a glaze darkens and deepens);
- backruns or blooms (sparingly);
- dry-brush breaks on rough paper;
- a few dark calligraphic brush accents;
- visible pencil underdrawing.
Curtis et al. (SIGGRAPH 1997, section 2.2) list dry-brush, edge darkening, backruns, granulation and separation, flow
patterns and glazing.

Order of work:
- Holmes: a clean pencil drawing, then three passes from light to dark and large to small.
  - The tea pass "covers the entire composition with large shapes", is wet into wet inside the shapes, and keeps "the
    dry edges between the live shapes sharp".
  - The milk pass deepens "midtones and shadow shapes only" and leaves the lit areas alone.
  - The honey pass is "only two to three percent of a typical sunlit image": the deepest contact shadows.
- Zbukvic's clock (secondary source, Stephen Berry's notes): mix wetness runs tea, coffee, milk, cream, butter, and
  paper wetness runs wet, moist, damp, dry. Dry paper "creates sharp edged contrasts and uses the paper texture a lot";
  wet paper gives "soft, diaphanous edges"; butter (pigment straight from the tube) comes "only at the end of the
  painting".

**W1. Reserve the paper.**
- Rule: the lightest value inside the picture is the paper and is never painted. Reserve sky light, snow, highlights,
  glints and sunlit roofs. Paper share inside the picture is 10-25%.
- Measure: the paper share of the picture with the border cropped. Homer's Market Scene measures .17 (a yellowed scan,
  so this is a lower bound).
- Seen in: `lake_watercolor` (sunrise sky and snow painted over; paper only in the border), `cabin_watercolor` (the
  snow is painted blue, but snow in watercolour is the paper with blue-violet shadows only).
- Fix in `paint/watercolor.py`:
  - compute the reserve mask from the value plan: the top 10-20% values, plus snow, highlight and lit-sky materials;
  - force zero pigment there in every glaze, pencil line included;
  - then let only the shadow glaze cross it, with a cool tint.

**W2. Hard dried edges with pigment rims; soft edges only where planned.**
- Physics (Curtis 1997 section 4.3.3): in a wet-on-dry stroke the contact line is pinned. Evaporation at the edge draws
  water and pigment outward, which leaves "a dark deposit at the edge". Their simulation removes water near the edge of
  the wet mask in proportion to `1 - blur(M)`.
- Code (fake without fluid simulation):
  - for each glaze region M, take d = distance to the region edge;
  - pigment density `rho = base * (1 + k_rim * exp(-d / w))`, with k_rim .25-.6 and w 1.5-3 px at 384 px;
  - multiply by flow noise (low-frequency fBm, amplitude ±10%);
  - composite by Kubelka-Munk, or at least multiplicatively;
  - a soft (wet-in-wet) edge replaces the hard step by a blur of 4-10 px and has no rim.
- Edge budget: hard on the focus and on the sunlit side of a building; lost into the sky and the far hills (research16
  rule 4).
- Measure, `edgeprofile.py`: the median luminance profile across the 4% strongest edges, sampled along the gradient.
  "rim" is how much the dark side lightens from 1-2 px to 5-7 px. "halo" is how much the light side is lighter at
  1-2 px than at 5-7 px.

| image | rim | halo |
|---|---|---|
| Homer, Market Scene Nassau (PD) | +21.0 | +24.9 |
| Homer, Rum Cay (PD) | +27.8 | +15.1 |
| Sargent, Rio dei Mendicanti (PD) | +26.1 | +27.4 |
| our lake_watercolor | -12.4 | -4.5 |
| our fruit_watercolor | -19.9 | -8.4 |
| our cabin_watercolor | -26.2 | -4.0 |
| our fisher_watercolor | +1.0 | -3.4 |

  - In the masters, the darkest pixels lie right at the strongest edges: rims, and dark brush accents drawn at
    the edge. The light side is lightest next to the edge: paper or a hard dry edge.
  - Ours are blurred ramps: the dark side keeps getting darker away from the edge.
  - Target: rim > +10 and halo > +8 at 384 px.
  - The metric cannot tell an edge deposit from a dark brush line, but the masters use both, so both count.

**W3. Granulation and paper.**
- Curtis: granulation "emphasizes the peaks and valleys in the paper", "varies from pigment to pigment, and is strongest
  when the paper is very wet". Denser pigments settle earlier (separation).
- Code:
  - paper height h from 2-octave noise (cold press: a feature size of 3-6 px at 384);
  - deposit `rho *= 1 + g_k * (0.5 - h)`, with g_k 0.3-0.6 for the ultramarine, earth and shadow glazes and 0.1 for the
    yellows;
  - multiply only in glazes, never in the reserved paper;
  - dry-brush: in strokes marked dry, zero the pigment where h > 0.6.
- Measure: inside flat wash regions, the high-pass residual std (grain in `fingerprint.py`) should be 3-8 levels and
  correlate with the paper-height texture. Our watercolours have grain 2.4-4.0, with no visible granulation in the lake
  sky.

**W4. Three passes, value-gated.**
- Rule: the tea pass covers more than 85% of the non-reserved area, milk covers 30-55% (midtones and shadows), and honey
  2-3%.
- Measure: from the value plan, the share of pixels darker than each pass threshold.
- Seen in: `fruit_watercolor` (a dark green opaque wall over 40% of the frame) and `lake_watercolor` (a lake at a
  uniform mid value). Both have the middle value everywhere and no honey accents.

**W5. Few, simple shapes in water and sky.**
- research16 rule 9 already covers this. Not repeated here.

**W6. Pencil underdrawing stays faint and broken.**
- Rule: graphite only on the subject's contours, at 15-30% darkness, broken in 20-40% of its length, never on reserved
  whites, and never as closed rings round the snowcaps (X1).

### Ink and wash (line and wash)

Marks:
- a pen line (weighted per P2);
- one or two transparent washes per shape, which may slip off the line ("registration slop" of 1-3 px);
- paper reserved for the lights;
- the darkest values carried by the ink line or hatching, not by the wash.

- Order: pen line, wash 1 over everything but the lights, wash 2 on the shadow shapes, ink accents.
- Seen in:
  - `lake_inkwash` and `fruit_inkwash` read well: dark-side rim +45 and +72, because the pen line sits on the edge;
  - the lake sky has a hard horizontal seam: two wash bands meeting with a hard edge in open sky, which is an
    unplanned hard edge;
  - the snowcaps are outlined as closed triangles (X1).
- Rule IW1: washes are flat inside a shape and may offset from the line by 1-3 px on one side. The sky is one graded
  wash (top dark to horizon light), never two bands.
- Measure: in sky regions, the max of the vertical luminance derivative after a 3 px blur should be under 6 levels per
  px. Anything sharper is a seam.

### Pen and ink

Marks:
- firm black lines, with value made by line weight and spacing ("The depth or darkness of the tone will depend on the
  weight, or width of the lines, or the distance at which they are placed", *Elements of Pen-and-Ink Rendering*, 1905);
- white specks inside even the darkest tone ("seldom, if ever, advisable to use an absolute black");
- light tones by "firm lines drawn a good distance apart", not weak thin ones;
- outlines mostly suppressed in favour of masses;
- hatch direction by plane (buildings horizontal or vertical, foliage and distance diagonal, per the Maginnis figure in
  the same text);
- cross-hatching "never introduced except where required";
- ground and sky left plain unless a value is needed;
- texture "suggested rather than expressed".

Order: pencil layout, contour on the shadow side, hatch planes from light to dark, accents, break the lit lines.

**P1. Three to five values, each a fixed (width, spacing) pair.**
- Rule: the 1905 text uses 3 values (black, half tone, white) in practice and up to 5, saying more is "seldom
  necessary".
- Code: map the value plan to at most 5 hatch classes: paper, open, medium, close, close plus cross. The class sets the
  line width (1, 1, 1.5, 2, 2 px at 384) and spacing (paper, 6, 4, 3, 3 px).
- Measure: the histogram of local ink density in 9 px windows should show 3-5 peaks.

**P2. Weight hierarchy.**
- Rule (copy rule I2 extended to scenes): silhouettes and accents 2-4 px, form lines 1-1.5 px, hatching 0.5-1 px. The
  shadow-side contour is firm and the lit side broken or absent.
- Measure, `inkstats.py` width percentiles:

| image | p50 | p90 | p99 |
|---|---|---|---|
| Booth, Flying Islands (CC BY-SA 4.0 scan) | 1.0 | 3.0 | 7.2 |
| our fisher_pen | 1.0 | 3.0 | 7.2 |
| our fruit_pen | 1.0 | 1.8 | 6.2 |
| our lake_pen | 1.0 | 1.0 | 3.5 |

  - The portrait has the hierarchy. The landscape has none: every line is a hairline.
  - Target: p90 of 2.5 or more and p99 of 5 or more on every pen render.

**P3. Stipple and short marks come from value, not a uniform scatter.**
- Seen in: `lake_pen`, where the mountains are filled with an even scatter of tiny dots (speck share .139 vs Booth's
  .064).
- Rule: stipple density is proportional to darkness, and it falls to zero on lit planes.
- Measure: correlation between the speck count in 16 px windows and the value plan's darkness. Target above 0.6.

**P4. Ruled lines need a hand.**
- Seen in: `fruit_pen` (the table) and `lake_pen` (the water), drawn as perfectly straight, evenly spaced lines.
- Rule (copy rule H3): spacing jitter of about 15%, staggered ends, a slight bow, and lines broken where the light hits
  the water.
- Measure: the coefficient of variation of the gap between neighbouring parallel lines. Target 0.1-0.25; below 0.05
  reads as ruled.

### Pencil and charcoal

Marks:
- Pencil:
  - a value scale of 5-9 steps;
  - strokes along the form, with lengths drawn from a wide distribution;
  - layered grades (H first, soft grades last);
  - the paper tooth showing in the light passes and filled in the dark;
  - eraser lifts for the highlights;
  - a vignetted background, with the drawing fading out at the edges.
- Charcoal:
  - a toned or rubbed mid-grey ground;
  - big soft masses;
  - lifted lights;
  - very dark velvety accents;
  - a few searching lines;
  - smudged edges;
  - strong tooth texture.

**D1. Mass first, line last.**
- Rule: charcoal starts with a rubbed tone over 60-100% of the page, then masses the darks, then lifts the lights. Lines
  are accents (under 10% of the marks).
- Seen in: `lake_charcoal` and `fruit_charcoal`. Both are line drawings with scribbled fill, every form outlined, and
  the fruit bare paper with ringed highlights.
- Measure:
  - the mid-grey share (L in the 30-70% band) should be 40% or more for charcoal;
  - paper share 15% or less;
  - edge 10-90 width of 3 px or more on most edges (soft).
  - Ours: paper .28-.32.

**D2. Pencil vignettes; it does not fill the page.**
- Rule: the tone fades to paper within 10-20% of the frame edge. Background tone only behind the light side of the
  subject (counterchange), never a uniform scribble over the whole backdrop.
- Seen in: `fruit_pencil` and `fisher_pencil` (the whole background scribbled at equal density).
- Measure: the ink density in the outer 12% border divided by the density in the subject's bounding box. Target below
  0.4.

**D3. Highlights are lifted or reserved, never outlined.**
- Rule: same as X1.
- Code: the highlight region gets an eraser-lift mask (multiply the graphite by 0.2-0.4 with a soft 2-3 px edge),
  never a contour.

**D4. The tooth.**
- Rule: light passes deposit only on the paper peaks (gate h > 0.5) and dark passes fill the valleys.
  `paint/pencil2.py` already gates by the tooth. Keep it, and add it to charcoal at a coarser feature size (5-8 px at
  384).

### Oil and gouache

Oil marks:
- visible directional strokes, broad in the background and fine at the focus;
- thin, transparent darks and thick, opaque lights (impasto catching light);
- lost and found edges;
- broken colour;
- a toned ground glimpsed between strokes.

Gouache marks:
- matte, flat, opaque shapes with crisp edges;
- lights laid over darks;
- little blending;
- darks dry lighter (Gurney: matte surfaces scatter more light, so darks "dry lighter in tone");
- a few dry-brush textures;
- Eyvind Earle-like flat pattern when stylised (big dark shapes blocked in first along horizontals and verticals).

**O1. A stroke-size hierarchy.**
- Rule: the brush radius at the focus is 0.3-0.5x the background brush. Background strokes are 2-3x longer and fewer.
  The focal area gets the only small strokes.
- Code: `paint/strokes.py` already has radii (22, 11, 6, 3) and focal gating. The renders show the same visible mark
  size everywhere (`lake_gouache`, `lake_oil`).
- Measure: the local stroke scale is the autocorrelation length of the high-pass luminance in 24 px windows. The ratio
  of the median background scale to the focal scale should be 2 or more.

**O2. Thin darks, thick lights.**
- Rule: impasto ridges only where the value is in the top 40%. Darks are smooth and thin, and show the ground or canvas
  weave.
- Measure: the high-pass energy (grain) in the top-40% value pixels divided by the grain in the bottom-30% value pixels.
  Target 1.5 or more.

**G1. Gouache is flat.**
- Rule: 60% or more of the area lies in patches of near-constant colour (local std under 3 levels in 5x5). The edges
  between patches are hard.
- Seen in: `lake_gouache`, mottled with small blotches in the sky and water.
- Fix: posterize in the value plan first (gouache preset `posterize=4` exists), then lay a few large strokes per patch,
  with the stroke colour jitter at 0.01 or less inside one patch.
- Measure: the flat-patch share and `fingerprint.py` hard share; gouache's should be higher than oil's.

### Linocut and woodcut

Marks:
- solid black masses (the uncut block);
- white lines and areas cut away;
- V-gouge outlines;
- U-gouge clearing marks as tapered lenses that follow a flow;
- textured "peaks" left on purpose;
- uneven ink (light mottling, not salt-and-pepper);
- a bold black-and-white design read from across the room.
- Woodcut adds grain-direction cuts and chunkier, more angular marks.

Order: a notan design (decide black or white for every shape), V outlines round the subject, U clearing with
directional marks, test print, accents.

**L1. Black masses.**
- Rule: about 35-60% of the picture is black (from memory: relief prints read as roughly half black). At least one
  connected black mass covers 15% or more of the picture; the shadow sides of forms and night skies stay black.
- Measure, `inkstats.py` ink share and largest black blob:
  - `lake_lino`: .24 and .039 (fails: reads as a striped engraving);
  - `fruit_lino`: .49 and .47 (black table, good mass);
  - `fisher_lino`: .26 and .24;
  - `cabin_lino`: .62 and .61 (mass correct, but the sky inside it is noise: L3).

**L2. Cut white on black; do not draw black on white.**
- Rule: in a block, the interior detail of a form in shadow is white lines cut into the black, following the form. In
  the light, it is black lines left standing. Fine contour engraving across every surface is a wood-engraving look, not
  linocut.
- Seen in: `fisher_lino`, `fruit_lino` and the lake mountains, all wood-engraving contours.
- Measure: the median width of white lines inside black regions should be 2-4 px at 384; ink widths p50 should be 2 px
  or more.

**L3. Texture is a gouge mark, never pixel noise.**
- Seen in: `cabin_lino` sky, a uniform salt-and-pepper speckle over 45% of the picture.
- Rule: night sky = black with a few white star nicks (2-4 px lenses) and optional sweeping arc cuts. Ink unevenness is
  a low-frequency mottle (8-20 px blobs at 10-15% density loss), not per-pixel noise.
- Measure: the speck share (ink components under 6 px). Target below 2%. It is 0.7-3.8% here, but the cabin sky's
  speckle is in the paper-on-black direction, so measure white specks in the black too.

**L4. No barcode.**
- research16 rule 12 is implemented in `inkmedia/gouge.py`, but `lake_lino` still shows full-width dashes in the sky and
  water.
- Measure: for each horizontal run of white in black, the run length divided by the picture width. More than 5% of runs
  above 0.3 W is a barcode.

### Sumi-e (ink painting)

Marks:
- one ink in 3-5 dilutions ("five shades from wet black to dry gray"; beginners use 3);
- a brush loaded light with a dark tip, so each stroke grades from dark to light along its width or length;
- boneless (mogu) strokes with no outline for soft forms;
- bone strokes (a calligraphic line with pressure) for structure;
- dry-brush kasure, the bristles splitting into streaks;
- dots (moss dots, leaf dots);
- wet bleeds and feathered halos into absorbent paper;
- 40-70% empty paper;
- far forms dissolving into mist;
- a red seal.

Order: plan the empty space, main strokes light to dark, texture strokes (cun) and dots, darkest accents, seal.

**S1. Brush economy: count the strokes.**
- Rule: a sumi-e picture is a few tens of loaded strokes (from memory: 20-80 for a landscape and 5-20 for a single
  subject), each a stamp swept along a path, with width from the pressure profile (a rise in 10%, a hold, a lift in
  30%) and density graded across the stroke (tip side dark).
- Seen in: `fisher_sumie` (a grey filled figure with an outline), `fruit_sumie` (outlined bowl and pears) and
  `lake_sumie` (snowcap triangles outlined). The mist is good. The forms are drawn and filled, not brushed.
- Code:
  - for each object, extract 1-5 medial-axis paths (the skeleton of the mask, pruned);
  - sweep a brush stamp of the object's local width along each path;
  - make the stamp's density profile across the width linear from the tip-side darkness to the heel-side lightness;
  - break dry-brush streaks with bristle masks in the last 30% of the length (streak noise along the stroke direction,
    threshold rising toward the end).
- Measure:
  - the number of connected ink components of size 50 px or more in the final image should be 15-120;
  - orientation coherence inside ink should be low for wet strokes (Sesshu's Haboku: .43; ours .77-.79, meaning
    combed, directional texture fill);
  - dark-side rim, where wet ink pools at the edge: Sesshu +26, our lake_sumie +9.

**S2. No closed outlines on soft forms.**
- Rule: mountains, mist, foliage and fruit are boneless. Bone lines only for branches, rocks, roofs and figures, and
  even there broken.

### Flat vector (mid-century and modern editorial)

Marks:
- shapes, not strokes;
- simplified silhouettes (circle, square and triangle shape language);
- a limited palette of 3-5 key colours plus tints;
- flat fills with at most one shadow shape per object;
- either no outline or a uniform coloured outline;
- pattern repetition (Earle: "trees are tall, ruled columns; his hills are stacked bands of colour ... crisp edges and
  very little blur");
- counterchange (light on dark, dark on light);
- texture, if any, as a uniform print grain.

**F1. Hard numbers.**
- Rule:
  - n95 of 16 or less (before grain);
  - hard-edge share high;
  - no gradients except optionally the sky (at most 2 gradient regions);
  - grain std 1.5 or less, or uniform;
  - every object's value distinct from its neighbours by 12 or more L.
- Measure, `fingerprint.py`:
  - the default "flat vector" route gives n95 399-529 (fails R1);
  - with the flag on, `lake_flatON` gives 39 and `fruit_flatON` 140;
  - the remaining excess comes from soft region edges (blurred one-hot boundaries) and Multiply shadows that blend.
- Fix:
  - snap after the shadow and overlay passes (the final palette is quantised last);
  - draw region edges with a 1 px AA only;
  - make the shadow a separate flat colour per material, not a multiply blend over a gradient.

**F2. Mid-century stylisation (Blair, Earle).**
- Rule: trees and hills become repeated pattern units of 3-7 shapes. Make the shapes geometric: Earle's trees as
  columns, Blair's as lollipops or triangles. Colours are unexpected but harmonised (a gamut mask, research16 rule 5).
  The sky is flat or banded in 2-3 steps.
- Measure: the count of distinct shape templates per category (tree, cloud, hill) should be 2 or less. Repeated
  instances are allowed and wanted.

### Comic and manga

Comic marks:
- a weighted brush or pen line, heavy under and away from the light (Marvel Way);
- spotted blacks;
- feathering on the shadow side of the terminator (Whiting: strokes "gain weight and bunch together" on the shadow
  side);
- flat colours;
- one cel shadow per form;
- background lines thinner.

Manga marks:
- clean line;
- solid black hair and shadows;
- screentone in 1-3 tones (dot screens, gradients);
- speed lines and effect lines;
- lots of white;
- skin white or light tone.

**K1. Spot the blacks.**
- Rule: 15-35% of the figure is solid black, concentrated on one side and framing the focus (research17 rule 22).
  Scenes: cast shadows, night windows, foliage undersides and the interior of the bowl go solid black.
- Measure, `fingerprint.py` black share (L under 40):
  - `lake_comic` .026 (fails), `fruit_comic` .10, `fisher_comic` .13;
  - manga `lake_manga` .13, `fruit_manga` .13.
- Fix: in `inkmedia/ink.py` `spot_blacks`, set the threshold from the value plan's darkest band (rank) instead of the
  local colour near black, so every picture gets its black band.

**K2. Three line weights.**
- Rule: outer contour 2-3x the interior lines, background lines 0.5x foreground (Richmond, research17 rule 23).
- Measure: `inkstats.py` width p90 / p50 of 2.5 or more.

**K3. Screentone carries value, the sky stays light.**
- Seen in: `lake_manga`, where the mountains are pure white with outlines and the sky and water carry the full dot
  screen. The value plan is inverted: the sky is darker than the mountains.
- Rule: screentone follows the value plan. The lightest region is white, mid values get the 10-30% tone, darks the
  40-60% tone, and black stays black. A sunrise sky is a gradient tone, light at the horizon.
- Measure: the correlation between the local dot coverage (in 8 px windows) and the plan's darkness. Target above 0.7.

**K4. Comic sky: one flat colour or a deliberate gradient, no mid-sky seam.**
- `lake_comic` shows two flat bands that meet in a hard line across open sky (by design in `render_comic`). The band
  edge reads as an error.
- Rule: if banded, put the seam behind the mountains or on the horizon.

### 3D toy render

Marks:
- smooth shading with soft area-light shadows;
- strong contact ambient occlusion;
- rounded bevels on every edge (no razor edges);
- subsurface warmth on skin and clay;
- a saturated limited palette;
- a soft rim or fresnel light;
- shallow depth of field or tilt-shift;
- clean plastic or clay speculars (one soft highlight per object);
- no outlines.

**T1. Routing.** "3d render" must reach the 3D renderer (pydraw3d) or a smooth-shading path. Today it is dropped (R1).

**T2. Numbers.**
- Native grid 1.
- Ink share at edges near 0 (no dark contour: the luminance at silhouettes is not lower than both sides).
- One-pixel cluster share under 0.5%.
- Shadow 10-90 width 4 px or more at 384 (soft area light).
- Contact AO: a dark band of 3-8 px under objects on the ground.
- Highlight: one blob per glossy object, covering 0.5-3% of its area.

---

## Part 3. Measurement recipes (all model-free, in `out/research19/media/`)

| script | numbers | use |
|---|---|---|
| `fingerprint.py img...` | native grid; n95 colours; paper share; p2/p98; black share; grain; hard-edge share; region rim; ink share; ink widths w50/w90; orientation coherence; orphans; chroma | the medium identity check (R1) and per-medium targets |
| `edgeprofile.py img...` | rim (dark-side recovery 1-2 vs 5-7 px), halo, 10-90 width | watercolour W2, ink and wash, sumi-e S1, soft edges for 3D, charcoal |
| `inkstats.py img...` | Otsu ink share, width p50/p90/p99, gap p50, speck share, largest black blob | pen P2/P3, linocut L1-L3, comic K1/K2, manga K3 |
| `pixel_stats.py img...` | native grid, colours, n95, 1 px clusters, 2 px or smaller clusters, between-run (AA or gradient) share, near-black | pixel PX1/PX2/PX6 |

Targets per medium (proposed; "est" means my estimate from the literature or study, not a corpus number):

| medium | key numbers |
|---|---|
| pixel | grid of 2 or more; colours 48 or fewer and n95 32 or fewer; 1 px clusters 1.5% or less; between-run 3% or less; checkerboard 2% or less |
| watercolour | paper 10-25% inside the picture; rim > +10; halo > +8; grain 3-8 in washes; honey (the darkest 3% of values) ≤ 3% of area, near the focus and contacts |
| ink and wash | as watercolour, plus pen widths per P2; no seam in sky washes (vertical derivative under 6/px) |
| pen and ink | paper 50-80%; width p90 2.5 or more and p99 5 or more; specks track value (r > .6); parallel-gap CV .1-.25 |
| pencil | paper 30-60% with a vignette (border/subject ink below .4); 5-9 value peaks; tooth visible in light passes |
| charcoal | mid-grey 40% or more; paper 15% or less; most edges soft (10-90 width 3 px or more) |
| oil | background/focus stroke-scale ratio 2 or more; light/dark grain ratio 1.5 or more; ground showing 0-10% |
| gouache | flat-patch share 60% or more; hard share above oil's; darks lifted (p2 of 25 or more, est) |
| linocut | ink share .35-.60; largest black blob .15 or more; white-line width in black 2-4 px; no runs above 0.3 W |
| sumi-e | paper 40-70%; 15-120 ink components of 50 px or more; ink coherence below .6; rim > +15 |
| flat vector | n95 16 or less; grain 1.5 or less; at most 2 gradient regions; neighbour value step of 12 L or more |
| comic | black share .15-.35 in the figure; width p90/p50 2.5 or more; no outline on reflections or highlights |
| manga | screentone coverage tracks value (r > .7); 1-3 tone densities; black share .1-.3 |
| 3d toy | grid 1; no dark contour; soft shadow 10-90 width 4 px or more; one highlight per glossy object |

Caveats:
- All the numbers depend on scale. Compare at 384 px, the size of every render here.
- The reference scans are yellowed and JPEG-compressed, so paper share is a lower bound and grain is inflated.
- My region rim inside `fingerprint.py` (k-means regions) is unreliable on photographs of paintings. Use
  `edgeprofile.py` instead.
- The edge profile cannot tell a dark brush line from an edge deposit.
- A corpus of 10 or more licensed references per medium would turn the "est" targets into ranges. This round measured
  only 5 references.

---

## Part 4. Per-render diagnosis

Default pixel renders (`out/waves_page/img/w16_<i>.png`, measured by `pixel_stats.py`):

| render (prompt) | breaks | numbers | fix in pydraw terms |
|---|---|---|---|
| w16_31 kitchen with copper pots | PX1, PX2, PX6 | 1230 colours, n95 782, 1 px 23%, between 29% | snap the still-life painter's output to material ramps (`stilllife.py` `mr_still` ramp snap covers too little): 3-4 tones per material plus the shared ends |
| w16_36 bowl of fruit | PX1, PX2, PX6 | 772 colours, 1 px 21%, between 36% | same; keep the hue families (not global k-means, see `sheet_px_fix.png`) |
| w16_37 roses in vase | PX1, PX2 | 452 colours, 1 px 23% | same |
| w16_38 teapot and cups | PX1, PX2 | 319 colours, 1 px 25% | same |
| w16_39 books and candle | PX1, PX2 | 1366 colours, 1 px 26% | same; the candle glow gradient becomes 3 compressed bands (PX4) |
| w16_41 bottle and lemons | PX1, PX2 | 1271 colours, 1 px 19% | same; glass gets a 3-tone ramp plus 1 highlight cluster |
| w16_25 deer in misty forest | PX2 | 1 px 5.2%, between 4.9% | grass and leaf texture as stamped clusters of 3-6 px in a texture mask (research16 rule 14), not per-pixel noise |
| w16_53 moon over village | PX2 | 1 px 4.2% | same, for the starfield and grass |
| w16_18 pine forest in autumn | PX6 | between 6.9% | leaf-litter and light-shaft gradients: compress into 2-3 bands |
| w16_16 waterfall | PX2 | 1 px 3.5% | foam and spray as 2-3 px clusters |
| w16_30, w16_54 | (good) | 1 px 0.1% | reference renders for the pixel targets |

Other style words (renders in `out/research19/media/`):

| render | breaks | evidence | fix |
|---|---|---|---|
| lake_watercolor | W1, W2, W4, X1 | sky painted, paper only in the border; rim -12.4 and halo -4.5; snowcaps ringed with pencil | reserve mask; hard edge rims; honey accents; contour form edges only |
| fruit_watercolor | W2, W4 | rim -19.9; an opaque dark-green wall over about 40% | glaze the wall as 2 transparent washes; dark accents at the contacts |
| cabin_watercolor | W1, W2 | the snow painted blue; rim -26 | snow = paper plus cool shadow glaze |
| fisher_watercolor | W2 | rim +1, halo -3 | hard dried edges on the lit face contour (copy-rule P-R5 edge budget) |
| lake_inkwash | IW1, X1 | a hard seam in the sky wash; snowcap triangles | one graded sky wash; drop the albedo contours |
| lake_pen | P2, P3, P4, X1 | width p90 1.0; even stipple (speck .139); ruled water | weight hierarchy; value-driven stipple; jittered water lines broken in the light |
| fruit_pen | P4 | the table as ruled, evenly spaced lines | jitter, bow and break the lines |
| fisher_pen, fisher_lino, fisher_comic, fisher_sumie | X3 | a horizon line through the bust | the portrait backdrop as a tone or gradient, no ground line |
| lake_pencil, fruit_pencil, fisher_pencil | D2, D3, X1 | the whole background scribbled; the highlights ringed | vignette; lift the highlights; no albedo contours |
| lake_charcoal, fruit_charcoal | D1, D3 | outline-first; paper .28-.32; the fruit left white and ringed | rubbed mid-grey ground; mass the darks; eraser lifts |
| lake_gouache | G1, O1 | the sky and water mottled with small blotches | posterize by plan, big flat patches, stroke-size hierarchy |
| lake_oil, fisher_oil | O1 | one mark size across the frame | big background strokes, small only at the focus |
| lake_lino | L1, L2, L4 | ink .24, largest blob .039; dash rows in the sky and water | notan design: black sky or black water mass, white cut arcs |
| cabin_lino | L3 | the sky a uniform pixel speckle; the forest lost into the black | black sky with star nicks; trees as black silhouettes with white cuts |
| fruit_lino, fisher_lino | L2 | wood-engraving contour lines on every form | white cuts in shadow masses only; black lines left standing in the light |
| lake_sumie, fruit_sumie, fisher_sumie | S1, S2 | outlined then filled; ink coherence .77-.79 vs Sesshu .43 | swept, loaded brush strokes on the medial axes; boneless soft forms |
| lake_comic | K1, K4, X1 | black .026; a sky seam; outlined reflection squiggles | value-rank black spotting; one sky colour; no contours on reflections |
| lake_manga | K3, X1 | the sky toned darker than white mountains | tone follows the value plan |
| lake_flat, fruit_flat, fisher_flat, cabin_flat | R1, F1 | the smooth render; n95 398-529 | turn on the flat renderer (`media_flat`); quantise last |
| lake_flatON, fruit_flatON | F1 | n95 39 and 140; soft region edges | 1 px AA edges, flat shadow colours, final snap |
| lake_3d, fruit_3d | R1, T1 | native grid 2 (pixel art); "3d render" tokenised as "3 d" | route to pydraw3d or a smooth path |

---

## Sources

Read by me (fetched page or extracted text):
- Derek Yu, "Pixel Art Tutorial": https://www.derekyu.com/makegames/pixelart.html. Used for the order of work, 1 px
  lines, jaggies, AA placement, selout, 16/32 colours, dithering "sparingly", and banding.
- Arne Niklas Jansson (androidarts), "Pixel art tutorial": https://www.androidarts.com/pixtut/pixelart.htm. Used for
  banding fixes, pillow shading, the 1,1,2,3 steps, orphan pixels, the restrained palette and value separation.
- Raymond Schlitter (Slynyrd), Pixelblog 1, "Color palettes":
  https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes. Used for 9-swatch ramps and +20 degree hue shifts,
  and for saturation peaking mid-ramp.
- Pixel Parmesan, "Dithering for pixel artists": https://pixelparmesan.com/blog/dithering-for-pixel-artists. Used for
  fill vs transitional dithering, the character-sprite warning, and noise.
- Lospec, anti-aliasing tutorial index: https://lospec.com/pixel-art-tutorials/tags/antialiasing. The index only, no
  rules; it points to Pixel Logic (Michael Azzi / Michafrar).
- Curtis, Anderson, Seims, Fleischer, Salesin, "Computer-Generated Watercolor", SIGGRAPH 1997:
  https://www.cs.princeton.edu/courses/archive/fall00/cs597b/papers/curtis97.pdf. I read sections 2.2, 4.3.3, 4.5 and
  6.1 from the extracted text.
- Bousseau et al. 2006, the pigment-density colour formula C' = C - (C - C^2)(d - 1), via a secondary thesis
  (search snippet only): https://cs.brown.edu/research/pubs/theses/masters/2010/doran.pdf
- Marc Taro Holmes, the tea, milk and honey demo:
  http://www.artistsnetwork.com/art-mediums/watercolor/holmes-demo
- Stephen Berry, notes on Zbukvic's *Mastering Atmosphere and Mood in Watercolor* (secondary):
  https://stephenberryart.com/blog/2015/01/cliff-notes-for-zbukvics-mastering.html
- *Elements of Pen-and-Ink Rendering* (International Textbook Co., 1905, public domain), section 1:
  https://archive.org/stream/elementsofpenand00inte/elementsofpenand00inte_djvu.txt. I read only the first 100k
  characters. Guptill's *Rendering in Pen and Ink* is in copyright with no free text, so it is not cited as read.
- Whiting, "Feathering and the Terminator": https://whiting.substack.com/p/feathering-and-the-terminator; and "The
  Weight of Lines": https://whiting.substack.com/p/the-weight-of-lines (both thin).
- Clip Studio Tips 2850, "Sumi-e inkwash": https://tips.clip-studio.com/en-us/articles/2850. Used for the bone and
  boneless methods, the order of work and the seal.

Search snippets only (weaker):
- Gurney's *International Artist* "Five Problems with Gouache" (matte darks dry lighter) and his casein post:
  https://gurneyjourney.blogspot.com/2022/04/casein-colors.html
- Sumi-e five shades and brush loading: https://sites.google.com/sdceonline.com/sumi-e/resources/brush-strokes and
  https://oriental-art.github.io/oriental-art/articles/painting/02_brush_techniques.html
- Eyvind Earle, pattern and flat shapes: https://cuckoocomics.com/eyvind_earle.html and https://d23.com/sleeping-beauty-stunning-art/
- Alla prima, thick over thin and edges: https://eclecticlight.co/2023/11/10/painting-on-the-edge-how-do-you-blur-an-edge/
- Spotting blacks and feathering: https://www.ebsco.com/research-starters/visual-arts/inking

From memory (not verified this round):
- Saint11 (Pedro Medeiros) and Brandon James Greer, on the pixel order of work and hue shifting.
- Lospec palette sizes (PICO-8 16, DB32, Endesga 32/64).
- The rough half-black share of relief prints.
- Sumi-e stroke counts.
- The impasto-on-lights habit of alla prima painters (Schmid, Sargent).
- Mary Blair's shape language.
- Wrightson and Booth's line-weight practice.

Reference images (measurement only, never in generation; in `out/research19/media/refs/`, with origins listed in
`SOURCES.txt`):
- Winslow Homer, *Rum Cay*, Wikimedia Commons "File:Winslow Homer - Rum Cay.jpg", public domain.
- Winslow Homer, *Market Scene Nassau* (1885), "File:Market Scene Nassau by Winslow Homer 1885.jpeg", public domain.
- John Singer Sargent, *Rio dei Mendicanti, Venice*, "File:John Singer Sargent - Rio dei Mendicanti, Venice - Google
  Art Project.jpg", public domain.
- Sesshu Toyo, *Haboku-Sansui*, "File:Sesshu - Haboku-Sansui.jpg", public domain.
- Franklin Booth, Flying Islands illustration (1913), "File:Franklin Booth, Flying Islands illustration, 1913.jpg",
  CC BY-SA 4.0.
