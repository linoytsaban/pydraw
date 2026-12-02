<!-- research 20, ANIMALS lane (2026-12-02). Scripts, crops and measurements: out/research20/animals/. Pure code only: every
reference below was used for reading and measurement, nothing from it may enter generation. -->

# Drawing animals that read as right: research 20, animals lane

All sizes are stated at **512 px output** (and at 768 where they differ in kind). The base renders are 384 px, so their
measurements are scaled by 4/3. The w16 renders are 256 px and are scaled by 2. The ratios do not depend on output size.

**Scale finding first.** At 512 px our animal subjects are big: withers heights of **160-270 px**, and owls, herons and
sheep 230-310 px tall (table in section 4). Wave 16 found construction rules shrink to 0-1 px for 40-100 px people. That
is not true for these animals. Proportion, joint and mass errors here are tens of pixels wide, and they are what the
user sees. Pixel-level simplification rules (sections 2.7 and 3) only apply to the small secondary animals, which come
out at 50-130 px at 512: pigeons beside a man, distant ducks, a dog at a person's feet.

## 1. Top 10 rules that would most improve our animals

| # | rule (source) | size it matters at (512 output) | measure | breaks it now | pydraw path |
|---|---|---|---|---|---|
| 1 | **Body depth per species.** Back-to-belly depth at the girth, as a share of withers height: horse 0.40 (girth = 1 head, withers = 2.5 heads; Cuyer after Bourgelat and Duhousset), ox / cow 0.55-0.62, deer / wapiti 0.45-0.52, cat 0.5-0.57, fox and dog 0.45-0.5, bear 0.55-0.65 (Muybridge plates, measured). | every quadruped at 60 px withers and up; an error is 25-60 px at 160-270 px withers | `r_depth` in measure.py | deer 0.27 (34, w16_25: about half the canon), comic horse 57 0.29-0.30, fox 0.36, dog 0.38-0.39, cow 0.47, bear 0.48 | `pydraw/rig/species.py` depth / belly values per row, plus a `HEADS`-style girth check for every species (it exists only for horse / pony / dog / cat). The 57 horse comes from the comic path's own drawer. |
| 2 | **Leg clearance per species** (ground to belly at the girth, over withers height): cow 0.38-0.42 (ox measured 0.39), bear 0.35-0.42, sheep 0.35-0.4 (my estimate), horse and donkey 0.5-0.55, deer 0.5-0.58, fox and dog 0.5, cat 0.43-0.5. A short-legged box reads as a cow. On long legs the same box reads as a horse. | 60 px withers and up | `r_clear` | cow 0.45 (55, w16_46 read as a pinto horse), sheep (42) one third legs of a different kind | species.py leg lengths (`legs`, `bone`) and the fit in `creature.fit_heads` |
| 3 | **Head size in head units** (Cuyer: beginners make the head too small and the body too long). Head length / withers: horse 0.40, ox 0.43, wapiti 0.46, cat 0.47, fox about 0.45 (CC0 sprite 0.5), bear about 0.5. In pixel sprites under 64 px the head is pushed to 0.5. | 40 px withers and up; under 64 px add +0.05 to +0.1 | `r_head` (principal length of head+muzzle) | deer 0.27-0.28, comic horse 0.31, w16 gallop horse 0.33, fox 0.38, dog 0.38 | species.py `head_len`, plus a scale-dependent head boost (rule A6) |
| 4 | **The neck carries the head forward and out of the leg zone.** Grazing: neck 45-60° below horizontal from the withers, muzzle on the ground 0.5-1 head length *in front of* the fore hooves, the withers stay the highest point, one foreleg advanced (Muybridge: grazing is a very slow walk; CC0 grazing sprite: muzzle 10 px = 0.45 withers ahead of the forelegs). Standing: fox and dog head top level with or just above the back line, horse poll 0.5-1 head above the withers, cow poll at back level or below. | 60 px and up | head-centroid x minus fore-hoof x, in head lengths; neck angle | grazing horse 35 / w16_23: head hangs straight down *between* the forelegs (graze `nang -70/-58`, head -88°), reads headless. Fox 33: head raised a full body depth above the back (giraffe neck). Deer 34: neck vertical like a llama. | `pydraw/rig/creature.py` graze branch (about line 665): nang -50 ± 5, head pitch -70, yaw 84-90 for graze; species `neck_ang` per species (fox 25-30, deer 45 not 58) |
| 5 | **Leg-count read.** Four legs must show as four separate runs on a scanline halfway between belly and ground. Stagger near and far pairs by at least 0.2 withers, give the far pair a darker value, and keep the stance in a walk phase. Disney silhouette test (via research 16, rule 15). Hultgren: "variety in leg positions ... in contrast with the stiff, stilted pose with the legs parallel". | 30 px and up; under 30 px three runs are enough | `leg_runs_mid` from measure.py | deer 34 / w16_25: 2 runs, reads as a biped. Grazing horse 35: 2 runs, each 21-31 px wide (legs fused). Bear 38: runs 97 and 76 px wide (a mass, not legs). Sheep 42: 2 legs only. | creature.py `choose_view` / silhouette score: require 4 runs (3 at under 40 px withers). Sheep: move it onto the rig (it is not in `COVER`). |
| 6 | **Joint zigzag by stance.** Hind leg: hip forward-down to the stifle at belly level, back-down to the hock at 0.25-0.33 withers height (horse hock = 1 head = 0.4; dog and cat hock 0.25-0.3), then near vertical to the ground. Foreleg: elbow at belly line, straight column to the wrist ("knee" in ungulates) at 0.25-0.3 withers, weight-bearing pastern within 20-30° of vertical. Metapodial / humerus: man 1/5.5, bear 1/4, dog 1/2.5, horse 1/1.5 (Cuyer, antibrachial chapter). | 80 px withers and up for the full zigzag; under 80 px one visible bend per leg (the hock) | hock height / withers from the leg mask; pastern angle | fox 33: front paws on 40-50° "boots" hooked back under the body while bearing weight. Comic horse 57: tube legs with no hock angle. Deer 34: stifle drawn at the bottom of the belly so the hind leg reads as a human knee. | species.py `bone`, `legs` stance; the IK in creature.py (stance-phase pastern limit) |
| 7 | **Species key shapes (3-5 per species), not a generic tetrapod.** Cow: straight top line, angular hip bones (hooks and pins), horns or ears out sideways, tail falling straight from the tail-head to the hock with a tuft, udder (Hultgren: "basket" hanging from the spine; Tuts+). Fox: pointed ears 0.3 head tall, thin snout, white bib and cheeks, black stockings, brush tail 0.6-0.7 of body length with a white tip (Hultgren). Sheep: small dark head with horizontal ears under the back line, a wool oval with a scalloped edge, 4 thin dark legs. Bear: shoulder hump, straight lines, small ears, pigeon-toed forepaws (Hultgren). | 48 px and up (the key shapes are the whole read at 48-96 px) | key-shape checklist per species (rule E) | cow 55 s1 / w16_46: no horns, ears or udder visible, horse neck. Sheep 42: no head, two pillar legs. Fox: no bib and the far ear hidden, so one ear reads as a horn. | species.py coat / ears / horns rows; a per-species "must show" list in creature.py's view chooser |
| 8 | **The pose matches the verb.** Sleeping = curled (bean, 300°) or sphinx. Sitting cat = haunch oval + vertical forelegs + tail wrapped round the feet. Lying dog = sphinx with forelegs forward and head up, or side-lying with 4 legs out. Perched = feet on the branch, tail below it. Riding = rider on the saddle. | 48 px and up | pose label vs prompt verb | "cat sleeping on a windowsill" (w16_4, w16_26) draws a STANDING cat; gbuffer records `pose='flying'` for both cat prompts. "knight on a horse" (57) puts the knight standing BESIDE the horse. "farmer leading a cow": cow pose None. Dog lying (40): lump with one leg run. | `pydraw/language.py` verb / pose assignment (the `flying` paths near lines 1472-1515); the rider relation (characters.py / attach.py); creature.py `lie` pose |
| 9 | **Size relative to people.** Withers / human height: dog (retriever, dalmatian) 0.33-0.37, cow 0.75-0.85, horse 0.9, sheep 0.4-0.45, pigeon standing height 0.12-0.15, duck 0.2. | always, in a figure scene | animal withers px / person bbox px | dog 51: 0.59 of the woman (1.7x too big). Pigeons w16_43: about 0.24 of the man (2x too big). Dog w16_0: about 0.8 of the girl. | world size table (`layout.py` / `world.py` scale per concept) |
| 10 | **Contact.** Every weight-bearing foot touches its ground line with a contact shadow 1-3 px under the hoof at 512. A wading animal's legs end at a waterline with a ripple. A held or bitten thing touches the mouth or paw. Hultgren: "the legs are first to react, taking his weight". | 40 px and up | min gap between a foot mask and the ground, in px; contact shadow present | deer 34 floats over the oil ground (no cast shadow). Bear 38 "in a river" stands on grass with the river as a strip under its belly, and one hind paw hovers at belly height. Bear w16_29: the fish floats in front of the head. Heron 39: the water plane is missing. | contact / shadow pass (attach.py, `perch.py` for birds); scene placement for "in a river" (`scenes.py`) |

**Worst 5 failure modes** (ranked by how often they appear and how badly they wreck the read):
1. **Wrong mass proportions**: bodies too shallow and heads too small (deer, fox, comic horse, dog). Rules 1 and 3. Path: species.py.
2. **Head and neck in the wrong place**: grazing head between the forelegs, giraffe necks on fox and deer. Rule 4. Path: creature.py pose branches and `neck_ang`.
3. **Leg-count and joint read**: legs fused into 2 runs, hooked paws, human knees. Rules 5 and 6. Path: creature.py view chooser and IK.
4. **Verb and relation lost**: sleeping cat standing, knight off the horse, lying dog as a lump. Rule 8. Path: language.py pose assignment, rider attach.
5. **Species identity missing**: cow reads as horse, sheep reads as a cloud-table, fox one-eared. Rules 2 and 7. Path: species rows, and sheep onto the rig.

## 2. Full rule list by topic

### 2.1 Construction and order of drawing (A)
- **A1 Three masses + dorsal line** (Hultgren, "Tips": divide the body into shoulders, belly and rear quarters; draw the dorsal stripe "to center the animal"; "always indicate skeleton bones"). Order: line of action, three masses, pivot points (shoulder, hip, elbow, stifle, wrist, hock), legs, head, then markings. The rig already builds these masses (research 16 rule 1). What is missing is the order: **pose and masses must pass checks (rules 1-6) before any shading**. Applies at all sizes.
- **A2 Head in three parts** (Hultgren): muzzle, long part of the nose, base of the skull. The eye lines up with ear and nostril ("correct for most animals"). Ears attach at the back of the skull on an oval base. Eyes sit on the side of the head; bears, cats and dogs have them more forward. Horse: "a common mistake of beginners is to place the eye of the horse too far forward". Horse eye at about 1/3 of head length from the poll (Cuyer / Duhousset: nape to inner eye corner = eye to lip commissure). Matters at 24 px head length and up, which at 512 is every main subject here (heads 32-87 px).
- **A3 Proportions in head units** (Cuyer ch. IV, Bourgelat and Duhousset, horse): withers height = body length = 2.5 heads; croup height = withers height; depth back-to-belly = 1 head; withers to point of shoulder = 1 head; stifle to hock = 1 head; hock to ground = 1 head; neck width = 0.5 head; humerus = 0.5 head. Of 50 horses measured by Duhousset, 14 were square, 26 shorter than tall and 10 longer, so body length/withers is a range of 0.9-1.15. Code: species.py `HEADS` rows exist for horse / pony / dog / cat. **Add rows for fox, deer, cow, bear and sheep** from the table in section 4, and check `fit_heads` against them.
- **A4 Limb segment ratios by stance** (Cuyer): forearm/humerus index is 74 for man, about 90 for bear, a little under 100 for cat, 100 for dog and 108-116 for horse. Metacarpus is 1/5.5 of the humerus in man, 1/4 in bear, 1/2.5 in dog and 1/1.5 in horse. The scapula gets longer and narrower going from plantigrade to unguligrade. Code: derive segment lengths from the stance enum with these ratios instead of a single `bone` scale.
- **A5 Straight against curve; bears use straight lines** (Hultgren, "Use of line" and "Bear family": "work with as many straight lines as possible ... the tendency is to use too many curves"). The stomach line opposes the leg line. Code: in the 2D silhouette pass, keep the bear's back and front-leg edges straight. Matters at 96 px and up.
- **A6 Scale-dependent caricature** (Hultgren caricature chapters plus the CC0 sprite measurements). As the animal gets smaller, push the key shapes: head 0.5 of withers, ears and tail larger, legs thinner but at least 2 px plus outline. Under 64 px withers, head +0.05 to 0.1; under 32 px, the head is a third of the sprite height. At 512 output this applies to pigeons, small ducks and dogs beside people. Cute ("Kindchenschema" in Hultgren's words): "large head with the eyes set low, giving more forehead ... body short".

### 2.2 Leg types, joints and contact (L)
- **L1 Stance enum** (research 16 rule 3; Cuyer "plantigrades, digitigrades, ungulates"): bear plantigrade (heel down, so the hind foot is a long flat sole of about 0.2 withers), cat / dog / fox digitigrade, horse / cow / deer / sheep unguligrade.
- **L2 Hock height**: horse 0.4 withers (1 head, Cuyer); deer about 0.35; cow 0.3-0.35; dog, cat and fox 0.25-0.3 (measured on Muybridge cat about 0.28 and the CC0 fox sprite about 0.27). The hock must sit visibly above the front wrist line or level with it, never at the belly. Measure the leg mask's rear-most bend point y. Breaks: deer 34 (bend at the belly).
- **L3 Weight-bearing pastern / paw**: under load the toe segment is within 20-30° of vertical for ungulates and the paw is short (0.06-0.08 withers) for digitigrades. The wrist folds backward only on a lifted leg. Breaks: fox 33, where every paw is a 40-50° hook, which reads as a bird foot.
- **L4 Knock-knees and pigeon toes** (Hultgren): hoofed animals are slightly knock-kneed and bears pigeon-toed. In 3/4 view, toe the bear's forepaws in 5-10°. 128 px and up.
- **L5 Walk phase for standing animals** (Muybridge "The Walk"; Egyptian walk phase): a standing or grazing animal looks alive with 3-4 feet down and one fore or hind advanced. The lateral pair on one side leans forward and the other backward. Use this phase for "standing / grazing" instead of four parallel legs. Breaks: comic horse 57, w16_46 cow.
- **L6 Contact**: hooves and paws end exactly on the ground line. Cast shadow at 512: an ellipse 1.2-1.5x the foot width under each planted foot, plus a body shadow 0.6-0.8 body length wide. A wading animal gets a waterline cut and a ripple ring 1.5x leg width. Breaks: deer 34, bear 38, heron 39.

### 2.3 Neck and head carriage per species (N)
- **N1 Standing head height** (Muybridge ox, wapiti, cat; CC0 sprites). Horse: neck 45-55° up, poll 0.5-1 head above the withers. Cow: neck 10-20°, poll at or below the back line, head angled down 45-60°. Deer: neck 35-45°, head level. Fox and dog: neck 25-35°, top of head 0-0.3 head above the back line. Cat walking: the head is lower than the hips. Bear: head at or below shoulder-hump level. Fox 33 breaks this (neck makes the head top about 1 body depth above the back). Deer 34 breaks it (vertical neck).
- **N2 Grazing** (rule 4 above). Muzzle 0.5-1 head ahead of the fore hooves and touching the ground; head at 60-75° to the ground, not vertical; neck straight to slightly convex, 45-60° down. View 84-90° (profile) so the neck and head separate from the forelegs.
- **N3 Tense or alert** (Hultgren, "Mood"): animals "drop lower on their hindquarters ... ears and tail perked up", necks stretched. Tired: "head hangs low; keeping the withers high accents that effect". These are verb modifiers ("alert deer", "tired horse").

### 2.4 Species key shapes (E). These must show at 48 px and up; under 48 px keep the first 3.
- **Horse**: square body (A3); neck as long as the head; mane and tail dark accents; tail falls from the croup in an arc (research 16); ears forward and apart.
- **Cow** (Hultgren, Tuts+, Muybridge ox): straight top line with hip-bone corners; deep box (depth 0.6); short legs; head down at back level; horns or ears horizontal; tail-head bump plus a straight tail with a tuft; udder between the hind legs; dewlap.
- **Deer**: slim deep chest; long thin legs; neck at 35-45°; big ears in a V; white rump and tail patch; antlers about 0.8-1.2 head high for a stag (Muybridge wapiti 1.4 heads). Breaks 34: antlers are twigs at 0.2 head.
- **Fox** (Hultgren): "small, pointed muzzle and nose, slanted eyes, large pointed ears, and small feet"; brush tail 0.6-0.7 body length, held low and straight; white bib, cheeks and tail tip; black stockings and ear backs.
- **Dog**: breed silhouette; the head is 0.4 withers.
- **Cat** (Hultgren): "long and narrow in body, with long, tapering legs ... the neck always appears to blend into the body in one graceful line"; short lower hind leg; hips at or above shoulder height (Muybridge cat).
- **Bear** (Hultgren): "three units", "the high point of the withers breaks the flow" (shoulder hump), straight lines, small round ears, short tail hidden, head small for the body.
- **Sheep** (my synthesis, not sourced to a book): wool body as an oval 1.4-1.6x as long as deep, with a scalloped edge of 6-10 bumps at 128 px; a small head (0.3 body length) projecting forward and down at the front; thin dark legs 0.35-0.4 of height, width 0.07-0.09 body length.
- **Owl**: front-facing; head width 0.9-1.0 of body width and 0.35-0.4 of perched height; eyes forward, each 0.2-0.25 head width; ear tufts on horned owls; tail tip 0.1-0.15 height below the perch; toes over the front of the branch. From memory, not verified. Our owls (36, w16_24) already meet this and read well.
- **Duck swimming** (from memory): the hull is a flat-topped boat, the waterline at 0.3-0.4 of body height, the tail a short upturned point (0.1-0.15 body length), the head on a short upright neck with head top 0.9-1.1 body heights above the water, the bill 0.5 head length. Ours (41) have tails 0.3 body long and flat, which reads as a decoy or loon.
- **Pigeon** (from memory): small head (0.25-0.3 body length); body tilted 20-30° up at the front; short red legs 0.15 height; tail 0.35 total length; iridescent neck patch.
- **Heron** (from memory): body slim and tilted 30-45°; neck in an S, folded at rest; legs 0.45-0.5 of standing height; dagger bill 1.3-1.5 head length. Ours (39) is a round chicken body on one leg.

### 2.5 Poses per verb (P)
- **walking**: lateral-sequence footfalls (research 16 rule 8). For a still, the readable frame is Muybridge's series 1 phase 8: lateral support with the opposite pair swinging (the "reindeer etching" frame). Muybridge: "If two moving feet are seen respectively in advance of, and to the rear of the supporting legs, they are diagonals".
- **grazing**: N2 above, plus a slow walk with 3-4 feet down.
- **running**: horse uses a single-hind push-off or the gathered flight; dog and cat use the rotary extended flight (research 16). Hultgren: "If a horse is taking off in a leap, really stretch its legs".
- **sleeping**: bean curl (research 16 rule 18) for cat, fox and dog; standing doze for horse and cow (head low, one hind hoof tipped).
- **sitting**: cat or dog: pelvis pitched 45-60°, the haunch as a horizontal oval, forelegs vertical columns, tail wrapped round the feet (cat), chest raised. Sitting height is about 1.25-1.4x standing withers.
- **lying**: sphinx (forelegs forward, head up, haunch out) or side-lying. Never a featureless lump: show at least 2 leg runs and the head separated by a neck notch.
- **perched**: feet on the branch, the body's centre of mass over the feet, the tail below the perch.
- **swimming**: the waterline cuts the body (waterfowl 0.3-0.4 of height; a mammal shows only the head and the back ridge).
- **flying**: research 16 rules 20-21.

### 2.6 Fur and feathers as masses (F)
- **F1** (Hultgren, "Brush technique"): a sleek coat is thin, close, even strokes with open highlight areas; a shaggy coat is dry brush. Code: fur `sleek` means a smooth value ramp and one highlight band along the back; `shaggy` means a broken silhouette edge and darker clumps in the shadow. Silhouette breaks are 1-2 px at 512 (2-3 px at 768), on the shadow side and the belly only.
- **F2** Wool, manes, ruffs and bibs are separate value shapes with their own edge. Draw them as masses before any strokes (C5 of the portrait rules, applied to animals).
- **F3** Markings follow the form (Hultgren on zebra stripes: "larger stripes on rear"). Patches on cows wrap round the barrel. They are not flat stamps.

### 2.7 Pixel / small-size simplification (S): CC0 sprite measurements (60x33 horse, 73x53 fox and bear, 16x16 fox, 32x32 cow)
- **S1** Every limb is at least 2 px of fill plus a 1 px dark outline each side. The far legs are one value darker. Hooves and paws are 1-2 px of near-black.
- **S2** The head is 0.45-0.5 of withers height; the eye is 1 px placed on the head's mid line; the ear is 2-5 px.
- **S3** Mane, tail and stockings are the darkest accents and carry the species read.
- **S4** A grazing or eating animal keeps the withers highest; the head is lower than the hooves' top line, ahead of the forelegs.
- **S5** No muscle detail inside sprites under 64 px. Under 32 px fur is implied, not drawn (PixelJoint forum consensus; Tuts+ sprite tutorial: "a distinct silhouette ... not overload it with many details").
At 512 output these rules apply only to animals under about 64 px tall: pigeons, distant ducks, background birds.

## 3. Measurement recipes (all CPU; scripts in out/research20/animals/scripts/)
- **measure.py**: renders through `pydraw.gbuf.gbuffer` (one process, serial) and uses the `obj` / `part` id maps. Per animal it reports: bbox; withers = lowest leg/hoof pixel minus the body part's top; depth = body-part column extent at the body's centre column; clearance = ground minus belly; `leg_runs_mid` and run widths on the scanline halfway between belly and ground; head length = principal-axis length of head+muzzle+nose. Ratios: r_depth, r_clear, r_len, r_head. Output: measure/measures.jsonl and `<key>_part.png`. Birds and the old sheep / cat drawers register no parts, so they need part ids before they can be measured.
- **Grazing reach**: (fore hoof x - muzzle x) / head length, signed in the facing direction. Target 0.5-1.0.
- **Hock height**: in the hind-leg mask, the bend point with the largest deviation from the hip-to-foot chord. Its height over withers should be 0.25-0.4 by stance.
- **Relative scale**: animal withers px / person bbox height px (rule 9 table).
- **Contact**: per planted foot, the px gap to the ground or ground shadow (target 0) and the presence of a darker ellipse within 3 px below.
- **gridcrop.py**: crop + labelled grid for reading landmarks by eye (used for the Muybridge and sprite numbers).

## 4. Measured canon and our renders

Reference measurements (my landmark reads on public-domain Muybridge 1902 plates, pp. 83, 85 and 201; CC0 sprites):

| animal | withers | depth / W | clearance / W | body length / W | head / W | source |
|---|---|---|---|---|---|---|
| horse (canon) | 2.5 heads | 0.40 | 0.6 | 1.0 (0.9-1.15) | 0.40 | Cuyer (Bourgelat, Duhousset) |
| ass, walking | 185 | 0.49 | 0.51 | 0.97 | - | Muybridge p83 |
| ox, walking | 164 | 0.61 | 0.39 | 1.37 | 0.43 | Muybridge p83 |
| wapiti, galloping | 158 | 0.51 | 0.49 | 1.27 | 0.46 | Muybridge p201 |
| domestic cat, walking | 142 (hips 152) | 0.57 | 0.43 | 1.37 | 0.47 | Muybridge p85 |
| bear, galloping (crouched) | about 140 | about 0.67 | about 0.33 | - | - | Muybridge p201 (rough) |
| horse sprite (CC0) | 22 | 0.5 | 0.48 | 1.36 | 0.5 | OGA animated-horse |
| fox sprite (CC0) | 20 | 0.45 | 0.55 | 1.35 | 0.5 | OGA animated-wild-animals |

Our renders (sizes at 512 = 384 x 4/3, or 256 x 2 for w16):

| render | withers px @512 | depth | clear | head | leg runs (widths @384 px) | verdict |
|---|---|---|---|---|---|---|
| 33 fox walking (s0, s1) | 213 | 0.36 | 0.49 | 0.38 | 4 (10-17) | thin body, small head, giraffe neck, hooked black paws, far ear hidden, no bib |
| 34 deer standing, oil | 235-267 | **0.27** | 0.48 | **0.28** | **2** | biped read, vertical neck, twig antlers, stifle at belly, floating |
| 35 horse grazing | 231-236 | 0.40 | 0.54 | 0.40 | **2 (20-23)** | head hangs between forelegs, no neck; good mass proportions |
| 36 owl perched | 229-243 tall | - | - | - | - | reads well (front owl, big eyes, feet on branch) |
| 37 cat sitting, watercolour | 153-160 tall | - | - | - | - | reads as a cat; toy-like 3D face; gbuffer pose 'flying' (verb lost) |
| 38 bear in river | 264-269 | 0.48 | 0.37 | 0.38 | 2-3 (75-103) | fills the frame; one paw hovers; not in the river; legs read as masses |
| 39 heron, sumi-e | 279-313 tall | - | - | - | 1 | chicken body, no S-neck, no water; uniform outline instead of brush |
| 40 dog lying by fire | 127-137 | 0.54 | 0.27 | 0.39-0.53 | **1** | lump; only the collar says dog |
| 41 two ducks, ink | 107-115 x 240-253 | - | - | - | - | read as ducks; tail too long and flat (decoy / loon) |
| 42 sheep, linocut | 227-232 tall | - | - | - | **2** | cloud on two pillars; no head read; reads as a tree / table |
| 51 dog walking (woman) | 184 | 0.39 | 0.47 | 0.39 | 4 | **1.7x too big** for the woman (0.59 of her height) |
| 55 cow led by farmer | 195 | 0.47 | 0.45 | 0.42 | 4 | s1 reads as a pinto horse (long legs, no horns or udder) |
| 57 knight + horse, comic | 159-175 | **0.29** | 0.54 | 0.31 | 4 (7-9) | knight NOT on the horse; stilt legs without hocks; thin body |
| w16_0 dog + girl | 182 | 0.38 | 0.47 | 0.39 | 4 | dog about 0.8 of the girl's height; patchy blob |
| w16_2 horse gallop | 264 | 0.36 | 0.42 | 0.33 | 4 | push-off frame reads; head a little small |
| w16_4 / w16_26 cat sleeping | 174-198 tall | - | - | - | - | **standing cat**: sleeping verb lost |
| w16_22 fox sitting | 314 tall | - | - | - | - | readable but chibi; style mismatch with the scene |
| w16_23 horse grazing | 240 | 0.40 | 0.54 | 0.40 | **2** | same head-between-legs failure as 35 |
| w16_25 deer | 242 | **0.26** | 0.49 | **0.27** | **2** | same as 34 |
| w16_27 retriever running | 270 | 0.38 | 0.38 | 0.39 | 4 | sausage body, paws merge; rotary flight frame acceptable |
| w16_28 ducks | 56-92 x 128-198 | - | - | - | - | read well |
| w16_29 bear + fish, night | 258 tall | - | - | - | - | dark blob; fish floats, not in mouth or paw |
| w16_43 pigeons + man | 54-66 | 0.61-0.63 | 0.27-0.3 | 0.26-0.28 | 1-2 | **2x too big**; blobby; pixel rules S1-S5 apply here |
| w16_46 cow + farmer | 194 | 0.46 | 0.45 | 0.41 | 4 | reads as a horse: no horns, legs too long, no udder |
| w16_48 knight riding | 184 | - | 0.46 | 0.31 | 4 | rider merges with the dark horse (value, not anatomy) |

## 5. Which pydraw path each fix belongs to
- **pydraw/rig/species.py**: depth / belly, `head_len`, `neck_ang`, leg lengths, and new `HEADS` rows for fox, deer, cow, bear and sheep (rules 1, 2, 3, A3, A4, L2).
- **pydraw/rig/creature.py**: graze branch neck and head angles plus yaw (rule 4); `choose_view` requiring 4 leg runs (rule 5); stance-phase pastern limit in the IK (rule 6, L3); walk phase for standing (L5); a species "must show" check (rule 7); lie and sphinx poses (P).
- **pydraw/concepts/zz_creature.py**: add sheep to `COVER` so the rig draws it (rule 5, rule 7).
- **pydraw/rig/bird.py**: duck tail and waterline, heron S-neck and leg canon, pigeon proportions (E); bird part ids in the gbuffer so they can be measured.
- **pydraw/language.py**: pose assignment (cat sitting / sleeping recorded as `flying`; cow and sheep without a pose) (rule 8).
- **characters.py / attach.py**: the rider sits on the saddle for "on a horse" (rule 8).
- **layout.py / world.py**: per-concept real-size table for animals next to people (rule 9).
- **contact / shadow pass and scenes.py**: foot contact, wading waterline, "in a river" placement (rule 10).

## 6. Sources
- Ken Hultgren, *The Art of Animal Drawing* (1950), archive.org item marked Public Domain Mark: https://archive.org/details/the_art_of_animal_drawing (OCR read in full; quotations above are from it).
- Edouard Cuyer, *The Artistic Anatomy of Animals* (1905 English edition), public domain: https://archive.org/details/artisticanatomyo00cuyeuoft (chapter IV Proportions, after Bourgelat 1785, Duhousset 1881, Goubaux and Barrier 1882; the limb-ratio section). Gutenberg #38315 was down for maintenance.
- Eadweard Muybridge, *Animals in Motion* (1902), public domain: https://archive.org/details/animalsmotion00muyb ("The Walk" chapter text; plates on pp. 63, 83, 85 and 201 were measured, the plates themselves are study only).
- Monika Zagrobelna, Envato Tuts+: https://design.tutsplus.com/tutorials/how-to-draw-animals-cows-and-other-bovines--cms-21683 and https://design.tutsplus.com/articles/how-to-draw-animals-birds-their-anatomy-and-how-to-draw-them--vector-21871
- Aaron Blaise, Cartoon Brew: https://www.cartoonbrew.com/educational/aaron-blaise-explains-essentials-animal-drawing-exclusive-video-151911.html (leg bones meeting the hips, compare head size to neck placement, generic animal). The Proko and Creative Bloq Blaise pages were paywalled or cut off.
- CC0 sprites (measurement only), OpenGameArt: /content/animated-horse, /content/animated-wild-animals, /content/various-tiny-animals, /content/16x16-duck, /content/little-lamb, /content/tiny-creatures. URLs and licences are logged in out/research20/animals/dl/SOURCES.txt.
- docs/research16/animals.md (leg types, gaits, silhouette, curl, wings), which this report builds on.
- Not read (from memory and flagged in the text): Jack Hamm, *How to Draw Animals* (no legal full text found); Preston Blair, *How to Animate Film Cartoons* (copyrighted scan only); Laws Guide to Drawing Birds (only the Audubon summary: wrong head size is the usual bird error). The owl, duck, pigeon, heron and sheep canon numbers are my estimates and need checking against PD plates (for example Audubon's *Birds of America*) before they ship.
