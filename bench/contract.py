"""bench/contract.py: the prompt is a contract (wave 19 content lane, research19 R14; things 2, copy_land L15,
copy_scene G13-G14, copy_room gaps).

For every prompt it builds a checklist FROM THE PROMPT TEXT (not from the parser's decisions) and checks it against the
rendered scene's id buffer (pydraw.gbuffer: G.objects, G.rgb, G.light) - or against <png>.claim.json (plan lane's claim file
v1, board 10:41) when it exists for that render (--claims DIR, renders from bench/contract_render.py with PYDRAW_CLAIM=1).
No models.

Checks (each is pass / FAIL / n/a):
  object   every noun of the prompt that names a concept is an object on the id buffer with >= 0.2% of the frame
           (setting nouns like "lake" or "forest" are not objects; see setting)
  pose     a pose word after a creature ("a cat sleeping", "a fox sitting") reaches that object's pose
           (sleeping accepts lying / curled; perched accepts sitting)
  key      the key object of a named place: bedroom -> bed, farm -> barn (things 2, w16_33 / w16_54)
  setting  "mountains" named next to another place keeps a mountain range (place mountains or the mountain lake)
  boat     "small boat" / a fisherman's boat has no sail (the drawn word is a rowing boat, copy_scene G13)
  lit      a lighthouse in a storm / at night, or a thing "lit by" / "lit", shows its light (bright warm lamp pixels)
  colour   a colour word right before a noun is that object's colour; a colour before a setting noun is on no object
  sun      a rainbow picture has no sun disc in the frame (nature S4: sun behind the viewer)

usage:
  PYTHONPATH=. python bench/contract.py bench/contract_set.txt [--seeds 0,1] [--size 256] [--out out/x.json]
  PYTHONPATH=. python bench/contract.py "a cat sleeping on a windowsill"
Knobs pass through PYDRAW_EXP as usual (e.g. PYDRAW_EXP=ct_contract=1). Pool(2) at most (WAVE19 resource limits).
"""
import argparse
import json
import multiprocessing as mp
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

POSE_WORDS = {"sleeping": {"sleeping", "lying", "curled"}, "asleep": {"sleeping", "lying", "curled"},
              "napping": {"sleeping", "lying", "curled"}, "curled": {"sleeping", "lying", "curled"},
              "sitting": {"sitting", "perched"}, "seated": {"sitting"}, "lying": {"lying", "sleeping"},
              "resting": {"lying", "sleeping", "sitting"}, "standing": {"standing", None},
              "perched": {"perched", "sitting"}, "grazing": {"grazing"}, "walking": {"walking"}, "running": {"running"},
              "galloping": {"running", "galloping"}, "swimming": {"swimming", "floating"}, "flying": {"flying"}}
PLACE_KEY = {"bedroom": {"bed", "bunk bed", "crib"}, "farm": {"barn", "red barn", "farmhouse"}}
SETTING_NOUNS = {"lake", "river", "pond", "sea", "ocean", "forest", "woods", "meadow", "field", "valley", "hill", "hills",
                 "mountain", "mountains", "beach", "desert", "sky", "snow", "street", "city", "room", "bedroom",
                 "kitchen", "farm", "park", "garden", "night", "sunset", "sunrise", "dawn", "dusk", "rain", "storm", "fog",
                 "mist", "shore", "coast", "harbor", "harbour", "village", "town", "clearing", "path", "road", "living",
                 "library", "bakery", "cafe", "attic", "studio", "interior", "landscape", "scene", "waterfall", "rainbow",
                 "dunes", "grass", "water", "moon", "sun", "morning", "evening", "after", "light", "moonlight", "walls",
                 "wall", "floor", "painting", "drawing", "illustration", "print", "render", "portrait", "style", "edge",
                 "top", "front", "side", "distance", "background", "foreground", "country", "cliff", "coast"}
STYLE_TAIL = {"watercolor", "watercolour", "oil", "gouache", "ink", "wash", "pencil", "charcoal", "linocut", "comic",
              "sumi", "pen", "pixel", "anime", "3d", "threed", "render"}
SAIL = {"sail", "sails", "sailing", "sailboat", "sailboats", "yacht", "yachts"}
CREATURE_HINT = {"cat", "dog", "fox", "horse", "cow", "sheep", "deer", "owl", "bird", "bear", "heron", "duck", "ducks",
                 "person", "rabbit", "wolf", "lion", "tiger", "squirrel", "goat", "pig", "chicken"}


def _toks(text):
    t = text.lower().replace("-", " ").replace("'s", "")
    t = re.sub(r"\b3\s?d\b", " threed ", t)
    return re.findall(r"[a-z]+|\d+", t)


def checklist(prompt):
    """what the prompt promises, read from its words (independent of the parser's decisions)"""
    from pydraw.understanding import match_noun, COLORS
    toks = _toks(prompt)
    # cut the trailing style phrase ("..., oil painting")
    want = {"objects": [], "poses": [], "keys": [], "mountains": False, "rowboat": False, "lit": [], "colours": [],
            "setting_colours": [], "rainbow": False}
    i, n = 0, len(toks)
    last_obj = None
    while i < n:
        t = toks[i]
        if t in STYLE_TAIL or t in SETTING_NOUNS:
            if i > 0 and toks[i - 1] in COLORS and t in SETTING_NOUNS:
                want["setting_colours"].append((toks[i - 1], t))
            i += 1
            continue
        if t in POSE_WORDS and last_obj is not None and (CREATURE_HINT & {last_obj[1]} or last_obj[0] in CREATURE_HINT
                                                         or last_obj[0] == "person" or last_obj[1] in ("heron", "stork", "crane")) \
                and not (t == "flying" and i + 1 < n and toks[i + 1] in ("a", "an", "the", "his", "her")):   # "flying a kite"
            want["poses"].append((last_obj[0], t, last_obj[1]))
            i += 1
            continue
        hit, ln = match_noun(toks, i, fallback=False)
        if hit and len(toks[i]) > 2 and toks[i] not in ("a", "an", "the", "on", "in", "with", "and", "of", "by", "at", "under"):
            c = hit[0]
            word = " ".join(toks[i:i + ln])
            if not (toks[i] in SETTING_NOUNS):
                want["objects"].append((c, word))
                last_obj = (c, toks[i + ln - 1])
                if i > 0 and toks[i - 1] in COLORS and not (i > 1 and toks[i - 2] in ("and",) and i > 2 and toks[i - 3] in COLORS):
                    if c not in ("fox",) or toks[i - 1] != "red":   # "red fox" is a species name
                        want["colours"].append((c, toks[i - 1]))
            i += max(1, ln)
            continue
        i += 1
    ts = set(toks)
    for place, kinds in PLACE_KEY.items():
        if place in ts or place + "s" in ts:
            want["keys"].append((place, sorted(kinds)))
    if ts & {"mountains", "peaks"} and ts & {"forest", "lake", "meadow", "field", "valley", "woods"}:
        want["mountains"] = True
    if "boat" in ts and not ts & SAIL and (ts & {"small", "little", "tiny", "rowing", "fisherman", "fishing", "oar", "oars"}):
        want["rowboat"] = True
    if "lighthouse" in ts and ts & {"storm", "stormy", "night", "dusk"}:
        want["lit"].append("lighthouse")
    m = re.search(r"\blit by (?:a |an |the )?(?:[a-z]+ )?(lamp|lantern|candle|fire|fireplace)\b", " ".join(toks))
    if m:
        want["lit"].append({"fire": "fireplace"}.get(m.group(1), m.group(1)))
    want["rainbow"] = "rainbow" in ts
    # de-duplicate objects by concept
    seen, objs = set(), []
    for c, w in want["objects"]:
        if c not in seen:
            seen.add(c)
            objs.append((c, w))
    want["objects"] = objs
    return want


def load_claim(path):
    """the plan lane's claim file v1 (board 10:41): objects [{id, concept, word, role, layer, depth, bbox 0..1, share, pose}],
    emitters [{kind, id, xy}], place, time, weather. Returns (claim dict, objects in this checker's shape) or None."""
    try:
        d = json.load(open(path))
    except Exception:
        return None
    H, W = (d.get("grid") or [d.get("size", 256)] * 2)[:2]
    objs = []
    for o in d.get("objects") or []:
        b = o.get("bbox") or [0, 0, 0, 0]
        objs.append({"concept": o.get("concept"), "word": o.get("word") or "", "pose": o.get("pose"), "color": o.get("color"),
                     "role": o.get("role"), "area": float(o.get("share", 0)) * H * W, "id": o.get("id"),
                     "bbox": (int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)), "inst": None})
    return d, objs, H * W


def _lamp_lit(G, o):
    """warm bright pixels (the lit lamp / glow) inside the top 35% of the object's box, from the lit rgb"""
    import numpy as np
    x0, y0, x1, y1 = o["bbox"]
    yt = y0 + max(1, int((y1 - y0) * .35))
    pad = max(2, (x1 - x0) // 2)
    A = G.rgb[max(0, y0 - pad):yt, max(0, x0 - pad):min(G.size, x1 + pad)]
    if A.size == 0:
        return False
    R, Gc, B = A[..., 0], A[..., 1], A[..., 2]
    warm = (R > 225) & (Gc > 190) & (B < 190) & (R - B > 60)
    return bool(warm.sum() >= 3)


def _sun_disc(G):
    """a sun disc in the frame: near-white, low-chroma bright blob at G.light['sun'] (day / sunset only)"""
    import numpy as np
    sx, sy = G.light.get("sun", (-1, -1))
    if G.scene.get("time") == "night" or not (0 <= sx < G.size and 0 <= sy < G.horizon):
        return False
    r = max(2, int(G.size * .02))
    A = G.rgb[max(0, int(sy) - r):int(sy) + r + 1, max(0, int(sx) - r):int(sx) + r + 1]
    if A.size == 0:
        return False
    v = A.mean(axis=2)
    return bool((v > 225).mean() > .5)


def check(prompt, seed=0, size=256, claims=None):
    from pydraw import gbuffer
    from pydraw.understanding import COLORS
    want = checklist(prompt)
    G, claim, src = None, None, "gbuf"
    if claims:
        cp = claims(prompt, seed) if callable(claims) else claims
        c = load_claim(cp) if cp and os.path.exists(cp) else None
        if c:
            claim, objs, npx = c
            src = "claim"
            area_min = .002 * npx
    if claim is None:
        G = gbuffer(prompt, seed=seed, size=size)
        objs = list(G.objects.values())
        area_min = .002 * G.size * G.size
    res = []

    ALIAS = {"table": {"nightstand"}, "windowsill": {"window"}}   # parser renames that keep the promise

    def by_concept(c, w=None):
        last = (w or "").split()[-1] if w else None
        ok_w = {last} | ALIAS.get(last, set()) if last else set()
        return [o for o in objs if (o["concept"] == c or (o.get("word") or "").split()[-1:] and (o.get("word") or "").split()[-1] in ok_w
                                    or (last and o["concept"] == last))
                and o["area"] >= area_min]

    still = (claim or {}).get("renderer") == "still" if claim is not None else any("still-life painter" in t for t in G.trace)
    for c, w in want["objects"]:
        ok = bool(by_concept(c, w))
        if not ok and still and c in ("dining table", "table", "desk", "counter", "windowsill", "tablecloth", "cutting board"):
            ok, w = True, w + " (still-life support plane)"
        res.append(("object", "%s" % w, ok))
    for c, pw, pnoun in want["poses"]:
        os_ = by_concept(c, pnoun)
        # a "sit" character (characters.py) is a sitting pose too
        ok = bool(os_) and any(o["pose"] in POSE_WORDS[pw] or ((getattr(o.get("inst"), "attrs", None) or {}).get("char") or "")[:3]
                               in {p_[:3] for p_ in POSE_WORDS[pw] if p_} for o in os_)
        res.append(("pose", "%s %s (drawn %s)" % (c, pw, ",".join(str(o["pose"]) for o in os_) or "-"), ok))
    for place, kinds in want["keys"]:
        res.append(("key", "%s has a %s" % (place, kinds[0]), any(o["concept"] in kinds and o["area"] >= area_min for o in objs)))
    if want["mountains"]:
        place = claim.get("place") if claim is not None else G.scene.get("place")
        res.append(("setting", "mountains kept (place %s)" % place,
                    place == "mountains" or any(o["concept"] in ("mountain", "mountains") for o in objs)))
    if want["rowboat"]:
        bs = by_concept("boat")
        res.append(("boat", "no sail (word %s)" % ",".join(o.get("word") or "" for o in bs),
                    bool(bs) and all((o.get("word") or "") in ("rowboat", "rowboats", "row boat", "rowing boat", "canoe",
                                                               "fishing boat", "dinghy", "punt") for o in bs)))
    for c in want["lit"]:
        os_ = by_concept(c)
        if claim is not None:
            ids = {o["id"] for o in os_}
            ok = any(e.get("id") in ids or e.get("kind") == c for e in claim.get("emitters") or [])
        else:
            ok = bool(os_) and any(_lamp_lit(G, o) for o in os_)
        res.append(("lit", "%s lit" % c, ok))
    for c, col in want["colours"]:
        os_ = by_concept(c)
        if os_ and (claim is None or any(o.get("color") for o in os_)):   # claim v1 has no colour field: n/a
            res.append(("colour", "%s %s (drawn %s)" % (col, c, ",".join(str(o["color"]) for o in os_)),
                        any(o["color"] == col for o in os_)))
    for col, noun in (want["setting_colours"] if claim is None else []):
        leak = [o["concept"] for o in objs if o["color"] == col and not any(c == o["concept"] and cc == col for c, cc in want["colours"])]
        res.append(("colour", "%s %s not on an object%s" % (col, noun, (" (on %s)" % ",".join(leak)) if leak else ""), not leak))
    if want["rainbow"]:
        if claim is not None:
            sun_in = any(e.get("kind") == "sun" and 0 <= (e.get("xy") or [-1, -1])[0] <= 1 and 0 <= (e.get("xy") or [-1, -1])[1] <= 1
                         for e in claim.get("emitters") or [])
        else:
            sun_in = _sun_disc(G)
        res.append(("sun", "rainbow: no sun disc in frame", not sun_in))
    return {"prompt": prompt, "seed": seed, "src": src, "checks": res,
            "pass": sum(1 for r in res if r[2]), "n": len(res)}


def _one(a):
    p, s, size, claims = a
    try:
        return check(p, s, size, claims)
    except Exception as e:
        return {"prompt": p, "seed": s, "error": repr(e)[:200], "checks": [], "pass": 0, "n": 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="a category|prompt list file or one prompt")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--claims", default=None, help="dir of renders from bench/contract_render.py made with PYDRAW_CLAIM=1 (NN_sS.png.claim.json); missing files fall back to the gbuffer")
    ap.add_argument("--out", default=None)
    ap.add_argument("-q", action="store_true", help="only failures")
    a = ap.parse_args()
    if os.path.exists(a.src):
        ps = [l.strip().split("|", 1)[-1] for l in open(a.src) if l.strip() and not l.startswith("#")]
    else:
        ps = [a.src]
    seeds = [int(s) for s in a.seeds.split(",")]
    jobs = [(p, s, min(1024, a.size), os.path.join(a.claims, "%02d_s%d.png.claim.json" % (k, s)) if a.claims else None)
            for k, p in enumerate(ps) for s in seeds]
    if len(jobs) > 1:
        with mp.Pool(2) as pool:
            rows = list(pool.imap(_one, jobs))
    else:
        rows = [_one(jobs[0])]
    tot = sum(r["n"] for r in rows)
    ok = sum(r["pass"] for r in rows)
    full = sum(1 for r in rows if r["n"] and r["pass"] == r["n"])
    bykind = {}
    for r in rows:
        if r.get("error"):
            print("ERROR", r["prompt"], r["seed"], r["error"])
        for kind, what, good in r["checks"]:
            b = bykind.setdefault(kind, [0, 0])
            b[0] += good
            b[1] += 1
            if not good or not a.q:
                print("%s s%d %-7s %-4s %s" % (r["prompt"][:60], r["seed"], kind, "ok" if good else "FAIL", what))
    print("contract: %d/%d checks pass (%.1f%%); %d/%d renders keep the whole contract" % (
        ok, tot, 100.0 * ok / max(1, tot), full, len([r for r in rows if r["n"]])))
    print("by kind: " + ", ".join("%s %d/%d" % (k, v[0], v[1]) for k, v in sorted(bykind.items())))
    if a.out:
        json.dump({"rows": rows, "pass": ok, "n": tot, "full": full, "by_kind": bykind,
                   "exp": os.environ.get("PYDRAW_EXP", "")}, open(a.out, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
