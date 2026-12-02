# Wave 19: plan the picture before drawing it (pure code only)

Master is 3931ff5 (research 19 committed). Read WAVE11-18.md: every rule there still applies. Generation is rules only:
no learned models, weights, scanned meshes or image files in the generation path. CPU only, never the GPU. Work in your
own worktree. Commit, but never push. Every new behaviour gets one knob, and PYDRAW_EXP name=0 turns it off. Honest notes.

## Why this wave
Research 19 (docs/research19/SYNTHESIS.md, page https://claude.ai/artifact/Vnihqx3k284RQeQz1ZaZNW) read the drawing and
painting guides and copied eight free-licence pictures. Every lane found the same thing: pydraw draws objects first and
lights them afterwards; artists plan the picture first. Switching off the whole-picture value plan cost more than every
other decision combined. Marks, texture and dither matter only once the values are right.
The user: do a better job on what the vocabulary already covers. No new subjects this wave.

## Read first
- docs/research19/SYNTHESIS.md (rules A1-E19, numbered below as R1-R19), then the lane reports it cites for your rules.
- out/copy19/<lane>/: sheets, measure.py, kit.py and the hand-placed copyB scripts. Reuse METHODS, never the hand-typed
  coordinates, palettes or shapes of one picture. Every number in code is a range from several sources, cited in a comment.
- The 56 baseline renders out/waves_page/img/w16_*.png and their per-render diagnoses in the research reports.
- Measuring code: docs/research19/comp/critic.py, out/research19/scripts/compute/pcritic.py, out/copy19/*/code/measure.py.

## Lanes
- **plan** (R1-R6, R12, R13): new pydraw/picplan.py: the light key record per picture from the prompt's own time and
  weather words (no unasked sunset or night), value bands by plane and depth layer, notan check and repair, the subject on
  a value break, one focal winner (emitters yield), the chroma budget. Practical lights (lamp, fire, candle, window): dark
  room, inverse-square rings, projected window pool. Fix atmos.night_room's blue multiply. Also the CLAIM FILE: every render
  can write <out>.claim.json (subject mask bbox and pixel share, object ids, depth layer per id, emitters, light key) when
  PYDRAW_CLAIM=1, the way portraits write lm.json. Post its schema on the board in the first hour; other lanes and the
  critic read it. Knobs pp_key, pp_values, pp_notan, pp_break, pp_winner, pp_chroma, pp_practical.
- **compose** (R7-R11): new pydraw/thumbs.py: 20-60 candidate layouts as 64 px value masks, scored with these rules plus the
  director's existing box terms (about 2 ms each), render only the winner. Horizon, floor line and table edge out of
  0.42-0.58; subject size and placement by shot; counterweight; contact shadow under anything standing; no tangents, no
  crops at joints; repetition with variation. Knobs cmp_thumbs, cmp_horizon, cmp_place, cmp_contact, cmp_tangent, cmp_repeat.
- **content** (R14): the prompt is a contract. Fix: "3d render" tokenised as "3 d"; mountains vanish next to "pine forest";
  "small boat" becomes a sailboat; colour words bind to the wrong noun; unknown "door", "empty", "through"; sleeping cats
  stand; bedroom without a bed; farm without a barn; storm lighthouse unlit; city street without a street; the sun in the
  rainbow's sky. Add bench/contract.py: every named object and pose present in the id buffer / claim file. Parse regress
  must stay 611/613. Knob ct_contract for any behaviour change outside a plain bug fix.
- **nature** (R15): trees as 3-7 clumps with sky holes and three values; mountains as ridges with lit and shadow planes in
  stepped depth and one dominant peak; clouds shrinking toward the horizon; water as sky plus straight-down reflections,
  glitter only under a visible light; weather by required signs (snow on every upward surface, surf in a storm, streaks
  on a wet street, sun behind the viewer for a rainbow). Knobs nt_*.
- **things** (R16): still life (3 or 5 objects, one star object, 3 heights, overlaps, off-centre triangle, every rim an
  ellipse from one eye level; fix stilllife._bg_colours random dark backdrop and yb_target .4-.5 table edge); interiors (an
  eye level and a real floor, grouped clutter); buildings (two walls in 3/4, three values, 40-70% of night windows lit in
  varied warm tones); animals in scenes with one designed pose silhouette per verb that reads at 32 px. Knobs th_*.
- **media** (R17-R19): contour only on silhouettes and occlusions; pixel 16-32 colours from per-material hue-shifted ramps
  (fix the still life and kitchen pixel renders w16_31/36/37/38/39/41 with 319-1366 colours); watercolour paper and hard
  dried edges; linocut black masses; engraving and pen tone by line width; comic spot blacks; woodblock flat steps; route
  "flat vector" (OFF_BY_DEFAULT = {"flat"} in media_ink.py); marks last, scaled to the picture's value variation. Knobs md_*.
- **critic12** (already running, branch w19-critic12): builds a MODEL critic (allowed, judging only) and its calibration
  set, and freezes bench/critic12/dev60.txt (60 dev prompts) plus a private held-out set. Model scoring waits until the GPU
  is free; until then lanes gate with the measured numbers below and by looking.

## Order and overlap
plan and compose shape every picture; nature, things and media build on the plan record. plan posts the light key and
claim-file API first; until it lands on master, the other lanes keep their own changes knob-gated and plan-independent.
Where two rules touch the same function, the owner below edits it and the other lane asks on the board.

## Ownership and hot files
- plan: pydraw/picplan.py (new), atmos.py, mood.py, formlight.py. compose: pydraw/thumbs.py (new), director.py, layout.py,
  stage.py. content: understanding.py, language.py, lexicon.py, open_vocab.py, imagine.py, bench/contract.py. nature:
  skies.py, world.py (nature parts), planes.py. things: stilllife.py, scenes.py, characters.py (animal poses only),
  craft.py. media: media_*.py, pixelart.py, pixelcraft.py, matpx.py, ramps.py, styles.py.
- Anything else in the hot set (pydraw/__init__.py, canvas.py, compose*.py, gbuf.py, character2d.py, pydraw/figure/,
  pydraw3d/) is CLAIM before editing, RELEASE after commit. pydraw/figure/ (portraits) is out of scope.

## Talking to each other
Same board: /home/ubuntu/pydraw/out/night/BOARD.md, append only, `## HH:MM UTC [from -> to] subject`, real clock from
`date -u +%H:%M`.
- Round 0 = a short PROPOSAL: which rules first, which renders you will fix, which numbers should move.
- Each round: the sheet path (you LOOKED), the rules implemented (cite them), before/after numbers, then MERGE ME <sha>.
  The lead merges after gates.

## How to show it is better (until the model critic runs)
- Before/after sheets on the dev prompts (bench/critic12/dev60.txt once the lead posts it on master; until then the 56 w16
  prompts), at least 12 prompts across your subjects, pixel plus at least two other media, the same seeds.
- Numbers from the research-19 measuring code that your rules target (squint value map, notan shares and gap, value range,
  plane/layer order, saturation share, palette size, subject ring contrast, competitor contrast), before and after.
- Never tune on out/critic12/heldout_private.txt; do not open it.

## Defaults and safety
- Pixel art stays the default output and must not regress (QUALITY48 and the dev prompts).
- Every change ships behind its knob, default OFF, until the lead turns it on after numbers AND a look (and later the
  model critic) say better.

## HARD resource limits
- At most 2 render worker processes per agent: multiprocessing.Pool(2) max, never nested pools, never a subprocess per
  render, never several sweeps at once.
- `free -g` available must be above 60 before any sweep over 20 renders.
- No render above 1024 px. float32 or uint8 arrays. No models of any kind in your code or your checks.
- Crash sweeps over 100+ prompts are left to the lead.
- Disk is tight (about 45 GB free): keep out/wave19_<you>/ under 300 MB. Never write to /dev/shm.

## Gates before every MERGE ME
- `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus the tests you touched (add
  tests/test_<module>.py for new modules).
- `PYTHONPATH=. python bench/check_parse_regress.py`: 611/613 known (book stack, village street).
- Judge by LOOKING at your PNGs, and by the numbers.
- Commit as: git -c user.name=linoytsaban -c user.email=linoy.tsaban@gmail.com commit, with the trailer
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No em dashes in anything you write.
