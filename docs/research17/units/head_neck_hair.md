<!-- wave 17 unit research (web, 2026-12-01) -->
# Unit study: the head as a whole, the neck, the hair, and the value map of the face

Scope: base structure only (no expression, no pose library). Everything below is meant to become
(a) one shared 3D head model with named landmarks, (b) its 2D projection for the pixel renderer,
(c) a critic checklist. Units: H = head height, crown to chin (hair excluded). y is up, +z is the
direction the face points, x is the head's right-to-left; adapt to the repo's axis convention.

## 0. What I read (and how much)

- FULL TEXT (OCR djvu.txt, relevant chapters read verbatim): Loomis *Drawing the Head and Hands*
  (text and captions only, plate drawings not seen); Bridgman *Constructive Anatomy* 1920 ("The Neck", "The Head").
- PAGE SUMMARY (fetch tool, quotes extracted): Proko neck (Anatomy+Motion, Form), Proportions of the
  Head, How to Draw Hair, Planes and Forms (Hampton), 4 Steps (description only); finearttutorials
  Reilly Abstraction; Gurney color zones; Tuts+ anime heads + pixel portrait; Slynyrd Pixelblog 49;
  BPS digest of Ostrofsky et al. 2016; Inigo Quilez smin.
- SNIPPET ONLY (weaker): Clip Studio/Skillshare anime-hair and chibi guides, Pixnote, Rapid Fire Art, Emptyeasel.
- NOT ACCESSED: Sycra, Marc Folly (video), Asaro's own booklet, Proko premium videos, Reilly primary
  material (none exists in print). Numbers marked "my estimate" are mine, not from a source.

## 1. Proportions and anatomy (rules R1-R12)
R1. Eye line at half the head height. Loomis, Standard Head: the unit scale puts "the line of the
eyes at the halfway division of the whole head from top to bottom". Proko assignment: "Draw the
horizontal line for the eyes, halfway between the top and bottom of the egg." Ostrofsky et al.
2016 (BPS summary): about 95% of non-artists draw eyes too high, and a bald head makes it worse,
because people ignore the forehead.
```python
L["eye_y"] = 0.5 * H          # from crown; NEVER derive from face-box centre
```
R2. Face thirds plus the half-unit cap. Loomis Plate 18: head 3.5 units high, "The three units
divide the face into forehead, nose, and jaw. Ears, nose to brow, lips and chin are each one unit."
So crown->hairline = 0.5 unit, hairline->brow = brow->nose base = nose base->chin = 1 unit.
In H: hairline 0.143, brow 0.429, eye 0.5, nose base 0.714, chin 1.0.
Reilly (finearttutorials): eye line sits between the brow and nose lines, the higher of two third
marks "just below the brow". Proko: nose base "slightly closer to the eye line than the bottom of
the egg"; lips "one-third of the way down between the nose and the bottom".
```python
FR = dict(hair=0.5/3.5, brow=1.5/3.5, eye=1.75/3.5, nose=2.5/3.5, mouth=2.5/3.5+(1/3.5)/3, chin=1.0)
```
R3. Width: front view about 3 of the same units wide including ears, i.e. W = 3/3.5 H = 0.857 H
(Loomis Plate 18, "nearly three units wide (to include the ears)"). Reilly: divide the head along
the brow line into fifths; the 2nd and 4th fifths are the eyes, the middle fifth is the nose
width. The "five eyes" rule refers to the whole skull width at eye level, not the face (Proko
community note; Reilly fifths agree). Bridgman's cage (cheek to cheek, no ears) is "one and
three-quarters times" as long as wide: face/skull width = H/1.75 = 0.571 H.
```python
eye_w = W_skull/5; eye_gap = eye_w   # W_skull ~ 0.57-0.62 H (my estimate bridging Bridgman 0.571 and Reilly)
```
R4. Depth: in profile the head "fits exactly into a square three and one-half units in each
direction", nose tip to back of head = 3.5 units = 1.0 H (Loomis Plate 18). So side-view depth
is about the head height, and much more than front width. Missing depth = no back of skull.
```python
D = 1.0 * H     # nose tip to occiput; cranium ellipsoid z-radius ~0.42 H (my estimate after subtracting nose+face)
```
R5. The ear sits on the side plane, between brow line and nose line, behind the jaw hinge.
Loomis Plate 1: "The ears attach along the halfway line (up and down) at a distance about equal
to the space of from the brows to the bottom of the nose." Plate 3: "The ears are about parallel
with the lines of the brows and that of the nose." Bridgman: ear canal roof to nose base is one
arm of the cranio-facial right angle.
```python
L["ear_top_y"], L["ear_bot_y"] = FR["brow"], FR["nose"]; L["ear_z"] = L["face_z"] - (FR["nose"]-FR["brow"])*H
```
R6. Jaw attaches halfway round the ball; the jaw angle is under the ear, not under the cheek.
Loomis Plate 1: "the jaw line, which connects about halfway around the ball on each side"; Plate 3
"the jaws attach halfway around on each side". Bridgman: the jaw-corner wedge lies "outside of and
behind" the cheekbone-to-chin line, "with a very low apex". Proko: "the spine inserts on the back
of the skull, completely behind the jaw."
```python
L["jaw_angle"] = (±0.40*H, 0.80*H, ear_z + 0.05*H)   # x/y/z my estimate; y = between mouth and chin
```
R7. Cheekbones sit back from the face front and below the brow. Bridgman: "The cheek bones set
back from the front of the cage about one-third of the distance to the ear"; the cheekbone wedge
"moves outward and downward until it just passes the curve of the cranium, then down and in, in a
long sweep, to the corner of the chin". Loomis Plate 3: "the eyes and cheekbones are below the
brow line."
```python
L["cheekbone"] = lerp(L["face_front"], L["ear"], 1/3); L["cheekbone"].y = FR["eye"]+0.07*H  # y my estimate
```
R8. Three masses. Bridgman: "The masses of the head are the cranium, the skeleton of the face,
and the jaw." Loomis: cranium "most nearly like a ball, flattened at the sides and somewhat fuller
in the back than the front"; face bones are "fastened to the front of this ball".
```python
d = smin(smin(cranium, face_mask, k1), jaw, k2)   # three primitives, never one ellipse
```
R9. Neck is a forward-tilted cylinder, lower in front. Bridgman: "the neck rises, a cylindrical
column, curving slightly forward even when the head is thrown well back. It is canopied in front by
the chin." Proko (Form): "The axis of this cylinder is tilted forward to counterbalance the angle of
rib cage"; "the neck is lower in the front and higher in the back"; "the top of the neck is
slightly wider than the bottom from a side view."
```python
neck_axis_tilt = radians(15-20)   # my estimate; sources give direction, not degrees
```
R10. Sternocleidomastoid V + trapezius buttress. Bridgman: from "bony prominences back of the ears
two muscles (sterno-mastoid) ... descend to almost meet at the root of the neck, forming a
triangle whose base is the canopy of the chin"; the trapezius "braces the back of the head";
"The strength of the neck is therefore at the back, which is somewhat flat and overhung by the
base of the skull." Proko: SCM from mastoid (behind bottom of ear) to top of sternum and medial
third of clavicle, two heads; clavicle gap at the pit "about one eyeball wide"; "The throat sits in
front of the spine, making up for half the width of the neck."
```python
L["mastoid"]=(±0.30*H, FR["nose"]*H+0.03*H, ear_z-0.03*H); L["pit"]=(0, chin_y+0.55*H, face_z-0.45*H)  # my estimate
scm = capsule(p, L["mastoid"], L["pit"]±(eye_w/2,0,0), r=0.035*H)
```
R11. Throat landmarks, sex differences. Proko: hyoid "marks the plane change from the underside of
the jaw to the cylinder of the neck"; Adam's apple "90 degree angle on men", women "more open 120
degree angle". Bridgman: thyroid gland "larger in women", Adam's apple "larger in men".
Loomis: head tipped back squeezes the neck and forms "a crease at the base of the skull"; tipped
forward, the larynx "hides itself within the neck".
R12. Variation by type (base structure, not expression).
- Male vs female (Loomis Plate 42): "smoothness and roundness are basically associated with the
  female, and squareness or angularity with the male"; male "heavier bone and muscle construction
  and the more obvious planes", female nose and mouth "more delicate". Tuts+ anime adds male:
  lower thicker brows, narrower eyes, stronger jaw, thicker neck.
- Baby (Loomis Plates 51-52): "The face to the brows occupies about one-fourth of the whole head.
  This sets the eyes below the halfway point." Quarter divisions: brows line 1, nose 2, mouth
  corners 3, chin slightly below 4. Longer upper lip, receding chin, upturned nose, eyes look large
  and "farther apart", ear "well below the middle". Age reads from eye vs middle line.
- Elderly (Loomis Plate 31): cheekbones, jaw corners, chin bone "more evident"; nose and ear
  cartilage larger; flesh sags along the jaw; lips thinner and inward; hairline "moves up and
  back"; "we draw the head from the same basic construction."
```python
AGE = {"baby": dict(face_frac=0.25, eye=0.58), "adult": dict(face_frac=1-0.5/3.5-1/3.5, eye=0.5)}  # baby eye=0.58 my estimate
```

## 2. Construction order (R13-R15)
R13. Loomis ball-and-plane (Plates 1-4, verbatim order): ball with axis; quarter it and add the
equator; "slice off a fairly thin slice on each side" (side planes); "The 'equator' becomes the
brow line"; one meridian is the face middle line; "About halfway up from the brow line to the
axis, we establish the hairline"; drop the middle line off the ball and mark two equal spaces
(nose, chin); draw the jaw from halfway round the ball to the chin; place ears. The key point is
the "stoss" (brow line x middle line), which "determines the position of the facial plane on the
ball". Loomis rejects starting from a feature: "impossible to draw the head correctly by starting
with an eye or nose". "Be able to draw the unseen ear."
```python
def build_head(params): ball(); side_planes(); cross(); face_thirds(); jaw(); ears(); THEN features()
```
R14. Reilly rhythms (finearttutorials, 27 steps): quartered circle -> inscribed square gives
hairline and nose line -> chin -> eye line -> jaw from eye-line ends curving in at the mouth line ->
fifths on the brow -> muzzle/nasolabial/chin ovals -> zygomatic, temple, cranial curves -> features.
Code: each Reilly curve is a named spline between landmarks (faint form lines in inked style).
R15. Proko/Hampton order: temporal fossa (brow to nasal-aperture line, temple to back of head),
ear, TMJ, jaw, cheekbone, front plane, socket plane, nose, denture sphere, chin. Proko 4 steps:
cranial mass, tilt ("avoid static, vertical alignments"), jaw + cross, perspective ellipses.

## 3. Turning and tilting (R16-R19)
R16. Guide lines are curves on the ball, not lines on a disc: "the all-important cross on the
ball" (Loomis Plate 2). Code: project 3D landmarks; never place features in 2D.
R17. Three-quarter: the far side compresses and the near cheekbone leads. Emptyeasel: "the
eyebrow usually extends forward a bit more than the cheekbone". Rapid Fire Art (Loomis 3/4): the
far edge of the face is a contour from brow line to chin line drawn "while visualizing the shape of
the skull". Silhouette changes (my synthesis from these + Bridgman planes): far brow ridge notch,
far cheekbone bump, and the jaw angle become contour points; the back of the skull grows on the
near side.
```python
for name in ("brow_far","cheekbone_far","jaw_angle_far","chin"): silhouette_points.add(proj(L[name]))
```
R18. Tilt down: brow drops, neck hides. Proko: "If the head is tilted far forward, the brow is very
low, and the neck might barely be visible." Loomis: pivot is "well inside the roundness of the
neck ... a little back of the center line of the neck", a rotation not a hinge.
```python
R = rot_x(pitch) about pivot=(0, chin_y+0.05*H, ear_z-0.05*H)   # pivot position my estimate
```
R19. Bridgman's block: cage front oblong, sides square; it "carries with it from any angle its
perspective and its foreshortening". Use cage (W 0.571 H, D ~1.0 H) as a perspective sanity box.

## 4. Planes, light and value (R20-R25)
R20. Plane map. Bridgman: forehead "slopes upward and backward to become the cranium; and the
sides turn sharply to the plane of the temples"; face plane split by "a line from the outer corner
of the cheek bone to the center of the upper lip"; the outer part turns into the jaw plane, split
again by the masseter line "from the outer border of the cheek bone to the corner of the jaw".
Eye region: three planes (nose bridge to eye; brow to cheekbone, itself split in two). Asaro
(secondary summaries): the brow corner where the front turns to the side is the key landmark;
cheek is mostly a downward-facing plane under prominent cheekbones.
```python
PLANES = {"forehead":(0,.3,1),"temple":(1,.1,.3),"brow_under":(0,-.6,.8),"cheek_front":(.3,-.1,1),
          "cheek_side":(1,-.3,.4),"jaw_side":(1,-.2,.2),"under_jaw":(0,-1,.2),"nose_under":(0,-1,.3)}  # normals my estimate
```
R21. One light, three tones. Loomis TONE: "Hold the light down to one source"; form "exists only
as light, halftone, and shadow"; cast shadow continues to another plane "like the wall, or down
across the neck under the chin"; "The nose casts a shadow in a bright light; the cheeks, being
rounder ... blend the shadow with the light"; Plate 34: make "all the planes in the light a little
lighter than they appear, and those in the shadow a little darker".
```python
v = light if n.dot(L)>0.35 else (half if n.dot(L)>0 else shadow)   # 3 bands; thresholds my estimate
```
R22. Value pockets for a top-side key light (my synthesis of Loomis cast-shadow rule + Bridgman
planes): eye sockets under the brow, under the nose, under the lower lip, under the chin onto the
neck, under the cheekbone, and the side plane on the shadow side. These are the minimum darks.
```python
DARKS = ["socket_L","socket_R","under_nose","under_lip","under_chin_cast","under_cheekbone","side_shadow"]
```
R23. Edges (Loomis): too blended "loses character", too sharp "hard and brittle". Code: hard edge
on cast shadows (nose, chin), soft 1-2 px ramp on the cheek terminator.
R24. Colour zones. Gurney (2008): forehead "whitish or golden"; "From the forehead to the bottom of
the nose is reddish"; nose to chin "bluish, greenish, or grayish" (strongest on bearded men,
subtle on others; Gurney later warns to compare, not follow rules blindly).
```python
skin = base; skin[forehead]+=warm_yellow*0.04; skin[brow..nose_base]+=red*0.06; skin[nose..chin]+=cool*0.03  # amounts my estimate
```
R25. Pixel palette ramp (Tuts+ pixel portrait): build skin shades by shifting saturation and
brightness by about 10% steps and hue about 10 degrees; too many similar shades "look like poorly
rendered gradients", so remove shades and break concentric rings.

## 5. Hair (R26-R30)
R26. Hair is a volume on a skull you already drew. Proko hair: start from "the volume of the
head"; hair groups "wrap around the form underneath and inherit the same light patterns". Loomis:
"Look for the mass effect of forms in the hair rather than the detail"; "simple planes are much
more effective than the photographic representation of every strand".
R27. Thickness off the skull. Anime hair guides (secondary): leave a gap so hair does not lie
flat on the skull line; start with a helmet shape floating above the head; vary the distance.
```python
hair = shell(cranium, offset=t(theta)) where t: 0.03 H at temples, 0.06-0.10 H at crown/back  # my estimate
```
R28. Hairline, parting, sections. Secondary guides: place hairline first, then part, then front,
sides, back/top masses (top and back set the volume). Loomis: hairline is the top of the face
third; for age it "moves up and back". Tuts+ pixel portrait: draw hair asymmetrically.
```python
hairline = curve(temple_L, widow_peak_offset, temple_R); part_x = rng.choice([-0.12,0,0.12])*H  # asymmetric
```
R29. Locks, not strands. Proko: design shapes "as volumes, not strands"; a lock is "like a ribbon
with some thickness"; straight hair is "just gonna get a cylinder"; "drawing the strands is the
last step, Not the first"; vary "length, thickness, edge, and value"; secondary: clumps cast
shadows on clumps, avoid very jagged clumps; ends taper.
R30. Hair light. Proko: shadows as flat, connected, low-texture shapes; "halftones are mostly
gradations" and carry texture; "Have the highlights glow", connected, varied; "The connection to
the skin shouldn't be outlined", break the outer edge with stray strands, else "it will look like
a wig".

## 6. Stylisation ladder (R31-R33)
R31. Kept at every level: eye line near 0.5 H (or lower), centre line, cranium above the brow,
jaw from the side plane, neck behind the chin. Dropped progressively: secondary planes, nose
bridge, lips, ears, then nose and mouth.
| level | head:body | eye line | dropped | source |
|---|---|---|---|---|
| realistic | ~1:7.5-8 | 0.50 H | nothing | Loomis |
| semi-real | ~1:6-7 | 0.50 H | wrinkles, small planes | Loomis "eliminate wrinkles" |
| anime | ~1:6-7 | on or under 0.50 | lip lines minimal, nose often only tip | Tuts+ anime |
| chibi | 1:2-3 | low; "as low as possible" | nose, often mouth detail | Clip Studio chibi |
| pixel 64-48 px head | n/a | 0.50 | strands, 2nd planes | Tuts+ pixel: face 50-75 px |
| pixel 32-24 | n/a | 0.5-0.55 | ear detail, nostrils | my estimate |
| pixel 16-12 | n/a | 0.55 | nose, lips; eyes 1-2 px | Slynyrd ~12-13 px head (my calc); Pixnote |
| pixel 8 | n/a | 0.6 | all but eyes + hair mass | Pixnote 1x1 eyes (my estimate otherwise) |
R32. Anime construction (Tuts+): sphere cranium; eyes on or under the middle line, one eye apart;
nose halfway down the lower half; mouth on the first third-line under the nose; ears between the
middle and nose lines; hairline halfway up the upper half; neck "thin ... merge gently with the
jawline". Chibi (Clip Studio, Skillshare): 2-3 heads tall; features low so it does not read as
"a realistic head on a tiny body".
R33. Pixel rules. Slynyrd: smaller sprites need "abstraction, and omission of facial features".
Pixnote: a one-pixel eye shift "dramatically changes the impression", so eye coordinates must be
snapped from projected landmarks, never hand-offset. Silhouette must read as a solid fill.
```python
def snap(px): return int(round(px))  # snap AFTER projection; at <=16 px force symmetric eye columns
```

## 7. How to code it (R34-R36)
R34. One parametric 3D head, landmarks first. Use repo primitives (`ellipsoid`, `capsule`,
`smin` in pydraw3d/sdf.py; IQ smin: k is in distance units = blend thickness).
```python
def head_sdf(p, P):
    cr  = ellipsoid(p, (0, P.cr_y, P.cr_z), (P.cr_rx, P.cr_ry, P.cr_rz))      # flattened-side ball
    cr  = np.maximum(cr, np.abs(p[:,0]) - P.side_cut)                           # Loomis side slices
    face= ellipsoid(p, (0, P.face_y, P.face_z), (P.face_rx, P.face_ry, P.face_rz))
    jaw = capsule(p, L["jaw_angle_L"], L["chin"], P.jaw_r); jaw = smin(jaw, capsule(p, L["jaw_angle_R"], L["chin"], P.jaw_r), P.k_chin)
    brow= capsule(p, L["brow_L"], L["brow_R"], P.brow_r)
    chk = smin(sphere(p, L["cheekbone_L"], P.cb_r), sphere(p, L["cheekbone_R"], P.cb_r), 0)
    sock= np.minimum(sphere(p, L["socket_L"], P.sock_r), sphere(p, L["socket_R"], P.sock_r))
    d = smin(smin(smin(cr, face, P.k1), jaw, P.k2), smin(brow, chk, P.k3), P.k3)
    return np.maximum(d, -sock)                                                  # carve sockets
```
R35. Landmark dict is the single source of truth (features attach here; 2D renderer projects it):
`crown, hairline, stoss(glabella), brow_L/R, eye_L/R, socket_L/R, nose_tip, nose_base, mouth_L/R,
chin, jaw_angle_L/R, cheekbone_L/R, ear_top/bot_L/R, mastoid_L/R, occiput, nape, hyoid, pit`.
```python
def project(L, yaw, pitch, roll, cam): return {k: cam(rot(v, yaw, pitch, roll, pivot)) for k,v in L.items()}
def head2d(L2, px_h): # pixel renderer: fill silhouette of projected SDF, then place features at L2
```
R36. Neck + hair as attached solids: neck = tilted capped cylinder from `pit`/`nape` up into the
skull behind the jaw, smin'd with SCM capsules and a trapezius wedge; hair = offset shell of the
cranium clipped by the hairline curve, plus lock capsules/ribbons along a flow field from the part.

## 8. Critic checklist (beginner mistakes)

1. Eyes above 0.5 H (Ostrofsky 2016; Loomis). Check |eye_y/H - 0.5| < 0.03 (adult), eyes below for child.
2. Flat or short cranium: crown->brow < 0.40 H; forehead missing above the brow (Loomis thirds).
3. No back of skull: profile depth < 0.9 H (Loomis 3.5x3.5 square).
4. Features pasted on a flat disc: features not following the projected centre/brow curves (Loomis cross).
5. Head built from the eye outward instead of ball first (Loomis).
6. Jaw as a U from ear to chin: no jaw-angle corner under the ear (Loomis "halfway round"; Bridgman wedge).
7. Cheekbones level with or above the eyes; cheekbones on the face front instead of 1/3 back (Bridgman).
8. Ears at eye level only or in front of the jaw hinge; ears not between brow and nose lines (Loomis).
9. Neck vertical and straight; no forward tilt; front of neck not lower than back (Bridgman, Proko).
10. Neck as a thin stick ("lollipop" head) or neck centred under the face instead of under the skull behind the jaw (Proko "completely behind the jaw").
11. No SCM V / pit of the neck; SCMs meeting at one point (Proko: small gap).
12. No under-jaw plane / chin cast shadow on the neck (Loomis, Proko hyoid).
13. Hair as a helmet painted on the skull: zero thickness, outline at the skin join (Proko, anime guides).
14. Symmetric hairline and centred part on every head (Tuts+ pixel: asymmetric hair).
15. Hair drawn as strands first; no connected shadow/highlight shapes (Proko).
16. More than one light / shading that ignores planes; eye sockets not darkened (Loomis TONE).
17. Over-blended "photographic" gradients or concentric ramp rings in pixel skin (Loomis; Tuts+).
18. Single flat skin colour across forehead, mid-face and jaw (Gurney zones).
19. Child heads with adult eye line; elderly heads changed in construction instead of surface (Loomis).
20. Pixel: eye pixels asymmetric by one pixel, unreadable black silhouette (Pixnote, silhouette rule).

## 9. Parameter table (H = 1.0)

| param | value | source |
|---|---|---|
| eye_y (from crown) | 0.500 | Loomis, Proko |
| hairline_y | 0.143 | Loomis 0.5/3.5 |
| brow_y | 0.429 | Loomis 1.5/3.5 |
| nose_base_y | 0.714 | Loomis 2.5/3.5 |
| mouth_y | 0.810 | Proko 1/3 nose->chin |
| chin_y | 1.000 | def |
| width incl. ears | 0.857 | Loomis 3/3.5 |
| skull/cheek width | 0.571 | Bridgman 1/1.75 |
| eye_w = gap | width/5 | Reilly fifths |
| depth nose->occiput | 1.000 | Loomis |
| ear span | brow_y..nose_base_y | Loomis |
| cheekbone setback | 1/3 face-front->ear | Bridgman |
| baby face (brow->chin) | 0.25 of head | Loomis Plate 51 |
| clavicle gap at pit | ~1 eye_w | Proko |
| throat width | 0.5 neck width | Proko |
| Adam's apple angle | 90 m / 120 f deg | Proko |
| neck tilt fwd | 15-20 deg | my estimate |
| neck width front | 0.45-0.55 H f, 0.55-0.65 H m | my estimate |
| hair shell offset | 0.03 temple, 0.06-0.10 crown | my estimate |
| smin k (cranium-face) | 0.04-0.06 | my estimate |
| light bands | 3 (light/half/shadow) | Loomis |
| skin ramp step | ~10% S/B, ~10 deg hue | Tuts+ pixel |
| zone tint | fore yellow / mid red / low cool | Gurney |

Sources: archive.org/details/andrew-loomis-drawing-the-head-hands; archive.org/details/constructiveanat00brid; proko.com/how-to-draw-neck-muscles-anatomy-and-motion; proko.com/course-lesson/how-to-draw-neck-muscles-form; proko.com/course-lesson/proportions-of-the-head; proko.com/how-to-draw-hair; proko.com/course-lesson/planes-and-forms-of-the-head; proko.com/course-lesson/4-steps-to-draw-the-head-from-any-angle; finearttutorials.com/?p=12268; gurneyjourney.blogspot.com/2008/05/color-zones-of-face.html; design.tutsplus.com/tutorials/how-to-draw-anime-heads-and-faces--cms-31884; design.tutsplus.com/tutorials/how-to-create-a-pixel-art-portrait-in-adobe-photoshop--cms-26436; slynyrd.com/blog/2024/3/25/pixelblog-49-realistic-human-anatomy; bps.org.uk/research-digest/when-we-draw-face-why-do-most-us-put-eyes-wrong-place; iquilezles.org/articles/smin; tips.clip-studio.com/en-us/articles/4863; pixnote.net/en/learn/character; emptyeasel.com/?p=26391; rapidfireart.com/2024/05/
