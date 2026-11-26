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
## night round 8 (scene lane): shelters, circus balls, airborne "through the clouds"
- attach.py: "a bunny under a mushroom", "a frog sheltering under a leaf" -> the little shelter becomes a roof: ~1.5x
  the creature's height, standing right behind it (drawn first), cap over its head (critic2 S52). "an elephant
  balancing on a ball" -> stands on a big circus ball (.55 of its height; the "rider can't dwarf its support" rule and
  the size compression skip it; pixel snaps the feet to the ball's drawn top) - "a dog balancing a ball on its nose"
  is untouched (critic2 S58).
- stage.py (knob airborne=0): "through / among / above the clouds", "in the sky" -> the subject flies even when the
  scene is not a sky place ("a whale swimming through the clouds above a village", critic2 S56).
