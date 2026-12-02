<!-- research 20, PEOPLE lane. Scripts, sheets, grids and literature text dumps: out/research20/people/ -->

# People: how artists draw figures that read as right, as rules pydraw can run

Inputs studied: the 16 people renders of out/research20/base/ (lines 43-58, seeds 0 and 1, 384 px), the 20 people
renders of out/waves_page/img/w16_*.png (256 px: 0, 1, 3, 5, 6, 8-14, 42-49), and pydraw's own human rig measured
directly (rig/human.py solve() and canon(), read-only import, no renders). Every figure size below is measured on
our renders (grid crops in out/research20/people/grids/, contact sheets in out/research20/people/sheets/).
Unit H = one head height (crown to chin). "fig px" = crown-to-sole height of the figure in output pixels.

## Top 10 rules that would most improve our people (with the size each matters at)

| # | rule | size where it matters | renders it fixes | pydraw path |
|---|---|---|---|---|
| 1 | **Relation contract before drawing**: every verb/preposition between a person and a thing becomes a measured contact (rider's crotch on the saddle, leader's hand on a rope tied to the halter, painter's brush hand on the canvas face, reader seated with book at 0.6-0.8 forearm from the face, sitter's back to the backrest). Reject the layout if the contact is missing on the id buffer. | all sizes (a 40 px figure that is not on the horse is still wrong) | 57 s0/s1 (knight stands beside the horse, legs in riding pose), 55 s0/s1 (no rope, hand on rump, pitchfork planted), 58 s0/s1 (no brush, back to canvas), 52 s0/s1 (sitting backwards on the bench), 56 (reader standing), w16_6 (sword planted, not held), w16_12 (no knitting) | understanding/language verb -> layout bind -> rig `world` hand/foot targets (human.solve opts hand_near / hand_far, seat_y, astride); concepts/people.py |
| 2 | **Companion scale is real scale.** Size compression may shrink the background, never the ratio between a person and what they touch: medium dog shoulder 0.30-0.40 of the owner's height, pigeon 0.08-0.12, cow withers 0.75-0.85, horse withers 0.90-0.95, bench seat 0.25-0.27 and backrest top 0.45-0.5, easel canvas centre at 0.8-0.9, sandcastle under 0.5 of a kneeling child. | all sizes | w16_0 (dog as tall as the girl), w16_43 (pigeons 0.3 of the man), w16_1 and 52 (bench backrest at head height), w16_44 (sandcastle as tall as the kids), 51 s0/s1 (dog back at the woman's waist, ~1.4x too big) | language "size compression (illustration scale)" and layout: exempt bound pairs (bind on / next_to / held / leading) from compression |
| 3 | **Head count by figure pixel height** (pixel style; painted and ink use the realistic column above 160 px): fig <=24 px: 2.5-3 H; 32 px: 3-4 H; 48 px: 4-5 H; 64 px: 5-5.5 H; 96-128 px: 5.5-6 H; 160-200 px: 6-6.5 H; >=256 px: 7-7.5 H. Head never under 9 px for a figure whose face must read. | <=64 px most | w16_45 (fisherman 30 px, head ~5 px, unreadable), 54 s0/s1 (head ~10 px, figure ~70 px), w16_47 (65 px couple) | rig/body.canon head_k (now 1.3 max, flat 5.77 H from 40 to 130 px: too many heads below 64 px) |
| 4 | **The support leg is straight; the free knee bends a little.** Standing: support knee 175-180 deg (0-5 flexion), free knee 10-25 deg flexion, free foot 0.1-0.3 H forward or out with heel lifted. Walking: the support leg is straight as it passes under the hip. Only loads, sitting and crouching bend both knees. | >=80 px (at 120 px a 20 deg knee is a 4 px kink) | measured rig stand: support knee 20 deg, free knee 40 deg (rigcheck2.txt): reads as crouched / knock-kneed in w16_3, w16_11, w16_48, 57 | rig/pose.settle and POSES["stand"] ground lift; rig/check validator |
| 5 | **Hinges bend one way only.** Knee: shin swings behind the thigh, 0-140 deg. Elbow: forearm swings to the front of the upper arm, 0-145 deg. Reject any pose where (thigh x shin) . pelvis-lateral < 0, or a hanging arm's forearm points behind the body. | >=60 px | measured: run pose near knee reversed 98 deg (ankle above the hip, in front); the free arm of 10 one-hand actions (hold, leash, feed, cane, staff, point, wave, hip, prop_up, hold_up) bends 47-52 deg with the forearm swinging BACK (elbowcheck.txt) | rig/human.solve: free-arm spec when lead_s swaps; run near_leg fk; add rig/check.hinges() |
| 6 | **Line of action first.** One C or S curve from the head through the weight-bearing leg; shoulders and hips tilt opposite (5-15 deg each, hip tilt larger); the free arm either hangs (wrist at the crotch, fingertips mid-thigh, 1-3 px gap from the body) or does a counter action; never two limbs parallel, never a T-pose. | >=48 px (silhouette read) | 53 s0/s1 and w16_49 (kite flyer with the free arm out sideways, legs parallel), w16_9, 55 (frontal symmetric stand), w16_13 (rectangle body) | rig/pose.plan (gesture GZ) + POSES arm specs |
| 7 | **Portrait torso construction: head on a neck between the shoulders, arms inside the torso silhouette.** Neck visible 0.25-0.35 H (chin to pit), centred within +-0.1 H of the shoulder midpoint; the shoulder line drops from the trapezius at 15-25 deg; the arm hangs from the shoulder corner as part of the outer contour (deltoid continues the shoulder curve), never a capsule pasted on the chest front. | portraits (head 100-140 px) | 43 s0/s1 (head beside the neck, no neck), 44, 45, 47, 48, 49 (arm capsule on the chest front; barrel torso), w16_8 | figure/layout.py (fig2d) torso + arm layout; style_* outline order |
| 8 | **Face symbols sized to the head (and never a mask).** Head 6-9 px: two 1x1 or 1x2 dark eyes, no mouth unless smiling (2 px); 10-16 px: eyes 1x2, mouth 2-3 px, nose a 1 px shadow; 17-31 px: eyes 2x2 + 1 px highlight, brows 2 px; >=32 px: the X8 glyph set. Beard is a mass BELOW the mouth line leaving the mouth or lower lip visible; glasses are two thin rims at eye height with the eyes visible through them, never goggles. Old age = white/grey hair mass, receding hairline or bun, 2-4 sag lines (nasolabial, under-eye) only at head >= 40 px. | every face | 46 s0/s1 (beard mask, goggle eyes), 48 s0/s1 (goggles, construction seams), w16_8 and w16_14 (beard covers the face), 43 (old woman with a young smiley face), w16_12 (old woman drawn bald) | figure/canon.py + style_pixel/ink/paint/anime glyphs; rig/face.py for scene figures |
| 9 | **Hands grip their props.** The prop axis passes through the fist centre; a long prop (pitchfork, staff, sword, kite string, leash) is held at 0.4-0.6 of its length or at its end, never standing on the ground beside the hand. Hands by size: hand <=4 px = one skin blob at the wrist end; 5-9 px = mitten + thumb nub; >=12 px = mitten + separated fingers only where they act. Hand length 0.75 H (chin to hairline). | >=60 px figures | 55 s0 (pitchfork stands in the ground), w16_6 (sword planted by the gate), w16_14 (free hand a floating blob), w16_3 (pan handle from the sleeve, no hand) | rig/human.hand() + attach.py prop anchoring |
| 10 | **Framing: never crop at a joint; portraits are head and shoulders.** Full figure: feet inside with >= 3% margin, or crop at mid-thigh / waist / chest, never at ankles or knees. Portrait: crown-chin 0.42-0.64 of the frame (existing canon). A face attribute word (freckles, beard, glasses, scarf) never becomes a separate object. | all | 53 s0/s1 (cut at the ankles), w16_13 (cut at the ankles), w16_14 (cut at the knees), 50 s0/s1 ("freckles" parsed as 2 held objects -> shields; a 114 px full figure instead of a portrait) | director / layout framing; understanding attribute lexicon |

Honourable mentions (rules 11-13 in the full list): the figure sits on a value break (56 pencil child lost in the
hatching, w16_45 / 54 fisherman merged with the sail); the painter faces the canvas and the easel turns 3/4; the
scarf wraps the neck (47 draws it as a disc on the chest).

## Full rule list, by topic

Sources are abbreviated (see the Sources section). V = verified against the text, M = from memory.

### A. Order of drawing (construction order)
- A1 Line of action first, then masses (head ball, ribcage, pelvis), then joints, then limbs, then details. Blair p.90
  (V): "THE FIRST TO DRAW WHEN CONSTRUCTING A FIGURE IS THE LINE OF ACTION"; "build the oval body and the round head
  over it"; "fitting together the parts of a puppet at the joints". Hampton (V): "Begin with the head, working the
  gesture lines down through the weight-bearing leg."
  Code: plan() must output a curve (3-point quadratic or cubic) from head centre to the support ankle BEFORE IK; masses
  are placed along it. Measure: fit the curve through head_c, neck_base, root, support ankle; bend = max distance of
  neck_base and root from the head-ankle chord in H. Target: stand 0.1-0.3 H, walk 0.2-0.4 H, act poses 0.3-0.8 H.
- A2 Gesture uses only C, S and straight lines (Proko V). More bend = more energy. Pinch side C, stretch side S (Hampton
  V; Vilppu V: "As one side compresses, the other side stretches").
- A3 Straight against curve: one side of a limb straight, the other curved (Blair V). At < 80 px this is 0-1 px and can
  be skipped (WAVE16 finding stands); at >= 160 px it decides whether limbs look like tubes.

### B. Proportion canons
- B1 Adult heights: average 7.5 H, ideal 8 H, heroic 8.5-9 H (Wikipedia V; LoomisFig p.26, p.28 V). pydraw: man 7.6,
  woman 7.4: fine at >= 256 px.
- B2 Landmarks on an 8 H figure, from the crown: chin 1, nipples 2, navel 3 (female a little lower), crotch 4, knee
  about 6, sole 8 (Proko V; LoomisFig V). Elbow at the navel, wrist at or just below the crotch, fingertips mid-thigh
  (LoomisFig V; fingertips M). pydraw canon matches (crotch 0.52 of height, wrist at crotch, fingertips mid-thigh).
- B3 Widths: male shoulders 2-2.33 H (outer deltoids), nipples 1 H apart, waist ~1 H, hips 1.5 H; female shoulders
  ~1.67 H, trochanters 1.5 H, waist 1 H (LoomisFig, Proko V). pydraw: shoulder joints 1.56 H, bideltoid 2.05-2.3 H in
  figure/canon (ok).
- B4 Segments: thigh 2 H, lower leg + foot 2 H, knee mid-leg; foot slightly > 1 H; hand 0.75 H (chin to hairline);
  arm from armpit 3 H; upper arm ~1.5 H, forearm ~1.25 H (Proko, LoomisHead V; arm split M). pydraw measured: upper
  1.34, fore 1.04, hand 0.73, thigh 1.76, shin 1.80, foot 1.11 H (rigcheck.txt): forearm a touch short (fine below
  200 px).
- B5 Age ladder: 1 yr 4 H, 3 yr ~5 H, 5-6 yr 6 H, 10-12 yr 6.5-7 H, 15 yr 7-7.5 H (LoomisFig p.29 "1 YR = 4 HDS" V;
  usf.edu "at 5 years ... 6 times" V; the rest M). Legs grow nearly twice as fast as the torso (LoomisFig V): child
  crotch at 0.45-0.47 of height, toddler 0.43. pydraw child 5.5 H realistic (4.5 H at pixel sizes), toddler 4.4.
- B6 Elderly: 3-5 cm shorter, head forward, extra upper-back curve 10-20 deg, knees slightly flexed, shoulders
  narrower and lower (M; no art source found). pydraw adds spine +14 deg and neck -10 deg (ok); but age must also
  show in hair and face (rule 8): w16_12 and 43 lose the age at portrait and scene scale.
- B7 Pixel canon: small sprites use bigger heads: head 1/3-1/2 of a small sprite (Slynyrd 22 V), a 6 H model for
  "fairly realistic" pixel figures (Slynyrd 17 V), 16 px 2-3 H, 32 px 3-4 H, 48+ px 4-6 H (pixnote V). Combined into
  the schedule of top rule 3. Cartoon / children's book: cute = 3 H with a big cranium and features low on the head,
  tough = 5-6 H (Blair V).
  Measure: on the id buffer, fig px = rows from the top of the head id to the lowest foot id; H = rows of the head id
  minus hair; heads tall = fig / H. Current rig (rigcheck.txt): adult 5.77 H at every size from 40 to 130 px (head 7 px
  at 40, 10 at 60, 14 at 80, 21 at 120), 7.0 H at 200, 7.5 H at 260; child 4.5 H; toddler 3.2 H.
  On renders: 51 woman 228 px / head 37 = 6.2 H; 55 farmer 186 / 27 = 6.9 H; 58 painter 210 / 32 = 6.6 H; 50 boy
  114 / 20 = 5.7 H; 53 girl ~190 / 35 = 5.4 H. All fine; the problem is only the small end (w16_45 30 px, 54 ~70 px,
  w16_47 ~65 px, w16_48 rider ~60 px) where heads of 5-10 px carry no face.

### C. Balance, weight, contact
- C1 One-foot stance fits a triangle with the apex over the support foot; two-foot stance a rectangle; equal bulk on
  both sides of the plumb line (LoomisFig p.130 V). Plumb: the pit of the neck over the support ankle (M, common
  teaching). Code: |pit.x - support_ankle.x| <= 0.25 H (side view: also z). Measured rig stand: 0.17 H (ok);
  old stand 0.33 H forward (ok only with a cane; without one, pull the pelvis back).
- C2 Contrapposto: weight hip up, shoulders tilt the other way, head counter-tilts (Hampton V; Vilppu V). Angles 5-15
  deg each, hip larger (M). Rig stand: shoulders -6, hips +9 (good). Walk and sit are flat (fine for walk; a seated
  figure reads better with a 3-8 deg shoulder tilt toward the active hand, M).
- C3 Leaning: extend an arm or leg on the opposite side to compensate (LoomisFig V). Moving figures lean the balance
  line toward the motion (LoomisFig p.38 V). Walk: hip and knee drop on the relaxed side, the support leg is straight
  as it passes under the hip (LoomisFig V) -> top rule 4.
- C4 Contact shadow: a dark hard-edged shape under each planted foot (R19 rule 11). Our pixel figures have it; the
  painted 58 and the pencil 56 do not, so the figure floats.
- C5 Sitting: thigh horizontal on the seat, shin vertical to the floor, buttocks at the back of the seat, the back
  within 0.2 H of the backrest, the knees pointing the way the seat faces (LoomisFig ch. IX "Kneeling, crouching,
  sitting", structure V, numbers M). Fails 52 s0/s1: the man is seen from behind with the backrest between him and
  the viewer's side -> he faces the backrest.

### D. Joints and limbs
- D1 Range of motion (CDC normative data V, ages 20-44 F/M): elbow flexion 150/145, knee 142/138, hip flexion
  134/130, ankle dorsiflexion 14/13, plantarflexion 62/55. Hyperextension at most 0-5 deg (M). The knee and elbow are
  single hinges. Code: rigcheck2.py (knee sign via (thigh x shin) . pelvis lateral) and elbowcheck.py (forearm vs
  the humerus' anterior direction). Measured failures in top rule 5.
- D2 Limb attachment: the arm root is the shoulder corner, 0.2-0.3 H below the neck root and 0.75-0.95 H from the
  midline, inside the outer contour (the deltoid continues the trapezius slope). The leg root is the hip joint,
  0.35-0.4 H from the midline, and the thigh's outer contour continues the pelvis (no step). Measure: the arm id's top
  row must touch the torso id's outer edge, not its interior. Fails: 44, 45, 47, 48, 49 portraits (the near arm is a
  capsule laid over the chest front, its top inside the torso).
- D3 Thicken limbs as figures shrink (pydraw already does: x1.12 at 200 px, ~1.4 at 60 px). Keep; a limb must be at
  least 2 px wide at any size, 3 px for the thigh.

### E. Hands and feet
- E1 Stages: mitten (fingers that move together are one shape; a separated finger is drawn alone), palm = box as tall
  as wide, 4 finger bases on the front edge, middle finger = 0.5 of the hand length, thumb reaches the index's second
  joint (Proko V, LoomisHead V).
- E2 Per size (derived, M): hand <= 4 px: a skin blob, 1 px wider than the wrist; 5-9 px: mitten + thumb nub, the
  mitten curls around a prop; >= 12 px: separate fingers only where they act (pointing, holding a thin thing).
  Feet: <= 4 px a dark 2-3 px wedge toward the facing; 5-10 px wedge with a heel step; above that, toe box + heel +
  ankle bumps. Fig px to hand px: hand = 0.75 H, so a 120 px figure at 5.8 H has a 15 px hand, a 60 px figure 8 px.
- E3 Grip: the prop axis passes through the fist centre; fingers wrap on the side away from the viewer (M). Fails in
  top rule 9.

### F. Heads and faces at small scale
- F1 Loomis head: eyes at half the head, face in thirds (hairline-brow-nose-chin), ears brow to nose, width 0.86 H
  (LoomisHead Plate 18 V). Children: face to the brows ~1/4 of the head, eyes below the halfway line; eye height is
  the main age cue (LoomisHead Plate 51 V). pydraw figure/canon already holds these.
- F2 Symbol budget per head size: top rule 8 (pixnote eye table V; Derek Yu: Mario's eye "two pixels stacked" V;
  colour replaces outline at small sizes V). Measure: count dark clusters in the face window; eye windows must be
  darker than the face mean by >= 25 L*; exactly two at fronts / 3/4 views when head >= 8 px.
- F3 Mask detector: share of the face window (brow to chin) covered by non-skin (beard, glasses, hat brim) <= 35%;
  the mouth row must contain skin or lip pixels on at least half its width. Fails 46 (beard ~60% + goggles), 48,
  w16_8, w16_14.
- F4 Value: the face is a middle value, never the brightest region (R18 C1). Fails 43 (yellow face brightest), 47
  (face + white forehead wedge brightest), 49.

### G. Clothing as masses
- G1 Folds radiate from tension points (shoulder, armpit, elbow, waist, crotch, knee); the narrow end of a fold fan
  marks the anchor (Hogarth V). Compression makes zigzags (inside of a bent elbow or knee), tension makes straight
  radial folds (Hogarth V). Loose cloth hangs from high point to high point; fitted cloth wraps the forms (LoomisFig V).
  The "seven folds" (pipe, zigzag, spiral, half-lock, diaper, drop, inert) are a teaching set (Proko's variant V), not
  Hogarth's list.
- G2 Fold values stay inside the cloth's value range (LoomisFig V). At fig < 100 px: 0-1 fold shapes per garment (one
  shadow shape at the compression side); 100-200 px: 1-3 value shapes (a pipe fold set under a long skirt, a zigzag at
  the bent knee); > 200 px: 3-6.
- G3 Garments follow the body: a long dress flares from the hips (cone half-angle 6-15 deg) with 3-5 pipe folds at the
  hem; it must not hide the stance (show the weight side: hem lifted on the free knee side). w16_9 dress is a cone
  with no stance. A scarf wraps the neck (a band crossing in front of the neck at chin to pit height, ends hanging
  0.8-1.5 H); 47 draws a flat ellipse on the chest.

### H. Silhouette and readability
- H1 A solid black fill must still read the action (Blair V). Code: render the figure id as one mask; the action-
  carrying limb must break the torso silhouette (>= 2 px gap or protrusion at the figure's size) and the negative
  space between arm and body is >= 1 px wide over >= 0.5 H of the arm length. Measure: count the figure mask's convex
  hull deficit; arms glued to the torso give no deficit at the sides.
- H2 Figure-ground: the figure sits on a value break; difference >= 60/255 around 60-70% of its outline (R19 rule 4).
  Fails 56 (pencil child in hatching), w16_45 and 54 (fisherman merged with the sail and boat), 58 s0 (dark legs
  on dark path shadow).
- H3 Head 3/4 toward the viewer unless the verb points it elsewhere (already in rig: look_ 12-30 deg). A body in
  profile with a fully frontal face (51 s0) reads as a pasted head: limit head yaw relative to the chest to 60 deg.

### I. Styles
- I1 Pixel sprite: schedule in top rule 3; 1 px dark outline around the silhouette only at fig >= 48 px; below, colour
  blocks (Derek Yu V).
- I2 Cartoon / children's book: 3-5 H, round head, features low, limbs as tapered tubes with no knee or elbow detail,
  hands as mittens at every size (Blair V, FunPencil V).
- I3 Comic: 6-7.5 H, a line weight 2x thicker on the outer silhouette than inside (M), a clear line of action.
- I4 Painted, ink, watercolour, pencil: realistic canon above 160 px; below that the pixel schedule's head sizes
  still apply because a face must read; ink and pencil need the figure's value break (H2) before any hatching.

## Measurement recipes (scripts in out/research20/people/)
- `rigcheck.py`: heads tall per age and figure px (canon + head_k), segment lengths in H, per pose x action: pit vs
  support, knee angles, elbow angles, shoulder vs hip tilt. Output rigcheck.txt.
- `rigcheck2.py`: knee hinge sign per pose and age ((thigh x shin) . pelvis lateral >= 0 is correct; validated on the
  run pose where the reversed leg has its ankle above and in front of the hip), stand balance vs the weight ankle.
- `elbowcheck.py`: forearm vs the humerus' anterior direction; flags 53/836 arms (the stand/kneel free arm in 10 one-
  hand actions; the overhead throw/chop cases are ambiguous for this test and need a look).
- `grid.py img out x0 y0 x1 y1 k`: crop with a 10 px labelled grid for reading figure and head heights by eye; `sheet.py`
  2x contact sheets.
- On the id buffer (to add to the critic, not built here): fig px, head px, heads tall vs the schedule; contact
  checks per relation (hand id touching prop id; rider pelvis within 0.2 H of the saddle top; seat contact); limb root
  on the torso's outer edge; mask share of the face window; silhouette gap test H1; crop test (lowest foot row inside
  the frame by >= 3%, or the frame cuts at a non-joint row).

## Per-render diagnosis (sizes read on grid crops; +-3 px; w16 at 256 px, base at 384 px)

| render | fig px / head px | what is wrong | rule that fixes it |
|---|---|---|---|
| 43 s0/s1 old woman, oil | head ~125 (portrait) | yellow smiley egg, no age cues (young face, no wrinkles), hair a flat slab on one side; no neck: head sits beside the torso axis on one shoulder; face brightest | 7, 8, F4 |
| 44 s0/s1 young man | head ~135 | s0 adds an unasked beard; barrel torso with the near arm a capsule on the chest front; curls a dark ring only | 7, D2, F3 (prompt contract) |
| 45 s0/s1 anime girl pink short hair | head ~140 | hair one cap on one side, stipple on the other: no bob; eyes too small for anime (A1 0.2 H); no neck in s1; arm capsule on chest | 7, 8, style canon (R18 A1) |
| 46 s0/s1 bearded sailor, charcoal | head ~130 | beard a black mask covering mouth and cheeks, goggle eyes under the brim, vertical construction seam through the head, torso split by a straight diagonal value edge | 8, F3, R18 O1 (no seams), G2 |
| 47 s0/s1 girl red scarf, watercolour | head ~140 | scarf a disc on the chest not around the neck; no neck; white wedge on the forehead; face brightest | G3, 7, F4 |
| 48 s0/s1 old man glasses, ink | head ~110 | glasses as goggles, bald egg, seams through the face, pipe neck, arm capsule with outline over the chest; horizon tangent at shoulder height | 8, 7, R19 rule 10 |
| 49 s0/s1 woman black bob, gouache | head ~130 | s0 red ponytail, s1 long straight hair: neither black nor a bob (attribute contract); face pale mask | 1 (attribute contract), 8 |
| 50 s0/s1 smiling boy freckles | 114 / 20 (5.7 H) | "freckles" became 2 held objects (rendered as shields); portrait became a small full figure in an empty studio | 10 (attribute lexicon, portrait framing) |
| 51 s0/s1 woman walking dog, beach | 228 / 37 (6.2 H) | dog ~1.4x too big; s0 frontal face on a profile walking body; support leg ok; arm straight horizontal to the leash | 2, H3, 6 |
| 52 s0/s1 old man on bench, watercolour | ~108 seated / ~23 | sits facing the backrest (seen from behind with the seat's front toward us); bench backrest at head height (too big) | C5, 1, 2 |
| 53 s0/s1 girl flying kite | ~190 / ~35 (5.4 H) | cropped at the ankles; free arm stuck out sideways; legs parallel; symmetric stance | 10, 6 |
| 54 s0/s1 fisherman rowing boat, oil | ~70 equiv / ~10 | s0 a sailboat; s1 stands in a rowing boat with a rod while oars lie unattended; face unreadable; figure merges with the boat | 1, 3, H2 |
| 55 s0/s1 farmer leading cow | 186 / 27 (6.9 H) | no rope or halter; hand rests on the rump; pitchfork standing on its own; frontal symmetric stand; cow scale ok (withers ~0.65, a little low) | 1, 9, 6, 2 |
| 56 s0/s1 child reading under tree, pencil | ~135 | standing, not sitting; lost in hatching (no value break); tree a dripping blob (not this lane) | 1, H2 |
| 57 s0/s1 knight on horse, comic | 137 | knight placed beside the horse in the astride pose (knees forward, as if seated on air); horse alone at right | 1 (layout says "person sits on horse" but the drawn rider and horse are apart) |
| 58 s0/s1 woman painting at easel | 210 / 32 (6.6 H) | no brush; s0 faces away from the canvas, s1 lunges past it with a hand on its edge; canvas faces the viewer so the painter must be on the near side or the easel turned 3/4; no contact shadow | 1, C4 |
| w16_0 girl walking dog | ~97 | dog the girl's height; arm a stiff horizontal bar; upright torso without lean | 2, 6, C3 |
| w16_1 old man reading newspaper on bench | ~75 seated | bench backrest at his chest, bench 3/4 of the frame; newspaper hides the body | 2 |
| w16_3 chef cooking | ~215 | box torso without neck; support knee bent and free leg crossing inward (knee kink); pan handle from the sleeve with no hand; feet tiny | 4, 9, 7 |
| w16_5 mother hugging child | ~125 kneeling | child's arms as sticks through the mother; overlap order unclear | 1 (contact), H1 |
| w16_6 knight with sword | ~120 | sword planted in the ground by the gate, not held; seen from the back | 9, H3 |
| w16_8 old fisherman portrait | head ~70 | grey beard covers the lower face, no mouth; no neck; arm runs from the jaw | 8, F3, 7 |
| w16_9 woman in green dress | ~215 / ~37 (5.8 H) | arms stiff at the sides, dress a cone, no stance or weight; narrow shoulders | 6, G3 |
| w16_10 girl with sunflower | ~135 | legs crossed in a kink, short torso; otherwise reads | 4 |
| w16_11 knight standing proudly | ~165 | knock-kneed bent legs (both knees flexed), thin legs | 4, D3 |
| w16_12 old woman knitting, rocking chair | ~95 seated | drawn bald (reads as a man); no knitting; chair overlaps the body | 8 (age/sex cues), 1 |
| w16_13 boy yellow raincoat | ~150 | cropped at the ankles; rectangle coat with no arms | 10, H1 |
| w16_14 wizard white beard | ~200 | cropped at the knees; beard covers the face; free hand a floating blob | 10, 8, 9 |
| w16_42 girl reading under oak | ~115 | standing beside the tree rather than sitting under it | 1 |
| w16_43 old man feeding pigeons | ~140 | pigeons 0.3 of his height (should be 0.1); arms ok; head small for the body | 2 |
| w16_44 children sandcastle | ~85 kneeling | castle as tall as the children; kneel pose reads | 2 |
| w16_45 fisherman small boat | ~30 / ~5 | unreadable, merges with the sail | 3, H2 |
| w16_46 farmer with cow | ~110 | not leading (no rope), rake in front of the body; heart-shaped shirt mass | 1, 9 |
| w16_47 couple picnic by river | ~65 seated | blanket lies across the river; faces illegible | 3, layout (not figure) |
| w16_48 knight riding to castle | rider ~60 on a small horse | rider too large for the horse (horse reads as a pony) | 2 |
| w16_49 boy flying kite | ~125 | T-pose arms, legs straight and parallel | 6 |

## Worst 5 failure modes
1. **Relations not built** (rider beside the horse, painter without a brush, leader without a rope, reader standing,
   sitter facing the backrest, props planted instead of held, attributes turned into objects): 57, 58, 55, 52, 56,
   54, 50, w16_6, w16_12, w16_42, w16_46. Path: understanding/language -> layout bind -> rig world targets; a contact
   check on the id buffer before styling.
2. **Wrong scale against companions and too-small figures**: dog, pigeons, bench, sandcastle, horse under the rider;
   figures of 30-70 px with 5-10 px heads. Path: language size compression exempts bound pairs; body.canon head_k
   schedule.
3. **Portrait torso construction**: no neck, head off the shoulder axis, barrel torso, arm capsules pasted on the
   chest, face brightest, scarf as a disc. Path: figure/layout.py (fig2d) and style_*.
4. **Legs and arms that bend wrong or not at all**: standing knees flexed 20/40 deg, reversed run knee, free arm
   swung backward in 10 actions, T-pose free arms, parallel legs, no line of action. Path: rig/pose.settle, POSES,
   human.solve free-arm spec, a rig/check hinge validator.
5. **Faces as masks**: beards and glasses covering the face, goggles, seams, no age cues. Path: figure/canon + style
   glyphs (portraits) and rig/face (scene figures).

## Sources
- LoomisFig: Andrew Loomis, Figure Drawing for All It's Worth (1943), archive.org text
  https://archive.org/download/loomis_FIGURE_draw/loomis_FIGURE_draw_djvu.txt (pp. 26-29, 38, 130, ch. IX).
- LoomisHead: Loomis, Drawing the Head and Hands, https://archive.org/details/drawingtheheadandhandsandrewloomis_201912
  (Plates 18, 51; hands chapter).
- FunPencil: Loomis, Fun with a Pencil, https://archive.org/details/Andrew_Loomis_Fun_With_a_Pencil
- Blair: Preston Blair, Cartoon Animation, https://archive.org/details/ilide.info-preston-blair-cartoon-animation-pr_87768e5d3c1222d14c17953e9383c070 (p.90 line of action, cute proportions, silhouette).
- Hampton: Michael Hampton, Figure Drawing: Design and Invention, https://archive.org/details/michael-hampton-figure-drawing-design-an
- Vilppu: Glenn Vilppu, Drawing Manual, https://archive.org/details/vilppu-drawing-manual
- Hogarth: Burne Hogarth, Dynamic Wrinkles and Drapery, https://archive.org/details/dynamic-wrinkles-and-drapery-by-burne-hogarth
- Proko: https://www.proko.com/course-lesson/human-proportions-average-figure/notes ;
  .../human-proportions-idealistic-figures/notes ; https://www.proko.com/course-lesson/how-to-draw-gesture ;
  .../what-you-need-to-know-about-gesture/notes ; https://proko.com/lesson/how-to-draw-hands-from-imagination-step-by-step ;
  https://www.proko.com/lesson/a-review-of-the-7-folds
- Wikipedia, Body proportions: https://en.wikipedia.org/wiki/Body_proportions
- usf.edu ETC clipart note on child head ratios: https://etc.usf.edu/clipart/52100/52139/52139_head.htm
- CDC normative joint ROM: https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html
- Slynyrd Pixelblog 17 (human anatomy) https://www.slynyrd.com/blog/2019/5/21/pixelblog-17-human-anatomy and 22
  (top-down sprites) https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites
- pixnote character size table: https://pixnote.net/en/learn/character
- Derek Yu, pixel art tutorial: https://www.derekyu.com/makegames/pixelart.html
- From memory (not verified): contrapposto degrees, elderly stoop numbers, plumb line from the pit of the neck,
  hand-per-size stages, upper/forearm split, companion size ratios (standard animal and furniture dimensions), comic
  line weights. Bridgman, Saint11, Lospec and Pixel Logic were not read.
- Text dumps for grepping: out/research20/people/lit/dl/ (study only, nothing enters generation). No images were
  downloaded.
