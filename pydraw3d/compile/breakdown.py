"""Dev tool: where does a compiled render spend its time? cProfile cumulative seconds of the main stages.

    PYTHONPATH=. python -m pydraw3d.compile.breakdown [res] [prompt ...]
"""
import cProfile, pstats, sys, io
from pydraw3d import plot3d
from pydraw3d.compile.bench import PROMPTS

STAGES = [("total", "__init__.py", "plot3d"), ("compile setup", "compile/__init__.py", "get"),
          ("C march", "compile/__init__.py", "march"), ("C shadow", "compile/__init__.py", "soft_shadow"),
          ("C ao", "compile/__init__.py", "ambient_occ"), ("C normals", "compile/__init__.py", "normals"),
          ("C dist", "compile/__init__.py", "dist"), ("part_index", "__init__.py", "part_index"),
          ("texture", "__init__.py", "texture"), ("pattern", "__init__.py", "pattern"), ("bg/sky", "__init__.py", "bg"),
          ("nat.ground", "natural.py", "ground"), ("world.build", "world.py", "build"), ("world.surface", "world.py", "surface"),
          ("world.post", "world.py", "post"), ("interior", "interior.py", "surfaces"), ("director", "camera.py", "direct"),
          ("cam.finish", "camera.py", "finish"), ("nat.camera", "natural.py", "camera_linear"), ("lens", "light.py", "lens"),
          ("point lights", "light.py", "point_lights"), ("glass/metal", "light.py", "secondary"), ("parse", "understanding.py", "parse"),
          ("gi", "compile/gi.py", "indirect")]


def stages(p, exp):
    pr = cProfile.Profile()
    pr.enable()
    plot3d(p, seed=0, exp=exp)
    pr.disable()
    st = pstats.Stats(pr, stream=io.StringIO()).stats
    out = {}
    for name, f, fn in STAGES:
        out[name] = sum(v[3] for (file, line, func), v in st.items() if file.endswith(f) and func == fn
                        and not (f == "__init__.py" and "compile" in file))
    return out


def main():
    a = sys.argv[1:]
    res = a[0] if a and a[0].isdigit() else "512"
    prompts = [x for x in a if not x.isdigit()] or PROMPTS
    tot = {}
    for p in prompts:
        exp = {"compile": "1", "res": res}
        plot3d(p, seed=0, exp=exp)   # warm (gcc cache, imports)
        s = stages(p, exp)
        print("%-42s " % p[:42] + " ".join("%s=%.2f" % (k, v) for k, v in s.items() if v >= .02), flush=True)
        for k, v in s.items():
            tot[k] = tot.get(k, 0) + v
    print("SUM " + " ".join("%s=%.2f" % (k, v) for k, v in sorted(tot.items(), key=lambda x: -x[1]) if v >= .02))


if __name__ == "__main__":
    main()
