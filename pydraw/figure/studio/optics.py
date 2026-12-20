"""Separable Gaussian blur for the lens and bloom in linear colour.

The discrete cosine transform diagonalizes an even convolution with
half-sample reflection at the ends. This is the same boundary convention
and discrete, truncated kernel as scipy.ndimage.gaussian_filter. Large
softboxes can span hundreds of pixels at print resolution.
"""

from functools import lru_cache

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.fft import dct, idct, rfft


@lru_cache(maxsize=48)
def response(n, sigma):
    """Eigenvalues of the reflected 1-D blur at the n cosine frequencies."""
    radius = int(4.0 * sigma + 0.5)
    offset = np.arange(-radius, radius + 1)
    weights = np.exp(-0.5 / (sigma * sigma) * offset**2)
    weights /= weights.sum()
    # Fold coefficients even if the kernel wraps a very short image.
    kernel = np.bincount(offset % (2 * n), weights, minlength=2 * n)
    return rfft(kernel).real[:n]


def blur(img, sigma):
    """Spatial filtering wins at small radii. Never mix colour channels."""
    if sigma < 9.0:
        return gaussian_filter(img, (sigma, sigma) + (0,) * (img.ndim - 2))
    for axis in range(2):
        shape = [1] * img.ndim
        shape[axis] = -1
        spectrum = dct(img.astype(np.float64, copy=False), axis=axis)
        spectrum *= response(img.shape[axis], sigma).reshape(shape)
        # As in ndimage, round back to the input dtype after each axis.
        img = idct(spectrum, axis=axis, overwrite_x=True).astype(img.dtype, copy=False)
    return img
