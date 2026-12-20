"""Draw the One Drop still using the Python source of each part as the ink."""

import argparse
import base64
import inspect as inspect
import json
from pathlib import Path

import numpy as np
from PIL import Image

from pydraw.figure.studio import compile_prompt, recipe_code, typeprint
from pydraw.figure.studio.typeprint import (
    CELL,
    PAPER as PAPER,
    PARTS as PARTS,
    compositor as compositor,
    source_stream as source_stream,
    stencil,
)
from .portrait_study import COVER

TEXT = COVER + ", drawn in Python source code"


def portrait(size):
    """The same source exposure and labels as the promptable print."""
    plan = compile_prompt(TEXT, 3)
    g = plan.expose(size)
    photo = plan.develop(g)
    return photo, typeprint.regions(plan.head, g)


def typeset(photo, ids, columns=384):
    return typeprint.typeset(photo, ids, columns, stamp=stencil)


def b64(data):
    return base64.b64encode(data).decode("ascii")


def artwork(folder, print_image):
    """Save the master at full resolution and a filtered overview for small screens."""
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / "one-drop-in-code.png"
    print_image.save(file)
    thumb = print_image.resize((1032, 1032), Image.Resampling.LANCZOS)
    thumb.save(folder / "in-code-preview.webp", quality=94)
    print_image.save(folder / "one-drop-in-code.webp", quality=95, method=5)
    return file


def metadata(labels, functions, offsets, proof):
    """Index the typeset cells in reading order and pick an example of each surface."""
    from scipy.ndimage import distance_transform_edt

    rows, cols = labels.shape
    yy, xx = np.indices(labels.shape)
    brightness = np.array(proof.resize((cols, rows)).convert("L"), np.float32) / 255
    for k, (part, info) in enumerate(functions.items()):
        mask = labels == k
        # At a thin eyebrow a centred selection can land on skin. Use
        # an interior point even on a curved, disconnected feature.
        support = distance_transform_edt(np.pad(mask, 1), sampling=(CELL[1], CELL[0]))[1:-1, 1:-1]
        # Prefer a legible variable name or value to a space, a comment
        # or a character in deep shadow.
        candidates = []
        for line in info["lines"]:
            line = line.strip()
            if line:
                comment = line.startswith(("#", '"' * 3))
                candidates.extend(1 if ch.isalnum() and not comment else 0.14 for ch in line + " ")
        sites = support * (0.18 + brightness)
        sites[mask] *= np.asarray(candidates)[offsets[mask]]
        # Pick the palm and the snake's head before the wrist and tail.
        if part in ("Hand", "Python"):
            x, y = (0.247, 0.713) if part == "Hand" else (0.217, 0.327)
            sites /= 1 + ((xx / cols - x) ** 2 + (yy / rows - y) ** 2) / 0.0021
        i = np.argmax(sites)
        info["at"] = [int(xx.flat[i]), int(yy.flat[i])]
    return dict(
        rows=rows, cols=cols, parts=functions, labels=b64(labels.tobytes()), offsets=b64(offsets.tobytes())
    )


def package(folder, labels, functions, offsets):
    with Image.open(folder / "in-code-preview.webp") as proof:
        data = metadata(labels, functions, offsets, proof)
    data["prompt"] = TEXT
    data["recipe"] = recipe_code(dict(text=TEXT, seed=3, size=CELL[0] * labels.shape[1], style="studio"))
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    page = page.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c"))
    page = page.replace("__PRINT__", b64((folder / "one-drop-in-code.webp").read_bytes()))
    page = page.replace("__THUMB__", b64((folder / "in-code-preview.webp").read_bytes()))
    (folder / "read-the-portrait.html").write_text(page, encoding="utf-8")


def render(folder, columns=480):
    image, labels, functions, offsets = typeprint.plate(compile_prompt(TEXT, 3), columns)
    artwork(folder, image)
    package(folder, labels, functions, offsets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("print"))
    parser.add_argument("--columns", type=int, default=480)
    args = parser.parse_args()
    if not 120 <= args.columns <= 768 or args.columns % 3:
        parser.error("--columns should be a multiple of three between 120 and 768")
    render(args.output, args.columns)
