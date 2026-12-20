# Wave 21 | Astra pixel studies

Opt in with `PYDRAW_EXP=astra=1`. A process with no Astra setting keeps the existing pixel director. Use the same setting when replaying a study. An explicit Studio request continues to use the Studio camera.

```sh
PYDRAW_EXP=astra=1 python3 -m pydraw "a white rabbit to the right of a black cat" --seed 4 --size 512 -o pair.png
PYDRAW_EXP=astra=1 python3 -m pydraw "a smiling boy in a yellow raincoat" --seed 4 --size 512 -o boy.png
```

The new path uses existing Figure, Creature2D and Studio rules. A portrait adds a light field, clothing edges, eye highlights, cheeks, a smile and selected caps on the kit's projected landmarks. Explicit frame shapes override the random choice of glasses. Subjects with an action, companion or prop generally stay in the full scene. The animal rig keeps its old attachment points for multi-actor scenes unless `c2d=1` is set. Use `c2d=0` to turn off the 2D body path.

Pairs of foxes, cats and rabbits share one background, light and weather pass. Ordering uses the same left/right constraints as still life. A counted group moves together. A moon, wooden sill and reflected window light make the setting more legible. A tablecloth gets a foreshortened woven pattern. New pixel studies use a maximum 256-square working canvas and up to 192 pixel clusters per side. The generic pixel export also handles odd sizes and arbitrary resolution ratios. Its isolated-pixel pass now evaluates the cheap neighbour test in parallel with NumPy.

A separate compatibility repair for explicit Studio requests is on by default. WordNet can replace familiar nouns with narrower concepts, or parse rings and ferns as extra objects. If the regular Studio route declines, retry a small set of equivalents for painters that already draw these details. Set `PYDRAW_EXP=studio_alias=0` to disable the retry. The public parsed entities stay intact.

## Comparison

The comparison used seed 4, ordinary prompt text, one CPU process per run and Python hash seed 0. Each timing sums one pass through the prompts, excludes saving the images and includes imports inside plot. These are local observations and can vary with machine load. Use the same interpreter and optional vocabulary for both sides.

| Panel | Previous | Astra | Result |
| --- | ---: | ---: | --- |
| quality48 at 256, published faa3c09 | 26.01 s | 20.33 s | 48/48 completed, 16 images changed |
| quality48 at 256, historical checkout | 25.03 s | 20.33 s | Historical and published RGB hashes matched on all 48 |
| astra16 at 512, published faa3c09 | 35.44 s | 7.96 s | 16/16 completed |

The historical comparison used the system Python without WordNet, a cold first prompt and no warmup. The focused 16-prompt panel was committed before implementation, used WordNet, and had one tree warmup. It deliberately covers the supported subjects and overstates the speedup for general use. Astra also rendered all 16 at 1024. For each command below, start a new process with the chosen setting. To check out an older version, run this script by absolute path with PYTHONPATH pointing to that checkout.

```sh
PYTHONHASHSEED=0 PYTHONPATH=. PYDRAW_EXP=astra=1 python3 bench/astra_compare.py out/comparison --panel quality48 --cold --size 256
PYTHONHASHSEED=0 PYTHONPATH=. PYDRAW_EXP=astra=1 python3 bench/astra_compare.py out/studies --size 512
PYTHONPATH=. python3 -m pytest -q tests/test_astra.py tests/test_parse.py tests/test_studio_scenes.py tests/test_render.py::Render::test_styles
```

Visual inspection found more readable owl eyes, distinct animal coats and stronger separation between the dragon and castle. Both lemons are now left of the teapot. Several tradeoffs remain. The portraits repeat a similar pose and can crop a dress or remove a job-specific cue. Some animal poses lose shading. A cabin can acquire a lake the prompt never mentioned. Many complex actions and interiors are unchanged. No blind preference result or general quality percentage was measured.

The targeted suite passed 44 tests and 63 subtests with WordNet. The eight Astra tests also passed without WordNet. The parser comparison reports the two existing differences for a stack of books and a village street, leaving 611 of 613 unchanged. The exhaustive 500-concept render sweep was not run.
