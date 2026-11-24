# Brief for pydraw agents (wave 9)

pydraw is a rule-only text-to-image package at /home/ubuntu/pydraw (stdlib Python, no weights, no image files).
`plot("a photo of a red fox in the snow")` parses text, lays out a scene, and calls each concept's drawing function.
Read /home/ubuntu/pydraw/CONCEPTS.md (the contract), skim /home/ubuntu/pydraw/pydraw/kit.py (helper API) and one or
two existing concept modules in /home/ubuntu/pydraw/pydraw/concepts/ for style and quality level (animals.py and
vehicles.py are good references; animals.py has a `blob()` helper and side-view frame you may import).

New since wave 1: `inst.word` holds the exact noun the prompt used (e.g. "kitten" vs "cat", "chef" vs "person"),
so one concept can vary its drawing by word. A colour-fidelity pass now runs after every coloured object and
recolours its biggest region if the requested colour doesn't dominate, but you should still put the prompt colour
on the main body yourself.

Default rendering is PIXEL ART drawn at 256x256 (for 512 output) then 2x upscaled; objects are often 30-140 px tall. Bold, instantly
recognisable silhouettes and 2-4 big colour masses beat fine detail. Must also look good with style="smooth".
A viewer (and a VLM judge) must name each object from the picture alone, count instances, read colour, tell left/right.

Test constantly: `python -m pydraw.preview <concept> out/agent_<group>/<name>.png` (8 standard prompts; add
`--smooth`, or `--prompts "..." "..."` for your own), then LOOK at the PNG with the Read tool. Iterate several
rounds per concept. Before registering a synonym, check it isn't already used:
`python3 -c "from pydraw.registry import SYNONYMS; import pydraw; print(SYNONYMS.get('word'))"` (run from
/home/ubuntu/pydraw). Registering an existing synonym silently steals it from another concept; don't.

Project rule: generation stays RULES ONLY. No learned models, weights or image files in pydraw. The Qwen3-VL judge is for measuring only.
Constraints: only create/edit the file(s) named in your task, plus files under out/agent_<group>/. Other agents edit
other concept files in parallel; I own the framework (parser, layout, scenes, compose). Do not git commit. Stdlib only
in concept code. No text, letters or digits drawn. Mark non-obvious drawing decisions with `# rule:` comments.
Disk is nearly full on this shared box: keep preview output small, delete scratch files you make, don't download anything.
If you hit a framework limitation, describe it with a repro prompt in your final report instead of patching it.
Final report: concepts + synonyms added (one line each on the look), framework problems with repro prompts. Keep it short.
