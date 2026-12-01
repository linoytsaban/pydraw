# Eye checklist (from docs/research17/units/eye.md, Mistakes M1-M20)
Unit W = lid-fissure width (inner canthus -> outer canthus). Eye frame: +x toward the ear, +y up, +z out of the face.
Type: **meas** = tested in tests/test_units.py (landmarks / params / SDF probes); **eye** = judged by critic9 on the study sheet.
Accept: look >= 3.5 and no failed item the part can fix (head-level items are judged once the eye sits on the head).

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| M1 | symmetric almond / football / fish outline | meas | upper_apex.x in [0.25,0.45] W from the inner canthus, lower_nadir.x in [0.55,0.72] W |
| M2 | full iris circle, not clipped by the upper lid | meas + eye | params: iris_r - mrd1 >= 0.05 W; sheet: the lid visibly cuts the iris top |
| M3 | pure white sclera | eye | sheet: sclera darker than the skin highlight, shaded toward the corners and under the lid |
| M4 | eyes too high on the head | meas (head) | head test: eye line 0.47-0.53 H from the crown (adult) |
| M5 | eyes too big | meas (head) | head test: inter-pupil distance 0.36-0.44 of face width (fifths) |
| M6 | iris too big, no sclera | meas | 2 iris_r / W in [0.40, 0.50] |
| M7 | lid as a single line, no thickness plane | meas + eye | lid_t_up >= 0.06 W; sheet: a lit/shaded lid plane visible in 3/4 |
| M8 | lashes as spikes | eye | one filled band on the upper margin, thicker at the outer third |
| M9 | corners level, or inner corner higher | meas | outer_canthus.y - inner_canthus.y in [0, 0.10] W |
| M10 | identical eyes in a turned head | eye (head) | head sheet 3/4: far eye narrower; comes free from 3D |
| M11 | iris as a circle in 3/4 / profile | eye | 3/4 and profile panels show an ellipse with the right axis |
| M12 | no upper-lid cast shadow on the ball | eye | a shadow band under the upper lid on the sclera and iris |
| M13 | catchlight missing / mismatched / far from the pupil | eye | one spot near the pupil, toward the key light, same in both eyes |
| M14 | eye pasted on: no socket, no brow overhang | eye (head) | head sheet: socket darker, brow ridge overhang visible in profile |
| M15 | pupil off-centre in the iris | eye | sheet |
| M16 | eyes too close / too far (gap != ~1 W) | meas (head) | head test: inner-canthus gap 0.9-1.1 W |
| M17 | brow glued to the lid or floating | meas | brow_peak.y - upper_apex.y in [0.30, 0.55] W |
| M18 | no crease, or crease into the corners | meas + eye | params crease in [0.04, 0.20] W; sheet: crease stops short of both corners |
| M19 | lower lid as dark as the upper lash line | eye | line art + pixel: lower line lighter/thinner |
| M20 | detail before big shapes | eye | if M1/M2/M6/M9 fail, detail does not count |
| P1 | pixel ladder (12/8/5/3 px eye) | eye | lash row dark on top, iris with catchlight, sclera beside, lower line lighter or absent per eye.md ladder |
