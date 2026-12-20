# PyDraw Studio

This guide covers portraits. For wildlife, landscapes, still life and other subjects, see [Studio scenes](SCENES.md).

A single prompt sets the shape of a head, the position of the jaw and eyelids, the camera, the light and the drawing technique. The renderer uses Python, NumPy, SciPy and Pillow on the CPU. All shapes, colours, textures and type are generated from code. There are no learned weights, loaded pictures, scanned meshes or traced landmarks.

## Start with words

Run these commands from the checkout root. Studio uses NumPy, SciPy and Pillow. The general scene renderer can also use scikit-image, matplotlib, NLTK and WordNet.

```sh
python3 -m pip install numpy scipy Pillow
python3 -m pydraw "studio portrait of a woman with dark curls, freckles, a crooked smile and one raised eyebrow, window light from the right" -s 4 --size 256 -o preview.png -v
```

Or use the existing Python interface. This example changes the smile while holding the rest of the prompt and the seed fixed.

```python
from pydraw import plot

sitter = ("studio portrait of a 35 year old man with short dark hair, hazel eyes, "
          "olive skin, stubble and a navy jacket, facing 15 degrees right, "
          "looking at the camera, window light from the right, tight crop")
for name, expression in [("rest", "a neutral expression"), ("grin", "a gap-toothed grin and dimples")]:
    image = plot(f"{sitter}, {expression}", seed=11, size=384)
    image.save(name + ".png")
    info = image.scene["studio"]
    print(info["recipe"], info["mode"], info["yaw"])
```

The words `studio portrait`, `studio headshot`, `studio close-up` or `studio bust` select the renderer. For four samples per pixel use `studio-hq portrait`. An existing portrait prompt can use `style="studio"` or `style="studio-hq"` in Python and `--studio` or `--studio-hq` on the command line. Start small for quick edits. Increasing the size and sample count increases memory use and render time.

Studio portrait mode draws a single adult. It passes groups, children, full bodies and unrelated subjects back to PyDraw. Check for `"studio" in image.scene` before reading the portrait settings. Set `PYDRAW_EXP=studio=1` to try Studio on eligible portraits by default or `PYDRAW_EXP=studio=0` to disable the text cue. Explicit Studio styles still work.

### Replay and edit

The result stores the four arguments required to draw it again. For an exact comparison keep the code, library versions, seed and resolution fixed. A copied prompt can specify the quality in words, so you can also call `plot(text, seed=seed, size=size)` without a renderer argument.

```python
recipe = info["recipe"]
plot(**recipe).save("same-grin.png")
edited = dict(recipe, text=recipe["text"].replace("window light from the right", "black and white"))
plot(**edited).save("monochrome.png")
```

Use `image.to_pil()` for a Pillow image or `image.to_png()` for encoded bytes. Reading `image.pixels` expands the packed image into editable rows of RGB tuples, which costs more memory for a large print.

The command line prints a runnable Python snippet with `-v`. The optional Gradio playground in `app.py` uses the same function. Its **Studio portraits** examples fill in a prompt, seed, renderer and size. Open the trace after drawing for the Python call and resolved settings.

### Prompt book

```sh
python3 -m examples.prompt_book --draft --anatomy --output proof
python3 -m examples.prompt_book --anatomy --output prompt-book --cache out/frames
python3 -m examples.replay --book prompt-book --item arch --replace "one raised eyebrow" "eyes closed" --fast --size 256
```

Open `prompt-book/index.html` locally. With `--anatomy` the book contains 68 portraits.

- **Portraits** has 12 sittings. On the Holmes portrait, **Show full description** expands the name into ordinary words.
- **Anatomy** has six sets of four. Each set keeps the seed and the rest of the sentence fixed. Choose a feature, select a different ending and check **Compare** to drag a divider between the first and current versions.
- **Mix & match** combines two sitters, four expressions and three looks. The coloured words in the prompt show exactly what changed.
- **Studies** has eight repeatable benchmarks. Supply `--previous OTHER_BOOK` to turn it into **Compare**. The builder checks that the earlier images match their saved RGB hashes and that all eight inputs agree on prompt, seed, size and sampling.

The HTML displays completed renders. **Copy prompt** includes `studio-hq` for the high-quality edition. Set the seed and size shown under the portrait. **Copy Python** includes the complete original call. To draw a new picture, edit the copied text and run the call or use `examples.replay`. Each entry also has a lossless PNG and an RGB checksum in `recipes.json`.

Add `--verify` to the book command to draw every copied prompt without a style argument and compare the RGB pixels to the saved pictures. The full edition checks 70 descriptions, including both name expansions. This takes about as much additional time as rendering the book.

To check an existing book without modifying it, run `python3 -m examples.replay --book prompt-book --verify`. The only file needed from the book is `recipes.json`. With `--size 64`, the check compares the copied prompt and the Python call at 64 pixels. Omit the size to compare against the saved full-resolution RGB hashes.

For just the 24 anatomy pictures and a labelled contact sheet, use the standalone example.

```sh
python3 -m examples.anatomy --output demo
python3 -m examples.replay --book demo/anatomy --item smile-3 -o original.png
python3 -m examples.replay --book demo/anatomy --item smile-3 --replace "a gap-toothed grin" "a slight smile" -o edited.png
```

## Direct the sitter

| Change | Phrases to try |
| --- | --- |
| Camera | `facing the camera`, `three-quarter view`, `in profile facing right`, `tight crop`, `on the left third` |
| Angles | `facing 25 degrees right`, `chin down 5 degrees`, `head tilted 2 degrees left`, `shoulders turned 20 degrees left` |
| Gaze and lids | `looking at the camera`, `looking down to the right`, `winking with her left eye`, `eyes closed`, `squinting`, `intense gaze` |
| Expression | `slight smile`, `crooked smile`, `one raised eyebrow`, `laughing`, `worried`, `angry`, `surprised`, `sad` |
| Mouth | `lips parted`, `showing teeth`, `gap-toothed grin`, `no teeth`, `full lips`, `red lipstick` |
| Face | `square jaw`, `high cheekbones`, `short chin`, `button nose`, `long aquiline nose`, `small ears`, `cleft chin` |
| Features | `hooded blue eyes`, `wide-set eyes`, `arched eyebrows`, `dark circles`, `dimples`, `beauty mark on her cheek` |
| Skin | `matte skin`, `dewy skin`, `rosy cheeks`, `a few freckles`, `heavy freckles`, `no freckles` |
| Hair | `pixie cut`, `wavy bob`, `buzz cut`, `long curly hair`, `ponytail`, `bun`, `bangs`, `two copper braids`, `a braid over her right shoulder` |
| Greying | `silver temples`, `salt-and-pepper hair`, `a salt-and-pepper beard`, `a white beard` |
| Details | `stubble`, `white beard`, `round gold glasses`, `sunglasses`, `gold hoop earrings`, `silver teardrop earrings` |
| Colour | `teal sweater`, `black turtleneck`, `navy jacket`, `charcoal backdrop`, `muted sage background` |
| Hand | `raising a hand`, `high five`, `palm up`, `holding one drop of Python` |

`Facing the camera` turns the head straight ahead. `Looking at the camera` directs the eyes. Try `facing 25 degrees left, looking at the camera` for a turned head with direct eye contact. Camera and light directions use the viewer’s left and right. Body details like a wink or a braid use the sitter’s.

A raised hand has five digits. Ask for `seven fingers` for the investor-demo joke. The hand needs room, so these compositions choose their own framing. A cupped palm and the little python in the ruby drop work with other sitters too.

Age changes soft tissue, skin, grey hair and the jawline. The grammar accepts phrases such as `42-year-old`, `forty-two years old` and `in her early 40s`. Seeded proportions stay stable when expression and lighting change. The grammar has a finite vocabulary. It can ignore unfamiliar details or misread ambiguous descriptions. Try one change at a time and inspect `image.scene["studio"]` and `image.trace`.

![The same seed with straight and wavy chestnut hair](hair-pair.png)

## Light and medium

| Prompt words | Pass | What changes |
| --- | --- | --- |
| `portrait` | `photo` | Soft key light, bounced light, lens focus and grain |
| `window light` | `daylight` | A soft window, catchlights and a defocused background |
| `black and white` | `noir` | A monochrome portrait with directional lighting |
| `Rembrandt lighting`, `split lighting` | `photo` or `noir` | A key light angled across the nose or further to the side |
| `butterfly lighting`, `clamshell lighting` | `photo` or `noir` | A high frontal key or softer fill below the face |
| `softbox 42 degrees from the left` | `softbox` | An explicit lamp direction and projected shadows |
| `clay pass`, `depth pass`, `normal pass`, `pigment pass` | Surface views | Shape, distance, orientation or base colour |
| `conference stage` | `stage` | Stage lights with optional `droplet logo`, `sweating` and `numbered fingertips` on a raised hand |
| `golden hour` | `golden` | Dappled sunlight and a defocused garden |
| `neon rain` | `neon` | Cool and warm edges, street lights and rain streaks |
| `window blinds` | `window` | Stripes of sunlight over the face |
| `press lighting` | `editorial` | Blue backdrop and a strip of light on the hair and sweater |
| `oil painting` | `paint` | Layered strokes following local contours and colour boundaries |
| `pen and ink` | `ink` | Line weight and hatching guided by the forms |
| `anime` | `cel` | Light bands and outlines |
| `pixel art` | `pixel` | A coarse grid with a limited palette and sharp pixel boundaries |

The four named lighting patterns move the light relative to the direction of the face. Add `light from the right` or `light from the left` to pick the side for an angled light. Check `image.scene["studio"]["lighting_pattern"]` to see which pattern was selected. Use one medium at a time.

For a contact sheet of nine complete prompts run `python3 -m examples.studio`. To recreate the straight and wavy hair comparison run `python3 -m examples.waves`.

For a direct comparison, keep the seed, view and angle fixed and add the medium to the prompt.

```python
from pydraw import plot

text = "studio portrait of a woman with two copper braids, freckles, facing 20 degrees left"
for look in ("neon rain", "oil painting", "clay pass"):
    plot(f"{text}, {look}", seed=4, size=320).save(look.replace(" ", "-") + ".png")
```

## Portrait Lab

The HTML viewer shows 1,080 WebPs made from 120 camera exposures. It shows one seeded face at three ages, five head turns, eight expressions and nine looks. It works offline. **Compare ages** locks the two sides to 24 and 78. **Pin frame** freezes any view on the left while the controls change the right. Drag the divider, save either image, or open **Render this in Python** for both recipes. The arrow keys move within controls or turn the focused portrait. Escape exits comparison.

```sh
python3 -m examples.studio_lab --size 160 --samples 1 --output proof.html
python3 -m examples.studio_lab --linked --output "Portrait Lab.html" --cache out/frames
```

The second command makes the full 480-pixel, four-sample edition. Keep `lab-poses-480-4` next to `Portrait Lab.html` and open the HTML in your browser. The first pose is embedded, so it appears even before the other files load. If you received a ZIP, extract the entire folder first. Omit `--linked` to embed everything in a single large HTML file.

Rebuilding the complete viewer takes substantially longer than a single portrait and needs Pillow with WebP support. The browser displays compressed copies. A Python recipe renders a fresh PNG from scratch. When comparing, **Copy left prompt** and **Copy right prompt** give you the two descriptions separately. Use the seed and size above the Python code.

## Move the light

Run `python3 -m examples.relight` to trace one sitter, then open `lighting/light-table.html` locally. Drag the lamp from −84° to +84° in six-degree steps. Watch the nose cast a shadow, the catchlight move over the iris and the highlight sweep across the curls. The browser displays 29 images computed in Python. It also lets you inspect the clay, depth, normal and pigment passes and save any of the views.

The shadow calculation uses the nearest visible surface at each pixel. It cannot include a hidden object outside this depth map. Use `--size 160 --samples 1` for a quick proof or `--output` to choose a directory. The interactive study needs Pillow with WebP support.

## One Drop

The poster is a satirical illustration. Its test report is the punchline. The name Elizabeth Holmes expands to a description that anyone can edit. It sets ordinary words for the hairline, eye colour, pose, wardrobe and other details. Explicit traits in the prompt override those defaults. This is one editorial shorthand. There is no general lookup of faces by name.

![A miniature yellow python in a red droplet above a cupped palm. One drop. A million tests. One passed and 999,999 skipped.](one-drop-poster.png)

```python
from pydraw import plot

cover = plot("studio portrait of Elizabeth Holmes holding one drop of Python",
             seed=3, size=640, style="studio-hq")
cover.save("one-drop-of-python.png")
details = cover.scene["studio"]
print(details["expanded_prompt"])
without_name = dict(details["recipe"], text=details["expanded_prompt"])
plot(**without_name).save("same-image-from-words.png")
```

`python3 -m examples.portrait_study` writes two 768-pixel stills to `studies/`. `python3 -m examples.poster` adds PyDraw’s stroke lettering and page layout to the portrait for a 1080 × 1350 poster. Gallery pictures are outputs. Removing them leaves generation unchanged.

### Read the portrait

Add `drawn in Python source code` to any supported portrait. The type comes from the functions that drew the surfaces. A print 5,760 pixels wide contains 480 columns of characters. A small preview can show only a fraction of the text.

```python
from pydraw import plot

plot("studio portrait of a man with glasses drawn in Python source code",
     seed=3, size=1440).save("source.png")
```

Run `python3 -m examples.source_print` and open `print/read-the-portrait.html`. Select a feature or drag the marker. The magnifier shows a patch of type, and the highlighted source line identifies the selected character. The arrow keys move one cell. Hold Shift to move twelve. **Full function** shows the rest of the code.

The print has 480 columns and 320 rows of type. Each 12 × 18 cell uses a stroke from PyDraw's own alphabet or extra Python punctuation. The renderer selects excerpts from 13 functions using materials and local head coordinates. For example, `eyes.color` supplies the letters in the eye and `droplet.snake` supplies the ones in the python. A feature can involve several functions. The reader names the one chosen for the print. Spaces separate excerpts, and the compact text on the page uses a different layout from the original file. The full function keeps its indentation.

The light comes from the typeset strokes. The program saves a lossless 5,760-pixel square PNG, a WebP and a standalone reader. Use `--columns 120` for a quick proof or `--output` to choose a folder. Run it from a source checkout with Pillow's WebP support. No desktop application or installed font is needed.

### Above Forecast

An investor asks a fictional founder to hold up five fingers. His counting lights find seven. He breaks into a sweat, then the projector announces that he beat the forecast by 40 percent. Both stills use `plot()`. The fictional performance in `examples/pitch_motion.py` interpolates the pose and expressions over time. The timed slide and soundtrack belong to the film.

```sh
python3 -m examples.pitch
python3 -m examples.pitch_motion --size 900 --output seven-fingers.mp4 --cache out/frames
python3 -m examples.space_demo --kit ~/space-demo-kit --output above-forecast.mp4 --cache out/frames
```

The first command saves two stills. The second draws a 30 fps performance and uses FFmpeg for encoding. The third builds or reuses the same performance and passes it to the [Hugging Face Space Demo Kit](https://github.com/huggingface/space-demo-kit) in a temporary directory. For that command, install FFmpeg including ffprobe, the kit's dependencies and its Playwright Chromium browser. The example uses the `i2v` template from [revision 58456e3](https://github.com/huggingface/space-demo-kit/commit/58456e3). It renders the template offscreen in a separate process. Append `--single-process` to the final command if the environment restricts Chromium's worker processes. The kit has no need to record the desktop, an existing browser window or a live Space. The result is labelled as a local Studio preview. The like count is a production-time snapshot and can be set with `--likes`. The ending omits the template's invitation to try an unreleased feature live.

### Optional sound

Run `python3 -m examples.score` after rendering the silent demo to write `above-forecast-sound.mp4`. For the shorter performance, use `python3 -m examples.score seven-fingers.mp4 --output seven-fingers-sound.mp4`.

Python synthesizes the stereo track at 48 kHz. Damped tones, filtered noise and two falling notes follow the projected numbers and the wink. The timing comes from `forecast.CUES` and `forecast.SALES`. FFmpeg copies the picture stream and adds AAC audio. Both original clips stay silent.

### Resume a long render

The optional `--cache out/frames` keeps finished outputs and checksums. Rerun a command after an interruption to resume. The movie and the kit share the same frames when the size and sample count agree. Changing the renderer starts a fresh directory. Omit the flag for a temporary workspace.

## Inside the renderer

1. `pydraw/figure/studio/grammar.py` and `identity.py` separate stable proportions from local feature words. `acting.py` maps the existing PyDraw face vocabulary onto the brows, jaw, mouth, cheeks and lids.
2. `model.py` ray-marches a field assembled from the skull, cheek and jaw relief, nose, lips, ears, hair, neck and clothes. `eyes.py` shades the exposed eye between the lids. `lips.py` carves the mouth and shades the teeth.
3. `hair.py`, `fibres.py`, `plaits.py` and `strands.py` combine volume, guide locks, woven braids, brow hairs, lashes and depth-tested flyaways. `skin.py` estimates curvature from neighbouring normals, shades creases and diffuses light within depth boundaries.
4. `capture()` returns colour, depth, normals, local positions, visibility and material masks. `develop()` interprets those buffers in the chosen medium. The portrait and foreground hands use separate cameras, and the hand shares depth and lighting buffers with the sitter.
5. The viewers reuse common geometry across a set of lights or media. Each of those views also has a full prompt. `examples.check_prompts` checks the optimised renders against independent calls to `plot()` before WebP compression.

Geometric proportions use head-height units. Lighting and skin scattering are approximations. Individual wisps, hatch marks, pupils and brush strokes can shift at extreme angles or between resolutions. The result is a stylized portrait. Rendering cost and memory scale with pixel count and the sample grid. Start small when editing.

Run the focused checks from the project root.

```sh
python3 -W error -m unittest discover -s tests -p 'test_studio*.py'
python3 -m examples.check_prompts
python3 -m examples.check_prompts --all --size 64
python3 -m examples.check_prompts --samples 4 --size 96
```

This work builds on the supplied SDF portrait handoff and PyDraw's figure, expression and typography code. The lens and film treatment in the handoff was inspired by [Winter Mail](https://github.com/gokayfem/winter-mail) by gokayfem.
