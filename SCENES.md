# Studio scenes

Try the same drawing twice. Keep the camera, seed and image size fixed. Turn the coast from sunset to night.

```python
from pydraw import plot

words = "studio scene of a lighthouse on a rocky coast at sunset, watercolor"
sunset = plot(words, seed=4, size=512)
sunset.save("sunset.png")
plot(words.replace("sunset", "night"), seed=4, size=512).save("night.png")
print(sunset.scene["studio_scene"])
```

Run the code from this checkout. The new scenes use Python, NumPy, SciPy and Pillow on the CPU. No input photographs, saved arrays, meshes, neural networks or network calls are needed for these drawings. An image file in the gallery is a finished output.

```sh
python3 -m pip install numpy scipy Pillow
python3 -m pydraw "studio scene of a black cat with green eyes by a window" -s 4 --size 512 -v -o cat.png
python3 -m pydraw "a black cat with green eyes by a window" --studio -s 4 --size 512 -o same.png
```

Both commands ask for the same picture. Replace `studio scene of` with `studio-hq scene of` or use `--studio-hq` to sample a twice-as-wide and twice-as-tall canvas before reducing it. This takes more memory and time. For a quick exploration, start at 256 pixels. Use the same output size and quality when comparing two wordings.

## A few starting points

Put **studio scene of** before the text in either column. The unprefixed sentence goes through PyDraw's general drawing rules unless you explicitly select Studio.

| Start with | Try changing |
| --- | --- |
| a red fox in an autumn forest | a white fox with blue eyes in a snowy forest |
| a ginger tabby cat by a window | a sleeping black cat by a window |
| a rabbit in a spring meadow | a white rabbit in a snowy forest |
| an owl perched on a branch under a full moon | a snowy owl on a branch |
| a tiny red mushroom in a mossy forest | three glowing cyan mushrooms at night with fireflies |
| a lighthouse on a rocky coast at sunset | a lighthouse in a storm at night |
| a sailboat on a mountain lake at sunrise | two sailboats under the northern lights beside a cabin |
| three yellow ducks in a lake | a white duck in a lake at sunset |
| a castle with a dragon flying above it | a castle on a hill at blue hour |
| a red train crossing a stone bridge | a blue train crossing a bridge in the snowy mountains at night |
| a blue ceramic teapot beside two oranges | a steaming mug of coffee beside two pears, window light from the right |
| a sunflower in a blue vase | five red tulips in a white vase |
| a neon city street at night | a rainy neon street with a red car |
| an octopus underwater with coral and jellyfish | three pink jellyfish underwater with coral |
| a rocket blasting off into space | a blue planet with rings over snowy mountains |

Add `watercolor`, `oil painting`, `engraving`, `black and white` or `pixel art` for a different finish. The available details depend on the subject. For a tabletop, try changing the surface to marble, moving a pear to the left of an apple, or reversing the direction of window light.

## How the words reach the drawing

1. `pydraw.plot` reads an optional Studio cue and sends the subject to the regular parser. The scene route uses recognized nouns, counts, colours and relations. It reads lighting and material words from the same sentence.
2. Each supported composition builds its shapes procedurally. Fruit and porcelain use distance fields and a common light. The lake reflects the landscape. The animal portraits use layered fur and catchlights. The street uses perspective to place the shopfronts and reflections.
3. Separate seeded random streams control features such as terrain, clouds, fur and paper grain. They keep incidental details steadier when you edit the text. Changing the subject or object count may change the composition.
4. A final pass applies the requested medium. The image includes a replayable Python dictionary and a trace of the decisions.

```python
recipe = sunset.scene["studio_scene"]["recipe"]
assert plot(**recipe).to_png() == sunset.to_png()
print("\n".join(sunset.trace))
```

This is a finite set of drawing rules. It can reuse a composition, overlook a modifier or fail to recognize a noun. A recognized unsupported combination, such as a fox beside a teapot, goes back to the general renderer. Look for `"studio_scene" in image.scene` before reading scene-specific settings. The [portrait renderer](STUDIO.md) stores its results under `"studio"`.

Set `PYDRAW_EXP=studio=0` to disable the typed Studio cue. An explicit Studio style still takes precedence. The general parser also has a small independent repair for phrases such as “octopus underwater”. Set `PYDRAW_LANG_OFF=underwater` to reproduce the earlier interpretation. Some older general rules can use optional packages and vocabulary data. Versions of numerical libraries can affect exact pixels.

## Rebuild the comparison

```sh
python3 -m examples.scene_book --output gallery --verify
python3 -m examples.replay --book gallery --list
python3 -m examples.replay --book gallery --item china --replace oranges lemons -o lemons.png
```

Open `gallery/Scene Gallery.html` in a browser. Select a thumbnail or use the arrow keys. **General vs Studio** adds only the prefix. **Edit A** and **Edit B** compare the Studio result with a new sentence at the same seed and size. Highlights show the changed part of the prompt. The HTML contains compressed previews. Open PNG uses the adjacent `scenes` directory. Creating the viewer requires Pillow with WebP support.

The viewer displays precomputed images. **Copy Python** gives you the call to edit for a new image. The Gradio app in `app.py` accepts the same text in its prompt field. Its local Studio examples are independent of the version running on the public Space.

To check an existing gallery without reading any saved image, run `python3 -m examples.replay --book gallery --verify`. It redraws all 64 prompts and checks the SHA-256 hashes of their RGB bytes. Adding `--size 96` checks whether the text cue and explicit style agree on smaller images. Use the original size for the saved pixel hashes.
