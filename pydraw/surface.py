"""Surface states (night round 1, scene lane): "a frog on a cracked rock", "a cracked old vase", "a wall with cracks".

The parser leaves state adjectives like "cracked" unknown; this pass (run at the start of the layout, so both
renderers see it) marks the entity: entity["surface"] = "cracked". Pixel: a few branching crack lines drawn inside the
object's own pixels (dark line + a lit lip pixel), kept through the pixel finish. 3D: pydraw3d/attach.py crack_parts
wraps the model's textures with a Worley crack network (dark fissures, lighter edges) in model space.
Knob: PYDRAW_EXP surface=0. rule: keyed on the word right before / after the noun, never on prompt lists."""
import math
import os
import random
import re

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)

CRACK_WORDS = {"cracked", "cracking", "crackled", "fissured", "crazed", "broken-up", "split"}
WITH_CRACKS = r"\bwith\s+(?:a\s+|deep\s+|many\s+|big\s+|long\s+|fine\s+)*(?:cracks?|fissures?)\b"


def enabled():
    return _EXP.get("surface", "1") != "0"


def mark(scene, trace):
    if not enabled():
        return
    text = (scene.get("text") or "").lower()
    toks = re.findall(r"[a-z]+(?:-[a-z]+)?", text)
    for e in scene["entities"]:
        if e.get("surface"):
            continue
        w = (e.get("word") or e["concept"]).split()[-1].rstrip("s")
        cands = [e["concept"].split()[-1].rstrip("s"), w]
        idx = [i for i, t in enumerate(toks) if t.rstrip("s") in cands]
        if not idx:
            continue
        i = idx[0]
        before = toks[max(0, i - 3):i]
        hit = any(t in CRACK_WORDS for t in before) and not any(t in ("on", "in", "with", "and", "under", "by", "near") for t in before[[k for k, t in enumerate(before) if t in CRACK_WORDS][-1]:])
        after = " ".join(toks[i:i + 6])
        if hit or re.search(r"^\S+\s+" + WITH_CRACKS[2:], after):
            e["surface"] = "cracked"
            trace.append("surface: %s is cracked" % (e.get("word") or e["concept"]))
            scene["unknown"] = [u for u in scene.get("unknown", []) if u not in CRACK_WORDS]


def draw_cracks(cv, ctx, it, oid):
    """pixel: branching cracks inside the object's pixels"""
    W, H = cv.w, cv.h
    x0, x1 = int(max(0, it.x - it.w / 2)), int(min(W - 1, it.x + it.w / 2))
    y0, y1 = int(max(0, it.y - it.h)), int(min(H - 1, it.y))
    ids = cv.ids
    pts = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if ids[y][x] == oid]
    if len(pts) < 30:
        return
    rng = random.Random(int(it.x * 7 + it.y * 13) + 5)
    lx = 1 if ctx.L.d[0] >= 0 else -1
    # the object's typical colour -> crack ink (deep shade) and lip (lighter)
    cs = [cv.px[y][x] for x, y in pts[::max(1, len(pts) // 200)]]
    mc = [sorted(c[i] for c in cs)[len(cs) // 2] for i in range(3)]
    ink = (mc[0] * .32 + 6, mc[1] * .3 + 6, mc[2] * .34 + 12)
    lip = tuple(min(255, v * 1.22 + 18) for v in mc)
    keep = getattr(cv, "tex_keep", None)
    if keep is None:
        keep = cv.tex_keep = set()
    marks = set()
    size = max(it.w, it.h)
    n_main = 2 if size < 60 else 3

    def put(x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H and ids[y][x] == oid:
            p = cv.px[y][x]
            p[0], p[1], p[2] = c
            keep.add((y, x))
            return True
        return False

    def walk(x, y, ang, length, depth):
        step = 1.0
        n = int(length)
        for k in range(n):
            ang += rng.uniform(-.55, .55)
            x += math.cos(ang) * step
            y += math.sin(ang) * step
            if not put(x, y, ink):
                return
            marks.add((int(round(x)), int(round(y))))
            if depth < 2 and k > 2 and rng.random() < .09:
                walk(x, y, ang + rng.choice((-1, 1)) * rng.uniform(.6, 1.1), length * rng.uniform(.3, .5), depth + 1)
    tops = sorted(pts, key=lambda p: p[1])[: max(5, len(pts) // 6)]   # cracks start near the top edge (where they open)
    for j in range(n_main):
        sx, sy = tops[rng.randrange(len(tops))]
        ang = math.pi / 2 + rng.uniform(-.7, .7)
        walk(sx, sy, ang, size * rng.uniform(.35, .6), 0)
    # rule: the lit lip - one pixel beside each crack on the side away from the light catches it
    for x, y in marks:
        xx = x - lx
        if (xx, y) not in marks and 0 <= xx < W and 0 <= y < H and ids[y][xx] == oid:
            put(xx, y, lip)
