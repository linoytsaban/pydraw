# Wave 14: the first "keep 4" pictures (pure code only)

Master is 6ec2c19 (Space linoyts/pydraw runs it). Read WAVE11.md, WAVE12.md and WAVE13.md: every rule there still applies
(rules only, no learned models / weights / image files in generation; CPU only, never the GPU; your own worktree; commit but
never push; small hooks in shared files; one knob per new rule, PYDRAW_EXP name=0 turns it off; honest notes).

## Where we are
critic5's QUALITY48 (bench/quality48*.txt/csv, sheets out/wave13_critic5/) moved pixel mean 2.61 -> 2.82 and "keep" 2.38 -> 2.69
in wave 13 (director framing > world settings > figures > form polish). No tile reaches keep 4 yet, and 3D stayed at 2.74
because no lane touched it. Wave 13's systemic levers (formlight.py, director.py, planes.py, matpx.py, qrig) are now shared
infrastructure: build ON them, do not fork them.

## The goal of this wave
Get the first tiles to keep 4 and lift the two categories that are still dragging: still lifes (~1.8 keep) and 3D.
Think like an illustrator: a picture people keep has a clear subject, a believable light/weather mood that matches the
words, readable detail where the eye lands, and nothing that looks broken. Ambitious ideas welcome, as long as they stay code.

## Lanes
- critic6: the quality bar (continues critic5's role; read its NOTES and BOARD posts 17:17 and 17:36 UTC). Re-scores master on
  QUALITY48 at start and after each batch lands, reviews every MERGE ME by looking at before/after sheets on QUALITY48 and fresh
  prompts, routes backlog items, names the tiles closest to keep 4 and what blocks each. Extends QUALITY48 3D coverage if 12 is too
  few to see change. Does not code generation.
- stilllife: still lifes as a category. Containers draw their contents (bowl of fruit, vase of roses, basket of apples, jar of
  sweets, plate of food), stacked/heaped arrangement with overlap, a tablecloth that drapes over a table edge (folds, hanging
  hem) instead of cushions, books with spines/colour variety, the classic still-life camera (eye a little above the table, table
  edge as foreground, window light from one side, dark backdrop option). Use form's light and world's materials (glass, ceramic,
  fruit skin gloss).
- skies: the prompt's light and weather words pin the scene. "under a blue sky", "at noon", "at dusk/night", "in a storm", "in the
  rain", "in fog/mist", "snowing", "overcast", "golden hour": time of day, sky, key light, palette and weather particles must all
  agree (rain streaks + wet reflections, storm clouds + dark sea + spray, fog as depth-dependent haze that keeps the subject readable,
  never an empty grey frame). Own the precedence rule (explicit words beat mood defaults). Coordinate with form (key light) and
  director (planes/haze) via the board.
- stage3d: 3D gets the wave 13 gains. Port director's hero framing, thirds/lead room, stagger instead of lineup, foreground framing
  and shot choice into pydraw3d (camera.py and placement), plus form's ideas where cheap in the ray-marcher (one key light from
  the scene, rim against sky, contact AO, atmospheric depth). Measure on critic6's 3D tiles. Keep the numpy fallback working and
  the gcc kernel fast.
- figures2: people at hero size. Faces that read (eyes, brows, mouth, nose shading per pixel-art conventions, a few expressions),
  hands that read at medium size, hair shapes, steel armour base colour (agreed form/figures item, BOARD 16:52-16:54), clothing
  folds. Also: colour words on animals ("ginger cat" was grey) and resting poses (sleeping, curled, lying), and symmetric
  "bookend" staging (kids round a sandcastle, dogs by a kennel) solved with overlap/occlusion, not shrinking.

## Talking to each other
Same board, same protocol: /home/ubuntu/pydraw/out/night/BOARD.md (append only, `## HH:MM UTC [from -> to] subject`, real clock
via `date -u +%H:%M`). Round 0: a short PROPOSAL (2-3 ideas that move quality most, why, how you will know) before coding; read the
others' and push back where a lane is chasing the wrong thing. skies/form-light/director-haze and stilllife/world-materials overlap:
agree hooks on the board. After each round: before/after sheet path + MERGE ME <sha>. The lead merges after gates.
Hot shared files (CLAIM before editing, RELEASE after commit): pydraw/layout.py, pydraw/understanding*.py, pydraw/compose*.py,
pydraw/pixelart.py, pydraw/formlight.py, pydraw/director.py, pydraw3d/__init__.py, pydraw3d/camera.py.

## HARD resource limits (unchanged; a past global OOM killed every session on the box)
- at most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a subprocess
  per render, never several sweeps at once. Prefer one sequential process.
- before any sweep > 20 renders: `free -g` available must be > 60; otherwise wait or render fewer.
- crash sweeps over 100+ prompts: leave to the lead.
- disk is tight: sheets small (tiles <= 192 px), delete scratch renders, no downloads. Outputs in out/wave14_<you>/.

## Gates before every MERGE ME
`PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` (+ the test files you touched) and
`PYTHONPATH=. python bench/check_parse_regress.py` (611/613 known: book stack, village street; any other change must be intended
and named). Judge by LOOKING at your PNGs (Read tool). Never tune on bench/creative_frozen.txt, held-out nouns, or the QUALITY48
prompts verbatim (use your own prompts of the same kind; critic6 scores QUALITY48).

## Addendum (user direction, 19:45 UTC): HOW we draw matters more than WHAT we cover
Wave 14 is not about adding concepts. For every lane, the main question is: how can the things pydraw already draws be
drawn far better? Treat each concept as a drawing problem an artist would solve: construction (simple volumes first, then
form), shape language and silhouette design, value structure (a clear 3-5 value plan before colour), edge control (lost and
found edges, sharp where the eye lands, soft elsewhere), line weight that varies, deliberate detail placement (detail
budget near the focal point, simplification away from it), colour temperature shifts in light vs shadow, texture as
direction-aware strokes rather than noise. Study how pixel artists, illustrators, painters and game artists get the effect
and encode that METHOD as a reusable rule, so one change improves hundreds of concepts at once. Before/after sheets should
show existing concepts drawn better, not new ones. Be ambitious: rewriting a drawing path from scratch is allowed if the
result is clearly better, behind a knob, with the gates green.

New lane - craft: the drawing method itself, across all concepts. Candidates (pick by evidence): a brush/stroke engine that
paints forms with oriented strokes following the surface (pseudo-normals from formlight) instead of flat fills; a value-plan
pass that groups the picture into 3-5 values and pushes subject vs background contrast; edge control (lost/found edges,
selective outlines with varying weight); focal-point detail budgeting; per-concept silhouette refinement (shape design
rules: big-medium-small, tangents, readable negative space). Works with every lane (they call its methods), CLAIMs
hot files like everyone else.
