<!-- wave 17 research (web, 2026-12-01) -->

# Faces and heads: codeable rules for realistic, cartoon, anime, chibi and pixel styles

This file builds on docs/research16/hands_faces_pixel.md (pixel face LOD table, CMU cartoon-emotion study, friendly-neutral default) and does not repeat it. All rules are for pure-code generation. Any number not taken from a source is marked "my estimate".

## What I read

- **Read in full (primary sources):**
  - Loomis, *Drawing the Head and Hands* (1956), archive.org djvu text (andrew-loomis-drawing-the-head-hands). I read Plates 1-3, the proportions chapter, the muscles and expression text (Plates 27-28), the aging text (Plate 31), the female head (Plate 40) and the baby head (Plates 51-53). The plates themselves are images, so I only have their captions.
  - Preston Blair, *Cartoon Animation* (revised edition), archive.org djvu text: head construction, flexible features, squash and stretch, cute, goofy and pugnacious types, and the "four factors" of expression. The OCR of the diagrams is partly garbled.
  - Disney Research, "Designing Animated Characters for Children of Different Ages" (PDF, measured study).
- **Read in full (tutorial pages):**
  - Tuts+ "Human Anatomy Fundamentals: Basics of the Face" (cms-20417) and "Mastering Facial Expressions" (cms-21140).
  - finearttutorials "The Reilly Abstraction".
  - Wikipedia "Facial Action Coding System" and "Manga iconography".
  - Clip Studio Tips 7360 (chibi), 6516 (eye shapes), 7031 (ages) and 1597 (male characters), plus clipstudio.net 160355 (angry faces).
  - AnimeOutline pages on eyes-by-personality and male/female hair.
  - johnkstuff "Disney principles: appeal 1".
  - Tuts+ pixel portrait (cms-26436).
- **Text only, images not seen:** Slynyrd Pixelblog 29 "Anime Faces and Hair". It gives no pixel numbers in its text; they live in GIFs I could not view.
- **Could not access:**
  - **Faigin**, *The Artist's Complete Guide to Facial Expression*. It is an archive.org lending-only item, its text was refused, and no detailed online summary exists. The Faigin-style emotion breakdowns below come from Tuts+ cms-21140, which is organised the same way (six families with graded intensity), plus FACS.
  - **The PMC FACS-rules table** (it hit a bot check).
  - **Proko and Open.edu Asaro-planes pages.** Their text names only the nose's 5 planes; the rest is in images or behind a paywall.
  - **photonstorm 16x16** (expired certificate).
- **Deliberately skipped:** archive.org uploads of the in-print "How to Draw Manga" volumes, which are probably unauthorised copies. The anime rules come from tutorial sites instead.

## A. Realistic construction

1. **Ball plus plane.** The cranium is a ball with a thin slice cut off each side. The ball's equator is the brow line, and a meridian is the face midline. The hairline is halfway from the brow line to the top of the ball. Below the brow, mark the nose bottom and then the chin, each one brow-to-hairline unit apart. The jaw attaches about halfway around the ball on each side. The ear sits on the side plane, between the brow line and the nose line.
   - Source: Loomis, Plate 1.
   - Code: `unit = r*0.5`. Then `brow_y = cy`, `hair_y = cy - unit`, `nose_y = cy + unit`, `chin_y = cy + 2*unit`. Side planes are discs at `x = ±0.8r` (my estimate). The jaw polygon runs from the side-plane centre to the chin.
2. **The cross sets the pose.** The point where the brow line crosses the midline (the "cross") fixes how the face plane is oriented. Every feature lies on lines that rotate with it: "When the brows tip, the nose tips: in fact, everything in the face tips."
   - Source: Loomis, Plate 2 and p.~52.
   - Code: place all features in a head-local frame `(u, v)` on the sphere/plane, then apply one rotation `R(yaw, pitch, roll)`. Never offset a feature in screen space.
3. **Unit box.** A front view fits a box 3 units wide by 3.5 deep. A side view fits a 3.5 x 3.5 square. The eye line is at the halfway point of the whole head.
   - Source: Loomis, proportions chapter.
   - Code: `head_w/head_h = 3/3.5 ≈ 0.857` front, `1.0` profile. Use `eye_y = top + 0.5*H` for adults and teens (Loomis, Plate 51).
4. **Width in fifths.** Head width is about 5 eye widths, with one eye width between the eyes. Reilly puts it the same way: split the brow line into fifths, where the 2nd and 4th fifths are the eyes and the 3rd is the nose width.
   - Sources: Tuts+ cms-20417; finearttutorials Reilly.
   - Code: `ew = W/5`. Eye centres at `cx ± ew`, and nose wings at `cx ± ew/2`.
5. **Lower face in fifths.** Split the eye-line-to-chin distance into 5 units. The nose base is 2 units down, the mouth slit 3 units down, and the chin-to-lower-lip distance is about one eye length.
   - Source: Tuts+ cms-20417.
   - Code: `nose_y = eye_y + 0.4*(chin - eye_y)`, `mouth_y = eye_y + 0.6*(chin - eye_y)`.
6. **Reilly rhythms (the lines to draw for a painted or inked style).** Draw these curves:
   - an upper-lid arc whose peak is 2/3 to 3/4 of the way from the eye line to the brow line;
   - a muzzle oval from just above the nose line to the top of the chin, meeting the mouth line at the mouth corners;
   - a chin oval overlapping the muzzle;
   - cheekbone arcs from the ear at brow level down toward the mouth corners.
   - Source: finearttutorials Reilly, steps 7-15.
   - Code: emit these as Bezier strokes in the media/ink renderer. They are the "form lines" that make an inked head look built rather than traced.
7. **Planes for shading (Asaro).** Only the nose's 5 planes are stated in text I could read: front, two sides, top, bottom. The full Asaro plane map was image-only.
   - Source: open.edu "Planes of the head". The Bucci brow note says the brow is "just a few planes" that give the head its box-like structure.
   - Code (my estimate): for SDF heads, quantise normals into about 8 bins (forehead front, temple side, brow underside, socket, cheek front, cheek side, muzzle, chin underside). Then shade per bin so the head reads planar in pixel and ink styles.
8. **Eye shape.** Two arcs make an almond. The outer corner may be higher than the inner corner but never lower. The inner end is rounder and the outer end tapers. At rest the iris is partly hidden by the upper lid and touches the lower lid only when looking down or narrowing. The brow follows the lid curve, with its mass toward the inner end.
   - Source: Tuts+ cms-20417.
   - Code: `assert outer_corner_y <= inner_corner_y` (with y pointing down). Iris centre at `lid_mid + 0.1*eye_h` so the upper lid clips its top (my estimate).
9. **Mouth.** The slit is the longest and darkest line. The upper lip is thinner and has its outline drawn finer than the lower lip. The lower lip is always a smooth curve, marked with at least a dash. In profile the slit dips before rising to the corner and "never slants straight up."
   - Source: Tuts+ cms-20417.
   - Code: `stroke_w(slit) > stroke_w(lower) > stroke_w(upper)`. The lower lip is a short shading dash below the slit.

## B. Turns and tilts

10. **Tilt by curving the feature lines.** When the head looks down, all feature lines curve upward, the ears move up, the nose can overlap the mouth, the upper lid covers more of the eye, and the upper lip nearly vanishes. When it looks up, the lines curve downward, the ears move down, both nostrils show, the full upper lip shows, and the lower lid curves down.
    - Source: Tuts+ cms-20417.
    - Code: this falls out of rule 2 if features live on the sphere. In 2D, give each horizontal guide a sag of `-k*sin(pitch)` (positive pitch is looking down).
11. **Three-quarter view.** The nose sits at about the three-quarter point. The far bridge line becomes "almost essential". The septum hides the far nostril. The cheek curve partly hides the far eye and nostril.
    - Source: Tuts+ cms-20417; the "nose at the three-quarter point" note comes from a search snippet of the Safari "Three-Quarter View" chapter.
    - Code: compress the far eye by `cos(yaw + 30°)` (my estimate), clip far features against the cheek silhouette, and draw the nose bridge on the far side.
12. **Profile.** The eye becomes an arrowhead, the brow a comma shape, and the lips an arrowhead with a flatter, more diagonal upper lip. The ear sits just behind the vertical centre line, between the upper eyelid and the nose base.
    - Source: Tuts+ cms-20417.
    - Code: give each feature its own profile glyph. Do not just squash the front glyph.

## C. Age, sex and variety

13. **Baby.** The face below the brows takes about 1/4 of the head, so the eyes sit below the halfway point. Use quarter divisions: nose, mouth corners and chin fall near the quarter lines. The iris is adult-sized and never grows, so baby eyes look "large and buttony", with less white showing because the lid opening is smaller. Other cues:
    - eyes wide apart ("eyes set too close together are unpleasant in a baby face");
    - upturned nose;
    - longer upper lip that peaks sharply and is "more pursed";
    - receding chin;
    - brows light or nearly transparent;
    - ears set low and round.
    - Source: Loomis, Plates 51-53.
    - Code: `age<2 → eye_y = top + 0.62*H` (my estimate from "face = 1/4 of head"), `iris_r` fixed in absolute size, `lid_open *= 0.8`, `eye_gap ≥ 1.1*ew`, brow alpha 0.3.
14. **Age changes the eye height.** The eye line moves up as the face lengthens, and reaches the middle line in teenagers. Loomis: "the setting of the eyes in relation to the middle line across the face is the direct way to establish the age of a child."
    - Source: Loomis, Plate 51.
    - Code: `eye_y_frac = lerp(0.62, 0.5, clamp(age/14, 0, 1))` (endpoints: my estimate from Loomis's quarters).
15. **Elderly.** The cheekbones, jaw corners and chin bone show more, and the nose and ear cartilage get larger. Flesh sags at the sides of the chin and jaw. Other cues:
    - pouches under the eyes and deeper crow's-feet;
    - thinner lips pulled inward, so the mouth reads as a straighter line;
    - lines running from the mouth corners down around the chin;
    - upper lids droop and the brows "drop inward toward the bridge";
    - the hairline recedes.
    - Loomis also says "the more wrinkles you eliminate, the better".
    - Sources: Loomis, Plate 31; Clip Studio 7031 agrees (droopy outer corners, bulbous nose, thinner lips, don't overdo wrinkles).
    - Code: an `age>60` preset: `ear*=1.15, nose*=1.15` (my estimate), lip thickness × 0.6, a lid-droop polygon, two nasolabial strokes, at most 2 forehead lines. Note the warning: inward-dropping brows push the face toward the anger cue, so keep the brow inner ends level.
16. **Sex.** Overall head proportions vary "only slightly". The woman's head has lighter bone and muscle, brows "a little higher above the eyes", a smaller mouth with fuller lips, slightly larger eyes, and no stressed jaw or cheek muscles. Roundness reads female and angularity reads male. Clip Studio adds thicker, straighter brows and a thicker neck for men.
    - Sources: Loomis, Plate 40 and p.~74; Clip Studio 1597.
    - Code: a `masc ∈ [0,1]` parameter that sets jaw corner radius, `brow_gap = lerp(0.6, 0.4, masc)*ew` (my estimate), brow thickness, mouth width × `lerp(0.9, 1, masc)`, lip height × `lerp(1.2, 1, masc)`, neck width.
17. **Variety ("not every face the same").** Blair builds the cranium as a ball, oval or pear, and places the eye guideline on the centre, upper or lower part of that mass. His archetypes:
    - **Pugnacious:** small cranium, huge chin, heavy brows, close-set eyes, protruding lower lip.
    - **Goofy:** small head, droopy half-awake eyes, big nose, oversized teeth, no chin.
    - **Cute:** high forehead, low wide-set large eyes, small nose and mouth.
    - Source: Blair, pp.24, 32, 42-47.
    - Code: a per-character seed draws `cranium ∈ {ball, oval, pear}`, `eyeline_frac`, `jaw_w`, `chin_w`, `chin_protrusion`, `eye_gap`, `nose_len`, `lip_h`, then clamps them to the archetype's range. Hash the prompt's name so the same character always gets the same face.

## D. Expressions

18. **Mouth and brow carry expression.** Loomis: "The basis of most expressions is usually in the mouth." Blair: every expression is built from 4 factors (brows, eyes, lids, mouth/cheek), and the eye oval itself changes little. Tuts+: get the eyes first; small brow changes flip the emotion; each brow has a head and a curve that move semi-independently.
    - Sources: Loomis p.~52; Blair p.~121; Tuts+ cms-21140.
    - Code: model a brow as 2 control points (head, tail) plus arc height. An expression is a dict over {brow_head_dy, brow_tail_dy, brow_squeeze_dx, upper_lid, lower_lid, pupil_scale, mouth_w, mouth_open, corner_dy, upper_lip_raise, teeth, extras}.
19. **FACS recipes.**

    | Emotion | Action units |
    |---|---|
    | Happiness | 6+12 |
    | Sadness | 1+4+15 |
    | Surprise | 1+2+5B+26 |
    | Fear | 1+2+4+5+7+20+26 |
    | Anger | 4+5+7+23 |
    | Disgust | 9+15+17 |
    | Contempt | R12A+R14A (one side only) |

    What each unit does:
    - Brows: AU1 raises the inner brow, AU2 the outer brow, AU4 lowers the brows and pulls them together.
    - Eyes: AU5 raises the upper lid, AU6 raises the cheek, AU7 tightens the lid.
    - Nose and lips: AU9 wrinkles the nose, AU10 raises the upper lip, AU12 pulls the lip corner up and out, AU14 dimples, AU15 pulls the corner down, AU17 raises the chin, AU20 stretches the lips sideways, AU23 tightens the lips, AU24 presses them.
    - Jaw: AU25 parts the lips, AU26 drops the jaw, AU27 stretches the mouth.
    - Source: Wikipedia FACS (EMFACS table).
    - Code: write each AU as a delta on the rule-18 dict and build each emotion as the sum of its AUs with intensity 0-1. Contempt is the first asymmetric recipe (apply it to the right side only).
20. **Anger (the missing one).** Recipe:
    - Brows low and knotted, inner heads pulled down and together, with vertical furrows between them (AU4).
    - A fixed hard stare: the upper lid is raised against the lowered brow (AU5) and the lower lid is tensed upward (AU7), so the eye becomes a flattened slit with a straight lower edge.
    - Nostrils flare. Lips pressed into a line with hard downward corners (AU23/24).
    - Escalation:
      - Fury: the mouth opens to yell, the upper lip snarls up at the corners (AU10), the lower canines show, and lines cross the nose.
      - Rage: wide eyes with pinprick pupils, brows both knotted and arched, more teeth, and temple veins.
    - Sources: Tuts+ cms-21140; FACS; clipstudio.net 160355 (brows and upper lip move first; sharper features mean more anger; asymmetry reads as loss of control).
    - Code: `brow_head_dy=+0.35ew` (down), `brow_tail_dy=-0.1ew`, `brow_squeeze_dx=0.25ew`, `upper_lid=0.85` open, `lower_lid` flat at `+0.3` raised, `mouth_open=0`, `corner_dy=+0.1` (down), plus 1-2 vertical glabella strokes. All values are my estimates; tune against the CMU warning that any raised corner reads as a grin.
21. **Shouting.** The head tilts forward, the brows are at their lowest and shade the eyes, the mouth opens, and the snarl pushes the lower lip up.
    - Source: Tuts+ cms-21140 (Furious).
    - Code: an angry brow/lid setup plus a mouth that is a wide rounded rectangle (`w = 1.2*mouth_w`, `h = 0.8*w`, my estimate) with an upper teeth band, the tongue as a dark lower fill, and `pitch += 8°`.
22. **Laughing.** On the burst of laughter: eyes shut or relaxed, brows high and rounded, nostrils flared, upper lip nearly flat, lower lip in a generous curve, teeth and tongue showing. In sustained laughter the brows knot and the eyes squeeze. In a real smile the lower lids contract and the eyes crinkle; a polite smile has no lower-lid change.
    - Sources: Tuts+ cms-21140; Loomis p.~45 (the cheek bulge causes the crease under the eye and the crow's-feet).
    - Code: the laugh mouth is a D shape (flat top, round bottom), the eyes are `^` arcs, and from 48 px up add a 1 px lower-lid crease.
23. **Crying.** Eyes shut or nearly shut, brows puckered down while the lower lids push up, horizontal forehead creases, tears from both eyes, flared nostrils, a trembling lower lip and a flushed face. Sadness without crying: inner brow heads up and together, upper lids slanting down, mouth curving down.
    - Source: Tuts+ cms-21140. The CMU study found tears are the strongest sad cue (research16).
    - Code: a `sad` preset with tear streams from the inner lower lid, plus `cry = sad` with lids closed, a wavy mouth, and a cheek blush overlay.
24. **Surprise vs fear.** Surprise: rounded wide eyes with an almost free iris, raised brows and a slightly open mouth. Shock: widest eyes, slack jaw, narrow mouth, no teeth. Fear: wide eyes with contracted pupils, inner brow heads raised and knotted, and lips stretched sideways (AU20) or a tight mouth.
    - Source: Tuts+ cms-21140.
    - Code: the difference is the brow head. Surprise has `brow_head_dy = brow_tail_dy` (raised evenly). Fear has the head raised more than the tail and squeezed inward. Fear's mouth is a wide flat oval; surprise's is a round "O".
25. **Disgust and contempt.** Disgust: knotted brows, narrowed eyes, a wrinkled nose with the nostrils pulled high, deep nose-wing lines, and the lower lip turned out and pushed up. Sneer and contempt: head back, nostrils up, the lip curled on one side or both, eyes narrowed. Sceptical: one brow raised.
    - Source: Tuts+ cms-21140.
    - Code: disgust is the first preset that needs nose wrinkle strokes. Contempt and sceptical need `asym=True`, with the corner pulled 0.15ew up and out on the right side only (my estimate).
26. **Pupils and highlights.** Dilated pupils never go with alert or wide eyes, except in terror. Contracted pupils never go with sleepy eyes. Light irises make eyes look wider. No highlight reads as moody or scary.
    - Sources: Tuts+ cms-21140; Clip Studio 6516.
    - Code: `pupil_scale` is coupled to `upper_lid`. Wide eyes force `pupil ≤ 0.6`, and `highlight=False` only for the sinister, dead or blank presets.

### Per-emotion parameter table

Units are in eye widths (ew). Positive dy means down. Lid values are the fraction open. All magnitudes are my estimate; the directions are sourced.

| emotion | brow head dy | brow tail dy | squeeze | upper lid | lower lid | mouth | corners | extras |
|---|---|---|---|---|---|---|---|---|
| neutral-friendly | -0.05 | 0 | 0 | 0.85 | 0 | closed, w=1.0 | -0.05 (up) | catchlight |
| joy/laugh | -0.15 | -0.1 | 0 | 0.3 or ^ arcs | +0.3 (crinkle) | D-shape open | -0.2 | teeth, cheek blush |
| sad | -0.25 | +0.1 | 0.1 | 0.6 | 0 | closed arch | +0.15 | tears, head down |
| anger | +0.35 | -0.1 | 0.25 | 0.85 hard | +0.3 flat | pressed line | +0.1 | glabella lines, flared nostrils |
| shout/fury | +0.45 | -0.05 | 0.3 | 0.9 | +0.3 | open rectangle | snarl | teeth both rows, anger vein (manga) |
| surprise | -0.4 | -0.4 | 0 | 1.0 | 0 | round O | 0 | free iris |
| fear | -0.35 | -0.1 | 0.2 | 1.0 | +0.1 | wide flat oval | +0.05 | small pupils, sweat drop |
| disgust | +0.2 | 0 | 0.2 | 0.6 | +0.2 | lower lip out | +0.1 | nose wrinkle lines |
| contempt | 0 / -0.15 one side | 0 | 0 | 0.7 | 0 | closed | one side up | asymmetric |
| crying | +0.1 pucker | +0.1 | 0.15 | 0.1 | +0.4 | wavy open | +0.15 | tear streams, flush |

## E. Cartoon (Blair, Disney)

27. **Fixed and flexible features.** The cranium, the eye sockets, the base of the ears and the nose stay fixed. The mouth and cheek masses, brows, ears and eyes (inside their sockets) flex. To strengthen an expression, squash or stretch the head: the eye oval changes little, while the mouth area varies a lot.
    - Source: Blair, pp.32 and 37.
    - Code: apply `squash ∈ [0.8, 1.25]` only to the region below the nose line, with the eye region kept within ±5% (my estimate).
28. **Cute formula.** Baby proportions: a large head with a high forehead, eyes "placed low on the head" and "large and wide-set", small nose and mouth, no neck. A cute bear is 3 heads tall; a pugnacious one is 5-6.
    - Source: Blair, pp.24 and 42.
    - Code: the `cute` style sets `eye_y = 0.58H` (my estimate), `ew = W/4` (my estimate), and `neck = 0`.
29. **Appeal means simple, built, and well spaced.** "A drawing that is complicated or hard to read lacks appeal." Big heads and eyes help only on top of sound construction. "The spaces between your design elements have to be just right."
    - Source: johnkstuff, "Disney principles: appeal".
    - Code: reject a layout if any two features are closer than `0.25ew` or overlap, unless overlap is intended (my estimate).
30. **Measured trend (Disney Research).** Characters made for younger audiences have:
    - a larger head-to-height ratio (r = -0.724);
    - larger eye height relative to head height (r = -0.672);
    - rounder eyes, measured as width/height (r = 0.859).
    - Eye spacing showed no significant trend (r = -0.31, p = 0.20). Children themselves rejected heads enlarged 1.4x (15/60 picks) and showed no preference for 1.5x eyes.
    - Source: Disney Research paper.
    - Code: `cuteness` drives head ratio, eye height and roundness together. Don't push head scale beyond the style's model, because over-enlarging was actively disliked.
31. **Asymmetry is allowed.** Many expressions are not symmetrical, and asymmetry adds dramatic effect.
    - Source: Blair, p.~121.
    - Code: after mirroring the base face (research16 rule), apply expression deltas per side.

## F. Anime, manga and chibi

32. **Anime face.** Eyes at the middle of the head, one eye apart and one eye from the face edge in front view. The nose is nearly absent from the front: a small L mark, or omitted on front-facing female characters, but more prominent in profile. A small pouty mouth that is a single line by default.
    - Sources: Clip Studio search snippets; Slynyrd PB29 text; Wikipedia "Manga iconography".
    - Code: `nose = L(1 short stroke)` or none; `mouth_w = 0.6ew` (my estimate).
33. **Eyes by type.**
    - Friendly: big eyes with the lower lid slightly raised.
    - Serious: vertically narrower, with lids and brows lowered toward the centre.
    - Scared or crazy: wide, with small iris and pupil and white space around them.
    - Blank: no pupil and no highlight.
    - Villain: serious squint plus small iris plus little inner detail.
    - Tsurime (raised outer corners) reads assertive; tareme (dropped outer corners) reads gentle.
    - Lashes: longer means more feminine, shorter more masculine. Downward-pointing lashes mean anger or sadness; upward means innocent or surprised.
    - Sources: AnimeOutline; Clip Studio 6516; TV Tropes and Japanese-with-anime snippets for tsurime/tareme.
    - Code: `eye_type` presets set {corner_tilt ±12° (my estimate), lid_flatness, iris_scale, highlight_count, lash_len}.
34. **Highlights.** Large eyes get exaggerated highlights and corner glints "regardless of lighting". Dead or possessed eyes are darker with no highlight. Hair-covered eyes are still outlined so they remain visible.
    - Source: Wikipedia "Manga iconography".
    - Code: 1 large plus 1 small highlight, both on the same side as the light (research16 catchlight rule). Always draw the eyes over the bangs layer.
35. **Expression symbols (manpu).**
    - Anger: a cross-popping vein, a hollow red cross shape on the upper head or temple. More throbs mean more anger, and it can sit on the hair. Other anger marks: shadowed or blank eyes, triangle eyes, a fang.
    - Sweat drop: on the forehead or brow, for embarrassment or dismay.
    - Blush: red cheeks or diagonal hatching.
    - Vertical lines with dark shading over the head or under the eye: mortification or horror.
    - Other glyphs: "> <" eyes, X eyes, spirals, a "3" cat mouth.
    - Source: Wikipedia "Manga iconography".
    - Code: an overlay glyph library positioned in head-local coordinates. The anger vein is 4 short arcs around a centre at (0.35W, top + 0.15H) (my estimate). Glyphs scale with the head but never drop below 3 px.
36. **Chibi.** 2-3 heads tall (2 heads = a Funko-like doll, 3 reads older). Eyes take "1/3 to 1/2 of the face". Hair larger and fuller, with bigger bows and tails. Exaggerated tears, popping veins and fangs.
    - Sources: Clip Studio 7360; research16 (eyes at or below the middle, no nose).
    - Code: `chibi` style sets `eye_h = 0.35*face_h` and pushes the hair offset out by 1.3x (my estimate).

## G. Hair

37. **Build hair as an offset mass around the skull, then split it into clumps.** Draw the head first. Hair grows in a spiral from a crown or cowlick toward the back: the top flows forward, and the sides and back flow down. Draw clumps "as if wet". Short hair uses small clumps and medium or long hair uses bigger ones. Neighbouring clumps point the same way for neat hair, or some toward and some away from each other for messy hair. Tips end in small points.
    - Sources: AnimeOutline hair; Slynyrd PB29; Tuts+ and Clip Studio snippets.
    - Code: hair = an offset of the skull SDF (`+0.08r` for short hair, my estimate), unioned with clump primitives. Each clump is a tapered spline that follows a flow field from the crown point, with lengths jittered ±20% (my estimate; "varied lengths").
38. **Silhouette.**
    - Short hair keeps its outline close to the hairline shape.
    - Neat cuts read as a helmet, so break them with splits that are wider at the bottom.
    - The hairline is jagged, not smooth.
    - Hair is the main way to tell anime characters apart (Slynyrd).
    - Sources: AnimeOutline; Slynyrd PB29.
    - Code: give each hairstyle preset a silhouette polygon plus N V-shaped split cuts. At small sizes, render only the silhouette plus 1-2 splits.
39. **Shading.** Fill with one base colour, then refine the shape, then add shadow and highlight. Clumps cast shadows on each other.
    - Sources: Slynyrd PB29; Creative Bloq snippet.
    - Code: base, then per-clump ambient-occlusion darkening at clump roots, then one highlight band (an anime "angel ring") on the lit side at 0.3H (my estimate).

## H. Small sizes (head height in px)

40. **What survives as size drops.** pixnote gives eye sizes by sprite size: 1x1 eyes at ≤16 px sprites, 2x2 with a 1 px highlight at 32 px, 3x3+ at 48+. The pixel portrait tutorial uses "50 to 75px" faces, with a 1 px pupil plus 2 iris px, and AA off.
    - Sources: pixnote; Tuts+ cms-26436.
    - Code: the drop order and head-size table below are my estimate. They combine those numbers with the expression research above.

| head px | keep | drop | exaggerate |
|---|---|---|---|
| 16 | hair silhouette, 1 px eyes, skin | nose, brows, mouth unless expression | hair mass, eye gap |
| 24 | + 1-2 px mouth, eye 1x2 | nose, ears, lids | mouth corners for emotion |
| 32 | + 2 px brow dashes, 2x2 eyes | nose (or 1 shade px), ears | brow tilt (1 px = anger/sad) |
| 48 | + catchlight, nose shadow px, ear | lashes, lips | eye size, brows |
| 64 | + iris/pupil, lid line, lip shade, hair splits | wrinkles | expression lines (glabella, crinkle) |
| 96 | near-full rules A-G; 1 forehead/nasolabial line max | skin pores, strand hair | - |

### Per-style face table

| style | eye width / head width | eye line from top | nose | mouth | jaw / chin |
|---|---|---|---|---|---|
| realistic | 0.2 (Tuts+, Reilly) | 0.50 (Loomis) | wedge, 5 planes; nostril wings 1 ew apart | slit + thin upper + dash lower; width ≈ pupil gap (research16) | squarer male, rounder female (Loomis) |
| cartoon (Blair cute) | ~0.25 (my est.) | ~0.58 (my est., "placed low") | small ball | small, highly flexible | small chin, no neck |
| anime | ~0.2 wide but taller, height ~0.15H (my est.) | 0.50-0.55 | L-mark or none | small line, pouty | pointed V chin (my est.), small jaw |
| chibi | eye height = 1/3-1/2 of face (Clip 7360) | 0.55-0.6 (research16) | none or blush | tiny, emoji-like | round, almost none |
| pixel | per LOD table (1x1 to 3x3) | snapped half; chibi row lower | 0-1 shade px until 48 | 0-4 px | 1 px corner cut for jaw |

## Top 10 by visible impact at small sizes

1. **Anger preset (rule 20 and the emotion table).** Brow heads 1 px down and in, a flat lower lid, and a pressed mouth with corners down. This fills the gap the system cannot draw today; at 32 px it is just two diagonal brow pixels.
2. **Brow head vs brow tail as separate parameters (rule 18).** A 1 px change in the brow head alone switches between angry, sad and fear.
3. **Eye line driven by age (rules 13-14).** Moving `eye_y` from 0.62 down to 0.5 is the single cheapest cue for child vs adult.
4. **Hair silhouette presets with splits (rules 37-38).** At 16-32 px the hair is the identity of the character.
5. **Per-character face seed (rule 17).** Cranium shape, eyeline, jaw, chin and eye gap stop everyone looking identical.
6. **Manpu overlays (rule 35).** The anger vein, sweat drop and blush read at sizes where facial muscles cannot.
7. **Fifths-based width layout plus forced symmetry, then asymmetric expression deltas (rules 4 and 31).**
8. **Laugh and shout mouth glyphs (rules 21-22).** A D shape and an open rectangle with a teeth band are readable at 3-4 px.
9. **Features placed in the head frame with one rotation (rules 2 and 10-11).** This gives correct turns and tilts in the SDF renderer, plus profile glyphs.
10. **Pupil and highlight coupling (rules 26 and 34).** Wide eyes get small pupils (fear), no highlight means sinister, and a catchlight makes a friendly face.

## Sources
- https://archive.org/details/andrew-loomis-drawing-the-head-hands (djvu text)
- https://archive.org/details/cartoonanimationwithprestonblairrevisededition (djvu text)
- https://la.disneyresearch.com/wp-content/uploads/Designing-Animated-Characters-for-Children-of-Different-Ages-Paper.pdf
- https://design.tutsplus.com/tutorials/human-anatomy-fundamentals-basics-of-the-face--cms-20417
- https://design.tutsplus.com/tutorials/human-anatomy-fundamentals-mastering-facial-expressions--cms-21140
- https://design.tutsplus.com/tutorials/how-to-create-a-pixel-art-portrait-in-adobe-photoshop--cms-26436
- https://finearttutorials.com/?p=12268 (Reilly Abstraction)
- https://en.wikipedia.org/wiki/Facial_Action_Coding_System
- https://en.wikipedia.org/wiki/Manga_iconography
- https://tips.clip-studio.com/en-us/articles/7360, /6516, /7031, /1597; https://clipstudio.net/how-to-draw/archives/160355
- https://www.animeoutline.com/drawing-anime-and-manga-eyes-to-show-personality/
- https://www.animeoutline.com/how-to-draw-anime-manga-male-female-hair/
- https://slynyrd.com/blog/2020/7/28/pixelblog-29-anime-faces-and-hair
- https://johnkstuff.blogspot.com/2008/12/disney-principles-appeal-1.html
- https://www.open.edu/openlearncreate/mod/page/view.php?id=157400
- https://pixnote.net/en/learn/character
