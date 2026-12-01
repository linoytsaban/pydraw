# Hand checklist (from docs/research17/units/hand_foot.md critic checklist 1-15)
Unit hand_L = wrist -> middle tip. Hand frame (hands lane, 08:40): origin wrist, +y distal, +z dorsal, +x radial (right hand).
Landmark tests run on state='flat' (the straight skeleton the landmark rules are defined on; any state with zero curl).

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| K1 | equal parallel sausage fingers | meas | std(finger len) / mean >= 0.05 and max pairwise finger-direction difference >= 2 deg |
| K2 | knuckles in a straight line | meas | MCP arc sagitta >= 0.03 palm width |
| K3 | wrong tip landmarks | meas | index tip and ring tip between middle DIP and middle tip (nail bed, +-0.15 distal len of mid+0.5); little tip at ring DIP +-0.25 ring distal len (along y) |
| K4 | no thumb base mass / thumb starting at the knuckle row | meas + eye | thumb_cmc within 0.35 palm length of the wrist; sheet: thenar mass |
| K5 | thumb as a fifth finger | meas | thumb axis (cmc -> tip) 25-90 deg off the middle-finger axis; thumb_cmc proximal of every MCP by >= 0.3 palm length |
| K6 | thumbnail facing like the finger nails | eye | back and side panels: thumbnail turned ~90 deg |
| K7 | tube fingers | meas + eye | params joint_bulge >= 1.05; sheet: boxy segments, wider joints, wedge tips |
| K8 | pads on the back / flat palm | eye | palm panel: hollow palm, thenar/hypothenar pads; back straight, underside wavy |
| K9 | five spikes | eye | rounded wedge tips |
| K10 | nails as dots or stickers | eye | curved nails on the distal half, foreshortened |
| K11 | wrist as a thin stick | meas + eye | params wrist_w / wrist_t in [1.6, 2.4]; wrist_w < palm width; sheet: step-down |
| K12 | hand too small | meas (person) | person test: hand_L / face_L in [0.9, 1.2] |
| K13 | fingers start at the knuckle in palm view | eye | palm panel: web reaches mid-proximal segment |
| K14 | too many lines on a small hand | eye | pixel panels < 12 px: no creases |
| K15 | fist with flat knuckles / index MCP not projecting | eye | fist panel |
| K16 | palm length = middle finger | meas | (middle tip - middle MCP) / (middle MCP - wrist) in [0.85, 1.15] |
| K17 | segment ratio | meas | middle finger prox/mid and mid/dist each in [1.3, 2.1] |
| K18 | palm width | meas | palm width (index MCP - little MCP span) / hand_L in [0.40, 0.56] |
| P1 | pixel / small sizes | eye | at 32 / 16 / 8 px the hand is a mitten + thumb with the right silhouette, never 5 spikes |
