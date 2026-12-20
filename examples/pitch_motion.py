"""One drop of Python. A short performance by the fictional founder in pitch.py.

Each frame is posed in three dimensions. Python draws the pictures, ffmpeg
only encodes them. Run with python3 -m examples.pitch_motion.
"""

import argparse
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import subprocess
from io import BytesIO
from . import frame_cache

import numpy as np
from pydraw.figure import face
from pydraw.figure.studio import capture, gesture, subject, compile_prompt
from pydraw.figure.studio.field import sstep
from .pitch import prompt, SEED, finish
from .forecast import progress

FPS = 30
SECONDS = 6.4


@dataclass(frozen=True)
class Acting:
    grin: float
    alarm: float
    gaze: float
    blink: float
    wink: float
    thumb: float


@dataclass(frozen=True)
class Frame:
    expression: Acting
    lift: float
    tilt: float
    curl: float
    sweat: float
    projector: tuple


def performance(t):
    """A confident high five, a double take, then a look straight at the investor."""

    def ease(start, end):
        return float(sstep(start, end, t))

    # Lead the lift with the elbow. Let the fingertips catch up and overshoot.
    rise = ease(0.48, 1.205)
    settle = ease(1.205, 1.48)
    lift = rise + 0.034 * (rise - settle)
    tilt = 0.21 * (1 - rise) - 0.026 * (rise - settle)
    curl = 0.97 * (1 - ease(0.831, 1.26))
    # The audience can start counting just before he notices the problem.
    glance = ease(1.48, 1.635) - ease(3.76, 3.91)
    # Jump from the fingertips to the thumb as the seventh light comes on.
    thumb = ease(2.62, 2.74) - ease(3.76, 3.91)
    # On seeing the two extra fingers, his grin collapses. Then he
    # realizes he has beaten the forecast. Switch back via a neutral jaw.
    grin = 1 - ease(2.222, 2.458) + ease(4.28, 4.56)
    alarm = ease(2.494, 2.831) * (1 - ease(4.03, 4.28))
    wink = ease(5.08, 5.198) - ease(5.36, 5.512)
    blink = ease(3.04, 3.13) - ease(3.166, 3.3)
    sweat = ease(2.55, 3.48)
    return Frame(Acting(grin, alarm, glance, blink, wink, thumb), lift, tilt, curl, sweat, progress(t))


def cast(state):
    """Interpolate the face muscles through a brief closed-mouth pose."""
    plan = compile_prompt(prompt(False), SEED)
    person = plan.person
    target = "grin" if state.grin else "shocked"
    spec = face.spec_from_text(target, person.age, person.sex, SEED)
    neutral = face.params("neutral", 1)
    weight = state.grin + state.alarm
    for key, v in spec.p.items():
        if isinstance(v, (int, float)):
            spec.p[key] = neutral[key] + weight * (v - neutral[key])
    spec.p["marks"] = {k: weight * v for k, v in spec.p["marks"].items()}
    person.face_spec = spec
    h = subject(person, plan.pose, SEED, plan.words)
    if h.action.shape == "oval":
        # Start rounding the lips at the same time as the jaw drops.
        h.action.half_width *= (1 - 0.21 * state.alarm) / 0.79
    h.action.closure = state.blink
    h.action.wink = state.wink
    h.aim(
        (
            0.093 - 0.388 * state.gaze + 0.107 * state.thumb,
            0.005 + 0.046 * state.gaze - 0.251 * state.thumb,
        )
    )
    return h


def camera(size, samples):
    """Keep one head in memory while just the arm or sweat is moving."""

    @lru_cache(maxsize=1)
    def expose(state):
        h = cast(state)
        return h, capture(h, size, -0.064, 0.177, samples=samples, cam_x=-0.208)

    @lru_cache(maxsize=1)
    def pose(expression, lift, tilt, curl):
        # A changing projector or bead of sweat can reuse the same hand.
        h, surfaces = expose(expression)
        if not lift:
            return surfaces
        g = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in surfaces.items()}
        gesture.raised(g, h, digits=7, lift=lift, tilt=tilt, curl=curl)
        return g

    def shoot(frame):
        return finish(
            pose(frame.expression, frame.lift, frame.tilt, frame.curl), frame.sweat, frame.projector
        )

    return shoot


def workspace(cache, size, samples=1):
    return frame_cache.directory(
        cache, "pitch", size, samples, ("forecast.py", "pitch.py", "pitch_motion.py")
    )


def frames(directory, size=720, samples=1, start=0, end=None, *, resume=False):
    """Draw a contiguous range. Identical consecutive frames share one encoding."""
    directory = Path(directory)
    directory.mkdir(exist_ok=True, parents=True)
    shoot = camera(size, samples)
    previous = None
    for index in range(start, end if end is not None else round(SECONDS * FPS)):
        path = directory / f"{index:04}.png"
        if resume and frame_cache.complete(path):
            continue
        state = performance(index / FPS)
        if state != previous:
            print(f"Drawing frame {index + 1} at {index / FPS:.2f}s", flush=True)
            buffer = BytesIO()
            shoot(state).save(buffer, format="PNG")
            data = buffer.getvalue()
            previous = state
        frame_cache.save(path, data, resume)


def encode(directory, output, hold=0.0, width=900):
    """Scale once, tag Rec. 709, and hold an optional tail for the kit outro."""
    n = round(FPS * SECONDS)
    directory = Path(directory)
    for i in range(n):
        if not (directory / f"{i:04}.png").is_file():
            raise FileNotFoundError(f"Missing frame {i}")
    vf = (
        f"scale={width}:{width}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
        f"setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration={hold}"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(FPS),
            "-i",
            str(directory / "%04d.png"),
            "-vf",
            vf,
            "-frames:v",
            str(n + round(hold * FPS)),
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "13",
            "-x264-params",
            "colorprim=bt709:transfer=bt709:colormatrix=bt709",
            "-color_range",
            "tv",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=720)
    parser.add_argument("--samples", type=int, choices=(1, 4), default=1)
    parser.add_argument("--output", type=Path, default=Path("seven-fingers.mp4"))
    parser.add_argument("--cache", type=Path, help="Resume completed frames in this directory")
    args = parser.parse_args()
    if args.size < 16 or args.size % 2:
        parser.error("--size must be even and at least 16 for video encoding")
    with workspace(args.cache, args.size, args.samples) as tmp:
        frames(tmp, args.size, args.samples, resume=args.cache is not None)
        encode(tmp, args.output, width=args.size)


if __name__ == "__main__":
    main()
