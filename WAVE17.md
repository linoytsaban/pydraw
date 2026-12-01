# Wave 17: draw people the way artists are taught, in every style (pure code only)

Master is e4e498b (wave 16 closed; the Space linoyts/pydraw runs e4e498b). Read WAVE11-16.md: every rule there still
applies. Generation is rules only: no learned models, weights or image files. CPU only, never the GPU. Work in your own
worktree. Commit, but never push. Keep hooks in shared files small. Every new rule gets one knob, and PYDRAW_EXP name=0
turns it off. Write honest notes.

## What the user asked
After wave 16, the user asked us to research how people are taught to draw humans (faces, hands, body postures) in
realistic, cartoon and anime styles, learn everything we can, and build that into the rules. Pure code only.

## The research (read your lane's file before round 0)
Four new web research reports are in docs/research17/. The wave 16 reports in docs/research16/ still apply.
- figures2.md: Bridgman, Hampton, Loomis and Stanchfield on structure, balance, posture recipes, body types, clothing
  folds and small-size reading. It includes the pixel arithmetic of which rules are visible at which figure height.
- faces.md: Loomis, Reilly, FACS, Preston Blair, the Disney Research study, and anime/chibi tutorials. It includes a
  per-emotion parameter table (anger, shouting, laughing, crying, disgust and contempt) and a per-style face table.
- hands.md: Bridgman, the Feix GRASP taxonomy, a CT study of finger angles by object size, Proko, and pixel hands. It
  includes a grip table and a hand-size LOD table.
- styles.md: Preston Blair, the Marvel Way, Hogarth, fashion and chibi canons, and pixel sprite conventions. It includes
  a style parameter table for 16 styles.

Cite the rule (file + number) in commits and notes. Numbers marked "my estimate" are starting values to tune, not facts.

## The lesson from wave 16: only visible rules count
The wave 16 construction rules (the bean torso, straight against curve) changed 0-1 px on figures 40-100 px tall, and
critic8 saw no difference. This wave, every rule must state its visible size. Before you implement a rule, compute how
many pixels it moves at the figure heights we actually draw: 40, 60, 100 and 150 px (figures2.md section A shows how).
Implement rules that move 2 px or more first. Rules that only show at 200 px or more go behind a size gate, and they
are not your first round.

## Lanes
- **critic9**: the quality bar (continues critic8; read its FINAL posts and the wave 16 agenda in NOTES.md).
  - In round 0, BEFORE anyone tunes, freeze at e4e498b:
    - HUMAN32: 32 new prompts.
      - 8 hands-using-things prompts (two hands on a mug, writing with a pen, phone, hammer, throwing a ball, shaking
        hands, pointing, waving).
      - 8 faces with a named emotion or age, including angry, shouting, crying, laughing and an old woman.
      - 8 postures: sitting on a chair, sitting on the floor cross-legged, kneeling, crouching, leaning on a wall,
        lying on grass, running, carrying a child.
      - 8 style words on people: anime, cartoon, chibi, comic book hero, fashion sketch, children's book, realistic
        portrait, pixel sprite.
      - Rubric dimensions: reads at a glance / face+emotion / hands / pose / style matches / keep.
  - Also write FRESH16: 16 held-out people prompts of the same kinds, using different words and synonyms. Keep FRESH16
    in out/night/critic9_private/. Lanes must never read it. It is scored only at baseline and at the wave end, as the
    overfitting check.
  - Re-score HUMAN32, HERO16, ANATOMY24, pixel QUALITY48, 3D24 and ILLUS96 after each batch. Review every MERGE ME by
    looking.
  - Audit the rules: each lane's rule is cited, its numbers are sane, and its visible-size claim is true.
  - Does not code generation.
- **hands**: hands.md, all rules. Owns the hand code (the hand glyphs in pydraw/rig/glyphs.py, the hand parts of
  person_px.py, and held-item placement at the hand).
  - Object before fingers (rule 18). One object per grip and never one copy per hand. The two-hand template (rule 19)
    fixes "two hands holding a mug".
  - Grip chosen by object size and verb from the grip table, with the curl interpolated from the CT table.
  - The hand LOD table by on-screen size: mitt with a thumb nub at small sizes; hands enlarged 1.2-1.5x in pixel and
    cartoon styles.
  - View choice (back of hand in 3/4 view for grips), silhouette clear of the torso, the relaxed cascade.
  - Contact verbs triggered by synonyms: "ceramic artist", "holds", "grips", "clutches" and so on. Coordinate the parser
    hook with posture.
  - Feet as planted wedges.
- **faces**: faces.md, all rules. Owns pydraw/rig/face.py, the face glyphs in glyphs.py, and the face and hair parts of
  person_px.py.
  - Brow head and tail as separate parameters. Every expression is a FACS sum.
  - Anger, shouting, crying, laughing, disgust and contempt presets.
  - Eye line by age. A per-character face seed so people don't all look the same.
  - Hair as silhouette presets with clumps. Manpu overlays (anger vein, sweat drop, blush) where the style allows.
  - The small-size table: what to keep, drop or exaggerate at 16-96 px heads.
- **posture**: figures2.md, all rules (continues the wave 16 gesture and form lanes). Owns pydraw/rig/pose.py, check.py,
  body.py and the pose and mass code in human.py.
  - Support sets and recipes for sit (chair, floor, cross-legged, slouch), kneel, crouch, lean, lie, walk and run key
    frames, lift/carry, and reach/push/pull.
  - Age presets: toddler wide stance and high arms; elderly forward head, kyphosis and bent knees.
  - Girth per region that reads at pixel size: chubby, heavyset, muscular, thin.
  - Two-figure contact: hug, handshake, carrying a child, without merged blobs.
  - Limb-body gaps and the black-fill mirror test in check.py.
  - Plain standing people move onto the rig, with contrapposto, if critic9 agrees.
- **styles**: styles.md, all rules. Owns a new pydraw/rig/style.py (the figure style parameter table) and the figure-style
  words in the parser. CLAIM understanding.py before editing it.
  - Style words (anime, manga, cartoon, chibi, comic hero, fashion, children's book, realistic, pixel sprite, and the
    media words) select a figure style row: heads tall with the pixel-size ramp, head and eye size and eye height,
    shoulder/hip, neck, hand and foot scale, shape language, outline policy, tone count and cel step, hair clump count,
    and the push scalar.
  - The other lanes read the row; they do not hardcode style numbers. Agree the interface with posture (proportions),
    faces (eyes) and hands (hand scale) in round 0.
  - Today "anime" maps to the comic medium (understanding.py). Keep the medium, and add the figure style on top.
- **mediapeople**: people in the painted and inked media and in 3D (critic8 agenda: faces in the illustration media; 3D
  figures at 2.46). Owns pydraw/rig/person3d.py and the face and figure pieces of the media passes (CLAIM the media file
  per edit; plan's wave 16 work stays as is).
  - Faces that read in watercolor, ink, pencil, charcoal, oil, manga and linocut: a face-protect mask, a focal edge
    boost, and features drawn after the wash.
  - Anime cel shading for figures: 2 tones, the hair fringe shadow band and the chin crescent (styles.md rule 26), with
    the styles lane's tone row.
  - In 3D, the faces and hands of person3d follow the faces and hands tables at the rendered size.

## Ownership and hot files
- person_px.py and glyphs.py are shared by hands, faces and posture. CLAIM per edit and keep each change small. Put new
  code in your own new module (rig/hands.py, rig/expr.py, rig/posture.py, rig/style.py) and keep the hooks thin.
- human.py and core.py: CLAIM before editing.
- Hot files as in WAVE16 (CLAIM before editing, RELEASE after commit): pydraw/__init__.py, canvas.py, layout.py,
  understanding*.py, compose*.py, pixelart.py, formlight.py, director.py, characters.py, character2d.py, styles.py,
  pydraw3d/__init__.py, pydraw3d/camera.py, pydraw/rig/core.py, pydraw/rig/human.py.

## Talking to each other
Same board and protocol: /home/ubuntu/pydraw/out/night/BOARD.md. Append only, `## HH:MM UTC [from -> to] subject`, with the
real clock from `date -u +%H:%M`.
- Round 0 is a short PROPOSAL before any code: the 3 research rules you will implement first, their visible size in px
  at 60 and 100 px figures, and how you will know. Read the others' proposals and push back.
- styles posts the style-row interface in round 0; posture, faces and hands confirm it.
- After each round: the before/after sheet path, the rules implemented (cite them), then MERGE ME <sha>. The lead merges
  after gates.

## Defaults and safety
- Pixel art stays the default output. Pixel QUALITY48 must not regress.
- New behaviour is behind knobs, and on by default only where critic9 sees it better.
- Do not tune on FRESH16 or on critic9's frozen prompts verbatim. Use your own prompts of the same kind.

## HARD resource limits (unchanged; a past global OOM killed every session on the box)
- At most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a
  subprocess per render, never several sweeps at once. Prefer one sequential process.
- Before any sweep over 20 renders, `free -g` available must be above 60. Otherwise wait or render fewer.
- No render above 1024 px. Keep arrays float32 or uint8.
- Crash sweeps over 100+ prompts are left to the lead.
- DISK IS AT 99% (about 17 GB free for the whole box). Keep your out/wave17_<you>/ under 300 MB: small sheets (tiles up to
  256 px for media, 192 px for pixel), delete scratch renders, no downloads. Never write to /dev/shm.

## Gates before every MERGE ME
- Run `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus the test files you touched.
- Run `PYTHONPATH=. python bench/check_parse_regress.py`. 611/613 is known (book stack, village street); any other change
  must be intended and named.
- Judge by LOOKING at your PNGs (Read tool).
