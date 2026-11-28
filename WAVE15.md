# Wave 15: real anatomy, and illustration beyond pixel art (pure code only)

Master is d4ee5d8 (wave 14 closed; Space linoyts/pydraw still runs 6ec2c19). Read WAVE11-14.md: every rule there still applies
(rules only, no learned models / weights / image files in generation; CPU only, never the GPU; your own worktree; commit but
never push; small hooks in shared files; one knob per new rule, PYDRAW_EXP name=0 turns it off; honest notes).

## What the user said after looking at wave 14
"I do see an improvement, the smooth gradient lighting around the candle is quite impressive. Animal and people anatomy is
still quite lacking. Think big, think creative, think how we can achieve good quality illustrations, not only in pixel art / 3D
style." This is a project of a lifetime: take the ambitious route when it is the right one.

## The two big moves
1. Anatomy that an artist would sign off. Today people are capsules/ellipses drawn straight to the canvas and animals are
   per-concept sprites, so proportion, pose, overlap and foreshortening are hand-tuned per case and break on new verbs.
   Build figures the way artists and animators do: a skeleton with real proportion canons (heads-tall, landmark ratios,
   species tables), masses hung on it (rib cage, pelvis, skull, muscle groups as simple 3D volumes), posed in 3D from
   the verb (gesture line, weight, contact with ground/objects via 2-bone IK), then projected. One rig, three outputs:
   the pixel renderer, the new illustration renderers, and pydraw3d (the same volumes as SDF primitives).
2. Illustration styles that look made by hand. Today "watercolor", "oil", "sketch", "comic" are post-filters on finished
   pixels (pydraw/styles.py), so they can never look like the medium. Real non-photorealistic rendering works from scene
   knowledge: a G-buffer per pixel (object id, part id, material, depth/plane, pseudo-normal, light, base colour, focal
   weight), then a medium simulation that paints from it. The literature is all pure code: Saito-Takahashi G-buffers,
   Hertzmann's painterly rendering (curved strokes from coarse to fine along isophotes), Curtis et al. computer-generated
   watercolor (pigment pooling, edge darkening, granulation, glazing), Kubelka-Munk pigment mixing, Winkenbach-Salesin
   pen-and-ink (hatching that follows form, tone by stroke density), Gooch warm/cool shading, suggestive contours.
   Target looks: watercolor storybook, ink line + wash, gouache/oil painting, clean modern flat/vector editorial
   illustration, pencil, linocut/woodcut. Each must read as that medium at a glance AND keep the scene readable.

## Lanes
- critic7: the quality bar (continues critic6; read its FINAL posts). Freezes at d4ee5d8, BEFORE anyone tunes:
  (a) ANATOMY24: 24 new prompts, people and animals doing verbs (sleeping curled cat, horse galloping, dog sitting,
  woman kneeling in a garden, man riding a bicycle, child reaching up, deer drinking at a stream, bird in flight, ...),
  rubric dims proportion / pose-matches-verb / construction (reads as volumes) / silhouette / extremities (hands,
  faces, paws, hooves); (b) ILLUS: 16 QUALITY48 prompts x the styles named above (frozen prompt list; style word
  appended), rubric dims medium-fidelity (does it look like real watercolor/ink/...?) / readability / craft / keep.
  Re-scores pixel QUALITY48 + 3D24 + the new sets after each batch, reviews every MERGE ME by looking, routes backlog
  (critic6's wave-15 agenda items 2, 4, 5, 6 have no lane this wave: route the ones a lane can absorb). Does not code generation.
- gbuf: the foundation for both moves, lands FIRST. (1) A numpy-backed canvas path so drawing at 512-1024 px is fast
  (today Canvas is lists of lists; keep the old path behind a knob and keep pixel output identical unless intended).
  (2) `gbuffer(text, seed, size)` -> dict of HxW arrays: rgb (unsnapped), obj id, part id, material id, plane/depth,
  pseudo-normal (from formlight), light/value, concept per id, focal weight; documented in pydraw/gbuf.py so style and
  anatomy lanes build on it. Post the API on the board in round 0 and land round 1 within ~2 hours; style lanes start on
  your interim branch. Then: the `style=` plumbing in plot() so a medium renderer can take over from the G-buffer.
- ink: line and shape media. Contours from id/part/depth/normal discontinuities with weight that varies (thick
  silhouette, thin interior, tapered ends, lost edges in light), hatching/cross-hatching whose direction follows form and
  density follows value, ink + wash, comic/manga (spotted blacks, screentone), clean flat vector editorial illustration
  (shape design, limited palette, no outline or coloured outline), linocut/woodcut (carved white lines following form).
- paint: wet and opaque media. Watercolor (layered glazes, wet-in-wet blooms, edge darkening, granulation, paper
  texture, white of the paper as the highlight, soft lost edges away from focus), gouache/oil (Hertzmann-style stroke
  painting: big brush first, smaller strokes only where detail matters, stroke direction along form, impasto highlight),
  pencil/charcoal. Colour mixing via Kubelka-Munk or a cheap approximation so glazes darken like pigment, not like RGB.
- people: the human rig. Proportion canons (adult/child/elder, male/female, 6.5-8 heads), skeleton + masses, verb ->
  pose library (stand, walk, run, sit, kneel, lie, sleep, reach, hold, carry, ride, read, knit, dance, fish), contacts
  via IK, hands with readable fingers at medium size, heads/faces constructed (Loomis), clothing as volumes over the
  body with folds at joints. Rendered through the G-buffer so every style gets it; a pixel path that is at least as good
  as today; SDF export for pydraw3d.
- animals: the creature rig. Species tables (horse, dog breeds, cat, fox, deer, bear, cow, rabbit, duck/goose, owl,
  songbird, fish at least): skeleton proportions, digitigrade/unguligrade legs, neck/spine curves, gaits as keyframes
  (walk, trot, gallop phases), resting poses (curled sleep, sitting, lying sphinx/side), birds perched and in flight
  with feather groups. Same three outputs as people. Coordinate shared rig code with people on the board (one rig core).

## Talking to each other
Same board and protocol: /home/ubuntu/pydraw/out/night/BOARD.md (append only, `## HH:MM UTC [from -> to] subject`, real clock
via `date -u +%H:%M`). Round 0: a short PROPOSAL (2-3 ideas that move quality most, why, how you will know) before coding;
read the others' and push back. gbuf posts the G-buffer API first; ink and paint agree on the medium interface; people and
animals agree on the rig core. After each round: before/after sheet path + MERGE ME <sha>. The lead merges after gates.
Hot shared files (CLAIM before editing, RELEASE after commit): pydraw/__init__.py, pydraw/canvas.py, pydraw/layout.py,
pydraw/understanding*.py, pydraw/compose*.py, pydraw/pixelart.py, pydraw/formlight.py, pydraw/director.py,
pydraw/characters.py, pydraw/character2d.py, pydraw/styles.py, pydraw3d/__init__.py, pydraw3d/camera.py.

## Defaults and safety
- Default output stays pixel art: the new media renderers activate from style words in the prompt (and a style
  argument), so pixel QUALITY48 must not regress. Old style filters stay reachable behind knobs until critic7 says the
  new renderer is better for that word.
- New rigs replace old figures behind knobs and only where critic7 sees them better.

## HARD resource limits (unchanged; a past global OOM killed every session on the box)
- at most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a
  subprocess per render, never several sweeps at once. Prefer one sequential process.
- before any sweep > 20 renders: `free -g` available must be > 60; otherwise wait or render fewer.
- high-res buffers: keep arrays float32/uint8, free them after use; no render above 1024 px.
- crash sweeps over 100+ prompts: leave to the lead.
- disk is tight: sheets small (tiles <= 256 px for media styles, <= 192 px pixel), delete scratch renders, no downloads.
  Outputs in out/wave15_<you>/. Never write to /dev/shm.

## Gates before every MERGE ME
`PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` (+ the test files you touched) and
`PYTHONPATH=. python bench/check_parse_regress.py` (611/613 known: book stack, village street; any other change must be intended
and named). Judge by LOOKING at your PNGs (Read tool). Never tune on bench/creative_frozen.txt, held-out nouns, or critic7's
frozen prompts verbatim (use your own prompts of the same kind).
