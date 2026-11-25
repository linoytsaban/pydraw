"""Wall-clock time of each wave-12 simulator, cold (no cache), one process, CPU.
    PYTHONPATH=. python bench/sim_timings.py"""
import time
import pydraw3d  # noqa: F401
from pydraw3d.sim import growth as G
from pydraw3d.sim.composites import KINDS
from pydraw3d.sim.build import CACHE

SPECS = [
    ("rigid: pile of books (box drop + topple)", dict(kind="pile", item="book", n=7, mode="pile", seed=0)),
    ("rigid: stack of plates (nesting discs)", dict(kind="pile", item="plate", n=7, mode="stack", seed=0)),
    ("rigid: heap of oranges (PBD spheres)", dict(kind="pile", item="orange", n=13, mode="pile", seed=0)),
    ("rigid: apples spilling from a basket", dict(kind="spill", item="apple", container="basket", n=12, seed=0)),
    ("cloth: towel draped over a chair", dict(kind="drape", host="chair", cloth="towel", seed=0, host_color=None)),
    ("cloth: flag in gusty wind", dict(kind="flag", wind=6, seed=0)),
    ("cloth: crumpled paper (squeeze + self-collision)", dict(kind="crumple", seed=0)),
    ("rods: spaghetti on a plate", dict(kind="rods", seed=0, sauce=0, meatballs=0, plate_color=None)),
    ("springs: spider web sag", dict(kind="web", seed=0, spider=1)),
    ("flow: candle drips", dict(kind="melt", seed=0)),
    ("growth: frost DLA on a window", dict(kind="frost", host="window", seed=0, cover=.32)),
    ("growth: ivy space colonisation on a wall", dict(kind="ivy", host="wall", seed=0, host_color=None, cover=.95)),
    ("growth: coral reef (spacecol x2 + Gray-Scott + DLA)", dict(kind="reef", seed=0)),
    ("fluid: pour stream + droplets", dict(kind="pour", host="pitcher", seed=0, host_color=None)),
    ("fluid: splash crown + wave-equation ripples", dict(kind="splash", seed=0)),
    ("particles: chimney smoke", dict(kind="fx", host="house", fx="smoke", seed=0)),
    ("particles: coffee steam", dict(kind="fx", host="coffee", fx="steam", seed=0)),
]
print("%-52s %8s" % ("simulator", "seconds"))
for name, spec in SPECS:
    CACHE.clear()
    t = time.time()
    KINDS[spec["kind"]].prepare(spec)
    print("%-52s %8.2f" % (name, time.time() - t), flush=True)
for name, fn in (("growth: lightning (dielectric breakdown)", lambda: G.dbm_lightning(seed=0)),
                 ("growth: drying cracks (relaxed Voronoi)", lambda: G.drying_cracks()),
                 ("growth: Werner dunes 96^2 x160 sweeps", lambda: G.werner_dunes(n=96, sweeps=160, hop=3)),
                 ("growth: Gray-Scott 120^2 x2200", lambda: G.gray_scott(120, steps=2200))):
    t = time.time()
    fn()
    print("%-52s %8.2f" % (name, time.time() - t), flush=True)
