# Wave 18: draw people the way the master copies showed us (pure code only)

Master is 532d308 (wave 17 closed). Read WAVE11-17.md: every rule there still applies. Generation is rules only: no
learned models, weights, scanned meshes or image files in the generation path. CPU only, never the GPU. Work in your own
worktree. Commit, but never push. Every new behaviour gets one knob, and PYDRAW_EXP name=0 turns it off. Honest notes.

## Why this wave
Wave 17 built a 3D anatomy sculpt (pydraw/anatomy/) part by part. The user judged the heads "truly awful". We then copied
four real portraits in pure code (out/copy17/, page https://claude.ai/artifact/KceMjvqxu7aSiv7onhB8Wo). pydraw's copies
were far off in every style; hand-placed 2D copies came close. The user: "they look so much better! lets see how we can
now use this to improve our system."

The catch: those 2D copies were hand-placed for ONE picture each. This wave turns their METHODS into general rules that
draw any person from a prompt, and proves it on prompts and references the builders never saw.

## Read first
- docs/research18/copy_rules.md: the rules (C1-C9 common, A1-A7 anime, I/O/H/R/F ink, P-R1-10 painted, X1-X11 pixel) and
  the critic proposal. docs/research18/copy_synthesis.md: the summary.
- out/copy17/<style>/: each study's sheet.png and code/. Reusable code: anime/code/kit2d.py, painted/code/paint.py, the
  stroke/streamline primitives in ink/code/copy_b.py, pixel/code/copyB.py primitives, every measure.py.
- NEVER reuse the hand-typed coordinates, palettes or glyph pixel patterns from copy*_b.py / copyB.py. They describe one
  picture. Canon numbers must come from ranges across several references or from docs/research16-18, and every
  person must vary with prompt words and a seed.
- docs/research17/units/ (anatomy facts still hold; the 3D sculpt is now only a pose/occlusion helper).

## The new system: pydraw/figure/ (2D-first, 3D-assisted)
Draw a person the way the copies did, in the artist's order, from a style canon:
1. LAYOUT: a 2D landmark layout from the style canon (head units, ranges), the person's params (age, sex, build, hair
   style and colour, skin tone, seed) and the pose (yaw/pitch/roll; for turned views, project the landmarks of the
   wave-17 3D head, pydraw.anatomy.head, so 3/4 views are geometrically right).
2. VALUE PLAN AND PALETTE: bands and a shared per-style palette before anything is drawn (C1, X1-X3, P-R1).
3. MASSES: hair mass, face plate, neck, shoulders and clothes as designed 2D shapes in z order.
4. DESIGNED SHADOWS: offset/clip shapes (A2, P-R2, X7), per-material shadow tones (A3).
5. FEATURES: a glyph library per style and per size (A4, F1-F3, P-R3, X8), parameterised (gaze, roll, openness, age).
6. HAIR: a hair LAYOUT (parting, cap, bangs, side locks, back mass, tips, as data) shared by all styles, drawn per style:
   ribbons with a dark half + zigzag highlight (anime), flow-field streamlines with a value field (ink), value masses +
   lit-side strokes (painted), 2-3 locks with seams and clustered highlights (pixel). Six styles of hair: short, long
   straight, shoulder bob, ponytail, curly, bun (docs/research17/units/hair2.md).
7. MEDIUM MARKS AND EDGES: ink pass in z order, edge budget, pen strokes, brush marks, pixel-perfect lines (C6, C7).
Scope, in order: head + neck + shoulders portraits (front and three-quarter), then half body. Full figures only if the
portrait is accepted. Neutral expression and a gentle smile only.

## Lanes
- **kit**: owns pydraw/figure/__init__.py, kit.py (shapes with analytic anti-aliasing, tapered strokes, clip masks, hatch
  families, flow-field streamlines, pixel polygons/Bresenham/glyph stamps), canon.py (per-style canon tables with
  ranges), layout.py (params + pose -> landmark layout, 3D projection for turned views), hairlayout.py, value.py (value
  plan and palette helpers), and the plot() wiring (a portrait path for portrait / close-up / head-and-shoulders /
  bust prompts, per style, knob fig2d). Post the kit and layout API on the board in the first hour; the style lanes
  build on it. CLAIM hot files before wiring.
- **anime**: owns pydraw/figure/style_anime.py (cel / cartoon / comic / manga words). Rules A1-A7.
- **ink**: owns pydraw/figure/style_ink.py (pen and ink, pencil, charcoal, engraving words). Rules I, O, H, R, F.
- **paint**: owns pydraw/figure/style_paint.py (painted, oil, watercolor, gouache, realistic portrait words). Rules P-R1-10.
- **pixel**: owns pydraw/figure/style_pixel.py (the DEFAULT style). Rules X1-X11, glyph sets scaled by face width from
  16 to 96 px faces; the small sizes inside scenes come after the portrait.
- **critic10**: owns bench/figcritic/ (Tier 1 and Tier 2 from copy_rules.md, built from the four measure.py scripts).
  - Round 0: collect a reference bench of licensed portraits (CC0 / public domain / CC-BY / CC-BY-SA, licence and URL
    recorded) per style, 8-12 each, in out/refbench/<style>/ (NOT committed; commit only bench/figcritic/refs.json
    with URLs, licences, crops). Split each style into DEV (lanes may look) and HELD-OUT (only critic10).
  - Compute Tier 2 style statistics from DEV and HELD-OUT and commit the numbers (JSON), never images.
  - Freeze PORTRAIT24: 24 prompts (6 per style; varied age, sex, hair style and colour, skin tone, front and 3/4)
    and FRESH12 (private, other words). Score the baseline at 532d308.
  - Score every MERGE ME with numbers first (Tier 2 per style, Tier 1 against held-out refs at matched pose when
    possible), then a look score, and say which number failed. No verdict without numbers.

## Rules against overfitting
- A style lane may look at DEV references, never HELD-OUT, never FRESH12.
- No coordinates, palettes or glyph patterns typed from one reference. Canon values = ranges across references or the
  research docs, cited in the code comment.
- Every MERGE ME shows a sheet of at least 8 different people (age, sex, hair, skin, pose) from prompts, not one face.

## Ownership and hot files
- pydraw/figure/ is new: each file has the one owner above; ask on the board before touching another lane's file.
- Hot files as in WAVE17 (CLAIM before editing, RELEASE after commit), plus pydraw/rig/person_px.py and
  pydraw/anatomy/*.py (read-only for this wave unless CLAIMed).

## Talking to each other
Same board: /home/ubuntu/pydraw/out/night/BOARD.md, append only, `## HH:MM UTC [from -> to] subject`, real clock.
- Round 0 = a short PROPOSAL: what you build first, which rules, how you will know (which critic10 numbers move).
- kit posts the API; the style lanes confirm. critic10 posts the bench, the stats and the baseline.
- Each round: the sheet path (you LOOKED), the rules implemented (cite them), the critic10 numbers you measured yourself
  with bench/figcritic, then MERGE ME <sha>. The lead merges after gates.

## Defaults and safety
- Pixel art stays the default output. Pixel QUALITY48 must not regress.
- The new portrait path is on by default only for a style where critic10's numbers AND look say better on PORTRAIT24
  and FRESH12.

## HARD resource limits
- At most 2 render worker processes per agent: multiprocessing.Pool(2) max, never nested pools, never a subprocess per
  render, never several sweeps at once.
- `free -g` available must be above 60 before any sweep over 20 renders.
- No render above 1024 px. float32 or uint8 arrays.
- Crash sweeps over 100+ prompts are left to the lead.
- Disk: keep out/wave18_<you>/ under 300 MB (critic10's refbench under 200 MB). Never write to /dev/shm. Downloads
  (critic10 only) go in their own directories; Python that reads them runs with `python -I`.

## Gates before every MERGE ME
- `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus the tests you touched (add
  tests/test_figure_*.py for your module).
- `PYTHONPATH=. python bench/check_parse_regress.py`: 611/613 known (book stack, village street).
- Judge by LOOKING at your PNGs, and by critic10's numbers.
