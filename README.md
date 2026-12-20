<div align="center">
  <a href="https://huggingface.co/spaces/HuggingFaceSwarms/pydraw" target="_blank">
    <img alt="Hugging Face Space: PyDraw demo" src="https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Demo-ffc107?color=ffc107&logoColor=white" />
  </a>
</div>

# PyDraw: can Python be an image generator?

Most of today's image generators are neural networks with billions of learned weights. PyDraw asks a different question: how far can you get with plain Python, where every line, shape, shadow and colour comes from a rule someone could read? No weights, no training, no diffusion, no GPU.

PyDraw turns a text prompt into a picture. It reads the prompt with a hand-written grammar, lays out a scene, and draws each thing in it with rules for construction, light, colour and style. A noun it has no rules for is looked up in [WordNet](https://wordnet.princeton.edu), a plain English dictionary of "is-a" links, and drawn from the closest family it knows: a tapir is an odd-toed ungulate, a mammal, so it gets a four-legged body.

The original waves were built with Claude Code agents working in parallel, then judged against frozen prompt sets. The Studio tests also check that the displayed prompts reproduce the example images. Some of those judges use models; the generator itself never does. This is a work in progress, and we're documenting it live: each wave's brief is in `WAVE*.md`, its research is in `docs/`, and the running log is in `NOTES.md`.

## Try it out

Try PyDraw in the browser on [Hugging Face](https://huggingface.co/spaces/HuggingFaceSwarms/pydraw), where each picture comes with the list of rules that fired to draw it.

To run it locally you need Python 3 and a few plain libraries (numpy, scipy, scikit-image, Pillow, matplotlib and nltk), plus the WordNet data:

```sh
git clone https://github.com/linoytsaban/pydraw
cd pydraw
pip install numpy scipy scikit-image pillow matplotlib nltk
python -m nltk.downloader wordnet
python -m pydraw "a fox in the snow at dusk, watercolor" -o fox.png --size 512 --seed 0
```

| Option | What it does |
|---|---|
| `-o FILE`, `--out FILE` | where to save the picture (default `out.png`) |
| `--size N` | picture size in pixels (default 384) |
| `-s N`, `--seed N` | random seed for the choices the prompt leaves open (default 0) |
| `-v`, `--verbose` | print every rule that fired |
| `--studio`, `--studio-hq` | use Studio for supported scenes or an adult portrait with one or four samples per pixel |

With no style word you get pixel art. Name a style in the prompt to change it: watercolor, oil painting, gouache, ink and wash, pen and ink, pencil, charcoal, linocut, comic, sumi-e or anime.

## Studio scenes

Use the prefix **studio scene of** in the [Space](https://huggingface.co/spaces/HuggingFaceSwarms/pydraw) or in Python. You can also pass the same subject words with `style="studio"`. Change one word and keep the seed fixed to see its effect.

```python
from pydraw import plot

text = "studio scene of a blue ceramic teapot beside two oranges on a wooden table"
plot(text, seed=4, size=512).save("oranges.png")
plot(text.replace("oranges", "lemons"), seed=4, size=512).save("lemons.png")
```

[Explore the supported scenes and make an offline gallery](SCENES.md). PyDraw renders each picture from words, a seed and a size. The reference grid below is an output. Rendering uses no input artwork.

![Sixteen Studio scenes including a fox, a lighthouse, a dragon, a neon street, an octopus and a still life](scenes.jpg)

## Studio portraits

Type **studio portrait** into the same prompt you give to PyDraw. Keep the seed fixed while you change the expression, the angle of the face, the light or the drawing technique.

```python
from pydraw import plot

face = plot("studio portrait of a woman with two copper braids, freckles, "
            "a crooked smile and one raised eyebrow, window light from the right",
            seed=4, size=384)
face.save("portrait.png")
```

Every Studio portrait carries its inputs in `face.scene["studio"]["recipe"]`. Pass them to `plot(**recipe)` to replay the picture, or change the text to draw a variation. Run `python3 -m examples.prompt_book --draft --anatomy --verify` for a local gallery that checks each copied prompt against its image.

[Read the Studio guide](STUDIO.md) for more prompts, the *One Drop* satire and a portrait drawn with the source code that made it. Studio runs on the CPU. In the Space, open **Rules that fired** to copy the Python call.

![Nine different Studio portraits, including neon rain, gold-rimmed glasses, a miniature python and window light](studio.png)

## What is in this repository

| Path | What it holds |
|---|---|
| `pydraw/` | the parser, layout and drawing rules, including Studio portraits and scenes |
| `pydraw3d/` | an optional 3D path (a ray marcher and generator families for open-vocabulary nouns): about 38,000 lines |
| `examples/` | reproducible prompt galleries, Portrait Lab and command-line replay |
| `tests/` | tests, for example `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` |
| `bench/` | the prompt sets, sheets and critics used to judge each wave |
| `docs/` | the research behind the rules: drawing and painting guides turned into rules, and studies that copy free-licence pictures to learn what is missing |
| `WAVE*.md`, `NOTES.md` | the brief for each wave of work, and the running log |

New behaviour usually arrives behind switches, set with the `PYDRAW_EXP` environment variable (for example `PYDRAW_EXP=fig2d=1`), and stays off by default until it has been compared against the current output.
