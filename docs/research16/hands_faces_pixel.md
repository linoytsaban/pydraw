<!-- wave 16 research (web, 2026-11-30): rules from how-to-draw guides, each with its source. Pure code only. -->

## pydraw research: codeable rules for drawing faces, hands and small figures

**What I read and what I couldn't.** Every rule below comes from a page I fetched and read, except where I say otherwise.
- **Pages I could not fetch:** Saint11's tutorials (saint11.org now redirects to saint11.art), Derek Yu's tutorial, Pixel Logic, and the Preston Blair PDF (over 10 MB). Moddb "Through the Magnifying Glass", "Eight Ways to Improve Your Pixel Art Characters" and PetaPixel all returned 403.
- **Search snippets only:** McCloud's books and the Proko hands-from-imagination lesson. Rules from them are marked "(snippet)".
- **Where measured numbers do exist:** None of the hand-drawing sources give pixel-level hand rules. The best measured source for faces is a CMU study of how people recognise cartoon emotions.

### 1. Level-of-detail table (figure height in px → how to render)

This combines pixnote, Slynyrd PB22, Clip Studio's chibi guide and the Tuts+ 28 px tutorial. Your 30–120 px figures fall in rows C–E.

| Row | Figure height | Heads tall | Eye | Mouth | Arm / hand | Outline |
|---|---|---|---|---|---|---|
| A | 8–16 px | 1–3 (head 1/3 to 1/2 of the sprite) | 1×1 px, colour only | 0–1 px | arm 1 px wide; hand = end pixel | dark tinted, may be unclosed |
| B | 16–24 px | 2–3.5 | 1×2 or 2×1 | 1–2 px | 1 px arm, 1 px mitt in a skin tone | dark tinted |
| C | ~28–40 px | 3–4 | 2×2, 1 px gap between eyes | 1–2 px | 1–2 px arm; 2×2 mitt, no fingers | selective outline (sel-out) |
| D | ~48–64 px | 4–6 | 2×2 with a 1 px highlight + pupil | 2–4 px | mitten: palm block + separate thumb pixel | sel-out plus interior lines |
| E | 96–128 px | 6 (Slynyrd's "doll-like" model) | 3×3+ with pupil, iris and lid | shaped | box palm + 4-finger mitten; split fingers only when gesturing | full sel-out with AA inside |

Sources and notes for the table:
- **https://pixnote.net/en/learn/character**
  - Head ratio by size: 8×8 → 1–1.5 heads, 16×16 → 2–3, 24×24 → 2.5–3.5, 32×32 → 3–4, 48+ → 4–6.
  - Eye size: 1×1 at 8–16 px, 1×2 at 16 px, 2×2 with a 1-dot highlight at 32 px, 3×3+ at 48+ px.
  - Arms at 16 px are 1 px wide, because 2 px "blends with the torso".
  - "Normal" face is 2×2 eyes and a 1–2 px mouth.
  - Avoid pure black outlines; use a dark tint such as #2d3436.
  - Use 2–3 colours per part and 6–12 colours per character.
  - Moving an eye by 1 px "dramatically changes the impression".
- **https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites** – At small sizes the head takes 1/3 to 1/2 of the sprite. Realistic proportions at that scale give a stick figure, so exaggerate. Age and sex are shown mostly by overall height.
- **https://www.slynyrd.com/blog/2019/5/21/pixelblog-17-human-anatomy** – An 8-head figure is "less suited to pixel art"; a 6-head figure is "a touch on the small cute side".
- **https://design.tutsplus.com/tutorials/how-to-make-pixel-characters--cms-26263**
  - In a 28 px figure the head is 7 px (1/4) and as wide as the torso.
  - Eyes are a colour about 15% darker than the skin, not black.
  - Arms are 1 extra px on each side of the torso and are "too small to shade".
  - Legs are 2 px wide with a 1 px gap.
  - Shoulders drop their corner pixels so they look rounded.
- **Code sketch:** `lod = table[bisect(heights, fig_h)]` drives `head_h = fig_h / heads`, `eye = lod.eye_wh`, `hand = lod.hand_glyph`. Never draw a feature smaller than its row allows; switch to the next glyph instead.

### 2. Face placement on the grid

- **Adult face (Slynyrd PB17)**
  - Rule: eyes halfway between the top of the head and the chin. Hairline to chin splits into equal thirds. Nose bottom is halfway between eyes and chin. Mouth sits 1/3–1/2 of the way from nose to chin. Gap between the eyes = one eye width. Mouth width = distance between the pupils. Neck is 1/2–2/3 of the head width.
  - Code: `eye_y = top + 0.5*H`, `nose_y = eye_y + 0.5*(chin - eye_y)`, `mouth_y = nose_y + 0.4*(chin - nose_y)`. Round to integer pixels, then mirror the left half to the right so the face is exactly symmetric.
- **Loomis construction (https://finearttutorials.com/guide/loomis-method/)**
  - Rule: the head is a ball with a flattened side plane. The brow line crosses the middle of the ball. Hairline is halfway between brow and top of head. One eyeball width between the eyes. Eye sockets are set into the face at about 20–30°. Emphasising the lower lids "can age or tire" the face.
  - Code: build the head as a circle plus a jaw polygon rather than a plain ellipse. Never draw lower-lid lines unless the character is elderly.
- **Chibi (https://tips.clip-studio.com/en-us/articles/4863)**
  - Rule: 2–3 heads tall. Eyes at or below the middle of the head and not far apart. Nose omitted, or a dot or blush instead. Fingers optional; a hand can be a plain circle.
  - Code: for rows A–C, `eye_y = top + 0.55..0.6*H` and no nose pixel.
- **Age variants (https://design.tutsplus.com/tutorials/human-anatomy-fundamentals-drawing-different-ages--cms-21905)**

  | Age | Heads tall | Face cues |
  |---|---|---|
  | Toddler | 5 | Eyebrows about half as dark as an adult's |
  | Child | 5.5–6 | Face takes a smaller share of the head; high brows; short upturned nose; flat shoulders; eyes wider apart with larger irises |
  | Teen | 6.5–7 | – |
  | Adult | 7.5–8 | – |
  | Elderly | slumped, shorter neck, arms hang lower | Jowls; mouth corners turn down; heavy lids; hollow cheeks; lips thinner |

  - Code: an `age` parameter that moves `eye_y` down (child), scales the jaw down, widens the eye gap, and for elderly adds 1 px of lid and turns the mouth corners down. Elderly faces will read as stern unless you give the mouth a positive curve on purpose.

### 3. Expressions (brow + eye + mouth → emotion)

The main source is the CMU study of cartoon emotion recognition (Western comics and manga; I read the full text): https://www.cs.cmu.edu/~spdow/files/CartoonEmotion-D&E2012.pdf. Happy and angry are recognised reliably; fear, surprise and disgust are often confused with each other.

| Emotion | Do | Avoid |
|---|---|---|
| Happy | grin, eyes as downward curves (^ ^) | frown, compressed mouth, lowered head, gaze turned away |
| Sad | tears ("most powerful"), frown, head lowered | open mouth, anything grin-like |
| Angry | inner brow ends lowered and pushed together, outer ends raised, teeth clenched | sneer (reads as a grin) |
| Fear | eyes wide, pupils enlarged or shrunk, frown | nervous smile |
| Surprise | eyes wide, mouth wide open, brows raised without a frown | lowered brows, half-closed eyes |
| Disgust | one brow or lid up and one down, wrinkled nose, frowning mouth | wide-open eyes |

- **The paper's key warning:** wide-open eyes appear in angry, surprised, fearful and sad faces, and raised lip corners make hostile faces read as happy.
- **Toonsmag (https://www.toonsmag.com/create-emotions-from-simple-changes-in-the-face/) agrees:** sad = brow inner ends up; angry = brow inner ends down.
- **Code sketch:** an expression dictionary with `brow_inner_dy`, `brow_outer_dy`, `mouth_curve`, `mouth_open`, `eye_open`. At row C, brows are a 2 px diagonal: angry = inner pixel 1 px lower, sad = inner pixel 1 px higher. The mouth is 2–3 px: corners 1 px up for happy.
- **Most important for you:** your "neutral" default is probably reading as angry. Any lowered brow (including a brow-ridge shadow) or a compressed flat mouth falls into the angry/sad cues. Default neutral should be brows level or slightly raised, mouth corners up by +1 px, and eyes not fully open.
- **McCloud (snippet only):** six basic emotions mixed to make others (Wikiwand/UvA study); "amplification through simplification" (cowell.ucsc.edu PDF, snippet). That supports tiny faces, but gives no codeable numbers.

### 4. Keeping faces lit and friendly

- **Light angle (https://dailyphototips.com/face-shadows/)**
  - Rule: light from straight above casts "shadows in the eye sockets", under the nose and under the chin. The fixes are turning the face toward the light, softer light, and fill bounced up from below.
  - Code: put the face key light at about 30–45° to the side and only slightly above. Cap the socket shadow at one ramp step. Add a fill term so no skin pixel goes darker than ramp index 1 (of about 4).
- **Catchlights (search snippet of PetaPixel, page was 403)**
  - Rule: catchlights make a subject look "approachable and less menacing".
  - Code: from row D up, always add a 1 px highlight in the eye on the lit side (pixnote also specifies this at 32 px).
- **Eye colour (Tuts+)**
  - Rule: tiny eyes use a colour 15% darker than skin, not black.
  - Code: `eye_col = skin * 0.85` in rows A–B, which avoids "black hole" eyes.

### 5. Outlines, anti-aliasing (AA) and colour ramps

- **Outline colour (https://lospec.com/articles/pixel-art-outlines-part-2-using-color)**
  - Rule: an outline is a darker shade of the object it encloses, darker than both the object and the background, and must always increase contrast. Selective outlining: lighter outline on the lit side, darker on the shadow side. A line between two parts takes the colour of the nearer part. A line on the same surface is dropped or uses the darker of the two colours.
  - Code: `outline_px = ramp[max(0, local_shade - 2)]`, chosen per pixel from the shading normal, then `assert contrast(outline, bg) > contrast(fill, bg)`.
- **Anti-aliasing (https://pixelparmesan.com/anti-aliasing-fundamentals-for-pixel-artists)**
  - Rule: AA value is proportional to pixel coverage. Longer stair-step segments get longer AA runs. Never place equal-length runs side by side along a contour ("banding"). Don't AA small sprites (it reads as noise). Keep AA on interior edges, not the outer silhouette.
  - Code: AA only when `fig_h >= 48`. Pick the AA colour from the palette by value (not an RGB average). Run a banding check on contour run-lengths.
- **Hue-shifted ramps (https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes)**
  - Rule: 9 swatches per ramp with +20° hue per step toward highlights ("about as high as I go"). Brightness rises steadily with smaller steps near the top and usually doesn't start at 0. Saturation peaks mid-ramp and never hits 0 or 100.
  - Code: `ramp(h0) = [(h0 + 20*(i-4), sat_bell(i), val_curve(i)) for i in range(9)]`, then take 3–4 entries for skin.

### 6. Hands (construction → pixels)

- **Proportions (https://proko.com/course-lesson/how-to-draw-hand-bones-anatomy-for-artists/notes)**
  - Rule: the knuckle line is halfway from wrist to middle fingertip. Keep halving to place the finger joints. Hand length ≈ face length. The middle finger is longest, the others a little shorter. Fingers curve toward the middle finger. The thumb is a triangle attached to the palm box.
  - Code: `hand_len = face_len` (chin to brow). Palm = `hand_len/2` box. Fingers are a single mitten polygon with a convex tip arc peaking at the middle finger, plus a thumb wedge.
- **Mitten method (Proko, snippet)**
  - Rule: when fingers are grouped, draw one mitten shape; draw a finger separately only if it is separated.
  - Code: a finger mask with 4 grouped and 1 thumb by default; split only for pointing or waving poses.
- **Hand size at small scale:** hand length = face length means a hand about 0.6–0.8× the head height. At 40 px that is about 4 px, so it should be a 2–3 px skin-coloured blob, not lost inside the sleeve outline. This is my inference, not a sourced pixel rule.

### Five ideas most likely to change your results

1. **A per-size detail table (Section 1) that replaces geometric downscaling.** Faces and hands are blobs because realistic geometry is scaled down. Switching to a symbolic glyph per size row (1×1 eye, 2×2 eye + highlight, 1 px mitt, …) and making heads bigger (3–4 heads at 30–40 px) is how pixel artists solve exactly this.
2. **Expression parameters taken from the CMU do/avoid list, with a "friendly neutral" default.** Stern faces most likely come from lowered or flat brows and flat mouths, which the study shows read as angry or sad. Brows level or raised plus mouth corners up by 1 px fixes the default without new art.
3. **Face lighting rules.** Side key light at 30–45° instead of overhead, fill that keeps skin above the darkest ramp step, eyes 15% darker than skin at tiny sizes, and a catchlight from 48 px up. This directly removes the "shadowed sockets" look.
4. **Selective outlines plus hue-shifted ramps.** An outline darker on the shadow side and lighter on the lit side, with +20°-per-step ramps, gives contrast and volume. This helps thin figures read without adding pixels.
5. **Grid snapping with forced symmetry.** Compute feature positions from the proportion formulas, round once, then mirror the left half of the face. Pixel artists stress that a 1 px eye error changes the expression. This is the closest thing to font hinting I found, and it was implied rather than stated in any source.

### Sources
- https://pixnote.net/en/learn/character
- https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites
- https://www.slynyrd.com/blog/2019/5/21/pixelblog-17-human-anatomy
- https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes
- https://lospec.com/articles/pixel-art-outlines-part-2-using-color
- https://pixelparmesan.com/anti-aliasing-fundamentals-for-pixel-artists
- https://design.tutsplus.com/tutorials/how-to-make-pixel-characters--cms-26263
- https://design.tutsplus.com/tutorials/human-anatomy-fundamentals-drawing-different-ages--cms-21905
- https://finearttutorials.com/guide/loomis-method/
- https://proko.com/course-lesson/how-to-draw-hand-bones-anatomy-for-artists/notes
- https://tips.clip-studio.com/en-us/articles/4863
- https://www.toonsmag.com/create-emotions-from-simple-changes-in-the-face/
- https://www.cs.cmu.edu/~spdow/files/CartoonEmotion-D&E2012.pdf
- https://dailyphototips.com/face-shadows/
