"""A contact sheet from 24 ordinary prompts. The seed stays fixed within each row.

Run python3 -m examples.anatomy --output studies. Beside a bundled
pydraw-studio.zip, the same file works as python3 anatomy.py.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

# Each entry has a title, a seed, the unchanged prompt, and four endings.
ROWS = (
    (
        "Gaze",
        4,
        "a young woman with long dark curls, freckles, medium skin, brown eyes, "
        "a black turtleneck, facing the camera, head upright, chin level, "
        "a slight smile, window light from the right",
        ("looking left", "looking at the camera", "looking down to the right", "eyes closed"),
    ),
    (
        "Profile",
        23,
        "a 48 year old man with short grey hair, olive skin, pale blue eyes, "
        "dark stubble, facing 67 degrees right, head upright, chin level, "
        "window light from the left",
        ("a button nose", "a straight nose", "a long aquiline nose", "a broad upturned nose"),
    ),
    (
        "Smile",
        11,
        "a 35 year old man with olive skin, hazel eyes, dark wavy hair, stubble "
        "and a navy jacket, facing 16 degrees right, head upright, chin level, "
        "looking at the camera, light from the left, charcoal backdrop",
        ("lips parted", "a crooked smile", "a gap-toothed grin", "laughing with dimples"),
    ),
    (
        "Skin",
        55,
        "a 29 year old woman with wavy chestnut hair, pale skin, dark brown eyes, "
        "a warm smile, facing 23 degrees left, looking at the camera, window light from the left",
        ("matte skin", "dewy skin", "rosy cheeks", "heavy freckles"),
    ),
    (
        "Hair and beard",
        8,
        "a 45 year old man with brown eyes, a beard, wearing a dark blue sweater, "
        "facing 24 degrees left, looking at the camera, window light from the left",
        (
            "black hair and a brown beard",
            "black hair and a salt-and-pepper beard",
            "silver temples and a brown beard",
            "salt-and-pepper hair and a white beard",
        ),
    ),
    (
        "Light",
        57,
        "a 42 year old man with dark skin, short hair, amber eyes, thick brows, "
        "stubble and a grey sweater, looking at the camera, facing 25 degrees right, "
        "chin down 5 degrees, light from the right",
        ("Rembrandt lighting", "split lighting", "butterfly lighting", "clamshell lighting"),
    ),
)


def prompts(hq=True):
    cue = "studio-hq portrait" if hq else "studio portrait"
    for name, seed, base, endings in ROWS:
        for index, phrase in enumerate(endings):
            key = name.split()[0].lower() + "-" + str(index + 1)
            yield key, name, seed, f"{cue} of {base}, tight crop, {phrase}", phrase


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow before 10.1
        return ImageFont.load_default()


def make(folder, size=352, hq=True):
    """Create the sheet and save each original image alongside its plot recipe."""
    from pydraw import plot

    folder.mkdir(parents=True, exist_ok=True)
    frames = folder / "anatomy"
    frames.mkdir(exist_ok=True)
    spacing, margin = max(4, size // 64), max(14, size // 15)
    width = 2 * margin + 4 * size + 3 * spacing
    title, head, foot = max(70, size // 4), max(34, size // 8), max(41, size // 7)
    line = head + size + foot
    paper = Image.new("RGB", (width, title + line * len(ROWS) + margin), "#141514")
    pen = ImageDraw.Draw(paper)
    big = font(max(22, round(size * 0.083)))
    small = font(max(10, round(size * 0.042)))
    medium = font(max(11, round(size * 0.049)))
    pen.text((margin, title * 0.19), "Change one phrase", fill="#f9f6ee", font=big)
    pen.text(
        (width - margin, title * 0.23), "PyDraw    /    Studio", font=medium, fill="#f6b980", anchor="ra"
    )
    pen.text(
        (margin, title * 0.66),
        "Read across. Only the words below the portraits change within each row.",
        font=small,
        fill="#bdbdb6",
    )
    records = []
    for i, (key, name, seed, text, phrase) in enumerate(prompts(hq)):
        row, col = divmod(i, 4)
        x = margin + col * (size + spacing)
        y = title + row * line
        if col == 0:
            pen.line((margin, y, width - margin, y), fill="#3e403d")
            pen.text(
                (margin, y + head * 0.23), f"{row + 1:02d}    {name.upper()}", font=small, fill="#f6b980"
            )
            pen.text(
                (width - margin, y + head * 0.23), f"Seed {seed}", font=small, fill="#c5c5bd", anchor="ra"
            )
        print(key, text, flush=True)
        image = plot(text, seed=seed, size=size)
        recipe = image.scene["studio"]["recipe"]
        if recipe["text"] != text:
            raise ValueError("Prompt changed before replay")
        picture = image.to_pil()
        image.save(frames / (key + ".png"))
        records.append(
            dict(
                id=key,
                group="anatomy",
                topic=name,
                title=phrase,
                prompt=text,
                mode=image.scene["studio"]["mode"],
                recipe=recipe,
                sha256_rgb=hashlib.sha256(picture.tobytes()).hexdigest(),
            )
        )
        paper.paste(picture, (x, y + head))
        label = medium if pen.textlength(phrase, font=medium) < size - 3 else small
        if pen.textlength(phrase, font=label) > size - 3:
            label = font(
                max(8, int((size - 4) * getattr(label, "size", 11) / pen.textlength(phrase, font=label)))
            )
        pen.text((x, y + head + size + foot * 0.17), phrase, font=label, fill="#f9f6ee")
    (frames / "recipes.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf8")
    paper.save(folder / "anatomy.png")
    return records


if __name__ == "__main__":
    archive = Path(__file__).resolve().with_name("pydraw-studio.zip")
    if archive.is_file():
        sys.path.insert(0, str(archive / "pydraw-studio"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("."))
    parser.add_argument("--size", type=int, default=352)
    parser.add_argument("--fast", action="store_true", help="One sample per pixel")
    args = parser.parse_args()
    if args.size < 192:
        parser.error("The captions need a minimum tile size of 192 pixels.")
    make(args.output, args.size, not args.fast)
