"""Package the local PyDraw performance with Hugging Face's Space Demo Kit.

Requires an existing space-demo-kit checkout with its usual dependencies.
The renderer takes captures of its own offscreen template only. It never
opens the Space, reads an existing browser profile, or captures a desktop.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import pitch_motion

NAME = "one-drop"
# The official i2v timeline at 58456e3 starts its live CTA 1.1s before
# playback ends and finishes 0.5s after playback. Allow a 0.2s margin.
TRIM = 1.8
PROMPT = "“One drop of Python can draw any face.” “Great. Hold up five fingers.”"


def manifest(source, clip, likes=7):
    """The opening still is the first frame of one local procedural performance."""
    return dict(
        name=NAME,
        template="i2v",
        space=dict(id="HuggingFaceSwarms/pydraw", emoji="🤗", likes=likes, hardware="local CPU"),
        input_image=str((source / "0000.png").resolve()),
        prompt=PROMPT,
        prompt_label="Investor Q&A",
        input_label="The founder",
        output_label="The demo",
        button="Run demo",
        video=str(clip.resolve()),
        meta="Local Studio preview · seed 4",
    )


def stage_kit(kit, work):
    """Keep the kit's output cache and the supplied checkout completely separate."""
    shutil.copyfile(kit / "render.py", work / "render.py")
    for name in ("templates", "themes", "fonts", "assets"):
        if (kit / name).is_dir():
            shutil.copytree(kit / name, work / name)


# The optional second launch flag is useful on macOS hosts which disallow
# the multi-process renderer. Apply it only in the new Python process.
LAUNCH = """
import runpy,sys
from playwright.sync_api import BrowserType
launch = BrowserType.launch
single = sys.argv.pop() == "single"

def offscreen(self, *args, **kw):
    kw['headless'] = True
    if single:
        kw['args'] = [*kw.get('args',[]), '--single-process']
    return launch(self, *args, **kw)

BrowserType.launch = offscreen
sys.argv[0] = "render.py"
runpy.run_path("render.py", run_name="__main__")
"""


def finish(shots, output):
    """Keep the full gag and omit the template's invitation to a live feature."""
    count = len(list(shots.glob("*.jpg"))) - round(pitch_motion.FPS * TRIM)
    if count <= 0:
        raise RuntimeError("Space Demo Kit did not render the expected frames")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(pitch_motion.FPS),
            "-i",
            str(shots / "%05d.jpg"),
            "-frames:v",
            str(count),
            "-vf",
            "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "15",
            "-x264-params",
            "colorprim=bt709:transfer=bt709:colormatrix=bt709",
            "-bsf:v",
            "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
            "-color_range",
            "tv",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )


def render(source, kit, output, *, single=False, likes=7):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        stage_kit(kit, work)
        clip = work / "seven-fingers.mp4"
        pitch_motion.encode(source, clip, hold=TRIM)
        job = work / "demo.json"
        job.write_text(json.dumps(manifest(source, clip, likes)), encoding="utf-8")
        env = os.environ.copy()
        env.pop("PWDEBUG", None)
        subprocess.run(
            [sys.executable, "-u", "-c", LAUNCH, str(job), "single" if single else "default"],
            cwd=work,
            env=env,
            check=True,
        )
        finish(work / "out" / NAME / "shots", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=Path.home() / "space-demo-kit")
    parser.add_argument("--output", type=Path, default=Path("above-forecast.mp4"))
    parser.add_argument("--size", type=int, default=900)
    parser.add_argument("--single-process", action="store_true")
    parser.add_argument(
        "--likes", type=int, default=7, help="Like count shown in the demo, captured at production time"
    )
    parser.add_argument("--cache", type=Path, help="Reuse the performance from examples.pitch_motion")
    args = parser.parse_args()
    if args.size < 512:
        parser.error("--size must be at least 512 for the demo template")
    if not (args.kit / "render.py").is_file():
        parser.error("Pass --kit with the path to a local huggingface/space-demo-kit checkout")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            parser.error(f"{tool} is required for the video examples")
    with pitch_motion.workspace(args.cache, args.size) as tmp:
        pitch_motion.frames(tmp, args.size, resume=args.cache is not None)
        render(tmp, args.kit, args.output, single=args.single_process, likes=args.likes)


if __name__ == "__main__":
    main()
