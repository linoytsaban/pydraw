# Wave 12: more out-of-the-box ideas (pure code only)

The user's brief (unchanged): text in, image out, the whole path from text to image purely in code; no image generation
model, no learned weights in generation; don't overfit GenEval; "procedural might be too narrow, think out of that box".
Read WAVE11.md for where we are and the rules - they all still apply (CPU only, never the GPU, own worktree, commit but
never push, small hooks in shared files, regression gates, don't tune on bench/creative_frozen.txt or held-out nouns,
renders in out/wave12_<you>/, judge by LOOKING at your PNGs, honest final report with before/after sheets).

New since wave 11:
- the default pixel renderer has a cleaner finish (pydraw/pixelart.py, look=clean): flat cel bands per object, no
  dither noise, tight merged palette. The user likes the clean pixel-art aesthetic of small pixel-art sprite models
  (bold readable shapes, dark hue-shifted outlines, 3-4 flat shading bands, limited palette) but at our normal output
  size - NOT 64x64 copies of anyone's model.
- another agent is building a gcc/ctypes compiler for the SDF ray-marcher (pydraw3d/compile/); don't touch march/shade
  internals in pydraw3d/__init__.py.
- regression gates: `PYTHONPATH=. python -m pytest -q tests/test_parse.py tests/test_render.py` + parse regression
  (`python bench/check_parse_regress.py`) unchanged unless your change is meant to alter parses (then say which).
