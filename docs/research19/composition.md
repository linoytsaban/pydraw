# Research 19, lane "comp": composition, design and space

Lane output for round 19. Sources were read where a public-domain or web text was reachable (Dow 1914, Poore 1903,
Loomis 1943, Gurney blog, secondary summaries of Bang and Block); everything else is marked "from memory".
A model-free critic implementing the measurement recipes is in `docs/research19/comp/critic.py` (numpy / scipy /
skimage only, 12 s for all 56 renders on CPU); its numbers for the w16 set are in `comp/w16.json`, and three
diagnostic sheets (render with focal peak + thirds grid | 2-value notan | 3-value notan) are `comp/d1.png`,
`comp/d2.png`, `comp/d3.png`. Nothing in pydraw/ was edited.

What pydraw already has (so this report does not re-propose it): `pydraw/director.py` (wave 13) scores laid-out
BOXES for crop, headroom, thirds, lead room, frame / pair tangents, horizon through the head, overlap, mass balance and
"small subject"; `pydraw/craft.py` has an off-by-default value plan and detail budget. The gap is that every one of
those checks is on boxes, before rendering. Nothing checks the PICTURE: its value masses, what actually wins the eye,
whether the subject separates from its ground at squint, or whether the sky ornament outshouts the subject. Most of the
failures below are of that kind.

---

## Top 10 rules that would most improve our pictures

1. **One winner (hierarchy of contrast).** The subject's focal window must own the highest squint-scale value contrast
   in the picture; any other window may reach at most 0.7 of it. Today the sun or moon disc wins in at least 9 renders
   (16, 17, 18, 24, 29, 48, 50, 53, and the window in 12 / 34 / 35). Fix: sky ornaments are drawn at reduced contrast
   (disc L at most sky L + 0.12, halo not ring), shrunk, or left out of frame when the prompt is not about the sky.
   (Poore "one spot toward which, through the suppression of other parts, the eye is led at once"; Dow Subordination.)
2. **Notan first: plan the picture as 2-3 flat values before anything is drawn**, and require the subject to sit in the
   opposite notan family from what surrounds it for at least 70% of its outline. Failures: dog in 0, knight in 6,
   boy in 13, bear in 29, couple in 47, knight in 48 all merge into the dark ground band at squint. (Dow ch. VIII-X.)
3. **Unequal division.** Horizon / floor line / table edge never in 0.42-0.58 of H; pick about 1/3 or 2/3 by what the
   prompt is about (sky is the subject -> horizon at 0.62-0.75 of H from the top, so the sky gets the big share;
   land / figure is the subject -> horizon at 0.25-0.38, see H1). Interiors
   12, 4, 26, 35 split wall/floor exactly at 0.50; 19, 44 put the sea line near the middle. (Dow "fine spacing",
   Payne, film practice.)
4. **Big-medium-small masses.** The 2-value poster should have one dominant mass (45-65% of area), a clearly smaller
   second (15-30%) and at least one small accent (2-10%); dark share 0.25-0.40 or 0.60-0.75, never 0.45-0.55.
   (Payne; Ian Roberts "dominance"; Dow grouping "a contrast of large and small".)
5. **Subject size and crop by shot.** Medium shot: subject 0.40-0.70 H; scene-with-figure: 0.18-0.35 H; never below
   0.15 H. Never crop a figure at a joint (ankle, knee, wrist, elbow, neck) and never let a subject's silhouette touch
   or run within 3% of the frame. Failures: 1, 12, 47 too small; 13, 14 cut at the ankles; 8 cut at the elbow; 7, 20,
   27, 39, 40 touching the frame.
6. **Tangents are banned, overlaps are required.** Two silhouettes either overlap by at least 3% W or keep a gap of at
   least 3% W; a horizon or table edge may not coincide (within 2.5% H) with the top or bottom of an important shape;
   no shape edge may run parallel to the frame within 1-5% of it. Failures: bench top on the horizon (1), sea line
   through the children's heads (44), tree line on the old man's shoulders (43), trunk on the frame edge (16, 18).
7. **Depth = three value layers.** Foreground, middle ground and background each own a value band (means 0.08+ apart at
   squint); contrast falls with distance (near/far local-contrast ratio at least 1.3 by day) and far values move toward
   the sky value. Plus at least one overlap between layers and a foreground "repoussoir" dark in landscapes. Failures:
   15 (all mid values), 6 (castle and knight same band), 21 and 55 (uniform speckle everywhere).
8. **Repetition with variation.** Repeated elements (peaks, trees, trunks, flowers, ducks, loaves, houses) vary size by
   at least 15% (CV) and spacing by at least 20%, come in odd counts and clusters, and shrink with depth. Failures: the
   equal peaks in 9, 15, 17, 55; trunks in 18; the 7 identical flowers in 21; the tree row in 28; houses in 53.
9. **Lead room, headroom and the eye path.** The facing side gets at least 1.5x the empty space of the back side; head
   top 5-12% H below the frame in medium shots; leading lines (path, river, kite string, fence) must end at or point to
   the focal point, not exit the frame. Failures: cow walking out of frame in 46, horse muzzle at the right edge in 23,
   dog nose and tail at both edges in 27, river exiting mid-right in 17, path aiming past the girl in 10.
10. **Thumbnail search, scored on pixels.** Generate 24-64 cheap layouts (boxes + flat notan raster at 64 px), score
    each with the director's box rules PLUS the pixel critic (rules 1-9 above), render only the winner. Dow: "make a
    number of sketches from which the best may be chosen"; Loomis: "make many rough pencil compositions". The search
    exists for boxes in director.py; the missing part is scoring the flat-value thumbnail.

Second-order but cheap: kill the stock sky (sun disc + three puffy clouds + horizon at 0.55-0.62 appears in about 20 of
56 renders, so the set looks templated), and let mood pick line character (Bang: horizontals calm, diagonals tension):
the storm in 52 has no diagonal anywhere.

---

## Full rule list

Each rule: source, rule as code, measurement, renders that break it. "W", "H" = frame size; "squint" = gaussian blur
sigma 2-3 px at 256 px (about 1% of W). Values are CIE L* / 100.

### A. Focal point and hierarchy of contrast

**A1 One focal area, by suppression of the rest.**
- Source: Poore, Pictorial Composition (1903), ch. V "Entrance and Exit": "One spot or circumference there should be
  toward which, through the suppression of other parts, the eye is led at once ... Any element which proves too
  attractive along this avenue of entrance is confusing." Dow, Composition (1914), Subordination: "the parts are
  attached or related to a single dominating element which determines the character of the whole." Bruce Block, The
  Visual Story: contrast raises visual intensity, affinity lowers it (O'Reilly chapter preview).
- Rule: compute contrast budget C(x) = squint value range in a 15 px (6% W) window + 0.35 x chroma range. The focal
  window F (the subject's centre of interest, which pydraw knows: `craft.focus(cv)` / `director._interest(subj)`) must
  hold max C. Every other local maximum farther than 0.25 W from F must be <= 0.7 C(F). When violated, lower the
  contrast of the offender (move its values toward its surroundings) or raise the subject's (rule A3), in that order.
- Measure: `focal()` in critic.py returns the peak location (fx, fy), `fratio` = peak / median window,
  `competitors` = maxima >= 0.85 of the peak farther than 0.25 W, `conc` = share of top-decile contrast within 0.18 W
  of the peak. Pass: peak within 0.08 W of the subject's focal point, competitors = 0, fratio >= 3, conc >= 0.35.
- Breaks: peak lands on the sun or moon in 16, 17, 18, 24, 29, 48, 50, 53 (fy <= 0.17, fx >= 0.8); on the window in
  4, 12, 26, 34; on wall paintings in 35. Competitors >= 3: 1 (6), 2, 3, 17, 22, 25, 28, 33, 38, 42.

**A2 Sky ornaments are subordinate.**
- Source: Poore steelyard (below): an isolated object far from the centre has the greatest pull; a bright disc in a
  corner is the heaviest thing in the frame. From memory: Payne and Gurney both paint the sun as a glow area rather than
  a hard disc unless the sun is the subject.
- Rule: when the prompt's subject is not the sun / moon / sky: (a) default is no disc; light direction shown by the sky
  gradient and rim light; (b) if a disc is drawn (time-of-day words "sunset", "moon", "night" asked for it), its
  diameter is 3-5% W, its L at most sky L + 0.12 within a soft halo of 3x its radius, and it is placed on the side
  opposite the subject at least 0.35 W away (steelyard counterweight, A5); (c) only when the prompt is about the
  moon / sun (53, 15) may the disc be 10-25% W and the focal point.
- Measure: detect bright compact blobs in the top 40% (top 1.5% L, circularity > 0.55); disc contrast = disc L -
  surrounding ring L; must be <= 0.6 x subject focal contrast.
- Breaks: discs at about (0.83, 0.13) in 9, 13, 17, 21, 23, 43, 55 and elsewhere in 1, 5, 6, 10, 14, 16, 27, 28, 40, 44,
  46, 47, 49; moons in 24, 29, 48, 50. In 55 the disc is also physically wrong: a rainbow is opposite the sun, so the
  sun cannot be in the frame with it.

**A3 The subject owns its local value step.**
- Source: Dow ch. X (two values); common illustration teaching "lightest light against darkest dark at the focal
  point" (Loomis Creative Illustration, from memory; Mateu-Mestre Framed Ink, from memory). copy_rules C1.
- Rule: inside a ring 4-10% W around the subject silhouette, |median L(subject) - median L(ring)| >= 0.20 (>= 0.15 at
  night). If the step is too small, the ground mass behind (not a halo) moves away in value; this is exactly
  `craft.value_plan`, which is off by default because it snapped sand to skin tones in pixel mode. Recommendation:
  run it on the flat-value thumbnail (rule J1) before palette snapping, not on the finished pixels.
- Measure: needs the subject mask (pydraw has the ID buffer); reference-free proxy: notan class agreement around the
  subject outline (B2).
- Breaks: 0 (dog vs grass), 6 (knight vs castle), 9 (green dress vs green meadow), 10 (sunflower green on green),
  13 (black hair/pants into the dark tree band), 29 (bear on dark water), 47 (couple on the dark tree band), 48
  (knight on dark castle).

**A4 Detail budget follows the focus.**
- Source: copy_rules C6 (selection / edge budget); Gurney, Imaginative Realism, "center of interest" detail
  (from memory); Ctrl+Paint "rendering only where it matters" (from memory).
- Rule: high-frequency energy (|L - median3(L)|) within 0.18 W of the focus >= 2x its mean beyond 0.35 W. Uniform
  texture (grass tufts, flower dots, sand dots, rain specks) is drawn with a density that falls off with distance from
  the focus and toward the frame corners (density x (0.35 + 0.65 g), g = gaussian of distance from focus, sigma 0.3 W).
- Measure: `busyness()` -> `detail_ratio`. Pass >= 2.0.
- Breaks (detail_ratio < 1.3): 12 (0.28), 17 (0.45), 34 (0.37), 53 (0.57), 16 (0.81), 42 (0.84), 55 (0.85), 15
  (1.24), 33 (1.21), 24 (1.17), 50 (1.16).

**A5 Balance by the steelyard, not by mirroring.**
- Source: Poore ch. III: "On the principle of the steelyard, the farther from the centre and more isolated an object
  is, the greater its weight ... where the subject is on one side of the centre it must exist close to the centre, or,
  in that degree in which it departs from the centre, show positive anchorage to the other side", and "the small
  balancing weight of the steelyard should not become a point causing divided interest." Payne lists "steelyard" and
  "balance scale" as two of his armatures (from memory).
- Rule: weight w(x) = squint |L - mean L| + 0.5 chroma. Weighted centroid within 0.08 W / 0.08 H of centre. If the
  subject sits on a third, place one small isolated counterweight (a bird, a distant tree, a lamp, a light patch) on the
  other side at 0.75-0.9 of the way to the frame, with contrast 0.3-0.6 of the subject's (heavy enough to balance by
  distance, too weak to compete, A1).
- Measure: `balance()` -> (bx, by). Pass |bx| <= 0.08, |by| <= 0.12.
- Note: all w16 renders pass |bx| <= 0.06, mostly by being centred or symmetric (6, 15, 19, 30, 33, 38, 41, 44 are
  near mirror-symmetric). The fix is not balance, it is asymmetric balance: subject on a third + counterweight.

**A6 Centre is allowed, by intent.**
- Source: Molly Bang, Picture This: "the center of the page is the most effective 'center of attention'" (principle
  list via secondary summaries, supersummary.com); Poore's balance test pivots on the true centre.
- Rule: centre placement (|fx - 0.5| < 0.08) is allowed for a frontal portrait, a single still-life object, a symmetric
  building facade and "cozy / calm / solemn" moods; everything else goes on a third (fx in 0.28-0.40 or 0.60-0.72).
  Never the dead zone 0.42-0.46 / 0.54-0.58 (neither centred nor on a third).
- Measure: subject focal fx, fy.
- Breaks: the subject focal sits in the dead zone in 10 (girl 0.42), 43 (man 0.43), 52 (lighthouse 0.38 ok), 47 (0.44).

### B. Notan and value masses

**B1 Two- and three-value poster first.**
- Source: Dow, Composition (1914), ch. I: "Good color is dependent upon good notan, and that in turn is dependent upon
  good spacing"; ch. X: "flat relations of tone and color are of first importance; they are the structural frame, while
  gradation and shading are the finish. To begin with rounding up forms in light and shade ... is to reverse the natural
  order." Payne: a sound pattern of lights and darks matters more than colour (madegooddesigns.com summary).
- Rule (order of operations): 1. choose the notan pattern (which masses are dark, which light) from the layout; 2. assign
  each mass a value band (3-4 bands: light, light-mid, dark-mid, dark); 3. only then pick hues within each band; 4. then
  modelling, texture and detail inside each mass, never crossing the band (a shape's internal value range stays within
  +-0.08 of its band centre except at the focal point).
- Measure: `notan()` (Otsu on squint L, morphological clean, components >= 0.5% area) and `three_value()` (multi-Otsu).
- Breaks: see B3-B4 numbers.

**B2 Figure-ground at squint.**
- Source: Dow ch. VIII ("synthetically related masses of dark and light convey an impression of beauty"); Mateu-Mestre,
  Framed Ink, silhouette readability (from memory); Gurney "silhouette test" (from memory).
- Rule: in the 2-value poster, the subject's silhouette is a single connected shape of one class, and >= 70% of the
  pixels in the 2-4 px ring outside its outline are the other class. If the subject is two-toned (lit / shadow), the
  boundary still needs >= 70% contrast on the side the eye reaches first (the head end).
- Measure: needs the subject mask; proxy without mask: the number of notan components touching the focal window and
  whether the focal window straddles the class boundary.
- Breaks (visible in comp/d2.png): 0 dog merges with the ground mass, 13 boy merges with the dark horizon band, 6
  knight merges with the castle, 47 couple with the tree line, 29 bear with water, 48 rider with castle. Passes cleanly:
  22 fox (dark on light), 38 teapot set, 36 fruit bowl, 37 roses, 41 bottle, 52 lighthouse.

**B3 Unequal masses: big, medium, small.**
- Source: Dow ch. VI: "There is a certain beauty in a contrast of large and small. It is the opposite of Monotony";
  Payne (simplify to 3-5 masses of unequal size, via madegooddesigns.com); Ian Roberts, Mastering Composition,
  "dominance" (from memory); Marco Bucci / Proko big-medium-small (from memory).
- Rule: 3-7 notan shapes >= 0.5% area. Largest m1 in 0.45-0.65, second m2 in 0.15-0.30 with m1/m2 >= 1.6, at least one
  small accent of 0.02-0.10. Dark share 0.25-0.40 (light key) or 0.60-0.75 (dark key); never 0.45-0.55.
- Measure: `notan()` -> dark, n_shapes, m1, m2, m3.
- Breaks: dark share in 0.45-0.55: 7 (0.48), 12 (0.53), 16 (0.55), 29 (0.51), 33 (0.44), 35 (0.53), 38 (0.54), 45
  (0.49), 50 (0.50), 52 (0.51). m1/m2 < 1.3 (two equal halves): 4, 7, 12, 16, 26, 29, 33, 35, 38, 43, 45, 50, 52.
  m1 > 0.85 (one mass swallows everything, nothing to read): 10 (0.90), 32 (0.86). n_shapes <= 2: 5, 6, 10, 25, 36,
  40, 53 (fine for the still lifes, too few for scenes).

**B4 One value dominates the three-value map.**
- Source: Ian Roberts, Mastering Composition (dominant value, from memory); Dow ch. XII three-value studies.
- Rule: in the 3-value map, max class share >= 0.45 and the smallest class in 0.03-0.25 (the accent). A picture of
  three equal thirds reads as a pattern, not a picture.
- Measure: `three_value()` -> dominant, smallest.
- Breaks (dominant < 0.45): 4 (0.37), 12 (0.40), 15 (0.49 ok), 25 (0.41), 26 (0.47), 33 (0.50), 34 (0.39), 35 (0.47),
  38 (0.44), 40 (0.50), 42 (0.54). Light class < 0.03 (no light accent at all): 24, 37, 39, 48 (correct for nocturnes
  only if the focal light is in the mid class; 39's candle flame is too small to register).

**B5 Key and value range follow the mood.**
- Source: Block, contrast / affinity of tone; Bang "white or light backgrounds feel safer than dark" (secondary).
- Rule: the 2nd-98th percentile L range is >= 0.55 for day scenes and >= 0.40 at night; calm prompts may compress the
  range in the background but never at the focal point. Night: the light key lives in 2-6% of the picture (windows,
  lamp, moon glint) and every such light sits within 0.25 W of the subject.
- Measure: `value_range()` -> L2, L98.
- Breaks: 15 (0.31-0.84 but the subject area is all mid values), 24 (0.06-0.42), 29 (0.05-0.40), 39 (0.02-0.37:
  the candle exists but is tiny), 48 (0.06-0.50), 51 (0.13-0.55: windows scattered everywhere, no light grouped).

### C. Space and depth

**C1 Three depth layers, each with its own value band.**
- Source: Payne (foreground, middle, distance as separate value masses, via secondary); Gurney, Color and Light,
  atmospheric perspective (from memory); Hans Bacher, Dream Worlds, layered layouts (from memory); Bruce Block, deep
  space cues (O'Reilly preview / secondary).
- Rule: assign each depth layer a value band before drawing. Day, front-lit default: FG dark-mid, MG mid, BG light-mid
  toward the sky value; back-lit / sunset: FG darkest, BG lightest. Mean L of adjacent layers >= 0.08 apart at squint.
  Local contrast falls with distance: c_near / c_far >= 1.3; far layer value closer to sky value than near.
- Measure: `depth_layers()` -> c_far (band at the detected horizon), c_near (bottom 25%), depth_ratio, L_far, L_near,
  L_sky. Pass: depth_ratio >= 1.3 and |L_far - L_sky| < |L_near - L_sky|.
- Breaks (depth_ratio < 0.7, i.e. the distance is busier than the foreground): 4 (0.43), 6 (0.46), 10 (0.50), 16
  (0.45), 18 (0.39), 22 (0.47), 24 (0.45), 26 (0.36), 31 (0.51), 35 (0.29), 38 (0.24), 48 (0.37), 52 (0.11). In the
  meadow-template scenes the foreground carries uniform tuft speckle at the same contrast as the middle ground (13,
  21, 49, 55), which flattens them.

**C2 Overlap is the cheapest depth cue; use it on purpose.**
- Source: universal; Mateu-Mestre Framed Ink (from memory); Scott Robertson How to Draw, overlap and diminution
  (from memory); director.py already penalises > 30% hiding.
- Rule: every picture with 2+ things has >= 1 overlap between a nearer and a farther thing, hiding 8-30% of the
  farther one, and the nearer one has the stronger edge contrast. The subject overlaps the ground line (horizon, floor
  line, table edge): it stands in front of it, it does not float above it.
- Measure: from the ID buffer: overlap count and hidden fraction; reference-free: count T-junctions in the 3-value
  map (a boundary of two regions ending on a third).
- Breaks: lineups without overlap in 38 (cup-pot-cup on one line), 44 (child-castle-child), 46 (cow | path | farmer),
  28 (three ducks in a row), 21 (flowers), 19 (two palms), 32 (two shelves flanking a chair).

**C3 Scale diminution from one eye level.**
- Source: Loomis, Figure Drawing for All It's Worth (1943) p. 36-37: "Horizon must cross all similar figures on a level
  plane at the same point", "A picture can have only one horizon, and only one station point", "draw a key horse or cow
  or chair or boat. The important thing is that all figures retain their size relationships". Gurney, "Eye Level, Part
  1" (gurneyjourney.blogspot.com/2008/10/eye-level-part-1.html): draw the eye level first.
- Rule: choose camera height c (in world units) first; then every grounded object of world height h whose base is at
  image row y_b has image height h_px = h * (y_b - y_h) / c, where y_h is the horizon row. Equal-height things cross the
  horizon at the same fraction of their height (c / h). pydraw's `layout.project()` already does this per item; the
  rule to add is that props, furniture and buildings obey the same c (see C4) and that same-kind repeats (trees,
  flowers, houses, ducks) are placed at different depths so they diminish.
- Measure: for each grounded object (ID buffer), fraction f = (y_b - y_h) / h_px must be equal (+-10%) for all objects
  of the same real height class; reference-free: no.
- Breaks: 21 (7 flowers of equal size on one row), 53 (houses: near and far equal-sized), 28 (ducks), 1 (man vs
  bench: the bench reads oversized for the seated man), 31 (pots fill the frame with no scale cue).

**C4 Consistent perspective inside interiors and still lifes.**
- Source: Robertson How to Draw; Mateu-Mestre Framed Perspective (both from memory); Loomis "only one station point".
- Rule: one eye level and one vanishing system per picture. Floor (rug, tiles, boards), table top, shelves and windows
  all converge to the same VP(s). Table tops seen from a standing eye level (c = 1.6 m, table 0.75 m) show a top depth
  of about 0.25-0.45 of their width; cups / bowls on them get ellipses with minor/major ratio equal to sin(view angle)
  of that table top (about 0.25-0.45). Front-on (orthographic) furniture on a perspective floor is forbidden.
- Measure: from the layout: VP of each receding line set (all must agree within 2% W); ellipse ratio vs plane ratio.
- Breaks: 34 (table orthographic over a strongly receding checker floor), 33 (table front-on, rug in perspective),
  38 (steep table top vs shallow cup ellipses), 12 / 4 / 26 (rug VP at frame centre while the window wall is flat-on:
  acceptable one-point, but the furniture is side-on), 35 (easel side-on, floorboards radial).

**C5 Objects sit on the ground plane.**
- Source: Loomis p. 37 ("This keeps them on the same ground plane"); Gurney eye-level series.
- Rule: every grounded object has a contact shadow (a dark band 1-3% H tall directly under its base, the darkest value
  of its cast shadow) and its base row lies below the horizon. Seated / leaning poses touch their support with a
  contact shadow too.
- Measure: darkest 3% of L inside a band 0-2% H below each object's base (ID buffer).
- Breaks: mostly passes in w16 (cast shadows are drawn). Weak: 9 (dress hem floats on grass), 20 (cabin on flat pink
  snow with a detached shadow), 22 (fox base in white snow).

**C6 Foreground framing (repoussoir) for landscapes.**
- Source: Payne's "tunnel" / framing armatures (from memory); Bacher (from memory); Dow's tracings of Hiroshige
  (ch. VI).
- Rule: open landscapes without a figure get a dark, simple foreground shape (rock, bank, tree trunk, branch, grass
  silhouette) touching one or two frame edges, 10-25% of the area, at the darkest value band, low detail; it is never
  symmetric (one side only, or both sides with 2:1 width).
- Measure: dark-class share in the bottom 25% and in the outer 15% columns.
- Breaks: 15, 17, 21, 55 (no foreground shape at all), 16 (trees on BOTH edges equal width = symmetric frame, plus
  a tangent with the frame).

### D. Horizon, eye level and division of the frame

**H1 Horizon placement by subject.**
- Source: Dow ch. V-VI (fine spacing, unequal division of the rectangle; "Opposition ... in landscape where vertical
  lines cut the horizon"); Payne (from memory); photography convention (B&H "horizon just above or below the midpoint
  can look careless").
- Rule (y measured from the top): horizon y_h / H in [0.62, 0.75] when the sky is the subject (sunset, sunrise,
  storm, rainbow, moon, clouds: the sky gets about two thirds); in [0.25, 0.38] when the ground is the subject (meadow,
  field, farm, village, pond, beach activity); never in [0.42, 0.58]. With a figure or animal as the subject the camera
  height (H3) sets it: an eye-level camera puts the horizon through the head, so place the head on the upper third band
  (horizon about 0.30-0.38, clear of crown and chin by H2); a low camera puts it at 0.65-0.80 on the legs.
- Measure: `horizon()` -> hy (strongest long horizontal step between 8% and 92% of H, with span = share of columns
  that carry the step). Trust it when hspan >= 0.6.
- Breaks: 0 (0.52), 4 (0.50), 12 (0.50), 26 (0.49), 29 (0.50), 34 (0.56), 19 (0.47), 44 (~0.53 sea line), 52 (0.55),
  15 (water line ~0.60, mountain base at the middle), 13 / 23 / 43 / 49 (0.55 sky-ground split). Of the 31 outdoor
  renders, 15 have the horizon in 0.45-0.62: the set has one stock horizon.

**H2 Horizon and edges stay off important contours.**
- Source: director.py already keeps the horizon off the subject's head; tangent lists (Mateu-Mestre, Gurney, "visual
  tangents", from memory; secondary: painterskeys / illustrationdept substack).
- Rule: a long horizontal (horizon, floor line, table edge, tree line, sea line) may pass through an object's interior
  but must keep >= 2.5% H from its top edge, its bottom edge, a head's crown, a chin or a shoulder line. Extend from the
  subject to every big object (bench, castle, table, sea line).
- Measure: for each object box (ID buffer), |y_line - y_top| and |y_line - y_bottom|.
- Breaks: 1 (bench top rail on the horizon), 43 (tree line on the man's shoulders), 44 (sea line through the
  kneeling children's heads), 22 (snow edge at the fox's chin), 9 (mountain base at the woman's hips, peaks at her
  head height), 42 (horizon at the girl's shoulders).

**H3 Camera height is a story choice.**
- Source: Gurney "Eye Level, Part 1" (upshot: eye level low, everything above is seen from below; downshot: eye level
  high); Bang (upper half = freedom / triumph, lower half = heavy / grounded, secondary); film practice.
- Rule: "proudly", "heroic", knight, wizard, lighthouse, castle -> low camera (horizon at 0.70-0.80, subject's head in
  the top third, 1-2 VP verticals converge slightly upward if 3-point is available); children, animals, "cozy" ->
  camera at the subject's eye height; vast landscape, village, farm -> high camera (horizon 0.20-0.35, ground plane
  visible).
- Measure: horizon row vs subject's eye row (ID buffer).
- Breaks: 11 (knight "proudly" shot at eye level, horizon mid-thigh would be heroic), 14 (wizard: neutral), 53 / 54
  (village / farm: horizon not high enough to show the ground plan).

### E. Staging subjects

**E1 Shot size by prompt, with readable subject size.**
- Source: film shot sizes (wide / full / medium / close-up, universal); director.py chooses shot already.
- Rule: area of the subject silhouette: close-up / portrait 25-45% of the frame; medium (person or animal is the
  subject, setting secondary) 10-25%; scene-with-figure ("in a kitchen", "on a bench", "in the park") 4-12% with the
  figure on a third and the setting reading as a frame around it; pure landscape: no figure or a scale figure of
  0.5-2%. The subject's height never below 0.15 H.
- Measure: ID buffer subject area / H x W, bbox height / H.
- Breaks: 1 (old man about 0.18 H, the bench is the subject), 12 (knitting woman about 0.25 H in a frame that is half
  empty wall), 47 (couple about 0.15 H), 45 (fisherman not visible at all in the boat), 33 / 54 (the named subject is
  missing).

**E2 Lead room and look room.**
- Source: film practice (lead / nose room); director.py has the rule but measured on boxes, and the render still breaks
  it.
- Rule: for a subject facing or moving left/right, the empty width in front of the face / muzzle is >= 1.5x the width
  behind the tail / back, and the muzzle / nose is >= 0.12 W from the frame edge.
- Measure: subject head x vs facing; front gap / back gap.
- Breaks: 46 (cow faces left at the left edge: walking out of the picture), 23 (horse muzzle at 0.97 W), 27 (dog
  spans 0.08-0.95 W, tail and nose both near the edges), 25 (deer faces right into a tree trunk 0.15 W away), 2 (horse
  galloping right with equal room front and back).

**E3 Headroom and crop lines.**
- Source: film framing (headroom; crop between joints, not on them; from memory, universal).
- Rule: medium shots: crown 5-12% H below the top edge. Allowed crop lines for a figure: mid-thigh, mid-shin, mid-upper
  arm, mid-forearm; forbidden: within 4% of the figure height of ankle, knee, hip, wrist, elbow, shoulder, neck, chin.
  Animals: never crop feet, tail tip or ears; either the whole animal with 0.06 W margin or a deliberate cut through
  the body mass.
- Measure: joint rows / columns (rig) vs frame edges.
- Breaks: 13 and 14 cut at the ankles; 8 cut at the elbow on the right edge; 9 head 0.05 H from the top with the
  figure full-length (crowded); 14 hat tip at the frame top.

**E4 Facing direction and group relations.**
- Source: Bang (secondary): direction and placement carry relation; Mateu-Mestre (from memory): characters in a
  relation face into a shared space; Payne "group mass" armature (from memory).
- Rule: two related figures (mother / child, couple, farmer / cow, man / pigeons, girl / dog) form one group mass: they
  overlap 5-25%, face each other or the shared action, and the group's bbox is on a third. A pair standing apart at
  equal size on either side of a centre gap reads as two pictures.
- Measure: gap between related subjects' masks; facing vectors.
- Breaks: 46 (cow and farmer flank a central path, no overlap), 44 (two children mirror each other around the castle),
  0 (dog and girl joined only by a leash, but OK), 43 (pigeons separated from the man by 0.3 W).

**E5 Action reads by its line.**
- Source: Bang (diagonals = motion / tension; horizontals = calm, secondary summaries); Loomis Creative Illustration
  (from memory).
- Rule: running / galloping / flying subjects get a body axis tilted 10-25 degrees from horizontal and a diagonal in
  the setting (path, wake, string, shadow) that repeats it; sleeping / resting subjects are horizontal and low in the
  frame; standing "proudly" is vertical with a low camera.
- Measure: principal axis of the subject mask.
- Breaks: 4 and 26 "cat sleeping" stands upright (content, but also no horizontal rest line); 27 and 2 are mostly
  horizontal (2 is good); 52 storm has no diagonal anywhere.

### F. Line, eye path and armatures

**F1 Entrance, path and exit.**
- Source: Poore ch. V: "In coming at a picture, the first question is, how to get into it ... One item after another,
  in sequence, the visitor should then be led to" and the ordering of items "in the order of importance".
- Rule: there is an entry (usually bottom edge, lower left or a lit foreground patch), a path of contrast or line
  toward the focal point, and secondary stops in decreasing contrast. Leading lines (roads, rivers, fences, strings,
  shadows, branches) must END at, or point within 15 degrees of, the focal point; a leading line that exits the frame
  must do so beyond the focal point, never before it, and never through a corner.
- Measure: fit straight segments to long edges (Hough on the 3-value boundaries); for each line of length >= 0.3 W,
  angle between its direction at its far end and the vector to the focal point.
- Breaks: 10 (path vanishes at the frame centre, past the girl), 17 (river exits mid right edge, sun is the focal
  point), 47 (river runs out at the bottom left away from the couple), 46 (path leads between the cow and the farmer to
  nothing), 24 (branch ends mid-frame left of the owl, owl sits on its right end: OK).

**F2 Payne armatures as layout templates per prompt category.**
- Source: Edgar Payne, Composition of Outdoor Painting (1941). Payne's named design stems: Steelyard, Balance Scale,
  Circle / O, S or compound curve, Cross, Pyramid / triangle, Three-spot, Group mass, Radiating line, Tunnel, L or
  rectangle, Diagonal, Pattern (list from memory; reviewers confirm the book is built on such skeletal thumbnails
  and stress they are planning tools, not templates: stapletonkearns.blogspot.com 2009, obdg.blogspot.com 2022).
- Rule (assignment, applied as candidate generators in the thumbnail search J1, not as fixed templates):
  - winding river, road, path, coastline: S (one S with 2-3 decreasing bends, entering bottom, ending at focal).
  - lake, valley, forest clearing, interior with window: Tunnel / O (dark frame on 2-3 sides, light centre off-centre).
  - single subject + small counterweight (figure in field, lighthouse, tree): Steelyard.
  - two related subjects of different size (farmer + cow, mother + child): Balance scale with unequal arms, or
    Group mass.
  - castle, mountain, teapot + cups, fruit bowl: Pyramid / triangle (apex off-centre, base unequal).
  - village, flock, ducks, houses: Three-spot or Group mass (3 or 5 units in 2 clusters, sizes 1 : 0.6 : 0.35).
  - sunset / sunrise / rays / waterfall spray: Radiating lines (from a light source placed on a third).
  - forest trunks, city street, bookshelves: Pattern with one interruption (one trunk / one lit window / one gap
    breaks the rhythm at the focal point).
  - storm, gallop, wind: Diagonal.
  - beach, field, snow plain: L (a vertical at one third against the horizontal).
- Measure: armature fit = correlation of the notan poster with a blurred armature mask (cheap, but only for the search;
  not a quality metric on its own).
- Breaks: 15 / 17 / 55 use "pattern" (row of equal peaks) where an O or S would fit; 38 teapot uses a symmetric
  lineup instead of a pyramid; 18 forest is pattern without the interruption; 53 village is "three-spot" with equal
  spots and a moon that outweighs them.

**F3 Opposition and transition between directions.**
- Source: Dow ch. III: "Two lines meeting form a simple and severe harmony" (Opposition: verticals cutting the
  horizon); Transition: a third line softens the corner.
- Rule: a landscape with a dominant horizontal needs at least one vertical that cuts the horizon (tree, figure,
  lighthouse, mast) placed on a third; a picture made only of horizontals is reserved for "calm / quiet" prompts.
- Measure: oriented edge energy histogram (structure tensor on the 3-value map): share of vertical vs horizontal edges;
  a vertical crossing the horizon row within 0.28-0.40 or 0.60-0.72 W.
- Breaks: 15, 17, 21, 28, 55 (no vertical cutting the horizon), 54 (poles are there but at 0.02 W and 0.15 W).

### G. Rhythm, repetition, variation

**G1 Repetition with unequal intervals.**
- Source: Dow ch. III Repetition: "The intervals may be equal, as in pattern, or unequal, as in landscape"; Dow ch. VI
  "variety in the sizes of buildings and trees" vs "rows of dull ugly blocks".
- Rule: for N repeated units of one kind in a landscape / scene: sizes drawn from a ratio chain with CV >= 0.15 (e.g.
  1, 0.8, 0.65, 0.5 ...), spacing CV >= 0.2 with at least one cluster (2-3 units within 0.5 unit-width) and one gap
  >= 2 unit-widths; prefer odd counts; heights of peaks: one dominant at 1.0, others in 0.55-0.85 and no two within 5%.
- Measure: from the ID buffer: CV of instance heights and centre spacing per concept. Reference-free: autocorrelation
  of the column profile of the 3-value map (a strong periodic peak = comb).
- Breaks: 9, 15, 17, 55 (equal peaks, evenly spaced), 18 (trunks evenly spaced), 21 (7 equal flowers), 28 (tree row,
  equal ducks), 34 (loaves on the shelves identical), 51 (window grid uniform), 53 (houses equal), 19 (two mirror
  palms).

**G2 Variety across the set (no stock furniture).**
- Source: lane observation on w16 (not a book rule); Dow's whole method is variation of one subject in many
  rectangles.
- Rule: the default sky elements (sun disc, cloud clusters, distant hill band) are chosen per picture by mood and by
  the armature, and are absent by default. Clouds when used: 1-3 masses of unequal size, oriented along the armature
  (diagonal for storm / wind, horizontal for calm), never three similar puffs.
- Measure: across a batch, the variance of (horizon y, disc position, cloud count); flag a batch where > 25% of
  outdoor renders share horizon within 0.05 and disc position within 0.05 W.
- Breaks: 1, 5, 9, 10, 13, 14, 16, 17, 21, 23, 27, 28, 40, 43, 44, 46, 47, 49, 55 share the same sky kit.

### T. Tangents and the frame

**T1 Frame tangents.**
- Source: tangent lists (Mateu-Mestre Framed Ink and Gurney, from memory; "stolen edge / half shape / closed corner /
  fused edge" taxonomy, secondary: 3dartist.substack.com, illustrationdept.substack.com); Poore (the frame as part of
  the balance).
- Rule: no shape edge runs parallel to a frame side within 1-5% W over more than 25% of that side; no silhouette ends
  within 0-3% of a frame side (either it is cut clearly, >= 8% of the object outside the frame, or it keeps >= 3% W of
  air); no object's corner sits in a frame corner.
- Measure: `frame_tangents()` -> worst side and share of that side where a perpendicular step > 0.06 occurs at offsets
  2-13 px. Pass: tan_share <= 0.25 (interiors whose wall / floor meets the frame are exempt for top / bottom).
- Breaks: 18 (0.67, a trunk on the right edge), 32 (0.62, a bookshelf on the left edge), 16 (0.29 left trunk), 20
  (0.24, cabin on the left edge), 27 (0.54 bottom), 30 (0.80 bottom floor edge), 33 (0.98 bottom rug edge), 34 (0.59
  top), 4 / 26 (0.40 / 0.41 top: curtain rod / wall top). Touching-the-frame crops seen in the sheets: 7 (cabin right),
  39 (books right), 40 (basket left), 8 (arm right), 31 (pot right).

**T2 Kissing shapes.**
- Source: as T1 ("kissing" / near-touching silhouettes; secondary: painterskeys.com).
- Rule: two silhouettes of different objects either overlap by >= 3% W or keep a gap of >= 3% W; same for a silhouette
  and a long line (horizon, table edge, path edge). Points where 3+ edges meet are moved apart.
- Measure: `point_tangents()` counts gaps narrower than 1.2% W that separate two components of the same 3-value class
  (near-kisses). Pass: <= 8 at 256 px for scenes (texture-heavy scenes inflate it; read together with hf_all).
- Breaks (kiss >= 20): 51 (69), 32 (46), 18 (32), 19 (30), 45 (30), 11 (22), 52 (22), 53 (22), 6 (20). Seen
  directly: 49 kite touching the sun halo; 33 lamp shade overlapping the picture frame edge; 31 two pots kissing.

### S. Simplification

**S1 Simplify by masses, then texture inside the mass.**
- Source: Payne via madegooddesigns ("Detail stays inside each shape and doesn't break its outline"); copy_rules C1 /
  C6; Dow ch. X ("No accidents enter into pictures, but every line, light, and dark must be part of a deliberate
  design").
- Rule: texture marks (tufts, flower dots, sand dots, leaves, rain) stay within +-0.06 L of their mass's band, and their
  count per area falls off from the focus (A4). Areas that are neither focal nor framing get the mass value alone.
- Measure: `hf_all` and per-mass internal std of L after the squint.
- Breaks: 15 (0.31 hf: water and sky shimmer stripes everywhere), 17 (0.31), 19 (0.33 sand dots), 20 (0.28), 22
  (0.27), 45 (0.28), 55 (0.34), 35 (0.29 floor dots).

**S2 Fewer, bigger things.**
- Source: Loomis Creative Illustration (from memory: "Do not only fill the space with the figure stretched stiffly
  across it", verified in Figure Drawing for All It's Worth, illustration chapter); Dow ch. VI ("rigorously exclude detail").
- Rule: a picture has at most 1 subject group + 2 secondary groups + 1 framing device + texture. Every extra object
  must be either in the subject group or below 0.3 of the subject's contrast.
- Measure: count of notan / ID components above 1% area with contrast >= 0.5 of the focal contrast.
- Breaks: 35 (six paintings, a window, two lamps and an easel all equal), 12 (painting, shelf, cups, window, plant, rug
  compete with a small figure), 32 (all shelves at equal emphasis).

### J. Planning procedure (orders of operation)

**J1 Thumbnail search.**
- Source: Dow ch. III: "It is important in all such work to make a number of sketches from which the best may be
  chosen"; Dow ch. VIII: "Try a large number of arrangements, set them up in a row and pick out the best"; Loomis
  (Figure Drawing, illustration chapter): "Make many rough pencil compositions ... work up some small thumbnail roughs"; Payne's
  armatures as the generator.
- Procedure:
  1. Parse -> subject group, secondary things, setting, mood.
  2. Generate K = 24-64 candidates = armature (F2) x shot (E1) x horizon band (H1) x side (left / right third) x camera
     height (H3) x stagger pattern (existing director). Each candidate is a box layout.
  3. Rasterise each candidate as a 64 x 64 flat notan thumbnail: every box / silhouette proxy filled with its planned
     value band (B1, C1), sky as one band, ground as one band, sky ornament if any as a disc of its planned value.
     Cost: about 1 ms each.
  4. Score = director.score (boxes) + pixel score on the thumbnail: A1 (focal owns max contrast; competitors), B2
     (figure-ground ring), B3 (mass sizes), C1 (layer value gaps), H1 / H2 (line placement and tangents), T1 / T2,
     G1 (repeat CV), plus a small novelty term against the last N renders of the batch (G2).
  5. Render only the best; then run the full critic on the rendered pixels; if any hard rule fails (A1, B2, E3, T1),
     apply the local fix (value step for B2, contrast drop for A1) and re-render once.
- Measure: log every candidate's score and its pass / fail list in the trace, so ablations can turn rules off one at a
  time (the method that worked in wave 17-18).

**J2 Order of decisions for every picture.**
1. Story and mood -> shot, camera height, line character (horizontal / vertical / diagonal), key (light / dark).
2. Armature + horizon band + subject side.
3. Notan: which masses are dark / light; value band per depth layer.
4. Subject placement, size and crop; lead room / headroom; group mass.
5. Secondary things placed as steelyard counterweights and along the eye path; overlaps.
6. Tangent pass (move things by 3-6% to resolve).
7. Hue within bands; then modelling; then texture with the detail budget.
8. Critic on pixels; one corrective pass.

---

## Measurement recipes (all in comp/critic.py, numpy / scipy / skimage, CPU)

All at 256 px; squint = gaussian sigma 2-3 px; L = CIE L*/100. Thresholds are first guesses to be calibrated on a
licensed reference corpus (copy_rules tier 2) before they become gates.

| metric | recipe | pass |
|---|---|---|
| notan dark share | Otsu threshold on squint L; close + open 2 iterations | 0.25-0.40 or 0.60-0.75 |
| notan shapes / masses | connected components of both classes >= 0.5% area; m1, m2, m3 | 3-7 shapes; m1 0.45-0.65; m1/m2 >= 1.6; m3 >= 0.02 |
| notan separation | median squint L of light class - of dark class | >= 0.25 day, >= 0.18 night |
| 3-value dominance | multi-Otsu (3 classes) shares | max >= 0.45; min 0.03-0.25 |
| focal peak | C = squint value range in 15 px + 0.35 chroma range; 4% frame margin ignored; blur sigma 6; argmax | within 0.08 W of the subject's focus |
| focal ratio / concentration / competitors | peak / median of C; share of top-decile C within 0.18 W; other maxima >= 0.85 peak beyond 0.25 W | >= 3; >= 0.35; 0 |
| horizon | row-mean Lab profile; max step over +-4 rows between 8% and 92% H; span = columns with |dL| > 4 | not in 0.42-0.58 (when span >= 0.6) |
| frame tangent | per side, offsets 2-13 px: share of the line with perpendicular step > 0.06 | <= 0.25 |
| near-kisses | 3-value map: closing gaps < 1.2% W that join two components of the same class | <= 8 |
| balance | centroid of w = squint |L - mean| + 0.5 chroma | |bx| <= 0.08, |by| <= 0.12 |
| depth ratio | mean local RMS contrast (7 px) in bottom 25% / in band around the horizon | >= 1.3 (day) |
| aerial perspective | L_far, L_near, L_sky band means | |L_far - L_sky| < |L_near - L_sky| |
| detail budget | |L - median3 L| mean within 0.18 W of focus / beyond 0.35 W | >= 2 |
| value range | L 2nd / 98th percentile | span >= 0.55 day, >= 0.40 night |

Recipes that need pydraw's own buffers (the renderer knows the subject; a critic in the loop should use the ID / gbuf
buffers instead of guessing): subject area and bbox (E1), subject-ring value step and notan agreement (A3, B2), lead
room / headroom / joint crops (E2, E3), horizon vs object tops (H2), overlap count and hidden fraction (C2), per-object
eye-level fraction (C3), contact shadow (C5), repeat size / spacing CV (G1). Each is a few lines over the instance list
plus the ID map; director.score already has the box versions of E2 / E3 / C2.

Validation done here: the focal peak lands on the subject in the clean still lifes (36, 37, 39, 41) and portraits (3,
9), and on the sun / moon / window where a human also sees the ornament winning (16, 24, 29, 53, 12); see
comp/d1.png. Known blind spots: the horizon finder picks a cloud band in some sunsets (hy 0.17-0.35 in 18, 28, 14,
40); `kiss` is inflated by speckle texture; the focal peak can sit on a high-contrast edge next to the subject (13 at
the boy's feet, 22 at the fox's tail) rather than on the head; balance is lenient for centred pictures.

---

## Per-render diagnosis (w16, pixel default)

Numbers from comp/w16.json: dark = notan dark share, focal = (fx, fy) of the contrast peak, hy = horizon, dr = depth
ratio, tan = worst frame-tangent share. "Fix" is stated in pydraw terms (director / layout / craft / sky knobs).

| # | prompt | what breaks (rule) | numbers | fix in pydraw terms |
|---|---|---|---|---|
| 0 | girl walking her dog in the park | dog merges with the dark ground mass (B2); busy high-contrast sunset clouds compete (A1); horizon near middle (H1) | dark .68, hy .52, comp 0 | value plan: dog one band lighter than grass or rim-lit; sky clouds within +-0.1 L of sky; horizon off the middle (.33 ground-led, or .65 for the sunset) |
| 1 | old man reading a newspaper on a bench | man about 0.18 H, bench is the subject (E1); bench top rail on the horizon (H2); sun disc + 3 cloud groups (A2, G2); 6 competitors (A1) | comp 6, hy .55 | medium shot, bench at 3/4 view (two-point) with overlap, horizon below the bench top or above the head, no disc |
| 2 | horse galloping across a field | equal room in front and behind (E2); striped sky busy (S1) | focal .62,.54, hy .31 | horse on left third facing right; sky bands merged into 2-3 masses |
| 4 | cat sleeping on a windowsill | floor / wall split at 0.50 (H1); empty rug fills 35% (S2); two windows compete (A1); cat upright (E5) | dark .60, m1/m2 1.3, dr .43, tan .40 top | close shot on the window (cat >= 0.35 W, horizontal sleeping pose), drop the second window and rug, glass light / cat dark |
| 6 | knight holding a sword in front of a castle | knight and castle in the same value band, knight lost (B2, C1); symmetric castle centred | dark .42, dr .46, kiss 20 | castle pushed back and lightened (aerial), knight darkest + lit edge, castle off-centre pyramid |
| 7 | cozy cabin in a snowy forest at night | cabin cropped at the right edge (T1, E3); dark share 0.48 (B3) | m1/m2 1.16 | cabin to 0.45 W on the left third, snow foreground light mass, trees as dark frame on one side |
| 8 | portrait of an old fisherman | arm cut at the elbow on the right edge (E3); head small for a portrait (E1) | focal .59,.38 | crop at mid upper arm or include the elbow; head 0.30-0.40 H |
| 9 | young woman with red hair in a green dress | green dress on green meadow (A3, B2); equal peaks (G1); mountain base at her hips, crown 0.05 H from top (H2, E3) | v_light .07 | lighter path / sky behind the dress or darker dress band; one dominant peak; full figure 0.85 H with 0.08 headroom |
| 10 | smiling girl holding a sunflower | notan 90% light, no dark anchor (B3); path vanishes past her at centre (F1); sunflower green on green (A3) | dark .10, m1 .90 | dark foreground or tree mass 20-30%; path ending at her feet; sky-backed sunflower (raise it above the horizon) |
| 12 | old woman knitting in a rocking chair | figure about 0.25 H in a half-empty room (E1, S2); wall / floor at 0.50 (H1); window wins focal (A1); detail ratio .28 (A4) | dr .75, detail .28 | medium shot, floor line at .70, window as backlight behind her head, lamp or window light on the knitting |
| 13 | boy in a yellow raincoat | cut at the ankles (E3); hair and trousers merge with the dark tree band (B2); sun disc (A2) | hy .55, tan .16 | crop mid-shin or show feet with ground; eye-level camera: horizon at .33 through the head, clear of crown and chin; drop disc; rain mood = diagonal streaks |
| 14 | wizard with a long white beard and blue hat | feet cut, hat tip at the frame top (E3); sun disc behind (A2) | focal .54,.62 | low camera (H3), full figure 0.80 H, 0.06 headroom, staff at 10 degrees not frame-parallel |
| 15 | mountain lake at sunrise | everything mid-value (B5, C1); row of equal peaks (G1); no foreground frame (C6); speckle shimmer everywhere (S1) | sep .16, hf .31 | one dominant peak at a third, dark FG bank on one side, sky / far peaks lighter, still water band without shimmer |
| 16 | waterfall in a green forest | sun disc wins focal (A2); trees on both edges, one on the frame edge (T1, C6); FG empty | focal .91,.09, tan .29 | remove disc, falls lightest value against dark rock, one-sided framing tree 0.15 W in from the edge |
| 17 | rolling green hills with a winding river | sun wins (A2); river exits the right edge (F1); equal peaks (G1) | focal .88,.09, dr 2.06 ok | S armature ending at a focal point (a tree / cottage at the far bend), no disc, unequal peaks |
| 18 | pine forest in autumn | evenly spaced trunks (G1); trunk on the right frame edge (T1); no focal (A1) | tan .67, kiss 32 | pattern with one interruption: one lit gap or one big near trunk on a third, spacing CV >= 0.2 |
| 19 | quiet beach with palm trees at sunset | two mirror palms (G1); horizon .47 (H1); sand dots everywhere (S1) | hf .33, kiss 30 | one big palm on a third + one small far one, horizon at .68 (sky is the subject), sand flat with dots only near focus |
| 20 | snowy mountain valley with a wooden cabin | cabin on the left edge (T1); flat pink snow (C1) | tan .24 left | cabin at 0.35 W with air, snow gets FG shadow band, valley V (tunnel) armature |
| 21 | field of wildflowers under a blue sky | 7 identical flowers in a row (G1, C3); no vertical cutting the horizon (F3); horizon .55-.6 (H1) | dr 1.34 | flowers in clusters with size diminution toward the horizon, one big near cluster on a third, horizon .30 (ground is the subject) |
| 22 | red fox sitting in the snow | fox centred and huge; snow edge at the chin (H2) | dark .21, fratio 9.7 (good notan) | fox on a third facing into space, horizon off the chin |
| 23 | horse grazing in a meadow | muzzle at the right edge (E2); sun disc (A2) | focal .18,.69 | horse moved left 0.15 W, lead room in front of the lowered head |
| 24 | owl perched on a branch at night | moon wins (A1, A2); owl body mid-value on mid ground (A3) | focal .81,.09, fratio 10 (moon) | moon smaller and dimmer or behind the owl as a backlight disc (owl silhouette against it) |
| 27 | golden retriever running on the beach | spans 0.08-0.95 W, both ends near the edges (E2, T1) | tan .54 | dog at 0.6 W, facing side 1.5x, body tilted 10-20 degrees (E5) |
| 28 | family of ducks swimming on a pond | three equal ducks in a row (G1, C2); tree row comb (G1) | n_shapes 7, kiss 13 | mother big in front, ducklings smaller in a curve behind (overlap), tree line as 2-3 unequal clumps |
| 29 | brown bear catching a fish in a river | bear dark on dark water (B2); moon wins (A1) | focal .81,.12, dark .51 | lighter water / spray behind the bear's head, fish lit as the light accent, moon removed or dimmed |
| 32 | library with tall bookshelves and a reading chair | 86% dark, one mass (B3); shelf on the frame edge (T1); chair tiny (E1) | dark .86, tan .62 | lamp-lit chair as the light mass on a third, shelves recede in perspective, edge shelf cut cleanly |
| 34 | little bakery with bread on the shelves | table orthographic on a perspective checker floor (C4); busy checker floor (S1); identical loaves (G1) | detail .37 | one VP for floor and table; floor tiles low contrast; loaves vary |
| 35 | artist's studio with an easel | wall / floor at 0.50; six equal paintings compete (S2, A1) | dark .53, depth .29 | easel on a third lit by the window, 1-2 paintings, floor line .68 |
| 38 | teapot and two cups on a tablecloth | symmetric lineup cup-pot-cup (C2, F2); table top vs ellipse mismatch (C4); dark .54 | m1/m2 1.2 | pyramid: pot behind and left, one cup in front overlapping, the other farther; ellipse ratio from the plane |
| 39 | stack of old books and a candle | books touch the right edge (T1); flame too small to be the light accent (B5) | L98 .37 | books at 0.70 W with air, flame + glow area 2-4%, candle on the left third |
| 40 | basket of apples in the grass | basket cut at the left edge (T1); sky kit (G2) | tan .12 left | lower camera or close-up on the basket with whole silhouette, no sky |
| 43 | old man feeding pigeons in the park | tree line on his shoulders (H2); pigeons apart (E4); dead-zone placement (A6) | hy .62 | horizon below the waist or at eye height, pigeons clustered in front of him with overlap |
| 44 | children building a sandcastle | sea line through the kneeling heads (H2); mirror symmetry (E4) | hy .60 | camera lower: horizon above heads or below shoulders; children overlap the castle from one side |
| 45 | fisherman in a small boat on a calm lake | fisherman invisible (E1); dark .49 (B3); shimmer everywhere (S1) | kiss 30, hf .28 | boat and figure 0.15-0.25 W on a third, dark silhouette against the light water band |
| 46 | farmer walking with his cow down a road | cow faces out of the left edge (E2); cow and farmer flank the path (E4) | focal .63,.56 | both walk toward the viewer or rightward with the cow in front overlapping the farmer, road as S into the distance |
| 47 | couple having a picnic by a river | couple small and merged into the tree band (E1, B2); river leads away (F1) | hy .59, dr 1.89 | closer shot, couple below the horizon on a light blanket, river curving toward them |
| 48 | knight riding a horse toward a castle | rider dark on dark castle (B2); moon wins (A1) | L98 .50, depth .37 | lit castle windows / sky glow behind the rider for a silhouette, rider on the left third heading right (already) |
| 51 | city street in the rain at night | no street, no perspective, no focal (A1, C4); uniform specks (S1) | dark .79, kiss 69 | one-point street, wet road reflections leading to a lit focal shop / lamp, rain as diagonal streaks |
| 52 | lighthouse in a storm | all horizontals, no diagonal (E5, F3); horizon .55 (H1); empty beach 40% | fratio 8.35 (good), dr .11 | diagonal rain and cloud masses, waves breaking diagonally at the base, horizon at .65, light beam as a diagonal |
| 53 | full moon over a quiet village | moon outweighs the houses (A2 exception: here the moon IS the subject, then the houses must be subordinate but not equal); identical houses (G1) | dark .82 | moon on a third, houses as a three-spot group with diminution and one lit window cluster near the moon side |
| 55 | rainbow over a green valley after the rain | sun inside the rainbow, physically wrong (A2); equal peaks (G1); uniform speckle (S1) | hf .34 | no sun in frame; horizon low (.68), rainbow arc from one third, dark wet foreground |

Renders that already do it right (useful as positive controls for the critic): 36 fruit bowl, 37 roses, 41 bottle
and lemons (dark ground, one lit group, strong focal ratio 5-10, contact shadows), 22 fox notan, 30 fireplace (fire
is the focal peak), 49 kite boy (kite string as a diagonal eye path), 25 deer (fog layers give real depth).

---

## Sources

Verified in text this session:
- Arthur Wesley Dow, Composition: A Series of Exercises in Art Structure, 9th ed. 1914 (public domain). Full text
  archive.org/details/compositionserie00dowauoft; Project Gutenberg #45410 (gutenberg.org/ebooks/45410, down during
  this session). Quoted: ch. I (line, notan, colour; "good color is dependent upon good notan"), ch. III (Opposition,
  Transition, Subordination, Repetition; "make a number of sketches from which the best may be chosen"), ch. VI
  (landscape composition, "contrast of large and small"), ch. VIII (notan; "set them up in a row and pick out the
  best"), ch. X (two values; "flat relations of tone and color are of first importance").
- Henry Rankin Poore, Pictorial Composition and the Critical Judgment of Pictures, 1903 (public domain).
  archive.org/details/pictorialcomposi00pooriala; Gutenberg #26638. Quoted: ch. III Balance of the Steelyard,
  Balance of Isolation; ch. V Entrance and Exit.
- Andrew Loomis, Figure Drawing for All It's Worth, 1943, p. 36-37 ("Horizon must cross all similar figures on a level
  plane at the same point"; "A picture can have only one horizon, and only one station point"; "hanging" figures on
  the horizon) and its illustration chapter ("Make many rough pencil compositions"). Read from a local text copy for study only.
- James Gurney, "Eye Level, Part 1" (gurneyjourney.blogspot.com/2008/10/eye-level-part-1.html): draw the eye level
  first; upshot / downshot. "Eye Level in Complex Street Scenes" (gurneyjourney.blogspot.com/2015/03/
  eye-level-in-complex-street-scenes.html) via search summary.

Secondary summaries (the books themselves not read):
- Molly Bang, Picture This: How Pictures Work (1991/2016): horizontal = stable, diagonal = tension, upper half =
  freedom, centre = strongest attention, light backgrounds feel safer (supersummary.com/picture-this; class slides).
- Bruce Block, The Visual Story: contrast and affinity across space, line, shape, tone, colour, movement, rhythm
  (oreilly.com chapter 2 preview; betterposters review).
- Edgar Payne, Composition of Outdoor Painting (1941): armatures as planning skeletons, few large masses, value pattern
  over colour (madegooddesigns.com/edgar-payne; stapletonkearns.blogspot.com/2009/05; obdg.blogspot.com/2022/02).
  The armature names in F2 are from memory.
- Tangent taxonomy (closed corner, half shape, fused edge, stolen edge; kissing): 3dartist.substack.com "The Art of
  Tangents"; illustrationdept.substack.com "On a tangent"; painterskeys.com.

From memory (not verified this session): Andrew Loomis, Creative Illustration (1947) and Successful Drawing (1951);
Ian Roberts, Mastering Composition (2007); Marcos Mateu-Mestre, Framed Ink (2010) and Framed Perspective (2016);
Hans Bacher, Dream Worlds (2007); Scott Robertson, How to Draw (2013); James Gurney, Imaginative Realism (2009) and
Color and Light (2010); Marco Bucci, Proko, Ctrl+Paint, Sycra and Drawabox tutorials on big-medium-small, value
grouping and thumbnails; film framing conventions (rule of thirds, headroom, lead room, shot sizes, joint crops).
Numeric thresholds in this report are mine unless a quote gives them; they are first guesses to calibrate on a
licensed reference corpus, not literature values.
