# Research 19 brief: the fundamentals of pictures (shared by every research and copy lane)

## What the user asked
"Dig up all the illustration / drawing / painting guides and tutorials out there and focus on all the fundamentals of
images and compositionality. Don't focus on subjects we don't cover yet in the vocab; focus on doing a better job on the
stuff we already cover. Go deep in that rabbit hole. The generation must always be PURE CODE: we must not copy existing
images or use models or tools that are not pure code. Copying images is allowed only for learning new approaches and
iterating over our system; the system must remain pure code."

## Context
pydraw (/home/ubuntu/pydraw, master 0ba439c) is a rule-only text-to-image system. Pixel art is the default style; other
style words pick other media (3d, watercolor, ink and wash, oil, flat vector, pencil, linocut, pen and ink, comic, manga,
sumi-e, gouache, charcoal, anime). What we already cover (the vocab): landscapes (mountains, lakes, rivers, forests,
fields, beaches, snow, waterfalls, valleys), weather and time of day (sunrise, sunset, night, moon, fog, rain, storm,
rainbow, snow), animals (horse, cat, dog, fox, owl, deer, bear, ducks, birds, cows, pigeons), interiors (living room,
kitchen, library, bedroom, bakery, studio), still life (fruit bowl, roses in vase, teapot and cups, books and candle,
apples in basket, bottle and lemons), buildings (cabin, cottage, castle, lighthouse, village, city street, farm), and
people in scenes (portraits, people doing everyday things).

What it looks like now: out/waves_page/img/w16_<i>.png is the current default render of prompt i of
out/waves_page/prompts.json (56 prompts across those categories); earlier waves are v2, w3..w15. Last wave's portrait
work: out/lead18/anime_sbs/ (old vs new anime portraits), pydraw/figure/ (the new 2D-first portrait path).

The method that worked best so far (wave 17 to 18): copy a real picture twice in pure code. Copy A with pydraw (far off),
Copy B as a hand-placed 2D script (close). Then turn one decision off at a time (ablations) and measure, to find which
METHODS matter. Read docs/research18/copy_rules.md and copy_synthesis.md first: the portrait rules C1-C9 (value plan
first, designed shadows, symbols sized for the scale, style canon, masses + strokes, selection / edge budget, medium
marks, measure, draw 2D in 2D) are probably general, and this round should test and extend them to whole pictures.

## The goal of this round
Learn the fundamentals of making a good PICTURE (not a better body part): composition, value, light, colour, space and
depth, edges, simplification of each subject we cover, mark-making per medium, and how artists plan a picture
(thumbnails, notan, value studies, colour scripts). Turn them into RULES pydraw can execute in pure code, each with:
- a source (book / tutorial / artist, with URL where one exists; say "from memory" when you could not verify),
- the rule stated as something code can do (numbers, ranges, orders of operation, decision procedures),
- how to MEASURE it on an image (so a critic can check it without a model),
- which of our current renders break it (cite w16_<i>.png by prompt) and what the fix would be in pydraw terms.

## Hard rules
- pydraw's generation stays pure code: no learned models, weights, image files, scanned data or downloaded assets in
  the generation path. Reference images are for study and measurement only and never enter generation. Never ship
  hand-typed coordinates, palettes or glyph patterns copied from one reference; canon values are ranges across several
  references or from the literature.
- CPU only, never the GPU. At most 2 render worker processes. Check `free -g` available > 60 before any sweep over 20
  renders. No render above 1024 px. Never write to /dev/shm.
- Do not commit, push or edit pydraw/ source. Write only in your own directory (named in your task).
- Downloads go in their own directory; Python that reads them runs with `python -I`. Record licence and URL of every
  image (CC0 / public domain / CC-BY / CC-BY-SA only).
- No em dashes in what you write. Plain hyphens.
- If writing a .md file is blocked, return the full text in your final message instead.

## Report shape
docs/research19/<your file>.md: a short "top 10 rules that would most improve our pictures" first, then the full rule
list grouped by topic, then measurement recipes, then the per-render diagnosis table, then sources.
