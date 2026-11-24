"""Quick aesthetic A/B: render a fixed 120-prompt subset with the working tree under a variant name, rate with the judge.
    python bench/aes_ab.py render NAME [--style pixel] ; python bench/aes_ab.py judge NAME [NAME...]"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("PYDRAW_CODE", os.path.join(HERE, "..")))   # PYDRAW_CODE: render a snapshot tree


def prompts():
    if os.environ.get("AES_SET"):   # AES_SET: a JSON list of prompts (e.g. single concepts from the atlas)
        return json.load(open(os.environ["AES_SET"]))
    g = [json.loads(l)["prompt"] for l in open(os.path.join(HERE, "..", "bench_geneval.jsonl"))][::9][:60]
    d = [x["prompt"] for x in json.load(open(os.path.join(HERE, "diverse.json"))) if x["split"] == "dev"]
    return g + d   # 60 + 30


def job(a):
    i, p, out, style = a
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw import plot
    plot(p, seed=i, style=style).save(os.path.join(out, "%03d.png" % i))


if __name__ == "__main__":
    if sys.argv[1] == "render":
        name = sys.argv[2]
        style = sys.argv[4] if len(sys.argv) > 4 else "pixel"
        out = os.path.join(HERE, "runs", "aes_" + name)
        os.makedirs(out, exist_ok=True)
        from multiprocessing import Pool
        t = time.time()
        with Pool(22) as pool:
            pool.map(job, [(i, p, out, style) for i, p in enumerate(prompts())])
        print("rendered", name, "%.0fs" % (time.time() - t))
    else:
        from judge import Judge
        from PIL import Image
        J = Judge()
        for name in sys.argv[2:]:
            out = os.path.join(HERE, "runs", "aes_" + name)
            ims = [Image.open(os.path.join(out, "%03d.png" % i)).convert("RGB") for i in range(len(prompts()))]
            r = J.rating(ims)
            print("AES %-20s %.3f  (geneval-part %.3f, diverse-part %.3f)" % (name, sum(r) / len(r), sum(r[:60]) / 60, sum(r[60:]) / (len(r) - 60)))
