"""plan lane (wave 16) A/B sheets: python bench/plan_sheet.py OUT media1,media2 "knobsA" "knobsB" [prompts.txt] [size]
For every prompt x medium: build the G-buffer ONCE (prompt + the medium's phrase), render it with knob set A and knob set B
(PYDRAW_EXP syntax, e.g. "plan=0" vs "plan=1,wc_water=1"), tile 256 px: one sheet per medium, rows = prompts, cols = A | B.
A = "old" renders the pre-gbuf styles.py filter instead (plot with media_<name>=0). One process, sequential."""
import sys, time, copy
import numpy as np
from pydraw import gbuf
from pydraw.canvas import png_bytes

PHRASE = {"grgb": "watercolor painting", "watercolor": "watercolor painting", "lineandwash": "ink and wash illustration", "oil": "oil painting",
          "flat": "flat vector illustration", "pencil": "pencil drawing", "linocut": "linocut print", "gouache": "gouache painting",
          "charcoal": "charcoal drawing", "ink": "pen and ink drawing", "comicink": "comic book", "manga": "manga",
          "inkwash": "sumi e ink painting", "lineart": "line art", "impressionist": "impressionist painting"}


def setk(s):
    """set PYDRAW_EXP-style knobs in every loaded module's _EXP dict (they read env at import)"""
    kv = dict(x.split("=") for x in s.split(",") if "=" in x)
    for m in list(sys.modules.values()):
        e = getattr(m, "_EXP", None)
        if isinstance(e, dict):
            for k in KNOWN:
                e.pop(k, None)
            e.update(kv)
    KNOWN.update(kv)


KNOWN = set()


def render(G, name, seed, knobs):
    setk(knobs)
    G2 = gbuf.GBuffer({k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in G.items()})
    tr = []
    gbuf.plan_hook(G2, name, tr)
    if name == "grgb":   # the planned G-buffer colour itself (what every medium now starts from)
        return np.asarray(G2["rgb"], np.float32), tr
    fn, _ = gbuf.RENDERERS[name]
    return np.clip(np.asarray(fn(G2, seed, tr), np.float32), 0, 255), tr


def old(text, name, size):
    setk("media_%s=0" % name)
    import pydraw
    im = pydraw.plot(text, seed=0, size=size)
    return np.asarray(im.pixels, np.float32)


if __name__ == "__main__":
    out, media, A, B = sys.argv[1], sys.argv[2].split(","), sys.argv[3], sys.argv[4]
    KS = [A] + B.split(";")   # B may hold several knob sets separated by ';' (more columns)
    pf = sys.argv[5] if len(sys.argv) > 5 else "bench/plan_prompts.txt"
    size = int(sys.argv[6]) if len(sys.argv) > 6 else 384
    prompts = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
    gbuf._load_media()
    T = 256
    for name in media:
        rows = []
        for p in prompts:
            text = "%s, %s" % (p, PHRASE.get(name, name))
            t = time.time()
            setk("")
            G = gbuf.gbuffer(text, seed=0, size=size)
            tg = time.time() - t
            cols = []
            for ks in KS:
                t = time.time()
                if ks == "old":
                    im = old(text, name, size)
                elif "gb_" in ks or "plan16" in ks:   # buffer-level knobs: build this column's own G-buffer
                    setk(ks)
                    G2 = gbuf.gbuffer(text, seed=0, size=size)
                    im = render(G2, name, 0, ks)[0]
                    del G2
                else:
                    im = render(G, name, 0, ks)[0]
                cols.append(gbuf._down(im, T))
                print("%-10s %-52s %-24s G %.1fs r %.1fs" % (name, p[:52], ks[:24], tg, time.time() - t), flush=True)
            sep = np.full((T, 4, 3), 255, np.float32)
            rows.append(np.concatenate(sum([[c, sep] for c in cols], [])[:-1], 1))
            del G
        S = np.clip(np.concatenate([np.concatenate([r, np.full((4, r.shape[1], 3), 255, np.float32)], 0) for r in rows], 0), 0, 255).astype(np.uint8)
        open("%s_%s.png" % (out, name), "wb").write(png_bytes(S, S.shape[1], S.shape[0]))
