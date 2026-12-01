<!-- wave 17 research (web, 2026-12-01) -->

## pydraw research: drawing hands (realistic, cartoon, anime, pixel), grips, and feet

Builds on docs/research16/hands_faces_pixel.md (pixel LOD rows A-E, Proko halving, mitten). Every rule names its source. "(snippet)" = from a search-result snippet, not a page I read. "my estimate" = my own number or rule, not sourced.

### What I read
- **Read in full (page text):**
  - Bridgman, *Constructive Anatomy*, via chestofbooks.com: "The Hand. Construction. The Thumb", "Masses. The Wrist", "The Fingers", "The Foot".
  - Feix et al. 2016, "The GRASP Taxonomy of Human Grasp Types", IEEE THMS 46(1). I extracted the PDF text from eng.yale.edu/grablab/pubs/Feix_THMS2016.pdf. Fig. 4 itself is an image, so grasp names that do not appear in the body text are given from my recall of that figure; I mark them "(fig)".
  - CT bone-model study of cylinder grip, Applied Bionics and Biomechanics 2019 (PMC6339738), Table 2. I read it via the Europe PMC full-text XML.
  - Proko lesson notes: hand bones, perfect fist, how to draw feet, expressive hands.
  - Proko "How to Draw Cartoon Hands (Comic, Cartoon, Mickey)".
  - Tuts+ "Cartoon Fundamentals: Cartoon Hands".
  - Tom Richmond, "Drawing Hands" (2008).
  - Clip Studio Tips 6941, "Holding a Pencil".
  - Slynyrd Pixelblog 9, "Melee Attacks".
  - Loomis, *Figure Drawing for All It's Worth*, archive.org text layer. The hand and foot plates are images only, so I got the gesture and walking text only.
- **Paywalled (visible part only):** note.com "When Pixel Art Hands Look Like Blobs".
- **Snippet only:**
  - Hume 1990 functional ROM; AAOS ROM tables; Hamilton and Dunsmuir 2002 phalanx ratios; resting-hand textbook values; anthropometry hand/stature.
  - drawingforall teacup grip; baguette.art 16x16 hands; Characterhub/Toonsmag cartoon hands; Clip Studio 12455/8225.
- **Not accessed:** Hampton's book; Preston Blair's book (copyrighted, no text found); Cutkosky 1989 (only as summarised by Feix); saint11 (no hand post on saint11.art/blog p1); Slynyrd has no hands post.

### 1. Construction (all styles)
1. **The hand is two masses.** The hand proper is a flat, bevelled slab, "slightly arched across the back". The thumb is a separate pyramidal mass that "joins the hand at an angle and is never quite flat with it". *Bridgman, Masses/The Wrist.* **Code:** palm = slightly bent box (back arch about 10 deg, my estimate). Thumb = separate wedge primitive hinged at the wrist corner on the index side; never fuse it into the palm outline.
2. **Proportions by halving.** Wrist to middle fingertip, halved, gives the knuckle line. Halve again for the finger joints. Hand length is about face length. Metacarpus is roughly square. *Proko, hand bones.* Hand length is about 0.11 of stature and breadth about 0.05 (one Chinese adult sample, PMC9225906 Table 2, snippet). **Code:** `hand_L = face_L` (or `0.11*H`), `palm = square(hand_L/2)`, `finger_L = hand_L/2`.
3. **Phalanx ratios.** Segments get shorter toward the tip; each segment is "about one-third shorter than the one before" (*Proko expressive hands*). Hamilton and Dunsmuir 2002 (snippet): MCP-to-PIP is about equal to PIP-to-tip; for index, middle and ring, PIP-to-DIP is about 1.3x DIP-to-tip, and for the little finger about 1.0. **Code:** `prox, mid, dist = 0.5, 0.29, 0.21` of finger length for index to ring (my rounding of those ratios); little finger `0.5, 0.25, 0.25`.
4. **Knuckle arc.** The knuckles arc with the middle finger highest; the fingers "arch toward the middle finger" and curve toward it rather than lying parallel. *Bridgman, Fingers; Proko.* Ring looks shorter than index because its knuckle sits lower; the pinky sits lower again. *Richmond.* **Code:** place the MCP points on a circular arc centred near the thumb base (rule 5). Finger lengths are index 0.95, middle 1.0, ring 0.93 and little 0.75 of middle (my estimate). Aim each finger a few degrees toward the middle finger.
5. **Everything radiates from the thumb base.** Spread fingers radiate from a centre at the thumb base, and a line through their tips is a curve with that same centre. Bent or clenched, each row of knuckles is an arch about that centre. *Bridgman, The Hand.* **Code:** one pivot point `P = thumb CMC`. All MCP, PIP, DIP and tip rows are concentric arcs around P, which is a cheap way to get fingertip and knuckle rows right in any pose.
6. **Thumb length and joints.** The thumb reaches to the middle joint of the index (PIP). Its last joint moves "about one right angle", and its base is a saddle joint. *Bridgman.* In a fist the thumb crosses down at about 45 deg. *Proko fist.* **Code:** `thumb_tip_rest = index_PIP`. Clamp thumb IP to 0-90 deg.
7. **Joint ranges (clamps).** Finger joints each move about one right angle, the last slightly less, all in one plane; the MCP also spreads sideways a little. *Bridgman, Fingers.* Clinical tables (snippet): MCP flexion about 80-90, PIP about 100-110, DIP about 65-90. Thumb MCP 50 and IP 80 (AAOS via lww supplement). Thumb CMC palmar abduction about 60. **Code:** `clamp(MCP, -20, 90)`, `clamp(PIP, 0, 105)`, `clamp(DIP, 0, 80)`. Never bend a finger backward at PIP or DIP.
8. **Couple DIP to PIP.** In real grips DIP flexion follows PIP. In the CT data (section 2), DIP is 0.45-0.75x PIP at a 10 mm grip and about 0.7-0.9x at 60 mm. **Code:** `DIP = 0.7*PIP` (my rounding). One parameter per finger then drives two joints.
9. **Webbing hides finger length.** The webbing reaches about halfway from knuckle to first joint, so fingers look longer from the back and shorter from the palm. *Proko.* A lot of each finger "resides inside the palm". *Richmond.* **Code:** in palm views, start the visible finger at the web line, which is MCP + 0.5*prox.
10. **Fingers are never side by side.** They overlap and stagger even at rest; straight parallel fingers read stiff. *Richmond; Clip Studio 12455 (snippet).* **Code:** add a ±(3-8 deg) jitter per finger, with the curl cascade (rule 23) on top. Never use identical angles for neighbouring fingers.
11. **Mitten first.** Group the fingers as one mitten when they move together, and split off only the fingers that separate. *Proko/Clip Studio (research16); Proko expressive hands: "group fingers... into single shapes or hooks".* **Code:** a hand is `palm + thumb + list[group]`, where a group is a set of fingers sharing one curl. Draw a group as one hook polygon.
12. **Wrist.** Wrist width is twice its thickness and it narrows where it meets the arm. *Bridgman.* Exaggerate the palm-to-wrist step-down in cartoon. *Proko cartoon.* **Code:** wrist = ellipse with `w = 2*t`, and `w ≈ 0.8*palm_w` (my estimate).

### 2. Grips: taxonomy and measured curls
13. **Pick the grip from opposition type.** Feix (Section II-B), following Iberall:
    - **Palm opposition:** force is perpendicular to the palm, so the object is pressed into the palm (hammer, large screwdriver).
    - **Pad opposition:** force is parallel to the palm, between the thumb pad and the finger pads (needle, small ball).
    - **Side opposition:** force is across the palm, as with a key between the thumb and the side of the index.
    - **Thumb:** "abducted" means it opposes the fingertips; "adducted" means it presses on the side of the fingers or moves out of the way (Fig. 3).
    - **Code:** `grip = pick(opposition, size)`, which decides where the object's centre sits: in the palm, between the fingertips, or at the index side.
14. **Frequent grasps.** In 7.45 h per subject of housekeepers and machinists (Feix Table I), the most frequent were medium wrap #3 (12.7%), lateral tripod #25 (10.4%), lateral #16 (8.9%), tripod #14 (8.4%), precision disk #12 (7.1%), prismatic-2-finger #8 (6.4%) and power sphere #11 (6.3%). Most grasped objects weighed under 500 g and needed an aperture of 5 cm or less. **Code:** implement these 7 plus fist and rest first; Feix's 17 merged grasps cover 75.8% of observed frequency.
15. **Measured cylinder curls.** These are means across the 4 fingers, CT study PMC6339738 Table 2:
    - 10 mm: MCP 64-77, PIP 93-111, DIP 48-66.
    - 60 mm: MCP 35-46, PIP 33-49, DIP 27-35.
    - 120 mm: MCP 13-32, PIP 15-26, DIP 12-20.
    - All joints flex more as diameter shrinks. The little finger's PIP flexes least (15-93), and at 120 mm the index MCP is highest (32).
    - **Code:** `curl(d_mm)` = interpolate this table by object diameter relative to hand size (`d_mm/190 ≈ d/hand_L`, using about 190 mm hand length, my estimate).
16. **Hook grasps are excluded by Feix, and are still valid.** Hook and flat-hand grasps are "gravity-dependent", so Feix leaves them out of the taxonomy (Section III-A). They are still real poses for bags and mug handles. **Code:** hook = MCP about 0-20, PIP about 90, DIP about 60 (my estimate), thumb relaxed and adducted, object hanging below the PIP row.
17. **Functional average.** Over 11 daily tasks, functional postures averaged MCP 61, PIP 60 and DIP 39. *Hume 1990 (snippet).* **Code:** use this as the default "holding something" curl when the object is unknown.

**Grip table** (curl in degrees, MCP/PIP/DIP; values are CT data where cited, otherwise my estimate)

| Grip (Feix #) | Objects / verbs | Finger curl MCP/PIP/DIP | Thumb | Object vs palm |
|---|---|---|---|---|
| Large diameter #1 | big jar, bottle body, mug body (big hands) | ~25/22/15 (CT 120mm) | abducted, wraps opposite the fingers | pressed against palm; fingers cover about half the circumference (est.) |
| Medium wrap #3 | mug body, bottle, can, bat | ~42/45/31 (CT 60mm) | abducted, tip near index/middle middle phalanx | axis across the palm, diagonal from index MCP to heel of hand (est.) |
| Small diameter #2 / light tool #5 | hammer, broom, sword, umbrella, rope | ~70/103/59 (CT 10mm) | #2 wraps over the fingers; #5 lies along the handle (adducted) | handle diagonal across the palm; its ends stick out both sides |
| Hook (not in Feix) | mug handle (1-2 fingers), bag strap | 10/90/60 (est.) | relaxed, may rest on top of the handle (est.) | handle in the PIP crease; the rest of the hand hangs or curls free |
| Power sphere #11 | ball, apple, orange | ~40/40/25, fingers spread 10-15 deg each (est.) | abducted, opposite the ring finger (est.) | ball sits in the cupped palm; fingertips past its equator |
| Precision sphere/disk #13/#12 | lid, jar cap, cookie, cup rim from above | ~30/30/15 (est.) | abducted, pad to pads | object below the fingertip ring, clear of the palm |
| Palmar/tip pinch #9/#24 | coin, needle, card, flower stem | index ~45/60/20 (est.); others relaxed or curled | abducted, pad-to-pad or tip-to-tip | object between thumb and index tips, outside the palm |
| Tripod #14 / writing #20 | pen, pencil, brush, chopstick | index, middle forward; ring barely touches; pinky away (Clip Studio 6941) | small sliver visible from the side | pen crosses the web between thumb and index, tip below the index tip |
| Lateral #16 | key, card, ticket | index curled ~60/80/40 (est.) | adducted, pad on the side of the index middle phalanx | flat object pinched at the index side, sticking out |
| Index extension #17 (fig) | knife, phone poke, paint scraper | index straight; others small-diameter curl | wraps | handle in the palm, index lies along the top |
| Phone (est.) | phone read/type | four fingers on the back ~30/40/20 (est.) | over the screen, bent ~30 at IP (est.) | phone on the fingers, palm partly behind it |
| Fist (no object) | punch, anger, hold rope | MCP ~90, PIP ~100, DIP ~60 (est., within rule 7 clamps) | across the index/middle middle phalanges at about 45 deg (Proko) | none; top knuckles arc, bottom straight when squeezed |

18. **The hand goes in front of the object (occlusion).** This fixes "two mugs, no hands". In palm-opposition grips the fingers wrap the visible side of the object, so they must be drawn after it. Only the palm and thumb base sit behind. Clip Studio 6941 draws the pen on its own layer and masks it where the hand covers it. **Code:** render order: palm/back → object → fingers on the viewer side → thumb if on the viewer side. Do not draw an object for a grip verb until a hand anchor exists, and never draw a second copy of the object for the second hand.
19. **Two hands, one mug (my construction from rules 13, 15, 18).** Use one mug. Both hands use medium wrap #3 on the body, palms on the left and right sides, with fingers from each hand meeting or overlapping at the front. Thumbs rest on the side near the rim or one hooks the handle. Wrists are below the mug, elbows in. **Code:** `obj = mug(c)`; for side in (-1, 1): `hand(palm_center = c + side*(r + palm_t/2), facing = -side, grip = medium_wrap(d = 2r))`; fingertips stop at x ≈ c.x, and the left and right hands are interleaved in z.
20. **Hand holding another hand.** For clasped hands, both are hook/medium-wrap around the other's palm edge, with interlaced fingers alternating (my estimate). Handshake: palm opposition with the partner's palm as the object (my estimate). Loomis lists "clasp the hands" as a stock gesture. **Code:** interlaced = alternate fingers from hands A and B along one knuckle arc.
21. **Small cups: show one or two fingers on the handle.** "Tuck the rest away." *drawingforall (snippet).* **Code:** for handle grips, draw index (+middle) through the handle and fold the other fingers as one group under it.
22. **Weapon grip follows weight.** A broadsword takes two hands; a light curved blade takes one. *Slynyrd PB9.* **Code:** `n_hands = 2 if obj.mass_class >= heavy else 1`; for two hands, the hands are stacked on the handle with no gap (my estimate).

### 3. Poses without objects
23. **Relaxed curl cascade.** At rest, flexion increases from index to little (snippet, eatonhand and 2020 normative study). Resting values: MCP 45-75, PIP about 10, DIP 0-10, wrist slightly extended (textbook, snippet); Lee and Jung put the wrist at about 16 deg extension (snippet). **Code:** `rest_curl[i] = base + i*step` for i = index..little, with base about 20 and step about 12 at the PIP (my estimate). The thumb lies relaxed along the index side.
24. **Pointing.** The index is fully extended and the rest are a fist group (#17-like); the thumb either rests on the middle finger or sticks up (my estimate). Sharp pointing reads as confrontation. *Proko expressive hands.* **Code:** groups = [index: 0 curl], [middle..little: fist], thumb on the middle middle phalanx.
25. **Open palm, stop, wave.** All curls 0-10, fingers spread with jitter, and the palm toward the viewer (my estimate). Don't raise hands above the chest without reason; it reads as alarming. *Proko expressive hands.* **Code:** wave = open palm at shoulder height or above, with motion arcs.
26. **Hands on hips, in pockets, at the face.** Loomis's stock gestures are hands on hips, fingering beads, fixing hair, clasped hands and one hand to the face; "any sort of gesture is a relief from hands hanging motionless". *Loomis, ch. on standing poses.* **Code:**
    - **On hips (my estimate):** wrist bent so the back of the hand faces out, fingers forward on the hip, thumb back, elbow out.
    - **In pockets (my estimate):** hide everything past the knuckles and show only the thumb or the wrist line at the pocket.
    - **Steepled fingertips:** a triangle. Proko reads it as wisdom.

### 4. Which view to draw
27. **Side and 3/4 back views for grips; palm views for open gestures.** The side view has "no foreshortening on the fingers" and is the easiest pen grip (*Clip Studio 6941*). In a front fist only the front plane shows and the fingers converge (*Proko fist*). Fingers look longer from the back (rule 9). One or two fingers are enough to show the direction a hand points (*Clip Studio 8225, snippet*). **Code:** for grip verbs, choose a camera azimuth that puts the object's axis across the view and the back of the hand toward the viewer. For wave and stop, show the palm. Avoid end-on fingers below LOD row E.
28. **Silhouette first.** Start from the hand's envelope and float it clear of the body. *Proko expressive hands; Clip Studio 11070 (snippet).* **Code:** reject a pose if more than 50% of the hand's silhouette lies inside the torso silhouette (my estimate). Move the hand outward or switch view.

### 5. Style variants
29. **Cartoon (Mickey) glove.**
    - Three fingers + thumb, because Disney "chopped a finger". Fingers and palm about 1:1. Palm is a circle; fingers are puffy sausages from a split mitten.
    - Thumb is thin along the shaft, fat at the end, and asymmetric. Two "hand butts" on the palm. Three lines on the back. Cuff at the wrist on a rubber-hose arm. Head and hands enlarged.
    - *Proko cartoon hands.*
    - **Code:** `palm = circle(r)`, `fingers = 3 capsules len=2r`, `cuff = ring at wrist`, `scale_hands = 1.3-1.5` (my estimate).
30. **General cartoon.** Exaggerate: palm a tapered square, fingers skinny at the base and fat at the tips, wide knuckles, a strong step-down at the wrist (*Proko*). Four fingers are allowed "for dynamism"; offset the little finger unevenly (*Tuts+*). The fist reads with three visible fingers (*Tuts+*). **Code:** finger capsule radius from 0.8r at the base to 1.2r at the tip.
31. **Comic and anime.** Close to real proportions, with little exaggeration. Simplify like a mannequin hand. Flat colour silhouettes with optional rim light. Nails optional; add them only where they help perspective (*Proko cartoon; Clip Studio 11070, snippet*). Chibi hands can be plain circles (*research16*). **Code:** realistic geometry with no creases, flat fill, and an outline.
32. **Realistic and painted media.** Use curves, not straight lines; a squeeze gathers creases and bulges the pads. *Richmond.* Pads spread sideways when squeezing. *Proko fist.* **Code:** in grips, widen the finger capsules by about 10% at the contact (my estimate).

### 6. Pixel hands
33. **Replace the hand with a glyph; don't shrink it.** Skip most fingers, separate fingers by a gap or by colour, draw hands "a little larger", and fit the hand shape to the pose. A small sprite's hand is about 10x10 px. *note.com (visible part).* A 2 px hand reads better than a 5 px hand with drawn fingers at 16x16. *baguette.art (snippet).* **Code:** hand drawing switches by on-screen hand length `h` (table below), never by downsampling geometry.
34. **Held objects read by contrast, not by fingers.** At 1-4 px the grip is shown by the object's pixels crossing over the skin pixel(s) and its ends sticking out on both sides (my estimate from rule 18). Weapons are separate layers aligned to the hand. *itch.io / RPG Maker (snippet).* **Code:** draw the object, then redraw 1 skin pixel on top at the near side of the handle.

**Hand-size LOD table** (h = on-screen hand length; my estimate except where noted)

| h (px) | Draw | Grip rendering |
|---|---|---|
| 1 | one skin pixel at the arm end (research16 row A-B) | object pixel adjacent; the object carries the read |
| 2 | 2 px skin block (1x2 along the arm) | object passes between or over the 2 px; mug = 2x2 object touching the hand block |
| 3 | 2x2 mitt + 1 px thumb nub on the index side | object overlaps the mitt; the thumb pixel sits on the viewer side of the object |
| 4 | 3x3 mitt with a 1 px darker crease separating the finger group from the palm, + thumb pixel | two hands on a mug: two 3x3 mitts on the mug sides, finger crease facing the mug |
| 6 | palm block + 4-finger mitten (top edge stepped to show the arc), separate 2 px thumb | finger band in front of the object, 1 px outline only on the outer edge |
| 8 | palm + 2-3 finger groups split by 1 px colour lines, thumb 2-3 px with a bend | individual curl visible: 1-2 px segments, knuckle row darker |
| 12+ | full construction (sections 1-2) with selective outline, AA inside only (research16) | full grip table |

### 7. Feet and shoes
35. **Foot proportions.** The foot fits 3 blocks: height ≈ width, length ≈ 3x. *Proko feet.* The foot is about head length (Dummies, snippet). **Code:** `foot_L = head_L`, `foot_w = foot_h = foot_L/3`. Shoes add about 10% (my estimate).
36. **Wedge, with a high inner side.** The inner side is higher, with an arch "cave". The outer side is flat on the ground and shorter. The inner ankle bone is higher than the outer. *Bridgman, The Foot; Proko feet.* **Code:** foot = wedge, tall at the ankle, thin at the toes, with the inner edge raised; the ankle knob is higher on the inner side.
37. **Toes.** The toes attach along a curve "going up and forward". The big toe is a large wedge; the pinky toe is round. *Proko.* **Code:** the toe line slants back from big toe to pinky; the big toe is a separate wedge and the other toes are one group (mitten logic).
38. **Planting.** The foot "tends to keep itself flat with the ground"; the outer heel side strikes first, then settles inward. *Bridgman.* Weight goes heel → lateral arch → ball → big toe last. *Proko.* The supporting heel sits behind the head's plumb line for motion. *Loomis.* **Code:** the standing sole is clamped flat to the ground plane. In a walk, the back foot is on its ball with the heel up, and the front foot lands heel-first with the toes up.

### Top 10 by visible impact at small sizes
1. **Occlusion order (rule 18).** Object first, then fingers on top; never spawn a second object per hand. This fixes "two mugs, no hands".
2. **Glyph LOD by hand size (table, rule 33).** Draw a 1-8 px hand as a mitt glyph with a thumb nub, not shrunk geometry.
3. **Hands slightly enlarged (note.com; Proko cartoon).** Scale hands 1.2-1.5x in pixel and cartoon styles so they survive downsampling.
4. **Grip picked by object size (rules 13-15).** Interpolate the CT curl table by diameter, so a mug body gets an open wrap (about 40 deg) and a handle gets a tight one (about 100 deg PIP).
5. **Two-hand mug template (rule 19).** One object with palms on its sides, fingers meeting at the front and thumbs high.
6. **View choice (rule 27).** Back-of-hand 3/4 view with the object axis across the view for grips; palm view only for open gestures.
7. **Thumb as a separate wedge at a radial pivot (rules 1, 5, 6).** One pivot drives every knuckle arc, and the thumb tip reaches the index PIP.
8. **Relaxed cascade and finger jitter (rules 10, 23).** Kills the "stick hand" with parallel identical fingers.
9. **Silhouette clear of the torso (rule 28).** A hand inside the body outline vanishes at small sizes.
10. **Feet as flat-planted wedges with toes pointing out (rules 36-38).** Cheap, and it fixes floating or stubby feet.
