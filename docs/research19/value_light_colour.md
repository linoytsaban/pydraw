# Research 19, lane "light": value, light, colour and edges

Lane report for round 19. Scope: how a picture's values, light, colour and edges are PLANNED and how a pure-code
renderer can execute and check that plan. Sources are cited per rule; "from memory" marks what I could not verify
online in this session (mostly book content behind paywalls or not online). All measurements below were computed on
the 56 current renders (out/waves_page/img/w16_<i>.png, 256 px) with a study script kept outside pydraw
(scratchpad measure.py; the recipes in section 4 restate it so it can be rebuilt). Values are CIELAB L* (0 black, 100
white), chroma C* = hypot(a*, b*), "squint" = Gaussian blur with sigma = W/40.

---------------------------------------------------------------------------------------------------------------------

## 1. Top 10 rules that would most improve our pictures

1. **One light key per picture, decided before anything is drawn, and shared by sky AND land.** Today the sky
   preset (sunset, night) is chosen independently of how the ground, figures and props are lit: w16_0 (girl and dog),
   w16_2 (horse) and w16_11 (knight) have a saturated sunset sky over noon-green, front-lit grass and front-lit figures;
   w16_24 (owl) and w16_48 (knight to castle) have a night sky over grass of daytime chroma. The key record (section 2)
   must fix light family, sun altitude/azimuth, light colour, sky colour, key and plane values, and every renderer
   (sky, ground, objects, figures, ramps, grade) must read it. A sky is a light source, not a backdrop.
2. **Plan values by plane (Carlson) and check the order.** Under open sky: sky lightest, then ground (flat), then
   slanting planes (hills, roofs), then uprights (trees, walls, figures) darkest. Each weather/time has its own order
   and exceptions (table 3.2): snow ground may beat the sky; a low sun can make sun-facing uprights lighter than the
   ground; in fog everything converges on the fog value with distance; at night the sky stays lighter than the land
   unless snow covers it. w16_52 (storm) has sand at L* 58-60 under a sky of 21-38: the order is inverted without a
   reason (no sun break is drawn); w16_24 (owl) has a night sky at L* 10 below grass at 20-25.
3. **Two light families, never mixed.** Every surface is in the light family or the shadow family; no value inside the
   shadow family (including reflected light) is lighter than the darkest halftone of the light family (Gurney, Proko,
   Jacobs). Plan each family as a value band per plane, then put local colour inside the band.
4. **Practical lights must light the room, with inverse-square falloff, in 3-4 flat rings.** A lamp, fire or candle is
   the brightest thing; surfaces facing it within radius r0 get the full band, rings at r0*sqrt(2)^k drop by about one
   value step each (intensity 1, 1/2, 1/4, 1/8), and everything beyond ~3 r0 sits in the dark band. Measured: w16_30
   (fireplace) has the wall corners at L* 37-41 while the cell holding the fire is 54 (a flat room with a bright hole);
   w16_33 (bedside lamp) keeps the walls cool grey (b* -3..-7) at L* 35-43 next to a warm lamp: light colour never
   reached the walls.
5. **Keep the key and the value range the condition calls for, and give every picture a clear notan.** Squint the
   picture to two values: the two families should differ by >= 25 L* in daylight and >= 20 L* at night, with one family
   covering 55-75% of the area (Dow's unequal measure). Measured gaps below 15 L*: w16_29 (bear, 9), w16_39 (candle, 11),
   w16_24 (owl, 12), w16_37 (roses, 12), w16_51 (city rain, 12), w16_48 (night knight, 13), w16_30 (fireplace, 14):
   these read as dark mush. Gurney on moonlight: keep the key relatively high, put texture in the lights only.
6. **Saturation hierarchy: strong chroma is an accent, not a field.** At most 10-15% of the pixels may have C* > 45, and
   they belong to the focal area or the light source; big masses (sky, ground, walls) stay at C* 10-35 and get less
   saturated with distance. Measured share of C* > 45: w16_11 knight 0.79, w16_21 wildflowers 0.67, w16_14 wizard 0.58,
   w16_10, w16_13, w16_9, w16_55, w16_40, w16_6 all about 0.5. Daylight greens are drawn near maximum chroma everywhere.
7. **Colour = local colour times light colour, per family.** Lit surface = local x (sun colour); shadow surface =
   local x (sky / fill colour) + bounce. Warm light gives cool shadows and vice versa, except where the shadow is filled
   by a warm bounce (a red wall, sand, firelit room) or the sky is blocked. Never paint a light source warm and leave the
   surfaces it lights in the day palette (w16_33, w16_30), and never apply a global "moonlight blue" multiply that
   cools the practical-light pools too.
8. **Atmosphere follows the veil law.** Apparent value of a thing at distance d: L(d) = L0 e^(-b d) + L_air (1 - e^(-b d)),
   same for colour (Koschmieder). Pick b per weather (clear 0.05-0.1 per plane, haze 0.3, fog 0.8-1.5 per plane unit) so
   that plane k loses a fixed fraction of its contrast per step. Darks rise fast and then slow down (far planes crowd
   together). Fog: limit to two families (light = fog/sky, dark = near silhouettes), keep the darkest dark to a few small
   foreground spots (Gurney, smog post). w16_54 (foggy farm) has no near dark accent and the farm is lost.
9. **Edge hierarchy with a budget.** Four edge grades (hard, firm, soft, lost). Hard edges (largest value step with no
   transition) only at the focal point and where a cast shadow leaves its caster; cast shadows soften with distance
   (penumbra width = distance x angular size of the source: sun 0.0093, lamp at 1 m with 15 cm shade ~0.15); edges in
   fog, at distance and inside the shadow family go soft or lost. In pixel art: hard = a step of >= 2 ramp steps, firm =
   1 step, soft = an intermediate ramp step or a 1-2 px dither band, lost = same colour across the boundary. Budget: the
   3-4 hardest edge clusters must sit within the focal quarter of the frame.
10. **Pixel palette as ramps built from the key.** 3-5 steps per material ramp at 128-256 px, hue shifting +10 to +20
    degrees per lighter step toward the light colour's hue (toward yellow/orange under warm light, toward cyan under
    cold light), darker steps toward the shadow (fill) hue, saturation peaking mid-ramp; one shared cool near-black and
    one shared warm near-white; 16-32 colours for a whole scene (our renders use 32-58). The ramp's ends are set by the
    key, not by the material: a night ramp has no near-white except at the practical lights.

---------------------------------------------------------------------------------------------------------------------

## 2. Order of operations (what the renderer should do, in this order)

This is the "colour script" step that animation studios do per shot (Pixar colour scripts and colour keys, Eggleston;
see sources) and that illustrators do as thumbnails and value studies (Dow notan, Speed, Carlson). It replaces "render
in day light, then grade".

1. **Read the condition.** From prompt words and mood: time (dawn, day, golden hour, sunset, blue hour, night), weather
   (clear, haze, overcast, fog, rain, storm, snowfall, after-rain), place (exterior, interior), practical lights (lamp,
   candle, fireplace, campfire, windows, street lights, lighthouse, moon). Defaults: unspecified exterior = clear
   day, sun altitude 35-55 deg, behind the viewer's shoulder at 30-60 deg azimuth (classic three-quarter light).
   Do not invent a sunset sky for a prompt that did not ask for it (w16_0, w16_2, w16_11 got one); if a mood wants
   warmth, use a golden-hour key consistently (rule 1).
2. **Choose the light family** (table 3.2): one key light (sun, moon, practical, or none for overcast/fog), one fill
   (sky dome, ambient room light, fog), one bounce (ground colour). Record their colours as OKLab or linear RGB, their
   intensity ratio (key:fill) and the sun vector.
3. **Choose key and range.** high key (median L* 65-85), mid key (40-65), low key (15-40); range p2..p98 per condition
   (table 3.2). Write the darkest dark and the lightest light and WHERE each one goes (the lightest light is the light
   source or the lit focal surface; the darkest dark is next to it, in the foreground or at the focal point).
4. **Plan the planes.** Assign each layer (sky, far, middle, near ground, slanting masses, uprights, subject) two
   values: its light-family value and its shadow-family value, from the plane order of the condition, then apply
   atmosphere (veil law) by depth. Check: notan gap, family areas, plane order (section 4 recipes) BEFORE rendering
   detail. A failed check changes the plan, not the post-grade.
5. **Choose the gamut mask** (Gurney): a triangle or other polygon in the OKLab a/b plane around the light colour, the
   shadow colour and one accent. Clamp every local colour into it by moving toward the mask's subjective neutral.
6. **Local colour inside the band.** Each material gets its hue from the vocabulary, then its lit and shadow steps are
   placed at the planned values of its plane, coloured by local x light (lit) and local x fill + bounce (shadow).
   Small value variation inside a band (texture, detail) stays within +-1 ramp step (Speed, Hawthorne: big spots first).
7. **Shadow shapes.** Form shadows from the light direction (core shadow, the darkest strip of the form shadow next to
   the terminator, then reflected light); cast shadows from the sun vector (length h / tan(alt)), with occlusion
   darks where things touch.
8. **Edges.** Apply the edge plan: hard at focal and contact, soft in shadow and distance, lost in fog and where the
   value plan says two shapes merge.
9. **Accents last.** Highlights, practical-light glows, rim lights, saturated accent colours, reflections of light
   sources. Count them against the budget.
10. **Measure** (section 4) and only then palette-snap (pixel) or apply the medium.

---------------------------------------------------------------------------------------------------------------------

## 3. The rules, by topic

### 3.1 Value

- **V1 Number of values.** A picture reads from 2 values (notan), is designed in 3-5 (Dow notan, Carlson, Speed,
  Bucci/Proko value groups), and rendered with more only inside each group. Rule: after squint, 1D k-means on L* gives
  3-5 groups with gaps >= 10 L* between neighbouring group centres; no group under 5% of the area except the accent
  group (lightest light or darkest dark, 1-8% of the area). Source: Dow, Composition (1899, PD, notan chapter, from
  memory); Proko "Designing Value Groups" (oceans and lakes: big connected shapes of one family with medium shapes of
  the other inside, https://www.proko.com/course-lesson/project-designing-value-groups); Gurney smog post.
- **V2 Unequal families.** One family dominates: 55-75% of the area light (high key, day) or dark (low key, night,
  interiors at night, storm). 50/50 splits read as indecisive. Source: Dow "unequal measure" (from memory); Bucci's
  value-grouping videos (from memory).
- **V3 Notan gap.** The squinted Otsu split must separate families by >= 25 L* (day), >= 20 (night, storm, interior
  lamp), >= 12 only for fog by design (fog is a compressed key on purpose but needs its few foreground darks, V7).
- **V4 Keys and ranges per condition** (table 3.2). Painters compress nature's range into the medium's (Speed, The
  Practice and Science of Drawing, 1913, PD, the chapter on tone values, from memory): decide which end to keep. Low
  key: keep the separations in the darks (shadow families L* 5-25 split into 3 steps) and let lights be few. High key:
  the opposite.
- **V5 Two families (light, shadow).** Light family = surfaces facing the key light: lit plane, halftones down to the
  terminator. Shadow family = form shadow (beyond the terminator), core shadow (darkest, just past the terminator),
  reflected light (lighter, but < the darkest halftone), cast shadows, occlusion (contact) darks. Rule: max(L shadow
  family) < min(L light family) on each material. Typical spacing in direct sun: lit plane to shadow 30-45 L* on a
  white or light material, 15-25 on a dark material; in overcast 8-15 (Gurney Color and Light, "light and form"
  chapter, from memory; Proko "Elements of Light and Shadow", https://www.proko.com/course-lesson/elements-of-light-and-shadow;
  Jacobs, Light for the Artist, from memory).
- **V6 Plane order (Carlson's theory of angles).** Value is set by the angle between the plane and the main source
  (the sky): sky lightest, flat ground next, slanting planes next, uprights darkest. Water as a ground plane mirrors
  the sky when calm (close to sky value, slightly darker) and is much darker when rough. Exceptions: snow and pale
  sand on the ground; bright autumn foliage; low sun (uprights facing it can be lighter than the ground; ground falls
  into long shadows); fog (everything converges on the fog value with distance). Sources: Carlson, Guide to Landscape
  Painting (1929); secondary summaries https://bobbiheath.blogspot.com/2019/04/value-planes-in-landscape-carlsons.html,
  https://willkempartschool.com/beginner-landscape-painting-concepts-the-theory-of-angles/,
  https://artistsofutah.org/15Bytes/angles-and-values/. Numbers below (table 3.2) are mine, set so each plane differs
  by >= 8 L*.
- **V7 Darkest dark and lightest light are placed, not found.** Darkest dark: 1-5% of the area, in the foreground or at
  the focal point; lightest light: the source or the lit focal surface, 1-5% of the area, adjacent to a dark (Gurney
  smog secret 3; Sargent study P-R1 in research18). Measure where the darkest 3% and lightest 3% sit.
- **V8 Detail lives in the lights.** In low light and in fog, shadow detail is suppressed (one flat value per shadow
  shape); texture and variation go in the light family (Gurney moonlight strategy 5; smog secret 6). Rule: std of L
  inside the shadow family <= 0.5x the std inside the light family.
- **V9 Relativity (Albers).** A value or colour is judged against its neighbours, not absolutely: a lamp reads bright
  only if its surround is >= 40 L* darker; a "white" shirt in shadow is darker than a lit brown wall. Therefore measure
  contrast locally (subject vs an 8-16 px ring around it), and never set a value from the material alone. Source:
  Albers, Interaction of Color (1963, from memory); Gurney "induced color"
  https://gurneyjourney.blogspot.com/2008/05/induced-color.html.
- **V10 Figure-ground.** The subject's silhouette differs from its surround by >= 15 L* along >= 60% of its contour
  (or by a strong hue/chroma contrast when values must match, e.g. fog). w16_29 (bear) fails: bear L* ~14 on water and
  ground ~12-20.

### 3.2 Light families: one key table per condition

Numbers are L* targets for the planned light-family value of each plane at mid depth (atmosphere then moves far planes
toward the air value). "C max" is the chroma ceiling for big masses; accents may exceed it. Hues are OKLab-ish
descriptions. Sources per row in the notes under the table; numbers are my synthesis.

| condition | key / median L* | range p2..p98 | sky | ground | slant | upright | light colour | shadow colour | big-mass C max | edges |
|---|---|---|---|---|---|---|---|---|---|---|
| clear day, sun 35-60 deg | mid-high 55-70 | >= 75 | 65-85 (zenith darker, horizon lighter) | 55-70 | 45-60 | 25-45 | near white, slight warm (b* +5..+10) | sky blue tint, b* -5..-15 vs lit | 40 | crisp cast shadows near casters |
| overcast | mid 50-65 | 50-65 | 75-90, lightest, flat | 45-60 | 38-50 | 25-40 | neutral cool grey | almost no cast shadow; occlusion darks 10-15 below | 45 (local colours look richest) | soft everywhere, firm only at contacts |
| golden hour, sun 5-15 deg behind viewer | mid 45-60 | >= 70 | 60-85, warm near horizon | 35-55 (much in long shadow) | 45-65 sun-facing | 45-70 sun-facing, 20-35 away | orange-gold b* +25..+40, a* +5..+15 | violet-blue | 50 | long shadows, h / tan(alt) = 4-11 h |
| sunset, facing the sun (backlit) | low-mid 30-50 | >= 80 | 80-98 near the sun, 30-55 overhead | 15-35 except a sky-mirroring band (water, wet sand) | 15-30 | 8-25, silhouettes | orange/red rim 1 px | the land is the shadow family: warm-dark near the sun, cool at the sides | 55 in sky only, land 25 | silhouettes hard against the sky, interior detail lost |
| blue hour / dusk | low 25-40 | 60-80 | 35-65 at horizon, 15-35 zenith; lightest plane | 10-25 | 10-25 | 8-20 | practical lights warm L* 80-95 | blue-violet | 25 (practicals 60) | soft, silhouettes firm |
| moonlit night | low but "relatively high" 20-35 | 50-75 | 15-40, lighter at horizon and round the moon; lighter than land | 10-25 (snow 40-65) | 10-22 | 6-18 | moon: pale warm-grey disc, the light it gives low-chroma blue-green | darker same hue, no detail | 20 (practicals 60) | soft, low detail, lit tops firm |
| fog | high 65-80 | 30-60 (foreground darks only) | = fog value 70-85 | converges on fog value with depth | converges | near: 20-40, mid: 50-65, far: lost | neutral or slightly warm grey | same as light, only darker by depth | 10 beyond the first plane | lost beyond mid distance |
| storm | low 25-45 | 55-80 | 20-45 heavy, lighter at a break | <= sky + 10 unless a sun break is drawn | 15-35 | 10-30 | cold grey, or a single sun shaft | blue-grey | 15 | soft sky, hard only at the accent |
| snow, clear day | high 70-85 | >= 75 | 65-85 | lit snow 85-96 (may beat sky) | 75-90 | 15-35 (trees, cabins) | warm white | snow shadows 60-75, blue (b* -10..-25) | snow 15, sky 35 | hard cast shadows on snow |
| snow at night | low-mid 25-45 | >= 65 | 10-35 | snow 40-65, lighter than the sky | 35-55 | 5-20 | moon low-chroma; windows warm 80-95 | snow shadows blue 25-40 | 25 (windows 60) | firm silhouettes |
| rain / wet (day) | mid 40-55 | 55-70 | 60-75 grey | wet: local -10..-20 L*, plus sky mirror | slant -10 | uprights -5 | grey | grey-blue | 25 | soft, vertical reflection streaks |
| city at night in rain | low 15-35 | >= 75 | 15-30 (city glow at horizon +10) | street = mirror: dark plus bright vertical streaks below every light | - | facades 8-20 | windows and lamps warm L* 80-95, signs saturated | blue-violet | 30 (lights 70) | streak reflections soft at their ends |
| interior, lamp / fire / candle at night | low 15-35 | >= 80 | window 10-30 (moon blue) | floor pool by falloff | - | walls by falloff 8-50 | warm b* +25..+45 | warm dark (not blue) unless a moonlit window fills | 40 near the source, 15 far | hard near the source, soft far |
| interior, daylight window | mid 45-60 | >= 70 | window 85-98 lightest | floor patch 70-90 under the window, rest 30-50 | - | wall with the window darkest near it (contre-jour) | cool-neutral | warm bounce from floor | 35 | firm at window edges |

Notes and sources for the rows:
- Clear day sky gradient: zenith deeper and more saturated, lighter and less saturated toward the horizon, lighter
  toward the sun (Gurney Color and Light, "sky" chapters, from memory; physical Rayleigh scattering).
- Overcast: shadows almost vanish, local colour is strongest, form comes from occlusion (Gurney Color and Light,
  "overcast light", from memory; Carlson's plane order holds most cleanly under overcast).
- Golden hour and sunset: light warmer and weaker because it crosses more atmosphere; shadows facing away read bluish;
  rich blue overhead to soft yellow / dull red at the horizon; after sunset the ground under the glow goes dark and
  cool; a grey band (the earth's shadow) rises opposite the sun; higher clouds stay whiter
  (https://gurneyjourney.blogspot.com/2008/01/golden-hour.html). Shadow length h / tan(alt) is geometry.
- Moonlight: about 400,000x weaker than sunlight; the moon's light is not physically blue (slightly redder than
  sunlight); the blue look is perceptual; rods see no colour and lose detail; Purkinje shift makes blue-greens lighter
  and reds go black (red roses look black) (https://gurneyjourney.blogspot.com/2008/01/is-moonlight-blue.html).
  Painting strategy: warm torch vs cool blue-green moonlight; low chroma in the moonlight; a slight warm halo round the
  moon and edge-lit clouds next to it; key relatively high; no detail in shadows, texture in lights; value steps back
  gradually, lightening with distance
  (https://gurneyjourney.blogspot.com/2015/10/strategies-for-evoking-moonlight.html).
- Fog / smog: face into the light; two value families (light: sky and highlights; dark: everything else); darkest dark
  only in a few small foreground spots; raise the darks; darks warm near the sun, cooler toward the edges; no detail in
  dark silhouettes (https://gurneyjourney.blogspot.com/2019/02/painting-smog-six-secrets-for-creating.html).
- Veil law: Koschmieder 1924; contrast decays as exp(-b d)
  (https://glossary.ametsoc.org/wiki/Airlight_formula, https://en.wikipedia.org/wiki/Visibility). Gurney asks whether
  the value change with distance is linear, geometric or logarithmic and answers with veils
  (https://jamesgurney.substack.com/p/atmospheric-value-and-distance, paywalled; the veil model is the geometric one).
- Aerial perspective: contrast, chroma and detail fall, hue cools with distance; strongest in humid air; dusk and
  dawn can reverse the hue shift (distance warms toward the glow)
  (https://eclecticlight.co/2015/04/23/making-space-4-aerial-perspective/).

### 3.3 Light sources and effects (rules a renderer can execute)

- **L1 Sun vector.** Altitude alt and azimuth az per key (table 3.2). Cast shadow direction = away from the sun's
  azimuth projected on the ground; length = h / tan(alt). For a sun in frame (backlit) shadows run toward the viewer;
  for a sun behind the viewer they run away into the picture. w16_19 (beach sunset): the sun is in frame on the
  horizon, yet the palm shadows run sideways and the sand is lit as if front-lit (L* 67-69, the lightest large mass).
- **L2 Form shadow structure.** On a curved form, from light to dark: highlight (1-3% of the form, near the light
  side, colour of the light), lit plane, halftone, terminator, core shadow (darkest strip, 10-20% of the shadow width),
  reflected light (lighter, takes the bounce colour), occlusion dark at the contact. Pixel: at 32 px subject height use
  lit / mid / shadow / core-or-outline (4 steps); 16 px: 3 steps (Saint11-style shading stages; pixnote shading guide
  https://pixnote.net/en/learn/shading says 2 stages at 16x16, 3 at 32x32).
- **L3 Cast shadow value and colour.** On a sunlit ground: lit ground minus 25-35 L* (clear), minus 8-15 (hazy),
  absent under overcast. Colour: the fill (sky) colour multiplied into the local colour; under a warm sun on sand:
  violet-blue; on snow: blue. Darkest at the contact (occlusion), lighter and softer with distance from the caster.
- **L4 Penumbra.** Edge width w = distance from caster x angular diameter of the source. Sun 0.53 deg: w = 0.0093 d
  (a 10 m tree's shadow tip blurs ~10 cm, i.e. hard); a lamp shade of 0.3 m at 1 m: w ~ 0.3 d (soft); overcast sky:
  no edge. Pixel: hard (no transition) if w < 1 px; one intermediate step if 1-3 px; 2 steps or a dither band beyond.
- **L5 Point-source falloff (lamp, candle, fire, street lamp, lit window at night).** Irradiance ~ 1/d^2 times the
  cosine of the surface angle. Quantise to rings at r0, 1.41 r0, 2 r0, 2.83 r0 (each one value step, about 8-12 L* in
  low key), r0 = 1.5-3x the source's height for a candle, 3-5x for a lamp, 4-8x for a fireplace. Beyond 3 r0 the
  surface takes the ambient fill (moonlight through the window, or near-black). Surfaces facing away from the source
  (backs of chairs, undersides) are in the shadow family even inside the rings. Uplight from a fire or a candle on the
  table casts shadows UPWARD on walls. The pydraw firelight() pass already uses rings at d < .5 and < 1.0 R (a ratio of
  2, about right) but its strength (warm blend .12-.4) does not darken anything outside: the room keeps its day value.
  Fix: the room is rendered at the dark band first, and the rings ADD light.
- **L6 The light source is the lightest and its colour spreads.** Lampshade / flame / fire core L* 90-100; the
  surfaces it lights take its hue (b* +25..+45 for tungsten / candle / fire); shadows in a single-warm-source room are
  warm-dark (umber), not blue, unless a cool second source fills them (moonlit window). Gurney: warm light plus cool
  shadow is the common case; shadows can be warm when the fill is warm and the sky is blocked
  (https://gurneyjourney.blogspot.ch/2014/09/complementary-shadows.html); cool light plus warm shadow looks artificial
  unless the cool light is from below (https://gurneyjourney.blogspot.com/2008/05/induced-color.html).
- **L7 Glow / bloom.** Around a bright source in a dark key: 1-3 rings of decreasing value in the source's hue, radius
  1.5-3x the source, only on the sky or wall behind (not on opaque things in front). Haze and fog enlarge the halo
  (2-4x). Moon: a slight warm halo (Gurney moonlight strategy 3).
- **L8 Sky as fill.** Every upward-facing surface takes some sky colour (blue on a clear day, grey overcast, deep
  blue at night); downward-facing planes (eaves, chins, under-branches) take the ground bounce colour (warm on sand
  and wood). Source: Guptill on architectural shadows via Gurney
  (https://gurneyjourney.blogspot.com/2019/12/guptill-explains-architectural-shadows.html): vertical surfaces in
  shadow look bluer or violet (sky-filled), downward planes warmer (ground-filled).
- **L9 Wet surfaces and reflections.** A wet surface darkens its local colour (L* -10..-20, chroma up slightly) and
  becomes a partial mirror: under every light source and every bright vertical, a vertical streak whose length is
  2-6x the source's height (longer when the surface is rougher), broken into horizontal dashes, value slightly below
  the source (reflections of lights are a little darker, reflections of darks a little lighter) (Gurney Color and
  Light, "reflections" and "wet streets", from memory). w16_51 (city rain night): the lower half is a uniform field of
  L* 15 noise with no streak under any lit window.
- **L10 Water.** Calm water = sky mirror one step darker; reflections of objects are vertical, upside down, one step
  darker if light, one step lighter if dark; a sun or moon on water makes a vertical glitter path centred under it,
  widening toward the viewer. Wind-roughened water is darker and loses the mirror. w16_15 (lake sunrise) has a
  glitter column but no sun drawn above it (the source is off-frame high: the path should then be absent or point to
  the source's azimuth).
- **L11 Snow.** Lit snow is the lightest ground there is (85-96) and takes the light colour (pink-orange at sunset);
  snow shadows take the sky colour (blue) at L* 60-75 by day; snow keeps the land lighter than the sky at night;
  shadows on snow are sharp near the caster. Snow on roofs is the lightest thing on a house. At night, windows
  throw warm patches on the snow (L5 rings, flattened by perspective 0.3-0.45).
- **L12 Subsurface and transmitted light.** Backlit leaves, petals, grass blades, ears and thin fabric glow with
  HIGHER chroma and a warmer hue than when front-lit (leaves: yellow-green, ears: red). In a backlit sunset scene,
  rim the tops of grass and fur with 1 px warm light. Source: Gurney Color and Light, "translucency / subsurface"
  (from memory).
- **L13 Occlusion.** Where two surfaces meet (a vase on a table, a cabin on snow, a figure's feet), a thin contact dark
  1-3 px, darker than any cast shadow. Under overcast and in fog it is the main shadow (Gurney Color and Light,
  "occlusion shadows", from memory).
- **L14 Rainbow geometry.** A primary bow is a circle of radius 42 deg (red outside, violet inside at ~40 deg) centred
  on the antisolar point, so the sun is BEHIND the viewer and never in the same picture as the bow; the sky inside the
  bow is brighter than outside; a secondary bow at ~51 deg has reversed colours and a darker band (Alexander's band)
  between them; a rainbow needs sun on the viewer and rain in front, so the land is sunlit while the sky behind the
  bow is a dark rain cloud (the bow is most vivid against dark sky). Sources:
  https://en.wikipedia.org/wiki/Alexander%27s_band, https://glossary.ametsoc.org/wiki/Alexander%27s_dark_band,
  https://cloudatlas.wmo.int/en/primary-rainbow.html. w16_55 draws the sun in the same sky as the bow and a clear
  blue sky behind it.
- **L15 Lighthouse and beams.** A beam is visible only in haze, rain or fog; it is a wedge of raised value (+10..+25
  L*) whose edges soften with distance; in a storm the lighthouse lamp is the lightest spot and the focal point.
  (Physical: scattering; from memory.)
- **L16 Storm.** Heavy, low cloud = dark sky (L* 20-45), the land under it gets less light than the sky shows, so the
  ground is at or below the sky's value; drama comes from one break (a shaft of sun, a lit wave crest, a beacon) that
  holds the lightest light of the picture.

### 3.4 Colour

- **C1 Local colour x light colour.** Compute colours as albedo x irradiance in linear RGB: lit = albedo x (E_key
  x cos + E_fill), shadow = albedo x (E_fill x ao + E_bounce). E_key and E_fill come from table 3.2. This one rule
  makes a green meadow olive-gold at sunset and blue-grey at night without per-scene hand grading. (Gurney Color and
  Light, "local colour" and "colour of the light", from memory; standard rendering.)
- **C2 Warm light / cool shadow, and its exceptions.** Default: the light family is warmer than the shadow family by
  b* 8-25 outdoors in sun. Exceptions: (a) a warm bounce fills the shadow (sand, brick, firelit room): shadows warm;
  (b) cool light sources (moon, overcast, north window, fluorescent, screens): light cooler, shadows relatively warm
  (neutral-brown); (c) cool light from below looks artificial (use only for eerie). Measured warm_split (b* of the
  lightest quarter minus the darkest quarter): sunny day renders w16_9, 21, 43, 55 are strongly NEGATIVE (-25 to -40),
  because the lights are sky blue and the darks are yellow-green grass: there is no warm-light/cool-shadow structure,
  the split comes from local colours only.
- **C3 Saturation hierarchy.** (Gurney Color and Light, "colour accents" and "saturation" chapters, from memory;
  Hawthorne on painting: colour is relations of big spots, from memory; Sargent study P-R9.) Order: accent (focal point,
  light source, 1-5% area, C* 50-80) > the lit side of the subject (C* 30-55) > foreground ground and props (20-40) >
  middle distance (10-30) > far distance and sky near the horizon (5-20). Chroma peaks in the halftone next to the
  terminator, not in the highlight (highlight desaturates toward the light colour) and not in the core shadow. Under
  overcast, chroma of big masses can rise (no glare); at night it falls to C* <= 20 except at practical lights.
- **C4 Gamut masking.** Choose one polygon in the a*/b* plane per picture (triangle, complementary pair with a narrow
  waist, mood + one accent); all big-mass colours lie inside; the accent may lie outside only on 1-5% of the area.
  Shapes carry moods: equilateral "atmospheric triad" moody; shifted triad (the neutral moves toward the dominant hue);
  complementary (opposed forces, fire and ice: lamp and moonlight); mood + accent; one-sided gamut (strange, brilliant).
  Sources: https://gurneyjourney.blogspot.com/2008/02/shapes-of-color-schemes.html,
  https://gurneyjourney.blogspot.com/2022/05/color-wheel-masking-basics.html, Krita docs
  https://docs.krita.org/user_manual/gamut_masks.html. Measured a*b* hull area (colours with >= 0.1% of pixels): sunny
  outdoor renders mostly 4,000-8,200 (w16_16, w16_17: 2,400-2,600); best looking renders w16_45 (sunset lake), w16_37 (roses), w16_36 (fruit bowl) are
  600-3,300. A daylight scene can be 3,000-5,000 but must still have a mask.
- **C5 Colour keys per time and weather (colour script).** Keep a short table of light/fill/bounce hue triples per
  condition (table 3.2 columns) and per mood (pydraw mood.py already has warm / sat / tint / con / bright): the colour
  script is the PLAN, written before rendering and visible in the trace. Pixar's practice: a colour script maps colour
  per sequence to the story; colour keys per shot set warmth/coolness; lighting is applied after animation to the keys
  (MoMA Eggleston interview https://www.moma.org/interactives/redstudio/interviews/behind/content/eggleston/assets/transcripts.php;
  fxguide on Inside Out https://www.fxguide.com/?p=183623).
- **C6 Zorn palette as a limited gamut** (yellow ochre, vermilion/cadmium red, ivory black, white; black acts as the
  blue). For portraits and warm interiors: the mask is a narrow warm wedge with a desaturated cool side. (From memory;
  widely documented.)
- **C7 Relativity of colour.** The same grey looks blue next to orange; a warm lamp makes a neutral room read blue by
  induction. Use it: to make moonlight read blue you need less blue if there is a warm practical (Gurney is-moonlight-
  blue post; induced colour post; Albers). Rule: night scenes with practicals: moonlit areas C* <= 15 at hue 220-250,
  practical light C* 50-70 at hue 60-80; the contrast does the rest.
- **C8 Sky colour.** Clear: zenith hue ~250, C* 35-45, L* 55-65; horizon L* 80-90, C* 10-20; near the sun lighter and
  warmer. Sunset: horizon near the sun orange to yellow L* 80-95; away from the sun pink band (belt of Venus) over a
  grey-blue earth-shadow band; zenith blue. Night: zenith L* 5-15 navy, horizon 15-35, lighter round the moon.
  Clouds: lit tops take the light colour, undersides the ground bounce or the sky colour; higher clouds whiter at
  sunset (Gurney golden-hour post).
- **C9 Atmosphere colour.** Distance drifts toward the air colour: clear day blue-grey (hue ~240, low chroma); haze
  warm grey toward the sun, cool grey away; at dusk/dawn toward the glow (warm); fog toward neutral light grey; night
  toward navy. Implement as the veil law on linear RGB with the air colour of the key.

### 3.5 Edges

- **E1 Four grades** (Schmid, Alla Prima, chapter on edges, from memory; widely taught as "lost and found"
  https://sculptorinlight.blogspot.com/2023/10/richard-schmids-advice-on-painting-alla.html): hard (abrupt, high
  contrast), firm (abrupt, lower contrast or 1-step), soft (gradual), lost (no visible boundary: same value).
- **E2 Where each goes.** Hard: focal point (the one place with maximum value contrast and maximum sharpness), cast
  shadows near the caster, silhouettes against a light sky in backlight, light sources against dark. Firm: the
  subject's other contours, lit planes meeting shadow on angular forms (boxes, buildings). Soft: terminators on round
  forms, cast shadows far from the caster, everything in the shadow family, far distance, fog. Lost: where the value
  plan merges two shapes (a dark coat into a dark background, a far hill into fog), typically 10-30% of a subject's
  contour in painted styles, 0-10% in pixel and anime.
- **E3 Edge budget.** The 3-4 hardest edge clusters within the focal quarter of the frame (research18 C6, P-R5).
  Elsewhere, reduce contrast or add a transition step. Repeated hard textures (checker floors, tile grids, brick
  patterns) are a violation when they compete with the subject: w16_3 (chef) and w16_34 (bakery) floors carry more hard
  edges than the subject. Fix: compress the texture to 1 ramp step within the floor's band and fade it with distance.
- **E4 Pixel translation.** See E1: hard = a step of >= 2 ramp steps with no intermediate pixel; firm = one ramp step;
  soft = an intermediate ramp step placed as a 1 px band or broken cluster along the edge (selective anti-aliasing),
  or a 2 px checker dither between two neighbouring steps of the same ramp (only for big gradients: skies, glows);
  lost = the same colour across the boundary. Outlines: a selective outline (outline colour = the darker neighbour's
  shadow step, not black) on the lit side, the cool near-black only on the shadow side (sel-out; Saint11 / Pedro
  Medeiros pixel tutorials, https://saint11.org/pixel_articles, from memory).

### 3.6 Pixel-art colour practice (our default style)

- **P1 Ramps.** Slynyrd builds 9-swatch ramps with +20 deg hue shift per step ("about as high as I go"); brightness
  rises with steps that shrink near the top and never starts at 0 unless black is wanted; saturation peaks in the middle
  and never reaches 0 or 100, with bigger steps at the ends; 8 ramps 45 deg apart plus desaturated copies make a
  128-colour master palette, from which small palettes are pulled
  (https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes). For a scene: 3-5 steps per material, hue
  shift 10-20 deg/step; research18 X2 measured +8 to +18 on a CC0 portrait.
- **P2 Shift toward the light, not toward yellow.** The direction of the hue shift is the key's light colour for the
  lit steps and the fill colour for the shadow steps. Under warm light: lit toward yellow-orange, shadows toward
  blue-violet. Under moonlight or overcast: lit toward cyan-grey, shadows toward violet-navy. Under a lamp: lit toward
  orange, shadows toward red-brown. pydraw/ramps.py already has a per-time light-temperature table (its "warm target
  / cool target / max hue turn" rows) and turns night lit steps off (r3): good; extend the table to all keys of 3.2
  and drive it from the key record, not from time words alone.
- **P3 Palette size.** 16-32 colours for a 128-256 px scene (common Lospec scene palettes: PICO-8 16, DB16, DB32,
  Endesga 32, AAP-64 64 for larger work; https://lospec.com/palette-list). Our renders: 32-58 colours (ncol default
  48). Shared ends: one cool near-black (outlines, deepest shadows), one warm near-white (highlights, light sources).
- **P4 Pixel light effects.** Light pools and glows as 2-4 flat rings with dithered borders (1-2 px checker) rather
  than smooth gradients; rim light as a 1 px line of the light colour on the sun-facing contour; reflections as
  horizontal dashes in vertical columns; rain as 1 px diagonal streaks at 1 step above the background (not white).
- **P5 Value first in pixel too.** Research18 X3: filling the dark masses first and lighting only the planned shapes
  took exact agreement .11 -> .53. The same order applies to whole scenes: dark band first, light family painted in.
- **P6 Night pixel scenes** keep 3 sky steps (zenith, mid, horizon glow) and 3 land steps; stars 1 px at L* 70-90,
  sparse (0.1-0.3% of sky pixels), fewer near the moon and near the horizon glow.

---------------------------------------------------------------------------------------------------------------------

## 4. Measurement recipes (model-free critic)

All on L*a*b* (skimage rgb2lab), image W x H. "squint" = gaussian_filter(L, W/40). Where pydraw has its id buffer
(cv.ids / I, layer and plane tags), use it for plane masks; otherwise the row-band fallbacks below.

| # | name | how | pass band (default; table 3.2 overrides per condition) |
|---|---|---|---|
| M1 | key and range | p2, p25, p50, p75, p98 of L | median and p2..p98 as table 3.2 |
| M2 | value groups | squint, 1D k-means k = 2..6 on L, stop when SSE drop < 6% of total variance | 3-5 groups; neighbouring centres >= 10 apart |
| M3 | notan | Otsu threshold on squint; dark share, gap = mean(light) - mean(dark), between-class ratio | dark share 25-45% (high key) or 55-75% (low key); gap >= 25 day, >= 20 night |
| M4 | plane order | mean lit-family L per plane mask (sky, ground, slant, upright) from the id buffer; fallback: sky = rows above the horizon, ground = bottom 15% rows | the condition's order (V6) with >= 8 L* between planes; flag inversions without a declared exception |
| M5 | families per material | per object/material mask: split by the renderer's own lit/shadow tag, or by Otsu on L | max(shadow) < min(lit) on >= 90% of materials; lit-shadow difference per table (V5) |
| M6 | darkest / lightest placement | centroid and spread of the darkest 3% and lightest 3% | both within the focal quarter or (darkest) the foreground band; each 1-5% area as connected blobs, not scattered |
| M7 | saturation hierarchy | share of C* > 45; mean C* per depth band (fg / mid / far) and of the subject mask vs the rest | share <= 0.15; C fg > mid > far; subject C >= 1.3x background |
| M8 | warm/cool split | b* of top-25% L minus b* of bottom-25% L; better per material: b*(lit) - b*(shadow) | outdoors sun: per-material split +8..+25; lamp-lit interior: lit b* >= +20 on walls/floor within 2 r0 |
| M9 | gamut | convex hull area in a*b* of colours with >= 0.1% of pixels; also the share of pixels outside the planned mask polygon | big masses inside the mask; outside <= 5% |
| M10 | light falloff | for each practical light: mean L of non-source surfaces in rings r0..3r0; fit slope of L vs log d | monotone decrease, >= 25 L* between ring 1 and beyond 3 r0 |
| M11 | atmosphere | per depth layer: contrast (p95 - p5 of L) and mean C* | contrast and chroma decrease with depth; fog: far layer contrast <= 10 |
| M12 | edge hardness map | per pixel: L step across the boundary (central difference) and transition width (distance between 10% and 90% of the step along the gradient); classes hard / firm / soft / lost | hard-edge clusters (step >= 25, width <= 1 px) counted; top 4 by length x step inside the focal quarter |
| M13 | figure-ground | for the subject mask: mean |L inside ring 2 px in - L ring 4-12 px out| along the contour; share of contour with |dL| >= 15 | share >= 0.6, or a hue contrast >= 60 deg at C* >= 25 |
| M14 | light-source consistency | from the id buffer, the brightest source object; the brightest non-source surfaces must be nearest to it and face it; for outdoor sun: lit planes facing the sun vector | brightest 3% non-source pixels within 2 r0 of the source (interiors) |
| M15 | shadow-detail ratio | std of L inside the shadow family vs inside the light family | <= 0.5 (night, fog, backlit) |
| M16 | rainbow / sun geometry | if a rainbow is drawn: no sun disc in frame; sky inside the bow lighter than outside by >= 5 L* | hard rule |

Baseline numbers (current w16 renders, full table in the diagnosis below): median L 12-82; range p2..p98 25-90; notan
gap 9-50; C*>45 share 0-0.79; warm split -40..+78; colours 32-58 for pixel renders (several still-life/interior
renders hold 300-1,400 colours, i.e. they bypass the pixel palette); a*b* hull 270-8,200.

---------------------------------------------------------------------------------------------------------------------

## 5. Per-render diagnosis (measured + looked at)

Columns: L med / p2..p98, notan gap, C*>45 share, warm split, then what breaks which rule and the fix in pydraw terms.
Row profiles are mean L* of 10 horizontal bands, top to bottom.

| render (prompt) | numbers | what breaks | fix in pydraw terms |
|---|---|---|---|
| w16_7 cozy cabin in a snowy forest at night | 24.6 / 3..89, gap 31, hiC .05, split +12 | Good darks and warm windows (lightest light correct). The cabin wall and roof read mid grey (L* 29-41) as if lit by an ambient day light; no warm window patches on the snow (L11, L5); the sky is black (L* 5-9) with no horizon glow, so tree silhouettes vanish into it (V6 night: sky lighter than uprights); snow is 34-48, darker than it should be against the cabin. | Key "snow at night": sky 10-35 with a 3-step glow toward the horizon, snow 40-65, cabin walls 8-20 (shadow family, moonlit roof snow 50-65), window rings on snow from formlight.window_patches with stronger first ring (+20 L*). |
| w16_24 owl perched on a branch at night | 19.5 / 6..42, gap 12, hiC .00, split +29 | Sky L* 10 darker than the grass 20-25 (V6 inverted at night); grass keeps a daytime green hue at full ramp detail (V8: detail should drop in the dark); notan gap 12 (V3); the owl's eyes are the only light. | Night key: sky 15-35 lighter than land; grass C* <= 15, hue toward blue-green, one flat value per clump; moonlit rim on the owl's top and the branch top (1 px). |
| w16_33 bedroom at night lit by a bedside lamp | 41.1 / 5..86, gap 20, split +26 | The lamp does not light the room: walls stay cool grey (b* -3..-7) at L* 35-43 even in the far corners (4x4 grid), the only warm zone is the table (L6, L5, M10). No bed. Wall value is the same next to the lamp and in the corners. | Render the room in the dark band (walls 8-20), add lamp rings (r0 = 3-5x shade height) with tungsten colour, light above and below the shade (two cones), floor pool, moonlit window as the cool counter-light; atmos.night_room's fl_room falloff should multiply down, not only add warmth. |
| w16_30 cozy living room with a fireplace | 38.8 / 9..82, gap 14, split +28 | Same failure: the room is uniformly L* 30-41, the top-left wall is lighter (41) than the floor next to the fire; the fire is a bright hole in a day-lit room (L5, M10); notan gap 14. Night window fine. | Dark band first; fire rings on the floor (flattened .42 like firelight()), uplight on the chimney breast and walls, mantel underside lit, everything beyond 3 r0 at L* <= 20; warm-dark shadows (umber), not grey. |
| w16_51 city street in the rain at night | 16.5 / 13..55, gap 12, hiC .13, split -16 | Lower half is uniform noise at L* 15 (4x4 grid: 15 everywhere): a wet street with no reflections (L9); no value groups (69% of pixels in one band); rain pixels as broken coloured noise; lit windows are the only lights and are evenly spread (no focal point, E3). | Street = mirror: copy each lit window / lamp as a vertical streak (2-6x its height, dashed, one step darker) below it; street base L* 10-15 navy; lamp posts with ring pools; rain as sparse 1 px streaks one step above the background; one focal light cluster. |
| w16_52 lighthouse in a storm | 42.0 / 13..65, gap 30, hiC .01, split +24 | Sand L* 57-60 is the lightest big mass, under a sky of 21-38: an unexplained Carlson inversion (L16); no beam, no lamp: the lighthouse lamp should be the lightest light (L15); red/white tower at full chroma is the accent (good). | Storm key: ground <= sky + 10 (sand 25-40, wet, with sky mirror), a beam wedge in the rain (+15 L*), lamp L* 95, maybe one lit wave crest; keep the tower stripes. |
| w16_54 foggy morning on a farm | 73.2 / 25..79, gap 22, hiC .00, split -8 | The fog key is right (high, low chroma) but the farm is missing: every object is lost at the same veil, nothing sits on the near plane (V7: darkest darks in a few foreground spots; Gurney smog 2-3); the near grass strip is the only dark and it is a comb of identical tufts. | Veil law by depth: place the barn / fence / a cow on the near or middle plane at veil 0.2-0.4 (L* 35-55), far trees at 0.7-0.9, the rest lost; one small near dark (fence post) at L* 20-30. |
| w16_53 full moon over a quiet village | 34.0 / 18..86, gap 46, hiC .00, split +11 | Strong notan; but the moon disc is huge (about 25% of the width) and grey with dark craters at a value close to the sky ring, so the lightest light is a big flat grey (V7: lightest light small and adjacent to dark); grass green at 25-38 has daytime hue. Moonlight reads correct on roofs. | Moon disc 6-10% of width, L* 90-98, faint warm halo (L7), craters 1 step only; grass C* <= 15 blue-green; moonlit roof tops one step lighter than walls. |
| w16_50 cottage in the woods on a snowy night | 27.8 / 6..67, gap 35, split -9 | Best night render: sky dark, snow lighter (L* 45-54), windows warm. Missing: window light on the snow (L11), the "woods" (no trees), and the cottage walls are textured in shadow (V8). | Window patches on snow; a dark tree band (uprights 5-15) behind the cottage against a 3-step sky. |
| w16_19 quiet beach with palm trees at sunset | 71.1 / 33..82, gap 22, hiC .05, split +47 | Sun on the horizon in frame (backlit), but the sand is lit as if the sun were behind the viewer: sand is the lightest big mass (L* 67-69) and palms cast shadows sideways (L1, table "sunset backlit"). Key reads high instead of low-mid. | Backlit sunset key: sand 25-45 warm-dark with a bright wet band mirroring the sky near the water, palms as silhouettes (8-25) with 1 px orange rim, shadows running toward the viewer. |
| w16_0 girl walking her dog in the park | 43.9 / 10..79, gap 20, hiC .49, split +54 | Sunset sky that the prompt did not ask for, over noon-green grass at full chroma and front-lit figures (rule 1, C1); half the picture at C*>45 (C3). | Default clear-day key, or if a warm mood is wanted a golden-hour key applied to grass (olive-gold, long shadows) and figures (warm rim). |
| w16_2 horse galloping across a field | 41.6 / 4..69, gap 19, hiC .40, split +43 | Same mixed families: sunset sky, the horse lit from the front-left like noon, grass saturated green (rule 1). | Same as w16_0; backlit option: the horse as a dark silhouette with a rim, the field in long shadow. |
| w16_11 knight in shining armor standing proudly | 41.6 / 11..78, gap 24, hiC .79, split +78 | 79% of pixels above C* 45: no saturation hierarchy at all (C3); sun in frame behind the knight but the knight is front-lit (L1); "shining" armour is mid grey with no highlight of the sun's colour. | Backlit golden key: knight in the shadow family with orange rim and one hot specular per plate, sky chroma ceiling 55 near the sun only, grass C* <= 30 olive. |
| w16_55 rainbow over a green valley after the rain | 57.4 / 34..96, gap 17, hiC .51, split -26 | Sun disc in the same sky as the rainbow (L14, M16: impossible); the bow sits on a clear blue sky (needs a dark rain cloud behind it, lighter sky inside the bow); saturated field (C3); "after the rain" with no wet sheen or clearing clouds. | Sun out of frame behind the viewer (land sunlit), dark grey-blue cloud mass behind the bow, sky inside the arc +5..+10 L*, puddles mirroring the bright sky (already partly there). |
| w16_15 mountain lake at sunrise | 50.9 / 31..84, gap 18, hiC .01, split -2 | Harmonious gamut (good); but no light direction on the mountains (both faces of each peak are similar), foreground grass at C* 36 saturated green, glitter path with no sun above it (L10); notan gap 18. | Sunrise key: sun-facing mountain faces lit warm (50-65), shadow faces cool violet (35-45), alpenglow on peaks; foreground in shadow, low chroma; glitter path only under the sun's azimuth. |
| w16_20 snowy mountain valley with a wooden cabin | 44.7 / 28..90, gap 41, hiC .43, split +33 | Snow (L* 61-87) correctly lighter than the sky, but the sky is a saturated sunset (C* 65) that nobody asked for while the snow takes almost none of its colour, and the cabin's shadow side is barely darker than its lit side (V5). | One key: if sunset, snow lit pink-orange with violet shadows and the cabin's sun side warm; else clear-day snow key. Cabin shadow side 15-25 L* below the lit side. |
| w16_22 red fox sitting in the snow | 82.5 / 27..94, gap 33, split -28 | High key and the fox as the only saturated accent: a good saturation hierarchy. Snow is flat (no cast shadow from the fox, no blue shadow) so the fox floats (L3, L11, L13). | Fox cast shadow on snow 60-72 blue, contact dark under the body, a 1-step snow undulation. |
| w16_29 brown bear catching a fish in a river | 12.2 / 5..40, gap 9, hiC .15, split -3 | Night key chosen for a prompt with no time word, and the dark bear sits on dark ground and water (V10 figure-ground share fails, notan gap 9, the worst in the set). | Default day key; at night: rim-light the bear from the moon or water glitter behind it, sky / water lighter than the bear. |
| w16_39 stack of old books and a candle | 15.6 / 2..37, gap 11, split +19 | The candle lights almost nothing: books' faces toward the flame stay dark and the top book is cool blue-black; p98 is only 37 (the flame is tiny), notan gap 11 (L5, L6). | Candle rings r0 = 2x candle height: spines and the table near the flame in the light family (40-65 warm), the far side of the stack in shadow, contact darks; the flame L* 98 with a 2-ring halo. |
| w16_18 pine forest in autumn | 43.1 / 13..74, gap 20, hiC .05 | Autumn colour missing: grey trunks and dull canopy; the light shafts are the brightest thing but light nothing on the trunks (no lit sides). Carlson exception (bright autumn foliage lighter than ground) not used. | Autumn key: warm canopy accents C* 45-60 on the light side, cool trunks in shadow, shafts that brighten the ground patches and the trunk sides they hit. |
| w16_48 knight riding a horse toward a castle (night drawn) | 16.2 / 5..50, gap 13, hiC .01, split +24 | Night again without a prompt word; the knight and horse are dark on a dark ground (V10), grass with daytime hue. Castle windows correctly the lightest. | Same night fixes as w16_24; rim light; or the default day key. |
| w16_17 rolling green hills with a winding river | 58.6 / 31..96, gap 16, hiC .47 | Flat ground plane with no slanting planes (no "rolling hills": V6 needs the slant band); the river is darker and more saturated than the sky it should mirror (L10); field at C* 50-55. | Hills as slanting planes 45-55 with lit and shadow sides from the sun vector; river = sky mirror one step darker, low chroma; field C* <= 35 fading with depth. |
| w16_21 field of wildflowers under a blue sky | 62.5 / 20..96, gap 16, hiC .67 | Ground and sky both at near maximum chroma (C3): flowers cannot be the accent; notan gap 16. | Grass C* 25-35, flowers the only saturated colour; sky zenith 40, horizon 15. |
| w16_3 chef cooking in a kitchen, w16_34 bakery | 53.1 / 5..86 and 55.0 / 7..93; hard_px .08 / .15 | The checker floors hold the most hard edges in the picture (E3), stealing the focal point from the chef and the bread. | Floor tiles one ramp step apart, fading toward the back; hard edges reserved for the subject. |
| w16_36 bowl of fruit, w16_37 roses, w16_45 sunset lake (reference good cases) | 29.4 / 13..73; 19.8 / 4..58; 50.3 / 28..81; hull 600-3,300 | These pass most checks: one light family, a dark ground behind a lit subject, contained gamut, accent chroma only on the subject (w16_45 water and boat share the sky's key). Use them as the internal benchmark for M3, M7, M9. | Keep. Note: still-life renders hold 450-1,400 colours (not palette-snapped). |

---------------------------------------------------------------------------------------------------------------------

## 6. What to try first (ablations in the spirit of research18)

1. Key record + plane values (rule 1, 2): render 8 landscape prompts (w16_0, 2, 11, 15, 17, 19, 20, 55) with the sky and
   ground reading one key; measure M4 and M8 per material before / after.
2. Dark-band-first interiors (rule 4): w16_30, 33, 39 and a candle prompt; measure M10 and M3.
3. Night "relatively high key" (rule 5): w16_7, 24, 48, 50, 53; measure M3, M4 (sky > land), M15.
4. Chroma ceiling per plane (rule 6): w16_9, 10, 13, 21, 40, 43; measure M7 and M9.
5. Veil law with depth layers (rule 8): w16_25, 54 and the misty forest; measure M11.
Each is one decision on or off, as in copy17/18.

---------------------------------------------------------------------------------------------------------------------

## 7. Sources

Verified online in this session:
- James Gurney, "Is Moonlight Blue?" https://gurneyjourney.blogspot.com/2008/01/is-moonlight-blue.html
- James Gurney, "Strategies for Evoking Moonlight" https://gurneyjourney.blogspot.com/2015/10/strategies-for-evoking-moonlight.html
- James Gurney, "Golden Hour" https://gurneyjourney.blogspot.com/2008/01/golden-hour.html
- James Gurney, "Painting Smog: Six Secrets for Creating Atmosphere" https://gurneyjourney.blogspot.com/2019/02/painting-smog-six-secrets-for-creating.html
- James Gurney, "Shapes of Color Schemes" https://gurneyjourney.blogspot.com/2008/02/shapes-of-color-schemes.html
- James Gurney, "Color Wheel Masking Basics" https://gurneyjourney.blogspot.com/2022/05/color-wheel-masking-basics.html
- James Gurney, "Induced Color" https://gurneyjourney.blogspot.com/2008/05/induced-color.html (search summary)
- James Gurney, "Complementary Shadows" https://gurneyjourney.blogspot.ch/2014/09/complementary-shadows.html (search summary)
- James Gurney, "Guptill Explains Architectural Shadows" https://gurneyjourney.blogspot.com/2019/12/guptill-explains-architectural-shadows.html (search summary)
- James Gurney, "Atmospheric Value and Distance" https://jamesgurney.substack.com/p/atmospheric-value-and-distance (paywalled; question only)
- Carlson's theory of angles (secondary): https://bobbiheath.blogspot.com/2019/04/value-planes-in-landscape-carlsons.html,
  https://willkempartschool.com/beginner-landscape-painting-concepts-the-theory-of-angles/, https://artistsofutah.org/15Bytes/angles-and-values/
- Raymond Schlitter (Slynyrd), "Pixelblog 1 - Color Palettes" https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes
- Raymond Schlitter (Slynyrd), "Pixelblog 6 - Light and Shadow" https://www.slynyrd.com/blog/2018/6/15/pixelblog-6-light-and-shadow
- Pixel shading stages: https://pixnote.net/en/learn/shading
- Proko, "Elements of Light and Shadow" https://www.proko.com/course-lesson/elements-of-light-and-shadow ; "Designing Value Groups" https://www.proko.com/course-lesson/project-designing-value-groups
- Krita gamut masks https://docs.krita.org/user_manual/gamut_masks.html
- Pixar colour scripts: MoMA Eggleston interview https://www.moma.org/interactives/redstudio/interviews/behind/content/eggleston/assets/transcripts.php ; fxguide https://www.fxguide.com/?p=183623
- Aerial perspective https://eclecticlight.co/2015/04/23/making-space-4-aerial-perspective/
- Koschmieder / airlight https://glossary.ametsoc.org/wiki/Airlight_formula , https://en.wikipedia.org/wiki/Visibility
- Rainbow and Alexander's band https://en.wikipedia.org/wiki/Alexander%27s_band , https://glossary.ametsoc.org/wiki/Alexander%27s_dark_band , https://cloudatlas.wmo.int/en/primary-rainbow.html
- Schmid edges (secondary) https://sculptorinlight.blogspot.com/2023/10/richard-schmids-advice-on-painting-alla.html
- Lospec palette list https://lospec.com/palette-list

From memory (not verified in this session; treat numbers as mine unless stated):
- James Gurney, Color and Light (2010): light and form, local colour, colour of light, sky light vs sunlight,
  occlusion, reflected light, subsurface, reflections and wet streets, saturation, colour accents.
- John F. Carlson, Carlson's Guide to Landscape Painting (1929; Dover reprint): planes, weather order.
- Richard Schmid, Alla Prima (1998) and Alla Prima II: edges, value, colour.
- Harold Speed, The Practice and Science of Drawing (1913, PD): tone values, mass drawing.
- Arthur Wesley Dow, Composition (1899, PD): notan, unequal measure.
- Josef Albers, Interaction of Color (1963): relativity.
- Ted Seth Jacobs, Light for the Artist (1988): light on form.
- Charles Hawthorne, Hawthorne on Painting (1938): big spots of colour, relations.
- Marco Bucci and Proko on value grouping; Nathan Fowkes on value and colour keys for animation (courses; no text
  verified).
- Zorn palette; Saint11 (Pedro Medeiros) pixel tutorials (https://saint11.org/pixel_articles).

Measurements: study script measure.py (scratchpad, not in pydraw) over out/waves_page/img/w16_0..55.png; no reference
images were downloaded in this lane.
