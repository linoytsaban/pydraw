<!-- research 19 synthesis by the lead, from the ten lane reports in this folder. Read those for sources, numbers and measurement code. -->

# What makes a picture: research 19 synthesis

Six research lanes read the guides (composition.md, value_light_colour.md, nature.md, things.md, media.md, compute.md)
and four lanes copied eight free-licence pictures twice, once with pydraw and once as a hand-placed pure-code script,
then turned one decision off at a time (copy_land.md, copy_room.md, copy_scene.md, copy_graphic.md). Every lane looked
at the same 56 current renders (out/waves_page/img/w16_*.png). The reference pictures were used only for study and
measurement; nothing from them may enter generation.

## The one finding every lane made independently

**pydraw draws objects first and lights them later. Artists plan the picture first.** In all eight copies, turning off
the whole-picture value plan was by far the largest single loss, about as large as turning everything off:

| copy | value plan off | next biggest single decision |
|---|---|---|
| Bierstadt landscape (oil) | squint error +14.9 | designed light to the focal point +2.4 |
| ansimuz landscape (pixel) | squint error +7.2 | aerial perspective +4.4 |
| Fantin-Latour still life | value-map agreement .841 to .096 | light wall behind light roses .310 |
| Hammershoi moonlit room | .826 to .090 | no light pool (eye lands on the wrong place) |
| Liljefors fox in snow | biggest with eye level and even lighting | subject too big (squint 11.6 to 30.7) |
| Corot pond with boat | biggest with eye level and even lighting | no figure-ground contrast |
| Hiroshige night snow (woodblock) | designed blacks off: notan .67 to .42 | one heavy outline weight |
| Brehat lighthouse (engraving) | designed blacks off: notan .71 to .55 | one line weight: edge F1 .41 to .18 |

Marks, texture, brush strokes, dithering and edge variation each moved the numbers by 0.3 squint units or less. They
matter only once the values are right. This is the portrait finding (C1) again, now on whole pictures.

## The rules, merged and ranked (pydraw-executable; numbers are first values to calibrate, see the lane files)

### A. Plan the picture before drawing anything
1. **Light key record.** One per picture, chosen from the prompt's time and weather words (and only those: no night or
   sunset the prompt did not ask for): light family, sun or lamp position, light and shadow colour, key, value range,
   chroma ceiling, edge budget. Sky, ground, objects, figures, ramps and grade all read it. A sky is a light source,
   not a backdrop. (value_light_colour 1, 14-row key table; copy_scene G8-G9)
2. **Value bands by plane and depth layer.** Carlson's order under open sky: sky lightest, flat ground, slopes,
   uprights darkest, with the table of exceptions (snow, low sun, fog, night). Depth layers: far within about 10 L*
   of the sky, near 25-40 L* darker; 3-4 layers 30-40 L* apart; contrast, chroma and detail fall with distance. Objects
   keep their hue; the plan owns their value. (copy_land L1, L4; nature 1, 3; copy_scene G4)
3. **Notan first.** Squinted to two values: one connected light shape and one connected dark shape, unequal shares
   (dark 0.25-0.40 or 0.60-0.75), gap at least 25 L* by day and 20 at night; reserve the extremes (p5 at most 15 L*,
   p95 at least 80). Night and weather change WHERE the darks sit, not how dark the whole picture is. (composition 2,
   4; copy_land L2-L3; copy_graphic P1, P3)
4. **The subject sits on a value break and the ground opposes it.** Light subject on a ground 2 bands darker, dark
   subject on a lighter ground or with a rim light; difference at least 60 of 255 around 60-70% of its outline.
   The darkest dark meets the lightest light at the subject. (copy_room S2; copy_scene G3; compute R2; copy_graphic P2)
5. **One winner.** No spot outside the subject reaches 0.7 of its squint contrast; sun, moon, lit windows, fire and
   glitter yield (dimmed, smaller, or out of frame) unless the prompt is about them. (composition 1; compute R1)
6. **Saturation is an accent.** At most 10-15% of pixels at C* > 45, on the subject or the light; median chroma about
   15; no strong chroma in the sky; night is low value and low chroma, not a blue tint. (value_light_colour 6;
   copy_room S8-S9; copy_land L5; copy_scene G6)

### B. Composition
7. **Thumbnail search.** Generate 20-60 layouts (Payne's armatures, director candidates) as 64 px flat value masks,
   score them with the rules here plus the existing director box terms (about 2 ms each), render only the winner.
   (composition 10; compute R4)
8. **Unequal division.** Horizon, floor line or table edge never in 0.42-0.58 of the height; pick about a third by
   what the prompt is about. Still life: table back edge at 0.62-0.75; interior: floor line about 0.8, eye level near
   the middle. (composition 3; copy_room S4)
9. **Subject size and placement by shot.** Scene with an animal or figure: 0.13-0.25 of the height, centre at
   0.33-0.45 of the width, a smaller counterweight mass on the other side, horizon about 0.3 subject-heights above its
   top. Hero building in weather: 50-80% of the height. Still-life group: 0.75-0.95 of the width. Never crop at a joint,
   never touch the frame. (copy_scene G1-G3, G9; copy_graphic P10; copy_room S3; composition 5)
10. **Tangents banned, overlaps required; repetition with variation.** Gaps or overlaps of at least 3% of the width;
    repeated things vary in size (CV at least 0.15-0.35) and spacing (CV at least 0.2-0.35), come in odd clusters,
    shrink with depth; no mirror-symmetric framing pairs (symmetry at most 0.35). (composition 6, 8; nature 4;
    copy_land L7-L8)
11. **Contact.** A dark hard-edged shape (shadow or reflection) directly under anything that stands on a surface.
    (copy_scene G7; things buildings)

### C. Light
12. **Practical lights light the room.** Lamp, fire, candle, window: render the room dark first, then 3-4 flat rings
    with inverse-square falloff (r0 0.08-0.15 of the width); a window throws its projected shape on the floor as the
    brightest shape; bounce light lifts the lower walls. (value_light_colour 4; things 4; copy_room S6-S7)
13. **Two light families never mix; colour = local colour times light colour.** Warm light, cool shadow, except
    under warm bounce. Fog and distance by the veil law. (value_light_colour 3, 7)

### D. Subjects we already draw
14. **Content contract.** Every named object and pose word must be present on the id buffer before styling: sleeping
    cats curl, the bedroom has a bed, the farm a barn, the storm lighthouse a lit lamp, the city street a street,
    "mountains" survive next to "pine forest", "small boat" is a rowing boat, colour words bind to the right noun.
    (things 2; copy_land L15; copy_scene G13-G14; copy_room gaps)
15. **Nature.** Trees are 3-7 clumps with sky holes and three values, not lollipops; mountains are ridges with lit
    and shadow planes in stepped depth, one dominant peak, not equal teeth; clouds shrink toward the horizon; water is
    the sky plus straight-down reflections, glitter only under a visible light; weather by required signs (snow on
    every upward surface, surf in a storm, streaks on a wet street, sun behind the viewer for a rainbow). (nature;
    copy_land L9, L13; compute R5-R6)
16. **Things.** Still life: 3 or 5 objects, one star object 1.5-2.5x the next, 3 height levels, overlaps, an
    off-centre triangle; every rim an ellipse from one eye level. Interiors: an eye level and a real floor; grouped
    clutter. Buildings: two walls in three-quarter view, lit wall, shadow wall and roof as three values, 40-70% of night
    windows lit in varied warm tones. Animals: a designed pose silhouette per verb that reads at 32 px. (things;
    copy_room S3, S5)

### E. Medium
17. **Contour only silhouettes and occlusions**, never snowcaps, highlights, reflections or shadow shapes. (media 1)
18. **Per-medium signatures:** pixel 16-32 colours from per-material hue-shifted ramps (the still lifes and kitchen are
    not pixel art today: 319-1366 colours); watercolour keeps 10-25% paper and dries with hard dark-rimmed edges;
    linocut is 35-60% black with one big black mass, carved into; engraving and pen tone by line width on a fixed
    spacing, a 2-4x weight hierarchy; comic spots 15-35% blacks; woodblock at most 4 main colours, flat steps, one
    gradient band; dry media mass first. "flat vector" and "3d render" do not route today. (media; copy_graphic P4-P7)
19. **Marks last, scaled to the picture's own value variation.** (copy_room S10; copy_land L14)

## What a critic must measure (and what it cannot)
- Whole-picture numbers (squint value map, notan shape count and shares, value range, plane and layer order,
  saturation share, palette size) catch the plan. Subject-level numbers (figure-ground ring contrast, darkest share on
  the subject, contact darkness, competitor contrast) catch staging. Both are needed (copy_scene).
- Several things are invisible to every global metric and need their own checks: even spacing, ellipse error, facing
  direction, wrong-object content (copy_land, copy_room, copy_scene).
- The image-only "where is the focus" guess is useless (contrast centroid lands at 0.42-0.57 on every render) and
  saliency-based texture checks are circular. pydraw must write a claim file per render (subject mask, object ids,
  depth layer, emitters), the way portraits write lm.json; then most checks become exact (things, nature, compute).
- Two textbook rules failed on a 32-painting public-domain sample: "avoid a 50/50 notan" (old masters do it as often
  as we do) and "detail concentrates where saliency is" (circular). Thresholds need a licensed corpus in OUR
  categories and styles before they gate anything (compute).

## What already works (keep)
Layered sunset skies (w16_15, 19, 20, 45), lake reflections (28, 45), mist (25), the fruit bowl, roses and bottle with
lemons as value designs (36, 37, 41), the fireplace and kite scenes as focal points (30, 49).
