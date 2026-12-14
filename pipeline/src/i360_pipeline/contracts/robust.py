"""Robust z-score for spike detection (TEORI.md DE-5, H-11).

    z_i = 0.6745 * (x_i - median(x)) / MAD,    MAD = median(|x_i - median(x)|)

0.6745 is the 75th percentile of the standard normal, so MAD / 0.6745 estimates sigma for normal
data and a threshold of 5 means "5 sigma", while outliers barely move the median and the MAD.

When MAD is 0 (more than half the values equal the median, common for prices that rarely change),
the formula is undefined. Then the mean absolute deviation is used instead, scaled by
sqrt(pi/2) ~= 1.2533 so it also estimates sigma for normal data (Iglewicz & Hoaglin's modified
z-score, with the fallback used by IBM SPSS). If that is 0 too, every value equals the median.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

MAD_SCALE = 0.6745
MEAN_AD_SCALE = math.sqrt(math.pi / 2)  # 1.2533...
DEFAULT_THRESHOLD = 5.0
DEFAULT_WINDOW = 60  # TEORI.md DE-5: a 30-90 day window

FloatArray = NDArray[np.float64]


def robust_sigma(x: FloatArray) -> tuple[float, float]:
    """Median of `x` and a robust estimate of its standard deviation (0 if all values are equal)."""
    median = float(np.median(x))
    abs_dev = np.abs(x - median)
    mad = float(np.median(abs_dev))
    if mad > 0:
        return median, mad / MAD_SCALE
    mean_ad = float(np.mean(abs_dev))
    return median, MEAN_AD_SCALE * mean_ad


def robust_zscore(x: Sequence[float] | FloatArray) -> FloatArray:
    """Robust z-score of every element of `x` relative to the median of `x`."""
    values = np.asarray(x, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("x must be a non-empty 1-D sequence")
    if not np.isfinite(values).all():
        raise ValueError("x must not contain NaN or infinity")
    median, sigma = robust_sigma(values)
    if sigma == 0:
        return np.zeros_like(values)
    return (values - median) / sigma


def spike_flags(
    prices: Sequence[float] | FloatArray,
    *,
    window: int = DEFAULT_WINDOW,
    threshold: float = DEFAULT_THRESHOLD,
) -> NDArray[np.bool_]:
    """Flag day-over-day log changes that are robust outliers against the previous `window` changes.

    Element i of the result says whether the move from prices[i-1] to prices[i] is a spike. The
    first `window + 1` elements are never flagged (not enough history). The move being tested is
    not part of its own reference window, so a spike cannot hide itself. After a window of
    identical moves (sigma = 0) any different move is flagged.
    """
    p = np.asarray(prices, dtype=np.float64)
    if p.ndim != 1:
        raise ValueError("prices must be 1-D")
    if not np.isfinite(p).all() or (p <= 0).any():
        raise ValueError("prices must be finite and > 0")
    if window < 2:
        raise ValueError("window must be at least 2")

    flags = np.zeros(p.size, dtype=bool)
    changes = np.diff(np.log(p))  # changes[j] is the move into prices[j + 1]
    for j in range(window, changes.size):
        median, sigma = robust_sigma(changes[j - window : j])
        deviation = changes[j] - median
        flags[j + 1] = deviation != 0 if sigma == 0 else abs(deviation) / sigma > threshold
    return flags
