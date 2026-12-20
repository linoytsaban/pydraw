"""A two-resolution distance grid for long chains of overlapping cones."""

from scipy.ndimage import map_coordinates
import numpy as np
from .field import F, rcone, smin


class StrandGrid:
    """Procedurally rasterize just the neighbourhood of each lock segment."""

    def __init__(self, locks, step=0.008):
        self.step = step
        segments = [(p[k], p[k + 1], r[k], r[k + 1]) for p, r in locks for k in range(len(p) - 1)]
        points = np.concatenate([p for p, r in locks])
        self.origin = points.min(0) - 0.16
        top = points.max(0) + 0.16
        self.far_step = 0.044
        self.far_origin = np.array([-0.66, -1.36, -0.76], F)
        self.far = self._raster(segments, self.far_origin, np.array([0.66, 0.82, 0.69], F), self.far_step)
        self.near = self._raster(segments, self.origin, top, step, margin=0.085)

    @staticmethod
    def _raster(segments, lo, hi, step, margin=None):
        shape = np.ceil((hi - lo) / step).astype(int) + 1
        grid = np.full(shape, 9.0, F)
        axes = [np.arange(n, dtype=F) * step + q for n, q in zip(shape, lo)]
        block = (slice(None),) * 3
        for p, q, a, b in segments:
            if margin is not None:
                pad = max(a, b) + margin
                start = np.maximum(0, np.floor((np.minimum(p, q) - lo - pad) / step).astype(int))
                end = np.ceil((np.maximum(p, q) - lo + pad) / step).astype(int) + 1
                block = tuple(slice(i, j) for i, j in zip(start, end))
            x, y, z = (axis[s] for axis, s in zip(axes, block))
            d = rcone(x[:, None, None], y[None, :, None], z[None, None, :], p, q, a, b)
            grid[block] = smin(grid[block], d, 0.03)
        return grid

    def __call__(self, x, y, z):
        p = np.stack([x, y, z])
        d = map_coordinates(self.far, (p - self.far_origin[:, None]) / self.far_step, order=1, mode="nearest")
        local = d < 0.049
        if local.any():
            coord = (p[:, local] - self.origin[:, None]) / self.step
            d[local] = map_coordinates(self.near, coord, order=1, mode="nearest")
        return d


class ReliefGrid:
    """The same facial relief sampled once on a head-local plane."""

    def __init__(self, head, step=0.00185):
        self.step = step
        self.left, self.bottom = -0.365, -0.535
        x = self.left + step * np.arange(int((0.367 - self.left) / step) + 1, dtype=F)
        y = self.bottom + step * np.arange(int((0.435 - self.bottom) / step) + 1, dtype=F)
        # Thin strips keep expression evaluation inside CPU cache.
        self.grid = np.vstack([head.relief(*np.meshgrid(x, y[i : i + 32])) for i in range(0, len(y), 32)])

    def __call__(self, x, y):
        return map_coordinates(
            self.grid, [(y - self.bottom) / self.step, (x - self.left) / self.step], order=1, mode="nearest"
        )


def tracing_copy(head):
    from copy import copy

    trace = copy(head)
    trace.grid = StrandGrid(head.locks) if head.locks else None
    trace.relief_grid = ReliefGrid(head)
    return trace


class SceneGrid:
    """A conservative broad phase for long ray steps and distant occlusion.

    Samples are in world space, including the neck and clothing. The grid
    is disposable and belongs to exactly one camera pass. At a surface
    the ray returns to the more precise local fields before classifying.
    """

    def __init__(self, head, step=0.022):
        self.head = head
        self.step = step
        self.lo = np.array([-0.72, -1.24, -0.78], F)
        hi = np.array([0.72, 0.82, 0.78], F)
        dims = np.ceil((hi - self.lo) / step).astype(int) + 1
        self.data = np.empty(dims, F)
        x, y, z = (q + np.arange(n, dtype=F) * step for q, n in zip(self.lo, dims))
        for i in range(0, len(y), 8):
            b = slice(i, i + 8)
            xx, yy, zz = np.meshgrid(x, y[b], z, indexing="ij")
            self.data[:, b, :] = head.sdf(xx.ravel(), yy.ravel(), zz.ravel()).reshape(xx.shape)

    def __call__(self, x, y, z):
        # Beyond the box lateral edges there may still be a shoulder.
        cb = (np.stack((x, y, z)) - self.lo[:, None]) / self.step
        d = map_coordinates(self.data, cb, order=1, mode="constant", cval=9.0)
        far = d >= 8.0
        if far.any():
            d[far] = self.head.sdf(x[far], y[far], z[far])
        return d
