# pydraw overnight log (2026-11-23 -> 24)

Goal (user): general text->image function, procedural drawing only; iterate rules all night for prompt
following + aesthetics; benchmark versions by rule count; user tries prompts in the morning.
User asked mid-way: try pixel-art aesthetic -> now default style="pixel" (128px, outlines, palette, dither).

## Layout
pydraw/ understanding.py (parser, nouns from registry) | layout.py (pinhole camera, relations) |
scenes.py (11 settings) | compose.py (light, draw order, finish) | pixelart.py | registry.py + kit.py |
concepts/*.py (core.py mine; animals/vehicles/food/indoor/people written by 5 parallel agents) |
preview.py (dev sheet tool) | CONCEPTS.md (contract for concept authors)
bench_geneval.jsonl = GenEval 553 prompts with metadata (80 COCO classes).

## Versions (git tags, local repo, configured identity)
v1  smooth renderer, 9 concepts
v2-pre (commit) registry/pixel/settings refactor

## Benchmark plan
bench/ : render all prompts per version (multiprocess) -> VLM judge (Qwen3-VL-8B local GPU; GPU shared
with another session's job, ~22GB used) -> GenEval-style per-requirement questions (exists/count/color/position)
+ my own diverse prompt set (dev/held-out) + aesthetic score. Report score vs rule count per version.

## Results so far (judge Qwen3-VL-8B, FP rate ~1-2% on absent-object probes)
| ver | GenEval | diverse dev/heldout align | aes(gen) | rules | concepts |
| v1 smooth | 0.024 | .325/.246 | 6.22 | 28 | 9 |
| v2a | 0.850 | .838/.789 | 5.89 | 227 | 84 |
| v2 | 0.866 | .835/.785 | 5.92 | 234 | 84 |
| v3 | 0.893 | .840/.790 | 5.93 | 241 | 84 |
| SD1.5 ref | 0.475 | .911/.908 | 7.06 | - | - |
(official detector GenEval for SD1.5 ~0.43 -> judge is close to standard)
Note 18:47 UTC: my klein-9B download filled the disk to 0; killed + deleted my partial blobs. Other session's job
(pid 2716481 qwen21-bbox-lora generate.py) was gone afterwards - may have finished or died; tell user.
Next: breadth (concepts beyond COCO, new settings) + aesthetics; Parti-100 unseen set w/ VQAScore.

## 20:00-21:00 UTC
- wave 2 agents: animals2 (29), structures (22), objects2 (40), food2 (32) done; scifi+roles (people.py) running.
- framework: settings space/moon/underwater/savanna/kitchen/bathroom/bedroom/office; style words (watercolor, sketch,
  bw, sepia, pastel, neon, oil, realistic->smooth); implicit table in rooms; fallback lexicon (~300 nouns);
  holding/facing verbs; verb relations; pronouns; wall-hung; container-of; quantity phrases; stacks.
- aesthetics A/B (judge 1-10 on 90 prompts): pixel 6.10 vs smooth 5.54; dither12 +.07; grade +.13; tabletop
  window/picture/gingham +.08; soft sun +.02 -> ~6.36. Outline on helps (+.1).
- tools: app.py (local gradio playground), batch.py (prompts.txt -> folder + index.html).

## 21:00-22:10 UTC
- v4 (222 concepts) / v5 (229) judged: v5 geneval .903, diverse .955/.961, parti .241 (SD1.5 .632). Parti pixel vs smooth same (.246/.250).
- since v5: colorcheck (explicit only, confusable pull, glass protected), shapes+studio, materials, comic/pop styles,
  scenery features, wearing, portrait framing, camera/distance/sides/arrangement, negation, holder-with, action verbs->holding.
- wave 3 agents running: scenes.py aesthetics (owns scenes.py), weak COCO concepts, core.py redraw, misc3 breadth.
- report prompts in report/showcase.txt + styles.txt; bench/summary.py builds the table.

## 22:10-23:30 local CET (20:xx UTC)  [note: earlier headings guessed UTC wrong; box clock now says ~20:30 UTC]
- wave 3 done: scenes (+.17 aes), core redraw (breeds/variants), misc3 (49). fix-COCO agent still running.
- wave 4 running: animals3, objects4 (new files only).
- framework since: tests/ (parse + render all concepts), quoted text ignored, abstract compositions, wall/window,
  planets/smiley/yin-yang/microphone/trash can/tornado, landscape settings, sea creatures at sea, style adjectives,
  lone flyers airborne, position fixes (pinned below-things, size floors), lexicon growth.
- report/: build.py (renders galleries per version), make_page.py + template.html (needs narrative.json).
- TODO: v6 after fix agent; wave-4 people/compose agents; 4-seed final GenEval; report artifact.
- v6 judged: geneval .940 (position .98, color_attr .80), diverse .968/.946, parti .235. Parti-dev150 (train split) = .230;
  VQAScore is all-or-nothing per prompt: stand-ins (turkey->chicken) score 0, unmet details score 0.
- wave 4 running: animals3, objects4, people polish (owns person in people.py), compose/pixel aesthetics (owns compose/pixelart/shading).
- v7 (386 concepts, 1083 rules): geneval .928 (v6 .940; colors/counting dips mostly judge noise + hair-drier parse bug, fixed after),
  parti .270 (best), aes up (6.30/6.76/6.55). wave 5 running: QA agent (judge-driven concept fixes), misc5 breadth.
- plan: v8 after wave 5 -> 4-seed GenEval for v8 (+ SD1.5 2 seeds: ref_sd15, ref_sd15_s1 rendered) -> report build.
- v8 (446 concepts, 1188 rules): geneval 4-seed .931 (SD1.5 2-seed .471), parti .282 (best), heldout .916 (drop traced via
  parse traces only, not images: PARTS rule ate "candles", "in a" relation put windmill on a flower) -> fixed after v8.
- after v8: silhouette style, waterfall, court, flower fields, in-a semantics, pose from relation verbs, furniture->room,
  people setting rules. Wave 6 running: QA of misc5/objects4/animals3, new settings (owns scenes.py + SETTINGS dict).
- v9 report published (artifact D52DKSxdj93EqFZog9cbjy). v10 = default pixel res size/2 (256): geneval 4-seed .953, heldout .958,
  parti .320, aes 6.48/6.87/6.65. res 384 was worse (6.03). Pop art rewritten (mask-aware). wave 7 running: Parti-train failure fixes.
- v11 (477 concepts, 1307 rules): geneval 4-seed .952, parti .338, dev150 .393; report v2 published (same artifact).
  + expressions after v11.
- v12 = variation layer on by default (variants, arbitrary colours, time/season/setting, framing, mood; neutral light when colours named).
  v12: geneval 4-seed .949, parti .330, aes 6.55; same code variation=0 (v12n): geneval .952, parti .358 (best). dev150: .393 vs .388.
  diversity (mean pairwise L1 of 4 seeds): .036 -> .075. Report v3 published. Space updated to v12 (variation slider + 4 variations button), smoke-tested live.

## 2026-11-24 morning: wave 9 + pydraw3d (user: "doesn't have to be procedural drawing, any pure code")
- user rejected a hybrid with SD1.5's U-Net: generation stays pure code; learned models only as judges.
- concept atlas (bench/atlas.py, atlas_name.py): every concept alone, judge recog / unprompted naming / look.
  v12: name_ok .835, look 6.64 -> after wave 9A fixes: .868, 6.70. By setting: outdoor ~7.0 (= SD1.5 7.06), table 6.4, studio 5.8.
- pixel framework: table front edge (+.08 on table concepts), coloured contrasting studio backdrop (+.24 on studio set).
- wave 9B parser: clothes/hair/parts as attrs, actions, shape-of, full-of, back-references: partidev .398 -> .415.
- pydraw3d: NEW renderer. Same parse+layout, layout back-projected through the same pinhole into world space, concepts as
  SDF models, numpy ray marching, sun+sky light, soft shadows, AO, rim light, landscape bands, meadow flowers, back wall
  with cove indoors, adaptive AA + 0.7px softness. 24-prompt set (bench/r3_ab.py): look 5.65 (first) -> 6.69 adaptive
  (6.81 full 2x2 SS) vs pixel 6.68; caption match .999 vs .990. Judge A/B: AA +.47 (biggest), env +.20, rim +.10,
  DOF hurts (-.17/-.58). ~3-7 s/img after float32+einsum.
- 4 agents writing 3D models for the 80 GenEval classes (models_animals/vehicles/kitchen/indoor.py). Indoor done (26).
- 3D GenEval: v1 .857 (colours .79) -> v2 .926 with colour-check post-pass + pixel fallback (colours .93, color_attr .75);
  diverse dev/heldout .962/.945. Look on GenEval prompts 6.0 vs pixel 6.5 (street + bare single objects ~5.0).
  Since: street facades, beach shoreline, relation depth bug (only "on" shares depth). 90 concepts modelled.
- page: artifact DG4YdxqFKC1wZkpsjcMDmj (3D vs pixel, 16 prompts). Space NOT updated (needs OK).

## 2026-11-25: open vocabulary (user: "you're overfitting GenEval, think bigger"; CPU only, GPU belongs to user)
- pydraw/open_vocab.py: unknown noun -> WordNet hypernym path -> merged taxa -> generator FAMILY (pydraw3d/families/).
  Concept registered on the fly; 3D builds the family model, pixel draws it as a toon sprite (pydraw3d/sprite.py).
  Guards: colour compounds, "X of Y", worn items, mostly-verb/adj words, landscape/garment/person/material senses.
  Word taxa may pin a sense (synset=). 3D borrows family models for pixel-only hand concepts (famfill).
- 7 agents wrote ~45 families + ~4300 taxa: quadruped/primate/bat, bird/fish/pinniped/snake/lizard/turtle/frog/
  dinosaur/arthropod/mollusc/radial/worm, tree/shrub/flower/grass/rosette/cactus/vine/mushroom/fruit/bunch/leaf/rock/
  crystal/shell/wood, building/barrier/bridge/monument/furniture, vehicle/boat/aircraft/rocket/cycle/sled/device/
  firearm, vessel/tool/instrument, baked/dish/sandwich/sweet/drink/fooditem/book/sheet/framed/flag/box/bag/cushion/
  ball/gear/toy.
- Noun breadth (bench/nouns.json, 867 most frequent concrete WordNet nouns; heldout frozen, aggregate only):
  concept+specific family dev .36 -> .81, heldout .30 -> .69; root-only generic .46 -> .08 / .47 -> .17.
- GenEval parses unchanged (553/553); 26/26 parse tests.
- 3D painting algorithms (pydraw3d/paint.py): Hertzmann oil strokes, watercolour, pencil hatching, comic.
- bench/creative_frozen.txt: 119 creative prompts written before the families existed (never tune on them).

## 2026-11-25 wave 11: cinematography (pydraw3d/camera.py, knob cam=0 turns it off)
- After back-projection, a pure-code director re-photographs the 3D world: shot type from framing words
  (close-up/portrait/macro/wide/aerial/from below/isometric/eye level, read from the raw text, parser untouched) and from
  content (tabletop, single small thing, pets at eye level, large animals low angle, buildings/landscapes establishing).
- Composition = hand-written energy over surface point clouds sampled from each SDF (coarse grid + 4^3 refine):
  cut-off and edge tangents, z-buffer occlusion (counted things stay >75% visible), left/right + above order kept,
  size, thirds/golden centre of interest, headroom, lead room, horizon on a third / not through a head, balance,
  kissing subjects, empty-foreground. Random search 500 + local refine; ~0.3 s per image.
- Light from the camera frame: 3/4 key (profile animals lit on the visible flank), sunset back/side sun + rim, night rim.
  Depth cues: haze measured from the layout camera (pulling back does not fog the subject), out-of-focus foreground
  grass on the free side (not over subjects), lens vignette. Sheets: out/wave11_camera/pairs_*.png.
## 2026-11-25 wave 11: dictionary reader (pydraw/gloss.py) - appearance from WordNet's own text
- rule layer between the ancestors' taxa and the word's own hand taxon (hand still wins, key by key), applied to every
  open-vocabulary word in open_vocab.resolve (_with_gloss). Reads: the word's name, its gloss, the glosses of the
  synsets between it and its nearest taxon, part / substance meronyms. Hand grammar: modifier runs attach to the next
  region / part noun ("dark chestnut coat", "long neck", "two handles"), else to the whole; "red-breasted",
  "long-tailed", "crimson-and-grey", "cream-colored", "eel-shaped"; with / having / without; "smaller than X",
  "similar to X" (X's params if same family); clause cuts (feeds on, used for, that sells...), proper names
  ("Black Sea"), colour nouns ("osage orange"), alternatives ("yellow or purple" -> first).
- mapped per family: colours per region (belly/bib/mask/sock/tail/wing/head/bill/legs/flowers/bark/fruit/roof...),
  Part pat, parts (neck/legs/tail/ears/snout/horns/antlers/tusks/trunk/hump/mane/crest/spines/armour, bill shape,
  crest, fins, frill, hood, wings, antennae; flower bloom kind; tree crown; spout/lid/handles; sails/oars/funnels;
  towers/dome/columns/chimney; drawers/shelves...), proportions, material, setting, height.
- bench/gloss_coverage.py: WordNet noun leaves under animal/plant/artifact: 46% of drawable leaves get >= 1 change
  (no-own-taxon: animals 64%, plants 70%, artifacts 27%); excluding height-only changes (invisible alone): 38% overall
  (animals 49%, plants 62%, artifacts 20%). Spot check of 40 random changed leaves: ~35 right direction.
- sheets: out/wave11_gloss/sheet_picked.png (77 words, biased toward gloss-touched words), sheet_auto.png (44 most
  frequent single-word leaves, unbiased: only 12 change - common words have functional glosses).
- by eye: birds / mammals / flowers clearly gain (colours, red legs, white edelweiss on snow, fireweed spikes, loggia
  columns, muskrat brown in water); artifacts barely (gloss can't fix a wrong family; material colour only).
## wave 11 pose (bodies that DO things)
- pydraw3d/pose.py: canonical pose vocabulary + Rigid transforms, 2-bone IK, Model (parts + aspect/height/anchors),
  finish_posed (poses keep the STANDING scale: lying is low, rearing tall). pydraw/actions.py: parser post-pass, verbs ->
  pose / attrs["action"] / holding-in-mouth / chase (flee_from) / facing / shared things; hooked at the end of parse().
- quadruped: walk run jump crawl sit lie sleep rear upright howl graze swim carry (torso/neck/head groups + IK legs,
  open jaw, eyelids, wrapped tail). Hand-made animal models swap to their family when posed (interact.model_for).
- person: new models_person.py (IK limbs, outfits from attrs, hair colour/length, beard, child/old, expressions,
  hand actions wave/read/drink/eat/play guitar/violin/drums/flute, ride/cycle/sit/lie/kneel/dance, turn to face).
- bird (one leg, swim, sleep, peck, beak anchor), primate (hang from own tree, hand to mouth, wave), fish/frog/lizard
  pitch, snake body plans, seal sits up + nose anchor. 3D moon/crescent/star models (night prompts stay 3D).
- pydraw3d/interact.py: held things to hand/mouth/beak/nose anchors, riders' seat on saddle (or surface probe),
  animals rest on natural supports, groups share heading. Sheets: out/wave11_pose/pairs_dev.png, pairs_gen.png.
## wave 11 natural-image statistics (pydraw3d/natural.py, agent)
- photographic 3D renders only (style None/smooth/photo/realistic; knob nat=0 off, cam=0 textures only, sharp=, jq=, iso=).
- surfaces: 64^3 solid tiles synthesised to hand-written stats per material (slope, anisotropy, cross-scale coupling,
  skew/kurtosis via Cornish-Fisher + histogram matching, alternating subband-energy projection), 2 lookups 5.3x apart.
  Dead leaves (r^-3): 3D foliage balls for tree crowns, upright grass blades in log-depth octave bands, gravel/asphalt,
  distant tree line. Sand ripples, snow, wood fibre, plaster, facade grime as 2D PS-lite tiles with mips.
- camera: barrel 2.5% + lateral CA, MTF core+skirt, half cos^4 vignetting, 2x Bayer RGGB sensor (shot+read noise, ISO by
  light), OLPF, Malvar demosaic, 2x2 bin, inverse CCM, partial grey-world AWB (day), spectrum-sized sharpening, JPEG q88.
- AA edge threshold .06 -> .11 when on (textures are band-limited; else +60% re-shaded pixels). Time ratio on/off 0.99.
- spectrum (24 own prompts, bench/natural_spectrum.py): fit slope -3.12 -> -2.98 (natural ~ -2); textures alone -3.07.
  The gap is structural (big flat sky/wall areas, smooth models, AA/MTF), not fixable by surface texture alone.
## wave 11: generation as search (pydraw3d/search.py)
- plot3d(text, search=True | seconds) (default OFF): previews (72 px grid of the full-res camera, 1 ray/px, 90 march /
  12 shadow steps; ~0.1-0.8 s incl. critic) -> hand-written critic -> Metropolis search with restarts over the scene
  program (vseed, lseed, per-instance dx/dy/dd/ds nudges that carry what rests on them, yaw, sun, backdrop, colours of
  uncoloured VARY_COLOR things) -> full render of the best. Default renders bit-identical (hooks only fire with program=).
- critic terms (register more with @term(name, weight)): presence (px, occlusion vs object re-marched alone, frame cut),
  count (readable instances; copies merged with no visible edge), relation (left/right/above/on/under/behind/in front/next
  to in image space, graded), colour (named colour dominance before color_fix; ambiguous bindings), figure_ground,
  overlap (clipping / tangents / frame-edge grazing), prominence, aesthetic (size, balance). Hard finding = +4.
- proposals: 30% relation repair (move one side to where the relation holds), 30% critic-targeted nudges, rest random.
- bench/search_ab.py (38 own prompts x 2 seeds, 24 previews): hard flags 15/74 -> 0/74, mean score 2.03 -> 0.24.
  By eye: real fixes on hidden subjects (cat/sheep/dog behind X), ball under chair, lamp left of sofa, merged penguins,
  car in front of house, mug in front of laptop; partial on kites above lighthouse; neutral-to-worse taste in places
  (three dogs facing each other become a row; candle-behind-vase vase gets big). Critic blind to floating models.
- found: parse() is not idempotent in-process ("a cow in front of a barn" -> barn first, "red barn" on a 2nd parse,
  which has no 3D model -> pixel fallback). Pre-existing open-vocab state bug, not fixed here.
## wave 11: living worlds (pydraw3d/world.py, pydraw3d/interior.py)
- outdoor 3D scenes get a procedural WORLD; 25 biomes (meadow park farm cornfield village forest jungle mountains
  valley cliff ledge canyon desert savanna snow glacier arctic beach lagoon lake river harbour swamp volcanic
  underwater), picked from the prompt's own setting words first (cliff, lagoon, harbour...), else the coarse place.
- terrain = eroded macro heightmap (IQ derivative-damped fbm + stream-power incision with D8 flow + thermal) +
  biome shaping (flat stage under the subjects, cliff drop, lake basin, river channel, dunes, terraced strata) +
  impostor bumps (cones, lumpy crowns, corn plants in rows, houses with gable roofs, rocks, coral, kelp).
- rendering trick: camera at origin -> x/z constant along a ray -> world stored on a warped grid (u=x/z, v=log z);
  primary terrain hit = searchsorted in the column's running max of elevation angle (exact per column). Water
  reflections = per-column row scan with block maxima (exact, no stride aliasing). Shadows/AO of the world baked;
  subjects still SDF-marched (per-ray tmax = terrain hit), soft shadows/AO only near the subjects.
- traps found: an impostor smaller than ~2.5 grid rows becomes a one-row pillar (rows lengthen with distance) ->
  per-kind distance limit + canopy LOD; heightfield crowns near the camera read as green walls -> round crowns only
  far, near trees are real family-model "hero" trees at the frame edges (never conifers: needle SDF ~12 s);
  vertical-wall hits must look materials up inside the wall; world metres scale with the subject (frog = 10 units/m).
- dressing never duplicates a prompted concept (name + WordNet is-a check per dressing kind) and never stands in
  front of / right behind a subject (screen-u corridor).
- sky: lit cloud layer (self-shadowed), cirrus, sunset band, stars + milky way + moon, aurora curtains, volcano
  plume; weather: overcast/rain (wet ground, streaks), snowfall, fog; underwater: absorption fog, caustics, god
  rays, bubbles. Interiors: shelf/lamp/plant along the back wall, rug under subjects, paintings, curtains, a view.
- parser: ~35 setting nouns that were dropped (cliff, ledge, cornfield, village, lagoon, harbour, creek, mesa...);
  GenEval parses unchanged. Render time: same-process A/B ~1.0-1.3x overall (see out/wave11_world/ab_*.log).

## 2026-11-25: scene compiler prototype (pydraw3d/compile/, knob PYDRAW3D_EXP=compile=1, default OFF)
- Part.fn closures are traced with a symbolic numpy stand-in (tracer.py: __array_ufunc__/__array_function__, hash-consed
  DAG = CSE), emitted as C (emit.py), appended to a hand port of Scene3D.dist + accel bounds, march, normals,
  soft_shadow, AO (runtime.c); gcc -O3 -march=native -ffast-math -fno-finite-math-only -fwrapv -fopenmp, ctypes,
  cached by source hash in ~/.cache/pydraw/kernels. Untraceable part -> whole scene falls back to numpy (trace says
  why); every traced part is checked against numpy on 1500 points before use. Masked writes (out[m] = f(q[m])) trace
  as where(); `if m.any():` guards are retried speculatively (any()=True) and verified.
- Coverage (python -m pydraw3d.compile.coverage 400): 604 models/families/taxa, 2523/2525 parts traced (99.9%);
  the 2 misses are the accordion bellows, which is broken in numpy too (rbox with a per-point half size).
- Correctness (python -m pydraw3d.compile.bench): 7 prompts x {384, 512}: renders BYTE-IDENTICAL to numpy
  (max pixel diff 0), field max |diff| <= 7e-14 (default/shadow margins and exact). One-time gcc 0.4-1.0 s per scene.
- Speed (box load 4-12): whole image 2.0-4.3x faster (dog 512: 14.8 -> 4.6 s). The SDF work itself (march+shadow+AO+
  normals) goes from ~8 s to ~0.3 s; the rest is now numpy shading/textures/post (Amdahl). Per-image trace+verify 0.1-1.2 s.
- What it buys (gi_demo.py): compile=1,gi=32 = one-bounce path-traced diffuse light (32 rays/px, sun+sky at the bounce,
  part colours, emissive parts, bilateral denoise) replacing sky x AO + bounce hack, for +0-0.9 s at 512. Non-world
  scenes only. Look: fills shadows with bounced colour (warm table under apples), flatter/less contact darkening.
## wave 12: pixel-art craft rules (pydraw/pixelcraft.py, default pixel renderer, look=clean)
- named rules, each with a knob (PYDRAW_EXP; craft=0 = all off, bit-identical to the previous clean finish):
  light (side key light, less rim/sky fill: no pillow shading; light_k strength, default .7), ramp (cel bands become
  a hue-shifted ramp: shadows toward violet + richer, lights toward yellow; near-neutrals barely move), bands (3x3
  majority smoothing of cel-band borders, lines at any slope protected), sil (1px nub/notch silhouette cleanup),
  line (L-corner cut so outlines are 1px 8-connected), selout (outline from the object's own colour: dark+cool on
  the underside / away from the light, a deep local shade on the lit side), split (two-group palette: backdrop and
  subjects median-cut separately, shared only when near-identical), clus (tiny same-colour clusters merge into the
  surrounding colour if close in colour; thin strokes and high-contrast specks kept), aa (hand AA at steps of
  gentle silhouette curves, snapped back into the palette), bgpop (desaturate backdrop; OFF by default).
- finding: the old single global median cut + merge let a big sky/lawn absorb a subject's greys - the same castle
  came out tan, green-mossy, pink or navy depending on unrelated knobs. split palette fixes that.
- bgpop tried and dropped: a desaturated backdrop gets merged into the subject by the palette and kills sunset pinks.
- framing/zoom not done: on the 20-prompt sheet most subjects already fill the frame; the small ones (bicycle by a
  wall, chickens near a barn, boy + kite) have wide/tall subject groups so a group zoom gains little.
- cost: +0.3-0.9 s per pixel render. Sheets: out/wave12_pixelcraft/pairs_before_after.png, sheet_before/after.png.
## wave 12: visual rhetoric (pydraw/mood.py) - HOW a picture should feel
- mood / emotion / atmosphere / narrative words were dropped (scene["unknown"]: lonely, cozy, eerie, majestic,
  chaotic, triumphant...). Now: hand lexicon (~380 words -> 50 art-direction profiles) + WordNet expansion (~900:
  synonyms in the head's 3 main senses, similar_to satellites of head synsets, derived quality/state/feeling nouns,
  mirrored antonyms; a relative must share one of ITS OWN 2 main senses; eyeballed DROP list).
- a profile = cinematographer knobs: warm, sat, tint, con (key/fill), bright, glow (lit windows), fog, vig, cam
  low/high, tilt (dutch), scale (subject size), space (subject on a third, facing the empty side), sym, crowd
  (supporting objects of the setting, a couple flung mid-air for chaos), time / weather votes. Moods add + clamp,
  votes add (opposite camera votes cancel), intensifiers scale, negation drops, expression words count x.8.
  Contextual words (cold, warm, dark, quiet, empty, remote...) count only before a setting noun ("a cold morning",
  not "a cold drink"). "a tiny X in a huge <place>" = scale contrast (small subject, low camera, pixel only).
- prompt wins: explicit time (a "morning" may still take a golden dawn), weather, camera / framing, named colours
  (pixel grade skips colour-named objects; 3D grade runs before the colour check), style words.
- hooks: plot() / plot3d() call mood.apply() after vary(); compose.finish -> grade_px (palette, contrast, gamma
  exposure, horizon haze, stepped vignette, lit-window pass, nearest-neighbour dutch rotate of px+ids before the
  palette snap); plot3d -> grade_np before colour check (depth-buffer haze), post_image (bicubic dutch angle),
  night_dress at cozy dusk / not for abandoned, world.overcast from scene["overcast"] (light mood fog in 3D: the
  world's fog weather is a whiteout). compose records cv.id_concept for the window pass.
- layout fix: camera "low" now really puts the camera near the ground (cam <= .25 subject height, no "camera raised"
  pass) - before, "from below" shrank the subject to a speck on a low horizon. Changes renders of low-angle prompts.
- coverage (bench/mood_coverage.py): own list of 229 common mood words 99% (hand lexicon written knowing it: not
  independent); held-out list of 165 rarer words written after the lexicon: 58% (28% hand, 30% WordNet only).
  GenEval prompts with a detected mood: 0/553 ("tv remote" was a false hit; "remote" is contextual now).
- sheets: out/wave12_mood/sheet_px.png, sheet_3d.png (28 prompts, before | after, same seed).
- wave 12 follow-up (compiler): trace cache by closure FINGERPRINT (code + defaults + cells + read globals, hashed
  recursively; compile/fingerprint.py), in-process + ~/.cache/pydraw/traces/<fp>.json, salted by the tracer/emitter
  source; hits get a 64-point re-check instead of 1500. OpenMP only above a size threshold (tiny calls under load
  paid ~17 ms fork/join each: that was most of "verify"). Setup per image 0.1-1.3 s -> 0.01-0.07 s. part_index in C.
- Still byte-identical on all 7 bench prompts x {384,512}; knob off = byte-identical to master; parse regress unchanged.
- Where compiled time goes now (compile/breakdown.py, 7 prompts at 512, sum 25 s before caching): natural camera post
  5.2 s, world.build 5.2 s, trace/verify 3.1 s (now ~0.2), sky/bg noise 1.5, director .9, lens .6, ALL C kernels 2.1,
  part_index .4, texture .3, pattern .04. So textures/patterns are not worth porting (float32 table lookups, 1.4%);
  the next levers are world.build (pointwise noise: traceable) and the natural camera (scipy filters).
- GI v2 (compile=1,gi=K, giao=1 default): sky at the bounce occluded by AO at Q, point/emissive lights in the bounce,
  GI multiplied by the short-range AO (giao) to keep contact shadows. Pairs: out/compiler/gi_*.png.
## wave 12: characters (pydraw/characters.py, pydraw/character2d.py, pydraw3d/characters.py)
- parser post-pass (end of parse): expressions incl. sleepy / winking on people AND animals; cute/kawaii/chibi/mascot ->
  attrs chibi; role before an animal ("a chef cat"); worn things (hat styles from the words before "hat", glasses,
  monocle, bow tie / tie / scarf, backpack, headphones, dropped words beanie/beret/bandana/scarves) -> wearer's
  attrs["wear"]; the worn entity STAYS in the scene with entity["worn_on"] = wearer (parse lists unchanged; layout
  makes no inst for it; 3D missing-model check ignores it). Garments / role kits -> wear items. Anthro triggers:
  clothes, roles, playing an instrument, reading, holding with paws, wave/cheer/dance, mascot/anthropomorphic.
  attrs["char"] = "biped" | "sit" (animals with a face / clothes / chibi and no strong pose). Posed animals keep their
  model and the old floating worn object; person backpacks stay objects.
- species look from the 3D taxon params (ears, snout, muzzle, masks, stripes/spots, tail, mane, spikes, trunk, horns,
  beak, comb, owl disc, long neck) -> every mammal / bird / frog gets a character.
- pixel: front-facing sit / biped plans, faces per expression (^ arcs, lids, wide eyes, brows, mouths, blush, tears,
  anger mark, sweat drop; ears/tail follow mood), hats (top party cap beanie santa bowler fedora grad beret sombrero
  sailor + people.py's chef/wizard/crown/...), clothes, cape/backpack. Each accessory gets its own sub pixel id
  (base+0.1..0.5) - the clean finish clusters colours per id and merged hats into the fur otherwise.
- 3D: biped = models_person skeleton with the species head, fur skin, plump limbs, tail, (chibi head .17); sit =
  own SDF body; birds keep an egg body (raised wing = wave). Wearables on head / body anchors, also for people.
- layout hook frame(): a lone character is >= 50-60% of frame height. Sheets: out/wave12_chars/sheet_*.png
## wave 12: writing in pictures (pydraw/typography/)
- understand.py: quoted text, unquoted "says / reads / reading / titled / with the word / the words", names after a
  carrier ("a book called Ocean Tales"; "a cat named Tom" stays a name), "sign for Elm Street", style words around the
  writing ("in red letters", "in cursive", "in gold", "embroidered with", "handwritten note", "blue neon sign").
  Writing is cut out of the prompt before parsing (no "reading" poses, no "Monday" objects); attach() puts it on the
  carrier entity (attrs["text"]) or adds a sign; neon signs = night, not the neon art style. Prompts without writing
  are untouched (parse regression 613/613). Carrier kinds: sign street neon banner billboard poster chalkboard
  whiteboard mug cake book shirt storefront gravestone plaque card + generic (any other noun).
- fonts.py (fonts as code): pixel 3x5 caps, 5x7 full (upper/lower/digits/punct), 10x14 = 5x7 through EPX, bold cuts;
  a stroke font (95 glyphs as polylines + arcs). field.py: faces sans/bold/serif (auto serifs + broad-nib contrast)/
  script (slanted broad nib, exit tails)/hand (jitter)/mono, balanced line breaking, vectorised distance field.
- ink.py materials: printed painted ink marker reflective gold carved engraved embossed neon chalk icing embroidered.
- draw2d.py: 16 carriers drawn on the canvas with known surfaces (planar / cylinder with curved lines), auto surface
  (largest flat rectangle) on other concepts; pixel art uses the pixel fonts below cap 11 px; writing is stamped
  AFTER the pixel finish (cel-band / palette never see it). draw3d.py: SDF carriers; decals via Part.tex, real
  grooves (carved/engraved), raised gold metal letters, icing tubes on the cake side, emissive neon tubes + self-lit
  wall glow. Hooks: parse (2 lines), layout info_override + close-up fit, compose draw, pixel restamp, plot3d model.
- read.py + bench/text_legibility.py: locate by diff vs PYDRAW_TEXT=0 render, binarise the IMAGE (2-means) or the
  change mask ("shape"), segment (component lines, local quadratic baseline), template-match against our own fonts.
## wave 12 round 2: drawn textures, form shadows, framing (pixel renderer)
- pydraw/pixeltex.py (knob tex=0, or tuft/bloom/ripple/sand/plank=0): grass = clean depth bands + drawn tufts
  (v / w / 3- and 5-blade clumps, lighter tips) gathered in fbm-masked clumps, none near the horizon; flowers = 5-px
  plus with an eye (near) / 2 px (far); water + beach sea = light-over-dark ripple dashes, longer near; beach sand =
  short arced ripple strokes + shells; wood table tops / floors = flat boards, straight seams, a few grain strokes.
  Marks go only on background pixels and are registered in cv.tex_keep so orphan/cluster cleanup leaves them.
- pixelcraft.form_shadow (form=0): one body-level shadow per organic subject (animals, people, fruit; ids recorded in
  compose as ctx.organic_ids): blurred mask = height, slope = normal, lit from the key side + above; the turned-away
  part goes one band darker/cooler across all parts. On boxy things (sofa) it drew a wrong blob, hence organic only.
- pixelcraft.ramp localcol (localcol=0): on organic subjects a shadow band keeps the local colour (cream dog's shade is
  tan, not grey-lavender). Applied to every object first: a cabin's grey roof turned wall-brown, a sail hull-green.
- pixelcraft.dark_rim (darkrim=0): dark subjects (median lum < 62) get a cool rim light inside the outline on the
  lit side + top, so a black cat keeps its silhouette.
- layout: perch rule (pydraw/perch.py, perch=0): animal on branch/bough/limb/twig/stick -> the perch is a horizontal
  limb under its feet from the nearer frame edge (was: stick lying on the lawn, owl floating above). Leaves tried and
  dropped (one object id -> cel banding merges them with bark into olive mud).
- layout: "X flying a kite/balloon" -> the holder stands (actions.py gives the person pose=flying; fixed in layout).
- layout: solo framing (solo=0, solo_k=.62): one entity, one instance, no framing word -> subject >= 62% of frame
  height (chair, cactus, horse, cabin grow; lighthouse/castle limited by the top-margin fit).
- parse regression 613/613 unchanged. Sheets: out/wave12_pixelcraft/pairs_round2.png (before = merged master).
## wave 12: physics and growth do the drawing (pydraw3d/sim/, pydraw/physics.py + physics2.py)
- parser post-pass (end of parse(), PYDRAW_SIM=0 turns it off) turns simulable states into SIMULATED COMPOSITES:
  a concept registered on the fly (layout facts from the host, real size from the sim) + a 3D model + a pixel draw
  (toon sprite of the same parts), so both renderers show one simulated geometry. Non-solid effects go to
  scene["sim_fx"] / composite specs and are drawn by post passes (pydraw3d/sim/post.py hook after world.post;
  scenes.features hook for pixel ground/lightning; world.py hooks for dunes + cracks).
- simulators (all pure numpy/scipy, 0.0-5 s cold): rigid.py (PBD spheres with position friction -> heaps, spills
  from a tipped baked container; height-map box drop with topple + plate nesting -> piles / stacks), cloth.py
  (PBD mass-spring, bincount Jacobi, baked-SDF collisions: drape, flag in gusty pressure-drag wind, crumple by a
  shrinking sphere + self-collision), rods (spaghetti Verlet chains), web (pre-tensioned spring net + dew),
  candle drips (cooling flow), growth.py (DLA frost / sea fan, DBM lightning, space colonisation ivy / coral,
  Gray-Scott brain coral, relaxed-Voronoi mud cracks, Werner dunes), fluids (ballistic thinning pour, splash crown
  + 2D wave-equation ripples), curl-noise smoke / steam particles.
- SDF bridge (sim/fields.py): k-d tree fields (spheres, tubes, triangle sheet, MLS sheet, instance field with
  batched copies + per-copy colour via texture callback), safe_min (never returns a non-positive bound: phantom
  surfaces), Baked voxel SDF (simulator collisions, crumpled paper).
- sheets: out/wave12_sim/sheet_{0,6,12,18}.png (24 prompts, before/after pixel and 3D); timings out/wave12_sim/timings.txt
- parse gate: GenEval unchanged; diverse set 612/613 ("a stack of books next to a mug" -> book pile composite, intended).
## wave 12 integration: feature combinations (out/combos/combo.py, sheets out/combos/sheet_{base,v2}.png)
- 16 prompts that each mix two wave-12 features (characters x sim, text x sim, mood x text...). Base: 6 broken.
- layout size floors measure a wide flat thing by its size (sqrt(h*w)), not its height: the 11% frame floor, the
  added-table 17% floor and the illustration-scale compression all inflated a 7 cm plate stack to a table-wide slab.
- layout: a small thing "next to" an animal on the floor stays on the floor (no added table dwarfing the subject).
- layout: "cake/plate/bowl ... next to X" keeps X beside it; the holder rule ("a cake with candles" -> on) needs "with".
- physics: a neat stack of discs (plates, pancakes) goes back to the drawn stacking rule (rims, syrup); only a messy
  pile/heap of them is simulated. Spill needs no "next to / and / says" between container and item ("a mug that
  says COFFEE next to spilled apples" tipped the mug and lost the apples).
- physics2 ivy: any building-sized concept with a model can host ivy (tallest wins); with no host and "wall" or
  "covered" in the prompt, the ivy entity becomes an ivy-covered wall (size 1.7) behind what was "on" it, the
  thing's wall-hung flag is cleared and a defaulted room becomes a field.
- character2d: a held mug sits at the chest unless the action is drink (at the mouth it hid the bear's face);
  capes flare wider behind the body and show a collar + clasp in front.
## night 2026-11-25/26 pixel round 1: light that tells the time, atmosphere (pydraw/atmos.py, pixel renderer only)
- new pydraw/atmos.py, run from scenes.weather after all objects are drawn, before the grade (cv.ss == 1 only).
  Knob atmos=0 turns all of it off (craft=0 too); per rule: cast, reflect, glitter, moonlit, nightwin, fog2, rain2,
  snowcap, wind. compose.draw records cv.id_inst[id] = instance (ground_y, pose) for these passes.
- cast: long sunset shadows (and faint moon shadows at night, clear weather): each grounded object's silhouette is
  projected onto the ground away from the sun by inverse mapping (no holes), flattened (b=.3), violet-tinted.
- reflect + glitter: things floating on / standing at the water are mirrored into it (ripple rows dropped every 4th
  row, 1px sine wobble, fading); a sun / moon path of short dashes under the light (night + sunset). scenes.water /
  beach record ctx.water_rows.
- moonlit + nightwin: at night (outdoors, not a grim mood) buildings' windows light warm (mood.glow_find forced on)
  with a pool of light on the ground; then every other object is cooled to moonlight. The cooling runs right after
  the cel bands in pixelart.finish (moonlit_late): before them, a roof's low-contrast noise split into camouflage.
- fog2 (weather fog): density in 3 flat layers with wavy edges + 2-4 drifting wisps; objects fogged by depth (from
  their ground y) in quarter steps, near scenery (framing pines, ctx.near_bg) almost clear. Replaces the per-row band
  that posterised into stripes. mood._fog_hint (mistfog=0): "misty / foggy" outdoors = fog weather in pixel art.
- rain2: two depth layers of streaks, splash crowns on the ground and on object tops, 2-4 puddles holding the sky,
  wet ground 10% darker. snowcap: 1-2 px snow on flat-ish top edges of non-organic objects in snowy scenes;
  snowground: "snowy forest / field / mountains" get snow drifts instead of grass (no tufts / flowers on snow).
- wind (windy breezy blustery gusty): gust lines with a curl + blowing leaves; mood lexicon: these words map to a new
  "breezy" profile (WordNet had windy -> stormy -> rain; critic P1).
- sky: moon2 = flat pale crescent with two maria inside one tight glow ring (the old moon was night-shaded into a
  dark grey ring); sun2 = one glow ring in pixel art (four faint rings snapped into four big stepped discs).
  nightpeaks: night mountain ranges are dark violet silhouettes (same-tone rock left snowcaps floating).
  pines2: framing pines with saw-tooth tiers, lit edge (moonlit at night), snow when snowy; thunder: "thunderstorm"
  draws its lightning. mood._night_hint (moonnight=0): a moon / stars entity or word without a named time -> night.
  nightvig: mood vignette x.45 at night.
- sheet: /home/ubuntu/pydraw/out/night/pixel/sheet_r1_pairs.png (20 prompts, before = d9e8909 | after, seed 0).
- also in round 1: flatwall (pixel interior walls drop the faint fbm paint texture that posterised into grey cloud
  smudges, critic P3); wetrefl (rain on a street / alley / rooftop...: the pavement mirrors the facades near the
  horizon and lit windows smear into thin warm vertical streaks at night); goldrim (sunset: the 1px sun-side rim is
  warm orange at 1.8x strength); rays (forest by day / sunset: 3-5 flat pale sun shafts fanning from the sun over the
  background, two alpha steps); skydither (sky band edges interlock in a one-row checker, the hand-dithered
  gradient step; only long flat edges on background above the horizon). Parse regress 612/613 (the known book-pile change only).
- after critic review: moonlight cools creatures more gently (owl went black on navy); moonkeep: a named moon whose
  entity is mostly hidden gets the sky's full moon drawn (owl case is a layout bug: the moon is drawn ON the owl's
  belly, routed to scene); nightfloor (mood.grade_px, dark moods at night): sky / ground keep a navy floor and the
  framing pines are drawn near-black, so they read as silhouettes (critic P2 "rectangle" = black pines on black sky);
  storm: thunderstorm / storm / stormy / tempest by day = dark slate sky + dark clouds, and the simulated DBM bolt
  (physics2.draw_bolt) instead of the zigzag (critic P9). P10 harvest moon -> night via _night_hint.
## night pixel round 2: sky shows, firelight, autumn woods (pixel renderer)
- aurora2: northern lights = 2 curtains with a bright green hem on a slow wave, vertical rays in 2-3 px groups of
  varied height, 3 flat steps green -> teal -> violet, painted on sky pixels only; no clouds when the sky is the show.
- skyshow (mood.py): a prompt naming something in the sky (aurora, stars, rainbow, fireworks) never gets a mood's
  weather vote ("a lone tree under the northern lights": lonely voted fog and washed the aurora out).
- milky: "starry / stars / milky way / galaxy" at night = a diagonal milky way band (two flat tones lighter than the
  sky, a dark dust lane, dense tiny stars, a few coloured bright stars).
- firelight: at night campfires / lanterns / lamps / candles / torches light two flat warm rings: a flattened pool on
  the ground under the light (never on the sky) and a warmer ring on nearby things, applied after the moonlight
  cooling so a person by the fire stays warm. Plants are cooled gently at night like creatures.
- autumn2: "autumn forest" = hazy far canopy + a row of round deciduous crowns in fall colours with lit caps and dark
  trunks, brown-gold ground with fallen leaf flecks (was a green pine wall). rays now only among the trees.
- sheet: /home/ubuntu/pydraw/out/night/pixel/sheet_r2_pairs.png (16 fresh prompts, before = d9e8909 | after).
- after critic review of round 1: moodfog (a fog only a mood voted for - lonely, gloomy - is a light haze at .3
  density in fog2; "a lost balloon over the city at dusk" was washed out), nightwin also at dusk / evening /
  twilight words, bolt2 (physics2.draw_bolt: by day no wide glow and the main channel is stamped back after the
  pixel finish - the palette turned a few near-white pixels on a grey storm sky into a yellow-green worm).
- snow: a snowman / sled / igloo in a field, park, forest... stands in snow (snowy hills + frosted treeline too);
  snowcool: pixel snow is blue-white (230,239,255) - the warm day grade had turned white snow into cream sand.
## night pixel round 3: dawn is not sunset, spring petals, indoor candlelight, snow that looks like snow
- dawn: low sun with dawn / sunrise / daybreak / morning words (and no sunset words) = periwinkle -> blush -> pale
  gold sky (scenes._dawn, cached on the scene) + a low pale mist layer on the far ground with two wisps (atmos.dawn_mist).
- petals: spring / blossom = a few 2 px pink / white petals drifting, denser around trees (sparse: confetti was noise).
- firelight indoors too (candles / lantern / fireplace at night warm the sill, wall and table).
- moonlit: dark things only shift hue at night, they don't get darker (a pirate ship went pure black).
- snowcool grade: a snowy day with a warm / neutral variation grade is graded cool (the day grade's warm highlights
  made snow cream); pixel snow drifts are long gentle swells with a lighter shade (one big lavender V wedge before).
- sheet: /home/ubuntu/pydraw/out/night/pixel/sheet_r3_pairs.png (16 fresh prompts, before = d9e8909).
## night pixel round 4: critic review fixes (autumn everywhere, snow at night, sunny snow days, roof blotches)
- autumnbg: in autumn every green of the backdrop turns (foliage above the horizon -> orange / gold / red patches by a
  coarse noise field, grass -> dry gold-olive, brightness kept) + leaf litter; parks, farms, fields, not only forests.
- night snow (snowcool): moonlit snow is a quiet pale blue-grey (the night ground tint made violet swooshes).
- sunnysnow: "sunny / clear / bluebird" snow days = blue sky, sun, no snowfall; a warm mood grade on a snow day is
  set neutral (sunny -> joyful warm turned the snow to sand).
- moonlit: after the cooling, an object's cel bands that ended up within 10 of each other merge (lighter bands only;
  dark bands are real shading) - the cabin roof under the aurora had camouflage blotches again.
## night pixel round 5: console palettes, lighter dawn mist
- pydraw/retro.py (knob retro=0): "game boy", "pico-8", "nes / 8-bit / nintendo", "c64 / commodore", "cga" in the
  prompt re-snap the finished pixel picture into that machine's published palette (Game Boy by brightness onto its
  4 greens; others nearest colour after a 1.7x saturation boost - without it muted greens all snapped to NES grey;
  CGA with a 2x2 ordered dither). Sheet: /home/ubuntu/pydraw/out/night/pixel/sheet_retro.png
- dawn mist: 20% veil, thinner band, background only (critic: a 25% veil on objects greyed a red barn).
## night pixel round 6: snowy streets, mist vs fog, fallen leaves
- snowstreet: a snowy street / alley / park / farm = snow-covered ground (thin converging wheel tracks on streets),
  drawn first so lamp pools and shadows fall on the snow; roof lines of the backdrop get a snow line where found.
- mist: "misty / mist / hazy" is fog weather at .55 density ("foggy / fog" stays full); mood-voted fog .3.
- leafseason (mood._season_hint): fallen / autumn / dry leaves, fall foliage, pumpkin patch = autumn season.
- sheet: /home/ubuntu/pydraw/out/night/pixel/sheet_r6_pairs.png (16 fresh prompts, before = d9e8909).
- castday: a clear day gets a short soft silhouette shadow (a_len .55, flattened .2, 26%) next to the drawn contact
  shadow (not on overcast / rain / fog / snow-overcast days). Sheet: out/night/pixel/plain_after vs plain_after2.
## night pixel round 7: critic integration-review items
- indoorrain: rain never falls inside a room (pixel; "a cat and a dog on a sofa watching the rain" had streaks in the
  living room); the window keeps the grey rain sky.
- retro: pico-8 / NES / C64 snapping uses a light 4x4 ordered dither (a pine forest became big diagonal green
  slashes); no forest sun shafts under a console palette.
- mist keeps some sky colour (sky density x.6 for mist / mood fog: "a misty dawn over a rice field" was beige mono).
## night pixel2 round 1 (second pixel shift): walls, bolt branches, mist depth, candlelight, thaw
- wallsteps (scenes._wall_steps): pixel room / table walls are flat paint in two horizontal steps (darker ceiling
  band). The smooth window glow (x) + height gradient (y) had diagonal iso-lines that the palette snapped into the
  "diagonal pastel wedges" (pink pyramid over the window, grey diagonal bands) on living-room / bedroom walls.
- bolt3 (physics2.draw_bolt): by day the whole bolt is stamped after the pixel finish - main channel 2 px white,
  side branches 1 px cool blue-white (they snapped to pale yellow / yellow-green edges before).
- mistfg (atmos.fog_fringe): a misty / foggy natural view (not mood fog, not streets / water / indoors) gets a dark
  foreground fringe of grass blades along the bottom edge, so the darkest values sit nearest the eye and the fog
  reads as depth. Tried and dropped: keeping full contrast in the mood grade under weather fog (mistcon) - the far
  hill vanished into the pink dawn fog and a misty lake boat went purple.
- candlelit (mood._candle_hint + atmos.candle_room): "by candlelight / candlelit / lamplight" = night, a room when
  no place is named, and (no named light) a small candle stamped beside the subject, or on the table for a candlelit
  dinner; the room falls off from the flame in 4 flat warm rings (critic P13).
- thaw (scenes._thaw, atmos.thaw_patches): melting / thawing snow, or snow + spring/summer sun = sunny thaw day (no
  snowfall) with grass patches opening in the snow, round on the ground plane (critic P12).
- not mine: P11 bear fishing underwater = layout.choose_place "underwater concept present" (salmon) -> scene.
- sheets: /home/ubuntu/pydraw/out/night/pixel2/sheet_r1_pairs.png, s_r1b.png, s_fog.png, s_c.png, sheet_plain_pairs.png
  (before = master e306063, seed 0). Plain prompts: only room / table walls change (wedges gone).
## night pixel2 round 2: storm seas, glowing things, rooms without vignette domes, lanterns at dusk
- stormsea (atmos.storm_sea): a storm / rough / choppy / waves prompt over open water = rows of swell in perspective
  (dense at the horizon, big near), four flat tones (trough, face, crest, broken white caps), foam where hulls meet
  the water; no mirror reflection or glitter path on a rough sea.
- glowing (atmos.glowing): "glowing / luminous / bioluminescent / radiant / neon ..." + a noun = that thing is a light:
  its colours lift toward a bright saturated version of itself with a pale core, and it throws a tight two-step halo
  of its colour (strong where it is dark: night, caves, under water; a cave lit by glowing things is dim elsewhere).
- vigroom (mood.grade_px): no stepped vignette in pixel rooms - its first ring drew a big bright dome over the window
  on the flat wall ("a cozy kitchen in the morning").
- duskfire: lanterns / lamps / fires light their pools at dusk / evening too, not only at night.
- sheet: /home/ubuntu/pydraw/out/night/pixel2/sheet_r2_pairs.png (before = master e306063), s_glow.png, s_sea.png.
## night pixel2 round 3: sky ramps
- skyramp (atmos.sky_mask / sky_ramp_pre / sky_ramp, hooked in pixelart.finish before sky_dither): the plain sky
  pixels (still holding the drawn gradient after weather / glow passes) are repainted after the palette snap as
  3-6 flat bands of equal colour step taken from the graded gradient itself, 15% more saturated. The snap had turned
  clear day skies into blue / grey-violet / grey-teal / blue stripes and night skies grey. Stars, rain, moon, sun,
  aurora, rainbow, fireworks keep their pixels. Sheet: /home/ubuntu/pydraw/out/night/pixel2/s_sky.png (L = skyramp=0).
- floorfar (scenes._floor_far): far floor planks / kitchen tiles narrower than ~8 px (at 192) are drawn as one plain
  tone: converging seams had turned the floor next to the back wall into a band of streak noise. Sheet s_fl.png.
- nightsnow (atmos.night_snow): a snowfield at night (snow place, or snowy field / forest / hills) gets 3-4 tapered
  drift swells in perspective (1 px moonlit crest, 2-step blue lee shadow) and sparse frost glints (stamped so the
  orphan cleanup keeps them); it was one flat blue plane. Sheet g_sn.png.
## night pixel2 round 4: rain on the glass, autumn without trees
- rainpane (scenes.room): rain / snow indoors shows on the window glass - slanted streaks and beads a little lighter
  than the glass (flakes for snow); "watching the rain" had a plain grey window.
- autumnleaves (atmos.autumn_tint / air_leaves): a place with no foliage to turn (street, plaza) still gets fallen
  leaves on the ground and a few drifting in the air in autumn (it had no autumn cue at all).
- critic2 345fe63 review items: galesky (gale / hurricane / typhoon / squall / storm named by day = dark slate overcast
  sky, storm clouds, no sun, even without rain: "a tugboat in rough seas during a gale" had a clear sky);
  rainsunset (rain at dusk = dim grey-violet overcast, no long sunset shadows; "a sleepy panda eating bamboo in the
  rain" was a clear rose sunset); thaw also for "warm / hot" + "sun" ("a snowman losing its carrot nose in the warm
  sun"), muddy wet rim on the thaw patches; glowing also takes the noun before the word ("a crystal ball glowing on
  a table"); candle rings in gentler steps.
- sheets: /home/ubuntu/pydraw/out/night/pixel2/sheet_r3_pairs.png, sheet_r4_pairs.png (before = master e306063).
## night pixel2 round 5: fire, fireflies, sun patches, sunset snow
- burning (mood._burn_hint + atmos.burning): "a burning castle", "a house on fire", "a barn in flames", "ablaze": flame
  tongues (red-orange / orange / yellow core) rise from the thing's top edge by a noise field, its top chars, a
  dark smoke column drifts off, embers, an orange light round it; the stray campfire "on fire" used to add is dropped.
- fireflies (mood._firefly_hint + atmos.fireflies): fireflies are swarms of 1 px pale-yellow cores with a green-gold
  glow (stamped), not two giant black beetles; a firefly prompt with no time is night.
- sunpatch (scenes.room): "in the sun / sunny / sunlight" indoors by day = a crisp bright parallelogram of window light
  on the floor with the window cross in shadow.
- dawnsnow (atmos.golden_snow): snow-coloured ground at sunrise / sunset = pink-white light, lavender shadow (it was
  orange sand under the warm light); framing pines and darker ground left alone.
- sheets: g_burn.png, g_ff.png, s_ds.png (L = master e306063).
## night pixel2 round 6: eruptions, glows keep their sky
- erupt (atmos.erupt): "erupting / eruption" with a volcano = lava bombs on ballistic arcs from the crater (found as the
  highest lava-coloured pixels of the sprite; stamped so they fly in front of its smoke puff), a hot crater, a red glow
  on the ground (and on the sky only at night).
- skyramp fix (atmos.sky_mask_settle): sky pixels a glow / fire / halo repainted during the light passes are dropped
  from the sky mask, so the ramp no longer squares off glows into rectangles.
- burning / erupt glows stay off a day sky (they read as pale discs); fireflies alone in a picture come in 7-9 swarms.
- sheet: /home/ubuntu/pydraw/out/night/pixel2/sheet_r5_pairs.png (rounds 5-6, before = master e306063), g_v.png.
- floorfar after critic2 (a flat tan band looked unfinished): far planks keep every third seam; far kitchen tiles keep
  soft two-tone rows, and only where tiles are under ~3.5 px (was 8 px: 40% of the floor).
- burning after critic2 ("flames are a hard-edged band"): broad separate tongues over a low fire line; smoke at night
  is lit warm by the fire (dark smoke vanished on the night sky). Sheet g_burn.png.
## night pixel2 round 7: mirrored shores
- shoremirror (atmos.shore_mirror): calm open water (no rain) mirrors the far shore under the horizon - hills,
  treeline, mountains, a low sun - darker, tinted by the water, broken every 4th row, 1 px ripple wobble, fading with
  depth. Plain prompts: only "a boat on a lake" changes (a soft green shore band in the water). Sheet s_lk.png.
- tallgrass (atmos.tall_grass): "tall / long / high / wild / overgrown grass", prairie, savanna, grassland = long
  blades in three greens (gold in a savanna's autumn palette / dark at night) rising in front of everything, taller
  toward the viewer, one breeze lean; a blade rooted well behind a thing is hidden by it. Sheet g_tg.png.
- graffiti2 (concepts/shapes.draw_wall): graffiti = rows of fat overlapping bubble-letter slabs (dark outline, lit top
  half, counter holes, shine, drips) with a thin spray tag in a second colour - still abstract, no misspelt words
  (critic2 P15: the overlapping ovals read as hats). Sheet g_gr.png. -> language: "a wall covered in graffiti" makes
  two wall entities (graffiti -> wall synonym), so two walls stack.
- neonsigns (atmos.neon_signs): "neon / cyberpunk / synthwave" on a street / city at night or dusk = 5-7 glowing tube
  signs on the facades (outline box or vertical blade with abstract glyph strokes, dark backing, two-step halo of
  its colour, stamped tube pixels) and broken coloured ripple dashes of each in the road (critic2: "a neon sign
  glowing on a rainy street at night" had no sign). Sheet s_ne.png.
## night pixel2 round 8: silhouettes, low suns
- silhouette (atmos.silhouettes): "silhouetted / silhouette / backlit / against the sunset, setting sun, full moon..."
  at sunset or night = things on the ground become flat dark shapes in the sky's deepest colour (two close tones),
  a 1 px warm rim toward the light, the near ground sinking into shadow; moons, suns, clouds stay lights.
- setsun (mood._sunset_hint): "the setting / sinking / rising sun" = a low sun (sunset time; rising = dawn) unless
  another time is named ("a couple holding hands against the setting sun" was noon).
- sheet: g_si.png.
## night pixel2 round 9: critic2 r12 items (blizzard, winter sun, jungle moon, graffiti)
- blizzard (atmos.blizzard + sky_colors / overcast): "blizzard / snowstorm / whiteout" = grey whiteout sky, no sun, a
  pale veil swallowing the distance (things fogged by depth in quarter steps) and dense slanted driving snow (P16).
- namedsun: "under a pale winter sun" - a named sun makes a snow day sunny, and shows through a mood's light haze (P18).
- junglesun: by day the jungle canopy hides the sun (a pale disc in a canopy gap read as a moon next to the rainbow, P17).
- graffiti rows cover part of the wall (bare brick around) and mix in a second colour per letter.
- sheet: s_bz.png (L = master e306063), g_gr.png.
- sunrays (atmos.sky_rays): a low sun in the frame at sunset / dawn (clear weather, open places, not forest / jungle)
  throws 5-7 thin pale crepuscular rays up across the sky (two flat alpha steps, sky pixels only). Touches every
  clear sunset picture - flag for review. Sheet s_sr.png (L = sunrays=0).
- nightroom (atmos.night_room, scenes.room records ctx.room_window): a room at night with no lamp / fire / candle is
  moonlit - walls and floor cool to blue-violet and the window lays a pale blue patch with its cross shadow on the
  floor (it was flat olive-grey); a TV / monitor / laptop / screen casts a cool blue glow. Sheet s_in.png.
- skyramp + vignette: the mood's stepped vignette rings are divided out before the sky bands are built and put back
  on them (a ring arc showed in the sky where ramped and un-ramped pixels met, "a boat stranded on a sandbar").
- note: before-renders made between ~01:49 and 02:05 from scratchpad/base used a tree another agent had overwritten
  (master 8c34c7c); held-out pairs s_held.png were re-rendered from a private e306063 copy.
## night pixel2 round 10: frozen water
- frozen (mood._frozen_hint + atmos.ice_over + scenes.water): "a frozen / icy lake, pond, river", "skating on a pond"
  = winter, and the water is ice - three flat pale-blue bands with wavy edges, a snow drift along the shore, long
  pale skate scratches, dark zigzag cracks, the far hills snowy; no mirror / glitter; skaters stand on the ice
  instead of the near bank. Sheet g_fz.png.
## night pixel2 round 11: magic, nebulae, bats
- magic (atmos.magic_motes): enchanted / magical / fairy / mystical / spell / wand / dreamy = floating pastel motes
  (2x2 cores with a glow, stamped) and 4-point sparkles; a spell-caster or a fairy gets a soft glow and a burst of
  sparkles at the free hand / around the wings.
- nebula (atmos.nebula): nebula / galaxy / cosmic in space = noise-edged gas clouds in three density steps
  (magenta / violet / teal or red / plum / blue) behind everything, bright young stars in the dense parts.
- bats (atmos.bats): haunted / spooky / creepy / halloween / eerie at night or dusk = bat silhouettes, placed against
  the brightest sky first (moon, pale clouds) so they read.
- sheet: s_r11.png (L = HEAD before this round).
- caustics (atmos.caustics): under water by day the sea floor gets a net of thin bright caustic lines (two crossing
  wave fields in perspective, fading with depth). Tried and dropped: a heat-mirage band for hot deserts (the dune row
  sits on the horizon, so the mirror showed nothing). Sheet s_uw.png (L = caustics=0).
## night pixel2 round 12: critic3 review items
- junglesun: no clouds above a jungle canopy either (a cloud cut by the leaves was the "pale crescent", not the sun).
- graffiti trigger: "spray paint / tags / tagged / street art / mural" with a wall entity = graffiti wall (mood.apply).
- sunrays only from a visible sun disc (a hidden sun gave rays from nowhere), symmetric fan, fainter.
- nebula only on dark empty space (planets stay in front), larger softer blobs.
- bats: clean 14-px silhouettes on plain sky (never on clouds), one across the moon and two near it, the rest against
  the lightest sky.
- frozen river: a river feature under "frozen" is drawn as ice with a snowy bank and pale skate streaks.
- sheets: g_c3.png, g_fr.png.
- chimney (physics2.draw_puffs + atmos.chimney_smoke): smoke whose host is a house / cabin / cottage / barn / factory
  no longer draws its free-standing puff cloud beside the house; the chimney is found as the clearest narrow bump on
  the host's top silhouette and a column of growing, curling, downwind-drifting puffs (lit top, shaded underside)
  rises from it (a factory drawn by the sim itself smokes from its own stack). Sheet g_ch.png.
- spotlight (atmos.spotlight): "spotlight / spotlit / limelight" = one hard cone of light from above onto the main
  subject with a bright floor oval, everything else sunk into shadow (critic3 S64 ballerina). Sheet g_sp.png.
- tried and dropped: cloud shadows on sunny open ground (dark soft patches read as dirt or as stray object shadows).
## night pixel2 round 13: bare prompts are not all the same noon meadow (critic3 round 17)
- varytext (pydraw.plot): the variation rng is seeded by seed AND a crc of the prompt, so at seed 0 different prompts
  draw different breeds / colours / light / settings / moods (every prompt used to get the same draws at a seed).
- barelight (variation.vary, light=True from the pixel plot only; 3D untouched): a prompt naming no time, weather,
  place or colour gets its light from noon / golden hour / misty dawn / moonlit night (about 48 / 14 / 12 / 14 %).
- sheet: /home/ubuntu/pydraw/out/night/pixel2/s_bare.png (critic3's 16 bare prompts; L = varytext=0,barelight=0).
- critic3 leftovers: sunrays need the warm sun-disc colour at the sun's centre (a pale skyline in front passed the old
  brightness test); silhouette ground darkens in one flat step (the gradient snapped into two hard bands). g_sr2.png
- chimney: fires (campfire / bonfire / fireplace / torch / candle) are smoke hosts too - the plume rises from the tip
  of the flames instead of the flat beige slab (critic3). Sheet g_cf.png.
- afterrain (mood._after_rain_hint + atmos.after_rain): "after the rain / storm / shower" = no falling rain, no storm
  sky or rough sea, a rainbow by day after a storm, darker wet ground with flat puddles holding the sky (critic3 L75).
  Sheet g_ar.png.
- bareseason (mood._bare_season_hint): a prompt that is only a season / weather word picks the setting that shows it:
  autumn -> autumn woods, winter -> snowfield, spring -> park, summer -> beach, rain -> rainy street, fog -> forest.
  Sheet g_bs.png.
## night pixel2 summary (second pixel shift, master e306063 -> branch worktree-agent-a768a8fdda089789e)
- every new rule is pixel-only, keyword- or situation-gated, with its own PYDRAW_EXP knob (atmos=0 still disables all
  of atmos.py; varytext=0 / barelight=0 restore the old seed-only variation).
- crash sweeps (critic tool, my copy at 2 workers): 270ea9a 2/200, 18b3e87 5/250 - all the known layout.py:735
  flyer-over-host crash that scene fixed on its branch / master; none from pixel code.
- gates per commit: parse 612/613 (known book pile), test_mood; test_render on 345fe63, af5d74d, 5036640 (all passed).
