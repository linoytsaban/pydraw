# Head, neck and hair checklist (from docs/research17/units/head_neck_hair.md section 8, items 1-20)
Unit H = crown -> chin. Head frame: +y up, +z toward the face front, x lateral, _L/_R = the subject's left/right.

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| H1 | eyes above 0.5 H | meas | adult: (crown.y - mean eye.y) / H in [0.47, 0.53]; child: > 0.53 |
| H2 | flat / short cranium, no forehead | meas | crown -> brow line >= 0.40 H |
| H3 | no back of the skull | meas | profile depth occiput -> nose tip >= 0.90 H |
| H4 | features pasted on a flat disc | eye | 3/4 panel: features follow the centre and brow curves, far side foreshortened |
| H5 | head built eye-outward instead of ball first | eye | the plain head (no features) already reads as a skull + face mass |
| H6 | jaw as a U from ear to chin, no jaw corner | meas + eye | gonion below ear_bot and gonion width >= 0.70 x zygion width |
| H7 | cheekbones level/above the eyes, or on the face front | meas | zygion.y < eye.y; zygion.z behind the eye by >= 0.05 H |
| H8 | ears at eye level only / in front of the jaw hinge | meas | see ear E2, E4 |
| H9 | neck vertical, no forward tilt, front not lower than back | meas | neck axis (neck_base -> neck_top) tilts forward 8-30 deg |
| H10 | lollipop neck / neck centred under the face | meas | neck_top.z behind chin.z by >= 0.15 H; neck width >= 0.40 H |
| H11 | no SCM V / pit of the neck | eye | neck sheet: two SCM bands to a pit, small gap at the pit |
| H12 | no under-jaw plane / chin cast shadow | eye | shadow under the jaw onto the neck |
| H13 | hair as a painted helmet, zero thickness | meas + eye | hair_top above crown by >= 0.04 H; sheet: hair silhouette stands off the skull, no outline at the skin join |
| H14 | symmetric hairline and centred part | meas | parting.x offset >= 0.03 H from the midline |
| H15 | hair as strands first, no connected light/shadow shapes | eye | locks grouped into masses |
| H16 | several lights, sockets not darkened | eye | one key; sockets and under-brow darker |
| H17 | over-blended gradients / concentric ramp rings in pixel skin | eye | pixel panels |
| H18 | one flat skin colour forehead to jaw | eye | Gurney zones: forehead yellower, mid-face redder, jaw cooler (subtle) |
| H19 | child with adult eye line; elderly changed in construction | meas + eye | build(age='child') eye line lower than adult; elderly differs in surface |
| H20 | pixel eyes asymmetric by 1 px, unreadable silhouette | eye | pixel panels at 64 / 32 / 16 px head |
| H21 | eye spacing / face fifths | meas | inter-pupil distance in [0.36, 0.44] x face width (zygion_L - zygion_R, the bizygomatic width; cheekbone_L is the prominence) |
| H22 | male square vs female round | eye | sex parameter visibly changes jaw and brow |

## Blocking by-eye items added after the user's review (12:35, recalibration; judged against Loomis plates / model sheets)
| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| H23 | box cranium / flat back of skull / flat lid | eye | profile: the back of the skull a round mass, fuller and further back than the face is deep |
| H24 | face as a flat mask in profile | eye | profile: brow, cheek, muzzle and chin on a curved barrel; the features sit IN the form |
| H25 | neck plugged under the chin, notch, flat cut | eye | the neck rises from behind the jaw and under the ear, leans forward into the shoulders, no cut |
| H26 | hair as a helmet / curtain slab | eye | volume over the skull, flow from the parting, locks breaking the silhouette, a soft hem |
| H27 | young faces gaunt, old or harsh | eye | girl / woman / child: full cheeks, no hollows, light brows, open eyes |
