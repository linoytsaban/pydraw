<!-- wave 17 unit research (web, 2026-12-01) -->

## pydraw unit study: the STRUCTURE of one hand and one foot

Companion to docs/research17/hands.md. That file covers grips, poses and LOD. This one covers the parts: palm, thumb, finger segments, knuckles, web, nail, wrist, heel, arch, ball, toes and ankle bones. Each rule gives a source and a code sketch. The code uses `pydraw3d/sdf.py` primitives (`capsule`, `rbox`, `ellipsoid`, `smin`, `polygon2d`). "(snippet)" means I saw it only in a search result. "my estimate" means the number is mine.

### What I read
- **Read in full (archive.org OCR text):**
  - Bridgman, *The Book of a Hundred Hands* (1920): every text page.
  - Bridgman, *Constructive Anatomy*: Hand, Wrist, Thumb, Fingers and Foot sections.
  - Loomis, *Drawing the Head and Hands*: plates 77-93 text. The plates themselves are images I could not see.
  - Hampton, *Figure Drawing: Design and Invention*: the hand and foot chapters, pp. 161-215, from the archive.org text PDF.
  - Hogarth, *Drawing Dynamic Hands*: chapters 1-2, plus the thumb, fist, pads and landmarks pages.
- **Read in full (web page via the fetch tool, which returns a summary, so wording may be paraphrased):**
  - Proko: "How to Draw Hands from Imagination", "Details for Realistic Hands", "How to Draw Feet" notes.
  - Tuts+: Medlej, "Human Anatomy Fundamentals: Hands"; "Human Anatomy Fundamentals: Feet"; "How to Draw Anime Hands and Feet".
- **Snippet only:**
  - Chaurand 2007 Colombian hand anthropometry.
  - 2D:4D digit ratio (PMC5489719).
  - Park et al. 2003 and Folia Morphologica 2012 on Fibonacci in phalanges.
  - Malleolus offset (Wikipedia, Radiopaedia).
  - Four-finger cartoon history (Mental Floss, Slashfilm).
  - Chibi hand size.
  - Kim Hyun Jin's three dorsal planes.
- **Not accessed:**
  - Proko premium "Simple Structures" lessons.
  - Hampton's own video lessons.
  - Any pixel-art tutorial with real hand pixel counts. None exists that I could find, so the pixel rows build on research17/hands.md and are my estimate.

### 1. The hand: anatomy and form
1. **Two masses: a palm wedge and a thumb wedge.**
   - The hand proper is "beveled from knuckles to wrist on the edge... from first to little finger from side to side. It is slightly arched across the back."
   - The thumb's first segment is a "pyramidal mass" that "joins on at an angle, never quite flat with the hand." *Bridgman CA, Masses.*
   - Hogarth's palm is a "spatulate wedge, thick at the center and narrower at the front where the finger knuckles emerge".
   - Hampton's palm is a box whose top is "like the roof on a house, having its peak at the knuckle of the middle finger", with a sloped front plane. The back is shorter than the palm because the palm webbing extends further.
   - **Code:** `palm = rbox` with half-extents `(w/2, L/2, t/2)`. Raise the dorsal ridge by `roof_h` at the middle-finger column. Taper the thickness from `t_wrist` to `t_knuckle = 0.7*t_wrist` (my estimate). The thumb is a separate primitive, never part of the palm outline.
2. **The back is highest at the middle finger and thins toward the little finger.**
   - "The hand is arched backward from side to side, being highest at the second finger... The general mass of the back... is flattened and thinned toward the little finger side." The back is "narrower on the back than on the palmar surface." *Bridgman 100 Hands, Back View.*
   - **Code:** dorsal cross-section = arc with its peak at the middle MCP, about 10 deg each side (research17/hands.md rule 1). Palm thickness on the little-finger side is about 0.8 of the thumb side (my estimate).
3. **The palm is hollow; the back is convex.**
   - "The most important fact... the hand is hollow on the palm side and convex on top." "A hand that does not look capable of clasping is badly drawn." *Loomis, pl. 81.*
   - The palm's dome cannot be flattened even when pressed. *Hogarth ch. 3.*
   - The palm has three portions around a triangular hollow:
     - the thenar ("high, fat and soft");
     - the hypothenar ("longer, lower, harder and more triangular");
     - the mounds under the knuckles.
     *Bridgman 100 Hands, Palmar View.*
   - **Code:** palmar side = `smin` of three ellipsoid pads (thenar, hypothenar, the knuckle-mound bar) over a shallow palm box, with a carved hollow `max(palm, -ellipsoid(centre, depth=0.15*t))` (my estimate).
4. **Palm length equals middle-finger length, measured the artist's way.**
   - "The palm at its longest point (A to B) is the same length as the middle finger." A is the centre of the wrist and B is the base of the middle finger. *Hogarth ch. 2.*
   - "The length of this [middle] finger to its knuckle in back is slightly over half the length of the hand." *Loomis, pl. 79.*
   - "The palm is half the length of the entire hand." *Hampton p. 176.*
   - In anthropometry the palm is about 0.56 of hand length: Colombian men 103/183 mm, women 92/166 mm (Chaurand 2007, snippet). The difference is the web: measured from the palm crease the finger is shorter, measured from the dorsal knuckle it is longer.
   - **Code:** `finger_L(middle, from MCP) = palm_L = 0.5*hand_L`. The visible palmar finger starts at the web line (rule 9).
5. **Palm width.**
   - "The width of the palm is slightly more than that of half the hand on the inside." *Loomis, pl. 79.*
   - Palm proportions vary "from rectangular to square." *Hogarth.*
   - Use equal height and width. *Proko.*
   - **Code:** `palm_w = 0.5..0.55 * hand_L`, default 0.52 (my pick inside Loomis's range).
6. **Finger lengths are set by landmarks, not by ratios.**
   - The index "just about reaches the fingernail of the middle finger"; the ring is "about equal to the index"; "the little finger just reaches the top knuckle of the third finger". *Loomis, pl. 79.*
   - Hogarth says the same: the index and ring tips "terminate at the nail bed of the middle finger", and the little-finger tip "aligns with the knuckle of the terminal phalanx of the fourth finger".
   - The index:ring ratio (2D:4D) is 0.982 in men and 0.993 in women (snippet).
   - **Code:** solve the lengths from tip targets on the straight flat hand: `tip_index = tip_ring = middle.DIP + 0.5*middle.dist` and `tip_little = ring.DIP`. Then subtract each finger's MCP arc offset (rule 7).
7. **The knuckles lie on an arc.**
   - The knuckles "are in a curved line, concave around the base of the thumb". *Bridgman 100 Hands.*
   - The second knuckle is "larger and higher than the rest". *Bridgman CA.*
   - There is a "flat curve of the knuckles... the curves getting deeper as they cross the knuckles toward the fingertips". *Loomis, pl. 79.*
   - Joints are "on concentric arches", "not aligned on straight lines". *Medlej, Tuts+.*
   - **Code:** MCP points on a circle centred at the thumb CMC (hands.md rule 5). PIP, DIP and tip rows use the same centre with growing radii, so their curvature deepens automatically.
8. **Finger segments shrink toward the tip, at a ratio of 1.5 to 2.0.**
   - Hampton: proximal:middle = 3:2 and middle:distal = 3:2, which gives 9:6:4, or 0.47/0.32/0.21.
   - Proko: each segment is "about one-third shorter".
   - Hogarth: "Every section of the middle finger is half the length of the one above it"; halve the distal again to get the nail.
   - Bridgman: "when measured from the back of the knuckle, the first segment is equal in length to the latter two."
   - The golden ratio, 1.618, sits inside this range, but Park et al. 2003 (*J Hand Surg* 28:157, 100 X-rays) found the Fibonacci relation not supported (snippet). Folia Morph 2012 found it approximated when measured between creases (snippet). Treat phi as one artistic option, not anatomy.
   - **Code:** `seg = normalize([r*r, r, 1])` with `r = 1.5` by default (Hampton/Proko), clamped to `[1.5, 2.0]`. Bridgman's check: `seg[0] ≈ seg[1] + seg[2]` when measured from the dorsal knuckle.
9. **The web hides the base of each finger on the palm side.**
   - "The webbing between the fingers runs up to the middle of the first segment on the palm side. Thence it bevels backward... to a point at the apex of the knuckles; which point it never reaches." *Bridgman 100 Hands.*
   - Straight fingers have three palmar pads; bent fingers have four. *Bridgman 100 Hands.*
   - The true knuckle is "much lower than the apparent base formed by skin flaps". *Medlej.*
   - **Code:** fill each web as a `smin` wedge between neighbouring proximal capsules, reaching `0.5*prox` on the palmar side and sloping to 0 at the dorsal MCP.
10. **Fingers are boxy, joints are wider than shafts, and the tips are wedges.**
    - "The joints are square, the shafts smaller but square, with rounded edges; the tips are triangular. The middle joint of each finger is the largest." The back of the finger is "a series of wedges and squares". *Bridgman CA.*
    - Hogarth calls the fingers "rod and ball forms": a finger shank plus a knuckle capsule, giving an expand-compress rhythm.
    - "The proximal segment is roundest, the middle is flattest, and the fingertip is an upswept wedge." *Proko, details.*
    - **Code:** each segment is a rounded box, not a capsule: `rbox(half=(w/2, len/2, d/2), r=0.35*min(w,d))`. Add a joint sphere of radius `1.12*shaft_r` (my estimate) at each PIP and DIP, joined with a small `smin` (k=0.15*r). The tip box tapers to 0.8x width.
11. **Fingers are straight on top and padded underneath.**
    - Use "only... straight lines on the top portion of the finger... and a curve on the underside", because the top is bone and the underside is fat. *Hampton p. 170.*
    - Palm-side segments are "convex and soft"; dorsal ones are flatter with sharper corners. *Proko, details.*
    - Shank pads are "lozenge shaped"; fingertip pads form an "isosceles triangle". *Hogarth.*
    - **Code:** add one ellipsoid pad per segment on the palmar face, offset `0.25*d` below the bone line, with length `0.8*seg` (my estimate). Joined with `smin`, the pads make the outline wavy on the palm side and flat on the back.
12. **Fingers converge and are never parallel.**
    - "In the back view, the fingers as a whole arch toward the middle finger." *Bridgman CA.*
    - Bend the fingers "slightly toward the space between the middle and ring fingers." *Medlej.*
    - Spread limits (base unit = index length): thumb to index 1.5, index to ring 1, ring to little 1, thumb to little 90 deg. *Medlej.*
    - **Code:** at rest, finger yaw = `k*(i - 2.5)` deg toward the middle/ring gap with k = -3 (my estimate), plus jitter (hands.md rule 10).
13. **The thumb is three parts, set 90 deg from the fingers.**
    - "The thumb is turned at right angles to the other fingers... operates mostly in and out from the palm." *Loomis.*
    - Its three parts are:
      - a pyramidal base reaching the life line and the wrist, with its apex at the middle joint;
      - a middle segment, "slender, square with rounded edges";
      - a last segment, "pear-shaped, carrying the nail", like "a foot" in profile.
      *Bridgman 100 Hands.*
    - The tip reaches the index PIP. *Bridgman.*
    - The thumb "emerges from the palm as a narrow triangular wedge extending at about a 25- to 30-degree angle", and its base aligns with the vertical midpoint of the palm. *Hogarth.*
    - Construction is a triangular box, then a cylinder, then a "scooped wedge... like a trowel". *Proko.*
    - **Code:** `thumb_meta = wedge(base at palm radial edge from y=0 to 0.5*palm_L, apex at MCP)`, angled 27 deg off the palm axis at rest. Then `prox = rbox`, `dist = ellipsoid` flattened on the nail side. Make the length from the tip target `= index.PIP`.
14. **The thumbnail faces sideways.**
    - Pressed against the index, "the thumbnail plane... will lie at a 90-degree angle" to the finger nails. Swinging out, it rotates to 60 and then 45 deg; at full extension it is parallel to them. *Hogarth ch. 5.*
    - "Extended [the thumb] faces half frontways; flexed it faces across the palm." *Bridgman 100 Hands.*
    - **Code:** `thumb_roll = lerp(90, 0, abduction/90)` deg about the thumb axis. Every renderer must apply it, because a thumb with the same roll as the fingers flattens the hand (Proko, details).
15. **The nail sits on top, curved, in the distal half.**
    - The nail is "a flattened plane rolling over the cylinder of the finger". *Hampton.*
    - "Nails are rounded, not flat"; the nail is a cross-contour; "if a finger looks off, redraw its nail first." *Proko.*
    - The nail starts "halfway up the top joint". *Medlej.*
    - It sits in a "horseshoe form" that "bevels to below its end". *Bridgman CA.*
    - Nail length = half the distal phalanx. *Hogarth.*
    - Female nails are "long... oval". *Loomis.*
    - **Code:** `nail = intersect(shell of the distal rbox offset +0.03*w, slab over dist[0.5..1.0])`, with width `0.8*w` and a curvature that wraps about 120 deg of the finger (my estimate). In 2D, draw it as an ellipse arc whose minor axis follows the finger's foreshortening.
16. **The wrist is a flat box with a step down.**
    - Wrist width is "twice its thickness"; "there is always a step-down from the back of the arm, over the wrist, to the hand." *Bridgman CA.*
    - The wrist bones "are collectively smaller than the end of the forearm, so there is a constriction at the sides." *Bridgman 100 Hands.*
    - The little-finger knuckle lines up with the ulnar head. *Hogarth.*
    - **Code:** wrist = `rbox(w=2t)` narrower than both the forearm end and the palm, with the hand offset palmward by `0.15*t` (my estimate).
17. **Flexion order and ranges.**
    - Fingers bend "first at the knuckle, then at each joint in turn"; the middle finger bends first; the little-finger side is more flexible. *Bridgman 100 Hands.*
    - Thumb ranges: about 45 deg at the base, "much less at the middle joint", and 90 deg at the last joint. *Bridgman 100 Hands.*
    - Fingers close knuckle to knuckle with "a square corner at every knuckle bend". *Hogarth.*
    - **Code:** clamps per hands.md rule 7. A curl parameter `c in [0,1]` drives MCP first: `MCP = 90*min(1, 2c)`, `PIP = 100*clip(2c - 0.3)`, `DIP = 0.7*PIP` (the timing is my estimate).

### 2. Construction steps as taught
18. **Proko, from imagination:**
    1. Decide the view and the gesture.
    2. Palm = a box of equal height and width, with the front plane curved because the pinky side is shorter. Split it into 4 for the finger roots.
    3. Fingers: mitten, dots or gesture lines; pinky and index first; cylinders per segment with a box at each joint.
    4. Thumb: triangular box, cylinder, trowel wedge.
    5. Wrist: the "2x4" forearm end, with the hand stepping down.
    6. Thenar drumstick ("Papa Bear") and pinky teardrop.
    7. Shade the primary forms.
19. **Hampton:**
    1. An S or C gesture line through radius/ulna into the middle fingers.
    2. A C curve for the fingertips, giving a "glove-like shape".
    3. Wrist top plane from the radius to the ulna.
    4. Palm box, half the hand length, with the roof peak.
    5. Door-wedge thumb.
    6. Each finger as a line plus spheres at the knuckles.
    7. Cylinders with T-overlaps for depth (inside the sphere when coming toward you, outside when going away).
    8. Underside C-curves "from the back of one sphere to the center of the next".
20. **Medlej (Tuts+):**
    1. A flat "steak" palm.
    2. Fingers as three stacked cylinders, whose bases are the fold lines.
    3. Joints on concentric arcs.
    4. A slight bend toward the middle/ring gap.
    5. Nails if near.
    6. Folds last.
    - **Code (shared pipeline for every renderer):** `hand = build_skeleton(params) -> joints3d`; then `flesh_sdf(joints3d)` for 3D, or `construct2d(project(joints3d))` for pixel and ink. Order: palm box -> wrist box -> knuckle arc -> finger segment boxes -> thumb wedge chain -> pads -> web -> nails. Every stage reads only the skeleton.

### 3. Views
21. **Back view.** The knuckles are visible and the fingers look longer, because they are measured from the knuckle. Show the tendons converging on the wrist and the flat back thinning to the pinky side. The thumb shows "a curved root" only when it is tucked under. *Bridgman 100 Hands; Medlej.* **Code:** draw the finger outline from the MCP and put fold lines as ellipse arcs on the back (Medlej).
22. **Palm view.** Fingers look shorter because they start at the web, at MCP + 0.5 prox. Show the three pads, the triangular hollow, and creases that are "not opposite the joints". *Bridgman.* **Code:** start the finger outline at the web line and draw creases as straight transverse lines (Medlej: parallel lines on the palm).
23. **Thumb-side view.** Show the first dorsal interosseous bulge between the thumb and the index knuckle, the snuffbox hollow at the wrist, and the thenar bulge. Only the index is fully seen; the rest stack behind it. *Bridgman 100 Hands, Thumb Side.* **Code:** depth-sort the fingers index-first and add an ellipsoid for the interosseous between thumb_meta and index MCP.
24. **Little-finger side.** It "sets across the end of the forearm at a sharper angle than does the thumb side. It is narrower and never wholly conceals the rest of the hand." The pisiform heel is always visible. *Bridgman.* **Code:** in this view, add a small `+3 deg` tilt of the palm axis versus the forearm (my estimate), and the thumb tip must still peek past the index.
25. **Foreshortened toward the viewer.** Overlap, the nails as cross-contours, and a "bigger" thumb. *Proko, critiques; Hogarth ch. 6 on overlapping and tonal contrast.* **Code:** the 3D path handles this for free. In 2D, scale the segment widths by the depth factor and draw nearer segments last, with an occlusion edge (T-overlap).
26. **Relaxed open hand and loose fist.**
    - Relaxed: curl increases from index to little (hands.md rule 23).
    - Loose fist: the last three fingers close first and "seem to be of equal length"; the index MCP projects beyond the knuckle line; the thumb lies "against the first finger, or across the second". *Hogarth; Bridgman.*
    - **Code:** `fist(c)` with per-finger delays `[0.15, 0.1, 0.05, 0]` for index..little (from Hogarth's order "five, four, three, two, one"), and the thumb closing last.

### 4. Light and value
27. **Plane hierarchy first.** "Create a hierarchy with your values and edges": primary blocks, then secondary forms, then veins. Avoid "chasms right in the middle of your hand." *Proko, details.* **Code:** shade the palm box and finger boxes from normals with 3 tones only, and add detail lines only at 12 px or more.
28. **Back of hand.**
    - The back is arched and highest at the middle finger, then "sets sharply forward toward the thumb" and toward the hypothenar. *Bridgman.*
    - That gives three dorsal planes: radial, top and ulnar. *Kim Hyun Jin (snippet).*
    - The knuckles catch the light; the tendon grooves are dark only on the middle and last joints. *Bridgman CA.*
    - **Code:** the dorsal ridge of rule 2 gives two light/dark half-planes. Add knuckle highlights on the MCP spheres.
29. **Palm.** The thenar, hypothenar and mounds are lit; the hollow and the creases are dark. Palm lines appear from flexing, so show only those that serve the gesture. *Proko; Loomis.* **Code:** use AO from the carved hollow in the SDF. In 2D, put one shadow shape in the triangle between the pads.
30. **Between fingers.** Neighbouring fingers occlude each other; the web is a recessed, darker wedge. The webs connect "the finger roots" without blocking motion. *Hogarth.* **Code:** use a contact-shadow pass where `finger_i` is closer than `1.2*r` to `finger_j`, and draw the web wedge one tone darker than the shafts.

### 5. The foot
31. **Wedge with a high inner side and a flat, low outer side.**
    - "The outside of the foot is the heel side. It is flat upon the ground... lower than the inside, even the outer ankle bone is lower, and it is shorter." The five arches "converge on the heel". *Bridgman CA.*
    - The arches are a tall medial arch, a flatter lateral arch, and a transverse arch that "flattens as it moves toward the toes"; the top plane sits toward the medial side. *Proko.*
    - The outer contour is still "not a flat line": there is a slight indentation from the heel. *Tuts+ feet.*
    - **Code:** sole = `polygon2d` footprint extruded, with `inner_arch_h` about 0.25x foot height (my estimate) carved from the medial sole and only a 0.03x dip on the lateral side.
32. **Three blocks; tarsus about half.**
    - The foot fits "3 blocks: height ≈ width, length 3x". *Proko.*
    - The tarsus takes "roughly half the foot". Seen from below, the halfway point is the base of the 5th metatarsal. *Hampton.*
    - Hampton's build is a "wrench grabbing a ball" (the leg on the talus), a heel cube, a "deck of cards" angled down, and a metatarsal "slide" with an S curve down to the ground.
    - **Code:** `heel = rbox`, `talus = sphere` on top of it, `midfoot = rbox` tilted -20 deg (my estimate), `forefoot = rbox` resting on the ground, all joined with `smin`.
33. **Ankle bones.**
    - The inner malleolus is higher (*Proko; Bridgman*). The lateral one is "about a centimeter lower and posterior" (Wikipedia, snippet).
    - The thinnest part of the leg is "a little above the ankle bone"; the heel sticks out behind the line of the leg. *Tuts+.*
    - **Code:** `medial = sphere(y=0.55*foot_h)`, `lateral = sphere(y=0.55*foot_h - 0.04*foot_L, z=-0.04*foot_L)` (my scaling of 1 cm on a 25 cm foot; 0.55 is my estimate).
34. **Ball and pads.**
    - Pads are thickest at the heel, at the metatarsal heads and at the toe tips. The ball covers "about half of the proximal phalanges"; heel fat wraps the bone "like a donut". *Proko.*
    - Use hard lines on top and soft ones below. *Hampton.*
    - **Code:** sole pads as ellipsoids `smin`-ed below the bone boxes, in the same way as hand rule 11.
35. **Toes.**
    - The toes attach on a curve "going up and forward"; the big toe is a wedge with 2 phalanges, separated by a gap, and sweeps up "like a ski slope". The middle three toes curve down and the pinky curves "down and in". Toenails sit "like saddles". *Proko.*
    - The big toe is "twice the size of the second toe". The base of the little toe sits 1/4-1/3 of the foot length back. The small toes "can never curve up". *Tuts+.*
    - The big toe is "flatter... closer to a box" and "faces upwards", while the small toes point down. *Hampton.*
    - The foot is "about four big toes long". *Tuts+ anime.*
    - **Code:** big toe = `rbox` (2 segments, pitch +5 deg). Small toes = 4 capsule chains with pitch [-10, -15, -15, -20] deg (my estimate). Their roots sit on an arc that slants back so the little-toe root is at `0.28*foot_L` from the tip.

### 6. Stylisation ladder (what is kept, what is dropped)

| Level | Keeps | Drops | Source |
|---|---|---|---|
| Realistic | everything above, creases, tendons, veins (older hands) | nothing | Bridgman, Loomis |
| Semi-real / comic | palm box, knuckle arc, 3 segments, nails, the thumb wedge | most creases, veins | Hogarth rod-and-ball; Medlej: "the smaller the hand... the less detail" |
| Anime | joint count, fan spacing, palm pads, the pisiform bump | joint thickness ("can be ignored to keep the hands smooth"); nails "very subtle"; no fully pointed tips except "deformed style" | Tuts+ anime |
| Cartoon | palm mass, a big thumb wedge, 3 fingers (4 digits), white glove for contrast | the 4th finger, segments, nails | Mental Floss / Slashfilm (snippet): faster to draw, gloves stood out in B/W |
| Chibi | mitten + thumb, fingers together | segments, nails, spread | Tuts+ chibi tutorial (snippet): hand about 1/2-1/3 of normal |
| Pixel | see the LOD rows below | everything below the size threshold | research17/hands.md rule 33 |

**Pixel LOD by on-screen hand length h** (1-12 px extend hands.md's table; 16 px is my estimate):

| h px | Hand | Foot (length f px, my estimate) |
|---|---|---|
| 1 | 1 skin pixel | 1-2 px dark sole pixel, toes forward |
| 2 | 1x2 skin block along the arm | 2x1 block, the heel pixel under the leg |
| 3 | 2x2 mitt + 1 thumb pixel on the index side | 3x1 + 1 px rise at the ankle (wedge) |
| 4 | 3x3 mitt, 1 px darker finger/palm crease, thumb pixel | 4 px wedge: 2 px tall at the heel, 1 px at the toes |
| 6 | palm block + a 4-finger mitten with a stepped top (the knuckle arc), 2 px thumb | wedge + ankle knob pixel (inner side 1 px higher) |
| 8 | 2-3 finger groups split by 1 px lines, 2-3 px thumb with a bend | big toe split off by a 1 px gap |
| 12 | 4 fingers 1-2 px wide with a stepped tip line (little ends at the ring DIP), knuckle row darker, thumb 3 segments | arch shadow on the medial side, 2 toe groups |
| 16 | 4 fingers 2 px wide; nail = 1 lighter px on the distal segment; web 1 px darker; thenar 1 px tone; selective outline | 5 toes on a slant, nails 1 px, the malleolus pair offset by 1 px |

### 7. How to code it
36. **Skeleton (source of truth for every style).**
    ```python
    @dataclass
    class Finger: mcp: V3; seg: tuple   # lengths prox, mid, dist
        yaw: float; mcp_f: float; pip_f: float; dip_f: float; width: float
    def build_hand(L, side, curl, spread, ratio=1.5, thumb_abd=30):
        palm_L = .5*L; palm_w = .52*L                     # rules 4-5
        C = thumb_cmc(palm_w, palm_L)                     # radial pivot, rules 7 + hands.md 5
        mcps = arc_points(C, R=dist(C, mid_mcp), n=4, span=palm_w)
        lens = solve_by_tips(mid_len=palm_L, ratio=ratio) # rule 6 landmarks, rule 8 ratios
        fingers = [Finger(m, lens[i], yaw=-3*(i-1.5)+spread*(i-1.5),
                          *curl_cascade(curl, i), width=W[i]) for i, m in enumerate(mcps)]
        thumb = Thumb(C, meta=.5*palm_L, abd=thumb_abd, roll=lerp(90, 0, thumb_abd/90))
        return Hand(fingers, thumb, wrist=Wrist(w=.8*palm_w, t=.4*palm_w))
    ```
37. **3D flesh (SDF).**
    ```python
    d = rbox(p, palm_c, (pw/2, pl/2, pt/2), r=.25*pt)          # wedge: scale pt by y
    d = smin(d, ellipsoid(p, thenar_c, thenar_r), .3*pt)       # pads, rule 3
    d = smin(d, ellipsoid(p, hypo_c, hypo_r), .3*pt)
    d = max(d, -ellipsoid(p, hollow_c, hollow_r))              # palm hollow
    for f in fingers:                                          # rule 10-11
        for a, b, w in f.segments():
            s = seg_rbox(p, a, b, w, d=.85*w, r=.35*w)         # boxy, not tube
            s = smin(s, sphere(p, b, 1.12*w/2), .15*w)         # wider joint
            s = smin(s, ellipsoid(p, pad_c(a, b), pad_r), .2*w) # palmar pad
            d = smin(d, s, .08*w)                               # tight union keeps gaps
        d = smin(d, web(p, f, next_f), .1*w)                   # rule 9
    nails = nail_shells(fingers)                               # separate material id
    ```
    Keep `k` small (0.08*w) between fingers. A large `k` melts the fingers into a mitten, which is the "parallel sausages" failure.
38. **2D construction for the pixel and ink renderers.** Project the skeleton joints. Then:
    - **Palm:** a polygon through wrist-radial, thenar bulge, index MCP, the MCP arc, little MCP and pisiform.
    - **Finger segments:** quads `[a±n*w_a, b±n*w_b]`. Make the dorsal edge a straight line and the palmar edge a bulged quadratic (Hampton straight-vs-curve).
    - **Thumb:** wedge triangle + quad + pear.
    - **Nails:** in back view only, an ellipse in the distal half.
    - **Draw order:** far fingers, palm, near fingers, thumb, depending on the view.
    - Below 12 px, switch to the LOD rows.
39. **Foot skeleton.** `ankle(t)`, `heel_back`, `ball_inner`, `ball_outer`, `toe_tips[5]`, `malleoli[2]`, and `arch_h_inner > arch_h_outer`. The flesh is the 4 boxes of rule 32 + pads + toes, with the same 2D projection path.

### Critic checklist (each item is checkable from the skeleton or the mask)
1. **Equal parallel sausage fingers.** Neighbour yaws are identical and lengths are equal. Fail if `std(finger_len) < 0.05` or `max |Δyaw| < 2 deg`. *Hampton; Medlej.*
2. **Knuckles in a straight line.** Fail if the MCP arc sagitta is under 0.03*palm_w. *Loomis; Medlej.*
3. **Wrong tip landmarks.** The index must not equal the middle, and the little must reach the ring DIP ±0.1 seg. *Proko critiques; Loomis.*
4. **No thumb base mass.** The thenar volume is missing or the thumb starts at the knuckle row. Its base must reach the wrist. *Bridgman; Medlej ("very low on the hand").*
5. **Thumb as a fifth finger.** The thumb axis is parallel to the fingers, or its root is level with the MCPs. Require 25-90 deg. *Loomis; Hogarth.*
6. **Thumbnail facing the same way as the finger nails** in a relaxed or adducted hand. *Hogarth; Proko.*
7. **Tube fingers.** Uniform radius with no joint bulge or tip wedge. *Bridgman CA; Proko ("sausage-like").*
8. **Pads on the back, or a flat palm.** The palm side must be the curvy side, and the palm must be hollow. *Loomis; Hampton.*
9. **Five spikes.** Pointed tips are allowed only in a deformed style. *Tuts+ anime.*
10. **Nails as dots or flat stickers.** A nail must curve, sit in the distal half and follow foreshortening. *Proko; Hampton.*
11. **Wrist as a thin stick or a tube.** Require `w = 2t` and a step-down. A "pretty tiny" wrist was a critique point. *Bridgman; Proko.*
12. **Hand too small.** Hand length must be at least `0.5*head_L` in pixel and cartoon styles, and about equal to face length in realistic ones (hands.md rule 2).
13. **Fingers starting at the knuckle in palm view.** They must start at the web. *Bridgman; Medlej.*
14. **Too many lines.** Creases or veins drawn on a hand smaller than 12 px. *Medlej; Proko.*
15. **Fist with flat knuckles,** or with the index MCP not projecting. *Bridgman; Hogarth.*
16. **Foot as a flat slab.** The inner arch must be high and the outer edge low. *Bridgman; Proko.*
17. **Symmetric ankle knobs.** The inner one must be higher, the outer one lower and further back. *Proko; Bridgman.*
18. **Toes as 5 sausages,** or small toes curving up, or a big toe the same size as the others. *Proko; Tuts+.*
19. **Toes ending in a straight line.** The toe line must slant back toward the little toe. *Proko; Tuts+.*

### Parameter table

| Param | Default | Range | Source |
|---|---|---|---|
| hand_L | face_L (0.11 H) | 0.9-1.1 face | hands.md rule 2; Loomis |
| palm_L / hand_L | 0.50 | 0.50-0.56 | Hogarth; Hampton; Chaurand 0.56 measured |
| palm_w / hand_L | 0.52 | 0.45-0.55 | Loomis ("slightly more than half") |
| seg ratio r (prox:mid:dist = r²:r:1) | 1.5 | 1.5-2.0 | Hampton, Proko 1.5; Hogarth 2.0; phi optional |
| index tip | middle nail bed | ±0.1 dist | Loomis; Hogarth |
| ring tip | = index tip | 2D:4D 0.96-1.0 | Hogarth; PMC5489719 |
| little tip | ring DIP | ±0.1 dist | Loomis; Hogarth |
| web depth (palmar) | 0.5 prox | 0.4-0.6 | Bridgman |
| joint bulge | 1.12 shaft | 1.0 (anime)-1.25 (old) | Bridgman; Loomis aging; my estimate |
| thumb out angle (rest) | 27 deg | 25-30 | Hogarth |
| thumb tip reach | index PIP | | Bridgman |
| thumb roll | 90 -> 0 deg with abduction | | Hogarth |
| thumb joint limits | CMC 45, MCP small, IP 90 | | Bridgman 100 Hands |
| nail | distal 0.5-1.0, w 0.8 | | Medlej; Hogarth |
| wrist w:t | 2:1 | | Bridgman |
| knuckle arc centre | thumb CMC | | Bridgman |
| foot_L | head_L | | hands.md rule 35 |
| foot h:w:L | 1:1:3 | | Proko |
| tarsus share | 0.5 L | | Hampton |
| little-toe root from tip | 0.28 L | 0.25-0.33 | Tuts+ |
| big toe : 2nd toe size | 2:1 | | Tuts+ |
| malleolus offset | lateral -0.04 L down, -0.04 L back | | ~1 cm (snippet), my scaling |
| inner arch height | 0.25 foot_h | | my estimate |
