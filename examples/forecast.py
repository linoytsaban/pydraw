"""An unreliable live product test, illuminated by the founder's projector.

The g-buffer lets the digits land on fingertips and the surprise sales
forecast wrap across the sweater. Both use PyDraw's existing stroke font.
"""

import numpy as np
from pydraw.figure.studio.stage import count, stencil
from pydraw.figure.studio.field import sstep

# He notices number six. One last count lands on the thumb.
CUES = (1.45, 1.58, 1.71, 1.84, 1.97, 2.27, 2.68)
SALES = 4.49


def progress(t):
    """Quantize only after keyframes have settled, for reuse between changes."""
    return tuple(float(sstep(at, at + 0.103, t)) for at in (*CUES, SALES))


def illuminate(color, g, lights):
    """Apply the counting machine to the 3D materials before lens grading."""
    if not lights or not lights[0]:
        return
    n = g["depth"].shape[0]
    count(color, g, lights[:-1])
    hand = g["hand"]
    if not lights[-1]:
        return
    # The back-up slide is projected directly onto the cloth. The folded
    # collar and chest modulate both the beam path and its brightness.
    rows, cols = np.nonzero((g["mat"] == 3) & ~hand)
    ix = (rows, cols)
    depth = g["depth"][ix]
    nx, ny, nz = g["normal"][ix].T
    x = (cols + 0.5) / n - 0.635
    y = (rows + 0.5) / n - 0.895 - 0.055 * (depth - 4.3)
    y -= 0.014 * (1 - lights[-1])
    amount = stencil(x + 0.199, y, "40", 0.186, 0.102, n, weight=1.21, spacing=1.54)
    amount += stencil(x + 0.053, y, "%", 0.078, 0.084, n, weight=0.865, spacing=1.67)
    caption = stencil(x - 0.104, y + 0.031, "ABOVE", 0.188, 0.039, n, weight=1.04)
    caption += stencil(x - 0.149, y - 0.031, "FORECAST", 0.278, 0.039, n, weight=1.04)
    light = lights[-1] * np.clip(nz - 0.12 * nx + 0.16 * ny, 0, 1)
    # The knit breaks up the highlights.
    light *= 0.96 + 0.068 * np.sin(n * 2.31 * (x - 0.117 * depth))
    color[ix] += (amount * light)[:, None] * [0.091, 1.37, 0.526]
    color[ix] += (caption * light)[:, None] * [0.989, 1.03, 0.889]
