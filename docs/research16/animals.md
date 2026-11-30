<!-- wave 16 research (web, 2026-11-30): rules from how-to-draw guides, each with its source. Pure code only. -->

## Animal drawing rules for pydraw: research report

**What I could and could not read.** The books themselves are not online. For Hultgren's *Art of Animal Drawing*, Goldfinger, Jack Hamm and Richard Williams I found only publisher blurbs and front matter, so none of the rules below come from those books. A few other pages blocked the fetcher (403) or cut off before their content: drawabox Lesson 5, Proko's Aaron Blaise lesson (paywalled), Creative Bloq's Blaise "15 tips", the Toon Boom quadruped module, Animation Mentor, Gutenberg's Muybridge text, and the Horse & Hound anatomy blog. Wherever a rule rests only on a search-result summary and not on a page I read, I say so.

### A. Shared skeleton, leg types, proportions

1. **Build every body from three masses: head, ribcage, pelvis.** The torso joins the two body masses and sags slightly in the middle. The pelvis tilts downward into the hindquarters. Source: Clip Studio quadruped tutorial (tips.clip-studio.com/ja-jp/articles/2301), read. The sag and pelvis tilt come from search summaries of drawabox Lesson 5 and the Weatherly guide. Code: torso = two ellipsoids (rib, pelvis) joined by a lofted belly that hangs a few percent of torso length below the straight line between their centres. Give the pelvis a forward-down pitch parameter.

2. **The quadruped skeleton is the human skeleton bent over, walking on fingers and toes.** Upper arm and thigh sit inside the body outline, so the visible leg starts at the elbow and the stifle. Source: search summaries of 3D World/Eaton and of vet pages (vin.com, animalcorner). Code: one tetrapod rig with joints scapula, shoulder, elbow, wrist, knuckle, toe-tip (front) and hip, knee, ankle, knuckle, toe-tip (back). Species differ only in segment lengths and in which joint touches the ground. Draw the humerus and femur inside the body mass.

3. **Three leg types.** Plantigrade animals (human, bear, rabbit's hind foot, mouse, raccoon, weasel) put the whole foot down. Digitigrade animals (cat, dog, most birds) stand on their toes, with the metacarpal and metatarsal bones lifted off the ground. Unguligrade animals (horse, cow, deer, pig) stand on the nail; their foot bones are lifted and lengthened, which greatly increases limb length. Sources: vanat.ahc.umn.edu/run/plate6.html and line-of-action.com animal leg cheat sheet, both read. Code: `stance ∈ {plantigrade, digitigrade, unguligrade}` sets the ground-contact joint (heel, knuckle or toe-tip). It also sets how long the metapodial segment is: about as long as the foot for plantigrade, long for digitigrade, very long (the cannon bone) for unguligrade.

4. **The "backward knee" is the ankle, and in a horse's foreleg the "knee" is the wrist.** In dogs and cats, the joint people mistake for a backward knee is the ankle, and the heel never touches the ground. Source: line-of-action.com "digitigrade animals don't have backward knees" and the Clip Studio tutorial, both read. For horses, from search summaries of vet pages: "knee" = carpus = wrist; hock = tarsus = ankle and heel; stifle = true knee; fetlock = knuckle; cannon = hand bone; hoof = fingernail. Code: name rig joints anatomically. Hind-leg zig-zag: hip to knee goes forward-down, knee to hock goes back-down, hock to fetlock goes forward-down. Front leg: elbow and wrist stay near straight under load, and the wrist folds backward when the leg lifts.

5. **Dog hind leg reads as a "lightning bolt."** Source: Clip Studio tutorial, read. Code: alternate the signs of the hind-leg segment angles. A straight or bowed hind leg is a bug.

6. **No collarbone, so the shoulder blade slides.** The scapula is not attached to the ribcage; the pelvis is. The thorax is flattened side to side, the scapula lies against its side, and the scapula's lower end can move, which lengthens stride. Sources: vanat plate3 and sandyscottblog "Animals in motion", both read. Code: give the scapula a sliding pivot on the rib ellipsoid, rotating about ±10 to 15° (my number, not from a source) in phase with its foreleg. The pelvis stays rigid with the spine. Draw the chest narrower than it is deep.

7. **Horse proportions, using head length (muzzle tip to front of ear) as the unit.** Neck, girth depth, elbow-to-fetlock, shoulder-to-withers, ground-to-hock and hock-to-stifle each equal about 1 head. Body is 2.5 to 3 heads long. Height at withers equals body length (point of shoulder to buttock), so the body fits a square. The point of the buttock sits slightly higher than the shoulder joint. The hock is level with the chestnuts, just above the front knee. Elbow and stifle line up. Eye about 1/3 of the way down the face. Source: artnerds.substack.com "drawing horses general proportions", read. Code: a horse proportion table in head units, with assertions (withers height ≈ body length; hock height ≈ girth depth ≈ 1 head).

### B. Gaits: footfall order, phase, readable frame

8. **Use two numbers per symmetric gait: duty factor D (fraction of the cycle a foot is on the ground) and lateral phase lag.** Lateral-sequence walk: D = 0.75, lag 0.25. Trot: D = 0.5, lag 0.5. Source: search summary of Hildebrand-framework papers. Code, with phase = when each foot touches down as a fraction of the cycle:
   - Walk: LH 0, LF 0.25, RH 0.5, RF 0.75; stance 75% of the cycle.
   - Trot: LH and RF at 0, RH and LF at 0.5; stance 50%.

   Lower D as speed rises.

9. **Walk.** Four beats in the order LH, LF, RH, RF. Two or three feet are always down, so there is never a suspension phase. Head and neck bob. In a good walk the hind hoof lands ahead of the front hoof's print. Source: Wikipedia "Horse gait", read. Animators add that each back leg leads its front partner by about half a step, and the body rises as one leg passes the other (8-drawing dog walk, design.tutsplus "how to animate a four-legged animal walking", read). Code: the hind foot's target lands at or just ahead of the front footprint. Body height follows leg passing, peaking at the passing pose.

10. **Trot.** Two beats on diagonal pairs, with a short airborne moment between them. The body dips on landing and rises again. Source: Wikipedia, read. Code: diagonal pairs locked together. Vertical body offset follows a |sin| curve, lowest when a pair lands and highest at suspension.

11. **Canter.** Three beats: one hind foot, then the other hind together with the diagonal fore, then the leading fore. Suspension comes after the third beat. Source: Wikipedia, read.

12. **Horse gallop (transverse) and dog gallop (rotary).** Read on Wikipedia and vanat (gaits/rotGallop and run/plate1); the cheetah flight-phase detail is from a search summary.
    - Horse, transverse: four beats, left lead RH, LH, RF, LF. One suspension per stride, coming after the leading foreleg lifts, with the legs bent and gathered under the belly, not stretched out.
    - Dog, rotary: RH, LH, *extended* suspension, LF, RF, *gathered* suspension. Two suspensions per stride.
    - Spine: extended (arched open, legs reaching fore and aft) in the extended flight; flexed (rounded, hind paws swung forward past where the fore paws landed) in the gathered flight.
    - Hind-limb duty factor: 0.30 in the canter, 0.20 in a fast gallop (search summary).

    Code: per-species `gallop_type`. Spine bend is a signed curvature driven by gait phase. For dogs and cats, set the curvature amplitude high: per the vanat pages, a flexible trunk is how short-legged carnivores lengthen their stride. For horses and cows keep it low.

13. **Never draw the "flying gallop."** Before Muybridge, painters showed all four legs stretched out front and back. Muybridge's photographs showed the horse is airborne with its hooves gathered under its belly. Source: search summaries of Smarthistory and the Smithsonian; the Smithsonian page itself returned 403. Code: the horse "gallop" still uses the gathered-suspension frame, or a single-hind-foot push-off frame. Ban all-legs-extended for horses. The extended frame is valid only for rotary gallopers (dog, cat, deer leaping).

14. **Hips, chest and head are three bouncing balls offset in time.** Spine flexibility is the main thing that separates species. In a gallop, "the tighter the squash, the more extended the stretch." Forward motion is a controlled fall, so it should not be linear, and paths should be arcs. Source: gamedeveloper.com "Animating four-legged beasts", read. Code: three vertical sine curves at the same frequency. The chest lags the hips by about a quarter cycle and the head lags the chest (the offsets are my choice; the article gives none).

### C. Mass, silhouette, appeal

15. **Silhouette test.** Each part must be separately identifiable in the outline, with no overlapping blob. Keep actions out from in front of the body. "Push the pose," exaggerating beyond natural. Prefer three-quarter views. Source: Walt Disney Family Museum PDF "Silhouette", read. Code: render a binary mask and score it, for example by gaps between legs, how much of the head and tail sticks out from the body hull, and convexity defects. Reject poses where the legs overlap the torso in side view. Default to legs splayed in depth so the far legs show.

16. **Contrast straight against curve.** Keep one side of a form straight and the opposite side curved (search summaries of Creative Bloq and Toons Mag). Code: in a profile outline, make the back line a long gentle curve and the belly or leg front edges straighter (or the reverse), never symmetric bulges on both sides.

17. **Big shapes first, then overlap them for depth.** Build the head, neck, shoulders, body and hips from circles, boxes and tubes, and change proportions per species. Source: search summaries of Aaron Blaise (Proko and Creative Bloq). The pages themselves were not readable. Code: z-ordered overlapping primitives, near shapes cutting into far ones. Avoid tangent or abutting outlines.

### D. Resting poses

18. **A curled, sleeping cat is a kidney bean; tightly curled, a near-circle.** The tail is one curve starting just above the rear of the body oval and wrapping around the front. The head, paws and tail tuck into one compact mass. Source: search summary of easydrawingguides and chriswilsonstudio cats. Code: a `curl ∈ [0,1]` parameter that bends the spine toward a circle (curl = 1 is about 300° of arc), with the head placed on the hind flank and the tail wrapped around the outside.

19. **Seated dog.** The thigh blocks in as a horizontal mass, with the folded hind leg drawn as two curves. The hind leg starts below the spine line. Source: search summaries of Made With Happy, Easy Drawing Guides and Dogster. Code: pelvis pitched about 45 to 60° (my estimate), knee forward, hock and metatarsus flat on the ground, front legs vertical columns, chest raised.

### E. Wings and birds

20. **The wing is an arm.** Primaries attach to the "hand," secondaries along the "forearm," and coverts overlap the bases of both in rows. On a folded wing the primaries tuck under the secondaries and show only a little past them. The folded wing runs from the shoulder down the side of the body and narrows toward the tail. Source: chriswilsonstudio "How to draw bird wings", read; the fold detail is from a search summary of Clip Studio and Tuts+. Code: a three-bone wing (humerus, ulna, manus). Primaries fan from the manus and secondaries from the ulna. Lay coverts in two or three rows over the feather roots. Folded state: bones in a Z against the body, feather tips stacked as a pointed shape over the rump. Vary feather lengths and spacing; Chris Wilson warns that even radiation looks like a fan.

21. **Flap cycle.** The downstroke goes from top-back to front-down, with the wing fully spread and the primary tips bent back. On the upstroke the wing folds to cut drag and the feathers part. The downstroke is slightly longer than the upstroke. Most rotation comes from the shoulder, and the elbow is never fully straight. Body motion is opposite to the wings (wings up, body low; wings down, body high). Do not animate only the two extremes. Sources: corn-vanilla Squarespace "bird flight" and design.tutsplus "how to animate a flying bird", both read. Code: wing state = (shoulder angle, elbow fold, wrist fold) along a curve over phase. Spread runs 1 → 0.4 on the upstroke. Body y = −0.2 × wing elevation. One worked example puts 5 in-betweens on the downstroke and 3 on the upstroke. The tail fans and lowers when braking or landing.

## The 5 ideas that would most change our results

1. **One anatomically named rig with a `stance` enum (rules 2 to 4).** Most "wrong leg" looks come from bending the ankle as a knee and from showing the humerus and femur as visible leg. Fixing the rig fixes every species at once.
2. **Drive gaits from a footfall-phase table plus duty factor (rules 8 to 12)** instead of hand-posed legs. Correct order and stance fractions remove most stiffness, and the same table yields walk, trot, canter and gallop.
3. **Spine curvature tied to gait phase, scaled by species flexibility (rules 12 and 14).** Flexed/extended spine through the two flights is what makes a dog or cat gallop read. Horses should stay stiff-backed.
4. **Pick the readable frame per gait and ban the flying gallop for horses (rule 13).** Gathered suspension or a push-off frame reads as "galloping horse"; the extended pose reads as a fake.
5. **An automatic silhouette critic (rules 15 to 17)**: separated legs, protruding head and tail, three-quarter view, straight-against-curve outline. It is a rules-only judge pydraw can use to reject weak poses.

## Sources read
- https://line-of-action.com/es/article/animal-leg-anatomy-cheat-sheet
- https://line-of-action.com/digitrade-animals-dont-have-backward-knees
- https://vanat.ahc.umn.edu/run/plate6.html
- https://vanat.ahc.umn.edu/run/plate1.html
- https://vanat.ahc.umn.edu/run/plate3.html
- https://vanat.ahc.umn.edu/gaits/rotGallop.html
- https://en.wikipedia.org/wiki/Horse_gait
- https://artnerds.substack.com/p/drawing-horses-general-proportions
- https://tips.clip-studio.com/ja-jp/articles/2301
- https://gamedeveloper.com/art/animating-four-legged-beasts
- https://design.tutsplus.com/tutorials/how-to-animate-a-four-legged-animal-walking--cms-26789
- https://design.tutsplus.com/tutorials/animation-for-beginners-how-to-animate-a-flying-bird--cms-25209
- https://chriswilsonstudio.com/how-to-draw-bird-wings/
- https://corn-vanilla-t4dg.squarespace.com/learn/bird-flight
- https://sandyscottblog.blogspot.com/2015/07/655-animals-in-motion.html
- https://www.waltdisney.org/sites/default/files/2020-05/T%26T_Silhouette-final2.pdf

The numbers marked "my number" or "my estimate" (scapula ±10 to 15°, seated pelvis 45 to 60°, curl 300°, bounce offsets) are starting values to tune, not sourced.
