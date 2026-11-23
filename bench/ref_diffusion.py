"""Reference images from real diffusion models, same prompts, for judge calibration.
    python bench/ref_diffusion.py klein9b|sd15"""
import json, os, sys, torch
HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1]
offset = int(sys.argv[2]) if len(sys.argv) > 2 else 0
prompts = [(os.path.join("geneval", "%03d.png" % i), json.loads(l)["prompt"], i) for i, l in enumerate(open(os.path.join(HERE, "..", "bench_geneval.jsonl")))]
prompts += [(os.path.join("diverse", "%03d.png" % d["id"]), d["prompt"], d["id"]) for d in json.load(open(os.path.join(HERE, "diverse.json")))]
prompts += [(os.path.join("parti", "%03d.png" % d["id"]), d["prompt"], d["id"]) for d in json.load(open(os.path.join(HERE, "parti100.json")))]
out = os.path.join(HERE, "runs", "ref_" + which + ("_s%d" % offset if offset else ""))
if offset:   # extra seeds: GenEval only
    prompts = [(p, t, s_ + offset * 1000) for p, t, s_ in prompts if p.startswith("geneval")]
for sub in ("geneval", "diverse", "parti"):
    os.makedirs(os.path.join(out, sub), exist_ok=True)
if which == "klein9b":
    from diffusers import Flux2KleinPipeline
    pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-9B", torch_dtype=torch.bfloat16).to("cuda")
    kw = dict(num_inference_steps=4, guidance_scale=1.0, height=512, width=512)
else:
    from diffusers import StableDiffusionPipeline
    pipe = StableDiffusionPipeline.from_pretrained("stable-diffusion-v1-5/stable-diffusion-v1-5", torch_dtype=torch.float16, variant="fp16", safety_checker=None).to("cuda")
    kw = dict(num_inference_steps=30, guidance_scale=7.5, height=512, width=512)
pipe.set_progress_bar_config(disable=True)
bs = 8
for i in range(0, len(prompts), bs):
    chunk = [p for p in prompts[i:i + bs] if not os.path.exists(os.path.join(out, p[0]))]
    if not chunk:
        continue
    gens = [torch.Generator("cuda").manual_seed(s) for _, _, s in chunk]
    ims = pipe(prompt=[p for _, p, _ in chunk], generator=gens, **kw).images
    for (path, _, _), im in zip(chunk, ims):
        im.save(os.path.join(out, path))
    print(i, flush=True)
json.dump(dict(name="ref_" + which, rules=0, loc=0, concepts=0), open(os.path.join(out, "render.json"), "w"))
print("done")
