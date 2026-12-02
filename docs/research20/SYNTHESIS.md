<!-- research 20 synthesis by the lead, from the five lane reports in this folder (people.md, animals.md, scale.md, copy_people.md, copy_animals.md). Read those for sources, numbers and measuring code. -->

# Drawing people and animals: research 20 synthesis

The user, after wave 19's first sheets: landscapes, plants and objects are impressive, but people and animals still look
very wrong (anatomy, poses, faces, limbs). Five lanes read the figure and animal drawing literature (Loomis, Hampton,
Vilppu, Bridgman, Hogarth, Blair, Hultgren, Cuyer, Muybridge, pixel-sprite guides), measured every people and animal
render in the dev60 set, and copied nine free-licence pictures twice (pydraw vs a hand-placed pure-code 2D drawing),
then switched off one decision at a time. All sizes below are absolute pixels in a 512 px picture.

## The findings every lane made

1. **Our figures are big, so this is construction, not scale.** At 512 px main animals are 160-310 px and scene people
   90-300 px. Proportion and joint errors are tens of pixels wide. The small-size simplification ladder (scale.md) only
   matters for secondary figures (pigeons, distant travellers, a dog at someone's feet).
2. **Pose comes from the verb, and pydraw draws every verb upright and straight.** 13 reference figures: torso tilt
   mean 34 deg (0-119), spine bend 37, elbow and knee bend 27-30. pydraw's copies: tilt 0.7, spine 0, bends 14-15.
   Animal legs: the rig's joint table is right (hind +74/-57) but the drawn legs come out bent only 8-15 deg at every
   joint; the error enters after the table. Head angle is not tied to the verb (walking horse and deer drawn at 75 deg
   down, which reads as grazing; grazing horse's head hangs between the forelegs).
3. **Proportions are wrong in measurable ways.** Animals: body depth (deer .27 vs .45-.52 of withers), head length
   (deer .28 vs .46), neck (deer 2.3x too long), cat head 2x too big; cow leg clearance makes it read as a horse.
   People: one head ratio for every figure (5.8 heads at all sizes) where it should follow style and size (picture-book
   child 4.7 heads, pixel figures 3.2-4.3, painterly adults 6-7.5).
4. **Relations are not built.** Knight stands next to the horse instead of on it; no rope, no brush, sword planted,
   props floating; sitter faces the backrest; "sleeping cat on a windowsill" stands (pose overwritten to flying);
   companions at the wrong size (dog 1.7x, pigeons 2x); groups stand in a row at one depth, never overlapping (references
   overlap .3-.4).
5. **Silhouette and value at the figure.** Legs merge (deer and grazing horse show 2 leg runs; bear legs are blocks);
   parts that touch need a value step; the figure needs 35-75 L of contrast with its ground (pydraw uses saturated
   colour instead); a designed shadow shape per part, not a lit/dark split with a rim stripe on every limb.
6. **Species and age identity.** Cow reads as a pinto horse, sheep as a cloud on two pillars, fox one-eared; owls are
   front-facing emoji; old people are not old; faces read as masks (beard over mouth, goggle eyes, seams).
7. **What barely matters at these sizes:** spine curve on its own, equal chest/hip masses, fingers, texture, contact
   shadow (by the global numbers; it still matters to the eye).

## Ranked rules for the next wave

A. Verb poses first (P1, people top 4-6, animals 4, 8). One gesture per verb from the measured ranges: bending 60-120 deg
   tilt, walking lean, standing contrapposto (support knee 0-5 deg, free knee 10-25), walking animal with one foreleg
   lifted and head 35-50 deg down, grazing neck 45-60 deg with the muzzle ahead of the hooves, curled sleep, sitting
   cat, sphinx lying. Knees and elbows bend one way; fix the stand pose (support knee 20 deg) and the reversed run knee.
B. Legs that zig-zag in the drawn result: stifle +40-95, hock -35-65, carpus folds 80-105 when lifted, pastern within
   20-30 deg of vertical, four separate leg runs with the far pair darker and staggered. Find where the rig's angles are
   lost (thick tubes, all-feet-down gait frame) before adding rules.
C. Proportion tables in body units: per-species depth, leg clearance, head and neck length, hock height (animals.md
   table); people heads-tall by style and size (scale.md, copy_people P4); real size ratios for bound pairs.
D. Relations as contacts: rider on the saddle, hands through the fist centre of the prop, rope hand to halter, brush on
   the canvas, sitter against the backrest; groups overlap and stagger in depth.
E. Value plan at the figure: 35-75 L figure-ground, value steps between touching parts, designed shadow shape per part
   on the side away from one light, selective outline on pixel figures (22-37% of the contour, not a full black line).
F. Identity marks per species (3-5 key shapes) and per age; faces and hands as symbols sized to the head (people.md 8,
   scale.md ladder), and turn on face glyphs for painted media (today switched off during capture).
G. Small figures only: the LOD ladder (scale.md) for secondary people and animals.

## The critic for this
pydraw's rigs already hold every joint. Export each figure's projected 2D joints with the id buffer (extend the wave-19
claim file), then check joint turn signs, head angle, proportions in body units, leg-run count, figure-ground dL and
overlap automatically. Global picture metrics cannot see figures at 77-123 px (copy_people). A model critic (critic12)
can add a "does this pose read as <verb>" check once the GPU is free.

## Bugs found on the way (small, fix first)
- "children's book" / "storybook" adds a red book; "woodblock print" posterizes and lays a grey band over the lower 40%;
  "woodblock" and "picture book" figure prompts come out as pixel city streets.
- "freckles" parsed as two held objects (drawn as shields).
- Cat "sleeping on a windowsill" gets pose flying (layout.py wall-hung rule; the content lane has a patch).
- Face glyphs off in painted media; glyph_heads off by default.
