# Research 21, lane "form": form, light, colour, edges and materials, lesson by lesson

Lane report for research 21 (brief: docs/research21/BRIEF.md). Research 19 (docs/research19/value_light_colour.md,
SYNTHESIS.md) planned values for the WHOLE picture; this lane goes one level down: how one object takes the light
(form shadow, terminator, core, reflected light, occlusion, cast shadow, highlight), how its colour is made from local
colour and light colour, how its edges are graded, how each material changes all of that, and how much of it to render
at a given size and style. Every lesson of every source was turned into a rule a renderer can execute, then checked
against pydraw's code and its real renders.

- Rules: docs/research21/rules/form.jsonl (one JSON object per line, ids form-001..). Built from
  out/research21/form/scripts/rules.py by scripts/build.py, so the md and the jsonl agree.
- Renders: out/research21/form/r/512_<nn>_<variant>.png for 24 probe prompts (seed 3) in four variants: base, pp
  (PYDRAW_EXP pp=1), pxr (md_pxramp=1, only the still lifes), both (pp=1,md_pxramp=1); contact sheets
  out/research21/form/sheet512_[a-e].png; 1024 px renders out/research21/form/r1024/. Prompt list:
  out/research21/form/scripts/render.sh.
- Measurements: out/research21/form/scripts/formmeasure.py runs pydraw's own G-buffer (smooth path, lightmap, object
  ids) and measures each object's light and shadow families in CIELAB; results out/research21/form/measure.jsonl.
- Numbers are ranges across sources; anything not verified online in this session is marked "from memory" in the
  source catalogue (access = memory or toc). Pure code throughout; nothing learned was used.

## 1. Top 15 rules (ordered by expected gain on our pictures)

1. **form-002 one key light, one direction** (partial, priority 1). One key light per picture; its direction is decided before drawing and used by EVERY pass (form shading, cast shadow, rim, highlight, sel-out, material marks). Default: from the upper side and in front, 30-60 deg off the view axis (three-quarter light), the side chosen from the sun/lamp position.  
   Where: formlight._key (form), formlight.footprints (cast), stilllife._shadows (cast), pixelcraft.selout_colors (outline); no single shared vector.  
   Seen: out/research21/form/r/512_00_base.png egg lit from the left, its projected shadow correctly right, but the contact-occlusion halo spreads to the LEFT as well and reads as a second shadow; r/512_10_base.png snowman lit from the left, cast shadow centred under the ball; r/512_09_base.png horse: sun in frame on the left, the legs carry a light stripe on their RIGHT edge

2. **form-043 material = albedo, roughness, metalness, transmission** (partial, priority 1). Describe every material by four numbers and render from them, instead of per-material recolour code: albedo (local value/colour), roughness (highlight size and edge, reflection blur), metalness (0 = coloured diffuse + white highlight; 1 = no diffuse, everything is tinted reflection), transmission/subsurface (glass, wax, skin, leaves).  
   Where: materials.py (per-word recolours), matpx.py (pixel marks per material), stilllife.MAT (spec threshold, mix, bounce lift).  
   Seen: out/research21/form/r/512_04_base.png silver teapot and r/512_07_base.png silver robot read as matte grey plastic

3. **form-045 polished metal mirrors the environment** (missing, priority 1). Chrome and polished metal have almost no diffuse shading: they show the environment, compressed toward the form's edges. Up-facing planes reflect the sky or ceiling (light, sky-coloured), down-facing planes reflect the ground (dark, ground-coloured), and between them a horizon line where the darkest dark sits right next to the lightest light. Contrast is maximal (full range on one object), highlights tiny and hard (pixel: 1-2 px near-white, pixnote).  
   Where: materials.py metal = luminance remap to grey; matpx.metal = per-row streak + dark pixel; stilllife METAL darkens a mid band x0.7; nothing reflects the sky/ground.  
   Seen: out/research21/form/r/512_07_base.png silver robot: grey-beige body with scattered dark scribbles (reads as cracked stone), no sky above / ground below; r/512_06_base.png armour: matte grey

4. **form-068 finish ladder** (missing, priority 1). Render each object at a finish level chosen by its size on screen, its role and the style: L0 silhouette/notan (1-2 values); L1 three values (light, shadow, cast); L2 five values (+ halftone, core/reflected); L3 + occlusion, highlight, edge variety; L4 + texture, material marks, colour temperature variation. Size defaults (smallest side in output px at 512): < 12 px L0, 12-32 L1, 32-80 L2, 80-160 L3, > 160 L4; focal object +1 level, background objects -1; at 1024 the thresholds double.  
   Where: formlight renders every object with the same 4-band model; craft.py focal budget only scales marks.  
   Seen: out/research21/form/r1024/a_white_egg_on_a_table.png vs r/512_00_base.png: the same 4-5 rings at both sizes (the bigger render is the 512 one scaled, not more finished)

5. **form-027 markings obey the light** (partial, priority 1). Painted markings (a cross on a tabard, stripes, spots, labels, eyes) are local colour: they darken and shift with the same light as the surface they are on. Only emissive things (screens, flames, lit windows) keep their value in shadow.  
   Where: formlight.apply: 'small features that stand out (|lum - low| > fl_feat 45) keep their drawn colour' -> high-contrast markings stay unshaded.  
   Seen: out/research21/form/r/512_06_base.png knight: the cream cross on the tabard has the same value on the shadow side as on the lit side

6. **form-033 saturated local colours need value headroom** (missing, priority 1). A local colour at maximum chroma cannot get lighter in the light or keep its chroma in the shadow; choose the local colour at the chroma that leaves the planned light-family L* inside the sRGB gamut (lit = local x key must not clip), so the light and shadow families can still be 15-40 L* apart. High brightness = lower saturation (Slynyrd).  
   Where: colours come from the vocabulary at full chroma; fl_lift raises the lit band toward max channel instead.  
   Seen: out/research21/form/r/512_13_base.png red silk dress: whole dress near max red chroma, light and shadow differ by a few L*

7. **form-024 albedo x light, not a fixed darkening** (partial, priority 1). Compute lit and shadow values as albedo x irradiance in LINEAR light, not as a fixed sRGB multiplier: lit = a x (E_key cos + E_fill), shadow = a x E_fill. With key:fill 4:1 (sun) a white object's shadow sits ~30-40 L* below its light and a black object's ~10-15 L* below; overcast 1.5:1 gives 8-15. A white object in shadow can be darker than a mid-grey one in light.  
   Where: formlight.apply: G multipliers in sRGB (sh_g ~[.7,.72,.86]) then softened by agree (1-.6 agree) and night .45: gap ~10-20 L* regardless of albedo.  
   Seen: formmeasure gap column (md table)

8. **form-017 design the shadow shape** (partial, priority 1). Treat the whole shadow family of an object as ONE designed shape (or a few large ones): squint, simplify, connect; no salt-and-pepper fragments inside the light family and no light islands inside the shadow except the reflected light band. At most 1 + (number of separate forms) shadow components per object.  
   Where: formlight bands follow pseudo-normals (connected), but local-thickness normals produce patches on bodies.  
   Seen: out/research21/form/r/512_09_base.png horse: mottled lit patches across the flank and belly instead of one shadow shape; r/512_07_base.png robot: dark marks scattered over the lit chest

9. **form-060 one pixel grid for every pass** (missing, priority 1). Every element of a pixel picture (objects, shadows, glows, dithers, texture marks) lives on the same pixel grid at the same pixel size; no pass may paint at a coarser or finer block size ('mixels').  
   Where: stilllife._contact (contact occlusion on a 0.5 cm world grid, two thresholded levels) paints at ~4x the picture pixel size; owner: stilllife.py (or a grid-snap check in ramps.snap).  
   Seen: out/research21/form/r/512_00_base.png egg and r/512_01_base.png apple: a dark halo round the footprint is drawn in ~16 px blocks while the objects use ~4 px pixels; still there in r/512_00_pxr.png and at 1024 (r1024/a_white_egg_on_a_table.png, ~32 px blocks). Source: stilllife._contact rasterises its contact occlusion on a 0.5 cm world grid with two thresholded levels (.62/.82)

10. **form-031 warm light, cool shadow, and the exceptions** (partial, priority 1). If the key is warmer than the fill the shadows read cooler, and the reverse. Decide which per picture from the sources: sun + blue sky = warm light / cool shadow; north window = cool light / warm shadow; one warm lamp in a dark room = warm light and WARM-dark shadow (no cool fill exists); fire + moonlit window = warm light / blue shadow. Never cool the shadows when nothing cool lights them.  
   Where: formlight.apply indoor: lit warm (1.1,1.06,.98) and shadows bluish (.72,.7,.8) whatever the source; stilllife window: cool light, warm shadows (follows the rule).  
   Seen: out/research21/form/r/512_08_base.png cat in a sunny room: grey-lavender shadows; r/512_05_base.png kettle

11. **form-003 two families (light and shadow)** (partial, priority 1). Split every object at the terminator into a light family (centre light, halftones) and a shadow family (core, form shadow, reflected light, cast and occlusion shadows). No value inside the shadow family may be lighter than the darkest halftone of the light family on the same material: p90(shadow L*) < p10(lit L*). Half tones belong to the lights (Speed: 'think of the half tones as part of the lights').  
   Where: formlight.apply (band multipliers sh_g ~0.70-0.86 of lit, softened by agree/soft factors).  
   Seen: see formmeasure results in docs (gaps measured on the G-buffer)

12. **form-011 cast shadow geometry** (partial, priority 1). Construct every cast shadow by projecting the caster's silhouette along the light direction onto the receiving surface: direction away from the light's azimuth, length = height / tan(light elevation), starting AT the contact points; a point light projects radially from the light. The cast shadow is on the opposite side to the lit side of the caster.  
   Where: formlight.footprints (squashed silhouette, fixed per time of day), stilllife._shadows (real shadow map).  
   Seen: out/research21/form/r/512_00_base.png egg: the true projected shadow falls right (correct) but stilllife._contact adds a blocky dark halo on ALL sides, wider than the egg, which reads as a second shadow toward the light; r/512_10_base.png snowman shadow centred under the ball

13. **form-005 value ladder of the elements (0-10)** (partial, priority 1). Order of values on one material in one key light, darkest to lightest: occlusion 0, core shadow 1-2, cast shadow 2-3, reflected light / form shadow 3-4, dark halftone 4-5, mid halftone 6-7, light halftone 8-9, highlight 10. Values do NOT fall in a straight gradient: halftones shift gently, the core drops sharply, reflected light lifts, occlusion drops again.  
   Where: stilllife._shade (core .46 < shadow .54, reflected lift, occlusion .62) follows it; formlight bands: core strip exists (band 1 darker than band 0) but occlusion is only x0.72 and cast shadows ~x0.7.  
   Seen: out/research21/form/r/512_00_base.png egg: no occlusion line at the contact, cast shadow lighter than the egg's core

14. **form-030 local colour vs light colour** (partial, priority 1). Every surface colour = local colour (albedo) x light colour for the family it is in: lit = albedo x key colour (+ fill), shadow = albedo x fill colour (+ bounce). Pick key and fill colours from the light record (sun, sky, lamp, fire, moon) and compute; do not tint by a fixed per-time multiplier unrelated to the actual sky.  
   Where: formlight.apply uses fixed lit_g/sh_g per time (sunset/night/indoor/day) with only 20% of the actual sky colour mixed into sh_g; stilllife uses key and shadow_tint per light type.  
   Seen: out/research21/form/r/512_10_base.png snowman: correct warm lit / violet shadow at sunset

15. **form-021 rim / back light** (partial, priority 2). When the key is behind the subject (contre-jour, sunset facing the sun) the subject is mostly shadow family; the light shows as a thin rim (1-3 px at 512, 2-5 at 1024) on the contour facing the light, brightest where the surface is seen edge-on, in the light's colour; translucent edges (ears, hair, fur, leaves) glow wider.  
   Where: formlight.sun_rim (rim at sunset) but the body stays front-lit (formlight._key at sunset still points toward the viewer side, z .8*.62).  
   Seen: out/research21/form/r/512_09_base.png horse, r/512_07_base.png robot: warm rim present, but the body is front-lit while the sun sits low in the sky behind


How the top 15 fit together (the order a renderer should run them, per object, after the research-19 picture plan):
material record (albedo, roughness, metalness, transmission; gamut headroom for the planned values) -> one light vector
and key/fill colours from the light record -> Lambert families in linear light (gap set by albedo and key:fill) ->
designed shadow shape (simplify, squint check) -> core, reflected light, occlusion, cast shadow projected with the same
vector -> markings shaded with the surface -> material response (metal = environment, glass = transmission, cloth by
fibre, highlight by roughness) -> edges by cause -> finish level gates which of these steps run at this object's size.


## 2. What the renders and measurements show

### 2.1 Per-object family measurements (pydraw's own G-buffer, 512 px, seed 3)
formmeasure.py builds the G-buffer (smooth path: formlight continuous ramps or the still-life painter) and splits each
object by its own lightmap (lit >= .62, shadow <= .42, terminator band .42-.55). L* and C* are CIELAB; overlap > 0 means
the shadow family reaches into the light family (rule 'two families'); 'core lightmap' is the mean lightmap of the
darkest 10% of the shadow family (near .45 = core next to the terminator, near 0 = darkest at the far rim). Objects
with no shadow share (castle, barn, rug) are box/flat kinds that formlight does not relight.

| prompt | object | px | lit share | shadow share | L* lit | L* shadow | gap | overlap (p90 sh - p10 lit) | hue shift lit->sh (deg) | C* lit | C* term | C* shadow | core lightmap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a white egg on a table | egg | 42846 | 0.66 | 0.15 | 90.1 | 45.2 | 44.9 | -28.2 | -48.6 | 4.5 | 4.2 | 5.4 | 0.41 |
| a red apple on a wooden table | apple | 50626 | 0.7 | 0.1 | 43.8 | 22.8 | 21.1 | -10.0 | -1.9 | 59.4 | 45.2 | 47.2 | 0.38 |
| a silver teapot and a cup on a table | teapot | 29499 | 0.7 | 0.1 | 73.4 | 37.0 | 36.5 | -19.3 | 76.3 | 1.7 | 2.6 | 3.4 | 0.39 |
| a silver teapot and a cup on a table | cup | 18814 | 0.71 | 0.11 | 84.0 | 45.7 | 38.2 | -20.7 | -50.3 | 4.2 | 4.0 | 5.4 | 0.36 |
| a knight in shining armour standing in a field | person | 67053 | 0.76 | 0.02 | 39.7 | 28.5 | 11.1 | 68.9 | 0.2 | 24.3 | 18.8 | 10.4 | 0.4 |
| a silver robot standing in a meadow at sunset | robot | 46842 | 0.58 | 0.21 | 62.8 | 39.7 | 23.2 | 17.6 | -99.3 | 10.0 | 2.0 | 9.6 | 0.29 |
| a fluffy white cat sitting on a rug | rug | 46981 | 1.0 | 0.0 | - | - | - | - | - | - | - | - | - |
| a fluffy white cat sitting on a rug | cat | 20479 | 0.45 | 0.24 | 95.5 | 48.7 | 46.8 | 26.3 | -132.8 | 6.6 | 10.6 | 13.8 | 0.28 |
| a brown horse in a field at golden hour | horse | 38499 | 0.53 | 0.19 | 38.9 | 14.3 | 24.6 | -5.3 | -10.3 | 32.7 | 10.3 | 8.2 | 0.33 |
| a snowman in a snowy field at sunset | snowman | 33335 | 0.54 | 0.24 | 76.6 | 33.9 | 42.7 | 16.9 | -95.7 | 30.1 | 19.2 | 20.0 | 0.3 |
| a woman in a red silk dress standing in a garden | person | 45930 | 0.73 | 0.01 | 47.1 | 29.2 | 17.9 | -0.8 | -2.5 | 65.4 | 53.7 | 39.1 | 0.39 |
| a candle on a table at night | candle | 22553 | 0.78 | 0.08 | 46.9 | 30.4 | 16.5 | 9.8 | -11.6 | 28.9 | 15.7 | 14.8 | 0.32 |
| a stone castle on a hill at sunset | castle | 45977 | 0.97 | 0.0 | - | - | - | - | - | - | - | - | - |
| a wooden barn in a meadow | red barn | 83443 | 0.99 | 0.0 | - | - | - | - | - | - | - | - | - |

Reading:
- The still-life painter (egg, teapot, cup, apple) has clean families: gaps 21-45 L*, overlap -10..-28 (no mixing),
  scaled by albedo (white cup 38, red apple 21) as the 'albedo x light' rule wants. This is the reference behaviour.
- Figures are nearly all light family: knight 2% shadow, woman in red 1%. With the light from the upper front the
  person pseudo-normals put almost nothing past the terminator, and drawn markings keep their colour (knight overlap
  +69 L*): the families mix. The red dress has a 18 L* gap at near-max chroma (C* 65).
- The horse at golden hour loses its colour in shadow: C* 32.7 lit, 10.3 at the terminator, 8.2 in shadow (0.25x; the
  chroma floor rule wants >= 0.7x). Shadows go muddy brown-grey instead of deep red-brown.
- Terminator chroma is BELOW the lit chroma on every coloured object in the smooth path (apple 45 vs 59, dress 54 vs
  65, snowman 19 vs 30): the x1.25 terminator boost runs only in the pixel path (formlight.apply: `not smooth`).
- The white cat and snowman show positive overlap (+26, +17): features (eyes, scarf, buttons, nose) and the fur
  noise keep lit values inside the shadow side.
- core lightmap .28-.41 everywhere: the darkest pixels sit between the terminator and the mid shadow, not at the rim,
  so there is no inverted (rim-dark) shadow; but the core is not a distinct strip in the smooth path either.

### 2.2 What the 512 renders show (looked at, sheets out/research21/form/sheet512_[a-e].png)
| render | good | wrong (rule) |
|---|---|---|
| 512_00 egg | clear families, lit rim on the light side, coloured warm-grey shadow | a contact-occlusion halo drawn in ~16 px blocks spreads to the LIT side like a second shadow ('one pixel grid', 'cast shadow geometry'); concentric equal rings ('banding'); no contact dark ('occlusion') |
| 512_01 apple | highlight inside contour, shadow chroma kept, real projected shadow on the right | same coarse-block contact halo on both sides in base and pp (stilllife._contact on a 0.5 cm grid); softened in the md_pxramp variants |
| 512_02 sphere and cube | sphere bands follow the form | cube planes and sphere disagree on the light side; neither casts on the table; sphere floats ('basic solids', 'cast shadows follow the receiving surface') |
| 512_03 bottle, lemons, copper pot | dark glass opaque with highlights; cast shadows | copper pot banded like matte clay, no reflections ('polished metal mirrors the environment') |
| 512_04 silver teapot | families clean (gap 36) | reads as grey ceramic: one round white dot, no environment, no Fresnel ('material = ...', 'Fresnel') |
| 512_06 knight | armour lit from the sun side | armour matte grey; the cream cross is the same value in shadow ('markings obey the light'); 2% shadow family |
| 512_07 robot at sunset | warm rim on the sun-side edges | front-lit although backlit by the sunset ('rim / back light'); scattered dark scribbles read as cracks, not metal |
| 512_08 white cat | white lit side, coloured shadow | smooth silhouette, no fur edge ('fur'); lavender shadow next to a red rug ('colour bleeding') |
| 512_09 horse golden hour | warm rim on the back | mottled flank ('design the shadow shape'); light stripe on the legs on the side AWAY from the sun ('one key light') ; shadow chroma collapses |
| 512_10 snowman sunset | best render: warm lit snow, violet shadows, one halftone, long violet cast shadow | no bounce from the bright snow into the shadow side ('reflected light'); cast shadow centred, not opposite the lit side |
| 512_11 barn | pp removes the unasked sunset | walls keep drawn values; no cast shadow ('planes of a box relit by the key') |
| 512_13 woman in red silk | - | dress at max red chroma, no crest highlights, 1% shadow ('saturated local colours need value headroom', 'cloth by fibre') |
| 512_14 old man, oil | white shirt with blue shadows | impasto everywhere ('paint thin in shadows'); face yellow, no zones |
| 512_15 candle | warm pool on the table, flame lightest | wax not translucent; coarse-block shadow under the holder again |
| 512_16 crystal ball | see-through, rim darkening | no refraction or caustic; opaque-dark cast shadow; 'velvet cloth' drawn as a cream tablecloth |
| 512_17 chest of gold | gold tinted darks and warm highlights | - |
| 512_18 castle sunset | stone low chroma | front-lit with the sun behind |
| 512_19 rain | street darkened | strong sunny plane contrast under overcast ('diffuse light'); no reflections of the figure |
| 512_20 anime cel shaded | outlines | routes to a flat poster; no cel shadow design ('cel shading') |
| 512_21 watercolour teapot | reserved white highlight | shadow granulated like the light, not one glaze |
| 512_22 pear and wine glass, oil | pear families | glass bowl floats with no rim or stem edge; strokes equal in light and shadow |
| 512_23 dog by fireplace | fire lightest | room day-lit; fire lights nothing |

The wave-19 knobs: pp=1 (picplan) changes picture-level values (darker grounds, removed unasked sunsets: barn, dog
room) and leaves each object's internal light as it was; md_pxramp=1 (still-life pixel ramps) gives cleaner material ramps on the still lifes
(apple, egg, teapot) and softens the coarse-block contact halo on the apple, but not on the egg (512_00_pxr, 1024) but warms the whole bottle/pot
scene orange (512_03_pxr). Neither knob touches the object-level rules of this lane.

### 2.3 At 1024 px (out/research21/form/r1024/, sheet out/research21/form/sheet1024.png)
The 1024 renders (8 prompts, base and pp=1,md_pxramp=1) are the same pictures with the same light structure: the red
dress is still one max-chroma red with no shadow family, the horse flank still mottled, the robot still blotchy grey
with no reflected environment, the cat silhouette still smooth, the egg still has 4-5 equal rings and the coarse
contact halo (now ~32 px blocks). Nothing gains a finish level with size: the 'finish ladder' rule is missing, and
every object-level fault seen at 512 is size-independent (it is in the lighting model, not in the resolution).


## 3. All rules, grouped by lesson


### A. Light on form

- **form-001 form principle** [done, p3; sources: gurney_cl, proko_ls, loomis_sd, robertson_htr]  
  Rule: Value on a lit form is a function of the angle between the surface normal and the key light: v = albedo * (E_key * max(0, N.L) + E_fill). Every value change on an object means a plane change; a value change with no plane change (a stripe, a patch) reads as a marking, not light.  
  Params: model = Lambert N.L per pixel, fill added after; plane_change_per_step = one ramp step per 20-35 deg of normal turn on a matte form  
  Applies to: all objects. Size: all.  
  Measure: per object on the G-buffer: corr(L*, N.L) >= 0.6 on matte objects (formmeasure.py)  
  pydraw: pydraw/formlight.py:normals/_object_light (silhouette pseudo-normals); pydraw/stilllife.py:_shade (analytic normals). Seen: out/research21/form/r/512_00_base.png egg, r/512_10_base.png snowman: value follows the turn of the form

- **form-002 one key light, one direction** [partial, p1; sources: pixnote, loomis_fd, hogarth, derekyu]  
  Rule: One key light per picture; its direction is decided before drawing and used by EVERY pass (form shading, cast shadow, rim, highlight, sel-out, material marks). Default: from the upper side and in front, 30-60 deg off the view axis (three-quarter light), the side chosen from the sun/lamp position.  
  Params: azimuth_off_view = 30-60 deg; elevation = 35-55 deg; consistency = all passes read one vector  
  Applies to: all. Size: all.  
  Measure: per object: side of the lit centroid vs side of the cast shadow vs side of the rim/selout highlight; all must agree  
  pydraw: formlight._key (form), formlight.footprints (cast), stilllife._shadows (cast), pixelcraft.selout_colors (outline); no single shared vector. Seen: out/research21/form/r/512_00_base.png egg lit from the left, its projected shadow correctly right, but the contact-occlusion halo spreads to the LEFT as well and reads as a second shadow; r/512_10_base.png snowman lit from the left, cast shadow centred under the ball; r/512_09_base.png horse: sun in frame on the left, the legs carry a light stripe on their RIGHT edge

- **form-003 two families (light and shadow)** [partial, p1; sources: speed_psd, proko_ls, jacobs, bucci, gurney_cl]  
  Rule: Split every object at the terminator into a light family (centre light, halftones) and a shadow family (core, form shadow, reflected light, cast and occlusion shadows). No value inside the shadow family may be lighter than the darkest halftone of the light family on the same material: p90(shadow L*) < p10(lit L*). Half tones belong to the lights (Speed: 'think of the half tones as part of the lights').  
  Params: overlap_max = 0 L* (p90 shadow - p10 lit <= 0); gap_sun_light_material = 30-45 L*; gap_sun_dark_material = 15-25 L*; gap_overcast = 8-15 L*  
  Applies to: all objects in a directional light. Size: objects >= 24 px tall.  
  Measure: formmeasure.py: overlap and gap per object  
  pydraw: formlight.apply (band multipliers sh_g ~0.70-0.86 of lit, softened by agree/soft factors). Seen: see formmeasure results in docs (gaps measured on the G-buffer)

- **form-004 halftone ladder on matte forms** [partial, p2; sources: proko_ls]  
  Rule: On a matte form the light family has 3 halftone steps: light halftone 8-9, mid 6-7, dark 4-5 on a 0-10 scale, the lightest step covering the largest area; on a glossy form 2 halftones plus the highlight at 10.  
  Params: steps_matte = 3 halftones (L* ~85, ~65, ~45 for a white object); steps_glossy = 2 halftones + highlight; area_order = lightest halftone largest  
  Applies to: round forms. Size: >= 48 px object height (below: see rule 'finish ladder').  
  Measure: per object: k-means of lit-family L* into 3; area shares descending with L*  
  pydraw: formlight.apply has lit + mid bands only (2 light steps); stilllife._shade has 3 (1.02, .88, .74). Seen: out/research21/form/r/512_00_base.png egg: 3 lit rings; r/512_07_base.png robot: light family is one flat value + marks

- **form-005 value ladder of the elements (0-10)** [partial, p1; sources: proko_ls, loomis_sd, edwards]  
  Rule: Order of values on one material in one key light, darkest to lightest: occlusion 0, core shadow 1-2, cast shadow 2-3, reflected light / form shadow 3-4, dark halftone 4-5, mid halftone 6-7, light halftone 8-9, highlight 10. Values do NOT fall in a straight gradient: halftones shift gently, the core drops sharply, reflected light lifts, occlusion drops again.  
  Params: occlusion = 0-0.5; core = 1-2; cast = 2-3; reflected = 3-4; halftones = 4-9; highlight = 10; map_to_Lstar = L* = albedo_scale * 10 * v (white object); scale the ladder by the local albedo  
  Applies to: all rendered objects. Size: objects >= 32 px.  
  Measure: per object on G-buffer: L* medians per element class in this order  
  pydraw: stilllife._shade (core .46 < shadow .54, reflected lift, occlusion .62) follows it; formlight bands: core strip exists (band 1 darker than band 0) but occlusion is only x0.72 and cast shadows ~x0.7. Seen: out/research21/form/r/512_00_base.png egg: no occlusion line at the contact, cast shadow lighter than the egg's core

- **form-006 core shadow** [partial, p2; sources: proko_ls, speed_psd, robertson_htr, edwards]  
  Rule: Just past the terminator put the core shadow: the darkest strip of the form shadow, 10-25% of the shadow's width, softer-edged toward the shadow side; the rest of the form shadow is lifted by reflected light toward the far rim (Speed: the darkest part of the shadow is near the light; 'shadows darker in the middle and lighter toward their edges' is an error, the middle of the shadow is LIGHTER when reflected light reaches it).  
  Params: width = 10-25% of the shadow width; core_vs_shadow = core 0.5-1.5 steps darker than the mean form shadow  
  Applies to: round forms, cylinders. Size: >= 24 px object width.  
  Measure: formmeasure.py core_lm: mean lightmap of the darkest 10% of the shadow family should be within 0.1 of the terminator lightmap (~0.45), not at the far rim (~0)  
  pydraw: formlight.apply: band 1 (0 <= N.L < .14) is darkened x sh_g*.92 = a core on the LIT side of the true terminator; stilllife._shade: core band eff -.22..0.02. Seen: formmeasure core_lm per object (md table)

- **form-007 reflected light** [partial, p2; sources: proko_ls, speed_psd, bucci, gurney_cl, loomis_sd]  
  Rule: Reflected light is light bounced from the nearest lit surface into the shadow side; it is strongest on the shadow planes that face that surface (down-facing planes over a lit ground, the side facing a lit wall), takes that surface's colour multiplied into the local colour, and stays INSIDE the shadow family (<= dark halftone, about value 3-4). It belongs to the shadow family (Bucci).  
  Params: max_value = <= p10 of the light family; colour = local x bounce colour; strength = proportional to the bounce surface's lit albedo: snow/sand/white cloth 0.25-0.4 of key, grass 0.1-0.2, dark floor 0.05  
  Applies to: all forms near a lit surface. Size: >= 32 px.  
  Measure: per object: mean L* of shadow pixels with normal facing the bounce surface minus core L* (>0) and below lit p10  
  pydraw: formlight.apply fl_bounce (down-facing only, ny > .3, fixed weights); stilllife._shade refl (table colour). Seen: out/research21/form/r/512_10_base.png snowman on lit pink snow: the shadow side is one flat blue-violet, no lift from the bright snow below

- **form-008 terminator edge by form and light** [partial, p2; sources: robertson_htr, proko_ls, gurney_cl, poole]  
  Rule: The terminator's width (the transition from lit to shadow) = (angular size of the light + 1/curvature of the form). Sharp (<= 1 px) on angular forms, box edges, bony landmarks and under the sun or a small lamp; broad (5-15% of the form's width) on large soft round forms, under a large window or overcast; fur, skin and cloth widen it further (subsurface/scatter).  
  Params: sun_small_lamp = 0.5-3% of form width; window_softbox = 5-12%; overcast = terminator lost; material_widening = skin x1.5-2, fur x2-3, velvet/felt x2  
  Applies to: all forms. Size: 512: visible >= 40 px forms; 1024: >= 60 px.  
  Measure: fit a sigmoid across the terminator along the light direction; width in px vs form radius  
  pydraw: formlight.apply smooth: fixed transition width (~.34 in N.L) for every object; pixel path: always a hard band edge; nothing reads material or light size. Seen: out/research21/form/r/512_10_base.png snowman (hard cel terminator, fine for pixel); smooth media use one width everywhere

- **form-009 highest chroma near the terminator** [done, p3; sources: gurney_cl, pixnote, schmid_ap]  
  Rule: The local colour is richest in the light halftone and along the terminator; the centre light washes toward the light colour and the highlight is desaturated. Raise chroma 15-30% in the terminator band; keep shadow chroma >= 0.7x the halftone chroma (shadows are colour, not grey; pixnote measured: saturation kept or raised in a third of pixel shadow steps, lowering it 'looks muddy').  
  Params: terminator_chroma_gain = 1.15-1.3; shadow_chroma_floor = >= 0.7 x halftone chroma; centre_light = chroma -5..-15% toward the light colour  
  Applies to: coloured objects. Size: all.  
  Measure: formmeasure.py: C_term >= C_lit and C_sh >= 0.7 C_lit  
  pydraw: formlight.apply (terminator band chroma x1.25); stilllife._shade (shadow chroma x1.3, core x1.25). Seen: formmeasure C_term vs C_lit (md table)

- **form-010 highlight is a reflection of the light** [partial, p2; sources: robertson_htr, speed_psd, proko_ls, ctrlpaint]  
  Rule: A specular highlight is the image of the light source on the surface: it sits where the normal bisects light and view (half vector), always INSIDE the contour (never on the silhouette edge, Speed), on the lit side; its shape is the source's shape distorted by the form (a window = a small rectangle, the sun = a dot), its colour the light's colour on non-metals; only glossy surfaces show one.  
  Params: position = N.H max, inside contour by >= 1 px; shape = light-source shape; colour = light colour (dielectric) / metal tint (metal)  
  Applies to: glossy materials. Size: all.  
  Measure: highlight centroid: N.H > 0.95 and distance to silhouette >= 1 px  
  pydraw: formlight.apply fl_gloss (one 2x2 dot or 4 px vertical streak at max N.H on GLOSS concepts); stilllife._shade (thresholded N.H per material). Seen: out/research21/form/r/512_01_base.png apple: pink round highlight with white core inside the contour (good); r/512_04_base.png silver teapot: one round white dot, no window shape

- **form-011 cast shadow geometry** [partial, p1; sources: robertson_htr, loomis_sd, dodson, minnaert]  
  Rule: Construct every cast shadow by projecting the caster's silhouette along the light direction onto the receiving surface: direction away from the light's azimuth, length = height / tan(light elevation), starting AT the contact points; a point light projects radially from the light. The cast shadow is on the opposite side to the lit side of the caster.  
  Params: length = h / tan(alt); direction = away from light azimuth; origin = contact points  
  Applies to: anything standing or lying on a surface. Size: all.  
  Measure: per object: centroid of shadow pixels relative to caster vs light side; sign must be opposite to the lit-side centroid  
  pydraw: formlight.footprints (squashed silhouette, fixed per time of day), stilllife._shadows (real shadow map). Seen: out/research21/form/r/512_00_base.png egg: the true projected shadow falls right (correct) but stilllife._contact adds a blocky dark halo on ALL sides, wider than the egg, which reads as a second shadow toward the light; r/512_10_base.png snowman shadow centred under the ball

- **form-012 cast shadow value and contact gradient** [partial, p2; sources: proko_ls, speed_psd, loomis_sd, gurney_cl]  
  Rule: A cast shadow is darker than the form shadow of the same material (value 2-3 vs 3-4) because its surface also faces away from the reflected light (Speed); it is darkest at the contact (occlusion), then lightens and softens with distance from the caster, by about one step over its length.  
  Params: value = 1 step darker than the form shadow at the contact, equal at the tip; lighten_over_length = +5..+12 L*  
  Applies to: cast shadows. Size: all.  
  Measure: L* along the shadow's axis from contact to tip: monotone rising  
  pydraw: formlight.footprints ('near' factor 1.25 at the contact, k .45-.6); stilllife._shadows (PCF uniform). Seen: out/research21/form/r/512_00_base.png egg: the blocky shadow is lighter than the egg's shadow side, no darkening at contact

- **form-013 cast shadow penumbra grows with distance** [missing, p2; sources: ctrlpaint, robertson_htr, gurney_cl]  
  Rule: Shadow edge width = distance from the caster x angular size of the source: hard at the contact, softer toward the tip; small near light (lamp close, candle) gives broad soft shadows, the sun gives hard ones; overcast gives none (only occlusion). In pixel art: 0 px transition < 1 px, one intermediate step 1-3 px, a dither band beyond.  
  Params: sun = 0.0093 x distance; lamp_30cm_shade_at_1m = 0.3 x distance; overcast = no cast edge  
  Applies to: cast shadows. Size: all; at 512 the tip of a long shadow is 2-6 px soft.  
  Measure: edge width at contact vs at tip (tip wider)  
  pydraw: formlight.footprints uses one hardness (binary closing); stilllife 3x3 PCF uniform. Seen: out/research21/form/r/512_10_base.png snowman cast shadow same hardness along its length

- **form-014 cast shadows follow the receiving surface** [partial, p2; sources: dodson, robertson_htr, loomis_sd]  
  Rule: A cast shadow drapes over whatever it falls on: it bends over steps and bumps, climbs walls, wraps round the next object; its value is set by the receiver's own albedo and its colour by the receiver's fill. Shadows must fall on other objects, not only on the ground.  
  Params: receivers = ground, flat things, other objects, walls  
  Applies to: groups of objects, rooms, figures with props. Size: all.  
  Measure: objects partly inside another's projected shadow show a darker region with that projection's shape  
  pydraw: stilllife._shadows does it (shadow map); formlight.footprints only receives on ground and flat ids. Seen: out/research21/form/r/512_02_base.png sphere and cube: no shadow of either on the table top or on each other

- **form-015 occlusion shadow** [partial, p2; sources: proko_ls, gurney_cl, robertson_htr]  
  Rule: Where two surfaces touch or nearly touch (contact with the ground, a fold, between fingers, a cup on a saucer) put the darkest value of the picture's local scale (value 0): a thin dark line or wedge, 1-3% of the object's height wide, hardest at the contact, present in every light including overcast. Under overcast, occlusion is the main modeller.  
  Params: value = darkest on that material (0-1 on 0-10); width = 1-3% of object height, >= 1 px; overcast = occlusion only  
  Applies to: contacts, crevices, folds. Size: all.  
  Measure: L* minimum within 3 px of the contact line < the core shadow L*  
  pydraw: formlight.apply fl_ao (x0.72 at the base) + contact()/_occlusion (x0.78 on overlaps); stilllife._contact (x0.62). Seen: out/research21/form/r/512_00_base.png egg: no thin dark contact line; instead a broad blocky halo (stilllife._contact gaussian 2.2 cm, ~0.5-1 egg width) - occlusion too wide and too light; r/512_08_base.png cat on rug: none

- **form-016 cast shadow colour** [done, p3; sources: gurney_cl, macpherson, schmid_ap, leeuwe]  
  Rule: A shadow is the receiving surface's local colour lit by the fill only: local x fill colour (sky blue outdoors, the room's bounce indoors), never local x grey or a black overlay; it keeps the local hue and much of its chroma.  
  Params: colour = albedo x E_fill; chroma_floor = >= 0.6x lit chroma  
  Applies to: cast and form shadows. Size: all.  
  Measure: hue difference lit vs shadow on the same receiver toward the fill hue; chroma ratio  
  pydraw: formlight.footprints (tint .22 + .3 sky), formlight band sh_g (sky-shifted). Seen: out/research21/form/r/512_10_base.png snowman: violet shadow on pink-lit snow

- **form-017 design the shadow shape** [partial, p1; sources: dodson, edwards, ctrlpaint, sycra]  
  Rule: Treat the whole shadow family of an object as ONE designed shape (or a few large ones): squint, simplify, connect; no salt-and-pepper fragments inside the light family and no light islands inside the shadow except the reflected light band. At most 1 + (number of separate forms) shadow components per object.  
  Params: components_per_object = <= 1 + number of distinct forms (head, body, each limb); min_fragment = >= 1.5% of object area  
  Applies to: all. Size: all.  
  Measure: connected components of the shadow family per object (G-buffer obj + lightmap)  
  pydraw: formlight bands follow pseudo-normals (connected), but local-thickness normals produce patches on bodies. Seen: out/research21/form/r/512_09_base.png horse: mottled lit patches across the flank and belly instead of one shadow shape; r/512_07_base.png robot: dark marks scattered over the lit chest

- **form-018 no pillow shading** [done, p3; sources: pixnote, derekyu, saint11, sycra]  
  Rule: Darkness must not follow the outline evenly: the edge that faces the light stays lit (or gets a rim), the edge away from the light carries the shadow. Test: 'where is the light?' must have an answer from the shading alone.  
  Params: test = mean L* of the 15% outer ring on the light side minus on the shadow side >= 15 L*  
  Applies to: all. Size: all.  
  Measure: ring split by light side  
  pydraw: formlight normals include the z term and the key's side; pixelcraft.selout lightens the lit-side outline. Seen: out/research21/form/r/512_00_base.png egg: lit rim on the left, shadow right

- **form-019 light on the basic solids** [partial, p2; sources: loomis_sd, gurney_cl, robertson_htr]  
  Rule: Sphere: concentric bands round the light's axis, terminator an ellipse arc. Cylinder: straight bands parallel to the axis, terminator a straight line along the axis. Cone: bands converging to the apex. Cube/box: one flat value per plane, three planes three values with hard edges, the plane facing the key lightest, the top under open sky next (sky-tinted), the plane away darkest. Build any object from these and shade per primitive.  
  Params: box_plane_steps = >= 8-12 L* between visible planes; cylinder_bands = parallel to the axis  
  Applies to: all constructed objects. Size: all.  
  Measure: per box object: 3 plane medians distinct and ordered by N.L; per limb: band direction parallel to the limb axis  
  pydraw: stilllife (analytic surfaces of revolution); formlight 'box/bldg/keep' kinds keep the concept's drawn planes and only tint them (fl_plane). Seen: out/research21/form/r/512_02_base.png: the cube's right face (light) and the sphere's light side disagree in direction relative to the front face; table legs are cylinders shaded as stripes

- **form-020 planes of a box relit by the key** [missing, p2; sources: carlson, gurney_blog, loomis_sd]  
  Rule: For box-like things (buildings, furniture, vehicles) compute each visible plane's value from its normal and the key (Lambert) plus sky fill for up-facing planes (sky colour) and ground bounce for down-facing ones (warm), instead of keeping the concept's drawn plane values; a plane facing away from the sun is in the shadow family.  
  Params: up_plane_fill = sky colour; down_plane_fill = ground bounce; vertical_shadow_plane = sky-tinted, bluer/violet (Guptill)  
  Applies to: buildings, furniture, vehicles, boxes. Size: all.  
  Measure: plane medians vs Lambert prediction from known plane normals  
  pydraw: formlight.apply: kinds box/bldg/keep get band=2 everywhere (no relight, only a +-3-7% hue tint). Seen: out/research21/form/r/512_11_pp.png barn: front wall and side wall values come from the concept; no cast shadow on the ground

- **form-021 rim / back light** [partial, p2; sources: gurney_cl, hogarth, loish]  
  Rule: When the key is behind the subject (contre-jour, sunset facing the sun) the subject is mostly shadow family; the light shows as a thin rim (1-3 px at 512, 2-5 at 1024) on the contour facing the light, brightest where the surface is seen edge-on, in the light's colour; translucent edges (ears, hair, fur, leaves) glow wider.  
  Params: rim_width = 0.5-1.5% of object height; subject_family = shadow family >= 70% of its area when backlit  
  Applies to: backlit subjects, sunset. Size: all.  
  Measure: share of subject in shadow family when the sun is in frame behind it  
  pydraw: formlight.sun_rim (rim at sunset) but the body stays front-lit (formlight._key at sunset still points toward the viewer side, z .8*.62). Seen: out/research21/form/r/512_09_base.png horse, r/512_07_base.png robot: warm rim present, but the body is front-lit while the sun sits low in the sky behind

- **form-022 multiple lights: key, fill, rim** [partial, p3; sources: hogarth, gurney_cl, macpherson]  
  Rule: With two sources one is the key (casts the shadows, sets the families) and the other is weaker (<= 1/2 the key's intensity) and of a different colour; the second light only lifts or tints the key's shadow family and adds its own small highlight/rim; never two equal lights (Hogarth's 'double source' still ranks them).  
  Params: fill_ratio = key:fill 2:1 to 8:1; fill_colour = contrasting temperature  
  Applies to: lamp + window, fire + moon, street lights. Size: all.  
  Measure: per object: two highlight/lit regions, the weaker one in the shadow family  
  pydraw: formlight._point_lights add a warm pool on top of the moon key (night); picplan pp_practical rings. Seen: out/research21/form/r/512_15_base.png candle: one warm flame lights wax, holder and table pool; no second (cool) source to rank

- **form-023 light from below and firelight** [partial, p3; sources: gurney_cl, pixnote]  
  Rule: A light below the form (campfire, candle on a table, lava, footlights) inverts the planes: undersides lit, tops in shadow, cast shadows climb UP walls and behind the form; reserve for fire, horror, stage.  
  Params: shadow_direction = radially away from a low source, upward on walls  
  Applies to: campfire, candle, fire, underlight. Size: all.  
  Measure: lit centroid below the shadow centroid on objects near a low source  
  pydraw: formlight._point_lights places the flame low for fires (cy .6 of the height) and lights N.L toward it; walls are not shadowed upward. Seen: out/research21/form/r/512_23_base.png dog by the fireplace: daylit room (and an unasked sunset window), the fire lights nothing, no upward shadows


### B. Value per object

- **form-024 albedo x light, not a fixed darkening** [partial, p1; sources: robertson_htr, gurney_cl, macpherson]  
  Rule: Compute lit and shadow values as albedo x irradiance in LINEAR light, not as a fixed sRGB multiplier: lit = a x (E_key cos + E_fill), shadow = a x E_fill. With key:fill 4:1 (sun) a white object's shadow sits ~30-40 L* below its light and a black object's ~10-15 L* below; overcast 1.5:1 gives 8-15. A white object in shadow can be darker than a mid-grey one in light.  
  Params: key_fill_sun = 3:1 to 8:1; golden_hour = 2:1 to 4:1; overcast = 1.2:1 to 1.8:1; indoor_window = 4:1 to 10:1  
  Applies to: all. Size: all.  
  Measure: formmeasure gap per object vs its lit L*: gap should scale with lit L* (bright objects larger gap)  
  pydraw: formlight.apply: G multipliers in sRGB (sh_g ~[.7,.72,.86]) then softened by agree (1-.6 agree) and night .45: gap ~10-20 L* regardless of albedo. Seen: formmeasure gap column (md table)

- **form-025 dark and light materials compress differently** [partial, p2; sources: gurney_cl, robertson_htr, speed_psd]  
  Rule: Dark materials (black fur, dark wood, navy cloth) show little difference between light and shadow (10-15 L*) and get their form mostly from highlights and rim; light materials (white egg, snow, white shirt) show a big one (30-45 L*) and need visible coloured shadows. Do not give every object the same contrast.  
  Params: dark_material_gap = 8-15 L*; light_material_gap = 30-45 L*  
  Applies to: all. Size: all.  
  Measure: corr(lit L*, gap) across objects > 0.5  
  pydraw: multiplicative gap scales somewhat with value; formlight flattens 'agreeing' objects so gaps vary by concept not by albedo. Seen: formmeasure (md table)

- **form-026 simplify inside each family** [partial, p2; sources: speed_psd, schmid_ap, macpherson, bucci]  
  Rule: Inside the shadow family keep detail and value variation small (one flat shape with at most the core and reflected light); put texture, markings and small forms in the light family, strongest in the halftones. Std of L* inside the shadow family <= 0.5x that inside the light family.  
  Params: std_ratio = <= 0.5  
  Applies to: all. Size: all.  
  Measure: per object std(L*) shadow / std(L*) lit  
  pydraw: matpx marks are drawn relative to the band in both families (shadow marks one band down); research19 V8 at picture level. Seen: out/research21/form/r/512_07_base.png robot: dark metal marks equally strong in shadow and light

- **form-027 markings obey the light** [partial, p1; sources: gurney_cl, robertson_htr, loomis_sd]  
  Rule: Painted markings (a cross on a tabard, stripes, spots, labels, eyes) are local colour: they darken and shift with the same light as the surface they are on. Only emissive things (screens, flames, lit windows) keep their value in shadow.  
  Params: marking_shadow_factor = same as the surface under it  
  Applies to: patterned objects, clothing, animal markings. Size: all.  
  Measure: L* of a marking in the shadow family vs in the light family: ratio equals the surface's ratio  
  pydraw: formlight.apply: 'small features that stand out (|lum - low| > fl_feat 45) keep their drawn colour' -> high-contrast markings stay unshaded. Seen: out/research21/form/r/512_06_base.png knight: the cream cross on the tabard has the same value on the shadow side as on the lit side

- **form-028 texture lives in the halftone** [partial, p2; sources: gurney_cl, robertson_htr, ctrlpaint]  
  Rule: Surface texture (wood grain, bark, stone grain, fabric weave, skin pores, fur clumps) is most visible in the halftone and along the terminator where light rakes the surface; near-invisible in the centre light and highlight; suppressed in the shadow. Texture amplitude by band: centre light 0.5, halftone/terminator 1.0-1.3, shadow 0.3, highlight 0.  
  Params: amp_centre = 0.5; amp_halftone = 1.0-1.3; amp_shadow = 0.3; amp_highlight = 0  
  Applies to: textured materials. Size: >= 512 px; at 256 one mark per cluster.  
  Measure: variance of a high-pass of L* per band  
  pydraw: matpx.paint_all marks every band with the same count (ramp-relative); gbuf.marks layer flat. Seen: out/research21/form/r/512_11_pp.png barn boards: same seam contrast across the whole wall

- **form-029 value relativity at the contour** [partial, p3; sources: speed_psd, albers, chevreul]  
  Rule: An edge's contrast is what the eye reads: set the background next to the light side of a form darker than the light, and next to the shadow side lighter than the shadow (counterchange) where the plan allows; at least one of the two sides of every contour must differ by >= 15 L*.  
  Params: contour_min_contrast = >= 15 L* on one side; counterchange = background gradient opposite to the object's light  
  Applies to: subjects, still life. Size: all.  
  Measure: ring contrast lit side and shadow side separately  
  pydraw: picplan pp_break pushes the surround against the subject as a whole; stilllife wall falloff is brighter on the light side (same side, not counterchange). Seen: out/research21/form/r/512_03_base.png still life: the copper pot's shadow side sits on a dark table and wall (lost), its light side on mid wall


### C. Colour of light

- **form-030 local colour vs light colour** [partial, p1; sources: gurney_cl, macpherson, schmid_ap, leeuwe]  
  Rule: Every surface colour = local colour (albedo) x light colour for the family it is in: lit = albedo x key colour (+ fill), shadow = albedo x fill colour (+ bounce). Pick key and fill colours from the light record (sun, sky, lamp, fire, moon) and compute; do not tint by a fixed per-time multiplier unrelated to the actual sky.  
  Params: key_colours_K = noon sun 5000-5500K, golden hour 2500-3500K, tungsten 2700K, candle/fire 1800-2000K, overcast 6500-7500K, blue sky fill 10000-20000K  
  Applies to: all. Size: all.  
  Measure: lit/albedo and shadow/albedo ratios per channel match the key and fill colours within 10%  
  pydraw: formlight.apply uses fixed lit_g/sh_g per time (sunset/night/indoor/day) with only 20% of the actual sky colour mixed into sh_g; stilllife uses key and shadow_tint per light type. Seen: out/research21/form/r/512_10_base.png snowman: correct warm lit / violet shadow at sunset

- **form-031 warm light, cool shadow, and the exceptions** [partial, p1; sources: gurney_cl, gurney_blog, macpherson, schmid_ap]  
  Rule: If the key is warmer than the fill the shadows read cooler, and the reverse. Decide which per picture from the sources: sun + blue sky = warm light / cool shadow; north window = cool light / warm shadow; one warm lamp in a dark room = warm light and WARM-dark shadow (no cool fill exists); fire + moonlit window = warm light / blue shadow. Never cool the shadows when nothing cool lights them.  
  Params: hue_shift_lit_to_shadow = 15-40 deg toward the fill hue (OKLab); single_warm_source_room = shadow hue within 20 deg of the light hue, value low  
  Applies to: all. Size: all.  
  Measure: formmeasure hue_shift sign vs light record; interiors with one warm source: shadow b* > 0  
  pydraw: formlight.apply indoor: lit warm (1.1,1.06,.98) and shadows bluish (.72,.7,.8) whatever the source; stilllife window: cool light, warm shadows (follows the rule). Seen: out/research21/form/r/512_08_base.png cat in a sunny room: grey-lavender shadows; r/512_05_base.png kettle

- **form-032 simultaneous contrast** [missing, p3; sources: chevreul, albers, gurney_blog, ctrlpaint]  
  Rule: Neighbouring colours push each other toward their complements and apart in value: a neutral shadow next to warm light already reads cool, a grey next to saturated green reads pinkish. Use it: tint shadows less (b* shift -5..-10, not -20) when the lit area next to them is strongly warm (C* > 30); and to make an accent pop, surround it with a low-chroma field of its complementary temperature. Measure induced shifts before adding more tint.  
  Params: shadow_tint_when_lit_C_gt_30 = half of the default fill tint; accent_surround_C = <= 15  
  Applies to: all colour renders. Size: all.  
  Measure: for each shadow region: fill-tint strength vs chroma of the adjacent lit region  
  pydraw: no surround-aware tinting anywhere (formlight, picplan, ramps). Seen: out/research21/form/r/512_13_base.png woman in red: the red at max chroma next to a saturated ochre field, both shouting

- **form-033 saturated local colours need value headroom** [missing, p1; sources: gurney_cl, slynyrd, robertson_htr]  
  Rule: A local colour at maximum chroma cannot get lighter in the light or keep its chroma in the shadow; choose the local colour at the chroma that leaves the planned light-family L* inside the sRGB gamut (lit = local x key must not clip), so the light and shadow families can still be 15-40 L* apart. High brightness = lower saturation (Slynyrd).  
  Params: local_C_max = the gamut chroma at (planned lit L* + 5); clip_share = <= 2% of object pixels clipped in any channel  
  Applies to: saturated clothing, toys, fruit, vehicles. Size: all.  
  Measure: share of object pixels with a channel at 0 or 255; lit/shadow gap on saturated objects  
  pydraw: colours come from the vocabulary at full chroma; fl_lift raises the lit band toward max channel instead. Seen: out/research21/form/r/512_13_base.png red silk dress: whole dress near max red chroma, light and shadow differ by a few L*

- **form-034 value of hues** [partial, p3; sources: gurney_cl, edwards, slynyrd]  
  Rule: At full chroma hues have very different values (sRGB primaries: yellow L* ~97, cyan ~91, green ~88, orange ~75, magenta ~60, red ~54, blue ~32, violet ~30). Plan the VALUE first, then fit the hue at that value with the chroma the gamut allows; yellows in shadow go olive/orange, blues in light go pale and grey.  
  Params: order = value first, hue second, chroma last  
  Applies to: all colour. Size: all.  
  Measure: per object: L* of lit family vs planned band  
  pydraw: picplan pp_values moves L* keeping hue (picture level); objects keep vocabulary L*. Seen: r/512_*_pp.png vs base

- **form-035 whites are not white** [done, p3; sources: ctrlpaint, gurney_cl, schmid_ap]  
  Rule: A white object is painted with the light colour on its lit side (L* 85-95, never 100 except the highlight), and its shadow takes the fill colour (blue sky: L* 55-70 cool; warm room: warm grey); the white's shadow shows the light situation most clearly of all materials.  
  Params: lit_L = 85-95; shadow_L_sun = 55-70; highlight_only_at = 100  
  Applies to: white objects, snow, eggs, porcelain, clouds. Size: all.  
  Measure: max L* outside the highlight <= 96; shadow hue = fill hue  
  pydraw: formlight band colours; stilllife (eggs, porcelain). Seen: out/research21/form/r/512_00_base.png egg lit ~93, shadow warm grey; r/512_04_base.png cup

- **form-036 colour zones of the face and skin temperature** [partial, p3; sources: gurney_blog, gurney_cl, loish]  
  Rule: Skin (Gurney, read this session): 'lighter and yellower on the forehead', 'redder in the cheeks and nose', 'darker around the eyes', 'bluer or greener in the neck or chin'; the light-to-shadow turn (halftone) is often painted cooler/greenish by academic painters while digital painters put a saturated warm band at the terminator: pick one per style (painterly media: cool halftone; cel/digital: warm terminator); ears, nostrils and fingers glow red when backlit; highlights small and low-chroma on forehead, nose bridge, cheekbone, lower lip. Gurney adds 'be skeptical of fixed rules': zones vary with makeup, sun and light; under north light the lights are cool against warmer shadows.  
  Params: zone_hue_shift = +-5-10 deg per zone, chroma +10% in the middle zone; terminator_band = 1-3 px at 512, 2-5 px at 1024, chroma x1.3, hue toward red  
  Applies to: people, portraits. Size: >= 64 px faces.  
  Measure: per face: mean hue of thirds; terminator band chroma  
  pydraw: portrait pipeline (pydraw/figure, out of scope here); scene figures: formlight terminator chroma x1.25 generic. Seen: out/research21/form/r/512_14_base.png old man, oil: face one yellow-orange with a blue shadow, no red middle zone, no warm terminator

- **form-037 transmitted light and subsurface** [partial, p3; sources: gurney_cl, bucci, robertson_htr]  
  Rule: Thin or translucent materials (leaves, petals, ears, fingers, thin cloth, wax, marble, jade, grapes) lit from behind glow: value +15-25 L*, chroma up, hue toward the warm end of their ramp (leaves toward yellow-green); in front light subsurface materials have a soft wide terminator and a warm, saturated core band, and their shadows never go as dark as opaque ones.  
  Params: backlit_gain = +15-25 L*; subsurface_shadow_floor = +5-10 L* vs opaque  
  Applies to: foliage, flowers, skin, wax, marble, jade, grapes. Size: all.  
  Measure: backlit leaves lighter than front-lit ones in the same render  
  pydraw: research19 L12; stilllife WAX lift 1.3; no backlit-leaf rule in formlight. Seen: out/research21/form/r/512_15_base.png candle: wax body evenly grey-violet, no translucent glow under the flame

- **form-038 light colour per source** [partial, p3; sources: gurney_cl, pbr]  
  Rule: Use a table of source colours (as linear RGB from colour temperature) for the key and the fill and derive everything else from it: noon sun 5500K, golden hour 3000K, tungsten 2700K, candle 1850K, fire 1900-2200K, overcast 6500-7000K, north sky / blue fill 10000K+, sodium street lamp narrow orange, moonlight painted as low-chroma blue-green (perceptual, Gurney).  
  Params: table = K -> linear RGB (Planckian locus)  
  Applies to: all. Size: all.  
  Measure: key colour in the claim/light record matches the prompt's source  
  pydraw: formlight._point_lights uses (1,.72,.42) for every lamp/fire/candle; cv.light key per time of day. Seen: out/research21/form/r/512_15_base.png candle and r/512_23_base.png fireplace: one lamp colour (1,.72,.42) in code for both


### D. Edges

- **form-039 four edge grades by cause** [partial, p2; sources: schmid_ap, proko_edges, speed_psd, drawpaint_edges]  
  Rule: Give every edge one of four grades (hard, firm, soft, lost) from its CAUSE: hard = an occlusion against a very different value, a cast shadow near its caster, a sharp plane break, a highlight on a hard glossy surface; firm = a plane change on a rounded-angular form, silhouettes in mid distance; soft = a terminator on a round form, a cast shadow far from its caster, fur/cloth/skin edges, distance; lost = two adjacent shapes within ~5 L* and similar hue (let them merge). Judge each relative to its neighbours.  
  Params: lost_threshold = |dL*| < 5 and dHue < 20 deg; hard = >= 2 ramp steps with no intermediate pixel  
  Applies to: all. Size: all.  
  Measure: edge grade per id boundary (gradient width) vs cause from the claim/id data  
  pydraw: stilllife: found/lost outline rule; pixelcraft.selout; research19 E1-E4 at picture level; no per-cause grading in the general path. Seen: out/research21/form/r/512_01_base.png apple: every edge the same outline weight

- **form-040 lost and found contour** [partial, p3; sources: speed_psd, schmid_ap, dodson]  
  Rule: Along one silhouette the edge varies: found (hard, outlined in pixel art) where the value against the background differs, lost where they match; outline weight/colour follows that difference (darker and heavier on the shadow side and the underside, lighter or absent on the lit side against a darker ground).  
  Params: outline_on_when = |dL*| < 25 between object and background on that side and style uses lines; lost_when = |dL*| < 5  
  Applies to: pixel, ink, paint. Size: all.  
  Measure: outline darkness per contour segment vs local contrast  
  pydraw: pixelcraft.selout_colors (lit side lighter outline, underside darkest); stilllife outline only where nearer meets farther. Seen: out/research21/form/r/512_13_base.png dress: uniform dark outline round the whole silhouette

- **form-041 edge hardness by material** [missing, p2; sources: bucci, gurney_cl, robertson_htr, studio_mat]  
  Rule: Material sets the edge of its light effects: polished metal, glass, glazed ceramic, water: hard highlight and reflection edges; plastic, varnished wood: firm; skin, matte paint: soft terminator, firm highlight; fur, velvet, felt, foliage mass: soft and broken silhouette, very soft terminator.  
  Params: metal_glass = highlight edge 0 px; skin = terminator 2-5% of form width; fur = silhouette broken by 1-3 px tufts every 3-8 px  
  Applies to: materials. Size: all.  
  Measure: edge width of highlight and terminator per material class  
  pydraw: no material-keyed edge widths (formlight and ramps treat every material alike). Seen: out/research21/form/r/512_08_base.png white cat: smooth hard silhouette, no fur edge

- **form-042 focal sharpness, peripheral softness** [partial, p3; sources: schmid_ap, speed_psd, sycra]  
  Rule: The hardest edges and the most finish are at the focal object; with distance from the focus (in the picture plane) and with depth, edges soften by one grade per depth layer and the finish level drops (see rule 'finish ladder').  
  Params: grade_drop = 1 per depth layer or per 0.25 W from focus  
  Applies to: all. Size: all.  
  Measure: edge-width map vs claim focus  
  pydraw: research19 E3 edge budget; craft.py focal detail budget. Seen: research19 E3


### E. Materials

- **form-043 material = albedo, roughness, metalness, transmission** [partial, p1; sources: robertson_htr, pbr, studio_mat, ctrlpaint]  
  Rule: Describe every material by four numbers and render from them, instead of per-material recolour code: albedo (local value/colour), roughness (highlight size and edge, reflection blur), metalness (0 = coloured diffuse + white highlight; 1 = no diffuse, everything is tinted reflection), transmission/subsurface (glass, wax, skin, leaves).  
  Params: chrome = albedo .55-.65 tinted reflection, rough .02-.08, metal 1; gold = F0 (1.0,.78,.34), rough .1-.3, metal 1; copper = F0 (.95,.64,.54), metal 1; glass = F0 .04, rough 0-.05, transmission .9; glazed ceramic = rough .05-.15; plastic = rough .2-.4; varnished wood = rough .3-.5; skin = rough .4-.6, subsurface; cotton = rough .8-1; velvet = rough 1 + sheen at grazing; fur = rough 1, strand scatter; stone = rough .7-.95; snow = albedo .85-.95, subsurface blue  
  Applies to: all materials. Size: all.  
  Measure: material id in the G-buffer maps to the four numbers; highlight size and edge measured per material  
  pydraw: materials.py (per-word recolours), matpx.py (pixel marks per material), stilllife.MAT (spec threshold, mix, bounce lift). Seen: out/research21/form/r/512_04_base.png silver teapot and r/512_07_base.png silver robot read as matte grey plastic

- **form-044 Fresnel** [missing, p2; sources: robertson_htr, pbr, minnaert]  
  Rule: Glossy non-metals reflect little where they face the viewer (about 4%) and much more toward grazing angles (toward the silhouette): car paint, glazed pots, water, glass and wet surfaces show the environment (sky, wall) brightest near their rims; water close to the viewer is see-through and dark, far water mirrors the sky.  
  Params: F0_dielectric = 0.02-0.05; F_grazing = 0.5-1.0; Schlick = F = F0 + (1-F0)(1-cos)^5  
  Applies to: glass, glazed ceramic, water, car paint, wet surfaces. Size: all.  
  Measure: reflection share ring vs centre on glossy objects; water near vs far  
  pydraw: only stilllife glass darkens toward the edges; no environment term elsewhere. Seen: out/research21/form/r/512_04_base.png teapot: no rim reflection

- **form-045 polished metal mirrors the environment** [missing, p1; sources: robertson_htr, ctrlpaint, studio_mat, endesga]  
  Rule: Chrome and polished metal have almost no diffuse shading: they show the environment, compressed toward the form's edges. Up-facing planes reflect the sky or ceiling (light, sky-coloured), down-facing planes reflect the ground (dark, ground-coloured), and between them a horizon line where the darkest dark sits right next to the lightest light. Contrast is maximal (full range on one object), highlights tiny and hard (pixel: 1-2 px near-white, pixnote).  
  Params: upper_reflection = sky colour, L* 70-95; lower_reflection = ground colour x 0.4-0.7; horizon_band = darkest dark 1-3 px adjacent to lightest light; highlight = 1-2 px at 512  
  Applies to: chrome, silver, steel armour, robots, cars, kettles, trumpets. Size: all.  
  Measure: per metal object: L* range >= 60, adjacency of p2 and p98 pixels, upper half hue near sky hue  
  pydraw: materials.py metal = luminance remap to grey; matpx.metal = per-row streak + dark pixel; stilllife METAL darkens a mid band x0.7; nothing reflects the sky/ground. Seen: out/research21/form/r/512_07_base.png silver robot: grey-beige body with scattered dark scribbles (reads as cracked stone), no sky above / ground below; r/512_06_base.png armour: matte grey

- **form-046 coloured metals tint their reflections** [partial, p2; sources: robertson_htr, pbr, gurney_cl]  
  Rule: Gold, brass, bronze and copper tint EVERYTHING they reflect, including their highlight (warm near-white) and their dark reflections (deep saturated brown-orange, not grey); their shadow side is the tinted reflection of the dark surroundings, chroma high.  
  Params: gold_dark = L* 20-35 C* 30-45 hue ~70; gold_highlight = L* 92-98 slight yellow  
  Applies to: gold, brass, bronze, copper. Size: all.  
  Measure: hue of p5 and p95 pixels on the metal within 25 deg of the metal hue  
  pydraw: materials.py gold/bronze mix dark-to-light in the metal hue; formlight highlight colour is the key colour (not metal-tinted). Seen: out/research21/form/r/512_05_base.png brass kettle: faceted orange with tinted darks (good); r/512_17_base.png gold coins: yellow discs with brown darks and warm-white highlights (good)

- **form-047 glass and transparency** [partial, p2; sources: robertson_htr, gurney_cl, studio_mat, ctrlpaint]  
  Rule: Clear glass shows what is behind it, shifted and compressed (refraction) and slightly darkened/tinted; its thick edges and base are darker and more tinted (longer path); it carries 1-2 sharp highlights shaped like the window plus a secondary one on the opposite side; its cast shadow is lighter and tinted and holds a bright caustic spot; no outline. Dark bottle glass is nearly opaque with strong highlights.  
  Params: transmission = 0.8-0.95 of the background; edge_darkening = rim 10-20% of the width, -15..-30 L*; caustic = a spot +10-25 L* inside the cast shadow  
  Applies to: glass, bottles, wine glasses, windows, crystal ball, ice. Size: all.  
  Measure: background continuity across the glass mask; edge vs centre L*  
  pydraw: stilllife (see-through glass, darker edges, window streak, lighter tinted shadow); materials.py glass = opaque mix with pale cyan; matpx.glass = two diagonal glints. Seen: out/research21/form/r/512_03_base.png dark bottle (opaque, highlight ok); r/512_16_base.png crystal ball: table edge continues through it and the rim darkens (good) but no refraction, no caustic, and its cast shadow is as dark as an opaque one; r/512_22_base.png oil wine glass: the bowl floats with no rim ellipse or stem edge

- **form-048 water as a material** [partial, p2; sources: robertson_htr, minnaert, gurney_cl]  
  Rule: Water = Fresnel mirror + transparency: near the viewer you see into it (bottom, darker local colour), far away it mirrors the sky; reflections are vertical, upside down, one step darker for light objects and one step lighter for dark ones; ripples break reflections into horizontal dashes whose length grows toward the viewer; foam and highlights are the only near-whites.  
  Params: near_far_switch = reflection share rises from ~0.1 at the bottom of the frame to ~0.8 at the far shore  
  Applies to: lakes, sea, puddles, wet streets. Size: all.  
  Measure: vertical correlation of reflection with its source; near/far reflection share  
  pydraw: research19 L9/L10; skies/world water passes; Fresnel near/far missing. Seen: out/research21/form/r/512_12_base.png 'a lake reflecting snowy mountains': no lake drawn, snow field instead (content gap)

- **form-049 fur** [partial, p2; sources: gurney_cl, bucci, studio_mat, saint11]  
  Rule: Shade fur as the big form first (two families, wide soft terminator); draw strands/clumps only at the silhouette, along the terminator and at parting lines, following the growth direction; the silhouette is broken by tufts; backlit fur glows in a wide rim; dark fur gets its form from the sheen band and rim, white fur from coloured shadows.  
  Params: tufts = 1-3 px every 3-8 px of silhouette at 512; strand_zone = silhouette, terminator band, partings only  
  Applies to: animals, fur coats, teddy bears. Size: >= 48 px animals.  
  Measure: silhouette roughness; strand-texture energy by band  
  pydraw: materials.py fur = fbm value noise (no direction); craft.py tufts at the silhouette; G-buffer fdir exists for rigs. Seen: out/research21/form/r/512_08_base.png white cat: smooth outline, no fur edge, shadows grey-lavender

- **form-050 skin** [partial, p3; sources: gurney_cl, loish, bucci]  
  Rule: Skin = subsurface material: soft wide terminator with a saturated red-orange core band, reflected light warm, highlights small, soft and low-chroma on the bony high points, shadows never grey; the colour zones (rule 'colour zones of the face').  
  Params: terminator_hue = toward red 5-15 deg; highlight = L* +8-15 over lit, chroma -50%  
  Applies to: people. Size: >= 32 px figures.  
  Measure: terminator band hue and chroma on skin pixels (part id 14)  
  pydraw: stilllife SKIN highlight tinted; formlight generic; figure pipeline separate. Seen: out/research21/form/r/512_13_base.png woman: arms one flat tan with a darker edge

- **form-051 wood** [done, p3; sources: robertson_htr, gurney_cl, pixnote, hullfish]  
  Rule: Wood: matte to satin (raw: no highlight; varnished: one broad soft sheen band), grain lines follow the form (curving over turned legs, converging in perspective on planks), grain contrast strongest in the halftone, end grain darker, seams one ramp step darker with a lit edge on the side facing the light.  
  Params: varnish_sheen = a band 10-20% of the form width, +8-12 L*; grain_contrast = 1 ramp step  
  Applies to: furniture, barns, tables, chests. Size: all.  
  Measure: presence of sheen on varnished items; grain direction vs form axis  
  pydraw: matpx.wood (seams, knots, ramp-relative); stilllife WOOD (spec .995, mix .3). Seen: out/research21/form/r/512_11_pp.png barn boards with seams; r/512_01_base.png table

- **form-052 cloth by fibre** [missing, p2; sources: gurney_cl, zbrush_mat, robertson_htr, pixnote]  
  Rule: Cotton/wool: matte, soft terminator, no highlight. Silk/satin: high contrast, narrow bright highlights running along fold crests and a dark core right next to them, reflected light strong (sheen). Velvet: inverted, planes facing the viewer darkest and richest, grazing edges and fold ridges lighter (sheen at grazing). Leather: satin sheen + creases.  
  Params: silk_highlight = 1-2 px wide lines along fold crests at 512, L* +25-40; velvet_edge_sheen = +15-25 L* in the outer 10-20% of each fold  
  Applies to: clothing, drapery, flags, curtains. Size: all.  
  Measure: per cloth object: highlight width/contrast vs fibre word  
  pydraw: no fibre words in materials (silk -> 'plastic', velvet -> 'fur'); stilllife cloth is matte only. Seen: out/research21/form/r/512_13_base.png red SILK dress: flat saturated red with weak vertical folds, no crest highlights

- **form-053 stone and plaster** [done, p3; sources: gurney_cl, robertson_htr, hullfish]  
  Rule: Stone: matte, low chroma (C* 5-15), texture in the halftone, chipped edges catch a lit rim, courses/joints one step darker; marble adds subsurface (soft terminator, lighter shadow) and veins that follow no form.  
  Params: stone_C = 5-15; marble_shadow_lift = +5-10 L*  
  Applies to: castles, walls, statues. Size: all.  
  Measure: chroma of stone masses; joint darkness  
  pydraw: matpx.stone/rockface; materials.py stone/marble. Seen: out/research21/form/r/512_18_base.png castle: grey stone courses, low chroma (good), but front-lit although the sun sets behind it

- **form-054 plastic and glaze** [partial, p3; sources: robertson_htr, studio_mat, gurney_cl]  
  Rule: Plastic and glazed ceramic: saturated diffuse body (shadow chroma high), a small sharp WHITE (light-coloured) highlight and often a second soft reflection of the window; never turn the whole lit side white.  
  Params: highlight_area = 1-4% of the form; highlight_colour = light colour, not the body colour  
  Applies to: toys, pots, vases, teapots. Size: all.  
  Measure: highlight area share and chroma  
  pydraw: stilllife GLAZE (spec + sheen); materials.py plastic sets every pixel with l > .78 to white (big white areas). Seen: out/research21/form/r/512_04_base.png cup (glazed, fine)

- **form-055 highlights per material (size, edge, colour)** [partial, p2; sources: pixnote, endesga, robertson_htr, ctrlpaint]  
  Rule: Highlight size and sharpness come from roughness: chrome 1-3% of the form's width, hard; glass 2-5% hard; glaze/plastic 3-8% hard; wet fruit/skin of fruit 3-10% firm; skin 8-15% soft and dim; varnished wood 10-20% soft; cloth, raw wood, stone, fur: none. Non-metal highlights are the light's colour; metal highlights take the metal's tint. Pixel art: 76% of measured highlights are near-white; metal 1-2 px sharp; wood almost none; fabric minimal (pixnote).  
  Params: chrome = 1-3% hard; glass = 2-5% hard; glaze = 3-8% hard; fruit = 3-10% firm; skin = 8-15% soft; varnish = 10-20% soft; matte = none  
  Applies to: glossy objects. Size: all.  
  Measure: highlight blob size / object width and edge width per material  
  pydraw: formlight fl_gloss: one fixed 2x2 dot or 4 px streak for every glossy concept; stilllife per-material threshold. Seen: out/research21/form/r/512_01_base.png apple: large soft pink blob (~15% width) for a waxy apple

- **form-056 snow and ice** [partial, p3; sources: gurney_cl, minnaert]  
  Rule: Snow: the highest albedo in the scene; lit snow takes the light colour, shadowed snow the sky colour (blue by day, violet at sunset), crevices deeper blue (subsurface); snow bounces strong light into the shadow sides of things standing on it. Ice: glass rules + white fracture lines.  
  Params: snow_bounce = 0.3-0.4 of key into shadow sides  
  Applies to: snow scenes, snowmen. Size: all.  
  Measure: shadow side of objects on snow lifted vs on grass  
  pydraw: research19 L11 (picture level); bounce into shadow sides missing. Seen: out/research21/form/r/512_10_base.png snowman: lit snow warm, shadows violet (good); no bounce into the ball's shadow side

- **form-057 wet surfaces** [partial, p3; sources: gurney_cl, minnaert]  
  Rule: Wet = darker local colour (-10..-20 L*), slightly more chroma, much glossier: sharp reflections of light sources and bright verticals as vertical streaks.  
  Params: darkening = -10..-20 L*  
  Applies to: rain scenes, wet streets, puddles. Size: all.  
  Measure: street L* in rain vs dry  
  pydraw: research19 L9. Seen: out/research21/form/r/512_19_base.png rain: street darkened, faint puddles, no reflection of the red umbrella or the girl


### F. Pixel-art shading

- **form-058 shading stages by sprite size** [partial, p2; sources: pixnote, saint11, derekyu]  
  Rule: Number of shade steps per material by object height: <= 16 px: 2 (base + shadow); 32 px: 3 (highlight + base + shadow); 48 px: 3-4 (+ 2nd shadow); >= 64 px: 4-5 (bright highlight + highlight + base + 2 shadows). More steps only on bigger objects.  
  Params: 16px = 2; 32px = 3; 48px = 3-4; 64px+ = 4-5  
  Applies to: pixel art. Size: pixel object height in logical pixels (512 output at pixel scale 2-4: 128-256 logical px).  
  Measure: per object: number of distinct colours of its main material vs its logical height  
  pydraw: formlight pixel path uses 4 bands for every object regardless of size; ramps.snap merges by budget, not by size. Seen: out/research21/form/r/512_08_base.png: the small cat face and the big cat body get the same band count

- **form-059 ramp construction** [done, p3; sources: slynyrd, pixnote, saint11]  
  Rule: Build each material's ramp: pick the most saturated middle swatch first; lighter steps hue-shift toward the light colour by up to +20 deg per step (Slynyrd's ceiling) and lose saturation as brightness rises; darker steps shift toward the fill/shadow hue and keep or gain saturation; brightness steps shrink near the top; never combine maximum saturation with maximum brightness.  
  Params: hue_step = +10..+20 deg toward the light; sat_curve = peak mid-ramp; val_steps = shrinking toward the top; shadow_step_L = median -16.5 HSL L per step (pixnote, 16x16 sprites)  
  Applies to: pixel art. Size: all.  
  Measure: per ramp: hue difference per step and sat curve  
  pydraw: ramps.py (_ramp, _shape with hue shift by light); pixelcraft ramp rule. Seen: out/research21/form/r/512_01_pxr.png apple ramp

- **form-060 one pixel grid for every pass** [missing, p1; sources: lospec, saint11, derekyu]  
  Rule: Every element of a pixel picture (objects, shadows, glows, dithers, texture marks) lives on the same pixel grid at the same pixel size; no pass may paint at a coarser or finer block size ('mixels').  
  Params: pixel_size = one logical pixel size per picture  
  Applies to: pixel art. Size: all.  
  Measure: block-size estimate per region (run-length histogram of equal-colour runs) must be one value  
  pydraw: stilllife._contact (contact occlusion on a 0.5 cm world grid, two thresholded levels) paints at ~4x the picture pixel size; owner: stilllife.py (or a grid-snap check in ramps.snap). Seen: out/research21/form/r/512_00_base.png egg and r/512_01_base.png apple: a dark halo round the footprint is drawn in ~16 px blocks while the objects use ~4 px pixels; still there in r/512_00_pxr.png and at 1024 (r1024/a_white_egg_on_a_table.png, ~32 px blocks). Source: stilllife._contact rasterises its contact occlusion on a 0.5 cm world grid with two thresholded levels (.62/.82)

- **form-061 banding** [partial, p2; sources: derekyu, saint11, lospec]  
  Rule: Avoid banding: two neighbouring ramp-step boundaries must not run parallel at a constant offset following the outline (that reads as rings, not form); vary band widths (wider light bands, narrower shadow bands), break boundaries with clusters, and never let a band be the same 1-2 px width all the way round.  
  Params: band_width_cv = >= 0.3 along a boundary; parallel_offset = no constant offset > 60% of the length  
  Applies to: pixel art. Size: all.  
  Measure: distance between consecutive band boundaries along the normal: coefficient of variation  
  pydraw: pixelcraft clusters/aa; formlight bands from N.L produce concentric rings on round silhouettes. Seen: out/research21/form/r/512_00_base.png egg: concentric equal-width rings round the light spot

- **form-062 selective outline** [done, p3; sources: derekyu, saint11, lospec]  
  Rule: Sel-out: the outline is a dark step of the object's own ramp, lighter (or absent) on the lit side, darkest at the underside and the shadow side; pure black only at very small sizes or in a deliberately bold style.  
  Params: lit_side = local ramp step -2; shadow_side = ramp darkest; black_only_under = 16 px objects  
  Applies to: pixel art. Size: all.  
  Measure: outline colour hue = object hue, L* by side  
  pydraw: pixelcraft.selout_colors. Seen: out/research21/form/r/512_08_base.png cat outline

- **form-063 dither only for big gradients** [done, p3; sources: lospec, derekyu, slynyrd]  
  Rule: Dither (checker, 1-2 px bands) only to smooth a transition between two ramp steps over a large area (sky, ground, a big wall); never inside small forms or as noise texture.  
  Params: min_region = >= 32 px wide in logical pixels  
  Applies to: pixel art. Size: all.  
  Measure: checker pattern share inside objects < 2%  
  pydraw: ramps gdither OFF by default; picplan/skies dither only bands. Seen: out/research21/form/r/512_10_base.png sky bands

- **form-064 pixel anti-aliasing** [done, p3; sources: derekyu, saint11]  
  Rule: Hand AA: at the steps of a curved edge add one intermediate colour pixel per step (inner AA, never on the outer edge against an unknown background); straight lines and corners stay crisp.  
  Params: aa_per_step = 1 px of the mid colour  
  Applies to: pixel art. Size: all.  
  Measure: count of intermediate pixels on curved runs  
  pydraw: pixelcraft aa rule. Seen: out/research21/form/r/512_01_base.png apple edge


### G. Cel / anime shading

- **form-065 cel shading: one shadow tone + optional second** [partial, p2; sources: celguides, leeuwe, artofanime]  
  Rule: Anime/cel: per colour region the base plus ONE shadow tone with a hard boundary (multiply of a picked desaturated blue-violet or mood colour at ~50-70% strength), an optional darker 2nd shadow only in occlusions and deep folds, and one highlight; shadow shapes are designed (smooth curves, no gradients); characters cel, backgrounds may be painted.  
  Params: shadow_multiply = desaturated blue-violet (hue 250-290, C* 10-25) at 50-70%; second_shadow = occlusion only, -10..-15 L* further; highlight = 1 shape, hair/eyes/glossy only  
  Applies to: anime, cel shaded, cartoon, comic. Size: all.  
  Measure: colours per region <= 3-4; boundary width 0-1 px  
  pydraw: pydraw/figure/style_anime.py (portraits only); scene prompts with 'anime ... cel shaded' route to the default pixel finish. Seen: out/research21/form/r/512_20_base.png 'anime girl ... cel shaded': renders as a flat poster with outlines; a tiny figure with one grey shadow on a white top; no cel shadow design

- **form-066 cel shadow placement** [partial, p3; sources: celguides, leeuwe, loish]  
  Rule: Place cel shadows from the light plus design: under the chin, below the hair fringe on the forehead, the far side of the face and body, under the arms and inside sleeves, the lower part of skirts; skin shadows warmer/redder than the generic shadow colour; a thin rim of light colour on the light-side edge when backlit.  
  Params: skin_shadow_hue = +10-20 deg toward red vs the generic shadow  
  Applies to: anime figures. Size: >= 64 px figures.  
  Measure: presence of the canonical shadow shapes per part id  
  pydraw: figure/style_anime.py (portraits). Seen: out/research21/form/r/512_20_base.png (figure too small for the rule)

- **form-067 hair highlight band** [partial, p3; sources: celguides, loish]  
  Rule: Glossy hair gets a highlight band (the 'angel ring') across the crown about one third down from the top of the head, following the head's curve and broken by the strands into zig-zag or teardrop shapes, in a lighter step of the hair colour (not white unless very glossy).  
  Params: position = ~1/3 from the top of the hair mass; colour = hair ramp +2 steps  
  Applies to: anime, portraits, figures with dark glossy hair. Size: >= 48 px heads.  
  Measure: band of the lightest hair step crossing the hair mask  
  pydraw: pydraw/figure (anime portraits); scene figures none. Seen: r/512_13_base.png woman: dark hair one flat value


### H. Finishes and order of work

- **form-068 finish ladder** [missing, p1; sources: ctrlpaint, schmid_ap, sycra, pixnote]  
  Rule: Render each object at a finish level chosen by its size on screen, its role and the style: L0 silhouette/notan (1-2 values); L1 three values (light, shadow, cast); L2 five values (+ halftone, core/reflected); L3 + occlusion, highlight, edge variety; L4 + texture, material marks, colour temperature variation. Size defaults (smallest side in output px at 512): < 12 px L0, 12-32 L1, 32-80 L2, 80-160 L3, > 160 L4; focal object +1 level, background objects -1; at 1024 the thresholds double.  
  Params: L0 = <12 px; L1 = 12-32; L2 = 32-80; L3 = 80-160; L4 = >160 (x2 at 1024)  
  Applies to: all. Size: all.  
  Measure: per object: number of value steps and presence of highlight/occlusion vs its size and role  
  pydraw: formlight renders every object with the same 4-band model; craft.py focal budget only scales marks. Seen: out/research21/form/r1024/a_white_egg_on_a_table.png vs r/512_00_base.png: the same 4-5 rings at both sizes (the bigger render is the 512 one scaled, not more finished)

- **form-069 styles as finish presets** [partial, p2; sources: ctrlpaint, celguides, hullfish, watercolour_light]  
  Rule: Each style fixes a finish ceiling and its own way to show the families: flat vector L0-L1 (two flat values, no gradients); cel/anime L1 + highlight; pixel by object size (rule 'finish ladder'); ink: lights left as paper, shadow family by hatching density, cast shadows solid or cross-hatched; watercolour: lights reserved as paper, the shadow family laid as ONE transparent glaze per object; oil/gouache: L3-L4 with thin shadows and thick lights.  
  Params: ink_shadow_hatch_layers = 1-2 halftone, 3-4 shadow; watercolour_shadow = one glaze, value -20..-35 L*  
  Applies to: styles. Size: all.  
  Measure: per style: value-step count and texture per family  
  pydraw: gbuf media (ink hatch layers by darkness, watercolor, oil) read the lightmap; no finish ceiling per style. Seen: out/research21/form/r/512_21_base.png watercolour teapot: white highlight reserved (good) but the shadow side is granulated like the light, not one glaze; r/512_22_base.png oil: same stroke texture in lights, shadows and background

- **form-070 paint thin in shadows, thick in lights** [partial, p3; sources: speed_op, schmid_ap, macpherson]  
  Rule: In painted media keep the shadow family smooth, thin and quiet (few, large, low-contrast strokes, transparent colour) and put the visible brushwork, impasto and broken colour in the lights; stroke size and texture contrast are larger in the light family.  
  Params: stroke_texture_ratio_lit_to_shadow = >= 2  
  Applies to: oil, gouache, impressionist. Size: >= 512.  
  Measure: high-pass energy lit vs shadow family per object  
  pydraw: media_paint oil (G-buffer strokes) - no explicit family split checked. Seen: out/research21/form/r/512_22_base.png pear: stroke texture equal in light and shadow; r/512_14_base.png portrait: impasto everywhere incl. background

- **form-071 hatching follows the form and the light** [done, p3; sources: dodson, edwards, hullfish]  
  Rule: Ink tone: leave the lit family as paper, hatch the halftone with one layer following the form's cross-contour, add a second crossing layer in the shadow, a third/fourth or solid black in cast and occlusion shadows (Edwards' cross-hatching scale); line weight heavier on the shadow side of contours.  
  Params: layers = lit 0, halftone 1, shadow 2, cast 3, occlusion 4/solid  
  Applies to: pen and ink, engraving, pencil. Size: all.  
  Measure: hatch layer count per family  
  pydraw: inkmedia/hatch.py (layers .16/.42/.66 by darkness, gaps toward the light, form_k lightness per object). Seen: research19 media lane

- **form-072 render the light effect, not the object** [partial, p3; sources: macpherson, schmid_ap, speed_psd]  
  Rule: Order per object: (1) silhouette in the local colour of its family, (2) shadow shape as one value, (3) light family halftones, (4) core, reflected light and occlusion, (5) highlights and accents last; each step only if the finish level allows it. Never add detail before the families read.  
  Params: order = silhouette, shadow shape, halftones, core/reflected/occlusion, highlight/accents  
  Applies to: all. Size: all.  
  Measure: ablation: removing steps 3-5 should leave a readable 2-value object  
  pydraw: formlight.apply runs bands, bounce, lift, terminator, contact, highlight in one pass; matpx marks after; no finish gating. Seen: code reading

- **form-073 squint check per object** [missing, p2; sources: dodson, speed_psd, carlson]  
  Rule: After rendering, blur each object (sigma = 1/15 of its height) and threshold at its own Otsu value: the result must be one light shape and one shadow shape arranged as the key light predicts (shadow on the side away from the light). If not, simplify (merge small shapes into their family) before finishing.  
  Params: sigma = object height / 15; components = 1 light + 1 shadow (+1 per separate form)  
  Applies to: all. Size: all.  
  Measure: per object squint test (formmeasure extension)  
  pydraw: picture-level notan in picplan pp_notan; no per-object check. Seen: out/research21/form/r/512_09_base.png horse (fails: mottled)


### I. Additions (overcast, tone plan, family bands, colour bleeding)

- **form-074 diffuse (overcast) light models by halftone and occlusion** [partial, p2; sources: speed_psd, gurney_cl, hogarth]  
  Rule: Under a large diffuse source (overcast, shade, a big north window far away) there is little shadow family: model the form with 2-3 gentle halftone steps (8-15 L* total) that darken as the surface turns from the sky (up-facing lightest), plus strong occlusion at contacts and in hollows; no cast-shadow shapes, no highlights except a broad soft sheen on glossy things; local colour is at its richest.  
  Params: lit_range = 8-15 L* over the form; up_vs_side = up-facing planes 5-10 L* lighter; occlusion = the main dark  
  Applies to: overcast, fog, shade, rain. Size: all.  
  Measure: per object: total L* range 8-15, no cast shadows, occlusion darkest  
  pydraw: formlight has no overcast key (only day/sunset/night/indoor); picplan key record has overcast/fog families. Seen: out/research21/form/r/512_19_base.png rain: umbrella gores keep strong sunny plane contrast under an overcast sky

- **form-075 tone plan of an object against its ground** [partial, p2; sources: loomis_ci, speed_psd, dodson]  
  Rule: Choose one of Loomis's four plans per subject: light object on dark ground, dark object on light ground, light on light held by a few dark accents, dark on dark held by a few light accents (rim, highlight); then shade the object so its LARGER family opposes the ground (a light-on-dark subject keeps >= 60% of its area in the light family).  
  Params: plans = L/D, D/L, L/L+dark accents, D/D+light accents; dominant_family_share = >= 60%  
  Applies to: subjects. Size: all.  
  Measure: subject family shares vs ring background L*  
  pydraw: picplan pp_break pushes the surround; formlight does not choose the subject's dominant family. Seen: out/research21/form/r/512_07_base.png robot at sunset: mid-grey robot on mid-value sky, neither plan

- **form-076 compress the families into the plan's bands** [partial, p2; sources: gnomon_fowkes, carlson, macpherson]  
  Rule: After per-object shading, map every object's light family into the picture plan's light band for its plane and its shadow family into the shadow band (keep each object's internal order); within one plane all lit sides share a band 15-25 L* wide and all shadow sides another, with the gap between them kept.  
  Params: band_width = 15-25 L*; gap = >= 20 L* day  
  Applies to: all. Size: all.  
  Measure: per plane: overlap of lit and shadow bands across objects  
  pydraw: picplan pp_values moves region medians (whole object, not per family). Seen: out/research21/form/r/512_*_pp.png: pp darkens grounds and keeps the subject's internal contrast as drawn

- **form-077 colour bleeding from neighbours** [partial, p3; sources: gurney_cl, bucci, robertson_htr]  
  Rule: A coloured lit surface next to an object tints that object's shadow side (and to a lesser degree its halftone) with its colour, strength falling with distance (within ~0.3 of the object's size): a red cloth reddens the underside of a white egg, green grass greens the belly of a white horse, a sunlit wall warms the shadow side of a figure beside it.  
  Params: reach = <= 0.3 x object size; strength = 0.1-0.3 x neighbour lit albedo  
  Applies to: all. Size: all.  
  Measure: hue of shadow pixels near a coloured neighbour shifts toward it  
  pydraw: formlight fl_bounce uses the ground colour under the object only; stilllife bounce from the table/cloth. Seen: out/research21/form/r/512_08_base.png white cat on a red rug: belly shadow lavender-grey, no red bounce


## 4. Source catalogue

Access: full = read in full this session (or in research 19 where noted); preview = table of contents / summary page / search snippets read; toc = chapter list verified, lesson content from memory; memory = not verified online this session. Every 'memory' source is marked so; its rules carry numbers that are ranges across several sources.

| key | title | author | year | access | URL | lessons extracted |
|---|---|---|---|---|---|---|
| gurney_cl | Color and Light: A Guide for the Realist Painter | James Gurney | 2010 | toc | https://www.simonandschuster.com/books/Color-and-Light/James-Gurney/9780740797712 | form principle, cast/occlusion shadows, reflected light, light from below, spotlighting, limits of the form principle, local colour, colour temperature, gamut masks, translucency/subsurface, transmitted light, specular, caustics, colour zones of the face, green/blue shifts (chapter outline verified from a library record (Tradition, Sources of light, Light and form, Elements of color, Paint and pigments, Color relationships, Premixing, Visual perception, Surfaces and effects, Atmospheric effects, Light's changing show); lesson content from memory) |
| gurney_blog | Gurney Journey (blog posts: complementary shadows, induced color, golden hour, moonlight, relative color temperature on skin tones, Guptill on architectural shadows) | James Gurney | 2007-2024 | full | https://gurneyjourney.blogspot.com/2017/07/relative-color-temperature-on-skin-tones.html | colour temperature exceptions, induced colour, skin temperature zones (several posts read in research 19; the skin-temperature post read in full this session (zones, cool halftones, warm shadows under north light, be skeptical of fixed rules)) |
| robertson_htr | How to Render: The Fundamentals of Light, Shadow and Reflectivity | Scott Robertson, Thomas Bertling | 2014 | toc | https://www.thebookcatapult.com/book/9781933492834 | light sources, terminator, core shadow, form vs reflective highlight, shadow construction, value scale on forms, Fresnel, matte/glossy, chrome, glass, water, indoor reflections (two-part structure (light and shadow; reflectivity and materials) from the publisher; sections 'Terminator and Core Shadow', 'Form Highlights', 'Reflective Highlight' from a partial TOC; content from memory) |
| loomis_sd | Successful Drawing (Three Dimensional Drawing) | Andrew Loomis | 1951 | memory | https://archive.org/details/loomis_successful_drawing | light on the basic forms (sphere, cube, cylinder, cone), the five tones (light, halftone, shadow, reflected light, cast shadow) plus highlight, shadow projection |
| loomis_fd | Figure Drawing for All It's Worth (Light and shade on the figure) | Andrew Loomis | 1943 | memory | https://archive.org/details/loomis_FIGURE_draw | single light source, simple light and shadow masses on the figure, planes, value keys |
| loomis_ci | Creative Illustration (Tone chapter) | Andrew Loomis | 1947 | memory | https://archive.org/details/loomis_creative_illustration | tone keys, 4-tone plans, light against dark |
| speed_psd | The Practice and Science of Drawing | Harold Speed | 1913 | full | https://archive.org/stream/practicescienceo00speeiala/practicescienceo00speeiala_djvu.txt | mass drawing, half tones belong to the lights, darkest shadow next to the light, reflected light lightens the middle of the shadow, highlights inside the contour, cast shadows dark, hollows darker, diffuse light = modelling in half tone, edges lost and found, background chosen to show the contour (chapter list and chapters III-VIII read in full text (archive.org); chapters IX-XIX not reached this session) |
| speed_op | Oil Painting Techniques and Materials (The Science and Practice of Oil Painting) | Harold Speed | 1924 | memory | https://archive.org/details/scienceandpracti00speeuoft | tone values, edges, paint thin in shadows and thick in lights, simple big masses first, colour as variation on tone |
| schmid_ap | Alla Prima: Everything I Know About Painting | Richard Schmid | 1998 | memory | https://www.richardschmid.com | the four variables (drawing, values, colour, edges), comparison against the range, edges (hard, soft, lost), temperature turns form, shadows simple and transparent, finish relative to the focal area |
| macpherson | Fill Your Oil Paintings with Light and Color | Kevin Macpherson | 1997 | memory | https://www.kevinmacpherson.com | light key and colour of light first, colour notes (value, hue, temperature, intensity), 3-value thumbnails, shadows unified, paint the light effect not the object |
| carlson | Carlson's Guide to Landscape Painting | John F. Carlson | 1929 | memory | https://archive.org/details/carlsonsguidetol0000carl | theory of angles (plane values), uprights darkest, form in trees as masses (theory of angles covered in research 19 from secondary summaries) |
| dodson | Keys to Drawing | Bert Dodson | 1985 | memory | https://www.penguinrandomhouse.com/books/730143/keys-to-drawing-by-bert-dodson/ | shadow shapes as shapes, light logic, cast shadows describe the surface, minimum three values, line weight with light, hatching follows form, squint |
| edwards | Drawing on the Right Side of the Brain | Betty Edwards | 1979 | memory | https://www.drawright.com | five perceptual skills (edges, spaces, relationships, lights and shadows, gestalt); light logic (highlight, cast shadow, reflected light, crest shadow); cross-hatching value scale |
| ctrlpaint | Ctrl+Paint video library | Matt Kohr | 2011-2020 | toc | https://www.ctrlpaint.com/library | form/value/light, shadow properties, shadow edges, lost edges, colour relativity, white objects, material spheres, glossiness, finish levels (library titles verified (Form, Value and Light; Shadow Properties; Hard and Soft Shadow Edges; Lost Edges; Color Relativity; Painting White Objects; Material Spheres; Studying Glossiness 1-3; Basic Rendering 1-4); lesson content from memory) |
| bucci | Marco Bucci painting videos (value grouping, colour notes, edges, light and colour) | Marco Bucci | 2016-2024 | memory | https://www.youtube.com/@marcobucci | value groups, reflected light belongs to the shadow family, colour notes, edges turn vs cut, subsurface |
| proko_ls | Elements of Light and Shadow | Stan Prokopenko | 2013 | full | https://www.proko.com/course-lesson/elements-of-light-and-shadow | terminator, form shadow, cast shadow, centre light, halftones, highlights, reflected light, core shadow, occlusion; value numbers on a 0-10 scale |
| proko_edges | Edges (Intro, Parts 1-3, The 4 Types of Edges in Painting) | Proko / Morgan Weistling | 2020-2023 | preview | https://www.proko.com/course-lesson/the-4-types-of-edges-in-painting | four edge grades, lost edges in shadow (paywalled; titles and summary lines only: hard, firm, soft, lost; soften transitions and lose edges in shadows to guide the eye) |
| sycra | Sycra Yasin shading and value videos (pillow shading, value structure, rendering) | Sycra Yasin | 2011-2016 | memory | https://www.youtube.com/@Sycra | planes before blending, avoid pillow shading, render to the focal point |
| leeuwe | Mitch Leeuwe colour and lighting tutorials | Mitch Leeuwe | 2018-2024 | memory | https://www.artstation.com/mitchleeuwe | pick shadow colours by hue shift not black, light colour over local colour, simplified cel lighting for illustration |
| slynyrd | Pixelblog 1 - Color Palettes | Raymond Schlitter (Slynyrd) | 2018 | full | https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes | 9-swatch ramps, +20 deg hue shift per step, saturation peaks mid-ramp, brightness steps shrink near the top, high brightness = lower saturation, X pattern, neutrals from a flipped desaturated ramp |
| pixnote | Shading and Lighting (measured pixel-art shading) | pixnote.net | 2024 | full | https://pixnote.net/en/learn/shading | stages by sprite size, highlights per material (measured), pillow shading test, hue shift toward cool, median lightness drop per shadow step, saturation kept, light direction |
| lospec | Lospec pixel art tutorials (shading tag, 96 tutorials) | Lospec (index of many authors) | 2016-2024 | toc | https://lospec.com/pixel-art-tutorials/tags/shading | bevels by highlight (Endesga), material highlights (Endesga), sphere shading with dither and hue shift (Royal Den), clouds and vegetation (saint11) |
| saint11 | saint11 pixel art tips (shading, clouds, vegetation, space) | Pedro Medeiros | 2016-2018 | memory | https://saint11.org/blog/pixel-art-tutorials/ | light from one side, cluster shading not pillow, highlights sparing, hue shift |
| derekyu | Pixel Art Tutorial | Derek Yu | 2007 | memory | http://makegames.tumblr.com/post/42648699708/pixel-art-tutorial | light source, avoid pillow shading, selective outline, anti-aliasing, limited dithering (page refused automated fetch (403)) |
| endesga | Pixelart quicktips: Bevels, Highlights | Endesga | 2018 | preview | https://twitter.com/ENDESGA/status/970587652813570048 | highlight shape and size by material; bevel highlights on hard edges |
| celguides | Anime cel-shading guides (Clip Studio Tips, MediBang, Unity Toon Shader docs) | various | 2017-2024 | full | https://docs.unity3d.com/Packages/com.unity.toonshader@0.13/manual/GettingStarted.html | 1st and 2nd shadow, shadow colour, hard edges, hair highlight, rim light (search summaries of several guides: multiply shadow layer of a picked desaturated blue/purple ~50% opacity, a 2nd darker shadow, 2-3 shades per colour, hard boundaries, hair highlight shapes, angel ring as a hair-lustre feature) |
| albers | Interaction of Color | Josef Albers | 1963 | memory | https://yalebooks.yale.edu/book/9780300179354/interaction-of-color/ | relativity of colour, simultaneous contrast, one colour as two, two colours as one |
| chevreul | The Principles of Harmony and Contrast of Colours | Michel Eugene Chevreul | 1839 | memory | https://archive.org/details/principlesofharm00chev | simultaneous contrast: neighbours push each other toward their complements and apart in value |
| jacobs | Light for the Artist | Ted Seth Jacobs | 1988 | memory | https://archive.org/details/lightforartist0000jaco | light families, shadow edge as the terminator, form in light vs form in shadow |
| hogarth | Dynamic Light and Shade | Burne Hogarth | 1981 | memory | https://archive.org/details/dynamiclightshad0000hoga | six light types (single source, double source, flat, rim, plastic, sculptural), shadow shapes, ambient light |
| gnomon_fowkes | How to Draw and Paint Light (Gnomon workshop) | Nathan Fowkes | 2014 | memory | https://www.thegnomonworkshop.com | two families, value compression, light colour first |
| poole | Painting materials / colour and light breakdowns (Lighting for artists videos) | Jeff Watts / Watts Atelier | 2015-2023 | memory | https://www.wattsatelier.com | planes of light, core shadow, shadow edges by form |
| pbr | Physically Based Shading in Theory and Practice (SIGGRAPH course notes) | Hoffman, Burley et al. | 2010-2017 | memory | https://blog.selfshadow.com/publications/s2013-shading-course/ | Fresnel F0 4% dielectrics, metals tinted reflectance, roughness widens highlights, energy conservation (used for the material parameter ranges (albedo, roughness, Fresnel F0) behind the painters' material rules) |
| minnaert | Light and Color in the Outdoors | Marcel Minnaert | 1954 | memory | https://archive.org/details/natureoflightcol00minn | reflections on water, glitter paths, coloured shadows, contrast phenomena |
| hullfish | Rendering in Pen and Ink | Arthur Guptill | 1928 | memory | https://archive.org/details/renderinginpenin0000gupt | tone by line spacing and width, hatch direction follows planes, leave lights as paper, materials in line (wood, stone, glass, metal) |
| watercolour_light | Watercolor techniques for light (glazing light to dark) | general watercolour texts (e.g. Zbukvic, 'Mastering Atmosphere and Mood in Watercolor') | 2008 | memory | (no URL, from memory) | reserve whites for highlights, paint light to dark, shadows as a single transparent glaze |
| loish | Loish colour and light process notes (art book 'The Art of Loish') | Lois van Baarle | 2016 | memory | https://loish.net | rim light and coloured light on stylised characters, saturated terminator on skin |
| artofanime | Anime background painting (Studio Ghibli / Kazuo Oga style breakdowns) | various | 2000-2020 | memory | https://www.youtube.com/results?search_query=kazuo+oga+painting | painted backgrounds vs cel characters: characters 2-tone cel, backgrounds fully rendered |
| drawpaint_edges | Edges in Art - Everything You Need to Know | Dan Scott (Draw Paint Academy) | 2019 | preview | https://drawpaintacademy.com/edges/ | hard / soft / lost definitions; judge edges relative to neighbours |
| studio_mat | Material spheres studies (Ctrl+Paint 'Material Spheres', common art-school exercise) | various | 2012-2022 | memory | https://www.ctrlpaint.com/library | one sphere per material under one light: matte, plastic, glass, chrome, gold, fur, skin, velvet, wood |
| zbrush_mat | Velvet, silk, satin rendering tutorials (fabric rendering guides for illustrators) | various | 2015-2023 | memory | https://www.youtube.com/results?search_query=how+to+paint+silk+velvet | silk: narrow bright highlights on fold crests and dark cores; velvet: grazing edges light, facing planes dark |

## 5. Skipped lessons (cannot apply to a still image made by code)

- Edwards: upside-down drawing, blind and modified contour drawing, perception exercises [edwards]: they train a human observer's attention; code has no perception habit to unlearn. Their output rule (draw what is seen as shapes) is covered by shadow-shape rules.
- Speed: visual memory training (ch. XVIII) [speed_psd]: memory exercise for the painter, nothing to execute in a still image.
- Speed Oil Painting / Schmid / Macpherson: materials, mediums, brushes, palette knife, solvents, canvas preparation, varnish [speed_op]: physical paint handling; the only transferable parts (thin shadows, thick lights; stroke size) are kept as the rules 'paint thin in shadows, thick in lights' and 'styles as finish presets'.
- Macpherson / Schmid / Carlson: plein-air logistics (time limits, easel set-up, painting the changing light fast) [macpherson]: procedure under time pressure in the field; pydraw has no clock. The rule 'decide the light effect first and keep it' is kept (R19 key record).
- Pigment mixing (subtractive colour, mixing greens, Zorn mixtures as paint recipes) [gurney_cl]: pydraw mixes light in RGB/OKLab; the palette-limiting idea is in R19 C6. Pigment physics (Kubelka-Munk) only matters for a future paint simulation.
- Ctrl+Paint: photo textures, warp tool decals, overlay layers [ctrlpaint]: need image inputs; generation stays pure code.
- Gurney: painting from observation with colour checkers / premixing strings [gurney_cl]: studio workflow for a human mixing paint; the result (planned colour strings per family) is the rule 'local colour vs light colour'.
- Lighting set-ups for photography/models (north window, studio lamp placement) [hogarth]: set-up advice; the resulting light types are kept in the rule 'multiple lights: key, fill, rim'.
- Proko / Watts: practice drills (value scales, sphere studies by hand) [proko_ls]: drills; their measured outcome (value ladders) is kept.

## 6. Where this lane contradicts or refines research 19 / 20

- **Refines R19 L2 (pixel shade steps).** R19 says 4 steps at 32 px and 3 at 16 px. pixnote (read in full this session)
  measures 2 stages at 16x16, 3 at 32x32, 3-4 at 48, 4-5 at 64+. R19's count includes the outline/core; the ladder in
  rule 'shading stages by sprite size' counts fill steps only, outline extra.
- **Refines R19 P1 (ramps).** Slynyrd (read in full): saturation peaks mid-ramp BUT darker swatches generally carry
  more saturation, and high brightness must drop saturation; pixnote measured shadow steps keep or raise saturation
  (raised in 33% of pairs). So a ramp's dark end is not desaturated; R19's 'saturation peaking mid-ramp' must not be
  implemented as symmetric falloff.
- **Sharpens R19 C2 / L6 against pydraw.** R19 says a single warm source in a dark room gives warm-dark shadows.
  pydraw/formlight.py apply() gives every indoor object warm lights and BLUISH shadows ([.72,.7,.8]) whatever the
  source, while pydraw/stilllife.py does the opposite (cool window light, warm shadows). Two lighting conventions
  coexist; the light record must choose.
- **Chroma at the terminator (source conflict).** Gurney (Color and Light, from memory) and painters' practice put the
  highest chroma in the halftone/terminator; a Proko community note puts it on the plane facing the light. Kept the
  terminator/halftone rule (it is what pydraw's pixel path already does, x1.25) but measured: in the smooth G-buffer the
  terminator band is LESS saturated than the lit side (apple C* 45 vs 59) because the boost only runs in the pixel path.
- **R20 'contact shadow barely matters by the global numbers'.** Agreed for global metrics; occlusion was lowered to
  priority 2 here. It still is the darkest accent at every contact in every source (Proko value 0), and the egg and
  cat renders show none, so it stays a rule.
- **Agrees with R20 E** (designed shadow shape per part, not a lit/dark split with a rim stripe on every limb): the
  horse render shows exactly that stripe on the legs, on the side away from the sun (rule 'one key light, one direction').
- **New relative to R19:** R19 gave the families as picture-level bands. Measured per object, pydraw's still-life
  painter already separates families cleanly (egg gap 45 L*, no overlap), while figures and robots mix them (knight
  overlap +69 L*, robot +18): the family rule is satisfied where the renderer has analytic normals and fails where
  markings and drawn colours are kept unshaded.
