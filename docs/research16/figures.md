<!-- wave 16 research (web, 2026-11-30): rules from how-to-draw guides, each with its source. Pure code only. -->

Figure-drawing rules you can turn into code (web research, no project files touched)

What I could and couldn't read:
- **Read in full text:** Loomis, *Figure Drawing for All It's Worth* (PDF at westcedarstudio.com). Stanchfield, *Gesture Drawing for Animation* (archive.org/download/ART15PDT/ART-7-GDF.pdf; these are his class handouts, which circulate freely).
- **Read as lesson-note summaries:** Proko's gesture, bean, balance, contrapposto, dynamic-poses, proportion and heavyset lessons.
- **Not read:** Hampton's book, Blair's book and Vilppu's lessons. AWN returned 403 and Blair's material is only in scans, so I make no claims from them. Hampton-style C/S/straight rules below come from Proko's notes.
- **Gaps:** Loomis's age chart is printed as images, so his per-age numbers weren't in the text. The age numbers below come from a US Navy drafting manual instead. Text extracts are in /tmp/claude-1000/-home-ubuntu/8fa2b630-0169-47b2-9a32-fc5e47ebad0c/scratchpad/loomis/l.txt and /tmp/claude-1000/-home-ubuntu/8fa2b630-0169-47b2-9a32-fc5e47ebad0c/scratchpad/stan/s.txt.

## 1. Proportions (H = head height)

1. **Ideal adult male is 8H; a normal person is 7.5H; heroic figures are 9H.** Loomis, "Ideal Proportion, Male" and "Various Standards of Proportion". Head size alone controls whether a figure looks tall or short. Code: `height_H` per archetype (normal 7.5, ideal 8, heroic 9). Keep the skeleton fixed and scale only the head to retune.
2. **Male landmarks** (Loomis, "Ideal Proportion, Male"):
   - Width 2⅓H.
   - Shoulders 1/6 of the way down.
   - Nipples 1H apart.
   - Waist slightly wider than 1H.
   - Elbows level with the navel.
   - Wrists just below the crotch.
   - Knees just above the lower quarter.

   Proko's Loomis page adds: chin, then 1H to the nipples, 1H to the navel, 1H to the crotch (so the crotch is at 4H, the middle of the figure). Hips 1.5H. Code: a landmark table in H units that drives bone lengths, with a test that the wrist y is near the crotch y when the arms hang.
3. **Female differences** (Loomis, "Ideal Proportion, Female"):
   - Widest point is 2H.
   - Waist 1H.
   - Nipples slightly lower than the male's.
   - Navel below the waistline; the male navel is at or above it.
   - Elbow above the navel; wrists level with the crotch.
   - Thighs wider than the armpits from the front.

   Loomis, chapter II: the female pelvis is larger and the male thorax larger, so the female femur is more oblique and the arms "flare out wider" when swinging. Code: a sex parameter that changes shoulder width, pelvis width, femur adduction angle and arm swing.
4. **Children.** Drafting manual (draftingmanuals.tpub.com/14262, "Measuring the Child Figure"):
   - Age 1: 4.5H, with neck to feet 3.5H.
   - Age 8: 6.25H, with the body's midpoint just above the hips.
   - Age 12: 7H, with the midpoint at the crotch.

   Loomis ("Ideal Proportions at Various Ages" and the children's passage) adds:
   - Under-10s are drawn a little shorter and chubbier than normal; over-10s a little taller.
   - "Keep all children up to six or eight years quite chubby."
   - Ages 8 to 12 are drawn as they appear, but with a slightly large head.

   Code: interpolate `height_H` and `midpoint_y` against age, and raise the fat/girth multiplier for ages 8 and under.
5. **Elderly.** Clip Studio "Drawing Characters of all Ages" (tips.clip-studio.com/ja-jp/articles/7059): people shrink and hunch, and the hunch is shaped like a "reversed 3" rather than a C, made by pushing the mid and lower torso outward. No numbers are given. Code: an S-shaped spine offset (upper back pushed back, belly pushed forward), with height_H reduced by roughly 0.3 to 0.5. That reduction is my estimate.

## 2. Construction order

6. **Mannikin frame first, then bulk, then anatomy.** Loomis, "We Begin to Draw: First the Mannikin Frame" and "Adding Bulk to the Frame": teaching anatomy "before bulk and mass and action" is "cart before the horse".
   - The chest is "egg-shaped".
   - The buttocks "start halfway around in back... ending in rather square creases".
   - "Calf wedges into the thigh."
   - Masses are "interlocked or wedged together".

   Code: the pipeline is gesture curve, then rig, then egg/wedge masses that interpenetrate, then a contour pass.
7. **No bone is straight.** Loomis, chapter II: "An arm or a leg drawn with a perfectly straight bone will be rigid and stiff-looking." Code: give every limb segment a small bow (about 3 to 6% of its length). The sign alternates down the limb to make an S, so the shin bows opposite to the thigh.
8. **Proko gesture recipe** (proko.com, "What You Need To Know About Gesture" notes):
   - Head ball.
   - Spine as four lines: neck, thoracic, front "stretch" line, lumbar.
   - One pelvis line on the weight-bearing side, which is higher.
   - Two to three lines per limb.
   - Feet start as a triangle.
   - Each line leads into the next.
   - Use only C curves, S curves or straights.
   - Avoid verticals, horizontals and parallels.
   - Offset the apexes of curves; vary line lengths short, medium and long.

   Code: lint the generated 2D strokes. Penalize parallel limb pairs, axis-aligned segments and mirrored curve apexes.
9. **The bean** (Proko, "How to Simplify the Motion of the Torso – The Bean"):
   - Ribcage oval plus pelvis oval wrapped in "sock" skin; the pelvis oval reaches up to the waist and overlaps the ribcage oval.
   - **Tilt:** one side is pinched, the other stretched, and the centerline makes a C.
   - **Twist:** the top and bottom planes rotate in opposite directions, and the centerline makes an S.
   - **Foreshortening:** the ovals get rounder and overlap more.
   - "Draw the extreme version" of each pose.

   Code: the torso is not one capsule but a two-ellipsoid blend (smooth union). The centerline is drawn as a curve through both, with a C bend driven by tilt and an S bend driven by twist.

## 3. Line of action, balance and contrapposto

10. **The line of action comes first.** Proko, "How to Draw Gesture" notes: find "one main curve that connects the head to the toes"; if the pose doesn't fit one line, split it; "keep sharp turns sharp". Alternate the angles of the head, ribcage, pelvis, thigh and shin; symmetry looks "snowman-like". Code: each verb produces a 2D Bezier (C or S). Sample the spine and the dominant leg (or arm) along it, then alternate the segment angles of the secondary limbs.
11. **Balance with a plumb line** (Proko, "How to Draw Balanced Poses"; Loomis, chapter VIII "Balance"):
   - Drop the center of mass from the ribcage-and-pelvis midsection; static poses must have it land inside the support polygon.
   - Loomis: when the figure leans one way, an arm or leg extends to the opposite side. On one foot the figure fits a triangle; on two feet, a rectangle. Equal bulk should sit on each side of the dividing line.
   - Support can be a foot plus a knee, two knees plus two hands, or hips plus an elbow.

    Code: compute a mass-weighted COM from the capsule volumes. If it falls outside the support hull, rotate the whole figure about its supports, or extend a counter-limb until it falls inside.
12. **Moving figures are deliberately off balance** (Loomis, chapter VII "The Tipped Line of Balance"):
    - "The top always be shown ahead of the base"; the lean grows with speed.
    - "A heel should never be placed directly under the head but in back of it."
    - The pushing foot sits behind the line of balance.
    - Arms move opposite to the legs.
    - "The center of the stride expresses the least movement"; show the ends of the stride.
    - Pushing hard bends the line backward, pulling bends it forward, and dance poses use a curved line.

    Code: for locomotion verbs, the trunk lean is proportional to speed, the COM sits in front of the support foot, and the contralateral arm swings.
13. **Contrapposto** (Proko balance notes; Loomis, chapter VI; Proko heavyset):
    - The pelvis tilts up on the side of the supporting leg.
    - The ribcage and shoulders tilt the opposite way.
    - "Hip and knee drop on the relaxed side."
    - In a walk, the weight leg is straight as it passes under the hip.

    Loomis's posing advice:
    - "Drop one knee. Raise a heel... get the elbows at different levels."
    - Never have the face looking straight ahead and set squarely on the shoulders.
    - Hands should never hang motionless at the sides.

    Code: for any standing pose, pick a support leg. Pelvis roll +5 to 10° toward it, shoulder roll the opposite way, the free knee bends and drops, and the head gets a small tilt and turn. These angles are my estimate.
14. **Seated and kneeling poses** (Loomis, chapter IX):
    - When braced on an arm, the spine goes concave toward the bracing shoulder, that shoulder is high, the hips lean toward the brace and the weight sits on that buttock.
    - In a chair the spine can change from an S to a C, and the thighs and buttocks flatten.
    - "Don't let the legs make a perfect right angle with the knees."

    Code: rules for brace limbs, plus a flattening factor on contact masses.

## 4. Line, overlap, silhouette

15. **Straight against curve** (Stanchfield, chapter 5, "Straight against Curve: Squash and Stretch in the Pose"):
    - "A straight line is the symbol for a stretch, and a bent or folded line is the symbol for a squash."
    - For each limb or torso part: "one straight line on the stretch side and one curved line on the squash side."
    - "All curves and no straights make a dreary drawing."

    Code: at each joint and the torso, find the convex (stretch) side and flatten that contour toward a straight line. Bulge and crease the concave (squash) side. This is the single most direct fix for the mannequin look.
16. **Elements of the pose** (Stanchfield, chapter 5):
    - **Weight distribution.**
    - **Thrust:** a hip out, a shoulder up, an arm out.
    - **Angles:** "straight up and down figures are generally stiff."
    - **Tension:** "never draw one appendage without planning a counter move with its opposite... never." Work one elbow against the other elbow, one knee against the other.
    - **Extremes:** the furthest extension of the pose.

    Code: whenever a verb sets one limb, set its opposite limb as a counter-pose rather than leaving it at rest.
17. **Overlap, the "T" and "L" rules, and tangents** (Stanchfield, chapter 3 "Overlap"):
    - Make it definite which form is in front.
    - At a near-far junction, the nearer contour runs through and the farther one stops against it (a "T").
    - Tangents, where lines meet or merge without differentiation, destroy depth.

    Code: in the contour pass, break the occluded contour where it meets the occluder (a T-junction) rather than merging the lines. Detect tangencies (contours touching within ε pixels without crossing) and nudge the pose.
18. **Line weight** (Stanchfield, "Habits to Avoid"; Loomis, chapter VIII): a heavy line "to emphasize a tension, or thrust, or a pull," not for shadow. Loomis: "Add heavy lines last." Code: base stroke width, multiplied on the stretch or thrust side and on outer silhouette edges, thinner on interior lines.
19. **Silhouette cheats** (Stanchfield, chapter 6 "Learn to Cheat"): extend an elbow to remove a tangent with the body, shorten a limb to reveal a key feature, lengthen props. Code: render a binary silhouette and count limb-torso merges. Search small joint perturbations that maximize the number of distinct protrusions while keeping the pose meaning.
20. **Hands and feet explain the pose** (Stanchfield, chapter 5 "Hands and Feet"): they are among "the most important parts" in pantomime. In Stanchfield's demonstration, drawings showing only the forearms, hands, lower legs and feet "explain the poses much better" than drawings of the head and torso. For simplification (Proko, "How to Draw Hands from Imagination"):
    - Palm is a box roughly as wide as it is tall.
    - Fingers that sit together are one mitten; a separated finger is drawn on its own.
    - The thumb base is a triangular wedge.

    Code: hands are a palm box plus a mitten plus a thumb wedge, with a gesture state (open, fist, grip, point) that is large and readable. Feet are wedge triangles.

## 5. Key pose and mass

21. **Pick the extreme, not the middle** (Loomis, chapter VI "Sweep"):
    - A pitcher is best "all wound up" or just as he lets go.
    - A golfer "at the start or finish of the swing"; at impact the drawing "would have no action".
    - "A hammer raised from a nail suggests a harder blow."

    Stanchfield: anticipation is a squash; the action is a stretch. Code: for chop, use the axe at peak backswing (spine arched back, arms overhead), never mid-swing. For reach, use full extension, a counter-arm back, eyes on the target and an open hand.
22. **Heavy loads** (Stanchfield, chapter 6, Art Babbitt notes): a character lifting a heavy object has knees "bent at all times." Stanchfield also notes that heavy things like a pail usually hang straight down to show their weight. Code: for carry, the load hangs plumb, the body leans away from the load (COM rule) and the knees bend.
23. **Heavy bodies** (Proko, "How to Sketch Heavyset Body Types"):
    - Mountain silhouette, wide at the base.
    - Lengthen the torso, widen the hips, shrink the head.
    - The belly is a sphere.
    - Mass reads as connected volumes.

    Loomis: babies and children are plump, with folds at the neck, wrists and ankles. Stanchfield ("Caricature"): draw the individual (paunchy, tiny ankles) rather than the ideal. Code: per-region girth multipliers rather than one global radius; belly sphere and pelvis width scale most, and the head scales down. Add crease arcs at the waist, wrists and ankles.

## Five ideas that would most change your results

1. **Straight versus curve contours (rule 15).** Your figures look "assembled" because every capsule has symmetric, parallel edges. Making one side straight and the other bulging at every joint, chosen from the joint's bend direction, alone turns a mannequin into a drawn figure.
2. **Generate poses from a line-of-action curve, then solve balance (rules 10 to 12).** Each verb maps to a C or S Bezier plus a support set. Fit the spine and lead limb to the curve, then rotate or counter-limb until the mass-weighted COM is over the support, or deliberately ahead of it for motion verbs. This fixes both stiffness and the vague match between verb and pose.
3. **Default contrapposto plus a counter-move for every limb (rules 13 and 16).** Opposing pelvis and shoulder tilts, a dropped free knee, uneven elbows and a turned head remove the "twin" symmetry Disney warned about.
4. **Masses instead of sticks (rules 6, 9 and 23).** Use ribcage and pelvis eggs blended with a smooth union, wedge-shaped interlocking limb masses, bowed bones, and per-region girth by age and build. Chubbiness under 8 years and the heavyset mountain silhouette come for free.
5. **Pick the extreme key pose and check the silhouette (rules 19 to 21).** Choose the anticipation or follow-through extreme, then run a silhouette pass that fixes limb-body tangents and checks that hands and props stick out from the body. Verbs like chop, reach and dance become readable even as solid black shapes.
