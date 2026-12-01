# Depiction checklist: skin light, line art, cel, pixel (procedural_humans.md + light sections of each unit file)
Judged on every study sheet's lower rows; owned by the depict lane.

| id | mistake to avoid | type | how it is judged |
|---|---|---|---|
| D1 | plastic skin: one lambert term, white highlights | eye | five terms visible: key with a warm (red-shifted) shadow edge, sky fill from above, bounce, rim, soft subsurface |
| D2 | sclera white | eye | sclera never white, shaded |
| D3 | one flat skin colour / clown cheek discs | eye | face-space zones (forehead yellower, cheeks/nose/ears warmer, jaw cooler), never a disc |
| D4 | more than one key light | eye | one key per sheet |
| D5 | sockets / under-nose / under-lip not darkened | eye | the form shadows exist without extra paint |
| D6 | line art: full outline of nose and lips | eye | silhouette + depth/normal creases + the named lines only (lid, lip slit, nostril, ear rim, knuckle creases) |
| D7 | line art: uniform weight | eye | slit darkest at the corners, lid line heaviest, lower lid light |
| D8 | cel: more than one shadow tone / noisy terminator | eye | one shadow tone, face shadow as a clean shape, cast band under the fringe |
| D9 | pixel: features lost or by luck after downsampling | eye | features redrawn from projected landmarks at each size |
| D10 | pixel: ramp rings, jaggies, orphan pixels | eye | cluster cleanup, selective outline (dark on the shadow side, none on the lit side) |
| D11 | pixel: asymmetric eyes by 1 px in front view | meas + eye | front view eye clusters mirror within 1 px |
| D12 | small heads lose the wave-16 glyph quality | eye | below the size threshold the glyph table is unchanged (byte-identical QUALITY48) |
