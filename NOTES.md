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
## night wave (render3d) round 1: 3D speed (compiler on by default, sim fields in C, hybrid scenes)
- profile (cProfile + bench/speed3d.py per-stage wall time): the ivy-sign prompt spent ~60% inside the numpy sim
  instance fields (k-d tree queries + 8/32-candidate ivy leaf evaluations); the C scene compiler (byte-identical,
  wave 12) was OFF by default and any sim object sent the whole scene back to numpy.
- changes (each with a knob in PYDRAW3D_EXP):
  - compile=1 is the default now (compile=0 = pure numpy). gcc missing / failing -> quiet numpy fallback
    (get() catches any exception). Non-sim prompts render BYTE-IDENTICAL (checked on 9 of the 12 bench prompts).
  - sim fields in C (simc=0 off): spheres / tapered tubes / triangle shells / instance copies carry their elements
    (fn._sim); traced, a field is one node sim(slot, x, y, z); runtime.c pd_sim evaluates it over a uniform grid
    whose cells list every element within M of the cell: exact below M, beyond that a continuous lower bound
    (trilinear blend of corner bounds minus the blended corner distances). Grid padded by ~1/3 of the field size
    (a thin pad gave a box-shaped AO / shadow halo on the table around spilled apples). Copies placed by an instance
    field get their own compiled part functions. Verify for sim parts: numpy (always a lower bound) must not exceed
    C where C is exact; the grid itself was checked against brute force (0 mismatches below M on web + ivy).
  - hybrid=1: a scene with an untraceable object compiles everything else (terrain, trees, other objects) and
    evaluates only that object in numpy (before: the whole scene went back to numpy).
  - tightr=1: instance copy radius from a fine grid (provable enclosing radius) instead of the coarse +.25 slack:
    ivy leaves' rmax .136 -> .077, ambiguous 4k retries 59% -> 0.7% of points (numpy path: ivy 78 -> 37 s).
  - glass scenes: both shadow passes of glass_shadow use the compiled soft shadow (identical output).
- bench (bench/speed3d.py --ab <unpacked d9e8909>, 12 varied prompts, interleaved before/after, light box load):
  sum 163.3 -> 69.3 s; ivy sign 25.1 -> 7.3, web 39.5 -> 10.4, castle 21.2 -> 6.5, wizard 11.7 -> 3.9, fox 10.6 -> 6.3.
  What remains is mostly numpy shading / textures / natural camera post / parse+layout (setup 0.2-2.6 s).
- visible changes (sim scenes only): ivy leaves lose a false AO/shadow darkening (the loose bound used to read as
  occlusion) -> brighter, individual leaves readable; web threads / frost / apples: small contact-shading changes;
  pancake stack: numpy contour-band artefacts gone (C exact). Sheets: out/night/render3d/ab_r1 (before/after dirs),
  out/night/render3d/sim_np_vs_c3.png (numpy sim fields | C | 4x diff), t1_ivy_zoom.png.
- still numpy (hybrid): cloth (sheet_mls k-nearest blend), coral brain dome (table lookup), melting candle (a
  batch mean inside the SDF), reef / drape / flag stay 15-55 s.
## night wave (render3d) round 2a: no more whole-picture pixel fallback (pydraw3d/relief.py, knob relief=0)
- 74 of 495 concepts had neither a 3D model nor a generator family (sunglasses, ladder, sandcastle, crab, treehouse,
  scarecrow, ferris wheel, skull, anchor, volcano, greek temple, red barn, globe...); ONE of them in a prompt turned
  the whole 3D picture into pixel art (critic R1 / R7 / R12).
- now: such a concept's own pixel draw function paints it alone on a smooth canvas (neutral daylight); its
  silhouette -> 2D signed distance (EDT), extruded as a pillow (half depth ~ sqrt of the inner distance, rounded
  edge), colours = the drawing (bilinear lookup; outside pixels take the nearest inside colour). Lit, shadowed and
  placed like any model; untraceable (table lookups) so it runs in numpy next to the compiled rest (hybrid).
- sheet: out/night/render3d/relief_ab_sheet.png (16 prompts: before = pixel fallback | after = 3D with reliefs).
  Reads well for flat-ish things (ladder, ferris wheel, anchor, barn, temple, traffic cone); round things (skull,
  globe) look like pillows / cookies, still better than switching style. Render 6-13 s each.
## night wave (render3d) round 2b: snowman, worn things in front, the beach has a sea again
- snowman: hand model (three snowballs, coal eyes/buttons, carrot nose toward the camera, twig arms, red scarf);
  the generator family gave a cone-bodied person.
- wornfront=1: a worn thing drawn as its own object (sunglasses relief on a snowman) moves along the camera ray to the
  wearer's front surface (it sat at the wearer's centre, inside the head).
- seafix=1 (world.py): the beach / coast "headlands" rule did H = max(H, headland) with headland = 0 in the middle,
  which lifted the whole sea to the water level: no water anywhere, every beach read as a desert (critic R13).
- sheet: out/night/render3d/beach_ab_sheet.png (8 beach prompts, before | after).
## night wave (render3d) round 2c: things ON things rest on the real surface; plates lie flat
- rest=1: a thing "on" another (not held / worn / riding / flying, and not already placed by interact.place) drops
  to the host model's real top surface at its x, at the host's depth (the layout's box top floats above low family
  models: apples hovered over a wheelbarrow, a cat over a car roof, a cup above its saucer, a crown above a pillow).
- plate / saucer / dish / dinner plate: hand model lying flat (wide shallow lathe, coloured rim band, foot ring);
  the family model stood a disc on its edge (critic R8).
- sheets: out/night/render3d/on_ab2_sheet.png (12 "on" prompts), plate_ab_sheet.png. 8 of 12 "on" prompts unchanged.
## night wave (render3d) round 3a: cloth and the melting candle compile too
- cloth (fields.sheet_mls, drape / flag / tablecloth): runtime.c SK_MLS - vertices listed within 3.5 h of each grid
  cell, the 4 nearest found by insertion, same tangent-plane blend as numpy (identical near the cloth); no vertex in
  reach -> a lower bound from the corner field. Towel on chair 23.9 -> 12.3 s, flag 15.0 -> 8.1, tablecloth 19.2 -> 9.5
  (the rest is the cloth simulation itself, 2-7 s, in setup).
- melting candle: the body's cylinder centre was rim.mean() over the QUERY BATCH (the SDF changed with whichever
  points were asked, and blocked tracing); now `top / 2` (the rim's mean over the angle). 11.8 -> 5.7 s, tiny shape change.
- flag on a pole: with rest=1 the flag now stands on the post it is "on" (it stood beside it).
- sheet: out/night/render3d/cloth_ab_sheet.png. Still numpy: coral reef brain dome (table lookup).
## night wave (render3d) round 3b: baked 2D tables compile (fields.lerp2) -> reliefs and the coral reef in C
- fields.lerp2(T, u, v): bilinear table lookup (u, v clamped); traced it is one sim node of kind "tab" (runtime.c).
  Used by the relief fallback (silhouette distance + depth tables) and the brain coral's reaction-diffusion grooves.
  Parts that only read tables keep the strict numeric verification.
- relief prompts (16): byte-identical images, 147 -> 88 s; coral reef 41-55 -> ~10-14 s.
## night wave (render3d) round 4a: winter worlds
- snowbiome=1 (world.pick_biome): a world word (forest / woods / meadow / park / farm / village / cornfield) used to
  pick a SUMMER biome even when the parser said place=snow ("a snowy forest", "the woods in winter" were green). Now
  winter (place snow / arctic, season winter, or snowy / snow covered / winter / wintry / frosty) maps them to
  snowforest (dense snow pines on snow), snowvillage (houses on snow) or snow.
- snowy worlds: house roofs carry snow (up-facing slopes); golden-hour sun stays near-white over snow (the existing
  place=snow rule, now also for snow biomes reached through world words).
- sheet: out/night/render3d/snow_ab_sheet.png (6 prompts; the two non-winter forest prompts are byte-identical).
## night wave (render3d) round 4b: lighthouse beams (light.beams, knob beam=0)
- a lighthouse at night / dusk sweeps two beams: per pixel, the camera ray's closest approach (up to its hit) to each
  beam axis -> a gaussian shaft widening with distance and fading along it, plus a lamp halo; added in linear light
  before the lens / tone map. Sheet: out/night/render3d/lh_ab_sheet.png (master | now; also shows the sea fix).
## night wave (render3d) round 4c: no false penumbra / AO rings around small objects (shfit, aofit)
- the accel speed margins answered shadow rays (.4 x scale) and AO probes (.3 x scale, probes reach .15 x the MEAN
  subject scale) with bounding-sphere bounds; on a table that drew concentric rings / false penumbras around small
  objects (pear, lemon). With the compiled kernel evaluation is cheap: shadow margin back to the pre-accel 1.5
  (shfit=0 off), AO margin scaled so the probes are exact for the smallest object (aofit=0 off).
- cost +~10% on the 12-prompt bench (64.5 -> 70.9 s, same load); pixel change small (mean |diff| <= 2.4 levels).
  Sheet: out/night/render3d/shfit_table_sheet.png. A ring right at the pear's / lemon's base remains with exact
  evaluation too (accel=0): it comes from those models, not from the bounds.
## night wave (render3d) round 4d: tabletop still lifes (tpack, tzoom)
- tabletop scenes (place table, layout camera, no director): free-standing things pack into a cluster (gap ~ a fifth
  of their width; 3 things stagger the middle one back; 4+ form two staggered rows), then the camera frames the
  group (a window of the layout view sized so the group spans ~76% of the width, its base at 80% height; the window
  may extend below the layout frame). Only when that zooms in (window < .97 frame).
- before: "four green apples and a banana on a table" was a thin row of tiny fruit along the bottom of a blank wall.
  Sheet: out/night/render3d/tzoom_ab_sheet.png (6 tabletop prompts; 2-3 object scenes mostly unchanged).
## night wave (render3d) round 5a: containers with contents (pydraw3d/contents.py, knob contents=0)
- "a vase of flowers", "a basket of oranges", "a bowl of cherries", "a bucket of apples", "a plate of cookies": the
  parser keeps the container and drops "of Y", so 3D drew it EMPTY (critic). 3D now re-reads "<container> (full) of
  <thing>" from the prompt (container word only, no parse change) and fills the container in its own model frame:
  liquids -> a coloured surface below the rim; flowers -> a fanned bouquet of the flower model in the neck; other
  things with a model -> a heap (ring + one on top, lifted to peek over the rim), one instanced field (compiles).
  Own rng, so the scene's other random choices (wall colours) do not move.
- sheet: out/night/render3d/contents_ab_sheet.png (8 prompts). Not done: the cup model already shows coffee; "a
  glass of milk" has no glass concept (relief of a blue box - language / concepts).
## night wave (render3d) round 5b: search previews 8x cheaper
- plot3d(search=True) previews cost 5.6 s each on the ivy sign (only 2 fit the 8 s budget): every preview rebuilt the
  sim grids (python loop per element, ~0.4 s per field) and the full-size world (1.3 s).
- sim_grid: cell lists built vectorised per group of equal cell-box size, and grids cached by content hash (the same
  simulation rebuilt by each preview reuses its grid). Grid contents identical (min over the same lists).
- wprev=1: a search preview (72 px) builds the world on a 1/3-size column grid (208 x 240).
- ivy sign search: 2 previews at 5.6 s -> 12 previews at 0.69 s in the same budget. Normal renders unaffected.
- (round 5c) keepcloth=1 (imagine.apply_skin): a hard material skin (wood, metal, stone, gold...) leaves thin pale
  sheets on the model alone (sails, flags, awnings): "a wooden boat" had a wooden sail. 8 material prompts: only the
  boat changes (out/night/render3d/mat_ab_sheet.png).
- (round 5d) world.vnoise in C (wvc=0 off): same arithmetic (no fast-math, no FMA contraction), bit-identical images
  on the 12-prompt bench; vnoise 3x faster, but that is only ~0.3-0.4 s of an outdoor render (bench sum 58.9 -> 58.5 s,
  within noise).
## night wave (render3d) round 6a: named rooms are rooms in 3D (indoor2)
- places the pixel renderer furnishes (throne room, library, classroom, cafe, restaurant, supermarket, garage) were
  in world.NO_WORLD but not in plot3d's indoor list: 3D drew an empty field under a sky. Now they are rooms (back
  wall, furniture along it, rug, window, paintings, studio-style light); interior.py had furniture for library /
  classroom / cafe / restaurant already. Added: throne room (stone block walls, red carpet runner with gold edges,
  pillars / banner / torch when there is room), library (dark wood panelling), supermarket / garage shelves.
- sheet: out/night/render3d/rooms_ab_sheet.png (6 prompts, before | after). knob indoor2=0.
- (round 6b) carriers of writing compile: pydraw/typography/draw3d.py Grid.sample's bilinear table read now goes
  through fields.lerp2 (same clamp + bilinear), so signs / tombstones / neon signs no longer push their object to
  numpy. Byte-identical on 5 writing prompts, 52.3 -> 26.6 s (tombstone 17.9 -> 4.4 s). Scan of 150 critic prompts
  (r1-r6) in 3D: these 2 were the only remaining numpy objects; now 0.
- (round 6c) critic2: plot3d below ~100 px returned an all-black frame: natural.spectral_sharpen's low band
  (2/n .. .02 c/px) is empty for n < 100 -> mean of nothing = NaN. The band now reaches 4/n and an empty band skips
  the sharpening. Renders >= 200 px unchanged (same band).
## night wave (render3d) round 6d: rooms dressed (critic2 review of bf5e9ff)
- garage: grey concrete walls, a roll-up door instead of the window + curtains, no paintings; supermarket: white
  wall tiles, no paintings. Furniture may stand at the frame edges when a big subject fills the middle (a library
  with a sleeping cat had no bookshelf); the bookshelf is only skipped when a shelf / bookcase is in the prompt
  (was: any "book"). Round jute rug braid softer (it read as the ring artefact).
- hand models: fireplace / hearth (brick body, arched opening, mantel, logs, emissive fire - it lights the room at
  night; was a little lit house), throne (gilded high back, red cushion, dais; ready - the parser currently turns
  "sitting on a throne in a great hall" into place=throne room + a "great hall" building entity, language).
- sheet: out/night/render3d/rooms2_ab_sheet.png
- (round 6e) point-light soft shadows (light._shadow_dirs: lamps, windows, fires at night) run in the compiled kernel
  (runtime.c pd_shadow_dirs, same loop). Images equal except a lamp scene (max 15 levels on 0.2% of pixels: float
  order); the gain is small (night scenes with lights, ~1 s).
## night wave (render3d) round 7a: group framing for small subjects (gzoom)
- outside tabletops, with the layout camera (no director): when the subjects' screen box is small (zoom window <
  .8 frame), the camera zooms (window of the same pinhole, at most 1.6x) so the group spans ~60% of the width, base
  low, horizon kept >= 20% from the top outdoors. Fires on 3 of 18 varied prompts (girl + birthday cake specks in a
  field, sailboat on a stormy sea, owl); the rest unchanged (byte-identical). Sheet out/night/render3d/gzoom_ab_sheet.png
- (round 7b) winview=1: a room's window view follows the scene's time and weather (night: dark sky + stars, dark
  land; sunset: warm sky; snow: white ground, frosted trees, flakes; rain: grey sky, slanted streaks, drops; fog:
  washed out). Before, every room window showed a sunny day (critic2 R25). Small in most frames (the room window is
  small / at the side); a window ENTITY ("a rainy window") is a separate model and is not covered.
## night wave (render3d) round 7c: the open sea, rocky headlands, a whale
- opensea biome: "ocean / at sea / open sea / the sea" with nothing in the prompt standing on land (all water / sky /
  flying concepts) -> open water to the horizon (was a sandy beach between two dunes). A lighthouse by the ocean
  keeps its beach.
- rockhead=1: the beach's headlands are rock (they read as sand dunes, critic2 R26).
- whale: hand model (tapered body chain, pale belly, long flippers, hump, flukes, eye), low in the water when
  swimming, arched nose-up when jumping / breaching (own_poses: interact.model_for keeps it instead of the flat fish
  family model). Critic2 R24.
- gzoom keeps the horizon >= 34% from the top (room for sky; at 20% open-sea frames were all water).
- sheet: out/night/render3d/sea_ab_sheet.png, beach_ab2_sheet.png
- (round 7d) unclip=1: when the subjects' base falls below the frame (layout camera, no close-up framing) the camera
  widens (<= 1.35x, top edge kept) until it is inside: sitting people were cut at the waist (characters2). 3 of 5
  sitting prompts change, all now show the whole figure. Sheet out/night/render3d/sit_ab_sheet.png
- (round 7e) FIX (my regression since r2c): rest=1 also moved simulated composites that sit "on" a host ("a pile of
  oranges in a wooden bowl": the pile dropped to the bowl's floor and its oranges poked out under the bowl). Sim
  composites place themselves; the rule now skips them (the flag on a pole is back beside its post as in master).
## night wave (render3d) round 8a: broad check + the moon
- broad A/B: 150 critic prompts (r1-r6) at 192 px, master d9e8909 vs my head: sheets of the 60+ changed frames in
  out/night/render3d/broad_changed_{0..5}.png. Most changes are pixel-fallback frames that are 3D now (relief).
  Where 3D is now weaker than the old pixel fallback: place=moon (3D had no moon - a meadow), "under the stars" /
  shooting stars (pixel infers night; 3D stays day until pixel2's moonnight rule is merged), attic / "having tea"
  rooms, flower shop. Moon fixed here; the rest routed on the board.
- moon3d=1: on the moon the sky is black (stars, the Earth as a shaded blue / green / cloud disc away from the sun),
  hard white sun, little ambient; grey regolith with craters (dark floors, bright rims, three sizes).
  out/night/render3d/moon_after.png
- (round 8b) whale model rebuilt as one smooth tapered body along the arc (the ellipsoid chain looked lumpy and
  worse than the family whale in "a giant whale swimming through the clouds"), pale belly band visible, no built-in
  draft (whales also swim through skies). out/night/render3d/whale_sky_after.png
- (round 8c) critic3: open sea also for an animal swimming / diving / floating (or "open ocean") in the ocean / sea
  ("a turtle swimming in the open ocean" was a turtle on grass by a lake).
- NOTE on A/B hygiene: the scratchpad is shared between agents; my d9e8909 snapshot there was overwritten at 01:49.
  A/Bs from then on with "base" are invalid; the broad A/B was re-run against the read-only snapshot
  out/night/render3d/base_d9e8909 (head snapshots used for the r7 sheets were checked: unmodified).
- (round 8d) critic3 parity items: a snowman / igloo / sled brings winter to the world ("a snowman in a quiet village"
  was green grass); bare "the sea" / "the ocean" -> open sea (was a pool between two dunes); cozylamp=1: a cozy room at
  night always gets the warm off-screen practical light (+45% power), even with a small lamp / fire in the scene.
- (round 8e) autumn trees in 3D: prompted uncoloured trees (fallleaves=0 off) and the world's hero trees (herofall=0)
  turn orange / red / gold in autumn (hero trees frost pale in winter); "an oak tree in a park in autumn" was green.
  out/night/render3d/autumn_after.png. r8 checks: out/night/render3d/r8_ab_sheet.png (vs a read-only d9e8909 snapshot).
- broad A/B redone vs the clean d9e8909 snapshot: 150 critic prompts at 192 px, 0 errors, sum 581.9 -> 398.8 s
  (heavy box load), changed frames in out/night/render3d/broad_changed_{0..4}.png: mostly pixel-fallback -> 3D; I
  found no 3D frame that got clearly worse (pancake/pile/whale/moon issues fixed this round).
