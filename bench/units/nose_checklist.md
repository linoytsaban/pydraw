# Nose checklist (from docs/research17/units/nose_mouth_ear.md section 4, Nose)
Unit U = brow line -> nose base (Loomis). a = alar half-width. Frame: +y up, +z forward (out of the face), x = 0 on the midline.

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| N1 | nose as an outlined triangle / closed contour | eye | line art: no closed outline; only nostril commas, wing creases, an underside shadow |
| N2 | only two nostril dots, no wing/septum volume | meas + eye | nostril landmarks are carved (SDF >= 0 there, flesh around); sheet: underside shadow spans both wings |
| N3 | nostrils as ovals instead of commas | eye | from-below and 3/4 panels |
| N4 | bridge pinched thin | meas | bridge width at the break >= 0.35 x alar width (SDF probe) |
| N5 | tip pushed down / tip = base | meas | tip.y - base.y in [-0.05, 0.15] U (tip a bit above the subnasale) |
| N6 | not on the centre line / not perpendicular to the eye line | meas | root, break, tip, base all at |x| <= 0.02 U; ala_L/ala_R mirror within 0.02 U |
| N7 | hook-shaped dark above the nostril overemphasised | eye | sheet |
| N8 | shadow and light too close, no near-black in the nostrils | eye | nostril values are the darkest on the face |
| N9 | snowflake highlight (uniform hard white dot) | eye | highlight is a soft plane-shaped light on the ball / bridge |
| N10 | length wrong | meas | root -> base length 0.9-1.1 U |
| N11 | no projection (flat nose) | meas | tip.z - root.z in [0.25, 0.45] U |
| N12 | wings not set back | meas | ala.z < tip.z - 0.10 U |
| P1 | pixel ladder | eye | 1 px shadow / 2-3 px shadow+highlight / 4-8 px planes + comma nostrils (section 6 table) |
