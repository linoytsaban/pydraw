<!-- research 20, SCALE lane (2026-12-02). Study files: out/research20/scale/ (sheets, crops, study/ladder.py, study/shorthand.py). -->

# Research 20 - SCALE: drawing people and animals that read at the size they are drawn

## 0. The headline numbers first

The brief assumed people and animals are drawn 30-150 px tall. I measured every figure on a 16 px grid (each value is
within about 8 px; the tables are in section 5). What they show:

- **The 26 base renders (384 px) are mostly hero size.** 20 of the 26 subjects are 110-330 px tall or long, which is row E
  of the glyph table. Only 54 (the fisherman, 45-55 px visible, about 70-75 px if he stood up) and 56 (the pencil child,
  about 125 px with a head about 15 px) are mid size. The director frames the single subject large. So at 384 px the
  user's "anatomy, poses, limbs look wrong" is mostly a row-E construction problem, not a small-size problem. The scale
  rules below still apply at row E through mark size, value separation and interior quiet (rules 4-6).
- **Smaller figures turn up in three places:**
  - the 256 px w16 renders, where people are 60-140 px tall with 12-18 px heads (rows C-D2);
  - secondary figures in two-subject prompts (couple, kids, pigeons, ducks, the fisherman behind a sail);
  - the painted media, where a 45-125 px figure gets no face at all.
- **The size key has to be absolute output pixels, not a fraction of the canvas.** The same prompt lands in row D at
  256 px and row E at 384 px. A seated figure measures about 0.74x its standing height and a kneeling one about 0.7x,
  so rows should use the standing-equivalent height (seated x1.35, kneeling x1.4), with head height as the second key.
  glyphs.lod() already does this for heads.
- **pydraw already has a level-of-detail table, but only for faces and hands** (pydraw/rig/glyphs.py ROWS A-E). Nothing
  sets level of detail for the body: limb widths, limb separation, leg gap, tone count, interior texture, outline, contact
  shadow, pose exaggeration. Animals have none at all.
- **The table is switched off in the painted media.** glyphs.on() returns False while a G-buffer is captured, so every
  watercolour, oil or pencil figure under row E has no eyes and no mouth: 54, 56, 52, and 37 partly.
- **Head enlargement for small figures is off by default** (head_k, knob glyph_heads).

## 1. Top 10 rules that would most improve our people / animals (with the figure size each matters at)

Symbols used throughout:

- **H**: standing-equivalent figure height in output px.
- **L**: quadruped body length in px, chest to rump, without the head, neck and tail.
- **Rows**: A <= 16, B 17-26, C 27-44, D 45-90, D2 91-140, E > 140. These are the existing glyph ROWS, extended to the
  whole body.
- **ΔL**: difference in luma, 0-255.

| # | Rule | Size it matters at | Breaks it now |
|---|------|--------------------|---------------|
| 1 | **One level-of-detail row per figure, chosen from absolute px, driving the whole body.** Feed lod(H, head_h) into limb widths, tone count, outline, hands, feet, neck and construction, not only face glyphs. Animals get the same thing keyed on L. Under the rule "switch symbol, never shrink geometry", any part that would draw under 1 px is dropped or replaced by its row's symbol. | all; most at A-D | all w16 mid figures; the media path has no level of detail at all |
| 2 | **Construction only where it is at least 2 px.** The bean torso, straight-vs-curve limbs, muscle planes, knee and elbow volumes and neck only exist from row D2 (H >= 90). In row D a joint is a single 1 px kink in the limb line. In rows A-C there are no joints: limbs are straight 1 px strokes, and the torso is a block or wedge with its two top corners dropped. Work out the offset in px before drawing a construction rule; if it is under 2, skip the rule. (Confirms wave 16: 0-1 px at 40-100.) | D2, E: real; D: kink only; A-C: none | wave 16 pgest bean (0-1 px); 34 deer (faceted planes chop thin legs) |
| 3 | **The action limbs break the silhouette.** For at least half its length, a limb doing the verb has 1 px or more of background between it and the torso. Below H 40, an arm within about 30 deg of the body merges with it (study sheet, H 16-24). So spread it 35-45 deg, or leave the arm out when it does nothing. From H 10, standing or walking legs keep a 1 px gap of background or shadow. Run the black-fill silhouette test at 1x. | B-D (16-90) | w16_42 (arm and legs fused into one dark column), w16_47, w16_1 (the newspaper hides the body), 54 (arm and rod merge) |
| 4 | **No same-value neighbours.** Arm against torso, near leg against far leg, rider against horse, and one figure against another all need a ΔL of 15-20 or more, roughly one ramp step. Far legs are one step darker at every size. The lit arm is one step lighter than the torso. | all; critical C-E | 35 (four white legs form one wall), 52 (red arm on red torso), w16_47 (couple), w16_48 (dark horse on dark castle), w16_12 (woman inside the chair spindles) |
| 5 | **Figure against ground.** The median ΔL across the figure's border should be at least 25. If it is not, fix it in this order: move the head onto an empty backdrop; a 1 px halo (lighter or darker than the ground, from Hamm); then a selective outline (row C and up); then lighten the background behind the figure. | all; decisive below 90 | 56 (grey hatching on grey), 40_s1, w16_29 (bear), w16_48, w16_12, w16_45 |
| 6 | **Quiet interiors, and marks sized to the feature.** Inside one part, no colour cluster smaller than a quarter of the part's width. Tones per part: 2 at rows A-B, 3 at C-D, 4-5 at E. A coat pattern is at most 2 big patches while L < 96. A media mark (oil dab, hatch spacing, watercolour bloom) is at most 1/3 of the smallest feature it must keep; near a figure, use a smaller brush or no marks at all. | C-E; media at all sizes | w16_0 dog (3-6 px blotches all over), 54 (oil dabs about head size), 56 (uniform hatching erases the child), 34 |
| 7 | **Exaggerate the species marks.** Each species gets 1-3 identity marks, scaled up to at least their minimum px. Below L 24 the head is x1.3-1.4. The marks are listed in section 3.3. | QA-QD (L < 96); also at E when a pose hides them | 42 sheep (no dark face; s1 has no head), w16_29 bear (no head or ears), w16_43 pigeons (no beak or eye), w16_45 (fisherman unreadable) |
| 8 | **Head canon by row.** Heads tall: A 2.5-3, B 3-3.5, C 3.5-4.5, D 4.5-5.5, D2 5.5-6.5, E the age canon. A realistic 7.5-head figure at H 30 has a 4 px head and reads as a stick figure (Slynyrd PB22, pixnote). Turn glyph_heads on and extend it below row D. | A-D | w16_47, w16_44, 54 (12 px heads on 60-85 px bodies) |
| 9 | **Pose exaggeration by size.** Walking stride: feet apart by at least 0.45 of leg length below H 40, 0.35 at E. Lean 5-10 deg into the motion. Held props sit at arm's end, outside the torso. On a walking quadruped the far legs are half a cycle out of phase. The pose has to read in the black silhouette at 1x. | A-D strongest, E still | w16_1 (prop over the torso), 57 (the knight is not on the horse), 33_s0 (forefeet knot together) |
| 10 | **Contact, staging and a minimum subject size.** Every figure gets a contact shadow 1-2 px tall and 1.2-1.6x its width. The head goes in front of open sky or a plain area. **The prompt's subject is never under row C (H 27).** If the layout makes it smaller, reframe, move it forward or scale it up. A painted figure under row E uses the media shorthand: a head dab at least 2.2 px with the hair and skin split, a torso wedge in the garment colour, and two leg strokes. In the study sheet this reads as a person from 12 px. | all; the subject-size floor at A-B | w16_45 (fisherman about 10 px, hidden behind the sail), 54, 56, 52 (no faces in media) |

## 2. The LOD ladder: people

The ladder is keyed on H, the standing-equivalent height. Wherever a cell says "min", the feature is enlarged up to that
size instead of being drawn smaller. Pixel counts are for the 1x output.

| Row | H px | Heads tall | Head (w x h) | Body shapes | Limbs | Hands / feet | Face | Tones per part / outline | Drop | Exaggerate |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 mark | 4-9 | 2-2.5 | 2x2 (hair row + skin row) | a 2 px column of garment colour | legs merged (no gap below H 10); no arms | none; 1 px contact shadow | none | 1 per part; no outline, value contrast only | arms, feet, neck, every detail | head share up to 1/3 to 1/2 of H; a bright garment colour against the ground |
| A | 10-16 | 2.5-3 | 3x3 min | block torso as wide as the head; 2 leg strokes | legs 1 px with a 1 px gap; arms 1 px, only if they do the verb | hand = the arm's last pixel; foot = 1 dark px from H 16 | eye 1x1 tint (glyph row A) | 1-2; no outline (it would take half a limb) | neck, joints, shading, clothing seams | head; stride (0.5+ of leg length); props are 2x bigger than true size |
| B | 17-26 | 3-3.5 | 4-6 | torso block, top corners dropped (round shoulders) | arms 1 px, spread 35-45 deg; legs 1-2 px | hand = 1 skin px; foot = 1-2 px dark | eyes 1x1, 1 px apart; mouth 0-1 | 2 (light side, shadow side); value halo if ΔL < 25 | joints, neck, belt, fingers | head; arm spread; the hair mass as one colour cap (identity) |
| C | 27-44 | 3.5-4.5 | 7-10 | torso as a wedge (shoulders wider than hips by 2 px); hip line | arms 1 px (2 px once H >= 40), legs 2 px; still no joints | 2x2 mitt; foot 2-3 px | glyph row C: 1x2 eyes, 2 px mouth, 1 px brows | 3; selective outline on the shadow side and the bottom only | knees and elbows as volume, neck, folds | hair silhouette, hat, garment value blocks, the prop |
| D | 45-90 | 4.5-5.5 | 10-16 | torso wedge with a waist tuck; neck 1-2 px from H 48; the pelvis as its own block | arms 2 px, legs 2-3 px; a joint is a 1 px kink at 50-55% of the limb | mitten palm plus thumb px; shoe 3-4 px with a toe | glyph row D: 2x2 eyes with a catchlight, 3 px mouth | 3; selective outline plus 1-2 interior lines (the arm in front of the torso) | muscle, fingers, fabric texture | gesture line (lean 5-10 deg); hands at arm's end, outside the torso |
| D2 | 91-140 | 5.5-6.5 | 16-22 | bean torso (rib and pelvis masses) now 2+ px; overlap lines | limbs taper; knee and elbow drawn as volume; straight-vs-curve shows | palm plus a 4-finger mitten; split fingers only when gesturing | glyph row D2 | 3-4 | fabric pattern under 3 px | contrapposto, weight shift |
| E | > 140 | age canon (child 5-6, adult 7-7.5) | > 22 | full construction (wave 17/18 portrait path) | full | built hands | built face (fig2d) | 4-5 | nothing extra | silhouette still first: run the black-fill test |

Notes:
- Arm width at H 16 is 1 px because 2 px "blends with the torso" (pixnote).
- The proportions of the Tuts+ 28 px figure (head 7, torso 9, legs 9 x 2 px with a 1 px gap, arms 1 px "too small to
  shade", no outline) are row C. A row-C figure uses no outline pixels at all, which leaves its few pixels for shape.

## 3. The LOD ladder: four-legged animals (and birds)

### 3.1 The ladder

The ladder is keyed on L, the body length. Shoulder height is about 1.0 L for a horse or deer, about 0.85 L for a dog,
fox or cat, about 0.7 L for a bear, sheep or cow. For birds use body length, beak to tail tip.

| Row | L px | Body | Legs | Head / neck | Hooves / paws | Face | Tones / outline | Drop | Exaggerate |
|---|---|---|---|---|---|---|---|---|---|
| QA | <= 12 | one blob (an ellipse 2.2-2.8 L : 1) | 2 columns (the near pair only), 1 px | head 2x2 placed at the species angle (horse up and forward, cow level, sheep low) | none | none | 1-2; no outline | far legs, ears (except cat and fox), tail detail | head x1.4; the identity mark (white tail tip, antlers, dark sheep face) |
| QB | 13-24 | blob with the belly line a step darker | 4 legs, 1 px: the near pair in body colour, the far pair 1 step darker and offset by the gait | horse: a neck stroke 0.5-0.6 of body depth wide; ear 1 px | 1 dark px cap from L 16 | eye 1 px only from L 20 | 2 | joints, muzzle shape | head x1.3; mane / tail as dark strokes; antlers 2-3 branches |
| QC | 25-48 | bean (chest deeper than the flank) | 1-2 px, with a 1 px hock or knee kink at 55% of the leg; legs sit under the body, not splayed out (PixelJoint critique) | head shape (wedge for a horse, round plus muzzle for a dog); ears 2-3 px | 1-2 px dark cap | eye 1 px dark, nose 1 px | 3; selective outline at the bottom and the shadow side | muscle, fur texture | head x1.15; tail pose (up = alert dog or fox, down = horse) |
| QD | 49-96 | bean plus shoulder and hip masses | 2-3 px tapering to 1-2 px below the hock; the hock bulge reads | jaw line, cheek; ear with an inner tone | hoof 2 px shaped; paw toe split from 4 px wide (glyphs.paw) | eye 2x1 with a catchlight; nostril | 3-4 | fur strands under 3 px; spot patterns over 2 | coat pattern as 1-2 big patches |
| QE | > 96 | full construction (wave 16 creature rig / anatomy) | full | full | full | full | 4-5 | - | identity marks still visible from the pose (the bear's hump and ears, the sheep's face) |

### 3.2 The rules that apply to every QA-QD animal

- Legs are at least 1 px and never thinner than they would be at the next row up, so they never vanish.
- Leg length is kept true. The leg-to-body ratio is a species identity (deer and horse long, bear and sheep short), so it is
  never shrunk the way heads are enlarged.
- The pair of legs on the far side is always one value step darker than the near pair.

### 3.3 Identity marks (rule 7, from memory and the w16 / base failures)

Each species keeps its marks at every row. Below QD, scale each mark up to at least the px given.

| Species | Marks (minimum px) |
|---|---|
| horse | long neck at 40-50 deg; long wedge head (0.38 L); dark mane and tail (1 px stroke) |
| cow | boxy body (corner radius small); 1-2 big patches; short horns or ears 1-2 px |
| sheep | white cloud body; DARK face and legs (the face 1.5-2x the true size, below QC) |
| deer | thin long legs; antlers 2-4 branch px; light rump and tail |
| fox | tail at least 0.5 L with a white tip px; ears 2 px tall; black socks |
| dog | muzzle; ear (flop or point); tail up |
| cat | 2 triangle ears; a tail curved up or round the feet |
| bear | shoulder hump; short legs; 2 round ears 1-2 px; head low |
| owl | ear tufts; 2 big pale eye discs (at least 3 px each) |
| duck | boat shape; head bump; a 1 px beak in a contrasting colour |
| pigeon | small head bump; a 1 px beak and eye; dark tail bar |

## 4. The full rule list by topic

Every rule below says where it comes from, what code would do, how to measure it, and the size it matters at. "Memory"
means I could not verify it on a fetched page.

### 4.1 Size and proportion

- **S1 Absolute-px level of detail.** Source: pixnote head ratios per canvas size (8: 1-1.5 heads; 16: 2-3; 24: 2.5-3.5;
  32: 3-4; 48+: 4-6) and Slynyrd PB22 ("the smaller the sprite the more condensed and abstracted the proportions";
  realistic proportions "will result in a stick figure").
  - Code: row = lod(H_eq, head_h), where H_eq = bbox height x {stand 1, sit 1.35, kneel 1.4, lie: use L}.
  - Measure: the owner bbox from cv.ids.
  - Size: all.
- **S2 The head size never goes below 2 / 3 / 4 px** (H < 10 / 10-19 / 20+), so that the hair row and the skin row both
  exist.
  - Code: head_h = max(min_px, H / heads(row)).
  - Measure: the head part bbox.
  - Size: A-C.
- **S3 Heads-tall table by row** (section 2). Sources: pixnote, Slynyrd PB17 (6 heads is "a touch on the small cute side"
  for pixel art, 8 is too tall) and the Tuts+ 28 px figure (head 1/4 of height).
  - Code: extend head_k's points down to (16, 3.0), (26, 3.5), (44, 4.2) behind a knob, with the age canon above row D2.
- **S4 Leg length stays true; heads and props get enlarged.** Small figures read by stance and by the prop they hold.
  - Code: when a prop is held at H < 45, scale the prop x1.5-2 (the kite and newspaper are already big; a fishing rod or
    a book are not).
  - Source: Slynyrd PB47 (keep "basic readability" traits, for example "shoulder pads and flaming red hair") and the
    Wyv-and-Keep "overemphasizing" tip (a search snippet; the moddb page was a 403).
- **S5 Age and sex by overall height and silhouette, not by facial detail, below row D.** Source: Slynyrd PB22 (a height
  system for male / female / young / old). Code: a child's H is 0.6-0.75 of an adult's in the same plane; the old are
  bent forward 5-10 deg.

### 4.2 Construction per scale (rule 2 expanded)

- **C1 Compute every construction offset in px before applying it.** If it is under 2 px, skip it, or use the 1 px
  symbol for that row.
  - The offsets: bean pinch, rib-pelvis tilt, limb curve sag, knee bulge, calf curve, shoulder slope.
  - Measure: log the offset per rule per figure (a trace line); a sweep tells which rules are dead at which H.
- **C2 Joint symbol by row.** A-C: none (straight strokes). D: a 1 px kink at 50-55% of the limb, the knee forward and the
  elbow back. D2+: volume.
  - Source: Tuts+ 28 px (straight 2 px legs) and my study sheet.
  - Breaks: in 34 the planes cut the deer's thin legs into facets.
- **C3 Shoulders: drop the 2 corner pixels from row B.** Source: Tuts+ ("those missing pixels do give a more rounded -
  and thus more natural - look").
- **C4 Neck: none below H 48 (the head sits on the shoulders).** 1 px from 48, 2 px from 90, then the neck is 1/2 to 2/3 of
  the head width (Slynyrd PB17).

### 4.3 Silhouette and separation (rules 3-5)

- **R1 The black-fill test at 1x.** Sources: pixnote ("recognizable when filled solid black"), Kodeco (silhouette before
  lineart), and the crowd tips (a "tangle of limbs" means the pose needs work).
  - Code and measure: take the figure mask from cv.ids and skeletonize it with numpy thinning. The skeleton needs at
    least 5 endpoints (head, 2 hands, 2 feet) for a standing figure doing a verb with its arms at H >= 16, and at least 3
    endpoints (head and 2 feet) when the arms are dropped.
- **R2 Gap rule.** On the 1x mask, an action arm has at least 50% of its length with a background pixel between it and
  the torso.
  - Measure: per arm pixel, check for a non-owner pixel within 1 px toward the torso.
- **R3 Value-step rule** between adjacent own parts: ΔL >= 15-20, roughly one ramp step.
  - Measure: the luma difference along the arm/torso and near-leg/far-leg borders, using the cv.part labels.
  - Source: Hamm item 6 ("heavy shadow on figure") and the pixel-art practice of sel-out (pixnote).
- **R4 Figure-ground rule.** Measure the median ΔL between the figure's border pixels and the background pixels just
  outside. If it is under 25, fix in this order:
  1. Empty backdrop behind the head (Hamm 1).
  2. A 1 px halo (Hamm 2; demo in study/shorthand_sheet.png).
  3. Lighten or darken the background behind the figure (Hamm 3).
  4. A selective dark outline on the shadow side (row C+).
  5. Line weight: thick figure contours and thin background lines, for ink and comic (Hamm 4).

  Painters do the same thing: "a touch of white to heads and shoulders, especially for silhouettes against light"
  (OutdoorPainter).

### 4.4 Interior, tone and marks (rule 6)

- **T1 Tone count per part by row: 1-2 / 2 / 3 / 3 / 3-4 / 4-5.** Source: pixnote ("2-3 colors per part", 6-12 per
  character); Tuts+ (arms "too small to shade").
  - Measure: the number of distinct colours per part on the 1x output, after quantizing at ΔE 3.
- **T2 No clusters under part_width / 4 inside a part.**
  - Measure: connected components of each colour inside a part mask; report the share of pixels in components of 3 px or
    fewer. w16_0's dog fails visibly.
- **T3 Media mark size at most 1/3 of the smallest kept feature.** In oil, an eye or a 10 px head cannot survive a 4 px
  dab.
  - Code: the paint/ink stroke size near a figure owner is min(global, head_h / 3), or the figure region is painted after
    the ground with its own fine marks. Painters "paint figures with the same handling" (Artists & Illustrators snippet),
    so the handling stays the same and only the brush size changes.
  - Source: OutdoorPainter (the head and shoulders carry the figure; legs are "a couple of quick drybrush strokes").
- **T4 Media shorthand under row E.** Draw the head dab (a hair cap plus a skin dab), a torso wedge in the garment colour,
  and 2 leg strokes in a darker value. Arms appear only when they do the verb. No face below row C; at C and D in media,
  2 dark eye dabs.
  - The glyph restamp is off in media, so media needs its own symbols.
  - Sources: the Corot-style distant group "rendered with a few strokes of gray, pink, brown, and white" (NGA, a search
    snippet) and OutdoorPainter.
  - Study: shorthand_sheet.png reads as a standing or walking person from H 12.

### 4.5 Pose and exaggeration (rule 9)

- **P1 Stride and lean.** The stride (foot spread over leg length) is 0.5 at A-B, 0.45 at C, 0.4 at D, 0.35 at E. The
  lean into the motion is 5-10 deg. This is from memory (animation practice), plus the SLYNYRD PB47 rule of at least
  1 px of motion per frame, applied to stills as "a pose change must move at least 1-2 px at 1x or it does not exist".
  - Measure: the foot x spread from rig landmarks.
- **P2 A held prop sits outside the torso silhouette**, at arm's end, by at least 1 px. Breaks: w16_1, whose newspaper
  covers the whole torso and hides both hands.
- **P3 Quadruped gait.** The back leg is half a step ahead of the front leg, and the pairs are not mirror images (Tuts+
  four-legged walk, a search snippet). The legs' centres sit under the body (PixelJoint horse critique, a search
  snippet).
- **P4 Interaction distance.** Two figures that interact overlap by at most 1/4 of their width, or are separated by a
  value step (R3). Breaks: w16_47, where the seated couple merge into one blob.

### 4.6 Staging (rule 10)

- **G1 Contact shadow at every size**, 1-2 px tall and 1.2-1.6x the figure's width. Source: Slynyrd PB47 (drop shadows as
  a separate layer).
- **G2 The subject size floor.** The prompt's subject is at least row C. Under 27 px, the director reframes, or moves the
  subject in front of occluders. Breaks: w16_45.
- **G3 Crowd and second figures.** Detail goes front-most; looser back figures read as distant; the group reads as one
  shape; vary heights. Source: Clancy's crowd tips (a search snippet).
- **G4 Scene-scale relations.** Props and places are scaled against the figure ("no taller than the doorway",
  OutdoorPainter). Breaks: in 38 the river is a puddle under the bear.

## 5. Measurement recipes (all CPU, all from data pydraw already writes)

1. **Heights.**
   - Per owner id in cv.ids: bbox h, w. H_eq = h x pose factor (stand 1, sit 1.35, kneel 1.4).
   - L for quadrupeds: the body part bbox width (or rig landmarks chest to rump).
   - The head: the bbox of the head / face part.
   - Then row = glyphs.lod(H_eq, head_h). Print one trace line per figure: "lod <word> H_eq row".
2. **Silhouette endpoints.** Take the owner mask, thin it with numpy (Zhang-Suen) and count the endpoints. Pass: at least
   5 when arms act, at least 3 otherwise (R1).
3. **Arm gap.** Use cv.part ARM vs TOP / COAT. Compute the share of arm pixels that have a non-owner pixel on the torso
   side within 1 px. Pass: 0.5 or more (R2).
4. **Leg gap.** In the bottom 30% of the owner bbox, look for at least one column of non-leg pixels between the two leg
   masses for H >= 10.
5. **Own-part contrast.** Median ΔL along the part boundaries arm/torso, near/far leg and rider/horse. Pass: 15 or more
   (R3, rule 4).
6. **Figure-ground.** Median ΔL across the owner's outer border, 1 px in and 1 px out. Pass: 25 or more, and 15 or more
   on at least 80% of the border (R4, rule 5).
7. **Interior quiet.** Per part: count the colours after quantizing; report the share of pixels in connected components
   of 3 px or fewer. Pass: T1 counts, and a share of 15% or less (rule 6).
8. **Dead construction.** Log each construction offset in px per figure. Over a sweep of H, the fraction of rules applying
   under 2 px gives the cut-off row (C1).
9. **Media mark size.** Compare the stroke radius used near the owner with head_h. Pass: 1/3 or less (T3).

My H and L numbers below were read by eye on a 16 px grid (sheets: out/research20/scale/g_*.png), each within about
8 px. Recipe 1 would make them exact.

## 6. Per-render diagnosis

### 6.1 Base renders, 384 px

For each prompt, both seeds have about the same size unless noted.

| File | Subject | Measured | Row | What it does wrong for its row |
|---|---|---|---|---|
| 33_s0/1 | fox walking | L ~170 (bbox with tail ~360), H ~150 | QE | Reads well. The forefeet knot or cross in s0 (P3). The body is a tube with no chest-to-flank change (C1 at E). Snow flakes sit on top of the body. |
| 34_s0/1 | deer, oil | L ~150, H ~200 incl. antlers | QE | Oil planes cut the thin legs into facets that read as armour plates (T3, C2). Same value from belly to legs (R3). The neck-head joint is pieced together. |
| 35_s0/1 | white horse grazing | L ~200 | QE | All four legs and the body are the same white, so the near and far legs form one wall (rule 4). The neck is very thick. The head goes into the ground with no muzzle or eye read. |
| 36_s0/1 | owl | H ~130 | QE (bird) | Reads. The eye discs carry it (rule 7 met). The talons are not wrapped on the branch (minor). |
| 37_s0/1 | cat, watercolour | H ~120 | E (head about 50) | A toy-like cat with a fox read: the ears are too big and the ears and face read as a fox. The media path gives no face symbols. The window frame merges with the back. |
| 38_s0/1 | bear in river | L ~330, cropped | QE | The river is a small blue blob under the bear (G4). The head is about 1/6 of L and fine. |
| 39_s0/1 | heron, sumi-e | H ~230 | QE | The body ring is an outline with no ink mass. The legs are one stroke (good). The feet are missing. Scale is fine. |
| 40_s0/1 | dog lying by fire | L ~190 | QE | s1: a dark dog in a dark room, figure-ground ΔL under 25 (rule 5). s0 reads moderately. |
| 41_s0/1 | two ducks, ink | L ~150 each | QE | Reads as decoys. The hatching is uniform. Fine for scale. |
| 42_s0/1 | sheep, linocut | L ~200 | QE | There is no dark face. In s1 there is no head at all: a cloud on 2 posts (rule 7). Only 2 legs show. |
| 43-50 | portraits | head 150-250 | E | Out of this lane's scope; head row E, the fig2d path. |
| 51_s0/1 | woman + dog, sunset | woman H ~225; dog L ~185 | E / QE | The dog's interior is blotched, 3-6 px clusters over the whole coat (rule 6). Otherwise the size is fine. |
| 52_s0/1 | old man on bench, watercolour | seated ~110, H_eq ~150; head ~22 | E (head D2/E) | The red arm sits on the red torso (rule 4). Faint face (media path, no glyphs). The bench slats run through the back read (s1). |
| 53_s0/1 | girl flying kite | H > 160, feet cropped | E | The feet are cut by the frame edge (staging). Scale is fine. |
| 54_s0/1 | fisherman in boat, oil | visible 45-55, H_eq ~70-75; head 10-12 | D (head C) | The worst scale case at 384. Oil dabs are about head size, so the head is a red-brown smear with no eyes (T3, T4). The arm and rod merge (rule 3). The figure is grey-green on grey water (rule 5). |
| 55_s0/1 | farmer + cow | farmer H ~180; cow L 200-240 | E / QE | Good size. The cow's patches are fine. The farmer's arm overlaps the cow with no value step at the lead rope (rule 4). |
| 56_s0/1 | child reading under tree, pencil | H ~125; head ~15 | D2 | The child is a grey hatched shape on grey hatching: no face, ΔL about 0 (rules 5, 6). The tree is a giant hand of drippy columns (not scale; a tree-drawer bug). |
| 57_s0/1 | knight on horse, comic | knight H 110-125; horse L ~170 | D2 / QE | The knight stands beside the horse, not on it (P2 / relations). The comic outline is uniform, with no thick-figure / thin-background split (R4 item 5). |
| 58_s0/1 | woman painting at easel | H 180-205 | E | Size fine. The easel's canvas covers the near arm; the hand-to-brush contact does not read. |

### 6.2 w16 renders, 256 px

H at 256 px, with the 384 px equivalent (x1.5) in brackets.

| File | Subject | Measured | Row | Wrong for its row |
|---|---|---|---|---|
| w16_0 | girl walking dog | girl ~95 (142), head ~15; dog L ~95 | D2 / QD | The dog's coat is noise: orange, grey and brown 3-6 px blotches with no coat plan (rule 6, at most 2 patches at QD). The girl reads; the hand-leash contact is good. |
| w16_1 | old man reading newspaper | seated ~85, H_eq ~115; head ~13 | D2 (head C) | The newspaper covers the torso and both hands (P2); it reads as a paper with legs. No eye read. |
| w16_2 | horse galloping | L ~150 | QE | Reads. The far legs are almost the same value (rule 4). |
| w16_3 | chef | ~215 | E | Fine size. |
| w16_4 | cat on windowsill | L ~50, H ~75 | QD | Grey-brown cat on a grey-blue window: low ΔL (rule 5). The tail and ears read. |
| w16_5 | mother hugging child | ~135 kneeling | E | Overlap of the two figures with no value step (rule 4). The child's face is lost in the mother's body. |
| w16_6 | knight before castle | ~110 | D2 | The grey armour sits on a grey castle (rule 5). The blue tabard saves it. |
| w16_9 | woman, green dress | ~220 | E | Fine. |
| w16_10 | girl with sunflower | ~135 | D2 | The arms read. The legs are fused into one dark column (rule 3 leg gap). |
| w16_11 | knight standing | ~170 | E | Fine. |
| w16_12 | old woman knitting, rocking chair | seated ~95, H_eq ~128; head ~12 | D2 (head C) | The figure is lost inside the chair spindles, both orange-brown (rules 4-5). No face read. |
| w16_13 | boy, yellow raincoat | ~140, feet cropped | D2 | Reads (a strong value block). |
| w16_14 | wizard | ~220 | E | Fine. |
| w16_22 | fox sitting | H ~140 | QE | Plush, too much head (a chibi head at QE; rule 8 reversed). |
| w16_23 | horse grazing | L ~150 | QE | The near and far legs merge (rule 4). |
| w16_24 | owl | ~120 | QE | Reads; dark on dark, saved by the eyes. |
| w16_25 | deer, misty forest | L ~90, H ~145 | QD | Reads. The legs are 2 px and fine. |
| w16_26 | ginger cat sleeping | L ~70 | QD | Drawn standing, not sleeping (pose). Reads as a dog-cat. |
| w16_27 | retriever running | L ~200 | QE | Reads. The legs are stretched, but the far legs merge. |
| w16_28 | ducks swimming | L 50-70 | QD | Reads well: green head, bill and boat shape (rule 7 met). This is a positive reference. |
| w16_29 | bear catching fish | L ~180 | QE | A brown lump on navy: there is no head or ears, so it fails identity (rule 7). The rim outline does not help the head. |
| w16_42 | girl reading under tree | ~110; head ~16 | D2 | The arm, book and torso are fused and the legs are one column (rule 3). |
| w16_43 | old man feeding pigeons | man ~135; pigeons L 20-30 | D2 / QB-QC | The pigeons are blue-grey blobs with no beak or eye px (rule 7); the head bumps are OK. The man's arm merges with the torso. |
| w16_44 | children, sandcastle | kneeling ~85, H_eq ~120; heads ~16 | D2 | The kneeling poses read well. The right child's face is a red smear (an oversized mouth); the shirt shading is noisy (rule 6). |
| w16_45 | fisherman in small boat | about 10 px visible, behind the sail | A | The subject is under the floor and hidden (G2, rule 10). It should be reframed to at least row C, in front of the sail. |
| w16_46 | farmer + cow | farmer ~135; cow L ~130 | D2 / QE | Reads. The cow's patches are big (good). The farmer's arm merges with the dark coat. |
| w16_47 | picnic couple | seated ~60, H_eq ~80; heads ~12 | D (head C) | Two figures merge into one blob with no value step (P4, rule 4). Faces are blank or dark. Arms do not exist. The worst mid-size people case. |
| w16_48 | knight riding to castle | rider ~100; horse L ~90 | D2 / QD | A dark horse on a dark castle at night (rule 5). The rider-horse contact reads. |
| w16_49 | boy flying kite | ~135 | D2 | Reads. The arm to the string is good, and it is the best mid-size person. The legs are close to fused. |
| w16_8 | portrait | head ~120 | E | Out of scope. |

### 6.3 Summary of which row each render is in

- **384 px base:** rows E / QE for 22 of the 26 prompts. D2 for 56 (child) and 57 (knight). D for 54 (fisherman). Seated
  52 is on the D2/E border.
- **256 px w16:** D2 for most people (95-140). D for the seated couple (w16_47). A for the hidden fisherman (w16_45).
  QB-QC for the pigeons, QD for the ducks, cats and deer, and QE for the hero animals.

## 7. Study sheets I made (pure numpy/PIL, study only, not pydraw code)

All are in /home/ubuntu/pydraw/out/research20/scale/.

- **study/ladder_sheet.png** (generator: study/ladder.py). People at H 6-96 and horse / dog-fox at L 8-64, each built by
  the band rules in sections 2-3, at 1x and x3. It also shows a black-silhouette row and a "7.5-head canon box-shrunk"
  row. Findings:
  1. At H 12-24, arms at 15-25 deg merge into the torso in the silhouette, which is why rule 3 sets 35-45 deg or no arm.
  2. A box-shrunk realistic figure is smooth but has a 2-4 px head under H 32. It reads as a person but not as anyone.
  3. The 1 px far-leg darkening makes the 4-leg read from L 12.
- **study/shorthand_sheet.png** (generator: study/shorthand.py). The painterly three-stroke figure (head dab, torso wedge,
  leg pair) at H 8-40 on a noisy painted ground, with and without a 1 px light halo. It reads as a person from H 12.
  The halo helps at H 8-16 and is unnecessary at 24 and up when the garment contrasts.
- **Measurement sheets:**
  - g_fig*.png, g_ani*.png (base renders, 16 / 32 px grid);
  - g_w16*.png (w16 renders, 16 px grid);
  - crops/*.png (3-4x zooms of the diagnosed figures).

## 8. Sources

- pixnote, "How to Draw Pixel Art Characters": https://pixnote.net/en/learn/character
  - Fetched: head ratio per canvas size, eye sizes, 1 px arms at 16, silhouette tests, colours per part, no pure black.
- Slynyrd Pixelblog 22, top-down character sprites: https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites
  - Fetched: the head is 1/3 to 1/2 of a small sprite; realistic proportions give a stick figure; a height system for
    body types.
- Slynyrd Pixelblog 17, human anatomy: https://www.slynyrd.com/blog/2019/5/21/pixelblog-17-human-anatomy
  - Fetched: 8 heads is too tall for pixel art, 6 is "small cute"; face thirds; the neck is 1/2 to 2/3 of a head.
- Slynyrd Pixelblog 47, tiny pixels: https://www.slynyrd.com/blog/2023/11/26/pixelblog-47-tiny-pixels
  - Fetched: 8x8 tiles; keep the traits that carry readability; at least 1 px of motion; separate drop-shadow layer.
- Tuts+, "How to Make Pixel Characters": https://design.tutsplus.com/tutorials/how-to-make-pixel-characters--cms-26263
  - Fetched: the 28 px figure (head 7, torso 9, legs 9 x 2 px with a 1 px gap, arms 1 px unshaded, no outline, dropped
    shoulder corners, eyes 15% darker than skin).
- Jesse Hamm, Carousel 026, figure-ground: https://www.comic-con.org/toucan/carousel-026-figure-ground/
  - Fetched: nine separation methods (empty backdrop, halo, lighter background, line weight, dark backing, spotted blacks,
    greytones, simpler background, framing hair or hat).
- OutdoorPainter, "6 Tips for Painting People in a Landscape": https://www.outdoorpainter.com/tips-painting-figures-landscape/
  - Fetched: the head and shoulders carry distant figures; legs are "a couple of quick drybrush strokes"; distant figures
    get lighter values; a touch of white on the head and shoulders against the light; the doorway scale check.
- From search snippets only (the pages were not opened or returned 403):
  - Artists & Illustrators on loose small figures (issuu);
  - National Gallery of Art, the Corot-style "few strokes" group;
  - Clancy's crowd tips (goodreads);
  - the moddb "Through the Magnifying Glass" overemphasizing tip (403);
  - the PixelJoint horse critique (legs under the body, thin tops);
  - the Tuts+ four-legged walk (the back leg half a step ahead);
  - Kodeco (silhouette before lineart).
- Not reached: Pedro Medeiros / saint11 (saint11.org has moved; no silhouette page found), Brandon James Greer (no fetch
  attempted; his small-sprite teaching is known to me only from memory), Lospec tutorials (not fetched).
- From memory: the species identity marks table (3.3), the stride and lean numbers (P1) and the pose-factor multipliers
  (1.35 seated, 1.4 kneeling, from canon thigh and shin shares).
- Internal: docs/research16/hands_faces_pixel.md (the face and hand level-of-detail rows); pydraw/rig/glyphs.py (ROWS,
  lod, head_k, on()); NOTES.md wave 16 (pgest bean 0-1 px).
