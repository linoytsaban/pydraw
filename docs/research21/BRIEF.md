# Research 21 brief: the lesson library (shared by every lane)

## What the user asked
"Let's make sure we cover all the resources online on drawing / painting / illustration and translate every basic and
non-basic lesson to some generalizable rule the system can implement." Focus areas named: compositionality,
proportions, physical interactions, human anatomy, animal anatomy. Also: generate at 512 px and 1024 px.
Standing rule: generation stays PURE CODE. Reference images are for study and measurement only.

## What already exists (read first, do not redo it; extend and correct it)
- docs/research19/ (composition, value, light, colour, nature, things, media, compute + 4 copy studies, SYNTHESIS.md)
- docs/research20/ (people, animals, scale ladder, 2 copy studies, SYNTHESIS.md)
- docs/research16-18 (gesture, form, tetrapod, units, portrait copy rules), WAVE11-19.md, NOTES.md

## The goal: a lesson library with coverage
1. SOURCE CATALOGUE for your topic: every well-known book, course, video series and site, classic and modern, free and
   paid (paid ones from their table of contents, previews, reviews and widely published summaries; say so). Aim for
   breadth: 25-60 sources per lane. For each: title, author, year, URL, access (full text / preview / TOC only /
   from memory), and which lessons you extracted.
2. LESSONS: go through each source's lessons in order, basic and advanced, and translate EVERY lesson into one or more
   rules. Skip a lesson only when it cannot apply to a still image made by code, and list it as skipped with why.
3. Every rule in the common format below, in a JSON Lines file docs/research21/rules/<lane>.jsonl (one rule per line),
   plus a readable docs/research21/<lane>.md (top 15 rules first, then all rules grouped by lesson, then the source
   catalogue, then the skipped list).
4. For each rule, CHECK pydraw: does pydraw already do it (cite file and function), partly, or not at all? Look at real
   renders (render at --size 512, and a few at --size 1024) to judge, not only the code.

## Rule format (one JSON object per line)
{"id": "<lane>-<nnn>", "lesson": "<short lesson name>", "sources": ["<catalogue key>", ...],
 "rule": "<what to do, as something code can execute: numbers, ranges, orders of operation, decision procedure>",
 "params": {"<name>": "<value or range with units>"}, "applies_to": ["<subjects / styles>"],
 "size": "<pixel range where it matters at 512 and at 1024, or 'all'>",
 "measure": "<how to check it on an image or on pydraw's own id / landmark / claim data>",
 "pydraw": "done | partial | missing", "where": "<file:function or the module that should own it>",
 "evidence": "<render file you looked at and what you saw>", "priority": 1-3}
Rules must be general (never coordinates or palettes of one picture). Numbers are ranges across sources. Mark
anything you could not verify as "from memory".

## Hard rules
- pydraw's generation stays pure code. No learned models in generation; you may not add any.
- CPU only, never the GPU. At most ONE render worker process. Check `free -g` available > 60 before any sweep over
  20 renders. No render above 1024 px. Never write to /dev/shm.
- Do not commit, push or edit pydraw/ source. Write only docs/research21/<lane>.md, docs/research21/rules/<lane>.jsonl
  and your own directory out/research21/<lane>/.
- Downloads go in their own directory; Python that reads them runs with `python -I`. Images only CC0 / public domain /
  CC-BY / CC-BY-SA, licence and URL recorded.
- No em dashes in what you write. Plain hyphens.
- If writing a .md or .jsonl file is blocked, return the full text in your final message instead.

## Final message to the lead
Number of sources catalogued (by access type), number of rules (done / partial / missing by priority), the top 10
missing rules with where they belong, and anything that contradicts research 19 or 20.
