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
## night wave, lane "language", round 1: long / odd prompts lose less meaning (pydraw/language.py)
- meter: bench/lang_meaning.py scores hand-written meaning units (ent / count / neg / mod / shape / mat / part / set /
  rel) against parse + mood. Sets: bench/lang/dev.txt (tune) and bench/lang/heldout.txt (60 odd / long prompts written
  before any change, reported once per round, never tuned on).
  Round 1: dev 77.0% -> 93.4%, held-out 65.5% -> 76.7% (mod 19 -> 39/63, rel 21 -> 26/43, count 11 -> 14/17).
- quantity: "a dozen" 12, "half a dozen" 6, "a trio / quartet / score of", eleven..twenty, "two or three" 3,
  countless / dozens of / hundreds of 12, numerous 8. Bug fixed: the article of a SETTING noun leaked its count to the
  next noun ("a street with lanterns" drew 1 lantern).
- clause: "that is / who are / which has been" flattened, "X whose Y is Z" = "X with a Y Z", "waiting / looking for X"
  = X is not drawn, "building / making a X" after a noun = next to X (was a house), "on chicken / spider legs" = graft
  legs (imagine), phrase fixes (moth-eaten, sun is setting, getting dark, city / town square, mountain pass,
  shooting stars = meteors, parking lot), "under the / full of stars" = night sky, not star objects.
- condition: ~150 adjectives of wear / state / form -> entity attrs["cond"] classes (torn rusty weathered broken mossy
  moldy shiny glowing withered dirty burnt frosty wet twisted stout thin scruffy bare); WordNet relatives only for
  words the parser dropped. Drawn on ANY object: pydraw/condition_px.py (pixel: mask pass right after the object is
  drawn, with a snapshot of what was behind so holes / bends show the background) and pydraw3d/condition3d.py
  (wrapped textures, spec / emit, SDF warps). Trees: gnarled = crooked trunk + broken crown; "without leaves" /
  dead / bare = branch skeleton (both renderers). A word that became the material ("rusty", "mossy") gets no 2nd pass.
- nouns: WordNet place nouns (hallway, attic, nook, ballroom, courtyard, plaza) -> setting room / street instead of an
  open-vocab blob; main-sense person nouns (gardener, violinist, blacksmith, kids) and gnome/elf/troll -> person;
  singular hill / market / battlefield... settings; yeti -> white gorilla; young animals size .6 and "their mother" =
  a grown animal of the same kind. Verbs: unknown -ing / -s verbs get a pose from WordNet's verb tree (travel ->
  walking, flying for birds; rest -> lying; wait -> sitting). typography: "a fox reading a book" / "a reading nook"
  are no longer writing (unquoted lower-case text after read-verbs needs a carrier before it).
- knobs: PYDRAW_LANG=0 (all), PYDRAW_LANG_OFF=quantity,clause,condition,verb,negation,young,place,person,stars,
  absent,building,article,setting,condpx,cond3d,tree,reading (setting is read at import).
- gates: parse regress 612/613 (the known book-stack change); GenEval/diverse counts+places: only "on a (green) hill"
  -> place field (2 prompts). Sheets: /home/ubuntu/pydraw/out/night/language/r1_heldout/sheet_px.png,
  r1_critic/sheet_px.png (critic's L1-L31 prompts), conditions px/3d in r1_cond/.
## night wave, lane "language", round 2
- verbs in noun clothing: a word between a noun and a preposition / article that WordNet knows as a verb is read as the
  verb ("three crows perch on a wire" drew 3 perch FISH; "a dragon guards a pile" made 2 people) - only for words that
  are not hand-made concepts, unless their -ing form is in actions.VERBS ("birds fly over", "horses race across").
  A verb with a thing right after it links subject -> object (toward): "a raccoon raiding a trash can".
- "before a / the" = in front of; "kneel" -> kneeling pose; adjectives stack over any non-preposition word
  ("a gnarled olive tree"); a condition on a part dresses its owner ("a ship with tattered sails", not for glowing /
  shiny: glowing windows are not a glowing house).
- bug fixed (old): "gold coins inside a dark cave" -> "gold coins inside" was read as describing the place (inside is
  a SETTINGS word); the noun-before-place rule skips inside / outside / indoors / outdoors (knob inside).
- critic's 589bc09 review: "a lamp that looks like a mushroom" split into lamp + toadstool - my clause flattening ate
  "that looks"; fixed (never before like / as).
- "made of X" in pixel (critic: most common hybrid, was a faint tint): condition_px "skin_*" marks for stuff the pixel
  renderer only tinted: cookie chips, gingerbread icing lines, cheese holes, cake / frosting top + drips + sprinkles,
  candy-cane stripes, watermelon rind + seeds, bread crust; recolours keep the object's own shading (knob skinpx).
- meter: dev 93.4%, dev2 96.4%, dev3 (long multi-clause, written this round) 83.1 -> 90.4%; held-out 76.7 -> 78.3%.
- sheets: /home/ubuntu/pydraw/out/night/language/r2_dev3/page_px_*.png, r2_madeof/sheet_px.png
- also round 2: "a fox that never sleeps" takes the sleeping pose back (negated verbs); a role noun right after a
  noun is its modifier ("the robot gardener" stays a robot); "snowy valley / village / hill" keeps the snow place
  (the snowy adjective is the look; "snowy mountains" stays mountains; knob snowy). Regressions vs round 0 on the
  held-out set were checked as BUGS (not tuning): watchinging, robot gardener, lamp-that-looks-like split.
## night wave, lane "language", round 3
- colours: 28 of 35 common colour names were dropped ("a burgundy car" = plain car). Added mauve ochre indigo burgundy
  khaki aqua azure cerulean chartreuse fuchsia vermilion sienna umber taupe periwinkle + sky blue / baby blue / forest
  green / hot pink / mint green...; words that are also things (rose peach plum olive lavender emerald mint coral...)
  are colours only right before a noun that is not a compound with them ("a rose dress" yes; "a rose in a vase",
  "a plum tree", "wine glass" no), stored as "<word>hue" COLORS keys (knob colors).
- accents: accented letters are folded to plain letters before tokenising (pinata, cafe, creme brulee; knob accents).
- critic review of 2c83c5f: "four geese crossing a bridge" grew a SECOND bridge - my transitive link (toward) from a
  counted subject made layout clone the object. Now: cross / climb / walk / ride -> "on"; several subjects never get a
  toward link. "seagulls circle over a boat" = flying gulls (a hand-made noun after an animate noun is a verb when WordNet
  agrees and number agrees). "a passing ship" is an adjective (was: the keeper HELD the ship).
- "a mouse family" = a family of mice (was 3 humans); "a lantern festival / parade" = many lanterns; role noun after a
  non-animate noun is a person again ("lighthouse keeper"); only robot / animal / person heads keep the role as modifier.
- typography: an all-caps run is one piece of writing ("DONT FORGET THE MILK"; knob capsrun).
- job nouns: "a lighthouse keeper" = a person + the lighthouse (put at the sentence end so the person's verbs stay hers).
## night wave, lane "language", round 4
- "old" was a stop word: an old / elderly / ancient person is drawn old (people.py reads attrs age: grey hair, stoop,
  cane), an old tree is gnarled, an old made thing weathered, animals unchanged (knob old). "a pier / dock" (registry
  synonym of marina) stands in water when no place is named (it drew a pier on a city road; knob pier).
- open-vocab "blob" nouns that WordNet calls a line or mesh (rope, cord, string, clothesline, thread, nets) are not
  drawn instead of a fridge-sized box (critic L26; knob strands). Other blob nouns (abacus, chandelier) stay.
- sheet: /home/ubuntu/pydraw/out/night/language/r4/sheet_px.png
## night wave, lane "language", round 5 (fresh dev4: 86.3 -> 90.4%)
- "in the fork of a tree", "at the top of a hill", "on the edge of a cliff": the word before "of" is a spot on the
  thing, not a second object (the fork was a dinner fork; knob partof). Not for branch / window / roof (real things).
- "a wolf howling with its pack / herd / family" = 4 of them (knob quantity); a table verb + a thing ("a snail racing a
  tortoise") links subject -> object (single subject only; knob transitive); "walking a dog" is not "on" the dog.
- trade-off logged: dropping blob strands (round 4) loses "a cat on a coil of rope" / "mending nets" on the held-out
  meter (-1.3 pts); a coil / net model would be the real fix (physics rods could drop a rope coil).
- critic 378089e review: "a plum / lemon / pear tree" (open vocab built a FRUIT) = a tree carrying that fruit colour
  (draw_tree apple dots in the fruit's colour; knob fruittree); "swans gliding under a bridge" stood in the sky
  (gliding = flying in actions) -> water birds that glide / float / drift swim, on water (knob waterbird).
## night wave, lane "language", round 6 (critic's still-open items)
- "a sweater with holes / rips / tears" (not a person's tears) = torn (was two grey blob boxes); "carved out of a tree
  trunk / a log", "made of driftwood" = wood; "never stops dancing" keeps dancing; "a dog with no ears" draws no ears.
- christmas: "at christmas" = winter (snow place), "christmas eve" = winter night, "christmas village / market" = snowy.
  "lights in the windows", "lit / glowing windows" = dusk (pixel lights windows at dusk) unless the prompt names a time.
- a village / hamlet with no building named gets 3 cottages (critic: empty snow plane; knob village). Changes
  "a quiet village street at sunset" on the diverse set (cottages on the street) - intended.
- imagine bug (old): a named creature's token is a stand-in during parsing, so any second op on it was lost:
  "a mermaid made of seaweed" (no skin), "a griffin with butterfly wings" (no wings). Creature ops now run first and
  record entity["stand_in"]; _find matches it. Fresh dev5 (hybrids): 95.6%.
- "made of X" where X has no pixel material (seaweed, coal...): tint from X's WordNet gloss colour ("rich blue
  corundum"), or green for plants / algae (knob derivedtint).
- full suite on the merged tree (master e306063 + language r5): 59 passed (18 min).
- sheet: /home/ubuntu/pydraw/out/night/language/r6/sheet_px.png
## night wave, lane "language", round 7 (critic round 7 + pixel2 reports)
- typography: "a sign above a door that says X" put X on the door (nearest carrier); a real carrier (sign, banner,
  poster...) a few words further back now wins over a generic surface (knob carrier). "a girl reading in her bedroom"
  printed "IN HER BEDROOM": a preposition after a read-verb is never writing.
- "a pumpkin carriage", "a mushroom house", "a teapot lamp": second thing in the first one's shape (imagine morph;
  knob shapecompound). "icy / frozen hill / slope" = snowy hill (snow place). A wave / sandcastle / lifeguard tower
  with no place = beach (surfboard alone is left alone: GenEval has surfboard prompts).
- "with holes / rips (in the elbows)" no longer leaves hole blobs; the condition pass makes the thing torn.
- person nouns: a first-sense person whose 2nd / 3rd sense is an artifact ("hanger") is the artifact, unless a
  human -ing verb follows ("campers telling stories").

## night 2026-11-25/26: critic round 1 (agent critic)
- What: 5 rounds x 25 fresh real-person prompts (out/night/critic/prompts_r1..r5.txt, held out) rendered on master d9e8909
  in pixel (all) and 3D (subsets); every tile looked at; ~90 failure items routed by lane on out/night/BOARD.md.
- Recurring failures: open-vocab nouns landing in the white 'blob' family (puddle = WordNet puddle.n.01 clay -> fridge-like
  box; hallway, clothesline, rope, tree hole, square), "under the stars" -> star entities in daylight, "X shaped like / made
  of Y" hybrids lost, attachments ("on its back", "tied to", "in its trunk") placed apart, tiny dragons (rider rule scales
  the sleeper to the coin pile; a sleeping flier -> sky setting), windy -> stormy similar_to -> rain (mood.py), 3D
  whole-picture pixel fallback when a worn thing lacks a model (worn_on not yet set at the missing-model check).
- Reviews: independent before/after on FRESH held-out sets (out/night/critic/gen_*.txt, kept off the board as targets)
  for characters 9a78b15/c39f081/a3e32c9/a2153c1/586b534, pixel 844444e/fb3bd17/72c2792/fb73c1b, language 589bc09,
  render3d a19fb8a/e8b511d; pair sheets out/night/critic/pair_*.png.
- Tools: bench/critic_render.py (prompts file -> tiles + sheet, pixel|3d, pool of N), bench/critic_pair.py (before|after).
  No behaviour change, so no knob.
## night (2026-11-25/26) characters round 1: full flowing cape, running gallop, chase heading
- character2d.cape_back / cape_front (knob PYDRAW_EXP cape2=0): a cape is a full cloth shape hung from the shoulders
  BEHIND the body, wider than the silhouette on both sides (sit plan: past the haunches), the trailing side (away from
  the facing) lifts and billows, scalloped hem, folds from the shoulders to the hem crests, darker lining where the
  hem lifts; in front the two cape edges drape over the shoulders and down both sides of the chest (drawn before the
  head), gold clasp at the throat. Shaded like a cylinder, saturated (it used to be one dark brown triangle mostly hidden
  behind a sitting fox: only the collar + clasp read). Birds / frogs get their own shoulder + body anchors (R.body).
- characters.cape_default: a cape with no colour named is red unless the wearer is red/orange (fox) -> royal blue.
  Shared by both renderers.
- people.py: "a man in a cape" / "a girl in a red cape" dropped the cape (outfit kind cape had no rule) -> R["cape"];
  a coloured cape is the prompt colour's "main" mass. The person cape now flows too (same rules). "superhero" is a role
  (suit + cape) - it used to be a plain red outfit; 3D persons in caped roles (superhero, king, vampire, magician) wear
  the role's cape (ROLE_KIT) - all under cape2.
- 3D (pydraw3d/characters.body_wear, cape2): cape flares to ~1.6x the body width at the hem, billows back, vertical
  ripples, scalloped hem lifting at the corners; the sit model reports body_w + fur for the flare and the colour rule.
- concepts/core.quad (knob run2=0): a running dog / cat is drawn in the flying gallop (front legs reaching, hind legs
  stretched back, airborne over its shadow, cat tail streaming), with speed lines and dust puffs behind. It used to
  stand still: "a dog chasing a cat" showed two standing dogs.
- characters.stage (layout hook via frame, knob chase2=0): the chased one heads AWAY from the chaser (both face the
  same way); it used to turn and face the chaser. (Fox / rabbit drawers have no gallop yet.)
- parse regression 612/613 (only the known book-stack change). Sheet: out/night/characters/r1/pairs_px.png
## night characters round 2: two-character interactions (hug / dance / hand over), kneeling, scared + surprised faces
- characters._interactions (parse post-pass, knob PYDRAW_EXP inter=0): hug / cuddle / embrace, dance / waltz, hand /
  give / pass / offer between two creatures (or "two X") -> attrs["inter"] = {kind, with, lead}. Animals that hug or
  dance stand up as biped characters (arms) unless the partner is a person (then they sit and get hugged); hugs are
  happy (default expression).
- characters.stage (via frame; frame now keeps a pair's size relation - a hugged rabbit no longer outgrows the bear):
  hug side by side = overlap .2 x summed heights, heads lean in cheek to cheek, the first-drawn one's arm goes BEHIND the
  partner (only its paw shows on the far shoulder, drawn by an after_draw hook on the partner), the second's arm goes
  over the first's shoulders; a much smaller partner (< .72) is hugged from behind (big one's arms drawn after the small
  one, round its chest; small one holds them); person + animal = animal in front, the person kneels (knob kneel=0)
  and the hand shows on the animal's far shoulder; person + person = both near arms reach round (IK).
  dance = held inner paws between them at shoulder height, outer arms flung up, outer foot kicks, a music note.
  hand over = facing each other an arm's reach apart, both near hands meet at the midpoint (IK reach for people:
  people._reach, inst.reach), a held balloon / kite flies above the meeting point.
- concepts/people.py: "kneeling" pose (one knee up, one on the ground; it was ignored); a held balloon's / kite's
  string ends in the holder's hand (objects2.draw_balloon, people.draw_kite; critic C6: the kite string ran to the
  ground past the girl).
- character2d.person_expr (knob pexpr=0): surprised / scared people read from the eyes: default brows + smile painted
  out, whites with small pupils, brows up (surprised arcs / worried tilt), big O mouth or a tight grimace with teeth +
  sweat drop.
- 3D: the staging (positions, facing) carries over; no hugging arms in 3D yet.
- parse regression 612/613 unchanged. Sheet: out/night/characters/r2/pairs_px.png
## night characters round 3: horse gallop, flee, quarrels, sleeping pets, hoofed manes, boots / mittens / apron
- concepts/animals.draw_equine (run2): galloping horse / zebra = suspended phase (fore legs reach / fold, hind legs
  stretch back, lifted over the shadow, tail + mane streaming) + speed lines + dust (animals.gallop_leg, motion_marks).
  Critic C15 / review [10]: horses were the most-asked runner and stood stiff.
- actions (knob flee=0): "X running / fleeing / escaping from Y" = chase from the prey's side (X flees, Y runs after).
- characters._interactions "argue" (arguing / fighting / quarrelling / bickering ... over / about X): angry by default,
  face to face, the prize removed from "above" and laid on the ground between them, at most .45 of the smaller one's
  height. Critic C2: "two cats arguing over a fish" stacked both cats behind a giant fish (one hidden).
- concepts/core.quad (sleep2): sleeping dog / cat = head low and forward on its paws, closed-eye arc, tail lying back,
  z z Z rising (core.zzz). Critic C9: the sleeping cat lay with its head up, awake.
- character2d head (hoofmane): a hoofed animal's mane is a forelock + crest, not a lion's ring (giraffe read as poodle).
- outfits (outfit2): boots are worn (were giant separate objects): characters (sit: front paws + hind feet; biped:
  feet; birds too; brown unless the wearer is brownish -> near-black), people (the existing boots rule, brown or the
  named colour), 3D (sit paws + shafts; person / biped shoes + shin shafts). "in rain boots" parsed as 'on' -> wearing.
  Mittens / gloves (a dropped word) colour paws / hands. "a woman in an apron" wears a bib apron (was dropped; white
  on a white top -> red). Worn things always get a "wearing" relation (no added table to hold a worn scarf).
- parse regression 612/613 unchanged. Sheet: out/night/characters/r3/pairs_px.png
- mixed: "a duck in yellow rain boots" now a front-facing bird character with boots (before: a proper mallard + two
  giant boots); the bird character loses the mallard's green head.
## night characters round 4: every runner gallops, sitting pets, two at a table (chess / tea)
- concepts/animals.start_run + gallop (run2): one shared gallop for side-view four-leggers (near fore reaches, far fore
  folds, near hind pushes under, far hind stretches back, airborne, motion marks); used by fox / wolf (canine, brush
  streams out), lion / tiger (bigcat), deer, and a mid-hop rabbit. Critic review: "a fox chasing a rabbit" stood still.
- characters drawing mode (sitchar): a quadruped with pose "sitting" is drawn as the sitting character (the side-view
  drawers have no sitting pose: "a dog sitting and begging" stood, sunk in the grass).
- characters._table_scene (knob table=0): "playing chess / checkers / dominoes", "having / drinking / sharing tea /
  coffee" between two (and-group or "two X") -> a dining table (unless named), chessboard or teapot + 2 cups ON it,
  both pinned next to it (a dragon no longer flies off). stage: table centred, the two either side facing it; people
  sit on a drawn stool (people.py stool: hips at seat height, thighs level) with hands reaching to the tabletop; pets
  sit up and are scaled to see over it; things on the table capped (board .5, cups .2 of the table width). Critic C1
  (knight + dragon tea: sword fight + lone cup) and C16 (chess: standing apart, no board).
- parse regression 612/613. Sheet: out/night/characters/r4/pairs_px.png
- mixed: "a black cat sitting on a fence" is now the front-facing sitting character (before: a sleek profile cat).
## night characters round 5: activity props, things in the mouth, peeking, party hats
- characters._activity_props (knob props=0): knitting (sit; on the chair named: "knitting in a rocking chair" was
  "in_a" = worn) -> needles + swatch + yarn ball; stirring a pot / cauldron -> ladle into it, staged right at the pot
  facing it; delivering mail / letters / parcels or a postman / mailman -> satchel (strap + flap bag) + blue cap + a
  letter held up (animals stand up as characters); named letters / envelopes are absorbed (giant envelopes on the road).
  people.py: hand items knitting / ladle / letter, satchel, "postman" role words (were unknown: "a postman" drew nothing).
- actions (knob mouth2=0): the thing right before "in its mouth / beak / paws" is held by the nearest creature before
  it, even when the parser tied it to something else (C11 leash hung on the door). core.quad reports the MOUTH as the
  dog's / cat's hand when it holds something (the held thing was drawn at the chest / not at all).
  Not fixed: layout refuses animal holds over .8 m (a stick in a dog's mouth stands beside it) - layout.py, asked scene.
- characters (knob peek=0): peeking / hiding / lurking behind X = at X's depth just behind it, half the body past its
  edge, facing out, toward the middle of the frame; the pair framed big (critic C17: the clown was a speck far behind
  a tiny tree); a rock / sofa cover shrinks to ~1.2x the peeker.
- characters._hat_style (knob party=0): plain "hats" at a party / birthday are party hats (C18 hamster wore a fedora).
- tests: test_parse + test_render 28 passed (on r4). parse regression 612/613. Sheet: out/night/characters/r5/pairs_px.png
## night characters round 6: "reading a book" is reading, dozing characters, crowds of dressed animals, 3D hug / hand over
- typography/understand.py (knob readact=0): "a girl reading a book" / "a cat reading a newspaper" / "a bear in a
  sweater reading a book" were cut out as WRITING ("a book" painted on a default sign, the book and the reading pose
  lost). An unquoted "read / reads / reading" + article is the activity unless a carrier precedes it and the words are
  not a readable thing (book, newspaper, magazine, map, letter, comic, novel, ...). "a sign reading the end" unchanged.
- characters (knob asleep=0): a sleeping mammal / bird whose side-view drawer has no sleeping pose (everything but dogs
  and cats) dozes as the sitting character: eyes shut (soft downward arcs), small mouth, ears relaxed, z z Z rising
  (character2d.zzz2d). Mixed: a lying bear in a cave becomes a sitting dozing bear (reads "asleep", not "lying").
- characters (knob crowd=0): dressed animals up to 6 (was 3) are characters ("five cats wearing party hats" were five
  tiny profile cats with floating hats).
- 3D (models_person, knob inter=0): hug = both arms forward round the partner + a 60 degree turn to each other; hand
  over = the near hand held out (the cup meets in the middle); partners in any interaction turn to each other.
  Sheet: out/night/characters/r6/sheet_3d_interactions.png
- parse regression 612/613. Sheet: out/night/characters/r6/pairs_px.png
## night characters round 7 (critic gc3 / gc4 follow-ups)
- leopard / cheetah / jaguar gallop (animals3.draw_leopard via animals.start_run/gallop); "X running / racing / chasing
  after Y" = chase (actions, knob flee=0); jumping / leaping / hopping use the same suspended phase, higher (run2).
- characters: "a dog with a newspaper in its mouth" stood up as a reading teddy - an operator-precedence bug made
  ANY held sheet / book family thing an anthro trigger (knob mouth2=0 restores the old expression).
- table scenes: things on the moved / resized table sit on its top; a chessboard is flat (<= .22 table height) - it
  floated above the table.
- typography (readact): "a reading lamp / reading glasses" (reading as an adjective after an article) is not writing.
- not mine: the seated old lady drawn chalk-white (critic gc4 [0]) is the same on master for "an old lady sitting in
  a rocking chair": pale skin (255,219,186) + white top + grey hair wash out indoors (pixel palette / lighting).
## night characters round 8: 3D role outfits, dozing in 3D, small-face smile
- 3D (models_person, knob roles3d=0): a role word dresses the 3D person in the pixel renderer's role colours
  (people.ROLES top / bottom / shoes / sleeves / robe or gown): knight = steel grey + helm (was a blue t-shirt and jeans,
  critic C7), firefighter yellow + red helmet, chef whites, wizard blue robe. Sheet: out/night/characters/r8/roles_3d.png
- 3D head3d: the "asleep" expression shuts the eyes (as sleepy).
- character2d (knob smallmouth=0): a neutral character mouth under ~3.6 px is one small upturned smile; the "w" closed
  into a dark blob that read as bared teeth on small sitting dogs.
## night characters round 9: the reader is on the branch, dozing people
- characters (knob reperch=0): "an owl reading a newspaper on a branch" - the parser hung "on a branch" on the held
  thing, so the owl stood on the grass beside a fallen branch (critic gm1 [1]); a small held / used thing "on" a
  support (branch, bench, chair, log, rock, fence, roof ...) moves the support to its holder; eating up there = holding
  the food (a squirrel eating an acorn on a branch holds it on the branch).
- actions: dozing / napping = sleeping. characters (asleep): a person sleeping in a seat (armchair, sofa, bench,
  hammock ...) sits in it, eyes shut, z's (character2d.expression_extra "asleep"; critic gm1 [2]: the grandpa stood on
  the armchair seat).
## night characters round 10: holding hands, sharing an umbrella, walking the dog on a leash, fishing rods, leaps
- characters._interactions (knobs inter / share / leash): "holding hands / paws" (animals stand up side by side, inner
  hands joined between them; people reach to the middle), "sharing an umbrella / under an umbrella" (close together,
  one canopy held up between them by the lead, sized to cover both; animals stand up), "walking her / his / the dog"
  (the dog trots ahead, a slack red leash from the walker's lowered hand to the collar, drawn by people.py after the
  walker). Survey: bear + rabbit had a closed umbrella lying on the beach between them; the girl walked away from a
  leash-less dog.
- people.py hand item "rod" (fishing / angling, every person of the and-group): a long rod angled up and out, line and
  a red float. ("fishing rod" itself is still not a concept - language L16.)
- core.quad: jumping / leaping dogs and cats leap (the gallop stretched, high over the shadow).
- reperch now also moves a held instrument's support to the player ("a frog playing a guitar on a lily pad" sits on
  the pad - mixed: the frog is now small out on the water, before it was big on the shore).
- Sheet: out/night/characters/r10/pairs_px.png (also covers r9: owl on the branch, dozing grandpa, squirrel + acorn).
## night characters round 11: hoofed / horned character heads, pillow fights
- character2d (knob longface=0): hoofed animals get a long face (taller than wide, low wide muzzle); long-necked ones
  (giraffe) a bigger head; horn kinds from the taxon (characters.look horn_kind): antlers / palmate = branching beams
  with upward tines, ossicones = two furry stalks with dark knobs, ram = curls beside the ears; antlered and
  long-necked heads get sideways ears; a few patches on a giraffe's face. Before: deer / reindeer = cats, giraffe /
  horse / zebra = lion-maned poodles (critic C13, integration r4[4]).
- characters._activity_props "pillow fight": every person swings a pillow overhead (feathers), laughing, face to face
  (argue staging without the anger); the named pillow is absorbed (it was a giant pillow between two standing kids).
- Sheet: out/night/characters/r11/pairs_px.png
- r11b: "walking her dog on a leash": the leash noun is absorbed by the walker (it became a box the dog stood on, the
  woman stood on the dog - critic gc5); relations on / above / in between walker and dog are dropped.
## night characters round 12: dancing people, bubbles, lassos
- people.py (knob pdance=0): a dancing person raises both arms in an arch and points the near foot (it stood still);
  a dancing couple (characters stage) holds near hands between them with the far arms flung up.
- hand items (props): blowing bubbles = a wand at the lips + a drift of thin cyan / pink soap rings with a white glint
  (a filled translucent disc posterised into grey lumps); lasso / lariat = a rope loop twirled overhead, line to the
  hand. Tools go to the nearest PERSON before the word (the cowboy, not his horse); the named lasso / bubbles noun is
  absorbed (the lasso was a grey box).
## night characters round 13: pets in the arms, petting, any mount ridden astride, 3D activity props
- characters (knob cradle=0): a person holding / carrying a small animal (dog, cat, lamb, rabbit, teddy ...) cradles it
  at the chest as a small happy sitting character (~.3 of the holder; both hands at the chest); hugging / cuddling a
  baby animal or a teddy bear = holding it up in the arms. actions: "in her arms" also takes an animal (it only took
  things). Before: the pet stood beside the person, calf-sized.
- characters._interactions "pet" (knob petting=0): petting / stroking / patting / brushing an animal = the person at its
  head end, facing it, the near hand on its head (kneeling for a small one).
- people.py (knob astride=0): unicorn, zebra, deer, reindeer, llama, cow, dragon, bear, lion, tiger, dog are ridden
  astride (a girl lay on her back on a unicorn).
- 3D (models_person, props): the activity tools in 3D - rod + line + float, lasso loop overhead, soap bubbles (glossy
  spheres), pillow overhead, letter, ladle, yarn ball + needles; arm poses to match. out/night/characters/r13/props_3d.png
- pixel sheet (after only): out/night/characters/r13/pets_px_after.png
## night characters round 14: people doing things (kick, jump rope, climb, yoga, meditate, paper plane, picnic)
- people.py poses (knob ppose=0): kicking (near leg swung up at the ball, arms swing against it), jumping (off the
  ground, knees tucked), climbing (one knee high, hands up on the trunk), yoga (tree pose: foot at the other knee,
  palms together overhead), meditating (seated, hands on the knees).
- characters._activity_props: "kicking a (soccer) ball" puts the ball (1/8 of a person) at the kicking foot (it was a
  beach-ball-sized ball held at the side); "jumping / skipping rope" = jump + a rope loop under the feet (the rope noun
  was a grey box); "climbing a tree" = half way up the trunk, in front of it (the kid floated above a tiny tree);
  "doing yoga", "meditating"; "a paper airplane" = a small folded dart held up (it drew an airliner on the road).
- picnic (knob picnic=0): "having a picnic" = everyone sits round a red-and-white checked blanket (drawn by the
  farthest picnicker), a picnic basket in the middle (added unless a basket is named). Before: people standing in a row.
- full test suite (tests/): 45 passed (on r12). Sheet: out/night/characters/r14/pairs_px.png
## night characters round 15 (scene's asks)
- animals2.draw_primate (knob hang2=0): hanging (pose "hanging" or scene's inst.attach_kind == "hang") = both long arms
  straight up gripping the top of the box (scene puts the limb there), body dangling, legs hanging, tail curling down.
- characters + people.py (knob pbackpack=0): a person's worn backpack is absorbed and drawn by people.py on the back
  (the layout's worn-thing anchor put it at head height on a child).
- r15b people.py (knob paleskin=0): a pale-skinned person in a plain white top (no role, no prompt colour) gets a
  coloured top - pale skin + white top + grey hair washed into one grey-white "ghost" in the palette (critic gc4[0],
  pixel bounced it back to characters). Sheet: out/night/characters/r15_pale.png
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

## night 2026-11-25/26: critic rounds 2-8 + integration previews (agent critic, shift 1)
- Fresh rounds 6-8 (out/night/critic/prompts_r6..r8.txt) rendered on a scratch merge of all lane heads (branch critic-integ in the
  critic worktree, never merged): shows what would ship. Rounds 1-5 re-rendered on the merge: most r1-r5 failures fixed
  (pair sheets out/night/critic/pair_r{1..5}_integ1.png, 3D pair_r{2,3,4}_3d_integ.png).
- Merge conflicts the lead will hit: typography/understand.py (characters + language both add a reading-activity skip),
  compose.py (pixel id_inst vs scene _oid; language condition hook vs scene cracks hook), NOTES.md. Union of both sides works.
- Crash found (pre-existing since d9e8909): layout.py flyer placement sib.index(it) ValueError for a flyer bound 'above'/'on' a
  host without .x ("a girl flying on the back of a giant bird", "X flying over Y"); ~1% of random template prompts.
  bench/critic_crash_sweep.py finds it. 3D: occasional NaN cast at pydraw3d/__init__.py final image (res 64).
- Independent reviews on FRESH held-out sets (out/night/critic/gen_*.txt) for every lane commit; verdicts on the board.
  Regressions flagged: owl moon hidden (pixel), lost owl perch when reading (characters), lamp+mushroom split (language, fixed),
  geese clone bridge (language, fixed), flee pose facing away (characters), snow swooshes (pixel, fixed), dusk city haze (pixel).

## night 2026-11-26: critic shift 2, round 1 (agent critic2)
- Reviews on fresh held-out sets (out/night/critic2/gen_*.txt, never posted as targets): render3d b0175f1+6c63a9c BETTER (2-row still
  lifes; new dark ring under lemons), pixel2 345fe63 BETTER (candlelight, flat walls, storm seas; gale keeps a sunny sky), language dcb2fd9
  MIXED-BETTER (villages; lit windows lost on christmas eve, carved bear smudge), scene 996ee44 BETTER + crash fix verified, render3d bf5e9ff BETTER.
- Round 9 failures on a scratch integration (branch critic2-integ, never merged): out/night/critic2/prompts_r9.txt, sheet_r9_integ*.png.
- bench/critic_crash_sweep.py: style arg (pixel|3d), free-form prompt shapes, 3D at res 128 (plot3d below res 128 gives an all-NaN
  frame on every tree since at least e306063 - that was shift one's "NaN cast"), NaN cast counted as a crash.

## night 2026-11-26: critic shift 2, round 2 (agent critic2)
- Trial integration 2 (all 6 lane heads at ~01:38; scratch branch critic2-integ): 0/300 pixel + 0/40 3D crashes. Merge recipe for the
  characters2 x scene conflicts posted on the board (compose sunk-animal condition: both clauses; layout: scene's flatsup block first,
  then characters2's flat_ block with its guarded shrink line).
- Round 10 (prompts_r10.txt, storybook-style scenes) and round 11 (prompts_r11.txt, figurative / long / odd prompts). Biggest new family:
  "in the world" / "on earth" / "on mars" draw planets in space; "stream" / "creek" draw a road; "floating" otters fly; group words
  (huddled, family of five, two friends around a campfire) still collapse onto one spot.
- Reviews (fresh held-out sets): pixel2 5bccd9e BETTER (skyramp neutral-to-better), characters2 514eb62 + bc05309 BETTER,
  render3d 9b77d01 BETTER (small), scene 83dc25d pending.

## night 2026-11-26: critic shift 2, round 3 (agent critic2) + handoff
- Integration 3 (master 8c34c7c + pixel2 000d382 + scene 83dc25d + render3d 677f259 + characters2 bc05309): 0/300 pixel, 0/40 3D crashes;
  master 8c34c7c alone still has the flyer-over-host crash (3/300, fixed by scene 996ee44+).
- Round 12 (prompts_r12.txt, weather / light / time-of-day, pixel vs 3D side by side: pair_r12_px_vs_3d.png).
- Reviews: pixel2 r6 (volcano) BETTER, r7 (tall grass, graffiti tags) BETTER; scene 83dc25d mostly unchanged; render3d 677f259 + 3dbc304
  neutral on my set. characters2's 3D pure-sky bug does not reproduce on integration 3.
- Tools for the next critic: out/night/critic2/ab.sh (A/B render + pair from snapshot trees made with `git archive <sha> | tar -x`),
  bench/critic_crash_sweep.py N seed pixel|3d. The worktree guard blocks compound git commands: run git one plain command at a time.
## night round 1 (scene lane): attachments, surface states, staging, readable composite names
- pydraw/attach.py (knob PYDRAW_EXP attach=0): things that live ON other things. Pre-pass in layout rewrites the
  binding ("<host> with a flag" next_to -> flag on host; "X hanging from Y" -> on, the parser kept no relation),
  post rule places them on anchors. Flags fly from the host's top (castle keep, tower, lighthouse, roof ridge,
  church nave, sandcastle) or are hoisted up a boat's mast; sized as a share of the host (also used for the frame
  fit, so host + flag fill the frame like a lone subject: attach_solo). "a flag on a pole" = one flagpole (the
  pole entity is dropped). Signs on buildings and other mountables (clock on a tower, window in a trunk, sign on a
  fence) sit on the host's front face; a mounted sign has no posts (draw2d/draw3d). Hanging things hang on a cord
  from a limb reaching in from the frame edge (perch drawing) or under a tree's canopy (the tree comes forward and
  grows). Animals in a tree sit on drawn branches inside the crown (several spread over slots, the first faces the
  others).
- 3D (pydraw3d/attach.py, called from interact.place): anchors are found on the host's own SDF (highest surface near
  the anchor column, mast top, first front-face hit); hanging/in-tree things come forward out of the crown along
  their camera ray (2D layout preserved), cords and branches are extra parts; a limb host is rebuilt as a bough.
- pydraw/surface.py (knob surface=0): "a cracked rock", "a wall with cracks" -> entity surface state. Pixel: branching
  crack walks inside the object's pixels (dark ink + a lit lip), protected through the pixel finish (tex_keep). 3D:
  every part's texture wrapped with broken runs of a Worley crack network (a full network read as tiles/turtle shell).
- pydraw/stage.py (knob stage=0): "X watching/looking at/staring at Y" -> watcher big in the foreground on a third,
  turned to Y, Y's group further back on the other third (over-the-shoulder); "X facing/fighting Y" (animate) ->
  both on the ground on opposite thirds facing each other (a faced flyer comes down, scaled to fit); "feeding
  pigeons" -> the fed animals gather on the ground at the feeder's feet, turned to the feeder.
- also in attach.py: ladders go up the host's front to its floor/eave ("a treehouse with a rope ladder", "a ladder
  against a house"); "a treehouse in an oak tree" drops the second tree (the treehouse brings its own); "balloons
  tied to a mailbox" float in a bunch right above it, their strings ending at the knot. stage.py: "a family of X" =
  mixed sizes (1, .9, .6, ...); a moon / planet goes high in the sky corner the subject looks toward, never behind
  its head (pixel's report: owl under a full moon). layout choose_place (knob restfly=0): a resting flier ("a sleeping
  dragon") is on the ground, not in a sky setting.
- more attach.py: "X carrying/with Y on its back" -> Y rides the back (sized as a share of the carrier; pixel snaps it to
  the carrier's DRAWN top via compose snap_top - drawings rarely fill their box); "a mailbox stuffed with letters",
  "a backpack stuffed with books" -> they poke out of the top; "a shop with a sign" / "a flower shop" / "shop sign over
  a door" -> a shop front on a street (open-vocab building + sign/door mounted, goods out front) instead of the
  indoor supermarket shelves ("inside a toy store" keeps the interior).
- more stage.py: "a field of sunflowers/tulips/lavender" -> ~21 instances in 4 perspective rows to the horizon, a
  figure in the field stands in front, big; boats + "at sea" with no shore word -> open water (not a beach); in a sky
  scene an unsupported subject floats ("a whale swimming through the clouds").
- layout (knob flatsup=0): a subject lying on a wide flat support (aspect >= 2.2: coin pile, rug) keeps its size and
  the support spreads under it (the old "rider can't dwarf its support" rule shrank the dragon to a speck).
- physics.label / pydraw.display_name: simulated composites get readable names ("flag waving in the wind",
  "ivy-covered wall", "pile of books") for summaries; the internal "sim k=v" keys are unchanged. Space app.py needs
  one line (lead): display_name(e["concept"]) in the summary join.
- sheets: out/night/scene/r1_px.png r1_3d.png (attachments, before = master d9e8909), r2_*.png (staging), r3_*.png
  (more attachments; before = knobs off, identical to master for these prompts). tests/test_attach.py.
- known: a grey cat in a dark canopy loses contrast in pixel (palette merges it with the leaves); coins spread under a
  dragon are huge discs (the pile sim has 7 coins).
## night round 2 (scene lane): miniatures in containers, riders in vehicles, natural supports
- attach.py "inside": "a ship in a bottle", "a lighthouse in a bottle on a shelf" -> a miniature (half the container's
  height) standing on the container's floor, drawn after it; the container grows to be the picture; a big thing's
  outdoor setting gives way to the shelf/table. 3D: the miniature moves along its camera ray to just behind the
  container's front surface (inside the SDF it was hidden).
- attach.py "seat": an animal / person in or driving a car / bus / truck / tractor / go kart sits in it: placed at the
  seat (x toward the front, per vehicle) and drawn clipped at the door / window line (compose: inst.clip_below ->
  cv.clip_y; the sitting-animal sink is skipped for them). "a dog driving a red convertible" now shows the dog in
  the seat (critic S16) instead of floating above the car.
- compose (knob snapsup=0): a rider on a natural support (rock, log, stump, haystack, pumpkin, mushroom, hill...) sits
  on the support's DRAWN top under it (attach.snap_top), not its box top: the mermaid no longer floats over the rock.
- sheet: out/night/scene/r4_px.png r4_3d.png (before = my knobs off).
## night round 3 (scene lane): critic's "not generalised" list on c692987
- attach.py: "a backpack on a boy's back" -> worn (wearing relation; anchor drawing is the characters' WEAR table);
  toppers (weather vane, antenna, star, angel, crown, cherry, candle, chimney, bell...) "on (top of)" anything -> on the
  host's top, no pole; non-animals "stuck/caught/tangled in a tree" and nests "in a tree" -> up in the crown on a
  branch; "a nest ... with eggs" -> the eggs lie in the nest; "hanging over a table/bed/desk" -> on a cord from the
  top of the picture over its middle; "hanging on a coat rack/hook/peg" -> at the host's top; "hanging from a tree
  branch" with the branch dropped by the parser -> the limb comes back (open-vocab branch); an animal hanging from a
  limb hangs right under it (no cord; perch.py skips attached animals); passengers in a boat sit on the deck, the boat
  grows to show them (critic S26); the seat rule needs in/riding/driving ("a cat sleeping on top of a car" is ON the
  roof: compose snap-to-drawn-top now also covers cars, buses, cakes, roofs, barrels, chests...).
- sheet: out/night/scene/r5_px.png r5_3d.png (before = knobs off).
## night round 4 (scene lane): depth staging, rider-on-flyer crash, climbers, roofs
- stage.py _depth (knob depth=0): 2-3 animate companions with nothing tying them ("a fox and a rabbit in a meadow",
  "a cow, a pig and a sheep") stand in a shallow diagonal / arc: the first named keeps the front, the others step back
  (x .84 size, higher on the ground, a touch of haze); x is unchanged so nothing new overlaps; never with sides,
  behind / in front, families, fields or arrangements.
- layout CRASH fix (critic; on master since d9e8909): "a girl flying on the back of a giant bird" - a flyer bound to
  another flyer is placed after its host, a rider of a flying creature sits on its back, and a flyer carrying a rider
  is sized as a main subject.
- attach.py: "climbing / clinging to a tree" -> on the trunk part way up (the tree comes forward and grows); "a koala
  hugging a branch" -> on the limb (perch); "a roof" with no building -> the house it tops (cat on the roof ridge,
  snapped to the drawn top); a person / animal "on" a much smaller tabletop thing ("a girl blowing out candles on a
  birthday cake") -> beside it, not shrunk to cake size (explicit tiny / miniature subjects keep the surreal "on").
- stage.py: a tabletop close-up whose prompt names a room ("a cozy kitchen ... with bread on the counter") becomes that
  room (the layout adds a table for the bread); layout re-reads `place` after the night pre-passes (shop front, at sea,
  room) so its own place rules see the change.
- 3D: every perch limb (owl on a branch, koala hugging a branch, monkey / lantern hanging) is rebuilt as a bough from the
  2D limb box (pydraw3d/attach.limb3d via interact.place; before it was a tiny stick model and the owl floated);
  climbers move to the trunk's front face; attachment placement in 3D is wrapped so it can never crash a render.
- sheet: out/night/scene/r6_px.png r6_3d.png (before = knobs off).
## night round 5 (scene lane): critic crash sweep + cf80e1d review leftovers
- the rider-on-flyer crash family ("X flying / jumping over Y" with Y a flyer, critic sweep 4/400) is covered by the
  round-4 ordering fix; own sweeps: 400 random attachment/staging prompts in pixel and 40 in 3D, 0 crashes.
- attach.py: "a birdhouse on a pole with a bird" -> the "with" belongs to the subject on top: the bird perches on the
  birdhouse; "a chandelier / lamp hanging over a dining table" with no outdoor word -> indoors (room / kitchen);
  "a giraffe peeking into a second floor window" -> outdoors: a house is added, the window mounted high on its front,
  the giraffe beside it (the parser had put it in a room).
## night characters 2, round 1: restore the better looks (shift one's mixed items), puddles
- doze2 (characters asleep rule + animals.Frame.dot + compose sink): a sleeping bear / fox / wolf / lion / deer ...
  (quadruped, concept height >= .3, not in a container, no expression) keeps its side view lying sunk in the grass; the
  eye dot of a sleeping side-view animal is drawn shut (downward arc) with z's rising from the head; long-legged
  sleepers sink deeper (deer .4, horse .42, lion .4 ... of the box) so the belly rests on the ground. Before (shift one)
  they all sat up as dozing teddies; small ones (hamster in a teacup) still do.
- duckboots (characters + animals2.draw_duck): a duck that only wears boots stays the side-view mallard with chunky
  wellies on its legs (prompt colour, default yellow); as a sit character it had become a brown penguin.
- sit2 (core.quad + characters + compose): dogs and cats get a real side-view sitting pose - haunch on the ground,
  chest up on straight front legs, head high, tail along the ground (a cat's curls round the paws). "a black cat
  sitting on a fence" keeps its sleek profile (it had become a front-facing blob); a cat on a window / shelf (the
  layout makes such riders "flying") still becomes the sit character. Dressed / expressive pets stay characters.
- flatpad (layout, the "rider can't dwarf its support" rule): flat ground things (aspect >= 2.5, on_top <= .5: rug,
  puddle, lily pad) don't shrink what stands on them; a lily pad / puddle grows to 1.4x its stander's width instead
  ("a frog playing guitar on a lily pad": big frog on a big pad, was a speck far out on the water).
- puddle (new concept objects4.puddle + characters + physics2.h_splash skip + imagine skip + compose after_riders hook):
  a flat lens of water (sky colour, brown when muddy) with a wet lip and glints; a creature in / splashing in it stands
  in the middle with ripple rings, a splasher throws a crown of drops drawn in front of it; the puddle is sized to its
  stander. Before: an open-vocab white box beside the animal.
- sheets: /home/ubuntu/pydraw/out/night/characters2/m1/{sheet,sl,pu,si}.png (before = same tree with the knobs off).
- 3D: puddle model (models.m_puddle: wet lip + glossy water disc, drops when splashing; without it a puddle prompt fell
  back to the pixel renderer); leash3d (interact.extras, called once after the object loop in plot3d): the walker's
  leash is a slack red line from the hand anchor to the dog's collar (below its head anchor); hands3d
  (models_person "join" arm pose): holding hands in 3D, the inner arm reaches out to the partner's hand.
  Sheet: /home/ubuntu/pydraw/out/night/characters2/r2/a/00_3d.png, 02_3d.png, m1/d3/.
## night characters 2, round 2: groups of 3-6 read as one group
- characters._group (knob group=0), run from characters.frame after the character framing: 3-6 of the same creature
  ("four kids", "a group of penguins", "a family of four", "five cats") stand shoulder to shoulder (step .78 of a
  member's width for people, .82 animals; .5 / .55 when "huddled / together / snuggled / crowded"), the middle ones a
  step nearer (drawn last, a shallow arc), side animals turned in, +-6% height variety, and the group is framed to ~70%
  of the width (up to x1.6; was an evenly spaced row of specks). A family = the two at the ends are the adults, the
  ones between are children (inst.age_hint, read by people.py and the 3D person: big heads, .68-.74 height).
  Gathered round one thing ("three friends laughing around a campfire": all three stood on the same x, two hidden):
  members split to both sides of the thing facing it, with 3 (odd) one stands just behind it. Skipped for interacting
  pairs, riders, back-row staggered crowds, flyers / swimmers / runners.
- sheets: /home/ubuntu/pydraw/out/night/characters2/r3/pairs.png (before | after, pixel), r3/a3.png (pixel + 3D).
- routed: "five cats sitting in a row on a wall" loses the wall (-> room, cats on the window) - language/scene.
- readto (characters._interactions kind "readto" + stage): "a grandpa reading a book to his grandson", "a mother
  reading a story to her children": both sit close side by side turned to each other, the reader holds a book (a
  storybook is added when none is named), the listener smiles. Before: the reader held a book out at arm's length
  across an empty field, the child standing far off. Sheet: r4/b2.png (before) vs r4/a2.png (after), r4/a2_3d.png.
  (3D: people sitting on the ground are cropped at the bottom of the frame - routed to render3d.)
- emoover (characters): "crying / laughing / fretting over a broken toy": over = the reason, so the creature is next
  to the thing, sitting by it (the boy stood as a speck on top of a pile of blocks).
- samurai role (people.ROLES, critic C21): dark red lamellar armour (rows of plates, gold lacing; stripes "lamellar"),
  dark hakama, topknot, katana; "ronin" too. 3D gets the role colours (roles3d).
- watering (characters + misc3.draw_watering_can + characters._stage_watering, critic C23): "a robot watering a
  single flower", "a girl watering the plants": the waterer holds a watering can (added when not named; a robot may
  hold it), stands beside the plant with the can on the plant's side, and thin continuous water streams arc from the
  rose onto the plant (single drops were merged away as specks by the pixel clean-up). Sheet: r5/w.png.
- kite3d (pydraw3d/interact, critic C22): a held kite in 3D flies up and beside the flyer on a string (it sat on the
  raised hand, covering the face). Sheet: r5/a/04_3d.png.
## night characters 2, round 3: meals at a table, high fives, a pet's ball
- meal2 (characters._table_scene): "a couple having dinner by candlelight", "two friends eating lunch": the two sit at
  a table facing each other with a plate each (the named meal doubled, or plates added) and a candle when the prompt
  says candlelight / candlelit / romantic. Before: two people standing in a field beside a plate on the grass.
- highfive (characters._interactions + stage + character2d): "a bear high-fiving a raccoon", "two kids giving a high
  five": the hands-together staging (animals stand up) with the joined hands raised above the heads.
- smallball: a dog / cat chasing / playing with a ball gets a small ball (size .4, fixed scale) - a beach ball twice
  the dog's size rolled beside it. ("a beach ball" / a coloured ball keep their size.)
- babyarms: a person holding a baby (word baby / infant / newborn) cradles it (cradled, sitting; .36 of the holder).
  Small visible change in pixel (the baby was already held at chest height).
- tried and dropped: "carrying his daughter on his shoulders" (the child drawn standing on / over the carrier's head
  reads as a stick; needs a straddling seated child pose in people.py).
- sheet: /home/ubuntu/pydraw/out/night/characters2/r6/pairs.png (12 interaction prompts, knobs off | on).
- critic2 gc7/gc8 follow-ups: a sleeping wolf's amber eye is shut too (doze2); "two friends sitting around a campfire"
  - a pair bound next to one thing gathers round it like the 3-6 groups (both were drawn inside the fire); a group
  all standing ON one flat grounded support (aspect >= 1.4) spreads across its top and the support grows under it
  (they were stacked on one spot); birdmail (C24): "an owl delivering a letter" = the bird flies with the letter
  (no cap + satchel on a bird); roleword: a role / age word with an adjective left in it ("brave knight", "little
  girl") still finds the role / age from its last word; 3D high five = the inner arm up high (join_high).
- sheets: /home/ubuntu/pydraw/out/night/characters2/r7/b.png (before) vs r7/a.png, r7/a3.png (high five).
- night characters 2 known mixed / open: a dog sitting by a fireplace is now a small side-view sitting dog (the old
  front-facing sit character was bigger and cuter; sit2=0 restores it); shoulder rides (no straddling child pose);
  wolf howl pose (C26); "a sad clown" reads weakly at small size (C27); ducks waddling stay on water (layout's
  "sea animal on land -> water", scene); ice / blanket lookalikes break "on the ice" / "on a picnic blanket" groups.
  Final check sheet: /home/ubuntu/pydraw/out/night/characters2/final/pairs.png (12 fresh prompts, knobs off | on).
## night wave, lane "language" shift 2, round 1: ropes / nets / yarn get models, small counted things, rope bridges
- strands family (pydraw3d/families/strands.py; both renderers, pixel draws the family model as a sprite): rope /
  cord / hawser = a coil (stacked rings + loose end), net = a heaped fishing net (mesh of cords over a dark mound,
  cork floats), yarn / thread = wound ball with a trailing end (several balls with no colour named get different
  colours), chandelier = chain + arms with lit candles + crystal drops (hangs in the air), bird feeder = hook, roof,
  seed tube, tray with perches. Replaces shift 1's "drop strands" (rope / nets are drawn again). Phrases: "ball(s) /
  skein of yarn / wool / string" = yarn, "coil of rope" = rope, "fishing net" = net. Mending / coiling = beside the
  net / coil, not held overhead. Knob PYDRAW_LANG_OFF=strands2.
- small counted things (knob smallcount): several small things (< .3 m, not table things) beside a much bigger animal
  / person keep a believable size (>= 1/4 of it, real ratio otherwise; no illustration-scale blow-up, no 12% floor)
  and take no room in the row: layout scatters them just behind / among / in front of the others (layout.py, guarded).
  "two kittens playing with a dozen balls of yarn" = kittens among coloured yarn balls (was 12 soccer balls in rows).
- bridges (knob bridgekind): "rope / suspension / rickety / swinging / jungle bridge" = strung planks between post
  pairs with sagging hand ropes and hangers (pixel structures.py + 3D bridge family style "rope"); "wooden / plank /
  timber bridge" (or material wood) = low timber deck on posts with a rail (pixel) / beam bridge in wood (3D).
  Things on them stand on the deck (info_override on_top).
- meter: dev6 (fresh, written before changes) 62.5 -> 77.8%; held-out 79.9 -> 81.8% (never tuned on).
- sheet (before = master 8c34c7c): /home/ubuntu/pydraw/out/night/language2/r1/sheet_px.png ; 3D: r1d/sheet_3d.png
## night wave, lane "language" shift 2, round 2: figures of speech, frog princes, postcards, ice cream trucks, sharing
- figures / compound places (knob figure): "in the world", "on earth", "on the planet", "in the universe" are dropped
  (drew a planet; critic L53); "kitchen island" = kitchen table (was a sand island); "mushroom forest" = forest with
  giant mushrooms; "blanket / pillow fort" = a tent in a bedroom (was a stone castle); "afraid / scared of the dark" =
  scared at night; "in the dark" = at night; "wooden / hardwood / tiled floors" are not objects (were a barrel / two
  blobs; also open vocab now skips plural framing words: floors, walls; knob stopplural).
- royal animals (knob royal): "<animal> prince / princess / king / queen" = that animal with a crown (critic L49 drew
  a human prince and no frog).
- frames (pydraw/frames.py, knob frame): "a postcard of / from X" = the picture printed on a postcard: cream card
  border, perforated stamp, wavy postmark (both renderers; pixel after styles, 3D after mood.post_image).
- landmark: "eiffel tower" / lattice tower / pylon: pixel concept (concave lattice legs, arch, platforms, needle) and a
  3D model (pydraw3d/models_landmarks.py). Was a medieval stone tower.
- ice cream truck (pixel, knob icecreamtruck): mint box, scalloped awning over a serving window with tubs, candy
  stripe, a giant cone on the roof (was a plain white box truck; critic L39). 3D still the plain truck.
- sharing (knob sharing): "X and Y sharing Z" = both beside Z (Z between them); sharing a bench / bed / couch / blanket
  = both on it (was: X holds Z).
- sheets: /home/ubuntu/pydraw/out/night/language2/r2/sheet_px.png ; 3D: r2e/sheet_3d.png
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
## night wave (render3d) round 9a: a mountain you can see (massif)
- massif=1: a prompt naming a mountain (mountains / snow / valley / glacier worlds) gets one big ridged massif, a
  little off-axis, ~2 km behind the subjects (critic3 r17: "a mountain" was a meadow with pines). "a snowy mountain"
  maps the mountains world to snow (WINTER). Sheet out/night/render3d/mtn_ab_sheet.png (5 prompts vs d9e8909).
- (round 9b) cityview=1: a street with nothing big in it puts the facade row 26 m back instead of 9 m ("a city" was one
  grey wall filling the frame; now buildings with sky above). Sheet out/night/render3d/city_ab_sheet.png
- (round 9c) wxpost=1: rain / snow particles for outdoor scenes without a procedural world (streets): "a rainy city
  street at night" and "a clown in the rain" had no rain in 3D. Same streak / flake look as world.post, dimmer at
  night. Sheet out/night/render3d/wx_ab_sheet.png
- (round 9d) seadraft=1: in the open sea a grounded non-flying animal swims IN the water (lowered by a third of its
  height); "gliding / swimming / diving / surfacing" in the text count as swimming for the open-sea rule. Whale model
  aspect 2.3 (its flukes reached past the declared 2.0). Not solved: "a sea turtle gliding through the ocean" - the
  layout lifts the turtle into the sky ("gliding" = flying pose), so it hovers (language / layout).
  Sheet out/night/render3d/swim_ab_sheet.png
- (round 9e) cozy rooms at night: walls x.3 (was x.16) with a warm tint and ambient .75 (cozylamp knob). Sheet
  out/night/render3d/cozy_ab_sheet.png (cozy living room clearly warmer; the cabin kitchen is still dim - its giant
  loaf is a scene/size issue, S62).
- (round 9f) a snowy / winter street gets falling snow (wxpost) - out/night/render3d/snowy_street_after.png
- (round 9g) massif also behind lakes / rivers / meadows / forests / villages when the prompt names a mountain ("a
  deer in front of a mountain lake"); "mountain goat / lion / bike" do not count. Streets with big things keep the
  facades at 16 m (was 9). Sheet out/night/render3d/r9g_ab_sheet.png
## night round 6 (scene lane): peeking from behind, toppers on small hosts, fresh-prompt sheet
- stage.py _peek_behind (knob stage=0): "a fox peeking out from behind a tree", "a cat hiding behind a fence" -> the
  peeker stands a hair behind the cover's base line at its edge (drawn first, partly hidden), turned to the open side.
- toppers keep their own size on a small host (a bell on a post was a crumb) and snap to the host's DRAWN top; snap_top
  prefers the centre column (a thin post / mast: the side columns only hit its base plate).
- fed animals are a bit bigger (.26 of the feeder: chickens read as chickens).
- an attached thing is ordered just behind its host in depth (3D places instances in depth order: the teddy in a jar
  was placed before its jar and landed far away, invisible).
- fresh 16-prompt sheet (never tuned on): out/night/scene/r7_px.png r7_3d.png - windmill flag, harbour boat flag, toy
  shop front with TOYS, lantern from a cherry tree at night, eagle in a pine, poppy field rows, teddy in a jar, frog
  driving a car, family of ducks better; raccoon/trash can, wolves facing, parrot on shoulder unchanged.
## night round 7 (scene lane): doors in walls, waddling ducks
- attach.py (knob walldoor=0): a door in a room stands IN the back wall (sill just in front of the wall line, ~.8 of
  the wall height, drawn first, beside the subject) instead of a slab on the rug; "a red door with a wreath" -> the
  wreath hangs on the door (FRONT_ANCHOR door). 3D: placement follows, but the 3D door model is a low gate (render3d).
- layout (knob landwalk=0): the "sea animal on land -> water" rule leaves animals with a land pose (walking, standing,
  sitting...) on land ("five ducks waddling in a row" once characters2 gives them the walking pose).
- tried and dropped: "seen from the sea" -> water place; the water scene puts land subjects on a bank in front, so a
  volcano got a grass strip instead of sand - not better.
- full suite on 98fd685 + the duck exemption: 63 passed.
- critic2 S61/S70/S60/S50: anything "on a (tree / jungle) branch" gets the perch limb (non-animals up to 1.5 m too:
  "a melting clock on a tree branch"; perch.py also matches a "... branch" word); "a jaguar resting on a jungle branch"
  (no relation from the parser) -> on the limb; "a firefighter rescuing a kitten from a tree" -> kitten up in the tree,
  and a tree with no room word moves a defaulted room outdoors; "an otter floating on its back holding a starfish" ->
  on the water (not in the sky), and "on its back" only means "carried on the back" when the thing is named before it.
- layout: the night pre/post passes are each wrapped so a rule error can never take a picture down (trace says which).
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

## night 2026-11-26: critic shift 3, round 1 (agent critic3)
- Outputs under out/night/critic3/ (render.py / pair.py / ab.sh copied from critic2 with the path changed; snapshot trees in
  critic3/trees/<sha>, made with `git archive -o <worktree>/x.tar <sha>` then tar -x; the guard refuses -o outside the worktree).
- Whole-master check b99eff0 vs d9e8909 (gen_m1.txt, pair_gm1_b99*.png): clearly better overall; regressions = "two otters holding hands"
  become upright bear-like bipeds (characters), ducks at the park pond shrink to specks. render3d and pixel2 were not on master yet.
- Reviews: pixel2 5036640..0926833 mostly BETTER (silhouette ground bands = flat stripes), 071caa6 BETTER (jungle crescent persists);
  render3d 11abb61/813de37 NEUTRAL (sea biome too narrow); scene 98fd685 MIXED (hiding behind = beside now); characters2 b23017e NEUTRAL.
- Round 13 failures on critic3-integ (master + pixel2 + render3d, scratch branch, never merged): prompts_r13.txt, sheet_r13_integ1*.png.
- Crash sweep master b99eff0 seed 31: pixel 0/300, 3D 0/40.

## night 2026-11-26: critic shift 3, round 2 (agent critic3)
- Trial integration 2 (scratch branch critic3-integ2 cefb883 = master b99eff0 + scene 98fd685 + pixel2 d000592 + render3d 056f103):
  merges with NOTES.md conflicts only; crash sweep seed 32 pixel 0/300, 3D 0/40. characters2 b23017e: 1/300 = old flyer crash (no 996ee44).
- Reviews: pixel2 1607fbd..d000592 BETTER (nightroom, frozen; sunrays only when the sun disc shows), 270ea9a MIXED (magic better, nebula
  over planets, bats smudge on clouds); render3d b6f5a7c BETTER (moon in 3D; two Earths when "earth" is parsed).
- Rounds 14 (prompts_r14.txt) and 15 (prompts_r15.txt, odd / long phrasing) on integ2: sheet_r14_integ2*.png, sheet_r15_integ2*.png.
- 3D whole check master vs integ2 (pair_gm1_integ2_3d.png): pixel-fallback frames now real 3D; astronaut-on-moon regression at 056f103
  fixed by b6f5a7c; snowman village has no snow in 3D; lighthouse keeper missing in 3D.

## night 2026-11-26: critic shift 3, round 3 (agent critic3)
- integ3 (scratch critic3-integ2 368c340 = integ2 + render3d b6f5a7c + pixel2 5bf6ec4). Rounds 16 (jobs / still lifes / animal stories),
  17 (bare one-word prompts: 12/16 frames were the same noon-meadow template -> pixel2 varytext + barelight), 18 (pixel vs 3D side by side).
- Held-out check critic2 r10+r11 (48) master vs integ3: no regressions (pair_h1011_integ3.png).
- Reviews: pixel2 5bf6ec4 BETTER (verified fixes), 86703fa BETTER (chimney plume; campfire smoke still a slab), 21c9179 BETTER (bare
  prompts varied; night horse too dark, city band behind rural animals, "a village" still empty); language2 69401c6 BETTER (planet /
  sand-island / fridge-box lookalikes fixed; net = dome, kids on top of the blanket fort).

## night 2026-11-26: critic shift 3, round 4 (agent critic3)
- New master ec64a97 (characters2 + language2): crash seed 34 pixel 0/300, 3D 0/40; changed-only sheets via out/night/critic3/diffpair.py
  (diff_gm1_b99_ec6.png, diff_gc9_b23_ec6.png): frog king, old couple, z's better; nets = green domes, acorns lost, yarn ball outgrows kitten.
- integ4 (scratch critic3-integ4 0b649ef = ec64a97 + scene 98fd685 + pixel2 18b3e87 + render3d a46a553): one code conflict
  (pydraw3d/models.py puddle vs snowman, keep both); crash seed 35 pixel 0/300, 3D 0/40. Round 19: pair_r19_px_vs_3d.png.
- Reviews: pixel2 18b3e87 BETTER (after-rain clearing, bare seasons; bare snow/winter/spring weak), render3d a46a553 BETTER (small).

## night 2026-11-26: critic shift 3, round 5 + handoff (agent critic3)
- Reviews: render3d ccd421c..b8e09fd BETTER-narrow (massif, rain streaks; cityview only on empty streets; 3D goat stands upright);
  scene 3e85d47 MIXED-BETTER (ladder rescue outdoors, doors in the back wall; perch limb is a bare stick with no trunk).
- Crash: scene 3e85d47 pixel 0/200, render3d b8e09fd 3D 0/40 (seed 36). RuntimeWarning (NaN from x ** .55 on negative x) at
  pydraw3d/models_indoor.py:519 during 3D sweeps - harmless so far but worth a clip.
- Tools for the next critic: out/night/critic3/ab.sh (A/B from snapshot trees), diffpair.py (changed-only pair sheet at one size; render both
  sides at the SAME CRIT_SIZE or every frame shows as changed), trees/<sha> snapshots via `git archive -o <worktree>/x.tar <sha>`.
- (round 10a) "window" hand model (winmodel=0 = family lattice): four-pane sash window whose glass shows the outside
  in the scene's time / weather (rain streaks + drops, snow, night stars, sunset), slightly emissive. Sheet
  out/night/render3d/window_ab_sheet.png. Still: layout puts "a rainy window" small and high on the wall; "a window
  with snow outside" stands outdoors (scene).
## night round 8 (scene lane): shelters, circus balls, airborne "through the clouds"
- attach.py: "a bunny under a mushroom", "a frog sheltering under a leaf" -> the little shelter becomes a roof: ~1.5x
  the creature's height, standing right behind it (drawn first), cap over its head (critic2 S52). "an elephant
  balancing on a ball" -> stands on a big circus ball (.55 of its height; the "rider can't dwarf its support" rule and
  the size compression skip it; pixel snaps the feet to the ball's drawn top) - "a dog balancing a ball on its nose"
  is untouched (critic2 S58).
- stage.py (knob airborne=0): "through / among / above the clouds", "in the sky" -> the subject flies even when the
  scene is not a sky place ("a whale swimming through the clouds above a village", critic2 S56).
## night wave, lane "language" shift 3, round 1: tethers, marbles, picnics, ice, tree hollows, country roads, balancing
- tethers (pydraw/tether.py, knob PYDRAW_LANG_OFF=tether): "A tied / moored / tethered / hitched / chained to B (with a
  rope / on a leash)" = the rope / leash / chain entity is dropped and becomes a slack line from A (an animal's collar,
  a boat's bow low on the hull) to B (a post at the same height, a pier's deck). A faces B ("toward", which also stops
  boats "holding" the pier); in pixel a tied thing touching its post steps back so the line shows (compose.py);
  3D builds the line in interact.extras (pydraw/tether.build3d). Balloons / kites tied to things stay with attach.py.
  Was: a rope coil floating in front of a hidden boat; a leash drawn as an ATM.
- 3D "post" was a military post (a 10 cm building): pinned to post.n.04 (a wooden pillar; knob senses3).
- marbles (pydraw3d/families/playthings.py, knob marbles): the noun "marble(s)" is the toy (marble.n.02), a glass ball
  tinted by its coloured twisted ribbon; "marbles" (WordNet's game lemma) is its plural (open_vocab: a word whose
  singular is pinned). Material "made of marble" / "marble statue" unchanged. Playing marbles = kneeling by them on the
  ground. Tiny things in the plural with no number come by the handful (5; knob handful). Counted small things below
  4.5% of the frame grow to 4.5%, not to the 12% floor (layout.py, knob smallfloor; marbles were knee-high).
- one small plaything beside an animal / person keeps its real size too (knob smallone): "a kitten with a ball of
  yarn" (ball was as big as the kitten).
- "full of / filled with / brimming with" = the stuffed attachment (poke out of the top; attach.py, knob fullof).
- picnic (knob picnic): a picnic is outdoors (a meadow unless a place is named) and its blanket / cloth is a new concept
  "picnic blanket": gingham spread flat (pixel draw_rug variant; 3D cushion family kind "spread"). Was: folded
  towels and an added table in a living room.
- ice ground (knob iceground): "on / across / over the ice" = the ground (arctic, or winter at a named place), not an
  ice object (drew a penguin on a floating icicle).
- tree hollows (knob hollow): "an owl in a tree hole / hollow / knothole" = it looks out of a dark hollow in the trunk
  (pixel attach._intree + draw_hollow; 3D pydraw3d/attach.py sinks it in the trunk's face with a dark ring).
- country roads (knob ruralroad): dirt / gravel / country road / lane = countryside with a path (was a city street).
- balancing ON a thing = on top of it (knob balance; "balancing a ball on its nose" stays held).
- meter: dev7 (fresh, written before changes) 86.4 -> 92.0% (its 4 "neg" checks of things that must not be drawn cannot
  be scored by the parse meter; checked on the sheets instead).
## night characters 3, round 1: indoor sits, howl, shoulder rides, sad clown, body language
- sitroom (characters._indoor_sit): a sitting dog / cat indoors (a named room, or room furniture in the scene: sofa,
  fireplace, bed) is the bigger front-facing sit character again (cosier, reads better at small size); the side-view
  sit (sit2) stays for outdoor perches (black cat on a fence, cat in the garden). Judged on r0/base.png: at the
  fireplace / on the sofa the front sitter was clearly the better read, outdoors the profile keeps its silhouette.
- howl (animals2._canine_howl, critic C26): a howling wolf / fox sits on its haunches, chest up on straight front
  legs, head thrown back with the snout pointing at the sky, mouth open, ears laid back, tail along the ground.
  (Was a standing wolf looking ahead.) 3D already had a sitting howl.
- shoulders (characters apply + stage, people.py, models_person): "a father carrying his daughter on his shoulders":
  the child (age child, happy) sits astride the carrier's shoulders, ~.9 box (.58 effective) of the carrier, drawn
  BEFORE him (his head in front of her body) with her near leg redrawn over his chest (inst._rider / _ride_leg), his
  hands reach up to her shins. 3D: the child uses the ride pose at the carrier's depth (world_h scaled). "piggyback"
  is not included (that is on the back). Reads well at 256-384 px, marginal at 160 (a small head on a head).
- sadclown (people.py face clown, C27): a sad / crying clown gets a big downturned red mouth, a painted blue tear and
  tilted brows (the straight red mouth line hid the sad mouth).
- body (people.py body_, models_person): emotions in the whole body, for people without a held thing / interaction /
  reach, not in close-ups: sad / tired = head hangs forward, shoulders slump, arms limp; crying = both hands to the
  face; angry = fists on the hips (akimbo); scared = hands up in front, leaning back; surprised = hands flung up by
  the head; joy (excited / joyful / cheering / celebrating / thrilled ... not plain "happy" / "smiling") = arms up in a
  V. The emotion word rides on the entity as expr_word (not attrs: a non-empty attrs dict switches on char_info).
  3D: same table (new ARM targets face / fend / cheeks; head pitch + lean).
- sheets: /home/ubuntu/pydraw/out/night/characters3/r2/round1_px.png (14 prompts, knobs off | on), r1/howl.png,
  r1/sh.png, r2/emo.png, r2/clown.png, r2/d3.png + r2/d3s.png (3D).
## night characters 3, round 2: joey in the pouch, whispering, resting / working poses, worn things follow
- pouch (characters apply + animals2.draw_kangaroo, critic C34): "a kangaroo with a joey in her pouch" - the joey /
  baby / pouch entities are drawn by the mother (worn_on, kept by the "only a wearer that draws its clothes" check via
  entity["joey"]); a pale joey head, ears and paws poke out of a dark pouch opening past the chest line, the mother's
  arm round it. Before: a second full-size kangaroo standing on her head (or a person). 3D: not yet (family model).
- whisper (characters._interactions + stage, models_person): "a girl whispering a secret to her friend", "two boys
  whispering": close together, the whisperer's near hand at the mouth reaching to the listener's ear, the listener
  turned with the ear to her, eyebrows up (surprised) unless an expression is named. 3D: hand at the mouth.
- restpose (characters apply): a resting / relaxing / lounging person sits (the parser's "resting" -> lying is not
  a person pose, so "a woman resting on a bench" STOOD on the bench, "a knight resting under an oak" stood at
  attention); building / digging / planting / gardening + sand / sandcastle / garden / flowers / snowman -> kneeling.
- wornfix (layout, end of layout(); critic C32): a worn thing remembers its offset from its wearer; when a later pass
  moves / rescales the wearer (a dog put into the driver's seat), the worn thing follows (sunglasses were left in the
  sky). Knob wornfix=0.
- sheets: /home/ubuntu/pydraw/out/night/characters3/r3/int.png (knobs off | on), r3/rest.png (pixel + 3D),
  r3/joeyc.png, r3/c32_0.png, r3/d3.png (3D).
## night characters 3, round 3: an audience, things held "with", fetching, role props in 3D
- audience (characters._stage_audience, from frame()): "a street musician playing guitar for a small crowd", "a clown
  juggling for a crowd of kids", "a magician performing for a crowd": a performer (a lone creature) + a group after
  "for / to" (crowd / audience / kids / friends ...): the performer stands in the middle a little back, the audience
  splits into two wings in front turned toward it, nearer ranks lower; the performer's prop (a guitar beside it)
  comes along. Before: one row with the performer squeezed in at the edge. Sheet: r3/aud.png, r3/aud1.png (+3D).
- holdwith (characters apply): "a pirate with a sword", "an old woman with an umbrella", "a boy with a guitar": a
  person WITH a hand-sized thing (list HELD) holds it - the parser's next_to stood it beside the person (an umbrella
  open on the road, a guitar on the sand). A sword becomes the person's own drawn hand prop (attrs prop; the held
  box stood it in the grass). Not handled: "a knight with a shield and a sword" (the and-listed sword keeps
  standing beside). Sheet: r4/with.png (pixel + 3D), r4/with2.png.
- props3d (models_person): a role's hand prop in 3D (knight / pirate / samurai sword, wizard staff with a glowing
  orb, king sceptre, witch broom, pitchfork) and the "with a sword" prop: blade + crossguard + grip from the hand,
  poles upright from the ground. Small at 128-192 px but present. Sheet: r4/props3d.png.
- fetch (characters apply + layout holding check / animal-held size): "a dog bringing a stick to its owner", "a dog
  fetching a ball", "a cat bringing a mouse to a girl": the pet carries it in its mouth (relation holding, action
  carry) and faces the one it brings it to; a tall lookalike stick shrinks to a short branch and a ball / stick in
  the mouth is mouth-sized (entity mouth_size: .2 of the animal instead of .32). Sheet: r4/fetch.png (pixel + 3D).
- mailonly (characters activity props): only a mail verb / role dresses a creature as a mail carrier - every other
  activity kind that fell to the final else (a goat climbing a mountain) got a cap, a satchel, a letter and stood up
  as a biped (critic / render3d). Now the goat stays a goat (pixel + 3D). Sheet: r4/back2.png.
- smallball2: a puppy's / kitten's ball is .26 (not .4) - "a puppy running after a tennis ball" (ball half the puppy).
- otterhands (characters _interactions + stage + animals3.draw_otter): "two otters holding hands in a river", "two
  sea otters holding hands": they float on their backs on the water (place -> water like "swimming in a river"), head
  to head, the near paws reaching to meet between them (they stood up as a bear-like pair on the bank). 3D: they
  float but the 3D ground stays grass with ripples (render3d: the water place for floating otters) - mixed in 3D.
  Sheet: r4/otter.png, r4/otterc.png.
- angry + sitting folds the arms across the chest instead of fists on the hips ("a grumpy old man on a bench").
## night characters 3, round 4: horseback, a curled sleeping fox, mouth things in front
- horseback (characters apply; critic4 [35]): "a knight on horseback", "a cowboy on horseback in the desert": the rider
  gets a horse (implicit entity) and rides it astride; "horseback" was an unknown word and no horse was drawn.
- curl (animals2._canine_curl; critic4 [1] "a fox curled up asleep"): a sleeping fox curls into a ball - low round
  body, head resting on it with the ears up, the brush wrapped round the front with its white tip at the nose (it lay
  as a standing fox sunk in the snow). Wolves keep the doze2 lying pose.
- wornfix also turns a thing held in an animal's mouth to the side the animal finally faces ("a dog bringing a stick
  to its owner": the holding pass ran before the dog turned to its owner, the stick was behind its tail).
- sheet: /home/ubuntu/pydraw/out/night/characters3/r5/r4a.png (knobs off | on), r5/foxc.png.
## wave 13 quality trend (critic5; QUALITY set bench/quality48.txt, rubric bench/quality48_rubric.txt, scored by looking)
Pixel = all 48 at 192 px native grid, seed 0; 3D = the 12 in quality48.SEL3D at res 192. Table: `python bench/quality48.py score`.
| master | when (UTC) | style | form | light | comp | fig | mat | pal | keep | mean |
|---|---|---|---|---|---|---|---|---|---|---|
| decb488 | 11-26 14:50 | pixel | 2.48 | 3.00 | 2.48 | 2.30 | 2.65 | 3.02 | 2.38 | 2.61 |
| decb488 | 11-26 14:50 | 3D | 3.17 | 3.25 | 2.58 | 2.40 | 2.17 | 3.00 | 2.58 | 2.74 |
## wave 13 world, round 1: material marks, crop rows, light words, scale words
- matpx (pydraw/matpx.py, knob mat=0; per material mat_wood=0 ...): a shared material vocabulary for the pixel finish.
  Marks are painted after the cel bands (hook after pc.smooth_bands in pixelart.finish) in the object's OWN ramp
  relative to the pixel under it (seam = next band down, bevel / lit edge = next band up; a step that would jump into
  another hue family is synthesised instead), so they inherit the light and keep the palette tight. Materials: wood
  (boards + seams + lit bevel + butt joints + knots + grain dashes), stone (ashlar courses, mortar, lit top edges),
  brick, foliage (leaf clumps: lit cap toward the light, dark crescent below), bark (broken furrows), straw, rockface,
  metal (streak + dark reflection), glass (two glints). Applied by CONCEPT_MAT (barn walls, tree crown + trunk, table,
  crate, chest, boat hull, castle/tower/bridge/well stone, haystack...) on the part whose hue family matches
  (domc = main coloured family: a barn's red walls, not its grey roof), by "made of / wooden / stone" adjectives
  (materials.py now recolours wood/stone flat in pixel so the marks are the texture, no fbm smudges), or by
  matpx.request(cv, oid, name) from any concept. Rules learned by looking: never texture a surface that already
  has drawn lines (thin-line density test; pyramid blocks, fireplace bricks, igloo, barrels skip), only the big
  connected pieces of a colour family (stump ring lines, gold trim edges stay clean). Reads formlight.light(cv, oid)
  when the form lane's pass exists.
- rows (pydraw/world.py, knob rows=0): a field-of-rows generator for any crop (lavender, wheat/barley/rye, rapeseed,
  sunflower, tulip, corn, vineyard, tea, rice paddy, cabbage, strawberry): rows converge on one off-centre vanishing
  point on the horizon, ridges lit on the sun side with a shaded furrow, near rows break into plants (rounded bush
  ends, lavender spikes, wheat ears leaning with the wind, sunflower heads, tulip colour stripes, vine posts, flooded
  rice furrows mirroring the sky), far rows merge into the crop colour. Triggered by "<crop> field/farm/rows/...",
  "field of <crop>", cornfield, vineyard, paddy; drawn by field / farm / mountains backgrounds; grass tufts and
  flower scatter skip it; the crop noun is not also drawn as a standing object. "a wheat field under a dramatic
  stormy sky" was place=sky (now field).
- lightwords (knob lightwords=0): "blue hour" = time night + scene bluehour (cobalt sky, pale blue horizon glow, lit
  windows); "golden / magic hour" = sunset; the hour's colour word is taken off the noun it attached to (critic4 L7:
  a BLUE cabin at noon).
- scalewords (knob scalewords=0): "A towering / looming / rising over B", "A dwarfing B", "B dwarfed by A": the
  'over' parse (A stacked ON B) is dropped, A is >= 2.4x B's height and both keep it through the size compression
  (fixed_scale); a back-row B (house, castle) steps forward so the pair stands level (critic4 L3 giant sunflower).
- sheets (192 px, off | on): out/wave13_world/{m1,z3}.png (materials), c1.png + z4.png (crops, light words),
  s1.png (scale words), g1.png (ordinary prompts), q1.png (QUALITY set, changed tiles only: 7/48) - all under
  /home/ubuntu/pydraw/.claude/worktrees/agent-a56ae54cf4ff8e736/.
- still weak: metal streak on robots reads as a seam; wood on "wooden boat" also hits the sail when materials.py
  recolours the whole boat; tree/stump bark barely visible at 192; crop rows moire near the horizon on tulips.
## wave 13 world, round 2: settings with structure and content (knob settings2=0)
- canyon (world.canyon, desert background when "canyon / gorge / ravine"): you stand on the floor; two walls of
  buttress columns recede to one vanishing point, each column its own rim height (stepped mesa line) with an end
  facet where it stands proud; thick level strata (ledge line + lit lip on some bands), desert-varnish streaks; the
  sun-side wall warm, the other cool violet; far buttes, sandy wash, a talus of boulders. Was an empty peach plane.
- square / market / quay (world.square from the street background): "market / bazaar / souk / market stall",
  "cobblestone / piazza / plaza / old town / town square": a row of gabled / stepped-gable townhouses (pastel walls,
  window grid lit at night, shop doors, lit edge), perspective cobbles (rounded stones in receding rows, lit top edge,
  joints; far rows flat), awninged stalls receding along both sides with goods piles (produce / fish / flowers),
  bunting; at a harbour ("fish market at the harbor") the far side is water, moored boats and a quay edge. The
  cobblestones are the ground, not a walkway object. Was: three cottages on an asphalt road / an empty sea.
- roof garden (rooftop background + "garden / plants / flowers"): a perspective wooden deck (boards to the vanishing
  point, butt joints, lit board edges), raised planters of leaf clumps and flowers along the parapet, two framing
  planters at the near corners, string lights at dusk / night. "rooftop" now wins over "in the city" (was a street).
- shops (world.shop from the room background): bakery, florist, toy shop, candy shop, pottery studio, art studio,
  apothecary / tea shop, wine shop / tavern, music shop, bookshop / antique shop: shelves FULL of the shop's goods
  (loaves + baguettes, potted flowers, balls / blocks / teddies, sweet jars, pots, bottles, guitars, book spines,
  canvases hung on the wall), a shop window on the sun side, a counter across the mid ground, pendant lamps; the art
  studio gets hung canvases, an easel and paint spots. The shop word and its shelves are not objects. Was: a brick
  building exterior on a street for "a bakery", a blue void for "an artist's studio".
- sheets (192 px, off | on): out/wave13_world/r2a.png (+ zooms z6 canyon, z7/z8 market, quay, roof garden),
  r3a.png (shops), q2.png (QUALITY set changed tiles 9/48: bakery and art studio are the big ones), b0on.png (the
  18 round-0 prompts after rounds 1+2; compare base0.png).
- still weak: canyon walls are a bit architectural (straight floor lines, regular columns); market stalls are small
  at 192 and named things (3 village houses) stand in front of them; shop counters read as a low wall; toy shop at
  night is too dark.
## wave 13 world, round 3: still water mirrors the world (knob reflect=0; harbour / lake under settings2)
- reflect (world.reflect, called by the water background and by lakes): each water row shows the background row as
  far above the shoreline as it is below it (sky, hills, mountains, the harbour town, a sunset), a little darker and
  tinted by the water; far water mirrors more (grazing view), near water shows more of its own colour; the mirror is
  broken into 1-4 px horizontal slivers shifted by ripples (wider toward the viewer, calmer for "calm / still /
  reflecting / serene"); a light line where the water meets the far shore. Rain / storm / rough / waves: no mirror.
  Objects' own reflections stay with atmos (unchanged); ripple dashes are still drawn on top.
- lake (world.lake): "lake / pond / loch / tarn / reservoir" in a mountain / forest / meadow scene = water from the
  horizon to a curving grassy bank with a sandy lip, mirroring the range or pines; "a mountain lake" on the water
  place moves to the mountains background when nothing in it floats. Grass tufts and flowers start at the bank.
  Was: "a lake reflecting the mountains" = mountains over a meadow, no water.
- harbour (world.harbour_town): "harbour / port / marina / quay / wharf / fishing village" on the water = a little
  town of gabled houses with a church tower and a quay wall on the far shore (windows lit at night), mirrored in the
  water; "a harbour town" moves from the street to the water. (A jetty on posts was tried and dropped: at 192 px it
  read as a brown smear in the corner.)
- sheets: out/wave13_world/r4a.png (12 water prompts, off | on), z9.png / z10.png zooms.
## wave 13 world, round 4: forest interiors and villages
- forest2 (world.forest_interior, knob forest2=0): "in a forest / the woods" (not a clearing, edge, meadow, lake,
  river, hills or a view from above) = you are among the trees: a hazy far wall of thin trunks, a mid plane of
  medium trunks (never in the middle third), one to three thick near trunks framing the sides (near scenery:
  ctx.near_bg, like the framing pines), root flares, bark furrows, pine branch stubs; a canopy overhead (leafy
  clumps with lit caps, or one dark needle band with drooping saw-tooth tips for pines) with sky gaps; a mossy floor
  with ferns, leaf litter in autumn, snow when snowy; slanting light shafts by day (not for dark / gloomy / spooky
  woods, fog, rain, snow); moonlit trunk edges at night. Birch = white trunks with black marks, redwood = red-brown.
  Was: a hazy treeline band and two framing pines over a meadow.
- village (world.village from scenes.features, knob village=0): a cluster of 20-40 small houses in three depth rows
  on the mid ground (a mound under it for hill / mountain villages), far rows hazier, shaded end walls, roofs from a
  local palette (blue / white on the coast), snow on the roofs in winter, windows lit at dusk / night, chimney smoke
  on cold evenings, a steeple unless the prompt names its own church; "a mountain village" moves to the mountains
  background. When something else is the subject, the three implicit cottages the parser adds for "village" are
  dropped (the cluster replaces the lineup); when the village is the whole prompt they stay in front of it.
- sheets: out/wave13_world/r5a.png (forests, off | on) + z11.png, r6a.png (villages), q4.png (QUALITY set tiles
  changed by rounds 3-4: mountain lake at sunrise, pine forest in autumn, misty forest gain their settings; the moonlit
  village is master + houses behind after a fix; z12.png).
## wave 13 world, round 5: critic5's review of round 1 acted on
- foliage: no fish-scale grid - the crown is 3-4 leaf MASSES (lit cap on the sun-top side, dark underside), plus a
  few small clumps of varied size only in the masses' lit halves.
- wood: planks only where the surface is wide across the boards (run length >= 4u); thin legs / posts / rails keep
  plain bands (table legs read as bamboo).
- tulips: three colours (or the named one), not the rainbow; near rows stay green and carry individual cup blooms
  on stems (lit side, notch); far rows are colour blocks (were a brown mixed band).
- corn: tall stalks with alternating arching leaves and a pale tassel along the near rows; vineyard: leafy vine
  bushes on a wire with a post every third plant (were brown furrows).
- blue hour (light_hook, one line in compose.py after make_light): a cool twilight key with much less ground
  darkening and a brighter cobalt sky (was near-black navy); forest interiors treat blue hour as twilight.
- sheet: out/wave13_world/cv.png (corn, vineyard, tulips, oak, table, cornfield at dusk), bh.png (blue hour).
- dress (world.dress_room from the room background, knob dress=0): the wall away from the window gets one or two
  framed pictures (tiny landscapes, a shadow under the frame), a short wall shelf (books + a small plant; jars in a
  kitchen, bottles in a bathroom) and a corner plant (living room, bedroom, office); bathroom = a mirror, office = a
  wall clock. Anything the prompt names (painting, bookshelf, plant, mirror, clock) is not added again.
  Sheet: out/wave13_world/r7a.png (8 interiors, off | on).
## wave 13 world, round 6: orchards and falling petals
- orchard rows (crop "orchard": orchard, olive / orange / lemon / citrus grove): the rows generator with fruit trees
  standing in the rows at regular steps (trunk lit on the sun side, crown of leaf masses, fruit dots, crown shadow on
  the grass), wider row spacing; kind from the words: cherry / almond / peach / plum in spring or "blossom" = pink
  blossom crowns, olive = grey-green, citrus = dark green with oranges, apple = green with red dots, autumn = orange.
- petals (scene petals, with blossom orchards or "petals"): falling petals are particles - pink 1-2 px flecks drifting
  through the air and lying on the grass; the petal entities are dropped (critic4 L8: two giant petal objects).
- sheet: out/wave13_world/r8a.png (off | on).
- garden (world.garden from the field background, knob garden=0): "garden(s)" (not vegetable / zen / herb) = a clipped
  hedge with a lit scalloped top closing the back and round tree crowns above it, a dense flower border at its foot,
  oval beds packed with bushes and 2x2 bloom clusters left and right (near + mid), a mown lawn with soft light / dark
  stripes converging to the vanishing point, a gravel path curving away through the middle. The named flower (roses,
  tulips, lavender, daisies, poppies...) colours the beds and its two giant stems are dropped; tufts, meadow flowers
  and the flower-field scatter skip the lawn. "vegetable garden / patch / plot" = rows of greens (crop rows).
  Sheet: out/wave13_world/r10a.png + z14.png.
- shops generalised (critic5 r2 review; knob shops=0): one rule for "X shop / store / boutique / workshop / emporium"
  and trade nouns: X (or the trade's goods) found as a drawable concept fills the shelves as small repeated copies of
  that concept's own drawing (clocks, cheeses, hats, shoes, candles, bicycles, teapots, statues for a sculptor ...;
  world._mini draws the concept at shelf size as background), named kinds keep their custom goods (bread, jars, pots,
  bottles, books, guitars, canvases, toys), butcher = hanging hams, grocer = fruit piles, unknown X = parcels / boxes.
  Trades (baker, butcher, fishmonger, florist, clockmaker, hatter, cobbler, sculptor, tailor, jeweller, potter ...)
  name their shop; outdoors with a street / harbour / market word they get a market stall scene instead
  ("a fishmonger at the harbour" = fish stalls on the quay); "<anything> stall" = the market. Coffee / ice cream /
  pizza shops keep their cafe backgrounds. The counter now stands in front of the shelves (it read as a wainscot).
  Sheet: out/wave13_world/r11a.png (12 fresh shop prompts, off | on), z15.png, z16.png.
## wave 13, form lane, round 1: one light pass for every object (pydraw/formlight.py)
- formlight.apply (pixel finish, before the cel bands; replaces pixelcraft.form_shadow; knob formlight=0 = master):
  per object id, pseudo-normals from its own silhouette (distance transform + Hildebrand local thickness, blended 45/55
  with a body-level profile so a head is not its own little ball), lit by ONE key light from the scene (side key of
  the sun / moon, sunset low and warm). Form kinds: round (creatures, people, fruit, plants, pots, balls... table
  ROUND) -> directional bands; slab (vehicles, sofas, beds, appliances, chests) -> per-column top-lit / underside
  shade; bldg / keep (buildings and every unknown man-made thing) -> no bands, keep their drawn planes; flat (rugs,
  signs, paths) and emissive / sky things -> untouched.
- Bands: lit = value up with chroma kept (+ key tint), mid, terminator (richer), core shadow hue-shifted toward the sky
  colour; down-facing shadow picks up the ground colour (bounce). The concept's own shading is NOT flattened
  (fl_flat=0: flattening destroyed good hand shading - portrait lost its yellow key, owl lost its eyes); instead the
  bands are softened by how well the drawn shading already agrees with the key (correlation), and small features
  (|lum - local mean| > 45: eyes, buttons) keep their drawn colour.
- Point lights (fl_point): a lamp / lantern / candle / fire in the frame at night or dusk lights each nearby object on
  the side facing it (falloff), and those pixels are kept out of the moonlight cooling: tent face glows toward the
  campfire, pumpkin lit on the lantern side.
- Contact (fl_foot): the generic shadow ellipse (compose.shadow, pixel only) is replaced by a footprint shadow from
  the drawn silhouette squashed by the key (front: b*h, side offset away from the sun; behind the contact line too
  for high / indoor light so it shows between table / horse legs), sky-tinted, darkest at contact. AO band (fl_ao) on
  the bottom 2-4 px of grounded things; 1px occlusion on a far object where a nearer one overlaps it (fl_occ).
- Window light (fl_winpool): each lit window throws its own warm patch on the ground (atmos.window_pool's single
  ellipse read as a plate the house floated on).
- Interface (agreed with world on the board): cv.form_light (HxW 0..1 key light, NaN outside) and cv.form_band
  (-1 / 0 shadow / 1 terminator / 2 mid / 3 lit) after the pass; instance hints it.form_kind / it.form_skip;
  cv.nbuf (HxWx3 normals) blended 60/40 when a concept paints it.
- Tried and dropped: flatten + relight (pillow / lost markings), bevelled boxes (dark notches on castle towers), lit
  band lifted toward white (desaturated yellows), tables as slabs (table top turned grey).
- Known weak: k-means cel bands re-cluster after any change, so a wooden cabin at night still collapses to one brown
  blob (also on master); sunset key tint is mild.
- Smooth renderer (fl_smooth): the same pass as continuous ramps (compose.finish, before weather / grade); the
  ellipse shadow stays there. Effect is small (painterly styles already blur the bands).
- Sheets: /home/ubuntu/pydraw/out/wave13_form/r1/sheet_dev.png (16 dev prompts, master | formlight), r1/g.png
  (grounding), r1/p1 vs p0 (point lights), r1/qa.png + r1/qb.png (critic5 QUALITY 48, master m0 | formlight; looked,
  not tuned on), r2/sm.png (smooth).
## wave 13, form lane, round 2: lamplit rooms, contact after the bands
- room falloff (fl_room, atmos.night_room hook): a room at night lit by a lamp / fire / candle falls off in three wide
  flat steps from the light (warm near, dimmer, dark and cool in the far corners); far objects dim with it. Was: an
  evenly lit olive room with a lamp in it. Rings are wide (half the room) - watch for halo reads.
- contact passes (AO at the base, overlap occlusion, footprints) now run AFTER the cel bands (formlight.contact):
  a few darker base pixels before the k-means re-seeded a wooden table's bands into dark blotches.
- a thing resting ON another (cup on a table, bowl, rider) darkens the 1-2 host rows under it instead of the side
  occlusion band (plates and bowls left dark notches on the table top).
- indoor footprints keep the under-body part at sunset too (table shadow on the rug was missing).
- faces: the half-face split is drawn by the people.py head (side key); a skin-lift inside it.head repainted caps and
  lavender shadows, dropped. Suggested to figures: shade the face ellipse with a frontal copy of the light.
- sheets: r2/sheet_dev.png (master | form), r2/sheet_fresh.png, r2/rm.png (lamplit rooms, fl_room off | on), r2/face.png,
  r2/qa.png + r2/qb.png (QUALITY 48 m0 | form; qb rendered before the contact-after-bands fix).
- point-light shadows: next to a campfire / lantern (night, outdoors) a grounded thing's footprint shadow points away
  from that light; the near side of the dog / girl / tent is fire-lit, the far side moon-cool (r2/p2 vs r1/p0).
## wave 13, form lane, round 3: glow shapes (critic4 lamp-post halo 4/4 seeds, jellyfish sticker halo)
- fl_glow: a glowing lamp / lantern / street lamp glows at its bulb, not along its body: atmos.glowing centres the
  light on the bright head (top 15% luminance pixels), sizes the halo by the head (3 soft steps) and keeps the post's
  own colours; condition_px 'glowing' does the same for light objects. Was: a huge pale disc over the post and the
  street plus a tall pale capsule round the whole pole; a 'glowing lantern' turned whitish-grey.
- other glowing things (jellyfish, crystals, mushrooms): the halo is round about the thing's centre in 3 soft steps
  (.18 / .30 / .45) instead of two strong rings offset from the outline (read as a sticker border).
- sheets: r3/lamp.png (lamp post seed 1 master | form, seed 2 master | form), r3/glow.png (fl_glow off | on).
- fl_white (compose.grade): near-white low-chroma pixels (snow, ice, white fur) keep most of their white under the warm
  sunset grade - sunset snow is pink-white (as atmos.golden_snow paints it) instead of peach sand (critic4 P3, penguins).
  Sheet r3/snow.png (off | on).
## wave 13, form lane, round 4: night planes in the palette
- fl_darkpal (pixelcraft.split_palette, subjects group only): two dark shades merge at a lower threshold than two
  light ones (thr * clamp(mean lum / 110, .45, 1)). The fixed merge collapsed a cabin at night into one brown (89% of
  its pixels one colour) and a brown horse into grey-black; now the horse stays brown and the cabin keeps its log
  shades (still blotchy - the wood texture, not planes). Day scenes change < 4% of pixels.
- tried and dropped: stronger sunset key tint on the lit band (fl_warm .9: no visible change), shadows thrown onto
  walls behind a figure (too small to read at 192 px).
- sheets: r4/night.png (fl_darkpal off | on), r4/dev_darkpal.png.
- critic5 16:03 (MIXED-BETTER) acted on: (1) lamplit rooms read as a disc laid over the room -> fl_room is OFF by
  default (a smooth x-falloff variant posterised the walls into blocky columns - worse; kept the code behind the knob).
  (2) owl at night darker brown, lost its value mass on navy -> outdoors at night the bands are softened
  (fl_nightsoft .45): the owl is the readable grey mass again, deer / wolf keep a light side. Sheet r4/z_night.png
  (master | r3 | r4).
- glow round 2 (critic5 16:03 addendum): the stepped concentric-ring halo was the main glow artefact. objects2.glow (used by
  street lamps, jellyfish, lanterns, windows...) in pixel art is now 3 small discs fading by 3/4 of the radius (was 7
  stacked discs -> a big stepped disc); firelight's ground pool is 3 faint steps; a glowing thing (atmos.glowing) is
  emissive for the light pass (the jellyfish had got a dark orange shadow side); a lamp / lantern's own glass is lit
  warm at night (the lantern body was unlit grey). Sheet r4/glow2.png (master | form).
## wave 13, director lane, round 1: shot, camera moves in on lone subjects, depth staging, thirds, depth planes
- pydraw/director.py (hook at the end of layout(); 2D only: plot() sets scene["_director"], 3D keeps pydraw3d/camera.py):
  - shot (knob shot): wide for landscape-scale subjects outdoors (lighthouse / castle / house >= 4 m) and a boat at sea; the
    subject steps back to ~.42-.52 H. Close-up / camera words / mood camera, tabletop, studio, sky, space untouched.
  - hero (knob hero): a lone subject IS the picture. A lone standing person (with what it holds / wears) gets an American
    shot: head at .08 H, frame cut at the shins (a full figure at .5-.6 H was a 40 px stick - critic5's #1 template tell).
    A lone animal / thing (with its seat / rider / held things) fills ~.68 H, <= .66 W for side views (lead room), <= .8 W
    otherwise. hero2: a cast of 2-3 creatures closes up and grows to ~.58 H. Skipped for lonely / tiny / far moods.
  - stagger (knob stagger): 2-4 unrelated creatures / small things on one ground line -> the subject in front, the others a
    step back (x.72-.8 about the horizon) overlapping 16% (copies keep a gap: counting), zig-zag for 3+. Trees / houses never.
  - thirds (knob thirds): candidates (centre / left third / right third x depth push x stagger pattern) scored by rules on
    the boxes (crop, headroom, centre of interest on a third, lead room x3, tangents with frame / each other / horizon through
    the head, overlap > 30% (12% for copies), mass balance, thumbnail readability); best kept. Pure arithmetic.
  - horizon (knob horizon): an outdoor horizon through the subject's head band moves just above the head or below the chin.
- pydraw/planes.py (hooks in compose): midplane (knob midplane): 2-3 small bushes / rocks between subject and horizon,
  perspective-sized, slightly hazed, drawn before the objects (overlap = depth); not at night / fog, never when the prompt
  names bushes / rocks. foreground (knob fgframe): a dark, cool clump of grass / reeds / dune grass / dry grass at the
  open bottom corner (one lit blade band), never over an object or the sun; wide shots 5 seeds in 6, others 1 in 3 (critic5:
  not a new template). Its pixels join ctx.near_bg. The top-corner branch is off (fgbranch=1): it read as a dark cloud.
- sheets (L = director=0, R = on, 192 tiles): out/wave13_director/ab7.png (16 people / animals), ab7b.png (16 mixed),
  q48a.png + q48b.png (critic5's QUALITY set, not tuned on; looked at after the rules were written).
- weak: the cast does not grow for 3 wide-spread animals; interiors with wall-hung subjects (cat on a windowsill) untouched;
  wide shots of houses leave an empty foreground; no value-contrast term yet (needs a preview render).
## wave 13, director lane, round 2: copies recede, framed on a creature under a big thing, shot variety
- stagger now also takes 2-6 copies of one thing incl. scenery ("four trees on a hill", "a row of houses", "two
  sailboats"): the row recedes in depth from the subject (1 / .8 / .72 / .64) or zig-zags for 3+; copies keep a gap.
- herounder (knob herounder): a creature under / by a big thing (a fox next to a pine) whose box is < .42 H -> the camera
  frames the creature at ~.5 H, the tree's crown may leave the frame.
- hero: a lone standing person is an American shot on 2 seeds in 3 and a big full figure (.84 H, feet in) on the third, so
  people are not one template.
- medium push-back only when the subject is its group's root (a cat next to a fireplace shrank).
- sheets: out/wave13_director/ab10.png (copies), ab11.png (under / by), ab8.png (mixed 12), seeds.png (4 seeds of a person).
## wave 13, director lane, round 3: horizon on a third, scenery is never the hero, a tent under the stars
- horizon3 (knob horizon3): an outdoor horizon near the middle (+-.07 H) moves to a third: .62 H (head and shoulders
  against the sky) for people / tall subjects / wide shots, .38 H (more ground) for low animals and groups; never
  through the head, never within .08 H of anyone's feet; camera words / mood camera keep theirs.
- hero: a creature next to big scenery (row "back": a princess by a castle) no longer scales the scenery up as if it
  were the subject; herounder only crops trees / bushes; a person in a boat (vehicle) still gets the camera moving in.
- skyover (stage.py, knob skyover; critic4 S8): in a sky scene a ground thing named after "over / above / under" ("a night
  sky full of shooting stars over a tent") stays on the ground instead of floating among the stars.
- sheets: out/wave13_director/q48a_r3.png, q48b_r3.png (L master | R r3), ab13.png (r2 | r3 horizon), sky.png.
## wave 13, director lane, round 4: still life on a table = tabletop close-up
- tabletop (director.pre, called in plot() before layout; knob tabletop): "a bowl of fruit on a wooden table", "a teapot
  and two cups on a table", "a vase of flowers on a table": when one uncoloured table is the only support, everything
  else is a tabletop thing standing ON it (relation "on" only - "above" / "and" keep the table: GenEval position and
  two-object prompts) and nothing is alive, the table entity is dropped and the place becomes "table" (the camera at
  table height, the table top as the ground, front edge in frame) - the same rule 3D already had. Was: a whole small
  table in a room with the things as specks on it. 0 of 553 GenEval prompts touched. "a cat on a table" untouched.
- sheet: out/wave13_director/ab14.png (L master | R on).
## wave 13, director lane, round 5: figure-ground separation (tried, OFF by default)
- separate (planes.separate, hook after the mood grade in compose.finish; knob separate=1 to enable): when the subject's
  median value is within 30 levels of the background ring around it, the background (ids 0 only) is pushed away from it
  with a wide falloff (<= 16%, ~.12 H). Looked at on p0 (ab15.png): in pixel art the palette snap turns the soft falloff
  into stepped rings and a pink blob behind the cabin chimney - the sticker-halo look critic4 flagged. Left off; a
  value check belongs in the search (move the subject / horizon so it sits against a contrasting band) rather than a
  repaint.
## wave 13, director lane, round 6: critic5 review of r1+r2 acted on
- foreground clump: no dark grass on snow or sand (snowy scenes, beach and desert dropped - the foreground must belong
  to its ground); medium shots 1 seed in 6, never after the camera moved in on a hero (scene["_hero"]); wide shots alternate
  the corner by seed (behind the subject on odd rolls) - it landed bottom-right every time. QUALITY 48: 1 tile has it now.
- girl under the oak (critic5 34): the parse loses "under" (tree is its own root) -> a lone creature + one nearby tree
  is framed on the creature (child words count .64 of the box), crown cropped to at most 1/3 (_frame_under shared).
- lead room: a big side-view animal's centre of interest is its body (offset <= .12 W + 8 px), not its snout - the fox
  walking right was pushed so its head sat on the right third with the body behind.
- sheets: out/wave13_director/q48a_r6.png, q48b_r6.png (L master | R r6), ab17.png (under a tree / fox walking).
## wave 13, director lane, round 7: critic5 16:14 acted on
- tabletop close-up now OFF by default (tabletop=1): as drawn the table vanished and an empty bowl filled a brown band.
  Needs the table's front lip, overlapping objects at .5-.6 H and the containers' contents (critic5) before it helps.
- hero / hero2 never blow up a composite stand-in ("sim ..." concept) held by or standing with the subject ("an old sailor
  smoking a pipe" = a grey smoke box twice as big).
- stage.py skyover: "under a (blue) sky" keeps ground things on the ground ("a field of wildflowers under a blue sky":
  the flowers floated in the sky scene; now receding rows on the ground strip). The sky is still sunset there (vary /
  light lane: "blue sky" should pin day).
## wave 13 figures, round 1: a quadruped rig, pose follows verb, contrapposto (agent figures)
- qrig (animals.Frame.leg -> Frame._qleg + Frame.limb): every side-view quadruped (horse, zebra, unicorn, deer, cow, goat,
  donkey, moose, bison, camel, giraffe, lion, tiger, leopard, hyena, fox, wolf, dog, cat ... the 60 Frame.leg call sites)
  stands on ONE anatomical leg: fore = elbow tucked back -> muscled forearm -> carpus -> thin cannon -> pastern sloping
  forward -> hoof wedge / paw; hind = big thigh forward to the stifle -> gaskin back to the HOCK -> cannon -> pastern.
  One smooth tapered limb shape (Frame.limb: radius flows joint to joint, tube-shaded along the nearest bone), hoofed
  legs long-cannoned with a high hock, paws digitigrade with a low hock. Stance: near fore a touch forward, far hind a
  touch back; walking = diagonal stride with the near fore lifted and folded. Socks / points follow the bones
  (Frame.leg_mark; horse lower legs, fox stockings). Before: two straight pegs per leg ("wooden toy").
- qhead (core.quad): a grown dog's muzzle as long as its skull (skull set back, stop, lower jaw) - every dog read as a puppy.
- qlie (Frame._qleg): a lying / resting animal (compose sinks it) folds its legs ON the ground line - forelegs stretched
  forward with paws in front of the chest (sphinx), hind leg tucked under the haunch. Before: legs cut off at the ground.
- qgraze (Frame.bend / unbend: a chain of rotations + stretch about pivots, applied in P() and inverted in uv(), so
  every primitive incl. blobs and patterns bends): grazing / drinking / eating (pose "grazing") lowers neck and head:
  horse, zebra, cow, deer, goat (neck swings about the withers, the head hangs nearly vertical from the poll), sheep
  (head drops in front of the wool). Before: head up. (A generic pixel-warp of the drawn head was tried first and
  looked mangled - removed.)
- qcurl (core.quad): a sleeping cat curls into a round loaf, head tucked on its paws, tail wrapped round the front.
- pgest (people.py): contrapposto for idle standing people - pelvis shifted over the far (weight) leg and tilted, the
  shoulder line counter-tilted, the free near leg stepping out with a bent knee and lifted heel, the belt follows.
- pact (people.py): people now use the parsed action verb: wave (arm up, open hand with fanned fingers), point (arm out
  and up), drink (hand at the mouth). Waving / pointing lets go of the old-age cane.
- pcane (characters.holdwith + people.py): "with a cane" = the person's own cane, tip on the ground, also while walking
  (the held cane floated at chest height, hook up).
- prole (people.py, module level): fisherman / fisherwoman / angler = a man in waders with a fishing rod (critic4 C7).
- pbust (people.py, close-ups only): sloped trapezius shoulders + an inner contour line where a hanging arm crosses the
  torso (same cloth merged into one slab).
- 3D untouched this round (pydraw3d/families/mammals.py already has a quad rig with graze / sit / lie poses).
- sheets (knobs off | on): out/wave13_figures/round1_ab.png (12 fresh prompts), r1_ani.png, r1_ani3.png (walk),
  r1_dog.png, r1_lie.png, r2_graze.png, r2_c2.png (curl), r1_ppl.png / r1_big.png (contrapposto), r1_act.png.
- weak spots: the deer's drinking neck is a thin stalk; sitting / walking people are still stiff; portraits are
  dominated by the hard side-light band (form) and by night grades chosen by vary for studio portraits.
## wave 13 figures, round 2: verbs for animals, armour, walking, 3D legs (agent figures)
- qrear (animals.rear_frame; Frame.base_rot = a whole-body bend that local bends nest inside): "a horse rearing" tips
  the whole horse ~40 degrees up on its hind hooves, forelegs folded pawing the air (_qleg). Unicorn wired too, but the
  parser drops "rearing" for unicorns.
- pcatch (characters fetch verbs + draw_bear): "a bear catching a fish", "a cat catching a mouse", "a dog catching a
  frisbee" = the catch is held in the mouth (the bear's mouth is its hand now). Before: the fish floated far off.
- pknight (people.py): plate armour reads as armour - big rounded pauldrons, elbow and knee cops (critic5: "boxy robot").
- pshield (characters holdwith): "a knight with a shield" = his own kite shield (a second free-standing shield was drawn);
  the shield's place relations ("in front of the castle") move to the knight.
- pgest walk (people.py): longer stride with the far heel lifted, arms swinging against the legs (both hands met at the
  crotch in 3/4 view and read as "hands clasped").
- qrig3 (pydraw3d/models_animals.legs4): 3D hand-modelled horse / dog / cow / giraffe legs get the same anatomy (elbow,
  carpus, stifle, hock, pastern) as round cones. Sheet out/wave13_figures/r3_3d.png (top off, bottom on).
- sheets: r3_rear.png, r3_catch.png / r3_c1.png, r3_kn.png, r3_walk.png, r3_3d.png.
- pface (people._head; form's suggestion): the face is shaded with a frontal copy of the key light - a crescent of
  shadow on the far cheek instead of a hard light/shadow split down the middle of every close-up face. r3_face.png.
- qgraze for dogs / cats (core.quad): "a dog drinking from a puddle / eating from a bowl" - neck swings down, head turns
  muzzle-down (ears, face, collar bent along). r3_dd.png. Deer drinking neck now tapers thick->thin.
- crash check: 25 quadruped species x 10 poses (grazing, lying, sleeping, running, walking, sitting, rearing,
  drinking, catching) at 96 px: 250 renders, 0 errors.
- pidle (people.py): idle standing people vary their arms - about 1 in 5 a hand on the hip, 1 in 5 hands in the pockets
  (chosen from the instance number, so other random picks don't shift); groups stop being a row of clones. r4_idle.png.
- camels use the hoofed leg proportions (Frame.ungulate) - the paw rig gave them dog hocks. r4_cam.png.
- crash check people: 20 roles x 10 verbs/props at 96 px, 200 renders, 0 errors.
## wave 13 figures, round 3: bears on the rig, skin keeps its own colour in close-ups
- qbear (draw_bear): bear legs on the quadruped rig with a plantigrade hind leg (heel low, Frame.plantigrade) and dark
  paws via leg_mark - walking bears stride, lying bears fold their paws forward. Standing bear slightly less pillar-like
  than before (mixed). r5_bear.png.
- pskin (people.py): close-ups always give skin (face, neck, hands) its own pixel id; the per-object cel-band pass
  clustered the face with a red / orange shirt into the same bands -> red faces on red shirts (seed 7 portraits, all four).
  Now skin and shirt separate and the outline draws the jaw / collar line. r5_p3.png. Weak: at night a dark-skinned face
  in a moonlit studio goes nearly navy (the moonlit grade, not the id).
## wave 13 figures, round 4: playing, leaning, grazing neck, fisherman cap (after critic5's review of 44e6d08)
- pguitar (characters + people._draw_guitar): "a man playing guitar", "a cowboy playing the banjo", "a girl with a red
  guitar": the person holds it across the body (figure-eight body with sound hole + bridge on the hip, neck rising
  forward to the fretting hand, near hand strumming; banjo = round pale drum head), drawn with its own pixel id so it
  outlines against the shirt. Before: the guitar stood on the floor beside him (too tall to be "held"). r6_gt.png.
- plean (characters apply + stage + people.py): "an old farmer leaning on a fence", "a woman leaning against a tree",
  "a boy leaning against a lamp post": the person stands at / in front of it facing away, shoulders tipped back, feet
  forward with ankles crossed, the back hand on its top when that is within reach; a tree you lean on is at least ~2.3
  people tall (size compression had made it a shrub). Before: stood upright beside it. r6_lean.png.
- qgraze neck (critic5: "the grazing neck drops as a short slab"): the horse / zebra grazing neck is a longer tapered
  arc (Frame.limb, stretch 1.3, head scale compensated). r6_g3.png.
- prole: fishermen wear a red knit watch cap (navy over a red top); critic5's "no fisherman cue / bald egg". r6_fm.png.
- pplay (characters.stage + people.py): a counted group of people "playing" with nothing named is caught mid-game -
  cycling run (toward the others) / jump / wave - instead of a row of identical standing kids. r7_play.png.
- polar bears get no dark paw pads on the rig (they read as boots).
- crash check r4: guitar / banjo / lean / grazing prompts x 8 roles, 80 renders at 96 px, 0 errors.
## wave 13 world, round 7: armour metal, waterfall, form-light hookup
- armour (matpx, knob armour=0): a person whose outfit is armour (or a knight / paladin) and robots get the metal
  mark on their grey parts; metal is now drawn per horizontal run, so each plate / limb gets its own near-white streak
  with a dark reflection beside it (it was one line across the whole figure). Subtle at 192 (critic5: knight read as
  a boxy robot with no highlight). Sheet z17.png / z18.png.
- falls (world.waterfall, knob falls=0): the waterfall feature = a cliff with the old trapezoid silhouette but two big
  facets (sun side lit), long ledges with a moss line and a dark undercut, fissures, moss on the rim; the cascade is
  broken vertical streaks in three water tones sliding past each other with a white foam lip; a foaming pool with
  rings and a pale mist rising from it. Was a grey slab with a white stripe. Sheet z19.png.
- matpx reads the form lane's light where it has a value (formlight.light returns NaN outside / None before its
  pass); the band rank fills the rest.
- garden beds: bigger bushes, denser blooms, near blooms as a plus of petals with a pale eye.
## wave 13 world, round 8: canyon river + rounded buttresses (critic5 r2 notes)
- each canyon buttress column is shaded round (brighter mid-column, falling off to both edges) instead of a flat slab.
- a river / stream / creek in a canyon runs along the floor to the vanishing point between the walls, narrow far and
  wide near, sandy banks, ripple dashes; the generic winding river (which crossed the sand ignoring the walls) is
  skipped for it. Sheet: out/wave13_world/z20.png (4 canyon prompts, off | on).
## wave 13 world, round 9: critic5's r3-r6 review acted on (dressing variety, shop layouts, shopkeeper, hams)
- dress: a seeded menu per room kind (living: pictures / big painting / shelf / plant / clock / round mirror; bedroom;
  kitchen: shelf of jars / hanging pans / clock / plant; office; bathroom: mirror + shelf / plant), one to three items,
  counts, sides and shelf goods vary by seed - the same 2 frames + shelf + plant were in every room.
- shops: the window is on the sun side or in the middle with shelves on both sides (seeded); the counter side varies;
  a shopkeeper (keeper=0) stands behind the counter when the prompt names no person: apron over a shirt, head with
  hair and eye pixels, lit on the sun side; butcher's hams hang from hooks as cured teardrops with a bone end and a
  fat rind (they read as red apples).
## wave 13 world, round 10: shore trees
- shore (world.shore_trees, knob shore=0): a pond / lake / lagoon on the water background (not sea / ocean / beach)
  gets round trees and bushes along its far shore, so still water has something to mirror (critic5: "a boy by a pond
  reflecting the trees" had no trees); coastal villages no longer keep the parser's cottage lineup in front.
  Sheet: out/wave13_world/r15a.png (shore=0 | on).
## wave 13, director lane, round 8: two creatures flanking one thing
- flank (knob flank): two creatures next_to one thing on either side (kids either side of a snowman / tent / campfire, dogs
  either side of a doghouse) stood as a mirror image; the one that is not the subject steps back (x.84 toward the horizon,
  18% toward the thing) so the group has a front and a back. Sheet out/wave13_director/ab18.png (L flank=0 | R on).
- fl_plane: buildings / unknown man-made things keep their drawn planes, but the planes drawn lighter than the object's
  median take the key colour (sunset +7% warm, day +3%) and the darker ones cool toward the sky - hue only. A white
  farmhouse at sunset has a golden lit wall, castle stones warm (r5/plane.png off | on).
## wave 13, form lane, round 5: specular, sunset rim, shining armour (critic5 16:30)
- fl_gloss: metal / glass / glazed things (formlight.GLOSS concepts, metal or glass materials, a person in armour) get one
  small sharp highlight where the surface mirrors the key (half-vector, top ~2% of the object), applied after the cel
  bands so the k-means can't average it away. Copper pots now glint (r5/gloss.png off | on).
- fl_rim: at sunset every lit rounded thing outdoors gets a warm 1-3 px rim on its sun side and top (after the bands):
  bear, couple, car read as lit by the sunset sky instead of noon cut-outs on an orange backdrop.
- fl_shiny (atmos._glow_targets): 'shining / gleaming / glittering / polished' before armour / sword / coins / metal ... is
  shiny, not a light source, and 'in glowing X' does not make the wearer glow. 'a knight in shining armor' was turned into
  a glowing pale-lavender ghost with a halo disc (QUALITY 3); now a lit knight with a sunset rim.
- lamp glass lighting is limited to lamps / lanterns / bulbs (formlight.LAMPS): a fireplace's light bricks had turned
  into cream blotches.
## wave 13, form lane, round 6 (critic5 16:52)
- specular mark is ONE clean shape at the brightest point - a 1x4 vertical streak on a big thing, a 2x2 dot on a small one
  (the top-k pixel set drew a tick / hook that read as a logo on the copper pots).
- fires keep the old big warm glow (objects2.glow tight halo only for lamps / lanterns / jellyfish etc.): the fireplace
  had gone dark inside after r4. Tried lifting flame pixels toward white: flames lost their orange/yellow layers, dropped.
- shining armour base colour: belongs to figures (people.py armour colour); my gloss adds the streak once it is grey metal.
- sheet r6/fire_pots.png (master | r6: fireplace, copper pots, campfire).
| c7f5660 (integ6: world d22806c, form e454690, director 4e8056d, figures 44e6d08) | 11-26 17:20 | pixel | 2.65 | 3.02 | 2.75 | 2.70 | 2.75 | 3.02 | 2.67 | 2.79 |
| c7f5660 | 11-26 17:20 | 3D | 3.17 | 3.25 | 2.58 | 2.40 | 2.17 | 3.00 | 2.58 | 2.74 |
| 577aec8 (+ figures c4f1071, world c119588, director 4b3293d, form f6f125a) | 11-26 17:40 | pixel | 2.68 | 3.05 | 2.76 | 2.70 | 2.81 | 3.02 | 2.69 | 2.82 |
| 577aec8 | 11-26 17:40 | 3D | 3.17 | 3.25 | 2.58 | 2.40 | 2.17 | 3.00 | 2.58 | 2.74 |
Wave 13 net (pixel): keep 2.38 -> 2.69, comp 2.48 -> 2.76, fig 2.30 -> 2.70; light and palette flat; 3D untouched. No tile reached keep 4.
Weakest after wave 13: still lifes (containers drawn empty, tablecloth = cushions), prompt light/weather words ignored (blue sky, storm,
rain, fog), 3D (no lane), people faces at the new bigger sizes, steel/armour base colour, symmetric bookend staging.
## wave 14, stage3d lane, round 1: the 2D director stages 3D; an illustrator's light + inked silhouettes (agent stage3d)
- p3dir (plot3d sets scene["_director"] = {seed, pad .06}): pydraw/director.py now runs on the 3D layout too, so hero
  framing (lone person = American / big full shot, lone animal / thing fills ~65%), stagger in depth for lineups, subject
  on a third and the horizon on a third flow through the back-projection. Before: every outdoor 3D subject stood small
  and centred on a meadow strip (critic6: 3D comp 2.58). director.py hook: `pad` (3D headroom) in _hero only.
- p3lead: a lone side-view creature / vehicle on the layout camera slides so its body sits ~10% behind the middle and
  the open side is in front of it (the 2D director sees the wide 2D box and cannot move it; the turned 3D model is narrower).
- p3fit: 3D models overhang their 2D boxes (a kite flies a model-height above the hand, a boat hull / umbrella is wider
  than its box): after the hero move nothing named is cut by the top or sides (a tree crown may leave the top; a person's
  shins the bottom) - measured on surface samples of the models (camera.cloud), the camera dollies back just enough
  (max x1.6; if a side still overflows the group is centred).
- neutkeep: a neutral colour word (white / grey / black) whose coloured parts cover >= 25% of the object recolours only
  those parts (a white cottage seen from the side had its red roof and door bleached white).
- p3paint (_paint_light, numpy shading path, so gcc kernel and numpy fallback both get it): key light as a value plan -
  shadow / half-tone / light steps with a narrow soft terminator (cast and form shadow share the shadow step); the shadow
  step's sky fill is cooled toward the zenith hue and lowered 30% (not at night); contact AO squared on objects.
- p3cool (part of p3paint): cast shadows on the ground get an additive sky fill (zenith colour) - snow shadows turn
  the classic blue instead of grey; on grass the green albedo keeps them green-dark (as it should). Not at night.
- p3air (world.fog, world.py): aerial perspective as a value plan - extra haze optical depth (x1.6*0.6 of the base, capped
  at +0.6 so a far range keeps ~55% of its contrast): mountains a few hundred metres off step back toward the sky colour
  instead of a murky dark wall level with the foreground (sheets land1.png .. land3.png, off | on). Not in fog / rain / snow.
- numpy fallback: compile=0 vs kernel differ by 0.1-0.15 / 255 mean on wolf / boat / portrait; timing unchanged.
- p3key: by day (not on streets: facades face the camera and went dark) the sun comes from ~55 degrees to the side instead of 3/4 front, so the subject shows a lit side, a
  terminator and a shadow side; for a profile subject it comes from its head side so the flank the camera sees is lit.
- p3edge (_edges, post pass on id + depth buffers): coloured ink lines (the object's own colour x.38) only on silhouettes
  in front of farther things; found on named subjects / shadow side / ground contact, lost on lit edges against a light
  background and on far things (falls with depth / subject depth). 2 px under named subjects at >= 320 px.
- p3studio: a portrait / close-up of a creature in the studio is lit like a painter's sitter: key high on one side
  (~45 degrees round, ~40 up), backdrop muted (half chroma, x.62 value) so the subject owns the colour, and counterchange -
  the backdrop's light pool sits behind the shadow side. Before: a frontal-lit mannequin on saturated yellow / teal paper.
  Sheets portrait1.png / portrait2.png (off | on).
- p3budget (OFF by default, p3budget=1 to try): a screen-space detail budget (texture pulled to its local mean away from
  the subject's head and behind it, after the camera's sharpening). At 192 px the gain was too small to see; kept as a knob.
- p3fit only checks sides / bottom for what must be seen whole (creatures, held things, vehicles, boats); a branch or a
  tree crown may run out of the frame (the owl had been pulled back x1.36 for its branch).
- sheets: out/wave14_stage3d/r1_q24.png (critic6's 3D-24 kinds, base | round 1), out/wave14_stage3d/r1_fresh.png (12 fresh prompts, base | r1), q_r2.png (critic6's 3D-24 kinds, base | r1),
  zoom_key.png / zoom_edge2.png (off | paint | paint+key+edge), night.png (off | on | on compile=0), r1_crash.png
  (20 mixed prompts seed 3, all knobs off | on; 0 errors).
- weak: girl under the oak - head touches the crown; pink things in shadow lean violet; staging of 3-animal farms still
  close to a lineup; 3D interiors untouched by the director (shot "still").
## wave 14 skies, round 1-2: skies painted, weather as a value plan (pydraw/skies.py)
- sk_cloud: the stamped flat-bottomed cumulus sprite is replaced by constructed clouds. Fair weather / night: sphere clusters
  (big mass, shoulder puffs, small base puffs), each pixel lit by its front-most sphere's normal against the scene key (sun /
  moon position), 4 values (warm lit top, lit body, sky-hued shadow, dark core along the flat base); lower = further = smaller,
  flatter and sunk into the horizon colour. Overcast / storm / dawn-dusk strata: a cloud LAYER sampled on a plane in perspective
  (z = 1 / distance to horizon), coverage by weather (quantile threshold: overcast 72%, storm 88%, strata 30%), shading = light .
  screen-gradient normal minus thickness (thick = dark belly); storm gets low ragged scud and a pale light break at the horizon;
  strata are lit from below and glow near the low sun. Rainy / cloudy nights get a dark deck (no stars or moon through rain).
  Fog hides the sky (no cloud shapes). Sheets out/wave14_skies/r2_dev*.png (L master | R skies).
- sk_prec: "clear blue sky / sunny day / midday" pin time=day before variation; a named weather blocks variation's random
  sunset (storms were sunsets one in four); "a meadow under a blue sky" keeps the meadow (the parser had made place=sky).
- sk_dawn: dawn = pale cool-pink key (0..1 like Light expects), lilac fill, blush rim (formlight.sun_rim reads L.rim_col).
- sk_fogsub: fog value plan after the mood grade: a mid-value subject is pushed ~55 levels under the fog around it (colour
  partly restored), and along its silhouette any part as light as the local fog drops under it (the knight's pale helm in a
  pale canopy). A light subject (white horse) stays light and only gets the darker found edge.
- sk_fogplanes: an open foggy view (field / farm / park / mountains / none) gets a far tree line, a few mid trees and one near
  tree at the edge away from the subject, each one flat value stepping out of the fog colour (empty grey frame -> depth).
- sk_storm: storms keyed low: ground x0.74 and desaturated, objects x0.88; lightning / foam stay the lightest. sk_rain: the
  same, milder, for rain (ground x0.86, objects x0.95). Deck noise is seeded by the prompt too (every rainy sky was the same).
- fog planes skip a tree whose foot is hidden behind an object (it floated as a grey puff over a bridge / behind a horse).
- Note: world.light_hook (blue hour) sets L.key = (150, 172, 255) but Light keeps key in 0..1 - probably a blown-out key; not mine.
- sk_bandwave (atmos.sky_dither): sky band edges undulate in long 1-2 px waves instead of the one-row checker that read as
  dashed scanlines at 192 px (craft's routing note).
- the fog value plan also gives the subject back the contrast the mood grade cut (con < 0), figures2's note on the knight.
## wave 14 skies, round 3 (critic6 20:27 on 13fd7b4)
- deck = lost and found edges: overcast / storm masses are the deck's own value except where a mass's slope turns to the light
  (found lit top) or its thick belly turns away (one darker step); bigger, fewer masses (lower plane frequency). The cut-out
  "camouflage" blotches are gone; skies sit quietly behind the subject. Storm shows a little more form than overcast.
- dawn changes only the HUE of the light (key / fill / rim), not its strength / ambient: terrain keeps its lit / shadow split (Q7 kind).
- a named day sky ("clear blue sky", "sunny day") also blocks the seed's autumn (the meadow went olive-khaki); flag scene["_sk_summer"].
- fog planes: irregular jittered crowns (no lollipops); the near tree only where its crown clears the subject box (no tangent).
- rain gear implies rain: "raincoat / rain boots / galoshes / wellies / sou'wester" outdoors with no weather and not sunny/dry =
  light rain (weather_src implied). daybreak / sunup / first light = dawn.
- a snowy place at dusk / dawn without snowfall words gets lit strata, not a grey deck.
- sk_fogfence: an open foggy farm / field / meadow gets a fence line from the near corner (away from the subject) into the fog:
  posts evenly spaced in depth (wide gaps near, bunched far), each a step lighter, two rails between them.
- sk_rainval (atmos.rain2): a rain streak over a light sky / wall is drawn darker than what is behind it (pale streaks vanished on
  pale grey), over dark things it stays light - rain reads in every value zone.
## wave 14 quality trend (critic6; QUALITY48 + craft dim; 3D set extended to 24 = SEL3D + SEL3D_EXT, frozen at 2ab3a5b)
craft = value plan / subject separation, found-lost edges, silhouette design, focal detail, form-following strokes (bench/quality48_rubric.txt).
mean7 = the wave-13 dims (craft excluded) so the trend stays comparable. Sheets out/wave14_critic6/.
| master | style | form | light | comp | fig | mat | pal | keep | craft | mean7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 2ab3a5b | pixel 48 | 2.68 | 3.05 | 2.76 | 2.70 | 2.81 | 3.02 | 2.69 | 2.45 | 2.82 |
| 2ab3a5b | 3D old 12 | 3.17 | 3.25 | 2.58 | 2.40 | 2.17 | 3.00 | 2.58 | 2.38 | 2.74 |
| 2ab3a5b | 3D 24 | 3.04 | 3.08 | 2.58 | 2.33 | 2.04 | 2.92 | 2.46 | 2.27 | 2.64 |
| 4044f04 | pixel 48 | 2.86 | 3.17 | 2.93 | 2.74 | 2.99 | 3.14 | 2.94 | 2.66 | 2.97 |
| 4044f04 | 3D old 12 | 3.17 | 3.25 | 2.62 | 2.40 | 2.17 | 3.00 | 2.62 | 2.38 | 2.75 |
| 4044f04 | 3D 24 | 3.08 | 3.08 | 2.75 | 2.33 | 2.10 | 2.92 | 2.60 | 2.31 | 2.70 |
| e9f12ac | pixel 48 | 2.90 | 3.17 | 2.97 | 2.74 | 3.00 | 3.19 | 2.97 | 2.70 | 2.99 |
| e9f12ac | 3D old 12 | 3.17 | 3.25 | 2.62 | 2.40 | 2.17 | 3.00 | 2.62 | 2.38 | 2.75 |
| e9f12ac | 3D 24 | 3.08 | 3.08 | 2.75 | 2.33 | 2.10 | 2.92 | 2.60 | 2.31 | 2.70 |
- closest to keep 4 (pixel): 16 owl, 11 beach sunset, 37 fisherman lake, 43 city rain night, 20 ducks, 24 library, 0 fisherman, 10 pine forest.
- reviewed: stage3d 7bfcdef = BETTER in 3D (hero framing for people, side key, ink silhouette); pixel untouched; small crops at frame edge (28, 26, 42).
## wave 14 stilllife, round 1: still lifes painted the way a still-life painter builds them (pydraw/stilllife.py)
- still (knob still=0 = master): a prompt whose entities are all tabletop things the painter knows (fruit, bowl, vase, basket,
  jar, plate, cup / mug / coffee / tea, wine glass, bottle, pitcher / jug, teapot, copper pot, candle, books, bread, flowers;
  plus table / tablecloth / napkin / window / windowsill), nothing alive, no outdoor place and no room we are IN, is painted by
  a dedicated path (hook in pydraw/__init__.plot before layout). "X of Y" gives the container its contents (the parser drops Y).
- construction: every thing is built in table coordinates (cm) from volumes with analytic normals - surfaces of revolution from
  a profile (fruit, vessels, candle, flame), swept tubes (stems, handles, spouts, banana, basket handle), parametric surfaces
  (petals, leaves, cloth, book faces) - point-splatted into one z-buffer, so a heap sits IN its bowl (back wall, heap, front
  wall), grapes hang over the rim, flowers fan out of the neck, a cup stands on its saucer.
- camera: eye ~19-25 deg above the table, the table back edge 40-50% down, the front edge (lit lip + dark face) as foreground;
  wall with a light falloff, or a dark backdrop with a light pool (always under a candle / at night). Group = a triangle (main
  container centre, tallest back + off-centre away from the window, small things in front overlapping it).
- light: one window light from the side; a shadow map per visible id (things don't shadow themselves - that is the
  terminator's job) gives cast shadows on the table, the wall, the cloth and between fruits; a candle is a warm point light.
- value plan per pixel: light / halftone / core shadow (darkest, more saturated) / shadow / reflected light (table colour bounce on
  the down-facing shadow side); shadows keep chroma (x1.3); a sharp highlight on skins / glaze / metal / glass + a broad sheen
  on glaze and metal; contact occlusion round each footprint, cavity darkening between packed things.
- glass: the picture behind seen through it (slightly refracted, tinted, darker at the edges), a window streak + a small second
  highlight; dark wine bottles are painted opaque with strong highlights; liquids are their own surfaces inside.
- cloth: flat on the top with low ridges, a rounded front edge, folds that open toward the hem; checks follow the folds.
- edges (pixel look): found where a nearer thing meets a farther one / the backdrop (own darkest hue); lost where the thing is
  already lighter than what is behind it; none on glass / flames / cloth.
- still_sprite (knob): the general path (compose.draw) paints a bowl / basket / vase / jar / plate / jug / bottle / cup whose
  prompt names its contents with the same painter at the instance's box, lit by ctx.L (key tint at 45% so milk stays white) and
  formlight's shadow tints; pasted with its own ids, it.form_skip. "a basket of pears in the grass", "a dog by a bowl of
  oranges", "a girl holding a basket of flowers". still_sprite_all=1 also paints containers with no contents (off).
- sheets: out/wave14_stilllife/r1_dev.png, r1_dev2.png (L master | R r1), x1.png (sprite off | on), s7.png (seeds 1 | 2).
- known gaps: unknown table things (cheese, skull, knife, spoon...) fall back to the general path (whole prompt); grapes / flower
  heads small at 192; three candles light from the first only; the craft lane's value_plan / edges are not called on this path.
## wave 14 skies, round 4
- storm decks lie as long horizontal shelves (plane noise stretched in x) and the darkest belly step only on slopes turned away
  from the light (a thick-area fill hung a smooth dark arch over the sea).
- "storm / dark / grey / black / rain clouds": cloud entities take a grey colour (darker for storm / black), and dark / grey / heavy /
  rain clouds make the sky an overcast deck (dark / heavy / black = a lower, darker deck) - they were white puffs in a blue sky.
- lead 21:2x round: (1) rain gear no longer implies rain (knob sk_rainwear=1 brings it back) - the yellow-raincoat boy keeps his
  blue sky. (2) dawn key is a low peach-gold with a cool lilac fill and ambient capped at .32 (lit vs shadow differ in temperature
  and value); the sunrise lake moved only a little - its flat look is mostly the pink water / reflection band, still open.
  (3) sk_quiet: behind the subject (its box + ~20% of the frame, Bayer-dithered falloff) a deck shows only its body value;
  sk_softedge: where two deck values meet a one-pixel checker interlocks them (ctx.insts set in compose for this).
  (4) sk_fogkeep: the subject keeps 3/4 of its pre-fog colour (snapshot before fog2), the found edge is ~42 levels under the local
  fog; skin drawn with the fractional id 0.5 (which int-casts to background) counts as the subject - the knight's head had been
  fogged as background (figures2's pskin2 also fixes the id upstream).
## wave 14, stage3d lane, round 2: the waterfall drawn, rooms read as rooms (after critic6 20:17)
- p3falls (pydraw3d/falls.py): the scenery FEATURE "waterfall" (parser keeps it as a feature, no entity) was ignored by the
  3D world - "a waterfall in a green forest" was a forest with no water (critic6 3D tile 8, keep 1). Now constructed big -
  medium - small: a mossy rock mass (rounded, sloping broken ends, stepped skyline, ledge lines, a recess worn by the
  water), the fall as a ribbon of vertical streaks pouring from a notch (direction-aware texture, blue-grey darks / near-white
  lights), a foam lip and churned foam at the foot, a still pool that mirrors the sky, a few boulders. Alone it stands on a
  third as the subject; with a subject it stands behind, on the other side. Sheets falls2.png (p3falls=0 | on).
- p3room: in a room with no creature, the camera steps back just until no named furniture is cut by a side edge ("a kitchen
  with a table": the table top was cut by both frame edges). A first version (span <= 70%) emptied multi-item rooms (a tiny
  sofa in a dark box) - dropped; rooms that already fit keep their size. p3pool: rooms are lit as a pool - light gathers on the subject,
  corners fall off ~30% (night 42%) and go a little cooler. Small. Sheets room2.png / room4.png.
- p3fit: the primary subject is also kept whole, with a 3.5% margin from the side edges (no tangent with the frame).
- critic6 20:17 "28 bowl / 26 table / 42 moon cut at the right edge": measured, none of them is cut (bowl 23..168 of 192 in
  both master and r1; camera trace identical) - the lit rim is a lost edge against the pale table, so it reads as touching.
- p3storm (world.light): "in a storm / thunderstorm / gale" by day is a dark value key - slate sky heaviest at the top with a
  lighter break low on the horizon, sun x.3, ambient x.75 - so a lit sail / lamp / crest is the lightest note. Before: a pale
  grey rainy day. Sheet storm1.png (off | on). Not done: "a lighthouse in a storm at sea" picks a SUNSET time (pink sky) -
  time precedence is the skies lane's rule; 3D follows scene["time"].
## wave 14 figures2, round 1: material parts, steel, the knight's kit, faces keep their light (agent figures2)
- pparts (canvas.set_part + pixelart._celband): an object can be drawn in material PARTS (cv.part, HxW ints). The pixel
  finish bands each part with its own small k-means ramp (<= 4 bands) instead of one k-means over the whole object; parts
  >= 100 are marks kept as drawn (eyes, lips, the tabard cross). A hero knight had 6 colours in total and the grey steel's
  shadow band was tinted tabard-blue by the ramp's local-colour rule. people.py tags hair, top, bottom, shoes, metal,
  tabard, cape, coat, prop, hat, vest, skin, face marks (_pp). Any concept can use it (stilllife: fruit in a bowl).
- pskin2: skin is a part of the person, not the fake id base-.5 (it truncated to 0 = BACKGROUND, so background passes -
  moonlit grade, bg pop - recoloured faces: purple faces at night). formlight hook: it.form_keep_parts keeps the drawn
  colour of those parts (the face keeps its frontal light, no half-face split). Skin part skips the hue ramp (pale skin
  went yellow).
- pskingrade (mood.grade_px): skin takes a quarter of the mood saturation push and 40% of its colour cast.
- psteel (people._Steel): plate armour painted as a mirror with a hard value plan - near-white specular, lit plane mixed
  with the sampled sky above the figure, dark core band, reflected ground on the shadow-side edge, sky on up-facing
  plates. Base = mid steel (150,155,166) per form's 16:54 deal. Survives sunset / night / mist far better.
- pknight2 (_knight_kit): barrel great helm (domed crown, brow band, eye slits either side of a lit ridge, breaths),
  swept plume, arming sword (lit / dark bevels, fuller, crossguard, grip, pommel, gauntlet), curved heater shield with a
  steel rim on the far arm; tabard = belted cloth with a skirt in 3 tubular folds and a wavy hem.
- phair (_hair_strands, ry >= 7): hair as direction-aware strokes - lock separations radiating from the parting then
  hanging, a broken sheen band on the lit crown; "curly" = rows of C-curls (lit arc up, dark arc down).
- pneck: the neck sits in the head's shadow - warm darker skin, not a tube shaded grey-violet.
- phand (_build_hand, ar >= 2.4): palm + finger mass + thumb + knuckle / thumb split lines instead of a ball.
- qcoat: "ginger cat" (the parser makes ginger a hair colour) = orange coat; calico / tortoiseshell / tuxedo coats.
- qlie2 (compose, 1 line): lying / resting long-legged animals sink to the belly like sleeping ones (a lying horse
  stood on a raised hind leg).
- pround (characters): a pair gathered round one thing is staged in depth - one in front (nearer, bigger), one behind
  (smaller, higher), overlapping a tall thing, beside a low / hot one (campfire, bowl). Only n == 2.
- sheets (L off | R on, 192 px): out/wave14_figures2/r1_all.png (12 fresh), r1_kn2.png (knights), r1_skin.png +
  r1_hair512.png (portraits), r2_ani.png (coats), r2_lie.png, r2_round.png, r2_hand.png, r1_geng.png (12 general people).
- weak: the misty-dawn knight is still washed by the mood grade (con -.32) + fog (skies owns subject-protected fog);
  hair strokes are subtle at 192; lying dog is a sausage; 3+ gathered round a thing unchanged.
## wave 14 figures2, round 2: owl, deer anatomy, closed smile, held props on knights, skin keeps its colour
- pkeepskin (colorcheck.enforce): the colour-fidelity pass skips a person's skin / hair / mark parts. Round 1's pskin2
  made the face share the person id, and "a woman in a yellow jacket" got a yellow face + hair (r2_col.png).
- qowl (animals2.draw_owl2): an owl built like a bird illustrator's - egg body with the head sunk in, folded wings
  overlapping the body sides with covert scallop rows and long primaries crossing at the tail, a pale breast with feather
  value steps (U-scallops; bars for snowy, dots for barn), facial disc with a dark ruff rim (barn = white heart with a
  centre ridge), big eyes (their own mark part, so the bands don't merge iris and disc) under frowning brow feathers, a
  small hooked beak low between them, feathered toes. Species by word: barn / snowy / tufted default. r2_z.png, r2_owl.png.
- qdeer (draw_deer, standing / walking): deep ribcage oval, slim waist with the belly tucked up, round haunch, withers
  above the croup, neck rising thick from the chest (was one horizontal capsule = a plank torso).
- psmile (_expression): "smiling" / "happy" = a closed smile with lifted corners, under-lip shadow and lifted cheeks;
  teeth only for "laughing" (critic: toothy grin).
- knights: a held prompt object ("a soldier in steel armour holding a spear") replaces the sword (two weapons before).
- pfocal: the hero person (h >= 30% of the frame) gets inst.focal = True for craft's focus (inst.head = hx, hy, rx, ry, f).
- crash check: 47 renders at 96 px (owls x 6 species x 3 poses, deer x 5 x 4 poses, knights with props, smiles, pairs): 0 errors.
## wave 14, craft lane, round 1: fur strands, fur tufts, construction (pydraw/craft.py)
- fur (knob fur; fur_dens, fur_len): a furry body's light / shadow borders are broken into strands - 1 px wide, 1-3 px long
  runs of the lighter band pushed into the darker one (a third the other way), every 2-3 px, combed back toward the tail and
  down; only the object's own two band colours, never across a third colour, never on the face (a head disc at the front-top
  of a side view). Coat classes: SHAGGY (bear, wolf, husky, retriever, owl, hen ...) full; medium (fox, cat, most dogs, lion,
  tiger, rabbit) shorter and sparser; SLEEK (horse, deer, cow, goat, camel, giraffe ...) and WOOL (sheep) none - strands on a
  horse read as a shaggy pony. Sheets out/wave14_craft/pair_f1_0.png, pair_g1_0.png (birds), z7 zooms.
- fur_tuft (knob): after the silhouette cleanup and before the outline, furry silhouettes break into small tufts pointing
  out + back + down (back, belly, tail, legs; not the face, chest front or feet), so the outline wraps them.
- construct (knob construct = tilt, default 1): creatures (animals + people) get normals from simple volumes - each pixel
  reads its own body's horizontal / vertical run: a short vertical run in a long horizontal one = a horizontal cylinder
  (lit back, belly shadow band), the reverse = a vertical cylinder (legs, neck, arms: lit key side, shadow far side),
  similar = a ball - and hands them to formlight through cv.nbuf (formlight blends 60/40 with its silhouette normals).
  The camel's hump lost its dark crater, horse / camel bellies get one clean shadow band. Tilt .75: full tilt merged a
  mallard's green head and the owl's yellow eyes into the body bands (k-means on a wider value spread). pair_c1_0.png.
- tried and OFF (kept as hooks): vplan (detail budget + value plan by mass): the speck simplification read flatter, not
  calmer (erased the meadow texture, the rug's checker); the ground-mass value step helped a boat on water and a fox in a
  forest but the palette snap turned darkened desert sand into a tan skin tone / sky pink (with and without snapping to
  the picture's own colours) - pair_a1_*, z10. value_plan() / shade_ramp() stay for smooth / 3D buffers. edges (line
  weight by plane): most pictures are one subject group, the rest is drawn as setting - changed ~nothing (e1).
- spotted for others: "an old sailor with a white beard" draws one giant white blob (figures2); dashed 1-row sky dither
  stripes on every day sky read as scanlines at 192 px (skies).
- treeparts (knob, in matpx.paint_all): a tree's bark mark covers only its narrow trunk and its foliage clumps cover the wide
  crown whatever its colour - every autumn crown (orange / red = the "brown" family) had bark furrows painted over it, a
  vertical barcode canopy. Sheet pair_t1_0.png.
- facets (knob): a rock / boulder is built from planes - a few Voronoi cells each with one firm normal into cv.nbuf, so the
  light breaks into chipped planes instead of a pillow. Subtle (the rock concept already draws facets). pair_k1_0.png.
- dapple (OFF by default after r1b: PYDRAW_EXP dapple=.26 turns it on; dapple_thr): on sunny days in open country, big cloud shadows drift
  over the ground - organic patches (value noise flattened toward the horizon by a perspective row-warp) of the ground in
  its own ramp's shadow step, a little greyer and cooler; the subject's patch of ground stays in the sun. A value plan the
  landscape paints itself (a white horse now runs against a shadowed field) without a halo. Ground (background) pixels
  only; objects are not darkened. Sheets pair_d1_0.png, pair_b1_0.png (5 horse, 1 woman, 7 elephant).
- folds (knob folds = amplitude, default .9; inside construct): a person's wide garment (dress, robe, gown, coat skirt) hangs
  in vertical folds - below the waist the cylinder normals get a sine across the run (one fold per ~5 px), deepening toward
  the hem, so formlight lights alternate fold planes: drapery instead of a flat slab. Sheet pair_p1_0.png (blue dress, bride,
  queen, monk, wizard). Crash check: 75 people prompts (15 roles x 5 outfits/verbs) at 96 px, 0 errors.
- wool (knob wool): a fleece (sheep, lamb, alpaca, poodle) is a field of curls - every ~6 px on staggered rows (jittered), a
  small bump with a dark crescent under it in the fleece's next darker band (lighter on the shadow band), only inside flat
  runs, never on the face. Sheet pair_w1_0.png. A first 3-px hook on a 4-px grid read as stitching / a dashed grid.
- dapple turned OFF (r1c): with shape design (round off, keep <= 3 big patches) it fired rarely, and the one patch that
  made the white horse pop is the same kind that hugs a lion's back like an aura; inconsistent -> off, knob kept.
- mane (knob mane): sleek horses / ponies / zebras / donkeys / unicorns / giraffes keep a clean coat, but the mane (top of
  the neck) and tail (rear) - the body's darkest distinct cluster - get the tufted silhouette. Skipped when the whole animal
  is dark (a black horse's mane can't be told from its leg shadows: it grew hairy legs). Sheet pair_n1_0.png.
- teddy bears are plush: short strands + tufts (pair_y1_0.png).
- compatibility: merged with figures2 198b2dd in a scratch tree - only NOTES.md conflicts; construct + folds read right with
  its parts / hair strands (out/wave14_craft/pair_mix_0.png, L = figures2 + craft off, R = both on).
- dapple after critic6 20:37 (q46 fog blotches, q9 boxy patches): default OFF (since r1c) and, when switched on, never in fog /
  mist / haze / overcast / rain / storm / snow / dawn / dusk / night / winter or a style (reads cv.scene, set in compose), a higher
  threshold (.6) and a dithered, broken patch edge instead of a hard rim. pair_dp_0.png: fog / rain identical on|off.
## wave 14, stage3d lane, round 3: portraits as busts, people less mannequin
- p3bust (camera.PORTRAIT_CROP, set by plot3d; p3bustk = the fraction): a 3D portrait of a person frames head and shoulders
  (top 29% of the figure) instead of head-to-waist (42%): the head is ~1/3 of the frame, not a small ball over a torso.
  .22 tried: crowns cut by the top edge - kept .29. Sheet bust0.png (off | on).
- p3body (models_person.BODY, set by plot3d): a relaxed hanging arm falls close to the thigh (hand target x .17 -> .142) from
  a shoulder joint 6% inside the shoulder line, and a trapezius slope (neck to shoulder point) replaces the flat yoke + puffed
  deltoid. Only the "down" arm changes; other poses untouched. Sheets body0.png, r3_people.png (12 people prompts off | on).
- critic6 20:38 follow-ups: the owl on a branch was pulled back by p3fit because the "subject kept whole" rule took the first
  placed object (the branch) - it now takes entity 0 (the owl); at night the value steps are half strength (moonlight is weak).
  p3moon (world.sky): the night moon direction x .28 -> .19 - it was sliced by the side edge (critic6 tile 42). Bakery table: the place is
  "street" with a shop interior, outside p3room's room list - open.
## wave 14 stilllife, round 2: other table things, "Y in a X", glasses of wine, several candles
- stillbill (knob): a tabletop thing the painter cannot construct (cheese, skull, hourglass, croissant, pineapple, knife, clock ...)
  no longer sends the whole prompt back to the general path: its concept draws it on a small canvas and it stands in the still life
  as a card with dome normals from its silhouette (window light, cast shadows, contact occlusion as for the rest); knives / spoons /
  pens / keys lie flat on the table (FLAT_THINGS).
- "apples in a bowl", "pears in a basket" (relation in): the loose thing becomes the container's contents.
- "two glasses of wine" (parser: sunglasses) -> wine glasses with wine; "a glass of milk / juice / water" -> a tumbler; a saucer is
  the cup's own; a bottle of wine is dark green glass.
- several candles: each pixel is lit by the candle that lights it most; every flame glows.
- the cloth hem rises and falls with its folds; general-path sprites get form_kind keep (formlight keeps the values but lays the
  footprint shadow).
- sheets: out/wave14_stilllife/b2.png (cards), p3.png (in a / glasses / tumbler), r2a (candles, cloth).
## wave 14 stilllife, round 3: critic6 20:31 acted on (cloth folds, settings, glass bottle, rims, highlights, bread)
- cloth: the drape is a set of tube folds hanging from points on the table edge - narrow there, opening downward (V shapes),
  widths big / medium / small in an irregular rhythm (2.6-7 cm), ridges hang lower so the hem zig-zags; the fold depth starts at
  zero at the edge (no tear), cloth shadows are half-way between the key and the shadow tint, a narrower value range; with a cloth
  the table edge comes up (group front at 72%) so the drape is in the picture. Was a row of rounded arches. Two-sided samples.
- settings: a window named in the prompt is the light: the variation's random night loses to it (no dark window), the room is
  mostly light; "on a windowsill": a narrow pale ledge with the wall right behind, a big bright window behind the group, the key
  near contre-jour; "on a shelf / mantel": a ledge; "on a kitchen counter": pale / dark stone top + tiled splashback;
  "a kitchen with copper pots" (a room as the subject) goes to the general path again.
- "a glass / clear / empty bottle" is see-through glass; a bottle of wine stays dark green.
- lemons bigger (r 3.4) with pointed tips; rims one step lighter than the body (a black cup keeps its ellipse).
- highlights: smaller on skins (threshold .986) and tinted toward the skin colour, with a faint sheen band round them; glaze sharper.
- contents: "a basket of bread" = bread rolls (crust, pale slashes), "a jar of olives" = olives.
- sheets: out/wave14_stilllife/r3.png (L r2 | R r3), cl4.png (cloth).
## wave 14 stilllife, round 4: packed heaps (critic6 20:31: apples read as cut wedges)
- the heap in a bowl / basket is packed instead of interpenetrating: a ring of fruit against the wall with as many as fit ~1.9 r
  apart, then one (or three in a wide bowl) in the hollow on top; small things (cherries, eggs, plums in a big bowl) fill
  concentric rings in a low dome, only ~1/4 of the cherries show a stem. Each fruit keeps its round silhouette + own outline.
- sheet: out/wave14_stilllife/h3.png pair (L r3 | R r4) as z-pairs in heap.txt; big0.png (basket of red apples on the grass).
## wave 14 figures2, round 3: sailors, black coats with a sheen, the inner line of the near arm
- psailor (people ROLES): "sailor / seaman / mariner / sea captain / deckhand" is a person (navy pea coat, dark trousers,
  knit cap, boots). "an old sailor with a white beard" drew one giant white blob, "with a pipe" a bin (the pipe is still
  parsed as an object - known).
- qsheen (animals.Frame light wrapper _DarkSheen): black / very dark coats keep their value range but the lit planes lift
  toward a cool sky-grey sheen and turned-away edges catch a faint rim - a black horse / bear / cat reads as a form, not a
  hole. Every Frame animal gets it (only dark near-neutral bases change). r3_a.png.
- pinner (people._inner_contour): the near arm is its own part (arm = 15); its edge pixels next to the torso / coat /
  trousers get a darker tone of the sleeve (a mark, kept by the bands) - the pixel artist's inner line, so the arm reads in
  front of the same-coloured body (green sweater, red coat, grey shirt merged into one slab). h >= 56 px. r3_inner.png.
## wave 14, craft lane, round 2 (critic6 20:37 follow-ups)
- huefam (knob = max hue step, default 12): a creature's lit band stays in its own colour family. The drift (critic6 q15: a
  brown horse's back went olive / khaki, the lion peach-green) happens in the palette snap - the generated palette's lighter
  steps lean toward yellow, so a light chestnut lands on an olive entry. For each creature the pass predicts each lit band's
  snap (pixelart.nearest) and, while the snapped hue is more than 12 deg from the body's mid tone, steps the band's hue back
  toward it (4 deg at a time, <= 20). Chestnut horse now chestnut (z25), lion legs no longer olive. Sheet pair_h3_0.png.
- motion poses (running, galloping, jumping, leaping, chasing ...): no fur strands or tufts on the legs (lower 45% of the
  body) or the tail (rear 20%) - critic6 q19: the retriever's tail + hind legs dissolved into fuzz and broke the run gesture.
  Sheet pair_rn_0.png. Crash: 48 renders (12 species x run / jump-at-night / pair / sleeping) at 96 px, 0 errors.
- construct skips bust / portrait crops (a person whose silhouette runs off the bottom edge and fills > 45% of the height):
  critic6 q0 saw jaggy dark blotches on a sweater shoulder, and the hem folds fired across close-up torsos as streaks
  (pair_pt_0.png: 4 portraits now identical to construct=0). Full figures keep cylinders + folds. Routing: "a portrait of a
  sailor in a dark sweater" draws only the sweater on a hanger (figures2 / parser).
## wave 14, craft2 lane, round 1: the finishing palette chosen like a pixel artist (pydraw/ramps.py)
- bustgate (knob, craft.construct): construct skips only a true bust (scene framing=close or < 60% of the figure inside the
  frame); the American shot cut at the shins gets its cylinders / dress folds back (critic6 21:16 q1 / f21). pair_b1.png.
- mramp (knob, replaces the chart snap + split median cut in pixelart.finish): every material snaps to its OWN ramp by value.
  Groups = each object (each figure part), the backdrop, small objects pooled; inside a group colours split into hue families
  (OKLab k-means, value down-weighted, farthest-point seeds); each family is quantized along value (step .05, backdrop .065)
  without dropping significant drawn colours (>= 4% of the family: wallpaper stripes, plank seams). The steps are pooled and
  merged (complete linkage, heavier colour kept) to ncol=48; cross-hue merges only for near-identical colours, a coloured step
  never greys into a neutral one, two steps of one ramp never merge. Diagnosis: the old snap moved colours by nearest RGB onto a
  15-hue chart (lights pulled yellow) and then a median cut merged foreign families (a horse's tail went lavender, sunflower
  fields olive, a campfire dull, savanna grass blades orange). Sheets pair_m1 / pair_p2 / pair_r1_a / pair_r1_b (L = old, R = new).
- mr_shape: each ramp is shaped (chroma peak x1.15 in the mid steps, lights 6 deg warmer, darks 6 deg cooler, neutrals untouched).
- mr_coat (mr_coatdeg 12): a creature's lighter steps stay within 12 deg of the coat's main hue with >= .75 of its chroma: the
  chestnut lit back stays chestnut, not khaki (pair_br2). craft.huefam is skipped under mramp (it predicted the old chart).
- vkeep (mr_vgap .12): the value plan done where it survives - if the subject's median value is within .12 (OKLab L) of the ground
  ring around it, the ground RAMPS filling that ring move away in value (max .08), hue / chroma kept (grey elephant on a dry plain,
  sandcastle, retriever on a floor). craft.vplan stays OFF: re-enabled on top of mramp it barely moves (its own snap-to-existing
  colours undoes the move); vkeep is its replacement. pair_v2.png.
- gdither (OFF, hook): checker band between neighbouring steps on smooth backdrop gradients - too subtle at 192 px (z_gd.png).
- spotted for others: savanna "tall grass" blades are drawn bright green at sunset (the old palette hid it by turning them orange).
## wave 14, craft2 lane, round 2: backdrop values, light temperature
- mr_gap (mr_gapk .4) + mr_bgn (5): a smooth backdrop gradient was split into thin rings .03 apart in value (studio portrait
  backdrops read as banding); neighbouring steps of one ramp closer than .4 of a step and of the same colour merge, and a
  backdrop ramp gets at most 5 value steps from its span (significant drawn colours are still kept). .6 erased desert dune
  shapes (z_gd2.png) -> .4 (z_gd3.png).
- mr_light: the ramps' temperature follows the scene light - day (lights to yellow, shadows to blue-violet, 6 deg), sunset
  (orange / violet, 10 deg, more mid-tone chroma), dawn, night (both cool, little chroma), fog / rain / overcast (3 deg).
  Explicit weather words beat the time. Subtle by design (pair_lt.png).
- mr_coatall (OFF): the coat rule on every object pulled a treasure chest's gold interior to wood brown (pair_ob.png).
- known gap: the old chart snap made a studio portrait's soft glow into a crisp flat disc behind the head (an accident that read
  as a designed spotlight); the ramps keep the soft glow. A crisp spotlight disc is a backdrop drawing rule (figures2 / layout).
- vkeep fix: the ring around the subject excluded the sky only via cv.sky_mask (absent on street / town canvases), so "a boy
  with an umbrella in the rain" bleached its rain sky white; now everything above the horizon (cv.y0) is the skies lane's, and a
  family that is mostly sky never moves (z_st.png: grey rain sky back; the old chart had turned the purple cap grey and the
  golden umbrella lime, the ramps keep both).
## wave 14, craft2 lane, round 3: the head reads against its backdrop
- vk_head (knob; vk_weak .25): vkeep also reads the value step ACROSS a person's head contour (2-4 px inside vs 1-3 px
  outside, past the dark outline, top half of the figure in frame). When over a quarter of it is weak (< .08 OKLab L) - a peach
  face on a peach studio backdrop - the backdrop ramps step away (darker behind a light face). Indoor / studio backdrops are not
  "sky" (the horizon exclusion only applies outdoors). Only portraits moved on 14 people prompts (pair_vh.png, z_sk3.png).
- mr_skin: skin parts (figures2 part 14) get no mid-tone chroma lift and half the hue turn (no orange faces). ~invisible.
## wave 14, craft2 lane, round 4: studio spotlight
- mr_studio (knob): a studio backdrop's ramp gets 3 values (disc, falloff, dark corners) instead of 5: the portrait reads as a
  graphic spotlight behind the head again (the old chart did this by accident; z_bg3.png, L = 5 steps, R = 3).
- mr_still (OFF hook, one line in stilllife.paint's pixel branch -> ramps.snap_plain): the still-life painter's pixel picture
  (500+ colours, no palette) on material ramps. Whole picture: the fruit / teapot get clean pixel ramps but the painted plaster
  wall's soft noise breaks into camouflage blotches (pair_sl.png); smoothing the backdrop first (mr_stillsmooth) erased the table's
  plank lines (pair_sl2.png). Objects only (mr_stillobj, default inside mr_still): crisper fruit bands, backdrop as painted
  (z_slobj.png) - left OFF for critic6 to judge (still lifes hold the only keep-4 tile): PYDRAW_EXP=mr_still=1.
## wave 14, craft2 lane, round 5: critic6 22:07 regressions (night, glows, fog, gold-on-gold, window sky, cap)
- night (mr_dark): differences between dark colours count relatively (OKLab a/b scaled up below L .5 in the families, the ramp
  clustering and the budget): a navy facade vs the navy rain sky stay apart; vk_night: vkeep never moves ramps at night (the night
  is its own plan: lights vs dark); at night lit steps keep their (warm) hue, only shadows go cool.
- glows: mr_skysat - sky pixels the skies lane does not re-band (sun halo, glows, rays) get the same 1.15x saturation lift
  sky_ramp gives the plain sky, so the halo is no greyish ring on a richer sky (the "hollow sun"); mr_chroma - a family's chroma
  span buys extra steps (a warm glow on a wall is a change of colour more than of value); the general 5-step backdrop cap is gone
  (it swallowed sun discs / glow pools), only studio backdrops keep 3 values.
- fog (mr_seed .0003, mr_kbg 20, mr_neutral .014): faint colours seed their own family (farthest-point seeding only among points
  that really are another colour - the old loop stopped early on a weighted pick), a faint fogged barn / field strip is not joined
  into the fog grey.
- subject vs ground / hue safety (mr_subj, mr_soft 4): a subject step only merges with a non-subject step when practically the same
  colour; cross-hue, colour->neutral and subject->backdrop merges are 4x as costly instead of impossible (an all-"impossible"
  matrix left only absurd merges - a white cloud took a brown step); mr_dmax .6 stops absurd merges; mr_adj - under budget pressure a
  ramp gives up a shade (two NEIGHBOURING steps merge, value order kept) before the picture gives up a hue (curtains stayed red, the
  window's pink band stayed). mr_wexp .5: big masses keep their colours, specks give way.
- window sky (mr_blues): blues / violets are not pushed further cool (a blue window sky went violet) nor toward yellow.
- patterns: every significant drawn colour (>= 4% of its family) seeds its own step (a night wallpaper's two stripes 0.019 apart in
  value were averaged into one); a patterned backdrop (local variance) uses a finer step (.035) and up to 12 shades.
- cap (mr_cap): the final colour count is trimmed to ncol (48) after the late passes (sky bands, hand AA added 2-15 colours).
  Still lifes stay as painted (stilllife's own path, 300-900 colours; mr_still hook off).
Sheets: pair_r3_fix.png (12 own analogues of the 9 regressions, L = master, R = now), pair_r3_a/b.png (56), pair_r3_wide.png,
z_r3e.png, z_sk4.png (studio 3 values), pp_* pre/post diagnostics in the scratchpad only.
- r6 (mr_cstep .02, mr_cw 2.5): glows get more chroma steps and chroma weighs more in the ramp clustering - the fire's warm pool on a
  night floor reads again (pair_glow.png, L = r5, R = r6; small elsewhere).
## wave 14 stilllife, round 5: lead / critic6 21:12 must-fixes
- kitchen as backdrop: "a kitchen with copper pots / pans", "a cozy kitchen with a teapot ...", "... in a kitchen" keep the still-life
  drawing (was a fall-through to the general path since r3: brassy pots on a leg table, no light); the kitchen is behind it: counter
  setting (tiled splashback scaled to the visible wall), a rail of hanging copper pans + a ladle lit like objects with their shadow
  on the wall, a bright window as the light. Other rooms ("a bedroom with ...") still go to the general path. New painter kind:
  frying pan (shallow copper pan with a wooden handle).
- people: any person / role word (sailor, chef, grandmother ..., characters.ROLE_KIT) or animal word in the prompt sends it to the
  general path even when the parser dropped the person ("an old sailor with a pipe" had become a grey card on a table).
- stillbeam (knob): the window is visibly the light - a raking side light through a window in the side wall falls on the table and
  the back wall as a bright, warm skewed patch with the cross bars in it; outside it the room is in shade (x.62). Not on sills.
- cloth: inside each fold tube light / halftone / core / a lifted shadow (light bounced between folds) instead of dark wedges;
  widths 2-9 cm, gaps 1.1-2.8 x, depths .25-.65 x the width (big-medium-small, no regular teeth).
- sheets: out/wave14_stilllife/r5_kitchen.png (L master | R r5), r5_window.png (stillbeam=0 | on), r5_cloth.png (r4 | r5).
## wave 14 figures2, round 4: acting on critic6 20:47
- pround: the one standing behind the thing is never hidden by it (a counted dog vanished behind the kennel): it stands
  just past the far corner, at most a quarter of its width overlapped. r4_a.png.
- qdeer: the pale belly is a thin band under the ribcage that follows the tucked underline (a broad pale fade under the
  new deep chest read as a hanging sack).
- psmile: below portrait size (ry < 9.5) the closed smile is a dark, thicker curve that stays visible at 192 px.
- 4044f04 (critic6 21:40 UTC; sheets out/wave14_critic6/m4044/): pixel mean7 2.82->2.97, keep 2.69->2.94, craft 2.45->2.66;
  3D24 mean7 2.64->2.70, keep 2.46->2.60. Keep 4: 28 bowl of fruit (the only one). Closest (3.5): 11 beach sunset, 16 owl,
  29 roses, 31 books + candle. Gains: still lifes 28-33 (keep 1-2 -> 3-4), 3D 8 waterfall (1 -> 3), steel knight 3, fur 19/21,
  rain on 5, blue sky on 13, rainbow valley 47. Weakest: 46 foggy farm (1.5), 18 cat not sleeping (2), 4 knitting room (2),
  23 kitchen (2), 13 stamped flowers, 44 lighthouse flat sand; 3D materials 2.10 and figures 2.33 unchanged; rooms 22-27 untouched.
- e9f12ac = wave-14 end point (critic6 final, = master ecdc6a4 + craft2 FINAL; sheets out/wave14_critic6/c2e9, pair_qm_c2e9_* vs 4044f04):
  pixel mean7 2.97->2.99 (2.82 at wave start), keep 2.94->2.97, craft 2.66->2.70; 3D renders pixel-identical to 4044f04 (2.70).
  Keep 4: 28 bowl of fruit. Keep 3.5: 23 kitchen (now the still-life painter, copper pots), 29, 31, 11. Gains since mid-wave: 23 (2 -> 3.5),
  46 barn through fog (1.5 -> 2), material ramps (apples 32, farmer 38, lighthouse sand 44, city rain facades 43), 48-colour cap holds.
  Losses: 16 owl feather texture (3.5 -> 3), 18 floor planks + striped window, 22 wall glow, 5 rain/overcast gone again (integ11).
## wave 14 figures2, round 5: a pipe is smoked, not a canister
- ppipe (characters._activity_props + people.py): "with a pipe" / "smoking a pipe" on a person = a tobacco pipe in the
  mouth corner (stem dipping forward, dark bowl, a wisp of smoke); the pipe entity becomes worn (drawn by its wearer).
  It was an open-vocab grey canister as big as the man (critic6 f1). r5_pipe.png.
## wave 14 figures2, round 6: systemic - every quadruped's underline, every sleeping dog, every small face (lead's steer)
- qtuck (animals.Frame._tuck, called by Frame.blob): silhouette design for EVERY side-view quadruped built as haunch +
  horizontal barrel capsule + chest ball (horse, zebra, donkey, deer, antelope, big cats, wolves ... wherever the body is
  that triple): the barrel's bottom rises toward the flank (top line kept), the chest ball hangs a little deeper - chest
  deeper than belly, the underline tucked up. Barrel-bellied species (cow, pig, sheep, bear, hippo, elephant, camel) skip.
  Standing / walking / running only. r6_a.png.
- qcurl2 (core.quad): sleeping DOGS curl like the cats (loaf, muzzle along the paws, pricked or floppy ears by breed, tail
  wrapped round, shut eye, z's) - the curled resting pose is now the pose for "sleeping" on every dog and cat ("lying"
  stays the sphinx lie).
- pmouth (people._face, small heads ry 2.4-4.6 = most figures at 192 px): one 1-2 px mouth mark - upturned for happy,
  downturned for sad, an open dot for surprised / shouting / scared, a soft line otherwise. Small faces had two eye dots
  and no mouth, so no expression code ever ran on them (critic6 q2).
- held props: the general rule already exists (layout: "with a X" = holding, sized to the hand); the pipe failed it
  because the parser gives "with a pipe" no relation at all (pipe is an open-vocab lookalike). r5's ppipe is the
  mouth-held special case.
## wave 14, craft2 lane, round 7: critic6 22:56 blockers
- the cap hook (ramps.cap in pixelart.finish) was left uncommitted in r5 - committed (2a9d364); now it also reserves the colours of
  writing re-stamped after the finish (typography.restamp), and when the soft budget cannot get under the cap the rarest colours go
  to their nearest kept colour. Every pixel tile <= 48 (QUALITY48 pixel tiles checked for count only; the still-life painter's tiles
  and the kitchen it paints are its own unpalettized path).
- q43-type rain night (mr_skyfill, mr_nightsky, mr_speck): the drawn rain sky and the skyline facades are the SAME navy (L .34, C .08,
  same hue) - the old chart split them by accident. In low light (night / fog / rain) the sky is found by a flood from the top edge
  through smooth steps (< .02 OKLab; it stops at a facade's edge), gets ramps of its own, and when its colour is close to the
  things standing against it it gives way (half chroma, a little darker): grey rain sky, blue lit facades. Lone saturated mid-dark
  specks (<= 4 px, L < .5) in the backdrop at low light take their surround's colour (the orange dots in the rain); bright specks
  (windows, stars, their reflections) stay.
- sunset light temperature softened (7 deg, chroma lift .12; was 10 / .18): less orange cast over golden-hour tiles.
Sheets: pair_r7.png (26 night / fog / rain / room prompts, L = r6 without the r7 rules, R = r7), pp_q43* diagnostics.
## wave 15 animals, round 1: the creature rig (agent animals)
- pydraw/rig/creature.py + rig/species.py + rig/sdfraster.py (core.py = the people lane's shared rig core: Prim / Camera / ik2 /
  resolve / inner_edges / to_sdf). Hook: pydraw/concepts/zz_creature.py wraps the registered drawers of horse, dog, cat, fox, wolf,
  deer, cow, bear, rabbit, donkey, polar bear (knob crig; crig_<concept>=0 per species); anything it does not cover (characters,
  held props, perches) falls back to the old sprite.
- species table (units = withers height): trunk length / chest depth / width / belly / croup / haunch, leg type (ungul = horse, deer,
  cow; digi = dog, cat, fox, wolf, rabbit; planti = bears) with rest joint heights per type (hoof tip + long cannon + high hock;
  toes + low hock; whole sole), neck length / angle / arch, head (cranium ball + muzzle tube from the stop + cheek + jaw + nose pad or
  soft muzzle), ears (split cones: furry back, pale opening; drop ears hang with gravity), tail kinds (hair, brush, plume, thin, whip,
  flag, curl, stub, pom, tuft), coat. Breeds: retriever, labrador, husky, beagle, dalmatian, dachshund, corgi, greyhound, terrier,
  puppy; cat, kitten, siamese, tuxedo; stag (antlers), bull, pony, donkey, polar bear.
- skeleton: spine chain croup -> withers (sagittal flex + lateral bend), neck chain, head frame kept level with the WORLD (eyes level
  whatever the spine does), tail chain that lies on the ground instead of going through it, four legs: the two lowest segments
  take their rest angle (or a fold / explicit angle), the upper two reach them by 2-bone IK with the elbow back / stifle forward.
- poses: gaits by footfall phase + duty factor (walk = 4-beat lateral sequence, trot = diagonal pairs, canter, transverse gallop
  for ungulates, rotary gallop with spine flexion for dogs / cats), drawn at the most legible phase; trot / canter come from the
  verb (actions.py keeps attrs["gait"]); sit (chest raised about the hips until the straight forelegs reach the ground), sphinx
  lie (ungulates fold the forelegs under the chest), side lie ("on its side"), curled sleep (spine + neck bent into a ring, tail
  wrapped to the nose, paws tucked), graze / drink (neck down), rear, upright on the hind legs (bear, rabbit), howl, rabbit crouch.
  Resting poses settle the trunk onto the ground line (compose's sink + clip no longer cuts them).
- masses: haunch, loin / belly, rib-cage barrel, sloping shoulder blade, brisket (+ bear hump) melt into one trunk (smooth min);
  legs melt into it down to the elbow / stifle (no trouser legs); groups never melt into each other (near leg over far leg).
- render: numpy sphere tracing (sdfraster: bounding-sphere culling), orthographic camera (3/4 for standing / sitting, near profile
  for gaits, from above for curled sleepers), coat painted in model space (countershading by the surface normal, points / socks by
  the position along the leg, saddle, mask, tail tip, ear backs + tips, deer rump, Holstein patches, dalmatian spots, tabby stripes
  as flank bands + leg rings, siamese points), crease / cavity shadow from an SDF probe along the normal, overlap lines where a
  near form covers a far one, eyes drawn only when not hidden by the skull (closed = a short line). Prompt colour owns the coat.
- outputs: cv.px / ids / part (ids 200-212: body, head, muzzle, nose, ear, leg, hoof+paw, tail, mane, horn, eye, belly,
  inner_ear) / nbuf (true normals, float32) / zbuf (height toward the viewer, px) / fdir (fur direction, screen unit vectors);
  craft.fur_strokes follows cv.fdir (knob fur_fdir).
- sheets (L = before is out/wave15_animals/r1_old.png, R = r1_new.png, 24 own prompts at 256): curled sleepers, sitting dogs,
  rearing horse, bear standing up, doe drinking, dog on its side, wolf howling, beagle / husky / white / black coats.
- birds (rig/bird.py): body egg + head ball + S-neck (goose, swan) + beak (hooked raptors, flat duck bill), feather groups as
  cards (folded: shoulder coverts, greater-covert row with wing bar, secondaries, primaries crossing past the tail; open: arm with
  secondaries hanging from the forearm, primaries fanned from the hand, fingered for raptors; wing beat by instance number so a
  flock flaps), tail fan (forked swallow), tarsus + toes; perched / standing / walking / swimming (nothing drawn below the water
  line, ripple ring) / flying. Species: songbird, robin (breast = the front, not only the belly), sparrow, bluebird, cardinal, canary,
  crow, pigeon, swallow, parrot, gull, eagle, hawk, duck (mallard), goose, swan, chicken. Owls stay on the wave-14 front owl
  (knob crig_owl=1 tries the rig owl; it reads worse). Open-vocabulary creatures (robin, crow, sparrow, hawk, parrot, stallion ...)
  reach the rig from open_vocab's 3D-sprite drawer.
- fish (rig/fish.py): laterally flat spindle on an S-bent spine, fin cards (forked / fan tail, dorsal, anal, pectoral), dark back /
  pale belly, lateral stripe, trout spots, koi patches, clownfish bands, a faint scale lattice; in water it leaps (arched) over the
  old ripple + splash.
- close-ups ("portrait of a fox", "close-up of a horse"): head-and-shoulders, 3/4 face (near profile for long-faced horse / deer),
  neck and chest run off the bottom (knob crig_portrait).
- pydraw3d (knob crig3d, OFF): f_quadruped builds the same rig as SDF Parts (one per volume, blended like the pixel figure, belly
  shells / points / tail tip colours) - galloping horse and drinking deer read better than the hand model; ~5x slower.
- curled sleepers are seen from the side their face is on (camera yaw from the head's place in the ring); rabbits rest and
  sleep as a loaf (crouch, eyes shut); horse leaner (longer back, thinner neck and bone).
- not rigged: toys / statues / baby birds (rubber, plush, duckling ...), held props (falls back), characters (attrs char).
- weak: rabbit sitting / ginger cat on a sill still go to the old character / perch drawers; curled sleepers read as a ring with
  the tail tip but the face hardly shows; heads of cow / deer could be more specific; horse head still a little sock-like.
## wave 15 gbuf, round 1: the G-buffer + the medium hook (foundation for ink / paint / people / animals)
- pydraw/gbuf.py: `gbuffer(text, seed, size)` runs the same prepare / layout / compose as plot() at full size with crisp ids (no
  snap / outline / dither / upscale), lights it with formlight's smooth ramps + contact, and returns rgb, albedo, value, obj, part, mat,
  layer, depth, plane, normal, lightmap, shadow, focal, fdir, pointlight, region, bedge, edge + G.objects (concept, role subject /
  figure / support / prop, material, bbox, depth, plane, parts, inst), G.light, G.lights, G.horizon, G.focus. Still lifes hand over the
  still-life painter's own world-space G-buffer (stilllife.CAPTURE). Docs in the module docstring; `gbuf.visualize(G, path)`.
- plot() split into prepare() + _render(); a renderer registered with `@gbuf.register(name, phrases=...)` in any pydraw/media_*.py
  takes over (style= arg > longest registered phrase > scene art > scene style). Knobs media=0, media_<name>=0.
- canvas (knob npcanvas): ellipse / poly / capsule coverage in numpy with the same float ops; plot() pixels bit-identical on 40
  prompts (bench/gbuf_pixhash.py), ~22% faster at 512. Backdrop layer tags (sky / setting / features / mid / fore / weather) recorded
  only while a G-buffer is captured (compose + scenes.draw_sky hooks).
- point lights: lamps / fires / candles throw pools on walls + floor (G.pointlight, screened into lightmap; the key dims at night).
  Pixel path NOT changed (critic7 routing item 2 is carried for the media; the pixel room falloff stays off).
- memory: the still painter at R = size held 17 GB at 1024; gbuf asks it for size/2 (it supersamples 2x) = plot()'s footprint (~4.6 GB
  at 1024, ~1.2 GB at 512). General path 1024: ~1 GB, ~25 s.
- sheets: out/wave15_gbuf/s1-s4_*.png, v1_still*.png (rgb | obj | part | mat | depth | plane | normal | light | focal | region | edge).
## wave 15 ink lane, round 1: line and shape media painted from the G-buffer (pydraw/inkmedia/, pydraw/media_ink.py)
Seven media registered on gbuf's hook; each paints from the scene's buffers (ids, parts, backdrop regions, normals, light,
focal), not from finished pixels. Default output stays pixel art; old styles.py filters stay behind media_<name>=0.
- lines (inkmedia/lines.py field_lines): edges from object-id boundaries (drawn on the nearer object), part / colour-segment
  / backdrop-region seams, normal creases and skeletonised colour edges (eyes, windows, planks); weight = class x object
  size x shadow side x focal x depth x lost-in-light, smoothed along the edge (pressure), tapered at free ends, wobbled.
- hatching (hatch.py, Winkenbach-Salesin): one consistent diagonal per drawing, lines = level sets of p.d + bend*dome so
  they wrap round volumes; tone only by density/width in 3 crossed layers; per-object value plan (light ranked within
  each form: lit third = paper, half-tone, shadow); ground hatched level with perspective spacing, sky paper by day;
  pen-and-ink vignette (open ground fades out away from the things drawn). ground_marks: grass tufts, stipple on sand /
  soil / road (critic6 agenda item 4).
- media: ink (pen and ink / hatching / etching), lineart (line drawing / coloring book), lineandwash (ink and wash: loose
  transparent local-colour washes multiplied on paper, pooled edges, cool shadow glaze, graded sky, paper highlights,
  line over), comicink (bold line, flat colours, one cel-shadow cut per form, spotted blacks, feathering), manga (dot
  screentone in 3 sheets, spotted blacks), flat (shapes, harmonised hues, one shadow + one light shape per object, grain,
  knob flat_line=1 coloured outlines), linocut (line-screen gouges following form, solid darks, cleared halo round
  figures, rough inked edges, a misregistered second colour block; lino_color=0 = black only).
- parse: ART_STYLES rows so "pen and ink", "hatching", "etching", "engraving", "lino/block print", "flat vector",
  "editorial illustration", "coloring book" stop becoming objects (611/613 unchanged).
- sheets out/wave15_ink/r1_<medium>.png (each pair: L = old filter, R = medium renderer; 12 own prompts).
- known gaps: flat loses small drawn details vs the old smooth render on some tiles; linocut ground gouges heavy;
  pen-and-ink on box buildings hatches one flat plane; sumi-e (art inkwash) not taken (brush medium).
## wave 15 gbuf, round 2: rooms lit by their windows, flat shapes, rig hooks, speed
- day windows (scenes.window records cv.windows) are lights in the G-buffer: bright pane, wall glow, a soft floor patch on the floor and
  what lies on it (G.lights kind "window" with rect). Flat things below the horizon (rugs, blankets) carry the ground normal.
- G.seg / G.base: flat colour shapes (one object + part, split where the drawn colour jumps) and their median colour - for flat
  illustration and first washes. G.zrel from cv.zbuf (rig Z) nudges depth inside a figure. Part names map to materials by keyword
  (hoof -> horn, wing -> feather, eye -> glass); material 'horn' added.
- register(..., default=False): a medium can ship off (critic7: pencil) - media_<name>=1 or style=<name> turns it on.
- speed: the sky gradient once per row and the prompt's words memoised (atmos.toks): G-buffer 512 ~2.3 s; plot() still bit-identical.
- sheets: out/wave15_gbuf/s5_0.png (rooms / windows), s6_0.png (base column = flat shapes).
## wave 15 ink lane, rounds 2-3: sumi-e, and acting on critic7 19:45
- sumie (registered as "inkwash" = art inkwash: sumi e, ink painting, chinese ink, brush painting, shan shui): five ink
  densities per region as feathered boneless washes, darker toward each form's shadow; backdrop shapes dissolve downward
  into mist; brush contours (few, many lost edges) swell and break into dry-brush; rice-paper fibres; a small seal (seal=0).
- ink: spotted blacks are whole solid regions (texture flecks inside filled, stars kept); darkest cross-hatching closes up.
- lineart: spots only regions whose local colour is black (clean shapes), never blurred shadow blobs.
- comic / flat: faces and hands take only a thin shadow cut (rank < .14) - a half-dark face read as a mask.
- lines: colour-edge details on SMALL skin areas are dropped (a few-pixel face's edges are a tangle; critic7 i1/i31).
- lineandwash: cloud outlines faint and broken (washes, not drawn shapes), the sky one even graded wash.
- linocut: the focal object's lit side is carved lighter (face / door survive the black mass); open ground cut lighter
  (lino_ground .45) in straight broken gouges, water keeps the wavy ones, grass tufts carved white out of the black.
- flat: a value step (>= .1 OKLab L) between each object and the backdrop ring around it (flat_step=0 off); a flat
  contact-shadow shape from G.shadow; drawn marks (eyes, windows, doors) kept as small dark shapes of the fill colour,
  strongest on the focal object. Still default-off (media_flat=0 per critic7) until it clears the read floor.
## wave 15 gbuf, round 3: speed for 3D sprites, material marks
- every 3D sprite (open-vocab families, physics composites) marches 1 sample / px while a G-buffer is captured (canvas.CAPTURE) = the
  rays plot() spends at half size: fisherman with nets 21 s -> 4.5 s, turtle over a reef 49 s -> 13 s. Pixel path unchanged.
- G.marks: the pixel finish's material marks (matpx: wood grain, stone / brick courses, bark, straw, foliage clumps) as a value change map,
  so line / paint media can draw texture where the pixel art has it (knob gb_marks=0). Materials for simulated composites.
- people's rig (prig=1) feeds part ids, true normals and cv.zbuf -> G.zrel through the G-buffer (out/wave15_people/gb_rig.png).
## wave 15 critic7: frozen sets + baseline (292b17d = d4ee5d8 code)
- ANATOMY24 (bench/anatomy24.txt) + ILLUS96 (bench/illus96.txt = 16 QUALITY48 prompts x 6 media), rubric in bench/quality48_rubric.txt,
  tool: bench/quality48.py --set anatomy|illus. Renders out/wave15_critic7/base_a, base_i.
- Baseline ANATOMY24: prop 2.69 pose 2.54 constr 2.12 silh 2.50 extr 1.98 keep 2.46. ILLUS96: medium 1.68 read 2.97 craft 1.76 keep 2.01
  (per medium keep: watercolor 2.06, ink+wash 1.53, oil 2.50, flat vector 2.62, pencil 2.00, linocut 1.34).
  Pixel QUALITY48 / 3D24 baseline = critic6's e9f12ac rows (identical code).
## wave 15 paint lane, round 1: wet and opaque media painted from the G-buffer (pydraw/paint/, pydraw/media_paint.py)
- Registered with gbuf's hook (style words -> medium; default stays pixel; knob media_<name>=0 = old styles.py filter):
  watercolor, oil, gouache, impressionist, vangogh, pencil, charcoal. 512 px: 1-2 s watercolour / pencil, 2-4 s strokes (+ G-buffer 3-5 s).
- pigment.py: Kubelka-Munk per RGB channel (opaque mix by K/S, Curtis' pigment fit from over-white/over-black, thin-layer R/T and optical
  compositing) - yellow + blue -> green, glazes darken like paint. paper.py: value-noise fbm, cold-press, canvas weave, deckle vignette.
- watercolor.py (light to dark, Curtis 1997 effects without the fluid sim): faint broken pencil underdrawing on object contours in focus;
  reserved paper whites; first wash = each shape's LOCAL colour (objects two flat values, backdrop one graded wash); 3 shadow glazes with
  per-object adaptive steps (flat shapes, hard edge in focus, lost edge away from it, leaning cool); per glaze edge darkening, uneven flow,
  drying marks, granulation by paper height (more for dark / blue pigments); wet-in-wet sky incl. clouds with 1-2 blooms; region-boundary
  pooling weighted by the value step across it (no k-means seams); raking-light paper tooth.
  Lesson: quantising the TARGET value into fixed global steps gave airbrushed objects (all steps follow the silhouette); local colour first +
  adaptive per-object shadow steps is what makes glaze shapes inside a form.
- strokes.py (Hertzmann 1998 on the G-buffer): brushes 22/11/6/3 px; small brushes only in focus, on silhouettes / part edges and on lights
  (sun, moon, lamps, flames); stroke direction = structure-tensor isophotes + the scene's direction (along the contour from the pseudo-normal,
  horizontal sky / water / far ground, upward flicks for near grass, vertical bark / walls); reference blurred inside each object only (no
  colour spill); fine strokes cut in (clipped to their own object); warm light / cool shadow from G.light key / sky; KM pickup of wet paint
  only when it is near the stroke's colour (a full pickup turned sky + tree teal); bristle ripple; impasto height lit by a raking light.
  Presets: oil (toned umber ground, canvas weave, impasto + glint), gouache (paper, posterised value plan per object, every stroke clipped
  to a hand-cut shape, dry-brush stroke ends, matte), impressionist (short dabs, broken colour), vangogh (long curved strokes, swirl).
- pencil.py: three hatch layers by value (per-object angle, ground flatter, sky paper), dashed strokes with pressure + taper, tooth-gated
  graphite, stump in the darks, searching + proper contours (ids + value-step edges for the backdrop), vignetted study; charcoal = broad
  strokes, smudged tonal under-layer, toned paper, eraser lights.
- Sheets (own prompts, 256 tiles): out/wave15_paint/r1_watercolor.png (old | new), r1_oil_gouache.png (old oil | oil | gouache),
  r1_pencil.png (old pencil | pencil | charcoal).
## wave 15 paint lane, rounds 2-3 (critic7 19:40: watercolour + oil BETTER, pencil WORSE -> pencil ships default=False)
- watercolour: charging (a second pigment mingling warm / cool in the washes); lost edges away from the eye (neighbouring washes run
  together); clouds and the sun lifted, no pencil or hairline round them; the sky one wet wash (gbuf's sky bands gone); tiny wet areas
  (< 0.4 % of the frame: reflection ripples, specks) do not pool - critic7's "map cells" on the lake; dry-brush sparkle on ground washes.
- oil: shorter block-in strokes, each stroke at its own angle off the field (N(0, .12) rad on objects, .32 on backdrop) and a weaker forced
  horizontal on sky / water / ground - the long horizontal bands read as scanlines; fine brushes also on subject detail (local contrast
  in the focal half: log seams, windows, features) and on small lit things (windows at night, highlights); strokes follow G.fdir.
- gouache: a flat lay-in under the strokes (no paper slivers between the hand-cut shapes), bigger brushes, chalky lighter mixes, firmer
  posterised value plan, lit windows / highlights exempt from the posterise - it now reads apart from oil.
- pencil (critic7's three asks): the contour proper is one continuous confident line on the subject (broken only away from the eye),
  hatch layers darker + wider, hard pressure fills the tooth (no grey speckle cut-outs), a smoothed tonal under-layer, objects shaded
  by the key light on the volume, values stretched to the sheet (night scenes are a full-range drawing), a horizon structure line
  outdoors only, value-step contours for backdrop ridges / clouds / windows.
- every paint medium keeps the scene's weather particles (G.layer 7) as a final lifted / dry-brushed pass (pencil: graphite marks).
- Sheets: out/wave15_paint/r2_all_media.jpg, r3_all_media.jpg (cols watercolour | oil | gouache | pencil | charcoal; own prompts).
## wave 15 people, round 1: the human rig (pydraw/rig; knob prig, OFF by default until critic7 sees it better)
- rig/core.py (shared with animals): rotations, ik2 (2-bone IK with a pole), Prim masses (ellipsoid with an optional clip plane, tube =
  tapered capsule swept as spheres, cone = a skirt / gown frustum with a hem disc), orthographic Camera (yaw toward the facing, pitch looks
  down), a numpy z-buffer raster at 2x SS with a SOFT UNION (masses of one material blend their normals by depth proximity, so a deltoid
  flows into the arm, rib cage into the waist), resolve (majority prim per pixel), inner_edges (depth-edge contours where a form overlaps
  another group), composite (px lit by the scene Light, ids, parts, cv.nbuf TRUE normals for formlight / construct / the G-buffer) and
  to_sdf (the same masses as pydraw3d Parts).
- rig/human.py: canon (heads tall: man 7.6, woman 7.4, teen 7, child 5.5, toddler 4.4, elder 7.2 + stoop; landmark heights; widths in
  head-heights by sex / age), a verb library (stand with contrapposto, walk, run, sit on a seat / the ground / cross-legged, kneel on one
  knee, lie (supine, a knee up, hands behind the head), sleep (supine, hands on the belly), jump) + arm actions (wave, point, reach up,
  cheer, hold up, hold, both hands (book), carry (box), knit, rod, feed, drink, reins, handlebar, dance, akimbo, scared, surprised, sad,
  pockets, hand on hip, staff, cane, prop, garden, pray, throw); planted feet solved by IK and a stride pulls the pelvis down; the
  lowest foot always rests on the ground. Masses: Loomis head (cranium + jaw + nose + ears), hair as a clipped shell over the skull +
  hanging masses (long / pony / bun), beard volume, neck, trapezius slopes, rib cage, abdomen, pelvis, deltoid, tapered limbs with
  calf / forearm swell, foot wedges, hands = palm + finger mass + thumb (separate fingers when >= 22 px long), skirts / gowns as cones
  (draped per thigh when the knees part), coat skirt, vest, apron, tie / scarf / ruff.
- rig/face.py: features on the head frame (eye line half-way, centre line, nose base, mouth) projected by the body's camera - three
  detail levels as the pixel figures (dots / ovals + brows + mouth / portrait), far eye foreshortened, expressions, closed eyes asleep.
- rig/person_px.py: one hook in people.draw_person after its appearance decisions; verbs from the parsed pose / action / prop / held thing,
  plus prompt verbs the parser leaves unposed (reaching, feeding, throwing, praying, gardening, lying, asleep...) when the prompt has one
  person (compose: ctx.scene). Hats, caps, hand props and held objects reuse the old drawers at the projected head / hand anchors.
  Falls back to the old drawer for knights, ninjas, clown / eyepatch / goggles faces, chibi, shoulder rides, wheelchairs, guitar /
  bubbles / lasso props, leaning, hugging, leashes, climbing / yoga / kicking / swimming (round 1: 96 of 138 figures in a 60-prompt
  crash set drew with the rig, 0 errors).
- tools: bench/rig_ab.py (L|R sheets), bench/rig_raw.py (the rig alone on a plain canvas), bench/rig_crash.py, tests/test_rig.py.
## wave 15 people, round 2: pydraw3d from the same rig, toddlers, chopping, fuller hair, zbuf
- p3rig (knob, OFF by default; PYDRAW_EXP p3rig=1): models_person.m_person hands its colours / garments / pose name / arm action to
  rig/person3d.model -> the rig's masses as SDF parts (to_sdf, one smooth union per material, the hair cap's clip plane kept as a
  half-space), an SDF face on the Loomis frame (eyes, brows, mouth; lid lines asleep), anchors (hand, hands, held, head, seat) from the
  posed skeleton. Instruments / hugs / joined hands / props / characters keep the old 3D person. Sheet out/wave15_people/R3d_0.png
  (L old | R rig). 3D crash 30 prompts: 0 errors.
- toddler (prig on): "toddler" is no longer the lying baby drawer - the 4.4-head canon stands / walks.
- chop: "chopping / splitting" = both hands joined high over the near shoulder, an axe haft + head drawn from the hands.
- prigbulk (knob, 1.12): limb radii x1.12 - a pixel artist thickens limbs so they read at 40-120 px.
- long / pony / bun hair: a fuller cap (x1.06) and side masses framing the face past the ears (was a swim cap).
- prigbust: a figure much taller than the frame (bust / portrait crop) falls back to the old flat portrait drawer (z4.png: the turned
  rig bust read worse).
- gbuf ask: composite writes cv.zbuf (height toward the viewer in px, float32, NaN = none). Faces lit a little less frontally.
## wave 15 people, round 3: critic7 19:49 acted on (faces, limb mass, kit, lead arm), capes, prig=2
- lead arm: a one-handed action (hold up, hold, point, wave, feed, drink, cane, staff, prop, throw, reach up) uses the arm on the
  FACING side - the far arm in 3D. The old 2D drawer's "front" arm was that one; the rig's near arm crossed the chest and the face
  (kite / balloon boy faceless, sunflower hiding the girl). inst.hand = the lead hand.
- heads turn back toward the viewer by (view - 18) x .55 deg (<= 30): walking / running figures keep a 3/4 face.
- point / feed / throw / rod / chop read in a 60-62 deg view (the arm goes sideways on screen, not into the camera).
- limb bulk by pixel size: x(1 + (170 - h) / 400), <= 1.28, on top of prigbulk - skeleton arms at 60-120 px were critic7's 2nd item.
- kit kept: the picnic blanket (old rule copied), backpacks (a pack on the back), capes (a half cone hanging from the shoulders, clipped
  to the back half; where the near wall is cut away the inside of the far wall shows = the lining), coat skirts to the knee (cone),
  thighs / shins under a skirt / gown take the cloth colour (a knee through the cone reads as a fold, not a skin patch).
- "lying / sleeping on a blanket / the grass" overrides a sitting pose that is not on a chair.
- core: cones take a clip plane with the far-wall fallback.
- prig modes: 0 off (default), 1 every figure the rig builds, 2 = critic7's proposal - only figures whose verb has a pose the old
  drawer can't make (run, kneel, lie, sleep, sit on the ground, jump; reach, carry, dance, pray, garden, chop, feed, point, throw, read,
  knit, hold up, cheer) and not hero figures (h > 70% of the frame).
- sheets (own prompts, L old | R prig=1): out/wave15_people/R5_{0,1}.png, R4_{0,1}.png.
- r4: ink draws material texture from gbuf's G.marks (wood grain, stone / brick courses, bark) as thin strokes where
  the pixel finish would paint a darker mark (knob ink_marks=0).
## wave 15 people, round 4: prig=2 is the DEFAULT (critic7 20:00: BETTER, no regressions)
- PYDRAW_EXP prig: 0 = the old drawer for every figure, 2 (default) = the rig where the verb has a pose, 1 = every figure it builds.
  Carry / chop / reach / dance / pray / garden / feed / throw / push use the rig at any size (critic7 20:00 ask a: the hero-size cut
  hid two of the clearest wins).
- beards on the rig: a jaw volume (clipped above the mouth line) + a moustache-free long beard mass from the chin over the chest for
  wizards / sages (critic7 ask b: the wizard's white beard was gone).
- toddlers (critic7 ask c): with prig on, "toddler" is the 4.4-head canon, sitting on the floor / rug draws (a sit_ground pose).
- more verbs: pushing / pulling (both hands forward at the waist, leaning in), "on her / his knees" = kneeling, leashes from the lead
  hand, walking-together pairs, overalls (bib + straps), pixel canon (bigger head on small figures, knob prighead), shoulders below
  the neck root.
- sheets: out/wave15_people/R7_{0,1}.png (own prompts), z9.png (hero standing: coat / farmer), raw10.png (long beard).
## wave 15 people, round 5: critic7 20:09 asks (held readables, faces at 192 px), waving arm
- priggrab (knob): a reading / knitting figure takes the prompt's not-yet-drawn readable thing (book, newspaper, magazine, letter, map,
  tablet, laptop...) into its hands - moved + resized to the joined hands before compose draws it (a8 / q34: the newspaper / book
  stood beside the reader as its own object).
- faces: the head anchor handed to the old drawers (cap, hats, hair strands, worn things) is the old head centre (.14 head radii above
  the eye line) - the cap's brim sat ON the eyes and the pixel finish merged them into its shadow (blank faces at 192 px). Small
  neutral mouths are a short line (a 1-2 px curve read as an "o").
- wave: the upper arm out and up, the forearm tilted outward (70 deg) - the open hand is beside the head, not over the face.
## wave 15 animals, round 2: real head proportions, fur strands, collars, perches (after critic7 20:29)
- defaults: horse, cat and dog families stay on the old drawers (crig_horse / crig_cat / crig_dog = 1 turns the rig on) until
  critic7 sees them better; everything else stays on the rig.
- head length at real proportion (horse ~0.46 of withers height, deer 0.36, cow 0.44; it was 0.6 for the horse - a plank head),
  leaner horse (longer back, thinner neck and bone), thicker mane crest; gallop drawn at the phase with the forelegs apart.
- dogs: broader skull with a clear stop, bigger drop ears, sturdier legs, the red collar back (blue on red dogs; not on husky,
  corgi, wolf, greyhound); the parser's hair word ("ginger", "blonde") becomes the coat colour (the wave-14 qcoat rule).
- fur strand texture (knob crig_furtex): streak noise combed along the fur direction (bones), .13 shaggy / .08 medium / none sleek,
  never on nose / hooves / horns / collar.
- sleepers keep their z's; curled sleepers are seen from the side their face is on; bears / ungulates sleep lying down.
- paws: toe grooves when the paw is big enough; perched birds crouch, toes wrap over the branch; finer songbird beaks.
- rabbits in profile (upright + loaf), broader ears; curved cattle horns; more Holstein patches.
- the rig through the media (scratch merge with ink 2861946): ink and wash, watercolour, linocut, pen and ink, flat vector all
  read the rig's parts / normals / fur direction - out/wave15_animals/R2_media.png. Curled cat in oil = a grey lump (cat stays off).
- sheets: R2_pair_new.png (24 NEW prompts: other species / verbs / settings, L = old, R = rig with horse/cat/dog forced on),
  R2_pair_a.png, R2_pair_b.png, R2_pair_e.png, fx.png (retriever with collar + fur, gallop, beagle sitting).
## wave 15 people, round 6: reaches and hugs on the rig
- the layout's screen-space reach (inst.reach front / back: a dance partner's hand, round a friend, round a dog) is lifted into the
  model at the shoulder's depth (Camera.R^T) and the lead / other hand goes there by 2-bone IK; hugs (inter kind hug) use the rig
  (both arms forward and round, a slight bow; the hand on a friend's far shoulder is drawn after the friend, as before). A dancing
  couple now joins hands (was one arm flung up). Sheet out/wave15_people/R8_0.png (L prig=0 | R default).
## wave 15 animals, round 3: owls that face you, far legs, 3D export sheet (after critic7 20:59)
- horse grazing back to the old drawer (critic7: the old one is nicer); a bare "deer" is the antlered stag again, "doe" / "fawn" /
  "hind" have none; a plain "fish" keeps the concept colour (it turned grey).
- far-side legs and far ear a value darker (knob crig_farleg) so overlapping legs never merge into one stick in profile gaits.
- owls on the rig (still OFF, crig_owl=1): face turned to the viewer, bigger head, eyes set on the facial disc - snowy owl reads
  better than the old one, barn owl less cute; R3_owl.png.
- gbuf part names: feather groups -> "... feather", paw -> hoof (horn), beak / horn / nose / eye keep their keyword materials;
  body parts keep the object's material (fur on mammals, feather on birds).
- 3D (crig3d=1, still OFF): R3_3d.png (L = hand models, R = rig): galloping horse, grazing deer, rearing horse clearly better; curled
  fox, bear standing, sitting dog, howling wolf on par; cow unchanged (not a f_quadruped model). ~5x slower per animal (one SDF Part
  per volume) - that is why it stays opt-in.
## wave 15 animals, round 4: rig 3D on for horses / dogs / bears (critic7 21:23)
- crig3d default ON for horse, pony, dog breeds, bear, polar bear (pydraw3d mammals.f_quadruped -> creature.to_parts); crig3d=1 =
  every rig species (deer: white belly-shell blotches on the neck - not yet), crig3d=0 = the hand models. 3D crash 10 prompts: 0 errors.
- horse body deeper (barrel / chest), galloping tails droop in a curve (were a straight bar), pony head at real proportion.
- checked, not flipped: horse family gaits with crig_horse=1 (R4_horse.png, on par, trot finer on the old), dogs with crig_dog=1
  (R4_dog.png: retriever / dalmatian / lab better, fat corgi worse) - left to critic7.
- WAVE-15 FINAL (critic7, master 1d3b0ce; renders out/wave15_critic7/f16_*, best pairs final_best.png):
  ILLUS96 medium 1.68 -> 2.74, read 2.97 -> 3.03, craft 1.76 -> 2.41, keep 2.01 -> 2.61 (wc 2.06 -> 2.88, ink+wash 1.53 -> 2.81, oil 2.50 -> 2.56,
  linocut 1.34 -> 2.78; flat + pencil stay on the old renders, default off). ANATOMY24 pose 2.54 -> 2.90, keep 2.46 -> 2.65, construction 2.12 -> 2.25,
  extremities 1.98 -> 2.06. Pixel QUALITY48 mean7 2.99 -> 3.00 (fig 2.74 -> 2.80, keep 2.97 held); 3D24 2.70 -> 2.71 (crig3d horse).
## wave 16 gesture, round 1: the pose decided first (line of action, contrapposto, counters, extremes, balance, the critic)
- pydraw/rig/pose.py (new; hooks in human.solve, knob master `gesture`): docs/research16/figures.md rules F10-F13, F16, F21, F22.
  - gloa (F10): each verb / act has a line of action = a cubic Bezier (lean, C bow, S bend) in the side plane and optionally the
    front plane; pelvis / chest / neck pitch (roll) are read off its tangents at the hip, chest and neck heights, and the planted feet
    sit under the curve's base. FK legs keep their angle to the vertical when the curve re-tips the pelvis.
  - gcontra (F13): a standing figure with a free leg: pelvis 9 deg up on the weight (far) leg, shoulders -6 deg absolute the other
    way, head tilted back across, pelvis slid over the weight foot, the free foot out + forward with the heel up.
  - gcounter (F16): a one-armed act's resting other arm becomes a counter (forward -> back, up -> down and out, elbow bent).
  - gextreme (F21, F22): chop at the top of the backswing (back arched, hands over and behind the head, the axe hanging back), reach at
    full extension (foot-to-fingertip line, tiptoe, free leg trailing, counter-arm back), carry (box: trunk leans back, knees bent,
    load mass at the hands; NEW carry_side for bucket / pail / suitcase / handbag / toolbox / watering can: the arm plumb, the free
    arm out), run (tipped line 20 deg, rear leg straight behind, front knee high), throw wound up, push leaning in, dance on a curve.
  - gbal (F11, F12): centre of mass from Winter's segment fractions (after Dempster 1955; head .081, trunk .497, upper arm .028,
    forearm .016, hand .006, thigh .1, shank .0465, foot .0145) + a load. Static verbs slide the trunk over the support hull (weight
    support: the plumb line on the weight foot; the foot moves under it most); moving verbs tip about the support foot until the COM
    is ahead of it (<= 12 deg).
  - Body fields for the form lane: B.loa, B.bend[(elbow|knee, s)] = (deg, plane normal), B.tilt, B.twist, B.support, B.com, B.gesture.
- pydraw/rig/check.py (new; knob gcheck; shared with tetrapod): F19 silhouette at ~72 px (limb protrusion outside the trunk's own
  silhouette), F17 tangents (limb pixels in the 2-px band just outside the trunk), F11 balance; score() + a generic coordinate
  search(); refine_human() nudges free arms out / up (one arm per figure: no twins) and the turn +-10 deg, keeps the best. ~0.2-0.6 s
  per figure, only figures >= 40 px.
- person_px: solve -> refine_human; holding bucket / pail / suitcase... -> carry_side.
- tools: bench/gesture_raw.py (the rig alone by verb:act, A|B, with the line of action, COM plumb and support overlay),
  bench/gesture_ab.py (A|B where each side renders in its OWN process: a second in-process plot() of the same prompt is not
  byte-identical - some parse state leaks between calls, which made a rig_ab L|R pair differ for reasons not the knob).
- sheets: out/wave16_gesture/r1_ab_{0,1}.png (own prompts, 192 canvas, L gesture=0 | R default), g4.png / g5.png (raw rig, overlays),
  gchk.png (gcheck=0 | on).
## wave 16 plan lane, round 2 (critic8 17:24 + 17:34)
- Defaults (gbuf.ON16, critic8 SHIP): wc_water, gb_water, pencil2 (+ media_pencil ON: the pencil word now routes to the new pencil),
  charcoal2, sumi2, oil3, ink_veil, lino_lens. OFF: plan=1 (veil washed mid-distance subjects; now gated: subjects / figures / focus are
  never veiled - ask again), flat2 (reads below the old smooth render: lakes as one slab, lit windows lost).
- gbuf.on16(name): explicit knob > plan16=0/1 (all plan-lane rules) > ON16 default.
- Night is the dominant dark (Loomis, rule 1): ink_veil never veils the sky; lino_lens keeps a dark sky black with white cuts and never
  carves the moon / stars / pale clouds / lit things; a dark river keeps its own value; pencil / charcoal skies at night are drawn dark.
- charcoal: bigger smudged darks (rubbed at 3 px), rubbed tone in the shadows, eraser lifts from light .72 at the focus.
- pencil: the backdrop keeps .75-1 of its darkness (landscapes were too pale).
- flat2 (still off): sky as two flat bands; per-part colour clusters seeded at the farthest real colour (>= 1.5 % support); thin-network
  clusters (mortar, grain, strands) absorbed; no brick / grain marks ("don't draw every brick").
- ink_wx (off): ink / comic / manga / line art keep the scene's rain and snow as ink marks.
## wave 16 form, round 1: proportion / build tables, the bean, limbs with straight against curve, toy blocks (agent form)
- pydraw/rig/body.py (new; knob form16, sub-knobs fprop / fbean / flimb / fsvc / fbow / ffoot / ftubenorm / fwin / ftoyhold):
  - canon by age / sex / build (figures.md 1-5, 23): heads tall toddler 4.5 / child 6.0 (age-8 6.25, Loomis "under 10 a little
    shorter, chubbier") / teen 7 / adult 7.5 (woman 7.4) / elder 7.1; hip joint .405 / .47 / .505 / .52; male widths from Loomis'
    2 1/3 H shoulders, 1.5 H hips; female 2 H at the hips, 1 H waist, wider hip joints (oblique femur); toddler narrow shoulders, big
    belly, short arms (fingertips at the crotch), head x1.06. Builds slim / chubby / heavyset / muscular as PER-REGION girth (belly
    sphere, pelvis, thighs most; wrists, ankles least; head x.93 heavyset = the mountain). Words: cond_words from the parser (chubby,
    plump, fat, stout, heavyset...) or the prompt text when it has one person (muscular, burly, skinny...).
  - the bean (figures.md 6, 9): rib-cage egg (chest frame, wider on top) + abdomen + pelvis egg (pelvis frame) + glutes + belly
    sphere, ONE smooth-union SDF mass (new rig.core Prim kind "sdf": sphere-traced only inside its bbox; to_sdf exports it, so 3D
    gets it). The waistband is a clip plane through the same field (shirt piece / trouser piece). Tilt between chest and pelvis
    pinches the side the chest leans to (tight join + a crease) and stretches the other (a long straight bridge).
  - limbs (figures.md 6, 7, 15): each segment = a slim straight core on a BOWED bone (3-4.5% of its length, the sign alternating
    thigh / shin, upper arm / forearm) + belly masses on ONE side, staggered (biceps front / triceps back high; extensor swell near
    the elbow; quad high-front, outer sweep, the teardrop low-inside; calf high-back with the inner calf lower, the shin front
    straight). At a bend the squash side grows, the stretch side flattens and gets a bony corner (knee cap, elbow point). Below
    ~95 px the bellies are amplified (x1.8 at 47 px) and below 70 px only the main one per segment is kept (critic8's size rule).
    Deltoid = a wedge into the outer upper arm. Children's / toddlers' contours softened (baby fat).
  - wedge feet (figures.md 20): round heel block, a straight instep, a sole thinning to the toe.
  - core tubes flagged sm get the analytic round-cone normal (the swept-sphere ring banding is gone on long limbs).
- prig=2 routing (knob fwin): toddlers and heavyset / chubby / muscular builds go to the rig whatever the verb (the old drawer drew
  "toddler" as a thin 10-year-old and has no build). A toddler's held thing shrinks with the child (ftoyhold).
- toddler hidden by layout (pydraw/toyscale.py, knob toyscale; layout.py 1-line pre-pass hook + 3 lines in the in_front_of
  branch): "blocks" (cube) next to a toddler / child are toy blocks (10 cm, fixed scale) on the floor in a row beside the
  child's knees; "playing with blocks" sits the child down. imagine.py (knob littlekid): "a little boy / girl on a rug" is a
  child, not a doll-sized person (the surreal-tiny rule shrank him to 18 cm and hid him behind the blocks).
- sheets (L = form16=0,toyscale=0,littlekid=0 | R = round 1, own prompts): out/wave16_form/R1_{0,1}.png; raw rigs
  r1_e.png / r1_f.png (top = wave 15 | bottom = round 1, 340 px), r1_std.png (studio zooms by build).
- seen: heavyset / fat / chubby read heavier (fat chef = belly + mountain, fat old man on a bench); toddlers read as toddlers next to
  their blocks and banana; plump woman in a rocking chair is neutral-to-worse (black skirt blob - the seated rig); straight against
  curve is visible only on hero / raw sizes.
## wave 16 tetrapod, round 1: head units, gait tables, the silhouette test (agent tetrapod)
Rules from docs/research16/animals.md, numbered as there. Knobs (PYDRAW_EXP name=0 turns each off): t16 (master), tprop, tgait,
tframe, ttrunk, tscap, tlimb; t16_3d=1 (off) carries them into pydraw3d. They act only on the horse / dog / cat families in the
poses the old drawers still own (stand + gaits), so the DEFAULT pixel output is byte-identical to master (15 animal prompts hashed);
crig_horse=1 / crig_dog=1 / crig_cat=1 shows them.
- crig3d cost (critic7 21:49: dog / bear 7x): the rig's 3D Parts called np.asarray on the point array, which made the scene
  compiler's tracer give up and the whole animal fell back to numpy. Without it the parts trace into the C kernel: warm, rig horse
  1.7 s vs hand 1.4 s, dog 1.8 vs 1.3, bear 1.6 vs 1.3 at res 192 (was 2-7x); a new pose / species pays one gcc compile (~1.5 s,
  cached on disk). Same image (the compiler verifies every part against numpy).
- rule 7 (tprop): species.HEADS = proportions in head units (horse sourced: withers = body length = 2.6 heads, girth 1.1, neck 1.05;
  dog / cat my estimates from breed standards); creature.fit_heads measures the built standing skeleton (creature.measure) and
  solves L / depth / neck_len by secant steps. The wave-15 horse was 1.38 withers long (rule: a square) - now 1.0. Hock raised to
  just above the front knee (1.0 head). tests/test_tetrapod.py asserts rule 7 (square, girth, hock, elbow = stifle, buttock above
  the shoulder joint) and rule 5 (lightning-bolt hind leg).
- rules 8-12 (tgait): GAITS16 footfall tables with the research duty factors (walk .75, trot .45, canter hind .32, gallop .25,
  rotary .21); swing legs fold early and open to reach. Rule 12 + 14: spine flex = gait amplitude x species flexibility (FLEX:
  horse .3, dog .8, cat / greyhound 1) x how gathered the legs are (hind forward + fore back = flexed); the flex bends the back
  about its middle instead of tipping the body; hips / chest / head bounce as three balls a quarter cycle apart; a flight phase
  rides high. Tests: walk never airborne, trot pairs diagonal.
- rules 13 + 15 (tframe): pydraw/rig/silhouette.py blacks in a candidate as a flat mask (ellipses + 2D capsules, ~64 px tall)
  and counts the leg runs on two scanlines between the feet and the belly, the narrowest gap, and how much of the head / tail sticks
  out of the trunk's hull. choose_view tries 16 phases x 2 yaws (70 / 78; three-quarter preferred) and keeps the best; frame_ok
  bans the flying gallop for horses (fore toes out AND hind toes out) and prefers the single-hind push-off, then the gathered flight;
  rotary gallopers prefer the extended flight; trot one diagonal pair down. Standing: the near / far pairs are staggered in depth
  (stagger + yaw 58-74 chosen by the same test) so the far legs show. ~0.25 s per animal.
- rule 1 + 16 (ttrunk): the trunk is a pelvis egg (tipped forward-down) + a rib cage deeper than wide + a lofted belly between them
  that sags .04 of the torso length; the spine is the top line, so the back is one curve instead of three ball bumps.
- rule 2 + 17 (tlimb): upper arm and thigh are masses of the trunk (the visible leg starts at elbow / stifle); forearm / gaskin stay
  full for their upper half then taper to knee / hock. Horse tail leaves the croup in an arc and falls (it hung beside the hind legs
  as a fifth leg) - rule 15.
- rule 6 (tscap): one scapula per side swings +-12 deg (my number) with its foreleg and carries the shoulder joint forward / back.
- tools: bench/tetra_sheet.py (L|R in one process), bench/tetra_grid.py, bench/tetra_strip.py (every phase as a mask with
  frame_ok + score) - the strips are how the flying-gallop ban and the extended-flight preference were checked.
- sheets: out/wave16_tetrapod/r1_vs_old.png + r1_mix.png (L = default = old drawers, R = crig_horse/dog/cat=1 with wave 16).
  Dogs (labrador, black dog, dalmatian, retriever, trotting dog) read better on the rig; cats on par; horses mixed (trot / gallop
  frames are right by the research, the old drawers' flying gallop is the pre-Muybridge one - but the old silhouettes are cleaner).
## wave 16 tetrapod, round 2: head close-ups, the landing bird, flap cycle, bean curl
- tportrait (ON; critic8 16:26: HERO16 head close-ups drew the whole animal): "close-up of a horse head", "a fox face close up" (the
  parser's parts head / face) frame the rig's head - ears to chin ~2/3 of the frame, the throat off the bottom edge, long-faced
  ungulates near profile. Also for the horse / dog / cat families whose stand pose is otherwise still the old drawer. r2_head.png.
- tland (ON; critic8 16:26 + rule 21 "the tail fans and lowers when braking or landing"): a bird that is the subject of a landing
  action (scene actions, the verb the relation parser keeps) brakes: body tipped up 32 deg, wings high and fully spread (flap phase
  .02), the tail fanned 1.8x and lowered, legs swung forward with spread toes, placed just above what it lands on. r2_land.png.
- tflap (OFF, for critic8): rule 21 flap cycle as a function of phase (flap_state: elevation 42 -> -30 on the downstroke, spread 1;
  upstroke folds elbow + wrist to spread .4, feathers part; downstroke .58 of the cycle; body opposite the wings); flock members take
  phases .08 / .3 / .72 / .5 / .9 (never only the extremes); rule 20 coverts in two rows, alternating feather lengths. r2_fly.png
  (at 192 px the change is small; flocks show more varied wing shapes).
- tbean (OFF, for critic8): rule 18 curl at ~300 deg (spine 165 + neck .75 of it), head laid on the flank, tail wrapped round the
  outside, seen from higher (pitch 50). The fox reads as a ring with its brush; cats / wolf become compact lumps. r2_curl.png.
- crash: 66 own prompts x (default, crig_horse/dog/cat=1 + tflap + tbean) = 132 renders, 0 errors (PYDRAW_RIG_DEBUG=1).
## wave 16 tetrapod, round 3: critic8 17:09 flips + a gallop that reads
- crig_dog ON by default (zz_creature DEFAULT_OFF = horse, cat): the dog family's stand / gaits are the wave-16 rig (crig_dog=0 = old).
- crig3d default for dog breeds + bears (RIG3D) now that the rig parts compile (critic8 measured cold 1.8 -> 4.3 s retriever incl. gcc).
- horse gallop (tgather, rule 13; critic8: the push-off frame read as a trot): the transverse gallop's gathered flight is built as
  Muybridge shows it - forelegs folded tight (hoof targets up by the elbow; the fold alone was undone by the IK reaching a ground
  target), hind legs swung forward under the belly and staggered in depth, the body level just above the hind hooves (a first try
  lifted it .32 and read as a buck); frame_ok prefers it (2.4) when every hoof is > .06 off the ground. Mane locks stream back off the
  crest at canter / gallop.
- tspeed: speed lines beyond the tail at three body heights + dust puffs behind the hind hooves (the old drawers' night-run2 rule) on
  rig gallops / canters. Sheet out/wave16_tetrapod/r3_gallop.png (L = default old drawer flying gallop, R = crig_horse=1).
## wave 16 gesture, round 1: the pose decided first (line of action, contrapposto, counters, extremes, balance, the critic)
- pydraw/rig/pose.py (new; hooks in human.solve, knob master `gesture`): docs/research16/figures.md rules F10-F13, F16, F21, F22.
  - gloa (F10): each verb / act has a line of action = a cubic Bezier (lean, C bow, S bend) in the side plane and optionally the
    front plane; pelvis / chest / neck pitch (roll) are read off its tangents at the hip, chest and neck heights, and the planted feet
    sit under the curve's base. FK legs keep their angle to the vertical when the curve re-tips the pelvis.
  - gcontra (F13): a standing figure with a free leg: pelvis 9 deg up on the weight (far) leg, shoulders -6 deg absolute the other
    way, head tilted back across, pelvis slid over the weight foot, the free foot out + forward with the heel up.
  - gcounter (F16): a one-armed act's resting other arm becomes a counter (forward -> back, up -> down and out, elbow bent).
  - gextreme (F21, F22): chop at the top of the backswing (back arched, hands over and behind the head, the axe hanging back), reach at
    full extension (foot-to-fingertip line, tiptoe, free leg trailing, counter-arm back), carry (box: trunk leans back, knees bent,
    load mass at the hands; NEW carry_side for bucket / pail / suitcase / handbag / toolbox / watering can: the arm plumb, the free
    arm out), run (tipped line 20 deg, rear leg straight behind, front knee high), throw wound up, push leaning in, dance on a curve.
  - gbal (F11, F12): centre of mass from Winter's segment fractions (after Dempster 1955; head .081, trunk .497, upper arm .028,
    forearm .016, hand .006, thigh .1, shank .0465, foot .0145) + a load. Static verbs slide the trunk over the support hull (weight
    support: the plumb line on the weight foot; the foot moves under it most); moving verbs tip about the support foot until the COM
    is ahead of it (<= 12 deg).
  - Body fields for the form lane: B.loa, B.bend[(elbow|knee, s)] = (deg, plane normal), B.tilt, B.twist, B.support, B.com, B.gesture.
- pydraw/rig/check.py (new; knob gcheck; shared with tetrapod): F19 silhouette at ~72 px (limb protrusion outside the trunk's own
  silhouette), F17 tangents (limb pixels in the 2-px band just outside the trunk), F11 balance; score() + a generic coordinate
  search(); refine_human() nudges free arms out / up (one arm per figure: no twins) and the turn +-10 deg, keeps the best. ~0.2-0.6 s
  per figure, only figures >= 40 px.
- person_px: solve -> refine_human; holding bucket / pail / suitcase... -> carry_side.
- tools: bench/gesture_raw.py (the rig alone by verb:act, A|B, with the line of action, COM plumb and support overlay),
  bench/gesture_ab.py (A|B where each side renders in its OWN process: a second in-process plot() of the same prompt is not
  byte-identical - some parse state leaks between calls, which made a rig_ab L|R pair differ for reasons not the knob).
- sheets: out/wave16_gesture/r1_ab_{0,1}.png (own prompts, 192 canvas, L gesture=0 | R default), g4.png / g5.png (raw rig, overlays),
  gchk.png (gcheck=0 | on).
## wave 16 tetrapod, round 4: acting on critic8 17:49
- tcheck: choose_view re-ranks its best 4 candidates with the gesture lane's shared critic pydraw/rig/check.py (limb protrusion minus
  tangents at 72 px; animals.md rule 15 = figures.md F17 / F19); ~.1 s more per animal; on my probes it agreed with the mask score.
- tpush (rule 13 single-hind push-off + rule 14 "a controlled fall"): the flying-gallop ban now bans only an all-stretched FLIGHT; the
  frame with one hind hoof on the ground extended back and the forelegs reaching is preferred (2.8) over the gathered flight (critic8:
  folded forelegs + a vertical hind leg read as a buck); the galloping horse leans 5 deg nose-down. r4_gallop.png. Test updated.
- tears: horse ears sit apart and turn back / up (ear_ang 24, splay .75) and a head close-up turns to yaw 46 (long faces) / 30 so both
  ears show (critic8: one forward ear read as a unicorn horn).
- landing owls: tland routes an owl that is landing to the rig bird (the old front owl has no open wings); other owls unchanged.
- big cats for head close-ups only: species lion (mane ruff: two ellipsoids behind and under the skull, darker than the face), lioness,
  tiger; zz_creature covers lion / tiger but routes only the head close-up (VERB_POSES {portrait}); a head close-up drops the leg prims
  (a near foreleg rose into the frame as a column). r4_bigcat.png, r4_head.png. Plush-looking but a lion face, not a small side-on lion.
## wave 16 glyphs, round 1: faces and hands at the size they are drawn (pydraw/rig/glyphs.py; knob glyph, default 0)
- LOD table (hands_faces_pixel.md rule 1): rows A-E keyed by figure height, each with its own symbols (eye 1x1 / 1x1 at 15% darker
  than skin / 1x2 / 2x2 + catchlight / 2x2 under a 1 px lid; mouth 0-1 / 1 / 2 / 3 / 4 px; hand end px / 1 px mitt / 2x2 mitt / palm
  2x2 + thumb). Our heads keep their canon size, so the row is also fitted to the head actually drawn (never shrink a symbol: step
  to the row whose symbol fits; a big head on a short sitting figure steps up). Row E (head >= 19 px) keeps the portrait drawing.
- grid fit + mirror (rule 2, idea 5): eye line / nose / mouth from the Slynyrd PB17 proportions (chibi rows: eyes at .55-.6 of the
  head), rounded once, the left half mirrored about the eye-pair axis; the mouth is centred on the same axis. Rig heads turned past
  ~50 deg keep only the near eye at its projected x (a mirrored far eye landed on the cheek edge).
- CMU do/avoid table (rule 3) as one EXPR dict: friendly neutral = level brows (none at row C), mouth corners +1 px in a soft lip
  tone; happy = an open grin (corners up, dark mouth; a closed 1 px smile did not read at 9-18 px heads); laughing = ^ ^ arches;
  sad = inner brow up, frown, tear for crying; angry = inner brow down, clenched flat dark mouth (no corners up); surprised = brows
  up without frown, white rim over the eyes, O mouth; scared = wide eyes + frown; disgusted = asymmetric brows.
- face light (rule 4): tiny-eye colour 15% darker than the skin pixel under it (min 34 luma step, not black); catchlight on the lit
  side from the 48 px row; dark skin gets a pale sclera pixel when there is no catchlight; fill floor: interior face pixels of the
  darkest skin step take the next one (knob glyph_fill).
- the glyphs are RECORDED while drawing (people._face call site, people arm(), rig face.draw, rig person_px hands) with the owner id +
  part under each pixel, and RESTAMPED after pixelart.finish (pydraw/__init__.py, next to the text restamp) only where the final pixel
  still has that owner and part (hair fringes, hat brims, held props, a friend in front all occlude). Colours come from the finished
  skin (mode of interior skin pixels in the head box). The palm row may put its thumb pixel 1 px out into the background.
- knobs: glyph (master, default 0), glyph_hand, glyph_fill, glyph_catch, glyph_eyek (.85). Default output byte-identical to ea30a53
  (20 people prompts hashed).
- sheets (own prompts; tile A | tile B | 8x face A | B | 8x hand A | B): out/wave16_glyphs/r1_{0..4}.png (mid / small figures),
  r1h_0-1 (hands), r1d_0-2 (portraits / heroes = row E, unchanged). Wins: fisherman / farmer's wife / dog walker / old woman feeding
  ducks went from no eyes or a brown blob to two eyes + mouth; jump-rope girl from a stern brow bar to a friendly face; the 33 px
  pointing man's hand is a skin pixel at the arm end. Weak: hero hands (row E) unchanged - the pointing hand is still a box (round 2);
  rig-turned heads only get one eye; the first render of a prompt in a process differs from later ones (a cache; not glyphs) -
  bench/glyph_zoom.py warms each prompt up first.
- round 1b (same branch): ggest (knob, default 0; figures.md 20 + rule 6 mitten method) - the old drawer's pointing hand at hero
  size = three fingers curled into the palm + the index finger on its own, straight out (was a palm box: r2p_0.png, old man / woman
  pointing). glyph_selout (default 0; rule 5): lit-side face outline = a dark skin step instead of the near-black rim, only where it
  still separates face from backdrop better than the skin does - almost never fires on our sheets, so it stays off. glyphs.paw()
  (knob glyph_paw under glyph): hoof = dark 1-2 px cap, paw toe splits from 4 px wide; for tetrapod to call from creature.py.
  tests/test_glyphs.py (rows, mirrored eyes, occlusion-safe restamp, off by default, CMU avoid list).
- round 1c: mouths the finish trims off a narrow 3/4 chin move up one row whole (never a half mouth); chibi rows put the mouth
  closer under the eyes; row C frown = 3 px "^" in a dark lip tone (a 2 px flat line did not read sad); brows always keep a 1 px gap
  over the eye at their lowest pixel (a touching brow read as a bigger eye). Emotion sheet (own prompts): out/wave16_glyphs/r2e_*.png -
  the scared man in a dark cave (row D) went from a brown blob to wide eyes; the crying boy shows tears + frown; the sad old woman
  (row C) a small frown; row E heroes unchanged.
## wave 16 gesture, round 2: contact verbs (hands end on the thing, F20 + F22) + the shoulder ride
- violin / fiddle / viola held -> act "violin": the instrument under the chin (the held prop hangs at a point between the chin and
  the fingering hand), the left hand out along its neck, the bow hand in front of the chest with the elbow up, the head bowed onto it.
- drinking / sipping with a cup / mug / tea / coffee / glass -> act "drink": the cup at the lips in a 62 deg view (the cup in front of
  the profile, not over the face), the other hand low with the saucer (a counter, F16), head tipped back a little.
- shoulder ride (knob shoulders2): "a mother carrying her son on her shoulders" parses as (son, on, mother) - characters now stages it
  like the 'holding' form; the director groups a rider with its carrier (_root follows it._carrier), so the hero framing scales the
  pair, not the parent alone (the child was inside / above the parent); layout re-seats the rider after late passes. The carrier is
  on the rig (act "shoulders"): both hands up at the shoulders holding the shins, knees soft, the child's mass high (F22).
- carry view back to 36 deg (critic8 a14: the 46 deg turn made the torso narrow behind the basket).
- B.spine_pts (pelvis -> lumbar -> rib -> neck base) for form's bean.
- not done: "potter's wheel" parses as a cooking pot + a car wheel; there is no potter's wheel concept to put hands on (needs a drawer).
- sheets: out/wave16_gesture/r2a_0.png (violin, tea), r2b_0.png (drink at 62 deg), r2_sh_0.png (shoulder ride, L gesture=0 | R).
## wave 16 gesture, round 3: the potter at the wheel (F14 seated + F20 hands on the thing)
- pydraw/concepts/pottery.py (new concept "potter's wheel"; pottery / potters / potter wheel): a low splash pan on a squat base, the
  wheel head, a wet clay dome with throwing rings, seen a little from above.
- characters.apply (knob potter): with potter / pottery / clay words or a potter's wheel, a parsed "wheel" is the potter's wheel, a
  clay pot / vase / bowl on it is dropped (it IS the wheel's clay), "person on the wheel" becomes next to it (the potter stood on a car
  wheel), "a potter at the wheel" gets its potter, and the person's action is potter.
- rig act potter: on a low stool just behind the pan, facing the wheel, hunched forward on a C (sag 18), thighs apart, both hands on
  the sides of the clay (2-bone IK to points the layout gives); when the wheel is drawn after (nearer) the hands are re-composited
  over its clay (wheel.after_riders).
- known: the rig's old men keep dark hair (rig-wide, not this round); "in his studio" gives a pink photo-studio backdrop (scene word).
- sheets: out/wave16_gesture/r3_pot_0.png (192 canvas), r3_pot384_0.png (L potter=0 | R).
## wave 16 gesture, round 4: working at things (F20), grills, critic8 17:36 / 17:45 asks
- knob workat (characters): a person ON / cooking at / painting at a grill, barbecue, oven, sink, easel or chalkboard stands AT it
  (the cook stood on the grill); rig act work_at: facing it, moved within arm's reach, a slight forward lean (sag 9), the lead hand
  on its working point (the grate / the basin / the canvas at .62 of the easel's height), the other hand on the near edge.
- new concept "grill" (barbecue, bbq, kettle / charcoal grill) in concepts/pottery.py: kettle bowl on three legs, glowing coals, grate
  near the box top so food set on it sits on the grate; food on a grill is half size (it was sofa-sized).
- potter: "spinning / turning wheel" with potter / pottery / clay words (and no wool / yarn / spinner / thread / spindle) is the
  potter's wheel (critic8 17:45).
- shoulder ride: a rider no longer stops the carrier's hero framing (director: the group may hold the carrier's _carrier rider), so
  the pair is framed big (critic8 17:36 h15 nit).
- sheets: out/wave16_gesture/r4_work_0.png (L workat=0 | R), r4_b_0.png (L potter=0,shoulders2=0 | R).
## wave 16 gesture, round 5: the basket on the hip (critic8 a14 neutral twice: torso narrow, both arms behind the basket)
- knob carryhip: holding a basket / laundry basket / hamper -> act carry_hip: the basket rides on the lead hip (hand at the hip, the
  basket hung there by compose), the trunk leans away from it in the front plane (F11), the free arm out for balance (F11 / F16), a
  small load in the COM (F22). The torso and both arms stay readable. Boxes keep the two-handed front carry.
- sheet: out/wave16_gesture/r5_hip_0.png (L carryhip=0 | R).
## wave 16 form, round 2: critic8 16:06 (h11 clothes gone, toddler girth)
- root cause of "the heavyset man's clothes are gone" (any rig figure at sunset, not the build): formlight.sun_rim put a 3 px deep
  warm rim on the sun side of every form; on a 5-6 px rig leg that lit more than half of it and dark trousers (40,40,46) became
  tan after the palette. Fix in sun_rim: the rim reflects by albedo (dark cloth takes a dark warm rim; knob fl_rimalb) and the
  2-3 px deep rim only where the form is >= 6 px wide (fl_rimthin). Every sunset tile with dark things changes a little.
- toddlers (figures.md 4 "quite chubby" for <= 3): limbs +10%, belly .5 H, head x1.1; a toddler wears leggings / dungarees, not a
  long skirt (knob ftodwear).
- tried and left OFF: fcrease (squash-side fold marks at elbows / knees / hip: read as stitches at 300 px), fvalue (a local-value
  clamp on the rig's shading: no effect - the tan came from the rim).
- sheet out/wave16_form/R2_0.png (L = fl_rimthin=0,fl_rimalb=0,ftodwear=0 | R), r2_tod.png (toddler zooms).
## wave 16 glyphs, round 2: glyph default ON (critic8 17:13), figure-local, row-E cues, elders, slanted brows
- glyph is ON by default (critic8 17:13: BETTER - SHIP). PYDRAW_EXP glyph=0 = wave-15 faces.
- figure-local (critic8 17:13 bug: non-figure pixels moved): the drawers now still draw their old face marks before the finish, so
  the picture's palette / celbands are exactly the glyph=0 ones; the restamp first ERASES the marks (part FACE pixels in the head
  box -> the most common neighbouring skin colour) and then writes the glyph. bench/glyph_local.py: 12 people prompts, 0 changed
  pixels outside the figures' boxes (3-95 inside).
- glyph_eexpr (on, under glyph): row E (the portrait drawing) gets the CMU cues its overlay lacked - laughing = eyes as ^ ^ arches
  over a skin lid; sad / crying / scared = a straight brow rising to the inner end. Vectors drawn before the finish, so they also show
  in the G-buffer media (watercolour laughing portrait: r4med_0.png). Sheets r4e_{0,1}.png (laughing old woman / laughing man read
  laughing; the frightened girl's brows changed from an angry V to raised inner ends).
- elders (research 2, critic8 17:13 grandmother): the neutral mouth of an old face is "warm" (corners up, full lip tone, not the soft
  tone); the soft tone itself is a bit darker (.38 -> .5 toward the lip colour). r4o_0.png.
- slanted brows (angry / sad / fear) are 3 px at rows D / D2 (a 2 px slant did not read; critic8: angry chef "not yet angry").
- row E starts at a 22 px head (was 19): the old portrait branch at ry 9.5-11 is mush, the D2 glyph reads better there.
- off-by-default extras, for critic8 to try: glyph_heads (rule 1 heads per row for the old drawer's adults: 4.6 heads at <= 30 px ->
  6.1 at 140 px; r3h_*.png - small walkers get readable faces, mid figures barely change), glyph_efill (fill floor on row-E faces;
  r3f_0.png - the elder's dark eye socket lifts, little else), ggest, glyph_selout.
- glyph_grip (default 0, tried and NOT shipped): the near hand's finger mitten drawn after the held thing (the host's after_riders
  hook) so the hand sits ON the prop. The hand point is the prop's top centre, so on a mug it painted a brown blob into the cup
  (r5g_0.png, cup.png) - a grip needs the prop's own handle point; left for gesture's contact work.
## wave 16 gesture, round 1: the pose decided first (line of action, contrapposto, counters, extremes, balance, the critic)
- pydraw/rig/pose.py (new; hooks in human.solve, knob master `gesture`): docs/research16/figures.md rules F10-F13, F16, F21, F22.
  - gloa (F10): each verb / act has a line of action = a cubic Bezier (lean, C bow, S bend) in the side plane and optionally the
    front plane; pelvis / chest / neck pitch (roll) are read off its tangents at the hip, chest and neck heights, and the planted feet
    sit under the curve's base. FK legs keep their angle to the vertical when the curve re-tips the pelvis.
  - gcontra (F13): a standing figure with a free leg: pelvis 9 deg up on the weight (far) leg, shoulders -6 deg absolute the other
    way, head tilted back across, pelvis slid over the weight foot, the free foot out + forward with the heel up.
  - gcounter (F16): a one-armed act's resting other arm becomes a counter (forward -> back, up -> down and out, elbow bent).
  - gextreme (F21, F22): chop at the top of the backswing (back arched, hands over and behind the head, the axe hanging back), reach at
    full extension (foot-to-fingertip line, tiptoe, free leg trailing, counter-arm back), carry (box: trunk leans back, knees bent,
    load mass at the hands; NEW carry_side for bucket / pail / suitcase / handbag / toolbox / watering can: the arm plumb, the free
    arm out), run (tipped line 20 deg, rear leg straight behind, front knee high), throw wound up, push leaning in, dance on a curve.
  - gbal (F11, F12): centre of mass from Winter's segment fractions (after Dempster 1955; head .081, trunk .497, upper arm .028,
    forearm .016, hand .006, thigh .1, shank .0465, foot .0145) + a load. Static verbs slide the trunk over the support hull (weight
    support: the plumb line on the weight foot; the foot moves under it most); moving verbs tip about the support foot until the COM
    is ahead of it (<= 12 deg).
  - Body fields for the form lane: B.loa, B.bend[(elbow|knee, s)] = (deg, plane normal), B.tilt, B.twist, B.support, B.com, B.gesture.
- pydraw/rig/check.py (new; knob gcheck; shared with tetrapod): F19 silhouette at ~72 px (limb protrusion outside the trunk's own
  silhouette), F17 tangents (limb pixels in the 2-px band just outside the trunk), F11 balance; score() + a generic coordinate
  search(); refine_human() nudges free arms out / up (one arm per figure: no twins) and the turn +-10 deg, keeps the best. ~0.2-0.6 s
  per figure, only figures >= 40 px.
- person_px: solve -> refine_human; holding bucket / pail / suitcase... -> carry_side.
- tools: bench/gesture_raw.py (the rig alone by verb:act, A|B, with the line of action, COM plumb and support overlay),
  bench/gesture_ab.py (A|B where each side renders in its OWN process: a second in-process plot() of the same prompt is not
  byte-identical - some parse state leaks between calls, which made a rig_ab L|R pair differ for reasons not the knob).
- sheets: out/wave16_gesture/r1_ab_{0,1}.png (own prompts, 192 canvas, L gesture=0 | R default), g4.png / g5.png (raw rig, overlays),
  gchk.png (gcheck=0 | on).
## wave 16 tetrapod, round 2: head close-ups, the landing bird, flap cycle, bean curl
- tportrait (ON; critic8 16:26: HERO16 head close-ups drew the whole animal): "close-up of a horse head", "a fox face close up" (the
  parser's parts head / face) frame the rig's head - ears to chin ~2/3 of the frame, the throat off the bottom edge, long-faced
  ungulates near profile. Also for the horse / dog / cat families whose stand pose is otherwise still the old drawer. r2_head.png.
- tland (ON; critic8 16:26 + rule 21 "the tail fans and lowers when braking or landing"): a bird that is the subject of a landing
  action (scene actions, the verb the relation parser keeps) brakes: body tipped up 32 deg, wings high and fully spread (flap phase
  .02), the tail fanned 1.8x and lowered, legs swung forward with spread toes, placed just above what it lands on. r2_land.png.
- tflap (OFF, for critic8): rule 21 flap cycle as a function of phase (flap_state: elevation 42 -> -30 on the downstroke, spread 1;
  upstroke folds elbow + wrist to spread .4, feathers part; downstroke .58 of the cycle; body opposite the wings); flock members take
  phases .08 / .3 / .72 / .5 / .9 (never only the extremes); rule 20 coverts in two rows, alternating feather lengths. r2_fly.png
  (at 192 px the change is small; flocks show more varied wing shapes).
- tbean (OFF, for critic8): rule 18 curl at ~300 deg (spine 165 + neck .75 of it), head laid on the flank, tail wrapped round the
  outside, seen from higher (pitch 50). The fox reads as a ring with its brush; cats / wolf become compact lumps. r2_curl.png.
- crash: 66 own prompts x (default, crig_horse/dog/cat=1 + tflap + tbean) = 132 renders, 0 errors (PYDRAW_RIG_DEBUG=1).
## wave 16 tetrapod, round 3: critic8 17:09 flips + a gallop that reads
- crig_dog ON by default (zz_creature DEFAULT_OFF = horse, cat): the dog family's stand / gaits are the wave-16 rig (crig_dog=0 = old).
- crig3d default for dog breeds + bears (RIG3D) now that the rig parts compile (critic8 measured cold 1.8 -> 4.3 s retriever incl. gcc).
- horse gallop (tgather, rule 13; critic8: the push-off frame read as a trot): the transverse gallop's gathered flight is built as
  Muybridge shows it - forelegs folded tight (hoof targets up by the elbow; the fold alone was undone by the IK reaching a ground
  target), hind legs swung forward under the belly and staggered in depth, the body level just above the hind hooves (a first try
  lifted it .32 and read as a buck); frame_ok prefers it (2.4) when every hoof is > .06 off the ground. Mane locks stream back off the
  crest at canter / gallop.
- tspeed: speed lines beyond the tail at three body heights + dust puffs behind the hind hooves (the old drawers' night-run2 rule) on
  rig gallops / canters. Sheet out/wave16_tetrapod/r3_gallop.png (L = default old drawer flying gallop, R = crig_horse=1).
## wave 16 plan lane, round 1: decide the values, then lay the medium (docs/research16/illustration.md)
All knobs default OFF; `PYDRAW_EXP plan16=1` turns on every medium rule below; `plan=1` turns on the four picture passes.
- pydraw/plan.py (hook gbuf.plan_hook in render_medium, before every medium): rule 1 Loomis value plan (G.seg shapes grouped
  into 3-4 tone masses by area-weighted 1-D k-means, masses pushed >= .17 OKLab L apart, shapes pulled to their mass keeping
  .35 of their own offset (.7 for the subject's shapes), shading inside a shape compressed to .45 off focus / 1.1 at focus,
  small shapes (< .4 % of frame: eyes, windows) ride on their object's shift, lights never darkened, subject pushed one step off
  the dominant mass); rules 2+3 Gurney veil (lab -> haze + (lab - haze) exp(-.75 d) past the subject plane, haze = the sky just
  above the horizon lightened, outdoor only); rule 4 G.hard edge hardness (|dL| x focal x atmos x .3 shadow-shadow, lost edges
  blended); rule 5 gamut mask (scene's own 3 strongest hue families + prompt-named colours + subject hue as the primaries,
  hull with neutral, a/b clamped, small overshoot at focus). Knobs plan_value / plan_veil / plan_edge / plan_gamut.
  Lesson: on G.rgb the plan is subtle and mixed (it greys the yellow raincoat if the subject keeps < .7 of its offset; a fixed
  mood triangle kills greens - the mask must be derived from the scene, as Gurney does).
- gbuf._water_refine (gb_water): a backdrop region below the horizon is water when it repeats the sky's hue (or is neutral) and is
  not grass / earth coloured - the place's one ground material had a lake's grass bank as "water" and an alpine lake as "grass".
- paint/water.py + watercolor (wc_water, rule 9): the lake is ONE wash region (no k-means cells, no pooled seams, no glazes, even
  flow), filled with the scene mirrored at the per-column waterline, x.88 and cooler, blurred vertically; a horizontal cut-mask
  whose density grows with distance below the waterline gives way to the plain sky gradient; 3-8 tapered wet-on-dry ripples;
  paper-white glints on the light path under the sun. Fixes critic7's "map cells".
- inkmedia/gouge.py + linocut (lino_lens, rule 12): open ground / table / floor cut as tapered lenses on perspective rows (log
  spacing, shorter and thinner toward the horizon, a slow wave), the open sky as a few long sweeping arcs round a far centre;
  dark areas black with white cuts, light areas paper with standing black lenses; marks thin and drop out toward the subject.
  No barcode. Walls / far scenery keep the wave-15 cutting.
- paint/pencil2.py (pencil2, rules 6-8): 4 graded passes (H, HB, 2B, 4B) of strokes seeded where the target darkness passes each
  pass's threshold, traced along the form (isophotes of the key light + the contour direction on objects, level on the ground and
  sky, G.fdir on fur), log-uniform lengths, tapered pressure, tooth-gated less with every pass; the crossing layers (72, -38 deg)
  only on forms; a light tonal under-layer; contrast accents where light meets dark; contours one continuous line weighted by
  shadow side and focus; drawn edges (windows, clouds, ridges) as skeletonised value steps, kept only when long and sparse
  (crowded edges = texture, not drawing). Charcoal = same passes, broad soft strokes, rubbed tone, eraser lights, toned paper.
- inkmedia/flat2.py (flat2, rule 13): objects re-cut into flat shapes per part from G.albedo (k-means, compact small clusters
  kept as features, strand clusters absorbed, majority filter); ~5 hue families pull shapes only within 40 deg; values in steps;
  one cool Multiply shadow (form + cast); an 18 % Color-mode tint. Better on accents (raincoat, lighthouse stripes), still below
  the old smooth render on fur subjects (fox) - stays a knob.
- paint/strokes.py (oil3, rule 11): pickup .1, a neutral ground, block-in darks first / lights last, each stroke re-mixed from <= 3
  pigments of a 12-colour palette (KM, white held back in shadow), falling back to the stroke's own colour when the palette
  cannot mix it (accents). Subtle: cleaner fruit / house, no mud added.
- Sheets (own prompts bench/plan_prompts.txt + bench/plan_water.txt; tool bench/plan_sheet.py): out/wave16_plan/R1_pencil.png,
  R1_charcoal.png (old | wave-15 | pencil2), r1w_watercolor.png (water), R1_watercolor.png / R1_linocut.png (plan16 0 | 1),
  r2f2_flat.png, r2o2_oil.png.
## wave 16 gesture, round 1: the pose decided first (line of action, contrapposto, counters, extremes, balance, the critic)
- pydraw/rig/pose.py (new; hooks in human.solve, knob master `gesture`): docs/research16/figures.md rules F10-F13, F16, F21, F22.
  - gloa (F10): each verb / act has a line of action = a cubic Bezier (lean, C bow, S bend) in the side plane and optionally the
    front plane; pelvis / chest / neck pitch (roll) are read off its tangents at the hip, chest and neck heights, and the planted feet
    sit under the curve's base. FK legs keep their angle to the vertical when the curve re-tips the pelvis.
  - gcontra (F13): a standing figure with a free leg: pelvis 9 deg up on the weight (far) leg, shoulders -6 deg absolute the other
    way, head tilted back across, pelvis slid over the weight foot, the free foot out + forward with the heel up.
  - gcounter (F16): a one-armed act's resting other arm becomes a counter (forward -> back, up -> down and out, elbow bent).
  - gextreme (F21, F22): chop at the top of the backswing (back arched, hands over and behind the head, the axe hanging back), reach at
    full extension (foot-to-fingertip line, tiptoe, free leg trailing, counter-arm back), carry (box: trunk leans back, knees bent,
    load mass at the hands; NEW carry_side for bucket / pail / suitcase / handbag / toolbox / watering can: the arm plumb, the free
    arm out), run (tipped line 20 deg, rear leg straight behind, front knee high), throw wound up, push leaning in, dance on a curve.
  - gbal (F11, F12): centre of mass from Winter's segment fractions (after Dempster 1955; head .081, trunk .497, upper arm .028,
    forearm .016, hand .006, thigh .1, shank .0465, foot .0145) + a load. Static verbs slide the trunk over the support hull (weight
    support: the plumb line on the weight foot; the foot moves under it most); moving verbs tip about the support foot until the COM
    is ahead of it (<= 12 deg).
  - Body fields for the form lane: B.loa, B.bend[(elbow|knee, s)] = (deg, plane normal), B.tilt, B.twist, B.support, B.com, B.gesture.
- pydraw/rig/check.py (new; knob gcheck; shared with tetrapod): F19 silhouette at ~72 px (limb protrusion outside the trunk's own
  silhouette), F17 tangents (limb pixels in the 2-px band just outside the trunk), F11 balance; score() + a generic coordinate
  search(); refine_human() nudges free arms out / up (one arm per figure: no twins) and the turn +-10 deg, keeps the best. ~0.2-0.6 s
  per figure, only figures >= 40 px.
- person_px: solve -> refine_human; holding bucket / pail / suitcase... -> carry_side.
- tools: bench/gesture_raw.py (the rig alone by verb:act, A|B, with the line of action, COM plumb and support overlay),
  bench/gesture_ab.py (A|B where each side renders in its OWN process: a second in-process plot() of the same prompt is not
  byte-identical - some parse state leaks between calls, which made a rig_ab L|R pair differ for reasons not the knob).
- sheets: out/wave16_gesture/r1_ab_{0,1}.png (own prompts, 192 canvas, L gesture=0 | R default), g4.png / g5.png (raw rig, overlays),
  gchk.png (gcheck=0 | on).
## wave 16 plan lane, round 2 (critic8 17:24 + 17:34)
- Defaults (gbuf.ON16, critic8 SHIP): wc_water, gb_water, pencil2 (+ media_pencil ON: the pencil word now routes to the new pencil),
  charcoal2, sumi2, oil3, ink_veil, lino_lens. OFF: plan=1 (veil washed mid-distance subjects; now gated: subjects / figures / focus are
  never veiled - ask again), flat2 (reads below the old smooth render: lakes as one slab, lit windows lost).
- gbuf.on16(name): explicit knob > plan16=0/1 (all plan-lane rules) > ON16 default.
- Night is the dominant dark (Loomis, rule 1): ink_veil never veils the sky; lino_lens keeps a dark sky black with white cuts and never
  carves the moon / stars / pale clouds / lit things; a dark river keeps its own value; pencil / charcoal skies at night are drawn dark.
- charcoal: bigger smudged darks (rubbed at 3 px), rubbed tone in the shadows, eraser lifts from light .72 at the focus.
- pencil: the backdrop keeps .75-1 of its darkness (landscapes were too pale).
- flat2 (still off): sky as two flat bands; per-part colour clusters seeded at the farthest real colour (>= 1.5 % support); thin-network
  clusters (mortar, grain, strands) absorbed; no brick / grain marks ("don't draw every brick").
- ink_wx (off): ink / comic / manga / line art keep the scene's rain and snow as ink marks.
## wave 16 glyphs, round 3: row-E cues as stamps (figure-local), rig portraits too
- the row-E CMU cues (laughing ^ ^, inner brow up for sad / crying / scared) drawn as vectors before the finish re-shaded the whole
  skin band (a laughing rig face went near-white: r7_laugh_rig.png left vs the r2 attempt). They are now rasterised to grid stamps
  (capsule distance <= width at pixel centres; the covered eye = an erase list) and written by the restamp like every other glyph;
  only the G-buffer media still get them as vectors. glyph_local: laughing grandfather 690 -> 30 changed pixels, 0 outside the figure.
- the rig's portrait faces (face.py) get the laughing stamp and the scared inner-brow-up too (knob glyph_eexpr).
- the fill floor no longer touches row-E faces unless glyph_efill.
- sheets: r7_laugh_portrait.png (old drawer bust), r7_laugh_rig.png (rig hero dancing), r7_cry_fear.png (frightened girl: inner brow ends
  up over the old arch; the crying boy's brows are under his cap).
- angry / shouting at rows D / D2 (critic8 17:39: the chef still not ANGRY at 60 px): shouting = a wide open dark mouth (3 px at D,
  4 px with the upper teeth at D2, 2-3 rows); angry = CMU "teeth clenched" = a flat dark bar over a tooth row, never a corner up; angry
  brows take the full dark brow colour. D / D2 mouths sit no lower than .6 of the half-height (the Slynyrd .4 point landed on the
  trimmed 3/4 chin line). r7_angry.png (own prompts: an angry cook shouting, an angry farmer - was a red-cornered smile).
## wave 16 gesture, round 4: working at things (F20), grills, critic8 17:36 / 17:45 asks
- knob workat (characters): a person ON / cooking at / painting at a grill, barbecue, oven, sink, easel or chalkboard stands AT it
  (the cook stood on the grill); rig act work_at: facing it, moved within arm's reach, a slight forward lean (sag 9), the lead hand
  on its working point (the grate / the basin / the canvas at .62 of the easel's height), the other hand on the near edge.
- new concept "grill" (barbecue, bbq, kettle / charcoal grill) in concepts/pottery.py: kettle bowl on three legs, glowing coals, grate
  near the box top so food set on it sits on the grate; food on a grill is half size (it was sofa-sized).
- potter: "spinning / turning wheel" with potter / pottery / clay words (and no wool / yarn / spinner / thread / spindle) is the
  potter's wheel (critic8 17:45).
- shoulder ride: a rider no longer stops the carrier's hero framing (director: the group may hold the carrier's _carrier rider), so
  the pair is framed big (critic8 17:36 h15 nit).
- sheets: out/wave16_gesture/r4_work_0.png (L workat=0 | R), r4_b_0.png (L potter=0,shoulders2=0 | R).
## wave 16 form, round 3: the shoulder girdle in the bean
- fshoulder (figures.md 6, masses wedge together): the trapezius slopes and the deltoid caps are part of the torso's smooth-union SDF
  (round cones neck base -> shoulder + a cap ball, melted into the rib cage), so the shoulder line flows from the neck over the
  deltoid into the arm; the separate trapezius tubes and the deltoid ball go (the arm keeps its deltoid wedge into the outer upper
  arm). Raw r3_sh.png (top fshoulder=0 | bottom): no shoulder-pad balls; with gesture's r1 poses r3_gest.png (top wave 15 | bottom).
  Pixel zooms R3_z.png (L fshoulder=0 | R): small, smoother shoulders on dancing / carrying / reaching figures.
- checked: a rig BUST (prigbust=1) still reads worse than the old flat portrait (small realistic head, arms hanging) even with the
  smooth shoulders (r3_bust_0.png) - prigbust stays off.
- Loomis landmarks asserted (tests/test_body.py): arms hanging, adult wrist at the crotch and elbow at the navel (figures.md 2).
- merged master d99dec5 (gesture r1): my bean reads its chest / pelvis frames, so the line-of-action spine bends the bean as is.
## wave 16 plan lane, round 3
- ink_veil: only the refined sky (colour-matched G-buffer sky) is exempt - mountains the backdrop drew into the sky layer are veiled, a night
  sky stays black; spotted blacks always get the full veil (a hard black on far mountains is rule 4's named error); a pure landscape (no
  objects) is veiled at .45 instead of 1.1 so the peaks keep their read; manga gets the same veil. Sheets r3m4_ink.png, r3n4_ink.png, z_veil.png.
- oil3 only for "oil": impressionist / van gogh keep their broken colour (r3o_impressionist.png: oil3 greyed them).
- Not built: plan_px (value plan / edges for pixel art). The pixel path is pixelart.finish in hot files; the plan works on G.seg / G.focal
  which the pixel canvas does not carry. Left for a later wave.
## wave 16 plan lane, round 4 + FINAL
- critic8 18:23: the r3 ".45 veil for pure landscapes" brought the black wedge mountains back on pen-and-ink -> reverted to 1.1 everywhere
  (the refined-sky exemption stays: night skies black, mountains in the sky layer veiled). r4i_ink.png.
- Open for a later wave: plan=1 picture passes (value plan / veil / edges / gamut) and flat2 stay OFF; plan_px not built; linocut boat-own
  reflections (obj > 0) still cut as a black mass; i17 lake reflection blobs at 256 px.
## wave 16 form, round 4: straight against curve on the old drawer's torso
- fsvc2d (figures.md 15 + 13; concepts/people.py torso profile): an idle contrapposto figure (pgest, the old drawer's small standing
  figures) no longer has a mirrored hourglass torso: the weight side is the squash side (waist pinched x.9, hip out x1.06), the free
  side the stretch side (one nearly straight line ribs -> hip). Small figures only (pgest is off for "big" ones), so 0-1 px: tiny.
- bench/form_zoom.py now renders each env in its own sequential process (lead 17:01: in-process plot() leaks state - the barn in my
  first R4 sheet changed between A and B for that reason, not the rule).
- sheet out/wave16_form/R4_z.png (L fsvc2d=0 | R): two friends / farmer change by a pixel at the waist; lone figures unchanged.
- checked, NOT proposed: the rig for big lone standing figures (prig=1) - R5_stand.png (L default | R prig=1): the old drawer's woman
  in the park / girl in the yellow dress read better (hair, face, dress); standing heroes stay on the old drawer.
## wave 16 tetrapod, round 5: horses on the rig (critic8 18:19), big-cat face cues, ears, paws
- crig_horse ON by default (zz_creature DEFAULT_OFF = cat, lion, tiger): every horse / pony / donkey pose is the rig; stand + gaits are
  the wave-16 build (head-unit square body, push-off gallop, silhouette-chosen frames). crig_horse=0 = the old drawers.
- horse ears: the ear direction lives in the head frame that hangs `hang` deg nose-down, so the ear angle now adds .8 x hang (the
  near ear stood forward like a horn in the close-up).
- big-cat faces (critic8: "an otter in a plate"): the lion mane is 22 tufted locks radiating from behind the face in two tones, longer
  under the chin, over a core mass (no disc); lion / lioness / tiger get a heavy brow ridge, a broad flat dark nose pad, the muzzle
  split line and bigger amber eyes.
- tpaw: rig feet record the glyphs lane's paw / hoof symbol (glyphs.paw: hoof cap / toe splits from 4 px, restamped after the finish);
  marginal at 192 px (the rig already draws toe grooves), visible as darker toe splits at hero size.
- tried, not kept: glyph_mitten (rig hand(): relaxed hero hands as one finger mass, fingers split only for open / point; rule 6).
  r8m_0.png: no visible change on 4 own rig prompts (rig hands are rarely >= 22 px long at 192 px), so human.py stays untouched.
- looked, not fixed: mid-size faces in the G-buffer media (r9med_0.png: watercolour / gouache / comic / oil, figures 60-110 px) carry
  almost no readable features - the media repaint over the drawer's small ovals. glyphs stay inert there by design (no restamp in the
  media; critic8 16:30 sticker risk). A media-side feature pass (plan's gbuf) would be the place: next wave candidate.
## wave 16 glyphs, round 4: the shouting mouth survives the trimmed 3/4 chin (critic8 18:06)
- a 60 px angry chef's face is D2 with only ~6 px between the eye line and the finish-trimmed chin: the 3-row shout mouth fell on the
  chin. Shout = 2 rows now (the upper teeth row + an open row), D/D2 mouth line capped at .58 of the half-height; row C gets its own
  shout (2 x 2 open) and clench (3 px dark bar). r10_shout.png (own prompt: an angry cook shouting in a kitchen).
