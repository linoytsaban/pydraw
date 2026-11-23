# pydraw overnight log (2026-11-23 -> 24)

Goal (user): general text->image function, procedural drawing only; iterate rules all night for prompt
following + aesthetics; benchmark versions by rule count; user tries prompts in the morning.
User asked mid-way: try pixel-art aesthetic -> now default style="pixel" (128px, outlines, palette, dither).

## Layout
pydraw/ understanding.py (parser, nouns from registry) | layout.py (pinhole camera, relations) |
scenes.py (11 settings) | compose.py (light, draw order, finish) | pixelart.py | registry.py + kit.py |
concepts/*.py (core.py mine; animals/vehicles/food/indoor/people written by 5 parallel agents) |
preview.py (dev sheet tool) | CONCEPTS.md (contract for concept authors)
bench_geneval.jsonl = GenEval 553 prompts with metadata (80 COCO classes).

## Versions (git tags, local repo, configured identity)
v1  smooth renderer, 9 concepts
v2-pre (commit) registry/pixel/settings refactor

## Benchmark plan
bench/ : render all prompts per version (multiprocess) -> VLM judge (Qwen3-VL-8B local GPU; GPU shared
with another session's job, ~22GB used) -> GenEval-style per-requirement questions (exists/count/color/position)
+ my own diverse prompt set (dev/held-out) + aesthetic score. Report score vs rule count per version.
