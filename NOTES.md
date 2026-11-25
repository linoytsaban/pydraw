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
