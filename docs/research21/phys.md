<!-- research 21, phys lane (physical interactions). Rules: docs/research21/rules/phys.jsonl. Renders and scripts: out/research21/phys/ -->

# Physical interactions: how things touch, hold, support and act on each other

66 rules from 53 sources. pydraw status: done 10, partial 39, missing 17. By priority: P1 17 (missing 7, partial 10, done 0), P2 24 (missing 4, partial 15, done 5), P3 25 (missing 6, partial 14, done 5).

Numbers are ranges across sources. Rules whose sources were not read in this session end in [from memory] (the books' lessons are standard teaching, but page-exact claims were not re-checked).

## What the renders show

36 interaction prompts rendered at 512 (seed 0) and 6 at 1024 (out/research21/phys/r512, r1024; 2x2 sheets in grids/; prompt list prompts.txt; traces *.log with -v). Grouped by failure:

- **The relation exists in the parse but the layout breaks it (A1).** p01 knight on a horse in front of a castle: layout seats the knight at saddle height, then the in_front_of rule moves the horse 280 px to the right without its rider. Control x01 without the castle puts the knight in the saddle. One subtree-move helper fixes the dev60 knight.
- **The verb never becomes a contact (A2, A3).** p08 painter: no relation parsed, no brush. p10 'pulling a wagon' -> holding, wagon lifted to the chest. p12 drinking: cup and saucer float at the face. p14 feeding a horse: giant apple on the grass, horse looks away. p15 cat on her lap: girl stands, cat stands on the wall rail. p20 tug of war: rope is a coil on the ground. p33 writing at a desk: no desk, envelope floats. p35 basket on her head: basket over her face. p27 footprints, p25 'in the wind', p26 'draped' and p06 'leading': unknown or unused words.
- **Props are planted, not held (D2).** p18 sword and p06 pitchfork stand in the ground beside the hand (still open from research 20); p36 the fishing rod is a pole stuck in the ground away from the boy; p31 the dog's stick points straight out of the snout.
- **Wrong size between holder and held (D5).** Cup 2.5x, apple 13x, the thrown ball a beach ball; umbrella canopy 0.9 stature and offset from the head (D3).
- **Seats (C2, C6).** p03 bench drawn front 3/4 with the sitter seen from behind (faces the backrest, as research 20 found); p13 guitar player's feet hang above the floor (chair seat ~0.35 stature).
- **What works.** p02 dog walking with a slack leash from fist to collar; p04 kite string from the hand; p09 box carried at the belly with knees bent; p13 guitar on the lap with the fretting hand on the neck; p19 pusher leaning 20 deg with a straight back leg; p21 cup centred in its saucer; p22 a believable book stack; p23 fruit in a bowl (rim occlusion, dome heap); p24 lantern hanging plumb from a limb; contact shadows in nearly every pixel and still-life render.
- **Physics composites lost downstream.** p28 the steam is simulated, then the still-life painter lists the composite as 'bill, cup' and draws a second mug with no steam; p29 the pour stream lands on a glass placed on the grass; p26 the draped towel is drawn as a flat slab.
- 1024 px shows the same layouts (layout is size independent); the only new information is the size of the seat gap (p13 feet 6-8 px above the rug).

## Top 15 rules

1. **A1 relation tree: move the host, move what it carries** (phys-001, P1, missing). Every 'on / riding / held / sitting on / in / leaning on / tied to' binding is an edge in a support tree (host -> child). Any layout step that changes a host's x, y or scale must apply the same transform to all of its descendants in the same step (transform the subtree, never one node). After layout, assert for each edge that the child's contact point lies on the host's contact surface. [from memory]
   - Params: contact_tolerance <= 2 px at 512, <= 3 px at 1024; order place host -> place children -> any later move = subtree move. Measure: for every bound pair in the claim file: |child.contact_xy - host.surface_xy| in px; count of bound pairs whose boxes do not overlap.
   - Where: pydraw/layout.py (the in_front_of / behind placement loop, ~line 738-752, moves `it.x` of a host without moving `o for o in insts if o.bound is it`); one shared helper move_subtree(it, dx, dy, k). Seen: p01 knight on a horse: trace says 'person sits on horse at y=329' with person x=121 but the horse is then moved to x=400 by 'horse in_front_of castle'; the knight floats in the seated pose at saddle height beside the horse (r512/p01.png). Same failure in research 20 dev60 57 s0/s1. Control r512/x01_nocastle.png ('a knight on a horse, comic illustration', no castle): person x=256 = horse x=256 and the knight sits in the saddle, so the in_front_of move of the host is the cause.
2. **A2 every interaction verb compiles to a contact list** (phys-002, P1, partial). Map each verb to the set of contacts that make it true, as (body part, target part, kind) triples, before posing: ride = (pelvis, saddle, sit) + (hands, reins/neck, grip) + (feet, stirrups/flanks, hang); lead = (hand, rope, power grip) + (rope, halter, tie); push = (both palms, object's near face at 0.5-0.9 of hip height, press); pull = (both hands, handle/rope, power grip) with the object on its ground; read = (hands, book edges, pinch) + (gaze, page); drink = (hand, cup handle or body) + (rim, lips); paint = (hand, brush, precision) + (brush tip, canvas face); play guitar = (body, thigh/lap) + (fret hand, neck) + (pick hand, strings at the sound hole); pet = (palm, animal back/head, rest); feed = (flat palm, animal muzzle); hug = (arms, other torso, wrap); lean = (shoulder or back + hip, wall, rest) + (feet, ground). Pose the rig by IK to those targets; reject the layout if any contact is unmet on the id buffer.
   - Params: contact_check id(part) adjacent to id(target) within 2 px; min_contacts every listed triple. Measure: per prompt: listed contacts satisfied / total, from the id buffer plus rig joint export.
   - Where: pydraw/actions.py VERBS + characters.py HOLD_VERBS give pose/action, rig/human.py ARMS 'at'/'world' targets exist; no per-verb contact list and no check (rig/check.py checks only joint signs). Seen: p08 painter has no brush and no relation was parsed ('painting at' -> no relation line in the trace); p10 'pulling a wagon' became 'holding' and the wagon is lifted to the chest; p12 the cup and saucer hang in the air beside the face; p14 the apple is a giant ball on the grass far from both child and horse; p20 tug-of-war rope is a coil on the ground.
3. **A3 liftable vs ground-bound objects** (phys-003, P1, missing). Before turning a verb into 'holding', test liftability: an object can be held aloft only if its real mass <= 0.25 of the holder's mass (one hand <= 0.05) and its largest dimension <= 0.6 of the holder's stature. Wheeled, rooted or heavy objects (wagon, cart, wheelbarrow, piano, boat, car, rock bigger than the torso) stay on their own ground contact; the verbs pull / push / drag / tow / lean on create a reach contact to a handle instead.
   - Params: one_hand_mass <= 5% body mass (~3 kg adult); two_hand_carry <= 25% body mass; max_carried_size <= 0.6 stature; pull_verbs pull, drag, tow, haul, push, wheel, roll. Measure: held object's bottom row vs the ground line: a ground-bound object must touch the ground (gap <= 2 px).
   - Where: pydraw/layout.py relation rewrite (~line 238-246: rel 'toward'/'uses' -> 'holding' when height < 0.8 m); needs a mass/wheels fact per concept. Seen: p10 'a boy pulling a wagon': trace 'person + small wagon -> holding'; the wagon floats at chest height, wheels off the ground.
4. **C1 riding: the rider sits IN the saddle with ear-shoulder-hip-heel on one vertical** (phys-014, P1, partial). Rider pelvis on the saddle's lowest point (A1/B7), trunk vertical (+-10 deg; galloping or jumping: 20-45 deg forward with seat raised), ear-shoulder-hip-heel within 0.05 stature of one vertical, thigh angled down-forward 35-55 deg from vertical, knee bent 60-100, lower leg hanging against the horse's barrel just behind the girth, heel lower than toe. Hands 5-15 cm (0.03-0.08 stature) above and in front of the withers, elbows bent 60-90 holding reins. Near leg overlaps the barrel; far leg hidden except the foot below the belly. Rider stature vs horse: a 1.6-1.8 m adult on a 1.5-1.65 m horse puts the rider's head top 0.85-1.1 of the withers height above the withers.
   - Params: trunk vertical +-10 (walk), 20-45 forward (gallop); thigh 35-55 deg from vertical; knee 60-100 deg; hands_above_withers 0.03-0.08 stature; head_above_withers 0.85-1.1 withers height. Measure: rig export of rider and mount: rider hip within 3 px of the saddle top; ear/shoulder/hip/heel x spread; near leg drawn over the barrel id.
   - Where: rig/human.py solve(opts astride=True, seat_y) bends the legs astride; layout.py SEATS makes a person on a horse sit; no saddle anchor from the creature rig, no rein contact, A1 bug breaks it. Seen: p01 knight on horse (comic): knight in a seated pose floating beside the horse; legs in the astride shape. Research 20: w16_48 rider too big for the horse.
5. **C2 sitting: buttocks at the back of the seat, facing where the seat faces** (phys-015, P1, partial). Seat contact = ischial point on the seat, 0.05-0.15 of the seat depth from the backrest; trunk against or within 0.05 stature of the backrest, tilted back 5-20 deg; thighs along the seat (0-15 deg up toward the knees), knees at the seat's front edge, shins to the floor (knee 80-110 deg), feet flat. The figure faces the seat's front: the body yaw equals the seat yaw (+-20 deg). For a bench shown front 3/4, the sitter is shown front 3/4 too, backrest BEHIND the torso. Seat height 0.24-0.27 stature (41-45 cm for an adult). [from memory]
   - Params: seat_height 0.24-0.27 stature; knee 80-110 deg; back_lean 5-20 deg; yaw_match +-20 deg. Measure: rig export vs host: body yaw vs seat yaw; pelvis within the seat box; backrest id behind the torso id.
   - Where: rig/human.py P['seat'] puts the pelvis at seat_y; layout.py SEATS -> sitting; figure view/facing not tied to the seat's facing (concepts/indoor.py chairs are front 3/4, vehicles.py bench front 3/4). Seen: p03 'old man sitting on a bench' (watercolor): the bench is drawn front 3/4 and the man is seen from behind, sitting on its front edge facing the backrest (same as research 20 dev60 52). p13 guitar man on a chair: front 3/4 matched, sits correctly.
6. **D2 a held prop's axis passes through the fist; long props are held, not planted** (phys-020, P1, partial). Attach the prop to the hand frame, not to the ground: the grip point (handle, hilt, shaft at 0.4-0.6 of its length for staffs and tools, end for leashes/ropes/kite strings) sits at the fist centre; the prop rotates with the forearm. A prop that touches the ground must be justified by the verb (a cane tip, a leaning rake) and then the hand still holds its top. Sword at rest: point down 10-40 deg in front of the feet or up over the shoulder, never vertical on its own. [from memory]
   - Params: grip_point hilt / handle; staffs 0.4-0.6 of length; tools near the end + mid; fist_offset <= 0.3 hand width. Measure: id buffer: prop id touches hand id; prop box does not touch the ground unless the verb is cane/lean.
   - Where: attach.py / characters.py prop anchoring; research 20 people.md rule 9 (still open). Seen: p18 'a knight holding a sword': sword stands vertical on the grass beside the knight's hand; p06 farmer: pitchfork planted upright beside her, not held; research 20 55 and w16_6 same.
7. **D5 objects are scaled to the hand that holds them** (phys-023, P1, partial). Held objects keep real size relative to the holder (hand length = 0.105-0.11 stature): cup height 0.05-0.06 stature (0.5-0.6 hand); book 0.12-0.15 stature tall; beach ball 0.2-0.3; tennis ball 0.04; apple 0.045; sword 0.5-0.6; umbrella shaft 0.5; guitar 0.55-0.6; pencil/brush 0.1-0.17; kite 0.5-0.6. Never apply illustration size compression between holder and held. [from memory]
   - Params: hand_len 0.105-0.11 stature; cup 0.05-0.06; book 0.12-0.15; apple 0.045; sword 0.5-0.6; guitar 0.55-0.6. Measure: held object box height / holder stature vs table.
   - Where: concepts carry real heights; layout.py size compression exempts some bound pairs ('riders and their mounts keep real proportions'), held things handled per case. Seen: p12 the cup is about one head tall (~0.13 stature, 2.5x too big); p11 the 'ball' is a beach ball 0.3 stature (fine for a beach ball, but a thrown ball to a dog is a 0.04 tennis ball); p14 the apple is 0.6 of the child's height, lying on the grass.
8. **E1 leash and lead rope: tension decides the curve** (phys-028, P1, partial). A line between hand and collar/halter is a catenary whose sag depends on the relation: led / pulling / tug: taut, sag <= 2% of the span (a straight line); walking together: slack, sag 8-20%; tied and resting: 15-30% with the lowest point possibly on the ground. The line leaves the hand from the fist (D2), reaches the collar behind the jaw or the halter's chin ring. Leading an animal: the leader walks at its shoulder or ahead of the head, the rope 0.3-1.0 stature long. [from memory]
   - Params: taut_sag <= 2% span; slack_sag 8-20%; resting_sag 15-30%; lead_length 0.3-1.0 stature. Measure: fit a parabola to the line pixels: sag / span; endpoints within 2 px of hand and collar.
   - Where: pydraw/tether.py draw_px: fixed sag 12% (chain 8%) whatever the relation; characters.py walking a dog draws a leash; 'leading' draws none. Seen: p02 woman walking her dog: leash from her fist to the collar with a slack sag (correct); p06 farmer leading a cow: no rope at all, hand on the cow's forehead; research 20 dev60 55 same.
9. **E2 feeding and petting: flat palm, animal comes to the hand** (phys-029, P1, missing). Feeding: palm flat and up with the food on it, arm extended 0.6-0.9, held below the animal's muzzle; the animal lowers its head 20-60 deg so the muzzle touches the food; the feeder stands at the animal's shoulder or head, not behind. Petting: palm down on the animal's head, neck or back, fingers following the fur direction; a cat or small dog on a lap is petted on the back with the forearm resting along it. The animal's ears relaxed and eyes toward the person or half closed. [from memory]
   - Params: arm_ext 0.6-0.9 reach; head_drop 20-60 deg; food_size apple 0.045 stature. Measure: food id between hand id and muzzle id (touching both); hand id on the animal id for petting.
   - Where: actions.py VERBS (feed action exists for pose) + a contact in characters.py; creature.py head pitch target. Seen: p14 'a child feeding a horse an apple': the child stands 60 px from the horse with both arms out, the horse faces away, the apple is a 0.6-stature ball on the grass in the foreground; p15 'a girl petting a cat on her lap': she stands; the cat stands on the dado rail behind her.
10. **B2 moving and effortful figures put the CoM outside the feet, toward the force** (phys-008, P1, partial). Push: trunk lean 25-45 deg forward from vertical, the push line passes from the rear heel through the hip and shoulder to the hands (one straight line), rear leg nearly straight (knee 0-15), front knee bent 30-60, hands at chest to hip height. Pull: lean back 10-35 deg, arms straight along the rope or handle, heels dug in in front of the CoM, knees bent 20-50. Lift: back straight and tipped 20-45 deg, knees bent 60-100, load within 0.15 stature of the shins. Effort is shown by how far the CoM leaves the feet: heavier = more lean.
   - Params: push_lean 25-45 deg; pull_lean_back 10-35 deg; lift_back_tilt 20-45 deg, knees 60-100; push_line_straightness rear ankle-hip-shoulder-wrist within 15 deg of a line. Measure: rig export: trunk angle, knee angles, collinearity of ankle-hip-shoulder-wrist.
   - Where: rig/pose.py G_ACT 'push' (sag 20 deg, back leg straight) and 'carry'; no 'pull', 'drag', 'lift', 'tug' gestures. Seen: p19 man pushing a cart: lean ~20 deg, back leg straight, reads as pushing (best of the set) but lighter than a heavy cart needs; p20 tug of war: both stand upright with no rope in hand; p10 'pulling' not posed at all.
11. **B3 two figures that act on each other share one force line** (phys-009, P1, missing). When two bodies push, pull, lift or hug each other, draw them as one gesture: the force line runs from one figure's support foot through the contact into the other's support foot. Tug of war: both lean away from the rope's centre by the same 15-35 deg, the rope is one straight line through all four fists at 0.45-0.55 stature height. Pushing contest: both lean in, shoulders or palms meeting at the middle. Hug: the two trunks lean together 5-15 deg and overlap 0.3-0.6 of the smaller torso width. [from memory]
   - Params: tug_lean 15-35 deg each, mirrored; rope_height 0.45-0.55 stature; hug_overlap 0.3-0.6 torso width. Measure: rig export of both figures: lean angles mirrored within 10 deg; rope points collinear within 2 px.
   - Where: characters.py pair staging (holding hands exists); new pair gestures in rig/pose.py G_ACT. Seen: p20 'two children playing tug of war with a rope': two upright figures 160 px apart, the rope drawn as a coil on the ground between them; research 20 w16_5 mother hugging child: arms as sticks through the mother.
12. **D1 grip type from object shape and task** (phys-019, P1, partial). Choose the grip from the object, then pose the hand: (a) power cylindrical: handles, shafts, ropes, leashes, umbrella, sword, bat, broom, pitchfork, oars - all four fingers wrapped round, thumb over, object axis across the palm at 60-90 deg to the forearm (ulnar tilt makes a sword or bat point forward-up); (b) hook: bag handles, pail bail, basket handle, suitcase - fingers curled, thumb free, arm straight down; (c) precision pinch / tripod: brush, pen, pencil, spoon, cup handle, a card, a flower stem - thumb + 1-2 finger pads, the object exits between thumb and index at 30-60 deg to the forearm; (d) flat palm support: tray, plate, book open on the palm, apple offered to a horse - palm up, fingers flat; (e) two-hand: long tools (rake, broom, oar, sword two-handed, rope pulled) with hands 0.2-0.4 of the tool's length apart; (f) spherical: ball, apple, cup body - fingers spread round.
   - Params: power_axis_to_forearm 60-90 deg; precision_axis_to_forearm 30-60 deg; two_hand_spacing 0.2-0.4 tool length. Measure: rig export: prop axis vs forearm angle; prop axis passes through the fist centre within 0.3 hand width.
   - Where: rig/human.py hand(B, s, wri, col, near) draws relax/grip/open kinds; pose 'hands' tuple ('grip','open'); no grip type per object, prop axis not constrained. Seen: p17 umbrella: the hook handle sits in the hand (good), but the shaft is not vertical over the head (see D3); p18 sword stands planted with the hand beside the crossguard, not wrapped; p13 guitar: fret hand reaches the neck (good).
13. **H1 wind: one direction for every loose thing** (phys-039, P1, missing). Pick a wind vector (default: from the side opposite the main figure's facing, or the side named). Then every loose thing streams downwind at a consistent angle from its root: hair and scarf 30-80 deg off vertical, skirt and coat hem pressed against the windward legs (revealing the leg shape) and fluttering out on the leeward side in 2-4 waves, flags and kites downwind, smoke bent over, grass and tree tops leaning 5-20 deg, the figure leaning into the wind 5-15 deg. Speed scales all angles together.
   - Params: hair_angle 30-80 deg (strong), 10-30 (breeze); figure_lean 5-15 deg into the wind; grass_lean 5-20 deg. Measure: sign agreement of the dominant orientation of hair / cloth / smoke / grass strokes.
   - Where: atmos.py wind() draws gust streaks and leaves only; figure/hairlayout.py has no wind; a scene['wind'] vector consumed by hair, cloth, grass, smoke and the gesture lean. Seen: p04 'a girl flying a kite on a windy hill': gust streaks in the sky, but her hair and skirt hang still and she stands straight; p25 a woman with long hair walking in the wind: hair hangs straight, coat still, no lean, and no gust streaks ('wind' is not in atmos.WINDY, only windy/breezy/gusty...).
14. **D6 drinking and eating: hand-to-mouth arc** (phys-024, P1, missing). Drinking: cup rim at the lower lip, cup tilted 20-60 deg (more as it empties), the head tipped back 5-20 deg, the elbow raised forward, the free hand on the table or holding the saucer at waist height. At rest between sips: cup at chest height 0.15-0.25 stature in front of the sternum, or on its saucer on the table within forearm reach. Eating: utensil from plate to mouth, the plate within 0.2-0.3 stature of the body edge on the table, seated at the table (table top 0.40-0.45 stature, seat 0.25).
   - Params: cup_tilt 20-60 deg; head_back 5-20 deg; table_reach plate 0.2-0.3 stature from the body. Measure: cup rim within 2 px of the mouth landmark (drinking) or cup on a host surface (resting).
   - Where: rig/pose.py (drink gesture with world hand target at the mouth), layout.py: 'at a table' -> sitting at it. Seen: p12: woman stands beside the table; the cup on its saucer floats in the air at her nose, not in her hand.
15. **N1 a physical-interaction critic on the claim file** (phys-060, P1, missing). Extend the wave-19 claim file with: per relation edge (host, child, kind, contact points), per figure the rig joints, CoM and contact points, per prop the axis and grip point. Then score automatically: contacts met (A2), subtree integrity (A1), CoM inside the hull (B1), grip through the fist (D2), held-object size ratio (D5), seat yaw match (C2), line sag vs relation (E1), occlusion order at contacts (A5), wind sign agreement (H1), contact dL (I1).
   - Params: report per prompt a list of failed checks with px numbers. Measure: the checks themselves.
   - Where: tools/ or bench/critic12 (new phys checks fed by gbuf.py claims + rig export). Seen: all failures in this report would be caught by checks A1, A2, A3, C2, D2, D5.

## All rules by lesson

### A. The relation graph: contacts before drawing

- **phys-001 A1 relation tree: move the host, move what it carries** [P1, missing; sources LOOMISCI, EISNERCSA, SUPPORT; size all; applies to people, animals, objects]
  - Rule: Every 'on / riding / held / sitting on / in / leaning on / tied to' binding is an edge in a support tree (host -> child). Any layout step that changes a host's x, y or scale must apply the same transform to all of its descendants in the same step (transform the subtree, never one node). After layout, assert for each edge that the child's contact point lies on the host's contact surface. [from memory]
  - Params: contact_tolerance <= 2 px at 512, <= 3 px at 1024; order place host -> place children -> any later move = subtree move
  - Measure: for every bound pair in the claim file: |child.contact_xy - host.surface_xy| in px; count of bound pairs whose boxes do not overlap
  - pydraw: missing (pydraw/layout.py (the in_front_of / behind placement loop, ~line 738-752, moves `it.x` of a host without moving `o for o in insts if o.bound is it`); one shared helper move_subtree(it, dx, dy, k))
  - Evidence: p01 knight on a horse: trace says 'person sits on horse at y=329' with person x=121 but the horse is then moved to x=400 by 'horse in_front_of castle'; the knight floats in the seated pose at saddle height beside the horse (r512/p01.png). Same failure in research 20 dev60 57 s0/s1. Control r512/x01_nocastle.png ('a knight on a horse, comic illustration', no castle): person x=256 = horse x=256 and the knight sits in the saddle, so the in_front_of move of the host is the cause.

- **phys-002 A2 every interaction verb compiles to a contact list** [P1, partial; sources ASK, EISNEREA, STANCH, LOOMISCI; size all; applies to people, animals, props]
  - Rule: Map each verb to the set of contacts that make it true, as (body part, target part, kind) triples, before posing: ride = (pelvis, saddle, sit) + (hands, reins/neck, grip) + (feet, stirrups/flanks, hang); lead = (hand, rope, power grip) + (rope, halter, tie); push = (both palms, object's near face at 0.5-0.9 of hip height, press); pull = (both hands, handle/rope, power grip) with the object on its ground; read = (hands, book edges, pinch) + (gaze, page); drink = (hand, cup handle or body) + (rim, lips); paint = (hand, brush, precision) + (brush tip, canvas face); play guitar = (body, thigh/lap) + (fret hand, neck) + (pick hand, strings at the sound hole); pet = (palm, animal back/head, rest); feed = (flat palm, animal muzzle); hug = (arms, other torso, wrap); lean = (shoulder or back + hip, wall, rest) + (feet, ground). Pose the rig by IK to those targets; reject the layout if any contact is unmet on the id buffer.
  - Params: contact_check id(part) adjacent to id(target) within 2 px; min_contacts every listed triple
  - Measure: per prompt: listed contacts satisfied / total, from the id buffer plus rig joint export
  - pydraw: partial (pydraw/actions.py VERBS + characters.py HOLD_VERBS give pose/action, rig/human.py ARMS 'at'/'world' targets exist; no per-verb contact list and no check (rig/check.py checks only joint signs))
  - Evidence: p08 painter has no brush and no relation was parsed ('painting at' -> no relation line in the trace); p10 'pulling a wagon' became 'holding' and the wagon is lifted to the chest; p12 the cup and saucer hang in the air beside the face; p14 the apple is a giant ball on the grass far from both child and horse; p20 tug-of-war rope is a coil on the ground.

- **phys-003 A3 liftable vs ground-bound objects** [P1, missing; sources ASK, EISNEREA, WINTER; size all; applies to people, props]
  - Rule: Before turning a verb into 'holding', test liftability: an object can be held aloft only if its real mass <= 0.25 of the holder's mass (one hand <= 0.05) and its largest dimension <= 0.6 of the holder's stature. Wheeled, rooted or heavy objects (wagon, cart, wheelbarrow, piano, boat, car, rock bigger than the torso) stay on their own ground contact; the verbs pull / push / drag / tow / lean on create a reach contact to a handle instead.
  - Params: one_hand_mass <= 5% body mass (~3 kg adult); two_hand_carry <= 25% body mass; max_carried_size <= 0.6 stature; pull_verbs pull, drag, tow, haul, push, wheel, roll
  - Measure: held object's bottom row vs the ground line: a ground-bound object must touch the ground (gap <= 2 px)
  - pydraw: missing (pydraw/layout.py relation rewrite (~line 238-246: rel 'toward'/'uses' -> 'holding' when height < 0.8 m); needs a mass/wheels fact per concept)
  - Evidence: p10 'a boy pulling a wagon': trace 'person + small wagon -> holding'; the wagon floats at chest height, wheels off the ground.

- **phys-004 A4 an interaction needs a visible gap or a clear overlap, never a tangent** [P2, missing; sources LOOMISCI, MATEU, EISNERCSA; size all; applies to people, animals, objects]
  - Rule: Two shapes that interact must either overlap decisively (the nearer one covers >= 15% of the farther one's width at the contact) or be separated by a clear gap (>= 1.5x the outline width, >= 3 px at 512). Contours that just kiss (tangent: shared boundary run of 1-3 px, or edges aligned within 2 px over > 10 px) are moved: push the child into overlap if they are in contact, or apart if not. [from memory]
  - Params: overlap_min >= 0.15 of the smaller shape's width; gap_min >= 3 px at 512, >= 5 px at 1024; tangent contour distance < 2 px over > 10 px of length without overlap
  - Measure: on the id buffer, for each pair of ids: overlap fraction, minimum gap and length of near-tangent contour runs
  - pydraw: missing (new check in pydraw/layout.py after placement (tangent pass), plus a critic metric)
  - Evidence: p19 the pusher's hands stop near the cart handle ends (reads as almost touching, not pushing); p16 the leaning man stands flat in front of the wall so wall and body share an edge without a visible lean contact.

- **phys-005 A5 depth order follows contact: what wraps is in front, what supports is behind** [P2, partial; sources HOGFIG, DRAWABOX, MATEU, LOOMISCI; size all; applies to people, animals, props, still life]
  - Rule: Draw order at a contact is fixed by the geometry, not by the entity list: a gripping hand covers the prop's near side and the prop covers the far fingers; a rider's near leg covers the horse's barrel and the horse's barrel covers the far leg; a lap object covers the thighs; a hugging arm passes in front of the other torso and its forearm disappears behind the far side; a cup covers the saucer's back rim and is covered by nothing. Implement as per-part z: split each contact into a near half (z - eps) and far half (z + eps) of the host. [from memory]
  - Params: near_far_split by the host's centre plane facing the camera; eps 0.01 of the host depth
  - Measure: id-buffer order checks: near-leg id above host id at their overlap, far-leg id hidden by host where they overlap
  - pydraw: partial (stilllife.py point-splat z-buffer does it for objects in containers; figures and animals are painted per object far-to-near (compose: 'drew N objects far-to-near'), so a rider or a prop is all in front or all behind)
  - Evidence: p21 the spoon's bowl lies under the saucer's rim (saucer drawn over it, i.e. the saucer rests on the spoon); p09 the box covers the forearms entirely (arms should pass to the sides of the box and the hands cover its near edges).

- **phys-006 A6 interacting figures look at the shared target** [P2, partial; sources EISNERCSA, STANCH, IOL; size >= 40 px figures; applies to people, animals]
  - Rule: Staging: in a two-party interaction, both heads turn toward the contact point or each other (gaze line within 20 deg of the target), and the bodies open toward it (pelvis yaw within 45 deg). An animal being fed, petted or led points its muzzle at the hand or leader (head lowered for a person shorter than its withers). [from memory]
  - Params: gaze_err <= 20 deg; body_open pelvis yaw toward the partner <= 45 deg off; animal_head_drop muzzle at the hand height when hand is below the withers
  - Measure: angle between head yaw/gaze vector (rig export) and the vector to the target joint
  - pydraw: partial (layout.py 'toward' -> face_target; characters.py walking a dog; no head aim for animals at a hand)
  - Evidence: p11 the dog faces the girl (good); p14 the horse looks away from the child and the apple; p12 the drinker looks up and away from her cup.

### B. Weight and balance

- **phys-007 B1 centre of mass over the support polygon (static)** [P2, done; sources LOOMISFIG, ASK, SUPPORT, WINTER, HAMPTON; size >= 40 px figures; applies to people, animals]
  - Rule: For a still, standing, sitting or leaning figure, compute the combined centre of mass of body + carried loads (segment table) and project it to the ground: it must fall inside the convex hull of all contacts (feet, a hand on a wall, a cane tip, the seat). If outside, move the pelvis toward the hull (not the feet). Loads count: a box in front of the chest moves the CoM forward, so the trunk leans back; a pail in one hand makes the trunk lean the other way.
  - Params: margin CoM inside the hull by >= 0.05 foot length; load_mass carried box 0.05-0.25 body mass
  - Measure: rig export: CoM.x vs hull of contact points (side and front projections)
  - pydraw: done (rig/pose.py gbal (Winter mass table, 'static verbs slide the trunk over the support hull') and human.solve contacts)
  - Evidence: p09 carrying a heavy box: knees soft and feet apart, but the trunk is near vertical behind the box (gesture says sag -9); reads acceptable. p16 leaning man: CoM outside the feet would need the wall as a contact, but the wall is not part of the hull.

- **phys-008 B2 moving and effortful figures put the CoM outside the feet, toward the force** [P1, partial; sources ASK, EISNEREA, MARVEL, BLAIR, FORCE; size >= 40 px figures; applies to people]
  - Rule: Push: trunk lean 25-45 deg forward from vertical, the push line passes from the rear heel through the hip and shoulder to the hands (one straight line), rear leg nearly straight (knee 0-15), front knee bent 30-60, hands at chest to hip height. Pull: lean back 10-35 deg, arms straight along the rope or handle, heels dug in in front of the CoM, knees bent 20-50. Lift: back straight and tipped 20-45 deg, knees bent 60-100, load within 0.15 stature of the shins. Effort is shown by how far the CoM leaves the feet: heavier = more lean.
  - Params: push_lean 25-45 deg; pull_lean_back 10-35 deg; lift_back_tilt 20-45 deg, knees 60-100; push_line_straightness rear ankle-hip-shoulder-wrist within 15 deg of a line
  - Measure: rig export: trunk angle, knee angles, collinearity of ankle-hip-shoulder-wrist
  - pydraw: partial (rig/pose.py G_ACT 'push' (sag 20 deg, back leg straight) and 'carry'; no 'pull', 'drag', 'lift', 'tug' gestures)
  - Evidence: p19 man pushing a cart: lean ~20 deg, back leg straight, reads as pushing (best of the set) but lighter than a heavy cart needs; p20 tug of war: both stand upright with no rope in hand; p10 'pulling' not posed at all.

- **phys-009 B3 two figures that act on each other share one force line** [P1, missing; sources FORCE, STANCH, EISNEREA; size >= 40 px figures; applies to people, people+animals]
  - Rule: When two bodies push, pull, lift or hug each other, draw them as one gesture: the force line runs from one figure's support foot through the contact into the other's support foot. Tug of war: both lean away from the rope's centre by the same 15-35 deg, the rope is one straight line through all four fists at 0.45-0.55 stature height. Pushing contest: both lean in, shoulders or palms meeting at the middle. Hug: the two trunks lean together 5-15 deg and overlap 0.3-0.6 of the smaller torso width. [from memory]
  - Params: tug_lean 15-35 deg each, mirrored; rope_height 0.45-0.55 stature; hug_overlap 0.3-0.6 torso width
  - Measure: rig export of both figures: lean angles mirrored within 10 deg; rope points collinear within 2 px
  - pydraw: missing (characters.py pair staging (holding hands exists); new pair gestures in rig/pose.py G_ACT)
  - Evidence: p20 'two children playing tug of war with a rope': two upright figures 160 px apart, the rope drawn as a coil on the ground between them; research 20 w16_5 mother hugging child: arms as sticks through the mother.

- **phys-010 B4 the supporting side squashes, the free side stretches** [P3, partial; sources HAMPTON, BRIDGCA, FORCE, IOL; size >= 60 px figures; applies to people, animals]
  - Rule: On a weight-bearing figure, the side of the torso over the weight leg is the pinched side (shorter contour, a crease at the waist) and the other side is stretched (long smooth contour); the weight hip rides up 5-15 deg. When carrying a load on one side, the loaded side shoulder drops and the opposite side pinches. The same for an animal: the leg under the most weight is straight, the shoulder over it is pushed up. [from memory]
  - Params: pinch_ratio pinched contour length 0.8-0.92 of the stretched; hip_tilt 5-15 deg
  - Measure: torso contour lengths left vs right on the silhouette
  - pydraw: partial (rig/pose.py contrapposto (gcontra) tilts the pelvis and shoulders; the drawn torso contour stays symmetric)
  - Evidence: p02, p17 walking/standing women show level torsos; contrapposto appears only in hips.

- **phys-011 B5 leaning on a support adds it to the base** [P2, missing; sources LOOMISFIG, VILPPU, SUPPORT; size >= 40 px figures; applies to people]
  - Rule: A figure leaning on a wall, post, fence, table or cane has two support regions: the feet and the leaning contact (shoulder blade, hip, forearm, palm). Lean angle from vertical 8-25 deg; feet stand 0.15-0.35 stature away from the wall's base; the contact on the wall sits at 0.55-0.85 stature height. Stage it in profile or 3/4 so the wedge of air between the legs and the wall is visible. Crossed ankles or one bent leg with the sole against the wall are the classic relaxed variants. [from memory]
  - Params: lean 8-25 deg; feet_offset 0.15-0.35 stature; contact_height 0.55-0.85 stature; view profile to 3/4 (yaw 45-90)
  - Measure: rig export: trunk angle, feet-to-wall distance in stature units; id buffer: figure touches wall id at the contact height
  - pydraw: missing (pydraw/rig/pose.py (new 'lean_on' gesture); layout.py places the figure beside the wall, not in front of it)
  - Evidence: p16 'a man leaning against a wall': the man stands upright-ish in front of the wall face (front view), feet at its base; nothing shows that the wall carries any weight.

- **phys-012 B6 a load on the head keeps the spine upright** [P3, missing; sources HEADLOAD, MUYBRIDGE; size >= 40 px figures; applies to people]
  - Rule: Head loads (basket, jar, bundle) sit centred over the spine (load centre within 0.05 stature of the head's vertical axis), the neck straight and the trunk vertical (+-5 deg); one or two hands touch the load's rim, the elbow raised above the shoulder. [from memory]
  - Params: load_offset <= 0.05 stature; trunk vertical +-5 deg; hand 1-2 hands on the rim
  - Measure: rig export: head-load box centre vs head axis
  - pydraw: missing (rig/pose.py (carry_head gesture) + attach.py anchor on the head top)
  - Evidence: p35 'a woman carrying a basket on her head': the basket floats in front of her face, its bottom at eye level, no hand on it, her head hidden

- **phys-013 B7 animals carry riders and loads over the forelegs** [P1, partial; sources HULTGREN, FORCEANI, MUYBRIDGE, EQUIT; size >= 60 px animals; applies to animals]
  - Rule: A horse carries the rider just behind the withers, over the lowest point of the back, so the combined CoM stays between fore and hind legs and closer to the forelegs (55-60% of the weight on the forelegs). The saddle's deepest point sits 0.20-0.35 of body length behind the withers. Pack loads hang either side of the spine, symmetric.
  - Params: saddle_from_withers 0.20-0.35 body length; foreleg_share 0.55-0.60
  - Measure: rider pelvis x relative to withers and croup joints
  - pydraw: partial (rig/creature.py has withers / croup joints; attach.py seat anchors for vehicles (SEAT table); rider x not tied to the withers (see A1))
  - Evidence: p01: the rider is not on the horse at all.

- **phys-065 B8 straights against curves: the supporting side is straight** [P3, partial; sources FORCE, HAMPTON, STANCH; size >= 60 px; applies to people, animals, ropes]
  - Rule: Draw the line that carries force as a straight (the weight leg, the back of a pushing arm, the rear leg of a pull, a taut rope) and the opposite contour as a curve; a body under load shows one long straight from the ground contact up into the load. Lines that carry no force (a hanging arm, a slack leash) are curved. [from memory]
  - Params: straight_dev <= 2% of the segment length; curve_bow 5-15% of length
  - Measure: contour curvature along force-carrying limbs vs free limbs
  - pydraw: partial (rig/pose.py push gesture (back leg straight); drawn limbs are capsules (both sides equally straight))
  - Evidence: p19 pusher's rear leg straight (good); p20 rope coil (no force line).

### C. Seats: riding, sitting, lying, cycling

- **phys-014 C1 riding: the rider sits IN the saddle with ear-shoulder-hip-heel on one vertical** [P1, partial; sources EQUIT, HULTGREN, MUYBRIDGE; size >= 40 px rider; applies to people+horse, people+donkey, people+camel, people+elephant]
  - Rule: Rider pelvis on the saddle's lowest point (A1/B7), trunk vertical (+-10 deg; galloping or jumping: 20-45 deg forward with seat raised), ear-shoulder-hip-heel within 0.05 stature of one vertical, thigh angled down-forward 35-55 deg from vertical, knee bent 60-100, lower leg hanging against the horse's barrel just behind the girth, heel lower than toe. Hands 5-15 cm (0.03-0.08 stature) above and in front of the withers, elbows bent 60-90 holding reins. Near leg overlaps the barrel; far leg hidden except the foot below the belly. Rider stature vs horse: a 1.6-1.8 m adult on a 1.5-1.65 m horse puts the rider's head top 0.85-1.1 of the withers height above the withers.
  - Params: trunk vertical +-10 (walk), 20-45 forward (gallop); thigh 35-55 deg from vertical; knee 60-100 deg; hands_above_withers 0.03-0.08 stature; head_above_withers 0.85-1.1 withers height
  - Measure: rig export of rider and mount: rider hip within 3 px of the saddle top; ear/shoulder/hip/heel x spread; near leg drawn over the barrel id
  - pydraw: partial (rig/human.py solve(opts astride=True, seat_y) bends the legs astride; layout.py SEATS makes a person on a horse sit; no saddle anchor from the creature rig, no rein contact, A1 bug breaks it)
  - Evidence: p01 knight on horse (comic): knight in a seated pose floating beside the horse; legs in the astride shape. Research 20: w16_48 rider too big for the horse.

- **phys-015 C2 sitting: buttocks at the back of the seat, facing where the seat faces** [P1, partial; sources LOOMISFIG, PANERO, DREYFUSS, FIGSIT; size >= 40 px figures; applies to people on chairs, benches, stools, sofas]
  - Rule: Seat contact = ischial point on the seat, 0.05-0.15 of the seat depth from the backrest; trunk against or within 0.05 stature of the backrest, tilted back 5-20 deg; thighs along the seat (0-15 deg up toward the knees), knees at the seat's front edge, shins to the floor (knee 80-110 deg), feet flat. The figure faces the seat's front: the body yaw equals the seat yaw (+-20 deg). For a bench shown front 3/4, the sitter is shown front 3/4 too, backrest BEHIND the torso. Seat height 0.24-0.27 stature (41-45 cm for an adult). [from memory]
  - Params: seat_height 0.24-0.27 stature; knee 80-110 deg; back_lean 5-20 deg; yaw_match +-20 deg
  - Measure: rig export vs host: body yaw vs seat yaw; pelvis within the seat box; backrest id behind the torso id
  - pydraw: partial (rig/human.py P['seat'] puts the pelvis at seat_y; layout.py SEATS -> sitting; figure view/facing not tied to the seat's facing (concepts/indoor.py chairs are front 3/4, vehicles.py bench front 3/4))
  - Evidence: p03 'old man sitting on a bench' (watercolor): the bench is drawn front 3/4 and the man is seen from behind, sitting on its front edge facing the backrest (same as research 20 dev60 52). p13 guitar man on a chair: front 3/4 matched, sits correctly.

- **phys-016 C3 the seat sinks under the sitter** [P3, missing; sources IOL, FIGSIT, BLAIR; size >= 60 px figures; applies to people, animals on soft surfaces]
  - Rule: Soft seats (sofa, armchair, bed, cushion, saddle pad, grass) deform under contact: depress the seat top by 3-10% of the cushion thickness under the pelvis and widen it with a 2-4 px dark crease line curving around the hips; the sitter's buttocks and thighs flatten (bottom contour flat over the contact width). Hard seats (bench, stool, rock) do not deform, but the flesh does. [from memory]
  - Params: sink 3-10% of cushion depth (soft); 0 (hard); crease 1-3 px dark curve, 1.2-1.6x hip width
  - Measure: row profile of the seat top under the pelvis vs elsewhere
  - pydraw: missing (concepts/indoor.py (sofa, armchair, bed) + a contact pass in formlight.contact)
  - Evidence: p13 chair, p03 bench: hard seats (n/a); research 20 dev60 40 dog lying on a rug: no indentation (minor).

- **phys-017 C4 lying: the body follows the support and the head is on something** [P2, partial; sources LOOMISFIG, VILPPU, HULTGREN; size >= 40 px; applies to people, animals]
  - Rule: A lying person or animal touches its support along the whole side: no gap between body and bed/ground longer than 0.1 body length except under the neck and knees; the head rests on a pillow, arm or the ground; the upper arm or leg droops over the lower one (gravity on free limbs). A sleeping cat on a sill: curled (bean shape) or sphinx, tail along the sill, never standing. [from memory]
  - Params: max_gap <= 0.1 body length; curl cat sleep 270-330 deg curl
  - Measure: gap profile between the lowest body row and the support top
  - pydraw: partial (rig/human.py lie poses; rig/creature.py lie/curl; language.py pose overwrites (research 20 found 'flying' for sleeping cats))
  - Evidence: p30 cat sleeping on a windowsill: now lying on the sill with z's (research 20 had it standing), but not curled; the legs hang in the air over the edge instead of tucked

- **phys-018 C5 cycling: three contacts** [P2, partial; sources BIKEFIT, MUYBRIDGE; size >= 40 px; applies to people+bicycle]
  - Rule: A cyclist touches the bike at 3 places: pelvis on the saddle, both hands on the bars, both feet on the pedals (one forward-down, one back-up, cranks 180 deg apart). Knee angle at the lowest pedal 25-35 deg short of straight; trunk lean 20-45 deg (city 10-20, road 40-60); arms slightly bent. Bike and rider share one ground: both tyres touch it. [from memory]
  - Params: knee_at_bottom 145-155 deg (25-35 short of straight); trunk_city 10-30 deg forward; crank_phase 180 deg
  - Measure: rig export: wrists on bar points, ankles on pedal circle, pelvis on saddle
  - pydraw: partial (layout.py SEATS includes bicycle -> sitting; attach.py; no pedal / bar targets)
  - Evidence: p32 girl riding a bicycle: seated over the frame, hands reach toward the bars, legs straight down near the crank (no knee bend, no pedal phase); reads as riding at 512

- **phys-064 C6 feet reach the floor or a rest** [P2, partial; sources PANERO, DREYFUSS, LOOMISFIG; size >= 40 px; applies to people seated]
  - Rule: A seated adult's feet touch the floor (seat height <= the popliteal height, 0.24-0.27 stature) or rest on a rung, footrest or the other knee; only children (seat > their popliteal height) and people on high stools or walls let feet dangle, and then the shins hang vertical with toes pointing down 20-40 deg. [from memory]
  - Params: popliteal 0.24-0.27 stature; dangle_toe 20-40 deg down
  - Measure: gap between the lowest foot pixel and the floor contact row at the foot's depth (target 0 px for adults on chairs)
  - pydraw: partial (rig/human.py P['feet']=='ground' drops seated shins to the floor; chair seat height comes from the chair concept and not from the sitter's legs)
  - Evidence: r1024/p13 guitar player on a chair: seat at ~0.35 stature, the feet hang 6-8 px above the rug; at 512 the same gap is 3-4 px.

- **phys-066 C7 several sitters share a seat at a spacing** [P3, missing; sources PANERO, NEUFERT, LOOMISCI; size >= 40 px; applies to people seated in groups]
  - Rule: People sharing a bench or sofa each take 0.25-0.35 stature of seat width (hip breadth plus space), overlap in depth by turning 10-30 deg toward each other when talking, and all pelvises sit on the same seat top line; a bench for 2-3 people is 0.7-1.1 stature long. [from memory]
  - Params: per_sitter 0.25-0.35 stature; bench_len 0.7-1.1 stature (2-3 seats)
  - Measure: pelvis y spread on a shared seat <= 2 px; spacing in stature units
  - pydraw: missing (layout.py SEATS (one sitter per seat today); characters.py pair staging)
  - Evidence: research 20 w16_1 bench at chest height, 52 bench too big; no multi-sitter prompt tested here.

### D. Grip and props

- **phys-019 D1 grip type from object shape and task** [P1, partial; sources GRASP, CUTKOSKY, NAPIER, HOGHANDS, BRIDGHANDS; size >= 60 px figures (below: mitten rule); applies to people with props]
  - Rule: Choose the grip from the object, then pose the hand: (a) power cylindrical: handles, shafts, ropes, leashes, umbrella, sword, bat, broom, pitchfork, oars - all four fingers wrapped round, thumb over, object axis across the palm at 60-90 deg to the forearm (ulnar tilt makes a sword or bat point forward-up); (b) hook: bag handles, pail bail, basket handle, suitcase - fingers curled, thumb free, arm straight down; (c) precision pinch / tripod: brush, pen, pencil, spoon, cup handle, a card, a flower stem - thumb + 1-2 finger pads, the object exits between thumb and index at 30-60 deg to the forearm; (d) flat palm support: tray, plate, book open on the palm, apple offered to a horse - palm up, fingers flat; (e) two-hand: long tools (rake, broom, oar, sword two-handed, rope pulled) with hands 0.2-0.4 of the tool's length apart; (f) spherical: ball, apple, cup body - fingers spread round.
  - Params: power_axis_to_forearm 60-90 deg; precision_axis_to_forearm 30-60 deg; two_hand_spacing 0.2-0.4 tool length
  - Measure: rig export: prop axis vs forearm angle; prop axis passes through the fist centre within 0.3 hand width
  - pydraw: partial (rig/human.py hand(B, s, wri, col, near) draws relax/grip/open kinds; pose 'hands' tuple ('grip','open'); no grip type per object, prop axis not constrained)
  - Evidence: p17 umbrella: the hook handle sits in the hand (good), but the shaft is not vertical over the head (see D3); p18 sword stands planted with the hand beside the crossguard, not wrapped; p13 guitar: fret hand reaches the neck (good).

- **phys-020 D2 a held prop's axis passes through the fist; long props are held, not planted** [P1, partial; sources HOGHANDS, BRIDGHANDS, MARVEL, SLYNYRD; size all; applies to people with props]
  - Rule: Attach the prop to the hand frame, not to the ground: the grip point (handle, hilt, shaft at 0.4-0.6 of its length for staffs and tools, end for leashes/ropes/kite strings) sits at the fist centre; the prop rotates with the forearm. A prop that touches the ground must be justified by the verb (a cane tip, a leaning rake) and then the hand still holds its top. Sword at rest: point down 10-40 deg in front of the feet or up over the shoulder, never vertical on its own. [from memory]
  - Params: grip_point hilt / handle; staffs 0.4-0.6 of length; tools near the end + mid; fist_offset <= 0.3 hand width
  - Measure: id buffer: prop id touches hand id; prop box does not touch the ground unless the verb is cane/lean
  - pydraw: partial (attach.py / characters.py prop anchoring; research 20 people.md rule 9 (still open))
  - Evidence: p18 'a knight holding a sword': sword stands vertical on the grass beside the knight's hand; p06 farmer: pitchfork planted upright beside her, not held; research 20 55 and w16_6 same.

- **phys-021 D3 umbrella: canopy centred over the head, shaft through the fist** [P2, partial; sources GURNEYCL, HOGHANDS, LOOMISCI; size >= 40 px; applies to people with umbrella]
  - Rule: The canopy centre sits over the head (horizontal offset <= 0.25 canopy radius), canopy bottom 0.05-0.2 stature above the head, shaft vertical or tilted into the wind/rain direction <= 25 deg, hand on the shaft at shoulder to chin height (elbow bent 60-100). Canopy diameter 0.55-0.65 stature for an adult umbrella. Rain stops at the canopy: a dry zone under it; a darker wet edge drip line falls from the canopy rim.
  - Params: centre_offset <= 0.25 canopy radius; diameter 0.55-0.65 stature; hand_height shoulder to chin
  - Measure: canopy centroid x vs head x; rain streak pixels inside the canopy's shadow column = 0
  - pydraw: partial (umbrella concept drawn in the hand (attach); canopy placed at the hand, not at the head)
  - Evidence: p17: the hand holds the hook at chest height to the side, the canopy centre is ~0.7 canopy radius to the right of the head and the canopy is ~0.9 stature wide; rain falls on her head.

- **phys-022 D4 hand-size ladder for grips** [P2, partial; sources SLYNYRD, HOGHANDS, PROKOHANDS; size all (sizes in px of the hand); applies to people with props]
  - Rule: Below 5 px hand width the grip is drawn as a skin blob crossed by the prop (the prop's line passes through the blob and continues both sides); 5-11 px: mitten + thumb with the prop entering between them; >= 12 px: 4 finger arcs on the near side, thumb over the prop, the prop's far side hidden by the fingers. The prop line keeps the same angle on both sides of the hand (no kink). [from memory]
  - Params: blob < 5 px; mitten 5-11 px; fingers >= 12 px
  - Measure: colinearity of the prop's two visible segments either side of the hand (angle diff <= 5 deg, offset <= 1 px)
  - pydraw: partial (rig/human.py hand() has size-dependent drawing (px argument))
  - Evidence: p02 leash leaves the hand at the fist (good, blob level); p17 umbrella hook visible in the hand at ~10 px (good).

- **phys-023 D5 objects are scaled to the hand that holds them** [P1, partial; sources PANERO, DREYFUSS, HOGHANDS; size all; applies to people with props]
  - Rule: Held objects keep real size relative to the holder (hand length = 0.105-0.11 stature): cup height 0.05-0.06 stature (0.5-0.6 hand); book 0.12-0.15 stature tall; beach ball 0.2-0.3; tennis ball 0.04; apple 0.045; sword 0.5-0.6; umbrella shaft 0.5; guitar 0.55-0.6; pencil/brush 0.1-0.17; kite 0.5-0.6. Never apply illustration size compression between holder and held. [from memory]
  - Params: hand_len 0.105-0.11 stature; cup 0.05-0.06; book 0.12-0.15; apple 0.045; sword 0.5-0.6; guitar 0.55-0.6
  - Measure: held object box height / holder stature vs table
  - pydraw: partial (concepts carry real heights; layout.py size compression exempts some bound pairs ('riders and their mounts keep real proportions'), held things handled per case)
  - Evidence: p12 the cup is about one head tall (~0.13 stature, 2.5x too big); p11 the 'ball' is a beach ball 0.3 stature (fine for a beach ball, but a thrown ball to a dog is a 0.04 tennis ball); p14 the apple is 0.6 of the child's height, lying on the grass.

- **phys-024 D6 drinking and eating: hand-to-mouth arc** [P1, missing; sources MUYBRIDGE, PANERO, ASK; size >= 40 px; applies to people eating, drinking]
  - Rule: Drinking: cup rim at the lower lip, cup tilted 20-60 deg (more as it empties), the head tipped back 5-20 deg, the elbow raised forward, the free hand on the table or holding the saucer at waist height. At rest between sips: cup at chest height 0.15-0.25 stature in front of the sternum, or on its saucer on the table within forearm reach. Eating: utensil from plate to mouth, the plate within 0.2-0.3 stature of the body edge on the table, seated at the table (table top 0.40-0.45 stature, seat 0.25).
  - Params: cup_tilt 20-60 deg; head_back 5-20 deg; table_reach plate 0.2-0.3 stature from the body
  - Measure: cup rim within 2 px of the mouth landmark (drinking) or cup on a host surface (resting)
  - pydraw: missing (rig/pose.py (drink gesture with world hand target at the mouth), layout.py: 'at a table' -> sitting at it)
  - Evidence: p12: woman stands beside the table; the cup on its saucer floats in the air at her nose, not in her hand.

- **phys-025 D7 reading and writing: the page faces the reader** [P2, partial; sources CORNELL, PANERO, LOOMISCI; size >= 40 px; applies to people reading, writing]
  - Rule: Book held with both hands at the lower corners or one hand under the spine, 0.18-0.24 stature in front of the face (33-40 cm), page plane tilted 30-60 deg toward the eyes, head down 15-30 deg so the gaze hits the page; seated is the default posture for 'reading' (bench, chair, ground against a tree trunk). Writing: seated at a desk (desk 0.42-0.45 stature), forearm on the desk, pen in tripod grip at 45-60 deg to the paper, the other hand flat on the paper. [from memory]
  - Params: book_dist 0.18-0.24 stature; page_tilt 30-60 deg to the gaze; head_down 15-30 deg; pen_angle 45-60 deg
  - Measure: rig export: head pitch, book centre distance, gaze ray hits the page box
  - pydraw: partial (actions.py 'reading' -> action=read (book at the chest); pose stays standing)
  - Evidence: p07 child reading under a tree: standing upright, book held flat at the chest, gaze level; the tree trunk is a hand's width away and unused as a back rest. p33 man at a chair writing a letter: no desk, the envelope floats at his chest, no pen.

- **phys-026 D8 playing instruments: body contacts per instrument** [P3, partial; sources GUITAR, MUYBRIDGE, LOOMISCI; size >= 40 px; applies to people with instruments]
  - Rule: Guitar: lower bout on the right thigh (or left for classical) of a seated player, neck rising 10-45 deg toward the fretting hand, fretting hand at 0.6-0.9 of the neck length from the body, strumming forearm over the upper bout with the hand at the sound hole. Violin: body on the left shoulder under the jaw, bow at 90 deg to the strings. Flute: horizontal to the right at the lips. Piano: seated, forearms horizontal, hands on the keys at elbow height. [from memory]
  - Params: guitar_neck_rise 10-45 deg; fret_hand 0.6-0.9 neck length; violin_bow ~90 deg to strings
  - Measure: hand ids on the instrument id at the listed parts
  - pydraw: partial (characters.py hold verbs (playing, strumming) + concepts/objects4 instruments)
  - Evidence: p13 man playing guitar on a stool: guitar on the lap, neck rising toward the left hand: correct at 512.

- **phys-027 D9 throwing and catching: the extreme pose** [P2, partial; sources ASK, IOL, MUYBRIDGE, MARVEL; size >= 40 px; applies to people, people+dog]
  - Rule: Pick the most readable moment: wind-up (throwing hand far back at or above shoulder height, the trunk turned away 30-60 deg, weight on the back foot, the free arm pointing at the target) or release (arm forward, weight on the front foot, rear heel up). The ball stays in the throwing hand at wind-up, or is 0.5-2 stature ahead in the air on the line to the target at release, with a short arc. Catcher: hands open toward the ball, eyes on it.
  - Params: windup_trunk_turn 30-60 deg; release_ball_dist 0.5-2 stature; ball_size tennis 0.04 stature
  - Measure: ball id inside the hand id (wind-up) or on the hand-to-target line (release)
  - pydraw: partial (rig/pose.py G_ACT 'throw' exists (wound up))
  - Evidence: p11 'a girl throwing a ball to a dog': she holds a beach ball at her chest in a stand pose; the throw gesture did not fire.

### E. Animals with people

- **phys-028 E1 leash and lead rope: tension decides the curve** [P1, partial; sources CATENARY, HULTGREN, MUYBRIDGE; size >= 20 px; applies to people+dog, people+cow, people+horse, boats]
  - Rule: A line between hand and collar/halter is a catenary whose sag depends on the relation: led / pulling / tug: taut, sag <= 2% of the span (a straight line); walking together: slack, sag 8-20%; tied and resting: 15-30% with the lowest point possibly on the ground. The line leaves the hand from the fist (D2), reaches the collar behind the jaw or the halter's chin ring. Leading an animal: the leader walks at its shoulder or ahead of the head, the rope 0.3-1.0 stature long. [from memory]
  - Params: taut_sag <= 2% span; slack_sag 8-20%; resting_sag 15-30%; lead_length 0.3-1.0 stature
  - Measure: fit a parabola to the line pixels: sag / span; endpoints within 2 px of hand and collar
  - pydraw: partial (pydraw/tether.py draw_px: fixed sag 12% (chain 8%) whatever the relation; characters.py walking a dog draws a leash; 'leading' draws none)
  - Evidence: p02 woman walking her dog: leash from her fist to the collar with a slack sag (correct); p06 farmer leading a cow: no rope at all, hand on the cow's forehead; research 20 dev60 55 same.

- **phys-029 E2 feeding and petting: flat palm, animal comes to the hand** [P1, missing; sources HULTGREN, MUYBRIDGE, EISNERCSA; size >= 40 px; applies to people+horse, people+goat, people+dog, people+cat]
  - Rule: Feeding: palm flat and up with the food on it, arm extended 0.6-0.9, held below the animal's muzzle; the animal lowers its head 20-60 deg so the muzzle touches the food; the feeder stands at the animal's shoulder or head, not behind. Petting: palm down on the animal's head, neck or back, fingers following the fur direction; a cat or small dog on a lap is petted on the back with the forearm resting along it. The animal's ears relaxed and eyes toward the person or half closed. [from memory]
  - Params: arm_ext 0.6-0.9 reach; head_drop 20-60 deg; food_size apple 0.045 stature
  - Measure: food id between hand id and muzzle id (touching both); hand id on the animal id for petting
  - pydraw: missing (actions.py VERBS (feed action exists for pose) + a contact in characters.py; creature.py head pitch target)
  - Evidence: p14 'a child feeding a horse an apple': the child stands 60 px from the horse with both arms out, the horse faces away, the apple is a 0.6-stature ball on the grass in the foreground; p15 'a girl petting a cat on her lap': she stands; the cat stands on the dado rail behind her.

- **phys-030 E3 animal on a lap or in arms** [P2, partial; sources HULTGREN, LOOMISFIG; size >= 40 px; applies to people+cat, people+dog, people+lamb]
  - Rule: A lap requires a seated holder: the animal lies or sits on the thighs (its belly along the thigh tops), the holder's near forearm over its back, the far hand under or behind it. In arms: the animal's chest against the holder's chest, the holder's forearm under its rump, its forelegs over the arm or shoulder. The animal is at real size (cat 0.15-0.2 of the holder's stature in length). [from memory]
  - Params: cat_len 0.25-0.3 stature incl. body, 0.15-0.2 without tail
  - Measure: animal id overlaps the thigh / forearm ids; holder pose seated for 'lap'
  - pydraw: partial (characters.py ~line 1122 'cradle' rule (holding a puppy / cat in her arms))
  - Evidence: p15: 'on her lap' produced a standing girl and a standing cat on the wall rail.

- **phys-031 E4 a dog carries in its mouth across the jaw** [P3, partial; sources HULTGREN, MUYBRIDGE; size >= 40 px; applies to dogs, animals carrying]
  - Rule: A stick, bone, ball or toy in a dog's mouth sits behind the canine teeth: a stick crosswise, perpendicular to the muzzle within 20 deg, centred within 0.2 of its length, sticking out 0.3-0.8 head lengths each side; head up, tail up. [from memory]
  - Params: cross_angle 70-110 deg to the muzzle; overhang 0.3-0.8 head length per side
  - Measure: prop id overlaps the muzzle id; angle of the prop vs the muzzle axis
  - pydraw: partial (actions.py 'carrying a key in its beak' (mouth/beak holds))
  - Evidence: p31 dog carrying a stick: a short stick stands vertical at the tip of the snout like a cigarette, not crosswise in the jaws

### F. Things resting on, in and hanging from things

- **phys-032 F1 stable stacking: each item rests on the one below, CoM over the contact** [P2, partial; sources SUPPORT, ROBERTSON, DRAWABOX, LOOMISSD; size all; applies to still life, objects]
  - Rule: Stacked things (books, plates, boxes, stones): each item's bottom face lies on the top face of the one below (gap 0, no interpenetration); the CoM of everything above any item projects inside that item's top face (offsets 0-15% of width per layer; a big overhang needs a bigger item below); bigger and heavier items at the bottom in 70-90% of real stacks; per-layer rotation 0-12 deg. 'X on top' places X on the topmost face, centred within 0.3 of its width. [from memory]
  - Params: layer_offset 0-15% width; rotation 0-12 deg; on_top_centre within 0.3 width
  - Measure: per layer: contact gap px; CoM-inside-support test from boxes
  - pydraw: partial (physics.py h_pile (rigid bodies dropped and settled); stilllife.py arrange)
  - Evidence: p22 'a stack of books with an apple on top': the stack is good (offsets, slight rotation, contact shadow) but the apple stands on the table leaning on the stack, not on top.

- **phys-033 F2 contents sit IN containers** [P2, done; sources ROBERTSON, GURNEYCL, DRAWABOX; size all; applies to still life]
  - Rule: Fruit in a bowl: the rim occludes the lower 30-60% of the front fruits; the heap rises 0.3-0.6 of the bowl height above the rim in a dome; every fruit touches 2-3 neighbours or the wall and sits in a hollow between them; the contents take the container's cast shadow inside the back wall. Flowers in a vase: stems converge into the neck. A cup on a saucer: the cup's base centred in the saucer's well (offset <= 0.1 saucer radius), saucer diameter 1.6-2.0 cup base. A spoon rests on the saucer behind the cup or fully on the table, never under the saucer.
  - Params: rim_occlusion 30-60% of front fruit; dome 0.3-0.6 bowl height; saucer_ratio 1.6-2.0x cup base
  - Measure: id buffer order at container/content boundaries; saucer and cup centroids
  - pydraw: done (stilllife.py heap(), open_vessel(), point-splat z-buffer (contents in the bowl, back wall, front wall over the heap))
  - Evidence: p21 cup centred on the saucer with contact shadow (good) but the spoon passes under the saucer rim (A5); p23 bowl of fruit: rim covers the lower part of the front fruits, dome heap, contact shadow: correct.

- **phys-034 F3 hanging things hang plumb from a visible support** [P3, done; sources CATENARY, GILLAND, LOOMISSD; size all; applies to objects, lanterns, signs, laundry, fruit on trees]
  - Rule: A hanging object's suspension point and centre of mass are on one vertical (+-3 deg in still air; in wind, tilted downwind by 5-25 deg). Cords: a single-point hang is a straight vertical line; a two-point hang (bunting, washing line, hammock, leash) is a catenary with sag 5-25% of span. The support (branch, hook, beam) is drawn and thick enough: branch thickness >= 0.15 of the lantern width at the hang point, bending 2-8% of its length downward toward its tip. [from memory]
  - Params: plumb +-3 deg (still air); wind_tilt 5-25 deg; two_point_sag 5-25% span; branch_droop 2-8% length
  - Measure: cord pixels fit: vertical for one point, parabola for two; support id adjacent to the cord top
  - pydraw: done (attach.py _hang + draw_cord (lantern hanging from a branch: branch becomes a limb from the frame edge, lantern on a cord))
  - Evidence: p24 lantern hanging from a branch: limb across the frame, the lantern hangs plumb under it on a short rigid rod (good)

- **phys-035 F4 cloth over a support: drop and pipe folds from the support edges** [P3, done; sources HOGDRAP, PROKODRAP, GURNEYCL; size >= 40 px cloth; applies to cloth, still life, interiors]
  - Rule: Cloth on a chair back, table, line or arm: it lies flat on top surfaces, breaks over each edge (the edge line shows as a crisp ridge), and falls vertically in pipe folds that start at the support corners and widen downward; corners of a tablecloth form cone (drop) folds; the hem is a wavy line with 3-7 waves per metre of edge; length below the edge set by the cloth size; the cloth's shadow side is the inside of each pipe.
  - Params: pipe_spacing 0.08-0.2 of the hanging width; hem_waves 3-7 per metre
  - Measure: vertical value stripes below the support edge (count of light-dark pairs)
  - pydraw: done (physics.py h_drape (mass-spring cloth dropped on the host); stilllife.py _cloth)
  - Evidence: p26 towel draped over a chair: the cloth sim runs (trace) but the drawn towel is a flat striped slab over the chair back with a straight lower edge; no pipe folds, no fall below the back rail

- **phys-061 F5 loose material obeys gravity: it settles on upward faces and piles at its angle of repose** [P3, partial; sources GURNEYJ, LOOMISSD, SUPPORT; size all; applies to snow, sand, leaves, still life crumbs]
  - Rule: Snow, sand, leaves, dust, crumbs and water drops collect on surfaces facing up (normal within 45 deg of up) and never on undersides; a pile of loose grains (sand, sugar, gravel, grain) has flanks at 30-35 deg; snow on a roof or branch is thickest at the middle of a flat run and rounds over the edges with a small overhang (0.2-0.5 of its thickness); drops gather at the lowest point of an edge before falling. [from memory]
  - Params: repose 30-35 deg; upward_normal within 45 deg of up; overhang 0.2-0.5 layer thickness
  - Measure: material pixels vs normal-facing-up mask from gbuf
  - pydraw: partial (atmos.py snowcap (snow on tops); research 19 nature lane)
  - Evidence: p27 cabin roof: snow only as a thin dotted line on the ridge and eaves; the roof plane stays brown in a snowfall.

### G. Cloth on bodies (Hogarth's seven folds)

- **phys-036 G1 folds start at tension points and radiate** [P3, partial; sources HOGDRAP, PROKODRAP, LOOMISFIG; size >= 60 px figures; applies to people]
  - Rule: On a clothed figure, place folds only where cloth is pulled or compressed: tension folds radiate from support points (shoulders, chest/bust apex, hip bones, bent knee and elbow tips, a hand gripping the cloth) toward the next support; compression folds pile on the inside of bends. Free areas between supports stay quiet (no folds). At 512: 1-3 fold lines per garment segment over 60 px figures, none under 40 px.
  - Params: folds_per_segment 0 (<40 px), 1-3 (60-200 px), 3-6 (>200 px); anchor_points shoulder, bust, hip, knee, elbow, grip
  - Measure: fold stroke endpoints within 0.1 limb length of an anchor joint
  - pydraw: partial (figure/style_* garment shading; rig/human.py _folds(n=8))
  - Evidence: p02, p17 coats show no folds at knee or elbow; p08 skirt one fold line (fine at that size).

- **phys-037 G2 the seven fold types by situation** [P3, missing; sources HOGDRAP, PROKODRAP; size >= 100 px figures / cloth; applies to people, cloth]
  - Rule: Pick the fold type from the situation: pipe = cloth hanging from one support (skirt from the hips, curtain, tablecloth side) - parallel tubes widening downward; zigzag = compressed cloth on the inside of a bent joint (behind the knee, inside the elbow, pushed-up sleeve) - alternating V's 3-7 per bend; spiral = cloth wrapped around a cylinder in motion (sleeve on a raised arm, trouser leg on a turned calf) - diagonal curves 25-45 deg; half-lock = at a change of direction of a tube (bent elbow / knee outside) - a fold that folds back over itself, one per joint; diaper = cloth hung between two supports (cowl neck, a sling, a cape between shoulders, a hammock) - nested U's hanging between the points; drop = cloth falling off an edge or point (corner of a tablecloth, end of a scarf) - a twisting cone; inert = cloth lying on the ground or slumped (a shirt on a bed, a hem pooled on the floor) - flat irregular shapes with no direction.
  - Params: zigzag_per_bend 3-7; spiral_angle 25-45 deg; diaper_U_count 2-5
  - Measure: classifier on fold stroke orientation per region vs the expected type
  - pydraw: missing (figure/style_paint.py, style_ink.py garment passes (a fold planner keyed on joint angles from the rig export))
  - Evidence: p09 the carrier's sleeves and trousers: no zigzag at the bent knees; p13 seated guitar player: trousers smooth over the bent knee.

- **phys-038 G3 gravity on garments and hair at rest** [P3, partial; sources HOGDRAP, ASK, IOL; size >= 60 px; applies to people, animals (manes, ears)]
  - Rule: Loose things hang straight down from their last support when the body is still: hair falls vertically past the shoulders (except where it rests on them), skirts hang from the widest hip point, scarf ends hang plumb, sleeves sag below a raised arm. On a bent-over figure, hair and loose clothing fall toward the ground, away from the body, not along the spine.
  - Params: plumb +-5 deg at rest
  - Measure: direction of hair / hem strands vs gravity in the rig frame
  - pydraw: partial (figure/hairlayout.py (hair shapes fixed to the head frame; no gravity when the head tilts))
  - Evidence: research 20: bent figures were not drawn (upright poses); untested here.

### H. Wind and follow-through

- **phys-039 H1 wind: one direction for every loose thing** [P1, missing; sources ASK, IOL, GILLAND, GURNEYJ; size all; applies to people, animals, plants, smoke, cloth]
  - Rule: Pick a wind vector (default: from the side opposite the main figure's facing, or the side named). Then every loose thing streams downwind at a consistent angle from its root: hair and scarf 30-80 deg off vertical, skirt and coat hem pressed against the windward legs (revealing the leg shape) and fluttering out on the leeward side in 2-4 waves, flags and kites downwind, smoke bent over, grass and tree tops leaning 5-20 deg, the figure leaning into the wind 5-15 deg. Speed scales all angles together.
  - Params: hair_angle 30-80 deg (strong), 10-30 (breeze); figure_lean 5-15 deg into the wind; grass_lean 5-20 deg
  - Measure: sign agreement of the dominant orientation of hair / cloth / smoke / grass strokes
  - pydraw: missing (atmos.py wind() draws gust streaks and leaves only; figure/hairlayout.py has no wind; a scene['wind'] vector consumed by hair, cloth, grass, smoke and the gesture lean)
  - Evidence: p04 'a girl flying a kite on a windy hill': gust streaks in the sky, but her hair and skirt hang still and she stands straight; p25 a woman with long hair walking in the wind: hair hangs straight, coat still, no lean, and no gust streaks ('wind' is not in atmos.WINDY, only windy/breezy/gusty...).

- **phys-040 H2 follow-through: soft parts lag the motion** [P3, partial; sources ASK, IOL, W12P, BLAIR; size >= 40 px; applies to people, animals]
  - Rule: In a moving figure (walk, run, jump, ride), soft and loose parts trail opposite to the motion: hair, ears, tails, scarves, coat tails and manes stream back 10-60 deg off their rest direction, more for faster motion; when the body rises the soft parts are down (Williams' counteraction), when it lands they are up.
  - Params: trail 10-60 deg by speed
  - Measure: orientation of the soft-part strokes vs the motion vector
  - pydraw: partial (rig/creature.py mane streams back at speed (critic8); human hair has no motion lag)
  - Evidence: p02 walking woman: ponytail hangs still; fine at walking speed.

### I. Shadow and light at contact

- **phys-041 I1 occlusion (contact) shadow is the darkest value, thinnest, at the contact line** [P2, done; sources GURNEYCL, ROBERTSON, CTRLPAINT, GURNEYJ; size all; applies to all touching things]
  - Rule: Where two surfaces meet (foot on ground, cup on saucer, rider on saddle, hand on a shoulder, apple on books), paint a thin dark accent along the contact: darker than any cast shadow (L* 5-15 below the cast shadow), 1-3 px tall at 512 (2-5 at 1024), hard edged at the contact and fading over 0.1-0.3 of the object's width. It exists even in overcast light when cast shadows vanish.
  - Params: dL_vs_cast -5..-15 L*; height 1-3 px @512, 2-5 @1024; fade 0.1-0.3 object width
  - Measure: local contact_dL: mean L* in a 3 px band under the contact minus the band 6-10 px away (target <= -10)
  - pydraw: done (formlight.py contact() and footprints(); formlight rider contact (host rows under the rider); stilllife.py _contact; inkmedia ink.py contact shadow)
  - Evidence: p21, p22, p23 still lifes have strong contact darks; p09, p13, p19 pixel figures have foot pools; p03 watercolour bench legs weak; research 20 copy_people: no global metric moves, still the eye reads float.

- **phys-042 I2 a held or nearby object casts its shadow onto the body that holds it** [P2, missing; sources GURNEYCL, ROBERTSON, LOOMISSD; size >= 60 px; applies to people, animals, props]
  - Rule: A prop, an animal or another figure between the light and a body casts a shadow shape on that body (a hat on the face, an umbrella on the shoulders, a box on the belly and thighs, a rider on the horse's flank, a hand on the cheek). Shape: the caster's silhouette projected along the light direction onto the receiving surface, one value step darker than the receiver's lit side, edge harder near the caster.
  - Params: value_step 1 ramp step (~12-20 L*); edge hard within 0.1 caster size, soft beyond
  - Measure: receiver pixels inside the projected caster silhouette are darker by >= 10 L* than outside
  - pydraw: missing (formlight.py (per-object cast shadows exist on the ground only: 'atmos: N short day cast shadows'); a second pass projecting onto gbuf normals of other objects)
  - Evidence: p17 umbrella: no shadow on her head or shoulders under the canopy; p09 no box shadow on the legs; p01 n/a.

- **phys-043 I3 reflected light from the ground and from the held object** [P3, partial; sources GURNEYCL, ROBERTSON; size >= 60 px; applies to people, animals, props]
  - Rule: Undersides facing a lit ground (a horse's belly over sunlit grass, the underside of a held book, the chin above a white page) get reflected light in the ground's hue, but always darker than the darkest halftone on the lit side; it falls off within 0.1-0.3 of the receiver size from the reflector. A brightly coloured held object tints the nearest skin 3-8 C*.
  - Params: max_value < darkest lit halftone; falloff 0.1-0.3 receiver size; tint 3-8 C*
  - Measure: underside band hue shift toward the ground hue; value ceiling
  - pydraw: partial (formlight.py (bounce from the ground in the form passes); research 19 L-rules)
  - Evidence: p06 cow belly takes warm ground light (visible); held-object tint not seen.

- **phys-044 I4 shadow and contact over water: waterline instead of shadow** [P2, partial; sources GURNEYCL, GILLAND; size all; applies to animals in water, boats, posts]
  - Rule: A thing standing in water (wading animal, boat, a fisherman's legs, a post) has no ground shadow: its waterline is a hard horizontal cut, a dark band 1-2 px just above it (wet), a ring of ripples 1.2-2x its width around it, and a vertical reflection broken into horizontal dashes below, one step darker than the object.
  - Params: ripple_ring 1.2-2x width; reflection_dL -1 ramp step
  - Measure: presence of the cut + ripple ring at the waterline row
  - pydraw: partial (atmos.py reflect pass; boats get reflections (p05))
  - Evidence: p05 rowing boat: reflection under the hull (good), oars float across the hull instead of entering the water at the oarlocks.

- **phys-062 I5 one light, one shadow direction; touching things share one merged shadow** [P3, done; sources LOOMISSD, GURNEYCL, ROBERTSON; size all; applies to all]
  - Rule: Every cast shadow in a picture points away from the same light (all shadow axes within 10 deg of one direction for the sun; radial from a lamp), and its length follows height / tan(sun altitude). Things in contact (a rider and horse, a person and the bench, a dog and its walker on a short leash) throw one merged shadow shape, joined at the contact; a shadow that starts under the feet of a thing that floats is the sign it is not touching.
  - Params: dir_spread <= 10 deg (sun); length h / tan(altitude)
  - Measure: shadow blob orientations from the shadow mask; connectivity of shadow to each grounded id
  - pydraw: done (formlight.py footprints() (from the drawn silhouette, by the key light); atmos.py cast)
  - Evidence: p01 the floating knight casts no shadow under him (correctly none, since he does not touch anything: the failure is A1); p19 cart and man shadows point the same way (good).

### J. Deformation and impressions

- **phys-045 J1 squash at contact, stretch away from it** [P3, partial; sources IOL, W12P, BLAIR, ASK; size >= 40 px; applies to soft objects, bodies, animals lying]
  - Rule: Soft things flatten where they touch or bear weight, keeping their volume: a resting ball, fruit, cushion, belly or cheek on a hand flattens over a contact width of 0.2-0.5 of its diameter with the sides bulging 3-10%; a fist pressed into a pillow sinks; a hand gripping a soft object makes dents between the fingers. Hard things (wood, metal, stone) do not deform; the soft thing touching them does.
  - Params: contact_flat 0.2-0.5 diameter; bulge 3-10%
  - Measure: bottom contour flatness over the contact width
  - pydraw: partial (stilllife.py fruit profiles sit on the table (no flattening); figure bodies are rigid capsules)
  - Evidence: p22 apple, p23 fruits: round bottoms on the table (acceptable for fruit, which is firm).

- **phys-046 J2 footprints and tracks follow the gait and lead to the walker** [P2, missing; sources TRACKING, GURNEYJ, MUYBRIDGE; size >= 4 px prints; applies to snow, sand, mud, beaches]
  - Rule: Human walking tracks alternate left/right: step length 0.36-0.45 stature, straddle (lateral offset) 0.04-0.08 stature, each print toe-out 5-15 deg, printed in ground perspective (foreshortened, smaller with distance). A trail ends at the walker's rear foot or at the door of where they went. In snow each print is a hollow: shadow on the wall facing away from the light (blue/cool, 15-30 L* below the snow) and a lit rim on the wall facing it; in sand or mud the print is a darker damp shape. Animal trails: dogs 2-print direct register, deer and cats often overprint. [from memory]
  - Params: step 0.36-0.45 stature; straddle 0.04-0.08 stature; toe_out 5-15 deg; snow_shadow_dL -15..-30 L*
  - Measure: alternating prints spacing vs perspective scale; trail endpoint at a foot or a door
  - pydraw: missing (world.py ground passes (snow/sand) + a tracks entity; 'footprints' is not a known concept)
  - Evidence: p27 footprints in the snow leading to a cabin: 'footprints' and 'leading' are unknown words; only the cabin is drawn, no tracks

- **phys-047 J3 a body on soft ground sinks into it** [P3, partial; sources GURNEYJ, HULTGREN; size >= 20 px; applies to people, animals]
  - Rule: Feet, hooves and paws in snow, sand, mud or long grass are cut off at the surface: hide 0.05-0.3 of the foot height (snow: up to the ankle, 0.3-0.5 shin in deep snow; grass: blades in front of the feet), with a rim of displaced material around them, instead of standing on top with a shadow. [from memory]
  - Params: snow_sink ankle to 0.5 shin; grass_occlusion blades over the lowest 2-6 px at 512
  - Measure: foot visibility vs a hard ground line; ground-coloured pixels over the foot ids
  - pydraw: partial (pixeltex grass tufts drawn in front of objects sometimes; research 20 fox walking in snow stands on the surface)
  - Evidence: p02 sand: feet on top of the sand with shadow (fine for wet hard sand).

### K. Liquids and gases

- **phys-048 K1 liquid surfaces stay level; pours are ballistic and neck down** [P2, partial; sources GILLAND, PHYSFLUIDS, GURNEYCL; size all; applies to liquids, still life, people pouring]
  - Rule: The surface of a liquid in any container is horizontal in the world (an ellipse in perspective for a round vessel) whatever the container's tilt. A pour leaves the spout as a smooth stream that falls on a parabola (horizontal speed from the tilt), narrows to 0.5-0.8 of its exit width as it accelerates, ends in a small splash crown or ripple ring where it hits; the receiving vessel shows a rising level and the stream enters inside its rim. Water and glass: the liquid is seen through the glass one value step darker, with the meniscus line bright.
  - Params: stream_narrowing 0.5-0.8 of exit width; level horizontal +-1 deg
  - Measure: fit of the stream centreline to a parabola; level line angle
  - pydraw: partial (physics2.py h_pour (ballistic stream, thinning) but it drops the receiving glass entity ('into' glass is removed))
  - Evidence: p29 man pouring water from a jug into a glass: a ballistic stream leaves the jug held at the hip and lands on a glass standing on the grass at his feet; the receiving level does not show

- **phys-049 K2 steam and smoke rise, widen, curl and fade** [P3, done; sources GILLAND, PHYSFLUIDS, GURNEYCL; size all; applies to steam, smoke, fire]
  - Rule: Steam from a cup: 2-4 thin wisps leaving the liquid surface (not the rim outside), rising 1-3 cup heights, each an S-curve that widens with height (half-angle 8-15 deg) and fades out (alpha to 0 by the top), lighter than the background behind it and lower contrast against light backgrounds. Chimney or campfire smoke: a laminar column for 1-2 source widths, then breaks into rounder puffs that grow and drift downwind (H1), lightest side toward the light, the top fading into the sky.
  - Params: wisps 2-4; rise 1-3 cup heights; half_angle 8-15 deg; laminar_length 1-2 source widths
  - Measure: column width vs height slope; alpha profile
  - pydraw: done (physics2.py h_fx (buoyant curl-noise particles), atmos.py chimney smoke column (puffs growing, curling, drifting downwind))
  - Evidence: p28 cup of hot coffee with steam: the steam fx is simulated (trace) but the still-life painter takes over, lists the composite as 'bill, cup' and draws a second mug; no steam at all

### L. Disney principles as still-image rules

- **phys-050 L1 staging: the contact is in clear silhouette** [P1, partial; sources IOL, W12P, EISNERCSA, GOLDBERG, MARVEL; size all; applies to people, animals]
  - Rule: Choose the camera yaw and the figure's facing so the contact point and the acting limb are on the silhouette, not inside it: the hand-to-object, hand-to-animal and foot-to-ground contacts must lie on the outer contour or across open background (no hand drawn over the torso when it holds the thing that is the story). Profile or 3/4 views for push, pull, lead, feed, ride; front 3/4 for sit, read, play. [from memory]
  - Params: contact_on_silhouette >= 50% of the acting limb's length outside the torso silhouette; views push/pull/lead/feed/ride: yaw 60-90; sit/read/play: yaw 20-45
  - Measure: fill the figure+prop ids as one black mask: is the prop still readable (its part outside the body mask >= 50%)?
  - pydraw: partial (rig/human.py LEAD_ACTS: one-hand actions use the arm on the facing side so it reaches out in front (critic7); no silhouette test)
  - Evidence: p12 cup at the face against a wall (readable silhouette, wrong contact); p09 box covers the body (fine for carry); p16 front view hides the lean.

- **phys-051 L2 anticipation and extremes: draw the pose before or at the peak, not in the middle** [P2, done; sources IOL, W12P, ASK, STANCH; size >= 40 px; applies to people, animals]
  - Rule: For any verb with a motion (throw, kick, swing, chop, jump, pull, lift), pick the extreme pose: the wind-up (anticipation, opposite to the action) or the contact/impact moment, never the neutral middle. The extreme makes the joint angles 1.3-2x the neutral values.
  - Params: angle_gain 1.3-2x neutral
  - Measure: joint angles vs the neutral pose for that verb
  - pydraw: done (rig/pose.py G_ACT extremes (chop at the top of the backswing, throw wound up, reach at full extension))
  - Evidence: p11 throw did not reach the gesture (parse), see D9.

- **phys-052 L3 solid drawing: the contact plane is shared** [P3, done; sources IOL, W12P, LOOMISSD, DRAWABOX; size all; applies to all grounded things]
  - Rule: Everything that touches the ground uses the same ground plane and horizon: feet, hooves, table legs, wheels and the cart all end on lines that converge to the same horizon; the foot contact points' y in the picture follows their depth (y = horizon + k/depth). A rider, a seat and a table share their host's perspective. [from memory]
  - Params: contact_y_err <= 3 px from the depth-predicted ground row
  - Measure: contact y vs depth model per object
  - pydraw: done (layout.py camera height + horizon; stage.py)
  - Evidence: p19 cart wheels and man's feet on one ground (good); p01 floating knight (A1).

- **phys-053 L4 secondary action supports the primary** [P3, partial; sources IOL, W12P, STANCH; size >= 40 px; applies to people]
  - Rule: The free hand and the head do something that agrees with the main verb: the free hand steadies (on the saucer, the book's other side, the animal's neck, a railing) or balances (out and down, opposite the load); the head follows the main hand's target. A free arm hanging dead beside a body doing an action reads as wrong. [from memory]
  - Params: free_hand_options steady the object, touch the partner, counter-balance
  - Measure: free hand within 0.1 stature of a secondary target or in a counter-balance direction
  - pydraw: partial (rig/pose.py counter-move (gcounter) sets the opposite arm as a counter)
  - Evidence: p14 both arms out with no target; p20 arms hang.

- **phys-054 L5 exaggeration for readability at small size** [P2, partial; sources IOL, W12P, MARVEL, SLYNYRD; size < 80 px figures; applies to people, animals]
  - Rule: Below 80 px figure height exaggerate the interaction: hold props at the hand's end with 1.2-1.5x enlarged props (keep the holder-object relation visible), widen the lean angles by 1.2-1.4x, separate the acting arm from the body by >= 2 px of background. [from memory]
  - Params: prop_gain 1.2-1.5x (< 80 px); lean_gain 1.2-1.4x; arm_gap >= 2 px
  - Measure: prop px size vs real-size table; arm-to-body gap
  - pydraw: partial (research 20 scale.md S4 'heads and props get enlarged' (not implemented per relation))
  - Evidence: p05 fisherman ~30 px: rod nearly invisible, oars floating.

- **phys-063 L6 impact and pressure: the struck or pressed thing gives** [P3, missing; sources IOL, MARVEL, BLAIR, EISNEREA; size >= 40 px; applies to people, props, sports]
  - Rule: When one thing presses or strikes another (a hand pushing a door, a foot kicking a ball, a paddle in water, a brush on a canvas), show the response at the contact: the softer one squashes 5-20% (ball flattened against the foot, the brush bristles bent 20-45 deg in the stroke direction and splayed), the water parts with a crescent of foam, the pressing limb is straight behind the contact (force line A4/B3). A brush on a canvas leaves a wet stroke ending at its tip. [from memory]
  - Params: squash 5-20%; bristle_bend 20-45 deg
  - Measure: deformation at the contact id boundary
  - pydraw: missing (rig props + stilllife/physics composites)
  - Evidence: p08 painter: no brush at all, so no stroke at the canvas; p05 oars do not enter the water.

### M. Specific situations

- **phys-055 M1 kite flying: a long nearly straight string up into the wind** [P3, partial; sources GILLAND, CATENARY; size all; applies to people+kite]
  - Rule: Kite 3-15 statures from the flyer on the picture plane (crop to frame), elevation angle 30-70 deg, the string a near-straight line with 2-6% sag (convex down near the hand), held in a power grip at chest height with the arm forward-up; the flyer leans back 5-15 deg; the kite tail and the flyer's hair stream the same way (H1). [from memory]
  - Params: distance 3-15 statures; elevation 30-70 deg; sag 2-6%; lean_back 5-15 deg
  - Measure: string endpoints at hand and kite bridle; sag ratio
  - pydraw: partial (kite string drawn from the hand to the kite (attach / tether))
  - Evidence: p04: string from the right hand to the kite (good), kite only ~2.5 statures away and the tail goes left while the gust streaks go right; she stands upright.

- **phys-056 M2 fishing: rod in hand, line from the tip** [P3, partial; sources GURNEYIR, MUYBRIDGE; size all; applies to people fishing]
  - Rule: Rod held at the butt with a power grip in one or both hands, angled up 30-60 deg over the water, 0.9-1.6 statures long; the line leaves the rod tip and hangs to the water as a near-straight line (taut, fish on) or a slight curve (waiting), ending at a float or ripple ring. A seated angler sits on a rock or bank edge, knees up, facing the water. [from memory]
  - Params: rod_angle 30-60 deg; rod_len 0.9-1.6 stature; line taut <=2% sag; waiting 5-15%
  - Measure: line pixels connect rod tip id and the water
  - pydraw: partial (rod as a held prop)
  - Evidence: p05 the rod is visible only as a short stick at the fisherman; p36 boy sitting on a rock fishing: sits on a rock twice his size; the rod is a pole planted in the ground far left, only a faint line near his hand.

- **phys-057 M3 rowing: oars in oarlocks, blades in the water, rower facing the stern** [P3, missing; sources MUYBRIDGE, EQUIT; size all; applies to people+boat]
  - Rule: A rower sits on the thwart facing the stern (backwards to the travel direction), hands on both oar handles in front of the chest, the oar shafts passing through oarlocks at the gunwales, blades entering the water 0.6-1.0 boat widths outboard; a standing fisherman in a rowboat is an exception for 'fishing'.
  - Params: blade_out 0.6-1.0 boat width outboard
  - Measure: oar ids intersect the gunwale and the water
  - pydraw: missing (attach.py SEAT table for rowboats (seat position) + oars as parts of the boat posed from the rower's hands)
  - Evidence: p05: oars cross over the hull from bow to stern like sticks laid on top, the figure stands.

- **phys-058 M4 carrying: the load touches the body or hangs from the hand** [P2, done; sources ASK, EISNEREA, MUYBRIDGE, HEADLOAD; size >= 40 px; applies to people carrying]
  - Rule: By load: box/crate = held against the belly/chest, forearms under its bottom or hands on its sides at mid height, trunk back 5-15 deg; bag/pail/basket by the handle = hook grip with a straight arm, load hanging plumb beside the leg, trunk leaning away 5-12 deg, free arm out 15-40 deg; basket on the hip = hip pushed out under it, forearm around it; sack on the shoulder = load over the shoulder, trunk forward 10-20 deg; child on the shoulders = legs over the chest, hands on the shins.
  - Params: box_trunk_back 5-15 deg; side_load_lean_away 5-12 deg; free_arm_out 15-40 deg
  - Measure: load id touches the body/hand id; trunk angle sign vs load side
  - pydraw: done (rig/pose.py G_ACT carry, carry_side, carry_hip; characters.py shoulder rider)
  - Evidence: p09 box carried at the belly with knees bent (good; trunk could lean back more).

- **phys-059 M5 hugging and holding hands: arms wrap and disappear** [P2, partial; sources LOOMISCI, EISNEREA, DRAWABOX; size >= 40 px; applies to people, people+animals]
  - Rule: Hug: the near arm crosses in front of the partner's back or shoulders, its forearm vanishes behind the partner's far side (occlusion), the hands reappear on the far contour only if the partner is narrower; heads side by side or one on the other's shoulder; torsos overlap 0.3-0.6 of the narrower width. Holding hands: inner hands joined between them at hip height, the arms forming a shallow V. [from memory]
  - Params: torso_overlap 0.3-0.6; hand_join_height 0.45-0.5 stature
  - Measure: arm id passes behind the partner id (occluded section length)
  - pydraw: partial (characters.py 'holding hands' rule; hug -> kneel for small animals)
  - Evidence: p34 mother hugging her child: mother kneels and one arm crosses the child (reads as a hug at 512), but her arm passes over his front instead of round his back and his arms do not return the hug

### N. Critic

- **phys-060 N1 a physical-interaction critic on the claim file** [P1, missing; sources ASK, SUPPORT, GURNEYCL; size all; applies to all]
  - Rule: Extend the wave-19 claim file with: per relation edge (host, child, kind, contact points), per figure the rig joints, CoM and contact points, per prop the axis and grip point. Then score automatically: contacts met (A2), subtree integrity (A1), CoM inside the hull (B1), grip through the fist (D2), held-object size ratio (D5), seat yaw match (C2), line sag vs relation (E1), occlusion order at contacts (A5), wind sign agreement (H1), contact dL (I1).
  - Params: report per prompt a list of failed checks with px numbers
  - Measure: the checks themselves
  - pydraw: missing (tools/ or bench/critic12 (new phys checks fed by gbuf.py claims + rig export))
  - Evidence: all failures in this report would be caught by checks A1, A2, A3, C2, D2, D5.

## Contradictions and corrections to research 19 and 20

- Research 20 placed the knight-beside-the-horse failure in a missing rider attach (animals.md rule 8: characters.py / attach.py; people.md rule 1: rig world targets). The rider attach works: the cause is layout.py's in_front_of / behind placement moving a host without its riders (A1, control x01). Fix the layout first; the rig targets come after.
- Research 20 synthesis 7 says contact shadow barely matters at these sizes. Agreed for the shadow itself (it is present in most renders, I1 is 'done'), but the eye's 'floating' reading in research 20 came from missing contacts (A1, A2, C6), not missing shadows. Do not spend on shadows; spend on contact geometry.
- Research 20 reported 'sleeping cat on a windowsill' drawn standing with pose flying. In this build it lies on the sill with z's (p30): fixed or partly fixed since; still not curled.
- Research 19/20 rule 'held things at real size' is mostly about companions; held props are still compressed or enlarged at random (D5: cup 2.5x, apple 13x). The size-compression exemption must cover 'holding' and 'uses' bindings too.
- tether.py draws every line with a fixed 12% sag; research 20 asked for 'rope hand to halter' without saying taut vs slack. E1 sets the sag by relation (led / pulled: <= 2%; walking together: 8-20%; tied: 15-30%).

## Source catalogue

Access key: full = public domain or free web text; preview = publisher preview / TOC; secondary = course pages and summaries read this session; memory = not re-read this session.

| key | title | author | year | access | lessons extracted | rules |
|---|---|---|---|---|---|---|
| ASK | [The Animator's Survival Kit](https://www.faber.co.uk/9780571238347-the-animator-s-survival-kit.html) | Richard Williams | 2001 | memory + secondary (animschool.edu force posts, animatorisland 'counteraction') | weight and balance, contact pose, lifting (back straight, close to the load), push/pull lean and brace, counteraction (soft parts lag), flexibility/overlap, anticipation | phys-002, phys-003, phys-007, phys-008, phys-024, phys-027, phys-038, phys-039, phys-040, phys-045, phys-051, phys-058, phys-060 |
| IOL | [The Illusion of Life: Disney Animation](https://en.wikipedia.org/wiki/The_Illusion_of_Life) | Frank Thomas, Ollie Johnston | 1981 | memory | 12 principles: squash and stretch, anticipation, staging, follow-through and overlapping action, arcs, secondary action, exaggeration, solid drawing, appeal | phys-006, phys-010, phys-016, phys-027, phys-038, phys-039, phys-040, phys-045, phys-050, phys-051, phys-052, phys-053, phys-054, phys-063 |
| W12P | [Twelve basic principles of animation (article)](https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation) | Wikipedia contributors | 2024 | full (memory of the article text) | definitions of the 12 principles; which apply to a still | phys-040, phys-045, phys-050, phys-051, phys-052, phys-053, phys-054 |
| FORCE | [Force: Dynamic Life Drawing (3rd ed.)](https://www.drawingforce.com/) | Michael D. Mattesi | 2017 | preview + memory | force flows from one form to the next, straights vs curves (support vs action side), push and pull between figures, rhythm through contact | phys-008, phys-009, phys-010, phys-065 |
| FORCEANI | [Force: Animal Drawing](https://www.routledge.com/Force-Animal-Drawing/Mattesi/p/book/9780240814209) | Michael D. Mattesi | 2011 | preview + memory | force through the animal's legs into the ground, rider and mount as one force line | phys-013 |
| LOOMISFIG | [Figure Drawing for All It's Worth](https://archive.org/details/loomis_FIGURE_draw) | Andrew Loomis | 1943 | full scan (memory of the plates) | balance line, weight over the supporting foot, leaning figures and compensation, pushing and pulling plates, sitting/kneeling/reclining, drapery chapter | phys-007, phys-011, phys-015, phys-017, phys-030, phys-036, phys-064 |
| LOOMISCI | [Creative Illustration](https://archive.org/details/creativeillustration) | Andrew Loomis | 1947 | full scan (memory) | tangents to avoid, overlap for depth, telling the story through what the hands do, staging two figures | phys-001, phys-002, phys-004, phys-005, phys-021, phys-025, phys-026, phys-059, phys-066 |
| LOOMISSD | [Successful Drawing](https://archive.org/details/successfuldrawing) | Andrew Loomis | 1951 | full scan (memory) | figures in perspective on one ground plane, shadows on the ground from a light, objects resting on planes | phys-032, phys-034, phys-042, phys-052, phys-061, phys-062 |
| HAMPTON | [Figure Drawing: Design and Invention](https://www.figure-drawing.com/) | Michael Hampton | 2009 | preview + memory | gesture, weight shift, the pinch-and-stretch sides, rib cage / pelvis tilts under load | phys-007, phys-010, phys-065 |
| GURNEYCL | [Color and Light: A Guide for the Realist Painter](https://www.simonandschuster.com/books/Color-and-Light/James-Gurney/9780740797712) | James Gurney | 2010 | TOC + preview (ch. 3 Light and Form: cast shadows p50, half shadow p52, occlusion shadows p54, reflected light p66) | form principle, cast shadow, occlusion (contact) shadow, reflected light, skin/translucency, water, wet surfaces | phys-021, phys-033, phys-035, phys-041, phys-042, phys-043, phys-044, phys-048, phys-049, phys-060, phys-062 |
| GURNEYIR | [Imaginative Realism](https://www.simonandschuster.com/books/Imaginative-Realism/James-Gurney/9780740785504) | James Gurney | 2009 | preview + memory | maquettes for figures with props, posing models with real props, staging groups | phys-056 |
| GURNEYJ | [Gurney Journey (blog): occlusion shadows, footprints in snow, wind, cast shadows](https://gurneyjourney.blogspot.com/) | James Gurney | 2007-2024 | secondary (blog posts, memory) | occlusion shadow darkest at the contact line, snow footprints show blue shadow on the far wall and lit near wall, wind on figures | phys-039, phys-041, phys-046, phys-047, phys-061 |
| EISNERCSA | [Comics and Sequential Art](https://www.norton.com/books/9780393331264) | Will Eisner | 1985 | preview + memory | expressive anatomy, posture tells the story, staging the act so the contact reads | phys-001, phys-004, phys-006, phys-029, phys-050 |
| EISNEREA | [Expressive Anatomy for Comics and Narrative](https://www.norton.com/books/9780393331288) | Will Eisner | 2008 | preview + memory | body language of effort, pushing, pulling, lifting, carrying, the 'impact' pose | phys-002, phys-003, phys-008, phys-009, phys-058, phys-059, phys-063 |
| MARVEL | [How to Draw Comics the Marvel Way](https://www.simonandschuster.com/books/How-to-Draw-Comics-the-Marvel-Way/Stan-Lee/9780671530778) | Stan Lee, John Buscema | 1978 | memory | action lines, foreshortening, figures overlapping, a punch or grab staged with the contact in clear silhouette, exaggerated lean | phys-008, phys-020, phys-027, phys-050, phys-054, phys-063 |
| MCCLOUD | [Making Comics](https://scottmccloud.com/2-print/3-mc/) | Scott McCloud | 2006 | memory | body language, clarity of the action, staging for the reader | - |
| MATEU | [Framed Ink](https://www.designstudiopress.com/books/framed-ink/) | Marcos Mateu-Mestre | 2010 | preview + memory | overlap and depth staging, value separation between touching shapes, tangents | phys-004, phys-005 |
| HOGDRAP | [Dynamic Wrinkles and Drapery](https://www.penguinrandomhouse.com/books/308958/dynamic-wrinkles-and-drapery-by-burne-hogarth/) | Burne Hogarth | 1992 | secondary (Dover listing + Proko 7-folds lessons) + memory | 7 folds: pipe, zigzag, spiral, half-lock, diaper, drop, inert; folds radiate from support and tension points | phys-035, phys-036, phys-037, phys-038 |
| HOGHANDS | [Drawing Dynamic Hands](https://www.penguinrandomhouse.com/books/308950/drawing-dynamic-hands-by-burne-hogarth/) | Burne Hogarth | 1977 | memory | hand as wedge + mitten, grip wraps around the object, gestures of holding | phys-019, phys-020, phys-021, phys-022, phys-023 |
| HOGFIG | [Dynamic Figure Drawing](https://www.penguinrandomhouse.com/books/308955/dynamic-figure-drawing-by-burne-hogarth/) | Burne Hogarth | 1970 | memory | foreshortening, overlap, figure in deep space | phys-005 |
| BRIDGCA | [Constructive Anatomy](https://www.gutenberg.org/ebooks/author/41869) | George B. Bridgman | 1920 | full (public domain; memory of the plates) | wedging and locking of masses, weight-bearing side compresses, hands and grip | phys-010 |
| BRIDGHANDS | [The Book of a Hundred Hands](https://archive.org/details/bookofhundredhan00brid) | George B. Bridgman | 1920 | full scan (public domain; memory) | hands gripping: knuckle line, thumb opposition, wrist angle | phys-019, phys-020 |
| PROKODRAP | [Drapery course: intro, 7 folds, half-lock and spiral in action](https://www.proko.com/lesson/a-review-of-the-7-folds) | Stan Prokopenko (Proko) | 2020 | secondary (lesson pages read) | fold types and where they occur on the body | phys-035, phys-036, phys-037 |
| PROKOHANDS | [Hands course](https://www.proko.com/course/hands) | Stan Prokopenko | 2019 | secondary + memory | mitten shape, grip, finger arcs | phys-022 |
| GRASP | [The GRASP Taxonomy of Human Grasp Types](https://www.eng.yale.edu/grablab/pubs/Feix_THMS2016.pdf) | T. Feix, J. Romero et al. | 2016 | abstract + secondary | 33 grasps, power / intermediate / precision, opposition type (palm, pad, side), virtual fingers | phys-019 |
| CUTKOSKY | [On grasp choice, grasp models, and the design of hands for manufacturing tasks](https://doi.org/10.1109/70.34763) | Mark R. Cutkosky | 1989 | memory | power vs precision tree; object shape decides grip (cylinder, sphere, disc, thin) | phys-019 |
| NAPIER | [The prehensile movements of the human hand](https://doi.org/10.1302/0301-620X.38B4.902) | John R. Napier | 1956 | memory | power grip (object clamped by fingers against the palm, thumb over) vs precision grip (pads of thumb and fingers) | phys-019 |
| WINTER | [Biomechanics and Motor Control of Human Movement](https://onlinelibrary.wiley.com/doi/book/10.1002/9780470549148) | David A. Winter | 2009 | memory (table already in pydraw rig/pose.py MASS) | segment masses, centre of mass, support base | phys-003, phys-007 |
| SUPPORT | [Support polygon (article)](https://en.wikipedia.org/wiki/Support_polygon) | Wikipedia contributors | 2024 | memory | static stability = centre of mass projected inside the convex hull of contacts | phys-001, phys-007, phys-011, phys-032, phys-060, phys-061 |
| CATENARY | [Catenary (article)](https://en.wikipedia.org/wiki/Catenary) | Wikipedia contributors | 2024 | memory | hanging cord shape, sag vs tension | phys-028, phys-034, phys-055 |
| MUYBRIDGE | [The Human Figure in Motion / Animals in Motion](https://archive.org/details/animallocomotion) | Eadweard Muybridge | 1887 | full scan (public domain; memory) | lifting, carrying, throwing, pulling sequences; horse and rider; dog and man | phys-012, phys-013, phys-014, phys-018, phys-024, phys-026, phys-027, phys-028, phys-029, phys-031, phys-046, phys-056, phys-057, phys-058 |
| EQUIT | [Equitation (article) + USDF seat positions](https://en.wikipedia.org/wiki/Equitation) | Wikipedia contributors; USDF | 2024 | secondary (search summaries) | ear-shoulder-hip-heel vertical, chair seat fault, hands above the withers, rider sits in the lowest point of the back | phys-013, phys-014, phys-057 |
| PANERO | [Human Dimension and Interior Space](https://www.penguinrandomhouse.com/books/337866/human-dimension-and-interior-space-by-julius-panero-and-martin-zelnik/) | Julius Panero, Martin Zelnik | 1979 | memory | seat height 41-45 cm, table 71-76 cm, desk reach, reading and writing posture distances | phys-015, phys-023, phys-024, phys-025, phys-064, phys-066 |
| DREYFUSS | [The Measure of Man and Woman](https://www.wiley.com/en-us/The+Measure+of+Man+and+Woman-p-9780471099550) | Henry Dreyfuss Associates (Alvin Tilley) | 2002 | memory | seated and standing anthropometry, grip reach, sitting knee angles | phys-015, phys-023, phys-064 |
| NEUFERT | [Architects' Data](https://www.wiley.com/en-us/Architects+Data%2C+5th+Edition-p-9781119284352) | Ernst Neufert | 1936 | memory | furniture heights, bench and chair depth, counter heights | phys-066 |
| BIKEFIT | [Bicycle fitting (article)](https://en.wikipedia.org/wiki/Bicycle_fitting) | Wikipedia contributors | 2024 | memory | three contacts (saddle, bars, pedals), knee 25-35 deg short of straight at the bottom of the stroke | phys-018 |
| GUITAR | [Classical guitar technique (article) + guitar method posture pages](https://en.wikipedia.org/wiki/Classical_guitar) | Wikipedia contributors | 2024 | memory | instrument body on the thigh, neck raised 30-45 deg (classical) or 10-20 (casual), fretting hand on the neck, picking hand over the sound hole | phys-026 |
| HEADLOAD | [Energetic cost of carrying loads: have African women discovered an economic way?](https://doi.org/10.1038/319668a0) | G. Maloiy, N. Heglund et al. (Nature 319) | 1986 | memory | head loads: spine upright, load centred over the spine, one hand steadies | phys-012, phys-058 |
| GILLAND | [Elemental Magic: The Art of Special Effects Animation (vols 1-2)](https://www.routledge.com/Elemental-Magic-Volume-I/Gilland/p/book/9780240811635) | Joseph Gilland | 2009 | preview + memory | smoke rises and widens and breaks into smaller curls, liquid level stays flat, splash crown, pours neck down, water reflections | phys-034, phys-039, phys-044, phys-048, phys-049, phys-055 |
| BLAIR | [Cartoon Animation](https://archive.org/details/prestonblaircartoonanimation) | Preston Blair | 1994 | full scan (memory) | squash on impact, weight, the push / pull and lift poses, line of action | phys-008, phys-016, phys-040, phys-045, phys-063 |
| STANCH | [Drawn to Life: 20 Golden Years of Disney Master Classes](https://www.routledge.com/Drawn-to-Life-20-Golden-Years-of-Disney-Master-Classes-Volume-1/Stanchfield/p/book/9780240810966) | Walt Stanchfield | 2009 | memory | tension and gesture, the action's extreme, props as part of the gesture, two figures sharing one gesture | phys-002, phys-006, phys-009, phys-051, phys-053, phys-065 |
| GOLDBERG | [Character Animation Crash Course!](https://www.routledge.com/Character-Animation-Crash-Course/Goldberg/p/book/9781879505971) | Eric Goldberg | 2008 | memory | silhouette test, the hold, overlapping action on soft parts | phys-050 |
| VILPPU | [The Vilppu Drawing Manual](https://www.vilppustore.com/) | Glenn Vilppu | 1997 | memory | gesture, weight, figures sitting and leaning on supports | phys-011, phys-017 |
| ROBERTSON | [How to Render](https://www.designstudiopress.com/books/how-to-render/) | Scott Robertson, Thomas Bertling | 2014 | preview + memory | cast shadow construction from the light, occlusion shadow at contact, reflections on glossy grounds, reflected light | phys-032, phys-033, phys-041, phys-042, phys-043, phys-062 |
| DRAWABOX | [Drawabox lessons 2-7 (form intersections, organic forms, cylinders)](https://drawabox.com/) | Irshad Karim (Uncomfortable) | 2024 | full (free web) | intersection lines where forms meet, contour lines, forms resting on each other | phys-005, phys-032, phys-033, phys-052, phys-059 |
| CTRLPAINT | [ctrl+paint: form shadow vs cast shadow, occlusion](https://www.ctrlpaint.com/) | Matt Kohr | 2013 | full (free videos, memory) | cast vs form shadow, occlusion dark at contact, edge hardness near the caster | phys-041 |
| HULTGREN | [The Art of Animal Drawing](https://archive.org/details/artofanimaldrawi0000hult) | Ken Hultgren | 1950 | full scan (memory) | animals with riders and handlers, horse and rider as one mass, legs take the weight | phys-013, phys-014, phys-017, phys-028, phys-029, phys-030, phys-031, phys-047 |
| MCKINNON | [Character design and figure tutorials (YouTube)](https://www.youtube.com/@SinixDesign) | Sinix Design / Marc Brunet / Aaron Blaise (assorted) | 2015 | memory | overlap, weight and grip read through silhouette; Blaise: animals interacting with people | - |
| CORNELL | [Visual Ergonomics: reading distance and posture (Cornell ergonomics notes)](https://ergo.human.cornell.edu/) | Alan Hedge | 2007 | memory | reading distance 33-40 cm (book), gaze down 15-30 deg to the page | phys-025 |
| FIGSIT | [Proko figure drawing: drawing the seated figure / sitting poses](https://www.proko.com/) | Stan Prokopenko | 2018 | memory | the seat compresses the buttocks and thighs, the weight sits on the ischial tuberosities, back against the rest | phys-015, phys-016 |
| PHYSFLUIDS | [Plume (fluid dynamics) and free jet spreading (articles)](https://en.wikipedia.org/wiki/Plume_(fluid_dynamics)) | Wikipedia contributors | 2024 | memory | buoyant plume spreads at ~ a 12-15 deg half-angle, laminar near the source then turbulent; pour stream contracts as it accelerates | phys-048, phys-049 |
| TRACKING | [Tracking and the Art of Seeing](https://www.harpercollins.com/products/tracking-and-the-art-of-seeing-paul-rezendes) | Paul Rezendes | 1999 | memory | walking track pattern: alternating prints, stride, straddle, depth by gait | phys-046 |
| SLYNYRD | [Pixelblog (sprite and character tutorials)](https://www.slynyrd.com/blog) | Raymond Schlitter (Slynyrd) | 2019 | full (free web, memory) | held items in small sprites as 1-2 px bright lines crossing the fist, drop shadows under sprites | phys-020, phys-022, phys-054 |

## Skipped lessons (cannot apply to a still made by code)

- Timing, spacing, slow in / slow out, straight-ahead vs pose-to-pose (IOL, ASK, W12P): these are about frames over time. Their still-image residue is kept as L2 (extremes) and H2 (follow-through).
- Walk and run cycles, in-betweens, holds and moving holds (ASK, GOLDBERG): only the single extreme pose transfers (research 16 gesture rules, B2).
- Arcs of motion (IOL): no path in a still except motion lines and trajectories; covered by D9 (ball on the throw line) and M1 (kite string).
- Lip sync, acting beats, dialogue timing (ASK, GOLDBERG, MCCLOUD).
- Panel-to-panel transitions, page layout and pacing (EISNERCSA, MCCLOUD, MARVEL): single image; only staging within one panel is used (L1, A6).
- Weight shown through timing (heavier = slower) (ASK, BLAIR): replaced by weight shown through lean and knee bend (B2).
- Cloth simulation solver tuning (physics.py already simulates); only the visible fold vocabulary is kept (F4, G1-G3).
- Grasp taxonomy entries for in-hand manipulation (GRASP excludes them too) and fine finger gaits: below the hand sizes pydraw draws (D4).
- Rider aids and riding technique beyond posture (EQUIT): leg pressure, rein contact feel.
- Tracking: age and freshness of prints, gait identification from print overlap (TRACKING) beyond the alternating pattern (J2).

## Files

- out/research21/phys/prompts.txt, run.sh, grid.py: the render set; r512/*.png + *.log (verbose traces), r1024/*.png, grids/*.png sheets, x01_nocastle.png (A1 control).
- out/research21/phys/rules.py, sources.py, build.py, md.py: the sources of phys.jsonl and this file.
