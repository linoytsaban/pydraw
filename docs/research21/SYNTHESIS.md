<!-- research 21 synthesis by the lead, from the six lane reports and rule files in this folder. -->

# The lesson library: research 21 synthesis

Six lanes went through the drawing, painting and illustration literature lesson by lesson and turned every lesson
into a rule pydraw's code could implement, then checked each rule against pydraw's code and real renders at 512 and
1024 px. The rules live in `rules/<lane>.jsonl` (one JSON object per line: id, lesson, sources, rule, params, size,
measure, pydraw status, where, evidence, priority); the readable reports are `<lane>.md`.

| lane | sources | rules | done | partial | missing | P1 missing |
|---|---|---|---|---|---|---|
| comp (composition, groups, staging) | 43 | 91 | 1 | 63 | 27 | 10 |
| persp (perspective, space, real sizes) | 60 | 58 | 5 | 38 | 15 | 6 |
| phys (contact, holding, weight, wind) | 53 | 66 | 10 | 39 | 17 | 7 |
| form (light, shadow, colour, materials) | 41 | 77 | 12 | 54 | 11 | 4 |
| human (figure, head, hands, faces, clothing, toon) | 128 | 518 | 49 | 249 | 220 | 55 |
| animal (construction, gaits, species) | 44 | 100 | 22 | 60 | 18 | 4 |
| **total** | **369** | **910** | **99** | **503** | **308** | **86** |

Access varies by lane: the human lane read 79 sources in full text; the others read 6-18 in full and the rest from
previews, tables of contents or memory, flagged per rule.

## Root causes the lanes found (fix these first; many rules depend on them)

1. **The camera is broken after layout** (persp). `layout.project` is correct, but `director.py` then slides the
   horizon to a third without moving anything, so 18 of 18 renders where it fires are drawn from a wrong camera
   (off by 19-436%). Fix: meet horizon goals by changing camera height and tilt, then re-project everything.
2. **Sizes are compressed on purpose** (persp, phys, animal). `layout.py`'s illustration scale (`ratio^0.42`)
   squeezes every size difference above 1.49x: dog to person 1.55 (true 2.8), cup to table 2.3-3.4 (true 7.5), horse
   to barn 0.5 (true 0.19). Fix: true sizes; readability through the camera (forced perspective, crop, lower camera).
3. **Bound things are not moved with their host** (phys, persp). The knight stands beside the horse because the layout
   moves the horse 280 px and leaves the rider; a lamp on a pushed-back table stays big. Fix: one move-subtree helper
   in `layout.py`.
4. **Characters are placed one by one, never as a group** (comp). 12 of 19 relation prompts do not show the relation;
   the director's flank and stagger pull related people apart. Fix: build the group first (one shape, one principal,
   the others turned toward it, the object of the verb between their hands), then frame the group.
5. **Verbs do not compile to contacts** (phys, human, animal). Fix: each verb becomes (body part, target, grip) triples
   that the rig's IK meets, checked on the id buffer; wheeled or heavy things are never held; props through the fist,
   never planted; held things at true size.
6. **Defaults that read wrong:** birds fly by default; mascot drawers win over realistic animals ("a bear sitting by a
   lake" draws a teddy bear); grazing heads hang between the forelegs; legs lose their zig-zag after the joint table;
   portraits ignore expression words and costume words; old people do not read as old.
7. **1024 px adds nothing** (all lanes): the same layout, the same 4-5 shading steps, tube limbs. A finish ladder must
   add form, landmarks and detail with pixel size.
8. **Light per object** (form): four passes compute the light direction separately; figures have 1-2% shadow; metal,
   silk and velvet do not read; a blocky occlusion halo on still-life objects.

## Corrections to research 19 and 20 (lanes agree on these)
- Thirds and leading lines are placement defaults only; eye tracking puts faces, gaze and story first (comp).
- The horizon must pass through standing adults' eyes at standing camera height; "keep it off the head" is met with
  camera height, not by sliding the backdrop (persp).
- The knight bug is the layout move, not the rider attach (phys).
- Cat head is 1.15-1.35x too big, not 2.2x; deer hock height is fine, its stilt look is body depth and neck; deer and
  cats gallop differently from horses (animal).
- Hands 0.75-0.85 head lengths, shoulders 1.93-2.15 H measured (2-2.33 is heroic), navel at 0.60 in both sexes, thigh
  1.9-2.0 H (pydraw 1.76), elderly stoop +6-7 deg unless "stooped" (human).
- Unnumbered plurals: flocks and herds 5-9, not 2 (comp).

## Proposed next wave (people, animals and the camera)
1. **camera**: one camera for the whole picture; horizon goals through camera moves; true sizes; move-subtree;
   things on supports take the support's depth; one-point roads and rooms; building details at human scale.
2. **groups**: group-first staging from the verb (shared object, view, repose), principal and secondaries, head-hand
   chains, implied absent characters, rear view for "looking at", flock counts.
3. **contacts**: verbs to contact lists, grip through the fist, ground-bound vs liftable, sitting and leaning,
   drinking, feeding and petting, one wind vector, leash sag by relation.
4. **people**: hands and feet at true size, limb landmarks, body canons per style, expressions with intensity in
   fig2d, aging, costume words, child scaling, gaze at the partner, seated moods.
5. **animals**: Seton proportion rows for every species, grazing and walking heads, leg zig-zag kept, four leg runs,
   walk frames, birds perched by default, realistic drawers over mascots for realistic prompts, real sizes next to
   people.
6. **form**: one light vector for all passes, figures get a designed shadow side, materials (metal reflects the
   environment, cloth by fibre), the occlusion halo bug, a finish ladder by pixel size so 1024 gains detail.
7. **critic**: export rig joints and contacts in the claim file; automatic checks for the camera identity, sizes,
   contacts, group gaps, joint bends and leg runs; the model critic once the GPU is free.
Every change behind a knob, judged at 512 and 1024.
