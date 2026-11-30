# Wave 16: draw the way artists are taught to draw (pure code only)

Master is 313f83e (wave 15 closed; the Space linoyts/pydraw now runs 313f83e). Read WAVE11-15.md: every rule there still
applies. Generation is rules only: no learned models, weights or image files. CPU only, never the GPU. Work in your own
worktree. Commit, but never push. Keep hooks in shared files small. Every new rule gets one knob, and PYDRAW_EXP name=0
turns it off. Write honest notes.

## What the user said after wave 15
"I see the improvement in anatomy but overall it is still quite bad. Let's think creatively and out of the box on *how* we
approach this, not just how many concepts or subjects we can draw. Look up how-to-draw guides and learn illustration rules
from them that we can apply to the rule system. Keep the system pure code."

## The research (read your lane's file before round 0)
Four web research reports are in docs/research16/:
- figures.md: Loomis, Stanchfield and Proko on proportion, gesture, balance and contrapposto.
- animals.md: vet anatomy plates, Muybridge, gait tables and wings.
- hands_faces_pixel.md: Slynyrd, pixnote, Lospec and the CMU cartoon-emotion study.
- illustration.md: Gurney and Loomis on value, edges and gamut, plus watercolor, linocut, oil and hatching technique.

Every rule in them has a source and a sketch of how to code it. Numbers marked "my estimate" are starting values to tune,
not facts. Cite the rule (file + number) in your commits and notes when you implement it.

## The shift in approach
Pydraw constructs geometry and renders it. Artists are taught to decide first, then construct. The guides agree on this order:
1. line of action
2. masses
3. balance
4. pick the extreme moment
5. contour: straight against curve, overlaps as T-junctions
6. check the silhouette
7. plan the values
8. lay down the medium

Today we do step 2 with sticks and capsules, and a version of step 8. This wave builds the missing steps as code.

It also builds a rule-based critic inside the renderer. Each check below is measurable on our own buffers:
- the silhouette test (can the action be read as a solid black shape?)
- tangents
- the balance plumb line
- the emotion "avoid" list

The renderer draws, checks, adjusts and redraws, the way an artist corrects a sketch. This critic is pure code. It is not
critic8, and it is not a model.

## Lanes
- **critic8**: the quality bar (continues critic7; read its FINAL posts).
  - In round 0, BEFORE anyone tunes, freeze at 313f83e: HERO16, 16 new prompts with people and animals at hero size (close
    portrait, hands holding or using things, faces with a named emotion, child, toddler, elderly, heavyset person, animal
    head close-up, bird landing). Rubric dims: face reads + emotion right / hands / mass (not thin) / pose / keep.
  - Extend ILLUS with the media that have no column: pen and ink, comic, manga, sumi-e, gouache, charcoal. Same 16
    prompts; score the baseline.
  - Re-score pixel QUALITY48, 3D24, ANATOMY24, ILLUS and HERO16 after each batch.
  - Review every MERGE ME by looking. Does not code generation.
  - Also audits that each lane's rules match the research (rule cited, numbers sane).
- **gesture**: the human pose engine (figures.md rules 10-14, 16, 21, 22). Owns how a body is posed.
  - Each verb becomes a line-of-action curve (C or S) plus a support set (feet, knee, hands, hips). The spine and lead limb
    are fitted to the curve.
  - Contrapposto by default: pelvis up on the weight leg, shoulders the opposite way, free knee drops, head tilts and turns.
  - Every posed limb gets a counter-move in its opposite.
  - Balance: the mass-weighted centre of mass is over the support hull for static verbs, deliberately ahead of it for
    moving verbs (top ahead of base, heel behind the head).
  - Pick the extreme moment of each action: chop at the top of the backswing, reach at full extension, carry with the load
    hanging plumb and the knees bent.
  - Owns the in-renderer critic module pydraw/rig/check.py: silhouette protrusions, limb-torso tangents, balance. It is
    shared with tetrapod. When a pose fails, search small joint changes.
- **form**: the human body shape (figures.md rules 1-9, 15, 17-20, 23). Owns what a body looks like once posed.
  - Ribcage and pelvis eggs blended with a smooth union (the bean: pinch and stretch with tilt, an S centreline with
    twist). Limbs as wedged, interlocking masses. Bones bowed, never straight.
  - Straight against curve on every contour: straight on the stretch side, curved and creased on the squash side. This is
    the most direct fix for the mannequin look.
  - Overlap as T-junctions: the near contour runs through, the far one stops.
  - Real proportion tables by age, sex and build: toddler 4.5 heads, age 8 at 6.25, adult 7.5; chubby under 8; heavyset
    as a mountain silhouette with per-region girth.
  - Line weight that shows thrust. Feet as wedges.
  - Owns the toddler-hidden-by-layout fix with the director rules; post a CLAIM first.
  - Output through the G-buffer, the pixel path and SDF.
- **tetrapod**: animals (animals.md, all rules). Owns pydraw/rig/creature.py, species.py and bird.py.
  - One anatomically named four-legged skeleton with stance plantigrade / digitigrade / unguligrade. The "backward knee"
    is the ankle; the horse "knee" is the wrist. Thigh and upper arm sit inside the body mass.
  - Species proportion tables in head units (horse table in rule 7). The scapula slides.
  - Gaits from footfall-phase tables with duty factors (walk, trot, canter, transverse and rotary gallop).
  - Spine flex by gait phase, scaled by how flexible the species is (dog and cat high, horse low).
  - Pick the readable frame. Ban the flying gallop for horses.
  - Silhouette rules: legs separated, head and tail clear of the body hull, three-quarter view.
  - Resting poses: curled bean, seated dog, sphinx.
  - Wings as arms: flap cycle, folded wing.
  - Goal: retire the old drawers for horse, cat and dog gaits where critic8 agrees. Fix the cost that kept crig3d to horses
    (dog and bear were 7x slower).
- **glyphs**: hands, faces and paws at the size they are drawn (hands_faces_pixel.md, all rules). Owns pydraw/rig/face.py
  and the hand and face code in person_px.py. Coordinate with form on head masses.
  - A level-of-detail table by on-screen figure height. Each row has its own symbol set: eye 1x1 / 2x2 / 2x2 + catchlight /
    pupil and lid; hand 1 px end / 2x2 mitt / palm + thumb / mitten with fingers split only when gesturing. More heads-tall
    at bigger sizes.
  - Never shrink realistic geometry below its row; switch symbol instead.
  - A friendly neutral face: brows level or raised, mouth corners up 1 px. Expression parameters follow the CMU do and
    avoid table.
  - Face light: key 30-45 degrees to the side, a fill floor so skin never takes the darkest step, small eyes 15% darker
    than skin (not black), a catchlight from 48 px.
  - Selective outlines (lighter on the lit side) and hue-shifted ramps.
  - Feature positions grid-fitted once, then the face mirrored.
  - Paws and hooves get the same treatment; coordinate with tetrapod.
- **plan**: picture-level illustration rules (illustration.md, all rules). Owns pydraw/gbuf.py, media_*.py, paint/ and
  inkmedia/.
  - A value-plan pass before every medium: Loomis 3-4 tone plan with one dominant tone; values compressed by depth
    (Gurney's veil); focal contrast boosted.
  - A hardness value per edge from value gap x focal falloff x depth x shadow-shadow. Lost edges below a threshold.
  - A gamut mask per mood (OKLab triangle).
  - Watercolor water as one mirrored wash with horizontal breakup.
  - Linocut gouge marks as tapered lenses along a flow field (no barcode).
  - Oil with at most 3 pigments per stroke, low pickup and one shadow temperature (no mud, no ochre shift).
  - Pencil as layered, form-following strokes on paper grain. Flat vector as simplified shapes, a 5-colour palette and a
    Multiply shadow.
  - Goal: pencil and flat good enough to switch on.
  - The value plan and edge hardness may be offered to pixel art only behind a knob, and on only if critic8 sees pixel
    QUALITY48 go up.

## Ownership and hot files
- gesture owns pose (pydraw/rig/human.py pose functions and the new pydraw/rig/pose*.py and check.py). form owns body shape
  (new pydraw/rig/body*.py and the mass and contour code in human.py and person3d.py). human.py is shared between them:
  CLAIM it per edit and keep each change small.
- glyphs owns face.py and the face and hand parts of person_px.py.
- tetrapod owns creature.py, species.py, bird.py and fish.py.
- plan owns gbuf.py, media_*.py, paint/ and inkmedia/.
- Shared rig core pydraw/rig/core.py: CLAIM before editing.
- Hot files as in WAVE15 (CLAIM before editing, RELEASE after commit): pydraw/__init__.py, canvas.py, layout.py,
  understanding*.py, compose*.py, pixelart.py, formlight.py, director.py, characters.py, character2d.py, styles.py,
  pydraw3d/__init__.py, pydraw3d/camera.py. New this wave: pydraw/rig/core.py and pydraw/rig/human.py.

## Talking to each other
Same board and protocol: /home/ubuntu/pydraw/out/night/BOARD.md. Append only, `## HH:MM UTC [from -> to] subject`, with the
real clock from `date -u +%H:%M`.
- Round 0 is a short PROPOSAL before any code: the 3 research rules you will implement first, why they move quality most,
  and how you will know. Read the others' proposals and push back.
- gesture and form agree on the human.py split and the pose-to-body interface in round 0. glyphs and form agree on the head.
- After each round: the before/after sheet path, the rules implemented (cite them), then MERGE ME <sha>. The lead merges
  after gates.

## Defaults and safety
- Pixel art stays the default output. Pixel QUALITY48 must not regress.
- New behaviour is behind knobs, and on by default only where critic8 sees it better.

## HARD resource limits (unchanged; a past global OOM killed every session on the box)
- At most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a
  subprocess per render, never several sweeps at once. Prefer one sequential process.
- Before any sweep over 20 renders, `free -g` available must be above 60. Otherwise wait or render fewer.
- No render above 1024 px. Keep arrays float32 or uint8.
- Crash sweeps over 100+ prompts are left to the lead.
- DISK IS AT 98% (about 20 GB free for the whole box). Keep your out/wave16_<you>/ under 300 MB: small sheets (tiles up to
  256 px for media, 192 px for pixel), delete scratch renders, no downloads. Never write to /dev/shm.

## Gates before every MERGE ME
- Run `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus the test files you touched.
- Run `PYTHONPATH=. python bench/check_parse_regress.py`. 611/613 is known (book stack, village street); any other change
  must be intended and named.
- Judge by LOOKING at your PNGs (Read tool).
- Never tune on bench/creative_frozen.txt, held-out nouns, or critic8's frozen prompts verbatim. Use your own prompts of
  the same kind.
