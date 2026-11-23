"""Diversity: mean pairwise pixel distance between 4 seeds of the same prompt (60 prompts, 128px, grayscale-free RGB L1).
    PYDRAW_EXP=vary=0 python bench/diversity.py   vs   python bench/diversity.py"""
import sys, os, json, itertools
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))


def prompts():
    g = [json.loads(l)["prompt"] for l in open(os.path.join(HERE, "..", "bench_geneval.jsonl"))][::18][:30]
    d = [x["prompt"] for x in json.load(open(os.path.join(HERE, "diverse.json"))) if x["split"] == "dev"]
    return g + d


def job(a):
    i, p = a
    from pydraw import plot
    ims = [plot(p, seed=s, size=128).pixels for s in range(4)]
    ds = []
    for A, B in itertools.combinations(ims, 2):
        tot = 0
        for ra, rb in zip(A, B):
            for pa, pb in zip(ra, rb):
                tot += abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) + abs(pa[2] - pb[2])
        ds.append(tot / (128 * 128 * 3 * 255))
    return sum(ds) / len(ds)


if __name__ == "__main__":
    with Pool(22) as pool:
        r = pool.map(job, list(enumerate(prompts())))
    print("DIVERSITY %s mean pairwise L1 = %.4f" % (os.environ.get("PYDRAW_EXP", "default"), sum(r) / len(r)))
