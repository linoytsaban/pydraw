<!-- wave 17 unit research (web, 2026-12-01) -->

# Units: torso, shoulder girdle, arm, leg (form, not pose)

This is a study of each body unit, the way an art student studies one part at a time. Proportions, gesture, folds and body-type presets are in docs/research16/figures.md and docs/research17/figures2.md. This file does not repeat them. It covers the FORM of each unit.

Notation:
- H = head height. F = figure height in px.
- "My estimate" marks any number I made up or derived. Every other number is quoted from the named source.
- The code names are the ones already in the repo: `capsule`, `ellipsoid`, `rbox` and `smin` in pydraw3d/sdf.py, and `round_cone` in pydraw/rig/sdfraster.py.

## What I read

**Read in full (archive.org OCR text, grep-read section by section):**
- Bridgman, *Constructive Anatomy* (constructiveanat00brid). Sections read: Forearm, Arm, Shoulder, Armpit, Neck, Trunk (front, profile, back), Pelvis, Thigh, Leg, Knee, Foot intro.
- Loomis, *Figure Drawing for All It's Worth*. Sections read: proportion pages (male, female), mannikin, female mannikin, skeleton text, ch. III Block Forms/Planes/Lighting, ch. XII Costume. The "Landmarks you should know" page is captions only and its OCR is garbled, so I make no claims from it.
- Hampton, *Figure Drawing: Design and Invention*. Sections read: Symmetry and Asymmetry, Trapezius, Deltoid, Rectus Abdominis, Erector Spinae, Forearm, Arm process, Leg chapter.

**Read as single web pages:**
- Proko notes pages: "How to Draw the Rib Cage", "Robo Bean", "A Simple Method for Drawing Arms", "How to Draw Forearms", "How to Draw the Lower Leg".
- Tuts+ (Joumana Medlej): "Basic Body Proportions", "Advanced Body Proportions", "Additional Tips".
- Tuts+ "How to Make Pixel Characters".
- CLIP STUDIO TIPS 6735 "Mastering Leg and Foot".
- doncorgi "How to draw legs".

**Search-result summaries only (page not opened):**
- Proko breast and pec notes.
- WSU gross anatomy "Posterior leg", Brookbush and StatPearls on the gastrocnemius heads.
- A J. Physiol. Anthropol. 2009 ultrasound fat-site study.
- Anime body blogs (painterartist, skyryedesign).
- Creative Bloq on arms.

**Could not access:**
- Hogarth, *Dynamic Anatomy*: no legal text found. No claims are made from it.
- Proko premium lessons (knee, deltoid, breasts full text).
- amara Proko transcript: 403.
- construct.net: 403.

## A. Torso

**1. The torso has three masses, and the middle one moves.** Bridgman, Trunk: "The masses of the torse are the chest, the abdomen or pelvis, and between them the epigastrium; the first two comparatively stable, the middle one" mobile. The chest mass runs from the collar-bone line down to "a line through the base of the breast muscles and pit of the epigastrium". The abdomen runs from the rib arch down to a line through the front points of the iliac crests.

Code sketch:
```python
chest = ellipsoid(p, C, R)
pelvis = rbox(p, P, half, r)
waist = round_cone(p, rib_bottom, asis_mid, r_waist_top, r_waist_bot)
d = smin(smin(chest, waist, k), pelvis, k)
```
Bend, twist and tilt are applied only at the waist joint (see figures2 rule 3).

**2. The rib cage is an egg made into a box.** Proko, Rib Cage: the egg is "thinner at the top where the neck attaches, and thickest about 1/3 from the bottom". The bottom of the sternum is "about half way between the pit of the neck and the bottom of the rib cage". The front is a flat plane, the top plane tilts forward, and the thoracic arch opens down from the sternum tip. Loomis, Mannikin: "The thorax, or chest, is egg-shaped." Bridgman: without the shoulders the cage is "a cone with the apex upward"; with them it is "a wedge with the apex downward".

Code sketch:
```python
rib = ellipsoid(p, C, (rx, ry, rz))
rib = rib.taper(top_scale=0.75, widest_at=0.33)   # 0.75 is my estimate
```
Carve the thoracic arch as an inverted-V notch on the front plane, with its apex at `sternum_tip = lerp(neck_pit, rib_bottom, 0.5)`. Landmarks: `neck_pit, sternum_tip, rib_bottom_L/R, rib_widest`.

**3. The front of the torso is one long wedge.** Bridgman: the front (pectorals and rectus) is "a much more slender wedge". Its upper third "bevels more sharply in" down to the breast line. Its lower two-thirds bevel down "its lines almost meet at the symphysis pubis". A central groove runs from the pit of the neck past the epigastric pit and the navel to the pubic mound. These are "three lesser curves, almost equal in length". Hampton: the rectus is a "bullet" whose round end sits in the pelvis, "a flattened box" with a "very thin side plane".

Code sketch: add a shallow `rbox` slab for the rectus on the front of the waist (`smin` with k ~ 0.05H, my estimate). Place the landmarks `epigastric_pit`, `navel` and `pubis` at equal thirds of the neck-pit to pubis line.

**4. The torso in profile.** Bridgman: the front is a long curve broken into three. The back shows "the sharp anterior curve of the waist, opposite the umbilicus" between "the long posterior curve of the chest, and the shorter curve of the buttocks". The flank has a "buttress of lateral muscles, slightly overhanging the pelvic brim".

Code sketch: in 2D, the side silhouette back contour is a sequence `convex(chest) -> concave(waist at navel height) -> convex(buttock, shorter)`. Add a flank ellipsoid (the oblique buttress) whose lower edge overhangs the iliac crest by about 0.05H (my estimate).

**5. The back is a wedge pointing down.** Bridgman: "From the rear the mass of the torse presents a great wedge, with apex downward". The base is at the corners of the shoulders and the apex is "driven between the buttocks". The spine is a furrow that deepens at the lumbar section. The trapezius is a diamond "with upper apex at the base of the skull, lower apex well below the shoulder blades". Hampton: the erector spinae are "two corn dogs side-by-side".

Code sketch: two capsules, one each side of the spine, from T12 to the sacrum. This makes a groove for free (smin with a small k keeps the furrow). Shade the trapezius diamond as a separate low ellipsoid layer on the back.

**6. The pelvis is a forward-tilted square block, and it is large.** Bridgman: the pelvis "inclines a little forward, and is somewhat square as compared with the trunk above". The iliac crest "flares out widely". It is "the one stable landmark", with "two dimples where it joins the sacrum". Proko Robo Bean: the bottom box "is the pelvis combined with the butt", and the ASIS are "the most useful points for finding the pelvis angle". Medlej: pelvis width is "roughly 1.5 to 2 head-widths".

Code sketch: `pelvis = rbox(p, P, half=(0.8H, 0.5H, 0.45H), r=0.2H)` (half-depth and rounding are my estimates), pitched forward by `pelvis_pitch`. Landmarks: `ASIS_L/R, iliac_crest_peak, PSIS_dimples, sacrum, pubis, trochanter_L/R`.

**7. The pelvis and rib cage differ by sex.** Loomis, skeletons: the male has the "larger thorax", and the female the "proportionately larger pelvis". He adds "longer waistline, lower buttocks, and wider hips". The female "great trochanter of the femur extends out farther". Loomis, female mannikin: the hip bones "come up to the line of the navel" in the female, and in the male "they are two or three inches below". Robo Bean: male rib cage and pelvis are "about the same width"; in the female "the ribcage is thinner and the pelvis is wider". Medlej (Advanced): female hips are the widest part of the body, male shoulders are; female hip joints sit outside the pelvic bone.

Code sketch: `sex` scales `rib_w` and `pelvis_w`, `trochanter_out`, `waist_y`. The female hip width at the trochanters is greater than the rib width.

**8. Chest and breast masses.** Hampton: draw the female by "overlapping a sphere (for the breast) under then over the initial pectoralis". Loomis: the cape of muscle "drops in front to include breasts". Proko notes (search summary): the rounded rib cage makes breasts aim "outwards at roughly a 45 degree angle". They "hang off the ribcage... all breasts care about is gravity". Proko pecs: the pectoralis stays visible under breast tissue. Loomis: female nipples are "slightly lower than in the male". Male pectoral: Bridgman's pectoralis runs from the inner half of the clavicle and the sternum to the arm. It forms the front wall of the armpit (rule 12).

Code sketch: `pec = ellipsoid` as a flat plate on the chest front, connected to the humerus head by a thin capsule (the armpit wall). The breast is an ellipsoid on the pec, with its axis yawed 45 deg outward (Proko) and its centre dropped by `sag * gravity_dir` (sag 0-0.3 of radius, my estimate). Blend it with `smin` (k small) on the top edge only, so the underside keeps a crease (in the SDF, use max of a lower half-space to keep the bottom fold sharp).

## B. Shoulder girdle, neck and armpit

**9. The girdle is a yoke sitting on the rib cage.** Bridgman, Shoulder: the girdle is the collar bone plus the ridge of the shoulder blade. Both "point outward, the ridge a bit the lower, but both turn straight forward before meeting". The collar bone is S-shaped. The scapula slides over the cage and "produces easily fifty per cent of the whole movement" of the shoulder. Hampton: the girdle "sits on top of the rib cage".

Code sketch: the clavicle is a thin capsule (S as 2 segments) from `neck_pit` to `acromion`. The scapula is a flat triangular slab on the back with its spine ridge as a capsule to `acromion`. `acromion` is the parent of the arm, NOT a point on the rib side.

**10. The neck rises from a sloping platform.** Bridgman, Neck: "From the sloping platform of the shoulders the neck rises, a cylindrical column, curving slightly forward". It is "buttressed on the sides by the trapezius". The sterno-mastoids form a V to the pit of the neck. Medlej: the shoulder line "curves slightly down at rest", and "The trapezius line goes behind both the neck and the deltoid line."

Code sketch: the trapezius is a `round_cone` from the mid-neck back (r large) to the acromion (r small). This makes the slope automatically. Slope angle from the neck base to the acromion is 15-25 deg (my estimate). Never a horizontal shoulder line.

**11. The deltoid is an inverted triangle that caps the arm.** Bridgman: an "almost perfect triangle", apex down, "wedging into the outer groove of the arm" halfway down. Its base "bent around to attach to the shoulder girdle". Its mass slopes "down and out", broad side "facing up and out". Hampton: it inserts "about half-way down the arm"; from the side it is "an upside-down triangle", and from the front a thinner one. Proko: "Divide the tube in half from the shoulder to the elbow. The top half is where the deltoid goes."

Code sketch:
```python
delt = round_cone(p, acromion + up*0.1H, deltoid_insertion, r1=0.38H, r2=0.12H)  # radii my estimate
deltoid_insertion = lerp(shoulder_joint, elbow, 0.5)
```
The deltoid's outer silhouette must stick out past the rib width. This is the shoulder mass that beginners leave out.

**12. The armpit has two walls.** Bridgman, Armpit: it is a pit between the pectoralis major in front and the latissimus dorsi behind. "Its rear wall is deeper... thicker... rounder". "The front wall is longer because the pectoral muscle attaches farther down the arm." Its floor slopes "forward, downward and outward". Medlej: "The underarm line always tucks in under the pectoral line", and the back line "can never cross in front of the arm".

Code sketch: the front wall is a capsule from `pec_lower_edge` to `humerus + 0.3H down` (my estimate). The rear wall is a thicker capsule from the `lat_edge` on the rib side to the humerus, starting lower on the torso. Smin both into the arm and rib cage. In 2D front view, the arm contour enters the torso under the pec line, never at the rib side.

## C. Arm

**13. The arm is overlapping blocks at angles, not a tube.** Bridgman, Shoulder masses: "do not join directly end to end... but overlap and lie at various angles". The upper arm's "long diameter is vertical, its broad side outward". The forearm "begins behind the end of the arm and passes across it at an angle forward and out". Proko (forearm) gives this chain: the deltoid "wide side-to-side, the upper arm is deep front-to-back, and the top of the forearm is wide side-to-side".

Code sketch: each segment is an ellipsoid with a cross-section aspect, not a round capsule.
- `upper_arm_aspect = (w=0.8, d=1.0)`
- `forearm_top = (w=1.0, d=0.75)`
- `forearm_bot = (w=1.0, d=0.5)`, with its broad side turned 90 deg from the top

All the numbers are my estimates. The forearm start is offset backward by about 0.1H from the humerus end (my estimate).

**14. The forearm is two blocks with a twist.** Bridgman: the upper half is "a block whose broad side is forward". The lower half is "smaller than the upper, has its narrow edge forward, its broad side facing out (with the hand held thumb up)". Proko: a "chicken drumstick", "thick and meaty at the top half and mostly bone and tendon at the bottom half". The ridge muscles are "straight in supination and form an oblique S-curve in pronation". Hampton: the ulna stays fixed and "the radius rotates around the ulna". The radius is on the thumb side.

Code sketch:
```python
fore_top = ellipsoid(p, lerp(elbow, wrist, 0.3), (w_top, 0.75*w_top, 0.3*fore_len))  # ratios my estimate
fore_bot = round_cone(p, mid, wrist, r1, r2)
```
`fore_bot`'s cross-section is rotated by the `pronation` angle (0-150 deg, my estimate) about the ulna axis. The wrist is an `rbox`, wider than deep.

**15. Arm contours alternate. They are never mirrored.** Hampton, Asymmetry: keep "one of the curve's apexes higher than the one" that follows; "Avoid... mirroring or parallels". Proko forearm: "Flexors reach lower on the wrist than the extensors and ridge muscles. Draw a wave rhythm." Bridgman: the supinator longus "rises a third of the way up the arm, widens as far as the elbow... loses itself half way down the forearm" (outer side). The flexor mass is "fat softly bulging" and "tapers to the wrist" (inner side).

Resulting front-view (palm forward) rule:
- Outer contour: deltoid bulge high, a dip at the deltoid insertion, the ridge-muscle bulge just above and below the elbow, then straight to the wrist.
- Inner contour: biceps and coraco-brachialis bulge from the armpit, a dip at the inner condyle, the flexor bulge lower than the outer peak, then taper.

Code sketch (2D):
```python
contour_out = [(0.00, w_delt), (0.50, dip), (0.85, ridge_peak), (1.0, elbow), (1.3, ridge2), (2.0, wrist)]
contour_in  = [(0.15, armpit), (0.6, biceps_peak), (1.0, condyle_dip), (1.35, flexor_peak), (2.0, wrist)]
```
Units are along the arm in humerus lengths. Assert that `abs(peak_out_y - peak_in_y) > 0.1 * seg_len` for each segment (my threshold).

**16. Elbow and carrying angle.** Bridgman: with the elbow straight and the hand turned in, "the inner line of the forearm is straight with that of the arm"; turned out, "this line is set out at an angle that corresponds with the width of the wrist". From the back, three knobs: two condyles and the olecranon, "higher when the arm is straight and lower when it is flexed". Medlej: the elbow "is pointy when bent, and hollow when extended". Proko: an X at the elbow separates the biceps end from the triceps.

Code sketch: `carry_offset = wrist_width * supination` (Bridgman) shifts the wrist outward. Add three small sphere knobs at the elbow back, visible only when `elbow_flex > 30 deg` (my estimate). Add an inner-elbow crease (cubital fossa) as a shadow wedge.

**17. Wrist and the hand step-down.** Bridgman: the wrist is "solid with the hand", with no twist of its own. Twisting "is produced not in the wrist but in the" forearm. "The breadth of the hand corresponds with that of the lower mass" of the forearm, "with a step-down toward the front". Code sketch: the hand box is aligned with `fore_bot`'s broad side and offset palmward by about 0.05H (my estimate). Pronation is never applied at the wrist joint.

## D. Leg

**18. The thigh slants in, with the femur neck carrying it outward.** Bridgman: the femur neck "carries the shaft itself out beyond the widest part of the crest", and the femurs "converge as they approach the knees". "The mass of the thigh is inclined inward from hip to knee", and "slightly beveled toward the knee from front, back and outside". "The hip socket, the knee and the ankle are all in line." Loomis: the female femur is "a little more oblique". Medlej: female thighs "taper more from hip to knee".

Code sketch: `trochanter = hip_joint + out * troch_offset`. The thigh is a `round_cone(hip_joint, knee, r_top, r_knee)` plus an outer ellipsoid at the trochanter, so the hip silhouette is widest at the trochanters, not at the waist. `r_knee` is about 0.55 * `r_top` (my estimate).

**19. Thigh contours are staggered.** Bridgman: the vastus externus "makes one mass with" the rectus "and slightly overhangs the ilio-tibial band outside" (high outer bulge). The vastus internus "bulges only in the lower third of the thigh, and overhangs the knee on the inside" (low inner bulge). The adductors reach "two-thirds of the way down" (upper inner fullness). Hampton: the sartorius is "a long 'S' curve" crossing to the inside of the knee.

Code sketch:
- Front-view outer contour: peak at 0.25-0.35 of the thigh length, then a long gentle taper (my estimate).
- Inner contour: the adductor fullness near the groin, a shallow waist, then the vastus-medialis teardrop peak at 0.8 of the thigh length, just above the knee.
- SDF: `vm = ellipsoid(lerp(hip,knee,0.8) + inward*r, (0.18H,0.25H,0.16H))` (radii my estimate).

**20. The knee is a box with a stopper in front.** Bridgman: "The knee must be thought of as a square with sides beveled forward, slightly hollowed at the back, and carrying in front the knee cap; like the stopper" in a bottle. "The cap is always at the apex of the angle made by thigh and leg." The knee cap is "always above the" joint line when straight, with fat pads bulging either side of its tendon. "The inside of the knee is larger." CLIP STUDIO 6735: "knee is an oval" (not a disc), "little to no gap" between bone and skin, and the back is diamond-shaped. Proko leg bones (search summary): when bent, the patella shifts back and the front edge of the tibia sticks out the most.

Code sketch: `knee = rbox(knee_c, half=(0.32H,0.3H,0.3H), r=0.08H)` (my estimate). The patella is an `ellipsoid` on the front, centred `0.08H` above the joint (my estimate). The inner condyle is a sphere larger than the outer one. Use smin with a SMALL k (bony, crisp). Side view: the knee makes a visible front bump, and the leg is NOT a straight line.

**21. The lower leg has a straight shin and an uneven calf.**
- Bridgman: "The ridge of the shin bone descends straight down the front of the leg". The calf (gastrocnemius) covers the soleus's "upper half". Both unite in the Achilles tendon.
- Proko lower leg: the tibia's "sharp front corner and medial plane are exposed all the way from the knee to the ankle", and the calf mass is "rotated toward the medial side". The front is a C-curve from the knee to the inner ankle.
- WSU anatomy (search summary): the medial gastrocnemius head "is slightly larger and extends more distally than" the lateral.
- doncorgi: the calf makes "a curve on the outer edge" and the inner edge is "close to a straight vertical line" (this is a beginner simplification and partly contradicts the WSU fullness; I read it as the front view of the outer high bulge).
- Hampton: the calf is "a large ellipse that trails into a more square/block-like bottom".

Combined rule: the outer calf bulge is higher and the inner bulge is fuller and lower.

Code sketch:
```python
calf_lat = ellipsoid(lerp(knee, ankle, 0.28) + back*rb + out*ro, ...)
calf_med = ellipsoid(lerp(knee, ankle, 0.36) + back*rb + in*ri, larger)  # positions my estimate
shin = round_cone(knee, ankle, r1, r2)   # front edge kept straight: no smin bulge on the front
```

**22. The ankle is high inside and low outside.** Bridgman, foot: the outside of the foot "is lower than the inside - even the outer ankle bone is lower". The tibia "descends to form the inner ankle"; the fibula "emerges again to become the outer ankle bone". CLIP STUDIO: "The inner one is higher than the outside." Proko: the cross-section at the malleoli is "rectangular with a triangle at the back for the Achilles tendon".

Code sketch: `malleolus_in = ankle + in*r + up*0.06H` and `malleolus_out = ankle + out*r`. The pair tilts down and outward (offset is my estimate). In 2D front view, the inner ankle bump is 1 row above the outer one when F is 120 or more.

**23. Leg side-view rhythm.** CLIP STUDIO: from the side, "The lower leg is a bit angled and the knee's rounded shape a bit prominent." Proko: in the side view, the leg reads as "five alternating thick and thin columns". Loomis, Mannikin: "In back the calf wedges into the thigh, and in front there is the bulge of the knee."

Code sketch: side-view contour lint.
- Front edge: thigh convex, then knee bump, then shin straight.
- Back edge: buttock fold, then hamstring convex, then knee hollow, then calf convex placed below the knee bump, then Achilles straight.
- Assert that the calf peak y is below the knee-bump y (the staggering).

## E. Connections

**24. Groin and hip crease.** Bridgman: the inguinal line runs from the front of the crest "to the symphysis, marking the boundary between" trunk and thigh. The rectus femoris starts "just below the iliac crest". Code sketch: the thigh top is NOT a disc under the pelvis. Smin the thigh `round_cone` into the pelvis `rbox` with k ~ 0.1H (my estimate). Then subtract a thin shallow V-groove along ASIS to pubis on each side for the crease shadow.

**25. Buttock and gluteal wedges.** Bridgman: the gluteus maximus passes "down and forward, to just below the head of the thigh bone". The gluteus medius is "a wedge whose apex is at the head of the thigh bone". Loomis: the buttocks "start halfway around in back, from the hips, and slant downward, ending in rather square creases". CLIP STUDIO: female hips and rear read as an upside-down heart, male as a square.

Code sketch: the glute is an ellipsoid with its lower half flattened by `max(d, plane)` at the gluteal fold, for a square crease. Female: glute centre lower and wider (Loomis "lower buttocks").

## F. Clothing at rest, per unit

**26. Cloth touches the high points and bridges the hollows.** Loomis ch. XII: "the fabric falls away from the most prominent forms underneath: shoulders, breasts, hips, buttocks, and knees". Loose cloth folds "radiate to the next high point". Fitted cloth makes folds that "run around the prominent forms, pulling at the seams". In "a man's suit... the material over the shoulders, over the chest, and over the top of the back is cut to fit"; "The bottom of the coat and the trousers are draped loosely". Medlej: "the tighter the clothing, the fewer folds", and "the garment should never look painted on". Fold types are in figures2 rule 33.

Per-unit code sketch (cloth = offset of the body SDF, then a convex hull between the high points):
- Shirt or torso: `d_cloth = min(body - t, hull(acromion_L, acromion_R, chest_peaks, scapulae))`. Below the chest, the shirt hangs straight from the chest peak to the hem. It must not follow the waist pinch unless `fit > 0.7` (my estimate). The armpit is bridged.
- Sleeve: a hull of the deltoid and the elbow; at the wrist, a cuff ring with a radius above the wrist radius.
- Trousers: touch at the buttock, front thigh and knee. They hang from the knee front to the shoe, so the calf bulge vanishes in the front view and the back contour is straight from the calf to the heel. Add a half-lock break at the shoe.
- Dress or skirt: hangs from the hips (or the bust for an empire waist) as a cone or bell. Legs inside are hidden, and only the knees mark the cloth when seated.

## G. Fat and muscle

**27. Fat fills the dips. Muscle exaggerates the peaks.** Loomis: bony prominences "become dimples or recessions" when fat, and "In thin or aged figures, these bones protrude". The female body has muscles "less prominent, more straplike - all but those of the thighs and buttocks". The calf is "much less developed" and the "ankles and wrists" are "smaller". Medlej: the female body "stocks more fat under the skin", while men have "harsher lines". CLIP STUDIO: "The greatest changes can be seen on the thigh and calf" and "The knee and ankle change little with muscle and fat". J. Physiol. Anthropol. 2009 (search summary): fat is thicker on the trunk than the extremities. Males are thickest at the abdomen, buttocks and front and inner thighs; females at the breast, buttocks, abdomen, back and inner thighs and upper arm.

Code sketch: a `fat` scalar (0-1) adds a smooth offset field weighted by site.
```python
w_site = {"abdomen": 1.0, "buttock": 1.0, "inner_thigh": 0.8, "upper_arm_back": 0.6,
          "breast": 0.8, "knee": 0.1, "ankle": 0.05, "wrist": 0.05}
```
The weights are my estimates, ordered by the study. Also raise the smin k with fat, since soft blends erase the dips. A `muscle` scalar scales the named muscle ellipsoids (deltoid, vastus medialis, calf heads) and LOWERS k for crisper grooves.

## H. Light and value per unit

**28. Model each unit as planes first, then soften.** Loomis ch. III:
- Plane order: "(1) light, (2) halftone, (3) shadow... and (4) reflected light".
- "Continuing a plane as a single tone on a surface as long as we can before turning it in another direction is simplification".
- "in a top lighting slightly to the front, the plane across the breast would be the light plane".

Proko: the side planes carry the twist; "keep the muscles softer than the bones".

Code sketch: for each unit, quantise the normals to the unit's box planes before lighting. Default top-front light:
- Rib cage: top plane (clavicle to pec) lit; front plane halftone-light; underside of the pec and the thoracic arch in shadow.
- Abdomen: front halftone; flank buttress shadow.
- Deltoid: top lit.
- Upper arm: outer plane halftone, inner plane shadow.
- Thigh: front lit; inner plane shadow (Proko: the medial tibia plane is a separate flat plane).
- Knee: top of the patella lit, the bevelled sides halftone.
- Calf: back plane shadow.

Bone landmarks (patella, malleoli, olecranon, clavicle) get hard terminators (normals not smoothed). Muscles get soft ones.

## I. Stylisation ladder (what each level keeps)

**29. Ladder.** Sources: Proko and Bridgman for realistic; anime blogs (search summaries only) say anime keeps muscle "lightly suggested"; Tuts+ pixel; styles.md rules 1-12 for head counts. Kept/dropped choices are mine where unsourced.

| Level | Torso | Arm | Leg | Keep last |
|---|---|---|---|---|
| Realistic 7.5-8H | rib egg, pec, waist pinch, pelvis box, scapula, trapezius slope | deltoid, biceps/triceps, 2-block forearm, carrying angle | trochanter, VM teardrop, knee box+patella, staggered calf, ankle tilt | all |
| Semi | drop serratus, abs reduced to 1 groove | drop the forearm block twist | drop the ankle tilt | contour stagger |
| Cartoon | rib+pelvis merged bean, still pinched | tapered noodle with deltoid bump | thigh taper + knee notch | shoulder mass, hip width |
| Anime | slim; male inverted triangle, female hourglass (blog summary) | thin, nearly straight; elbow notch | long shin; knee bump only in the side view | trapezius slope, waist pinch |
| Chibi 2-3H | one rounded box | stub capsule, no elbow | stub, no knee | shoulder > neck width |
| Pixel 16-32 px | Tuts+ 28 px: torso 9 px tall, head as wide as the torso; arms 1 px extra each side; legs 2 px wide with a 1 px gap; shoulder row with the corners left out "more rounded" | 1 px | 2 px | the corner-cut shoulder, the leg gap |
| Pixel 48-96 px | waist 1 px narrower than the chest on each side; pelvis flares 1 px (my estimate) | 2-3 px, deltoid +1 px at the top | thigh 1 px wider than the calf; calf bump on the outer side | per A1 in figures2: only cues that move 2 px or more |

## J. Code assembly

**30. One SDF per unit, a named landmark dict, and per-unit tests.** Sources: the iq distfunctions article (search summary) for exact capsule and round-cone SDFs; the repo `smin` is a polynomial blend. Bridgman's "wedging" (masses overlap at angles) maps to smin with a SMALL k at joints and a LARGE k only inside a unit (my design).

```python
UNITS = {
  "rib":    lambda p,L: ellipsoid(p, L["rib_c"], L["rib_r"]),
  "pelvis": lambda p,L: rbox(p, L["pel_c"], L["pel_half"], 0.2*H),
  "delt":   lambda p,L: round_cone(p, L["acromion"], L["delt_ins"], .38*H, .12*H),
  "thigh":  lambda p,L: smin(round_cone(p, L["hip"], L["knee"], L["r_th"], L["r_kn"]),
                             ellipsoid(p, L["vm_c"], L["vm_r"]), .04*H),
}
```
Each unit can be rendered alone with a turntable at 0/45/90/180 deg (the art-student "one part at a time" sheet). It also has a 2D profile test that checks the stagger rules (15, 19, 21, 22, 23).

## Mistakes checklist (critic)

Each item gives the check, then the rule it comes from.

1. Limbs drawn as constant-width tubes (Proko: "parallel tubes with the same width"). Check: girth varies by 25% or more along each segment (my estimate).
2. Mirrored or parallel contours on the two sides of a limb (Hampton). Check: the peak y on the opposite contours differs by 10% or more of the segment length.
3. No shoulder mass: the deltoid is not wider than the rib-cage side (Bridgman 11).
4. Arm attached at the side of the chest: the arm root must be the acromion, with the armpit tucking under the pec line (rules 9 and 12, Medlej).
5. A horizontal shoulder line, with no trapezius slope from the neck (Bridgman, Medlej).
6. The neck is a vertical stick with no forward curve (Bridgman).
7. The rib cage is a sphere or cylinder, not an egg widest a third from the bottom (Proko).
8. No waist pinch, or the pinch is at the wrong height (Loomis: the female waist is above the navel, the male at or just below it).
9. The hips are too narrow: the trochanters are inside the iliac crest width (Bridgman 18), or the female pelvis is not wider than the rib cage (Loomis, Robo Bean).
10. A pelvis with no forward tilt (Bridgman, Proko).
11. Straight legs with no knee: no patella bump in the side view, or no oval knee (Bridgman 20, CLIP STUDIO).
12. Thighs vertical instead of converging to the knee (Bridgman).
13. The calf bulges at the same height on both sides, or the calf is centred under the knee instead of behind it (rules 21 and 23).
14. The ankles are level (Bridgman: the outer ankle is lower).
15. The forearm is round and the same width to the wrist, with no top-heavy drumstick (Proko).
16. Twist at the wrist instead of along the forearm (Bridgman 17).
17. The front torso has no central line or landmarks at equal thirds (Bridgman 3).
18. Breasts are flat-on spheres pointing forward, or stuck on with no gravity (Proko 45 deg, "hang").
19. The joint seam is visible as a hard disc where cylinders meet (Proko: "cutting legs off at the joints is awkward").
20. Bony landmarks shaded as softly as muscles, or muscles as hard as bone (Proko).
21. Fat added as a uniform scale instead of by site (rule 27). Knees and ankles must stay slim.
22. Cloth painted on: it follows the waist pinch and the calf under trousers (Loomis, Medlej).

## Parameter table

| Param | Default (H units unless noted) | Source |
|---|---|---|
| shoulder_w (outer deltoids) | 2-3 head-widths | Medlej |
| nipple_gap | 1.0 H (male) | Loomis |
| waist_w | a little over 1 H male; 1 H female | Loomis |
| female_max_w | 2 H at the widest | Loomis |
| pelvis_w | 1.5-2 head-widths | Medlej |
| rib_widest_at | 1/3 up from the rib bottom | Proko |
| sternum_tip | 0.5 of neck_pit to rib_bottom | Proko |
| front thirds | neck_pit-epigastric-navel-pubis equal | Bridgman |
| humerus / radius / femur / tibia | 1.5 / 1 / 2 / ~1.5 H | Bridgman (figures2 rule 1) |
| deltoid_insertion | 0.5 of shoulder-elbow | Bridgman, Hampton, Proko |
| elbow_y | at navel (male); above the navel (female) | Loomis |
| wrist_y | just below the crotch (m); at the crotch (f) | Loomis |
| carry_offset | wrist width x supination | Bridgman |
| breast_yaw | 45 deg outward | Proko (summary) |
| vm_peak_at | lower 1/3 of the thigh, inner | Bridgman |
| vl_peak_at | 0.25-0.35 of the thigh, outer | my estimate from Bridgman |
| calf_med_lower_than_lat | true | WSU (summary) |
| ankle_out_lower | true, ~0.06 H | Bridgman (dir), my estimate (size) |
| calf_len | about 2/3 of the lower leg | CLIP STUDIO |
| thigh_len = shin_len | equal | CLIP STUDIO |
| trap_slope | 15-25 deg | my estimate |
| k_joint / k_unit | 0.03-0.05 H / 0.1-0.15 H | my estimate |
| fat, muscle | 0-1 scalars, site weights rule 27 | study ordering, weights my estimate |
| pronation | 0-150 deg on fore_bot | my estimate |
| pixel 28 px body | torso 9, legs 9x2 px, 1 px gap, arms 1 px | Tuts+ pixel |
