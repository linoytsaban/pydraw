<!-- wave 16 research (web, 2026-11-30): rules from how-to-draw guides, each with its source. Pure code only. -->

## Codeable illustration rules for pydraw

Every rule below has a source URL that I fetched and read. Where a point only appeared in search-result snippets, I mark it "(snippet only)". Page reads failed for creativebloq (truncated), jacksonsart (403), the pixel-grimoire Medium post (403), and Gurney's Substack (paywalled), so none of them are cited as read.

### A. Composition and value (whole-picture layer, applied before any medium)

1. **Loomis 4-tone plan.** The whole picture uses four tones: white, light gray, dark gray and black. One tone dominates and the other three group on it. There are four plans, one per dominant tone, and the dominant tone "doesn't necessarily need to be in the background". Gurney adds that four tones may be "almost too many" and suggests reducing to 3 or even 2 main areas.
   - Source: https://gurneyjourney.blogspot.com/2012/06/loomiss-scheme-for-tonal-organization.html
   - Code: pick plan ∈ {W,LG,DG,B} per prompt. Compute luminance from the G-buffer (light × albedo), then k-means it per object id into 3–4 levels. Remap each object's mean value to a plan slot, so the largest-area region gets the dominant tone. The medium renderer then works only inside these flattened values.

2. **Value range narrows with distance (geometric, not linear).** Gurney's veil model: each equal distance step halves a dark's value number (#10 → #5 → #2.5 → #1.25), heading toward white. The change is fastest near the viewer.
   - Source: https://gurneyjourney.blogspot.com/2013/07/?m=1
   - Code: `v = haze + (v - haze) * exp(-k*depth)`, applied before quantising to the tone plan.

3. **Aerial perspective, full set.** With distance, lightness contrast against the background drops, chroma drops, and hue shifts cool. Haze over populated areas is "usually a pale ochre" instead of blue, and dusk can turn distance pink. Distant edges must be softer because "sharp edges appear to increase lightness (and chromatic) contrast". Fine detail also fades.
   - Source: https://eclecticlight.co/2015/04/23/making-space-4-aerial-perspective/
   - Code: from depth, lerp toward a haze colour picked per scene (blue / ochre / pink), multiply chroma by `exp(-k d)`, and scale stroke detail and edge sharpness by the same factor.

4. **Edges.**
   - Put "your hardest edges around the focal point".
   - Edge hardness follows the value gap between neighbours: close values look soft.
   - The light/shadow edge is hard under strong direct light and softer on a foggy day.
   - An edge between two shadow areas goes soft.
   - Out-of-focus and moving things get soft edges.
   - A hard edge on distant fog mountains is named as an error.
   - Lost edges are ones "so soft you cannot actually see them", for example the horizon.
   - Source: https://drawpaintacademy.com/edges/
   - Code: give every object-id boundary and terminator a hardness value: `h = f(|Δvalue|) * focal_falloff(dist_to_focus) * atmos(depth) * (0.3 if both sides in shadow)`. Below a threshold, merge the two regions (lost edge). The medium uses `h` for blur width or for wet-vs-dry.

5. **Gamut mask.** Draw a triangle (or a smaller shape) on the colour wheel and allow only the colours inside it. Label its corners as "subjective primaries" carried through about 3 values each. Darken with other colours, not black. You "rarely need those full strength colors". Small excursions outside are allowed. A shared neutral reads differently in each gamut.
   - Sources: https://gurneyjourney.blogspot.com/2011/09/part-3-gamut-masking-method.html and https://gurneyjourney.blogspot.com/2022/05/color-wheel-masking-basics.html
   - Code: choose 3 hue/chroma points per mood. Project every final pixel colour into that triangle in OKLab a/b (clamp to the nearest point in the triangle) while keeping L. Allow a small ε overshoot only at the focal point.

### B. Line art

6. **Line weight.**
   - Outlines are heavier than interior lines.
   - Heavier lines go at the bottom or shadow side, where they "almost become the shadow".
   - At contact points between resting objects, lines get "squished" thin, showing weight and orientation and preventing floating.
   - Source: https://tips.clip-studio.com/en-us/articles/3772
   - Search snippets from other pages also said to thicken lines at overlaps and nearer the viewer, and that varying weight everywhere creates noise (snippet only). This conflicts with the contact-thinning rule above, so pick one rule per style.
   - Code: build contours from depth/normal/id discontinuities. `width = base * (1.6 if silhouette else 1) * (1 + a*(1 - N·L)) * nearness(depth)`. Taper to near zero where the depth gap to the touching object is about 0.

7. **Hatching.**
   - Hatching follows "planes of form" and curves with it. Wide parallel spacing means light; crossing layers mean shadow ("density of crossed lines").
   - Source: https://www1.udel.edu/artfoundations/drawing/crosshatch.html
   - Tone comes from "quantity, thickness and spacing". Lines "wrap around the form". Hatch next to hatch running in a different direction creates contrast. Layers at slight angles to each other cause moiré, so separate cross layers by a large angle. A given hatch type can stand for a colour in monochrome.
   - Source: https://en.wikipedia.org/wiki/Hatching
   - Code: get the first direction field from the projected principal curvature (or the tangent of the normal), and set spacing from value. Add the second layer only below a value threshold, rotated about 60–90°. Change direction per object id so neighbours contrast.

8. **Stippling and pencil.**
   - Leave the brightest areas blank. Work light to dark, H grades first and softer grades for the darks.
   - Vary stroke length, because uniform lengths "look blocky"; overlap strokes irregularly.
   - Use even, light pressure and the side of the lead.
   - Sharpen contrast "where light and dark meet".
   - Source: https://www.gathered.how/arts-crafts/art/shading-techniques/
   - Burnishing a soft grade with a hard one two grades harder, so gaps in the tooth fill, was in snippets only (Sibley).
   - Code: pencil = several passes, light to dark, each a stroke field along form with lengths drawn from a wide distribution. Multiply in paper grain so early passes skip the valleys, and only late dark passes fill them. Clamp highlights to paper white with zero strokes.

### C. Watercolor

9. **Water and reflections.**
   - Reflections mirror what is above, slightly darker and with softer edges.
   - Use horizontal strokes only.
   - Lake water is the sky and landscape mixed "slightly darker and cooler".
   - Calm water holds shapes; choppy water fragments them.
   - The light path is "a few short, broken horizontal strokes" ("too even and it looks flat").
   - After the base dries, add a few darker wet-on-dry ripple lines.
   - Leave paper white for glints.
   - Puddles get a broken, slightly darker rim.
   - Keep the horizon clean, and don't overwork.
   - Source: https://jennarainey.com/painting-water-reflections/
   - Two kinds of reflection: soft reflections are laid wet-in-wet with downward strokes, with a few horizontal strokes lifted out once dry. Hard reflections are painted with horizontal strokes on a dry wash.
   - A reflection is more solid near its object and breaks up with distance.
   - Keep the water simpler than its surroundings, not "too highly textured".
   - A large body of water carries one smooth gradient across it.
   - Source: https://americanwatercolor.net/?p=6135
   - Code (this fixes the "water breaks into patches" problem):
     - Render the water as ONE wash region with a single vertical gradient, not per-pixel noise.
     - Fill it with the mirrored G-buffer colour, ×0.9 value and shifted cooler, blurred vertically.
     - Break it up with a horizontal cut-mask whose band density rises with distance from the object's waterline.
     - Composite ripples as 3–8 thin dry-edged horizontal strokes, with white gaps along the light path.

10. **Edges in wet media.**
    - Hard edges and pigment rims come from excess water: pigment "accumulate[s] around the edges".
    - For a soft wet-in-wet shape, wet the area but stop "about the width of my brush" short of the outline so the paint "stops softly".
    - A brush wetter than the paper causes blooms.
    - Paint looks darker wet, so key areas must be strong in the first wash.
    - Source: https://louise-demasi-4nkf.squarespace.com/tips/2024/4/29/watercolour-edges
    - Code: per wash, simulate a wet mask = region eroded by r. Diffuse pigment inside it, then deposit an edge-darkening rim only where the wash met dry paper. Set rim strength from the edge hardness in rule 4. Glaze washes light to dark, each one multiplicative.

### D. Oil

11. **Mud.**
    - At most 3 colours per mix.
    - "Place the paint down … and leave it": no over-blending.
    - Work thin to thick, so you don't pick up more paint than you put down.
    - Hold back white, because it cools and chalks colour.
    - Mud is often a colour at "an inappropriate temperature" for its surroundings.
    - Source: https://realismtoday.com/oil-painting-lesson-10-ways-to-avoid-muddy-color-mixing/
    - Code:
      - Quantise each stroke's colour to a mix of ≤3 palette pigments.
      - Lay strokes side by side with limited smear: a pickup coefficient of about 0.1, not averaging with the canvas.
      - Fill darks first, thin and transparent; put opaque light strokes last.
      - Enforce one temperature per light/shadow family: shadows all warm or all cool relative to the light.

### E. Linocut

12. **Carving.**
    - Trace edges with a V-gouge first, then clear the background with a wide U-gouge.
    - Think about the carving direction when clearing large areas.
    - Leftover peaks "pick up ink and create 'noise'", but marks left on purpose give movement: "lines sweeping across an open sky or radiating out from a furry dog".
    - Feathered edges come from many short cuts.
    - Source: https://handprinted.co.uk/blogs/blog/how-to-carve-and-print-a-simple-linocut-for-beginners
    - Tone comes from cut density and dot spacing.
    - Feathering is "fine, tapering cuts that follow the natural flow" for hair, grass and water.
    - Wider cuts suggest slow movement; finer cuts suggest fast, dynamic movement.
    - Source: https://hickmandesign.co.uk/resources/printmaking-guides/lino-printing-process/how-to-cut-linocut
    - Code (this fixes the "barcode" problem):
      - Each gouge mark is a tapered lens shape (wide in the middle, pointed at both ends), not a full-width stripe.
      - Direction comes from a flow field: ground follows perspective contours (iso-depth lines of the ground plane), sky follows sweeping arcs.
      - Mark length is jittered, spacing comes from value, and marks thin out toward the subject.
      - Leave occasional uncut "peaks" only in the background.
      - Keep the subject's silhouette crisp with a V-cut outline.

### F. Flat vector

13. **Flat vector.**
    - Break everything into basic shapes; shape language: circle = friendly, square = sturdy, triangle = danger.
    - Make the silhouette clear enough to read the action.
    - Start from 2–3 key colours, then add contrasting ones.
    - Unify the palette with a Color-mode overlay at 30–40% (blue for cool, orange for warm).
    - Shadows are a Multiply layer in a cool colour.
    - Stylize background props too.
    - Source: https://tips.clip-studio.com/en-us/articles/7258
    - The long-shadow convention (45°, about 2× the object length) was in snippets only (Tuts+).
    - Code:
      - Polygonize each object-id mask (Douglas-Peucker, then snap to circles or rounded rectangles).
      - One flat fill per id, plus one Multiply shadow shape from a thresholded N·L.
      - Global 35% hue tint, and a palette capped at about 5 colours by k-means.

### G. Pixel art texture

14. **Pixel art.**
    - Avoid noise: "orphaned pixels is what you get when you try to cram too many details in". Keep a few highlight spots and delete the rest.
    - Pixels gather into clusters.
    - Banding draws attention to borders; fix it by compressing the value step, putting band edges on the shadow terminator, or breaking the gradient "in little manageable clumps".
    - Dither sparingly.
    - Use a restrained palette.
    - Clean up jaggies with regular step runs (1,1,2,3).
    - Separate parts by value and colour, not by black lines.
    - Source: https://www.androidarts.com/pixtut/pixelart.htm
    - A texture needs "a few simple clusters", repeated with varied arrangement.
    - Texture goes in select areas, and the rest is left empty and implied.
    - Balance detail across the image.
    - Don't draw every brick or outline every element.
    - Source: https://raymond-schlitter.squarespace.com/blog/2018/2/15/pixelblog-2-texture
    - Code: after quantisation, remove connected components of size 1 (and 2 where off-focus) by majority filter. Generate texture as stamped cluster sprites (3–6 px) placed with Poisson-disk sampling inside a texture-allowed mask (the lit side near the focus), leaving the remaining areas flat. Snap curve runs to monotone step sequences.

### Notan / value studies
I found only Proko lesson snippets (paywalled), so nothing beyond what Gurney/Loomis covers above. Pick a threshold so everything splits into light/dark, with an optional mid value for ambiguous areas (snippet only).

---

## The 5 ideas that would most change your results

1. **A value-plan pass before any medium** (rules 1 + 2 + 4). This is the biggest source of the "procedural" look: every pixel carries its true lighting value, and the result reads as noise. Illustrators decide 2–4 grouped tone masses first and render inside them. A per-object quantisation to a Loomis plan, with focal contrast boosted and contrast elsewhere compressed, gives every medium a designed skeleton.

2. **One hardness value per edge, driven by focus, value gap and depth** (rule 4 + rule 3 edge clause). Uniformly crisp G-buffer edges are the second tell. Merging edges below a threshold (lost edges) also merges shapes, which reinforces idea 1.

3. **Water as a single gradient wash with a mirrored, darkened, cooler image and horizontal breakup that grows with distance from the object** (rule 9). This fixes the patchy water directly. The key changes are one region, no per-pixel noise, few strokes, and white gaps.

4. **Marks as tapered, flow-field-aligned primitives with jittered length and value-driven density, thinning toward the subject** (rules 7, 8, 12). The same fix serves linocut (no barcode), pencil (no blocky uniform strokes) and hatching. A flow field from curvature or iso-depth replaces fixed-angle stripes.

5. **Colour discipline: a gamut mask plus ≤3 pigments per mix plus one shadow temperature** (rules 5, 11). This addresses oil mud at its stated cause (temperature mismatch, too many pigments, over-blending), and a global gamut clamp makes every medium look like a chosen palette instead of computed RGB.
