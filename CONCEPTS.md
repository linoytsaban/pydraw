# Writing a pydraw concept

A concept is a Python function that draws one kind of thing, registered with real-world facts.
Concept modules live in `pydraw/concepts/<group>.py` and are discovered automatically.
**No image files, no bitmaps, no pixel arrays, no external packages, no text/letters drawn.** Shapes and rules only.

```python
from ..kit import *          # concept, lit_ellipse, lit_capsule, lit_box, lit_poly, mix, scale, darker, lighter,
                             # color_of, hazed, fbm, noise, rot_pts, math, COLORS

@concept("cup", height=.10, aspect=1.15, row="front", setting="table",
         synonyms=["mug", "coffee cup", "teacup"], default_color=(235, 232, 225))
def draw_cup(cv, ctx, inst):
    L = ctx.L
    c = color_of(inst)                         # prompt colour ("a red cup") or default_color
    x, y, h, w = inst.x, inst.y, inst.h, inst.w  # y = ground contact line; object occupies [x-w/2, x+w/2] x [y-h, y]
    ...
```

## Registration fields
- `height`: real-world height in metres of what you draw (side view bounding box). Drives scale vs other objects.
- `aspect`: drawn width / drawn height. `inst.w = inst.h * aspect`. Make your drawing fill this box.
- `row`: default depth band: "front" (small things), "mid" (cars), "back" (houses, trees), "sky" (unused for ground things).
- `setting`: where it lives when the prompt names no place: "field", "table" (tabletop: cups, food, phones),
  "room" (furniture, appliances), "street" (vehicles, street furniture), "water" (boats), "snow", "beach", "sky".
- `synonyms`: other nouns for it (singular; plurals are derived automatically: s/es/ies, knife->knives, person->people).
  `plurals={"singular": "plural"}` for irregular ones. `implied_colors={"taxi": "yellow"}` for nouns that imply a colour.
- `flying=True` for things drawn in the sky by default (airplane, kite). They get `inst.pose == "flying"`.
- `animal=True` for creatures. `on_top`: fraction of height where something placed "on" it rests (table top ~ .95).
- `default_color`: (r, g, b) used when the prompt gives no colour.

## Drawing rules
- `inst.x` is the horizontal centre, `inst.y` the ground line, `inst.h` / `inst.w` the box in pixels.
  `inst.facing` is "left" or "right": mirror anything with a front (animals, vehicles, people). Use `f = -1 if inst.facing == "left" else 1`.
- **The prompt colour must be clearly visible on the main body** (`color_of(inst)`): "a purple potted plant" -> purple pot,
  "a pink dog" -> pink coat, "a yellow dining table" -> yellow table. Keep secondary parts in natural colours.
- Shade with the shared light: `lit_ellipse(cv, L, cx, cy, rx, ry, rgb)`, `lit_capsule(cv, L, ax, ay, bx, by, r, rgb)`,
  `lit_box(cv, L, x0, y0, x1, y1, depth, rgb, side)`, `L.shade(rgb, nx, ny, nz)` for a custom normal, `L.flat(rgb, 0..1)`.
  `cv.ellipse/poly/capsule(..., color)` draw unlit; color can be a function `(x, y) -> rgb` for gradients/patterns.
- Far things fade: wrap colours with `hazed(ctx, inst, rgb)` for big background objects.
- React to context when it is cheap: `ctx.time == "night"` (lights on), `ctx.place == "snow"` (snow on top), etc.
- **Default style is pixel art drawn at 128x128**, then upscaled. Objects are often 15-60 px tall. Favour a bold,
  instantly recognisable silhouette and 2-4 big colour masses over fine detail; details under ~1 px vanish.
  It must also look good in `style="smooth"` (anti-aliased, 512 px).
- Recognisability is the goal: a viewer (and a VLM judge) must name the object from the picture alone,
  count instances, read its colour, and tell left from right.
- Mark each non-obvious drawing decision with a `# rule:` comment (we count rules).

## Testing
    python -m pydraw.preview cup out/cup.png            # 8 standard prompts, pixel style
    python -m pydraw.preview cup out/cup_s.png --smooth
    python -m pydraw.preview cup out/x.png --prompts "a cup on a table" "four cups"
    python -m pydraw "a red cup left of a laptop" -o out/a.png -v    # -v prints every rule that fired
Then open the PNG and look at it. Iterate until each concept is unmistakable.
