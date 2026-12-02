# Research 19, lane "nature": how artists draw and simplify landscape and weather subjects

Scope: trees (deciduous, pine, oak, autumn), foliage masses, grass / meadows / wildflowers, rocks, mountains and snowy
peaks, water (lakes, rivers, reflections, waterfalls, waves, surf, calm vs storm), skies and clouds (cumulus, stratus,
sunset, storm, fog, mist, rainbow, moon, stars), snow, rain. Everything below is stated as something pure code can do
and something a model-free critic can measure. Procedural-generation methods appear only as tools that serve an
artist's simplification, never as the goal.

Evidence used for the diagnosis: w16 renders (256 px) of the 24 landscape / weather / outdoor prompts, compared with
v2, w9, w13, w15 of the same prompts; numbers from a throwaway critic script (scratchpad, recipes in section 4; not
shipped). Notation: L = CIELAB L* (0-100); "squint" = area-downsample to 32x32 then Gaussian sigma 1 cell.

---

## 1. Top 10 rules that would most improve our pictures

1. **Value by plane (Carlson angle theory), decided before drawing.** In daylight: sky lightest, flat ground second,
   slanted planes (hillsides, roofs, mountain faces) third, uprights (trees, cliffs, trunks, walls) darkest. Concrete
   L* targets at day: sky 70-90, flats 55-75, slants 40-60, uprights 15-40. Night, sunset-backlit, fog and snow have
   their own tables (rule V3). Our landscapes put sky, mountains and water all in L 45-70 (15, 17, 55), so nothing reads.
2. **Three value groups, one dominant.** Squinted image -> 3-level multi-Otsu. Dominant group 45-70% of area, smallest
   5-20%, group means at least 15 L apart, p2-p98 range >= 55 L (day) or >= 45 (fog, which instead must be compressed
   on purpose). 9 of 24 nature renders have near-equal thirds (e.g. 55: .31/.38/.31) and 6 have group-mean spread < 25 L.
3. **Aerial perspective in 3-5 stepped planes.** Each plane back moves 30-40% of the remaining distance toward the sky
   colour at that height, chroma x0.65, internal contrast (L std) x0.6, detail (edge density) x0.5. Our mountain
   ranges are a single plane of identical teeth (15, 17, 20, 55); there is no far / middle / near.
4. **Nature is irregular: no equal spacing, no equal sizes, no mirror pairs.** For any repeated set (peaks, trees,
   trunks, flowers, clouds, palms): gap coefficient of variation >= 0.35, size ratio largest/smallest >= 1.6, one
   dominant element 1.3-2x the next, group in clusters (Clark-Evans R < 0.9), never rows. Flowers in 21 sit on three
   exact rows (y = 146, 162, 185 +-2 px); mountains in 17/55 are evenly spaced equal teeth; palms in 19 are twins.
5. **A tree is a mass with holes, never a lollipop.** Silhouette = 3-7 overlapping clumps (big-medium-small), 2-6 sky
   holes (each 1-6% of canopy area), broken edge, trunk partly visible through the lower clumps, canopy bottom is a
   ragged shadow shelf not a flat line. 3 values per tree: lit clump tops, mid, dark undersides and interior. Pines are
   stacked drooping tiers with a spire, darker and cooler than broadleaf. 54's trees are floating dark lollipops; 18's
   "pine forest" is bare poles; 42's oak is one flat-bottomed mushroom.
6. **Water is the sky plus reflections, slightly darker.** Reflections go straight down, mirror about the object's
   base on the water plane, are darker than light things (-5 to -15 L) and lighter than dark things (+5 to +10 L),
   and are cut by horizontal wind lines. Far water is lighter (reflects low sky), near water darker (Fresnel). A glitter
   path exists only under a visible light source. Calm = few long horizontal lines; storm = no reflections, water darker
   than the sky, whitecaps. 51's wet street has no light streaks, 17's river is one flat blue, 52's storm sea is a strip.
7. **Weather is told by required signifiers, not by an overlay.** Snow: white caps on every upward surface (roofs,
   branches, rocks, fence tops) + blue / violet cast shadows + white stars of snow. Storm: dark ground, bright surf
   against rocks, slanted rain, the beam. Rain at night: vertical light streaks on wet ground. Fog: value steps by
   distance. Rainbow: sun behind the viewer, darker sky behind the bow, brighter inside. 7 and 20 have snowless roofs;
   52 has no surf and the sand is the lightest area of a storm scene.
8. **Edge budget for landscapes.** 3-5 hard edges, all at or near the focal point; distant planes lost or soft;
   cumulus: flat hard-ish bottoms, soft lit tops; no outlines on natural forms in painterly media; in pixel art outline
   only with a darker local tone (selective outline), never a black ring around a mountain or cloud.
9. **Composition: horizon off-centre, one focal point, asymmetric framing.** Horizon at 0.25-0.40 or 0.60-0.75 of the
   height, never 0.45-0.55. One focal area holds the picture's max local contrast and the hardest edge. Framing trees
   (repoussoir) only on one side or with 2:1 size difference. Pick one of Payne's armatures (steelyard, S-curve, tunnel,
   three-spot, L, O, radiating). 16 has mirror-framing pines; 25 and 28 have horizons on the centre line.
10. **Skies have a perspective and a gradient.** Day sky darkest and most saturated at the zenith, lightest near the
   horizon (dL 10-25); at sunset light at the horizon under the sun, dark-cool opposite. Clouds shrink, flatten and
   crowd toward the horizon (height and spacing x0.5-0.7 per band down), cumulus bases share one level line, lit from
   the sun's side. Our day skies use 2-4 same-size cloud stamps at one height plus a sun pinned top-right
   (centre at (0.12 H, 0.81 W) in 7, 29, 50 and 17, 21, 47, 49 too).

---

## 2. Full rule list by subject

Each rule: source, rule as code, measure, renders that break it.

### 2.1 Value, planes and aerial perspective (all subjects)

**V1 Carlson's four planes.** Source: John F. Carlson, *Carlson's Guide to Landscape Painting* (1929, Dover 1973),
chapter "Angles and consequent values" (summary verified at theartistsroad.net/articles/thecarlsontheoryofangles; the
exact plane order is from memory of the book; the web summary confirms "the less light an object receives, the darker
it is" and the four values light / half-light / half-dark / dark).
- Rule: every element gets a plane tag in the scene graph: SKY, FLAT (ground, water, snowfield, flat roof), SLANT
  (hillside, mountain face, pitched roof), UPRIGHT (tree, cliff, trunk, wall, figure). Base L per tag for overcast /
  high sun day: SKY 75-88, FLAT 58-72, SLANT 42-58, UPRIGHT 18-38. The lit side of a slant facing the sun may rise
  one step (+12 L), the shadow side drops one step.
- Measure: if pydraw emits a label map (it knows its layers), mean L per tag must be ordered SKY > FLAT > SLANT >
  UPRIGHT with >= 8 L between neighbours. Without masks: mean L above detected horizon > mean L of the lower third
  ground > mean L of the darkest vertical structures.
- Broken by: 15 (water L 47 vs sky 60 ok, but the mountains equal the sky and water), 17 (mountains ~58 = ground),
  55 (same), 21 (sky 68 vs ground 58, trees line too light), 52 (FLAT sand is the lightest plane in a storm).

**V2 Three value groups (notan / value plan).** Sources: Edgar Payne, *Composition of Outdoor Painting* (1941),
"mass" chapter (from memory); James Gurney, *Imaginative Realism* and gurneyjourney.blogspot.com posts on "value
grouping" / "shapes welding" (from memory); Ted Kautzky, *Pencil Broadcasts* (1940), where every plate is first a
3-tone plan (from memory); Hans Bacher, *Dream Worlds* (2008), the "value thumbnails" pages (from memory).
- Rule: before anything is drawn, assign every layer to one of 3 bands (light / mid / dark) and pick the dominant:
  dominant 50-65% of area, second 25-35%, accent 5-15%. Choose a key: high key (fog, snow, beach noon: dominant light),
  middle key (day meadow: dominant mid), low key (night, storm, forest interior: dominant dark). Within a band, local
  variation stays < 1/3 of the gap to the next band ("keep the darks dark, the lights light").
- Measure: squint -> multi-Otsu(3) -> shares sorted descending must be within [.45-.70, .20-.40, .05-.20];
  group means separated >= 15 L; within-group L std <= 0.33 x nearest gap.
- Broken by: 25 (.33/.28/.39), 55 (.31/.38/.31), 45 (.39/.34/.27), 29 (.35/.36/.29, also all within L 8-19),
  52 (.31/.26/.43), 2 (.20/.41/.39), 28 (.24/.44/.33). Spread of group means < 25 L: 15 (43/52/68), 17 (47/58/71),
  21 (49/62/71), 55 (45/56/69), 51 (16/24/31), 29 (8/14/19).

**V3 Key tables per time and weather.** Sources: Gurney, *Color and Light* (2010), chapters on "Light from the sky",
"Golden hour", "Moonlight", "Fog and atmosphere" (from memory); Carlson (sky as source).
- Day clear: as V1, full range p2 <= 20, p98 >= 85.
- Sunset / sunrise backlit (sun in frame): sky near the sun is the lightest (L 80-95), all uprights become silhouettes
  L 10-30 with warm rim only on edges facing the sun, ground L 25-45; water reflects the sky glow (L 55-80 in the
  glitter path). Value range wide; dominant group dark (land) or light (sky), not mid.
- Night moonlit: sky L 8-22 (lighter near horizon and around the moon), ground 12-28, snow under moon 35-55 (blue),
  the only near-white things: moon, lit windows (L 80-95, warm), their spill on the ground (L 40-60, warm). Max 2 light
  sources. Moonlit colour: hue 220-250, chroma low (10-25); warm accents only from artificial light.
- Fog: values compress toward the fog colour by distance d: L(d) = Lfog + (L0 - Lfog) * exp(-d / D), with D chosen so
  the far plane is within 6 L of the fog. Nearest plane keeps full darks (repoussoir). Range p2-p98 35-55 only.
- Overcast / storm: sky is a mid-dark (L 25-50), the ground darker than the sky only where there are uprights; flat
  sand and water get darker than in sun (L 30-50); the brightest values are surf, spray and the lamp.
- Snow day: snowfield is the lightest plane (L 85-97), sky may be darker (L 60-80); shadows on snow are the sky colour
  (blue, L 65-80); trees and rocks L 15-35 make the contrast.
- Measure: classify the prompt (day, sunset, night, fog, storm, snow) and check the band table above on the label map
  or on horizon split.
- Broken by: 53 (night village: ground green L 38 and roofs mid, moon huge), 52 (storm: sand L 59 is lightest),
  20 (sunset snow: snow is pink L 87 but has no cast shadows; sunset sky is not lighter than snow, OK), 29 (night river,
  all values inside L 5-40, no light accents except the moon), 54 (fog: near plane is not darker; the farthest tree is
  darkest of the trees).

**V4 Aerial (atmospheric) perspective.** Sources: Leonardo's notebooks (PD); Gurney, *Color and Light*,
"Atmospheric perspective" (from memory); Carlson chapter on aerial perspective; Rex Brandt, *The Artist's Sketchbook and
its Uses* / *Watercolor Landscape* (from memory) on "plane recession".
- Rule: landscape is 3-5 planes (far range, middle hills / forest, near ground, optional foreground repoussoir). For
  plane k (0 = nearest): colour_k = lerp(colour_local, sky_at_horizon, a_k) with a = 0, .25, .5, .7, .85; chroma *=
  (1 - .35)^k; value contrast within the plane *= .6^k; edge / texture density *= .5^k; dark accents only in plane 0-1.
  Mountains in the far plane are a flat silhouette with at most 2 tones (lit face, shadow face).
- Measure: split ground region into 4 horizontal bands from horizon down: L std must rise toward the viewer
  (std_near / std_far >= 1.6); mean chroma rises toward viewer; the far band mean L is within 15 L of the sky's lowest
  band.
- Broken by: 16 (std far->near 12.2, 9.8, 8.1, 7.3: decreasing), 18 (10.9 -> 6.1 decreasing), 19 (14.8 -> 6.4),
  52 (12.9 -> 2.5), 50 (13.5 -> 4.3), 20 (25.7 -> 4.2): foreground flat and featureless, background busy. Also
  15 / 17 / 55: one mountain plane at full chroma.

**V5 Squint-first planning procedure (the Bob Ross / Kautzky order).** Sources: Bob Ross, *The Joy of Painting*
episodes (procedure, from memory); Kautzky *Ways with Watercolor* (1949).
- Rule (order of operations, also the pydraw layer order): (1) sky gradient, (2) clouds, (3) far mountains, lit face
  then shadow face, (4) "mist" at the base of each far plane (lerp toward sky over the lowest 15-25% of its height),
  (5) far tree line, (6) middle ground, (7) water: pull reflections down then cut with horizontal light lines,
  (8) near trees and bushes, each layer darker, larger and more detailed, (9) highlights last, (10) the focal accent.
  Every later layer is darker and has more texture than the one it covers.
- Measure: per layer (label map) mean L must be non-increasing from far to near for uprights in daylight.
- Broken by: 54 (far tree darker than nearer fog band), 21 (distant tree band nearly as saturated as foreground).

### 2.2 Composition specific to landscapes

**C1 Payne's armatures.** Source: Payne 1941 (steelyard confirmed by madegooddesigns.com/edgar-payne and
streamlinepublishing.com; the other names from memory): steelyard, balance scale, S or compound curve, triangle /
pyramid, cross, circle, O / tunnel, L, U, radiating lines, three-spot, group mass, diagonal.
- Rule: per prompt pick an armature from the subject: winding river / road -> S-curve; forest interior -> tunnel /
  O; lone tree or lighthouse -> steelyard (big mass at 0.6-0.7 of width, small counterweight on the other third);
  mountain lake -> L or triangle with the dominant peak off-centre; meadow -> three-spot (flower drifts in 3 unequal
  masses on a diagonal); waterfall -> vertical cut in a dark U.
- Measure: centroid of the darkest group and of the focal mask must not be within 0.08 W of the centre line;
  left/right mass balance |m_L - m_R| / (m_L + m_R) in 0.15-0.5 (asymmetric but not one-sided).
- Broken by: 16 (pines left and right equal: mirror framing), 17 (river runs as a single diagonal, not an S, from the
  bottom-left corner), 21 (flower rows symmetric across the frame), 55 (rainbow centred over mountains).

**C2 Horizon and thirds.** Source: common teaching (Payne; Andrew Loomis *Creative Illustration* 1947, PD in some
jurisdictions; from memory).
- Rule: horizon in [0.25, 0.40] (sky story: sunset, storm, rainbow, moon) or [0.60, 0.75] (land story: meadow,
  river, snow, beach). Never 0.45-0.55. Ridge tops never touch the frame top; nothing tangent to the frame edge
  (keep >= 3% gap or cross clearly).
- Measure: horizon = argmax of smoothed row-mean |dL/dy| in [0.2, 0.85] H, or the label boundary.
- Broken by: 25 (0.50), 29 (0.49), 2 (OK 0.30), 28 (0.41 borderline), 42/47/49 (0.55, centre), 51/52 (0.54).

**C3 Focal point by contrast.** Source: Gurney blog "focal point" posts; Bacher *Dream Worlds* "contrast leads the eye"
(from memory).
- Rule: the highest local contrast window (darkest dark next to lightest light) is at the subject; elsewhere local
  contrast <= 0.7 of it. Waterfall: white water against the darkest rock. Cabin at night: lit window against the
  darkest wall / trees. Lighthouse: lamp + surf against the darkest cloud.
- Measure: on the squint image, local contrast = max-min of L in a 3x3 cell window; argmax must lie in the subject
  bbox; second-best window elsewhere <= 0.7 x max.
- Broken by: 16 (waterfall on mid-grey rock, the brightest-vs-darkest pair is the framing pine against the sky),
  53 (the moon disc dominates, not the village), 52 (lamp is not lit; no surf).

**C4 Repoussoir and framing.** Source: classical landscape (Claude Lorrain; Hiroshige's "close foreground" prints in
*One Hundred Famous Views of Edo*, PD).
- Rule: an optional near frame element on one side only (or both with 2:1 size difference), darkest value in the
  picture, little interior detail, cropped by the frame. Hiroshige: a huge near object (branch, post, hawk) cut by the
  frame against a tiny far view.
- Broken by: 16 (symmetric), 18 (left trunk is the only near element: OK in principle).

### 2.3 Trees and foliage masses

**T1 Big shape first: the tree as a silhouette design.** Sources: Carlson, "Trees" chapter (trees as masses, the
"tree portrait" and "sky holes", from memory); Gurney blog "sky holes" and "how to paint trees" (from memory); Kazuo Oga
background breakdowns (*The Art of My Neighbor Totoro*, from memory: clumps each with a lit cap and dark undercut);
Slynyrd Pixelblog "Trees" (slynyrd.com/blog, from memory); Saint11 pixel articles (saint11.org/pixel_articles,
from memory).
- Rule (deciduous / oak): canopy = union of 3-7 ellipse-ish clumps with radii drawn big-medium-small (ratios about
  1 : 0.7 : 0.45), centres placed on the branch tips of a 2-3 level skeleton (space colonisation or a hand rule: trunk
  splits at 0.35-0.5 of tree height into 2-3 limbs at +-20-45 deg). Canopy width / height 0.9-1.6 for oak (wide), 0.6-0.9
  for generic broadleaf. Overall tilt or lean 2-8 deg. The outline is ragged: each clump edge is a run of small bumps
  (bump radius 0.08-0.15 of clump radius), plus 3-8 detached leaf clusters on the windward side.
- Sky holes: 2-6 holes, each 1-6% of canopy area, mostly in the upper half and near the edge, never centred; hole colour
  = sky colour slightly darkened (-3 to -8 L), never pure sky (the leaves around soften it).
- Trunk: visible for 25-45% of tree height under the canopy, widening at the root flare (base 1.3-1.6x the trunk width
  at 1/3 height), limbs disappear into the clumps and reappear in holes. Taper is the rule; never a straight pole.
- Measure: canopy mask -> convexity (area / convex hull area) must be 0.70-0.88 (lollipop circle > 0.93); count holes
  (Euler number of the canopy mask) >= 2; perimeter roughness (perimeter / convex-hull perimeter) >= 1.15; trunk
  width at base / width at 1/3 height >= 1.2; canopy bottom row profile is not a straight line (std of bottom edge y
  >= 4% of canopy height).
- Broken by: 42 (single flat-bottomed blob, convexity ~0.95 by eye, no holes, the trunk a straight peg), 54 (lollipop
  blobs whose trunks float free of the canopy), 2 / 23 / 28 / 45 distant trees (round-blob row with identical sizes).

**T2 Three values in a tree.** Sources: Carlson (trees as uprights are darker than the ground; but the top of the
canopy is a slant facing the sky so it is lighter), Oga, Bob Ross "happy little trees" (dark base, then highlight taps
on the light side only).
- Rule: per clump: lit cap (sun side, upper 30-45% of clump, L +12-18 over mid), mid body, dark undercut (lower 20-35%,
  L -15-25 under mid, cooler). The whole canopy has an interior dark core where clumps overlap. Clumps lower in the tree
  get darker overall (self-shadow) by about 6 L per tier. Highlights never cross into the dark undercut. In backlight
  the tree is a dark silhouette with a light rim 1-2 px.
- Measure: inside the canopy mask, split by y in thirds: mean L top > middle > bottom by >= 6 L each (front light);
  share of the lit cap tone 20-35%.
- Broken by: 42 (shading by large flat polygons with outlined facets), 28 (far trees flat, acceptable at distance).

**T3 Pines and conifers.** Sources: Bob Ross (fan brush pine: a centre line, tap with the corner from the top widening
downward, branches droop, sparse near the top, then highlight on one side); Hiroshige / Hokusai pine conventions
(flat-topped umbrella pines with horizontal plate clumps, from memory); Slynyrd and Brandon James Greer pine tutorials
(tiers with a lit edge, from memory).
- Rule: spire top (0.05-0.12 of height bare tip), then 5-11 tiers whose width grows downward with jitter (width_i =
  W_max * (i/n)^0.8 * U(0.85, 1.15)), each tier a drooping saw shape (tips 10-25 deg below horizontal), gaps between
  tiers showing trunk or sky in 30-60% of tiers, asymmetry: left and right half-widths differ by 5-20% per tier. Colour
  cooler and darker than broadleaf (hue 150-170, L 20-40). Far pine forest = a jagged comb with tip heights randomised
  (CV >= 0.2) and in 2-3 value planes; never a regular saw.
- Autumn: pines stay green; autumn is said by broadleaf / larch masses (hue 20-45, warm), leaf litter on the ground,
  low warm sun. "A pine forest in autumn" = dark pine masses + 20-40% warm deciduous or larch accents + litter.
- Measure: pine silhouette left / right width asymmetry; tier count; far-forest tip height CV.
- Broken by: 18 (pines drawn as bare grey poles with thin branch stubs; no foliage mass, so "pine" is unreadable; no
  warm deciduous masses, only litter dots), 16 (background pine comb fairly regular), 7 (forest = black poles).

**T4 Foliage at distance and in groups.** Sources: Carlson ("a group of trees is one mass, keep the holes between
groups, not between trees"), Payne ("group mass"), Bacher.
- Rule: beyond the middle ground, trees merge into 1-3 group masses with a scalloped top line (bump widths varied,
  CV >= 0.3) and a straight-ish soft bottom; one or two gaps across the whole line. Value and chroma per V4. Reflections
  of the tree line in water: see W2.
- Broken by: 28 and 45 (distant tree line = a row of identical round blobs on sticks: reads as a hedge of lollipops).

**T5 Procedural tools that serve these rules.** Space colonisation (Runions, Lane, Prusinkiewicz 2007, "Modeling trees
with a space colonization algorithm", algorithmicbotany.org) gives a natural branch skeleton; use it only to place 3-7
clump centres and to draw the 1-3 visible limbs, not to draw leaves. L-systems (Prusinkiewicz and Lindenmayer, *The
Algorithmic Beauty of Plants*, 1990, free PDF at algorithmicbotany.org) for pine whorls. Clump outlines: offset circle
with a 1D noise radius (2-3 octaves, amplitude 8-15%).

### 2.4 Grass, meadows, wildflowers

**G1 Ground is a plane with a value gradient and texture density gradient.** Sources: Carlson (flat plane value);
Oga (grass as patches of light and shadow from cloud shadows and tree shadows, from memory); Saint11 / Mort Mort pixel
grass (tufts of 3-5 px only at plane edges and near the viewer, from memory).
- Rule: meadow = 2-4 large irregular patches of slightly different value (cloud shadows, slope), dL 6-12; texture marks
  scale with distance: tuft height h(y) proportional to (y - horizon), density per area roughly constant in screen
  space but marks become dashes then dots then flat colour (none in the far 30%). The top edge of any grass mass against
  something behind is broken by tufts; interior marks are sparse (5-15% coverage), clustered.
- Measure: mark size vs y correlation >= 0.7; texture energy (high-pass L std) in the far third < 0.5 x near third;
  mark coverage in the middle third <= 20%.
- Broken by: 16, 17, 55, 21, 47, 49 (uniform dotted clump texture of the same size over the whole plane, coverage
  ~25-30% everywhere; reads as wallpaper), 19 (sand confetti uniform, same issue).

**G2 Wildflowers are drifts of colour, not stems in rows.** Sources: impressionist / plein-air teaching (Monet's poppy
fields; Gurney blog "painting wildflowers" from memory); Hiroshige flower fields (dot clusters); Ghibli meadow
backgrounds (*Kiki*, *Totoro*, from memory: flowers as colour flecks with only 2-5 drawn fully near the camera).
- Rule: flowers are a density field: 2-4 drifts (blobs from thresholded low-frequency noise, sizes unequal 1 : 0.6 :
  0.3), inside each drift colour flecks with density 30-60%, outside 0-5%. Fleck size grows toward the viewer; only the
  nearest 3-7 flowers get stem + head + leaf, never all equally; heads tilt +-25 deg, heights vary 0.6-1.4x. Flowers of
  one species have 1-2 hues; a mix uses at most 3 hues with one dominant (60%).
- Measure: flower head positions: Clark-Evans R < 0.9 (clustered); no row structure: 1D k-means on head y with k=2..5
  must not give within-cluster std < 3 px for > 50% of heads; head size vs y correlation >= 0.6 (21 passes this one:
  0.97).
- Broken by: 21 (14 heads, CE R = 1.10, three exact rows at y 146/162/185 +-2 px, identical shape; stems as dark sticks
  with symmetric leaves: the beginner "fence of lollipops"), 49 / 23 / 2 (scattered same-size flower dots: fine at the
  distance but not drifted).

### 2.5 Rocks and cliffs

**R1 Rocks are blocks: top plane light, side plane mid, shadow plane and cast shadow dark.** Sources: Carlson (block
theory); Kautzky *Pencil Broadcasts* (rock planes with broad flat strokes, dark crevices), Feng Zhu design school
videos on rocks (big-medium-small, angular planes, from memory); Bob Ross (knife: dark base, highlight on top edge).
- Rule: each rock = 1 convex polygon of 5-8 sides, flattened (w/h 1.3-2.5), with a top plane (L +15), front plane,
  shadow plane (L -15-25) and a cast shadow on the ground the darkest value touching the rock. Group rocks 1 big + 2-4
  small leaning against it; bury the base (grass overlaps the bottom 10-20%). Cliffs: stacked horizontal strata with
  vertical cracks; strata lines not straight (break every 10-25% of width) and dip a few degrees.
- Measure: per rock, L(top) > L(front) > L(shadow), and the darkest pixel adjacent (within 2 px) to the ground contact.
- Broken by: 16 (cliff is a grey box with a flat top and vertical sides, uniform mid value, two green ledge bands, no
  shadow plane, no crevice darks; floating on the grass with no buried base).

### 2.6 Mountains and snowy peaks

**M1 Ridge design: one dominant peak, irregular rhythm, overlapping ranges.** Sources: Payne (he painted the Sierra:
"one peak must dominate", "vary intervals", from memory); Gurney; Noah Bradley "Paint Like a Pro" landscape lessons
(from memory: big shapes first, value planes, few colours); Hokusai *Thirty-six Views of Mount Fuji* (PD: one
dominant cone, small secondary bumps, gradated bokashi at the top).
- Rule: per range: 1 dominant peak 1.3-2x the height (above the range base) of the next, at 0.25-0.4 or 0.6-0.75 of
  width; 2-5 secondary peaks; peak gaps with CV >= 0.35; slopes asymmetric (one side 25-40 deg, the other 40-60 deg);
  ridge line = midpoint displacement / fBm (Hurst H 0.6-0.8, 4-6 octaves, amplitude scaled by distance) over a designed
  low-frequency envelope. 2-3 ranges overlap, each nearer one lower on screen, darker and more textured (V4).
- Snow: snow covers the top 15-35% of a peak but follows the ridges and gullies: snowline is jagged (fBm, amplitude 4-8%
  of mountain height), with long fingers running down the gullies on the shadow side; never a white cap triangle with a
  flat or zigzag bottom. Snow on the lit face L 85-97, on the shadow face sky-blue L 60-78 (snow in shadow is the colour
  of the sky).
- Face shading: split each mountain into lit and shadow faces along the ridge spine (Carlson slant planes); light from
  one consistent side across all peaks; at least one secondary ridge (spur) per big mountain dividing a face.
- Base: the bottom 15-25% of each range fades toward the sky / haze colour (Ross mist), so ranges separate.
- Measure: skyline extraction (sky mask by colour, first non-sky run of 6 px per column), local minima of the skyline y
  = peaks; gap CV, height ratio top1/top2, slopes left vs right. Snow: fraction of snow pixels whose boundary is jagged
  (snowline length / straight-chord length >= 1.4).
- Broken by: 15, 17, 20, 55 (a single row of 5-6 identical isoceles teeth at the same height, by eye height ratio
  top1/top2 ~1.0-1.1 and near-equal spacing; snow caps are small white triangles with a zigzag base; one plane;
  w13->w16 introduced and froze this stamp, w9 had a better 2-plane range with a lit and shadow face).
  My automatic skyline extractor was confused by clouds and caps at 256 px; numbers above are by eye. A label map from
  pydraw (mountain layer id) would make this exact.

### 2.7 Water

**W1 Water value and colour.** Sources: Gurney, *Color and Light*, "Reflections" and "Water" sections, and blog posts
"reflections in water" (from memory: reflections are slightly darker than the object for light objects; dark objects
reflect lighter; reflection is a vertical mirror about the point on the water directly below the object; far water
reflects low sky, near water reflects higher, darker sky and shows depth); Kautzky (water as horizontal strokes with
white gaps); Bob Ross (vertical pulls then horizontal cuts with the knife for "water lines").
- Rule: water colour(y) = sky colour sampled at the mirrored y (sky row at 2 * horizon - y, clamped), darkened by
  dL = 5 + 12 * t (t = 0 at horizon, 1 at bottom), plus 10-25% of a local water / bottom colour in shallows. Near-shore
  band darker (shadow of the bank, 2-6% of image height).
- Calm: 3-8 long horizontal light lines (0.3-0.9 of width) in the far half, few and thin; reflections nearly crisp
  (vertical blur 1-2 px). Ripples: reflection broken by horizontal slicing with offsets +-1-4 px, slice height grows
  toward viewer. Storm: no coherent reflection; water value at or below sky value; whitecaps as broken light dashes
  (coverage 5-15%) concentrated in the near half and in lines parallel to the shore.
- Measure: water mask (label or below horizon in lake prompts) mean L vs sky mean L: lake by day: water 3-15 L darker
  than sky; vertical L gradient in water must be negative (darker toward viewer).
- Broken by: 17 (river uniform saturated blue L ~35, with no relation to the sky L 70; no darkening near the banks;
  short white dashes), 29 (night river is a band of the same blue as the sky), 51 (wet street, see W4), 52 (storm sea a
  2-3% strip, no whitecaps).

**W2 Reflections.** Rule: for each object touching or above water, draw its mirrored copy about its base line on the
water plane (not about the visible shoreline when the object is set back: the reflection is shorter / hidden by the
bank); darken light objects by 5-15 L, lighten dark objects by 5-10 L, reduce chroma 10-20%; cut by 2-6 horizontal
light lines; vertical stretch of light sources (sun, moon, lamps, windows) into streaks 3-8x their height, width =
source width near the horizon growing to 1.5-3x toward the viewer.
- Measure: correlation between the flipped object region and the water region below it (normalised cross-correlation
  of L after vertical flip) 0.4-0.85 calm (1.0 = perfect mirror, which reads as a flipped copy), < 0.3 stormy; mean
  difference sign as above.
- Broken by: 15 (reflection of the mountains present but the same value as the mountains and the sky; the gold glint
  column sits under no visible sun), 45 (good: reflected tree line and sun glow; the boat has no reflection though).
  28 is the best current water: reflected tree line and lit sky band.

**W3 Glitter path.** Rule: only when the sun or moon is in frame or just above it; centred on its x; width grows
linearly toward the viewer (1x disc width at horizon to 3-5x at the bottom); made of short horizontal dashes whose
density decreases with distance from the centre line (Gaussian, sigma = width/3); hue = the source, L 80-97.
- Broken by: 15 (glitter but the sun is not visible: either show the sun low or remove the path), 19 (sun is in frame,
  above the sea, but no glitter on the sea).

**W4 Wet ground at night (rain, city street).** Sources: Gurney blog "painting rain" and "wet pavement" (from memory:
every light source makes a long vertical streak below it on the wet surface; the street becomes a mirror; contrast
drops in the air, increases on the ground); Hiroshige, *Sudden Shower over Shin-Ohashi Bridge* (rain as fine straight
lines in two densities, PD).
- Rule: each window / lamp / sign above the wet plane emits a reflection streak straight down from its base, length
  0.1-0.35 H, width = source width, L 60-90 fading linearly, broken in 2-5 places; the ground between streaks is dark
  (L 10-25) and smooth (no texture); rain streaks: 1 px lines, angle 5-15 deg from vertical, length 3-8% H, 2 densities
  (sparse bright near, dense faint far), coverage 2-6%, value only slightly above the background (+10-20 L), more visible
  against dark areas.
- Measure: vertical autocorrelation in the ground region (streaks: high vertical, low horizontal); count of bright
  vertical runs below the building band.
- Broken by: 51 (street is a field of "v" marks and dots at a constant density, no reflection streaks from any window;
  the city wall of windows is all equal; rain is short dashes all over at one density).

**W5 Waterfalls.** Sources: Bob Ross waterfall episodes (dark gap first, then white pulled down in streaks, then
foam at the base, mist "dabbed and blended up"); Gurney; Oga.
- Rule: the fall comes out of a notch in a cliff band that spans the scene (the cliff connects to the terrain on both
  sides); behind and beside the water the rock is the darkest value in the picture (L 10-25) so the white reads; water =
  3-6 vertical streak bands, slightly wider at the bottom (spread 10-25%), lit streaks L 85-97 with mid blue-grey gaps;
  the lip is a bright curved edge; the base is a foam cloud (irregular white blobs 1.5-2.5x the fall width) plus a mist
  veil (soft, lerp toward white over 10-20% H, covering the cliff bottom); below, the pool / river carries white dashes
  downstream. Edges of the fall: soft, broken, never a clean rectangle.
- Measure: local contrast at the fall edges is the image maximum (C3); fall width bottom / top in 1.1-1.3; foam bbox
  width / fall width >= 1.5.
- Broken by: 16 (a freestanding grey box with a white rectangle fall, lip flat; rock mid-grey L ~55, so the white has
  weak contrast; pool a flat ellipse; no mist; the fall is not the darkest-lightest pair in the image).

**W6 Waves and surf.** Sources: Hokusai *The Great Wave* (PD: claw crests, foam fingers, the wave as one curling mass
with a dark interior); Gurney blog "anatomy of a wave" (from memory: wave = translucent green at the top lit from
behind, dark trough, foam lines on the back); pixel-art beach tutorials (Slynyrd, from memory: surf as 2-3 stacked
foam lines with different speeds, wet sand band darker and reflective).
- Rule (beach): bands from the horizon: deep water (dark, sky-tinted), 2-4 lines of breaking foam parallel to the
  shore, each a broken white line (gaps 20-40%) whose width grows toward the viewer; the swash: a thin, lobed white edge
  (never straight; lobe amplitude 1-3% H); wet sand band just above the swash darker (L -10-20) and reflecting the sky;
  dry sand lighter, nearly textureless at distance. Calm sunset beach: glitter path (W3) and 1-2 foam lines only.
  Storm: waves as dark masses with white crests, spray against rocks reaching 5-15% H, wave height scales with the storm.
- Broken by: 19 (straight white surf line, no wet-sand band, no glitter, sand covered with uniform confetti), 27, 44
  (not inspected in detail; same beach module), 52 (no breaking waves at the lighthouse: storm sea is a dark strip).

### 2.8 Skies and clouds

**S1 Sky gradient.** Sources: Gurney *Color and Light* "Sky gradient" (from memory: sky darkest and most saturated at
the zenith opposite the sun, lightest near the horizon and around the sun; the horizon band is warmer / greyer).
- Rule (day): L(y) rises 10-25 from top to horizon; chroma drops 30-50%; hue shifts from blue 230-240 at the zenith toward
  cyan-grey or warm grey at the horizon. Near the sun: a glow of radius 0.2-0.35 W, +10-20 L. Sunset: bands (from the
  horizon up) yellow-orange, salmon / pink, violet, deep blue; band heights grow upward (each 1.3-1.8x the one below);
  the opposite side of the sky stays cool. Night: lighter near the horizon (L +5-10) and around the moon.
- Measure: row-mean L of the sky region is monotonic (day: increasing downward), dL top-to-horizon 10-25.

**S2 Clouds as designed shapes in perspective.** Sources: Gurney blog "cloud shadows", "cumulus anatomy" (from memory);
Carlson "Clouds" chapter (clouds obey linear perspective: they are a ceiling); Oga / Ghibli (cumulus with crisp lit
tops and soft grey-blue undersides); pixel tutorials (GDQuest "How to draw clouds in pixel art",
gdquest.com/tutorial/art/pixel-art/chapter/4_how_to_draw_clouds_in_pixel_art; pixeljad, pixeljad.itch.io/drawclouds:
flat bases, 3 tones, bumps big-medium-small).
- Rule (cumulus): flat base (bottom edge within 2-3% of its width of a level line), billowy top made of 3-9 bumps with
  radii big-medium-small; lit side and top L 88-98, shadowed underside / far side L 60-78 and tinted with the sky colour;
  all cumulus in a scene share a base altitude: in screen space the bases lie on lines converging to the horizon; clouds
  near the horizon are smaller (scale x0.5-0.7 per band), flatter (height/width x0.7 per band) and closer together;
  overlap and partly hide each other. Count: 1 big + 2-4 medium + many small, never 2-4 equal stamps.
- Stratus / sunset: horizontal bands, ragged long shapes, thickness decreasing toward the horizon, lit from below at
  sunset (bottom edges brightest, warm), top edges cooler. Storm (cumulonimbus / nimbostratus): huge dark mass L 15-35
  covering 50-80% of the sky, darkest at the base, with a ragged lighter gap near the horizon (the clearing), rain
  shafts as vertical soft veils.
- Measure: per cloud blob: bottom-edge flatness (std of the lowest pixel y across its columns <= 3% of width for
  cumulus), size vs y correlation (should be negative: higher in the sky = bigger), size CV >= 0.5, count >= 4 for a
  "blue sky" scene.
- Broken by: 17, 21, 47, 49, 23 (2-4 same-shape cumulus stamps at the same height and size, upper area only; 21 and
  49 show them flat-based but with equal scale), 16 (OK). Good: 15, 19, 20, 45 sunset strata (layered, ragged, varied);
  these improved strongly from w9 to w15.

**S3 Sun and moon.** Sources: Gurney (moon disc small, sharp edge, halo soft, its light is weak; artists exaggerate the
moon to about 2-4x its true 0.5 deg size, from memory); Hiroshige night prints (small moon, often partly hidden).
- Rule: disc diameter 4-10% of the frame width for a normal lens view (a "full moon over ..." story may go to 12-15%,
  never > 20%); position chosen by the composition (not a fixed corner); a halo 2-4x the disc radius with a soft edge;
  the moon is the brightest value but its light on the ground is weak (ground stays L < 35, blue); moon partly
  overlapped by a cloud or branch adds depth. The sun inside a sunset sits on or near the horizon (centre within 0.1 H
  above the horizon) and makes the glow band and glitter (W3).
- Measure: brightest blob in the sky region; diameter / W; centre position vs (0.12 H, 0.81 W).
- Broken by: 53 (moon ~0.37 W, overlapping the ground plane and village, a grey disc with craters as the focal point),
  7, 29, 50, 17, 21, 47, 49, 55 (sun or moon pinned at about (0.12 H, 0.8 W) in every picture; 55's sun is in the same
  sky as the rainbow), 15 ("sunrise" with no sun visible and no warm source).

**S4 Rainbow.** Sources: physics (primary bow radius 42 deg around the antisolar point, red outside; secondary at 51 deg,
reversed and fainter; Alexander's dark band between; sky inside the primary brighter); Gurney blog "rainbows" (from
memory: paint it translucent over a dark storm cloud, sun behind the viewer, lit landscape in front).
- Rule: the sun is not in frame (behind the viewer); light comes from behind, so the foreground is lit warmly; the sky
  behind the bow is a dark retreating storm (L 30-50); the bow is a translucent band (alpha 0.35-0.6) of 5-7 hue bands,
  width 3-5% of its radius, brightest near the base, fading toward the top / where it crosses bright sky; inside the arc
  +5-10 L; optional faint secondary bow at 1.2x radius, reversed colours, alpha 0.15-0.25. The centre of the arc is below
  the horizon unless the sun is very low.
- Measure: sky L inside the arc minus outside >= 5; no sun blob in frame.
- Broken by: 55 (sun visible top right on a blue sky; no storm backdrop, so the bow lies on a bright sky and reads as a
  sticker; bow fully opaque).

**S5 Stars.** Rule: 3 sizes (most 1 px, 10-20% 2 px, 1-3 cross-shaped), density higher away from the moon and the
horizon glow, clustered (CE R < 1), none over the lit area around the moon. Broken by: 29 and 50 mildly (uniform
scatter).

### 2.9 Snow and rain

**N1 Snow scene signifiers.** Sources: Hiroshige snow prints (*Evening Snow at Kanbara*, *Kameyama*, PD: white caps on
every roof, branch and stone, dark trees and water for contrast, falling snow as white dots); Gurney (snow shadows are
blue); Ghibli winter backgrounds (from memory).
- Rule: every upward-facing surface gets a snow cap: roofs (cap thickness 3-8% of roof height, overhanging the eaves by
  1-2 px, edge drooping lobes), tree tiers and branches (caps on the upper edges only, 30-60% coverage), rocks, fence
  posts, window sills. Snowfield: lightest plane, with wind drifts (gentle long curves) and blue cast shadows from every
  upright (shadow L 65-80 day / 25-40 night, hue 220-250). At night, lit windows throw warm trapezoids onto the snow
  (L 50-70, hue 40-60), fading over 0.1-0.2 H. Falling snow: dots 1-3 px, 2 sizes, nearer = bigger and sparser;
  density 0.2-0.8% of pixels. Trees in snow: dark green / black masses with white caps, not bare poles.
- Measure: snow-cap test: for each roof / tree mask, fraction of its top boundary pixels that have a near-white (L > 80
  day / > 50 night, low chroma) pixel within 2 px above or on them >= 0.6.
- Broken by: 7 (cabin roof flat grey, no snow cap; the forest is bare black poles; window light does not spill onto the
  snow), 20 (log cabin roof brown and snowless in a "snowy mountain valley"; mountains carry only sunset colour, no
  snow; snowfield has no shadows except the cabin's), 50 (roof light, partial; no woods despite "in the woods"; no warm
  spill), 22 (snow plain with no drifts or shadow under the fox except a small one).

**N2 Rain.** Sources: Hiroshige (*Shono*, *Ohashi* rain lines, PD); Gurney blog "painting rain" (from memory: rain is
seen as streaks only against dark backgrounds, it lowers contrast in the distance, and the ground becomes reflective).
- Rule: rain streaks as in W4; the distance gets a grey veil (V3 fog-like with a weaker D); puddles and wet surfaces
  reflect (W2); umbrellas, splashes (small crowns 2-4 px) at the bottom only.
- Broken by: 51 (W4), 52 (rain marks drawn on top of the sand like scribbles; no veil over the far sea).

**N3 Fog and mist.** Sources: Hiroshige / sumi-e (mist as bands of blank paper cutting through the middle ground);
Gurney "fog" (exponential attenuation); Bob Ross (mist at the base of each mountain layer).
- Rule: V3 fog formula per plane; additionally, horizontal mist bands at the base of every far element (lerp to fog
  colour over the bottom 20-40% of the element); silhouettes in fog keep their shape but lose interior detail entirely
  beyond plane 1; the nearest plane may be very dark and sharp (grass blades, a fence, a branch) for scale.
- Broken by: 54 (the "farm" is missing: the fog swallowed the subject. The nearest element should be the barn or
  fence in plane 0-1; the trees float, their trunks are separate grey poles, and the far tree is darker than the near
  fog band, inverting V4). 25 is the best fog picture we have (mist band behind the deer, darker near trunks).

### 2.10 Per-medium shorthand for these subjects

**Pixel (default).** Sources: Saint11 pixel articles (saint11.org/pixel_articles), Slynyrd Pixelblog
(slynyrd.com/blog, entries on trees, clouds, water, parallax), Brandon James Greer (BJGpixel YouTube, environment
videos), Mort Mort (YouTube), all from memory for specifics.
- Palette per material: 3-5 tone ramps with hue shift (+8-18 deg toward yellow per lighter step, matches portrait X2);
  whole landscape 16-32 colours; far planes share the sky ramp.
- Trees: clump clusters with a 2-3 px lit-cap edge, interior as 2x2 to 4x4 clusters of the mid / dark tones, no single
  stray pixels inside flats (cleanup rule X11), a selective outline (darker local colour) only on the shadow side.
- Grass: tufts of 2-4 px vertical clusters at the top edge of masses; flat colour in the far half.
- Water: 1 px horizontal light lines, 2-12 px long, more and longer near the viewer; reflections as copies with every
  other row offset 1 px (or alternating rows dropped).
- Clouds: flat bottom row, 3 tones, bumps with 1 px rounded corners, no dithering inside; dither only in big sky
  gradients and at most 2 px wide per band boundary (our 15 and 20 cloud strata already do this well).
- Rain: 1 px diagonal lines of 3-6 px; snow: 1 px dots and a few 2x2 or plus-shaped flakes.
- Mountains: 2 tones per face plus a 1-tone snow, 1 px light edge along the lit ridge, no outline.

**Watercolor.** Sources: Kautzky *Ways with Watercolor* (1949), Rex Brandt *Watercolor Landscape* (1963), John Pike
(from memory).
- Order: sky wet-in-wet first in one pass (soft edges everywhere, whites of clouds reserved as paper), far mountains a
  single flat pale wash with a hard top edge, middle ground 2 washes, near trees darkest with dry-brush sparkle at the
  edges; at most 3 layers anywhere; whites only from the paper (no white paint); water = sky wash plus a few dry-brush
  horizontal skips (paper showing) for sparkle; reflections wet-in-wet (soft vertical) with one or two hard cuts.
- Code: pigment granulation + edge darkening (wash pools at the boundary 5-15% darker), hard edge where dry, soft where
  wet; per-plane wetness decided by distance (far = wet, near = dry).

**Ink / pen and pencil.** Sources: Kautzky *Pencil Broadcasts* (broad flat strokes, each stroke one plane, the paper is
the light), Arthur Guptill *Rendering in Pen and Ink* (1930, foliage and water techniques; from memory), sumi-e
(Mustard Seed Garden Manual, 1679, PD: cun texture strokes for rock and mountain, dotting for foliage).
- Trees: outline only the shadow side of clumps with a scalloped or "m" stroke; fill the shadow with hatch / scribble;
  lit clumps are paper with a broken edge. Sky: paper, or a few horizontal lines near the horizon. Water: horizontal
  lines with gaps, denser in reflections, the reflection a vertical-line hatch. Mountains: contour of the lit ridge
  omitted (I1/I4 from copy_rules), shadow faces hatched along the slope direction. Distance: thinner lines, wider
  spacing, fewer strokes (V4 in line terms).
- Sumi-e: mountain = 1-3 strokes with dry-brush texture (cun), mist = blank horizontal paper bands, pine needles as
  radiating clusters, water mostly blank.

**Oil / gouache.** Sources: Bob Ross procedure (V5), Carlson, Payne.
- Paint in the V5 order with thick opaque marks; strokes follow the plane (horizontal on flats, diagonal on slants,
  vertical on uprights: Carlson); trees by dabbing clumps dark to light; highlights last and sparing; edges soft in the
  distance, crisp in the focal area.

**Flat vector.** Sources: Hans Bacher *Dream Worlds* (shape design: big-medium-small, straights vs curves), Kazuo Oga
(clump logic), Eyvind Earle (stylised layered trees and hills, from memory).
- 3-6 flat planes, each one colour plus one shadow shape; trees as stylised clumps (Earle: stacked rounded tiers) with
  one lit and one shadow colour; repeated motif with variation (size jitter 15-40%, never identical stamps); clouds as
  flat-bottomed shapes in 2 colours; water as flat bands with 2-4 lighter cut shapes.

**Ukiyo-e conventions (usable for linocut and flat styles).** Sources: Hiroshige, *Fifty-three Stations of the
Tokaido* and *One Hundred Famous Views of Edo*; Hokusai, *Thirty-six Views of Mount Fuji* (all PD; reproductions at
commons.wikimedia.org, The Met open access).
- Bokashi: a gradated band of deep colour at the top of the sky (10-25% H) and at the far edge of water.
- Rain and snow as overall straight lines / dots on top of everything; mist as blank bands; mountains as flat stepped
  silhouettes; waves as claw crests with foam dots; the huge near object cropped by the frame.

### 2.11 Beginner mistakes list (each with a detector)

| mistake | detector |
|---|---|
| lollipop tree (round blob on a stick) | canopy convexity > 0.92, 0 holes, trunk width constant |
| evenly spaced elements (trees, peaks, flowers, clouds) | gap CV < 0.25; Clark-Evans R > 1.1 |
| elements in rows | 1D clustering of y gives tight rows (std < 3 px) for > 50% of items |
| mirror symmetry / twins | left/right flipped correlation of the frame > 0.7; pairwise shape IoU of repeated objects > 0.85 |
| outlining everything | dark-edge pixel fraction along natural-object boundaries > 60% (painterly styles) |
| sky and ground same value | abs(mean L sky - mean L ground) < 8 on a day scene |
| equal thirds of value | multi-Otsu shares all within 0.25-0.42 |
| horizon in the middle | horizon in 0.45-0.55 |
| same detail everywhere | texture energy near / far < 1.5 |
| saw-tooth mountains | peak height ratio top1/top2 < 1.15 and gap CV < 0.25 |
| white-cap triangles | snowline length / chord < 1.2 |
| floating objects (no contact shadow) | no pixel darker than the ground mean - 10 L within 3 px below the object's base |
| sun/moon stamp in the corner | celestial centre within 0.06 of (0.12 H, 0.81 W) across prompts |
| subject missing from the scene | prompt noun with no label-map instance (54 farm, 50 woods) |

---

## 3. Measurement recipes (model-free critic)

All on CIELAB L* unless stated. The critic should first ask pydraw for its label map (layer id per pixel, plane tag,
object id): almost every recipe becomes exact with it, and the heuristics below are only fallbacks.

1. **Squint and value groups.** q = gaussian(area_downsample(L, 32x32), 1). t = multi_otsu(q, 3). shares, means.
   PASS: sorted shares in [.45-.70, .20-.40, .05-.20]; means pairwise >= 15 apart.
2. **Value range.** p2, p98 of L. Day >= 55 range, night p98 from lights only (mask lights; rest <= 45), fog 35-55.
3. **Horizon.** argmax over y in [.2H, .85H] of |d/dy gaussian(rowmean(L), 2)|; or label boundary sky / ground.
4. **Plane order (Carlson).** mean L per plane tag; check ordering table for the detected key (V1, V3).
5. **Aerial perspective.** ground region from the horizon to the bottom in 4 bands: std(L) and mean chroma must
   increase toward the viewer (ratio near/far >= 1.6 for std); far band mean colour within dE 15 of the sky's lowest
   rows.
6. **Skyline / ridge.** sky mask (label, or colour within dE 10 of the per-row sky median estimated from columns
   known to be sky); per column first run of 6 non-sky px; smooth 5; local minima with prominence > 3 px = peaks;
   report gap CV, top1/top2 height ratio (heights measured from the range base row), left/right slope angles.
7. **Point patterns (flowers, trees, clouds, rocks, stars).** components of the class mask (area >= 4 px) -> centroids;
   Clark-Evans R = mean NN distance / (0.5 / sqrt(n / area)); row test: k-means on y for k = 2..5, fraction of items in
   clusters with y std < 3 px; size vs y Pearson r.
8. **Tree silhouette.** canopy mask -> convexity = area / hull area; holes = 1 - Euler number; roughness = perimeter /
   hull perimeter; bottom-edge std; trunk width profile at base, 1/3, 2/3 of visible trunk; L by thirds inside canopy.
9. **Water.** water mask; mean L vs sky mean L; vertical L slope inside water (negative); reflection NCC between
   flipped source window and the water window under it; glitter: bright-dash density profile across x centred on the
   source.
10. **Cloud shapes.** bright-blob components in the sky region; bottom flatness = std over columns of the lowest pixel
   y / width; size vs y correlation; size CV; count.
11. **Edges.** gradient magnitude on the squint image at 128 px; count connected strong-edge segments (|grad| > 25 L /
   px) and where they lie: >= 60% of strong-edge length within 0.2 W of the focal centre; far-plane strong edges = 0.
12. **Focal contrast.** squint local range in 3x3 windows; argmax inside the subject bbox; runner-up elsewhere <= 0.7.
13. **Snow caps, contact shadows, celestial placement.** as in the table of 2.11.
14. **Symmetry.** NCC between the image and its horizontal flip, on the squint image: > 0.8 flags mirror framing
   (note: a centred horizon scene scores high by construction; use only the region below / around uprights).
15. **Repetition.** for repeated object ids (e.g. trees of one species), mean pairwise IoU after aligning bboxes:
   > 0.85 means stamps.

Calibration note: these thresholds are from the literature and my reading of the renders, not yet fitted on a corpus
of licensed landscape references. Before using them as gates, measure them once on 20-40 PD / CC0 landscapes (e.g. Met
open access Hiroshige and Hokusai prints, Wikimedia Commons PD landscape paintings by Inness, Carlson, Payne where
PD, CC0 pixel landscapes on OpenGameArt) and reset the ranges to the 10th-90th percentile of those references, as the
copy rules C8 / tier 2 propose.

---

## 4. Per-render diagnosis (w16, 256 px)

Columns: value-group shares (dark/mid/light) and group means; horizon; ground std far -> near (4 bands); main
violations (rule ids); fix in pydraw terms. Earlier-wave notes where something changed.

| # | prompt | numbers | what breaks | fix (pydraw terms) |
|---|---|---|---|---|
| 15 | mountain lake at sunrise | shares .24/.50/.26, means 43/52/68 (spread 24), p2-p98 31-84, horizon .56 | V2 compressed mids; M1 six equal teeth, one plane, white-triangle caps absent in warm light; W3 glitter column but no sun; S3 "sunrise" without a sun; V4 mountains same value as sky; reflection same value as mountains (W2) | backlit sunrise key (V3): sun low behind a gap in the range, ranges as silhouettes 2-3 planes L 25-45 stepping toward sky; reflection darker than sky; glitter under the sun; keep the w15/16 strata clouds (good) |
| 16 | waterfall in a green forest | shares .38/.39/.22, ground std 12->7 (falls toward viewer) | W5 freestanding box cliff, rectangle fall, no foam / mist; R1 no shadow plane, floating; C3 focal contrast is the framing pine not the fall; C4 mirror framing; G1 uniform clump texture; V4 inverted | cliff band across the width with a notch; darkest rock beside the fall; streak bands + foam cloud + mist veil; frame with one pine; near ground darker and textured, far ground flat |
| 17 | rolling green hills with a winding river | shares .21/.50/.29, means 47/58/71, horizon .57 | no rolling hills (flat plane + mountains); M1 equal teeth; W1 river one saturated blue unrelated to sky; S-curve missing (river is a diagonal from a corner, C1); G1 wallpaper clumps; S2 two cloud stamps | 3-4 overlapping hill silhouettes (low-freq sine + fBm), each nearer one darker and bigger (V4); river as an S that narrows and lightens to the horizon (reflects sky), disappears behind a hill; drop the mountains or push them to a pale far plane |
| 18 | pine forest in autumn | shares .17/.38/.46, horizon .71, ground std 10.9->6.1 | T3 pines are bare poles with stub branches; no foliage masses, no warm deciduous accents; canopy a flat band; V4 inverted; trunks similar widths | dark conifer masses (tiers, T3) in 3 planes, 20-40% warm larch / maple masses, light shafts kept, litter clustered near the viewer |
| 19 | quiet beach with palm trees at sunset | shares .17/.26/.57, ground std 14.8->6.4 | W3 sun in frame, no glitter; W6 straight surf, no wet sand; twin palms (2.11 twins); G1 sand confetti uniform; V3 backlit key not used (palms should be silhouettes) | palms as dark silhouettes with distinct heights / leans (1 : 0.7), glitter path, lobed swash + darker wet sand band reflecting the sky, sand flat in the distance |
| 20 | snowy mountain valley with a wooden cabin | shares .50/.25/.25, ground std 25.7->4.2 | N1 roof without snow, mountains without snow; no valley (cabin on a flat plain, no trees); snow without drifts or blue shadows; cabin overscaled | valley = two slopes converging (V or U), snowy peaks (M1 snow rule), snow caps on roof, pines with snow caps, cabin at 1/4-1/3 of width; keep the sunset strata sky |
| 21 | field of wildflowers under a blue sky | shares .27/.41/.32, means 49/62/71, horizon .35, flowers CE R 1.10, rows at y 146/162/185 | G2 flowers in rows, identical stems; V2 compressed mids; S2 one cloud stamp; distant tree band too saturated (V4) | flower drifts from thresholded noise, 3 unequal drifts in a diagonal (three-spot), only 3-7 near flowers drawn in full, the rest flecks; cloud set 1 big + small ones toward the horizon |
| 22 | red fox sitting in the snow | shares .13/.16/.72 (high key: good) | N1 no drifts, minimal cast shadow; far trees / horizon absent; falling-snow absent | blue cast shadow under fox, wind drift curves, a far pale tree line plane (V4) |
| 23 | horse grazing in a meadow | shares .23/.38/.39, horizon .54 | C2 horizon central; S2 stamps; G1 wallpaper | horizon to .65, meadow patches by cloud shadow |
| 25 | deer in a misty forest | shares .33/.28/.39, horizon .50 | V2 no dominant (fog should be high key dominant light); C2 centre horizon; otherwise the best fog picture (mist band, dark near trunks) | push the far planes into fog (N3 formula) so the light group dominates (60%); keep near trunks dark |
| 28 | family of ducks on a pond | shares .24/.44/.33, horizon .41 | T4 far tree line = row of identical round trees; S2 stamps | merge far trees into 1-3 scalloped group masses; good reflections (keep) |
| 29 | brown bear catching a fish in a river | shares .35/.36/.29, means 8/14/19 (p98 40) | V2/V3 night with no light group at all; river same blue as sky; bear a dark mass on dark (no rim from moonlight) | night table: lighter sky near horizon, river reflecting the moon (W3), a cool rim on the bear, or render at day |
| 42 | girl reading under a big oak | shares .30/.57/.13, horizon .55 | T1 oak = one flat-bottomed blob, no sky holes, peg trunk without root flare; C2 central horizon | clump skeleton with 5-7 clumps, holes, wide oak proportions (w/h 1.3-1.6), trunk taper and flare, dappled shadow pool around the girl |
| 45 | fisherman in a small boat on a calm lake | shares .39/.34/.27, horizon .23 | W1 water covered with uniform confetti dashes (calm = few long lines); boat has no reflection; sun hidden behind the tree band; T4 tree row | few long horizontal lines, boat reflection (W2), sun low with glitter; keep the warm reflected tree line |
| 47 | couple picnic by a river | shares .20/.43/.37, horizon .55 | river constant blue, starts at the blanket; S2 stamps; C2 | river reflecting sky, S-curve into the distance; horizon to .62 |
| 49 | boy flying a kite on a hill | shares .06/.43/.51 (light key OK), horizon .55 | no hill (flat ground); S2 stamps; C2 | boy on a convex hill crest (silhouette against sky = focal contrast), horizon low (.3) for a sky story |
| 2 | horse galloping across a field | shares .20/.41/.39, horizon .30 | sunset key but the horse is lit like day (no backlight rim); field uniform | backlit: horse darker with warm rim, long shadow toward viewer |
| 7 | cozy cabin in a snowy forest at night | shares .48/.46/.06, means 9/35/65 | N1 roof without snow; forest = bare black poles; no warm spill on snow; cabin too large (55% of width) | snow-capped dark pines in 2 planes, roof cap, warm trapezoids on the snow, cabin at 30-40% width |
| 50 | cottage in the woods on a snowy night | shares .45/.22/.33, horizon .79, ground std 13.5->4.3 | no woods; snowfield flat; no warm spill; S3 moon stamp top right | pines behind and beside, drifts and shadows, window spill |
| 51 | city street in the rain at night | shares .71/.18/.11, means 16/24/31 | W4 no reflection streaks; ground texture of "v" marks; V2 everything mid-dark, lights small; buildings uniform wall | wet-street mirror: streak under each lit window / lamp, smooth dark ground, rain lines denser far; fewer, varied buildings with 1-2 lamps as focal |
| 52 | lighthouse in a storm | shares .31/.26/.43, sand L 59 brightest plane, ground std 12.9->2.5 | V3 storm key inverted; W6 no surf; no rocks; lamp unlit; rain scribbles on sand | lighthouse on dark rocks, breaking waves with spray as the light group, lit lamp + beam wedge, ground darker than sky |
| 53 | full moon over a quiet village | shares .67/.20/.13 | S3 moon 0.37 W, overlapping the land; ground green too light for moonlight; houses identical | moon 10-15% W above the roofs, blue night table, warm windows as accents, one house nearer and darker |
| 54 | foggy morning on a farm | shares .09/.24/.67 (high key: good) | farm missing; lollipop trees with floating trunks; far tree darker than near (V4 inverted) | barn and fence in plane 0-1, trees with clumps fading by distance (N3 formula), sun as a pale disc in the fog |
| 55 | rainbow over a green valley after rain | shares .31/.38/.31, means 45/56/69 | S4 sun in frame, no storm backdrop, opaque bow; no valley; M1 teeth; V2 equal thirds | dark retreating storm behind the bow, sun out of frame and lighting the foreground, translucent bow, valley slopes converging |

Wave history (same prompts, v2 -> w9 -> w13 -> w15 -> w16): v2 was mostly empty sky + flat ground; w9 had warm
sunset everywhere with some good 2-plane mountains (17, 55); w13 introduced the identical-teeth mountain range, the
corner sun stamp and uniform clump texture; w15 improved skies a lot (layered strata in 15, 19, 20, 45) and added mist in
25. w16 differs from w15 mainly in animals and figures, not in landscapes. The landscape-module debt is therefore:
mountains, trees (all kinds), water and the weather signifiers; skies are the strongest part.

---

## 5. Sources

Verified pages (fetched or confirmed by search this session):
- Carlson's theory of angles summary: https://theartistsroad.net/articles/thecarlsontheoryofangles
- Carlson, *Carlson's Guide to Landscape Painting*, Dover 1973 (book listing): https://mitpressbookstore.mit.edu/book/9780486229270 ; preview https://www.perlego.com/book/112510/carlsons-guide-to-landscape-painting-pdf
- Edgar Payne, *Composition of Outdoor Painting* (1941), steelyard and spines: https://madegooddesigns.com/edgar-payne/ ; https://obdg.blogspot.com/2022/02/composition-of-outdoor-painting-by.html ; https://www.florenceacademyofart.edu/editorials/books-w-nathan-sowa-composition-of-outdoor-painting-by-edgar-payne/ ; https://streamlinepublishing.com/?p=8908
- Saint11 (Pedro Medeiros) pixel articles: https://saint11.org/pixel_articles ; https://medium.com/@saintjust/how-to-start-making-pixel-art-2d1e31a5ceab
- GDQuest, clouds in pixel art: https://gdquest.com/tutorial/art/pixel-art/chapter/4_how_to_draw_clouds_in_pixel_art/
- Pixeljad, how to draw clouds: https://pixeljad.itch.io/drawclouds/devlog/548281/how-to-draw-clouds-pixel-art-tutorial

From memory (not verified this session; specific numbers are mine unless stated):
- James Gurney, *Color and Light* (2010), *Imaginative Realism* (2009), gurneyjourney.blogspot.com (posts on sky
  holes, reflections, atmospheric perspective, rain, rainbows, cumulus, wave anatomy).
- Ted Kautzky, *Pencil Broadcasts* (1940), *Ways with Watercolor* (1949).
- Rex Brandt, *Watercolor Landscape* (1963). Arthur Guptill, *Rendering in Pen and Ink* (1930).
- Bob Ross, *The Joy of Painting* (procedure: sky, background mountains with knife, mist at base, layered trees, water
  pulls and cuts).
- Hans Bacher, *Dream Worlds: Production Design for Animation* (2008). Kazuo Oga background art books (*The Art of My
  Neighbor Totoro*). Eyvind Earle.
- Noah Bradley landscape lessons; Feng Zhu Design School videos (rocks, environments); Sinix Design videos (values,
  shapes).
- Slynyrd Pixelblog (https://www.slynyrd.com/blog), Brandon James Greer (BJGpixel), Mort Mort: pixel environment
  tutorials.
- Hiroshige, *Fifty-three Stations of the Tokaido*, *One Hundred Famous Views of Edo*; Hokusai, *Thirty-six Views of
  Mount Fuji* (all public domain; Met open access and Wikimedia Commons).
- *Mustard Seed Garden Manual of Painting* (1679, PD).
- Runions, Lane, Prusinkiewicz, "Modeling Trees with a Space Colonization Algorithm" (2007); Prusinkiewicz and
  Lindenmayer, *The Algorithmic Beauty of Plants* (1990), both at http://algorithmicbotany.org/papers/ .
- Rainbow geometry (42 deg primary, 51 deg secondary, Alexander's dark band): standard atmospheric optics.

No images were downloaded; all measurements are on our own renders.
