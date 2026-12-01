# Wave 17 (revised): the atelier. Learn to draw each part of a person properly (pure code only)

Master is 8ec6f52 (the first wave 17 brief plus critic9's HUMAN32 bench). The first set of wave 17 lanes (hands, faces,
posture, styles, mediapeople) stopped before committing; their drafts stay parked on the w17-* branches and are NOT the
plan any more. Read WAVE11-16.md: every rule there still applies. Generation is rules only: no learned models, weights,
scanned meshes or image files. CPU only, never the GPU. Work in your own worktree. Commit, but never push. Every new rule
gets one knob, and PYDRAW_EXP name=0 turns it off. Write honest notes.

## What the user said
"I asked you to research drawing guides for faces and human anatomy not so you can cover more expressions and poses. We
are not there yet. It was so you can learn how to draw the base units, like eyes, nose, ears, lips, face, hand, fingers,
each unit of the human body, properly. Right now the prompts that include people look bad. Very bad. We need to think
ambitiously and creatively and learn how to draw a person right before we move on to expanding beyond basic poses and
expressions."

So this wave adds NO new poses, verbs, expressions or style words. A neutral, relaxed person is the target. The whole wave
is about the quality of the parts and of one assembled person.

## Where we are (look at docs/research17/units/base_now.png)
- "A close-up of an open hand" draws an empty field: there is no hand at all.
- The 3D portrait is a plastic toy with clown cheeks and a dot nose.
- The pixel portrait is a flat face and a block arm.
- Bodies are capsules of constant width, joined with hard unions.

## The research (read ALL of docs/research17/units/ before round 0, your own unit closely)
- units/eye.md: eyeball, lids with thickness, crease, iris clipped by the upper lid, socket, brow.
- units/nose_mouth_ear.md: nose planes, lips as masses, philtrum, nasolabial fold, chin, ear anatomy and placement.
- units/head_neck_hair.md: skull and face masses, Loomis/Reilly construction, 21 landmarks, neck, hair as a shell with
  locks, the light and colour zones of the face.
- units/hand_foot.md: palm wedge, thumb mass, finger lengths solved from landmarks, boxy segments, pads, foot wedge.
- units/torso_limbs.md: ribcage, pelvis, shoulder girdle, arm blocks and forearm twist, staggered contours, knee box, how
  cloth, fat and muscle change each unit.
- units/procedural_humans.md: how Inigo Quilez and others built convincing people from pure code (smooth unions,
  smooth-max carving, eyes as a painted sphere, colour painted in face space, fake subsurface, a five-term skin light), and
  a proposed architecture. LICENCE: Selfie Girl may not be reused and Happy Jumping is non-commercial. Learn the method,
  never copy their code or constants.
Each file ends with a beginner MISTAKES checklist. That checklist is how a unit is judged.

## The method: the atelier
Art students do not draw a whole figure first. They draw an eye, a nose, a hand, many times, from several views, until each
part is right, and only then put the parts together. We do the same.

1. ONE SCULPT. Each part is built once, as a 3D signed distance function in Python, from the construction rules in the
   research. It has named landmarks and a material id per region (sclera, iris, lid, lip, nail, skin, hair). Use smooth
   union inside a part and a smaller blend at joints. Carve with smooth-max. Taper, never constant-width tubes.
2. A STUDY SHEET. tools/unit_sheet.py renders one part alone: front, three-quarter and profile, lit by one key light, at
   hero size (512 px), plus the same part as line art, as anime cel shading and as pixel art at three sizes. Every lane
   iterates on its own sheet until the part is right.
3. JUDGED IN ISOLATION. critic9 scores each part's sheet against the research's mistakes checklist (pass/fail per item)
   plus a 1-5 look score. A part is accepted at look >= 3.5 with no failed checklist item it can fix.
4. ASSEMBLE. Accepted parts attach to the head's landmarks and the body's skeleton: a head, a hand, then one whole neutral
   person (standing, relaxed, arms down, clothed).
5. DEPICT FROM THE SCULPT. Every style comes from the one sculpt: the 3D render, line art from depth and normal edges plus
   crease lines, cel shading, the painted media through the G-buffer, and pixel art. For pixel art, render at 4-8x, reduce,
   then redraw the eyes, brows, nose shadow and mouth at the target size from the projected landmarks, then clean clusters
   and apply a selective outline. Small heads keep the wave 16 glyph table below its size threshold.
6. WIRE IN LAST. Only an assembled person that critic9 accepts replaces today's figure, and first only where people are big:
   portraits, close-ups, half-body and single-person prompts. It sits behind knobs and is on by default only where critic9
   sees it better.

## Lanes
- **critic9** (continues; keep HUMAN32 and the private FRESH16 as they are).
  - Round 0: turn each research file's mistakes checklist into bench/units/<part>_checklist.md, with each item marked
    "measurable" (code can test it on the sculpt or landmarks, e.g. eye line at half the head, palm = middle finger) or
    "by eye". Write tests for the measurable items in tests/test_units.py, skipped until the part exists.
  - Freeze UNITS: the study-sheet spec per part, and HERO_PEOPLE12: 12 prompts with big people (portrait, close-up of a
    hand, half-body, standing full body) at the baseline 8ec6f52. Score the baseline.
  - Score every study sheet a lane posts, item by item. Then HUMAN32, HERO_PEOPLE12, pixel QUALITY48 (must not regress)
    and FRESH16 at the end.
  - Does not code generation.
- **depict**: the foundation and every way of showing a sculpt. Owns the new package core pydraw/anatomy/core.py
  (SDF helpers: quadratic smooth-min with per-joint blend, smooth-max, tapered capsule/round cone, mirrored coordinates
  with a soft midline, torus arc, Bezier tube; bounded evaluation per part; a sphere-tracing G-buffer renderer: depth,
  normal, material id, landmark projection), pydraw/anatomy/render.py, and tools/unit_sheet.py.
  - Round 0: post the core API on the board within the first hour, so the part lanes can start. Reuse
    pydraw3d/sdf.py and pydraw/rig/sdfraster.py where they fit; CLAIM before editing them.
  - Skin and material light: the five-term skin light (key with a warm shadow edge, sky fill, bounce, rim, fake subsurface),
    sclera never white, colour zones painted in face space (units/head_neck_hair.md).
  - Line art (silhouette, depth and normal creases, plus the drawn lines the research names: lid line, lip line, nostril,
    ear rim, knuckle creases), anime cel (one shadow tone, the face shadow as a threshold in face space, a cast band under
    the fringe), and the pixel path (render 4-8x, reduce, landmark redraw, cluster cleanup, selective outline).
  - Later: the hooks that send an assembled person to pydraw3d, the G-buffer media and the pixel renderer.
- **head**: the head as a whole, the neck and the hair. Owns pydraw/anatomy/head.py and hair.py.
  - Cranium, face mass, jaw and chin, cheekbones, brow ridge and carved eye sockets, with the 21 named landmarks
    (head_neck_hair.md). The landmark dict is the interface for the features lane: post it in round 0.
  - Proportions by sex and age at the construction level (child eye line, baby face in quarters, male square vs female
    round). The neck as a forward-tilted cylinder with the sternomastoid V and the trapezius.
  - Hair as a shell off the skull with a hairline, an off-centre parting and ribbon locks; three hairstyles to start
    (short, shoulder length, long), no more.
- **features**: the eye, nose, mouth and ear, each placed on the head's landmarks. Owns pydraw/anatomy/eye.py, nose.py,
  mouth.py, ear.py.
  - Eye: sphere with cornea, lid shells with thickness hinged on the corner axis, the upper lid clipping the iris, the
    crease, the brow; iris and pupil painted on the sphere; the catchlight toward the light.
  - Nose: bridge, ball, wings and nostrils as planes, the underside dark. Mouth: upper lip of three masses and lower lip of
    two, the philtrum, the corners, the lip line as the darkest line, the shadow under the lower lip. Ear: helix,
    antihelix, tragus, lobe, tilted back between the brow and nose lines.
  - Neutral expression only. Each feature has its own study sheet before it goes on a head.
- **hands**: the hand and the foot. Owns pydraw/anatomy/hand.py and foot.py.
  - A hand skeleton with finger lengths solved from the landmarks in units/hand_foot.md (palm = middle finger, index and
    ring tips at the middle nail bed, little tip at the ring's top joint), boxy tapered segments with wider joints, pads
    and webs, the thumb as a wedge with its own mass, nails.
  - Three hand states only: relaxed open, relaxed curl (the cascade), loose fist. Back, palm and side views.
  - The foot as a wedge with the inner arch high, toes stepped, inner ankle higher; bare and in a simple shoe.
- **body**: the torso and limbs, and the assembled person. Owns pydraw/anatomy/torso.py, limbs.py, cloth.py and person.py.
  - Ribcage egg, pelvis bowl and the waist between them; shoulder girdle with clavicle, deltoid and trapezius slope; arms
    as overlapping blocks with the forearm twist and staggered contours; legs with the thighs slanting in, the knee box,
    staggered calf. Male, female and child at the construction level; one build parameter for fat and one for muscle.
  - Cloth sitting on the high points and bridging the hollows: a T-shirt, trousers and a dress, as offset shells.
  - person.py assembles head, neck, torso, limbs, hands and feet on the existing rig skeleton in one neutral standing pose.
    Agree the attachment frames with head (neck) and hands (wrist) in round 0.

## Ownership and hot files
- The new package pydraw/anatomy/ belongs to this wave: each file has the one owner named above. Ask the owner on the board
  before changing their file.
- Shared and hot, CLAIM before editing, RELEASE after commit: pydraw3d/sdf.py, pydraw/rig/sdfraster.py, pydraw/rig/core.py,
  pydraw/rig/human.py, pydraw/rig/person3d.py, pydraw/rig/person_px.py, pydraw/rig/glyphs.py, and the WAVE15/16 hot set
  (pydraw/__init__.py, canvas.py, layout.py, understanding*.py, compose*.py, pixelart.py, formlight.py, director.py,
  characters.py, character2d.py, styles.py, gbuf.py, media_*.py, pydraw3d/__init__.py, pydraw3d/camera.py).
- Nothing in the main drawing path changes until a lane's part is accepted. Until then, your work is new files plus the
  study sheet.

## Talking to each other
Same board and protocol: /home/ubuntu/pydraw/out/night/BOARD.md. Append only, `## HH:MM UTC [from -> to] subject`, with the
real clock from `date -u +%H:%M`.
- Round 0 is a short PROPOSAL: how you will build your part (primitives, landmarks, parameters, which research rules), the
  interface you need or offer, and what your first study sheet will show. depict posts the core API; head posts the
  landmark dict; body posts the skeleton attachment frames.
- Each round: the study sheet path (you LOOKED at it), the checklist items you now pass, then MERGE ME <sha>. critic9
  replies with its item-by-item verdict. The lead merges after gates.

## Defaults and safety
- Pixel art stays the default output. Pixel QUALITY48 must not regress.
- No new poses, verbs, expressions or style words this wave.
- Do not tune on FRESH16 or on critic9's frozen prompts verbatim.

## HARD resource limits (unchanged; a past global OOM killed every session on the box)
- At most 2 render worker processes per agent at any time: multiprocessing.Pool(2) max, never nested pools, never a
  subprocess per render, never several sweeps at once. Prefer one sequential process.
- Before any sweep over 20 renders, `free -g` available must be above 60. Otherwise wait or render fewer.
- No render above 1024 px. Keep arrays float32 or uint8. Evaluate SDFs in tiles if a full 512 x 512 x steps x parts
  array would pass 2 GB.
- Crash sweeps over 100+ prompts are left to the lead.
- DISK IS AT 99% (about 16 GB free for the whole box). Keep your out/wave17_<you>/ under 300 MB: small sheets, delete
  scratch renders, no downloads. Never write to /dev/shm.

## Gates before every MERGE ME
- Run `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus the test files you touched,
  including tests/test_units.py once it exists.
- Run `PYTHONPATH=. python bench/check_parse_regress.py`. 611/613 is known (book stack, village street); any other change
  must be intended and named.
- Judge by LOOKING at your PNGs (Read tool).
