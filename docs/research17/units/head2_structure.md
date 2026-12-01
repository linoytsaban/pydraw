<!-- wave 17 unit research round 2 (web, 2026-12-01) -->
# Unit study round 2: the head, neck and shoulders as ONE unit (structure + appeal)

Builds on head_neck_hair.md (R1-R36; not repeated here). Frame as in pydraw/anatomy/head.py: H = 1 = crown to chin,
y up (crown +0.5, chin -0.5), z = face direction, z = 0 = ear-canal plane, x = subject's left. "my estimate" marks
numbers that are mine; "my calc" marks arithmetic on a cited number. Blend radius k is in H units (IQ smin: k is the
fillet thickness), so k = 0.10 means a fillet one tenth of the head high.

## 0. What I read, and how much

- FULL TEXT (archive.org OCR, relevant chapters read verbatim): Loomis *Drawing the Head and Hands* (Plates 7, 20,
  40-42, 51-53, 59-60 text); Bridgman *Constructive Anatomy* ("The Neck", collar bone, back); Hampton *Figure Drawing:
  Design and Invention* (balance p.5, Head Drawing steps 1-7, profile, back of head, sternomastoid, shoulder girdle);
  Preston Blair *Cartoon Animation* (cute character, children).
- FULL TABLE / DATA: Glocker et al. 2009 (PMC3260535, baby-schema indices, table read); ANSUR II public CSVs
  (US Army, 4082 men / 1986 women; I computed the means and ratios myself); Wan, Rohrich et al. 2014 "Fat
  compartments in midfacial aging" and Farkas et al. 2013 "Science and theory behind facial aging" (Europe PMC full
  text, sentences grep'd, not read end to end).
- PAGE SUMMARY (fetch tool): Proko "Neck muscles - Form" notes; Proko "Sculpting a simplified head part 2" (only the
  instructor's critique replies, no video); anatomy4sculptors "Forming the head: simple to complex"; 80.lv Julia
  Pishtar tips, "stylized portraits quick guide", "rock star bust" (all thin on heads).
- SEARCH SNIPPET ONLY (weaker): Applied Sciences 2024 craniovertebral-angle norms; Ellenbogen-Karlin youthful-neck
  criteria (via plasticsurgerykey / entokey); forensic sex traits of the skull (GVSU osteology, FutureLearn);
  Cunningham 1986 abstract; Blender Studio stylized-head critique (snippet; page 403); straights-vs-curves blogs.
- NOT ACCESSED: Cunningham full PDF (blocked), Blender Studio videos, IQ "Selfie Girl" video/source, Creative
  Bloq ZBrush tutorials (truncated), Loomis *Fun with a Pencil* (not searched; Head and Hands covers the same ball).

## 1. Head on neck: the one-unit rules (N1-N8)

N1. The head hangs FORWARD of the neck. Hampton p.5: "the head is suspended out over the rib cage by the forward
angle of the neck. The neck and head are in turn balanced by the rib cage as it pushes at the opposite angle."
Proko (4 steps): draw the neck on a diagonal, the cervical spine pushes it forward. Proko critique of a student
sculpt: "the neck might need to be tilted a bit more forward to avoid the popsicle like feel".
Number: craniovertebral angle (tragus -> C7 skin point vs horizontal) mean 48.8 deg (SD 6.8), women 50.1, men 47.5,
about -1.6 deg per decade (Applied Sciences 2024, snippet). So the ear canal sits forward of C7 by
dy / tan(49 deg) = 0.87 dy (my calc). Our landmarks give about 63 deg (my calc: ear canal (y -0.08, z 0), c7
(y -0.75, z -0.34)): the neck is too upright, C7 should sit near z -0.58, or the head further forward.
```python
CVA = radians((50.1 if female else 47.5) - 1.6 * max(0, age - 30) / 10)   # age slope from the same study
c7 = ear_canal + (0, -dy, -dy / tan(CVA))      # dy ~ 0.67 H; then derive neck axis from c7 + pit, not from a tilt knob
```
N2. The neck leaves the skull BEHIND the jaw, under the ear. Proko: "the spine inserts on the back of the skull,
completely behind the jaw"; Loomis Plate 7: pivot "well inside the roundness of the neck and deep under the skull",
"a rotating action from a point a little back of the center line of the neck". Bridgman: the back of the neck is
"somewhat flat and overhung by the base of the skull". So in profile the occiput OVERHANGS the nape, and the front
of the neck emerges from under the jaw half way back, not from under the chin.
```python
neck_top = (0, nose_base_y - 0.10, -0.06)   # inside the skull, under the ear, my estimate
```
N3. Neck is lower in front, higher behind, and wider at the top in profile (Proko Form notes, verbatim:
"the neck is lower in the front and higher in the back", "the top of the neck is slightly wider than the bottom from
a side view"). Bridgman: it rises "from the sloping platform of the shoulders", "canopied in front by the chin".
N4. Neck thickness (ANSUR II, my calc with H estimated = 0.5 * (menton-sellion / 0.55 + tragion-top / 0.57)):
neck circumference / head circumference = 0.59 women, 0.69 men (direct ratio, no H needed). Equivalent neck diameter
0.49 H women, 0.56 H men; at the neck base 0.55 H / 0.61 H. Our female neck (2 * 0.215 = 0.43 H) is about 12% thin.
N5. Jaw-to-neck corner. Ellenbogen-Karlin youthful neck (secondary): a distinct lower jaw border from chin to angle,
a subhyoid depression, visible thyroid cartilage, visible front border of the SCM, cervicomental angle 105-120 deg
(a later study: 100 deg in young women; Halani: 90-120); SCM-to-submental angle about 90 deg. Proko: "The hyoid bone
marks the plane change from the underside of the jaw to the cylinder of the neck"; "There's attachments on the chin
that soften the transition underneath there". Loomis Plate 60 (girl): "The crease between the neck and jaw seldom
runs up to the ear but points below it. It is seldom sharply defined."
```python
# under-jaw plane: chin -> hyoid, nearly horizontal; front-of-neck line: hyoid -> pit; angle between them 105-120 deg
assert 105 <= angle_deg(chin - hyoid, pit - hyoid) <= 120
d = smin(skull, neck, k=0.06 + 0.04 * fat)       # soft corner; NOT smax-cut then refilled (that makes the notch)
```
N6. SCM is a diagonal bat from behind the ear to the sternum, wrapping the cylinder (Hampton: "aligned in a diagonal
from the manubrium to the base of the skull", "wrapping around the cylinder of the neck while moving back
spatially"; Bridgman: "bonnet-string muscles" that "almost meet at the root of the neck"). Proko: "broad and thin"
at the skull. Hampton back view = a "T" overlap of trapezius, neck, SCM, cranial mass, ear.
N7. Trapezius buttresses the head into the shoulders: Bridgman "Rising diagonally upward it braces the back of the
head"; from behind "a diamond with lower apex well down the back"; with the neck the back reads as "a diamond with a
very blunt top". Hampton shoulder girdle: a line through the pit of the neck and an equal line through C7, joined
by a top plane at the clavicle ends (like football shoulder pads). Bridgman: a triangular hollow behind the inner
two-thirds of the clavicle, between it and the trapezius.
N8. A bust is never a cut cylinder. Shoulder width (ANSUR II, my calc): biacromial 1.71 H women, 1.84 H men;
bideltoid 2.11 H / 2.25 H. Polycount sculptors: lower the cut into the chest so clavicles and scapula read.
80.lv bust block-out: "a main sphere for the head, two for the ears, a cylinder for the neck, and a deformed sphere
for the upper body part".
```python
bust = ellipsoid(p, c=(0, -1.15, -0.25), r=(0.86 if f else 0.92, 0.38, 0.30))  # biacromial/2; y,z my estimate
bust = smax(bust, -(p_y + 1.45) , 0.08)   # bottom closed by a ROUNDED cut far below the pit, my estimate
```

## 2. Skull silhouette: what makes it read as human (S1-S7)

S1. Cranium is 2/3 of the skull and the starting sphere (Hampton step 1: "The sphere represents the cranial mass,
which is 2/3 of the entire skull"); step 3 adds the jaw "by extending the lines of the cranial mass down to give the
skull an overall egg shape". Loomis: a ball "flattened at the sides and somewhat fuller in the back than the front".
S2. Real numbers (ANSUR II means, my calc): head breadth / head length = 0.77 (direct); head length
(glabella-opisthocranion) = 0.88 H; max breadth = 0.68-0.69 H; bizygomatic = 0.63 H; bizygomatic / head breadth
0.92 men, 0.905 women. So the BRAINCASE is wider than the cheekbones, and the head seen from above is long. Our
total skull width (wid 0.64, half_w 0.306 in a woman) is about 0.61 H: 10% narrow, and its widest point sits at the
ear plane instead of behind it (my reading of _loft: one width per height for front and back halves).
S3. Profile egg is tilted: Hampton step 2 gives the sphere a tilt line; anatomy4sculptors egghead: the cranium is an
egg and the face hangs beneath "following the natural curve of the face". Profile reads in/out alternation: Hampton
"the forehead pushes out, the eye sockets recede, the nose pushes forward, etc."
S4. Side plane: Hampton step 6, an ellipse between back of skull, hairline, outer brow and nose-base line, "the most
important stage in giving the head a 3-D appearance". anatomy4sculptors helmethead: "slice off the sides"; "the
front and back are sleek, while the sides (temples and cheeks) have sharp planes".
S5. Front view: thickest point of the skull is high; Proko critique: "that is where the thickest point of the skull
should be from the front view", and the back of the head "too thin from the front view" is a named fault. A
"facial features too large compared to the cranial mass" is another (same thread).
S6. Proportion marks used by both: anatomy4sculptors cut "the top sixth of the head (crown to hairline)" then thirds;
Hampton: base of nose half way between brow and bottom of jaw; sockets bottom half way nose->brow; eyes half way
socket->brow; nose->chin in three (lip split, top of chin).
S7. Sex at the skull level (forensic, secondary): male brow ridge and glabella "more pronounced", female "small or
nonexistent"; male forehead slopes back, female more vertical; mastoid large in men; gonial angle over about 125 deg
suggests female; male chin "square and broad", female "v-shaped and narrow". Loomis Plate 40: overall female
proportions "vary only slightly", bone and muscle "lighter and less prominent", brows "a little higher above the
eyes", mouth smaller, lips fuller, eyes "slightly larger"; "Do not stress the jaw and cheek muscles".
```python
cr = ellipsoid(rot_x(p - c_cr, -12deg), 0, (0.345, 0.40, 0.44))   # c_cr=(0, 0.10, -0.03); tilt my estimate
cr = cr * 1 + 0.06 * clip(p_z, 0, None) * |p_x|                  # narrower forehead than parietals, my estimate
cr = smax(cr, |p_x| - 0.31, 0.06)                                # Loomis/a4s side slice, soft (k 0.06)
```

## 3. Appeal: young, soft and attractive vs gaunt and old (A1-A8)

A1. Baby schema, measured (Glocker 2009, infants, head length = vertex-gnathion): forehead (vertex-nasion) / face
(nasion-gnathion) = 130.8% (SD 10.8), so nasion sits at 0.567 H below the crown (my calc); eye width / face width
18.5%; nose length / head length 14.8%; nose width / face width 24.3%; mouth width / face width 28.4%. High-schema
faces (wider face, taller forehead, larger eyes, smaller nose and mouth, within +/-2 SD) were rated cuter and drew
more care motivation. Schema effects on ratings of children fade after about 4.5 years (search snippet).
A2. Loomis baby (Plates 51-53): "the face, from the brows down, only occupies about one-quarter of the whole area of
the head"; nose upturned, bridge "rounded and close to the plane of the face"; upper lip longer; chin "recedes or
is well under the lips"; eyes "large and buttony", farther apart, "Eyes set too close together are unpleasant";
"the general shape of the baby's head is a bulge attached to a round ball"; "the face seems quite wide". Growth
moves the features UP because the jaw grows down: "the development of the lower jaw brings that downward".
A3. Loomis child (Plates 59-60): boy's face "relatively narrower", eyes look smaller as the face grows; "Little boys'
heads seem to extend far back because the neck is small"; girls "wider at the eyes", "jaw and chin are rounder",
"All the lines of contour are usually rounder"; girl's neck "round and small in proportion to the head".
A4. Blair (cute): "a large head ... a high forehead, and a small eye, mouth, and chin area"; eyes "placed low on the
head" and "large and wide-set"; ears small; "a baby chick has no neck (the head shape overlaps the body shape)".
A5. Adult female attractiveness (Cunningham 1986, abstract only): positive with "neonate" features (large eyes,
small nose, small chin), "maturity" features (prominent cheekbones, narrow cheeks) and expressive ones (high brows,
big smile). Note: prominent cheekbone + narrow cheek is NOT a hollow under the cheekbone; it is a high convex malar
mass that slopes smoothly to a slim jaw (my reading, consistent with A6).
A6. Youthful midface (Wan/Rohrich 2014, Farkas 2013): youth = a smooth convex "ogee" from lower lid into the cheek;
age = deflation of deep cheek fat and descent of superficial pads, giving nasolabial deepening, tear trough, malar
bags, jowls; "The smooth blend between the medial SOOF and the superior edge of the malar fat pad is lost, leading
to a harsh transition between the lid-cheek junction"; skeleton: maxilla retrudes, orbital aperture enlarges,
mandible shrinks; Donofrio: periorbital, buccal and perioral fat atrophy while submental, jowl, nasolabial and
lateral malar fat hypertrophy. Practical inverse: a young face has NO concavity between lid and cheek and NO
nasolabial groove, only a soft change of plane.
A7. Loomis on young women (Plate 42): "In drawing a fairly young woman, we let very little of the anatomy show on the
surface"; "smoothness and roundness are basically associated with the female, and squareness or angularity with the
male"; Plate 41: "Beauty of face is beauty of proportion". On babies he still wants "a certain blockiness of planes"
or the result "may lack character": soft forms, but readable plane changes, not mush.
A8. Stylised appeal (secondary): simplicity, "a design that is complicated or hard to read lacks appeal"; contrast of
straights against curves; avoid parallel lines (Tangled). Follygon: when "something small is off" a stylised face
turns "uncanny". Blender Studio critique (snippet): unclear neck shapes, "trapezius almost non-existent", jaw "too
long in height, a common mistake", chin "very pointy with very little volume to connect the jaw to the neck".
```python
youth = clip((40 - age) / 25, 0, 1)                     # my estimate
k_face = 0.08 + 0.04 * youth + 0.03 * (1 - sex)         # bigger fillets = softer, younger, more female
groove_depth = 0.0 * youth + 0.012 * old                # nasolabial / tear trough exist ONLY with age
```

## 4. Block-in order used by sculptors, and why primitive heads fail (B1-B5)

B1. Order (anatomy4sculptors, verbatim stages): foundation (helmethead ball with sides sliced, or egghead) ->
proportion marks -> "First-level blockout": tilt the forehead back, carve the sockets, nose wedge, cheekbones, mouth
and chin separation, ears, jawline, "neck triangles" -> "Second-level": lids, brow, under-eye, nose wings, philtrum,
cheek pads, nasolabial, chin volume -> "Blend planar breaks into more organic curves" at the temples, neck, jawline.
"The first-level blockout isn't about fine detail - it's about locking in major facial structures and transitions."
B2. Hampton: forms are "broken down into the most basic forms, and then reassembled - similar to a sculptor
progressively building up forms with clay"; features are "a tertiary concern".
B3. Stylised sculptors (80.lv Pishtar; quick guide; Blender Studio chapter titles): primary -> secondary -> tertiary;
"Start with big shapes"; "Stay low-res for as long as possible"; primitive head -> planar head -> stylise.
B4. Proko critique: get "the planes and shape of the head" before "lips, nostrils, dug out eye sockets".
B5. Why our primitive/loft head fails (my synthesis of the above against the renders): (a) too many small bumps
(cheek, temple, brow, chin, masseter, hollows) added before the 4-5 big masses are right, each one a hard local
change = "harsh"; (b) joins made with small k (0.004-0.03) and smax CUTS, where sculptors blend planar breaks into
large curves; (c) the face is a front-loaded profile (contour f) on a section shape, not a mass that sinks into the
ball, so it reads as a mask; (d) no secondary FORMS between primaries (cheek pad, chin volume, neck triangles), so the
transitions are empty grooves; (e) the neck stops at a plane instead of continuing into trapezius and chest.

Soft vs sharp (sources + my estimate for k): SOFT (k >= 0.08 H): cranium-face, face-jaw, cheek pad into jaw, jaw
into neck (k 0.06-0.10), neck into trapezius/chest (0.10-0.15), baby everything. MEDIUM (0.03-0.05): sockets, muzzle
into cheek, chin mound, SCM into neck. SHARP-ish (0.01-0.02): brow corner and temple turn on men (a4s: "sides have
sharp planes"), lower jaw border on lean adults (Ellenbogen "distinct inferior mandibular border"), lip edges, nostrils.

## 5. Ranked fix list for our head

1. Neck plugs under the chin, deep notch, flat cut bottom (worst in profile). Fix with N1-N5, N7, N8: build C7 from
   the CVA (about 49 deg), let the neck top enter the skull under the ear behind the jaw angle, front of neck lower
   than back, female neck diameter 0.49 H; replace skull smax under-jaw cut + refill with ONE soft smin (k 0.06-0.10)
   and a hyoid landmark that sets a 105-120 deg cervicomental angle; replace the pit-C7 cutting plane by trapezius
   slopes + clavicle bar + bust ellipsoid of 1.7-1.8 H width closed by a rounded bottom far below.
2. Box cranium, no back of the skull. Fix with S1-S5: a tilted egg/ellipsoid primitive (not a loft) with breadth
   0.69 H, glabella-occiput 0.88 H, breadth/length 0.77, max breadth behind the ear and high (parietal), soft side
   slices (k 0.06), occiput overhanging the nape (N2).
3. Face is a flat mask on the front. Fix with S1, S3, S4, B1, B5c: face mass centred INSIDE the ball (sinks 30-40%,
   my estimate), smin k 0.10, Hampton side-plane ellipse so the cheek wraps to the ear; bizygomatic 0.63 H is
   narrower than the braincase 0.69 H, so the face never stands proud of the skull silhouette from the front.
4. Gaunt, old, harsh faces (deep folds, hollow cheeks). Fix with A5-A7, B5a-b: delete nasolabial/under-cheek
   hollows and narrow muzzle "barrel" exponent below age 40; one convex cheek mass per side (malar fat + zygoma) that
   blends lid -> cheek -> jaw as an ogee; shallower sockets; larger k everywhere for women and the young; planes
   suggested by soft turns, not grooves.
5. Long midface. Fix with S6, S7, A1: check nose base at 0.714 H (Loomis) and half way brow -> jaw bottom (Hampton),
   eye at 0.5 H; women: eyes slightly larger, brows higher (Loomis), shorter jaw height (Blender critique "jaw too
   long in height"); nose length / head length for a cute face near the infant 14.8% only on babies.
6. Baby looks like a compressed adult. Fix with A1-A4: nasion at about 0.57 H (Glocker 1.31 ratio), face "a bulge
   attached to a round ball", wide face, wide-set adult-size irises, low flat nose bridge, upturned tip, long upper
   lip, chin under the lips, buccal fat, almost no neck (head overlaps the body), no SCM/trapezius/larynx, soft k.

## 6. Recommended block-in recipe (12 forms) for a neutral adult head + neck + shoulders

All centres in H units (my estimates unless tagged); `smin` = repo polynomial smin; order = build order.
```python
def bust_sdf(p, L, s, age):                       # s: 0 female .. 1 male
    q = mirrored(p)
    # 1 cranium: tilted egg, breadth 0.69 H, glabella-occiput 0.88 H (ANSUR), fuller behind (Loomis)
    d = egg(rot_x(p - (0, 0.10, -0.03), -12deg), r=(0.345, 0.40, 0.44), back_fullness=0.06)
    d = smax(d, abs(p.x) - 0.31, 0.06)                                  # 2 side slices (Loomis, a4s), soft
    # 3 face mass: brow -> upper lip, sunk into the ball (centre z 0.20, front reaches stoss z 0.45)
    d = smin(d, ellipsoid(p, (0, -0.12, 0.20), (0.27, 0.30, 0.25)), 0.10)
    # 4 jaw wedge: two capsules jaw_angle -> chin + chin mound; angle under the ear, low (Loomis, Bridgman)
    jaw = smin(capsule(q, L.jaw_angle_L, L.chin_front, 0.06 + 0.015*s), sphere(p, L.chin_front - (0,0,0.03), 0.07), 0.05)
    d = smin(d, jaw, 0.08)
    # 5 muzzle barrel (dental arch), vertical ellipsoid, blended not grooved
    d = smin(d, ellipsoid(p, (0, -0.31, 0.33), (0.17, 0.12, 0.12)), 0.06)
    # 6 cheek mass per side: zygoma + malar fat, below and outside the eye, 1/3 back (Bridgman), convex ogee
    d = smin(d, ellipsoid(q, (0.20, -0.08, 0.27), (0.11, 0.09, 0.10)), 0.08)
    # 7 brow bar (men) and 8 socket carve (everyone, shallow)
    d = smin(d, capsule(q, (0.0, 0.07, 0.43), (0.19, 0.08, 0.33), 0.025 + 0.015*s), 0.03 + 0.02*(1-s))
    d = smax(d, -ellipsoid(q, L.socket_L, (0.075, 0.055, 0.05)), 0.04)
    # 9 neck: round cone from inside the chest to inside the skull under the ear, axis from CVA (N1-N4)
    d = smin(d, round_cone(p, L.neck_base, L.neck_top, r0=0.27 + 0.03*s, r1=0.25 + 0.03*s), 0.08)
    # 10 SCM pair: mastoid -> beside the pit (Hampton bat), 11 trapezius slope: nape -> acromion (Bridgman)
    d = smin(d, round_cone(q, L.mastoid_L, L.pit + (0.03, 0.02, -0.02), 0.045, 0.03), 0.05)
    d = smin(d, round_cone(q, L.nape + (0.04, 0, 0.02), L.acromion_L, 0.07, 0.09 + 0.02*s), 0.12)
    # 12 chest/shoulder mass: biacromial 1.71-1.84 H (ANSUR), clavicle bar on top, rounded bottom (N8)
    d = smin(d, bust_ellipsoid(p, half_w=0.86 + 0.06*s), 0.15)
    return d            # nose, eyes, lips, ears come from the features lane AFTER 1-12 read right
```
Acceptance checks (all from sections 1-3): profile CVA 45-55 deg; cervicomental 105-120 deg; occiput behind the
nape by >= 0.05 H (my estimate); front-view skull widest above the ear, wider than the zygomas; no surface point
between lid and jaw lower than the straight lid-to-jaw chord in a horizontal slice for age < 40 (ogee convexity test,
my operationalisation of A6); silhouette from every yaw shows shoulders, never a cut tube.

## 7. Variants (what changes from the neutral recipe)

| type | cranium / face | features + soft tissue | neck + shoulders | source |
|---|---|---|---|---|
| woman | same frame (Loomis "vary only slightly"); breadth 0.69 H; forehead more vertical, no brow bar | eyes slightly larger, brows higher, mouth smaller, lips fuller; cheek mass larger, k +0.03; jaw angle > 125 deg, v-shaped chin; jaw height not long | neck 0.49 H, smooth larynx, biacromial 1.71 H, CVA 50 | Loomis 40-42, forensic, ANSUR, Cunningham |
| man | brow bar + glabella, forehead slopes back, larger mastoid | square broad chin, more obvious planes, k smaller at brow/jaw border | neck 0.56 H, Adam's apple, biacromial 1.84 H, CVA 47.5 | Loomis 42, forensic, ANSUR, Proko |
| child (~6) | face narrower than baby, cranium extends far back | eyes look smaller as face grows; girl rounder, wider at eyes; boy blockier | neck "small", round; head reads to extend back | Loomis 59-60, Blair |
| baby | nasion ~0.57 H; face a wide bulge on a round ball; no side slices | adult-size irises, wide-set; low flat bridge, upturned tip, long upper lip, chin under lips; buccal fat, all k >= 0.10 | almost no neck, head overlaps body; no SCM / trapezius / larynx | Glocker, Loomis 51-53, Blair |
| elderly | same construction (Loomis 31); orbits larger, maxilla back, mandible smaller | ADD tear trough, nasolabial groove, jowl and submental fullness, temple hollow; cheek mass lower and smaller | CVA -1.6 deg per decade (head further forward), jaw border lost, neck bands | Farkas, Wan/Rohrich, CVA study |

Sources: archive.org/details/andrew-loomis-drawing-the-head-and-hands; archive.org/details/constructiveanat00brid;
Hampton, Figure Drawing: Design and Invention (2009); Blair, Cartoon Animation; pmc.ncbi.nlm.nih.gov/articles/PMC3260535;
tools.openlab.psu.edu/publicData/ANSUR_II_{MALE,FEMALE}_Public.csv; europepmc PMC4174112, PMC4174174;
proko.com/course-lesson/how-to-draw-neck-muscles-form/notes; proko.com/course-lesson/sculpting-a-simplified-head-part-2;
proko.com/lesson/drawing-any-head-with-the-4-steps-extreme-poses; anatomy4sculptors.com/blog/forming-the-head-simple-to-complex;
mdpi.com/2076-3417/14/19/8639 (CVA); plasticsurgerykey.com/3-analysis-of-the-neck (Ellenbogen); pressbooks.gvsu.edu/introhumanosteology;
genepi.qimr.edu.au (Cunningham 1986, abstract); 80.lv (Pishtar tips, stylized portraits guide, rock star bust);
studio.blender.org/training/stylized-character-workflow; follygon.com; iquilezles.org/articles/smin.
