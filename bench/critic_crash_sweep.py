"""critic crash sweep: random real-person-style prompts from templates -> plot (pixel, small) and report exceptions.
python bench/critic_crash_sweep.py N [seed] [pixel|3d]   (robustness only; never used as a quality target)
3D renders at res 128 (plot3d below res 128 returns an all-NaN frame, known) and treats a NaN uint8 cast as a crash.
40% of prompts come from free-form shapes (hybrids, made of, negation, counts on a table, signs, styles)."""
import random
import sys
import traceback
from multiprocessing import Pool

SUBJ = ["a girl", "an old man", "a cat", "a dog", "a fox", "a dragon", "a robot", "a penguin", "two kids", "a bear",
        "three ducks", "a witch", "a knight", "an owl", "a horse", "a frog", "a mermaid", "a ghost", "a snowman",
        "a family of rabbits", "a giant whale", "a tiny mouse", "a crow", "a pirate", "an astronaut", "a giraffe"]
VERB = ["riding", "sitting on", "flying over", "hugging", "chasing", "holding", "sleeping on", "standing next to",
        "jumping over", "reading", "painting", "carrying", "hiding behind", "climbing", "on the back of", "inside",
        "under", "wearing", "eating", "feeding", "driving", "waving at", "fishing in", "dancing with"]
OBJ = ["a giant bird", "a tree", "a red balloon", "a castle", "a boat", "a pile of leaves", "a bench", "a dragon",
       "a cake", "a lantern", "a bicycle", "a umbrella", "a mailbox", "a book", "a cloud", "a rock", "a sign that says HI",
       "a teacup", "a bus", "a ladder", "a broom", "a pond", "a flag", "a stack of books", "a crown", "a horse"]
PLACE = ["", " in the rain", " at night", " on the beach", " in a snowy forest", " at sunset", " in a kitchen",
         " on the moon", " in the clouds", " under the sea", " in a city", " on a windy hill", " in a cave",
         " during a thunderstorm", " in a foggy harbor", " in autumn"]


EXTRA = ["a %s shaped like a %s", "%s and %s holding hands", "no %s, just %s", "three %s and a %s on a table",
         "a %s made of %s", "a sign that says %s next to %s", "a tiny %s inside a giant %s", "%s, %s, at dawn, watercolor"]
NOUNS = ["teapot", "pumpkin", "dragon", "cloud", "bicycle", "whale", "lantern", "cactus", "robot", "violin", "moon",
         "castle", "umbrella", "octopus", "ladder", "glass bottle", "snow globe", "fox", "mushroom house", "kite"]


def make(rng):
    if rng.random() < 0.6:
        return rng.choice(SUBJ) + " " + rng.choice(VERB) + " " + rng.choice(OBJ) + rng.choice(PLACE)
    return rng.choice(EXTRA) % (rng.choice(NOUNS), rng.choice(NOUNS))


def one(a):
    p, style = a
    import warnings
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="invalid value encountered in cast")
            if style == "3d":
                from pydraw3d import plot3d
                plot3d(p, seed=0, res=128)
            else:
                from pydraw import plot
                plot(p, seed=0, size=96)
        return None
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        return (p, "%s: %s @ %s:%d" % (type(e).__name__, str(e)[:90], tb.filename.split("pydraw")[-1], tb.lineno))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    style = sys.argv[3] if len(sys.argv) > 3 else "pixel"
    P = [make(rng) for _ in range(n)]
    with Pool(3) as pool:
        bad = [r for r in pool.imap_unordered(one, [(p, style) for p in P]) if r]
    sigs = {}
    for p, s in bad:
        sigs.setdefault(s, []).append(p)
    print(style, "%d/%d crashed, %d distinct" % (len(bad), n, len(sigs)))
    for s, ps in sigs.items():
        print(len(ps), s)
        for p in ps[:3]:
            print("    ", p)
