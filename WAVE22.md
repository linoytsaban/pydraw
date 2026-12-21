# Natural Histories · Wave 22

The experiment asks whether one rule can do useful work on unrelated subjects. Three paths share the same Python functions. The night renderer draws the original iris. The macro renderer builds close-ups from local coordinates. The surface renderer works on the general engine’s object masks and geometry. All run on CPU. No image files, trained encoders, model weights or network calls enter the new rendering path.

## Try an original prompt

Run from the project root or the extracted gallery source folder. The tested environment includes Python 3.13, NumPy, Pillow, SciPy, matplotlib, scikit-image and NLTK with the WordNet dictionary. The macro equations work without WordNet. General vocabulary depends on the installed dictionary.

```python
from pydraw import plot
image = plot("a wet violet butterfly with amber dragon eyes", style="macro", size=1024, seed=9)
image.save("wings.png")
print(image.trace)
```

For a scene try `plot("a copper teapot beside a wet red apple", style="surface", seed=18, size=640)`. Try changing copper to silver. The Space also accepts `surface study of a copper teapot beside a wet red apple` directly in the prompt. In the gallery, select Compare and drag over the picture. Each pair keeps seed 18. The browser displays saved images. Use Python to generate new prompts.

## How it works

- fields.py bends long fibres with coarse and fine noise. Their coordinates follow the iris radius, petal growth axis, fruit sections, feather barbs, leaf veins or wing fans.
- macro.py builds geometry, base pigment and relief. It can project a second procedural function into wing spots, a feather marking or a flower center. The functions work in local coordinates and draw from scratch. Two subjects can sit beside, above or below one another. The count grammar covers two through four copies of selected subjects. Use “macro of” or “extreme macro of” to request this path without a style argument.
- coatings.py computes normals from relief. Shared finishes include wood, copper, silver, gold, scales, velvet, iridescence and fibres. Wet surfaces sample the underlying color through convex drops placed inside the host.
- finish.py applies those same rules to the general scene via the G-buffer. The local surface operator has no teapot, dragon or apple branch. Flat areas and missing geometry in the original object remain limitations.
- night.py resolves cat, goat and dragon pupils and distinguishes an iris flower from an eye. The earlier night gallery uses the same functions. gbuf.py crops supersampled still-life channels consistently at odd sizes.

## Independent checks

To build the gallery and source archive from the repository, run `PYTHONPATH=. python tools/wave22.py` from the project root. This writes to `~/Downloads/PyDraw-Wave22`. From the unzipped source run `python replay.py` to regenerate all 30 gallery prints and compare SHA-256 hashes over RGB bytes without any reference images. Use `python replay.py 1 12` for two pairs. Hashes can change with library versions, interpreter settings and optional vocabulary. Run `PYTHONPATH=. python bench/transfer22.py` for 64 combinations at seed 51 with Pillow image reads blocked. Columns from left to right are natural, wet, copper, wooden, iridescent, scaly, velvet and silver. Rows are sunflower, poppy, leaf, feather, butterfly, kiwi, lemon and dahlia. This checks distinct output and routing. It cannot measure visual preference.

The macro grammar is intentionally narrow. It can ignore unsupported modifiers and some compound subjects. It does not infer arbitrary animal anatomy or physical interactions. Tilt, reflections, refraction and shadows are approximations. Rings and the reflected window use stylized geometry. Some material changes hide detail. Default ordinary prompts retain the existing engine. Generation has no training stage.
