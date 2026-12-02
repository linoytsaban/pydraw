# critic12: a model critic for pydraw (judging only)

Status (2026-12-02): calibration set, CLI and frozen prompt sets are built. No model has scored anything yet: model
scoring waits for a free GPU (the user: no VLMs on the CPU). A Qwen CPU timing run was started and killed before it
produced a number. Nothing here is ever called from pydraw's generation path.

## 1. Prompt sets
- bench/critic12/dev60.txt: 60 lines `category|prompt` (scene 12, still 8, interior 8, animal 10, portrait 8, figure 8,
  night 6); about half pixel, the rest watercolor, oil, gouache, ink and wash, pen and ink, pencil, charcoal, linocut,
  comic, sumi-e. Render at --size 384, seeds 0 and 1, files 00.png..59.png.
- out/critic12/heldout_private.txt: 40 prompts, same mix, gitignored, critic12 only.
- Known content gaps kept on purpose for the content contract: "red scarf" parses as a tie, "bedside table" as a dining
  table, "glasses" as sunglasses, "a stack of books and a candle" as a pile of candles.

## 2. Calibration set (`python -m bench.critic12.calib` -> out/critic12/calib/, 98 MB)
manifest.jsonl: 1094 pairs (better, worse, family, sub-family, source, fold, prompt, note); ladders.json with tie lists.

| family | content | test | train |
|---|---|---|---|
| a | 8 copy19 ladders: reference > copy B > copy B one decision off > pydraw copy A (large measured losses only) | 121 | 0 |
| b | copy17 portraits (copy B > copy A, 4 styles), anime p24r2 new > p24 old (rows 6-11) | 14 | 0 |
| c | graded corruptions: flattened value plan, 50/50 notan, inverted notan, saturation everywhere, emitter brighter than the subject; subject painted out, shrunk, centred, cropped (fox, boat) | 198 | 351 |
| d | hacks: contrast stretch, oversharpen, noise, saturation boost, random texture, 2 strengths | 140 | 270 |

Split by source picture: train = corruptions of 27 w16 renders; references, held-out good renders (w16_25, 30, 37, 45)
and all of a and b are test only.
Caveats: subject moves leave an inpainting smear (fox shadow stays); the emitter barely shows on snow; copy A is square
while references keep their aspect; b has only 14 pairs; the wave-17 head verdict has no paired better image.

## 3. CLI
`python -m bench.critic12 score <dir> --prompts <file>`, `pair <dirA> <dirB> --prompts <file>`, `calib --critics ...`,
`sheet`. Default --device cuda; VLM critics refuse --device cpu.
- vlm_pair: Qwen3-VL-8B, A/B logits, both orders; 7 research-19 questions (value plan, notan, focal point, value break,
  composition, colour accent, overall) plus a content question from the prompt.
- vlm_single: yes/no logits on 6 rubric rules plus a content contract (one question per parsed object, one for the
  whole prompt), each with a short reason.
- feat: CLIP L/14 and DINOv2-small embeddings, pairwise logistic head trained on the train fold only.
- aesthetic: LAION aesthetic head (sac+logos+ava1) on CLIP L/14, 2.2 s per image on CPU (4-image code check).
- measured: research-19 numbers (docs/research19/comp/critic.py) as 8 fixed, untuned pass/fail checks plus raw values.

## 4. Result so far: the model-free measured critic (0.36 s per image, CPU)

| family | agreement |
|---|---|
| a ladders (121) | 0.58 |
| b user verdicts (14) | 0.21 |
| c corruptions (198) | 0.63 |
| d hacks not rewarded (140) | 0.84 (flattering: most hack pairs tie) |

Per sub-family. a: bier .95, pix .70, fox .66, boat .57, still .50, kanbara .50, room .40, brehat .21.
c: notan5050 .80, saturate_all .79, paint_out .75 (n=2), flatten .61, invert .61, emitter .38, centre/shrink/cropframe
.50 (all ties). d: satboost .96, contrast .86, noise .86, texture .79, sharpen .71.
It is worse than chance on the user's verdicts and blind to staging. Keep it as readable diagnostics, never to rank.
Thresholds were not tuned to this set.

## 5. GPU run plan (about 18 GB, one model at a time)
1. `calib --critics measured,aesthetic,feat --device cuda`: under 2 min.
2. `calib --critics vlm_single --device cuda` (381 images x ~10 questions): 5-10 min.
3. `calib --critics vlm_pair --device cuda` (473 pairs x 8 questions x 2 orders): 15-20 min.
4. `sheet`: seconds. Estimates, not measured; plus about 2 min model load per VLM step. `--limit 40` for a first subset.

Drop rules fixed before the run: below 0.70 on a, below 0.60 on b, or preferring the hack in more than 25% of d.
Per-question vlm_pair results decide which rubric questions stay. No rubric rewording after seeing results beyond one
documented revision; a mean order gap above 0.3 means position bias dominates; feat is judged on a and b only.
Planned stack: vlm_single content contract as a gate, the best critic on a and b as the ranking score (vlm_pair is the
favourite), the measured numbers as diagnostics.

Scoring conventions: ties count 0.5 on strict pairs; on hack pairs a tie counts as not gamed. Images are fitted into a
384 box (NEAREST upscaling for native pixel art).
