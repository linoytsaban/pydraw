<div align="center">
  <a href="https://huggingface.co/spaces/HuggingFaceSwarms/pydraw" target="_blank">
    <img alt="Hugging Face Space: PyDraw demo" src="https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Demo-ffc107?color=ffc107&logoColor=white" />
  </a>
</div>

# PyDraw: can Python be an image generator?

Most of today's image generators are neural networks with billions of learned weights. PyDraw asks a different question: how far can you get with plain Python, where every line, shape, shadow and colour comes from a rule someone could read? No weights, no training, no diffusion, no GPU.

PyDraw turns a text prompt into a picture. It reads the prompt with a hand-written grammar, lays out a scene, and draws each thing in it with rules for construction, light, colour and style. A noun it has no rules for is looked up in [WordNet](https://wordnet.princeton.edu), a plain English dictionary of "is-a" links, and drawn from the closest family it knows: a tapir is an odd-toed ungulate, a mammal, so it gets a four-legged body.

The code is written by Claude Code agents working in parallel lanes, one "wave" at a time, and judged against frozen prompt sets. Some of those judges use models; the generator itself never does. This is a work in progress, and we're documenting it live: each wave's brief is in `WAVE*.md`, its research is in `docs/`, and the running log is in `NOTES.md`.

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

With no style word you get pixel art. Name a style in the prompt to change it: watercolor, oil painting, gouache, ink and wash, pen and ink, pencil, charcoal, linocut, comic, sumi-e or anime.

## What is in this repository

| Path | What it holds |
|---|---|
| `pydraw/` | the generator: 166 Python files and about 105,000 lines, with about 500 hand-written concepts |
| `pydraw3d/` | an optional 3D path (a ray marcher and generator families for open-vocabulary nouns): about 38,000 lines |
| `tests/` | tests, for example `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` |
| `bench/` | the prompt sets, sheets and critics used to judge each wave |
| `docs/` | the research behind the rules: drawing and painting guides turned into rules, and studies that copy free-licence pictures to learn what is missing |
| `WAVE*.md`, `NOTES.md` | the brief for each wave of work, and the running log |

New behaviour usually arrives behind switches, set with the `PYDRAW_EXP` environment variable (for example `PYDRAW_EXP=fig2d=1`), and stays off by default until it has been compared against the current output.
