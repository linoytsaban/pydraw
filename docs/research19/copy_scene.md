# Copy lane "scene" (research 19): copying two whole pictures, animal-in-setting and figure-in-landscape

Work dir: out/copy19/scene/ (ref/, code/, copyA/, copyB/, abl/, meas/, fox_sheet.png, boat_sheet.png).
Method as in wave 17 (out/copy17/painted): Copy A = pydraw from the closest prompt (12 renders per ref, several
wordings and seeds, 384 px); Copy B = hand-placed pure-code 2D painting (numpy + PIL, never reads the reference, built
in the painter's order); measure both against the reference; then one decision off at a time on Copy B.

| ref | work (licence) | closest pydraw prompt |
|---|---|---|
| fox | Bruno Liljefors, Fox in snow covered winter landscape, 1893 (PD) | #22 "a red fox sitting in the snow" (+ walking / oil wordings) |
| boat | J.-B. C. Corot, L'Etang de Ville d'Avray, c. 1860-63 (PD) | #45 "a fisherman in a small boat on a calm lake" (+ standing / trees / oil / evening wordings) |

URLs and licence notes: out/copy19/scene/ref/SOURCES.md.

## Top 10 rules that would most improve our animal and people-in-scene pictures

1. G1 SUBJECT SIZE FOR A SCENE: subject bbox height 0.13-0.25 H, area 1.5-4% of the frame, width at most 0.4 W, never
   touching a frame edge. Ours: median height 0.43 H, area 13% (fox; 3.4x the reference), fox tails and noses touch
   the edges. Ablation "big" (2.2x): value map .50 -> .39, squint L1 11.6 -> 30.7, layer err 4.5 -> 21.
2. G2 HORIZON FROM THE SUBJECT, NEVER THROUGH IT: put the horizon (eye level) above the subject's top by 0.3 subject
   heights (both references: -0.29 and -0.3 measured), so the whole subject reads against the ground plane, and keep it
   off 0.5 H (0.39 H in the snow scene, 0.69 H at the lake). Ours: the horizon is not above the subject (it crosses it, or the subject floats above it) in 9/12 fox and
   10/12 boat renders (hz_rel > 0). Ablation "eye_low" (horizon through the subject): value map .50 -> .36 (fox), .70 -> .54 (boat);
   notan IoU .51 -> .36, .86 -> .65.
3. G3 FIGURE-GROUND VALUE CONTRAST AT THE SUBJECT: the subject's median value differs from a ring 4-16 px around it by
   >= 60 of 255 (refs 140 and 61), and the subject is placed in front of the lightest (or darkest) area available
   (Corot puts the dark boatman on the brightest patch of water). Ours, boat: 10-48 (median 26). Ablation "nofg":
   focal ratio 2.26 -> 0.83 (fox), 1.06 -> 0.67 (boat); darkest-2% share inside the subject .98 -> 0.
4. G4 VALUE PLAN BY DEPTH LAYER FIRST: 3-4 layers (sky, far band, middle ground, foreground) with mean adjacent
   |dL| 30-40 (refs 34 and 36); the far layer is one flat band of low internal contrast; the darkest darks belong to the
   subject or the foreground frame, not the far band. Ours: layer separation median 23 (fox) / 18 (boat), layer-mean
   error 24 / 34. Ablation "nodepth" (far band as dark as the subject): darkest-in-subject .98 -> .15, focal 2.26 -> 1.31.
5. G5 KEY AND NOTAN BEFORE PALETTE: decide the 2-value notan (light shape vs dark shape) and the key before any colour.
   Both references are high-key (median L 187-194 of 255) with one big light shape (snow; sky + water opening, an
   L-shape). Ours: boat renders are mid-key sunsets (valabs .17-.33 vs Copy B .78; squint L1 41-59 vs 17).
6. G6 ONE SATURATION ACCENT: the subject (fox chroma 4.7x the rest) or one tiny accent on it (Corot's red cap) holds the
   picture's top chroma; everything else is greyed. Ours: sunset/blue-noon palettes saturate everything (palette dE
   16-28 vs Copy B 4.4-5.0).
7. G7 CONTACT IS A DARK, HARD-EDGED SHAPE DIRECTLY UNDER THE SUBJECT: contact dL -27 (fox shadow) and -60 (hull
   reflection) relative to the ring. Ours, boat: median -1 and several positive (a light hull stripe sits on the water).
   Ablation "nocontact": -39 -> -0.7 (boat), -12 -> -7 (fox).
8. G8 DESIGNED LIGHT: one light direction gives a lit plane and a shadow family on the subject, a cast shadow away
   from the light, a sky gradient toward the light. Ablation "evenlit": value map .50 -> .28 (fox), .70 -> .57 (boat),
   focal 1.06 -> .78 (boat).
9. G9 SUBJECT OFF-CENTRE WITH A COUNTERWEIGHT: subject centroid at 0.38-0.41 W (both refs), a smaller secondary dark
   mass (pine, tall tree) at 0.8-0.97 W on the other side. Ours: centroid +0.09 (fox) and +0.12 W (boat) right of the
   reference, often with a symmetric pair of trees (b12, w16_47 style). Ablation "hcentre" costs little on global
   value metrics (-0.01 to -0.02): the measured penalty of horizontal centring alone is small; vertical centring
   (subject in the middle of the frame) cost .70 -> .63 (boat, it put the boat in the sky) and .50 -> .45 (fox).
10. G10 FORMAT FOLLOWS THE SUBJECT: walking animals and boats are horizontal; both references are 1.40-1.44:1.
   pydraw only renders squares, which forces a too-big subject (to fill the width) or empty top and bottom.

## Numbers: Copy A (pydraw) vs Copy B (2D) vs reference

Copy A frames (square) are stretched to the reference frame for measurement. Higher is better for agreement/IoU;
err / L1 / dE lower is better; raw values compare to the reference column. Copy A = median over 12 renders (range).

| metric | fox ref | fox A median (range) | fox B | boat ref | boat A median (range) | boat B |
|---|---|---|---|---|---|---|
| value map, quartile bands, blur 6 | 1 | .30 (.26-.39) | .50 | 1 | .30 (.14-.40) | .70 |
| value map, absolute bands, blur 6 | 1 | .54 (.32-.60) | .79 | 1 | .26 (.17-.33) | .78 |
| squint L1 (blur 8, 0-255) | 0 | 33.7 (30.7-67.4) | 11.6 | 0 | 55.4 (41.2-58.6) | 16.7 |
| notan IoU | 1 | .35 (.32-.44) | .51 | 1 | .42 (.21-.54) | .86 |
| subject area / frame | .038 | .130 (.006-.274) | .040 | .015 | .023 (.010-.105)* | .015 |
| subject bbox height / H | .25 | .43 (.07-.74) | .25 | .13 | .13 (.07-.37)* | .13 |
| subject centroid dx (W) | 0 | +.085 | .00 | 0 | +.115 | .00 |
| subject silhouette IoU | 1 | .20 (0-.22) | .84 | 1 | .12 (0-.25) | .96** |
| shape IoU (bbox-normalised) | 1 | .34 | .83 | 1 | .42 | .93** |
| figure-ground dL | 140 | 118 (63-146) | 135 | 61 | 26 (10-48) | 43 |
| focal ratio (local contrast at subject / elsewhere) | 1.48 | 1.81 (0.99-2.53) | 2.26 | 1.37 | 1.32 (1.14-2.16) | 1.06 |
| darkest 2% inside subject | .88 | .93 (.16-1.0) | .98 | .09 | .30 (.04-.82) | .46 |
| layer separation (mean adjacent dL) | 34 | 23 (8-40) | 38 | 36 | 18 (13-27) | 32 |
| layer mean L error | 0 | 23.8 (16.6-46.3) | 4.5 | 0 | 34.4 (28.5-57.7) | 9.8 |
| palette dE (8-colour k-means) | 0 | 16.7 (15.9-28.2) | 5.0 | 0 | 22.7 (13.5-24.6) | 4.4 |
| subject chroma / rest | 4.7 | 4.7 (0.3-5.8) | 4.8 | 1.49 | 1.8 | 1.23 |
| contact dL | -27 | -26 (-73..-1) | -12 | -60 | -1 (-47..+43) | -39 |
| horizon vs subject top (subject heights, <0 = above) | -.30 | +.06 | -.29 | -.91*** | +.53 | -.96 |
| edge-hardness hist L1 | 0 | .12 | .60 | 0 | .70 | .47 |

\* Copy A boat masks often cover the hull only (generic segmentation in a hand-given bbox missed the sails); boat A
size is underestimated. \*\* Boat reference mask is a hand-traced polygon with the same coordinates Copy B was drawn
from, so Copy B's subject IoU is an upper bound (as in wave 17). \*\*\* the detector picks the far bank's top edge.

Copy B is closer on every structural metric except focal ratio (Copy B fox overshoots: its snow is smoother than the
painting, so the subject wins contrast more easily) and edge hardness (both Copy Bs are softer than the paintings;
Copy A's crisp pixel and stroke edges happen to match the paintings' hard paint marks better).

## Ablation table (Copy B, one decision off at a time)

Δ = ablation minus base. Key columns only; full rows in out/copy19/scene/meas/{fox,boat}_abl.txt (.json).

| ablation | what changed | fox val b6 | fox notan | fox focal | fox other | boat val b6 | boat notan | boat focal | boat other |
|---|---|---|---|---|---|---|---|---|---|
| base | | .500 | .510 | 2.26 | contact -12 | .703 | .857 | 1.06 | contact -39 |
| hcentre | subject centred left-right, same ground line | -.019 | -.028 | -.04 | | -.013 | -.004 | +.02 | fg dL 43 -> 70 (moved onto light water) |
| centred | bbox centre at frame centre | -.048 | -.064 | -.20 | hz_rel -.29 -> +.08 (horizon now cuts the fox) | -.072 | -.087 | +.20 | boat floats in the sky |
| tiny (0.4x) | | -.049 | -.042 | -.35 | darkest-in-subject .98 -> .31; chroma topC 1.0 -> .22 | -.014 | -.012 | -.16 | darkest-in-subject .46 -> .08 |
| big (2.2x) | | -.115 | -.105 | -.12 | squint 11.6 -> 30.7, layer err 4.5 -> 21 | -.032 | +.002 | -.11 | fg dL 43 -> 17 (now in front of the dark bank) |
| nofg | subject takes the ground's value | -.049 | -.017 | -1.43 | fg dL 135 -> 9; darkest-in-subject .98 -> 0 | -.012 | .000 | -.39 | fg dL 43 -> 28 |
| evenlit | no light plane / shadow family / gradient / cast shadow | -.218 | -.108 | -.33 | contact -12 -> -5 | -.131 | +.011 | -.29 | contact -39 -> 0 |
| eye_low | horizon through the subject | -.136 | -.149 | -.21 | layer err 4.5 -> 18 | -.162 | -.209 | -.24 | layer err 9.8 -> 25 |
| eye_high | horizon near the top | -.213 | -.154 | +.06 | layer err 4.5 -> 22 | -.185 | -.185 | +.16 | |
| nodepth | far band as dark as the subject | -.002 | +.002 | -.95 | darkest-in-subject .98 -> .15 | -.013 | -.001 | -.08 | darkest-in-subject .46 -> .21 |
| nocontact | no contact / cast shadow / reflection | +.004 | +.004 | +.04 | contact -12 -> -7 | -.006 | -.004 | +.14 | contact -39 -> -0.7 |
| uniform_edges | every edge blurred 1.5 px | -.003 | -.006 | -.38 | subject edge hardness ratio .59 -> .51 | -.004 | -.003 | -.17 | hardness ratio .96 -> .77 |
| flip | subject faces the other way | -.031 | -.039 | -.12 | | +.001 | -.005 | -.08 | |
| notexture | no brush marks | +.019 | +.017 | +.12 | | .000 | -.004 | +.04 | |

Reading: the global value metrics only see the layout decisions (eye level, light, size, centring); the subject
decisions (figure-ground, depth, contact, edges) only show in the local metrics (fg dL, focal ratio, darkest share,
contact dL, hardness). A critic needs both kinds. Texture and facing are invisible to these numbers (blind spot,
like wave 17's "global metrics are lenient"). Two ablations are bundled and should be read as such: fox "evenlit" also
removes the drift shadows and the cast shadow; boat "eye_high" leaves an edge-softening rectangle at its old place.

## Rules learned (G1..G14), with measurement and the pydraw fix

Staging and space
- G1 Subject size for a scene prompt (an animal or people "in" / "on" / "by" a setting): bbox height 0.13-0.25 H, area
  1.5-4%, width <= 0.4 W, margin >= 0.05 W/H to every edge. Measure: subject mask bbox and area. Breaks: w16_22 (fox
  fills 0.5 H), w16_23 (horse 0.6 W, cut by the edge), w16_27 (dog 0.8 W), w16_46 (cow + farmer 0.55 H), w16_43, w16_44.
  Fix: stage.py/layout: a "scene" framing class distinct from "portrait/character" framing; when the prompt names a
  setting, the subject scale comes from this range, not from fill-the-frame.
- G2 Eye level from the subject: choose subject placement first, then put the horizon at subject_top - 0.3 x subject
  height (ground animal, standing painter's eye) or at the heads of standing figures (Loomis' horizon rule for figures
  on flat ground, from memory); never inside the subject's middle 80%; never at 0.45-0.55 H. Measure: row of maximum
  change of the row-mean value vs the subject mask (hz_rel). Breaks: w16_23, w16_27, w16_44, w16_46, w16_47 (horizon at the
  figures' chests / heads crossing the body), w16_45. Fix: in the stage planner, horizon becomes a dependent of
  (subject y, subject height, eye-level class) instead of a fixed band per scene type.
- G3 Off-centre subject + counterweight: subject centroid 0.33-0.45 W (or mirror), a secondary mass 0.3-0.6 of the
  subject's visual weight on the other side near the edge (0.8-0.97 W). Measure: centroid x; a second-largest dark blob
  on the opposite half. Breaks: w16_22, w16_24 (owl dead centre), w16_45 (boat centred), w16_49. Fix: layout picks a
  thirds slot by seed and places one setting element (tree, pine, rock, house) as counterweight.
- G4 Format: horizontal subjects (walking/galloping animals, boats, picnics, roads) take a 1.4-1.5:1 frame. Gap: pydraw
  only renders squares (the CLI has --size only).

Value and light
- G5 Notan first: two-value plan where one light shape occupies 45-65% of the frame (fox: the snow field; Corot: sky
  + water opening as an L) and the subject sits on its edge or inside it. Measure: notan IoU vs plan; light share.
  Breaks: w16_45 (all mid-values), w16_29 (bear dark on dark night water). Fix: plan.py/mood.py emits a notan map before
  any material colour; materials are then mapped into the value band assigned to their notan region.
- G6 Depth layers with stepped values: 3-4 layers, mean adjacent |dL| 30-40 of 255; far band flat (internal std
  low) and in the middle of the range; aerial perspective lightens and greys with distance; the darkest darks are on the
  subject or the near frame (left trees, foreground bank). Measure: mean L per layer band, layer_sep, std per layer.
  Breaks: w16_23/27/43/44/46/47 (blue-sky stamp, green ground, hills: three layers of equal saturation and close
  values), w16_45. Fix: atmos.py applies a per-layer value target, not just a haze multiplier.
- G7 Figure-ground at the focal point: |median L subject - median L ring| >= 60 of 255; place the subject in front of
  the area that maximises it (Corot moves the figure onto the brightest water); darkest 2% of the picture inside the
  subject + 8 px when the subject is dark (fox .88). Measure: fg_dL, darkest_in_subj. Breaks: w16_29, w16_24 (owl
  and branch in the same dark band as the ground), w16_45 boat vs water. Fix: after layout, a value-separation pass that
  lightens/darkens the ground locally behind the subject (a designed halo, as painters do) until fg_dL >= 60.
- G8 Designed light: one direction; on the subject a lit plane (back, top of tail, shoulders, hat) and one shadow
  family (belly, legs, hull side), the cast shadow away from the light, the sky lightest toward the light. Measure:
  value map agreement with and without; subject internal two-family split. Breaks: noon flat light in most w16 animal
  renders. Fix: formlight.py: subject shading as two designed shapes per wave-17 C2, sky gradient tied to sun direction.
- G9 Key: both references are high key (median L 187-194). Default sunset/purple palettes put landscapes in mid key
  (A boat valabs .17-.33). Fix: mood key from the prompt (calm lake, snow, misty, morning -> high key) and only explicit
  "sunset"/"night" select low key.

Colour
- G10 One chroma accent: the subject (or one small mark on it) holds the top 2% of chroma; the rest has chroma at
  most 0.4x of it; the sky and the far band are greyed. Measure: chroma_rank, topC_in_subj. Breaks: every sunset render
  (w16_2, w16_45) and blue-noon stamp (w16_23, 27, 28, 43, 44, 46, 47, 49). Fix: colorcheck.py gate + a global
  desaturation of everything outside the subject mask scaled by distance.

Contact, edges
- G11 Contact: a dark shape directly under the subject, hard-edged at the contact line and softening outward: contact dL
  between -25 and -60 (cast shadow on snow, hull reflection on water: reflections drop vertically and are darker than
  the water). Measure: contact_dL (1-6 px under the lowest subject pixels vs the ring). Interesting: Copy B's contact
  only reached the reference when its shadow edge was hard (uniform 1.5 px edges: -12 -> -30). Breaks: boat renders
  (light hull stripe on water), w16_45. Fix: physics/tether: contact shadow + reflection as designed shapes with a hard
  inner edge.
- G12 Edge hierarchy: the subject contour on the light side hard, far band and tree tops soft or lost. Measure: hardness
  ratio g(sigma 1)/g(sigma 3) on the subject contour vs elsewhere; ablation uniform edges cost focal ratio -.17 to -.38.
  Fix: a per-layer edge budget (near/subject hard, far soft) applied after rendering.

Content (Copy A content bugs that block composition)
- G13 The vehicle and the pose come from the verb: "a fisherman in a small boat" should give a rowing boat or punt
  (low, long, no sail) with the figure standing or seated with a rod/oar; pydraw gives a sailboat in 12/12 renders and
  ignores "standing". "A red fox sitting" gives a cat-like mascot (f01, f02, w16_22); "walking" gives a correct fox.
- G14 Setting elements must not occlude the subject: "with trees" put a tree in front of the boat in 4/12 renders (b04,
  b07, b08, b09); "in the snow, oil painting" switched to a close-up head (f12); "distant forest, pale blue sky" floated
  the fox in the sky (f11, horizon at the bottom). Fix: layout must reserve the subject's box plus a margin before
  placing setting props, and props go to the counterweight slot (G3).

## Methods from Copy B that generalise (and what does not)

What generalises (code, not coordinates):
- The build order: notan -> value plan per layer -> staging (subject first, horizon from the subject) -> ground plane ->
  big masses -> subject silhouette -> contact -> edges -> marks. Every ablation that broke an early step cost more than
  any late one (eye level and light: -.13 to -.22 value map; edges/texture: under .02).
- A subject is a 2D silhouette with an anchor (feet / keel), a scale and a facing (kit.xform); staging changes move the
  anchor, never redraw the subject. This makes G1-G3 checkable as numbers before rendering.
- Tree masses as one value mass + noise-broken silhouette + sky holes near the edge + a lit and shadow side + dabs only
  on the rim (kit.foliage). Generic for any tree/bush.
- The measuring critic (code/measure.py): value maps at 3 blur levels, notan IoU, subject box/area/IoU, fg dL, focal
  ratio, darkest share, layer L, palette dE, chroma rank, contact dL, horizon vs subject, edge hardness.
What must not ship: the hand-typed fox and boat polygons, positions and hex colours in copyB_*.py; they describe two
paintings. The numeric ranges above come from two references only; widen them with the other copy lanes and the
literature before turning them into hard gates.

## Gap list for pydraw (from this lane)

1. No "scene framing" class: animals and people in a setting are framed like portraits (G1).
2. Horizon is fixed per scene type, not derived from the subject; it crosses subjects (G2).
3. Square-only output (G4).
4. No notan / value plan before colour; palettes from time of day decide the key (G5, G9).
5. No per-layer value targets; aerial perspective too weak to separate layers (G6).
6. No local figure-ground separation pass (G7).
7. Light is not designed into two families on animals; noon light default (G8).
8. Saturation is global, no accent hierarchy (G10).
9. Contact is a flat bar (pixel) or a light stripe (boats); no reflections (G11).
10. No edge hierarchy by depth (G12).
11. Vocabulary/pose: small boat -> sailboat always; sitting fox -> mascot; "standing" ignored (G13).
12. Props occlude the subject; style words can switch framing (close-up) or drop the ground (G14).
13. Critic: global value metrics miss subject decisions; add the local metrics above (fg dL, focal ratio, contact dL,
    hz_rel) and accept that facing and texture still need their own checks.

## Sources
- References: ref/SOURCES.md (Liljefors 1893 PD; Corot c. 1860-63 PD; both via Wikimedia Commons).
- Wave 17 method and code: docs/research18/copy_rules.md, out/copy17/painted/code (paint.py reused as code/kit.py).
- Horizon at the heads of standing figures on flat ground: Andrew Loomis, Creative Illustration / Successful
  Drawing (from memory, not verified this round).
- Values of planes (sky, flat ground, slanted, upright) and layer value steps: John F. Carlson, Carlson's Guide to
  Landscape Painting (from memory, not verified this round).
- Notan, big light shape, counterweight: Edgar Payne, Composition of Outdoor Painting; Arthur Wesley Dow, Composition
  (from memory, not verified this round).

## Files
- code/: kit.py (2D painting kit, + setup/xform/noise/foliage), copyB_fox.py, copyB_boat.py (flags OFF= / SET=),
  measure.py, ablate.sh, sheet.py, study.py, sample.py, fetch.py, copyA_jobs.txt, run_copyA.sh, cfg_*.json, bbox_A.txt.
- copyA/{fox,boat}/*.png (24 pydraw renders + logs), copyB/*.png/.npz, abl/*.png/.npz (26 ablations), meas/*.txt/.json,
  study/*.png, fox_sheet.png, boat_sheet.png. Size 22 MB.
