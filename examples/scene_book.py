"""Build a portable, offline comparison from public plot calls, with a replayable manifest."""

import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

from pydraw import plot

# Each row compares PyDraw's ordinary rendering with Studio, then two word edits.
# The drawing package does not import these examples.
STUDIES = (
    (
        "fox",
        "Red fox",
        "a red fox in an autumn forest",
        "a red fox in a snowy forest",
        "a white fox with blue eyes in a snowy forest",
    ),
    (
        "beacon",
        "Lighthouse",
        "a lighthouse on a rocky coast at sunset, watercolor",
        "a lighthouse on a rocky coast at night, watercolor",
        "a lighthouse on a rocky coast in a storm",
    ),
    (
        "keep",
        "Dragon & castle",
        "a castle on a hill with a dragon flying above it",
        "a castle on a hill with a dragon flying above it at sunset",
        "a castle on a hill at blue hour",
    ),
    (
        "ducks",
        "Duck pond",
        "three yellow ducks swimming in a lake",
        "two yellow ducks swimming in a lake",
        "a white duck swimming in a lake at sunset",
    ),
    (
        "neon",
        "City street",
        "a neon city street at night",
        "a neon city street at night with a red car",
        "a rainy neon city street at night with a red car",
    ),
    (
        "rail",
        "Viaduct",
        "a red train crossing a stone bridge at sunset",
        "a blue train crossing a stone bridge at sunset",
        "a blue train crossing a stone bridge in the snowy mountains at night",
    ),
    (
        "sail",
        "Sailboat",
        "a sailboat on a mountain lake at sunrise",
        "two sailboats on a mountain lake at sunrise",
        "a sailboat on a moonlit ocean with a lighthouse",
    ),
    (
        "cat",
        "Window seat",
        "a black cat sitting by a window",
        "a black cat with green eyes sitting by a window",
        "a ginger tabby cat sleeping by a window",
    ),
    (
        "china",
        "Porcelain",
        "a blue ceramic teapot beside two oranges on a wooden table",
        "a blue ceramic teapot beside two lemons on a wooden table",
        "a steaming blue mug of coffee beside two pears, window light from the right",
    ),
    (
        "moss",
        "Forest floor",
        "a tiny red mushroom in a mossy forest",
        "a tiny red mushroom in a mossy forest with dew drops",
        "three glowing cyan mushrooms among ferns at night with fireflies",
    ),
    (
        "reef",
        "Coral reef",
        "an octopus underwater with coral and jellyfish",
        "a purple octopus underwater with coral and jellyfish",
        "a bioluminescent pink jellyfish in deep water",
    ),
    (
        "snow",
        "Winter cabin",
        "snowy mountains and a cabin in a pine forest at night",
        "snowy mountains and a cabin in a pine forest at night under the northern lights",
        "snowy mountains and a cabin in a pine forest at dawn, falling snow",
    ),
    (
        "petals",
        "Sunflower",
        "a sunflower in a blue vase",
        "a sunflower in a blue vase, oil painting",
        "five red tulips in a white vase, window light",
    ),
    (
        "owl",
        "Moon watch",
        "an owl on a branch under a full moon",
        "a snowy owl on a branch under a full moon",
        "a white rabbit in a spring meadow",
    ),
    (
        "fruit",
        "Still life",
        "a red apple and a yellow pear on a table, oil painting",
        "a red apple and a yellow pear on a table",
        "a red apple and a green pear on a marble table, window light",
    ),
    (
        "orbit",
        "Lift-off",
        "a rocket blasting off into space",
        "a rocket flying past Saturn",
        "a blue planet with rings over snowy mountains in space",
    ),
)
LABELS = ("General", "Studio", "Edit A", "Edit B")


def entries(size=512, seed=4):
    for key, title, text, a, b in STUDIES:
        for version, prompt in enumerate((text, text, a, b)):
            if version:
                prompt = "studio scene of " + prompt
            yield dict(
                id=key + ("-general", "", "-a", "-b")[version],
                title=title + " · " + LABELS[version],
                subject=title,
                group=key,
                version=version,
                prompt=prompt,
                recipe=dict(text=prompt, seed=seed, size=size),
            )


def digest(img):
    return sha256(img.convert("RGB").tobytes()).hexdigest()


def read_recipes(output):
    """The visible prompt, saved recipe and relative PNG path must agree."""
    rows = json.loads((output / "recipes.json").read_text(encoding="utf8"))
    if not rows or len(rows) % len(LABELS):
        raise ValueError("Expected one comparison and two edits per subject")
    seen = set()
    for i, row in enumerate(rows):
        base = rows[i - i % len(LABELS)]
        version = i % len(LABELS)
        key = base["group"] + ("-general", "", "-a", "-b")[version]
        if (
            row["id"] != key
            or key in seen
            or not key.replace("-", "").isalnum()
            or row["version"] != version
            or row["group"] != base["group"]
            or row["prompt"] != row["recipe"]["text"]
            or row["recipe"]["size"] != base["recipe"]["size"]
            or row["recipe"]["seed"] != base["recipe"]["seed"]
            or (version == 1 and row["prompt"] != "studio scene of " + base["prompt"])
        ):
            raise ValueError(f"Inconsistent scene recipe for {key}")
        seen.add(key)
    return rows


def render(output, *, size=512, seed=4):
    gallery = output / "scenes"
    gallery.mkdir(parents=True, exist_ok=True)
    index = []
    for row in entries(size, seed):
        print("Drawing", row["id"], flush=True)
        image = plot(**row["recipe"])
        info = image.scene.get("studio_scene")
        if bool(row["version"]) != bool(info):
            raise ValueError(f"{row['id']} used an unexpected renderer")
        if info and row["recipe"] != info["recipe"]:
            raise ValueError(f"{row['id']} did not preserve the recipe")
        row["kind"] = info["kind"] if info else "general"
        row["sha256_rgb"] = digest(image.to_pil())
        image.save(str(gallery / (row["id"] + ".png")))
        index.append(row)
    (output / "recipes.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    (output / "scenes.json").write_text(
        json.dumps([row["group"] for row in index if row["version"] == 1]) + "\n", encoding="utf8"
    )


def verify(output, *, size=None):
    """Recreate the exact pixels using words alone, or compare two ways of opting in."""
    rows = read_recipes(output)
    for row in rows:
        recipe = row["recipe"]
        n = recipe["size"] if size is None else size
        image = plot(row["prompt"], seed=recipe["seed"], size=n)
        if bool(image.scene.get("studio_scene")) != bool(row["version"]):
            raise ValueError(f"Renderer changed for {row['id']}")
        actual = digest(image.to_pil())
        if size is None:
            expected = row["sha256_rgb"]
        else:
            style = "studio" if row["version"] else "pixel"
            text = recipe["text"].removeprefix("studio scene of ")
            expected = digest(plot(text, style=style, seed=recipe["seed"], size=n).to_pil())
        if actual != expected:
            raise ValueError(f"{row['id']} could not be reproduced from the displayed prompt")
        print("Verified", row["id"], flush=True)
    return len(rows)


def webp(source, quality):
    b = BytesIO()
    source.save(b, "WEBP", quality=quality, method=5)
    return "data:image/webp;base64," + b64encode(b.getvalue()).decode("ascii")


def package(output, *, history=None, lab=False):
    """Only the viewer reads artwork. The embedded previews are portable on their own."""
    rows = read_recipes(output)
    groups = []
    for row in rows:
        with Image.open(output / "scenes" / (row["id"] + ".png")) as source:
            if digest(source) != row["sha256_rgb"]:
                raise ValueError(f"Damaged PNG for {row['id']}")
            row["src"] = webp(source.convert("RGB"), 88)
        if row["version"] == 0:
            groups.append([])
        groups[-1].append(row)
    archive = None
    if history:
        with Image.open(history) as source:
            archive = webp(source, 95)
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    data = json.dumps(
        dict(groups=groups, archive=archive), ensure_ascii=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    gallery = template.replace("__SCENES__", data).replace("__FIRST__", rows[1]["src"])
    link = (
        '<a href="Portrait%20Lab.html">Portrait Lab ↗</a>'
        if lab or (output / "Portrait Lab.html").exists()
        else ""
    )
    gallery = gallery.replace("__LAB_LINK__", link)
    if (output / "render.py").is_file():
        gallery = gallery.replace("__RUNNER__", "python3 render.py")
        gallery = gallery.replace("__WHERE__", "From the folder containing this gallery")
    else:
        gallery = gallery.replace("__RUNNER__", "python3 -m pydraw")
        gallery = gallery.replace("__WHERE__", "From the root of the PyDraw checkout")
    (output / "Scene Gallery.html").write_text(gallery, encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("scene-book"))
    parser.add_argument("--size", default=512, type=int)
    parser.add_argument("--seed", default=4, type=int)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--package-only", action="store_true", help="Rebuild only the offline viewer")
    args = parser.parse_args()
    if args.size < 16:
        parser.error("Choose a size of at least 16 pixels.")
    if not args.package_only:
        render(args.output, size=args.size, seed=args.seed)
    package(args.output)
    if args.verify:
        print(verify(args.output), "images replayed.")


if __name__ == "__main__":
    main()
