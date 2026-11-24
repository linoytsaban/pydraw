"""Fast look/match A/B for the 3D renderer on the 24-prompt comparison set.
    PYDRAW3D_EXP=k=v,... python bench/r3_ab.py render NAME [--code SNAPDIR]
    python bench/r3_ab.py judge NAME [NAME ...]"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs", "r3")
PROMPTS = ["a sphere", "a cube", "a cone", "a cylinder", "an apple", "an orange", "a tree", "a pine tree", "a house", "a dog", "a cat",
           "a car", "a mug", "a red sphere and a blue cube", "two dogs in a park", "a house next to a tree", "a red car on a street",
           "three apples on a table", "a cat and a dog", "a green car", "a yellow mug", "two trees and a house", "a brown dog at sunset",
           "a white cat in the snow"]


def render(name, code):
    sys.path.insert(0, code)
    from multiprocessing import Pool
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    jobs = [(i, s, d) for i in range(len(PROMPTS)) for s in (0, 1)]
    with Pool(16) as p:
        p.map(_job, jobs)


def _job(a):
    i, s, d = a
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()):
        from pydraw3d import plot3d
    plot3d(PROMPTS[i], seed=s).save(os.path.join(d, "%02d_%d.png" % (i, s)))


def judge(names):
    sys.path.insert(0, HERE)
    from judge import Judge
    from PIL import Image
    J = Judge()
    for name in names:
        d = os.path.join(OUT, name)
        ims = [Image.open(os.path.join(d, "%02d_%d.png" % (i, s))).convert("RGB") for i in range(len(PROMPTS)) for s in (0, 1)]
        r = J.rating(ims)
        y = J.yesno([(im, 'Does this image match the caption: "%s"?' % PROMPTS[k // 2]) for k, im in enumerate(ims)])
        print("R3 %-14s look %.2f  match %.3f" % (name, sum(r) / len(r), sum(y) / len(y)), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "render":
        code = sys.argv[sys.argv.index("--code") + 1] if "--code" in sys.argv else os.path.dirname(HERE)
        render(sys.argv[2], code)
    else:
        judge(sys.argv[2:])
