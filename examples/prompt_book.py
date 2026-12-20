"""Build a self-contained prompt book with the public text-to-image API.

Run python3 -m examples.prompt_book --output portraits --anatomy. The
optional --previous folder is used only for comparisons after rendering.
The renderer never reads old pictures or the book.
"""

import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import re

from PIL import Image
from pydraw import plot
from pydraw.figure.studio import compile_prompt
from . import frame_cache
from .pitch import prompt as pitch_prompt


# Each example is just an identifier, a caption, a seed and a sentence.
SITTINGS = (
    (
        "arch",
        "One raised brow",
        4,
        (
            "studio portrait of a 27 year old woman with long dark curls, medium skin, freckles, brown eyes"
            " and a black turtleneck, tight crop, crooked smile and one raised eyebrow, looking at the "
            "camera, facing 18 degrees left, window light from the right"
        ),
    ),
    (
        "amber",
        "Amber eyes",
        57,
        (
            "studio portrait of a 42 year old man with dark skin, short hair, thick brows, stubble and "
            "amber eyes, looking at the camera, facing 25 degrees right, chin down 5 degrees, wearing a "
            "dark sweater, soft window light from the left, tight crop"
        ),
    ),
    (
        "copper",
        "Copper and silver",
        18,
        (
            "studio close-up portrait of a young woman, porcelain skin, copper hair in a bun, freckles, "
            "looking down, tight crop, facing 18 degrees left, silver teardrop earrings, window light from "
            "the right"
        ),
    ),
    (
        "freckles",
        "A beauty mark",
        77,
        (
            "studio portrait of a 32 year old woman, dark skin, a short curly bob, amber eyes, wide nose, "
            "full lips, dimples and a beauty mark on her cheek, smiling, looking at the camera, window "
            "light from the left, wearing a white shirt, tight crop"
        ),
    ),
    (
        "grain",
        "Black and white",
        19,
        (
            "studio portrait of a man with warm brown skin, dark brown eyes, short curls and stubble, a "
            "crooked smile and a single raised eyebrow, facing 15 degrees left, black and white, light from"
            " the left, looking at the camera, tight crop"
        ),
    ),
    (
        "wires",
        "Gold hoops",
        42,
        (
            "studio close-up portrait of a woman with dark brown eyes, dark skin, black hair tied in a bun,"
            " full lips, a black sweater, large gold hoop earrings, facing 20 degrees left, window light "
            "from the right, looking at the camera, a slight smile"
        ),
    ),
    (
        "plaits",
        "Two braids",
        4,
        (
            "studio portrait of a woman with fair skin, two copper braids, freckles, brown eyes, smile, "
            "facing straight ahead, a cream sweater, window light from the right"
        ),
    ),
    (
        "gap",
        "A gap in the grin",
        11,
        (
            "studio portrait of a man with light brown skin, dark wavy hair, thick eyebrows, stubble, a "
            "cleft chin, dimples, gap-toothed grin, looking at the camera, facing 16 degrees right, light "
            "from the left, charcoal backdrop, tight crop"
        ),
    ),
    (
        "silver",
        "Silver bob",
        74,
        (
            "studio portrait of a 62 year old woman wearing round gold glasses, a short silver bob with a "
            "side part, dark eyes, medium skin, a warm smile and a red turtleneck, looking at the camera, "
            "facing 26 degrees left, window light from the right"
        ),
    ),
    (
        "laughing",
        "Laughing eyes",
        12,
        (
            "studio portrait of a 62 year old man, dark skin, deep set brown eyes, short silver hair, "
            "salt-and-pepper beard and round glasses, laughing, warm window light from the right, facing 17"
            " degrees left"
        ),
    ),
    ("pitch", "Investor Q&A", 4, pitch_prompt(True)),
    ("drop", "One drop of Python", 3, ("studio portrait of Elizabeth Holmes, one drop of Python")),
)

# The same seed and camera across each set of twelve word changes.
SITTERS = (
    (
        "curls",
        "Curls",
        4,
        "studio portrait of a 27 year old woman with dark brown curls, freckles, "
        "warm brown eyes, medium skin, a black turtleneck, facing 15 degrees left",
    ),
    (
        "stubble",
        "Stubble",
        11,
        "studio portrait of a 35 year old man with short dark hair, hazel eyes, "
        "olive skin, stubble and a navy jacket, facing 15 degrees right",
    ),
)
HOLD = "tight crop, chin level, head upright, looking at the camera"
EXPRESSIONS = (
    ("Rest", "a neutral expression"),
    ("Smirk", "a crooked smile and one raised eyebrow"),
    ("Grin", "a gap-toothed grin and dimples"),
    ("Eyes closed", "eyes closed, slight smile"),
)
LIGHTS = (
    ("Daylight", "window light from the right"),
    ("Noir", "black and white, light from the left"),
    ("Oil", "oil painting, light from the right"),
)

# Use the original style argument here so the previous release can run
# these unmodified prompts even if it predates the Studio text cue.
BENCHMARKS = (
    (
        "study-00",
        "Hazel eyes",
        7,
        ("close-up portrait of a woman with long dark brown hair and hazel eyes, facing the camera"),
    ),
    (
        "study-05",
        "A strong jaw",
        71,
        (
            "close-up portrait of a young man with green eyes, short brown hair and a strong jaw, facing "
            "the camera"
        ),
    ),
    ("study-09", "One drop", 3, ("portrait of Elizabeth Holmes holding one drop of Python")),
    (
        "study-04",
        "A loose bun",
        8,
        (
            "close-up portrait of a 45 year old woman with brown skin, full lips, black hair in a bun and "
            "brown eyes, looking at the camera"
        ),
    ),
    (
        "study-02",
        "Bangs",
        11,
        (
            "close-up portrait of a woman with a choppy black bob, brown eyes and bangs, three-quarter "
            "view, slight smile"
        ),
    ),
    (
        "study-03",
        "Profile",
        23,
        (
            "close-up portrait of a 68 year old man with short grey hair, a strong nose and blue eyes, in "
            "profile facing right"
        ),
    ),
    (
        "study-08",
        "Side glance",
        5,
        ("portrait of a 28 year old man with dark hair and stubble, looking to the right"),
    ),
    (
        "study-13",
        "Stubble",
        91,
        (
            "close-up portrait of a 40 year old bald man with brown skin, wide nose, deep-set eyes and "
            "stubble facing the camera"
        ),
    ),
)


def typed_prompt(text, style):
    """Put the renderer and sampling into the sentence for Copy prompt.

    Keep the unmodified recipe for the Python call, especially when the
    earlier release used a style selector instead of a word cue.
    """
    if style not in ("studio", "studio-hq"):
        raise ValueError(f"Expected a studio preset, got {style!r}")
    return style + " " + re.sub(r"^studio(?:[ -]hq)?\s+", "", text, flags=re.I)


def entries(*, draft=False):
    def job(key, title, group, seed, text, size, **extra):
        recipe = dict(
            text=text, seed=seed, size=124 if draft else size, style="studio" if draft else "studio-hq"
        )
        return dict(id=key, title=title, group=group, recipe=recipe, **extra)

    for key, title, seed, text in SITTINGS:
        yield job(key, title, "portraits", seed, text, 640)
    for subject, (expression, words), (light, look) in product(SITTERS, EXPRESSIONS, LIGHTS):
        key, name, seed, who = subject
        frame = f"{key}-{expression.lower().replace(' ', '-')}-{light.lower()}"
        text = ", ".join((who, HOLD, words, look))
        yield job(
            frame, name, "edits", seed, text, 480, expression=expression, light=light, words=words, look=look
        )
    for key, title, seed, text in BENCHMARKS:
        yield job(key, title, "versions", seed, text, 455)


def render(folder, draft=False):
    """One independent text-to-image call per exhibit. No external inputs."""
    items = list(entries(draft=draft))
    for i, item in enumerate(items, 1):
        path = folder / (item["id"] + ".png")
        if frame_cache.complete(path):
            continue
        print(f"{i}/{len(items)}", item["id"], flush=True)
        image = plot(**item["recipe"])
        info = image.scene.get("studio")
        if not info or info["recipe"] != item["recipe"]:
            raise ValueError(f"Prompt didn't round trip for {path.name}")
        frame_cache.save(path, image.to_png(), True)


def digest(png):
    """Hash the actual RGB pixels, independently of PNG compression."""
    with Image.open(BytesIO(png)) as picture:
        return sha256(picture.convert("RGB").tobytes()).hexdigest()


def package(folder, output, *, previous=None, draft=False, studies=()):
    """Make the viewer from finished outputs only. No render happens in HTML."""
    directory = output / "portraits"
    directory.mkdir(exist_ok=True, parents=True)
    records = []
    pictures = {}
    previous_jobs = {}
    if previous is not None:
        index = json.loads((previous / "recipes.json").read_text(encoding="utf-8"))
        previous_jobs = {job["id"]: job for job in index}
    for item in entries(draft=draft):
        key = item["id"]
        frame = folder / (key + ".png")
        if not frame_cache.complete(frame):
            raise ValueError(f"Unfinished exhibit {key}")
        data = frame.read_bytes()
        (directory / frame.name).write_bytes(data)
        item["sha256_rgb"] = digest(data)
        pictures[key] = b64encode(data).decode("ascii")
        recipe = item["recipe"]
        plan = compile_prompt(recipe["text"], recipe["seed"])
        item["mode"] = plan.mode
        item["prompt"] = typed_prompt(recipe["text"], recipe["style"])
        if plan.named:
            item["expanded_prompt"] = plan.words
            item["expanded_text"] = typed_prompt(plan.words, recipe["style"])
        if item["group"] == "versions" and previous is not None:
            old = previous_jobs[key]
            if old["recipe"] != recipe:
                raise ValueError(f"Earlier version used a different input for {key}")
            before = (previous / "portraits" / frame.name).read_bytes()
            if digest(before) != old["sha256_rgb"]:
                raise ValueError(f"Earlier version has a damaged picture for {key}")
            item["previous_sha256_rgb"] = old["sha256_rgb"]
            pictures[key + "-earlier"] = b64encode(before).decode("ascii")
        records.append(item)
    for item in studies:
        key = item["id"]
        data = (output / "anatomy" / (key + ".png")).read_bytes()
        if key in pictures or digest(data) != item["sha256_rgb"]:
            raise ValueError(f"Duplicate or damaged anatomy study {key}")
        pictures[key] = b64encode(data).decode("ascii")
        records.append(item)
    (output / "recipes.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    payload = json.dumps(dict(records=records, pictures=pictures), separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    (output / "index.html").write_text(template.replace("__BOOK__", payload), encoding="utf-8")


def verify(output, *, size=None):
    """Prove the plain-text path, with no style selector and no viewer cache.

    At full resolution the reference is the published image digest. A
    small proof uses the same Python call at the reduced size instead.
    """
    records = json.loads((output / "recipes.json").read_text(encoding="utf8"))
    total = 0
    for item in records:
        recipe = item["recipe"]
        expected = item["sha256_rgb"]
        if size is not None:
            recipe = dict(recipe, size=size)
            expected = digest(plot(**recipe).to_png())
        for field in ("prompt", "expanded_text"):
            if field not in item and field == "expanded_text":
                continue
            text = item[field]
            image = plot(text, size=recipe["size"], seed=recipe["seed"])
            if digest(image.to_png()) != expected or "studio" not in image.scene:
                raise ValueError(f"{item['id']} differs when using only the words {text!r}")
            total += 1
            print("Verified", item["id"], field, flush=True)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("prompt-book"))
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--previous", type=Path, help="Another book rendered with the same benchmark prompts")
    parser.add_argument("--draft", action="store_true", help="Small proof at one sample per pixel")
    parser.add_argument(
        "--anatomy", action="store_true", help="Include 24 portraits that change one phrase at a time"
    )
    parser.add_argument(
        "--verify", action="store_true", help="Render every copied prompt again without a style selector"
    )
    args = parser.parse_args()
    size, samples = (124, 1) if args.draft else (640, 4)
    with frame_cache.directory(args.cache, "book", size, samples, ("prompt_book.py", "pitch.py")) as tmp:
        render(tmp, draft=args.draft)
        studies = ()
        if args.anatomy:
            from . import anatomy

            studies = anatomy.make(args.output, size=192 if args.draft else 352, hq=not args.draft)
        package(tmp, args.output, previous=args.previous, draft=args.draft, studies=studies)
    if args.verify:
        print(verify(args.output), "plain prompts matched the book")


if __name__ == "__main__":
    main()
