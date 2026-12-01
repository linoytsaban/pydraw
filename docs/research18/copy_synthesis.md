# Master-copy studies (wave 17): what copying four real portraits taught us

Four free-licence portraits were copied twice in pure code: Copy A with our system (3D anatomy sculpt + render
styles, or plot), Copy B the artist's way in 2D from hand-typed shapes (never reading the reference). Both were
measured against the reference. References are study and measurement data only, never in the generation path.

| study | reference (licence) | folder |
|---|---|---|
| pixel | Luis Zuno (ansimuz), Warped Character Pro portraits1, 48 px (CC0) | out/copy17/pixel |
| painted | John Singer Sargent, Carmela Bertagna, c. 1880 (public domain) | out/copy17/painted |
| ink | Charles Dana Gibson, Gibson Girl head, c. 1891 (public domain) | out/copy17/ink |
| anime | Kasuga, Wikipe-tan head (CC BY-SA 3.0; credit Kasuga on anything shared) | out/copy17/anime |

## Headline numbers (Copy A ours / Copy B 2D)
- pixel: exact-pixel agreement .135 / .634, colours 25 / 7, outline F1 .38 / .93, value map .21 / .70
- painted: value-4 .487 / .615, squint L1 14.9 / 8.0, edge F1 .327 / .565, landmark err .079 / .014
- ink: line F@3 .28 / .86, chamfer 19.2 / 1.8 px, stroke-direction agreement .04 / .31, silhouette IoU .46 / .89
- anime: mean class IoU .07 / .37, ink F1 .07 / .50, silhouette IoU .60 / .95, our eyes not even detected
- time: Copy A 5-9 min per render; Copy B 2-13 s
Caveat: Copy B coordinates were typed after studying each image, so its placement scores are an upper bound;
the ablations (one decision off at a time) are the fair evidence.

## What every study found (method errors, most important first)
1. NO PICTURE-LEVEL VALUE PLAN. Values fall out of a physical light per material. Artists set 3-4 value bands
   first: the face is a middle value (painted), a near-black mass frames the face (pixel 27% of the figure),
   white is reserved, the palette is shared (7 colours, shared ends). Big masses alone beat our whole system.
2. SHADOWS AND LINES ARE COMPUTED, NOT DESIGNED. Cel shadows are 2D shapes (far-contour band, bang cast, neck,
   nose wedge); painted shadows are one designed shape per face; ink lines are placed by darkness, not by
   geometric edge type; the lit contour is left out.
3. FEATURES ARE SCULPTED ANATOMY, NOT STYLE GLYPHS / VALUE MASSES. Eyes become slits at portrait and sprite
   scale. Artists enlarge and simplify: pixel near-eye 7x6 px (41% of face width), anime eye 0.24 H tall,
   painted eye = one soft dark mass, ink eye = the heavy upper lid.
4. NO STYLE CANON. Realistic mean proportions everywhere. Anime eyes at 0.66 H, 8x our eye area; Gibson sets
   eyes .31 H apart (ours .25, reads male); pixel head fills 70% of the frame.
5. HAIR IS A SURFACE. Artists build masses + locks with a value structure: pixel 2 locks with one seam each and
   clustered highlights; ink a flow field + value field of strokes that never cross; anime cap + ribbon bangs
   with a hard dark half and a zigzag highlight; painted 2-3 value masses with a lost silhouette.
6. NO SELECTION. We draw every edge and every feature line equally (seams, lower lids, nose bridge, lit
   contours). Artists keep 3-4 hard edges and leave about 60% of an ink face as paper.
7. ONE MARK TYPE. No tapered pen strokes, no brush marks, no deliberate 1-2 px pixel clusters (our cleanup
   removes them), one global purple shadow multiplier instead of per-material ramps.
8. THE CRITIC JUDGED BY EYE AND WAS LENIENT. It accepted heads at class IoU .07 and ink recall .04.

## What should change
- 2D-first, 3D-assisted: build a figure in 2D from a style canon (landmark layout per style and pose),
  designed masses, designed shadow shapes, a glyph library per style and size, hair from flow and value fields,
  then medium-specific marks. Keep 3D only where it pays (pose, occlusion, landmark projection for turned views).
- Value plan and shared palette before any rendering, in every style.
- A measuring critic: per-region numbers computed before any verdict, against a bench of licensed references
  (Tier 1 copy tests) and corpus style statistics (Tier 2, reference-free gates: colour count, value anchors,
  face-vs-ground value, face/hair separation, eye weight, ink coverage per region, line-width ratios, shadow
  fraction). The code exists: out/copy17/*/code/measure.py.
- Guard against overfitting: the copies are diagnostics; new rules must generalise to fresh prompts and a
  held-out set of references, never to these four images.
