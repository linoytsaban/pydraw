# Research 19, lane "compute": the computational side of the fundamentals

Lane brief: NPR literature, computational composition and aesthetics, procedural nature content, all model-free,
judged for pydraw's CPU-only pure-code generation, each with a place in pydraw; plus a model-free whole-picture critic.

What I did (CPU only, scratch code only, nothing in pydraw/ edited, nothing committed):
- read plan.py, compose.py, layout.py, director.py, planes.py, atmos.py, mood.py and the medium code that already
  implements literature methods (paint/strokes.py = Hertzmann 1998, paint/watercolor.py + pigment.py = Curtis-style
  KM glazes, inkmedia/hatch.py = Winkenbach-Salesin tone by density, inkmedia/lines.py = Saito-Takahashi lines,
  pixelart.py = generated hue-shifted palette + Bayer dither), so proposals target the gaps;
- wrote a prototype picture critic (numpy + scipy, 60 ms per 256 px image) and ran it on (a) the 56 w16 renders,
  (b) the 56 smooth G-buffer renders of the same prompts with their G.focal map (to test whether the eye goes where
  the director put the focus), (c) 32 public-domain paintings and prints from the Met Open Access API (CC0) as a first,
  deliberately crude calibration set;
- looked at saliency overlays for 12 renders to check the saliency model is sane (it is: it finds the owl's eyes, the
  fire, the fruit bowl, the moon);
- timed the candidate NPR / procedural primitives at 512 and 1024 px on one thread, and timed pydraw itself (warm
  pixel render: 1.8 s at 128 px, 7.8 s at 512 px; cold start +5.5 s; gbuffer at 256 px 9.9 s cold).

Scratch code (not durable; copy into bench/ if wanted): /tmp/claude-1000/-home-ubuntu/8fa2b630-0169-47b2-9a32-fc5e47ebad0c/scratchpad/pcritic.py
(critic), bench_npr.py (timings), gbdump.py (G-buffer dumps), mkdiag.py (diagnosis table), crit5.json (all numbers).

**Calibration honesty.** The Met set is old-master paintings and Japanese prints, photographed with canvas grain and
varnish, many not in our categories. It shows which critic terms are STYLE-CONFOUNDED (edge density, colour count,
fractal D, compression, every edge-at-saliency ratio) and must never be gated across styles; it does NOT give usable
gate values. Two rules I expected to confirm were not supported by it (see "tested and not supported" below). Every
threshold in this file is provisional until a matched corpus (CC0 pixel-art and illustrated scenes of our categories,
per style, dev / heldout) exists; the copy19 lanes are collecting references and could share them.

## Top 10 rules that would most improve our pictures

Ranked by how many w16 renders break them (measured or seen) times how cheap the fix is in pydraw.

- **R1. One winner in the saliency map; emitters yield to the subject.** After the render, the subject (renderer's
  claim: the subject entity's mask, like figcritic's lm.json) must hold the largest saliency peak:
  focal_lift = saliency share in the subject / its area share >= 1.5, and no peak outside the subject above 0.7 x the
  subject's peak. When a moon, sun, lit window, fire or glitter path wins, it is dimmed (value -0.1 to -0.2 OKLab L,
  glow radius x0.5), shrunk, or moved off the power point the subject wants. Seen in the saliency overlays: the moon
  and the fish glitter beat the bear (w16_29), moon and eyes beat the owl's body (24), moon and castle windows beat the
  knight (48), lamp and window compete in 33, framed paintings vs the easel in 35. Saliency mass in the top quarter
  of the frame > 0.28 in w16_9, 16, 18, 24, 29, 35, 55.
- **R2. The subject sits on a value break.** |mean squint L of the subject - mean squint L of a ring 0.05 W around it|
  >= 0.15 OKLab L, and its two-value (notan) class differs from the ring's on >= 60 % of the ring; FAIL below 0.08.
  The fix order in pydraw: (1) plan.value_plan's "subject off the dominant mass" step, which exists on the G-buffer
  path only, ported to the pixel composer (push the subject or its ground one value step, the ground preferred);
  (2) a rim / back light on the subject's silhouette at night (atmos.moonlit already cools everything: give the
  subject a 1 px lit edge on the moon side). Broken in w16_24 (owl), 29 (bear), 48 (knight at night), 25 (deer),
  6 (knight vs castle), 5 (two figures merge); whole-picture value range < 0.35 in 19, 24, 29, 39, 45, 48, 51 and a
  3-band gap < 0.10 in 22, 24, 29, 51, 54.
- **R3. Texture follows depth and focus (DeCarlo-Santella abstraction; Collomosse-Hall; X-Toon's abstraction axis).**
  Every texture generator (grass flecks, flower dots, leaf litter, brick, floor tiles, shelves of books, sand marks,
  snow sparkle) takes its amplitude from D(x) = max(focal(x), near(x)) with near = 1 in the foreground plane falling to
  0 at the horizon, amplitude x (0.15 + 0.85 D); beyond the mid plane texture is replaced by 2-4 flat value patches.
  Measure against the renderer's own focal map (NOT against image saliency, which is circular because texture creates
  saliency): tex_focus = mean residual texture energy |L - squint(L)| inside focal > 0.8 / outside. Measured on the
  G-buffer renders: < 1 (more texture outside the focus than in it) in w16_54 (0.50), 18 (0.51), 16, 15, 53, 55, 21;
  focal_lift < 1 in 16, 18, 21, 32, 46, 54, 55. Outdoors, local contrast in the bottom band / just below the horizon
  (near_far) < 0.6 in 10 of 40 outdoor renders (1, 10, 16, 20, 24, 46, 48, 52 among them) vs a Met median of 0.96:
  the far ground carries as much texture as the near ground.
- **R4. Thumbnail search on value masks, then render the best.** Before rendering, rasterise each director candidate
  at 64 px as flat planned values (sky, ground bands, each object box or silhouette filled with its planned mass value
  and the subject marked), score with the critic terms that are meaningful at 64 px (R1 emitter vs subject, R2 value
  break, thirds of the subject's contrast centroid, horizon outside 0.45-0.55 H unless mood.sym, no subject or bright
  shape touching the frame, director.score's existing box terms) and keep the best of 20-40 candidates (about 2 ms
  each). Then render the best 2 at 128 px (1.8 s each warm) and re-score with the full critic. This is "sample many
  thumbnails, score, pick"; Liu et al. 2010 optimise the same terms by crop search, Merrell et al. 2011 by
  Metropolis-Hastings. Catches: the bench cut by the frame (w16_1), the horse's head on the bottom edge (23), the
  river leaving through the bottom (17), the fog render's grass fringe (54, border saliency 0.44).
- **R5. Repeated motifs obey perspective.** Clouds, flowers, bushes, tufts, waves, trees in a row: size ~ 1 / distance
  (ground rows from the horizon), spacing ~ 1 / distance, clouds flatter toward the horizon (h / w = 0.25 + 0.5 x
  height above horizon / sky height), cloud bases on 1-2 shared levels, value and chroma into the veil with distance;
  and no two motifs share size and outline (seeded size jitter +-25 %, outline from noise). Seen: identical puffy
  clouds at every height in w16_1, 5, 9, 10, 13, 14, 21, 23, 43, 46, 47, 49; one flower size from the frame edge to the
  horizon in 21 and 40; tree rows of identical blobs in 28 and 43. Measure: blobs of the motif's colour above / below
  the horizon, regress blob height on distance from the horizon; the slope must have the perspective sign and the
  coefficient of variation of blob areas at equal distance must be >= 0.2.
- **R6. Planes, not zigzags: procedural forms, then the artist's simplification.** Mountains from ridged multifractal
  noise (silhouette) + a small hydraulically eroded heightmap (128 x 64, 0.2-0.5 s) lit by the scene sun and
  posterised to lit plane / shadow plane / snow, far ranges lighter and bluer; tree crowns from space colonisation
  (26 ms) collapsed into 3-5 foliage clumps with 2-4 sky holes; crown and ridge silhouettes gated to box-counting D
  1.15-1.45. Seen: rows of near-identical triangles with identical caps (w16_9, 15, 17, 20, 55; 15 doubles the zigzag in
  the reflection), the oak in 42 a flat green slab, the forest in 18 a uniform comb of trunks.
- **R7. Colour harmony by template, enforced at palette snap.** Fit the best of Matsuda's 7 hue templates (i, V, L, I,
  T, Y, X) by Cohen-Or's distance: F = sum_p arc(h_p, sectors) S_p / sum_p S_p with S_p = min(1, C_p / 0.2), minimised
  over rotation. If F > 1.5 deg, pull the out-of-sector hues of non-subject pixels toward the nearest sector edge
  (Cohen-Or's Gaussian, sigma = sector width / 2), never the prompt's named colours; plan.py's gamut triangle can take
  its primaries from the fitted template. Measured: Met median F 0.16 deg (p75 0.68), ours 0.62 (p75 1.17); F > 2 in
  w16_0, 2, 11 (4.6), 15 (6.2), 32, 40, 49, typically a magenta / pink sunset sky over a saturated green field.
- **R8. A noise gate on the power spectrum.** Slope of the radially averaged log power spectrum of a 128 px grey
  thumbnail in -2.6 to -1.65 (Redies et al. 2007: art and natural scenes near -2; Met median -2.34, ours -2.02).
  Flatter = too much fine texture or particle noise: w16_51 (-0.85, rain streaks + window dots everywhere), 29 (-1.43),
  18 (-1.56), 53 (-1.60), 24 (-1.61). Fix with R3 (texture budget) and by thinning particles (rain, snow, stars,
  sparkles) to the focus region and the near plane, density x0.3 elsewhere.
- **R9. Pixel art: a per-image palette and pixel-perfect lines from the pixel-art literature.** Palette by Gerstner et
  al.'s mass-constrained deterministic annealing on the render's own Lab colours, saliency-weighted, K = 12-24 for a
  scene (7-9 for a 32-64 px portrait, copy rule X1), each cluster then snapped to the nearest hue-shifted ramp of
  pixelart.build_palette (X2); every 1 px outline rasterised with Inglis-Kaplan rules (monotone run lengths along a
  slope, no doubled corners). Measured colours95 (5-bit quantised, 95 % coverage): median 28 for scenes, but 108-110 in
  w16_31 and 41, 93 in 36, 78 in 39: the smooth still-life ramps are not snapped at all.
- **R10. Stage interiors and band compositions in depth (Merrell et al. 2011 layout by annealing).** Interiors are laid
  out today as a frontal wall with things in a row (w16_4, 26, 30, 32, 33, 34, 35). Place furniture by
  Metropolis-Hastings over Merrell's terms (clearance, circulation, pairwise relations, conversation, alignment,
  emphasis on the focal piece) plus picture terms (focal object on a third, one diagonal or receding floor line
  leading in, the camera at 3/4 to the main wall). The same "something crosses the bands" rule for outdoor pictures:
  layer_cake = share of edge energy in horizontal edges > 0.62 (Met p90 0.56) in w16_1, 15, 19, 20, 27, 28, 29, 30, 31,
  33, 39, 45; give such pictures a vertical or diagonal element that crosses at least two bands (a tree, a path, a
  figure overlapping the horizon, a shadow).

### Tested and not supported by the crude calibration set (do not ship as gates yet)

- "Unequal notan split" (Dow: avoid a 50/50 two-value design). Measured as the Otsu dark share of the squinted image,
  38 % of the Met pictures fall in 0.42-0.58 versus 34 % of ours. Otsu tends to balance classes, so the measurement may
  be the problem (a fixed mid-grey threshold or a 3-band "dominant mass share" may be the right form), but as written
  the rule does not separate masters from us.
- "Detail and hard edges concentrate at the focus", measured with image saliency: the Met pictures score LOWER than
  ours (edge-density ratio 1.24 vs 1.85, hard-edge share 0.14 vs 0.19). The measurement is circular (saliency is made
  of the same edges) and confounded by canvas texture. R3 therefore uses the renderer's own focal map, not saliency.
- Whole-image fractal dimension of edge maps (ours 1.61-1.81, Met 1.89-2.08) and compression complexity (Birkhoff /
  Rigau-Feixas-Sbert proxy): style and scan-texture confounded. Use D only on silhouettes (R6).

## 1. Non-photorealistic rendering: what exists, what is missing, where it goes

Cost column: measured on this box (numpy / scipy, one thread) at 512 and 1024 px unless marked "est.".
"Exists" means the method (or its core) is already in pydraw.

### 1.1 Stroke-based rendering

| method | what it does | in pydraw | fit and cost | proposal |
|---|---|---|---|---|
| Haeberli 1990, Paint by numbers | strokes sampled from a source image, colour from the source, direction from the gradient, random order | superseded by strokes.py | trivial | nothing new |
| Hertzmann 1998, curved brush strokes | coarse-to-fine layers; each finer brush paints only where the canvas differs from the source blurred at that scale by > T; spline strokes follow isophotes until colour error exceeds the threshold | exists (paint/strokes.py, with focal gating) | ~2 s at 512 (doc string) | feed the critic's saliency into the refinement mask as well as G.focal (Collomosse-Hall 2002): refine where max(focal, saliency) > .5; this stops fine strokes in busy but unimportant texture |
| Hertzmann 2001, paint by relaxation | energy over strokes (match + area + count + coverage), local search | no | 10-100x slower, est. | not worth it at our sizes |
| Collomosse & Hall 2002, salience-adaptive painterly | brush size and detail follow a salience map, so non-salient texture is painted with big strokes | partly (focal) | free once saliency exists | see rule R3; same map drives pixel-art texture amplitude |
| Kyprianidis et al. 2009, anisotropic Kuwahara | structure-tensor-aligned sector filter: flat painted patches with directional edges | no | generalised (isotropic) Kuwahara r6 N8: 1.1 s at 512, 3.1 s at 1024 spatial; FFT convolution would cut it ~4x | optional "painted look" post-filter for gouache / oil on the G.rgb before strokes (makes the reference the painter copies already simplified); also a cheap fallback renderer for "painting" words when strokes.py is too slow at 1024 |
| Winnemoller et al. 2006, real-time video abstraction | iterated bilateral + soft luminance quantisation (tanh) + DoG edges | no | guided filter (bilateral stand-in) 33 ms at 512, 154 ms at 1024 | the soft quantisation q(L) = q_near + dq/2 * tanh(phi (L - q_near)) is the cleanest way to turn a ramp-shaded smooth render into a 3-4 value "cel / poster" look (comic, flat vector, linocut pre-pass) |

### 1.2 Watercolour

| method | what it does | in pydraw | fit and cost | proposal |
|---|---|---|---|---|
| Curtis et al. 1997 | shallow-water fluid sim per glaze; pigment advection, back-runs, edge darkening, granulation; Kubelka-Munk compositing | core ideas exist (watercolor.py: KM glazes, edge darkening, granulation, blooms) without the fluid sim | full sim is minutes per image, est.; not needed | keep the cheap model |
| Bousseau et al. 2006, interactive watercolour | image-space: pigment-density modulation C' = C (1 - (1 - C)(d - 1)) with d from paper, turbulence and dispersion textures; edge darkening from a blurred abstraction's gradient; wobbling by displacing with a paper gradient | partly (density / hue directions exist) | ms per pass | add the "wobble": displace each wash mask by the paper height gradient (amplitude 1-2 px at 512) so shape edges are not geometric; and apply the density formula once per glaze with three textures (paper 0.3, turbulence 0.2 at ~1/10 W, pigment dispersion 0.1 at ~2 px) |
| Luft & Deussen 2006 | per-object layers: blur the object mask, re-threshold below 1 to shrink, darken where the blurred mask crosses the threshold (pigment pooling), stack layers with KM | partly | ms | use per-object id masks from G.obj (we have them) for the edge pooling instead of value gradients: pooling then follows shapes, not shading |

### 1.3 Pen and ink, hatching, line drawing

| method | what it does | in pydraw | fit and cost | proposal |
|---|---|---|---|---|
| Winkenbach & Salesin 1994, prioritized stroke textures | tone = stroke density; strokes added in priority order so a tone level contains every stroke of the lighter levels; indication (texture only near "indication marks") | partly (hatch.py tone by density + layers) | cheap | add "indication": a material texture (brick, shingle, wood, grass) is drawn only within a falloff of 1-3 seed points chosen near the focus and the shadow edge (W-S fig. "indication"); the rest of the surface stays paper. This is rule R3 for ink, and it is the single most recognisable pen-and-ink economy |
| Salisbury et al. 1994 / 1997 | interactive pen-and-ink; orientable textures follow a direction field painted by the user | partly (direction from form) | cheap | direction field = G.normal projected tangent, smoothed (see next row) |
| Hertzmann & Zorin 2000, illustrating smooth surfaces | hatch along principal curvature directions; smooth the cross field; hatch only in shadow and undercut; Mach bands at silhouettes | partly (level sets of a pseudo-height) | structure tensor of the pseudo-normal: 44 ms at 512 | compute the shape operator from G.normal (dN/dx, dN/dy), take its eigenvectors as the hatch direction on 3D-path renders (people, animals from craft.construct), fall back to the current phi field on 2D shapes; hatch only where n.l < 0.3 (matches copy rule H2) |
| Praun et al. 2001, tonal art maps | pre-built stroke textures per tone level, nested (each level contains the lighter ones) | no | cheap | gives the nesting guarantee hatch.py lacks: generate each object's strokes once at the darkest level with a priority, then keep the first k(tone) of them; avoids the "comb" artefacts measured by figcritic (comb_score) |
| DeCarlo et al. 2003, suggestive contours; Judd et al. 2007, apparent ridges | lines where n.v has a local minimum in the view direction (suggestive) or where view-dependent curvature peaks (ridges); need a mesh | no meshes for most things | image-space version from G.normal: 3 Gaussian derivatives, ~50 ms at 512 | on rig / craft renders only: draw a line where nz = n.v has a valley (d nz / dw = 0, d2 nz / dw2 > 0 along w = projected view vector) and nz < 0.5; weight 0.5 of a contour. This is how illustrators draw the inner turn of a cheek, a horse's barrel, a fold |
| Lee et al. 2007, line drawings via abstracted shading | lines at thin dark ridges / valleys of the shading image, width from the feature size | no | ~20 ms | for "pencil" and "charcoal": draw lines from the shading ridges of G.lightmap, not only from id boundaries; produces the soft "form lines" of a graphite study |
| Kang et al. 2007, coherent line drawing (FDoG); Winnemoller et al. 2012, XDoG | flow-aligned DoG with a soft threshold; XDoG gives screentone-like and charcoal-like graphic tone | no | XDoG 16 ms at 512, 85 ms at 1024; flow LIC 0.37 / 1.4 s | XDoG with phi 10, p 20, epsilon at the 30th percentile of D: a "manga / comic tone" pass and a charcoal tone pass; FDoG (LIC along the tensor) for the ink contour pass on the smooth renders where id boundaries are missing (painted backgrounds) |

### 1.4 Cel shading and toon

| method | what it does | in pydraw | fit and cost | proposal |
|---|---|---|---|---|
| Lake et al. 2000; Decaudin 1996 | 1D texture lookup of n.l: 2-3 hard bands; silhouettes from depth / normal discontinuities | exists in spirit (anime designed shadows, copy rule A2) | free | none |
| Barla et al. 2006, X-Toon | 2D toon texture: x = n.l, y = depth or focus; far / unfocused objects get fewer, softer bands ("abstraction by depth") | no | free | add y = 1 - focal: at the focus 3 bands with a hard terminator, away from the focus 2 bands and a softer terminator, in the far plane 1 flat tone. Pixel art, anime and flat vector all use this "LOD of shading", and it implements rule R3 for shading |

### 1.5 Pixel art

| method | what it does | in pydraw | fit and cost | proposal |
|---|---|---|---|---|
| Gerstner et al. 2012, pixelated image abstraction | SLIC-like superpixels on the output grid + palette by mass-constrained deterministic annealing, iterated jointly | no (fixed generated palette + snap) | SLIC-like 5 iterations 0.24 s for a 256 px input; annealing for K <= 24 is ms | per-image palette: anneal on the render's own Lab colours, weighted by saliency (the focus gets its own ramps), then constrain each found cluster to the nearest hue-shifted ramp of pixelart.build_palette (X2). Target colours95 12-24 for scenes, 7-9 for 32-64 px portraits (copy rule X1) |
| Kopf & Lischinski 2011, depixelizing | pixel art -> smooth vectors (similarity graph, spline fitting) | no | not generation | not useful (opposite direction) |
| Inglis & Kaplan 2012; Inglis, Vogel & Kaplan 2013 | rasterise vector lines in pixel-art style: no doubled corners, monotone run lengths, slopes as regular run patterns, manual-style anti-aliasing | partly (copy rule X10 says it, the code does not guarantee it) | cheap (per polyline) | write one rasteriser canvas.pixel_line(poly) with the Inglis rules and use it for every 1 px outline; measure with figcritic doubled_corner |
| Han et al. 2018 etc. (learned pixelisation) | | | learned: excluded | |

### 1.6 Brush and paper models

| method | what it does | in pydraw | proposal |
|---|---|---|---|
| Strassmann 1986, hairy brushes; Baxter 2004 dAb | brush = bristles with ink loads; a stroke deposits per bristle, running dry | partly (strokes.py bristle ripple) | add dry-out along the stroke: bristle load decays exp(-s / L) with L = 0.6-1.5 stroke length; the tail breaks into bristle lines over the paper height (dry brush). This is the main gouache / sumi-e mark that is missing |
| Sousa & Buchanan 1999, graphite | lead deposit = f(pressure, paper tooth height), smudging | partly (pencil.py, pencil2.py) | none new |
| paper as fBm + Worley cells | | exists (paper.py vnoise / fbm) | add Worley (cellular) noise for cold-press "pits" if granulation looks too smooth; 1 KD query per pixel, ~0.2 s at 1024 est. |

## 2. Computational composition and aesthetics

| measure | what it computes | usable? | proposal (and where) |
|---|---|---|---|
| Birkhoff 1933, M = O / C | order over complexity | only through modern proxies | Rigau, Feixas & Sbert 2008: complexity = compression ratio; use as a sanity range only (too lenient alone) |
| Machado & Cardoso 1998 | aesthetic = image complexity / processing complexity (JPEG and fractal compression errors) | same | not a gate; report |
| Liu, Chen, Wolf & Cohen-Or 2010, Optimizing photo composition | E = rule of thirds (salient centroids near the 4 power points, sigma 0.17) + diagonal dominance + visual balance (salient mass centroid near centre, sigma 0.2) + salient-region size; crop / retarget search | yes, on pixels | director.score() does thirds / balance on BOXES; boxes ignore value, so a dark bear on dark water scores as a strong subject. Add the pixel version as the post-render check and as the thumbnail-search score (rule R4) |
| Itti, Koch & Niebur 1998 | centre-surround differences of intensity and colour opponency across scales, normalised, summed | yes (Itti-lite in pcritic.py, ~5 ms at 64 px) | critic term and emitter dimming (rule R1) |
| Hou & Zhang 2007, spectral residual | log amplitude spectrum minus its local mean, back to space: "what is unexpected" | yes, 0.1 ms on a 64 px thumbnail (pad by reflection, else FFT wrap puts peaks on the border) | half of the saliency map |
| Achanta et al. 2009, frequency-tuned | |mean Lab - blurred Lab| per pixel | yes, trivial | a third component if the two above disagree |
| Dow 1899, notan; value studies (Loomis, Carlson, from memory) | 2- and 3-value designs: unequal split, few big shapes, subject at the value break | yes (Otsu / 3-means on the squinted value image) | the subject-at-the-break part is gate R2; the unequal-split part was NOT supported by the Met set as measured (see top section), keep it informational; plan.value_plan already makes 3-4 tone masses on the G-buffer path, the pixel path has no value plan |
| Matsuda 1995 (via Tokumaru 2002); Cohen-Or et al. 2006, Color harmonization | 7 hue templates; harmony = weighted arc distance of hues outside the template's sectors, minimised over rotation | yes, 72-bin histogram x 7 templates x 72 rotations: 3 ms | critic term + palette-snap harmonisation (rule R7); plan.py's gamut mask is the Gurney version of the same idea and could take its triangle from the fitted template |
| Ou & Luo 2006, two-colour harmony | CH = HC + HL + HH from CIELAB chroma, lightness sum / difference, hue effect | yes (formula) | score pairs of the 4-5 largest colour masses; a low-harmony pair among the big masses is a fault, accents are exempt |
| Itten 1961, seven contrasts | hue, light-dark, cold-warm, complementary, simultaneous, saturation, extension (area) | rules only | "extension": Goethe-Itten area ratios (yellow 3, orange 4, red 6, violet 9, blue 8, green 6 inverse brightness) as the max share an accent colour may take; mood.py could use cold-warm for its warm knob |
| Arnheim 1954, visual weight | weight grows with size, value contrast to the surround, saturation, isolation, height in the frame and right-hand position | yes as a formula | w_i = A_i (|L_i - L_surround| + 0.5 C_i)(1 + 0.3 iso_i)(1 + 0.2 (0.5 - y_i)); balance = moment sum about the vertical axis through the frame centre; a "lever" composition (small heavy thing far out vs big light thing near centre) is allowed |
| Spehar et al. 2003; Taylor 2006, fractal dimension | box-counting D of edge maps / silhouettes; preferred D 1.3-1.5 (from memory: Spehar et al. report it for natural, human and mathematical fractals) | yes (box counting, ms) | use on SILHOUETTES (tree crowns, mountain ridges, cloud edges), not on whole edge maps: whole-image D of our renders is 1.6-1.8 and of the Met paintings 1.89-2.08 (p10-p90; canvas and scan texture), so the whole-image number does not separate; a tree crown with D < 1.15 reads as a blob, > 1.5 as noise |
| Redies et al. 2007; Graham & Field 2007, spectral slope | radially averaged log power spectrum slope; art and natural scenes cluster near -2 | yes, 2 ms | a gate on noise: slope > -1.6 = too much high-frequency (rain streaks, dither, flecks); < -2.6 = mush. Ours: median -2.02, outliers w16_51 (-0.85), 29 (-1.43), 18 (-1.56), 53 (-1.60), 24 (-1.61); Met paintings median -2.34 (p10-p90 -2.80 to -1.66) |
| Merrell et al. 2011, interior design guidelines; Yu et al. 2011, Make it home | furniture layout as cost minimisation (clearance, circulation, pairwise relations, conversation, alignment, balance, emphasis) by simulated annealing / MH | yes (hand terms; Make-it-home's learned priors replaced by hand ranges) | layout.py interiors (living room, kitchen, library, bedroom, bakery, studio): place furniture by MH over Merrell terms + picture terms (the focal object on a third, nothing cut by the frame, a clear floor path into the picture). Ours stage interiors as a frontal wall with things in a row (w16_4, 26, 30, 32, 33, 34, 35) |

## 3. Procedural nature content (only where it serves the artist's simplification)

| method | what it gives | cost | proposal and simplification step |
|---|---|---|---|
| Runions, Lane & Prusinkiewicz 2007, space colonisation | branching that fills a crown envelope, with natural gaps | 26 ms for 600 attractors | generate the oak / pine skeleton for "under a big oak tree" (w16_42) and forest edges; then SIMPLIFY: union of discs at branch tips -> 3-5 foliage clumps (k-means on tip positions), each a lit top / shadow underside shape; keep 2-4 "sky holes" where the colonisation left gaps. Gate the crown silhouette D in 1.2-1.4 |
| L-systems (Prusinkiewicz & Lindenmayer 1990) | stems, flowers, grass clumps, sunflower phyllotaxis (Vogel's golden-angle model) | ms | wildflowers (w16_21, 40) and the sunflower (w16_10): a few species with bracketed L-systems, sized by depth (rule R5); the far field becomes colour dabs, not flowers |
| Musgrave et al. 1989 (ridged multifractal, eroded terrain); Mei et al. 2007 (grid hydraulic erosion) | ridgelines, gullies, talus | 0.49 s for 256^2 x 200 iterations | rule R6. Simplification: light the heightmap with the scene sun, posterise to lit / shadow / snow, merge cells below 0.5 % of the range area, outline only the ridge on the light side |
| procedural clouds: Gardner 1985 textured ellipsoids; metaball cumulus | cumulus as clustered ellipses with a flat base, noise-modulated edge | ms | rule R5 (cloud perspective) + one big cloud mass as a secondary shape; a sunset sky gets 1-3 long stratus bands lit from below; cloud base y aligned on 1-2 levels (a cloud deck), not scattered |
| fBm / domain-warped noise for fields and meadows | large-scale patches (mown stripes, shadows of clouds, colour variation) | ms | replace per-pixel flecks by 3-6 large value patches of the ground (cloud shadows) at 1/3-1/2 of the ground width; flecks only in the near band (rule R3) |

## 4. The model-free picture critic (Tier 2 for whole pictures, extends bench/figcritic)

Design follows figcritic's existing pattern: statistics + DEV ranges from licensed references per (style, category),
IN when inside [min - 15 % span, max + 15 % span], a heldout split, a missing core input = FAIL, never one blended
score (the copy17 studies showed global scores are lenient and hide the failing term). Proposed module
bench/figcritic/picture.py with a `scene` mode in cli.py and ranges in tier2_picture_dev.json.

Inputs: rgb (pixel art first reduced to its native grid with figcritic.imgio.native, then measured at 256 px on the
long side), and the RENDERER'S CLAIM written next to the image (IMG.scene.json / .npz, the way bench.figcritic.render
writes lm.json for portraits): subject mask (G.obj of the subject entity), focal map (G.focal), horizon row, plane map,
emitter ids (moon, sun, lamps, windows). Terms that need the claim are skipped (and the row flagged) when it is absent.

Notation: L, a, b = OKLab; C = sqrt(a^2 + b^2); h = atan2(b, a); Lq = Gaussian(L, sigma 0.012 W) (the squint);
M = subject mask; F = focal > 0.8; ring(M) = dilate(M, 0.05 W) minus M.

Gated terms (G), with the provisional band and the knob or rule that addresses a failure:

| term | formula | band (provisional) | ours p10 / med / p90 | Met p10 / med / p90 | style-robust? | fix |
|---|---|---|---|---|---|---|
| v_range (G) | q98(Lq) - q2(Lq) | >= 0.35 (night >= 0.25) | .34 / .49 / .64 | .29 / .43 / .62 | yes | R2, plan_value |
| v3_min_gap (G) | 1D 3-means on Lq, smallest gap between centres | >= 0.10 | .10 / .14 / .19 | .07 / .12 / .20 | yes | R2 |
| v3_dom | largest 3-band share | info | .41 / .50 / .61 | .39 / .48 / .66 | yes | - |
| subject_break (G, claim) | abs(mean Lq[M] - mean Lq[ring]) and notan-class disagreement on the ring | >= 0.15 and >= 60 %; FAIL < 0.08 | not run on pixel renders (no claim written yet) | - | yes | R2 |
| focal_lift (G, claim) | sum S[M] / mean(M), S = saliency (below) | >= 1.5 (>= 1.2 with the soft G.focal halo) | G-buffer renders: .95 / 1.18 / 1.42 | - | yes | R1, R3 |
| competitor (G, claim) | max S at local maxima (window 0.2 n) outside dilate(M), / max S[M]; report its object id | <= 0.7 | not run (needs M) | - | yes | R1 |
| sal_sky | saliency mass in the top quarter | info; > 0.28 flags emitter competition | .10 / .22 / .30 | .16 / .22 / .30 | yes | R1 |
| sal_border (G) | saliency mass in the outer 1/16 frame strip | <= 0.30 | .14 / .18 / .23 | .15 / .24 / .37 | partly (scans have frames) | R4 |
| tex_focus (G, claim) | mean T[F] / mean T[not F], T = Gaussian(abs(L - Lq), 0.012 W) | >= 1.2 | G-buffer renders: .92 / 1.95 / 3.65 | - | yes (relative) | R3 |
| near_far (G, outdoor) | mean 9 px local std of L in the bottom 15 % / in the H/16 band starting 3 % H below the horizon | >= 0.8 | outdoor .48 / .80 / 1.52 | .72 / .96 / 1.40 | yes | R3, R5, plan_veil |
| spec_slope (G) | slope of log radial power spectrum, 128 px Hann-windowed grey, f in 4..50 | -2.6 .. -1.65 | -2.41 / -2.02 / -1.69 | -2.80 / -2.34 / -1.66 | mostly (pixel blocks flatten it a little: measure on the native grid) | R8 |
| harmony (G) | Cohen-Or template distance, deg (section 2) | <= 1.5 (sunset / multi-light <= 2.5) | .01 / .62 / 2.10 | .00 / .16 / 1.99 | yes | R7 |
| layer_cake | sum over E of abs(dL/dy) / (abs(dL/dx) + abs(dL/dy)), E = abs(Sobel L) > 0.08 | info; > 0.62 flags band pictures | .46 / .55 / .66 | .42 / .50 / .56 | partly | R10, R4 |
| colours95 (G, per style) | colours (5-bit) covering 95 % of the native-grid pixels | pixel scene 12-24 | 18 / 28 / 34 | 88 / 367 / 939 | NO: per style only | R9 |
| sal_top5 | saliency mass in the top 5 % pixels | info | .12 / .16 / .21 | .08 / .11 / .16 | yes | - |
| thirds (Liu E_RT) | sum S exp(-d^2 / (2 x 0.17^2)), d to the nearest power point | info (centred designs are legitimate: mood.sym) | .49 / .55 / .59 | .42 / .50 / .57 | yes | R4 |
| balance (Arnheim) | abs(sum_i w_i (x_i - 0.5)), w_i = A_i (abs(L_i - L_ring) + 0.5 C_i)(1 + 0.3 iso_i)(1 + 0.2 (0.5 - y_i)) over the 5 largest value masses | info until calibrated | not run | - | yes | R4 |
| edge_density, fractal_D, compress, hard-edge share, edge-density-at-saliency | | never gate across styles | see "tested and not supported" | | NO | - |

Saliency S (both halves on a 64 x 64 thumbnail, normalised to sum 1):
- spectral residual (Hou-Zhang 2007): A = log abs(FFT(I)), R = A - box3(A), S1 = abs(IFFT(exp(R + i phase)))^2,
  Gaussian 2.5 px. Pad the thumbnail by reflection (n/4) before the FFT and crop after: without padding, the FFT's
  periodicity puts the peak on the frame border (it did on 8 of 56 renders in my first run).
- Itti-lite (Itti-Koch-Niebur 1998): for channel c in (L weight 1, a 0.5, b 0.5) and scale pairs (1, 4), (1, 8), (2, 8):
  abs(G_s1 c - G_s2 c), divided by its max and multiplied by (1 - mean of local maxima above 0.1 max / max)^2 (Itti's
  N operator, simplified), summed, Gaussian 1.5 px.
- S = 0.5 S1 + 0.5 S2.

Verdict: PASS when every gated term is IN; the report lists OUT terms ordered by distance outside the band, each with
its fix (last column). Cost: 60 ms per 256 px image on one core, so the critic can run inside R4's search on 128 px
renders and on every bench sweep.

Validation plan (needs a lead decision; not done here): (1) ablations already scriptable (PYDRAW_EXP plan=0/1,
director=0, midplane=0, fgframe=0, atmos=0) must move the matching terms the right way; (2) the copy19 lanes' Copy A
vs Copy B pairs: Copy B must pass more terms; (3) a matched reference corpus (CC0 pixel-art / illustrated scenes of our
categories, dev / heldout per style) must pass >= 85 % of its own heldout terms, or the bands are too tight.

## 5. Per-render diagnosis (w16 at 256 px; prompts from out/waves_page/prompts.json)

Flags are terms outside the provisional bands of section 4 (thresholds: v_range < .35, v3gap < .10, sky saliency
> .28, border saliency > .22, spectral slope > -1.65, harmony > 2 deg, colours95 > 40, layer_cake > .62, >= 9 saliency
peaks, outdoor near/far < .6; "lift" and "tex@focus" are measured on the matching smooth G-buffer render with its
G.focal map, whose layout differs from the pixel render, so they are indicative only). "What the eye sees" is from the
contact sheet and the saliency overlays. Rules refer to R1-R10 above.

| # | prompt | measured flags (outside provisional bands) | what the eye sees | rules |
|---|---|---|---|---|
| 0 | a girl walking her dog in the park | harmony 2.4 | dog reads as a brown blob against busy ground; sunset sky and city band compete; two subjects equal weight | R7 |
| 1 | an old man reading a newspaper on a bench | near/far 0.48, layers 0.72 | bench cut by the right frame edge (saliency peak on the border); man tiny; identical clouds | R10/R4 R3/R5 R5 |
| 2 | a horse galloping across a field | harmony 2.9, near/far 0.60 | horse fine; harmony residual from magenta sky vs green field | R3/R5 R7 |
| 3 | a chef cooking in a kitchen | - | chef centred, checker floor is the loudest texture | - |
| 4 | a cat sleeping on a windowsill | - | cat on the sill reads, but the right window is the brightest shape; empty rug fills the lower half | R10 |
| 5 | a mother hugging her child | - | figures merge into one dark mass; identical clouds | R5 |
| 6 | a knight holding a sword in front of a castle | - | knight and castle same value; foreground grass tuft fine | - |
| 7 | a cozy cabin in a snowy forest at night | - | cabin windows strong; tree trunks a flat dark curtain (no depth) | - |
| 8 | a portrait of an old fisherman with a grey beard | v3gap 0.10 | portrait: low value gap (hat, face, background all mid-warm) | R2 |
| 9 | a young woman with red hair in a green dress | sky sal 0.30 | woman fine; mountains = repeated identical triangles; sun and clouds compete (sky saliency .30) | R1 R5 R6 |
| 10 | a smiling girl holding a sunflower | near/far 0.48 | girl centred on a path vanishing point; city band; flat field stripes | R3/R5 |
| 11 | a knight in shining armor standing proudly | harmony 4.6 | sunset sky magenta + blue knight: harmony residual 4.6 deg | R7 |
| 12 | an old woman knitting in a rocking chair | - | rug + room fine, figure small, window brightest | - |
| 13 | a boy in a yellow raincoat | - | boy reads (yellow), empty field, repeated clouds | R5 |
| 14 | a wizard with a long white beard and a blue hat | - | wizard good silhouette; clouds repeated | R5 |
| 15 | a mountain lake at sunrise | border 0.23, harmony 6.2, tex@focus 0.88, layers 0.66 | mountain row = identical peaks; reflection doubles the zigzag; harmony 6.2 deg (pink sky vs green shore) | R1/R4 R10/R4 R3 R6 R7 |
| 16 | a waterfall in a green forest | sky sal 0.33, border 0.24, lift 0.86, tex@focus 0.84, near/far 0.38, peaks 9 | texture strongest outside the focus (G-buffer focal lift .86); waterfall centred left; light shafts compete | R1 R1/R3 R1/R4 R3 R3/R4 R3/R5 |
| 17 | rolling green hills with a winding river | border 0.23, peaks 10 | identical peaks; river runs off the bottom edge (border saliency); clouds repeated | R1/R3 R1/R4 R5 R6 |
| 18 | a pine forest in autumn | sky sal 0.37, border 0.28, slope -1.56, lift 0.67, tex@focus 0.51 | no focal point: uniform trunks and litter (focal lift .67, slope -1.56 = noisy) | R1 R1/R4 R3 R3/R4 R8 |
| 19 | a quiet beach with palm trees at sunset | v_range 0.34, layers 0.65 | palms tiny, sun the only focus; beach texture uniform | R10/R4 R2 |
| 20 | a snowy mountain valley with a wooden cabin | near/far 0.48, layers 0.63 | cabin big and centred; mountains repeated; near band low contrast | R10/R4 R3/R5 R6 |
| 21 | a field of wildflowers under a blue sky | border 0.22, lift 0.88, tex@focus 0.93 | flowers one size from front to horizon; no subject (focal lift .88) | R1/R4 R3 R3/R4 R5 |
| 22 | a red fox sitting in the snow | v3gap 0.09 | fox on white: low value gap inside the fox (v3 gap .09); good notan otherwise | R2 |
| 23 | a horse grazing in a meadow | - | horse head cut by the bottom frame; repeated clouds | R4 R5 |
| 24 | an owl perched on a branch at night | v_range 0.25, v3gap 0.07, sky sal 0.37, slope -1.61, near/far 0.57 | owl body = background value; moon and eyes are the saliency winners; v_range .25 | R1 R2 R3/R5 R8 |
| 25 | a deer standing in a misty forest | border 0.23 | mist works; deer is mid-value on mid-value | R1/R4 |
| 26 | a ginger cat sleeping on a windowsill | - | same layout as 4 (cat on sill), rug dominates | R10 |
| 27 | a golden retriever running on the beach | layers 0.64 | dog reads; horizon band busy | R10/R4 |
| 28 | a family of ducks swimming on a pond | layers 0.66 | ducks fine; tree row of identical blobs; band composition (layer cake .66) | R10/R4 R6 |
| 29 | a brown bear catching a fish in a river | v_range 0.21, v3gap 0.07, sky sal 0.30, border 0.23, slope -1.43, layers 0.64 | bear dark on dark water, fish glitter + moon win; v_range .21 | R1 R1/R4 R10/R4 R2 R8 |
| 30 | a cozy living room with a fireplace | layers 0.66 | fire is the winner (good), but the room is a frontal wall; layer cake .66 | R10 R10/R4 |
| 31 | a kitchen with copper pots and a window | colours 110, layers 0.62 | pots fine; 110 colours (smooth ramps unsnapped) | R10/R4 R9 |
| 32 | a library with tall bookshelves and a reading chair | harmony 2.1, lift 0.94 | shelves fill the frame evenly, no focus (focal lift .94); near_far .24 | R10 R3/R4 R7 |
| 33 | a bedroom at night lit by a bedside lamp | layers 0.67 | lamp + window compete; empty table | R10 R10/R4 |
| 34 | a little bakery with bread on the shelves | border 0.24, tex@focus 1.00, peaks 12 | bread loaf reads; shelves + checker floor equally loud (12 saliency peaks) | R1/R3 R1/R4 R10 R3 |
| 35 | an artist's studio with an easel | sky sal 0.33 | easel reads; framed paintings on the wall compete | R1 R10 |
| 36 | a bowl of fruit on a wooden table | colours 93 | fruit bowl good value design; 93 colours | R9 |
| 37 | a vase of red roses on a table | - | roses fine, vase is the brightest shape | - |
| 38 | a teapot and two cups on a tablecloth | - | teapot good; tablecloth folds as spikes | - |
| 39 | a stack of old books and a candle | v_range 0.31, colours 78, layers 0.72 | candle + books good low key; v_range .31 | R10/R4 R2 R9 |
| 40 | a basket of apples in the grass | harmony 2.6, near/far 0.49 | basket huge and centred; flower dots one size | R3/R5 R5 R7 |
| 41 | a glass bottle and lemons on a windowsill | colours 108 | bottle and lemons small in a big empty window | R9 |
| 42 | a girl reading a book under a big oak tree | - | tree crown a flat green slab; girl small | R6 |
| 43 | an old man feeding pigeons in the park | - | man reads; autumn trees row; pigeons tiny | - |
| 44 | children building a sandcastle on the beach | - | good: figures + castle; horizon dead flat | - |
| 45 | a fisherman in a small boat on a calm lake | v_range 0.34, layers 0.71 | boat good; sunset reflections busy; v_range .34 | R10/R4 R2 |
| 46 | a farmer walking with his cow down a country road | lift 0.95, near/far 0.55 | cow + farmer same weight; path to a vanishing point between them | R3/R4 R3/R5 |
| 47 | a couple having a picnic by a river | - | picnic small and low; river fine | - |
| 48 | a knight riding a horse toward a castle | v_range 0.31, near/far 0.23 | knight-on-horse dark on dark castle; moon top-right is a competing peak; near_far .23 | R1 R2 R3/R5 |
| 49 | a boy flying a kite on a hill | harmony 2.1 | good silhouette, kite reads; harmony 2.1 | R7 |
| 50 | a cottage in the woods on a snowy night | - | cottage centred; windows win (good); snow plane empty | - |
| 51 | a city street in the rain at night | v_range 0.21, v3gap 0.07, slope -0.85 | rain + window dots everywhere: spectral slope -0.85 (noise); v_range .21; no focal point | R2 R8 |
| 52 | a lighthouse in a storm | near/far 0.26 | lighthouse reads; sea and sky one value | R3/R5 |
| 53 | a full moon over a quiet village | border 0.23, slope -1.60, tex@focus 0.89, peaks 11 | moon wins over the village (expected) but 11 saliency peaks; slope -1.60 | R1/R3 R1/R4 R3 R8 |
| 54 | a foggy morning on a farm | v3gap 0.06, border 0.44, lift 0.85, tex@focus 0.50 | fog flattens everything incl. the farm; v3 gap .06; saliency on the bottom grass fringe (border .44) | R1/R4 R2 R3 R3/R4 |
| 55 | a rainbow over a green valley after the rain | sky sal 0.31, lift 0.86, tex@focus 0.91 | rainbow + repeated peaks; focal lift .86 | R1 R3 R3/R4 R6 |

## 6. Measurement recipes (copy-paste level; full code in pcritic.py)

```python
L = oklab(rgb)[..., 0]; W = L.shape[1]
Lq = ndi.gaussian_filter(L, .012 * W)                                  # squint
v_range = np.quantile(Lq, .98) - np.quantile(Lq, .02)
c3, a3 = kmeans1(Lq.ravel()[::7], 3); v3_min_gap = np.diff(np.sort(c3)).min()
S = .5 * spectral_residual(L) + .5 * center_surround(lab)              # 64 x 64, sums to 1
focal_lift = S[M64].sum() / M64.mean()                                 # M64 = subject mask at 64 px
T = ndi.gaussian_filter(np.abs(L - Lq), .012 * W); tex_focus = T[F].mean() / T[~F].mean()
lc = local_std(L, 9); hz = 15%H + argmax(mean(|dL/dy|, axis=1)[15%H:85%H])
near_far = lc[int(.85 * H):].mean() / lc[hz + H // 32: hz + H // 32 + H // 16].mean()
th = hann2d(128) * (grey128 - grey128.mean()); P = |fftshift(fft2(th))|^2
spec_slope = polyfit(log f, log radial_mean(P)(f), 1)[0] for f in 4..50
harmony = min over 7 templates x 72 rotations of sum(hist72 * arc_outside) / sum(hist72), hist weighted by min(1, C/.2)
```

Primitive timings measured on this box (numpy / scipy, one thread):

| primitive | 512 px | 1024 px |
|---|---|---|
| XDoG | 16 ms | 85 ms |
| structure tensor | 44 ms | 264 ms |
| flow LIC 2 x 10 steps (FDoG / flow smoothing) | 369 ms | 1.44 s |
| generalised Kuwahara r6, 8 sectors (spatial convolution; FFT would be faster) | 1.12 s | 3.13 s |
| guided filter r8 (bilateral stand-in) | 33 ms | 154 ms |
| spectral residual on a 64 px thumbnail | 0.1 ms | 0.1 ms |
| SLIC-like superpixels, 5 iterations (on a 256 / 512 px input) | 239 ms | 833 ms |
| grid hydraulic erosion 256 x 256 x 200 iterations | 489 ms | - |
| space colonisation, 600 attractors | 26 ms | - |
| whole prototype critic, 256 px | 60 ms | - |
| pydraw warm pixel render (for scale) | 7.8 s | - (1.8 s at 128 px) |

## Sources

NPR
- Haeberli, P. "Paint by numbers: abstract image representations", SIGGRAPH 1990. https://doi.org/10.1145/97880.97902
- Hertzmann, A. "Painterly rendering with curved brush strokes of multiple sizes", SIGGRAPH 1998.
  https://doi.org/10.1145/280814.280951 ; "Paint by relaxation", CGI 2001.
- Collomosse, J., Hall, P. "Painterly rendering using image salience", Eurographics UK 2002 (from memory).
- Curtis, C., Anderson, S., Seims, J., Fleischer, K., Salesin, D. "Computer-generated watercolor", SIGGRAPH 1997.
  https://grail.cs.washington.edu/projects/watercolor/
- Bousseau, A., Kaplan, M., Thollot, J., Sillion, F. "Interactive watercolor rendering with temporal coherence and
  abstraction", NPAR 2006. https://hal.inria.fr/inria-00510247 (density formula from memory)
- Luft, T., Deussen, O. "Real-time watercolor for animation", J. Comput. Sci. Technol. 2006 (from memory).
- Winkenbach, G., Salesin, D. "Computer-generated pen-and-ink illustration", SIGGRAPH 1994.
  https://doi.org/10.1145/192161.192184 ; "Rendering parametric surfaces in pen and ink", SIGGRAPH 1996.
- Salisbury, M., Anderson, S., Barzel, R., Salesin, D. "Interactive pen-and-ink illustration", SIGGRAPH 1994;
  Salisbury, Wong, Hughes, Salesin "Orientable textures for image-based pen-and-ink illustration", SIGGRAPH 1997.
- Hertzmann, A., Zorin, D. "Illustrating smooth surfaces", SIGGRAPH 2000. https://mrl.cs.nyu.edu/publications/illustrating-smooth/
- Praun, E., Hoppe, H., Webb, M., Finkelstein, A. "Real-time hatching", SIGGRAPH 2001.
- DeCarlo, D., Finkelstein, A., Rusinkiewicz, S., Santella, A. "Suggestive contours for conveying shape",
  SIGGRAPH 2003. https://gfx.cs.princeton.edu/proj/sugcon/
- Judd, T., Durand, F., Adelson, E. "Apparent ridges for line drawing", SIGGRAPH 2007.
- Lee, Y., Markosian, L., Lee, S., Hughes, J. "Line drawings via abstracted shading", SIGGRAPH 2007.
- DeCarlo, D., Santella, A. "Stylization and abstraction of photographs", SIGGRAPH 2002.
  https://doi.org/10.1145/566654.566650
- Winnemoller, H., Olsen, S., Gooch, B. "Real-time video abstraction", SIGGRAPH 2006; Winnemoller, Kyprianidis,
  Olsen "XDoG: an extended difference-of-Gaussians compendium", Computers & Graphics 2012.
- Kang, H., Lee, S., Chui, C. "Coherent line drawing", NPAR 2007.
- Kyprianidis, J. E., Kang, H., Dollner, J. "Image and video abstraction by anisotropic Kuwahara filtering", CGF 2009;
  Kyprianidis, Collomosse, Wang, Isenberg "State of the 'art': a taxonomy of artistic stylization techniques for
  images and video", IEEE TVCG 2013. https://doi.org/10.1109/TVCG.2012.160
- Papari, G., Petkov, N., Campisi, P. "Artistic edge and corner enhancing smoothing", IEEE TIP 2007 (generalised
  Kuwahara).
- Lake, A., Marshall, C., Harris, M., Blackstein, M. "Stylized rendering techniques for scalable real-time 3D
  animation", NPAR 2000; Decaudin, P. "Cartoon-looking rendering of 3D scenes", INRIA RR-2919, 1996.
- Barla, P., Thollot, J., Markosian, L. "X-Toon: an extended toon shader", NPAR 2006.
- Gerstner, T., DeCarlo, D., Alexa, M., Finkelstein, A., Gingold, Y., Nealen, A. "Pixelated image abstraction",
  NPAR 2012. https://gfx.cs.princeton.edu/pubs/Gerstner_2012_PIA/
- Kopf, J., Lischinski, D. "Depixelizing pixel art", SIGGRAPH 2011.
- Inglis, T., Kaplan, C. "Pixelating vector line art", NPAR 2012; Inglis, Vogel, Kaplan "Rasterizing and
  antialiasing vector line art in the pixel art style", NPAR 2013.
- Strassmann, S. "Hairy brushes", SIGGRAPH 1986; Baxter, W. et al. "dAb: interactive haptic painting with 3D virtual
  brushes", SIGGRAPH 2001; Sousa, M. C., Buchanan, J. "Computer-generated graphite pencil rendering of 3D polygonal
  models", Eurographics 1999.

Composition and aesthetics
- Birkhoff, G. D. "Aesthetic Measure", Harvard 1933. Rigau, J., Feixas, M., Sbert, M. "Informational aesthetics
  measures", IEEE CG&A 2008. Machado, P., Cardoso, A. "Computing aesthetics", SBIA 1998.
- Liu, L., Chen, R., Wolf, L., Cohen-Or, D. "Optimizing photo composition", CGF (Eurographics) 2010.
  https://doi.org/10.1111/j.1467-8659.2009.01616.x (sigma values from memory)
- Itti, L., Koch, C., Niebur, E. "A model of saliency-based visual attention for rapid scene analysis", IEEE PAMI 1998.
- Hou, X., Zhang, L. "Saliency detection: a spectral residual approach", CVPR 2007.
- Achanta, R., Hemami, S., Estrada, F., Susstrunk, S. "Frequency-tuned salient region detection", CVPR 2009.
- Dow, A. W. "Composition", 1899 (public domain; notan chapters). https://www.gutenberg.org/ebooks/ (search "Dow
  Composition"; from memory)
- Matsuda, Y. "Color design", Asakura Shoten 1995 (via Tokumaru, M., Muranaka, N., Imanishi, S. "Color design
  support system considering color harmony", FUZZ-IEEE 2002). Cohen-Or, D., Sorkine, O., Gal, R., Leyvand, T., Xu, Y.
  "Color harmonization", SIGGRAPH 2006. https://igl.ethz.ch/projects/color-harmonization/
- Ou, L.-C., Luo, M. R. "A colour harmony model for two-colour combinations", Color Res. Appl. 2006.
- Itten, J. "The Art of Color", 1961. Arnheim, R. "Art and Visual Perception", 1954 (visual weight; from memory).
- Spehar, B., Clifford, C., Newell, B., Taylor, R. "Universal aesthetic of fractals", Computers & Graphics 2003.
- Redies, C., Hasenstein, J., Denzler, J. "Fractal-like image statistics in visual art: similarity to natural
  scenes", Spatial Vision 2007; Graham, D., Field, D. "Statistical regularities of art images and natural scenes",
  Spatial Vision 2007.
- Merrell, P., Schkufza, E., Li, Z., Agrawala, M., Koltun, V. "Interactive furniture layout using interior design
  guidelines", SIGGRAPH 2011. Yu, L.-F., Yeung, S.-K., Tang, C.-K., Terzopoulos, D., Chan, T., Osher, S. "Make it
  home: automatic optimization of furniture arrangement", SIGGRAPH 2011.

Procedural nature
- Runions, A., Lane, B., Prusinkiewicz, P. "Modeling trees with a space colonization algorithm", Eurographics NPH 2007.
- Prusinkiewicz, P., Lindenmayer, A. "The Algorithmic Beauty of Plants", 1990. http://algorithmicbotany.org/papers/#abop
- Musgrave, F. K., Kolb, C., Mace, R. "The synthesis and rendering of eroded fractal terrains", SIGGRAPH 1989.
  Mei, X., Decaudin, P., Hu, B.-G. "Fast hydraulic erosion simulation and visualization on GPU", PG 2007.
- Gardner, G. "Visual simulation of clouds", SIGGRAPH 1985.

Calibration images (Met Open Access, all `isPublicDomain` = CC0; 512 px web images, study and measurement only,
never in generation; files in the scratchpad, not committed):
- Edgar Degas "Landscape" 1892, https://www.metmuseum.org/art/collection/search/359362
- Albrecht Altdorfer "Landscape with a Double Spruce" ca. 1521-22, https://www.metmuseum.org/art/collection/search/336259
- Sesson Shūkei 雪村周継 "Gibbons in a Landscape" ca. 1570, https://www.metmuseum.org/art/collection/search/44696
- Paul Cézanne "Still Life with Apples and a Pot of Primroses" ca. 1890, https://www.metmuseum.org/art/collection/search/435882
- Luis Meléndez "The Afternoon Meal (La Merienda)" ca. 1772, https://www.metmuseum.org/art/collection/search/437053
- Vincent van Gogh "Irises" 1890, https://www.metmuseum.org/art/collection/search/436528
- Joos van Cleve "The Crucifixion with Saints and a Donor" ca. 1520, https://www.metmuseum.org/art/collection/search/436792
- Paul Cézanne "Madame Cézanne (Hortense Fiquet, 1850-1922) in a Red Dress" 1888-90, https://www.metmuseum.org/art/collection/search/435876
- Suzuki Harunobu "Night Rain at the Double-Shelf Stand, from the series Eight Parlor Vie" ca. 1766, https://www.metmuseum.org/art/collection/search/37145
- Joseph Wright (Wright of Derby) "Virgil's Tomb by Moonlight, with Silius Italicus Declaiming" 1779, https://www.metmuseum.org/art/collection/search/441769
- Rosa Bonheur "The Horse Fair" 1852-55, https://www.metmuseum.org/art/collection/search/435702
- Han Gan "Night-Shining White" ca. 750, https://www.metmuseum.org/art/collection/search/39901
- Sir Joshua Reynolds "Captain George K. H. Coussmaker (1759-1801)" 1782, https://www.metmuseum.org/art/collection/search/437447
- unidentified "Vaishravana, the Guardian of Buddhism and Protector of Riches" 15th century, https://www.metmuseum.org/art/collection/search/854908
- Studio of Kano Takanobu "The Thirty-Six Poetic Immortals" early 17th century, https://www.metmuseum.org/art/collection/search/910555
- Katsushika Hokusai "Under the Wave off Kanagawa (Kanagawa oki nami ura), or The Great Wave" ca. 1830-32, https://www.metmuseum.org/art/collection/search/39799
- Théodore Rousseau "The Forest in Winter at Sunset" ca. 1846-67, https://www.metmuseum.org/art/collection/search/438816
- Gerard David "The Rest on the Flight into Egypt" ca. 1512-15, https://www.metmuseum.org/art/collection/search/436101
- Piero di Cosimo (Piero di Lorenzo di Piero d'Antonio) "A Hunting Scene" ca. 1494-1500, https://www.metmuseum.org/art/collection/search/437283
- Thomas Gainsborough "Cottage Children (The Wood Gatherers)" 1787, https://www.metmuseum.org/art/collection/search/436440
- Jules Bastien-Lepage "Joan of Arc" 1879, https://www.metmuseum.org/art/collection/search/435621
- Pieter Bruegel the Elder "The Harvesters" 1565, https://www.metmuseum.org/art/collection/search/435809
- Clara Peeters "A Bouquet of Flowers" ca. 1612, https://www.metmuseum.org/art/collection/search/827660
- Edgar Degas "A Woman Seated beside a Vase of Flowers (Madame Paul Valpinçon?)" 1865, https://www.metmuseum.org/art/collection/search/436121
- unidentified "Amitabha, the Buddha of the Western Pure Land (Sukhavati)" ca. 1700, https://www.metmuseum.org/art/collection/search/72419
- James McNeill Whistler "Nocturne (Nocturne: The Thames at Battersea)" 1878, https://www.metmuseum.org/art/collection/search/337702
- Unidentified artist "Wild geese descending to sandbar" late 15th-early 16th century, https://www.metmuseum.org/art/collection/search/39888
- Joachim Patinir "The Penitence of Saint Jerome" ca. 1515, https://www.metmuseum.org/art/collection/search/437261
- Goya (Francisco de Goya y Lucientes) "Manuel Osorio Manrique de Zuñiga (1784-1792)" 1787-88, https://www.metmuseum.org/art/collection/search/436545
- Albrecht Dürer "Adam and Eve" 1504, https://www.metmuseum.org/art/collection/search/336222
- Gustave Courbet "Young Ladies of the Village" 1851-52, https://www.metmuseum.org/art/collection/search/438820
- Rogier van der Weyden "Francesco d'Este (born ca. 1429, died after 1486)" ca. 1460, https://www.metmuseum.org/art/collection/search/437487

