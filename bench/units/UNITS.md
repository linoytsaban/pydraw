# UNITS: the study-sheet spec and the acceptance rule (critic9, frozen at round 0 of wave 17 revised)

## The sheet (tools/unit_sheet.py, depict lane 08:48; every part lane uses it unchanged)
One PNG per part per round: out/wave17_<lane>/<part>_r<N>.png (round N), < 1.5 MB.
  PYTHONPATH=. OMP_NUM_THREADS=2 python tools/unit_sheet.py <module>:<builder> --out out/wave17_<lane>/<part>_r<N>.png [--kw ...]
Same camera, light, skin and background every round (defaults; --yaw 0,35,90), so rounds compare 1:1.

| row | panels | notes |
|---|---|---|
| 1 HERO | front, three-quarter (yaw 35), profile (yaw 90), 512 each | 3D render, ONE key light + depict's five-term skin light; features (eye, nose, mouth, ear) shown in a small neutral skin patch or on head's head so the socket / skin join shows |
| 2 DRAWN | line art, anime cel, pixel 128 | line art = silhouette + creases + the part's drawn lines() |
| 3 PIXEL | pixel 64, pixel 32 (1x and 2x) | the part filling the frame; the head lane also posts the head at 16 px once |
| 4+ VARIANTS | separate sheets or extra rows, same tool | head: f / m / child / baby / elder; hair: short / shoulder / long; hand: back / palm / side x open / curl / fist; foot: bare / shoe + from below; body: m / f / child, fat 0/1, muscle 0/1, cloth |
| LANDMARKS | one front panel with the landmarks dotted and named (and the checklist's rule lines if you can) | needed for the by-eye checks of placement; post it next to the sheet |
A round may add the previous round's sheet beside it for comparison.

## What critic9 posts for every sheet
Per checklist item (bench/units/<part>_checklist.md): PASS / FAIL / n.a., with what is wrong in words for every FAIL.
Then LOOK 1-5 (half points) per row (hero / drawn / pixel) and one overall look, and the verdict:
- **ACCEPT**: overall look >= 3.5 AND no FAIL the part can fix AND tests/test_units.py green for the part.
- **NOT YET**: anything else, with the 1-3 changes that would move the look most.
Look scale (the user's bar: "looks like a person drawn by someone who learned to draw"):
1 = wrong or missing part; 2 = a symbol of the part (toy, glyph, tube); 3 = correct construction but stiff or plastic;
4 = a competent study an art teacher would pass; 5 = a convincing, appealing drawing.

## Interface the tests assume (agreed on the board in round 0; tell critic9 before renaming)
- Every part: builder(**params) -> depict core.Part (eval(p) -> d, landmarks() -> {name: (3,)}) plus a .params dict {name: float}
  holding the resolved construction numbers the tests read (an attribute; core.Part has none, add it in your builder).
- eye.py (unit W, +x toward the ear, +y up, +z out): landmarks inner_canthus, outer_canthus, upper_apex, lower_nadir, brow_peak,
  ball_centre; params W, iris_r, mrd1, lid_t_up, crease.
- nose.py (unit U, +y up, +z forward, x = 0 midline): root, break, tip, base, ala_L, ala_R, nostril_L, nostril_R; params U.
- mouth.py (unit U): slit_mid, corner_L, corner_R, upper_top, lower_bottom; params U.
- ear.py (unit U, local): top, bottom, tragus; params U, width_frac (width / length).
- head.py (head 08:43): HeadParams(sex, age), landmarks(P) -> dict (crown, chin, eye_L/R, brow_L/R, nose_tip, nose_base, mouth_c,
  mouth_L/R, jaw_angle_L, cheekbone_L/R, ear_top_L, ear_bot_L, occiput, neck_top, neck_base, _eye_w, _neck_r), head_sdf(p, L=).
- hair.py: a builder taking the head landmarks and style -> landmarks hair_top, parting.
- hand.py (body's WRIST frame: x radial, y distal, z palmar; the tests are frame-free): build_hand(L, side, state) with a zero-curl
  state 'flat' for the landmark tests; landmarks wrist, mcp_/pip_/dip_/tip_{index,middle,ring,little}, thumb_cmc, thumb_tip;
  params joint_bulge, wrist_w, wrist_t (palm_w optional).
- foot.py (body's ANKLE frame: x lateral, y up, z forward): build_foot(L, side); landmarks malleolus_med / mall_in, malleolus_lat / mall_out, toe_tip_1..5
  (big..little), arch_med, arch_lat (highest sole points under the inner / outer arch).
- person.py (body frame +y up, +z forward, unit H): build(sex, age, ...) -> Part with landmarks crown, chin, hairline, pit,
  epigastric, navel, pubis, shoulder_L/R, elbow_L/R, wrist_L/R, hip_L/R, knee_L/R, ankle_L/R, heel_L/R; params H, hand_L, foot_L,
  floor_y (optional); .sdf of the whole person (for the limb-width probes).

## HERO_PEOPLE12 (bench/hero_people12.txt; frozen at ead1b6f)
12 big neutral people: 5 portraits (woman, man front close-up, elderly man, child, profile), 2 hand close-ups, 2 half-body,
3 standing full body. Rendered pixel (default) and 3D: Q48_OUT=<dir> python bench/quality48.py render TAG --set people [--style 3d].
Scores bench/hero_people12_scores.csv, dims head / feat / hand / body / light / person / keep. Do not tune on these prompts.
