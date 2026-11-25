# pydraw3d model contract

pydraw3d renders text to an image by ray-marching a 3D scene of signed-distance (SDF) shapes. Pure code: numpy math,
no learned models, no image files, no meshes loaded from disk. pydraw's parser and layout decide WHAT is in the scene
and WHERE (counts, colours, left/right, on/under); a 3D model decides what each concept LOOKS like.

## Writing a model

```python
from pydraw3d.models import model, Part, V, darker
from pydraw3d import sdf as S
import numpy as np

@model("giraffe", aspect=1.0)          # names = pydraw concept names (see pydraw.CONCEPTS); aspect = width/height
def m_giraffe(col, inst=None):          # col: (r,g,b) prompt colour, else the concept's default colour (rarely None); check inst.color_explicit for a named colour
    coat = col or (225, 175, 90)
    def body(p):                        # p: (N,3) float array of points in the LOCAL frame
        d = S.ellipsoid(p, V(0, .55, 0), V(.3, .14, .13))
        d = S.smin(d, S.capsule(p, (.25, .6, 0), (.4, .95, 0), .06), .05)   # neck
        return d
    return [Part(body, coat, spec=.1, rough=.8, tex="fur"),
            Part(lambda p: S.sphere(p, V(.43, .97, -.05), .02), (20, 20, 20), spec=1, rough=.05)]
```

Local frame: base (ground contact) at y=0, total height ~1.0, centred on x=z=0; width along x ~= aspect; depth along z.
Animals and vehicles face +x (head/front at +x); the renderer turns them ~30 degrees toward the camera. The camera looks
along +z from negative z, so the side of the model the viewer sees most is the -z side (put doors, faces, details there
or make them symmetric).

A model is a list of `Part(fn, color, k=0, spec=.2, rough=.5, tex=None)`:
- `fn(p) -> distance` (N,) float array. Must be a true SDF or an UNDER-estimate (never over-estimate, or rays tunnel
  through). If you deform (noise, twist), multiply by ~.7-.8 to stay safe.
- `color` sRGB 0-255. Each surface point takes the colour of the nearest part.
- `k` > 0 blends this part smoothly into the union of the previous parts (smooth-min radius, in local units).
- `spec` 0-1 specular strength, `rough` 0-1 (0.05 = glossy paint/glass, 0.9 = matte fur/leaves).
- `emit` 0-1: the part glows with its own colour, ignoring light (screens, lamps, fire, neon).
- light flags (optional keywords, read by `pydraw3d/light.py`): `glass=1` (refracts, IOR `ior=1.5`, tinted by `color`,
  `frost` 0-1 for milky ice), `metal=1` (mirrors the scene in its own colour; `rough` blurs it), `sss` 0-1
  (subsurface glow: skin, fruit, wax, jade). Mirror-glossy shells of vessels/gems/bottles, chrome-grey trims, gold-coloured
  glossy parts, skin and fruit get these automatically; material words in the prompt (glass, ice, metal, gold, jade)
  re-skin a model. Parts with `emit` >= .55 become point lights at night (bulbs, flames, screens).
- `tex`: None (subtle noise), "fur", "leaves", "bark", "wood", "speckle", "tiles", "pores", "stone", "plaster".
- `inst` (may be None) has `.word` (exact noun used, e.g. "puppy"), `.pose`, `.facing`, `.count`, `.k` (copy index).

Primitives in `pydraw3d/sdf.py`: sphere, ellipsoid, capsule, rbox (rounded box), cylinder (vertical, capped, optional
edge rounding), cone, torus, smin, rot_y, noise3, fbm. For a cylinder/torus along another axis, swizzle the point:
`p[:, [0, 2, 1]]` swaps y and z (then the centre is given in swapped order too). Subtract with `np.maximum(a, -b)`,
intersect with `np.maximum(a, b)`.

## Look targets

The judge rewards: clear, iconic silhouettes; appealing "toy / Pixar-like" proportions (slightly big heads, big eyes with
a glossy highlight for animals and people); real form (rounded edges via rbox r>0, smooth unions); materials that differ
(glossy paint vs matte fur vs glass); a few well-placed details (windows, wheels, buttons, a nose) rather than many tiny
ones smaller than ~1% of the height (they alias). Use the concept's real-world colours by default.

## Testing

Run from /home/ubuntu/pydraw with the frozen parser snapshot first on the path (the live parser is being edited):

    PYTHONPATH=<SNAPSHOT>:/home/ubuntu/pydraw python -m pydraw3d.preview out/agent3d_<group>/x.png "a giraffe" "two giraffes in a field" --fast --seeds 2

`--fast` = 256px without AA (~3 s); drop it for the real look (~15-20 s). LOOK at the PNG with the Read tool.
Each model needs: correct identity when the judge names it with no hint ("What is the main subject of this picture?"),
and good looks. Check prompt types GenEval uses: "a photo of a X", "a photo of two X", "a photo of a red X",
"a photo of a X left of a Y".
