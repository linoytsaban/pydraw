<!-- wave 17 unit research (web, 2026-12-01) -->
# Unit study: nose, mouth and lips, ears (+ philtrum, nasolabial fold, chin under the lip)

Scope: learn each base unit the way an art student does, one feature at a time, and turn it into
rules, a critic checklist and parameters for pure-code geometry (2D pixel/ink + 3D SDF).

## 0. Sources and how deeply each was read

| Tag | Source | Access |
|---|---|---|
| LOOMIS | Andrew Loomis, Drawing the Head and Hands (1956), archive.org item `andrew-loomis-drawing-the-head-hands`, djvu OCR text | FULL OCR text downloaded and grepped; read in full the passages on the ball-and-plane construction, Plate 18 proportions, Plates 23-26 (mouth, lips, nose, ears) and the smile notes. Plate images NOT seen (OCR only). |
| BRIDG | George Bridgman, Constructive Anatomy (1920), archive.org `constructiveanat00brid`, djvu OCR text | FULL text of "The Nose", "The Ear", "The Mouth" (pp. 138-144) read verbatim. Figures not seen. |
| PRK-N1 / PRK-N2 | Proko (Stan Prokopenko), "How to Draw a Nose - Anatomy and Structure" + "Step by Step" lesson notes | Lesson notes pages read (via fetch summariser, not raw); videos not watched. |
| PRK-L1 / PRK-L2 | Proko, "How to Draw Lips - Anatomy and Structure" + "Step by Step" notes | Same as above. |
| PRK-E | Proko, "How to Draw Ears - Anatomy and Structure" notes | Same as above. |
| TUTS-E | Monika Zagrobelna, Tuts+ "How to Draw Ears" (cms-31011) | Read via fetch summariser (13-step side and front constructions). |
| CUTIS | Dermatology review (Cutis, Oct 2017, mdedge) on facial canons | Search-result summary only: nose width = intercanthal width; mouth width = 1.5 x nose width; canons vary by ethnicity. |
| DSRC | thedrawingsource.com "5 Proportions of the Face" | Read (summarised): nostril edges line up with inner eye corners; mouth corners line up with pupils. |
| LIPR | Aesthetic-surgery reviews (PMC5952987 and others) | Search summary only: upper:lower vermilion height ~ 1:1.6; nasolabial angle 90-95 deg male, 95-115 deg female (orthodontic encyclopedia entry). |
| EARANG | Japanese anthropometry (J. Showa Med. Assoc.) | Search summary only: ear long axis vs nasal dorsum ~15 deg in Japanese sample; reported as parallel in Caucasians. |
| ANIME | painterartist.com anime nose guide; howtodrawmanga.com noses/mouths (intro only, rest paywalled); SLYNYRD Pixelblog 29 | Read (summarised). |
| PIXEL | Tuts+ pixel-art portrait + emoticon tutorials, PixelJoint WIP threads | Search snippets only. |
| ASARO | O'Reilly "Drawing the Portrait" ch.6 (Asaro lip planes) | Snippet only, truncated. Could not access full text. |
| NOT ACCESSED | Peter Han nose material (no specific source found); Tuts+ nose/lip articles by Zagrobelna (not found by search); Proko premium "The Mouth" (paywall). |

Convention for numbers below: `U` = one Loomis unit = brow line to nose base = nose base to chin
(LOOMIS: "So one, two, three spaces, all equal, down the middle line of the face"). Face width at the
ears is "nearly three units" (LOOMIS Plate 18). Anything not traced to a source is marked "my estimate".

---

## 1. THE NOSE

### 1a. Rules (anatomy, construction, views, light)

N1. **Length = one unit.** Brow line to nose base equals forehead height and nose base to chin (LOOMIS pp.21, Plate 18).
    Code: `nose_root_y = brow_y; nose_base_y = brow_y + U`.
N2. **Width = inner-eye-corner spacing.** Alar (wing) width equals the intercanthal distance (CUTIS; DSRC #2).
    Code: `ala_half_w = (eye_inner_R.x - eye_inner_L.x) / 2`.
N3. **Bone then cartilage.** Upper half of bridge = nasal bone, lower half = lateral cartilage; their junction is a thin
    sharp ridge and usually the widest point of the bridge (PRK-N1). Bridgman: bony ridge "only half the length of the nose".
    Code: `bridge_break_t = 0.5` along root->tip; bridge half-width peaks there.
N4. **Three wedges** (BRIDG): glabella wedge with apex at the bridge; bony wedge widening as it descends; cartilage wedge,
    "base to base with the second", narrowing to the ball. Code: three trapezoids sharing edges (see 1d).
N5. **Glabella keystone.** The root meets the forehead at a keystone-shaped plane facing down (PRK-N1). Draw a small
    darker trapezoid between the brows, never a hard line.
N6. **Ball = two alar cartilages** that round over and hook under at the septum; seam usually invisible (PRK-N1, BRIDG
    "bulb rises as two sheets of cartilage from the middle of the upper lip").
N7. **Wings (alae) are separate fatty masses** on each side of the ball; each has a wide top plane and thin side plane,
    they hook around and under, and from below attach further back than the septum (PRK-N1).
N8. **Nostril is a comma, not an oval** because septum and wing curl in (PRK-N2). The nostril is the darkest value of
    the nose (PRK-N2). Code: comma = ellipse + tapering tail toward the tip.
N9. **Major box planes:** top (bridge), two sides, bottom (PRK-N1; same 5-plane box in Lillian Gray lesson, search only).
    Front view: tip on the centre line, side planes equal width; a little of the bottom plane is visible (PRK-N1).
N10. **Turn (3/4):** tip moves off the centre line toward the turn; far side plane thins and is hidden at about 3/4;
    near side widens (PRK-N1). Profile: top and bottom planes vanish; only the silhouette and one wing remain.
N11. **Tilt:** head up -> bottom plane grows, tip rises toward the eyes and may overlap one; do not lower the tip to
    compensate. Head down -> the top plane extends down past the nostrils (PRK-N1). Loomis: "When the brows tip, the
    nose tips: in fact, everything in the face tips"; nose stays "at right angles to the line of the eyes".
N12. **Nostrils sit on the nose-base-to-ear-base line** (LOOMIS Plate 26: "nostrils should be set evenly on the line
    running from the base of the nose to the base of the ear"). The middle-third bottom marks where the nostrils join
    the face, not the tip (PRK-N1).
N13. **Light from top:** top plane lightest, sides halftone (lit side slightly lighter), bottom plane in shadow;
    reflected light in the shadow stays darker than any halftone (PRK-N2).
N14. **Cast shadow:** the nose casts onto the upper lip / cheek, opposite the light; group cast + form shadow as one
    mass first (PRK-N2 step 2). Shape and length depend on light elevation (my estimate: length ~0.3-0.5 U for a
    45 deg key light).
N15. **Highlight on the ball, fading up; a second soft one where ball meets bridge** (PRK-N2). Ball often has darker,
    warmer halftones (blood) (PRK-N2).
N16. **Mobility for expression** (BRIDG): wings raise in laughter, dilate in heavy breathing, narrow in distaste.
    Keep as parameters, not as new poses.
N17. **Construction order** (PRK-N2): (1) box in perspective, check width:height; (2) bottom plane rhythm nostrils+ball;
    (3) glabella/brow tie-in; (4) two values (shadow mass incl. cast); (5) darkest accents nostrils + under-curl creases;
    (6) halftones on minor planes; (7) highlights; (8) edges. Also Loomis: draw nose and ear together (Plate 26 text).

### 1b. Stylisation ladder (nose)
- Realistic: all planes, comma nostrils, wings with thickness, glabella, cast shadow, two highlights.
- Semi-real: bridge implied by one side-plane tone; ball + wings as one rounded underside shadow; nostrils as two dark
  commas; cast shadow kept.
- Cartoon: underside shadow shape or a single "L"/hook line on the shadow side; drop bridge lines.
- Anime/manga: front = "a dash, a dot, or two short lines"; 3/4 = curved bridge line + inward-curving tip line,
  optional short nostril tick (ANIME painterartist). Profile is prominent: short swooped button nose (SLYNYRD).
  Manga primer: the nose as a wedge (howtodrawmanga).
- Chibi: nose dropped entirely or a 1-px dot (my estimate, consistent with ANIME "or omit").
- Pixel art: face 50-75 px wide -> traced planes with skin ramp (PIXEL portrait); medium sprites -> "2 pixels across in
  the centre of the face" (PIXEL Photoshop tutorial); tiny -> underside shadow pixel(s) + optional top highlight
  (PixelJoint reply). Rule: at <= 3 px the nose is ONLY its shadow, never an outline.

---

## 2. THE MOUTH, LIPS, PHILTRUM, NASOLABIAL FOLD, CHIN UNDER THE LIP

### 2a. Rules

M1. **Lips wrap a cylinder.** Loomis: "Beginners draw the mouth as if it lay on a flat plane. The curve of the teeth in
    the rounded jaw must be considered" (Plate 23); "take a bite out of a piece of bread ... You will probably never draw
    lips flatly again". Proko: a "bloated tuna can" from nose base to chin top (PRK-L1).
    Code: lip curves are drawn on a cylinder of radius `R_muzzle` and projected; corners recede in depth.
M2. **Jaw controls lip curvature** (BRIDG): curved dental arch -> curved lips; flat arch -> straighter lips.
    Code: `lip_bow = k * arch_curvature`.
M3. **Upper lip = three masses** (two wings + heart-shaped tubercle); **lower lip = two masses** (PRK-L1). Bridgman: upper
    red lip "flat and angular" with central wedge-shaped body and "two long slender wings disappearing under the pillars";
    lower red lip "rounded", central groove and two lateral lobes, "not so long as the upper lip". Note: an Asaro-based
    text was snippet-reported as "two planes upper, three lower" (ASARO, truncated) - this counts PLANES, not masses.
M4. **Tubercle wedges between the two lower masses**; overlaps go: lower-left over tubercle, tubercle over lower-right,
    lower-right over upper-right, upper-right over far corner (PRK-L1, for that 3/4 demo). Tubercle prominence varies
    and may be flat (PRK-L2).
M5. **Upper vermilion is shorter than lower.** Upper:lower height ~ 1:1.6 (LIPR).
M6. **Mouth line position.** Child/teen: "lower lip touches the line of the third quarter division" of the lower face
    (LOOMIS Plate 67). Adult: common teaching puts the mouth slit at about 1/3 of nose-base-to-chin, and Pencil Kings
    gives both "halfway" and "a third" options (search snippet). Default `mouth_y = nose_base_y + U/3`, lower-lip bottom
    near `nose_base_y + U/2` (my estimate consistent with the above).
M7. **Width.** Corners under the pupils (DSRC #5); smaller lips may only reach the iris edge (doll-sculpting blog);
    clinical canon: mouth width = 1.5 x nose width (CUTIS). Default `mouth_half_w = 0.75 * 2*ala_half_w` and check it
    lands between iris edge and pupil.
M8. **The slit (crease) is the darkest line**, with darkest accents at corners, crease, core shadows (top of upper lip,
    bottom of lower lip) and just under the lower lip (PRK-L1, PRK-L2). Vary its weight so it never reads as an outline.
M9. **Corners (nodes):** bean-shaped bumps where muscles meet the orbicularis oris; outer/top edge soft, inner/bottom
    sharp (PRK-L1). Corners are a dark pit; in a smile the lips pull away from the teeth, leaving "a hole or dark accent
    within the corners" (LOOMIS smile notes).
M10. **Corners sit back:** seen from above or below, corners sit lower than the lower-lip bottom edge (PRK-L1) - i.e.
    the cylinder wrap is visible in up/down views.
M11. **Staircase of 3 planes** from chin to nose base, alternating top/bottom planes; in front view alternate dark and
    light shapes; profile reads as a staircase (PRK-L1). Proko's free note on "The Mouth" also names a 1-2-3 rhythm.
M12. **Philtrum:** concave dip of two planes; Bridgman: "central groove with pillars on either side" ending "in a wedge
    entering the upper lip"; the skin part of the upper lip is "set at an angle" to the red part. The philtrum's darker
    plane is on the side opposite the overall upper-lip shadow (PRK-L1).
M13. **Upper lip edge ridge** catches light; keep it subtle - a white outline reads as a "milk mustache" (PRK-L1).
M14. **Under the lower lip:** skin part slopes back to the chin cleft; small central ridge and two lateral lobes
    (BRIDG); ridge steep in the middle, softer at sides; two pillars angle inward forming an arch, often in shadow (PRK-L1).
M15. **Nasolabial fold = edge of the orbicularis sheet.** Bridgman: a crease "running from the wings of the nose out and
    down", "paralleling the pillars", may blend into the chin cleft. Loomis: smile creases "run well outside of the
    corners of the mouth and around them and point for a little way toward the side of the chin. This is because the lips
    lie in an oval-shaped sheet of muscle". Too-dark nostril lines read as a sneer (LOOMIS).
    Code: fold = arc of an ellipse centred on the mouth, starting at the ala, passing outside the corner.
M16. **Light:** with a top light the upper lip faces down -> darker halftone; lower lip faces up -> lit, with a bright
    sharp moist highlight surrounded by darker halftones; the planes under the lips are mostly halftone (PRK-L2).
    Lip highlights are brighter/sharper than skin highlights (PRK-L1). Lip value vs skin value varies by subject.
M17. **Teeth:** indicate by gums above and dark below, not lines between teeth; show more upper than lower teeth;
    highlight only the two upper front teeth; tone teeth down as they go back (LOOMIS).
M18. **Jaw drop:** upper teeth arc is fixed to the skull; only the lower jaw moves, and the chin must drop with it
    (LOOMIS Plate 23 text).
M19. **Profile:** nasolabial angle (columella to upper lip) 90-95 deg male, 95-115 deg female (LIPR, orthodontic entry;
    ethnicity varies). Upper lip projects slightly past lower lip in a neutral profile (my estimate).
M20. **Construction order** (PRK-L2): corners (width + angle) -> curved centre line following head turn -> top of
    tubercle and bottom of lower lip -> five pillows + corner wings -> two values -> darkest accents -> halftones ->
    highlight -> philtrum + under-lip planes.

### 2b. Stylisation ladder (mouth)
- Realistic: five masses, nodes, philtrum planes, under-lip arch, nasolabial fold as a soft value change.
- Semi-real: slit line + lower-lip shadow below + lower-lip highlight; upper lip as one darker shape; no outline.
- Cartoon: slit line with corner ticks; lower lip as a short separate stroke or shadow; philtrum dropped.
- Anime/manga: "a long, thin line for the mouth, and a shorter line to define the lower lip", the lower line optional
  (howtodrawmanga); front view "small and pouty" (SLYNYRD). Width shrinks well inside the pupils (my estimate).
- Chibi: short line or small open shape low on the face; lips dropped.
- Pixel: medium portrait: "top lip 4 px across with the bottom lip at 2 px right below" (PIXEL); emoticon: 7-px mouth
  stepping 7-5-3 with 50 % shading pixels at sides and 20 % below (PIXEL emoticon). Lips need a redder ramp row
  (PIXEL portrait). PixelJoint advice: moving the mouth up 1 px can fix a whole face.

---

## 3. THE EARS

### 3a. Rules

E1. **Vertical span = brow line to nose base** (LOOMIS: ears "about parallel with the lines of the brows and that of the
    nose"; BRIDG: "lies horizontally between the lines of the brow and the base of the nose"; PRK-E; TUTS-E).
    So ear length = 1 U (LOOMIS Plate 18 "Ears ... each one unit").
E2. **Horizontal position:** "vertically in line with the back of the jaw" (BRIDG); "directly behind the jaw" (TUTS-E);
    Loomis: attach along the halfway line of the side plane, "at a distance about equal to the space from the brows to the
    bottom of the nose" behind it; bottom back quadrant of the side plane (PRK-E, Loomis method).
E3. **Tilt back:** top tilts back in profile (PRK-E, TUTS-E). Ear axis vs nasal dorsum: ~15 deg in a Japanese sample,
    parallel in Caucasians (EARANG). Default `ear_tilt = nose_dorsum_angle` with +-15 deg variation.
E4. **Parts:** helix (outer rim, a question mark hook that starts inside at the concha around the halfway mark),
    Y-shaped antihelix (upper branch wide/soft, lower branch thin/sharp), concha (the bowl/tube pushing the ear out),
    tragus (flap overhanging the canal in front), antitragus (smaller flap behind and below), intertragic notch
    ("keyhole"), lobe ("dot of the question mark", free or attached) (PRK-E, BRIDG, TUTS-E).
E5. **Upper oval much bigger than the lobe** (TUTS-E; no ratio given). Default lobe = 0.25-0.3 of ear length
    (my estimate).
E6. **Three planes radiating from the canal**, divided by lines going up-and-back (depressed angle) and down-and-back
    (raised angle) (BRIDG).
E7. **Front view: the ear is a rotated oval, not a flat C.** The concha pushes the top out more than the bottom, so you
    see an angle; the ear face rotates slightly forward (PRK-E, TUTS-E).
E8. **Head tilt:** head down -> ears rise relative to features; head up -> ears drop (PRK-E). Keep the nostril-to-ear-base
    line (LOOMIS Plate 26) - this is how you place them under tilt.
E9. **Light:** top planes lit, bottom planes shadow; the shadow flips partway round the helix like a donut; the helix
    casts onto the antihelix branches, wrapped to show their cylinder (PRK-E).
E10. **Construction** (TUTS-E side view): big upper oval leaving room for the lobe -> lobe -> helix rhythm -> small ovals
    at helix ends for thickness -> outline helix+lobe -> antitragus -> Y antihelix (+ oval for width) -> tragus ->
    canal opening -> shade. Front view: same but the oval rotated toward the viewer and the antihelix lower part bulging.
E11. **Profile ear width** is not given in the sources read; default ear width = 0.5-0.6 x ear length (my estimate).

### 3b. Stylisation ladder (ear)
- Realistic: all of E4, tragus prominent (PRK-E comment), cast shadow from helix.
- Semi-real: helix rim + one inner "Y" or C stroke + concha dark spot + lobe.
- Cartoon: rim + single inner curl ("6"/"?" shape); keep the brow-to-nose span.
- Anime: rim + one or two inner strokes; often hidden by hair; placement still brow-to-nose (ANIME placement step 5).
- Chibi: semicircle bump, often above the realistic span because the eyes drop (my estimate).
- Pixel: 2-4 px bump in the side silhouette with one darker inner pixel for the concha (my estimate); PIXEL portrait
  says ears "may take a little more freedom than just tracing".

---

## 4. Critic checklist (beginner mistakes -> what to test)

Nose
- [ ] Nose drawn as an outlined triangle / closed 2D contour (PRK-N1 "flat 2D outline"). Test: no closed outline on nose.
- [ ] Only two nostril dots, no wing/septum volume (PRK-N1). Test: underside shadow shape exists and spans the wings.
- [ ] Nostrils as ovals instead of commas (PRK-N2).
- [ ] Bridge pinched thin (PRK-N2 comments). Test: bridge width at N3 break >= 0.35 x alar width (my estimate).
- [ ] Tip moved down to "fix" an upturned head (PRK-N1).
- [ ] Nose not perpendicular to the eye line / not on the centre line (LOOMIS).
- [ ] Hook-shaped dark above nostril overemphasised (PRK-N2).
- [ ] Shadow and light values too close; no near-black in nostrils (PRK-N2).
- [ ] Snowflake highlight: uniform hard-edged white dot (PRK-N2).

Mouth
- [ ] Full outline round the lips (PRK-L1 "Too much outline").
- [ ] Lips as flat bands on a flat face (LOOMIS Plate 23, PRK-L1). Test: corners recede/lower in up/down views.
- [ ] Upper lip taller or lighter than lower under top light (M5, M16).
- [ ] White rim on upper lip ("milk mustache") (PRK-L1).
- [ ] No dark accent under the lower lip / at corners (PRK-L2).
- [ ] Perfectly symmetric cupid's bow with sharp V (my estimate; Proko says tubercle varies and may be flat).
- [ ] Mouth wider than the pupils in realistic mode, or curvature unrelated to jaw (DSRC, BRIDG).
- [ ] Teeth drawn with lines between each tooth, or teeth meeting the corners (LOOMIS).
- [ ] Wrinkles / nasolabial fold too dark (sneer) or starting at nostril and ending at the corner (LOOMIS).
- [ ] Philtrum as two hard lines instead of a two-plane groove (PRK-L1).

Ear
- [ ] Ear as a C on the side of the head (TUTS-E: rotated oval; PRK-E fruit-like ears).
- [ ] Too high/low: top not at brow line, bottom not at nose base (E1).
- [ ] Too small: length < 0.8 U (my estimate tolerance).
- [ ] Too far forward: in front of the jaw line in profile (E2).
- [ ] Vertical in profile (no back tilt) (E3).
- [ ] Missing tragus/antitragus notch (PRK-E comment "make the tragus more prominent").
- [ ] Ear flat against head in front view (E7).

## 5. Code sketches

### 5a. 2D control points (face frame: x right, y down, origin = brow-centre "stoss", unit U)
```python
NOSE = dict(root=(0,0), break_=(0,0.5), tip=(0,0.92), base=(0,1.0),   # N1,N3
            ala_L=(-a,0.95), ala_R=(a,0.95),                           # a = intercanthal/2 (N2)
            nostril_L=dict(c=(-0.45*a,0.97), rx=0.25*a, ry=0.07, tail_to=(-0.15*a,0.93)))  # comma (N8)
PLANES = {'top':[root,brk_L,tip_top_L,tip_top_R,brk_R], 'side_L':[...], 'side_R':[...],
          'under':[ala_L, tip_under, ala_R, base]}   # value = shade(normal, light) (N13)
MOUTH = dict(cL=(-m,1.33), cR=(m,1.33),          # m = 0.75*2a (M7), y = 1+1/3 (M6)
             tub_top=(0,1.25), bow_L=(-0.25*m,1.24), bow_R=(0.27*m,1.245),  # asymmetric (checklist)
             slit=[cL,(-0.5*m,1.335),(0,1.34),(0.5*m,1.335),cR],
             low_bot=(0,1.45), chin_arch=[(-0.5*m,1.55),(0,1.52),(0.5*m,1.55)])  # M14
FOLD_L = arc(center=(0,1.35), rx=1.6*m, ry=0.45, from_=ala_L, past=cL)  # M15, outside corner
EAR = dict(top=(ex,0.0), bot=(ex,1.0), tilt=nose_dorsum_deg, lobe_frac=0.28, width_frac=0.55)  # E1-E3,E5,E11
```
Render: fill planes by value, then strokes only for: nostril commas, slit (variable weight, darkest at corners),
under-lower-lip accent, helix inner edge. Never stroke the full nose or lip contour.

### 5b. 3D SDF (pydraw3d.sdf: sphere, ellipsoid, capsule, rbox, torus, smin)
```python
smax = lambda a,b,k: -smin(-a,-b,k)          # smooth subtract: smax(d, -hole, k)
def nose(p, U, a):
    bridge = capsule(p, (0,0,-.05*U), (0,.85*U,-.30*U), .14*a)            # bone+cartilage wedge (N3,N4)
    ball   = sphere(p, (0,.90*U,-.33*U), .32*a)                             # alar cartilages (N6)
    wingL  = ellipsoid(p, (-.70*a,.93*U,-.18*U), (.30*a,.22*a,.30*a))       # alae, set back (N7)
    wingR  = ellipsoid(p, ( .70*a,.93*U,-.18*U), (.30*a,.22*a,.30*a))
    d = smin(smin(bridge, ball, .10*a), smin(wingL, wingR, .05*a), .12*a)
    for s in (-1,1):                                                        # nostril holes from below (N8)
        d = smax(d, -ellipsoid(p,(s*.42*a,.99*U,-.22*U),(.17*a,.06*a,.24*a)), .03*a)
    return d
def lips(p, U, m, R):                         # R = muzzle cylinder radius (M1)
    q = wrap_to_cylinder(p, R)                # x -> arc length, z -> radial offset
    up  = [ellipsoid(q,( s*.45*m,1.29*U,-.05),(0.45*m,.05*U,.06*U)) for s in (-1,1)] + \
          [ellipsoid(q,(0,1.30*U,-.07),(.18*m,.05*U,.07*U))]                # wings + tubercle (M3)
    lo  = [ellipsoid(q,( s*.30*m,1.39*U,-.06),(.38*m,.07*U,.08*U)) for s in (-1,1)]  # M5 taller
    d = min(smin_all(up,.02*U), smin_all(lo,.02*U))       # hard min between = crease (M8)
    return smax(d, -capsule(q,(-m,1.335*U,0),(m,1.335*U,0),.004*U), .005*U)
def ear(p, U):                                # local frame, rotated by tilt (E3), 15 deg outward (E7)
    rim   = torus_arc(p, R=.36*U, r=.06*U, arc=(-30,250))                  # helix (E4)
    bowl  = smax(ellipsoid(p,(0,0,0),(.30*U,.45*U,.10*U)), -ellipsoid(p,(.02*U,.05*U,.07*U),(.16*U,.20*U,.10*U)), .03*U)  # concha
    anti  = smin(capsule(p,(0,.05*U,.03),(-.05*U,-.25*U,.03),.04*U), capsule(p,(0,.05*U,.03),(.12*U,-.22*U,.03),.025*U), .02*U)  # Y
    lobe  = ellipsoid(p,(0,.40*U,0),(.13*U,.14*U,.06*U))
    tragus = ellipsoid(p,(.20*U,.08*U,.05*U),(.05*U,.07*U,.05*U))
    return smin(smin(smin(rim,bowl,.03*U), smin(anti,lobe,.03*U), .02*U), tragus, .02*U)
```
`torus_arc`, `wrap_to_cylinder`, `smin_all` are to be written (trivial wrappers). All offsets above are my estimates
laid on the sourced landmarks (lengths in U, widths in alar half-width a / mouth half-width m).

## 6. Parameter tables

Nose
| Param | Default | Range | Source |
|---|---|---|---|
| length (root->base) | 1.0 U | 0.9-1.1 | LOOMIS |
| alar width | intercanthal | 1.0-1.15 x | CUTIS, DSRC, RealSelf surgeon note |
| bone fraction of bridge | 0.5 | 0.4-0.55 | BRIDG, PRK-N1 |
| tip height vs base line | 0.08 U above base | -0.05..0.15 | my estimate (PRK-N1: base != tip) |
| nostril shape | comma | - | PRK-N2 |
| values (shadow/half/light) | 2 shadow + 2-3 light steps | 4-5 total | PRK-N2 comments |
| profile projection | 0.33 U | 0.25-0.45 | my estimate |

Mouth
| Param | Default | Range | Source |
|---|---|---|---|
| slit y | base + U/3 | U/3..U/2 | LOOMIS Pl.67, Pencil Kings snippet |
| half width m | 0.75 x alar width | corners at iris edge..pupil | CUTIS, DSRC |
| upper:lower vermilion | 1:1.6 | 1:1.3-1:2 | LIPR |
| masses | upper 3, lower 2 | tubercle 0..1 prominence | PRK-L1, BRIDG |
| corner depth behind centre | 0.15 U | 0.1-0.25 | my estimate (M1, M10) |
| nasolabial angle | 95 m / 105 f deg | 90-115 | LIPR |
| fold darkness | <= lower-lip shadow | - | LOOMIS (sneer warning) |

Ear
| Param | Default | Range | Source |
|---|---|---|---|
| top / bottom | brow line / nose base | +-0.1 U | LOOMIS, BRIDG, PRK-E |
| x (profile) | just behind jaw back line | - | BRIDG, TUTS-E |
| tilt | parallel to nose dorsum | 0-15 deg forward of parallel | EARANG, PRK-E |
| front-view flare | top out more than bottom | 10-20 deg (my estimate) | PRK-E |
| lobe fraction | 0.28 | 0.2-0.35 | my estimate (TUTS-E: lobe much smaller) |
| width/length | 0.55 | 0.5-0.65 | my estimate |

Pixel feature sizes (feature px -> what survives)
| Feature px | Nose | Mouth | Ear |
|---|---|---|---|
| 1 | single underside-shadow px or none | 1 dark px | absent / skin bump |
| 2-3 | shadow px + optional top highlight (PixelJoint) | 2-3 px dark line | 2 px bump + 1 dark concha px |
| 4-5 | 2-px wide nose (PIXEL) + shadow | top lip 4 px over lower 2 px (PIXEL) | rim + concha + lobe |
| 6-8 | planes in 3-tone ramp; comma nostrils | slit + lower-lip highlight + under-lip shadow, red ramp row (PIXEL) | helix + Y hint + tragus |
