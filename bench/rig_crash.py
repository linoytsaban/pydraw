"""Dev helper (people lane): render prompts with PYDRAW_EXP=$1 at a small size, report errors + rig coverage."""
import os, sys, traceback
sys.path.insert(0, os.getcwd())
os.environ["PYDRAW_EXP"] = sys.argv[1]
from pydraw import plot
from pydraw.rig import person_px
n = [0, 0]
orig = person_px.draw
def wrap(cv, ctx, inst, D):
    r = orig(cv, ctx, inst, D); n[0 if r else 1] += 1; return r
person_px.draw = wrap
err = 0
for p in open(sys.argv[2]):
    p = p.strip()
    if not p: continue
    for seed in (0, 1):
        try:
            plot(p, seed=seed, size=int(sys.argv[3]) if len(sys.argv) > 3 else 192)
        except Exception:
            err += 1; print("ERR", p, seed); traceback.print_exc(limit=3)
print("errors", err, "rig drew", n[0], "fallback", n[1])
