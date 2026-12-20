"""Optional Foley for Above Forecast, synthesized from the light and acting cues."""

import argparse
from pathlib import Path
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

from .forecast import CUES, SALES
from .pitch_motion import FPS, SECONDS
from .space_demo import PROMPT

RATE = 48000
TAU = 2 * np.pi


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


class Desk:
    """A small stereo stage. All times are in seconds and pan runs from -1 to +1."""

    def __init__(self, seconds):
        self.mix = np.zeros((round(seconds * RATE), 2))
        self.rng = np.random.default_rng(1207)

    def put(self, at, wave, gain, pan=0):
        left = round(RATE * at)
        n = min(len(wave), len(self.mix) - left)
        if n < 1 or left < 0:
            return
        angle = (pan + 1) * np.pi / 4
        self.mix[left : left + n] += wave[:n, None] * gain * [np.cos(angle), np.sin(angle)]

    def noise(self, at, length, low, high, gain, pan=0, *, crest=0.5):
        """A filtered gust with separately adjustable attack and release."""
        n = round(length * RATE)
        band = butter(2, (low, high), btype="bandpass", fs=RATE, output="sos")
        wind = sosfilt(band, self.rng.standard_normal(n))
        t = np.arange(n) / n
        window = np.minimum(t / crest, (1 - t) / (1 - crest))
        swell = 0.5 - 0.5 * np.cos(np.pi * window)
        self.put(at, wind * swell / np.std(wind), gain, pan)

    def bell(self, at, note, gain, decay=0.14, pan=0, *, bend=0, metal=0):
        """Strike a damped bar. The extra partials of a coin ring out of tune."""
        t = np.arange(round((decay * 7 + 0.01) * RATE)) / RATE
        # Integrate an exponential approach to the final frequency.
        rate = pitch(note)
        phase = TAU * rate * (t + 0.063 * bend * (1 - np.exp(-t / 0.063)))
        sound = np.sin(phase) + 0.24 * np.sin(2.006 * phase) * np.exp(-t / decay)
        sound += (0.29 + 0.23 * metal) * np.sin((3.955 - 1.39 * metal) * phase) * np.exp(-2.6 * t / decay)
        sound += 0.12 * np.sin(5.43 * phase) * np.exp(-5.5 * t / decay)
        env = (1 - np.exp(-t / 0.0018)) * np.exp(-t / decay)
        self.put(at, sound * env, gain, pan)

    def knock(self, at, note, gain, pan=0):
        self.bell(at, note, gain, 0.016, pan, bend=0.31)
        self.noise(at, 0.019, 840, 4800, gain * 0.18, pan, crest=0.12)

    def wrong(self, at, note, gain, pan, fall):
        """A springy buzz. A decisive start gives way to a dropping pitch."""
        t = np.arange(round(0.61 * RATE)) / RATE
        f = pitch(note) * (1.12 - fall * (1 - np.exp(-t / 0.10))) * (1 + 0.019 * np.sin(35 * t))
        p = TAU * np.cumsum(f) / RATE
        reed = np.sin(p + 0.98 * np.sin(2 * p)) + 0.44 * np.sin(2 * p) + 0.17 * np.sin(4 * p)
        envelope = (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.097)
        self.put(at, reed * envelope, gain, pan)
        self.knock(at, note + 17, gain * 0.36, pan)

    def master(self):
        # A short, quiet room, leaving the two comic pauses almost dry.
        out = self.mix.copy()
        for seconds, amount in (
            (0.019, 0.12),
            (0.033, 0.083),
            (0.052, 0.060),
            (0.089, 0.044),
            (0.132, 0.022),
        ):
            d = round(seconds * RATE)
            out[d:] += amount * self.mix[:-d, ::-1]
        out = sosfilt(butter(2, 58, fs=RATE, btype="highpass", output="sos"), out, axis=0)
        out = np.tanh(out * 2.33)
        # Leave headroom for intersample peaks during AAC encoding.
        out *= 0.76 / max(0.76, float(np.max(np.abs(out))))
        fade = min(len(out), round(RATE * 0.052))
        out[-fade:] *= np.linspace(1, 0, fade)[:, None]
        return out.astype("<f4")


def pitch_deck(desk, start):
    """Follow the kit's eased type-in, shrink, button and progress bar."""
    duration = min(2.8, len(PROMPT) / 62)
    desk.bell(0.037, 50, 0.144, 0.27, -0.12, bend=-0.09)
    desk.bell(0.105, 69, 0.097, 0.21, 0.09)
    desk.bell(0.211, 76, 0.08, 0.18, 0.17)
    # Invert the quadratic timing curve to place individual keystrokes.
    for i in range(0, len(PROMPT), 4):
        ratio = (i + 0.5) / len(PROMPT)
        key = np.sqrt(0.5 * ratio) if ratio < 0.5 else 1 - np.sqrt(0.5 * (1 - ratio))
        at = 0.35 + duration * key
        desk.knock(at, desk.rng.uniform(55, 62), desk.rng.uniform(0.027, 0.057), -0.34 + ratio * 0.48)
    end = 0.35 + duration
    desk.bell(end - 0.015, 69, 0.114, 0.12, -0.16)
    desk.bell(end + 0.108, 71, 0.135, 0.177, 0.16, bend=-0.12)
    desk.noise(start - 2.32, 0.62, 108, 1475, 0.032, -0.22, crest=0.53)
    desk.bell(start - 1.91, 45, 0.073, 0.116, -0.35, bend=0.28)
    desk.knock(start - 1.107, 43, 0.215, -0.42)
    desk.knock(start - 1.054, 66, 0.07, -0.4)
    for i, note in enumerate((57, 62, 66)):
        desk.bell(start - 0.815 + i * 0.214, note, 0.064, 0.07, -0.17 + i * 0.26, bend=-0.19)
    desk.noise(start - 0.24, 0.46, 212, 2300, 0.030, 0.36, crest=0.42)
    desk.bell(start + 0.012, 50, 0.13, 0.168, 0.19, bend=0.14)


def demo(desk, start):
    """The first five notes form an ascending scale. The scanner goes off key."""
    desk.noise(start + 0.59, 0.632, 116, 1530, 0.043, 0.10, crest=0.61)
    desk.noise(start + 0.96, 0.255, 344, 3120, 0.017, -0.06, crest=0.43)
    for n, at in enumerate(CUES):
        beat = start + at + 0.047
        pan = -0.42 + 0.095 * n
        if n < 5:
            note = (74, 76, 78, 81, 86)[n]
            desk.bell(beat, note, 0.198, 0.084, pan, bend=0.027)
            desk.bell(beat, note - 24, 0.093, 0.067, pan)
            desk.knock(beat, 49, 0.052, pan)
        else:
            desk.wrong(beat, 62 if n == 5 else 52, 0.215, pan, 0.27 if n == 5 else 0.57)
    # A single drop of sweat in the uncomfortable silence.
    desk.bell(start + 3.376, 84, 0.135, 0.057, 0.5, bend=-0.78)
    desk.bell(start + 3.377, 60, 0.091, 0.061, 0.47, bend=-0.72)
    # The projector clacks, then a cash drawer and the wink.
    at = start + SALES + 0.042
    desk.knock(at - 0.13, 42, 0.23, 0.07)
    desk.knock(at - 0.073, 75, 0.126, 0.12)
    desk.knock(at - 0.028, 38, 0.29, 0.15)
    desk.noise(at - 0.15, 0.14, 920, 4400, 0.047, 0.18, crest=0.39)
    for i, note in enumerate((50, 57, 66, 74, 81)):
        desk.bell(at + 0.019 * i, note, 0.126 if i < 2 else 0.083, 0.268, 0.09 + 0.078 * i)
    desk.bell(at + 0.059, 86, 0.149, 0.301, 0.26, metal=1)
    desk.bell(at + 0.061, 86.13, 0.053, 0.24, -0.19, metal=0.94)
    for i in range(4):
        desk.knock(at + 0.117 + 0.039 * i, 53 + 5 * i, 0.121 - 0.019 * i, 0.38 - 0.092 * i)
        desk.bell(at + 0.105 + 0.039 * i, (76, 81, 86, 90)[i], 0.065, 0.046, -0.19, metal=1)
    wink = start + 5.165
    desk.bell(wink, 86, 0.126, 0.171, 0.45, bend=-0.043, metal=0.82)
    desk.bell(wink + 0.048, 93, 0.084, 0.203, 0.35, metal=1)


def soundtrack(seconds, start):
    desk = Desk(seconds)
    if start > 0:
        pitch_deck(desk, start)
    demo(desk, start)
    return desk.master()


def score(video, output):
    """Copy the silent picture stream without recompressing it."""
    if video.resolve() == output.resolve():
        raise ValueError("Keep the original silent cut and use a separate output")
    seconds = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=duration",
                "-of",
                "default=nokey=1:noprint_wrappers=1",
                str(video),
            ]
        )
    )
    # The kit holds the last picture for half a second. Its actual duration
    # includes the kit's introduction and frame rounding.
    plain = abs(seconds - SECONDS) < 1 / FPS
    start = 0 if plain else seconds - SECONDS - 0.5
    if not plain and not 4.6 < start < 5.2:
        raise ValueError("Expected the Above Forecast demo or the 6.4 second performance")
    mix = soundtrack(seconds, start)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(video),
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output),
        ],
        input=mix.tobytes(),
        check=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path, nargs="?", default=Path("above-forecast.mp4"))
    p.add_argument("--output", type=Path, default=Path("above-forecast-sound.mp4"))
    options = p.parse_args()
    score(options.video, options.output)
