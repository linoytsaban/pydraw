<!-- wave 17 research (web, 2026-12-01) -->

# Stylisation as a parameter set: how figures change across styles

These are rules for drawing the same human figure in different styles, all pure code. This builds on research16/figures.md (Loomis landmarks, gesture, contrapposto) and research16/illustration.md (line weight, value plans, pixel texture), and does not repeat them. H means head height.

## What I read

- **Full text, from archive.org OCR, read by me:**
  - Preston Blair, *Cartoon Animation* (revised edition): the chapters on the body, the cute character, the "Goofy" and "Pugnacious" characters, kids and the young heroine.
  - Stan Lee and John Buscema, *How to Draw Comics the Marvel Way*: the figure-proportion pages and the inking chapter.
  - Burne Hogarth, *Dynamic Anatomy*, chapter IV on proportions. This is *Dynamic Anatomy*, not *Dynamic Figure Drawing*.
  - Walt Disney Family Museum, "Shape Language" teacher PDF.
  - Disney Research, "Designing Animated Characters for Children of Different Ages": the method and results sections.
- **Whole page fetched, but I saw a tool summary with quotes rather than the raw page:**
  - Slynyrd (Raymond Schlitter) Pixelblog 17, 22 and 49.
  - Lospec "Pixel Art Outlines" parts 1 and 2.
  - *Fashion Drawing For Dummies* proportions article.
  - CLIP STUDIO TIPS: chibi guide (4863), body proportions (1722) and manga shading (3874).
  - Tom Richmond, Inking Tutorial part II.
  - makingcomics.com, standard proportions.
  - Cartoon Brew's article quoting Blair's *Advanced Animation*.
  - Screwloose Games pixel guide.
  - MediBang, "How to color like anime style".
- **Search snippets only (weaker):**
  - Adobe on fashion figures being 9 to 10 heads.
  - A blog table of anime heights by genre (no named source).
  - A Christopher Hart excerpt.
  - The itch.io selout tutorial.
  - XP-Pen and Clip Studio hair-clump tips.
  - Screentone tutorials (none gave percentage rules).
  - Children's-book flat-style posts.
  - Pixar-style tutorials, which have no studio primary source.
- **Could not access or found nothing:**
  - construct.net, animeartacademy and moddb all returned 403.
  - saint11.art lists its tutorials only as images, so there was no text to read.
  - AdamCYounis teaches by video; I found no text.
  - Kirby has no written proportion text.
  - I found no primary source for proportions by anime genre or for Pixar body proportions.
  - Numbers marked "(est)" are my estimate.

## A. Proportion systems

1. **Realistic is 7.5H; the "artistic" or ideal figure is 8H.** Sources: Hogarth calls 7.5H the Greek ideal "in length"; makingcomics gives 7.5H and says artists round it to 8. Slynyrd draws an 8H male at 29x96 px and a 6H male at 29x78 px, so about 12 to 13 px per head (Pixelblog 49). `STYLE['realistic'].heads = 7.5`
2. **Heroic is 8.75H, and the extra length goes to the chest and legs, not the head.**
   - Hogarth's landmarks (*Dynamic Anatomy*, ch. IV):
     - The front torso is 3H from the shoulder line to the pubic arch, split at the pectorals, the navel and the pubis.
     - The neck is 0.5H.
     - The arm is 2.75H plus a 0.75H hand. The elbow is at the navel and the wrist at the trochanter.
     - The leg is 4H, plus 0.25H for the foot, with the knee at its midpoint.
     - The hand is 0.75H long and 0.25H wide. The foot is 1.33H long.
   - Marvel Way: "eight-and-three-quarters heads"; "shoulders good and wide, and the hips real narrow"; "the elbows fall just a little bit below the waist"; the hand "always falls mid-thigh".
   - Code: `heroic = dict(heads=8.75, torso=3.0, neck=0.5, arm=2.75, hand=0.75, leg=4.25, hand_y='mid_thigh')`
3. **Heroic women keep the same height, with smaller heads and wider hips.** Marvel Way: Sue is also 8.75H, "hips much wider in relation to her shoulders"; the female head is "slightly smaller... somewhat smaller all over". She is drawn smooth and soft, the man muscular and angular. Code: `female: head_scale 0.95 (est), hip/shoulder ratio up, corner_rounding up`.
4. **A bigger head makes a figure read as heavier, not cuter, when the body is wide.** Marvel Way: The Thing is about 6H and the Kingpin "barely five heads", and "the larger you make the head in proportion to the body, the heavier and more bulky the character will seem". Code: a short head count plus wide girth gives a brute; a short head count plus a narrow, round body gives a cute character. Couple `heads` with `girth`.
5. **Fashion adults are 9 to 11H, and almost all the extra length goes to the legs.** *Fashion Drawing For Dummies* gives 11H:
   - Women: head 1, upper torso and neck 2, lower torso 1, thigh 3, lower leg and foot 4.
   - Men: torso segment 3, thigh 2.
   - Children: 5H, one head per segment.

   Adobe (snippet) gives 9 to 10H, up to 11. Code: `fashion = dict(heads=9.5, leg_frac=0.6 (est), neck_len=0.75 (est))`. Keep the head and torso near realistic and stretch the lower leg most.
6. **Anime and manga sit at about 6.5 to 8.5H, and genre shifts them.**
   - An unattributed blog table: shounen 6.5 to 7, shoujo 7 to 8, seinen 7.5 to 8.5.
   - Clip Studio 1722: woman about 7H, man 7.5H; shoulder width "about 1.5 heads"; a "current trend" of a narrow male shoulder at about 1 head length; youthful faces put the eyes and nose below the midline.
   - Treat the genre numbers as weak.
   - Code: `anime_*` presets differ mainly in `heads`, `eye_h`, `shoulder_w` and `jaw_taper`.
7. **Chibi is 2 to 3H; the head is 1/2 to 1/3 of the total height.** Clip Studio 4863:
   - Three types: Head-Heavy (babyish), Balanced (the "safe zone") and Body-Heavy (about a 4-year-old).
   - The torso is a "bean" with weight low, and "there aren't actual shoulders".
   - The neck is "oftentimes omitted".
   - Eyes are "low on the skull", oversized, and not far apart.
   - The nose is a dot or omitted.
   - Hands drop some or all fingers.

   Snippet: in a 2.5H chibi the legs equal the body length. Code: `chibi = dict(heads=2.5, neck=0, shoulder_w=head_w*0.9 (est), eye_y=0.6 down the head (est), fingers=0)`.
8. **Cartoon heights are set by type, from Blair.**
   - "A cute bear may be three heads high, and a pugnacious bear might be five or six heads."
   - Blair's young heroine is 5H, with the legs half the height (2.5H), the waist 2H from the top, and the arms plus hands "a little more than two heads".

   Code: `cartoon_cute.heads=3`, `cartoon_pugnacious.heads=5.5`, `cartoon_young.heads=5` with `crotch_y=0.5`.
9. **Blair's cute formula** (*Cartoon Animation*, p.42 area; *Advanced Animation* via Cartoon Brew):
   - The head has a high forehead and is "large in relation to the body".
   - The eyes are "placed low on the head" and are "large and wide-set".
   - The ears are small.
   - "No neck"; the body is "pear-shaped".
   - The back is swayed, and the line continues up the back of the head.
   - The arms are "short, never skinny" and "taper down to the hand and tiny fingers".
   - The tummy bulges.
   - The legs are "fat... short and tapering down into small feet".

   Code: `eye_y=0.6H down the head (est)`, `eye_gap=1.3*eye_w (est)`, `neck=0`, `torso=pear`, and a concave back curve that continues into the skull.
10. **Blair's Goofy (lanky) formula:**
    - The head is small and held forward, on a long, skinny neck.
    - Stooped shoulders and a sunken chest over a protruding stomach.
    - The arms are long and droopy, with big hands.
    - The pants hang low, and the feet are enormous.

    Blair's screwball variant: an elongated head (not too big), a skinny neck, skinny legs and big feet.

    Code: `goofy = dict(heads=6 (est), head_fwd=0.3H, neck=0.8H, hand=1.4, foot=1.8, chest=-0.2)`.
11. **Blair's pugnacious formula:**
    - A comparatively small cranium with a huge chin and jowls.
    - Close-set eyes.
    - A barrel chest with a small hip area.
    - The arms are long and heavy, and the hands are big.

    Code: `brute = dict(heads=5.5, chest_w=3H (est), hip_w=1.2H (est), eye_gap=0.7*eye_w)`.
12. **Pixel sprites push toward big heads as size falls.**
    - Slynyrd 22: at small sizes the head "takes up a third to half of the total sprite". His top-down sprite is 1x2 tiles of 16 px (16x32, my inference).
    - Slynyrd 17: an 8H figure "often doesn't work" in pixel art, so he proposes a 6H model "a touch on the small cute side".
    - Slynyrd 49: realistic 8H needs about 96 px; at small sizes, omit facial features.
    - Screwloose: a 1/3 head gives a "cartoonish look"; common heights are 16, 32 and 64 px.
    - Code: `pixel_heads(h_px) = 2.5 if h_px<=24 else 3.5 if h_px<=40 else 5 if h_px<=56 else 6 if h_px<=80 else 7.5` (thresholds est). Never drop below about 8 px of head, so the eyes survive (est).
13. **What changes with target age (Disney Research):**
    - Characters made for younger children have a larger head-to-body ratio (r = -0.724) and larger eyes relative to the head (r = -0.672).
    - Interpupillary width did not track age.
    - Children themselves picked the unaltered design 146 of 240 times. They chose the head enlarged 1.4x only 15 of 60 times, a significant bias against it, and the 1.5x eyes 33 of 60 times.
    - Code: push the head and eyes within a style's range, not beyond it. A preset already at its cute extreme should not be scaled further.

## B. Character design principles

14. **Shape language.** Disney Family Museum PDF:
    - Circle: "soft, squishy, harmless, approachable"; use it for friendly faces, bodies, clothes and hair.
    - Square: "solid, sturdy... inflexible". "Square off things like jaws, shoulders, and even hands", and plant the shapes flat.
    - Triangle: "sharp, directional, dynamic, dangerous"; "exaggerating the size and length... heighten[s] fear". "Too many points... take away" from the message.
    - Mixing shapes is allowed, and edges can be rounded or tapered.

    Code: an `archetype -> shape` map that sets the primitive for each part (`torso: ellipse|box|wedge`, `jaw: round|square|point`) and a global `corner_radius` (circle 0.5, square 0.15, triangle 0.0; est).
15. **Mix shapes, one dominant.** Disney PDF "TRIP-UP: Don't be too literal... mix shapes", plus snippets (a square body with a round face). Code: `primary_shape` drives the torso and silhouette; `secondary_shape` drives the head and hands. Never set all parts to the same shape (est).
16. **Exaggerate the hero, omit the weak.** Marvel Way: the hero has "broader shoulders, more muscular arms and legs, a heavier chest"; "always slightly exaggerate the heroic qualities... and attempt to ignore or omit any negative, undramatic qualities". Even standing, the tunic is "flaring a bit, denoting action". Code: `push` in [0, 1] scales each style's distinguishing deltas away from realistic: `p = real + push*(style - real)`. Add cloth flare even in idle poses.
17. **Proportion means character type.** Blair: "specific proportions are used to create character types... The proper use of cartoon proportions makes a character." Code: choose the body type from the personality word in the prompt (cute, tough or brute, lanky or goofy, heroic, elegant), then the style.
18. **Silhouette tells the story.** Blair: "Appreciate the value of silhouettes to define and clearly tell the story in two dimensions." The pixel advice agrees: fill the sprite black and check it still reads (freegamesprites snippet). Code: reuse the research16 silhouette pass with a stricter threshold for small styles (pixel, chibi).
19. **Cartoons are built from round forms, "puppet parts" and a line of action.** Blair: the character "is based on the circular, rounded form", because circular forms "follow through" better and animate more simply. Draw a "line of action" through the parts, assembled "as if you were fitting together the parts of a puppet". Code: cartoon presets use spheres or ellipsoids for every mass, with no wedges, and a line-of-action curvature gain of about 1.5x realistic (est).
20. **Blair's cartoon hand is a mitten plus a thumb, then two middle fingers, then a little finger:** four digits in all, with the thumb base "accented" and exaggerated. Code: `fingers` = 5 for realistic, 4 for cartoon, 0 to 1 for chibi or 16 px sprites (mitten), with `thumb_base_scale` 1.3 for cartoon (est).

## C. Line and render conventions

21. **Comic inking: vary weight, heavier on the side away from light.** Marvel Way: in a well-inked panel the lines "vary in thickness", and "they're heavier on the underside of the bodies, away from the light". An under-inked panel has lines "almost all the same weight, with no feeling of thick and thin". Code: `w = w0*(1 + k*(1 - n.dot(L)))` with k about 1.5 (est), plus an underside bonus (`n.y < 0`).
22. **Spot blacks on one side, framing the focus.** Marvel Way: "heavy black areas... concentrated on just one side of the figure... almost no blacks in the light area"; this gives roundness and frames the head. Use "one definite light source". Too many blacks or lines and the panel blends into the background. Richmond: balance a black area on one side with black on the other, and spotting is "the last thing" before final touches. Code: after shading, threshold the shadow side at about 0.35 luminance (est) to solid black. Cap total black at about 35% of figure area (est) and suppress it on the lit side.
23. **Background lines are thinner and less detailed; leave a gap at overlaps.** Richmond: "the farther back I go the less detail I add and the lighter and thinner the lines". Don't ink background lines "all the way to the edge" of a foreground object. Code: `w *= depth_falloff`; stop occluded background strokes 1 to 2 px short of the foreground contour (combine with research16 T-junction rule 17).
24. **Ligne claire is the uniform-weight exception.** Snippet: "the same consistent line weight on their entire drawing". Code: `line_var = 0` for a `clear_line` / children's-book preset.
25. **Anime cel: one shadow tone, one highlight, hard edges.** MediBang: "one shadow that is a little darker than the base color and one highlight that is a little lighter"; "keep it simple". Clip Studio and clipstudio.net: shadows are filled flat as cel shading; a second, darker shadow tone is optional. Unity Toon Shader docs (snippet): 2-tone means a step value of 1. Code: `tone = 1 if n.dot(L) > t else 0` per material, with t about 0.3 (est). Each shadow colour is the base colour hue-shifted toward blue or violet (Clip Studio 3874 suggests "a mixture of blue and violet" for warm skin) and darkened.
26. **Where anime shadows go.** Clip Studio 3874: shadow "the areas under the hair and eyes", and the ears. The most effective shadow is the one "under her head", cast on the neck and body as if from a sphere, plus "under the bust" and where clothing meets. "The shadow is always opposite to the direction of light." Code: add cast-shadow shapes that are not from N.L: a hair fringe band on the forehead, a chin crescent on the neck, and a band under the chest. Offset each 0.1H from its caster, away from the light (est).
27. **Rim light goes opposite the key light.** Snippets: rim light on the side opposite the main light separates the figure from the background (Unity toon shader lists rim light). Code: `rim = smoothstep(0.75, 0.85, 1 - n.dot(V)) * (n.dot(L) < 0)`, painted as a 1 to 2 px band of a light tint (est).
28. **Hair: shade from the tips, the crown side and the back, then add a highlight band.** Clip Studio and MediBang snippets: shade following strand direction; the highlight follows the head's shape, usually as a band. Code: a highlight band on the hair at the crown, a broken arc of 3 to 5 jagged lozenges (est), with the shadow tone at the tips and the underside.
29. **Manga screentone.** Clip Studio 6139: shadows are often placed on the side the character isn't facing. MediBang skin article: use fine, high-line-count tones on skin so they don't fight the line. One Clip Studio example uses 40% at 55 LPI. I found no standard percentages. Code: three tones of halftone dots at about 10%, 30% and 50% (est), with dot pitch at or above 3 px at output size (est). Use the lightest for skin, darker for clothes and hair, and solid black for black hair.
30. **Pixel outlines.** Lospec:
    - The base line is 1 px wide.
    - Diagonals connect only at corners, using equal segment lengths; curves shrink their segments gradually.
    - Corner pixels may break the rule to make a point.
    - Outline only the exterior and add interior lines only where contrast fails.
    - Leave no outline where the figure contacts the ground or a held object.
    - The outline is "darker than both the object AND the background".
    - Selout: a dark outline where the sprite is dark, lighter where it is light. The itch.io tutorial says "one shade lower" than the bordering pixel.
    - Interior lines use each section's one-darker shade.
    - Black outlines are allowed for style or for high contrast.

    Code: `outline_px = darker(neighbor_fill, 1 step)`, clamped darker than the backdrop; skip outline pixels that touch the ground or a held prop.
31. **Children's-book flat style.** Snippets (Hokkanen; Reedsy): simpler lines and basic shapes than games or animation; flat colour with "almost no shadows". Code: `shading_tones = 0 to 1`, `outline = none or colored`; interior detail limited to the eyes, mouth and one clothing seam (est).

## D. Clothing and hair simplification

32. **Hair is a few big clumps that follow the mass, with few strands.** XP-Pen and Clip Studio snippets: divide hair into large blocks, then clumps that follow each block's flow, wider clumps for the mass, "only a few stray hairs". Shorter hair means fewer clumps. Clumps cast shadow on one another. Chibi hair is drawn in "lumps" (Clip Studio 4863). Code: hair = a silhouette blob plus N tapered clump wedges along its flow field. N by style (est): pixel 16 px gives 0 (blob), chibi 3 to 5, anime 7 to 12, realistic 20 or more hatch strokes.
33. **Cloth: action flare and gravity.** Marvel Way flares the tunic even at rest. Blair's Goofy wears "droopy pants... low, loose". Code: give each garment a `flare` (heroic and anime 0.3, goofy -0.2 for droop, est) and fold count by style (est): realistic 6 to 10, comic 3 to 5 with blacks spotted, anime 2 to 4 as cel shadow shapes, chibi and children's-book 0 to 1, pixel 0.
34. **Drop anatomy detail by style.** Clip Studio 4863: chibis omit the nose, some or all fingers, the neck, abs and breasts, and teeth; ear ridges are optional. Slynyrd 49: small sprites omit facial features. Marvel Way: women are drawn without emphasised muscles, men angular. Code: each style keeps a `keep` set, for example `chibi.keep = {eyes, mouth, hair_lumps}`, `comic_male.keep |= {pecs, abs, deltoid_lines}`.

## E. Style parameter table

Units:
- `heads`: total height in head heights.
- `sh_w`: shoulder width in head heights (H).
- `eye_h`: eye height as a fraction of head height.
- `eye_y`: eye-line position from the crown, as a fraction of the head.
- `taper`: distal/proximal limb radius.
- `hand` and `foot`: size relative to realistic.
- `line`: outline width as a fraction of head height; `in/out` is the interior/outer weight ratio.
- `tones`: number of shading levels including the base.
- `detail` runs 0 to 3.

Values with a source are tagged; everything else is my estimate ("e").

| style | heads | sh_w | eye_h | eye_y | taper | hand | foot | line | in/out | tones | detail |
|---|---|---|---|---|---|---|---|---|---|---|---|
| realistic | 7.5 (Hogarth/makingcomics) | 2.3 (Loomis 2⅓H) - 2.9 (makingcomics "under 3") | 0.06e | 0.5 (Slynyrd 17) | 0.55e | 1.0 | 1.0 | 0.02e | 0.6e | 4-5 (Loomis plan) | 3 |
| heroic comic | 8.75 (Hogarth, Marvel) | 3.0e (Marvel: "good and wide") | 0.05e | 0.5 | 0.5e | 1.0 (0.75H, Hogarth) | 1.0 (1.33H) | 0.03e | 0.5e | 2+black (Marvel spot) | 2 |
| fashion | 9.5 (Adobe 9-10; Dummies 11) | 2.2e | 0.06e | 0.5 | 0.45e | 0.9e | 0.9e | 0.015e | 0.5e | 2e | 1 |
| anime shounen | 6.5-7 (blog) | 2.0e | 0.12e | 0.55e | 0.55e | 1.0 | 1.0 | 0.02e | 0.6e | 2-3 (MediBang/CSP) | 2 |
| anime shoujo | 7-8 (blog) | 1.1e (CSP 1722: "1.5 heads width", read as head widths) | 0.16e | 0.55e | 0.45e | 0.85e | 0.8e | 0.015e | 0.5e | 2-3 | 2 |
| seinen | 7.5-8.5 (blog) | 2.4e | 0.08e | 0.5 | 0.55e | 1.0 | 1.0 | 0.02e | 0.7e | 3-4e | 3 |
| chibi | 2-3 (CSP 4863) | 1.0e (no shoulders) | 0.25e | 0.6e ("low") | 0.8e | 0.6e (fingers dropped) | 0.7e | 0.04e | 0.5e | 2 | 0-1 |
| cartoon cute (Blair) | 3 (Blair bear) | 1.2e | 0.2e | 0.6e ("low") | 0.6 ("taper to tiny fingers") | 0.6e | 0.6 ("small feet") | 0.035e | 0.6e | 1-2e | 1 |
| cartoon goofy (Blair) | 6e | 1.6e (stooped) | 0.1e | 0.5e | 0.4e | 1.5 ("big hands") | 1.8 ("enormous") | 0.03e | 0.6e | 1-2e | 1 |
| cartoon brute (Blair) | 5-6 (Blair) | 3.5e (barrel) | 0.06e ("close-set") | 0.45e | 0.8e | 1.4 ("big hands") | 1.1e | 0.035e | 0.6e | 1-2e | 1 |
| Pixar-like 3D | 4-6e (no primary) | 1.8e | 0.15e | 0.55e (tutorial: eyes lower) | 0.6e | 1.1e | 1.0e | none (3D) | n/a | smooth+rim | 2 |
| children's book | 4-5e (Blair heroine 5H) | 1.5e | 0.1e (dot eyes) | 0.55e | 0.7e | 0.7e | 0.8e | 0-0.02e (or none) | 1.0 (uniform) | 1-2 ("almost no shadows") | 0-1 |
| pixel 16 px | 2-2.5 (Slynyrd 22: head 1/3-1/2) | 1.0e | 2 px rows e | 0.6e | 1.0 (1 px limbs) | mitten | 1-2 px | 1 px | selout (Lospec) | 2-3e | 0 |
| pixel 32 px | 3-3.5e (head 1/3, Screwloose) | 1.3e | 2-3 px e | 0.55e | 1.0 | mitten | 2-3 px | 1 px | selout | 3e | 1 |
| pixel 48 px | 4-5e | 1.8e | 2-3 px e | 0.5e | 0.8e | 4 px e | 4 px e | 1 px | selout | 3-4e | 1 |
| pixel 64-96 px | 6 (Slynyrd 6H = 78 px) - 8 (8H = 96 px) | 2.4e | 3 px e | 0.5 | 0.6e | 0.9e | 0.9e | 1 px | selout | 4e | 2 |

Implementation sketch:

```python
STYLE = {...}  # rows above
def apply_style(rig, s, push=1.0):
    real = STYLE['realistic']
    p = {k: real[k] + push * (s[k] - real[k]) for k in NUMERIC}   # rule 16
    rig.head_h = rig.height / p['heads']
    ...
```

Retune by scaling the bone lengths from the table's landmark fractions (rules 2, 5 and 8), not by scaling the head alone.

## Top 10 by visible impact at 40-150 px tall

1. **Heads-tall per style, plus the pixel-size ramp** (rules 1, 2, 5 to 8 and 12). This is the single biggest readable signal: a 3H, a 7.5H and a 9.5H figure are different styles at any size.
2. **Head and eye size, and eye height, together** (rules 9, 13 and the table's eye columns). Big, low, wide-set eyes read as cute or anime even in silhouette-scale renders. Stay inside the style's range (rule 13).
3. **Outline policy:** weight, in/out ratio, light-side thinning, selout for pixel (rules 21, 23, 24 and 30). At 40 to 150 px the line is a large share of the pixels.
4. **Tone count and cel step** (rules 22, 25 and 31): 2 hard tones for anime, spotted black for comic, 0 to 1 for children's book.
5. **Shape language on torso, jaw and hands** (rules 14 and 15): circle, square or wedge primitives and corner radius.
6. **Shoulder-to-hip ratio and neck length per type** (rules 2, 3, 7, 9 to 11): no shoulders and no neck for chibi or cute; wide-and-narrow for heroic; a long neck for fashion and goofy.
7. **Hand and foot scale and finger count** (rules 10, 11 and 20): enormous for goofy, tiny for cute, a mitten below 32 px.
8. **Anime cast-shadow shapes** (rule 26): the hair fringe band, chin crescent and bust band are the most "anime" marks after the eyes.
9. **Hair as N clumps by style** (rule 32): blob, then lumps, then clumps, then strands.
10. **The push scalar with cloth flare** (rules 16 and 33): one knob interpolates from realistic to the style, plus flare, so even idle figures look designed rather than measured.
