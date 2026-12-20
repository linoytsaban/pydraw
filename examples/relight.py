"""Move a softbox around a single PyDraw portrait.

Run python3 -m examples.relight to generate the lighting study and the
matching data views. The lamp reads the geometry from one CPU exposure.
"""

import argparse
import base64
import json
from pathlib import Path

from pydraw.figure.studio import compile_prompt
from pydraw.figure.studio.lighting import TurnLight, PROBES, shadow as shadow
from . import studio_lab


ANGLES = tuple(range(-84, 85, 6))
BASE = studio_lab.prompt(24, -22, "slight smile")


def prompt(view):
    """Describe the light or the surface that is shown in an offline frame."""
    if view in PROBES:
        return f"{BASE}, {view} pass"
    if not view:
        return f"{BASE}, centered softbox"
    side = "left" if view < 0 else "right"
    return f"{BASE}, softbox {abs(view)} degrees from the {side}"


def study(size=600, samples=4):
    plan = compile_prompt(BASE, studio_lab.SEED)
    return TurnLight(plan.head, plan.expose(size, samples))


def package(folder, size=600, samples=4):
    """Embed only the completed exposures, so the controls also work offline."""
    names = (*PROBES, *(f"light-{angle}" for angle in ANGLES))
    images = {
        name: base64.b64encode((folder / (name + ".webp")).read_bytes()).decode("ascii") for name in names
    }
    source = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    page = source.replace("__LIGHTS__", json.dumps(images, separators=(",", ":")))
    settings = dict(
        prompts=dict(zip(names, map(prompt, (*PROBES, *ANGLES)))),
        seed=studio_lab.SEED,
        style=studio_lab.style(samples),
        size=size,
    )
    page = page.replace("__SETTINGS__", json.dumps(settings, separators=(",", ":")))
    (folder / "light-table.html").write_text(page, encoding="utf-8")


def render(output, size=600, samples=4):
    folder = Path(output)
    folder.mkdir(exist_ok=True, parents=True)
    light = study(size, samples)
    for name in PROBES:
        light.probe(name).save(folder / (name + ".webp"), quality=94, method=5)
    for angle in ANGLES:
        print("Light", angle, flush=True)
        light.expose(angle).save(folder / f"light-{angle}.webp", quality=94, method=5)

    package(folder, size, samples)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("lighting"))
    p.add_argument("--size", type=int, default=600)
    p.add_argument("--samples", type=int, choices=(1, 4), default=4)
    args = p.parse_args()
    render(args.output, args.size, args.samples)
