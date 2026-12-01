# Torso, limbs and cloth checklist (from docs/research17/units/torso_limbs.md, items 1-22)
Unit H = head height. Body frame: +y up, +z forward, x lateral, _L/_R = subject's left/right. Widths come from SDF probes
(march from the limb / torso axis outward to the surface).

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| B1 | constant-width tubes | meas | each limb segment's width varies by >= 25% along its length |
| B2 | mirrored contours on both sides of a limb | meas + eye | outer and inner contour peaks differ by >= 10% of segment length (upper arm, forearm, thigh, calf) |
| B3 | no shoulder mass | meas | width at the deltoids > width at the rib cage |
| B4 | arm attached at the chest side | eye | front/back panels: arm roots at the acromion, armpit tucked under the pec |
| B5 | horizontal shoulder line | meas | neck side -> acromion slopes down 12-30 deg |
| B6 | neck a vertical stick | meas | see head H9 |
| B7 | rib cage a sphere/cylinder | meas + eye | rib cage widest 0.2-0.45 of its height up from the rib bottom |
| B8 | no waist pinch or wrong height | meas | waist width < rib width and < hip width; female waist above navel, male at/below |
| B9 | hips too narrow | meas | trochanter width >= iliac width; female hip width >= rib width |
| B10 | pelvis with no forward tilt | eye | profile panel |
| B11 | straight legs with no knee | eye | profile: patella bump; front: oval knee |
| B12 | thighs vertical | meas | knee separation < hip-joint separation |
| B13 | calf bulges level on both sides / centred under the knee | meas + eye | outer calf peak higher than inner; side view calf mass behind the knee |
| B14 | ankles level | meas | outer malleolus lower (see foot F2) |
| B15 | forearm round, same width to the wrist | meas | forearm width at 0.25 from the elbow >= 1.25 x width at 0.85 |
| B16 | twist at the wrist | eye | the forearm carries the twist (back/front panels) |
| B17 | front torso with no centre line / unequal thirds | meas | neck_pit -> epigastric -> navel -> pubis thirds equal within +-20% |
| B18 | breasts flat-on spheres pointing forward | eye | 45 deg outward, gravity |
| B19 | joint seams as hard discs | eye | no visible seams at shoulder, elbow, hip, knee |
| B20 | bony landmarks as soft as muscle | eye | clavicle, elbows, knees, ankles sharper |
| B21 | fat as a uniform scale | meas | build(fat=1) vs fat=0: waist width grows >= 2x as much (relative) as knee and ankle width |
| B22 | cloth painted on (follows the waist pinch and the calf) | meas + eye | cloth shell outside the body everywhere; trouser leg width at the calf varies < 10% (bridges the hollow); dress bridges the legs |
| B23 | proportions | meas | upper arm 1.3-1.7 H, forearm 0.85-1.2 H, thigh 1.7-2.3 H, shin 1.3-1.8 H |
