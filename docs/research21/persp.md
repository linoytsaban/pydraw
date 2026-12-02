<!-- research 21, persp lane (perspective, space and proportion). Rules: docs/research21/rules/persp.jsonl. Renders, traces and scripts: out/research21/persp/ -->

# Perspective and proportion: one camera, one ground plane, true sizes

58 rules from 60 sources. pydraw status: done 5, partial 38, missing 15. By priority: P1 14 (missing 6, partial 8), P2 22 (missing 5, partial 17), P3 22 (missing 4, partial 13, done 5).

Sources by access: from memory 29, full text 7, in-repo 9, preview / TOC / snippet 15. Rules whose sources were not read this session say [from memory] in the catalogue; numbers are ranges across sources, and the size tables are standard reference values from memory.

## What the renders show

29 renders (26 pair / scene prompts at 512, 3 repeats at 1024, seed 1, `-v` traces) in out/research21/persp/r/; 2x2 sheets s1-s7.png;
prompt list prompts.txt. Two measurement scripts read the traces:

- `eyelevel.py` (horizon-ratio test, Norling's man-high wall in closed form): for a grounded object k = h_px / (y_base - y_h) = H_world / c,
  so with TRUE heights every object must give the same camera height c. Output eyelevel.txt.
- camcheck.txt: the camera each object was actually drawn from, c = (y_base - y_h) * d / f, against the camera the layout logged.

Findings, by cause:

1. **The horizon is moved after the objects are placed (all 18 renders whose trace has a director horizon move; drawn camera off by 19-436%).** pydraw/director.py "horizon on a third" and "off the
   subject's head" change y0 but leave every object's y and h. Drawn camera vs logged: p08 trees 7.3-8.6 m vs 1.60 (the trees stand
   with the horizon far above their crowns, drawn side-on), p10 bus 4.96 vs 1.60, p01/p26 barn 3.40 vs 1.40, p03 car 2.44 vs 1.40,
   p14 0.67 vs 0.13, p17 mouse 0.19 vs 0.08. The layout's own projection (layout.project) is right; the post-move breaks it. Of the 6 renders without a move, 5 are consistent
   (p11 and p16 differ from the first logged camera only because layout later logs 'camera raised x1.75 / x3.74'); p21 girl / horse
   is internally inconsistent (girl 1.10 m, horse 0.85 m).
2. **World heights are compressed for 'illustration scale' (11 of 17 multi-object renders fail the true-size test).** layout.py
   replaces world_h by href * ratio^0.42 (0.6 for on/under) whenever two sizes differ by more than 1.49x. Person/dog is drawn 1.55
   (true 2.8: the dog's back reaches the man's hip, p00), cat/chair 0.70 of the chair (true 0.40, the cat is taller than the seat,
   p04), mouse half the cat (true 1/6, p17), bench 1.1 m so the seated man's feet hang 45 px above the ground (p13), horse as tall as
   the barn door (barn 2x horse, true 5x, p01), lighthouse 1.9x the sailboat (true 4.4, p16), elephant 1.26x a child (true ~2.5, p05),
   house 2.1x too small behind a man (p06), chair 1.34 m beside a 1.8 m bookshelf (p22). compression_table.txt lists 30 pairs.
3. **Things ON a support keep a stale depth.** The row push-back and stagger loops rescale unit members only; 'on' riders are not
   members. p11 lamp d 2.0 on a table at d 4.6 (lamp 2.3x, taller than the table); p14 bird d 1.0 on a fence at 1.4.
4. **Every 2D sprite has one fixed view.** A rug is one-point while the couch and table beside it are front elevations (p11); a chair
   seat (0.45 m) is shown from above by a 0.30 m camera (p04) and a 0.52 m one (p25). Still lifes are right (stilllife.py renders
   real 3D with one camera: rims 0.3, saucers 0.36, bottoms rounder: p09, p18, p27).
5. **No receding linear things.** 'a row of trees along a road' (p08) and 'a cottage at the end of a long road with fences' (p24)
   draw the road as a horizontal band across the frame, trees standing on the asphalt, fences as frontal strips.
6. **Human-scale details are fixed fractions of the sprite**, so a lighthouse door is 28% of the tower (reads as 7 m, p16) and a barn
   door as tall as the horse.
7. **What works.** Projection inside layout (stage._depth and director stagger scale y and h together: three people p07/p28 give
   c 1.00-1.06 m, trees p08 gap / height 0.86-0.91); objects-in-front drawn lower and later (all renders); contact shadows; one-point
   floors, rugs and paths (p11, p14); the still-life painter's ellipses; car / woman (p03, ratio exact because no compression fired).
8. 1024 px repeats the 512 layouts exactly (layout is size independent), so every finding above holds at both sizes.

## Contradictions with research 19 and 20

- research19 composition.md C3 says layout.project() already gives scale diminution from one eye level and only props / furniture
  need to obey the same c. True inside layout(), but the director's horizon moves (H1/H2 implementations) then break it in all 18
  renders where they fire. research19 H1 and H2 (horizon on a third, off the head) are right as composition goals; they must be met by choosing the
  camera height and tilt and re-projecting (persp-048), not by moving the backdrop.
- research19 H1 says an eye-level camera puts the horizon through the head and so the head should go on the upper third; Loomis and
  Norling agree (heads on the horizon). The pydraw rule 'horizon never through the subject's head' (director.py) contradicts the
  eye-level law for standing figures when c is about eye height: it should change c (horizon at chest 0.8-1.3 m or above heads >= 2.1 m),
  persp-003.
- research20 scale.md S4 enlarges held props 1.5-2x for small figures and G4 asks for scale relations against the figure. The layout's
  global size compression (not from research20) goes much further and applies at every size; this lane says keep true ratios and use
  staging (persp-033), allowing only the S4 held-prop enlargement (cap 1.5x, figure under 45 px).
- research20 rule 10 ('the prompt's subject is never under row C, reframe or move it forward') agrees with persp-033: move or reframe,
  never resize the world.

## Top 15 rules

1. **persp-001 Eye level first, one camera** (P1, partial). Pick the camera before anything is drawn: camera height c (metres above the ground plane), level gaze, focal length f (px), horizon row y_h. Every grounded object is then projected from that one camera (h_px = f*H/d, y_base = y_h + f*c/d). Any later change of the horizon row is a camera change and must be applied to every object in the same step: a tilt or crop shifts ALL rows (horizon and every object) by the same dy; a height change recomputes every y_base and h_px from the new c. Never move the backdrop's horizon alone.
  - Params: c_default_standing 1.5-1.7 m; f = image height (vFOV ~53 deg); allowed_post_moves uniform dy shift of everything, or full re-projection. Applies to: all outdoor and indoor scenes. Size: all.
  - Measure: Horizon-ratio test (persp-002): implied camera c_i = H_i * (y_b - y_h) / h_px for every grounded object must equal the logged camera height within 10%.
  - Where: pydraw/layout.py:project (correct) but pydraw/director.py ~l.608-636 'horizon on a third' and 'off the subject's head' change y0 after projection without moving objects
  - Seen: camcheck.txt (c = (y_b - y_h) d / f per object): logged camera 1.40 m vs drawn 3.40 m (p01/p26 horse/barn), 2.44 m (p03 woman/car), 0.77 m (p13 bench), 1.01-1.05 m (p07 three people, logged 1.31); p08 trees logged 1.60 m, drawn 7.3-8.6 m; p10 bus 1.60 vs 4.96; p14 bird scene 0.13 vs 0.67; all 18 renders with a director horizon move are off by 19-436%, the 6 without one are consistent except p21. Visible: p08 trees stand with the horizon far above their crowns as if seen from a roof, yet are drawn side-on.
  - Sources: GURNEY_EL1, GURNEY_EL2, LOOMIS_FD, NORLING, CTRLPAINT_HL, ALBERTI
2. **persp-048 Horizon placement and the eye level are one decision** (P1, missing). The research19 thirds rule for the horizon (0.25-0.38 or 0.62-0.75 of H, never 0.42-0.58) is satisfied by choosing c and the tilt together: for a standing subject with the horizon on the upper third, tilt down (all rows shift) or raise c so the subject is lower in frame; for the lower third, lower c. Then re-project. This keeps research19 H1/H2 and the eye-level law at once.
  - Params: order subject size -> c -> tilt -> project -> check. Applies to: all outdoor. Size: all.
  - Measure: Both checks pass: horizon band (r19) and persp-002 camera spread <= 10%.
  - Where: pydraw/director.py horizon3 / horizon rules and pydraw/thumbs.py search (they move y0 only)
  - Seen: Every render whose trace has 'horizon on a third' or 'off the subject's head' (18 of 24) fails the logged-camera check in camcheck.txt by 19-436%.
  - Sources: R19_H1, LOOMIS_FD, GURNEY_EL1
3. **persp-032 True relative size between every pair** (P1, partial). Keep the real height ratio of things on one ground plane: a 'key' object (a person, a horse, a chair, a door) sets the scale and every other object is projected from its true size (Loomis: 'all figures retain their size relationships, no matter how close or distant'). Do not rescale world heights to make a small thing visible; use staging (persp-033) instead.
  - Params: tolerance apparent/true ratio within x0.85-1.18. Applies to: every object pair. Size: all.
  - Measure: persp-002 pair ratios; compression_table.txt for the layout's systematic error.
  - Where: pydraw/layout.py 'size compression across N concepts (illustration scale)': world_h = href * ratio^0.42 (0.6 for on/under) when the ratio differs by > 1.49x
  - Seen: compression_table.txt: person/dog drawn 1.55 (true 2.82), person/cat 1.94 (4.86), dining table/cup 2.3-3.4 (7.5), horse/red barn 0.50 (0.19), person/house 0.58 (0.27), cat/mouse 2.49 (6.0), lighthouse/boat 1.86 (4.4), person/church 0.39 (0.11). Renders: p00 dog's back at the man's hip (a pony-sized dog), p04 cat taller than the chair seat, p13 bench 1.1 m, p17 mouse half the cat's height, p01 horse as tall as the barn door.
  - Sources: LOOMIS_FD, NORLING, GURNEY_IR, NEUFERT, PANERO, SIZES
4. **persp-033 Staging instead of scale cheating** (P1, partial). When true sizes would make the small thing too small to read (< ~8% H or < 12 px at 512), keep sizes true and fix it with the camera: (1) put the small subject nearer the camera than the big one, at d_small = d_big * (H_small / H_big) * (wanted screen ratio)^-1 (forced perspective; the horizon test still passes); (2) move the camera in and let the big thing be cropped by the frame (the barn wall fills one side, the elephant's legs and belly fill the top); (3) lower the camera toward the small subject's eye. 'X next to Y' (same depth) keeps the true ratio and uses (2) and (3) only.
  - Params: min_readable >= 8% H or 12 px; depth_ratio (H_small/H_big)/(wanted ratio). Applies to: small animals with people, objects with buildings, people with big animals or vehicles. Size: all.
  - Measure: After layout: every named thing >= its readable floor AND the persp-002 test passes.
  - Where: pydraw/layout.py: min_px floor (11% H, moves things nearer: correct mechanism), director stagger; the compression rule should be replaced by this
  - Seen: p17 mouse/cat could stage the mouse in front at 1/3 the cat's distance; p01 horse/barn could crop the barn at the frame top; p05 child/elephant could crop the elephant (currently elephant only 1.26x the child).
  - Sources: GURNEY_IR, LOOMIS_FD, NORLING, MATEU_FI, BLOCK
5. **persp-020 Things ON a support share its depth** (P1, partial). An object resting on a support (lamp on a table, bird on a fence, cup on a shelf, rider on a horse) is at the support's depth: after EVERY change of the support's distance (row push-back, stagger, minimum-size pull, depth-far) recompute the rider's d, h and contact row with the support. Its base row is the support's top-plane row at the same depth.
  - Params: rider_d = support d (+- the offset on the support's top); contact base row inside the support's top plane. Applies to: tabletop things, perched animals, riders. Size: all.
  - Measure: For every 'on' pair in the trace: |d_rider - d_support| / d_support < 0.05.
  - Where: pydraw/layout.py: the 'row too wide -> pushed back' and stagger loops multiply m.d only for unit members; 'on' riders are not unit members (see also phys-001)
  - Seen: p11: table d 4.6 after push-back x2.27 and stagger, lamp still d 2.0 -> lamp drawn 2.3x (taller than the table); p14: fence pushed back x1.40 to d 1.4, bird stays at d 1.0 -> bird 1.4x on top of the compression.
  - Sources: NORLING, LOOMIS_FD, PHYS
6. **persp-045 Every sprite drawn from the picture's eye** (P1, missing). All objects in a picture are seen from one station point: each sprite's view (side elevation, slightly-from-above 3/4, top view) is chosen from its own elevation angle a = atan((c - z_mid) / d) and its horizontal angle b = atan((x - x_cv) / (f)) (left of centre shows its right side). Mixed station points (a rug in one-point, a table in elevation, a chair from above) are the commonest perspective error after the eye level.
  - Params: views elevation |a|<4 deg; low 3/4 4-25 deg; high 3/4 25-60; top > 60. Applies to: all 2D drawers. Size: all.
  - Measure: Per object: drawn view class vs the class computed from a and b; count mismatches per picture.
  - Where: pydraw/concepts/* drawers need a view parameter fed from layout (it.view exists only as (W, H, y0))
  - Seen: p11 (rug one-point, couch and table elevation, lamp side), p04 (rug one-point, chair from above at a 0.3 m eye), p22 (back-wall shelves elevation with a floor at a low angle).
  - Sources: NORLING, LOOMIS_FD, ROBERTSON_HTD, GURNEY_EL2, MATEU_FP
7. **persp-005 Above vs below eye level (upshot / downshot)** (P1, partial). Every horizontal plane at height z shows its top when z < c and its underside when z > c; the plane's apparent depth is proportional to |c - z| / d (zero at eye level: an edge-on line). Choose each sprite's view from that: elevation angle a = atan((c - z_mid) / d). |a| < 4 deg -> pure elevation (no top plane, seat / table top / roof eave as one line); 4-25 deg -> top (or underside) plane at depth ~ sin(a) x the plane's real depth; > 25 deg -> strong top view. One picture = one sign convention for all objects.
  - Params: edge_on_band |a| < 4 deg; top_depth plane_depth_px ~ w_px * sin(a). Applies to: furniture, vehicles, buildings, tables, boxes. Size: all.
  - Measure: For each object with a known top plane (registry flag), sign and size of the visible top vs (c - z) / d.
  - Where: pydraw/stilllife.py (true 3D camera, done); the 2D concept drawers in pydraw/concepts/* draw one fixed view
  - Seen: p04 cat/chair c = 0.30 m: chair seat (0.45 m, above the eye) drawn showing its top; p25 dog/chair c = 0.52 m at d = 1.4 m (a = 3 deg, the seat should be edge-on): seat top shown wide; p11 living room (camera raised to 1.19 m): table top correctly from above but the couch (seat 0.74 m below the eye at 3.7 m, a = 11 deg) is a pure front elevation. Still lifes p09/p18/p27 are right (3D).
  - Sources: GURNEY_EL1, NORLING, PROKO_EYE, LOOMIS_SD, ROBERTSON_HTD
8. **persp-002 Horizon-ratio test (the man-high wall)** (P1, missing). For any grounded object on a level ground plane, k = h_px / (y_base - y_h) = H_world / c, independent of depth. So (a) for every pair of grounded objects k_a / k_b must equal H_a / H_b (true size ratio) and (b) c_i = H_i / k_i must be the same for all objects. Use it both to place things (Norling Step 9: carry a reference height to any spot via the horizon) and as the post-layout check. Objects whose base is above y_h cannot be grounded (floating or on a hill).
  - Params: tolerance_c +-10%; tolerance_ratio x0.85-1.18 of the true ratio. Applies to: all scenes with 2+ grounded objects. Size: all.
  - Measure: out/research21/persp/eyelevel.py over -v traces (geom line + layout lines): prints c_i per object, spread, and app/true ratio per pair.
  - Where: new check in pydraw/thumbs.py or a tools/ critic; data already in the geom trace line
  - Seen: eyelevel.txt spreads: p16 boat/lighthouse x2.36, p24 house/fence x3.17, p00 man/dog x1.84, p04 cat/chair x1.74, p22 bookshelf/chair x1.50; passes: p03 woman/car x1.00, p07 three people x1.05, p25 dog/chair x1.05.
  - Sources: NORLING, LOOMIS_FD, SEDGWICK, GURNEY_EL2
9. **persp-018 Things along a road, river, fence or railway** (P1, missing). 'Along / lining / beside a road (river, path, canal, track, avenue)' means the linear thing recedes (a one-point band whose edges meet at a VP on the horizon, VP at 0.35-0.65 W) and the repeated things stand on its edges at equal world spacing, so they shrink and bunch toward the VP (persp-017). 'At the end of the road' puts the object at or near the VP, small.
  - Params: vp_x 0.35-0.65 W; spacing equal in world units. Applies to: roads, avenues, rivers, fences, railways. Size: all.
  - Measure: Road edge lines converge (fitted VP on the horizon); repeated items' bases lie on one edge line.
  - Where: pydraw/understanding.py or language.py (parse 'along'), pydraw/layout.py (a linear-recession arrangement), pydraw/world.py road
  - Seen: p08 'a row of trees along a road': the road is a horizontal band across the frame, the trees stand in the middle of the asphalt. p24 'a cottage at the end of a long road with fences': horizontal road band, frontal fence pieces, the cottage on the far sidewalk.
  - Sources: NORLING, LOOMIS_SD, GURNEY_IR, CHING_DD
10. **persp-021 Seated figures and the seat's height** (P1, partial). Use a key seated figure: seat 0.42-0.48 m (bench 0.40-0.45), lower leg + foot = seat height, so the feet rest on the ground plane under the knees; seated adult head top 1.25-1.35 m, eye 1.15-1.2 m; thighs horizontal. Scale the seat from the person (or vice versa) with these numbers; never let the feet end above the ground the seat stands on.
  - Params: seat 0.42-0.48 m; seated_head_top 0.72-0.77 of stature; feet_gap 0 px. Applies to: people on chairs, benches, sofas, logs. Size: all.
  - Measure: Lowest foot pixel row vs the seat's ground-contact row: gap <= 1 px at 512.
  - Where: pydraw/rig sitting pose + pydraw/layout.py 'on' placement; compression changes the bench to 1.1 m
  - Seen: p13 man on a bench: bench drawn 1.1 m tall (compression), the man's feet end about 45 px (512) above the ground line where the bench legs stand. phys lane saw the same on a chair (its p13).
  - Sources: LOOMIS_FD, PANERO, DREYFUSS, PHYS
11. **persp-009 One-point: the room and its furniture share a VP** (P1, missing). A box face parallel to the picture plane stays a true rectangle; its receding edges go to the centre of vision (CV) on the horizon. In a one-point room every piece of furniture square to the room uses the same CV, so a couch or table shows its end or side face converging to it (left of CV: right side visible; right of CV: left side visible) and its top plane per persp-005. Furniture set at an angle uses two VPs on the same horizon (Norling Step 11).
  - Params: cv_x 0.35-0.65 W; side_face_visible on the side facing the CV. Applies to: interiors, street scenes. Size: all.
  - Measure: For each box sprite: side face present on the CV side; its edges' VP within 2% W of the room's VP.
  - Where: pydraw/concepts/indoor.py drawers (one elevation view); pydraw/world.py dress_room
  - Seen: p11 living room: rug and floor are one-point, couch and table are front elevations (research19 C4 found the same in 33/34/35).
  - Sources: NORLING, LOOMIS_SD, CHING_DD, ROBERTSON_HTD
12. **persp-003 Heads on the horizon** (P1, partial). With a standing eye-level camera (c = standing eye height 1.5-1.65 m) the horizon passes through the eyes of every standing adult on the same ground plane, near or far. With c = k * eye height the horizon cuts every such figure at the same fraction k of its eye height (crouching viewer: pelvis; seated viewer 1.15 m: chest). To keep the horizon off the subject's head (composition, research19 H2), choose c so the cut falls at 0.45-0.75 of stature (horizon at chest / waist) or c >= 1.2 * stature (horizon above all heads, a look-down), then re-project; do not slide the horizon.
  - Params: eye_height 0.93-0.94 of stature; chest_cut_c 0.8-1.3 m; above_heads_c >= 2.1 m. Applies to: people, crowds, street scenes. Size: all.
  - Measure: Fraction f_i = (y_b - y_h)/h_px is equal (+-0.05) for all standing adults; f = c / stature.
  - Where: pydraw/director.py horizon rules; pydraw/layout.py cam = .8 * ref.world_h
  - Seen: p07/p28 three people: f = 0.41 / 0.39 / 0.41 (consistent because stage/stagger scales y and h together), but the horizon was moved from 131 to 159 so it cuts them at the hip: an effective 0.7 m camera with figures drawn as from standing height. p21 girl/horse: horizon at the girl's crown (c ~1.1 m) but at the horse's mid-chest (c ~0.85 m).
  - Sources: LOOMIS_FD, NORLING, GURNEY_EL2, KIOLIA
13. **persp-008 Vanishing points live on the horizon** (P1, partial). All parallel horizontal edges (floor boards, rugs, roads, table edges, eaves, box tops, roof ridges, cast-shadow sides under a side sun) meet at one vanishing point on the horizon row; each direction has its own VP but all VPs share y_h. Parallel lines that are not horizontal (a ramp, a lid, a sloping street) vanish on a vertical line through the horizon VP of their plan direction.
  - Params: vp_row_tolerance within 2% H of y_h. Applies to: architecture, furniture, roads, floors, vehicles. Size: all.
  - Measure: Fit lines to straight edges per object (Hough on the id-masked edge map); intersect each set; |y_vp - y_h| < 0.02 H.
  - Where: pydraw/world.py cobbles(vx) / crop_rows, scenes room floor, rugs converge to a VP on y0; concept sprites do not
  - Seen: p11 floor, rug and boards converge to a VP near the centre at the horizon (good) while couch and table are flat elevations; p14 path converges correctly; p01 barn side wall converges upward but its VP is not tied to the horizon row.
  - Sources: GURNEY_EL2, NORLING, LOOMIS_SD, DAMELIO, ROBERTSON_HTD, DRAWABOX
14. **persp-056 Eye-level consistency score for the bench** (P1, missing). Report per render: camera spread = max(c_i) / min(c_i) over grounded objects using true heights (pass <= 1.10), drawn horizon vs logged camera (|c_implied / c_logged - 1| <= 0.1), and the worst pair ratio error (pass within x0.85-1.18). Run it on every bench prompt with 2+ grounded objects.
  - Params: pass_spread <= 1.10; pass_pair x0.85-1.18. Applies to: bench. Size: all.
  - Measure: out/research21/persp/eyelevel.py
  - Where: bench/ or tools/ (reads the -v trace)
  - Seen: Sweep (camcheck.txt, eyelevel.txt): 18 of 24 renders fail the logged-camera check, exactly those with a director horizon move (worst +436% for p08 trees); 11 of 17 multi-object renders fail the true-size spread (the size compression).
  - Sources: NORLING, LOOMIS_FD, SEDGWICK
15. **persp-035 Human-scale details tell a building's size** (P2, missing). Doors (2.0-2.1 m), steps (0.15-0.18 m risers), window sills (0.8-1.0 m), railings (0.9-1.1 m), floors (2.7-3.2 m residential, 3.5-4.5 m commercial), bricks (65-75 mm courses) and lamp posts are fixed human sizes; draw them from the building's world scale (door_px = 2.05 / H_building * h_px) so a 22 m lighthouse has a door ~10% of its height and an 8-10 m barn a 3-4 m door. Norling: place people by a mark on the doorway ('the average person would reach a certain height on the doorway').
  - Params: door 2.0-2.1 m; storey 2.7-3.2 m (house), 3.5-4.5 m (shop); door_vs_person 1.15-1.25 x stature. Applies to: houses, barns, towers, lighthouses, churches, castles. Size: all.
  - Measure: Door bbox height / building height vs 2.05 / H_world (+-25%); door / adjacent person height 1.1-1.3.
  - Where: pydraw/concepts/structures.py and other building drawers (details are fixed fractions of the sprite)
  - Seen: p16 lighthouse door is ~28% of the tower (reads as a 7 m tower); p01/p26 barn door is as tall as the horse (a 9 m barn should have a ~3.5 m door, 2x the horse); p06 cottage door about 0.6 of the man's height.
  - Sources: GURNEY_IR, CHING_AG, NEUFERT, NORLING

## All rules, grouped by lesson

### A. Horizon, eye level and one camera

- **persp-001 Eye level first, one camera** (P1, partial). Pick the camera before anything is drawn: camera height c (metres above the ground plane), level gaze, focal length f (px), horizon row y_h. Every grounded object is then projected from that one camera (h_px = f*H/d, y_base = y_h + f*c/d). Any later change of the horizon row is a camera change and must be applied to every object in the same step: a tilt or crop shifts ALL rows (horizon and every object) by the same dy; a height change recomputes every y_base and h_px from the new c. Never move the backdrop's horizon alone.
  - Params: c_default_standing 1.5-1.7 m; f = image height (vFOV ~53 deg); allowed_post_moves uniform dy shift of everything, or full re-projection. Applies to: all outdoor and indoor scenes. Size: all.
  - Measure: Horizon-ratio test (persp-002): implied camera c_i = H_i * (y_b - y_h) / h_px for every grounded object must equal the logged camera height within 10%.
  - Where: pydraw/layout.py:project (correct) but pydraw/director.py ~l.608-636 'horizon on a third' and 'off the subject's head' change y0 after projection without moving objects
  - Seen: camcheck.txt (c = (y_b - y_h) d / f per object): logged camera 1.40 m vs drawn 3.40 m (p01/p26 horse/barn), 2.44 m (p03 woman/car), 0.77 m (p13 bench), 1.01-1.05 m (p07 three people, logged 1.31); p08 trees logged 1.60 m, drawn 7.3-8.6 m; p10 bus 1.60 vs 4.96; p14 bird scene 0.13 vs 0.67; all 18 renders with a director horizon move are off by 19-436%, the 6 without one are consistent except p21. Visible: p08 trees stand with the horizon far above their crowns as if seen from a roof, yet are drawn side-on.
  - Sources: GURNEY_EL1, GURNEY_EL2, LOOMIS_FD, NORLING, CTRLPAINT_HL, ALBERTI
- **persp-002 Horizon-ratio test (the man-high wall)** (P1, missing). For any grounded object on a level ground plane, k = h_px / (y_base - y_h) = H_world / c, independent of depth. So (a) for every pair of grounded objects k_a / k_b must equal H_a / H_b (true size ratio) and (b) c_i = H_i / k_i must be the same for all objects. Use it both to place things (Norling Step 9: carry a reference height to any spot via the horizon) and as the post-layout check. Objects whose base is above y_h cannot be grounded (floating or on a hill).
  - Params: tolerance_c +-10%; tolerance_ratio x0.85-1.18 of the true ratio. Applies to: all scenes with 2+ grounded objects. Size: all.
  - Measure: out/research21/persp/eyelevel.py over -v traces (geom line + layout lines): prints c_i per object, spread, and app/true ratio per pair.
  - Where: new check in pydraw/thumbs.py or a tools/ critic; data already in the geom trace line
  - Seen: eyelevel.txt spreads: p16 boat/lighthouse x2.36, p24 house/fence x3.17, p00 man/dog x1.84, p04 cat/chair x1.74, p22 bookshelf/chair x1.50; passes: p03 woman/car x1.00, p07 three people x1.05, p25 dog/chair x1.05.
  - Sources: NORLING, LOOMIS_FD, SEDGWICK, GURNEY_EL2
- **persp-003 Heads on the horizon** (P1, partial). With a standing eye-level camera (c = standing eye height 1.5-1.65 m) the horizon passes through the eyes of every standing adult on the same ground plane, near or far. With c = k * eye height the horizon cuts every such figure at the same fraction k of its eye height (crouching viewer: pelvis; seated viewer 1.15 m: chest). To keep the horizon off the subject's head (composition, research19 H2), choose c so the cut falls at 0.45-0.75 of stature (horizon at chest / waist) or c >= 1.2 * stature (horizon above all heads, a look-down), then re-project; do not slide the horizon.
  - Params: eye_height 0.93-0.94 of stature; chest_cut_c 0.8-1.3 m; above_heads_c >= 2.1 m. Applies to: people, crowds, street scenes. Size: all.
  - Measure: Fraction f_i = (y_b - y_h)/h_px is equal (+-0.05) for all standing adults; f = c / stature.
  - Where: pydraw/director.py horizon rules; pydraw/layout.py cam = .8 * ref.world_h
  - Seen: p07/p28 three people: f = 0.41 / 0.39 / 0.41 (consistent because stage/stagger scales y and h together), but the horizon was moved from 131 to 159 so it cuts them at the hip: an effective 0.7 m camera with figures drawn as from standing height. p21 girl/horse: horizon at the girl's crown (c ~1.1 m) but at the horse's mid-chest (c ~0.85 m).
  - Sources: LOOMIS_FD, NORLING, GURNEY_EL2, KIOLIA
- **persp-004 Viewer height from the subject** (P2, partial). Choose c by whose eyes the picture is seen through: standing adult 1.5-1.7 m; seated adult 1.1-1.2 m; child 0.9-1.2 m; pet / small-animal eye 0.1-0.4 m (about the subject's own eye height); worm's eye 0.02-0.15 m; first floor window 4-5 m; aerial 30-300 m. Photographers standing to shoot a model put the horizon at chest-shoulder height. Low c is a statement (the small subject's world); the backdrop must then be drawn from that height too.
  - Params: standing 1.5-1.7 m; seated 1.1-1.2 m; pet 0.1-0.4 m; aerial >= 30 m. Applies to: all. Size: all.
  - Measure: Logged camera height vs subject class; with persp-001 the drawn horizon must agree.
  - Where: pydraw/layout.py cam = clamp(.8 * ref.world_h, .08, 1.6) (subject-relative, works); backdrops ignore c
  - Seen: p17 mouse/cat: c = 0.08 m (mouse eye) but the farm backdrop with fence, field rows and barn is drawn as from 1.5 m and the horizon was moved up to 0.38 H; p04 cat/chair c = 0.30 m with the chair seat seen from above.
  - Sources: NORLING, GURNEY_EL2, PROKO_EYE, OGA
- **persp-005 Above vs below eye level (upshot / downshot)** (P1, partial). Every horizontal plane at height z shows its top when z < c and its underside when z > c; the plane's apparent depth is proportional to |c - z| / d (zero at eye level: an edge-on line). Choose each sprite's view from that: elevation angle a = atan((c - z_mid) / d). |a| < 4 deg -> pure elevation (no top plane, seat / table top / roof eave as one line); 4-25 deg -> top (or underside) plane at depth ~ sin(a) x the plane's real depth; > 25 deg -> strong top view. One picture = one sign convention for all objects.
  - Params: edge_on_band |a| < 4 deg; top_depth plane_depth_px ~ w_px * sin(a). Applies to: furniture, vehicles, buildings, tables, boxes. Size: all.
  - Measure: For each object with a known top plane (registry flag), sign and size of the visible top vs (c - z) / d.
  - Where: pydraw/stilllife.py (true 3D camera, done); the 2D concept drawers in pydraw/concepts/* draw one fixed view
  - Seen: p04 cat/chair c = 0.30 m: chair seat (0.45 m, above the eye) drawn showing its top; p25 dog/chair c = 0.52 m at d = 1.4 m (a = 3 deg, the seat should be edge-on): seat top shown wide; p11 living room (camera raised to 1.19 m): table top correctly from above but the couch (seat 0.74 m below the eye at 3.7 m, a = 11 deg) is a pure front elevation. Still lifes p09/p18/p27 are right (3D).
  - Sources: GURNEY_EL1, NORLING, PROKO_EYE, LOOMIS_SD, ROBERTSON_HTD
- **persp-006 Horizon row vs camera tilt** (P2, partial). Raising the camera does not move the horizon in the image; only tilting the gaze does (Gurney: the line changes 'only if you directed the angle of your gaze more downward or upward'). So: 'high camera / from above' = bigger c AND a downward tilt (horizon high, 0.15-0.3 H); 'from below / towering' = small c and an upward tilt (horizon low, 0.7-0.9 H). For a tilt of p deg, y_h moves by f * tan(p) and every object row moves with it (and verticals start to converge, persp-011).
  - Params: tilt_shift dy = f * tan(pitch); high_horizon 0.15-0.3 H; low_horizon 0.7-0.9 H. Applies to: camera words. Size: all.
  - Measure: When y_h != the centre row, the logged pitch must explain it and objects must have moved by the same dy.
  - Where: pydraw/layout.py camera high/low set y0 and cam together before projection (good); director horizon moves are not tilts
  - Seen: Trace lines 'director: horizon on a third (126 -> 97)' in p01/p08/p10/p14/p17/p24 move only the backdrop.
  - Sources: GURNEY_EL2, NORLING, LOOMIS_FD
- **persp-007 No horizon move below a low camera** (P2, missing). If c < 0.5 m (pet / worm's eye) the horizon stays at or below the subject's eye row; a 'more ground' composition is made by tilting down (all rows move) or by raising c, never by lifting the backdrop horizon above a low camera.
  - Params: low_c < 0.5 m. Applies to: small animals, toys, macro. Size: all.
  - Measure: y_h >= the subject's eye row when c < 0.5 m.
  - Where: pydraw/director.py horizon3 guard
  - Seen: p17 mouse/cat: camera 0.08 m, horizon moved 137 -> 97 (0.38 H): a mouse-eye picture with the horizon high above the mouse.
  - Sources: NORLING, GURNEY_EL2
- **persp-048 Horizon placement and the eye level are one decision** (P1, missing). The research19 thirds rule for the horizon (0.25-0.38 or 0.62-0.75 of H, never 0.42-0.58) is satisfied by choosing c and the tilt together: for a standing subject with the horizon on the upper third, tilt down (all rows shift) or raise c so the subject is lower in frame; for the lower third, lower c. Then re-project. This keeps research19 H1/H2 and the eye-level law at once.
  - Params: order subject size -> c -> tilt -> project -> check. Applies to: all outdoor. Size: all.
  - Measure: Both checks pass: horizon band (r19) and persp-002 camera spread <= 10%.
  - Where: pydraw/director.py horizon3 / horizon rules and pydraw/thumbs.py search (they move y0 only)
  - Seen: Every render whose trace has 'horizon on a third' or 'off the subject's head' (18 of 24) fails the logged-camera check in camcheck.txt by 19-436%.
  - Sources: R19_H1, LOOMIS_FD, GURNEY_EL1

### B. Vanishing points: one, two and three point

- **persp-008 Vanishing points live on the horizon** (P1, partial). All parallel horizontal edges (floor boards, rugs, roads, table edges, eaves, box tops, roof ridges, cast-shadow sides under a side sun) meet at one vanishing point on the horizon row; each direction has its own VP but all VPs share y_h. Parallel lines that are not horizontal (a ramp, a lid, a sloping street) vanish on a vertical line through the horizon VP of their plan direction.
  - Params: vp_row_tolerance within 2% H of y_h. Applies to: architecture, furniture, roads, floors, vehicles. Size: all.
  - Measure: Fit lines to straight edges per object (Hough on the id-masked edge map); intersect each set; |y_vp - y_h| < 0.02 H.
  - Where: pydraw/world.py cobbles(vx) / crop_rows, scenes room floor, rugs converge to a VP on y0; concept sprites do not
  - Seen: p11 floor, rug and boards converge to a VP near the centre at the horizon (good) while couch and table are flat elevations; p14 path converges correctly; p01 barn side wall converges upward but its VP is not tied to the horizon row.
  - Sources: GURNEY_EL2, NORLING, LOOMIS_SD, DAMELIO, ROBERTSON_HTD, DRAWABOX
- **persp-009 One-point: the room and its furniture share a VP** (P1, missing). A box face parallel to the picture plane stays a true rectangle; its receding edges go to the centre of vision (CV) on the horizon. In a one-point room every piece of furniture square to the room uses the same CV, so a couch or table shows its end or side face converging to it (left of CV: right side visible; right of CV: left side visible) and its top plane per persp-005. Furniture set at an angle uses two VPs on the same horizon (Norling Step 11).
  - Params: cv_x 0.35-0.65 W; side_face_visible on the side facing the CV. Applies to: interiors, street scenes. Size: all.
  - Measure: For each box sprite: side face present on the CV side; its edges' VP within 2% W of the room's VP.
  - Where: pydraw/concepts/indoor.py drawers (one elevation view); pydraw/world.py dress_room
  - Seen: p11 living room: rug and floor are one-point, couch and table are front elevations (research19 C4 found the same in 33/34/35).
  - Sources: NORLING, LOOMIS_SD, CHING_DD, ROBERTSON_HTD
- **persp-010 Two-point spacing and the right-angle test** (P2, missing). For a box seen corner-on, put the two VPs far apart: with the box turned t deg from the picture plane its VPs lie at f*tan(t) and f*cot(t) either side of the CV, so their separation = 2f / sin(2t) >= 2f (about 2 W at pydraw's f = H). The near corner of a right-angled base must be drawn wider than 90 deg (Loomis: 'a right angle can not be represented by anything less than a right angle'); closely spaced VPs give 'violent or warped perspective' (Norling).
  - Params: vp_separation >= 2 f (>= 1.7-2 W); near_corner_angle > 90 deg, typically 100-150 deg. Applies to: buildings, boxes, furniture at an angle, vehicles 3/4. Size: all.
  - Measure: Angle between the two base edges at the nearest corner in the image > 90 deg; VP separation from fitted lines.
  - Where: concept drawers that show a side face (pydraw/concepts/structures.py houses, barns)
  - Seen: p06 cottage and p01/p26 barn show a side face as an oblique parallelogram; there is no shared VP pair, so the near-corner test cannot hold by construction.
  - Sources: NORLING, LOOMIS_SD, BYU_CONE, MONTAGUE
- **persp-011 Three-point only when the camera tilts** (P3, partial). Verticals stay vertical while the gaze is level (two-point). When the prompt asks for looking up / towering / from below / aerial, verticals converge to a third VP on the vertical through the CV at distance f / tan(pitch) above (looking up) or below (looking down). Use a pitch of 15-35 deg for 'towering', 60-90 for straight up or down (Norling Step 18: tops seen as squares, one-point).
  - Params: third_vp_distance f / tan(pitch); towering_pitch 15-35 deg. Applies to: tall buildings, giants, aerial. Size: all.
  - Measure: Angle of building verticals vs image vertical grows with distance from the CV column, in the direction of the third VP.
  - Where: pydraw3d/camera.py (lens shift keeps verticals straight; 3D path); 2D path never converges verticals
  - Seen: Not exercised in this sweep (no 'from below' prompt); the 2D path draws only plumb verticals by construction.
  - Sources: NORLING, ROBERTSON_HTD, MATEU_FP, CAMERA3D
- **persp-012 Cone of vision** (P3, done). Keep the picture inside a 30-60 deg cone of vision from the station point; objects outside it distort (stretched circles, sheared boxes). Norling: extending a drawing past the centre of interest 'the buildings become misshapen'. A wider view needs a new picture, not stretched VPs.
  - Params: fov 30-60 deg (pydraw vFOV 53 deg, square frame). Applies to: all. Size: all.
  - Measure: f >= 0.87 W (60 deg horizontal); circles near the frame edge keep minor/major within 10% of the centre value.
  - Where: pydraw/layout.py focal = H
  - Seen: All renders use f = H (53 deg); no wide-angle stretching seen.
  - Sources: BYU_CONE, SIMPLIFYING_PERSP, THEATRE_CONE, NORLING, CHING_DD
- **persp-013 Inclined planes and the false eye level** (P3, missing). A sloping road or street vanishes at a point on the vertical through its plan VP: above the horizon for uphill, below for downhill (the 'false eye level'). Buildings beside the slope keep level lines to the true horizon; cars on the slope share the slope's VP. Steps: each tread level, risers vertical.
  - Params: uphill_vp above y_h on the plan VP column; downhill_vp below y_h. Applies to: hills, streets, stairs. Size: all.
  - Measure: Fit the road edges' VP; it must lie off the horizon by f * tan(slope) with buildings' VPs on the horizon.
  - Where: pydraw/world.py roads / paths (all level)
  - Seen: Not exercised (no hill-road prompt); every road in the sweep is level.
  - Sources: NORLING, DAMELIO, ROBERTSON_HTD
- **persp-051 Boxes first, then the thing (bricks in perspective)** (P2, missing). Construct every object from its bounding box in perspective (Norling: 'When the drawing is irregular in shape like a grand piano we can place it correctly into the perspective of a room by first drawing it as a large box'); details are placed inside the box faces with diagonals and measured fractions. In code: each drawer receives the 8 projected box corners instead of an (x, y, w, h) rectangle.
  - Params: input 8 projected corners (or 4 + VP). Applies to: all box-like concepts. Size: all.
  - Measure: Drawer API takes corners; sprite edges lie on the box edges (+-1 px).
  - Where: pydraw/concepts/* drawer signature (cv, x, y, w, h, ...); pydraw3d (3D path) already does it
  - Seen: All 2D sprites in the sweep are elevations fitted to an upright rectangle.
  - Sources: NORLING, LOOMIS_SD, ROBERTSON_HTD, DOBLIN
- **persp-052 Measuring depth with a diagonal (grids and tiles)** (P3, partial). Lay out square tiles, boards and grids by projecting each line from world coordinates (or with the diagonal-VP method): a square floor tile's diagonal goes to a point on the horizon at distance f from the CV (the 45 deg distance point). Every row of tiles is then correctly foreshortened; checkerboards must not have equal-height rows.
  - Params: distance_point CV +- f on the horizon. Applies to: floors, checkerboards, paving, fields. Size: all.
  - Measure: Row heights of a tiled floor follow 1/d (ratio of successive rows constant for equal world depth).
  - Where: pydraw/world.py cobbles / deck / crop_rows (projected); room floors
  - Seen: p11 floorboards converge correctly; research19 saw a strongly receding checker floor (34) with orthographic furniture.
  - Sources: NORLING, LOOMIS_SD, DAMELIO, ROBERTSON_HTD, DOBLIN

### C. Ellipses, cylinders and rotations

- **persp-014 Ellipses from the camera** (P2, partial). A circle in perspective is an ellipse whose minor/major ratio = sin of the angle between the sight line and the circle's plane: for a horizontal circle at height z and distance D from a camera at height c, ratio = |c - z| / sqrt((c - z)^2 + D^2). Ellipses are flattest near eye level and open up away from it; the lower ellipse of a cylinder below eye level is rounder than the upper one (ratio 1.1-1.3x for a cup); the minor axis lies on the cylinder's axis (Norling's 'T': long axis is the crossbar, the axis is the stem); never a straight line or a full circle for a rim in a perspective view.
  - Params: cup_rim_table_stilllife 0.25-0.45; bottom_vs_top 1.1-1.3x rounder. Applies to: cups, bowls, vases, wheels, barrels, towers, round tables, ponds. Size: all.
  - Measure: Fit an ellipse to each rim on the edge map; ratio within +-0.06 of the formula; order of ratios follows |c - z|.
  - Where: pydraw/stilllife.py revolve() with a real camera (done for still lifes); 2D sprites (barrels, fountains, round tables, wells, towers) use fixed ratios
  - Seen: p02, p09, p18, p27: cup rims ~0.3, saucer ~0.36 (rounder, lower), bowl rim and vase mouth consistent with one eye (good). Not checked: wells and fountains in landscapes.
  - Sources: NORLING, LOOMIS_SD, ROBERTSON_HTD, BYU_CYL, DRAWABOX, EISSEN
- **persp-015 Wheels and turned circles** (P3, partial). A wheel's ellipse has its minor axis along the axle, which points to the vehicle's side VP; front and back wheels of one car differ (the far one narrower in 2-point); a side elevation (axle toward the viewer) shows full circles only when the car's side is parallel to the picture plane.
  - Params: minor_axis along the axle, toward the side VP. Applies to: vehicles, bicycles, carts. Size: all.
  - Measure: Wheel ellipse minor-axis angle vs fitted axle direction within 5 deg.
  - Where: pydraw/concepts/vehicles.py (side elevations only, correct for that view)
  - Seen: p03 car, p10 bus, p19 bicycle, p20 tractor: all pure side views with circle wheels, consistent. No 3/4 vehicle view exists in the 2D path.
  - Sources: NORLING, ROBERTSON_HTD, EISSEN
- **persp-053 Hinged and rotated parts on ellipses** (P3, missing). Doors, lids, flaps, arms of a windmill and clock hands rotate on ellipses in the plane of rotation: a half-open door's free edge lies on the ellipse traced by its width around the hinge, projected with the room's camera; a windmill's sail tips lie on one ellipse whose minor axis points along the hub axle.
  - Params: path projected circle of radius = part length. Applies to: doors, lids, windmills, wheels, clocks. Size: all.
  - Measure: Free-edge points lie on the projected circle (+-2 px).
  - Where: concept drawers for windmill, door, chest (fixed frontal poses)
  - Seen: Not exercised; windmills and chests are frontal in 2D.
  - Sources: ROBERTSON_HTD, EISSEN, NORLING
- **persp-057 Ellipse drawing practice -> exact ellipses** (P3, partial). Hand practice (ghosting, drawing through 2-3 times, the pin-and-string or two-circle constructions in Norling Step 13) exists to approximate a true ellipse; code draws the exact projected circle, so the rule is only: rasterise ellipses from the projection with sub-pixel anti-aliasing, and at pixel sizes use a symmetric pixel ellipse (no lumps: run lengths monotonic per quadrant).
  - Params: pixel_runs monotonic per quadrant. Applies to: pixel style ellipses. Size: <= 64 px rims at 512.
  - Measure: Run-length sequence of each rim per quadrant is monotonic.
  - Where: pydraw/canvas.py ellipse, pydraw/pixelcraft.py cleanup
  - Seen: p18 / p27 rims are clean; small 2D sprite rims not checked.
  - Sources: DRAWABOX, NORLING, EISSEN

### D. Spacing, diagonals and recession

- **persp-016 Centres and divisions by diagonals** (P3, missing). The centre of a rectangle in perspective is where its diagonals cross, not its measured midpoint: a door 'in the centre' of a receding wall, a roof ridge over a gable, a window between two others, a vase in the middle of a table all sit at the diagonal crossing (Norling: the billboard's perspective centre lies 'some distance to the right of the center by measurement'). Repeat halving for quarters (Doblin's subdivided squares).
  - Params: method intersect diagonals; line through it to the VP. Applies to: architecture, tables, patterns on receding planes. Size: all.
  - Measure: Distance of a centred feature from the diagonal crossing < 2% of the face width.
  - Where: concept drawers with receding faces (houses, barns, tables) once persp-009/010 exist
  - Seen: Not testable on current sprites (no receding faces with centred features).
  - Sources: NORLING, LOOMIS_SD, ROBERTSON_HTD, DOBLIN
- **persp-017 Equal intervals recede (posts, windows, trees, sleepers)** (P2, partial). Equally spaced repeats along a receding line have screen gaps that shrink as 1/d: with two posts drawn, the third is where the line from the top of post 1 through the middle of post 2 meets the base line (Norling Step 12). Closed form: each repeat's x, base row and height come from its own depth d_i = d_0 + i * s; so gap_i / h_i stays constant along a level row.
  - Params: gap_over_height constant along the row (+-10%). Applies to: fences, rows of trees, street lamps, windows, columns, railway sleepers, crowds in a line. Size: all.
  - Measure: For a detected row: sort by depth; std/mean of gap_i / h_i < 0.1.
  - Where: pydraw/director.py stagger (few items) and pydraw/stage.py _depth; fences are frontal strips
  - Seen: p08 row of trees: gaps 52/44/40 px vs heights 57/51/46: gap/h = 0.91/0.86/0.87 (good) but the row stands across the road, not along it.
  - Sources: NORLING, LOOMIS_SD, DAMELIO, ROBERTSON_HTD
- **persp-018 Things along a road, river, fence or railway** (P1, missing). 'Along / lining / beside a road (river, path, canal, track, avenue)' means the linear thing recedes (a one-point band whose edges meet at a VP on the horizon, VP at 0.35-0.65 W) and the repeated things stand on its edges at equal world spacing, so they shrink and bunch toward the VP (persp-017). 'At the end of the road' puts the object at or near the VP, small.
  - Params: vp_x 0.35-0.65 W; spacing equal in world units. Applies to: roads, avenues, rivers, fences, railways. Size: all.
  - Measure: Road edge lines converge (fitted VP on the horizon); repeated items' bases lie on one edge line.
  - Where: pydraw/understanding.py or language.py (parse 'along'), pydraw/layout.py (a linear-recession arrangement), pydraw/world.py road
  - Seen: p08 'a row of trees along a road': the road is a horizontal band across the frame, the trees stand in the middle of the asphalt. p24 'a cottage at the end of a long road with fences': horizontal road band, frontal fence pieces, the cottage on the far sidewalk.
  - Sources: NORLING, LOOMIS_SD, GURNEY_IR, CHING_DD
- **persp-054 Spirals, coils and curved roads** (P3, partial). A curved road or river is a series of short straight segments, each with its own VP on the horizon (the road turning left has VPs moving left); its width at each point still follows c / d. Hills hide parts of the road (Norling: it can 'disappear over low hummocks, appearing again at the next rise').
  - Params: segment_vp on the horizon, moving with the heading. Applies to: winding roads, rivers, paths. Size: all.
  - Measure: Road width per row vs 1/d (+-15%).
  - Where: pydraw/world.py path drawers (p14 park path curves and narrows toward the horizon)
  - Seen: p14 path narrows correctly to the horizon.
  - Sources: ROBERTSON_HTD, NORLING
- **persp-019 Avoid crowding: footprints never intersect** (P3, partial). Objects may overlap in the image but not in the ground plan: each grounded object has a footprint (width x depth in metres) and no two footprints intersect (Norling 'Avoid crowding': 'the objects could not be arranged in this position because they are so closely crowded that they merge'). Overlap in the picture should then come from depth difference, so the farther thing's base is higher on screen.
  - Params: footprint_depth registry depth or 0.6 x width; min_gap >= 0 m in plan. Applies to: groups, animals, furniture. Size: all.
  - Measure: From layout: footprints in world x/z; pairwise intersection = fail; for image overlaps, base rows must differ by >= 2 px.
  - Where: pydraw/layout.py row gaps (5% W) and stage._depth (keeps x, may create close pairs)
  - Seen: p12 cow and sheep: the sheep stands 1.3 m behind but its head touches the cow's head; their footprints are about 0.2 m apart in plan.
  - Sources: NORLING, PHYS

### E. Objects sitting on surfaces, contact and floating

- **persp-020 Things ON a support share its depth** (P1, partial). An object resting on a support (lamp on a table, bird on a fence, cup on a shelf, rider on a horse) is at the support's depth: after EVERY change of the support's distance (row push-back, stagger, minimum-size pull, depth-far) recompute the rider's d, h and contact row with the support. Its base row is the support's top-plane row at the same depth.
  - Params: rider_d = support d (+- the offset on the support's top); contact base row inside the support's top plane. Applies to: tabletop things, perched animals, riders. Size: all.
  - Measure: For every 'on' pair in the trace: |d_rider - d_support| / d_support < 0.05.
  - Where: pydraw/layout.py: the 'row too wide -> pushed back' and stagger loops multiply m.d only for unit members; 'on' riders are not unit members (see also phys-001)
  - Seen: p11: table d 4.6 after push-back x2.27 and stagger, lamp still d 2.0 -> lamp drawn 2.3x (taller than the table); p14: fence pushed back x1.40 to d 1.4, bird stays at d 1.0 -> bird 1.4x on top of the compression.
  - Sources: NORLING, LOOMIS_FD, PHYS
- **persp-021 Seated figures and the seat's height** (P1, partial). Use a key seated figure: seat 0.42-0.48 m (bench 0.40-0.45), lower leg + foot = seat height, so the feet rest on the ground plane under the knees; seated adult head top 1.25-1.35 m, eye 1.15-1.2 m; thighs horizontal. Scale the seat from the person (or vice versa) with these numbers; never let the feet end above the ground the seat stands on.
  - Params: seat 0.42-0.48 m; seated_head_top 0.72-0.77 of stature; feet_gap 0 px. Applies to: people on chairs, benches, sofas, logs. Size: all.
  - Measure: Lowest foot pixel row vs the seat's ground-contact row: gap <= 1 px at 512.
  - Where: pydraw/rig sitting pose + pydraw/layout.py 'on' placement; compression changes the bench to 1.1 m
  - Seen: p13 man on a bench: bench drawn 1.1 m tall (compression), the man's feet end about 45 px (512) above the ground line where the bench legs stand. phys lane saw the same on a chair (its p13).
  - Sources: LOOMIS_FD, PANERO, DREYFUSS, PHYS
- **persp-022 Contact: the base touches the ground** (P2, partial). Every grounded object's lowest point sits on the ground row of its depth, with a contact shadow (the darkest value) in a band 0-2% H under it; a boat's hull is cut by its waterline (20-40% of hull height under water); hooves, feet, wheels and legs of furniture all touch. A base row above the horizon means the thing is on something or floating.
  - Params: contact_band 0-2% H; boat_draught 20-40% of hull height. Applies to: all grounded things, boats. Size: all.
  - Measure: Darkest 3% of luma inside the band under each base; boat: water pixels in the hull's lower 20-40%.
  - Where: pydraw/compose.py shadow (ao pool), pydraw/formlight.py footprint contact shadows (done for most)
  - Seen: Contact shadows present in every pixel render. Fails: p16 the sailboat stands on the sand at the water's edge with its keel line exposed; p13 seated feet hang.
  - Sources: NORLING, LOOMIS_FD, GURNEY_IR, R19_C5
- **persp-023 Wall-hung things by height above the floor** (P3, partial). Hang things by real height: picture centre 1.45-1.6 m, mirror centre 1.5-1.6, clock 1.8-2.1, shelf 1.2-1.8, window sill 0.8-1.0 and head 2.0-2.2, light switch 1.1-1.2, door 2.0-2.1 tall. Project them on the back wall plane with the room's camera, so a picture centre sits on the horizon when c is about 1.5 m and above it for a seated or pet camera.
  - Params: picture_centre 1.45-1.6 m; window_sill 0.8-1.0 m; door 2.0-2.1 m. Applies to: interiors. Size: all.
  - Measure: Wall item row vs y_wall_base - (height / ceiling height) * wall_px.
  - Where: pydraw/world.py dress_room (fixed wall bands)
  - Seen: p04/p25 room: framed picture and window at fixed heights independent of the 0.30 m / 0.52 m camera (the window sill reads ~1.4 m against the chair).
  - Sources: NORLING, PANERO, NEUFERT
- **persp-055 Floating test** (P2, missing). An object drawn as grounded is floating if its base row is above the ground row predicted from its depth and the camera (y_h + f*c/d) by more than 2% H, or above the horizon at all; a perched / seated / riding thing floats if its contact part is more than 1-2 px from its support's surface.
  - Params: tolerance 2% H grounded; 2 px (512) / 3 px (1024) for contacts. Applies to: all. Size: all.
  - Measure: From layout trace d, y and the camera; plus id-buffer adjacency for contacts.
  - Where: a check in pydraw/thumbs.py or tools/; the phys lane's contact checks cover held / seated
  - Seen: p13 seated feet (45 px gap); p16 sailboat on the sand; p11 lamp correct row but wrong scale.
  - Sources: NORLING, LOOMIS_FD, R19_C5

### F. Shadows and reflections in perspective

- **persp-024 Cast shadows follow perspective** (P2, partial). Shadow length on level ground = height / tan(sun elevation) (equal to the height at 45 deg; 2-4x at sunset, 10-20 deg). Sun to the side (in the picture plane): shadow edges of verticals are parallel and horizontal. Sun behind the viewer: shadows converge to a point BELOW the horizon (the anti-solar point); sun in front: they radiate from a point on/under the sun's position on the horizon line. Parallel edges cast parallel shadows that vanish at the edges' VP.
  - Params: length H / tan(elev); sunset_elev 5-20 deg; day_elev 35-60 deg. Applies to: all outdoor scenes with sun. Size: all.
  - Measure: Shadow length / object height vs the logged sun elevation (+-25%); shadow direction of all objects meets one point.
  - Where: pydraw/compose.py shadow (sideways offset = 0.16 w * stretch, length not tied to height or sun); pydraw/formlight.py footprint shadows
  - Seen: Shadows in p01/p06/p26 sunset scenes are long and parallel (good direction); length is set from the object's width, so a tall thin lighthouse and a wide boat get similar shadows (p16).
  - Sources: NORLING, ROBERTSON_HTR, LOOMIS_SD, DAMELIO
- **persp-025 Reflections are mirrored about the water plane at the object's base** (P3, partial). A reflection is the object flipped about the water plane, not about the shoreline row in the picture: an object set back from the water or raised on a bank reflects only its part that rises above (bank height + distance) and its reflection starts as far below the water plane as its base is above it (Norling: the reflection 'sinks below the surface as far as the object is raised above'). The moon and its reflection are equidistant from the horizon. Reflections share the object's VPs.
  - Params: mirror_plane water surface at its own depth; offset = height of the base above water. Applies to: lakes, puddles, wet streets. Size: all.
  - Measure: For each reflected object: reflection top row - water row = water row - object base row, at the object's depth.
  - Where: pydraw/world.py reflect (mirrors the rows above the shoreline about the shoreline row)
  - Seen: p16 lighthouse/sailboat: far bank trees mirror correctly; a backdrop mirrored about one shoreline row is right only for things at the water's edge.
  - Sources: NORLING, ROBERTSON_HTR, GURNEY_CL

### G. Depth cues: atmosphere, texture, overlap, height in field

- **persp-026 Atmospheric perspective by distance** (P2, partial). Apparent colour = t * object + (1 - t) * sky-horizon colour, with transmittance t = exp(-3.912 * d / V). Real visibility V is 10-50 km on a clear day, 1-5 km in haze, < 1 km in fog; painters exaggerate it (V_paint ~ 3-10x the depth of the scene) so the horizon band is 40-70% toward the sky value. Contrast, saturation and detail all scale with t; hue shifts toward the sky's blue (warm toward orange at sunset). Near things get the most contrast, the warmest colour, the sharpest edges.
  - Params: t exp(-3.912 d / V); far_band_mix 0.4-0.7 toward sky; detail_scale ~ t. Applies to: landscapes, streets, any scene deeper than ~30 m. Size: all.
  - Measure: Per depth layer: luma contrast and chroma fall monotonically with d; |L_far - L_sky| < |L_near - L_sky| (research19 depth_layers()).
  - Where: pydraw/layout.py:1002 haze = f(d / (6 d_subject)) (relative, capped 0.5); backdrops have fixed haze bands
  - Seen: p01/p05/p06/p12 far hills are hazed; objects 7-30 m away get no haze (fine). p16 bank trees 60+ m away keep full saturation equal to the lighthouse.
  - Sources: LEONARDO, GURNEY_CL, LIBRETEXTS_ATM, KOSCHMIEDER, R19_C1
- **persp-027 Depth cue budget** (P2, partial). Every scene with two or more depth layers uses at least three depth cues that agree: overlap (nearer hides 8-30% of farther), relative size (persp-002), height in the field (farther base closer to the horizon), plus one of texture gradient, atmospheric perspective, converging lines or detail falloff. D'Amelio's fundamentals list: diminution, foreshortening, convergence, overlapping, shades and shadows, colour and value perspective, detail and pattern perspective.
  - Params: min_cues 3; overlap_hidden 8-30%. Applies to: all. Size: all.
  - Measure: Count cues present from the id buffer and traces; conflicting cues (a nearer thing with a higher base) = fail.
  - Where: pydraw/director.py stagger, pydraw/compose.py far-to-near, haze
  - Seen: p03/p10/p19 street scenes rely on one cue (side-by-side, same depth); p08/p07/p12 use 3+.
  - Sources: DAMELIO, CUTTING, BLOCK, ROBERTSON_HTD, R19_C2
- **persp-028 Height in the visual field agrees with overlap** (P3, done). For grounded objects below the horizon, the one whose base is lower on screen is nearer and is drawn in front (overlap order = base-row order = depth order). Above the horizon (ceilings, flying things) the order flips.
  - Params: rule y_base_a > y_base_b <=> d_a < d_b <=> a drawn over b. Applies to: all. Size: all.
  - Measure: Sort grounded ids by d; base rows and paint order must be monotonic.
  - Where: pydraw/layout.py project + pydraw/compose.py 'drew N objects far-to-near'
  - Seen: All sweep renders keep the order (p12, p21, p22).
  - Sources: DAMELIO, NORLING, CUTTING
- **persp-029 Texture gradient on the ground** (P2, partial). Ground texture marks (grass tufts, flowers, pebbles, cobbles, tiles, boards, ripples) shrink with distance: mark width and spacing proportional to (y - y_h), mark height foreshortened further by c / d (round marks become flat ellipses near the horizon); density of marks per screen area rises toward the horizon until they merge into a flat tone.
  - Params: mark_size ~ (y - y_h) / (H - y_h) x near size; aspect ~ c / d. Applies to: fields, floors, streets, water. Size: all.
  - Measure: Mean mark area per row band vs (y - y_h)^2: correlation > 0.8.
  - Where: pydraw/world.py cobbles / crop_rows / deck (perspective-correct); meadow tufts are speckle of near-uniform size
  - Seen: p12 cow/sheep and p21 girl/horse: grass tufts and flower dots are the same size from the bottom edge to the horizon; p11 floor boards converge (good).
  - Sources: GIBSON, DAMELIO, R19_C1
- **persp-030 Foreshortened ground shapes** (P3, partial). A flat shape on the ground (rug, pond, pool, shadow, picnic blanket, field patch, round table top) seen from height c at distance d appears with depth/width about c / d (for shapes small against d); its far half is smaller than its near half; a circle's perspective centre lies behind (above on screen) the ellipse's geometric centre.
  - Params: depth_over_width ~ c / d. Applies to: rugs, ponds, blankets, shadows, fields. Size: all.
  - Measure: Measured aspect of each flat ground shape vs c / d from the layout (+-20%).
  - Where: pydraw/world.py (rugs and floors use VP geometry); ponds / blankets in landscapes are fixed ellipses
  - Seen: p11 rug is a correct one-point trapezoid; p04 and p25 rugs likewise.
  - Sources: NORLING, LOOMIS_SD, ROBERTSON_HTD
- **persp-031 Distance from the subject's size** (P3, done). Choose the subject's screen height first, then its distance d = f * H / h_px; everything else follows from the camera. The nearest visible ground is d_near = f * c / (H_img - y_h): an object nearer than that is cut by the bottom edge (a valid foreground framing device), not shrunk.
  - Params: d f * H / h_px; d_near f * c / (H_img - y_h). Applies to: all. Size: all.
  - Measure: Logged d vs f*H/h (exact); objects with d < d_near must be cropped by the frame.
  - Where: pydraw/layout.py d_near / need()
  - Seen: Trace values satisfy h = f * world_h / d for unmoved items.
  - Sources: NORLING, LOOMIS_FD, GURNEY_IR
- **persp-049 Overlap and tangents in depth** (P3, partial). When a nearer and a farther thing overlap, keep the overlap clear: 8-30% of the farther thing hidden, no edge of one running within 2 px of an edge of the other (tangent), and no farther thing's contour coinciding with the nearer one's top or base. Norling: redraw 'showing the bases clear of interference from one another'.
  - Params: hidden 8-30%; tangent_gap >= 2 px. Applies to: groups. Size: all.
  - Measure: id buffer: hidden fraction per pair; minimum edge distance between neighbouring contours.
  - Where: pydraw/director.py (overlap penalty, tangents)
  - Seen: p12 cow/sheep heads touch (tangent); p22 chair half-hidden behind the bookshelf (the subject 'chair' 40% hidden).
  - Sources: NORLING, R19_C2, MATEU_FI

### H. Relative size and real-world size tables

- **persp-032 True relative size between every pair** (P1, partial). Keep the real height ratio of things on one ground plane: a 'key' object (a person, a horse, a chair, a door) sets the scale and every other object is projected from its true size (Loomis: 'all figures retain their size relationships, no matter how close or distant'). Do not rescale world heights to make a small thing visible; use staging (persp-033) instead.
  - Params: tolerance apparent/true ratio within x0.85-1.18. Applies to: every object pair. Size: all.
  - Measure: persp-002 pair ratios; compression_table.txt for the layout's systematic error.
  - Where: pydraw/layout.py 'size compression across N concepts (illustration scale)': world_h = href * ratio^0.42 (0.6 for on/under) when the ratio differs by > 1.49x
  - Seen: compression_table.txt: person/dog drawn 1.55 (true 2.82), person/cat 1.94 (4.86), dining table/cup 2.3-3.4 (7.5), horse/red barn 0.50 (0.19), person/house 0.58 (0.27), cat/mouse 2.49 (6.0), lighthouse/boat 1.86 (4.4), person/church 0.39 (0.11). Renders: p00 dog's back at the man's hip (a pony-sized dog), p04 cat taller than the chair seat, p13 bench 1.1 m, p17 mouse half the cat's height, p01 horse as tall as the barn door.
  - Sources: LOOMIS_FD, NORLING, GURNEY_IR, NEUFERT, PANERO, SIZES
- **persp-033 Staging instead of scale cheating** (P1, partial). When true sizes would make the small thing too small to read (< ~8% H or < 12 px at 512), keep sizes true and fix it with the camera: (1) put the small subject nearer the camera than the big one, at d_small = d_big * (H_small / H_big) * (wanted screen ratio)^-1 (forced perspective; the horizon test still passes); (2) move the camera in and let the big thing be cropped by the frame (the barn wall fills one side, the elephant's legs and belly fill the top); (3) lower the camera toward the small subject's eye. 'X next to Y' (same depth) keeps the true ratio and uses (2) and (3) only.
  - Params: min_readable >= 8% H or 12 px; depth_ratio (H_small/H_big)/(wanted ratio). Applies to: small animals with people, objects with buildings, people with big animals or vehicles. Size: all.
  - Measure: After layout: every named thing >= its readable floor AND the persp-002 test passes.
  - Where: pydraw/layout.py: min_px floor (11% H, moves things nearer: correct mechanism), director stagger; the compression rule should be replaced by this
  - Seen: p17 mouse/cat could stage the mouse in front at 1/3 the cat's distance; p01 horse/barn could crop the barn at the frame top; p05 child/elephant could crop the elephant (currently elephant only 1.26x the child).
  - Sources: GURNEY_IR, LOOMIS_FD, NORLING, MATEU_FI, BLOCK
- **persp-034 Registry heights are real-world heights** (P2, partial). Each concept's height is its typical real height in its default pose, with a range, and is never an illustration fudge: fixes found in the registry: boat 5.0 (should split: rowboat hull 0.5-0.9 m, sailboat to masthead 6-12 m), tree 4.5 (mature deciduous 8-20 m; fruit tree 3-6), eiffel tower 30 (330), pyramid 40 (139), volcano 90 (500-3000), book 0.12 (lying 0.03-0.05), horse 1.75 (withers 1.5-1.7, head carried 2.0-2.4), car 1.45 with aspect 2.35 (length 4.3-4.8 m -> aspect 3.0-3.3). Keep 'height' for the pose drawn and add 'length' for animals and vehicles.
  - Params: source standard reference tables (see size tables in persp.md). Applies to: registry. Size: all.
  - Measure: Diff registry vs the size tables in persp.md; flag > 1.5x off.
  - Where: pydraw/registry.py CONCEPTS[...]['height'/'aspect'] and the concept modules that define them
  - Seen: out/research21/persp/concept_heights.txt (500 concepts): most within 25% of real; outliers listed in the rule.
  - Sources: SIZES, NEUFERT, PANERO, WIKI_ANIMALS
- **persp-035 Human-scale details tell a building's size** (P2, missing). Doors (2.0-2.1 m), steps (0.15-0.18 m risers), window sills (0.8-1.0 m), railings (0.9-1.1 m), floors (2.7-3.2 m residential, 3.5-4.5 m commercial), bricks (65-75 mm courses) and lamp posts are fixed human sizes; draw them from the building's world scale (door_px = 2.05 / H_building * h_px) so a 22 m lighthouse has a door ~10% of its height and an 8-10 m barn a 3-4 m door. Norling: place people by a mark on the doorway ('the average person would reach a certain height on the doorway').
  - Params: door 2.0-2.1 m; storey 2.7-3.2 m (house), 3.5-4.5 m (shop); door_vs_person 1.15-1.25 x stature. Applies to: houses, barns, towers, lighthouses, churches, castles. Size: all.
  - Measure: Door bbox height / building height vs 2.05 / H_world (+-25%); door / adjacent person height 1.1-1.3.
  - Where: pydraw/concepts/structures.py and other building drawers (details are fixed fractions of the sprite)
  - Seen: p16 lighthouse door is ~28% of the tower (reads as a 7 m tower); p01/p26 barn door is as tall as the horse (a 9 m barn should have a ~3.5 m door, 2x the horse); p06 cottage door about 0.6 of the man's height.
  - Sources: GURNEY_IR, CHING_AG, NEUFERT, NORLING
- **persp-036 People table** (P2, partial). Adult stature 1.55-1.90 m (women ~1.62, men ~1.75); eye 0.93-0.94, shoulder 0.81-0.83, elbow 0.62-0.64, hip / wrist 0.48-0.53, knee 0.28-0.29 of stature. Children: 1 y 0.75, 2 y 0.87, 4 y 1.02, 6 y 1.15, 8 y 1.27, 10 y 1.38, 12 y 1.50 m. Seated head top 0.72-0.77 of stature, kneeling 0.70-0.74, crouching 0.55-0.6, lying 0.2-0.3 m high. 'girl / boy / kid / child' default to 6-10 y (1.15-1.38 m) unless adult cues; 'baby / toddler' 0.7-0.95 m.
  - Params: stature 1.55-1.90 m; child_default 1.15-1.38 m. Applies to: people. Size: all.
  - Measure: Drawn stature vs table by age word; kid / adult pair ratio 0.65-0.8.
  - Where: pydraw/characters.py (kids drawn at .64 of an adult box) + pydraw/registry person 1.75
  - Seen: p05 child next to elephant: child 99 px vs elephant 125 px (elephant should be ~2.5x a 1.25 m child); p21 'a girl and a horse': girl drawn ~1.1 m, horse 1.75 m with an inconsistent eye level.
  - Sources: DREYFUSS, PANERO, LOOMIS_FD, NEUFERT
- **persp-037 Animal table** (P2, partial). Use shoulder (withers) height for quadrupeds, total height incl. head for pose boxes: mouse 0.03-0.05 (body 0.07-0.10 long), rat 0.08, hamster 0.05, rabbit 0.15-0.25, cat 0.23-0.28 (sitting head top 0.30-0.38), small dog 0.25-0.35, medium dog 0.45-0.55, large dog 0.6-0.75, fox 0.35-0.5, sheep 0.65-0.9, goat 0.6-0.85, pig 0.6-0.9, cow 1.3-1.5, horse 1.5-1.7 (pony 1.0-1.4), donkey 0.9-1.4, deer 0.8-1.1, moose 1.8-2.1, bear 0.9-1.5 (standing 2.0-2.8), lion 1.0-1.2, elephant 2.5-3.3 (African bull 3.2-4.0), giraffe 4.3-5.7 (head), chicken 0.3-0.45, duck 0.3-0.4, goose 0.6-0.9, pigeon 0.25-0.3 long, sparrow 0.14-0.16 long, owl 0.3-0.6, eagle 0.7-1.0 long. [from memory: standard reference values]
  - Params: key withers height. Applies to: animals. Size: all.
  - Measure: Registry vs table; drawn pair ratios via persp-002.
  - Where: pydraw/registry.py heights (mostly right: dog .62, cat .36, cow 1.55, horse 1.75, elephant 3.1, giraffe 5.0, sheep .95) - the error is the layout compression
  - Seen: Registry fine; renders off by the compression (person/dog, cat/mouse, cow/sheep 1.23 vs 1.63).
  - Sources: WIKI_ANIMALS, SIZES, GURNEY_IR
- **persp-038 Furniture and room table** (P2, partial). Dining table 0.72-0.76 m (counter 0.90-0.92, bar 1.05), coffee table 0.40-0.45, desk 0.72-0.75, chair seat 0.43-0.48 (back 0.85-1.0), stool 0.45 / 0.65 / 0.75, sofa seat 0.40-0.45 (back 0.75-0.90, depth 0.85-1.0), bed top 0.50-0.60 (headboard 0.9-1.2), bookshelf 1.8-2.1, wardrobe 1.9-2.1, door 2.0-2.1 x 0.8-0.9, ceiling 2.4-3.0, window sill 0.8-1.0, lamp: table 0.4-0.7, floor 1.5-1.8, fridge 1.7-1.9, piano upright 1.1-1.3, grand 1.0 (lid shut).
  - Params: table 0.72-0.76 m; seat 0.43-0.48 m; door 2.0-2.1 m; ceiling 2.4-3.0 m. Applies to: interiors. Size: all.
  - Measure: Registry vs table; seat / table / door ratios inside a room render via persp-002.
  - Where: pydraw/registry.py (dining table .75, chair .9, couch .85, bookshelf 1.8, door 2.1: right) - broken by compression
  - Seen: p22 library: chair drawn 1.34 m vs bookshelf 1.8 m (compression); p11 lamp taller than the table (depth bug, persp-020).
  - Sources: PANERO, NEUFERT, BASSETT, NORLING
- **persp-039 Vehicles and street furniture table** (P3, partial). Car 1.40-1.50 h x 4.3-4.8 long (SUV 1.7-1.8 x 4.6-4.9), van 1.9-2.1, bus 3.0-3.2 x 10-12, double-decker 4.3-4.4, truck 3.5-4.0 x 7-16, tractor 2.5-3.0 (rear wheel 1.4-1.8 dia), bicycle 1.0-1.1 to the bars (wheel 0.66-0.70 dia), motorbike 1.1-1.3 x 2.0-2.2, train 3.8-4.3, rowboat hull 0.5-0.9 x 3-5, sailboat mast 6-12, street lamp 4-10, traffic light 3-6, telephone pole 9-12, fence 1.0-1.8 (picket 0.9-1.2), mailbox 1.0-1.2, bench 0.75-0.85 (seat 0.40-0.45), stop sign 2.1-2.3 to top. [from memory]
  - Params: car 1.45 x 4.5 m; bicycle_wheel 0.68 m. Applies to: vehicles, streets. Size: all.
  - Measure: Registry heights and aspects vs table; wheel / person ratio 0.37-0.42 for bikes.
  - Where: pydraw/registry.py (car aspect 2.35 short), layout compression
  - Seen: p19 bicycle wheel ~0.59 of the man (true 0.39); p03 car 2.4 car-heights long (true ~3.1).
  - Sources: SIZES, NEUFERT, CHING_AG
- **persp-040 Buildings and landmarks table** (P2, partial). One-storey house 4.5-6 m to the ridge, two-storey 7-10, barn 8-12 (door 3-4), shed 2.5-3, church nave 12-20 with spire 30-60, lighthouse 15-50, windmill 10-30, water tower 25-50, castle walls 10-15 with towers 20-30, skyscraper 150-450, Eiffel Tower 330, Great Pyramid 139, a mature tree 10-25 (oak 20-25, apple 3-6, palm 10-20, pine 15-40). In one picture these are true multiples of a person (house ~4-5x, barn ~5x, church ~10-30x) and are cropped or set back to fit (persp-033). [from memory]
  - Params: house_over_person 4-5.5x; barn_over_horse 4-6x. Applies to: architecture, landmarks, trees. Size: all.
  - Measure: Registry vs table; pair ratios in renders.
  - Where: pydraw/registry.py (several landmark heights are 3-10x too small; tree 4.5)
  - Seen: concept_heights.txt; p06 house is 2.1x too small next to the man; p15 tree as tall as the giraffe.
  - Sources: NEUFERT, CHING_AG, SIZES
- **persp-041 Held and table-top objects table** (P2, partial). Hand length 0.18-0.20 m (0.11 of stature); cup 0.08-0.11 (about half a hand), mug 0.09-0.12, wine glass 0.18-0.22, plate 0.25-0.28 wide, bowl 0.06-0.10 x 0.15-0.25, teapot 0.15-0.20, vase 0.2-0.4, apple 0.07-0.09, book 0.20-0.30 x 0.03-0.05 thick, phone 0.15, laptop open 0.24, umbrella 0.9-1.1 wide, guitar 1.0 (0.55-0.6 of stature), violin 0.6, balloon 0.25-0.35, kite 0.8-1.2, sword 0.9-1.1, broom 1.4. Relative to a table: cup 0.13, teapot 0.25, lamp 0.6-0.9 of the table's height. Research 20 S4 may enlarge a HELD prop up to 1.5x only when the holder is under 45 px tall.
  - Params: cup_over_table 0.12-0.15; held_enlarge_cap 1.5x, only H < 45 px. Applies to: props, still life, people holding things. Size: all.
  - Measure: Pair ratios via persp-002 for 'on' pairs (use the support's depth); prop / hand length.
  - Where: pydraw/layout.py compression keep=.6 for on/under; still lifes keep true sizes (stilllife.py, cm units)
  - Seen: compression_table.txt: table/cup 3.35 drawn vs 7.5 true when the cup is 'on' the table; still lifes p18/p27: cups 0.55-0.64 of the teapot's height (true ~0.5-0.6, good).
  - Sources: PANERO, SIZES, R20_S4, PHYS
- **persp-042 Width and length, not only height** (P3, partial). Compare objects by their footprint too: a horse is 2.4 m long and 1.6 m high, a car 4.5 x 1.45, a bus 11 x 3.1, a dog 0.9 x 0.6, a sofa 2.0-2.3 x 0.85. Registry aspect = real length / height for the default side view; a frontal view uses width / height.
  - Params: aspect_source real length / height. Applies to: animals, vehicles, furniture. Size: all.
  - Measure: Sprite bbox width / height vs real aspect for the drawn view (+-15%).
  - Where: pydraw/registry.py aspect
  - Seen: p03 car aspect 2.35 (real ~3.1) reads stubby next to the woman; p10 bus 2.9 (right).
  - Sources: SIZES, NORLING
- **persp-043 Scale words change the world size, not the projection** (P3, done). 'tiny / giant / huge / miniature / toy' multiply the thing's world height (a giant object scales its own details with it; a big BUILDING still keeps human-sized doors and steps, persp-035). Then project with the shared camera so the horizon test still holds for everything else.
  - Params: tiny 0.1-0.3x; giant 3-10x. Applies to: fantasy scale. Size: all.
  - Measure: Scaled object's c_i computed with the scaled H equals the camera.
  - Where: pydraw/world.py _scale_words, attrs fixed_scale (skips compression), pydraw/toyscale.py
  - Seen: Not swept here; the code keeps fixed_scale items out of the compression.
  - Sources: LOOMIS_FD, GURNEY_IR
- **persp-044 'In the distance' moves, never shrinks** (P3, done). 'far away / in the distance / on the horizon' increases d (base row moves toward y_h, height falls as 1/d together), so the thing stays on the ground plane; 'small' alone is a size word, not a distance.
  - Params: far d x 2.5-6. Applies to: all. Size: all.
  - Measure: c_i of the far object equals the camera.
  - Where: pydraw/layout.py distance=='far' (target px x.4 -> larger d), depth 'far' d x 2.6
  - Seen: Consistent in code.
  - Sources: NORLING, LOOMIS_FD

### I. Consistent camera across every object

- **persp-045 Every sprite drawn from the picture's eye** (P1, missing). All objects in a picture are seen from one station point: each sprite's view (side elevation, slightly-from-above 3/4, top view) is chosen from its own elevation angle a = atan((c - z_mid) / d) and its horizontal angle b = atan((x - x_cv) / (f)) (left of centre shows its right side). Mixed station points (a rug in one-point, a table in elevation, a chair from above) are the commonest perspective error after the eye level.
  - Params: views elevation |a|<4 deg; low 3/4 4-25 deg; high 3/4 25-60; top > 60. Applies to: all 2D drawers. Size: all.
  - Measure: Per object: drawn view class vs the class computed from a and b; count mismatches per picture.
  - Where: pydraw/concepts/* drawers need a view parameter fed from layout (it.view exists only as (W, H, y0))
  - Seen: p11 (rug one-point, couch and table elevation, lamp side), p04 (rug one-point, chair from above at a 0.3 m eye), p22 (back-wall shelves elevation with a floor at a low angle).
  - Sources: NORLING, LOOMIS_FD, ROBERTSON_HTD, GURNEY_EL2, MATEU_FP
- **persp-046 Interiors as a box with one eye level** (P2, partial). Draw a room as the inside of a box: back wall rectangle, floor, side walls and ceiling lines through one VP on the horizon; with a standing eye (1.5-1.6 m) and a 2.5-2.8 m ceiling the horizon crosses the back wall at 0.55-0.62 of its height; seated 0.42-0.48; pet 0.05-0.15. Door tops (2.05 m) sit at 0.75-0.85 of the wall. Furniture are bricks in the box (Norling), placed on the floor grid with their own depth.
  - Params: horizon_on_wall c / ceiling_h; vp_x 0.35-0.65 W. Applies to: interiors. Size: all.
  - Measure: Horizon row on the back wall = wall_base - (c / ceiling) * wall_px (+-3% H).
  - Where: pydraw/world.py dress_room, 'scene: living room -> wall with window, floor in perspective'
  - Seen: p11, p04, p25: floor and rug converge to one VP; the back wall band, window and pictures do not depend on the camera height (0.30-0.68 m here).
  - Sources: NORLING, LOOMIS_SD, OGA, CHING_DD, R19_IN1
- **persp-047 Backdrops obey the same camera** (P2, partial). Backdrop layers (city skyline, farm, tree line, hills, fences across the field) are objects too: their base rows sit at the horizon minus f*c/d for their distance (a far tree line almost on the horizon, a fence 30 m away a little below it) and their heights follow f*H/d. A fence across the middle ground must be cut by the horizon at c / fence height when c < its height.
  - Params: far_layer_base y_h + f c / d. Applies to: landscapes, streets, farms. Size: all.
  - Measure: Backdrop band base row vs y_h + f c / d using its nominal distance.
  - Where: pydraw/scenes.py and world.py backdrops (drawn at fixed fractions of the horizon)
  - Seen: p15 farm fence runs along the horizon line at the giraffe's knee as if 1 km away while drawn 1 m tall; p17 fence at 0.48 H above a 0.08 m camera.
  - Sources: NORLING, GURNEY_EL2, LOOMIS_FD
- **persp-050 Diminishing figures in a crowd** (P3, partial). In a group on one level ground plane with a standing camera, every head is on (or the same fraction from) the horizon and figures shrink toward it; variety comes from real height spread (women 0.93, children 0.6-0.8 of men; +-5% between adults) while the horizon cut fraction varies only by that height spread. Loomis hangs heads on the horizon or 'a distance down' by a proportionate line.
  - Params: adult_spread +-5%; head_cut same fraction for all adults. Applies to: crowds, groups of people. Size: all.
  - Measure: Std of f_i across adults < 0.05 (persp-003).
  - Where: pydraw/stage.py _depth, director stagger (scale y and h together: consistent)
  - Seen: p07/p28 three people: f = 0.41 / 0.39 / 0.41 (passes), but at a hip-height eye level that the figures are not drawn for.
  - Sources: LOOMIS_FD, NORLING, GURNEY_IR
- **persp-058 Perspective at pixel sizes** (P3, missing). Below about 24 px an object's receding faces are 1-3 px wide: draw the convergence as a 1 px step every n columns with n = 1 / slope, keep the near vertical edge as the tallest column, and never draw a receding face narrower than 2 px (use a pure elevation instead). Ellipses under 6 px tall become a 1-2 px lens shape.
  - Params: min_face 2 px; step 1 px every 1/slope columns. Applies to: small buildings, furniture, vehicles at distance. Size: objects 8-40 px at 512, 16-80 px at 1024.
  - Measure: Receding face width in px vs 2 px; step regularity.
  - Where: concept drawers once they take projected corners (persp-051)
  - Seen: p24 distant cottage (~60 px) shows a 3/4 view with a clean side face; smaller distant buildings are elevations.
  - Sources: R20_SCALE, NORLING

### J. Checks for the bench

- **persp-056 Eye-level consistency score for the bench** (P1, missing). Report per render: camera spread = max(c_i) / min(c_i) over grounded objects using true heights (pass <= 1.10), drawn horizon vs logged camera (|c_implied / c_logged - 1| <= 0.1), and the worst pair ratio error (pass within x0.85-1.18). Run it on every bench prompt with 2+ grounded objects.
  - Params: pass_spread <= 1.10; pass_pair x0.85-1.18. Applies to: bench. Size: all.
  - Measure: out/research21/persp/eyelevel.py
  - Where: bench/ or tools/ (reads the -v trace)
  - Seen: Sweep (camcheck.txt, eyelevel.txt): 18 of 24 renders fail the logged-camera check, exactly those with a director horizon move (worst +436% for p08 trees); 11 of 17 multi-object renders fail the true-size spread (the size compression).
  - Sources: NORLING, LOOMIS_FD, SEDGWICK

## Size tables (real-world heights, metres; from memory, standard reference values)

| class | thing: height (other dimension) |
|---|---|
| people | adult 1.55-1.90 (women ~1.62, men ~1.75); eye 0.93-0.94 of stature; child 2 y 0.87, 4 y 1.02, 6 y 1.15, 8 y 1.27, 10 y 1.38, 12 y 1.50; seated head top 1.25-1.35; kneeling 0.70-0.74 of stature |
| furniture | dining table 0.72-0.76; coffee table 0.40-0.45; desk 0.72-0.75; counter 0.90; chair seat 0.43-0.48 (back 0.85-1.0); sofa seat 0.40-0.45 (back 0.75-0.9); bed top 0.5-0.6; bookshelf 1.8-2.1; wardrobe 1.9-2.1; fridge 1.7-1.9; table lamp 0.4-0.7; floor lamp 1.5-1.8 |
| building parts | door 2.0-2.1 x 0.8-0.9; step riser 0.15-0.18; window sill 0.8-1.0, head 2.0-2.2; storey 2.7-3.2 (house), 3.5-4.5 (shop); ceiling 2.4-3.0; railing 0.9-1.1; picture centre 1.45-1.6 |
| buildings | shed 2.5-3; house 1 storey 4.5-6, 2 storeys 7-10; barn 8-12 (door 3-4); church nave 12-20, spire 30-60; lighthouse 15-50; windmill 10-30; castle wall 10-15, towers 20-30; water tower 25-50; skyscraper 150-450 |
| trees | fruit tree 3-6; mature deciduous 10-25 (oak 20-25); pine / fir 15-40; palm 10-20; bush 0.5-2 |
| animals (withers) | mouse 0.03-0.05; cat 0.23-0.28 (sitting head 0.30-0.38); dog small 0.25-0.35, medium 0.45-0.55, large 0.6-0.75; fox 0.35-0.5; sheep 0.65-0.9; goat 0.6-0.85; pig 0.6-0.9; cow 1.3-1.5; horse 1.5-1.7 (pony 1.0-1.4); donkey 0.9-1.4; deer 0.8-1.1; moose 1.8-2.1; bear 0.9-1.5 (standing 2.0-2.8); lion 1.0-1.2; elephant 2.5-3.3 (African bull 3.2-4.0); giraffe 4.3-5.7 to the head |
| birds (length) | sparrow 0.14-0.16; pigeon 0.25-0.3; duck 0.5-0.6 (standing 0.3-0.4); goose 0.6-0.9; chicken 0.3-0.45 tall; owl 0.3-0.6; eagle 0.7-1.0 (wingspan 1.8-2.3); swan 1.2-1.6 |
| vehicles | bicycle 1.0-1.1 (wheel 0.66-0.70); motorbike 1.1-1.3 x 2.0-2.2; car 1.40-1.50 x 4.3-4.8; SUV 1.7-1.8; van 1.9-2.1; bus 3.0-3.2 x 10-12; double-decker 4.3; truck 3.5-4.0; tractor 2.5-3.0 (rear wheel 1.4-1.8); train 3.8-4.3; rowboat hull 0.5-0.9 x 3-5; sailboat mast 6-12 |
| street | street lamp 4-10; traffic light 3-6; telephone pole 9-12; fence 1.0-1.8 (picket 0.9-1.2); bench 0.75-0.85 (seat 0.40-0.45); mailbox 1.0-1.2 |
| table-top and held | hand 0.18-0.20; cup 0.08-0.11; mug 0.09-0.12; wine glass 0.18-0.22; plate 0.25-0.28 wide; bowl 0.06-0.10 tall; teapot 0.15-0.20; vase 0.2-0.4; apple 0.07-0.09; book 0.20-0.30 tall, 0.03-0.05 thick; phone 0.15; laptop open 0.24; umbrella 0.9-1.1 wide; guitar 1.0; balloon 0.25-0.35; kite 0.8-1.2 |

Registry outliers (out/research21/persp/concept_heights.txt): boat 5.0 (ambiguous hull vs mast), tree 4.5 (low), eiffel tower 30 (330),
pyramid 40 (139), volcano 90 (500+), book 0.12 (standing; lying 0.03-0.05), car aspect 2.35 (3.0-3.3). Most others are within 25%.

## Source catalogue

| key | title | author | year | access | lessons extracted | URL |
|---|---|---|---|---|---|---|
| NORLING | Perspective Made Easy | Ernest R. Norling | 1939 (Dover 1999) | full text (archive.org OCR, read Steps 1-20) | horizon / VP / eye level; close VP spacing; man-high wall and short-cut figure heights; avoid crowding; centre of interest; interiors as a box, furniture as bricks; diagonals for centres; equal spacing of posts; ellipses and the T rule; shade and shadow; reflections; up-and-down points; uphill / downhill false eye level; mechanical perspective | https://archive.org/details/PerspectiveMadeEasy |
| LOOMIS_FD | Figure Drawing for All It's Worth, pp. 34-37 | Andrew Loomis | 1943 | full text (archive.org OCR) | proportion in relation to the horizon; key figure for standing and sitting; one horizon, one station point; hanging figures and heads on the horizon; key horse / cow / chair / boat | https://archive.org/details/FigureDrawingForAllItSWorth_20180306 |
| LOOMIS_SD | Successful Drawing (perspective chapters) | Andrew Loomis | 1951 | full text (archive.org OCR, pp. 30-90) | square and cube; circle and cylinder; ellipses narrow near eye level; VP spacing for small vs large objects; common errors (right angle never under 90 deg); measuring depth by diagonals; measuring lines; projecting figures to the horizon | https://archive.org/details/andrew-loomis-successful-drawing |
| GURNEY_EL1 | Eye Level, Part 1 (blog) | James Gurney | 2008 | full text | eye level first; EL = horizon; upshot / downshot; finding EL on a figure by sighting | https://gurneyjourney.blogspot.com/2008/10/eye-level-part-1.html |
| GURNEY_EL2 | Eye Level, Part 2 (blog + comments) | James Gurney (comment by Paolo Rivera) | 2008 | full text | VPs pegged on the EL; raising the viewer does not move the line, only the gaze does; everyone your height crosses the line at the eyes; crouching hits people at the pelvis and buildings at ~3 ft | https://gurneyjourney.blogspot.com/2008/10/eye-level-part-2.html |
| GURNEY_IR | Imaginative Realism | James Gurney | 2009 | from memory (TOC search failed) | scale models and maquettes; people as scale reference in imagined architecture and creatures; eye level for invented worlds; one consistent camera | https://www.jamesgurney.com/imaginative-realism |
| GURNEY_CL | Color and Light (atmospheric perspective, reflections) | James Gurney | 2010 | from memory | atmospheric perspective; sky colour in the distance; reflections in water | https://www.jamesgurney.com/color-and-light |
| ROBERTSON_HTD | How to Draw | Scott Robertson, Thomas Bertling | 2013 | TOC snippets (archive scan listing, review) + from memory | perspective basics; creating grids; ellipses and rotations (circle in perspective, hinging flaps and doors, subdividing ellipses); boxes first; vehicles, environments | https://www.designstudiopress.com/ |
| ROBERTSON_HTR | How to Render | Scott Robertson, Thomas Bertling | 2014 | from memory (TOC level) | shadow casting in perspective (sun in front / behind / side), reflections in perspective | https://www.designstudiopress.com/ |
| DAMELIO | Perspective Drawing Handbook | Joseph D'Amelio | 1964 (Dover 2004) | TOC (library record) + from memory | diminution, foreshortening, convergence, overlapping, shades and shadows, colour and value perspective, detail and pattern perspective; reality vs appearance; cone of vision | https://openlibrary.org/books/OL3170247M |
| DOBLIN | Perspective: A New System for Designers | Jay Doblin | 1956 | description snippet + from memory | box from 30/60 and 45/45 placements; six ways to subdivide a square; measuring by diagonals; ellipse templates by degree | https://artsandculture.google.com/asset/perspective-a-new-system-for-designers-by-jay-doblin/fAFugyt7YVYMuA |
| MATEU_FP | Framed Perspective 1 and 2 | Marcos Mateu-Mestre | 2016 | catalogue record + from memory | horizon and camera for storytelling; three-point for drama; figures in perspective; consistent station point | https://catalogosiidca.csuca.org/Record/UCR.000609406 |
| MATEU_FI | Framed Ink | Marcos Mateu-Mestre | 2010 | from memory | overlap, tangents and depth staging; forced perspective framing | https://www.designstudiopress.com/ |
| PROKO_VANDRUFF | The Perspective Course (Understanding Perspective) | Marshall Vandruff (Proko) | 2023- | lesson list (114 lessons, section titles) | depth tricks and old masters; orthos and one point / no point; XYZ; grids; eye level; the picture plane; wide angles; proximity tricks; forms | https://proko.com/course/the-perspective-course/lessons |
| PROKO_EYE | Project: How to Draw Above and Below Eye Level; One-/Two-Point lessons | Proko (Kristian, Vandruff) | 2020s | search snippets (page 404 when fetched) | above / below eye level; one / two / three point by vanishing points; XYZ axes | https://www.proko.com/course-lesson/project-how-to-draw-above-and-below-eye-level/notes |
| PROKO_EYEPHOTO | Finding the eye level in any photo (forum) | Proko community | 2020s | search snippet | a standing photographer puts the horizon at the model's chest / shoulder | https://proko.com/community/topics/finding-the-eye-level-in-any-photo |
| PETERHAN | 5-Point / Fish-eye Perspective | Peter Han (Proko) | 2020s | lesson title only | curvilinear perspective (skipped: needs a fisheye style) | https://www.proko.com/course-lesson/5-point-perspective-with-peter-han/notes |
| CTRLPAINT_HL | Horizon Line and Viewpoint (+ perspective series) | Matt Kohr, Ctrl+Paint | 2010s | page text (video not watched) | find the horizon before drawing; high vs low angle; perspective drills (titles unverified) | https://ctrlpaint.com/videos/horizon-line-and-viewpoint |
| DRAWABOX | Drawabox Lesson 1: Perspective, Ellipses, Boxes | Irshad Karim (Uncomfortable) | 2015- | from memory (403 when fetched) | 1/2/3-point boxes; ellipses (minor axis = axis, degree); rotated boxes; drawing through | https://drawabox.com/lesson/1/perspective |
| BYU_CONE | ART 110 Week 2: Cone of Vision | BYU-Idaho | n.d. | full text | 60 deg undistorted cone from the station point; outside it proportions distort | https://courses.byui.edu/art110_new/art110/week02/cone_of_vision.html |
| BYU_CYL | ART 110 cylinder / ellipse pages | BYU-Idaho | n.d. | read in research19 (SL7) | ellipses flatten toward eye level; bottom ellipse rounder; minor axis on the centre line | https://courses.byui.edu/art110_new/ |
| SIMPLIFYING_PERSP | Simplifying Perspective, ch. 4 The Cone of Vision | Robert W. Gill? (Routledge 2014, title seen; author from memory) | 2014 | chapter title only (403) | cone of vision | https://www.oreilly.com/library/view/simplifying-perspective/9780415840118/xhtml/Ch04.xhtml |
| THEATRE_CONE | Theatre drafting text (SIU Press, Project MUSE excerpt) | n/a | n.d. | search snippet | acceptable cone 30-60 deg; beyond 60 considerable distortion | https://muse.jhu.edu/books/9780809387731/9780809387731-19.pdf |
| CHING_DD | Design Drawing | Francis D. K. Ching | 1998 / 2003 | course citation (CUNY handout, Ching 2003 p. 91) + from memory | cone of vision; one/two-point grids; measuring; people for scale in architectural sketches | https://www.wiley.com/ |
| CHING_AG | Architectural Graphics | Francis D. K. Ching | 6th ed. 2015 | from memory | entourage: people, cars and trees to scale; human-scale details; eye level at 5 ft in perspectives | https://www.wiley.com/ |
| MONTAGUE | Basic Perspective Drawing: A Visual Approach | John Montague | 1985-2013 | from memory | 2-point VP spacing, measuring lines, inclined planes, circles | https://www.wiley.com/ |
| EISSEN | Sketching: Drawing Techniques for Product Designers | Koos Eissen, Roselien Steur | 2007 | from memory | ellipse degree from viewing angle; wheels and axles; rotations; boxes first | https://www.bispublishers.com/ |
| VICATCOLE | Perspective for Artists | Rex Vicat Cole | 1921 (public domain) | from memory | reflections, shadows, inclined planes, figures in landscape | https://archive.org/search?query=vicat+cole+perspective |
| CHELSEA | Perspective! for Comic Book Artists | David Chelsea | 1997 | from memory | eye level stories, figures in perspective, foreshortening | https://www.penguinrandomhouse.com/ |
| CHEESEMAN | Vanishing Point: Perspective for Comics from the Ground Up | Jason Cheeseman-Meyer | 2007 | from memory | people in perspective; horizon through heads; curvilinear | https://www.impact-books.com/ |
| METZGER | The Art of Perspective | Phil Metzger | 2007 | from memory | linear + atmospheric perspective for painters; overlap; size cues | https://www.northlightshop.com/ |
| WATSON | Ernest Watson's Course in Pencil Sketching (perspective book) | Ernest W. Watson | 1950s | from memory | freehand perspective for sketchers; eye level and furniture | https://archive.org/ |
| ALBERTI | De pictura (On Painting), book 1 | Leon Battista Alberti | 1435 (public domain) | from memory | centric point; horizon at the height of a man in the picture (3 braccia); floor grid | https://archive.org/search?query=alberti+on+painting |
| LEONARDO | Notebooks: aerial perspective | Leonardo da Vinci | c. 1490-1510 (public domain) | from memory | farther things bluer and paler; three kinds of perspective (diminution, colour, distinctness) | https://www.gutenberg.org/ebooks/5000 |
| LIBRETEXTS_ATM | Drawing Perspectives 5.03: Visual Characteristics of Atmospheric Perspective | Coalinga College (LibreTexts, CC BY-SA 4.0) | n.d. | full text | contrast and saturation fall; shift toward blue; detail and texture fall | https://human.libretexts.org/Courses/Coalinga_College/Drawing_Perspectives/05:_Atmospheric_Perspective/5.03:_Visual_Characteristics_of_Atmospheric_Perspective |
| KOSCHMIEDER | Koschmieder visibility law (meteorology) | H. Koschmieder | 1924 | from memory | contrast C = C0 exp(-3.912 d / V) | https://en.wikipedia.org/wiki/Visibility |
| CUTTING | Perceiving layout and knowing distances | James Cutting, Peter Vishton | 1995 | from memory | depth cue ranges: occlusion and relative size at all distances, height in field from ~2 m, aerial perspective far | https://doi.org/10.1016/B978-012240530-3/50005-5 |
| GIBSON | The Ecological Approach to Visual Perception | James J. Gibson | 1979 | from memory | texture gradients; ground-plane layout | https://doi.org/10.4324/9781315740218 |
| SEDGWICK | Horizon-ratio relation (in Gibson's lab; Sedgwick 1973 thesis) | H. A. Sedgwick | 1973 | from memory; related: Bennett 2024 Erkenntnis 'Measuring up the world in size and distance perception' (search snippet: sizes judged in eye levels) | the horizon cuts all objects of equal height at the same ratio; size in eye-height units | https://en.wikipedia.org/wiki/Horizon |
| BLOCK | The Visual Story | Bruce Block | 2001/2020 | from memory (research19 used the preview) | deep space cues; size difference, overlap, textural diffusion, aerial diffusion | https://www.routledge.com/ |
| OGA | Ghibli layout and background books (Kazuo Oga) | Studio Ghibli | 1990s-2010s | from memory (research19) | low eye levels in interiors, child's-eye camera, consistent layouts | https://www.ghibli.jp/ |
| KIOLIA | Placing Figures in Perspective (tutorial) | kiolia (DeviantArt) | 2010 | search snippet | figures placed by a fixed number of heads below the horizon (belt line reference) | https://www.deviantart.com/kiolia/art/Placing-Figures-in-Perspective-182640378 |
| FENGZHU | FZD Design Discussions: scale and perspective episodes | Feng Zhu | 2010s | from memory | people as scale reference in environments; detail scale; atmospheric depth | https://www.youtube.com/user/FZDSCHOOL |
| BACHER | Dream Worlds | Hans Bacher | 2007 | from memory (research19) | layered layouts, camera height choices, depth staging | https://www.routledge.com/ |
| WANG | Pencil Sketching | Thomas C. Wang | 1977/2002 | from memory | architectural sketching: eye level at 5 ft, entourage figures with heads on the horizon | https://www.wiley.com/ |
| NEUFERT | Architects' Data (Neufert) | Ernst Neufert | 1936- (many eds.) | from memory | human dimensions, doors, steps, storey heights, furniture | https://www.wiley.com/ |
| PANERO | Human Dimension and Interior Space | Julius Panero, Martin Zelnik | 1979 | from memory | anthropometrics; seat / table / counter / bed heights; seated and standing eye heights | https://www.penguinrandomhouse.com/ |
| DREYFUSS | The Measure of Man and Woman | Henry Dreyfuss Associates | 1960/2002 | from memory | body proportions as fractions of stature; children by age | https://www.wiley.com/ |
| BASSETT | Standard Furniture Sizes and Dimensions | Bassett Furniture | n.d. | search snippet | dining table 28-30 in, chairs 18-23 in to the seat area; counter 34-36 in | https://www.bassettfurniture.com/standard-furniture-dimensions.html |
| WIKI_ANIMALS | Wikipedia species articles (withers / shoulder heights) | Wikipedia | n.d. | from memory | shoulder heights and lengths of domestic and wild animals | https://en.wikipedia.org/wiki/Horse |
| SIZES | General size references (vehicle spec sheets, landmark articles) | various | n.d. | from memory | vehicles, landmarks, trees, props | https://en.wikipedia.org/wiki/Eiffel_Tower |
| CAMERA3D | pydraw3d/camera.py (in-repo) | pydraw | 2026 | code read | shot choice, lens shift keeping verticals straight | pydraw3d/camera.py |
| R19_C1 | research19 composition.md C1 (depth layers) | pydraw research | 2026 | read | extended | docs/research19/composition.md |
| R19_C2 | research19 composition.md C2 (overlap) | pydraw research | 2026 | read | extended | docs/research19/composition.md |
| R19_C5 | research19 composition.md C5 (ground plane) | pydraw research | 2026 | read | extended | docs/research19/composition.md |
| R19_H1 | research19 composition.md H1/H2 (horizon placement) | pydraw research | 2026 | read | reconciled | docs/research19/composition.md |
| R19_IN1 | research19 things.md IN1/IN2 (interiors) | pydraw research | 2026 | read | extended | docs/research19/things.md |
| R20_S4 | research20 scale.md S4 (enlarge held props) | pydraw research | 2026 | read | reconciled | docs/research20/scale.md |
| R20_SCALE | research20 scale.md (LOD ladder) | pydraw research | 2026 | read | extended to perspective | docs/research20/scale.md |
| PHYS | research21 phys lane (contacts, support tree) | pydraw research | 2026 | read | cross-reference | docs/research21/phys.md |

## Skipped lessons (cannot apply to a still image made by code, or already implicit)

- Hand drills: ghosted lines, drawing through ellipses 2-3 times, pen grip, 'perspective drills' (Drawabox, Ctrl+Paint): code draws
  exact lines and ellipses; only the pixel rasterisation rule (persp-057) remains.
- Ellipse constructions with pins, string and dividers, the two-circle method (Norling Step 13): code computes the projected circle
  directly.
- Mechanical perspective from plan and elevation (Norling Step 20, Montague measuring points): this IS what a pinhole projection does;
  no separate rule.
- Sighting with a pencil or mahl stick to find the eye level from life (Gurney part 1): observation technique; the code knows c.
- Choosing and critiquing master artworks for study (Vandruff intro lessons): study method.
- Five-point / fish-eye perspective (Peter Han): needs an explicit fisheye style word; not in the vocabulary; would be a new style.
- Panoramas (Norling: 'two vanishing points will not allow you to make a panorama drawing'): pydraw has a fixed square frame.
- Materials lessons (paper, pens, markers; Vandruff 'Materials to Spare You Pain', Robertson ch. 1).
