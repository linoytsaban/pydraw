"""VLM judge (Qwen3-VL-8B-Instruct, local GPU) for rendered runs.
GenEval-style strict scoring per prompt (objects present, exact counts, colours, relative position),
plus the diverse set (yes/no checks) and a 1-10 visual-appeal rating.
    python bench/judge.py v2 [v3 ...]"""
import json, os, sys, re, torch
from PIL import Image
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "Qwen/Qwen3-VL-8B-Instruct"
NUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
PLURAL = {"person": "people", "sheep": "sheep", "knife": "knives", "skis": "pairs of skis", "bus": "buses",
          "couch": "couches", "sandwich": "sandwiches", "wine glass": "wine glasses", "toothbrush": "toothbrushes",
          "computer mouse": "computer mice", "skis": "skis"}
COLOR_ALIASES = {"grey": "gray", "violet": "purple", "golden": "yellow", "gold": "yellow", "tan": "brown", "beige": "brown",
                 "maroon": "red", "crimson": "red", "navy": "blue", "cyan": "blue", "teal": "green", "lime": "green",
                 "magenta": "pink", "silver": "gray", "cream": "white"}


def plural(c):
    return PLURAL.get(c, c + ("es" if c.endswith(("s", "sh", "ch", "x")) else "s"))


class Judge:
    def __init__(self):
        self.proc = AutoProcessor.from_pretrained(MODEL)
        self.proc.tokenizer.padding_side = "left"
        self.model = Qwen3VLForConditionalGeneration.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda").eval()
        tok = self.proc.tokenizer
        self.yes = [tok.encode(w, add_special_tokens=False)[0] for w in ("yes", "Yes")]
        self.no = [tok.encode(w, add_special_tokens=False)[0] for w in ("no", "No")]
        self.digits = {str(d): tok.encode(str(d), add_special_tokens=False)[0] for d in range(1, 11) if len(tok.encode(str(d), add_special_tokens=False)) == 1}

    def _inputs(self, items):
        msgs = [[{"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": q}]}] for img, q in items]
        texts = [self.proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True) for m in msgs]
        return self.proc(text=texts, images=[img for img, _ in items], return_tensors="pt", padding=True).to("cuda")

    @torch.no_grad()
    def yesno(self, items, bs=16):
        out = []
        for i in range(0, len(items), bs):
            chunk = items[i:i + bs]
            inp = self._inputs([(img, q + " Answer with yes or no.") for img, q in chunk])
            logits = self.model(**inp).logits[:, -1].float()
            p = torch.softmax(logits, -1)
            y = p[:, self.yes].sum(-1)
            n = p[:, self.no].sum(-1)
            out += (y / (y + n + 1e-9)).tolist()
        return out

    @torch.no_grad()
    def short(self, items, bs=16, max_new=6):
        out = []
        for i in range(0, len(items), bs):
            chunk = items[i:i + bs]
            inp = self._inputs(chunk)
            gen = self.model.generate(**inp, max_new_tokens=max_new, do_sample=False)
            txt = self.proc.batch_decode(gen[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)
            out += [t.strip().lower() for t in txt]
        return out

    @torch.no_grad()
    def rating(self, imgs, bs=16):
        q = ("Rate the visual quality and aesthetic appeal of this image on a scale from 1 to 10, judging composition, "
             "colour harmony, clarity and charm, as an art director would for an illustration. Answer with a single number.")
        out = []
        keys = list(self.digits.keys())
        ids = [self.digits[k] for k in keys]
        vals = torch.tensor([float(k) for k in keys], device="cuda")
        for i in range(0, len(imgs), bs):
            inp = self._inputs([(im, q) for im in imgs[i:i + bs]])
            logits = self.model(**inp).logits[:, -1].float()
            p = torch.softmax(logits[:, ids], -1)
            out += (p * vals).sum(-1).tolist()
        return out


def judge_geneval(J, run_dir):
    meta = [json.loads(l) for l in open(os.path.join(HERE, "..", "bench_geneval.jsonl"))]
    imgs = [Image.open(os.path.join(run_dir, "geneval", "%03d.png" % i)).convert("RGB") for i in range(len(meta))]
    yn, sh = [], []   # (prompt idx, kind, payload)
    for i, m in enumerate(meta):
        inc = m["include"]
        for j, o in enumerate(inc):
            c = o["class"]
            yn.append((i, "present", (imgs[i], "Is there a %s in this image?" % c)))
            if m["tag"] == "counting" or o["count"] > 1:
                sh.append((i, ("count", o["count"]), (imgs[i], "How many %s are in this image? Answer with a single number." % plural(c))))
            if "color" in o:
                sh.append((i, ("color", o["color"]), (imgs[i], "What color is the %s in this image? Answer with one color word." % c)))
            if "position" in o:
                rel, k = o["position"]
                other = inc[k]["class"]
                q = {"left of": "Is the %s to the left of the %s?", "right of": "Is the %s to the right of the %s?",
                     "above": "Is the %s above the %s?", "below": "Is the %s below the %s?"}[rel] % (c, other)
                yn.append((i, "position", (imgs[i], q)))
    pyn = J.yesno([x[2] for x in yn])
    ash = J.short([x[2] for x in sh])
    ok = [True] * len(meta)
    detail = [[] for _ in meta]
    for (i, kind, _), p in zip(yn, pyn):
        passed = p > .5
        detail[i].append((kind, round(p, 3)))
        ok[i] &= passed
    for (i, (kind, want), _), a in zip(sh, ash):
        if kind == "count":
            m_ = re.search(r"\d+", a)
            got = int(m_.group()) if m_ else NUM.get(a.split()[0] if a else "", -1)
            passed = got == want
        else:
            w = re.findall(r"[a-z]+", a)
            w = [COLOR_ALIASES.get(x, x) for x in w]
            passed = bool(w) and w[0] == want
        detail[i].append((kind, want, a))
        ok[i] &= passed
    tags = {}
    for m, o in zip(meta, ok):
        tags.setdefault(m["tag"], []).append(o)
    per_tag = {t: sum(v) / len(v) for t, v in tags.items()}
    overall = sum(per_tag.values()) / len(per_tag)
    return dict(overall=overall, per_tag=per_tag, ok=ok, detail=detail)


def judge_diverse(J, run_dir):
    D = json.load(open(os.path.join(HERE, "diverse.json")))
    imgs = {d["id"]: Image.open(os.path.join(run_dir, "diverse", "%03d.png" % d["id"])).convert("RGB") for d in D}
    items, owner = [], []
    for d in D:
        for q in d["yes"]:
            items.append((imgs[d["id"]], q)); owner.append((d["id"], True))
        for q in d["no"]:
            items.append((imgs[d["id"]], q)); owner.append((d["id"], False))
    ps = J.yesno(items)
    score = {d["id"]: [] for d in D}
    for (i, want), p in zip(owner, ps):
        score[i].append(p if want else 1 - p)
    rat = J.rating([imgs[d["id"]] for d in D])
    res = {}
    for split in ("dev", "heldout"):
        ids = [d["id"] for d in D if d["split"] == split]
        res[split] = dict(align=sum(sum(score[i]) / len(score[i]) for i in ids) / len(ids),
                          strict=sum(all(s > .5 for s in score[i]) for i in ids) / len(ids),
                          aesthetic=sum(rat[i] for i in ids) / len(ids))
    res["per_prompt"] = {i: dict(align=sum(score[i]) / len(score[i]), aesthetic=rat[i]) for i in score}
    return res


def judge_parti(J, run_dir):
    """VQAScore-style: P(yes) that the image shows the prompt. Unseen prompts (never inspected while iterating)."""
    D = json.load(open(os.path.join(HERE, "parti100.json")))
    items = [(Image.open(os.path.join(run_dir, "parti", "%03d.png" % d["id"])).convert("RGB"),
              'Does this figure show "%s"?' % d["prompt"]) for d in D]
    p = J.yesno(items)
    rat = J.rating([im for im, _ in items])
    return dict(vqascore=sum(p) / len(p), aesthetic=sum(rat) / len(rat), per_prompt=p)


def judge_false_positive(J, run_dir, n=200):
    """Calibration: ask about a class that is NOT in the prompt. A lenient judge says yes too often."""
    meta = [json.loads(l) for l in open(os.path.join(HERE, "..", "bench_geneval.jsonl"))]
    classes = sorted({o["class"] for m in meta for o in m["include"]})
    items = []
    for i in range(0, len(meta), max(1, len(meta) // n)):
        present = {o["class"] for o in meta[i]["include"]}
        k = (i * 37) % len(classes)
        while classes[k] in present:
            k = (k + 1) % len(classes)
        img = Image.open(os.path.join(run_dir, "geneval", "%03d.png" % i)).convert("RGB")
        items.append((img, "Is there a %s in this image?" % classes[k]))
    p = J.yesno(items)
    return sum(x > .5 for x in p) / len(p)


def judge_aesthetic_geneval(J, run_dir, n=120):
    imgs = [Image.open(os.path.join(run_dir, "geneval", "%03d.png" % i)).convert("RGB") for i in range(0, 553, 553 // n)][:n]
    r = J.rating(imgs)
    return sum(r) / len(r)


def main():
    J = Judge()
    for name in sys.argv[1:]:
        run_dir = os.path.join(HERE, "runs", name)
        only = os.environ.get("JUDGE_ONLY")
        res = json.load(open(os.path.join(run_dir, "scores.json"))) if only and os.path.exists(os.path.join(run_dir, "scores.json")) else {}
        if only == "partidev":
            D = json.load(open(os.path.join(HERE, "parti_dev150.json")))
            items = [(Image.open(os.path.join(run_dir, "partidev", "%03d.png" % d["id"])).convert("RGB"), 'Does this figure show "%s"?' % d["prompt"]) for d in D]
            pp = J.yesno(items)
            res["partidev"] = dict(vqascore=sum(pp) / len(pp), per_prompt=pp)
            json.dump(res, open(os.path.join(run_dir, "scores.json"), "w"), indent=0)
            print("partidev", name, res["partidev"]["vqascore"])
            continue
        if only == "parti":
            res["parti"] = judge_parti(J, run_dir)
            json.dump(res, open(os.path.join(run_dir, "scores.json"), "w"), indent=0)
            print("parti", name, res["parti"]["vqascore"])
            continue
        def has(d):
            return os.path.isdir(os.path.join(run_dir, d)) and len(os.listdir(os.path.join(run_dir, d))) > 0
        if has("geneval"):
            res["geneval"] = judge_geneval(J, run_dir)
            res["geneval_aesthetic"] = judge_aesthetic_geneval(J, run_dir)
            res["false_positive"] = judge_false_positive(J, run_dir)
        if has("diverse"):
            res["diverse"] = judge_diverse(J, run_dir)
        if has("parti"):
            res["parti"] = judge_parti(J, run_dir)
        json.dump(res, open(os.path.join(run_dir, "scores.json"), "w"), indent=0)
        if "parti" in res:
            print("parti vqascore=%.3f aes=%.2f" % (res["parti"]["vqascore"], res["parti"]["aesthetic"]), end=" | ")
        g = res.get("geneval", {})
        d = res.get("diverse", {"dev": {"align": -1, "strict": -1, "aesthetic": -1}, "heldout": {"align": -1, "strict": -1, "aesthetic": -1}})
        print("FP=%.3f" % res.get("false_positive", -1), end=" ")
        print("%s geneval=%.3f %s | aes(gen)=%.2f | diverse dev align=%.3f strict=%.2f aes=%.2f | heldout align=%.3f strict=%.2f aes=%.2f" % (
            name, g.get("overall", -1), {k: round(v, 2) for k, v in g.get("per_tag", {}).items()}, res.get("geneval_aesthetic", -1),
            d["dev"]["align"], d["dev"]["strict"], d["dev"]["aesthetic"], d["heldout"]["align"], d["heldout"]["strict"], d["heldout"]["aesthetic"]))


if __name__ == "__main__":
    main()
