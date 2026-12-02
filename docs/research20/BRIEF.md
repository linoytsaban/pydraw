# Research 20 brief: drawing people and animals (shared by every research and copy lane)

## What the user asked
After wave 19's first sheets: "it's quite impressive in landscape and plants and objects, but animals and people are
still far from good, the anatomy, poses, faces, limbs still look very wrong. Which is why I need us to go deep in the
painting / drawing / illustrating fundamentals." Same standing rule: the generation must always be PURE CODE. Copying
images is allowed only to learn and to iterate on the system.

## Context
pydraw (/home/ubuntu/pydraw, master) is a rule-only text-to-image system; pixel art is the default, style words pick
other media. People and animals are drawn today by several paths: the 2D rigs and glyphs (pydraw/rig/, characters.py,
character2d.py, pydraw/concepts/), the wave-16 gait tables and creature rigs, the wave-17 3D anatomy sculpt
(pydraw/anatomy/, judged "truly awful" as a renderer), and the wave-18 2D-first portrait path (pydraw/figure/, knob
fig2d, much better on heads, the user liked it). Read, in this order:
- docs/research18/copy_rules.md and copy_synthesis.md: the portrait rules C1-C9 (value plan first, designed shadows,
  symbols sized for the scale, style canon, masses then strokes, edge budget, medium marks, measure, draw 2D in 2D).
- docs/research19/SYNTHESIS.md: the whole-picture finding (plan first; marks matter last).
- WAVE16.md and NOTES.md wave 16 lines: construction rules (bean, straight-vs-curve) turned out to be 0-1 px at the
  40-100 px sizes figures appear at. SCALE is part of the problem: say for every rule at which figure size it matters.
- The current renders: out/research20/base/<line>_s<seed>.png for the 26 people and animal prompts of
  bench/critic12/dev60.txt (out/research20/base/prompts.txt maps line -> prompt), plus out/waves_page/img/w16_*.png
  and out/lead18/ (portraits). LOOK at them closely before reading guides, and write down what is wrong in each.

## The goal of this round
Learn how artists actually draw people and animals that read as right, at the sizes and in the styles pydraw draws
them, and turn that into RULES pydraw can execute in pure code: gesture and line of action, silhouette and pose
readability, proportion canons per age / build / species, construction simplified per scale, foreshortening and
overlap, weight, balance and contact with the ground, limbs that bend correctly and attach correctly, hands and feet
simplified per scale, faces at small scale, clothing and fur as masses, how each style (pixel sprite, cartoon /
children's book, comic, woodblock, painterly, ink) simplifies a figure, and the order artists draw a figure in.
Each rule needs:
- a source (book, tutorial, artist, with URL where one exists; say "from memory" when you could not verify),
- the rule as something code can do (numbers, ranges, orders of operation, decision procedures, at which pixel size),
- how to MEASURE it on an image or on pydraw's own landmark / id data,
- which current renders break it (cite the file) and what the fix would be in pydraw terms (which module, which path).
No new subjects: only the people and animals the vocabulary already covers (people doing everyday things, portraits,
horse, cat, dog, fox, owl, deer, bear, ducks, birds, cows, pigeons, sheep).

## Hard rules
- pydraw's generation stays pure code: no learned models, weights, image files, scanned data or downloaded assets in
  the generation path. Reference images are for study and measurement only. Never ship hand-typed coordinates,
  palettes or glyph patterns copied from one reference; canon values are ranges across several references or the
  literature.
- CPU only, never the GPU. At most ONE render worker process (wave 19 lanes are running). Check `free -g` available >
  60 before any sweep over 20 renders. No render above 1024 px. Never write to /dev/shm.
- Do not commit, push or edit pydraw/ source. Write only in your own directory (named in your task).
- Downloads go in their own directory; Python that reads them runs with `python -I`. Record licence and URL of every
  image (CC0 / public domain / CC-BY / CC-BY-SA only).
- No em dashes in what you write. Plain hyphens.
- If writing a .md file is blocked, return the full text in your final message instead.

## Report shape
docs/research20/<your file>.md: "top 10 rules that would most improve our people / animals" first (with the figure
size each matters at), then the full rule list grouped by topic, then measurement recipes, then the per-render
diagnosis table, then sources.
