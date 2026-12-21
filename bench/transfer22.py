"""Combinatorial smoke test, no learned evaluator. Run from repo root with PYTHONPATH=."""

from pydraw import plot
from PIL import Image
from unittest.mock import patch
import numpy as np
from pathlib import Path
import hashlib
from pydraw.coatings import finish

hosts = [
    "sunflower",
    "poppy",
    "leaf",
    "feather",
    "butterfly",
    "kiwi slice",
    "lemon slice",
    "dahlia",
]
materials = [
    "natural",
    "wet",
    "copper",
    "wooden",
    "iridescent",
    "scaly",
    "velvet",
    "silver",
]
side = 188
grid = Image.new("RGB", (side * len(materials), side * len(hosts)))
checks = set()
with (
    patch("PIL.Image.open", side_effect=AssertionError("Unexpected image read")),
    np.errstate(invalid="raise", divide="raise"),
):
    for i, host in enumerate(hosts):
        for j, material in enumerate(materials):
            text = f"a {material} {host}"
            obj = plot(text, seed=51, size=side, style="macro")
            assert "macro" in obj.scene and finish(material) in obj.trace, text
            assert ("water drops" in obj.trace) == (material == "wet")
            im = obj.to_pil()
            digest = hashlib.sha256(im.tobytes()).digest()
            assert digest not in checks, text
            checks.add(digest)
            grid.paste(im, (side * j, side * i))
Path("out/w22").mkdir(parents=True, exist_ok=True)
grid.save("out/w22/transfer.jpg", quality=95)
print(len(checks), "distinct renders")
