"""A fictional pitch and its live demo. Both stills are drawn from one seeded actor."""

from pathlib import Path

import numpy as np
from PIL import Image

from pydraw import plot
from pydraw.figure.studio import stage

SEED = 4
CHARACTER = (
    "studio portrait of a 48 year old man with curly brown hair, big eyes, "
    "round gold glasses, medium skin, wearing a black turtleneck"
)


def prompt(reveal):
    text = CHARACTER + (
        ", facing 10 degrees left, chin up 2 degrees, head tilted 2 degrees right, "
        "light from the right, on a conference stage with a droplet logo"
    )
    if reveal:
        return text + ", shocked, sweating, looking at his raised hand, seven fingers, numbered fingertips"
    return text + ", grin, looking at the camera, on the right third"


def portrait(reveal, size=720, samples=4):
    """The two stills use the same public call as any other portrait."""
    style = {1: "studio", 4: "studio-hq"}[samples]
    image = plot(prompt(reveal), size=size, style=style, seed=SEED)
    return Image.fromarray(np.asarray(image.pixels, dtype=np.uint8))


def finish(g, sweat=0.0, projector=()):
    """The movie adds a timed slide on top of the ordinary stage lighting."""
    rgb = stage.light(g, sweat, logo=True)
    if projector:
        from .forecast import illuminate

        illuminate(rgb, g, projector)
    return stage.grade(g, rgb)


def render(folder, size=720, samples=4):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for reveal, name in ((False, "pitch"), (True, "reveal")):
        portrait(reveal, size, samples).save(folder / (name + ".png"))


if __name__ == "__main__":
    render("pitch")
