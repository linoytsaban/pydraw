<!-- wave 17 research (web, 2026-12-01) -->

# Figures 2: posture recipes, body types, folds, small-size readability

This adds to docs/research16/figures.md and does not repeat it. Units: H = head height, F = figure height in px. "My estimate" marks numbers I made up or derived myself; every other number is quoted from the source named.

## What I read

- **Read in full (OCR text):**
  - Bridgman, *Complete Guide to Drawing from Life*: archive.org item pdfy-72f-FzW7wYN_r0ny, djvu text. I grep-read every relevant section: How to Draw the Figure, Proportions, Wedging/Passing/Locking, Balance, Rhythm, Distribution of the Masses, Building the Figure, and the whole Folds chapter.
  - Bridgman, *Constructive Anatomy*: archive.org constructiveanat00brid, the "Masses and Movements" section.
  - Hampton, *Figure Drawing: Design and Invention* (2009): archive.org text. I read the Gesture, Landmarks, Weight Distribution and Connections sections. The OCR is noisy in places.
  - Loomis, *Figure Drawing for All It's Worth*, later chapters: VII Mechanics of Movement, IX Kneeling/Crouching/Sitting, X Reclining, XII Costume, plus the horizon pages (wave-16 extract).
  - Stanchfield, *Gesture Drawing for Animation*: ch. 3 Overlap/Perspective and ch. 5 "units of action" (wave-16 extract).
- **Read as single web pages:**
  - Furniss, *Drawing for Beginners* ch. 7 (Wikisource).
  - US Navy drafting manual 14263, p. 145.
  - AAPMR "Biomechanics of Normal Gait".
  - OUHSC gait kinematics pages.
  - cursa.app walk-cycle key poses.
  - freegamesprites silhouette test.
  - Proko notes pages: "Dynamic Poses" (Hampton), "How to Draw Foreshortened Poses", "A Review of the 7 Folds". These are names and bullet points only; the lessons themselves are paywalled.
- **Search-result summaries only (page not opened):**
  - Missouri PM&R gait slides (404 when fetched).
  - Physio-pedia gait, running and toddler pages (403).
  - BMC Geriatrics 2019 posture-with-age photogrammetry study (blocked by an auth wall).
  - Ledebt 2000 "high guard".
- **Could not access (no claims made from them):**
  - Hogarth, *Dynamic Figure Drawing*: no legal full text found.
  - Vilppu Drawing Manual: only NMA lesson blurbs, which mention sphere and cylinder lessons.
  - Marc Folly/NMA lessons: paywalled.
  - Williams, *Animator's Survival Kit*: the angle charts are not online.
  - PMC gait tables: bot check.

## A. Pixel arithmetic: which rules can show at small sizes (my estimate, derived)

A1. **Scale.** At F = 60 px and 7.5H, H = 8 px. A rule matters only if it moves some silhouette pixel by 2 px or more.
- Rotating a part of width w by θ moves its end by w * tan θ.
- Contrapposto shoulder tilt of 7 deg over 2H = 16 px gives 2 px. Over a 1.5H pelvis it gives 1.5 px.
- A 10 deg head tilt moves the 8 px head by about 1 px.
- A 10 deg whole-body lean moves the head about 10 px.
- Abducting the arm 15 deg opens an armpit gap of about 3 px at the elbow (upper arm 1.5H = 12 px).

Code: add `visible_px(rule, F)` to the test suite and drop or merge rules that score under 2 px at the target F.

A2. **Consequence.** At F of about 40-100, pose angles at the root of the chain win: whole-body lean, stride, trunk pitch, which supports touch the ground, and limb-to-body gaps. Rib/pelvis tilts start to show at about F 120 or more. Wedge and contour details (Bridgman) need F of about 200 or more.

## B. Structure (new beyond wave 16)

1. **Bone lengths in heads.** Bridgman, *Complete Guide*, "Proportions":
   - Humerus about 1.5H.
   - Radius about 1H.
   - Femur about 2H.
   - Tibia "nearly one and one-half heads".

   The Navy manual 14263 p. 145 (8H canon) gives neck 1/3H, torso 2 2/3H, crotch to below the knee 2H, below the knee to sole 2H. Code: table-driven bone lengths. Keep the thigh at least as long as the shin, never shorter.

2. **Three blocks on one wire.** Bridgman, *Constructive Anatomy*, "Masses and Movements"; *Complete Guide*, "Building the Figure":
   - The head, chest and pelvis are "unchanging" blocks joined only by the spine.
   - They move in three planes: bend in the sagittal plane, twist in the horizontal plane, tilt in the transverse plane.
   - "Almost invariably... all three movements are present."
   - The tin soldier at attention, with blocks stacked straight, "never exists when the body is in action, seldom... in repose."

   Code: every pose sets a nonzero (bend, twist, tilt) triple between rib and pelvis, and between head and rib. Assert that no triple is all zero.

3. **Where the spine bends.** Bridgman, "Building the Figure": the spine turns "mostly in the free spaces between the head and chest, and between the chest and hips". The lumbar section is "concave from the front" and carries the hip/torso rotation. Code: put about 80% of the twist between rib and pelvis, the rest at the neck, and only a little inside the rib block (the split is my estimate).

4. **Side-view balance S.** Hampton, Gesture ch.: in side view "the head is suspended out over the rib cage by the forward angle of the neck"; the rib cage "pushes at the opposite angle"; "the pelvis moves opposite to the tilt of the rib cage, and the legs stabilize the body in the shape of a large S". Code: profile defaults are neck pitched forward, rib pitched back, pelvis pitched forward, and the knee slightly behind the ankle-hip line. Each is 5-12 deg (my estimate).

5. **Torso box viewing rule.** Hampton, Landmarks/Volume:
   - In front view, show the rib cage pushed back so its underside is visible, and the pelvis seen from above.
   - In back view, show the reverse: rib from above, pelvis from beneath.

   Code: with an orthographic camera, add a default rib pitch-back and pelvis pitch-forward so the planes read. In the SDF renderer this gives an underside shadow plane on the chest.

6. **The line of symmetry tracks the turn.** Hampton, Landmarks: as the figure turns right, the centre line "moves closer to the right side of the form". It is a single curve when rib and pelvis face the same way (OCR garbled; my reading). "When the rib cage and pelvis are twisting, the line of symmetry will always be an S curve." Code: draw the centre line (sternum, navel, pubis) by projecting 3D landmarks. A twist delta of 10 deg or more forces the S.

7. **Block shape vocabulary.** Bridgman, "Distribution of the Masses":
   - From the front: "square ankle... triangular calf... square knee... round thigh... mass of the hips, from the sides of which a triangular wedge enters the rib cage."
   - "The rib cage is oval below, but approaches a square across the shoulders."
   - From the back: "rib cage is square at the shoulders... triangular below, wedging into square hips."

   Code: per-segment cross-section enum {round, square, triangle} that sets the corner rounding of each pixel or SDF primitive. Visible only at F of about 150 or more.

8. **Active side versus inert side.** Bridgman, "Rhythm": like an accordion, one side is "angular, virile, active", with the pleats compressed; the opposite side describes "gentle, inert curves". Hampton, Connections: the C curve means pinch and the S curve means stretch, at "every intersection: neck, midsection, pelvis-legs, rib cage-arms". This is the same rule as wave-16 rule 15, now with sources. Code: already planned. For pixel art, apply it only on the torso sides (rib-pelvis gap), where the gap is 1H or more.

## C. Balance and weight (new specifics)

9. **Plumb from the pit of the neck.** Bridgman, "Balance": the centre of gravity "from the pit of the neck passes through the supporting foot or feet, or between the feet when they are supporting the weight equally". Bridgman, "How to Draw the Figure": start with the weight-bearing side. Run a line from the neck to the outermost point of the hip on that side, then to the foot. Code: cheap check `abs(x_neckpit - x_support) < tol` (tol of about 0.25H, my estimate). This is cheaper than a full mass-weighted COM and works for 2D pixel poses.

10. **Hampton's stability triangle.** Hampton, Gesture: join the two feet and the navel (or nose) into a triangle. Stable poses give a symmetric triangle with a wide base. "About to..." poses put the head-to-weight-leg line on a diagonal that "looks out of balance", with the second leg "near the line of gravity". Code: `triangle_skew = (apex_x - mid_feet_x) / stance_width`. Verbs of action target a skew of 0.3 or more; rest verbs target 0.1 or less (thresholds are my estimate).

11. **The pendulum limit.** Bridgman, "Balance": the extreme of a pendulum swing equals "the greatest rapidity of motion", but there must still be "a sense of security", as if the figure could swing back. Code: clamp lean so the COM stays within one foot-length ahead of the support. Lean beyond that only when a verb is "falling" or "diving".

12. **Line of balance as a spring.** Loomis ch. VII: "a figure may be pushing very hard against something. The pushing would bend his figure backward. Again, if he were pulling hard, it would bend the figure the other way." Code: push and pull use a curved (C) line of balance with opposite curvature signs, not a straight lean.

## D. Posture recipes (joint tables)

13. **Standing at rest.**
    - Support leg straight under the pelvis. Pelvis high on the support side and rib tilted opposite (Hampton, Weight Distribution: "the pelvis rises on the left side and drops on the right... the rib cage must lean to the left to counter-balance"). The flesh between is "pinched and forced outwards" on the near side and stretched on the far side.
    - Free knee forward 10-20 deg, free foot turned out 10-20 deg (my estimate).
    - Elbows at different heights (Loomis).

    At F of about 60, only the free-leg bend and the arm gaps reach 2 px (see A1), so make those the levers.

14. **Walk key frames** (cursa.app; Loomis ch. VII; AAPMR):
    - **Contact.** Front heel down with the toe up; back toe down with the heel up; opposite arm forward. Pelvis turned 5-10 deg toward the stepping leg, shoulders 3-8 deg the other way. Both legs fairly straight: "the legs are both fairly straight at the extremes of the stride" (Loomis).
    - **Down.** Lowest pelvis; front knee bends. AAPMR: knee "flexes to about 15 deg" at loading response. If it looks like a squat, reduce the bend.
    - **Passing.** Support leg straight under the hip (Loomis); swing knee bent, foot near the support ankle; "hip and knee drop on the relaxed side".
    - **Up.** Highest pelvis; support heel lifts; swing leg reaches forward.

    Numbers:
    - Hip about 30 deg flexed at initial contact and knee about 60-65 deg flexed in early swing (Missouri PM&R slides, via search summary).
    - Vertical COM travel "approximately 5 cm", with two oscillations per cycle; lateral travel about 6 cm, one per cycle (OUHSC).
    - Stance is about 60% of the cycle and swing about 40% (AAPMR).

    Code: a 4-row table of joint angles per key. For still images use Contact (Loomis: "show the ends of the stride").

15. **Run.** Loomis ch. VII: the runner "runs with arms bent"; in walking the arms "swing naturally as they hang down". The lean grows with speed (wave-16 rule 12). Running knee flexion reaches about 125 deg in mid-swing (Physio-pedia via search summary). Code: run = walk table, plus a flight frame where neither foot touches, elbows about 90 deg (my estimate), trunk lean 10-20 deg (my estimate), and the heel of the swing leg folded near the buttock.

16. **Sitting in a chair.** Loomis ch. IX:
    - The spine may change from an S to a C.
    - "The thighs and buttocks take the weight. Both flatten."
    - Avoid "both feet close together... arms resting alike... back flat... eyes looking straight ahead".
    - Use variants: half-turn, an arm over the chair back, crossed feet, legs stretched out, holding a knee.
    - "Don't let the legs make a perfect right angle with the knees."

    Furniss ch. 7: a seated figure is "three lines of a fairly equal length": nape to seat, seat to knee, knee to foot. Code: seat-to-knee is about the femur length (2H); knee angle is drawn from 100-125 or 60-80 deg, never 90 (ranges my estimate); the arms always differ.

17. **Sitting on the floor and braced.** Loomis ch. IX: one arm becomes a brace; "the spine relaxes toward the bracing shoulder"; that shoulder is high and the other drops; the hips lean toward the brace; the weight sits on that buttock. Cross-legged and side-saddle follow the same rule. Code: floor_sit = pelvis on the ground, one hand planted 1-1.5H out to the side, and the trunk rolled toward it by 10-15 deg (my estimate).

18. **Slouch.** Loomis ch. IX (C spine in the chair) plus the Hampton side-S reversed. Code: pelvis rolled back, so the lumbar flattens to a C; the head goes forward of the rib; the seat moves forward on the chair; the legs extend. The silhouette gains a long diagonal, which shows at any F.

19. **Kneeling and crouching.** Loomis ch. IX: off the feet, "limbs become props or braces rather than complete supports". Reclining (ch. X): avoid "coffin poses", with legs, arms and head all straight. Make sure no folded limb reads as a stump: "a leg bent under with nothing to explain it may look like the fellow with the tin cup". Code: in a kneel or crouch, at least one foot or shin must stay visible past the thigh silhouette. Test this as a visible-foot check on the rendered mask.

20. **Lying.** Loomis ch. X: no head-count measuring, since foreshortening dominates. The figure is a "flexible pattern for space-filling". Code: the line of action is a horizontal C or S across the frame. Bend at least two joints; tilt the head off the axis.

21. **Lift and carry.** Wave-16 rule 22 (knees bent, load plumb) plus Stanchfield's "units of action" (ch. 5): two parts pulling away from each other form one unit and are drawn together ("work his left arm against his right arm"). Code for a one-hand carry: the free arm goes out to the opposite side as a counterweight, at 20-40 deg abduction (my estimate). For a two-hand lift: the load is close to the belly and the trunk leans back over the heels.

22. **Reach, push, pull.**
    - Reach: the wave-16 extreme pose, plus a stability triangle skewed toward the target (rule 10).
    - Push and pull: rule 12 curvature, the back leg straight and behind the line of balance (Loomis: "the pushing leg in back of the figure is straight until the heel leaves the ground").

23. **Two-person poses.** I found no instructor text with joint numbers, so all geometry below is my estimate.
    - Loomis supplies the global rules: draw all figures to one horizon; "a woman (about half a head shorter than you would draw the man)"; and "do not make them all walk alike. Interesting action derives from contrast" (ch. I and ch. VII).
    - Hug: chests within 0.3H of each other, heads offset sideways to opposite shoulders, the near arm over and the far arm under, the contact zone merged into one silhouette.
    - Handshake: hands meet at mid-gap at navel height, forearms about horizontal, figures about 2.5H apart.
    - Carrying a child: hip-carry on the side opposite the shifted pelvis (the pelvis thrusts out under the child), the carrying forearm under the child's buttocks.

    Code: a pose solver with a contact constraint, then a check that the two silhouettes remain two readable heads.

## E. Body types

24. **Female versus male, in action.** Loomis ch. II:
    - In the female, "ankles and wrists are smaller... feet are smaller and more arched".
    - Her muscles are "less prominent, more straplike", except the thighs and buttocks, which are "proportionately larger".
    - The male "should be kept masculine: plenty of bone and muscle", with hands "exaggerated a little in size".

    Code: girth multipliers for wrist, ankle and foot of about 0.85 for female (my estimate); male hand scale about 1.1 (my estimate).

25. **Toddler.** Physio-pedia via search summary and Ledebt 2000:
    - Early walkers have a wide base of support, hips and knees flexed, and the arms in "high guard": shoulders rotated outward, elbows flexed, hands about at shoulder level.
    - The arms come down over the first weeks of walking; high guard fades by about 18-24 months.

    Wave 16 gives age 1 as 4.5H. Code: age less than 2 means stance width about 1.5x the hip width (my estimate), knees bent about 15 deg (my estimate) and arms raised. All of these show even at F = 30.

26. **Elderly.** BMC Geriatrics 2019 photogrammetry of 226 adults aged 20-89, via search summary: with age, cervical lordosis, thoracic kyphosis and knee flexion all increase. A cited mean kyphosis is about 38 deg (SD 14) at age 68 (garbled snippet, treat with caution). Code: an elderly preset that adds kyphosis to the upper rib pitch, pushes the head forward and down, and gives standing knee flexion of 5-15 deg (my estimate) with a slightly wider stance. Combine with the wave-16 "reversed 3" hunch. The knee and head offsets show at F = 60.

27. **Heavyset and muscular.** Loomis ch. I: "a fat fellow, but don't make him too young". Bridgman, "Rhythm": muscles are paired and "the pulling muscle is swollen and taut, its companion is flabby and inert".
    - Code for muscular: girth bulges on the contracted side of a bent joint only (biceps when the elbow flexes), at 1.1-1.2x (my estimate).
    - Code for heavy: wave-16 mountain silhouette, plus a wider stance and arms held out from the body by the torso girth, which the collision solver produces for free. Arms that clip into a fat torso are the most common failure.

28. **Thin.** No instructor rule found. Inverse of rule 27 (my estimate): narrow girths, longer-looking limbs, visible joint knobs (Bridgman's square knee and ankle) at F of about 150 or more.

## F. Foreshortening and overlap

29. **Sections lined up behind each other.** Loomis ch. III: foreshortened form is "like looking at a gun barrel aimed directly at you. We must think of the contours and form as sections lined up one behind the other," and outline alone is "rarely sufficient", so add halftone. Code: when a limb axis is within 30 deg of the view direction (my estimate), render it as overlapping ellipses from near to far. The near one is larger and fully contoured; the far ones are cut by T-junctions. Add a value step between sections.

30. **The dime stack.** Stanchfield ch. 3: draw same-size objects at different sizes, with overlap, to place them in depth. For a foreshortened figure, "the head (one dime) in front of the chest (second dime), the chest in front of the hips". "Being definite with overlap helps the drawing read clearly." Code: draw order by depth, with explicit z per mass. Never let two masses share an edge (wave-16 tangent check).

31. **T overlaps at every pinch.** Hampton, Weight Distribution: "every time a form comes in contact with one that is either in front or behind it, they meet at a T". On a pinch the near contour continues and the far one stops. Code: wave-16 rule 17. Apply it at the rib/pelvis pinch first, because it is the largest.

32. **Hands toward the viewer.** Loomis ch. IX: "if the hands or feet are close to the camera, they photograph too large". The fix is a distant viewpoint. Code: limit the perspective FOV for figures, or use orthographic with depth-ordered overlap only. If using perspective, keep the camera at least 4F away (my estimate).

## G. Clothing folds (Bridgman, *Complete Guide*, Folds chapter, read in full)

33. **Seven types and their triggers.** Code: a garment pass places the fold type by trigger.

| Fold | What Bridgman says | Trigger in code |
|---|---|---|
| Pipe or cord | Cloth held at one point hangs in "tubular forms" that radiate from that point. "A simple cord fold will descend and then divide into two or three." | Hanging cloth below a support point: skirt from the waist, curtain, cape |
| Zigzag | A bent tube: "the outer portion becomes rigid... underneath... more slack. The excess cloth on the inner side buckles." | The inner side of a bent elbow or knee in a sleeve or trouser |
| Spiral | Curved and diagonal lines "fit the rounded forms" as cloth wraps a limb or the hips. At a bent elbow the folds radiate "outward and up to encircle the wedge" of the forearm. | A twisted or tight sleeve; the hip wrap |
| Half-lock | "Every time a tubular... piece of material abruptly changes its direction"; sharp near a right angle, rounded on sweeping curves. "More prevalent in a sitting down figure." | The crotch and knee-back when seated; the ankle where trousers break on a shoe |
| Diaper | Cloth held at two points sags: "festoon[s] and lock into each other toward the center". | Between two supports: shoulders to bust, across the lap between seated knees, a hammock |
| Drop or flying | Free cloth leaving its support "takes a swinging rhythmical motion"; it hangs straight in repose; in motion its lower borders "twist, turn or take a spiral form". | Hems, capes and hair that trail opposite the motion vector |
| Inert | Cloth on the floor "conforms to the floor... crumples up". | Any cloth below the floor contact |

34. **Every fold needs a support.** Bridgman: "Every fold must have its support. It either pulls or is being pulled... It does not become drapery until it is supported." Code: generate folds only from support points (shoulders, waist, bent joints, knees when seated). Never scatter random fold lines.

35. **Folds radiate and diverge, never parallel.** Bridgman: folds "widen as they leave their points of support... as they radiate away from the point of support they seldom parallel". Code: emit fold strokes as a fan from the support point, with angular spread and length jitter, and lint for parallel pairs.

36. **Seated drape.** Bridgman, "Volume": cloth over two level knees festoons toward the centre, and the lower border fans "more pointed below and lower down than at the sides". Loomis ch. XII: trouser folds "radiate from the buttocks to the knee in sitting poses and from the knee to the calf and the back of the ankle". Code: a seated preset with a diaper between the knees, a half-lock at the hip crease, and pipes from the knee down.

37. **Clothes reveal the body.** Loomis ch. XII:
    - Cloth falls away from the most prominent forms: "shoulders, breasts, hips, buttocks, and knees".
    - Loosely draped cloth starts folds at those forms and "radiate[s] to the next high point".
    - Fitted cloth makes folds that "run around the prominent forms, pulling at the seams".
    - "Do not draw every seam, every fold."

    Code: the garment is an offset of the body SDF, touching at the high points (shoulder, chest, hip, knee) and hanging between them. A fit parameter of 0-1 chooses around-folds versus radiating folds.

38. **Fold detail by size** (my estimate, from A1). At F below about 100, folds can't be lines. Express them only as silhouette changes:
    - A drop-fold hem flare, at least 2 px.
    - A cape trailing behind the body.
    - Trouser breaks at the ankle.
    - One dark wedge on the inner elbow or knee in the shading pass.

    Full fold lines are for F of about 200 or more.

## H. Reading at small size

39. **Black-fill test, and the mirror trap.** freegamesprites:
    - "Fill your character with pure black and step back 3 meters."
    - A symmetric pose "reads as a featureless blob". Break it with a pose (a leg forward, a lean, a raised arm), a headpiece or a held object.
    - "A held weapon often is the silhouette": make sure it still reads without it.
    - "Adding more pixels won't fix a shape problem."

    Code: an automated mirror score, the IoU of the mask with its horizontal flip. Reject poses scoring 0.85 or more (my estimate) unless the verb is "stand at attention".

40. **Gaps are designed shapes.** Stanchfield ch. 3: shapes "create the two-dimensional negative space that forms a relationship between... parts"; ch. 5 uses an imaginary cube for three-dimensional negative space. Code: count enclosed background holes and limb-body gaps in the mask, and require at least one gap of 2 px or more between an arm and the torso in standing poses.

41. **Contrast among multiple figures.** Loomis ch. VII: "do not make them all walk alike"; "a figure appears to move faster if he is passing a stationary or slow-moving figure." Code: in crowd scenes, draw per-figure pose parameters from different key frames and lean values, and flip some figures left to right.

42. **Size hierarchy.** freegamesprites: a hero is 24-32 px tall, a minion or pet about 50% of the hero, a boss 2-4x. Code: scene composer default sizes. At F of 32 or less, use a chunky head (a lower height_H, as in Loomis rule 1: "you can control the appearance of height... by the relative size of the head").

43. **Value grouping.** Bridgman, "Light and Shade": "The number of tones should be as few as possible... do not make four tones... when only three are needed." No two equal tones should sit directly above one another or side by side. Loomis ch. III: find "the whole mass of light as opposed to the whole mass of shadow". Code: limit the figure shading to 3 values and merge small shadow islands under 2 px into the lit or shadow mass.

## Top 10 for small figures (40-150 px), ranked by expected visible change

1. **Whole-body lean and line-of-action curvature** (rules 10-12, 14-15). A 10 deg lean moves the head about 10 px at F = 60, the biggest single lever.
2. **Limb-body gaps and the black-fill mirror test** (rules 39-40). They decide whether a pose reads at all; the arm gap is about 3 px at 15 deg abduction.
3. **Correct support set per verb** (rules 16-20): seat, knees, hand brace, flight frame for running. This changes the whole silhouette footprint and outline.
4. **Walk and run key-frame tables with Contact as the still frame** (rules 14-15). The stride width and the bent swing leg are 5-15 px features.
5. **Age presets** (rules 25-26). Toddler wide stance and high-guard arms; elderly head-forward, kyphosis and bent knees. These show at F = 30-60.
6. **Head-to-body ratio as the height and age lever** (rule 42, wave-16 rules 1 and 4). A 1H change is 8 px at F = 60.
7. **Girth per region by body type, and arms pushed out by the torso** (rules 24 and 27). Mass shape is several px.
8. **Two-figure contact constraints and contrast** (rules 23 and 41). They avoid merged blobs and clone crowds.
9. **Garment silhouette only: hem flare, drop folds, cape trail, seated lap drape** (rules 33, 36, 38). These are 2-6 px silhouette changes; skip interior fold lines.
10. **Depth-ordered overlap with T-junctions for foreshortened limbs** (rules 29-31). This mostly matters at F of about 120 or more; at small F it reduces to the correct draw order.

The following show only at F of about 200 or more:
- Bridgman's square, round and triangle sections (rule 7).
- Active and inert contour sides (rule 8).
- Rib and pelvis plane cues (rule 5).
- Interior fold lines (rules 34-35).
- Hand-size and wrist-girth sex cues (rule 24).
- Head tilt.
