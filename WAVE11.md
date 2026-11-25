# Wave 11: bigger, out-of-the-box ideas (pure code only)

The user's brief: "think out of the box, push to the limits. The only condition: text in, image out, the whole path
from text to image purely in code; no image generation model, no learned weights in generation." And: don't overfit
GenEval; aim at how far pure-code image generation can reach.

Where we are (read NOTES.md, pydraw3d/FAMILIES.md, pydraw3d/MODELS.md):
- pydraw: parser + layout + 495 hand-made pixel concepts. pydraw3d: numpy SDF ray-marcher (sun/sky, soft shadows,
  AO, reflections, haze), painting algorithms (pydraw3d/paint.py), and open vocabulary: WordNet -> ~45 generator
  families (pydraw3d/families/*.py) -> any common noun (held-out common nouns drawn: 69%).
- Known weak spots: bare / empty backgrounds; no poses or actions (verbs are the most common dropped words:
  racing, howling, sleeping, crawling, swimming, hanging, balancing, sharing...); people are basic; no glass /
  transparency; no underwater scene; imaginative prompts ("a castle made of cheese", "a teapot shaped like a pumpkin",
  "a tortoise with a garden on its shell") come out literal or broken; 3D is slow (3-20 s per image on CPU).

Rules for every agent:
- Pure code: numpy/scipy/stdlib + WordNet as data. No learned models, no image files, no meshes from disk.
- CPU ONLY. Never touch the GPU (no torch.cuda, no VLM judge). Judge your work by rendering and LOOKING at PNGs
  with the Read tool; be honest and critical.
- You work in your own git worktree. Commit there as you go (git identity is already configured; never change it)
  with clear messages ending in "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Do not push. The
  coordinator merges branches, so keep changes focused and avoid gratuitous reformatting of shared files
  (pydraw3d/__init__.py, pydraw/understanding.py, pydraw/layout.py): add new modules and small hooks.
- Regression gates before you finish: `PYTHONPATH=. python -m pytest -q tests/test_parse.py` passes; GenEval
  parses unchanged (run the check in bench/check_parse_regress.py if present, else compare
  [e["concept"] for e in parse(p, [])["entities"]] over bench_geneval.jsonl before/after your change); 3D still
  renders `a photo of a dog`, `two red apples on a table`, `a car on a street`.
- Do not tune on bench/creative_frozen.txt or the held-out nouns (aggregate numbers only). Write your own test prompts.
- Use your own scratch folder: out/wave11_<you>/ for renders.
- Final report: what you built, before/after contact sheets (paths), what still looks wrong, honest limits.
