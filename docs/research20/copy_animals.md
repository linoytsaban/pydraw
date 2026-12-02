# Copy lane "animals" (research 20): five free-licence animal pictures copied twice, one decision off at a time

Work dir: out/copy20/animals/ (ref/, ann/, code/, copyA/ (512 px), copyA_384/ (first pass, kept), abl/, meas/,
<animal>_sheet.png). Method as in research 18/19: Copy A = pydraw from the closest prompts (4 renders per reference,
--size 512, CPU, one worker); Copy B = a hand-placed pure-code 2D drawing (numpy + PIL, never reads the reference)
built in the animal artist's order by a generic constructor (code/quad.py: gesture -> chest and hip ovals -> barrel
-> neck and head masses -> leg capsules joint to joint -> tail, ears -> value families -> contact -> marks); then
one plan decision turned off at a time and everything measured against hand-annotated landmarks (code/measure_an.py).
All sizes below are absolute pixels in a 512 px frame (the references were scaled so their long side is 400-536 px;
numbers given "per 100 px of figure height" convert to any size).

| ref | work (licence) | style | pose | Copy A prompts (canonical first) |
|---|---|---|---|---|
| horse | George Stubbs, A Grey Horse, 1793 (PD) | painterly oil | walking, one foreleg lifted, profile | "a white horse walking in a meadow, oil painting" (h1, h2), "an oil painting of a grey horse walking in a field" (h3), "a white horse walking in a meadow" (h4) |
| cat | T.-A. Steinlen, Calico cat (PD) | painterly oil | sitting, profile | "an oil painting of a black and white cat sitting in profile" (c3), "a calico cat sitting on a chair, oil painting" (c1, c2), "a cat sitting" (c4) |
| owl | Ohara Koson, scops owl on ginkgo branch under a crescent moon (PD) | woodblock | perched, head tilted, one wing raised | "an owl perched on a branch under the moon, japanese woodblock print" (o1, o2), "... ginkgo branch under a crescent moon, woodblock print" (o3), "an owl perched on a branch under the moon" (o4) |
| dog | Beatrix Potter, Kep the collie, Jemima Puddle-Duck 1908 (PD) | children's book watercolour + pen | standing, 3/4 front | "a collie dog standing, children's book watercolor illustration" (d1, d2), "a dog standing in a farmyard, watercolor storybook illustration" (d3), "a dog standing" (d4) |
| deer | ScratchIO, Animated Wild Animals, deer walk frame 1, 72x52 sprite (CC0) | pixel sprite | walking, profile | "a deer walking, pixel art" (e1, e2), "a stag walking, pixel art sprite on a white background" (e3), "a deer walking" (e4) |

URLs and licence notes: out/copy20/animals/ref/SOURCES.md. Muybridge plates were not used (no time); gait numbers
below come from the references and research16/animals.md.

## Top 10 rules that would most improve our animals (with the figure size each matters at, px in a 512 frame)

"Local displacement" = 95th percentile distance (px) between the silhouette with and without the decision, per 100 px
of figure height (meas/scale.json). A rule is visible once that is >= 2 px, so min height = 200 / displacement.

1. A1 LEGS ZIG-ZAG AS DRAWN, NOT ONLY IN THE TABLE. On the final 2D silhouette, the hind leg turns 40-95 deg at the
   stifle and 35-65 deg the other way at the hock (horse/deer refs: +94/-40, +59/-64, +50/-36); a weight-bearing
   foreleg is nearly straight (turns under 25 deg); a lifted foreleg folds at the carpus 80-105 deg with the cannon
   hanging back-down. pydraw's rest table already has this zig-zag (ungul hind +74/-57, digi hind +76/-69) but the
   rendered legs lose it: Copy A horse h1 turns are 8-15 deg on every joint, bend_ok 0.5, leg segment error 33 deg;
   deer e1 hn -2/-31. Ablation "pyjoints" (pydraw's 2D leg rule incl. fold) and "stand4" cost leg error +19 to +36
   deg, bend_ok -0.13 to -0.63, silhouette IoU -0.03 to -0.12, pose rms +0.06 to +0.14 body lengths, on all 4
   quadrupeds. Local displacement 4.6-9.3 px / 100 px: matters from ~25-45 px figure height upward (every animal
   pydraw draws at 512).
2. A2 HEAD ANGLE BY ACTIVITY, AND NEVER NEAR-VERTICAL WHEN WALKING. Head axis (poll -> nose) below horizontal:
   walking horse 43, walking deer 36, sitting cat 48 (refs). pydraw: horse h1 75, deer e1 77 (2x too steep, the
   "hanging" head that reads as grazing or sick); cat c3 ok; dog d1 48 vs 22. Ablation "headdef" (species.py
   neck_ang/hang): gesture error +8 to +19 deg, silhouette -0.03 to -0.10, topline error +2.8 to +5.2 % of figure
   height. Local displacement 2.2-11.2 px / 100 px: matters from ~20-90 px figure height.
3. A3 NECK LENGTH AND ANGLE FROM THE SPECIES, MEASURED IN WITHERS HEIGHTS (WH). Neck (withers -> poll): horse 0.76 WH
   at 32 deg above level (walking, stretched); deer 0.32 WH in the sprite; cat 0.38. pydraw: deer 0.75 (2.3x too long,
   giraffe-like), horse 0.47 (too short, head sits on the chest). Measure from landmarks; matters at any size where the
   head is more than 4 px.
4. A4 HEAD SIZE BY STYLE CANON, NOT MASCOT. Head length / WH: horse 0.38, deer 0.44 (sprite), cat 0.25, dog 0.28.
   pydraw cat c3 0.54 (2.2x, a kitten/mascot head on an adult cat), and c1/c2 and research20 base 37 are frontal
   mascot cats. A big head is a style choice (cartoon, chibi), not the default for oil, ink, woodblock.
5. A5 VALUE PLAN BEFORE LIGHT: subject light family vs shadow family, far legs one value step darker than near legs,
   lower legs as "points" when the species has them. Ablation "flat": value map -0.21 (horse), -0.14 (owl), -0.07
   (cat), squint +4 to +13; it is the only plan decision the global value metrics see. Copy A squint L1 39-112 vs Copy
   B 13-39: the key is wrong before anything else (bright green noon fields and cream rooms against dark or grey
   references). Matters at every size.
6. A6 POSE SILHOUETTE: SEPARATE THE FOUR LEGS AND THE WING. Diagonal pairs apart (walk: one fore lifted, hinds split);
   far legs offset 0.03-0.08 body lengths from their near partners so 3-4 legs read; a bird's raised wing is the
   silhouette (owl "stand4" = wing folded: silhouette IoU -0.53, pose rms +0.27). pydraw: horse h1-h4 and deer e1-e4
   have all four hooves down with near and far legs parallel (a standing pose for "walking"); owls are front-facing
   with folded wings in 4/4.
7. A7 PROPORTIONS IN WH UNITS: body length (point of shoulder -> buttock) 1.1-1.25 WH for horse/deer (refs 1.22,
   1.13); legs under the brisket 0.55-0.62 WH; hock height 0.29-0.38 WH (refs), level with the carpus. pydraw horse
   body 1.03 WH (short), deer legs 0.66 and hock 0.47 WH (stilts). Proportion error Copy A 17-66 % vs Copy B 0-7 %.
8. A8 BIRD FACE: TILT AND EYE SPACING. Koson's owl: eye line tilted 31 deg, eye spacing 0.34 of head width, facing
   3/4. pydraw o1-o4: eye line level, spacing 0.50 of head width, full front (the "owl emoji"). Ablation "headdef"
   (level, front): gesture +8 deg; at 512 the eye ring is 20-24 px, so this reads at any owl taller than ~60 px.
9. A9 GESTURE CURVE OF THE BACK FOR SITTING / CROUCHING. Straightening the topline matters for the sitting cat
   (silhouette -0.063, topline +2.7 %) and little for standing horses/deer (+0.9 %, < 0.01 IoU): one long S from ear to
   haunch is the sitting pose. Local displacement 0.6-6.2 px / 100 px: matters for sitting/curled animals above ~35 px,
   for standing ones only above ~100-300 px.
10. A10 THE PROMPT'S MEDIUM MUST NOT ADD OBJECTS OR BREAK THE STYLE. "children's book / storybook" adds a red book
   prop in d1-d3; "woodblock print" renders a posterized night with a flat grey band over the lower 40 % (o1-o3). These
   block every other rule. Matters at every size.

What did NOT matter on these five: equal chest and hip masses (silhouette change <= 0.018 IoU; local 0.5-3.3 px /
100 px, i.e. only for close-ups over ~60-400 px tall: in these pictures chest and haunch differ by under 15 % except
the sitting cat), contact shadows and texture on the global and landmark metrics (as in research 19, contact needs the
local contact_dL metric; texture <= 0.03 value map).

## Numbers: Copy A (pydraw, 512) vs Copy B (2D, artist order)

Frame metrics after resizing to the reference frame (Copy A is square, stretched). Landmark metrics in each image's
own frame, mirrored to the reference facing. gest = mean |error| of neck, head, back angles (owl: eye line, body axis,
wing); leg = mean |direction error| of every leg segment; bend = share of bending joints that bend the same way;
prop = mean |log ratio| x100 of WH-normalised proportions; pose = RMS landmark error after a similarity fit, in body
lengths. Copy A silhouettes: hand-traced polygon on the canonical render only (generic segmentation failed on pydraw
renders: it picked sky strips, rugs, an ear); other Copy A renders get frame value metrics only.

| animal | item | value map b6 | squint L1 | silhouette IoU | topline err % | gest deg | leg deg | bend ok | prop % | pose rms |
|---|---|---|---|---|---|---|---|---|---|---|
| horse | A h1 | .368 | 61.3 | .292 | 9.9 | 13.5 | 33.4 | .50 | 17.4 | .199 |
| horse | A h2-h4 | .369-.408 | 54.0-59.7 | | | | | | | |
| horse | B | .597 | 26.6 | .756 | 1.8 | 0.5 | 1.6 | 1.0 | 0.7 | .010 |
| cat | A c3 | .282 | 111.9 | .119 | 15.4 | 16.7 | 22.4 | .71 | 65.8 | .137 |
| cat | A c1, c2, c4 | .247-.300 | 99.0-124.1 | | | | | | | |
| cat | B | .480 | 38.9 | .933 | 1.4 | 1.1 | 0 | 1.0 | 4.0 | .005 |
| dog | A d1 | .385 | 39.1 | .297 | 19.8 | 20.4 | 16.0 | .60 | 39.1 | .303 |
| dog | A d2-d4 | .154-.334 | 35.2-53.7 | | | | | | | |
| dog | B | .584 | 19.8 | .807 | 5.2 | 0.8 | 0 | 1.0 | 1.5 | .005 |
| deer | A e1 | .227 | 76.5 | .176 | 12.4 | 17.5 | 28.9 | .50 | 33.9 | .208 |
| deer | A e2-e4 | .208-.292 | 69.9-78.4 | | | | | | | |
| deer | B | .791 | 12.7 | .680 | 9.9 | 0 | 0.6 | 1.0 | 0 | .009 |
| owl | A o1 | .258 | 98.9 | .321 | 10.3 | 71.1 | - | - | 31.3 | .515 |
| owl | A o2-o4 | .200-.248 | 86.6-106.7 | | | | | | | |
| owl | B | .535 | 23.1 | .870 | 4.0 | 3.5 | - | - | 6.8 | .052 |

Caveat (as in research 19): Copy B's landmarks were typed from the same study that produced the annotation, so its
landmark errors are a self-consistency floor, not an achievement. The information is in Copy A's numbers and in the
ablation deltas. Copy B's silhouette IoU (.68-.93) and value map (.48-.79) are earned by the construction and the
value plan. Copy B deer silhouette IoU is limited by my antlers (drawn as 1 px lines, the sprite's are a 3-4 px tree).

Proportions and angles behind the table (WH = withers height above the ground; head angle = poll -> nose below the
horizontal; neck angle = withers -> poll above the horizontal):

| | body / WH | leg under brisket / WH | head / WH | neck / WH | hock / WH | neck angle | head angle |
|---|---|---|---|---|---|---|---|
| horse ref / A h1 | 1.22 / 1.03 | .62 / .56 | .38 / .39 | .76 / .47 | .38 / .36 | 32 / 26 | 43 / 75 |
| deer ref / A e1 | 1.13 / 1.22 | .55 / .66 | .44 / .52 | .32 / .75 | .29 / .47 | 45 / 40 | 36 / 77 |
| cat ref / A c3 | 1.07 / .96 | .56 / .52 | .25 / .54 | .38 / .51 | - | 45 / 69 | 48 / 42 |
| dog ref (3/4 view) / A d1 | - | - | .28 / .39 | .32 / .19 | .26 / .26 | 14 / 29 | 22 / 48 |

Joint turns (deg, signed, facing right): horse ref fn (lifted) -105/+84/+25, hn +94/-40/-2, hf +59/-64/+7; horse A h1
fn +34/+15/+21, hn +13/+8/+12 (no zig-zag). Deer ref hn +50/-36/0; deer A e1 hn -2/-31/+29. pydraw rest table: ungul
hind +74/-57/-37, digi hind +76/-69/-39 (correct). So the error is introduced after the table (pose solve, 3D tubes
and projection, or the gait frame), not in the table. Candidate causes, NOT verified: thick leg SDF radii and smooth
unions filling the inside of the hock angle; gait frames with all four feet planted; the t16 "tprop" hock height.

## Ablation table (Copy B, one decision off at a time; delta vs Copy B base)

Full rows: out/copy20/animals/meas/<animal>_abl.txt/.json, all tables meas/tables.md. Signs: value/silhouette/bend:
negative = worse; leg/gesture/proportion/pose/topline: positive = worse.

| ablation | what changed (on the plan, never on pixels) | horse | cat (sitting) | dog (3/4) | deer (pixel) | owl |
|---|---|---|---|---|---|---|
| pyjoints | leg joints by pydraw's rule: rig/creature.py LEG rest table + 2-bone IK + fold for a lifted foot (2D port) | leg +35.9, bend -.25, sil -.096, pose +.088 | leg +21.6, bend -.43, prop +49, sil -.031 | leg +33.8, bend -.60, sil -.072, pose +.121 | leg +25.0, bend -.13, sil -.107, val -.079 | n/a |
| stand4 | pose silhouette off: toes under the roots, far legs hidden behind near legs (owl: wing folded) | leg +29.6, bend -.50, sil -.124, pose +.129 | leg +19.0, prop +70, sil -.008 | leg +20.6, bend -.60, sil -.085, pose +.141 | leg +24.7, bend -.63, sil -.085, val -.065 | sil -.530, top +3.8, prop +75, pose +.269 |
| headdef | neck and head at species.py neck_ang / hang (owl: head level and front) | gest +11.3, sil -.106, top +5.2, pose +.065 | gest +12.1, sil -.030, top +4.7 | gest +19.1, sil -.097, top +2.8, pose +.107 | gest +8.3, sil -.048, val -.027 | gest +8.3, sil +.006 |
| straight | topline on the withers-tailroot chord, straight crest and tail (owl: body axis vertical) | top +0.9, sil +.024 | top +2.7, sil -.063 | top +1.0, sil +.017 | ~0 | ~0 |
| equalmass | chest and hip ovals (owl: head and body) the same size | ~0 | sil -.018, squint +.9 | ~0 | ~0 | sil -.016, top +1.3, prop +2.6 |
| flat | value plan off: one local value for the subject, far legs = near legs, flat ground and sky | val -.206, squint +4.0 | val -.067 | squint +7.4 | val -.006 | val -.135, squint +13.3 |
| nocontact | no cast / contact shadow (owl: feet off the branch) | ~0 | val -.008 | val +.010 | n/a | sil -.136 (moved) |
| notexture | no fur / brush / spots | ~0 | val -.033 | ~0 | val -.030, top +4.1 (antlers) | val -.020 |

Size table (meas/scale.json): mean edge displacement / 95th percentile local displacement, px per 100 px figure height.

| | pyjoints | stand4 | headdef | straight | equalmass |
|---|---|---|---|---|---|
| horse (figure 215 px) | 1.7 / 7.9 | 1.5 / 9.3 | 1.0 / 11.2 | 0.5 / 3.3 | 0.0 / 0.5 |
| cat (371 px) | 0.5 / 4.6 | 0.4 / 2.2 | 0.4 / 5.9 | 0.8 / 6.2 | 0.2 / 3.2 |
| dog (243 px) | 1.1 / 5.8 | 1.0 / 4.5 | 1.0 / 8.2 | 0.6 / 4.5 | 0.0 / 0.8 |
| deer (49 px native, x4) | 1.3 / 6.1 | 1.5 / 6.1 | 0.8 / 4.1 | 0.1 / 2.0 | 0.0 / 2.0 |
| owl (180 px) | - | 7.6 / 17.8 | 0.4 / 2.2 | 0.1 / 0.6 | 0.8 / 3.3 |

Reading: the leg and head decisions move the silhouette by 4-11 px per 100 px of figure, so they are visible on any
animal taller than ~25-50 px (pixel sprites included: the deer is 49 px tall and pyjoints still costs .079 value map
there because thin legs are the sprite's main dark marks). Mass ratios and back curvature are close-up decisions.
Global value metrics only see the value plan (flat) and, on sprites, legs; the anatomy decisions only show in the
landmark and silhouette metrics. A critic needs both kinds (same lesson as research 19).

## Full rule list (executable), grouped

Legs and joints
- A1 (above) leg zig-zag on the drawn result. Measure: signed turn at each interior joint of the 2D chain
  root -> elbow/stifle -> carpus/hock -> fetlock -> toe (measure_an.turn), bend_ok vs the expected signs: hind
  (+, -, small), standing fore (small, small, small), lifted fore (-, +, +) facing right. Fix: pydraw/rig/creature.py:
  after projection, read back the 2D joint positions (they exist in B.legs[..].j) and assert the turn signs and
  magnitudes; if the drawn leg is straighter than 20 deg at the stifle/hock, reduce the joint radii (LEG_R hock
  .052 -> knobbier but thinner shank) or draw legs 2D (rule C9 of research 18: draw 2D in 2D).
- A1b walking = one foreleg lifted and folded (carpus 80-105 deg) in the chosen frame; hind legs split, the rear
  one pushing back with the hock behind the buttock line. Measure: lowest point of one fore toe >= 0.15 WH above the
  ground. Fix: rig/creature.py choose_view / gait frame choice: prefer the frame with max fore fold for "walking".
- A7 joint heights: carpus = hock height (0.29-0.38 WH) for ungulates, hock 0.26-0.30 WH for dog/deer, fetlock
  0.13-0.17 WH; legs under the brisket 0.55-0.62 WH. Measure: heights from the ground line.
- Leg widths at 512 (horse WH 145 px in the ref): forearm/gaskin 20-30 px, cannon 9-13 px, joints 1.2-1.4x the
  cannon width; per 100 px WH: forearm 15-20, cannon 7-9. Below WH 40 px, legs become 2-3 px lines with a 1 px knee
  knob (sprite: cannon 1-2 px, 3-4 px at the stifle). pydraw deer e1 legs are 4-6 px wide on a 160 px WH (2.5-4
  per 100 px) = stilts.

Head and neck
- A2 head axis below horizontal by activity: walking/alert 35-50 deg, sitting 45-50, grazing/drinking 70-90 (head
  down, neck below level), never 70+ unless the verb says grazing/drinking/sniffing. Fix: species.py hang becomes a
  function of the pose verb; default walking hang 40 for horse/deer (now 55/48 in the table, rendered as 75-77).
- A3 neck length and angle in WH: horse 0.7-0.8 WH at 25-55 deg; deer 0.35-0.5; dog 0.3; cat 0.35-0.4. Fix: check
  the deer rig neck_len .5 (drawn 0.75 WH).
- A4 head size by style: head length 0.25-0.45 WH for naturalistic styles; cartoon/chibi only on request (cat 0.25
  ref vs 0.54 drawn).
- A8 birds: face 3/4 by default, eye line tilt 0-35 deg, eye spacing 0.30-0.40 of head width; front-facing owl only
  for "front view" or icon styles.

Gesture and masses
- A9 one gesture line through ear, back and tail; for sitting/crouching/curled, a single S or C whose maximum
  deviation from the chord is >= 8 % of the chord. Measure: top silhouette profile (top_err).
- A11 masses: chest oval depth = 0.45-0.5 WH, hip oval 0.85-1.1x the chest for standing animals, 1.5-1.8x (radius)
  for a sitting cat (the haunch dominates). Measured effect small except in sitting poses; size rule: only above
  ~60 px figure height.
- A12 construction order (generic, code/quad.py): gesture -> masses -> barrel bridge -> neck crest arc (arch 0.1-0.2
  of the neck length) -> head as skull circle + muzzle circle hull -> legs as capsules joint to joint with per-joint
  radii -> tail as a tapered spline -> ears. This order makes every rule above a check on the plan before any pixel.

Silhouette and pose
- A6 legs separated: far leg toes offset >= 0.03 body lengths from the near partner's (or > 2 px at small size);
  diagonal pairs in walks; no two legs parallel for "walking". Bird wing raised when the verb or style suggests action.
- A13 3/4 view for dogs/cats in storybook styles: chest mass in front and larger, hip mass overlapped and smaller,
  body length shrinks to ~0.5 WH; pydraw draws pure profiles (dog d1 body 0.92 WH vs 0.49 in the 3/4 reference).

Value, contact, style
- A5 value families on the animal: light family (top planes) and shadow family (belly, far legs, under the jaw) as
  designed shapes (shadow band = shape minus itself shifted 7-10 px toward the light at a 200 px figure), far legs
  one value step darker, dark "points" from just above the carpus/hock for horses.
- A14 key from the reference medium: oil animal paintings are mid-dark key (Stubbs, Steinlen squint means 80-120 of
  255); woodblock grey paper mid key with reserved-paper moon; watercolour children's book high key with a vignette.
  pydraw's noon greens and cream rooms give squint L1 54-124.
- A15 style marks per medium: woodblock key lines on every shape in z order (a later shape hides the earlier line),
  watercolour pen line thin, broken (noise threshold), heavier on the shadow side; pixel 1 px dark outline outside
  the silhouette, 3-tone ramp, no anti-aliasing. These moved the global metrics by <= 0.03: style marks are last.
- A10 medium words must not spawn props or break the renderer (book, posterize band).

## Measurement recipes (code/measure_an.py, runnable on any image + a landmark json)

- Landmark schema (ann/*.json): pts {nose, eye, poll, ear, throat, withers, back, croup, tailroot, chest (point of
  shoulder), brisket, belly, buttock}, legs {fn, ff, hn, hf: [root, elbow/stifle, carpus/hock, fetlock, toe]},
  ground y, outline polygon. Owl: {crown, tuft1, tuft2, eye1, eye2, beak, breast, tail, foot, shoulder, wingtip,
  wingtrail}. pydraw can emit these directly from the rig (B.legs[k].j, B.poll, B.withers, measure(B)) after
  projection: that is the cheapest critic to add.
- gest_err / head_err / neck_err: angle differences of withers->poll, poll->nose, withers->croup (mirrored to the
  reference facing).
- leg_err and bend_ok: segment direction errors and the sign of the signed turn at each interior joint (only joints
  that bend > 8 deg in the reference count).
- prop_err: |log ratio| of body/WH, leg/WH, head/WH, neck/WH, hock/WH, carpus/WH.
- pose_rms: Procrustes similarity fit over all common landmarks, RMS / body length.
- top_err: top silhouette profile in bbox-normalised coordinates (32 columns), mean |dy| in % of the bbox height.
- Frame metrics: squint value map (quartile bands after a 6 px blur), squint L1 (8 px blur), notan IoU, silhouette
  and shape IoU (from measure.py of research 19).
- Size of a decision: code/scale.py (XOR of silhouettes, mean and 95th-percentile edge displacement per 100 px).

## Per-render diagnosis (current renders; files cited)

| render | what is wrong (anatomy / pose / plan) | rule | fix in pydraw terms |
|---|---|---|---|
| copyA/horse/h1-h4 (512), base/35_s0-s1 (grazing) | legs straight columns, no hock angle (turns 8-15 deg), all four hooves down for "walking", head 75 deg down, neck 0.47 WH, body short (1.03 WH); bright noon key | A1, A1b, A2, A3, A7, A14 | creature.py: assert drawn joint turns; walking frame with a lifted fore; hang by verb; mood key by medium |
| copyA/deer/e1-e4, base/34_s0-s1 | neck 2.3x too long, hock at 0.47 WH, legs 2.5-4 px per 100 px WH (stilts), head 77 deg down, hind leg bends at the wrong joint (deer e1 hn -2/-31) | A1, A2, A3, A7 | species.py deer neck_len / leg bone; same leg critic |
| copyA/cat/c3, c4 | head 0.54 WH (mascot) on an upright cylinder body, no haunch mass (sitting cat's haunch is the biggest mass), neck angle 24 deg off | A4, A9, A11 | species.py cat head size by style; sit pose must build the haunch oval 1.5-1.8x the chest |
| copyA/cat/c1, c2, base/37_s0-s1 | frontal mascot cat, 2 % of the frame, on a chair / sill; room high key | A4, A13; research 19 G1 | a profile or 3/4 sitting cat, subject 0.25-0.6 H in an interior close shot |
| copyA/owl/o1-o3 | woodblock style path posterizes the scene and lays a flat grey band over the lower 40 %; owl front-facing, wings folded, eye spacing 0.50 of head width, gesture error 71 deg | A10, A8, A6 | style path bug first; owl drawer: 3/4 face, tilt, optional raised wing |
| copyA/owl/o4, base/36_s0-s1 | front owl emoji: big yellow eyes, folded wings, level eye line; perch branch is a flat bar the feet do not wrap | A8, A6 | owl drawer (bird.py rig is bypassed for owls, line 118): enable the 3/4 rig owl |
| copyA/dog/d1-d3 | a red book prop from "children's book / storybook"; profile dog for a 3/4 prompt-neutral picture; head 48 deg down; hind joints bend the wrong way in d1 (bend_ok 0.6) | A10, A13, A2, A1 | lexicon: medium words are not objects; 3/4 view option |
| copyA/dog/d4 (pixel) | stocky legs as posts, pixel noon key | A1, A6, A14 | |
| base/33_s0-s1 (fox walking, pixel) | thin black stilt lower legs ending in loops; fore and hind legs both bend at mid height the same way | A1, A7 leg widths | same leg critic; lower-leg width 7-9 per 100 px WH |
| base/38_s0-s1 (bear in river) | bear fills 0.6 of the frame, legs as blobs (plantigrade OK), no river contact | research 19 G1, A6 | |
| base/42_s0-s1 (sheep, linocut) | wool blob on two posts (far legs hidden: the "stand4" ablation), head merges with the body | A6 | far legs offset, head outside the body hull |
| base/55_s0 (cow + farmer) | legs as straight posts, head down merged into the chest | A1, A2, A6 | |
| base/57_s0 (knight on a horse) | knight standing beside the horse, not on it | (composition) | rider attach |
| base/39, 40, 41 (heron ink, dog lying pixel, ducks ink) | heron OK; lying dog OK; ducks decoy-like with no neck curve | A9 for birds | |

## Methods that generalise, and what must not ship

Generalises: the 2D constructor (code/quad.py) and its plan-level ablations; the WH unit; joint-turn and head-angle
checks on the drawn landmarks; the size law (displacement per 100 px). Must not ship: the hand-typed landmark
positions, ovals and colours in code/cfgB_*.py and ann/*.json (they describe five pictures). The numeric ranges above
come from 4-5 references plus research16; widen them before making hard gates.

## Sources

- References: ref/SOURCES.md (Stubbs 1793 PD; Steinlen PD; Ohara Koson PD; Beatrix Potter 1908 PD; ScratchIO CC0).
- docs/research16/animals.md and its read sources: line-of-action.com animal leg cheat sheet and "digitigrade animals
  don't have backward knees"; vanat.ahc.umn.edu run/plate6; Clip Studio quadruped tutorial; artnerds.substack.com
  horse proportions (hock level with the chestnuts, just above the knee); Disney Family Museum "Silhouette" PDF.
- Head angle by activity, "points" on horse legs, walking frame with a lifted fore: from the references measured here
  and from memory of Ken Hultgren, The Art of Animal Drawing, and Eadweard Muybridge, Animals in Motion (not verified
  this round).
- Methods: docs/research18/copy_rules.md (C1-C9), docs/research19/copy_scene.md (measure.py, kit.py reused).

## Files
- code/: quad.py (2D quadruped constructor + ablations incl. the 2D port of pydraw's leg solve), copyB.py (runner),
  cfgB_{horse,cat,owl,dog,deer}.py, measure_an.py, measure.py and kit.py (from research 19), ablate.sh, measureA.sh,
  run_copyA.sh, copyA_jobs.txt, sheet.py, table.py, scale.py, grid.py, annview.py, fetch.py, search.py.
- ann/: ref_*.json (reference landmarks + outlines), A_*_*.json (Copy A canonical landmarks + outlines), A_bboxes.txt.
- copyA/ (20 renders at 512 + logs), copyA_384/ (first pass), abl/ (base + ablations, .png/.npz/.json), meas/,
  {horse,cat,owl,dog,deer}_sheet.png.
