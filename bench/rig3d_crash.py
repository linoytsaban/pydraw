import os, sys, traceback
sys.path.insert(0, os.getcwd())
os.environ["PYDRAW_EXP"] = sys.argv[1]
from pydraw3d import plot3d
err = 0
for p in open(sys.argv[2]):
    p = p.strip()
    if not p: continue
    try:
        plot3d(p, seed=0, size=96)
    except Exception:
        err += 1; print("ERR", p); traceback.print_exc(limit=4)
print("errors", err)
