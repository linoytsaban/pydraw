# Wave 20: draw people and animals the way illustrators do (pure code only)

Master is a6ee28c (wave 19 merged, research 19-21 committed). Read WAVE11-19.md: every rule there still applies.
Generation is rules only: no learned models, weights, scanned meshes or image files in the generation path. CPU only,
never the GPU. Work in your own worktree. Commit, but never push. Every new behaviour gets one knob, and
PYDRAW_EXP name=0 turns it off. Honest notes.

## Why this wave
The user, after wave 19: landscapes, plants and objects improved, but "people and animals still look terrible, really
awful", every portrait and animal. The one thing that worked for people was wave 18's 2D-first portrait path
(pydraw/figure/, knob fig2d): anime and pixel portraits got much better. It is OFF by default, covers only one person
head and shoulders, and its paint style is still muddy. Full figures and every animal still go through the old tube
rig (pydraw/rig/). Research 20 proved the same 2D-first method works on bodies and animals: hand-placed pure-code
copies drawn in the illustrator's order match real paintings at silhouette IoU 0.68-0.93 against pydraw's 0.12-0.32.
Research 21 turned 369 sources into 910 rules checked against pydraw. The user: "put all our focus in wave 20 on
drawing humans and animals better, faces, bodies, everything. Dig into the research, anything you need. Be ambitious,
be creative, push yourself to the limits."

## The method (from waves 17-18 and research 20; it is what worked)
Draw like an illustrator, in 2D, in this order:
1. CANON: proportions as ranges per style, age, build and species (never typed from one picture).
2. GESTURE AND POSE: a line of action and a pose silhouette chosen from the VERB, from measured ranges.
3. LAYOUT: named 2D landmarks (joints, head box, features) from canon plus pose; 3D only as a helper for turned views.
4. VALUE PLAN AND PALETTE before any drawing: light side, shadow side, figure against ground.
5. MASSES in overlap order, then DESIGNED SHADOW SHAPES (not lighting computed on tubes).
6. FEATURES as clean symbols sized for the pixel size (faces, hands, hooves, paws, eyes, beaks).
7. STYLE MARKS LAST (pixel clusters, ink lines, paint strokes), never before the shapes read.
Judge at 512 AND 1024 px. Size-dependent detail must increase at 1024.

## Read first
- docs/research20/SYNTHESIS.md, people.md, animals.md, scale.md, copy_people.md, copy_animals.md.
- docs/research21/SYNTHESIS.md and the rule files: rules/human.jsonl (518), rules/animal.jsonl (100),
  rules/phys.jsonl (66), rules/persp.jsonl (sizes), rules/form.jsonl (figure shading). Filter by your topic, priority 1
  and status missing or partial first. Cite rule ids in commits and board posts.
- docs/research18/copy_rules.md, WAVE18.md, pydraw/figure/ (the portrait path and its kit), bench/figcritic/.
- Method seeds (reuse METHODS, never their typed coordinates): out/copy20/people/code/figkit.py,
  out/copy20/animals/code/quad.py, out/copy17/*/code/, out/copy20/*/code/measure*.py.
You may do new research or new master copies (CC0 / public domain refs, study only) whenever you need them.

## Lanes
- **faces** (pydraw/figure/layout.py, canon.py, hairlayout.py, value.py, kit.py; CLAIM to touch others): heads for every
  style. Fix the three-quarter jaw bulge. Expressions with intensity (joy, laughing, sadness, crying, anger, surprise,
  fear, disgust; human.jsonl face rules, Faigin and FACS) wired from prompt words. Aging layer (wrinkle order, lips, ears,
  nose, posture), children by age, body build in the face. Costume and attribute words that survive the portrait path:
  hats and helmets (knight, sailor), scarf, glasses, freckles as dots, beard over the jaw not the mouth. Gaze target.
- **styles** (pydraw/figure/style_paint.py, style_ink.py, style_pixel.py, style_anime.py): make every portrait style as
  good as anime. Rebuild paint (oil, watercolor, gouache, painted) on clean designed shapes and shadows first, marks
  last; ink, pencil and charcoal with designed blacks and line hierarchy; pixel faces at every size. Propose which
  styles turn fig2d on by default, with sheets.
- **body** (new pydraw/figure/body*.py + a knob-gated hook so person entities in scenes use it; CLAIM hot files): full
  figures 2D-first in every style. Pose library from verbs (stand with contrapposto, walk, run, sit, kneel, lie, bend,
  reach, carry, hold, lead, ride, read, paint, fish, wave, point, dance), measured ranges from research 20/21 (torso
  tilt, spine bend, knees and elbows that bend one way, support knee straight). Canon by style and size (heads tall by
  style and pixel size, hands 0.75-0.85 H, feet 1.1 H, thigh 1.9-2.0 H, limb landmarks), clothing as masses with folds
  from anchors, designed shadow per part, figures 30 px to 900 px tall. Reuse the faces lane's heads.
- **contact** (layout.py relation code, attach.py, actions.py, tether.py, characters.py interaction code; CLAIM): people
  and animals touching things. Move bound things with their host (the knight beside the horse: phys-001), riders seated,
  hands through props (no planted swords), held things at true size, sitting on seats facing the right way with feet on
  the ground, leading and leash sag by relation, feeding and petting, reading, painting at an easel, carrying,
  pulling (wheeled things are not held), groups built as one shape when they share an action (comp-007, comp-090).
  True size ratios between people and animals (persp-033).
- **quad** (new package pydraw/creature2d/: __init__.py, canon.py, quad.py; a knob-gated hook from the creature
  concepts; CLAIM hot files): four-legged animals 2D-first in every style: horse, cow, sheep, deer, dog, cat, fox, bear,
  wolf, donkey, rabbit and the rest the vocabulary draws. Seton head-unit proportion rows per species, body depth, leg
  clearance, neck and head per species and per verb (walk with one foreleg lifted and head 35-50 deg down, graze with
  the muzzle ahead of the hooves, sit, lie sphinx, sleep curled, run, stand), the leg zig-zag kept in the DRAWN result,
  four separate leg runs with the far pair darker, species identity marks, realistic drawings for realistic prompts (no
  teddy bears), animals 40 px to 900 px.
- **bird** (pydraw/creature2d/bird.py; CLAIM hot files): birds 2D-first: owl, duck, pigeon, heron, songbirds, chickens,
  swans, gulls. Perched, standing, swimming, wading and flying poses; birds on the ground or on a perch by default
  unless the prompt says flying (animal-086); three-quarter owl faces, wing folding, feather masses, beaks and feet by
  size.
- **critic13** (bench/critic13/): the judge for this wave.
  - First hour: freeze PEOPLE30 (portraits and figures, all styles, ages, builds, verbs) and ANIMAL30 (species x verbs
    x styles) in bench/critic13/, plus private held-out sets (out/critic13/, other lanes never open them). Render the
    baseline at 512 and 1024 with the best current path on (fig2d=1) and post the sheets.
  - Measured checks from landmarks and the id buffer: proportions in head units or withers heights, joint bend signs,
    leg runs, contact distances, size ratios, figure-ground contrast (export landmarks in the claim file; coordinate
    with body, quad and bird).
  - Blind look judging: for each MERGE ME, view before and after pairs in shuffled order without knowing which is new,
    and score each 1-5 on anatomy, pose, face and readability. You are allowed to be the model critic (you can see
    images). Report numbers and the pairs where the new one lost.

## Rules against overfitting
- Lanes never open the held-out sets. Every MERGE ME shows at least 12 different subjects (ages, builds, species,
  verbs, styles) from prompts, at 512 and 1024, never one hero image.
- No coordinates, palettes or glyph patterns typed from one reference. Canon values are ranges with the rule ids or
  sources in the code comment.

## Defaults and safety
- Pixel art stays the default output style; it must not get worse anywhere else.
- Each new path ships behind its knob, default OFF, until critic13's numbers and blind looks and the lead's look all
  say better; then the lead turns it on.
- Always show people and animals with the best available path on.

## Ownership, board, gates
- Owners as listed. Hot set (CLAIM before editing, RELEASE after commit): pydraw/__init__.py, layout.py, director.py,
  thumbs.py, characters.py, character2d.py, gbuf.py, canvas.py, picplan.py, pydraw/rig/*, pydraw/concepts/*.
- Board: /home/ubuntu/pydraw/out/night/BOARD.md, append only, `## HH:MM UTC [from -> to] subject`, real clock from
  `date -u +%H:%M`. Round 0 = a short PROPOSAL. Each round: the sheet path (you LOOKED at 512 and 1024), the rules
  implemented (rule ids), the numbers, then MERGE ME <sha>.
- Gates before every MERGE ME: `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` plus your
  own tests (add tests/test_<module>.py); `PYTHONPATH=. python bench/check_parse_regress.py` stays 611/613.
- Commit with the identity the lead gives you; trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
  No em dashes anywhere.

## HARD resource limits
- At most 2 render worker processes per agent (Pool(2) max, never nested, never several sweeps at once).
- `free -g` available above 60 before any sweep over 20 renders. No render above 1024 px.
- Disk is tight (about 34 GB free): keep out/wave20_<you>/ under 300 MB, webp for sheets. Never write to /dev/shm.
- Crash sweeps over 100+ prompts are left to the lead.
