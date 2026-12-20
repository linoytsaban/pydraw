"""Build the offline portrait viewer, or render any single frame.

Run from the checkout root with python3 -m examples.studio_lab.
Pass --linked to open quickly and load each pose from an adjacent folder.
Only the viewer reads the resulting images. Generation needs no input assets.
"""

import argparse
import base64
from itertools import product
import json
from pathlib import Path
from io import BytesIO
from . import frame_cache

import numpy as np
from PIL import Image
from pydraw import plot
from pydraw.figure.studio import compile_prompt, develop

PROMPT = (
    "studio close-up portrait of a woman with long curly dark brown hair, medium skin, "
    "warm brown eyes and freckles, wearing a black turtleneck, light from the right"
)
AGES = (24, 51, 78)
TURNS = (-42, -22, 0, 22, 42)
EXPRESSIONS = ("neutral", "slight smile", "grin", "laughing", "worried", "angry", "surprised", "sad")
LOOKS = ("photo", "golden", "neon", "window", "editorial", "paint", "ink", "cel", "pixel")
SIZE = 480
SAMPLES = 4


SEED = 4
LOOK_WORDS = {
    "photo": "",
    "golden": "golden hour",
    "neon": "neon rain",
    "window": "window blinds",
    "editorial": "press lighting",
    "paint": "oil painting",
    "ink": "pen and ink",
    "cel": "cel shaded",
    "pixel": "pixel art",
}


def prompt(age, turn, expression, look="photo"):
    """Every control is text, including the small tilt of the head."""
    side = "left" if turn < 0 else "right"
    angle = f"facing {abs(turn):g} degrees {side}" if turn else "straight on"
    words = [PROMPT, f"{age} years old", expression, angle, "chin level", "head tilted 2 degrees left"]
    if look != "photo":
        words.append(LOOK_WORDS[look])
    return ", ".join(words)


def style(samples):
    return {1: "studio", 4: "studio-hq"}[samples]


def expose(age, turn, expression, size, samples):
    plan = compile_prompt(prompt(age, turn, expression), SEED)
    return plan.expose(size, samples)


def render(age=24, turn=-22, expression="slight smile", look="neon", size=SIZE, samples=SAMPLES):
    """Render a viewer frame through the ordinary text-to-image entry point."""
    image = plot(prompt(age, turn, expression, look), seed=SEED, size=size, style=style(samples))
    return Image.fromarray(np.asarray(image.pixels, dtype=np.uint8))


def frame_name(age, turn, expression, look):
    return f"{age}_{turn}_{expression.replace(' ', '-')}_{look}.webp"


def write_pose(directory, age, turn, expression, size=SIZE, samples=SAMPLES, *, resume=False):
    """The nine lighting and drawing passes share one expensive ray march."""
    frame = None
    for look in LOOKS:
        path = directory / frame_name(age, turn, expression, look)
        if resume and frame_cache.complete(path):
            continue
        if frame is None:
            frame = expose(age, turn, expression, size, samples)
        # Resolve media and weather from the *same* string the viewer
        # displays. Only the geometry is shared across these nine prompts.
        plan = compile_prompt(prompt(age, turn, expression, look), SEED)
        image = develop(frame, plan.mode, raining=plan.raining)
        buffer = BytesIO()
        image.save(buffer, "WEBP", quality=93, method=5)
        frame_cache.save(path, buffer.getvalue(), resume)


def package(directory, output, size=SIZE, samples=SAMPLES, *, linked=False):
    """Embed all the images or keep one small file per pose for offline use.

    Direct links to neighboring file:// images can navigate away on Save.
    Classic scripts also work without a server and let us use the same data
    URLs as the standalone edition, including exact, byte-for-byte downloads.
    """
    output = Path(output)
    folder = output.with_name(f"lab-poses-{size}-{samples}")
    if linked:
        folder.mkdir(exist_ok=True)
    frames = []
    bundles = []
    opening = 0
    # Group the nine light/medium thumbnails visible at any one time.
    for i, pose in enumerate(product(AGES, TURNS, EXPRESSIONS)):
        images = [
            base64.b64encode((directory / frame_name(*pose, look)).read_bytes()).decode("ascii")
            for look in LOOKS
        ]
        if i == 0 or pose == (24, -22, "slight smile"):
            opening = i
            front = images
        if linked:
            name = f"{i:03}.js"
            path = folder / name
            content = f"loadPortrait({i},{json.dumps(images, separators=(',', ':'))})\n"
            if path.exists() and path.read_text(encoding="utf-8") != content:
                raise FileExistsError(f"{path} differs. Build in an empty output folder.")
            if not path.exists():
                path.write_text(content, encoding="utf-8")
            bundles.append(name)
        else:
            frames.extend(images)
    poster = "data:image/webp;base64," + front[LOOKS.index("neon") if "neon" in LOOKS else 0]
    manifest = dict(
        ages=AGES,
        turns=TURNS,
        expressions=EXPRESSIONS,
        looks=LOOKS,
        size=size,
        samples=samples,
        frames=frames,
        prompts=[prompt(*key) for key in product(AGES, TURNS, EXPRESSIONS, LOOKS)],
        seed=SEED,
        style=style(samples),
        folder=folder.name if linked else "",
        bundles=bundles,
        opening=opening,
        initial=front if linked else [],
    )
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    content = template.replace("__MANIFEST__", json.dumps(manifest, separators=(",", ":")))
    output.write_text(content.replace("__POSTER__", poster), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("portrait-lab.html"))
    parser.add_argument("--size", type=int, default=SIZE)
    parser.add_argument("--samples", type=int, choices=(1, 4), default=SAMPLES)
    parser.add_argument("--cache", type=Path, help="Resume completed poses in this directory")
    parser.add_argument(
        "--linked", action="store_true", help="Load each pose on demand from a sibling folder"
    )
    args = parser.parse_args()
    if args.size < 16:
        parser.error("--size must be at least 16")
    poses = list(product(AGES, TURNS, EXPRESSIONS))
    with frame_cache.directory(args.cache, "lab", args.size, args.samples, ("studio_lab.py",)) as tmp:
        for i, pose in enumerate(poses, 1):
            print(f"{i}/{len(poses)}", *pose, flush=True)
            write_pose(tmp, *pose, args.size, args.samples, resume=args.cache is not None)
        package(tmp, args.output, args.size, args.samples, linked=args.linked)


if __name__ == "__main__":
    main()
