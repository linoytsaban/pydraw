"""Nine ways to render on the CPU. Run from the root with python3 -m examples.studio."""

from PIL import Image
from pydraw import plot

# Seed, expected medium and the exact text that selects it.
PROMPTS = [
    (
        4,
        "neon",
        "close-up portrait of a woman with long dark curls, brown eyes and freckles facing left, neon rain, light from the right",
    ),
    (
        7,
        "photo",
        "close-up portrait of a grinning elderly man with dark skin, short silver hair, white beard and round gold glasses facing the camera, teal sweater",
    ),
    (
        12,
        "golden",
        "close-up portrait of a woman with long wavy chestnut hair, freckles, hazel eyes and a slight smile, golden hour",
    ),
    (
        6,
        "ink",
        "pen and ink portrait of a 64 year old man with a mustache, a square jaw, short hair and a jacket, in profile facing right",
    ),
    (3, "editorial", "portrait of Elizabeth Holmes holding one drop of Python"),
    (
        9,
        "cel",
        "anime portrait of a young woman with a purple bob, bangs, green eyes, wearing a red sweater, looking left",
    ),
    (
        11,
        "paint",
        "oil painting, close-up portrait of a woman with auburn hair in a bun, blue eyes and red lipstick",
    ),
    (
        14,
        "pixel",
        "pixel art portrait of a man with black curly hair, glasses, dark skin, navy shirt, surprised",
    ),
    (
        5,
        "window",
        "close-up portrait of a woman with long black hair, brown eyes, wearing a dark red turtleneck, window blinds",
    ),
]


def contact(size=352, samples=4):
    sheet = Image.new("RGB", (size * 3, size * 3))
    style = {1: "studio", 4: "studio-hq"}[samples]
    for i, (seed, mode, prompt) in enumerate(PROMPTS):
        img = plot(prompt, seed=seed, size=size, style=style)
        if img.scene.get("studio", {}).get("mode") != mode:
            raise ValueError(f"Unexpected renderer for {prompt!r} — {img.trace[-1]}")
        print(img.trace[-1], flush=True)
        sheet.paste(img.to_pil(), (size * (i % 3), size * (i // 3)))
    return sheet


if __name__ == "__main__":
    contact().save("studio.png")
