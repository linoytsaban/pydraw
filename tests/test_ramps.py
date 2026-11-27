"""craft2: material ramps keep each material's hue family and value order through the palette snap."""
import numpy as np
from pydraw import ramps


class _CV:
    part = None
    id_inst = {}
    sky_mask = None


def test_ramps_keep_hue_and_value_order():
    H, W = 40, 60
    A = np.zeros((H, W, 3))
    I = np.zeros((H, W), np.int64)
    # backdrop: a green gradient; object 1: a chestnut coat in 5 bands from dark to light
    for y in range(H):
        A[y, :] = (60 + y, 120 + y * 2, 50 + y // 2)
    coat = [(70, 35, 25), (110, 55, 35), (150, 80, 50), (180, 105, 65), (205, 135, 90)]
    for k, c in enumerate(coat):
        A[10:30, 10 + k * 6:16 + k * 6] = c
        I[10:30, 10 + k * 6:16 + k * 6] = 1
    out = ramps.snap(A, I, _CV(), [], colors=12)
    Z = ramps.to_lab(out[20, [12 + k * 6 for k in range(5)]])
    assert np.all(np.diff(Z[:, 0]) > 0)                      # value order kept
    hue = np.degrees(np.arctan2(Z[:, 2], Z[:, 1]))
    assert np.all((hue > 20) & (hue < 80))                   # stays brown / chestnut (no olive, no pink)
    assert len(np.unique(out.reshape(-1, 3), axis=0)) <= 12
