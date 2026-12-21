"""Build the transfer gallery with PYTHONPATH=. out/venv/bin/python tools/wave22.py."""

from pathlib import Path
from pydraw import plot
import hashlib
import json
import zipfile
import sys
from PIL import Image

dst = Path.home() / "Downloads/PyDraw-Wave22"
dst.mkdir(exist_ok=True)
studies = [
    (
        "Second sight",
        "a red butterfly",
        "a red butterfly with green cat eyes on its wings",
        "The same iris function that draws a full eye runs twice in the coordinates of the wings.",
    ),
    (
        "After rain",
        "a poppy",
        "a wet poppy",
        "Each drop samples the color beneath it through a curved lens. The petal folds stay put.",
    ),
    (
        "The watcher",
        "a peacock feather",
        "a peacock feather with a blue dragon eye",
        "The blue iris follows the angle of the shaft. The barbs and the iris share a fibre field.",
    ),
    (
        "Pupil study",
        "a green human iris",
        "a green cat iris",
        "The pigment and catchlights stay fixed as the round opening becomes a slit.",
    ),
    (
        "Inside out",
        "a yellow iris flower",
        "a wet yellow iris flower",
        "One word can name an organ or a flower. Here the fibres follow three folded petals per whorl.",
    ),
    (
        "Orrery",
        "a crimson dahlia",
        "a crimson dahlia with a golden ringed planet",
        "A miniature sky replaces the seed head. Its rings and water are calculated anew.",
    ),
    (
        "Sun metal",
        "a sunflower",
        "a copper sunflower",
        "Spiral florets and fluted petals reflect a virtual studio.",
    ),
    (
        "Cut fruit",
        "a kiwi slice",
        "a wet kiwi slice",
        "Dew works on cut fruit too. The seeds sit in a broken ring.",
    ),
    (
        "Mineral",
        "a green leaf",
        "an iridescent green leaf",
        "Local surface tilt shifts the color along the veins.",
    ),
    (
        "Counting",
        "two pink flowers",
        "three pink flowers",
        "The same growth rules fill a different arrangement.",
    ),
    (
        "The specimen",
        "a purple owl butterfly",
        "a wet purple owl butterfly",
        "Water on a wing uses the same lens as water on fruit.",
    ),
    (
        "Alchemy",
        "a silver teapot beside a wet red apple",
        "a copper teapot beside a wet red apple",
        "Only the teapot changes. The apple retains its pigment and droplets.",
    ),
    (
        "Armour",
        "a pear",
        "a pear made of scales",
        "Overlapping rows wrap the existing silhouette and bend with its relief.",
    ),
    (
        "Neighbors",
        "a wet red poppy beside a blue butterfly",
        "a wet red poppy beside a blue butterfly with amber dragon eyes",
        "Two subjects with separate descriptions and one nested eye pattern.",
    ),
    (
        "Citrus",
        "a silver butterfly",
        "a silver butterfly with blood orange slices",
        "Two cross sections of citrus sit inside the wing markings.",
    ),
]
items = []
sheet = Image.new("RGB", (5 * 312, 3 * 312))
for i, (title, a, b, note) in enumerate(studies):
    pair = []
    for j, t in enumerate([a, b]):
        surface = i in (11, 12)
        recipe = dict(
            text=t,
            seed=18,
            style="surface" if surface else "macro",
            size=640 if surface else 1024,
        )
        fn = f"{i + 1:02}{'ab'[j]}.png"
        if "--pack" not in sys.argv or not (dst / fn).exists():
            obj = plot(**recipe)
            im = obj.to_pil()
            im.save(dst / fn)
            print(fn, t, flush=True)
        else:
            im = Image.open(dst / fn).convert("RGB")
        pair.append(
            dict(
                file=fn, recipe=recipe, sha256=hashlib.sha256(im.tobytes()).hexdigest()
            )
        )
        if j:
            sheet.paste(
                im.resize((312, 312), Image.Resampling.LANCZOS),
                (312 * (i % 5), 312 * (i // 5)),
            )
    if pair[0]["sha256"] == pair[1]["sha256"]:
        raise ValueError(f"No visible change in {title}")
    items.append(dict(title=title, note=note, pair=pair))
sheet.save(dst / "overview.jpg", quality=95)
(dst / "studies.json").write_text(json.dumps(items, indent=2))
if not Path("out/w22/transfer.jpg").exists():
    import runpy

    runpy.run_path("bench/transfer22.py")
(dst / "transfer.jpg").write_bytes(Path("out/w22/transfer.jpg").read_bytes())
if Path("tools/wave22.html").exists():
    (dst / "index.html").write_text(
        Path("tools/wave22.html").read_text().replace("__DATA__", json.dumps(items))
    )
with zipfile.ZipFile(dst / "PyDraw-source.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(Path("pydraw").rglob("*.py")) + sorted(
        Path("pydraw3d").rglob("*.py")
    ):
        z.write(path)
    for f in [
        "tests/test_wave22.py",
        "tests/test_night.py",
        "tools/wave22.py",
        "tools/wave22.html",
        "WAVE22.md",
        "bench/wave22.txt",
        "bench/transfer22.py",
    ]:
        if Path(f).exists():
            z.write(f)
    z.write(dst / "studies.json", "studies.json")
    z.writestr(
        "replay.py",
        """import json,hashlib,sys
from pathlib import Path
from pydraw import plot
for i,item in enumerate(json.loads(Path('studies.json').read_text()),1):
    if len(sys.argv)>1 and str(i) not in sys.argv[1:]:continue
    for p in item['pair']:
        im=plot(**p['recipe']).to_pil()
        if hashlib.sha256(im.tobytes()).hexdigest()!=p['sha256']:
            raise ValueError('Pixel mismatch for '+p['file'])
        print(p['file'],'verified',flush=True)
""",
    )
