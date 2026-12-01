<!-- wave 17 unit research round 2 (web, 2026-12-01) -->
# Unit study: the artist's portrait PROCESS (order of decisions + checks) and what it means for pydraw

Question: our head looks bad (out/wave17_head/r4_face_woman.png, r4_ages.png). Is the METHOD wrong?
Short answer from the sources: yes, partly. Every source below works whole-to-part and judges the whole
at each step (silhouette, then big value shapes, then features), and most stylised pipelines (anime,
toon, pixel) decide the FACE SHADOW SHAPE and the HAIR SHAPE as designed 2D shapes, not as the result of
lighting a sculpt. Production toon pipelines that do use 3D (Guilty Gear Xrd, Genshin-style shaders)
explicitly override the sculpt's lighting with authored normals / authored shadow maps because, in
Motomura's words as quoted by the search summary, "the slightest difference in the surface normal may
end up as a huge blotch".

## 0. What I read (honesty table)

All pages went through WebFetch, which returns a model summary of the page, not raw text. "Full" below
means the fetch covered the whole page and I asked for the complete step list; I did not see images.

| Source | Status |
|---|---|
| finearttutorials.com Loomis method guide (/guide/loomis-method/) | full (18 steps + checks) |
| finearttutorials.com Reilly abstraction (?p=12268) | full (26 numbered steps) |
| Proko "Elements of Light and Shadow" notes | full (value numbers 0-10, shading order) |
| Proko / Marco Bucci "Painting the Head from Imagination" notes | full |
| Proko "Portraits Quickly with Mass Drawing" (Bauman) notes | summary only (page is short) |
| Proko Portrait Drawing Fundamentals course page | lesson titles only (15 of the 35 listed) |
| Proko "Designing Value Groups" demos, squint lessons | search snippets only (premium) |
| AnimeOutline female 3/4 anime face | full (8 steps) |
| Tuts+ pixel-art portrait (Photoshop) | full (10 steps + checks) |
| Lifedrawing Academy neck and shoulders | full |
| binus.ac.id character turnarounds article | full |
| Wikipedia "Model sheet" | snippet only |
| ASW Academy "Guilty Gear Toon Line Control Techniques" (docswell) | full (slides as text) |
| videohighlight summary of the GDC 2015 Xrd talk (Motomura) | full (third-party timestamped summary) |
| Motomura GuiltyGearXrd PDF (ggxrd.com) | COULD NOT ACCESS (connection refused) |
| Stylized facial shadow workflow (sydianandrewchen.github.io) | full, but several sections empty |
| Genshin SDF face shadow (HoyoToon wiki, ASP docs, others) | search snippets only |
| Slynyrd Pixelblog catalogue | first 100k chars: no portrait entry found; no Slynyrd portrait source used |
| Lospec portrait tutorial | not found |
| Sycra, Stan Prokopenko, Marco Bucci, Jeff Watts VIDEO demos | not accessed (video); only Proko text notes used |
| Disney/Pixar model sheets with written rules | not found as text (copyrighted images); general sources only |

## 1. The step order, per tradition (as found)

### 1a. Loomis (finearttutorials guide, 3/4 view)
1 circle (cranium) -> 2 cross lines on the ball (brow line = "rubber band" round the middle) ->
3 side-plane ellipse, square off forehead -> 4 centre line dropped from the middle of the ball ->
5 thirds (hairline-brow, brow-nose, nose-chin) -> 6 nose line halfway brow-chin, hairline halfway brow-top,
chin = same measure below nose -> 7 far cheek/jaw as a convex cylinder down to chin -> 8 chin width ->
9 near jaw -> 10 ear as a C in the lower quadrant of the side ellipse -> 11 face-plane rhythm line
(brow corner to chin corner) -> 12 eye sockets as a trapezoid overhang -> 13 nose as planes (glabella
trapezoid, underside trapezoid, then refine) -> 14 eyeballs, one eye width apart -> 15 lids wrap the
spheres -> 16 mouth wraps the muzzle -> 17 round sockets/brow -> 18 HAIR AS ONE MASS following the head's
planes, erase guides, then shade.
Checks named on the page: thirds roughly equal; hairline and nose each halfway; chin distance equals
nose distance; foreshorten the far side; one eye width between eyes.

### 1b. Reilly abstraction (finearttutorials, 26 steps)
Circle in quarters + extended centre line -> inscribed square (sides = head width, top = hairline,
bottom = nose base) -> chin = centre-to-nose distance dropped below the nose -> eye line at the upper
third of hairline-nose -> jaw from eye-line ends curving to chin -> mouth line at thirds of nose-chin ->
brow line in fifths (eye widths at 2nd/4th, nose = middle fifth) -> muzzle oval -> nasolabial oval ->
chin oval -> cheekbone and zygomatic rhythm curves -> temple planes -> cranial curvature -> eye arcs ->
eyeballs -> occipital ridge -> forehead circle -> nose underside, nostrils, ridge, sides -> mouth as
stretched M's -> ears -> top of head -> (unnumbered) erase guides, choose light, shade.
Key point for us: Reilly is a set of RHYTHM CURVES on a flat 2D template, no 3D sculpt at all. The
sharpenedartist snippet adds that the rhythms only need the top of head and bottom of chin placed first.

### 1c. Painterly (Bucci via Proko notes; Proko light/shadow notes; Bauman mass drawing)
Bucci: "I chose a light direction first and then found my planes and assigned them their values."
Order: light direction -> box/planes of big forms (skull, cheek, jaw) -> features as simple planes ->
light or shadow per plane ("it's either one value or the other, light or shadow, no guesswork") ->
cast shadows ("a projection of the silhouette shape") -> HAIR: "Start with a dark local value, simplify
into planes, then apply light and shadow values slightly darker than the skin" -> halftones (2-3 values,
must not "jump families"), bounce light (shadow family, must not be confused with halftones),
highlights -> soften selected edges. He reports "constantly jumping all over the head", i.e. whole first.
Proko shading order (value scale 0 black - 10 white): separate light and shadow shapes with no blending ->
fill shadow at ~3 -> halftones (light 8-9, medium 6-7, dark 4-5; biggest area gets the lightest) ->
reflected light 4 -> core shadow 1-2 -> occlusion 0 (darkest, tight contacts) -> cast shadows 2-3.
Bauman mass drawing: start with rough SHADOW SHAPES rather than lines, place them by measuring and
triangulating, "focusing on where values meet".

### 1d. Anime 3/4 (AnimeOutline)
Circle as sphere with wrapped centre line -> straight face centre line below, "slightly angled inwards" ->
jaw sides from sphere to chin point -> features: eyes "below the horizontal halfway point of the head",
nose halfway top-of-eyes to chin, lower lip halfway nose-chin, ear between top of eyes and bottom of
nose, far-side features compressed -> HAIR in three groups (front, sides, top/back), traced "a short
distance outside the head's shape", ends split into clumps -> clean lines -> flat colour fill ->
shade a short designed list (hair shadow on forehead, lid shadows, under-nose, neck fully shaded).
Note what is NOT shaded: no cheek/jaw modelling. The face is mostly one flat light family.

### 1e. Pixel portrait (Tuts+, 50-75 px face)
Align eyes horizontal, nose vertical -> mirror one half (symmetry) -> shrink to 50-75 px -> limited
palette built from one skin tone by saturation/brightness/hue steps (>=10%, hue ~10 deg) -> trace with
nearest palette colour, eyebrows later -> eyes and lips -> hair drawn ASYMMETRICALLY (not mirrored) ->
looser outlines for neck/shirt -> remove concentric gradient rings ("poorly rendered gradients") by
dropping a shade -> levels pass, export at integer scale. Checks: re-mirror at milestones, toggle a
black/white backing, keep a zoomed-out second window open. Pixnote (snippet): a character should still
read when filled solid black. Medium pixel series (snippet): silhouette and face lines first.

### 1f. Neck and shoulders (Lifedrawing Academy)
Shoulder width -> midpoint = pit of neck -> neck base as a tilted oval seen from above -> 7th vertebra
(in 3/4 "two vertebrae higher than the pit of the neck") -> clavicles as a "Cupid's bow" -> trapezius
line from back of skull to shoulder into deltoid -> neck cylinder, then ear, then chin. Checks: pit-to-chin
roughly equals chin-to-nose-base and trapezius-to-ear in their example; trapezius-to-ear stays constant;
pit-to-chin grows when the head lifts. SCM (Empty Easel snippet): sternum/clavicle to mastoid behind ear.

### 1g. Model sheets and turnarounds (binus.ac.id; Wikipedia snippet)
Front view first (sets height/width) -> horizontal guide lines across the sheet at top of head, eye
centre, chin, shoulders -> other views (3/4, side, 3/4 back, back) must land on the SAME lines -> solve
design questions per view (eye in profile, hair from behind) -> approve. Disney construction views
(Fantasia era, per snippet) reduce the character to spheres and cylinders. Model sheets also fix head
shape, hair length/style, eye and mouth size/position. Drawings that break these are "off-model".

## 2. Common skeleton across all of them

1. Placement / gesture: where the head sits, tilt, turn, the light direction (Bucci) decided first.
2. One big shape: a ball (all), plus a jaw/chin shape. Silhouette judged before anything inside.
3. Construction lines: centre line + brow/eye line, then thirds. Everything else hangs on these.
4. Features placed on the lines as simple shapes (ovals, trapezoids, M-curves), not finished.
5. Hair as ONE mass, larger than the skull, then split into 3-ish groups/clumps.
6. Values: two families first (light vs shadow, no blending), shadow filled flat; then 2-3 halftones,
   reflected light, core, occlusion darkest at contacts. Hair = darkest big mass, own light/shadow.
7. Edges: mostly hard in toon/pixel; selected soft edges in painterly.
8. Details last (lids, nostrils, lashes, highlights, hair strands).
Checks used during the process: mirror/flip (Tuts+, Toon Boom docs snippet: the eye "gets used to flaws"),
squint (Proko lesson titles: shapes, values, edges), zoomed-out view, solid-black silhouette read,
guide lines shared across views, proportion equalities (thirds, eye-width spacing, nose/chin halves).

## 3. What the toon/3D productions do (hybrid evidence)

- Guilty Gear Xrd (talk summary + ASW slides): 3D models with custom cel shaders; normals on faces
  edited by hand ("Handcrafted normals on character faces are essential for a clean anime look");
  shadow areas painted per vertex rather than self-shadowing ("judged uncontrollable"); separate base
  and tint (shadow) colour textures; outlines by inverted hull with width from vertex colour alpha
  (default 0.5, 0 removes a line, used on eyelids/lashes; thin for hair, thick for big volumes); line
  width scaled by camera distance and tan(FOV/2); a second normal set only for the hull; per-character
  lights separate from the stage; limited animation (every frame a keyframe), plus deliberate per-key
  mesh deformation to avoid a "rigid 3D look". Per-camera model cheats: not confirmed by what I read.
- Genshin-style face shadow (snippets + one workflow page): plain N.L on a face sculpt "can be ugly";
  instead hand-drawn (or generated) shadow shapes at key light angles are converted to SDFs, blended,
  and stored as one gradient texture; the shader thresholds it with the face-forward vs light angle
  (FdotL). Hair "angel ring" highlight in Unity Toon Shader stays fixed relative to the camera.
Lesson: the 3D proxy supplies pose, occlusion and landmark positions; the LOOK of the face shadow,
lines and hair highlight is authored 2D design data indexed by angle. That is exactly a rules-only
system's strength: we can author the shadow shapes as code curves per light angle.

## 4. Reading our current output against this (my observations of the two PNGs)

- Silhouette: hair reads as a helmet with vertical slabs and a chopped, noisy bottom edge; no shoulders
  in the "woman / shoulder" row; head plus neck reads as a column. Fails the solid-black read.
- Construction: front face is long and narrow; jaw/chin protrudes under the profile (concave "beak"
  under the jaw); baby row is an adult face scaled down (no rounder cranium-dominant shape).
- Value structure: no two-family split. Nose side shadow is a dark vertical bar (darkest value in the
  face, which the sources put at contacts/occlusion, not on a nose plane); jaw and neck carry mottled
  midtones; hair and skin are too close in value at the temples. In pixel 32/64 the nose bar and lip
  survive and the eyes vanish, i.e. detail is winning over big shapes.
- Hair: rendered as lit geometry (cylinder stripes), not one dark mass with one highlight band.
- Line art: hatching follows the sculpt noise instead of a designed shadow shape.
Diagnosis (my estimate): the numbers are not the main problem; the order is. We light a detailed sculpt
and accept whatever shadow shapes fall out, where artists design 2 value shapes first and only then add
detail inside them.

## 5. When 2D beats 3D for us

2D construction wins when (a) the style is toon/anime/pixel, where the reference pipelines author shadow
shapes and hair shapes anyway; (b) the output is small (pixel 32-128), where 3 to 5 designed shapes carry
the read and sculpt noise becomes mottling; (c) we need guaranteed checks (symmetry, thirds, eye spacing)
that are trivial on 2D curves and hard to enforce after SDF smooth-unions; (d) hair, which every source
treats as a designed silhouette mass with clumps. 3D wins for: arbitrary yaw/pitch consistency, occlusion
order (far eye, far cheek, ear behind hair), the jaw/neck/shoulder junction in profile, and cast shadow
direction. So: hybrid, the way Xrd/Genshin do it.

## 6. Proposed pydraw portrait pipeline (head + neck + shoulders + hair)

Each step ends with an automatic check; failing a check re-runs that step only. Thresholds marked
"my estimate" are untested starting points.

| # | Step (artist order) | What is decided | Medium | Check after the step |
|---|---|---|---|---|
| 1 | Gesture / pose | head yaw, pitch, roll; neck tilt; shoulder line angle; light direction (one key) | 3D (few numbers on a proxy) | neck axis meets shoulder midpoint; pit-of-neck under chin within a band per pitch |
| 2 | Big shapes + silhouette | proxy = cranium ball + jaw wedge + neck cylinder + shoulder/trapezius slab + hair ENVELOPE (one smooth mass bigger than the skull) | 3D SDF, coarse (5-6 primitives, no features) | solid-black silhouette: hair mass + shoulders visible; head:shoulder width ratio in range; no thin protrusions (my estimate: reject parts < 3 px at output size) |
| 3 | Construction lines | centre line, brow line, eye line, nose line, mouth line, chin, hairline; ear box | project 3D landmarks to 2D, then keep as 2D curves | thirds equal within tolerance (my estimate +-8%); eye-width spacing; profile/3/4 share the same horizontal guides as front (model-sheet check) |
| 4 | Features placed | eyes, brows, nose, mouth, ears as 2D shape templates per style, foreshortened by yaw (far side compressed) | 2D curves anchored on step-3 lines; 3D only for visibility/occlusion | mirror test at yaw 0 (flip and diff); features inside face silhouette; far eye not larger than near eye |
| 5 | Hair masses | split envelope into 3 groups (front/fringe, sides, back) then clumps; parting from the 3D proxy; outline drawn a margin outside skull | 2D filled shapes (curves), placed from 3D proxy anchors | hair stays one connected dark mass under blur; asymmetry allowed (Tuts+: hair not mirrored) |
| 6 | Values: two families | light family vs shadow family on skin; hair local value darkest big mass; shadow shape designed per light angle (Genshin idea: authored curves per key angle, interpolated) | both: 3D proxy gives terminator position; 2D authored shadow shape overrides it on the face | squint test = heavy blur + quantise to 3-4 levels: must give the same groups as the plan; darkest darks only at contacts (nostril, lip line, eye/lid, hair under-layer, under chin); nose side never darkest |
| 7 | Secondary values | 2-3 halftones in light family, reflected light in shadow family, hair highlight band (one band following the skull curve) | 2D | halftone never crosses into shadow value range (Bucci "jump families"); max value count per region (my estimate 4 skin + 3 hair) |
| 8 | Edges | hard edges on hair silhouette and cast shadows; soft on cheek turn (painterly only); line weight thick outer, thin inner, zero at lids/creases (Xrd vertex-alpha idea) | 2D | line art from designed shapes, not from sculpt normals |
| 9 | Details | lids, lashes, nostrils, lip line, catchlights, a few hair strands | 2D | downsample to target (32/64/128) and re-run step 2 and 6 checks; detail must not change the squint result |

Per style: realistic/painterly uses steps 1-9 with soft edges and 3D-driven terminator; anime/cel uses the
authored shadow shape (step 6) and mostly flat light family (AnimeOutline shades only hair shadow, lids,
under nose, neck); pixel renders steps 2, 5, 6 at target size first (clusters, not downscaled sculpt),
then places features as palette clusters, then mirror check (Tuts+). Line art draws step-3/4/5 curves.

## 7. Ranking: which change most improves the current output (my estimate, not measured)

1. Hair as one designed 2D mass (envelope + 3 groups + one highlight band, darkest big value), drawn on
   top of the proxy. Hair is the largest area in r4_face_woman and currently the worst-reading part
   (helmet, stripes, noisy bottom). Every source treats hair as one mass first.
2. Two-family value design before any detail: threshold the face into light/shadow with an authored
   shadow shape, kill the dark nose bar, put darkest darks only at contacts. Fixes the "dirty" look in all
   six render styles at once, and pixel 32/64 most of all.
3. Add shoulders/trapezius/clavicles and a proper neck junction (pit of neck, SCM direction) to the
   silhouette step; profile jaw-to-neck "beak" goes away when the neck is placed from the shoulders up.
4. Construction lines as 2D checks (thirds, eye spacing, mirror diff, shared horizontal guides across
   yaw) to catch the long narrow face and the shrunken-adult baby.
5. Features as 2D templates on those lines instead of sculpted SDF parts (largest effort; do after 1-4).
6. Line art from designed curves with weight rules (outer thick, inner thin, zero at creases).

## 8. Open questions

- Whether authored shadow shapes need per-identity variants (baby vs old man) or one set scaled by
  landmarks (my estimate: one set + landmark warp is enough for toon/pixel; realistic needs the 3D proxy).
- Motomura PDF unread; the per-camera model cheat claim for Xrd stays unconfirmed.
- No Slynyrd or Lospec portrait source found; pixel guidance here is from Tuts+ plus snippets.

Sources: finearttutorials.com/guide/loomis-method/ ; finearttutorials.com/?p=12268 ;
proko.com/course-lesson/elements-of-light-and-shadow/notes ;
proko.com/lesson/painting-the-head-from-imagination-lighting-without-reference-with-marco-bucci/notes ;
proko.com/course-lesson/how-to-draw-portraits-quickly-with-mass-drawing/notes ;
proko.com/course/portrait-drawing-fundamentals ; animeoutline.com/how-to-draw-anime-female-face-3-4-view/ ;
design.tutsplus.com/tutorials/how-to-create-a-pixel-art-portrait-in-adobe-photoshop--cms-26436 ;
lifedrawing.academy/drawing-lessons/how-to-draw-neck-and-shoulders ;
binus.ac.id/bandung/dkv/2025/11/04/character-turnarounds-understanding-form-in-2d-space/ ;
docswell.com/s/ASW_Academy/5LVY67-GG-Toonline-Eng ; videohighlight.com/v/yhGjCzxJV3E ;
gdcvault.com/play/1022031 ; sydianandrewchen.github.io/projects/3-stylized-facial-shadow-workflow ;
github.com/Melioli/HoyoToon/wiki/Using-the-Genshin-Shader ; docs.toonboom.com (Mirror View) ;
docs.unity3d.com/Packages/com.unity.toonshader@0.13/manual/AngelRing.html ; wikipedia.org/wiki/Model_sheet
