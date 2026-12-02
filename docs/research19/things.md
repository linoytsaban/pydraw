<!-- research round 19, lane "things": how artists draw and simplify still life, interiors, buildings and the animals we cover. Pure code only. 2026-12-02 -->

# Things: still life, interiors, buildings, animals

Scope: the made world and the animals already in the vocab. Every rule has a source, a code form, a measurement and the
renders that break it. Renders are out/waves_page/img/w16_<i>.png (256 px, native pixel grid 2 px, so 128 x 128 art).
"From memory" means I could not open the text this session (books not online, drawabox and creativebloq returned 403 or
truncated); treat those numbers as starting values, not citations.

## Top 10 rules that would most improve our pictures

1. **One render path per style: the still-life and kitchen renders are not pixel art.** w16_31, 36, 37, 38, 39, 41 have
   319-1366 colours on the 128 px grid and 19-26% isolated single pixels; every other pixel render has 37-56 colours and
   under 5% isolated pixels. Quantise these through the same palette and cluster cleanup as the rest (X1, X10, X11,
   Saint11 "avoid single-pixel clusters"). Gate: colours <= 64, isolated <= 0.05.
2. **The prompt's pose and key object are a hard contract.** "Sleeping cat" renders a standing cat (w16_4, 26); "bedroom"
   has no bed (w16_33); "farm" has no barn (w16_54); "lighthouse in a storm" has no lit lamp or beam (w16_52); "city
   street" is a skyline over water with no street (w16_51). A per-prompt checklist of required objects and pose words
   must be verified on the id buffer before any styling. Cheapest big win.
3. **Value plan per subject family (C1 applied to things).** Night scenes put the subject on the same value as the
   ground (owl w16_24 p98 = 98, bear w16_29 p98 = 92, castle w16_48 p98 = 118): a dark animal at night needs a lighter
   ground behind it or a rim light; a light still life needs a dark ground (Chardin/Fantin-Latour: ground 2-3 value
   steps below the lit objects). Rule: subject-vs-local-ground value gap >= 2 of 9 steps (>= 50 on 0-255 luma)
   around at least 60% of the silhouette.
4. **Light pools for lamp / fire / candle / window scenes: inverse-square falloff and a dark room.** A pool reads only if
   the room outside it is 2-3 steps darker. Bedroom w16_33 pool ratio 2.2 with the walls still mid-grey; candle w16_39
   ratio 3.0 but the flame is 6 px and nothing near it is warm-lit. Code: `I = I0 / (1 + (d/r0)^2)`, r0 = 0.08-0.15 of
   frame width; multiply albedo by I plus an ambient of 0.15-0.25; warm the lit side (+15 to +25 deg toward orange) and
   cool the ambient.
5. **Still-life arrangement procedure.** 3 or 5 objects (odd), one star object 1.5-2.5x the area of the next, heights in
   at least 3 distinct levels, each object overlapping or touching at least one other, the group's convex hull a
   triangle or trapezoid with its apex off-centre (0.33-0.45 or 0.55-0.67 of width), the table edge not at mid-height and
   never through an object's top. Current still lifes are 1-3 objects, centred, and the teapot set is perfectly
   symmetric (w16_38).
6. **Ellipses obey eye level.** Every round opening (cup, bowl, vase mouth, pot rim, bottle neck) is an ellipse whose
   minor/major ratio grows with distance below eye level; the bottom ellipse of the same object is rounder than the top
   (ratio 1.1-1.3x); the minor axis lies along the object's axis. Code from the camera, not per-object guesses. Measure
   ratio per opening and check monotonic order.
7. **Animals: pose glyph library before anatomy.** Each species x prompt verb gets a designed silhouette pose (sleeping
   cat = closed curl, 300-340 deg spiral with tail over nose; sitting fox = teardrop with tail wrapped round the front
   feet; perched owl = egg 1:1.4 on a branch with feet hidden; grazing horse = head-down with neck as a long diagonal
   and mouth touching grass, legs separated by negative space). Silhouette test: the pose must read as a filled black
   shape at 32 px.
8. **Interiors: pick an eye level and draw the floor.** Every interior is a frontal elevation with a thin floor band.
   Rule: eye level at 0.35-0.5 of image height from the bottom for a standing viewer (Ghibli and animation backgrounds
   sit low, 0.3-0.4, to show the floor and make the room big); the floor covers 25-40% of the frame; at least one
   receding wall or object edge (one-point perspective, vanishing point off-centre at 0.35-0.65 width); furniture feet
   sit on floor positions whose vertical position encodes depth.
9. **Buildings: massing, three planes, and a roof that carries the weather.** Lit wall, shadow wall and roof are three
   different values (roof usually lightest in day light from above, and white in snow); windows in a rhythm of 2-3
   sizes with deep reveals (1 px shadow on the top and light side); night windows warm and varied (not every window lit;
   40-70% lit, 2-3 different warmths); a contact shadow at the base. w16_7 has a flat grey roof in a snow scene and
   identical unframed yellow windows.
10. **Selection: name the star, then remove.** In every picture one object gets the full value range, hardest edges and
    most saturated colour; everything else is compressed toward the ground's value and loses texture (Morandi,
    Hammershoi). Measure: the top 5% contrast-energy window should overlap the star's bbox; texture energy outside the
    star <= 0.5x inside. Mottled walls in w16_50, 53 and the noise floor of w16_51 break this.

---

## 1. Still life

### 1.1 Arrangement

- **SL1 Odd count, 3 or 5.** Interlochen: "arrange three, five, or seven pieces of fruit"; School Specialty: "Compose
  your piece with an odd number of elements" (both read). Code: for count words ("a bowl of fruit", "apples in a
  basket") pick 3 or 5 visible items; for named lists ("bottle and lemons") make the secondaries odd (bottle + 3 lemons,
  teapot + 2 cups + 1 sugar bowl/spoon/lemon slice = 5 units). Measure: count connected object ids above 0.5% area.
- **SL2 Overlap.** School Specialty: "At least some of your individual pieces should overlap"; Interlochen: overlap to
  show near and far, make far objects smaller (read). Code: place objects on the table plane with depth z; require each
  object to overlap or touch another (gap <= 0.02 W) and at least 50% of objects partly occluded by a nearer one.
  Measure: from the id buffer, fraction of objects with an occluded boundary segment.
- **SL3 Triangle / varied heights / one star.** Fiveable and photography search summaries (snippet only) plus Chardin
  and Cezanne practice (from memory): tallest object toward the back third, the group hull a scalene triangle; at least
  3 distinct top heights (differ by >= 10% of the tallest); one star object by size or value. Code: sort object
  heights, assign the tallest to the back and off-centre (x in 0.35-0.45 or 0.55-0.65), the next two flanking at unequal
  distances (ratio 1.3-2.0). Measure: hull vertex angles all < 100 deg and the three apex x positions not symmetric
  (|xL - xC| / |xR - xC| outside 0.8-1.25).
- **SL4 Off-centre focal point.** Interlochen: "Never put the focal point in the center", place it near a third line
  (read). Measure: star centroid at 0.28-0.45 or 0.55-0.72 of width.
- **SL5 Table edge and ground.** School Specialty: clear foreground, middle ground, background; show the table and wall
  (read). Chardin and Morandi (from memory): the table front edge runs across the lower 15-30% of the frame, the table
  back edge (wall join) sits 35-55% from the bottom and is never hidden by every object at once; the ground behind is
  a simple dark or mid value with a soft gradient (lighter behind the lit side of the star). Measure: horizontal
  luma edge rows; the back edge must not align (within 2 px) with any object top or bottom.
- **SL6 Negative space.** Interlochen (read): treat negative space as active. Code: group occupies 35-60% of the frame
  width and 30-55% of its height; empty table in front 10-25% of height.

### 1.2 Ellipses and round objects

- **SL7 Degree from eye level.** BYU ART 110 cylinder page (read): the ellipse nearest eye level is flattest, pitch
  "decrease[s] as ellipses move farther from eye level", and the bottom ellipse is taller than the top; heavier line on
  the visible near half of the bottom. BYU minor-axis page (search snippet): the minor axis runs along the cylinder's
  centre line toward its vanishing point. Drawabox Lesson 1 ellipses (from memory; page 403): the minor axis is the
  cylinder axis, draw through the ellipse 2-3 times with a confident stroke. Code: for a vertical cylinder whose rim is
  at height h_r and distance D from a camera at height h_e, minor/major = |h_e - h_r| / sqrt((h_e - h_r)^2 + D^2).
  Typical table still life with eye 0.3-0.5 object heights above the table: cup rim 0.25-0.4, saucer 0.3-0.45, bowl
  rim 0.3-0.5. Never draw the rim as a straight line or a full circle.
- **SL8 Contact.** The base of a round object is a curve, never a flat line (the bottom ellipse's front arc), plus a
  contact shadow 1-2 px (pixel) or 0.005-0.01 H that is the darkest value under the object. Measure: darkest 3% pixels
  of each object's bbox lie in its bottom 15%.
- **SL9 Handles and spouts sit on the ellipse.** Attach points lie on the body's cross-section ellipse at the same
  height; a teapot spout and handle are on opposite ends of the major axis when seen side-on, and their apparent
  lengths foreshorten together. From memory (Robertson, How to Draw).

### 1.3 Materials (per-material light recipe, the C2 "designed shadows" idea for objects)

Each material is a fixed set of value zones on the form, drawn as shapes. Light family / shadow family with a core shadow
on the terminator, reflected light 1-2 steps below the lit half-tone, cast shadow darkest near contact (Gurney form vs
cast shadows; Loomis Successful Drawing light-on-form scale; both from memory).

| material | zones, in value order | numbers |
|---|---|---|
| matte fruit (apple, orange, lemon) | highlight (small, soft), light, half-tone, core shadow, reflected light, cast shadow | lit 55-65% of visible area; core band 0.08-0.12 of diameter; reflected light 1 step above core; highlight 2-4% area, off-centre toward the light at 0.3 R |
| glazed ceramic | as matte plus one hard specular shape and a window reflection | specular 1-3% area, crisp edge, near white; shadow side 1 step lighter than matte (ambient reflection) |
| glass (clear bottle, vase) | mostly the background seen through, darkened 1 step and shifted; dark edges on both sides; 1-2 vertical highlights; caustic bright spot inside the cast shadow | edge bands 0.06-0.1 of width, darkest; interior 1 step below the ground behind; cast shadow tinted by the glass colour with a bright core |
| polished metal, copper | the environment in high contrast: darkest darks and brightest lights touch; a coloured mid-tone (copper orange) with a hard highlight streak along the axis; reflections of nearby objects | value range of the object >= 80% of the picture range; 2-3 vertical bands on a cylinder; highlight streak 0.04-0.08 of width |
| cloth (tablecloth, napkin) | planes of the fold: lit top plane, shadow under the fold, cast shadow; pipe folds hang from support points | folds start at a support (table corner, object) and fan out; 3-5 folds per metre of hem; shadow side of a fold 2 steps darker than the lit plane |
| bread crust, basket weave, wood | texture only in the half-tone; lights and darks flat | texture marks in a band 0.2-0.35 of the object around the terminator |
| candle flame | the brightest value in the picture, white core, yellow body, orange tip; a warm halo 3-6x the flame width | Gurney candlelight (read): Mucha lightens and warms the ground near the flame; glow without deep darks is possible, but Schalcken uses deep darks; falloff at 2x distance = 1/4 |

- **SL10 One hue family per shadow** (P-R9, A3 extended): shadows of coloured objects go toward a darker, slightly
  more saturated version of the local hue shifted 10-25 deg toward the ground's hue, never toward black or purple.
- **SL11 Morandi rule (from memory):** low chroma, close values, objects nearly touch, edges between neighbouring
  objects sometimes lost. Use for oil / gouache / ink-and-wash style words: values in 3 bands, lost edges between two
  objects of the same band (C6 edge budget).
- **SL12 Chardin / Fantin-Latour rule (from memory):** a dark, warm, softly lit ground; light from upper left about 45
  deg; the star object carries the only near-white; flowers: masses of light and shadow, a few crisp petals at the
  lit edge only, the rest lost into the ground. Roses: 5-9 blooms of varied size, 1-2 turned away or in bud, the
  bouquet wider than the vase mouth by 2-3x, some heads lower than the rim, leaves breaking the vase contour.
- **SL13 Cezanne tilt (from memory):** the table plane may tilt up toward the viewer; for pixel and flat vector this is
  a licence to raise eye level so ellipses open (0.35-0.5 ratio) and the table top shows more.

## 2. Interiors

- **IN1 Eye level and horizon.** Scott Robertson, How to Draw, and Ernest Watson, Watson Drawing Book (from memory): set
  the horizon first; for a seated or standing viewer it crosses furniture at the height of the eye (table tops seen from
  above if below it). Ghibli background books (Kazuo Oga, Ghibli layout designs, from memory): low eye level and a
  slightly wide lens, ceiling sometimes visible, floor always visible. Code: horizon at 0.35-0.5 H from the bottom
  (0.3-0.4 for "cozy" and "library" to make height read); one-point vanishing point at 0.35-0.65 W; ceiling line shown
  when room height should feel tall (library).
- **IN2 Furniture on the floor plane.** Every object has a floor footprint; its screen y equals the floor projection of
  its depth; its height scales by the same factor (Interlochen: far objects smaller, read). Measure: for each object id,
  bottom y vs apparent height must be consistent with one vanishing point (fit residual <= 3% of H). w16_32's three
  bookcases and chair stand on one line while their sizes differ arbitrarily.
- **IN3 Windows as the light source.** Gurney window-light post (search snippet; page redirect not fetched): window
  light on the floor falls off strongly as it travels back; Zorn contrasts slightly cool window light with warm lamp
  light. Vermeer practice (from memory): window on the left, light rakes across the wall, the wall is lightest next to
  the window and grades darker across the picture; objects are lit from that side only. Code: window = area light;
  wall luminance gradient along x of 1.5-3 value steps across the room; a floor patch (the window shape projected,
  sheared along the light direction) 1-2 steps above the floor; objects' lit side faces the window. Measure: luma
  gradient sign on the back wall points away from the window; floor patch present.
- **IN4 Lamp, fire and candle pools.** Gurney candlelight (read): brightness at twice the distance is one-quarter;
  Menzel's light fades to gloom at the room's edges; a cool overhead fill can keep figures readable. Code: point light
  with I = I0 / (1 + (d/r0)^2), r0 = 0.08-0.15 W; ambient 0.15-0.25 for night interiors; lit colour warm, ambient cool
  (complementary pair); the source itself near-white with a halo. Measure: pool ratio (max 32 px window mean luma /
  median luma) >= 2.5 and the luma at 3 r0 from the source <= 0.4 of the luma at r0; the pool centre within 0.1 W of the
  named light object.
- **IN5 Hammershoi reduction (from memory).** Few objects, large empty wall planes, doors and window frames as a grid of
  rectangles, one cool window light, near-monochrome greys. Code licence: for "quiet", "minimal", ink and wash, pencil
  styles, cap the object count at 3-5 and the palette at 2 hue families.
- **IN6 Bookshelves as rhythm.** Books are a value-and-width rhythm, not noise: runs of 3-9 books of similar height then
  a break (a leaning book, a gap, a horizontal stack); spine widths 1-3 px at 128 px; 2-3 colour families repeated;
  each shelf has a dark shadow band under the shelf above (1 px or 0.01 H). Measure: per shelf row, run-length of
  similar-hue books 3-9 and at least one break per shelf.
- **IN7 Clutter grouping.** Animation background practice (Ghibli, Disney layouts, from memory): small objects gather in
  2-3 clusters near walls, furniture and the light, with large calm areas in between; no evenly spread props. Code:
  Poisson cluster process (2-3 parents, 3-7 children within 0.08 W) instead of uniform scatter. Measure: nearest-
  neighbour index of small objects < 0.7 (clustered).
- **IN8 The named room's anchor object must be large.** Bed for bedroom (25-45% of width), stove/counter for kitchen,
  fireplace for living room, shelves of bread for bakery, easel plus canvas plus window for studio, tall shelves plus
  chair plus lamp for library. The anchor occupies 15-35% of the frame and sits on a third line.

## 3. Buildings

- **BU1 Massing first.** Robertson and Kautzky (Pencil Broadsides, from memory): block the building as 1-3 boxes and a
  roof prism; a 3/4 view shows two walls. Slynyrd Pixelblog 14 (read): draw buildings in 3/4 at about 45 deg,
  "foreshortened to roughly three-quarters of their true width", construct from simple geometry and a few precise
  angles, pick the light from top-left or top-right so the two visible sides contrast. Code: two walls in a 3:2 to 2:1
  width ratio (never 1:1), lit wall vs shadow wall gap >= 2 value steps, roof a third value.
- **BU2 Roof carries the weather and the time.** Snow scenes: roof is the lightest large plane in the picture (snow
  cap 1-3 px thick overhanging the eaves, drips/icicles optional); rain: roof dark with a thin wet highlight line on the
  ridge; sunset: roof's sky-facing plane takes the sky colour. w16_7 grey roof under snow, w16_50 roof mottled.
- **BU3 Windows: rhythm, reveal, light.** Kautzky (from memory): windows are dark holes in day light (darker than the
  wall), light shapes at night; a reveal shadow at top and on the side away from the light. Code: grid spacing 1.5-2.5
  window widths; 2-3 sizes; mullions; at night 40-70% lit, warmth varied (3 tones from amber to pale yellow), a light
  spill on the ground below lit windows with falloff. Measure: lit window fraction and number of distinct window tones.
- **BU4 Weathering.** Watson / Kautzky (from memory): darken the base (splash zone) and under eaves, streaks below
  sills, moss/lichen at the ground line; texture only near edges and in half-tones, flat wall centres. Code: dirt mask
  = f(distance to ground, under-overhang); texture amplitude <= 0.5 value step on wall centres.
- **BU5 Contact and grounding.** A building sits IN the ground: snow drifts up the wall 2-6 px, grass breaks the base
  line, a dark contact shadow under the eaves side. w16_20 cabin hovers on the snow with a hard straight base.
- **BU6 Castles and lighthouses read by silhouette.** Castle: irregular skyline of 3-5 towers of different heights,
  crenellation teeth 1:1, a gate as the darkest shape; lighthouse: tall tapered tower 5-8:1 height:width on rocks, lantern
  room lit at night or in a storm with a beam (a wedge of light 8-15 deg, fading over 0.3-0.6 W) and its glow halo.
- **BU7 Village and street.** Slynyrd (read): duplicate buildings with small variations; one colour scheme across the
  city makes it cohesive; dense skyline or a sparse one with landmarks. Street (from memory, Robertson and animation
  layouts): one-point perspective down the street, VP at 0.4-0.6 W, eye level at 0.3-0.4 H; wet street at night
  mirrors lit windows as vertical streaks 2-4x as long as the window; lamp posts on a perspective-diminishing
  rhythm. Village: rooflines step and overlap, chimneys and smoke, 1 landmark (church spire) as the focal point.
- **BU8 Farm.** Barn (gable or gambrel, red/brown), silo, fence lines receding, a track. In fog: shapes lose value
  contrast geometrically with distance (Gurney veil model, research16 illustration rule 2) but the nearest barn keeps
  its silhouette.

## 4. Animals

General construction (Hultgren's Art of Animal Drawing, Preston Blair's Cartoon Animation, Disney practice; from memory
since the books are not online, Blaise tips summary from search snippet): line of action first, then 2-3 masses
(head, chest, hips), then legs as simple tubes with joints, then silhouette check, then detail. research16/animals.md
already covers the skeleton, stance types and gaits; this section adds pose glyphs and simplification.

- **AN1 Line of action.** One C or S curve through the spine; in a pose meant to be calm (sleeping, sitting, grazing)
  the curve is a C; in action (galloping, running) the spine alternates flex and extend. Code: spine as a 3-control-point
  curve; the head, chest and hip masses are placed on it. Measure: medial axis of the silhouette fits one smooth curve
  with curvature sign changes <= 1.
- **AN2 Silhouette readability.** Disney silhouette sheet (research16 source) and Virtuall pixel-animal guide (search
  snippet): separate limbs with negative space; head, tail and ears break the contour; three-quarter or side view.
  Code: render the id mask filled black on white at 32 px; require at least 2 visible leg gaps for quadrupeds standing or
  walking, a head protruding from the body hull by >= 15% of body length, and ears visible as notches.
- **AN3 Pose glyphs per prompt verb (designed, from Hultgren / Blair / Blaise practice, numbers mine):**

| animal + verb | silhouette | numbers |
|---|---|---|
| cat sleeping | closed curl, a loaf/doughnut; head tucked on the front paws, tail wrapping over the nose or round the body; eyes as 2 short down-curved lines | outer hull aspect 1.3-1.8:1, height 0.35-0.5 of length; tail covers 200-300 deg of the perimeter; ears 2 small triangles on the top contour |
| fox sitting | teardrop: wide hips at the bottom, chest vertical, head up; front legs 2 parallel columns; brush tail wrapped round the feet with a white tip | height 1.3-1.6x base width; tail 0.6-0.9 of body height; ears 0.25-0.3 of head height, pointed; muzzle narrow, white chin and chest bib |
| owl perched | egg on a branch, facial disc, ear tufts optional, feet mostly hidden by belly feathers | body 1:1.3-1.5 width:height; head 0.4-0.45 of total height; facial disc 0.75-0.85 of head width; tail tip overlaps the branch |
| horse grazing | head down to the grass, neck a long diagonal 30-50 deg below horizontal, back level, legs as 4 separate columns with the near fore leg slightly forward | neck length 1 head, muzzle reaches ground at 0.1-0.4 body length ahead of the fore hooves; the withers become the highest point |
| horse galloping | gathered or push-off frame (research16 rule 13) | at least 3 visible leg gaps; mane and tail trail 20-40 deg up |
| dog running | the spine flexes and extends; ears and tail trail; at least one leg on the ground or a clear gathered flight | head 0.3-0.35 of body length; distinct chest mass deeper than hips by 1.2-1.4x |
| deer standing | small head on a long upright neck, slim legs with dark hooves, white rump; head up and alert | leg length about body depth x 1.2-1.4; neck 45-70 deg up; ears large (0.4 of head) |
| bear fishing | a big low mass with a hump at the shoulder, head lowered, in the river with water around the legs; fish as a bright silver accent in the jaws or paw | shoulder hump the highest point; legs short and thick; fish is the star highlight |
| ducks swimming | boat-shaped body, tail up-tick, head on a S neck; family = 1 adult + 3-5 smaller ducklings in a line or V | adult 2-3x duckling length; reflections and a wake V behind each |
| cow walking | rectangular box body, straight back, hip bones visible, head low, udder; patches follow the form | body length 2.5-3 heads; legs shorter than a horse's relative to body depth |

- **AN4 Per-style simplification (Preston Blair, from memory; Saint11 and Pixel Grimoire, search snippets).** Pixel at
  128 px: an animal 25-50 px long gets head, body, 4 legs, tail, ears and 1 eye pixel or 2x1 eye; no fur strands, fur
  implied by a broken silhouette at 2-4 places (itch.io tutorial snippet); 3-4 tones per material ramp; outline 1 px
  selective (darker hue of the local colour, not black, on the lit side). Cartoon / anime: head 1.3-1.8x realistic, big
  eyes, round masses. Painted: masses and one lit plane; legs fade into grass.
- **AN5 Fur and markings follow the form.** Patches, stripes and spots wrap the masses (cow patches, fox white bib and
  dark socks, owl barring) and are larger and fewer than real; a tortoiseshell mottling over a whole dog (w16_0) breaks
  the read. Rule: at most 3 marking regions per animal, each >= 6% of the body area, edges following the mass outline.
- **AN6 The animal must touch the scene.** Contact shadow under each foot or body, water line and ripples for
  swimmers, branch passing in front of the owl's feet, snow covering the fox's feet.

## 5. Measurement recipes (model-free)

All on the native grid (detect pixel scale s by testing `im == upsample(im[::s, ::s])` for s in 4, 2). Luma Y = Rec.709
on sRGB 0-255. The id buffer is pydraw's own (no model); recipes marked [id] need it, the rest work on the image.

1. **Style hygiene:** unique colours (<= 64 pixel style), isolated pixels = pixels whose colour differs from all 4
   neighbours (<= 0.05).
2. **Value plan:** p2, p98, median Y; Otsu notan; the dominant notan side's share (0.55-0.75 is a designed plan;
   > 0.85 means one value swallows the picture, e.g. night scenes w16_48, 51, 29).
3. **Subject vs ground [id]:** for a 6 px ring around the star's silhouette, the fraction of ring pixels whose Y differs
   from the adjacent inside pixel by >= 50: target >= 0.6.
4. **Light pool:** W = 32 px box mean of Y; pool ratio = max W / median Y (>= 2.5 for lamp/fire/candle scenes); radial
   profile from the source: Y(3 r0) / Y(r0) <= 0.4; pool centre within 0.1 W of the named light [id].
5. **Arrangement [id]:** object count, odd check, overlaps, height levels, hull apex x and symmetry ratio, star area ratio
   >= 1.5x next.
6. **Ellipse ratio [id or edge fit]:** fit an ellipse to each opening's edge pixels (algebraic least squares); minor/major
   ordering must follow distance from the horizon; bottom ellipse rounder than top.
7. **Perspective [id]:** fit one VP from receding edges (Hough on wall/floor boundaries) and test furniture bottoms vs
   heights (residual <= 3% H); floor share 25-40%.
8. **Silhouette [id]:** mask at 32 px; leg gaps = runs of background along a horizontal scanline through the lower 30% of
   the body; head protrusion from the convex hull of the torso; compactness (4 pi A / P^2) low for action, high for
   sleeping curls (cat curl >= 0.6).
9. **Selection:** contrast energy (gradient magnitude of Y) in the star bbox divided by that outside, per unit area
   (>= 2); the global contrast-energy centroid is NOT a usable focus measure: it sat at 0.42-0.57 for every render here.
10. **Night windows:** lit fraction and number of distinct window tones (k-means on lit windows, k = 1..4 by BIC).

## 6. Per-render diagnosis

Numbers from this session's measurement pass (native 128 grid). cols = colours; iso = isolated pixel share; notan =
dominant notan side; pool = pool ratio and its position (x, y from top).

### Interiors

| render | numbers | what breaks | fix in pydraw terms |
|---|---|---|---|
| w16_30 living room, fireplace | cols 45, notan .54, pool 2.35 at (.46,.79) | frontal elevation, the fireplace fills 75% of the width, floor 10%; room is evenly lit apart from the fire; no chair or sofa, so "cozy" has no seat | IN1 eye level 0.35 H with a visible floor 30%; IN8 anchor fireplace on a third with an armchair and rug in the pool; IN4 darken the room away from the fire (ambient 0.2), warm the rug and chair edges facing the fire |
| w16_31 kitchen, copper pots | cols 1230, iso .23 | not pixel art (style path leak); window missing (only a light rectangle top-left); two giant pots on a floor-like counter, hanging pots fine | top-10 #1 quantise; IN8 counter + window + hanging pots; copper as the metal recipe (high contrast, streak highlight) |
| w16_32 library | cols 48, notan .87 | furniture on one baseline with arbitrary sizes; chair tiny between bookcases; no lamp; shelves full but books lack the run-and-break rhythm; dominant mid-brown swallows the picture | IN2 floor plane; IN6 shelf rhythm; reading chair + lamp pool as the star at 0.33 W; IN1 low eye level with tall shelves to the top edge |
| w16_33 bedroom, bedside lamp | cols 48, pool 2.20 at (.38,.34) | no bed; the lamp sits on a large table; walls stay mid-grey so the night pool is weak; the lamp shade's halo is grey not warm | IN8 bed as anchor (30-45% width) with the lamp on a small nightstand; IN4 ambient 0.15-0.2 cool, warm pool on the pillow and wall |
| w16_34 bakery | cols 48 | a giant loaf on a table dominates (star by accident); shelves with identical buns (no rhythm); checker floor strong and noisy | the star is the bread shelf; IN6 rhythm of bread shapes (3-4 kinds); floor tile contrast 1 step lower than the star |
| w16_35 studio | cols 46, notan .57 | frontal easel, flat; window gives no light on the canvas; confetti dots on the floor read as noise | IN3 window light raking onto the easel; clutter grouped (IN7): table with jars and brushes near the easel |
| w16_12 / w16_3 (people in rooms) | cols 51-53 | same frontal-room template, floor plane fine (rug trapezoid) but no light source logic | IN3 window light direction drives the figure's lit side |

### Still life

| render | numbers | what breaks | fix |
|---|---|---|---|
| w16_36 bowl of fruit | cols 772, iso .21, notan .88 | not pixel art; fruit good as form (core shadows present) but 5 items in a symmetric heap, bowl centred; ground and table nearly one value | quantise; SL3/SL4 move the bowl off-centre, add 1-2 fruits on the table in front overlapping the bowl; lighten the ground behind the lit side |
| w16_37 roses in vase | cols 452, notan .97 | single vertical object dead centre; roses a small cluster floating above a too-narrow vase; vase cylinder lacks ellipse mouth; almost all dark | SL12 bouquet 2-3x the mouth width with leaves crossing the vase; SL7 mouth ellipse; a fallen petal or second small object for an odd count; lighter ground on the lit side |
| w16_38 teapot and cups | cols 319, iso .25 | perfectly symmetric row; all three on one baseline; cloth folds are vertical stripes, not folds from supports; the cloth is the brightest value so it beats the star | SL3 triangle (teapot back off-centre, cups at unequal distances, one cup nearer and overlapping); SL5 cloth folds hanging from the table edge; tablecloth 1 step below the teapot highlight |
| w16_39 books and candle | cols 1366, iso .26, p98 85 | nearly all of the image in the darkest band; candle flame tiny and its light does not reach the books' top planes; books stacked without overlap variety | IN4 pool with r0 0.12 W from the flame, warm lit planes on the book tops and spines facing the candle; the flame + halo as the picture's only near-white |
| w16_40 apples in basket | cols 48 | reads well; basket centred and symmetric; sky with sun competes for attention | SL4 off-centre basket; one apple out of the basket in the grass in front (odd count, overlap); lower the horizon or remove the sun |
| w16_41 bottle and lemons | cols 1271, iso .19 | not pixel art; bottle opaque-looking (label and liquid, no transparency cues); two lemons symmetric about the bottle | glass recipe (dark edge bands, background seen through, caustic in the cast shadow); 3 lemons, one cut, triangle with the bottle back and off-centre |

### Buildings

| render | numbers | what breaks | fix |
|---|---|---|---|
| w16_6 castle + knight | cols 48 | castle frontal and symmetric with 2 equal towers; fine stone texture everywhere | BU6 3-5 towers of differing heights, 3/4 view; texture only near edges (BU4) |
| w16_7 cabin, snowy forest, night | cols 48, pool 3.81 | grey roof under snow; windows 3 identical yellow blocks without mullions or frames; no snow on the ground near the cabin, no light spill | BU2 white snow roof; BU3 framed windows with varied warmth and spill on the snow; BU5 drifts at the walls |
| w16_20 cabin, snowy valley | cols 46 | cabin hovers (hard straight base on snow); log texture good; roof snowless | BU5 drifts and contact shadow; BU2 snow cap |
| w16_50 cottage, snowy night | cols 48 | walls mottled with noise; cottage floats on a flat snow plane; no trees though "in the woods" | BU4 flat wall centres; trees framing (dark verticals left and right) as the "woods" |
| w16_51 city street, rain, night | cols 48, notan .96 | no street: skyline across a band of noise; nothing near; everything one dark value | BU7 one-point street, wet reflections as vertical streaks, street lamps with pools (IN4), near facades as the frame |
| w16_52 lighthouse in a storm | cols 47 | tower small, centred on a flat beach; lantern unlit; no rocks, no waves breaking | BU6 tower on rocks at a third line, lit lantern with beam wedge and halo, waves with white spray |
| w16_53 village, full moon | cols 48, notan .84 | moon dominates (0.33 W); houses mottled; village OK in rhythm | moon 0.08-0.15 W; flat roof planes lit by the moon (cool), windows warm (BU3) |
| w16_54 foggy farm | cols 37, p98 197 med 180 | no farm: no barn, fence or field rows; fog is a uniform veil | BU8 barn silhouette at mid-distance, fence posts receding (geometric fade with distance) |
| w16_48 knight riding to castle | cols 50, notan .95 | knight + horse the same value as the castle wall behind | C1 / top-10 #3: backlight or rim, or a lighter sky band behind the rider |

### Animals

| render | numbers | what breaks | fix |
|---|---|---|---|
| w16_4 / w16_26 cat sleeping on a windowsill | cols 48 | the cat stands, legs straight, in front of (not on) the window; reads as a dog/fox | AN3 curl glyph lying on the sill inside the window recess; warm window light on its back |
| w16_22 fox sitting in snow | cols 44 | head 45% of the figure (chibi in pixel default); mouth open grin; tail not wrapped; feet not in the snow; legible but reads as a shiba dog | AN3 teardrop, smaller head (0.3 of height), narrow muzzle, white bib and chin, dark socks, tail round the feet with white tip |
| w16_2 horse galloping | cols 56 | silhouette fair; legs thin and parallel; mane trails | research16 gathered frame; AN2 3 leg gaps |
| w16_23 horse grazing | cols 48 | head down but hidden in the body's own value; legs merge to 2 columns; body a lumpy box | AN3 grazing glyph with the neck as a clear diagonal; leg gaps; lit back as a light plane |
| w16_24 owl perched at night | cols 48, p98 98 | owl dark on a dark ground; no facial disc value; branch passes behind not in front of the feet | rim light or moonlit side; facial disc 1-2 steps lighter; toes over the branch |
| w16_25 deer in misty forest | cols 48 | thin tube body, legs too long, neck forward; mist good | AN3 upright neck, white rump, alert ears; body depth up |
| w16_27 golden retriever running | cols 52 | flying elongated body, no legs separated; head a blob | AN1 flexed or extended spine with 4 separate legs; contact shadow on sand |
| w16_28 ducks | cols 48 | readable; 3 similar adults, no family hierarchy | AN3 1 adult + 3-5 ducklings in a V with wakes |
| w16_29 bear fishing | cols 16-92 luma, notan .95 | night chosen with no night in the prompt; bear a dark blob, fish floating in the air | day or dusk; AN3 hump and lowered head, fish in the jaws as the brightest accent; water around the legs |
| w16_0 girl walking dog | cols 53 | dog mottled tortoiseshell, horse-like proportions | AN5 1-3 marking regions; dog canon (head 0.3 of body) |
| w16_43 pigeons | cols 52 | blobs readable; fine | iridescent neck accent only |
| w16_46 cow on road | cols 50 | cow reads like a horse with patches (long legs, slim neck) | AN3 cow box body, shorter legs, patches following form |

## Sources

Read this session:
- Interlochen, "5 painting composition rules": https://www.interlochen.org/online/5-composition-rules-every-painter-should-know
- School Specialty, "Still life composition 101": https://blog.schoolspecialty.com/still-life-composition-101/
- BYU ART 110, cylinders: https://courses.byui.edu/art110_new/art110/week01/cylinder.html
- Gurney, candlelight: https://gurneyjourney.blogspot.com/2008/08/candlelight.html
- Slynyrd Pixelblog 14, cityscapes: https://www.slynyrd.com/blog/2019/2/23/pixelblog-14-cityscapes

Search-result snippets only (not opened):
- BYU minor axis: https://courses.byui.edu/art110_new/art110/week01/minor.html
- Gurney window light: https://gurneyjourney.blogspot.com/2010/05/window-light.html
- Saint11 cluster sketching (163.com): https://c.m.163.com/news/a/L2J8HAES0526K8VB.html
- Pixel Grimoire 7: https://medium.com/pixel-grimoire/how-to-start-making-pixel-art-7-e504bfa4ddf2
- Virtuall pixel-art animals: https://virtuall.pro/blog/pixel-art-animals
- Aaron Blaise tips (Creative Bloq, page truncated): https://www.creativebloq.com/how-to/draw-animals
- Fiveable still-life composition: https://fiveable.me/painting-foundations/unit-3/setting-life-composition/study-guide/TnTzL44RfR5KwydF

Blocked: drawabox.com (403).

From memory (books and artists, not verified this session): Loomis, Successful Drawing; Ken Hultgren, The Art of
Animal Drawing; Preston Blair, Cartoon Animation; Scott Robertson, How to Draw; Ted Kautzky, Pencil Broadsides; Ernest
Watson, The Watson Drawing Book; Kazuo Oga and Ghibli layout books; Chardin, Cezanne, Morandi, Fantin-Latour,
Hammershoi and Vermeer practice. Numbers marked as starting values in the pose glyph table are my own.
