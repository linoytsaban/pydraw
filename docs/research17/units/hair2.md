<!-- wave 17 unit research round 2 (web, 2026-12-01) -->
# Hair, round 2: how artists build hair, and how to rebuild ours in code

Extends head_neck_hair.md R26-R30 (read that first; not repeated here). Rules here are H2-1..H2-30.
Units: head height H = 1 (hair.py frame: y up, z face-forward). "my estimate" = not from a source.

## 0. What I read (honest access log)
Read in full (page text via fetch):
- Proko "How to Draw Hair" lesson notes (proko.com/course-lesson/how-to-draw-hair/notes).
- Proko "How to Sculpt Hair" notes (short page; the course body is paywalled, not seen).
- Clip Studio: Laovaan "Anime Hair Tutorial for Beginners" (clipstudio.net/how-to-draw/archives/171638);
  "The Science behind HAIR highlight" (tips.clip-studio.com/.../articles/6042).
- AnimeOutline: "How to Shade Anime Hair" (?p=7753), "Anime Ponytail" (how-to-draw-anime-ponytail-hair),
  "Anime and Manga Hair - Female" (?p=356), "Anime Hair Buns" (?p=12445).
- Tuts+ "How to Draw Anime Hair" (cms-31965) and "How to Draw Natural Afro-Textured Hair" (cms-31661).
- My Modern Met "How to Draw Different Kinds of Hair"; Skyrye "How to Draw Hair: Mass, Value...".
- 80.lv "Guide: Sculpting Stylized Hair in ZBrush" (full); 80.lv Blender geometry-nodes hair and Maya
  "stylized hair look like curves" (both thin: the method lives in videos/.blend files I could not open).
- Slynyrd Pixelblog 29 "Anime Faces and Hair" (text is thin; the method is in GIFs, not readable).
- BuskHusker GBA portrait tutorial (feuniverse.us) - palette/shade rules.
- Scheuermann, "Hair Rendering and Shading", GDC 2004 slides (PDF, text extracted, shader code read).
- pbrt-v4 "Scattering from Hair" (pbr-book.org) - numeric values only.
Search snippets only (not opened): Proko real-time demo, Clip Studio 162964 (bang shadow layer),
OpenGameArt "chapter 7 textures and dithering" (403 on fetch), Pixel Grimoire #4 (terminator), braid
tutorials (Art in Context, wikiHow, My Modern Met), Norwood scale (Wikipedia, Healthline, WebMD),
Steve James ZBrushCore hair (Wacom), Polycount hair thread, Beganska Skillshare hair class.
Could not access: Marco Bucci, Sinix, Ross Draws, Sycra, ctrl+paint (video-only; searches surfaced no
text notes), Loomis's own hair text (only secondary Loomis-method pages), saint11 / Lospec hair (no
hair-specific page found), Disney artist-friendly hair paper (PDF >10 MB), Arcane breakdowns (none found).
No source gave the "3-7 masses" count from the brief; it stays a brief-level/my-estimate number.

## 1. Fundamentals (every style)
H2-1 Volume first, strands last. Proko: "think of the hair as a 3 dimensional form", "design them as
  volumes, not strands"; a lock is "a ribbon with thickness" with shadow, halftone and highlight. Hair groups
  "wrap around the form underneath and inherit the same light patterns". Strands are the LAST step.
  Proko sculpt: "clumps or chunks rather than individual strands", block in primary forms first.
H2-2 Hierarchy. Polycount/Beganska (snippets): primary forms make the silhouette, then secondary; Beganska
  separates the hair's global (primary) direction from each group's direction. Laovaan (full) builds 3
  layers: back silhouette, front strands from the root spot, then shorter strands on top. My estimate for
  code: 3-7 masses -> 4-8 clumps per mass -> 0-2 stray wisps per clump, never more.
H2-3 Hair stands off the skull. Tuts+ anime: sketch "a simple helmet shape first to mark how far hair sits
  above the skull"; SHORT hair "can have a lot of volume on top"; straight long hair needs little extra
  height. My Modern Met: "the longer the hair is, the closer it tends to sit on the head". Skyrye: the outer
  silhouette is larger than the skull but must appear to grow from its surface. No source gives a number.
  My estimate: lift at crown 0.06-0.12 H (short/curly up to 0.15), temples 0.02-0.04, long-hair crown 0.04-0.07.
H2-4 Root spot, parting, flow. Laovaan: mark a root spot (centre, to one side, or a part line); back-layer
  lines aim at it "like a fountain"; front strands run outward from it toward the forehead. Slynyrd: flow
  lines "usually stem from a cowlick towards the back of the head". Clip Studio 6042: planes follow growth
  from the crown; draw a few lines from the crown outward first. Afro (Tuts+): direction from hairline and
  parting; randomised lines look chaotic.
H2-5 Silhouette = lock ends. AnimeOutline ponytail: tail ends in "a few pointed clumps of varying sizes,
  curving in different directions"; long hair splits "into smaller clumps toward the ends". Laovaan: vary
  thickness and curvature, a few outliers; nearer strands thicker, edge strands smaller. Proko: "stray
  strands to soften the hair-to-background edge", vary edges. Skyrye: strays only at the silhouette and in
  highlights, "no more than five to eight per area", start inside the mass and run past the edge.
H2-6 Shadow design. Proko: shadows are flat graphic shapes, "connect as many shadow shapes as you can"
  (else "too many floating shapes"), low texture/contrast in shadow; halftones carry the texture.
  Skyrye: shadow under layers, behind ears, at nape; "the receding layer goes significantly darker".
  AnimeOutline: back hair near the neck is "enclosed ... like a tent" - shade heavily or fully.
H2-7 Highlight is a BAND. Clip Studio 6042: anisotropic specular; each strand a small cylinder, thousands
  merge into a halo that "circles around the head", follows head curvature, sits on the lit side INSIDE the
  form, never on the edge; moves with the viewer. Skyrye: "must curve with the skull's dome", brightest in the
  centre, fading at the edges; wavy hair breaks the band at each crest; curls scatter highlights on the outer
  surface of each curl. Proko: connect highlights, keep a few isolated, vary length/thickness/edge/value.
H2-8 Hairline join. Proko: the skin join "shouldn't be outlined", use gradation "so the hair doesn't look
  like a wig". Proko sculpt: soften the head-to-hair transition. Afro: vary the hairline line; round or square.
H2-9 Values. Skyrye: exactly 3 zones (highlight band, mid, shadow) before strands.

## 2. Anime / manga
H2-10 Sections: bangs, side locks, back hair (Clip Studio 6019 snippet; AnimeOutline). Draw back hair bottom
  LAST. Back hair "follows the head's shape at a small distance, then widens" behind the shoulders.
H2-11 Clump shape: pointed spikes (long straight: "small pointed clumps" at the front); hime cut = flat
  scissor-cut ends all pointing one way; short messy = outer front clumps stick out sideways. Close a strand
  by joining one line's end to a point just below the next line's end (Tuts+), i.e. tips are V-notches.
H2-12 Parting recipe (Laovaan): curve from the part toward the eye, small pointed strands, close along the
  head; a crescent from the other side of the part down to the ears.
H2-13 Shadows (AnimeOutline, full): ONE shadow tone, hard edges, no gradients; light from above; shade the
  sides and bottom ends of each cone-like clump; a few strokes cutting into big clumps as folds; tip shadow
  on clumps curving inward; ponytail lower part almost fully shaded; curl insides fully shaded; zigzag the
  top edge of the tail shadow. Bang shadow on the forehead: separate darker layer under the bangs (Clip
  Studio 162964, snippet) - in code: bangs polygon shifted down/away from light, intersected with skin.
H2-14 Highlights (AnimeOutline): white; small lines, some joined into small zigzags; ONE main band across the
  forehead plus smaller ones lower on sides/back; lines angled along the flow; curls get single lines near
  the curve edge; buns 1-2 small lines along folds, placed "more randomly".
H2-15 Ponytail: tie behind the head, "slightly to one side" (centred reads as a bump); question-mark shape;
  upper part wider, curving inward; tip = small split. Gathering lines run from hairline to the tie.
H2-16 Bun: oval/sphere "partially hidden behind the head/hair", inner curves like a ball of yarn; a pair of
  larger shadows on its bottom plus narrow ones on down/side folds.
H2-17 Wavy (Tuts+): top straighter (weight), more curves lower; overlap waves; break long lines.

## 3. Stylised 3D (sculpt)
H2-18 80.lv ZBrush (full): rough blockout of chunks first (spheres + Dynamesh; Move/Smooth/Inflate/Pinch),
  check silhouette, THEN strands as tubes along curves (DE_HairTubes curve brush) on top. Too many strands
  = messy, too few = "simple and clay-like"; lines curved and clean; no duplicated strands; asymmetry;
  imply gravity/wind. Steve James (snippet): define major clumps with Dam Standard grooves, then trim the
  bulges between them - i.e. grooves alone are not enough, the lobes must be shaped.
H2-19 Clumps = tapered tubes along curves. Confirmed as the workflow (80.lv x3, Chinese-hairstyle project)
  but no source text gave radius, taper or cross-section numbers. My estimate: ribbon cross-section width:
  thickness 2.5-4 : 1, radius profile r(u) = r0 (1-u)^0.7 with a short root fade-in over u in [0, 0.1].

## 4. Pixel art
H2-20 Shades (GBA tutorial, full): 16-colour portrait palette incl. outline + transparent; skin 5 shades;
  hair "can make great use of a fourth shade"; 5 is the practical max per colour; very dark hair = 2 shades +
  the outline as a third; blonde may borrow skin shades. Outline is the darkest colour. Light almost always
  top right. "Pillowshaded" hair fixed by pulling the first (light) shade to the edges.
H2-21 Shapes (GBA): pixels at the tips of points define sharp locks; curves use only 2 slope lengths, at most
  2:1 alternation; do not let anti-aliasing split the main shade; 1-2 px AA at corners.
H2-22 Process (Slynyrd): flow lines from the cowlick, blob one colour, refine silhouette while adding
  shadows, highlights last. Pixel Grimoire (snippet): few large clusters, no orphan pixels; sharp terminator.
  OpenGameArt (snippet): skip strands, use highlights - each a line or triangle, thickness by hair length.

## 5. Other types
H2-23 Curly/coily (Tuts+ afro, full): Andre Walker types 1 straight - 4 coily, volume rises with type; never
  a perfect circle ("not a plastic sphere"), irregular organic contour; 4A S-curls, 4B Z-shaped coils,
  volume higher, 4C little visible pattern, weight even over the skull; shrinkage = coils look shorter;
  suggest soft clumps, no repeated pattern. My Modern Met: cloud-like bouncy masses from the part. Skyrye:
  each curl a cylindrical tube, shadow inside the curve, C/S shapes not spirals.
H2-24 Braids (snippets, several agree): zigzag guide of stacked V's on a centre line; interlocking
  parenthesis/teardrop sections; small gaps; darken the triangular tuck-under spots; tie at the end.
H2-25 Short male (snippets): front clumps based close to the hairline, then sides, then top/back; lines from
  the part toward the back; fades: sides tight to the scalp, larger looser shapes on top.
H2-26 Balding (Norwood, snippets): 1 none; 2 mild temple recession; 3 deeper M/U/V temples (3-vertex variant
  adds crown); 4 vertex bare; 5 narrower bridge between front and crown loss; 6 temples join vertex; 7 only a
  narrow band at back and sides. Grey/elderly: no artist source found. My estimate: grey = desaturate,
  raise value, lower density (shell thinner, scalp tint showing through at the parting/crown), spec band
  broader and whiter.

## 6. Shading model numbers (for the 3D path)
H2-27 Scheuermann GDC 2004 (slides read): diffuse = lerp(0.25, 1, N.L) (a wrapped N.L; raw Kajiya-Kay
  sin(T,L) "looks too bright without self-shadowing"); strand spec = smoothstep(-1,0,T.H) * pow(sqrt(1-(T.H)^2),
  e); TWO highlights with different colours, exponents and tangent shifts T' = normalize(T + s N); the
  secondary is tinted by hair colour and masked by noise (sparkle); shift jittered by a texture minus 0.5;
  everything times an AO term. Sign caveat: the slides say positive s moves the highlight toward the root, the
  talk text says toward the tip - depends on T's orientation; tune by eye.
H2-28 pbrt-v4: cuticle tilt alpha typically 2 deg (2-4); lobes R, TT, TRT shift by multiples of alpha (TRT
  -4 alpha); roughness beta_m 0.25 ~ human hair (0.1 too shiny, 0.7 too flat); eumelanin 8 black, 1.3 brown,
  0.3 blonde. Practical: primary band (white, sharp) and secondary (hair-coloured, broader) sit apart along
  the strand - that two-band look is what reads as "hair", not plastic.

## 7. Code sketch (a): 3D SDF hair as clumps along a flow field
```python
# 1 shell: the scalp offset surface the hair rests on (hair.py already has skull + _loft)
lift = lerp(t_side, t_top, up01) * style.lift           # H2-3; t_top 0.06-0.12 (my estimate)
shell = lambda p: skull_sdf(p) - lift(p)
# 2 roots: points on the scalp inside the hairline, spaced by blue-noise; part line splits them
roots = poisson_on_scalp(hairline, n=style.n_clumps, part=style.part)
# 3 guide curves: integrate a flow field, collide with the shell
def grow(r):
    side = sign(dot(r - part_pt, part_normal))           # which side of the parting
    d = tangent_away_from(part_line, r) * side           # radiate from parting/crown whorl (H2-4)
    pts = [r]; p = r
    for i in range(n_seg):                               # n_seg 8-14 (my estimate)
        g = clip(i / n_seg * style.gravity, 0, 1)
        d = normalize((1-g)*d + g*DOWN + style.sweep)    # parting flow -> gravity
        d += style.curl_amp * curl_offset(i, style.curl_freq, phase=hash(r))   # waves/curls (H2-17,23)
        p = p + d * seg_len
        p = push_out(p, shell, min_gap=r0*0.8)           # stay outside the offset shell
        pts.append(p)
    return pts
# 4 each clump = tapered ribbon along its polyline
def clump_sdf(q, pts, r0, flat):
    u, seg, fr = closest_on_polyline(q, pts)            # fr = local frame (T, Nsurf, B)
    r = r0 * (1-u)**style.taper * smoothstep(0, .1, u)  # tapered tip, soft root (H2-5, H2-8)
    l = to_frame(q - seg, fr)                           # (along, across, normal)
    return length(vec2(l.across/flat, l.normal)) * flat - r   # ellipse: wide across, thin normal
# 5 union: masses = groups of clumps smoothed together; clumps inside a mass smin k small
hair = smin_k(inner_mass, *[smin_k(*clumps_of_mass(m), k=0.008) for m in masses], k=0.02)
# 6 cut nothing flat: the bottom is the union of tips; never smax against a plane
```
Cost control: bound each clump by an AABB/capsule list; evaluate only clumps whose bound is within the
ray step (40-90 clumps x ~12 segments; my estimate fine in numpy with a bounding pre-pass).
Shading: carry T (clump tangent at closest point) and depth = distance to the outer hair surface into
albedo/shade; AO = exp(-depth/0.03) toward the scalp (inner layer dark, H2-6); diffuse lerp(.25,1,N.L);
two shifted strand specular lobes (H2-27); jitter shift per clump with _hash1(k) (breaks the band into lock
pieces, H2-7, H2-14). Anime cel from 3D: threshold diffuse to one shadow tone, spec>t -> white zigzag band.

## 8. Code sketch (b): 2D path for anime / pixel
```python
mass = offset(head_ellipse, lift_top, lift_side)          # helmet = mass polygon (Tuts+ helmet, H2-3)
locks = []
for k, root in enumerate(part_fan(part_pt, n=style.n_locks)):      # fan from the part (H2-4, H2-12)
    spine = bezier(root, flow_dir(root), end=root + length_k * gravity_bend)   # length_k jittered
    w = lambda u: w0 * (1-u)**0.8 * (1 + .3*sin(3*u+k))   # tapered, irregular (H2-5)
    locks.append(ribbon_polygon(spine, w, tip="point" if not hime else "flat"))
back = union(locks_back) ; front = union(bangs + side_locks)        # sandwich (Laovaan)
silhouette = union(mass, back, front)                                # bottom = lock tips, V notches
shadow = (back_inner) | (bottom 35% of each lock, hard edge) | (bangs shifted (+2,+3) px & skin)  # H2-13
band_y = head_top - 0.28*H (my estimate) ; for each lock: strip at band_y following lock tangent,
         width 0.03 H, edges zigzag with period ~2 lock widths, broken between locks       # H2-14
pixel: quantise to 4 hair shades + outline (darkest); light top-right; force 1-2 px tips at lock
       points; slope runs 1:1,2:1 only; no 1-px orphans; light shade pulled to edges (no pillow) # H2-20-22
```

## 9. Ranked fix list for pydraw hair (most visible first)
1. Replace the sin-phase grooves (_locks/_phase) with real clump ribbons along guide curves (sketch a). The
   flutes come from |sin(n w)| on a cylinder-like phase: that is texture, not form (H2-1, H2-18).
2. Silhouette from tapered lock tips: delete the flat smax cut at y_end; ends = union of tapers with jittered
   lengths, V notches, 1-3 outliers (H2-5). Fixes "flat-cut bottom".
3. Volume above the skull: lift the crown 0.06-0.12 H (style dependent), more for short and curly (H2-3);
   the current shell reads as a skull cap.
4. Flow from parting/whorl to gravity: guide direction from the part line, blend to DOWN by arc length;
   front side locks sweep away from the part and frame the face (H2-4, H2-12).
5. Shading: two-lobe strand specular band on per-clump tangents + depth AO for the dark inner layer
   (H2-6, H2-27); retire the Phong-like plastic look. Albedo per lock value jitter stays, small.
6. Layering: inner back mass (dark) + outer clumps; curtain hair hangs off the outer layer with gaps showing
   the darker inner layer at the sides/nape (H2-6, H2-10).
7. Hairline: roots fade in (r scaled by smoothstep near u=0) and the first row of clumps is thin and sparse;
   colour blends skin->hair over ~0.01-0.02 H (my estimate); no outline in line-art mode (H2-8).
8. Bangs: explicit front locks over the forehead + cast shadow on the forehead in cel/pixel (H2-13).
9. Separate 2D anime/pixel paths (sketch b) rather than posterising the 3D render; pixel needs tip pixels,
   3-4 shades + outline, top-right light (H2-20-22).
10. Style vocabulary: add ponytail, bun, curly, bob, balding (Norwood 1-7) and grey (density + value).

## 10. Six hairstyle recipes (parameter sets; all numbers my estimate, H = 1)
Keys: part (x offset, None=no part), lift (top, side), masses, clumps, len (y of tips, head top ~0.5),
r0 clump radius, flat (width:thickness), taper exp, grav (0 hugs flow, 1 straight down), curl (amp, freq/H),
tip_jit (length jitter), extras.
```python
SHORT_MALE = dict(part=0.07, lift=(0.07, 0.015), masses=4, clumps=60, len=None,   # ends by length 0.08-0.15
                  seg_len=0.02, r0=0.022, flat=2.5, taper=0.6, grav=0.15, curl=(0.0, 0), tip_jit=0.3,
                  sides="tight 0.005-0.01 lift (fade)", front="clumps rooted at hairline, tips up/forward",
                  norwood=0)                                       # H2-25, H2-26
LONG_STRAIGHT = dict(part=0.06, lift=(0.05, 0.03), masses=6, clumps=70, len=-1.5, r0=0.035, flat=3.5,
                     taper=0.8, grav=0.85, curl=(0.0, 0), tip_jit=0.12, frame_locks=2,
                     extras="tips split into 2-3 sub-points; shoulder bend where it rests")  # H2-5, H2-10
SHOULDER_BOB = dict(part=0.07, lift=(0.06, 0.035), masses=5, clumps=55, len=-0.75, r0=0.035, flat=3.0,
                    taper=0.5, grav=0.7, curl=(0.01, 2), tip_jit=0.05,
                    extras="tips curve inward under the jaw (bell); blunt-ish but still notched")
PONYTAIL = dict(part=None, lift=(0.035, 0.015), masses=3, clumps=50, tie=(0.06, 0.18, -0.38),  # off-centre
                gather="all guides end at tie", tail=dict(len=-0.9, r_base=0.09, waist=0.06, clumps=12,
                taper=0.9, shape="question mark: out, then down-in"), bangs=3, tip_jit=0.2)    # H2-15
CURLY = dict(part=0.05, lift=(0.14, 0.10), masses=7, clumps=90, len=-0.55, r0=0.03, flat=1.3,
             taper=0.5, grav=0.35, curl=(0.035, 9), tip_jit=0.3, silhouette="irregular, not a sphere",
             shading="dark inside each coil, highlight specks on outer turns")          # H2-23
BUN = dict(part=None, lift=(0.035, 0.015), masses=3, clumps=45, bun=dict(c=(0.0, 0.42, -0.30), r=0.13,
           squash=(1.0, 0.85, 0.9), wraps=4, half_hidden=True), gather="guides end at bun base",
           strays=4, bangs=2)                                                           # H2-16
```

## 11. Critic checks to add
- Silhouette has >=5 lock tips on long styles and no horizontal run longer than 0.05 H.
- Crown hair top >= skull top + 0.05 H (short/curly >= 0.08).
- Highlight band exists, curves with the dome, broken between clumps, not on the silhouette edge.
- Inner/back hair darker than outer; shadow shapes connected (few islands).
- No outline at the hairline; part visible; flow lines diverge from the part, not parallel verticals.
