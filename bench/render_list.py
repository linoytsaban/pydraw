"""Render a text file of prompts (one per line, # comments) with both renderers, CPU multiprocess.
    python bench/render_list.py bench/creative_frozen.txt out/creative_v1 [--procs 20]
Writes NNN_3d.png, NNN_px.png and index.json (prompt, entities, open-vocab families, unknown words, 3d fallback)."""
import json, os, sys, time
from multiprocessing import Pool


def job(a):
    try:
        return _job(a)
    except Exception as e:
        import traceback
        return dict(k=a[0], prompt=a[1], error=traceback.format_exc(limit=3)[-400:], ents=[], families={}, unknown="",
                    fallback3d=None, borrowed=[], t3=0)


def _job(a):
    k, p, out = a
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw import plot, CONCEPTS
        from pydraw3d import plot3d
        from PIL import Image
    t = time.time()
    im3, tr = plot3d(p, seed=0, return_trace=True)
    im3.save(os.path.join(out, "%03d_3d.png" % k))
    t3 = time.time() - t
    im2 = plot(p, seed=0)
    a_ = Image.new("RGB", (im2.width, im2.height))
    a_.putdata([px for row in im2.pixels for px in row])
    a_.save(os.path.join(out, "%03d_px.png" % k))
    ents = im2.scene["entities"] if im2.scene else []
    fams = {e["concept"]: CONCEPTS.get(e["concept"], {}).get("open_vocab", {}).get("family") for e in ents}
    unk = [t_ for t_ in im2.trace if "unknown words" in t_]
    fb = any("pixel renderer" in t_ for t_ in tr)
    borrowed = [t_.split(" ")[1] for t_ in tr if "generator family" in t_]
    return dict(k=k, prompt=p, ents=[e["concept"] for e in ents], families={c: f for c, f in fams.items() if f},
                unknown=unk[0].split(":", 1)[1].strip() if unk else "", fallback3d=fb, borrowed=borrowed, t3=round(t3, 1))


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 20
    os.makedirs(out, exist_ok=True)
    P = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
    with Pool(procs) as pool:
        res = sorted(pool.map(job, [(k, p, out) for k, p in enumerate(P)], chunksize=1), key=lambda r: r["k"])
    json.dump(res, open(os.path.join(out, "index.json"), "w"), indent=1)
    print("done", len(res), "errors:", sum("error" in r for r in res), "3d fallbacks:", sum(bool(r["fallback3d"]) for r in res), "with unknown words:", sum(bool(r["unknown"]) for r in res))
