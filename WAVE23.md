# Small worlds · PyDraw 23

A butterfly can be a separate animal, painted pigment on a teapot, or a motif suspended in a glass sphere. This pass separates the role from the drawing rule. The surface renderer delegates a recognized inner description to an existing procedural renderer and places the result in the host's coordinates. The generator reads no reference pictures and uses no trained model.

## Try it

Use the existing PyDraw Python environment. The development setup used Python 3.13, NumPy, SciPy, Pillow, scikit-image, matplotlib and NLTK with the WordNet corpus. The gallery itself works offline without Python.

```python
from pydraw import plot
plot("a glass sphere containing a miniature scene of a red fox in snow",
     seed=4, size=768).save("fox.png")
plot("a white teapot painted with a blue butterfly beside a green apple",
     style="surface", seed=12, size=512).save("tea.png")
```

The surface path is also available through a prompt starting with “surface study of”. Recognized glass containers with contents work on the default path. Ordinary unadorned objects retain their old route. For nested landscapes, prefix the inner description with “a miniature scene of”. For a design use “painted with”, “printed with”, “engraved with” or “embossed with”. Changing the design leaves the host geometry fixed.

## Geometry

The glass study uses orthographic rays and a solid sphere. It evaluates Snell's law at both crossings, samples a procedural design at the equatorial plane, then mixes transmission and reflection with a Schlick approximation. A second beam is traced onto the table and accumulated as a light pattern. Bokeh, environment lighting, contact shadows and floor reflections are approximations. The miniature is a two-dimensional drawing inside the sphere. Multiple spheres do not recursively refract one another.

Painted objects use the largest inscribed area of an object mask, approximate curvature and existing shading. Engraving uses a signed slope of the generated pigment and coverage. Extreme highlights can hide detail. This is a limited grammar. It handles up to three glass balls, simple pair relations and supported motifs. Complex prompts can drop words or use the older renderer.

## Evidence

The ten prompts in bench/wave23.txt were chosen before coding. The comparison uses the old da3e7c0 checkout and the new branch at seed 12, 448 px, surface style. The examples guided development and are not a blind benchmark. The separate transfer grid uses seed 4 with four hosts and six motifs. The gallery contains pre-rendered results. The source archive contains code and a manifest, separate from the pictures.

Unpack source.zip and run `python replay.py` to compare regenerated RGB hashes, or `python replay.py print0.png` for a quick check. Exact hashes can depend on the environment. The old renders are excluded from this check. To build the current prints and transfer gallery run `PYTHONPATH=. python tools/wave23.py` from the project root. The optional comparison tab requires the previous checkout's ten PNGs in the output folder.
