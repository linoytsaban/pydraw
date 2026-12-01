<!-- wave 17 unit research (web, 2026-12-01) -->
# Who already made good-looking humans from pure code, and how

Scope: prior art for building a convincing person from code only (no weights, no scans, no image
files), and what pydraw (numpy SDF raymarch in pydraw3d + 2D/pixel styles) can copy.

## Reading log (honest)

- READ IN FULL (source code): Inigo Quilez "Selfie Girl" (2020) Image pass, from a GitHub mirror
  (gmanojisaac/selfieGirlWorking/selfie_original.glsl, found via the GitHub code-search API;
  shadertoy.com itself returned HTTP 403 to WebFetch). Its header comments explain the whole model.
- READ IN PART (source code): IQ "Happy Jumping" (2019), Unity port of shadertoy 3lsSzf
  (studentutu/shadertoy-to-unity-URP): body/head/eye map and the lighting block.
- READ IN FULL (article): iquilezles.org/articles/smin; iquilezles.org/articles/raymarchingdf
  (gallery text for Surfer Boy, Selfie Girl, Happy Jumping, Eve, Snail, Arlo, Cell).
- READ (article, page model summary): Daniel Chase Hooper, "Learn Shader Programming with Rick and
  Morty" (first 100k of 109k chars); Raymond Schlitter (SLYNYRD) Pixelblog 17 Human Anatomy;
  tianc377 "Stylized Character Rendering" (Genshin-style face map).
- SEARCH SNIPPETS ONLY: Parke 1974 thesis (TOC + secondary WPI summary), MakeHuman docs, Guilty
  Gear Xrd GDC 2015 (Motomura handout PDF refused connection; snippets from ASW Academy toon-line
  doc + Polycount/Unreal forums), Genshin face SDF threshold maps (tool docs), Bollinger pixel
  spaceships (archive.org blocked), Spore rigblocks (SIGGRAPH 2007 sketch index only), Dreams
  "Learning from Failure" (title only), Dead Cells 3D-to-pixel pipeline (interviews).
- NOT ACCESSED: any YouTube video or transcript (IQ "Painting a Selfie Girl, with Maths",
  "Happy Jumping" 6 h making-of); IQ function2008 4k-characters slides (only the index page);
  Parke's actual parameter tables; Bollinger's own write-up.
- LICENCE WARNING: Selfie Girl's header says the code may not be used in any project or to train
  AI models (educational viewing only); Happy Jumping is CC BY-NC-SA 3.0. pydraw must NOT port
  either. Below I describe structure and ideas only; numbers we use must be our own, derived
  from proportion rules (SLYNYRD/Loomis) and tuned by eye.

## 1. Inigo Quilez, Selfie Girl (2020) - the reference for "a face from about 32 primitives"

What it is: an animated raymarched portrait; the gallery text says "about 32 primitives for the
whole painting", his "second human SDF and first attempt at facial animation". The code comment
lists the build exactly:

- Face = 5 ellipsoids smooth-blended (cranium ellipsoid; jaw ellipsoid whose three radii are
  themselves functions of local y/z via soft-clamps, so one ellipsoid tapers into a chin; cheek
  spheres mirrored; eye-socket ellipsoids CARVED with smooth-max).
- Nose = 1 cone + 3 spheres smooth-unioned, nostrils carved with a small smooth-subtracted sphere;
  the x coordinate is softened (sqrt(x^2+eps)) so the mirror seam on the bridge is smooth.
- Teeth = 1 torus. Lips = 2 quadratic Bezier tubes (lower lip radius tapers with the curve
  parameter so lips thin toward the corners); a mouth hole is an ellipsoid smooth-subtracted.
- Philtrum ("valley under nose") = a short segment capsule smooth-subtracted; a cone links nose to
  upper lip.
- Eyes = plain spheres; eyelids = the SAME sphere slightly inflated, cut by two rotated planes
  whose angle is the blink parameter, then smooth-unioned to the face; eyebags = a thin torus
  smooth-unioned under the eye; eyelashes = an elliptical arc SDF intersected with a radius whose
  length varies with a sine to fake individual lashes.
- Hair = 3 quadratic Bezier curves, each domain-repeated into braids of 3 strands (comment: "6
  braids at once (through domain repetition) with three strands each").
- Neck = capsule/cylinder, shoulders = capsules, hoodie = 1 ellipsoid deformed by two sine waves,
  shelled (onion) and cut by a plane, plus elongated torus section for the collar.

Key techniques worth copying:
- Two symmetric coordinate systems: qos = (|x|, y, z) (sharp mirror) and sos = (smoothabs(x), y,
  z) (soft mirror) so one eye/cheek definition serves both sides with no seam.
- Carving with smooth-max (smax(d, -d2, k)) is as important as adding: sockets, mouth corners,
  philtrum, nostrils are all subtractions with large k (socket k is big, so the brow forms
  "for free" as the rim of the carve).
- Global non-uniform scale tweaks (y/1.04, x*1.04) applied late to nudge the head shape; he admits
  this is hacky but it shows that overall head proportions were tuned last, by eye.
- Modelled TO CAMERA: "her face's shape looks bad from other perspectives". A front/three-quarter
  hero view is enough; we do not need a turnaround-correct head.
- Detail split: map() for marching/shadows, mapD() = map + tiny fbm "pores" displacement used
  ONLY for normals (a 3D normal map). Cheap and correct.
- Eyes are NOT 3D: iris/pupil/limbal ring/highlight are a 2D drawing stamped on the eyeball by
  radius from a pupil centre, plus baked occlusion darkening toward the lids. The eye highlight
  is a painted dot, not a reflection.
- Skin colour is painted procedurally in face space: base mix of two skin tones with warm red
  zones on cheeks and around the mouth (radial smoothsteps), lip mask from the Bezier distance,
  freckles from a hashed grid, eyebrows as 2D Bezier strokes with sine-modulated thickness
  (hair texture), "makeup" as an ellipsoid-distance darkening around the eyes.
- Lighting: "just four lights" - sky ambient (tinted by n.y), key light with soft shadow, a
  fresnel-driven red rim ("sss" term), and a hand-placed bounce from the side. Fake subsurface in
  two places: (a) the diffuse term adds a red lobe that leaks past the terminator
  (red * pow(clamp(w - max(-n.l,0)), 2)), (b) the shadow colour is tinted so penumbrae go red
  (shadow s becomes (s, ~s^2, ~s^2)), and occlusion is tinted the same way. Bounce/occlusion
  signals are "placed and sized by hand", and nose-area subsurface is painted by hand.
- Animation lessons (from comments): eyes must anticipate head turns, blinks are triggered by
  head turns plus random, a small permanent eyelid flutter keeps the eye "alive", the base lid
  pose is slightly lowered. Relevant even for stills: a slightly lowered upper lid reads natural.

Why it looks good: correct proportions + carving creates real planes (brow, cheekbone, philtrum);
painted colour zones and red-shifted terminator do the "skin" work, not geometry.

## 2. IQ Surfer Boy (2018), Eve (2015), Happy Jumping (2019), Snail, Arlo

- Surfer Boy: "first attempt at creating a human face completely procedurally"; "mostly
  ellipsoids, cones and quadratic bezier curves", "modeled to look right from the camera only",
  "simple painted lighting". (gallery text; source not read)
- Eve, Arlo, Snail: characters from smooth-blended ellipsoids and spheres; Snail cited for the
  translucent look. Cell (2013) fakes SSS by measuring thickness inside the volume.
- Happy Jumping (read): body = one ellipsoid squash-and-stretched by the jump parabola (volume
  preserving: sz = 1/sy), oriented along the motion derivative; head = 2 ellipsoids smin; arms,
  legs, ears = "sticks" (capsules with two radii, r1 to r2 taper) smin'd with small k; eyeball =
  sphere smin'd in; mouth = ellipsoid bent by adding 4*x^2 to its y centre (a smile from one
  ellipsoid); belly wrinkles as a sine on the distance. Lighting block = five terms: sun (with
  red-shifted penumbra), sky (sqrt(0.5+0.5 n.y)), ground bounce, back light, and an "sss" term =
  fresnel * sky * (0.25 + 0.75 * sun * shadow). This is the cheapest good skin recipe we saw.
- smin article (read in full): quadratic polynomial smin is IQ's default ("fast, close to
  circular, never overestimates"); k is the blend thickness in world units; a variant returns a
  blend factor for mixing materials (skin-to-lip colour without seams). Warning in the article:
  too much blending makes things blobby. Only exponential and circular-geometric variants are
  order-independent; everything else depends on union order, so fix an order.

pydraw copy: our capsule mannequins fail because they use hard min() and uniform capsules. Copy:
tapered sticks (two radii), quadratic smin with per-joint k, smax carves, mirror via |x|/sabs,
squash/stretch by volume-preserving ellipsoid scale, the 5-term lighting with red penumbra.

## 3. Rick in a 2D shader (Daniel Chase Hooper)

2D SDF character in ~240 lines: round rectangles (head, ear), circles squashed for eyes, a
6-point star for pupils, a rounded star warped for hair, Bezier curves for brow/nose/mouth/
tongue, one parabola tooth repeated with mod(). Outlines = band where |d| < w, drawn in a strict
order with early return; fills via small insets; mirror by abs(x); colours eyedropped from a
reference and tuned by overlaying the reference ("spent a lot of time painstakingly trying
numbers"). Lesson for pydraw 2D/pixel: a recognisable cartoon face is ~12 shapes, outline +
draw order + per-feature curve shape do the work. Our dot faces lack: brow curves, a nose line,
a mouth curve with corners, and lid lines over the eyes.

## 4. Parametric face models (Parke 1974/1982) and MakeHuman

- Parke (Utah thesis 1974, snippets only): a single polygon face driven by two parameter sets,
  conformation (individual structure) and expression; parameters act by interpolation between
  key shapes, scaling, translation and rotation (TOC section names). Secondary summary of the
  sets: expression = pupil dilation, eyelid opening, eyebrow position/arch, gaze, jaw rotation,
  mouth width, mouth expression, upper-lip position, mouth-corner positions; conformation =
  colours (brow, lash, iris, lip), neck length/shape, chin/forehead/cheek/cheekbone shape, eye
  size/separation, nose length and bridge/tip width. Parke: fewer than 10 parameters suffice for
  speech-synced animation. This is exactly the schema pydraw should expose (see architecture).
- MakeHuman (docs snippets): one androgynous base mesh, "targets" = lists of vertex offsets,
  modifiers blend targets, macro modifiers (sex, age, height, weight, muscle, proportions)
  interpolate between key targets (e.g. baby/teen/young/old). For pydraw the analogue is: one
  base SDF person whose primitive centres/radii are functions of a few macro sliders, with
  key settings (child, adult, elder; slim, heavy) interpolated, never separate models.
- Chernoff faces: contrast only - arbitrary data-to-feature mapping, deliberately unrealistic.

## 5. Spore and procedural sprite generators

- Spore (SIGGRAPH 2007 sketch index only): "rigblocks" = player-deformable parts with region
  tags and procedural UV types (box, cylinder, sphere, planar); procedural paint systems; Hecker's
  animation retargeting to unknown morphologies. Did not confirm how the skin mesh was built.
  Takeaway: parts with semantic regions + procedural paint by region, which maps to our
  material-id-per-primitive.
- Bollinger pixel spaceships/sprites (ports' docs only): a hand-authored mask grid with cell types
  (always empty / always body / randomly body-or-border), randomise, mirror, then add an outline
  around filled cells and shade by a brightness gradient. Lesson: randomness only inside a
  designed template; outline and mirror make noise read as a creature. For humans the template
  must be a construction, not noise.

## 6. Pixel-art construction rules (SLYNYRD + tutorial snippets)

- Default 6-head body for pixel art (8-head "ideal" reads too tall); chibi for tiny sprites.
- Face: eyes at half head height; hairline-brow-nose-chin thirds; nose bottom halfway eyes to
  chin; mouth 1/3 to 1/2 below the nose toward the chin; eye gap = one eye width; nose base =
  one eye width; mouth width = pupil distance; ear from brow line to nose bottom; neck width
  1/2 to 2/3 head width.
- Process: gesture line, wireframe, volumes; at small sizes 1-pixel eyes suit 8-16 px
  characters, moving an eye by one pixel changes expression; eyes ~15% darker than skin at tiny
  sizes (one tutorial); 2-3 tones per part; silhouette must read filled black.
- Cluster rules, selective outline (outline darker hue of the fill, lightened on the lit side),
  hand AA: not covered by what I read this wave; known from general pixel-art practice only.

## 7. NPR face rendering from 3D (Guilty Gear Xrd, Genshin-style)

- Guilty Gear Xrd (snippets; handout PDF unreachable): 2-3 tone cel shading where a per-vertex
  colour channel OFFSETS the light threshold (paint "always shadowed" areas, acts like AO);
  normals are hand-controlled because automatic normals do not match the artist's intent; inverted
  hull outlines (enlarged back-faced copy) with vertex-colour line thickness; edge lines where a
  derivative passes a threshold. (Stepped limited animation and per-camera model tweaks I recall
  from the talk but did not re-verify.)
- Genshin-style face shadow (community reconstructions): NdotL on a face makes ugly blotches, so
  shade the face with a painted greyscale threshold map in face UV: compute light angle around
  the head's up axis relative to face forward, map to 0-1, mirror the map when light is from the
  other side, shadow where angle > threshold(uv), smooth edge ~0.1. Also: face normals edited
  (or transferred from a sphere) so the terminator moves smoothly; hair highlight as a fixed
  band; shadow colour map multiplied in shadow (hue-shifted, not black).
- pydraw copy (pure code, no textures): our threshold map can be an analytic function of face
  coordinates (e.g. distance from the nose ridge line and the cheekbone ellipse), and "normal
  editing" = compute shading normals from a SMOOTHER proxy SDF (head ellipsoid blended with the
  true face) while keeping silhouette/edges from the true SDF. Same idea as IQ's mapD split,
  inverted.

## 8. 3D-to-pixel precedent

Dead Cells (interviews): characters modelled/animated in 3D, rendered to sprites with a pixel
art shader by a homebrew tool, letting one artist produce consistent pixel animation. Proves
"one 3D sculpt -> pixel style" is viable commercially; hand-made frames were kept for simple
cases. (Details on AA/toon shader unconfirmed.)

## Proposed architecture for pydraw: "one sculpt, many media"

Principle: a single construction-rule SDF person (pydraw3d) is the only source of human
geometry. Every style (pixel, ink, paint, flat cartoon) is a projection of its G-buffer, never a
separate 2D drawing of a human.

1. Construction skeleton (rules, no art numbers copied): head unit H; 6-head body default
   (chibi 3-4 for small sprites); SLYNYRD face fractions place eye line, nose base, mouth, ears;
   Loomis-style head = cranium ellipsoid + jaw ellipsoid with soft-clamped radii.
2. Parameter schema (Parke split): conformation {head width/height, jaw width, chin, cheekbone,
   eye size/separation, nose length/bridge/tip, lip fullness, neck, age, mass, sex blend} and
   expression {lid opening, brow raise/arch, gaze, jaw open, mouth width, corner up/down}. Macro
   sliders (age, mass) interpolate key settings, MakeHuman-style.
3. Head SDF, target ~25-35 primitives: cranium + jaw ellipsoids; mirrored cheek spheres; socket
   ellipsoids carved with smax (brow emerges); nose = cone + 3 spheres, nostrils carved; lips =
   2 Bezier tubes with tapered radius; philtrum carve; eyeball spheres + lid = inflated eyeball
   cut by 2 planes (blink/lid params); ears = flattened ellipsoid with a carved bowl; hair = shell
   (onion) of an inflated cranium cut by a hairline plane, plus Bezier locks for silhouette.
   sabs mirror for the midline. Material id + blend factor per primitive (skin, lip, eye, hair).
4. Hand SDF (no source here showed good hands; this is my construction proposal): palm =
   rounded box, slightly cupped by bending the domain; 4 fingers = chains of 3 tapered sticks
   (two radii each), lengths from simple ratios, knuckles smin'd with small k so joints read;
   thumb = 3 sticks rooted low on the palm side, rotated out of the palm plane; pose = per-joint
   curl angles (a "fist", "open", "point", "hold" preset table). Hero-render it alone first.
5. Body: tapered sticks for limbs (two radii), torso = 2-3 ellipsoids (rib cage, pelvis) smin'd,
   volume-preserving squash for pose; clothing = onion shells of the body SDF offset and cut.
6. Shading recipe (pure functions): 5-term light (key with red-shifted penumbra, sky by n.y,
   bounce, back, fresnel*sky sss), skin colour zones painted in face space (warm cheeks/nose/
   ears, lip mask), 2D-stamped irises with painted highlight, detail-only normal noise.
7. Style derivation from one G-buffer (depth, normal, material id, face-space uv, object id):
   - toon/anime: analytic face threshold map + smoothed-proxy normals, 2-3 tones, hue-shifted
     shadow, outlines from depth/normal/id discontinuities (no inverted hull needed in a raymarcher).
   - ink: same edges + feature lines drawn directly from the feature curves (lid arcs, lip Bezier,
     brow Bezier, nostril) projected to screen, because those are the lines artists draw.
   - pixel: render at hero size, then downsample with per-cell majority material + quantised
     tones; then RE-DRAW features at target size from projected landmarks (eye = 1-2 px at
     <=16 px heads, brow/mouth as 1 px lines) and apply selective outline. Features must be
     placed by rule, not survive downsampling by luck.
   - flat cartoon (Rick-style): project landmarks and draw 2D SDF features with outlines.

Risks:
- CPU cost: a ~30-primitive smin chain evaluated per ray step in numpy is the bottleneck. Use a
  bounding volume per part (skip primitives whose bound is far, as IQ does with a cylinder),
  march only pixels inside the projected bound, hero render ~256-512 px with few AO samples,
  and cache the G-buffer so every style reuses one march.
- Small sizes: at 16-48 px the sculpt's detail disappears; the landmark re-draw step is
  mandatory, otherwise we get the current dot faces back.
- Uncanny/blobby: too-large smin k melts features (smin article warning); carve with smax and
  keep k per feature small around lips/lids.
- Modelled-to-camera: only front and three-quarter views will look right at first; restrict
  camera yaw for people until profile is tuned.
- Licence: do not port IQ code or constants; derive from rules and tune.

Cheapest path to a first convincing result:
- Head: one 512 px hero render, front three-quarter, fixed camera: cranium + jaw ellipsoids,
  socket carves, cone+spheres nose, two Bezier lips, eyeball + lid-cut, painted iris, the
  5-term light with red penumbra. No hair, no ears ("who needs ears", per IQ). Then a cap-shell
  hair. Judge by side-by-side against the current mannequin head.
- Hand: one 512 px hero of an open hand, palm-facing, 16 tapered sticks + rounded-box palm,
  then a fist preset. Only after both read well, wire them into the body and the style projections.

Sources: iquilezles.org/articles/smin; iquilezles.org/articles/raymarchingdf; GitHub mirrors
gmanojisaac/selfieGirlWorking (selfie_original.glsl) and studentutu/shadertoy-to-unity-URP
(Happy Jumping 3lsSzf); danielchasehooper.com/posts/code-animated-rick; slynyrd.com Pixelblog 17;
tianc377.github.io/posts/StylizedCharacterRendering; web.cs.wpi.edu/~matt/courses/cs563/talks/
face_anim/parametric.html; collections.lib.utah.edu (Parke thesis listing); static.
makehumancommunity.org docs; docswell.com ASW Academy toon-line doc; cs.cmu.edu/~ajw/s2007;
80.lv Dead Cells interview (snippets).
