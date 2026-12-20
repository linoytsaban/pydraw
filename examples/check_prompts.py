"""Check the portrait viewers against independent calls to pydraw.plot.

A short run checks every medium. --all checks all 120 exposures, 1,080
portrait prompts and all 33 light-table views. The default uses a small
proof size. Pass --size and --samples to compare at a larger resolution.
"""

import argparse
from itertools import product

import numpy as np

from pydraw import plot
from pydraw.figure.studio import develop
from . import relight, studio_lab as lab
from .prompt_book import typed_prompt


def compare(text, seed, size, samples, expected):
    # Exercise Copy prompt for both one-sample and four-sample proofs.
    style = lab.style(samples)
    words = typed_prompt(text, style)
    recipe = dict(text=words, seed=seed, size=size, style=style)
    image = plot(words, seed=seed, size=size)
    if image.scene.get("studio", {}).get("recipe") != recipe:
        raise AssertionError(f"Prompt did not round trip: {text!r}")
    reference = np.asarray(expected)
    current = np.asarray(image.to_pil())
    if not np.array_equal(reference, current):
        delta = np.abs(reference.astype(np.int16) - current)
        raise AssertionError(f"Max channel difference {delta.max()} for {text!r}")


def verify(size=64, samples=1, exhaustive=False):
    if exhaustive:
        poses = list(product(lab.AGES, lab.TURNS, lab.EXPRESSIONS))
        angles = relight.ANGLES
    else:
        poses = [(24, -22, "slight smile"), (51, 0, "grin"), (78, 42, "worried")]
        angles = (-84, 0, 54)
    for i, pose in enumerate(poses, 1):
        frame = lab.expose(*pose, size, samples)
        for look in lab.LOOKS:
            text = lab.prompt(*pose, look)
            expected = develop(frame, look, raining=look == "neon")
            compare(text, lab.SEED, size, samples, expected)
        if i % 5 == 0 or i == len(poses):
            print(f"{i}/{len(poses)} poses, {len(lab.LOOKS) * i} matches", flush=True)
        del frame
    lamp = relight.study(size, samples)
    for view in (*relight.PROBES, *angles):
        expected = lamp.expose(view) if view in angles else lamp.probe(view)
        compare(relight.prompt(view), lab.SEED, size, samples, expected)
    print(f"{len(relight.PROBES) + len(angles)} light-table matches", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size", type=int, default=64)
    p.add_argument("--samples", type=int, choices=(1, 4), default=1)
    p.add_argument("--all", action="store_true", help="Check all portrait and lighting prompts")
    args = p.parse_args()
    if args.size < 16:
        p.error("The proof must be at least 16 pixels wide.")
    verify(args.size, args.samples, args.all)
