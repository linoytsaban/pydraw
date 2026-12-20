"""Show one seed twice and change only how the hair bends around its guides."""

from PIL import Image
from pydraw import plot

PROMPT = "portrait of a woman with long {} chestnut hair, freckles, hazel eyes, three-quarter view"


def pair(size=420):
    comparison = Image.new("RGB", (size * 2, size))
    for i, texture in enumerate(("straight", "wavy")):
        image = plot(PROMPT.format(texture), seed=4, size=size, style="studio-hq")
        if image.scene["studio"]["wavy"] != (texture == "wavy"):
            raise ValueError("Expected the hair texture to follow the prompt")
        view = image.to_pil()
        comparison.paste(view, (i * size, 0))
    return comparison, view


if __name__ == "__main__":
    comparison, waves = pair()
    comparison.save("hair-pair.png")
    waves.save("waves.png")
