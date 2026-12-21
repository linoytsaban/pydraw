"""Generate an offline study of transferred patterns. Run from repository root."""

from pathlib import Path
import hashlib
import json
import sys
import zipfile
from pydraw import plot
from PIL import Image

dest = Path.home() / "Downloads/PyDraw-Wave23"
dest.mkdir(parents=True, exist_ok=True)
hosts = {
    "Glass": "a glass sphere containing ",
    "Porcelain": "a white teapot painted with ",
    "Cobalt": "a blue vase painted with ",
    "Copper": "a copper teapot engraved with ",
}
patterns = {
    "Eye": "a green cat eye",
    "Wings": "a blue butterfly",
    "Bloom": "a red poppy",
    "Orbit": "a golden planet with rings",
    "Lighthouse": "a miniature scene of a lighthouse on a rocky coast at night",
    "Fox": "a miniature scene of a red fox in an autumn forest",
}
specials = {
    "After dark": "a crystal ball containing a miniature scene of a castle on a hill with a dragon flying above it at sunset",
    "Double take": "a glass marble containing a red butterfly with green cat eyes on its wings",
    "Refraction": "an amber glass sphere containing a blue butterfly on a wooden table",
    "Three of a kind": "three glass marbles containing pink flowers",
    "Counterpoint": "a glass orb containing a sunflower beside a glass orb containing a blue iris",
    "The forest": "a glass sphere containing a miniature scene of a cabin in a snowy mountain forest at night under the northern lights",
}
data = []


def add(key, title, text, size, seed, old=None):
    recipe = dict(text=text, style="surface", seed=seed, size=size)
    file = dest / (key + ".png")
    if not ("--pack" in sys.argv and file.exists()):
        result = plot(**recipe)
        img = result.to_pil()
        if (
            not old
            and not result.scene["surface"].get("designs")
            and result.scene["surface"]["layers"][0][0] != "glass"
        ):
            raise ValueError(text)
        img.save(file)
        print(key, text, flush=True)
    else:
        img = Image.open(file).convert("RGB")
    data.append(
        dict(
            title=title,
            file=file.name,
            old=old,
            recipe=recipe,
            sha256=hashlib.sha256(img.tobytes()).hexdigest(),
        )
    )


for j, (title, text) in enumerate(specials.items()):
    add("print" + str(j), title, text, 1024, 4)
for i, (host, start) in enumerate(hosts.items()):
    for j, (design, end) in enumerate(patterns.items()):
        add(
            f"study{i}{j}",
            host + " / " + design,
            start + end,
            768 if i == 0 else 512,
            4,
        )
for i, text in enumerate(Path("bench/wave23.txt").read_text().splitlines()):
    old = f"before{i}.png"
    if (dest / old).exists():
        add("after" + str(i), "Test " + str(i + 1), text, 448, 12, old)
(dest / "prints.json").write_text(json.dumps(data, indent=2))
grid = Image.new("RGB", (6 * 270, 5 * 270))
for j, item in enumerate(data[:30]):
    grid.paste(
        Image.open(dest / item["file"]).resize((270, 270), Image.Resampling.LANCZOS),
        (270 * (j % 6), 270 * (j // 6)),
    )
grid.save(dest / "contact.jpg", quality=95)
if Path("tools/wave23.html").exists():
    (dest / "index.html").write_text(
        Path("tools/wave23.html").read_text().replace("__STUDIES__", json.dumps(data))
    )
with zipfile.ZipFile(dest / "source.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for folder in ["pydraw", "pydraw3d"]:
        for f in sorted(Path(folder).rglob("*.py")):
            z.write(f)
    for f in [
        "tools/wave23.py",
        "tools/wave23.html",
        "bench/wave23.txt",
        "WAVE23.md",
        "tests/test_wave23.py",
    ]:
        if Path(f).exists():
            z.write(f)
    z.write(dest / "prints.json", "prints.json")
    z.writestr(
        "replay.py",
        """import sys,json,hashlib
from pathlib import Path
from pydraw import plot
for p in json.loads(Path('prints.json').read_text()):
    if len(sys.argv)>1 and p['file'] not in sys.argv[1:]: continue
    im=plot(**p['recipe']).to_pil()
    if hashlib.sha256(im.tobytes()).hexdigest()!=p['sha256']:raise ValueError(p['file'])
    print('Verified',p['file'],flush=True)
""",
    )
