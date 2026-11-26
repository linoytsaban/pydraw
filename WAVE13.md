# Wave 13: from "recognisable" to "good" (pure code only)

Master is decb488 (Space linoyts/pydraw runs it). Read WAVE11.md + WAVE12.md for the rules; they all still apply:
rules only (no learned models, weights or image files in generation), CPU only (never the GPU), your own worktree,
commit but never push, small hooks in shared files, knob per new rule (PYDRAW_EXP name=0 turns it off), honest notes.

## Why this wave is different
Nights 1-3 mostly fixed prompt failures one at a time ("the ring is missing", "lavender is green"). That raised
prompt following, but the pictures still look like a rule system: a subject centred on a meadow strip, mannequin
people, flat lighting that differs per concept, every scene the same depth. To get near baseline image quality the
next gains come from SYSTEMIC levers - one rule that improves every picture - not from the 600th special case.
Each lane below owns one lever. Think creatively; borrow from how human artists, cinematographers, pixel artists
and game engines actually work. Ambitious ideas are welcome, as long as they stay pure code.

## Lanes
- critic5: the quality bar. Builds a frozen 48-prompt QUALITY set (not prompt-following: ordinary pretty prompts -
  portraits, landscapes, animals, interiors, still lifes, story scenes) + a 1-5 rubric (form/volume, lighting coherence,
  composition/depth, figure quality, materials, palette, overall "would a person keep this picture"). Scores master by
  LOOKING, posts the five weakest dimensions with example tiles, then reviews every lane's before/after sheet on that
  set and fresh prompts. Also owns the critic4 backlog list (BOARD 03:53-04:30): routes items to lanes. Does not code
  generation. Is the voice of "is it actually better".
- form: one lighting model for everything. Every drawn object gets volume from its own silhouette (e.g. pseudo-normals
  from a distance transform of its mask, a scene key-light direction from the sun/lamp/mood, terminator band, rim
  light against the sky, bounce light from the ground colour, contact shadows / AO where things touch), so all
  concepts share one light instead of each painting its own shading. Pixel finish first (keeps the flat cel-band
  look: quantise the light into 3-4 bands), smooth renderer second.
- director: composition and depth. Camera and staging rules a cinematographer would use: subject placement
  (thirds, lead room, eye line), foreground framing elements (branches, grass blades, window frames), 3+ depth planes
  with atmospheric perspective, horizon height chosen per shot, overlap instead of side-by-side lineups, varied shot
  types (wide / medium / close / low / high) chosen by what the prompt is about. Plus an art-director search: render
  several cheap layout candidates and pick the best with rule-based scores (subject readable at thumbnail size,
  value contrast subject vs background, no tangents/collisions, balanced mass). Keep candidate count small (CPU).
- figures: people and animals that look drawn by an artist, not built from boxes. A shared articulated rig
  (tapered limbs, joints, gesture line / line of action, weight shift, overlapping limbs), better heads and faces at
  small sizes (pixel-art face conventions), hands that read, clothing that drapes; a quadruped rig with per-species
  proportions. Both renderers where it is cheap, pixel first.
- world: materials and settings. A small material vocabulary every concept can call (wood grain, fur/feather
  clusters, foliage clumps, rippled / reflective water, stone, fabric, metal highlights, glass), and the settings
  critic4 found missing (lavender / wheat / sunflower fields, canyons, market squares, rooftop gardens, blue hour,
  "giant"/"towering" scale words). Materials should plug into form's lighting.

## Talking to each other (the point of this wave)
Board: /home/ubuntu/pydraw/out/night/BOARD.md (append only, `## HH:MM UTC [from -> to] subject`, read the real clock
with `date -u +%H:%M`). Round 0 for everyone: post a short PROPOSAL (the 2-3 ideas you believe move quality most, why,
how you will know) before coding, and read the others' proposals; disagree on the board when you think a lane is
chasing the wrong thing. form, director, figures and world overlap (light vs materials, staging vs figure poses):
agree interfaces on the board (e.g. form exposes a per-object light pass that world's materials and figures call).
After each round: before/after sheet path + MERGE ME <sha> on the board. The lead (main session) merges after gates.
Hot shared files: post CLAIM before editing, RELEASE after commit: pydraw/layout.py, pydraw/understanding*.py,
pydraw/compose*.py, pydraw/pixelart.py, pydraw3d/__init__.py.

## HARD resource limits (the 03:19 UTC global OOM was ~2,350 render workers from parallel sweeps; it also killed
the user's GPU training job)
- at most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a
  subprocess per render, never several sweeps at once. Prefer one sequential process.
- before any sweep > 20 renders: `free -g` available must be > 60; otherwise wait or render fewer.
- crash sweeps over 100+ prompts: leave to the lead.
- disk is ~95% full: sheets small (tiles <= 192 px), delete scratch renders, no downloads. Outputs in out/wave13_<you>/.

## Gates before every MERGE ME
`PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` (+ the test files you touched) and
`PYTHONPATH=. python bench/check_parse_regress.py` (611/613 known; any other change must be intended and named).
Judge by LOOKING at your PNGs (Read tool). Never tune on bench/creative_frozen.txt, held-out nouns, or critic5's
QUALITY set prompts verbatim.
