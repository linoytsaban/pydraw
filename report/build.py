"""Build the morning report page: score table + chart, version comparison gallery, style gallery, usage.
    python report/build.py v1 v3 v5 v6 ...   (versions to show in the gallery, oldest first; last = current)"""
import sys, os, json, base64, io, html, subprocess, glob, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


def render_set(code, prompts, tag, style_default="pixel", size=256):
    """Render prompts with a given code tree in a subprocess (so different versions don't collide)."""
    d = os.path.join(OUT, tag)
    os.makedirs(d, exist_ok=True)
    script = r'''
import sys, os, json
sys.path.insert(0, sys.argv[1])
import io, contextlib
with contextlib.redirect_stderr(io.StringIO()):
    from pydraw import plot
prompts = json.loads(sys.argv[2]); out = sys.argv[3]; size = int(sys.argv[4])
from multiprocessing import Pool
def job(a):
    i, p = a
    try:
        img = plot(p, seed=i, size=size)
    except TypeError:
        img = plot(p, seed=i, size=size)
    img.save(os.path.join(out, "%02d.png" % i))
if __name__ == "__main__":
    with Pool(16) as pool:
        pool.map(job, list(enumerate(prompts)))
'''
    sp = os.path.join(OUT, "_r.py")
    open(sp, "w").write(script)
    subprocess.run([sys.executable, sp, code, json.dumps(prompts), d, str(size)], check=True, stderr=subprocess.DEVNULL)
    return [os.path.join(d, "%02d.png" % i) for i in range(len(prompts))]


def b64(path):
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


def code_for(v):
    if v == "current":
        return ROOT
    p = os.path.join(ROOT, "bench", "runs", "_code_" + v)
    if not os.path.isdir(p):
        subprocess.run(["git", "-C", ROOT, "worktree", "add", "-f", p, v], check=True, capture_output=True)
    return p


def rule_counts():
    counts = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "pydraw", "**", "*.py"), recursive=True)):
        if f.endswith(("preview.py", "__main__.py")):
            continue
        n = sum(1 for l in open(f) if re.search(r"#\s*rule:|\"\"\"rule:|rule: ", l))
        counts[os.path.relpath(f, os.path.join(ROOT, "pydraw"))] = n
    return counts


if __name__ == "__main__":
    versions = sys.argv[1:] or ["v1", "v3", "v5", "current"]
    show = [l.strip() for l in open(os.path.join(HERE, "showcase.txt")) if l.strip()]
    styles = [l.strip() for l in open(os.path.join(HERE, "styles.txt")) if l.strip()]
    gal = {}
    for v in versions:
        gal[v] = render_set(code_for(v), show, "show_" + v)
    sty = render_set(ROOT, styles, "styles")
    data = dict(versions=versions, show=show, styles=styles,
                gallery={v: [b64(p) for p in ps] for v, ps in gal.items()}, style_imgs=[b64(p) for p in sty],
                summary=json.load(open(os.path.join(ROOT, "bench", "summary.json"))), rules=rule_counts())
    json.dump(data, open(os.path.join(OUT, "report_data.json"), "w"))
    print("wrote", os.path.join(OUT, "report_data.json"), sum(len(x) for x in data["gallery"].values()), "gallery images")
