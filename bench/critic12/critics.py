"""critic12 candidate critics. None of this is ever called from pydraw's generation path.

  vlm_pair    Qwen3-VL-8B pairwise A/B on research-19 rubric questions, A/B logits, both orders (position bias cancels)
  vlm_single  Qwen3-VL-8B single-image rubric (yes/no logits per rule) + content contract (every named object present)
  feat        frozen CLIP L/14 + DINOv2-small embeddings with a pairwise-trained linear head (train fold only)
  aesthetic   LAION aesthetic MLP (sac+logos+ava1, L/14) on CLIP L/14: the off-the-shelf baseline
  measured    research-19 model-free numbers (docs/research19/comp/critic.py) folded into a fixed, UNTUNED rule score;
              always reported as readable diagnostics

Device policy: VLM critics refuse to run on the CPU (the user's rule: VLM scoring waits for the GPU). Feature critics
may run on the CPU for small checks.
"""
import importlib.util
import json
import math
import os
import re
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WEIGHTS = os.path.join(ROOT, "out", "critic12", "weights")
AES_PATHS = [os.path.join(WEIGHTS, "sac+logos+ava1-l14-linearMSE.pth"),
             "/home/ubuntu/eval-src/flow_grpo/flow_grpo/assets/sac+logos+ava1-l14-linearMSE.pth"]
HEAD_PATH = os.path.join(WEIGHTS, "feat_head.npz")
VLM_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
MAX_SIDE = 384  # every image is fitted into a 384 box before any critic sees it (refs come at 272-768 px)


def load_img(p, side=MAX_SIDE):
    im = Image.open(p).convert("RGB")
    s = side / max(im.size)
    if abs(s - 1) > 1e-3:
        # small pixel-art natives (48-272 px) are upscaled with NEAREST so the pixels stay pixels
        rs = Image.NEAREST if s > 1 else Image.LANCZOS
        im = im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), rs)
    return im


# ------------------------------------------------------------------------------------------------ rubric
# research 19 SYNTHESIS rules, phrased for an art teacher. Keys are reported per item.
RUBRIC = {
    "value_plan": ("Squint at the picture. Is it built from a few big, clearly separated light, middle and dark masses, "
                   "rather than many things at a similar value?"),
    "notan": ("Reduced to pure black and white, does the picture make one strong connected light shape and one connected "
              "dark shape, with clearly unequal amounts of light and dark?"),
    "focal": "Does the picture have one clear focal point where the eye lands first, with nothing else competing for attention?",
    "subject_break": ("Does the main subject stand out from what is directly around it through value contrast (a light "
                      "subject on a darker ground or a dark subject on a lighter ground)?"),
    "composition": ("Is the composition well designed: the subject placed off-centre, the horizon or table edge away from "
                    "the middle, nothing important cut by the frame or touching its edge, the masses balanced?"),
    "colour": ("Is colour used with restraint: mostly calm, low-saturation colour, with strong saturation kept as an accent "
               "on the subject or the light?"),
}
PAIR_RUBRIC = {
    "value_plan": ("Squint at both pictures. Which one is built from a few big, clearly separated light, middle and dark "
                   "masses, rather than many things at a similar value?"),
    "notan": ("Reduce both pictures to pure black and white. Which one makes the stronger design of one connected light "
              "shape and one connected dark shape, with clearly unequal amounts of light and dark?"),
    "focal": "Which picture has one clear focal point where the eye lands first, with nothing else competing for attention?",
    "subject_break": ("In which picture does the main subject stand out more clearly from what is directly around it "
                      "through value contrast?"),
    "composition": ("Which picture has the better designed composition: subject off-centre, horizon or table edge away "
                    "from the middle, nothing important cut by the frame, masses balanced?"),
    "colour": ("Which picture uses colour better: mostly calm, low-saturation colour with strong saturation kept as an "
               "accent on the subject or the light?"),
    "overall": "You are an art teacher grading picture fundamentals, not polish or detail. Which picture is the better picture overall?",
}
FUNDAMENTALS = ["value_plan", "notan", "focal", "subject_break", "composition", "colour"]


def content_items(prompt):
    """Named objects for the content contract. Uses pydraw's own parser read-only when it imports, else a noun regex."""
    items = []
    try:
        from pydraw.understanding import parse  # read-only use of the parser; the critic never renders
        for e in parse(prompt, [])["entities"]:
            c = e["concept"]
            if not c.startswith("sim "):
                items.append(c)
    except Exception:
        pass
    if not items:
        core = re.split(r",", prompt)[0]
        core = re.sub(r"^(a|an|the|two|three)\s+", "", core.strip())
        items = [core]
    seen, out = set(), []
    for c in items:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out[:5]


# ------------------------------------------------------------------------------------------------ VLM
class VLM:
    def __init__(self, device="cuda", allow_cpu=False, max_pixels=384 * 384):
        if device == "cpu" and not allow_cpu:
            raise SystemExit("critic12: VLM critics do not run on the CPU (user rule). Use --device cuda when the GPU is free.")
        import torch
        from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
        self.torch, self.device = torch, device
        self.proc = AutoProcessor.from_pretrained(VLM_MODEL, min_pixels=64 * 32 * 32, max_pixels=max_pixels)
        self.proc.tokenizer.padding_side = "left"
        self.model = Qwen3VLForConditionalGeneration.from_pretrained(VLM_MODEL, dtype=torch.bfloat16, device_map=device).eval()
        tok = self.proc.tokenizer
        first = lambda w: tok.encode(w, add_special_tokens=False)[0]
        self.yes, self.no = [first("yes"), first("Yes")], [first("no"), first("No")]
        self.A, self.B = [first("A"), first(" A")], [first("B"), first(" B")]

    def _last_logits(self, msgs_list, images_list):
        texts = [self.proc.apply_chat_template(m, tokenize=False, add_generation_prompt=True) for m in msgs_list]
        imgs = [im for ims in images_list for im in ims]
        inp = self.proc(text=texts, images=imgs, return_tensors="pt", padding=True).to(self.device)
        with self.torch.no_grad():
            return self.model(**inp).logits[:, -1].float()

    def yesno(self, items, bs=8):
        """items: list of (PIL image, question) -> P(yes)"""
        out = []
        for i in range(0, len(items), bs):
            ch = items[i:i + bs]
            msgs = [[{"role": "user", "content": [{"type": "image", "image": im},
                                                  {"type": "text", "text": q + " Answer with yes or no."}]}] for im, q in ch]
            p = self.torch.softmax(self._last_logits(msgs, [[im] for im, _ in ch]), -1)
            y, n = p[:, self.yes].sum(-1), p[:, self.no].sum(-1)
            out += (y / (y + n + 1e-9)).tolist()
        return out

    def ab(self, items, bs=4):
        """items: list of (imgA, imgB, question) -> P(A better)"""
        out = []
        for i in range(0, len(items), bs):
            ch = items[i:i + bs]
            msgs = [[{"role": "user", "content": [{"type": "text", "text": "Picture A:"}, {"type": "image", "image": a},
                                                  {"type": "text", "text": "Picture B:"}, {"type": "image", "image": b},
                                                  {"type": "text", "text": q + " Answer with A or B."}]}] for a, b, q in ch]
            p = self.torch.softmax(self._last_logits(msgs, [[a, b] for a, b, _ in ch]), -1)
            pa, pb = p[:, self.A].sum(-1), p[:, self.B].sum(-1)
            out += (pa / (pa + pb + 1e-9)).tolist()
        return out


def vlm_single(vlm, paths, prompts):
    """per image: fundamentals rubric P(yes) per rule, content contract per named object, score = mean rubric x content."""
    imgs = [load_img(p) for p in paths]
    q = [(im, RUBRIC[k]) for im in imgs for k in FUNDAMENTALS]
    cont = [(j, c) for j, pr in enumerate(prompts) for c in content_items(pr)]
    q2 = [(imgs[j], "Is there clearly a %s in this picture?" % c) for j, c in cont]
    q3 = [(im, "Does this picture show: %s? Ignore the art style." % pr) for im, pr in zip(imgs, prompts)]
    t = time.time()
    r1, r2, r3 = vlm.yesno(q), vlm.yesno(q2), vlm.yesno(q3)
    dt = (time.time() - t) / max(len(paths), 1)
    out = []
    for j, p in enumerate(paths):
        rub = {k: r1[j * len(FUNDAMENTALS) + i] for i, k in enumerate(FUNDAMENTALS)}
        objs = {c: r2[i] for i, (jj, c) in enumerate(cont) if jj == j}
        content = min([r3[j]] + list(objs.values()))
        fund = float(np.mean(list(rub.values())))
        weak = sorted(rub, key=rub.get)[:2]
        missing = [c for c, v in objs.items() if v < 0.5]
        reason = "weakest: %s" % ", ".join("%s %.2f" % (k, rub[k]) for k in weak)
        if missing:
            reason += "; missing: " + ", ".join(missing)
        out.append(dict(file=p, score=fund * (0.25 + 0.75 * content), fundamentals=fund, content=content,
                        rubric=rub, objects=objs, whole_prompt=r3[j], reason=reason, sec_per_image=dt))
    return out


def vlm_pair(vlm, pairs, keys=None):
    """pairs: list of (pathA, pathB, prompt). Both orders per question. Returns P(A better) per key and a mean."""
    keys = keys or list(PAIR_RUBRIC)
    items, idx = [], []
    for n, (a, b, pr) in enumerate(pairs):
        ia, ib = load_img(a), load_img(b)
        for k in keys + ["content"]:
            q = PAIR_RUBRIC.get(k) or ("Which picture shows '%s' more completely and clearly? Ignore the art style." % pr)
            items += [(ia, ib, q), (ib, ia, q)]
            idx.append((n, k))
    t = time.time()
    p = vlm.ab(items)
    dt = (time.time() - t) / max(len(pairs), 1)
    out = [dict(a=a, b=b, prompt=pr, per_key={}, sec_per_pair=dt) for a, b, pr in pairs]
    for m, (n, k) in enumerate(idx):
        p_ab, p_ba = p[2 * m], p[2 * m + 1]
        out[n]["per_key"][k] = dict(pA=0.5 * (p_ab + (1 - p_ba)), order_gap=abs(p_ab - (1 - p_ba)))
    for o in out:
        fk = [o["per_key"][k]["pA"] for k in keys if k in FUNDAMENTALS or k == "overall"]
        o["pA"] = float(np.mean(fk))
        o["pA_content"] = o["per_key"]["content"]["pA"]
        lead = max(o["per_key"], key=lambda k: abs(o["per_key"][k]["pA"] - 0.5))
        o["reason"] = "%s prefers %s (%.2f)" % (lead, "A" if o["per_key"][lead]["pA"] > 0.5 else "B", o["per_key"][lead]["pA"])
    return out


# ------------------------------------------------------------------------------------------------ frozen features
class Features:
    """CLIP L/14 (openai, HF) pooled image embedding + DINOv2-small CLS, both L2-normalised and concatenated."""

    def __init__(self, device="cpu", threads=12):
        import torch
        from transformers import AutoImageProcessor, AutoModel, CLIPModel, CLIPProcessor
        if device == "cpu":
            torch.set_num_threads(threads)
        self.torch, self.device = torch, device
        self.cp = CLIPProcessor.from_pretrained("openai/clip-vit-large-patch14")
        self.clip = CLIPModel.from_pretrained("openai/clip-vit-large-patch14").to(device).eval()
        self.dp = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
        self.dino = AutoModel.from_pretrained("facebook/dinov2-small").to(device).eval()
        self._aes = None

    def embed(self, paths, bs=16):
        T = self.torch
        clip, dino = [], []
        for i in range(0, len(paths), bs):
            ims = [load_img(p) for p in paths[i:i + bs]]
            with T.no_grad():
                x = self.cp(images=ims, return_tensors="pt")["pixel_values"].to(self.device)
                e = self.clip.get_image_features(pixel_values=x)
                e = getattr(e, "pooler_output", e)
                clip.append(T.nn.functional.normalize(e, dim=-1).cpu())
                y = self.dp(images=ims, return_tensors="pt")["pixel_values"].to(self.device)
                d = self.dino(pixel_values=y).last_hidden_state[:, 0]
                dino.append(T.nn.functional.normalize(d, dim=-1).cpu())
        return T.cat(clip).numpy(), T.cat(dino).numpy()

    def aesthetic(self, clip_emb):
        T = self.torch
        if self._aes is None:
            path = next(p for p in AES_PATHS if os.path.exists(p))
            sd = T.load(path, map_location="cpu")
            net = T.nn.Sequential(T.nn.Linear(768, 1024), T.nn.Dropout(0.2), T.nn.Linear(1024, 128), T.nn.Dropout(0.2),
                                  T.nn.Linear(128, 64), T.nn.Dropout(0.1), T.nn.Linear(64, 16), T.nn.Linear(16, 1))
            net.load_state_dict({k.replace("layers.", ""): v for k, v in sd.items()})
            self._aes = net.eval()
        with T.no_grad():
            return self._aes(T.from_numpy(clip_emb).float()).squeeze(-1).numpy()


def train_head(clip_b, dino_b, clip_w, dino_w, l2=1e-2, iters=400):
    """Bradley-Terry logistic head on feature differences (better - worse), both signs, plain gradient descent."""
    Xb = np.concatenate([clip_b, dino_b], 1)
    Xw = np.concatenate([clip_w, dino_w], 1)
    D = np.concatenate([Xb - Xw, Xw - Xb])
    y = np.concatenate([np.ones(len(Xb)), np.zeros(len(Xb))])
    w = np.zeros(D.shape[1])
    lr = 1.0
    for _ in range(iters):
        z = D @ w
        p = 1 / (1 + np.exp(-z))
        g = D.T @ (p - y) / len(y) + l2 * w
        w -= lr * g
    return w


def head_score(w, clip, dino):
    return np.concatenate([clip, dino], 1) @ w


# ------------------------------------------------------------------------------------------------ measured (model-free)
_COMP = None


def _comp():
    global _COMP
    if _COMP is None:
        spec = importlib.util.spec_from_file_location("r19comp", os.path.join(ROOT, "docs", "research19", "comp", "critic.py"))
        _COMP = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_COMP)
    return _COMP


def measured(path):
    """research-19 numbers (readable diagnostics) and a FIXED rule score from the synthesis thresholds. Not tuned on the
    calibration set; the thresholds are the provisional first values of SYNTHESIS.md."""
    from skimage.color import rgb2lab
    m = _comp().measure(path)
    a = np.asarray(load_img(path, 256), np.float32) / 255
    lab = rgb2lab(a)
    C = np.hypot(lab[..., 1], lab[..., 2])
    m["sat_share45"] = float((C > 45).mean())
    m["chroma_med"] = float(np.median(C))
    checks = {
        "value_range": (m["L98"] - m["L2"]) >= 0.65,               # rule 3: reserve the extremes (p5 <= 15, p95 >= 80 L*)
        "notan_unequal": not (0.42 <= m["dark"] <= 0.58),           # rule 3 (informational in compute.md)
        "few_shapes": m["n_shapes"] <= 4,                           # rule 3: one connected light, one dark
        "one_winner": m["competitors"] == 0,                        # rule 5
        "focal_ratio": m["fratio"] >= 1.5,                          # compute R1
        "horizon_off_centre": m["hy"] is None or not (0.42 <= m["hy"] <= 0.58),  # rule 8
        "sat_accent": m["sat_share45"] <= 0.15,                     # rule 6
        "chroma_calm": m["chroma_med"] <= 25,                       # rule 6 (median about 15)
    }
    m["checks"] = {k: bool(v) for k, v in checks.items()}
    m["score"] = float(np.mean(list(checks.values())))
    m["reason"] = "fails: " + (", ".join(k for k, v in checks.items() if not v) or "none")
    return m
