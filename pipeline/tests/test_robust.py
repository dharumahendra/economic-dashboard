"""H-11 robust z-score: correctness tests (TEORI.md DE-5, T-03)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from i360_pipeline.contracts import robust_zscore, spike_flags
from i360_pipeline.contracts.robust import MAD_SCALE, MEAN_AD_SCALE, robust_sigma


def test_hand_computed_example():
    # median = 3, |x - 3| = [2, 1, 0, 1, 97], MAD = 1  ->  z = 0.6745 * (x - 3)
    z = robust_zscore([1, 2, 3, 4, 100])
    assert z == pytest.approx([-1.349, -0.6745, 0.0, 0.6745, 0.6745 * 97])


def test_zero_mad_falls_back_to_mean_absolute_deviation():
    # median = 5, |x - 5| = [0, 0, 0, 0, 4]: MAD = 0, mean AD = 0.8
    z = robust_zscore([5, 5, 5, 5, 9])
    assert z == pytest.approx([0, 0, 0, 0, 4 / (MEAN_AD_SCALE * 0.8)])


def test_constant_input_scores_zero():
    assert robust_zscore([7.0] * 10).tolist() == [0.0] * 10


def test_scale_factors_make_the_estimate_consistent_with_sigma():
    # For normal data MAD / 0.6745 and mean AD * sqrt(pi/2) both estimate sigma.
    rng = np.random.default_rng(0)
    x = rng.normal(loc=10.0, scale=3.0, size=200_000)
    _, sigma = robust_sigma(x)
    mad = np.median(np.abs(x - np.median(x)))
    mean_ad = np.mean(np.abs(x - np.median(x)))
    assert sigma == pytest.approx(3.0, rel=0.01)
    assert mad / MAD_SCALE == pytest.approx(3.0, rel=0.01)
    assert mean_ad * MEAN_AD_SCALE == pytest.approx(3.0, rel=0.01)


def test_outliers_barely_move_the_robust_scale():
    # 1% of huge outliers inflate the standard deviation many times but MAD only slightly.
    rng = np.random.default_rng(1)
    clean = rng.normal(scale=1.0, size=10_000)
    dirty = clean.copy()
    dirty[:100] = 1_000.0
    assert np.std(dirty) > 50 * np.std(clean)
    assert robust_sigma(dirty)[1] == pytest.approx(robust_sigma(clean)[1], rel=0.03)


@pytest.mark.parametrize("bad", [[], [[1.0, 2.0]], [1.0, math.nan], [1.0, math.inf]])
def test_robust_zscore_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        robust_zscore(bad)


def random_walk(n: int, seed: int, vol: float = 0.01) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return 10_000 * np.exp(np.cumsum(rng.normal(scale=vol, size=n)))


def test_synthetic_jump_is_flagged():
    prices = random_walk(400, seed=2)
    prices[300:] *= 1.30  # +30% level shift on day 300 (about 26 sigma of a 1% daily move)

    flags = spike_flags(prices, window=60)

    assert flags[300]
    assert flags.sum() == 1


def test_normal_moves_rarely_raise_an_alarm():
    flags = spike_flags(random_walk(5_000, seed=3), window=60)
    assert flags.mean() < 0.001


def test_first_window_is_never_flagged():
    prices = random_walk(100, seed=4)
    prices[10:] *= 2.0
    assert not spike_flags(prices, window=30)[:31].any()


def test_move_after_a_flat_window_is_flagged():
    prices = np.array([100.0] * 40 + [101.0])
    flags = spike_flags(prices, window=30)
    assert flags[-1]
    assert flags.sum() == 1


@pytest.mark.parametrize("bad", [[1.0, 0.0, 2.0], [1.0, -1.0], [1.0, math.nan]])
def test_spike_flags_rejects_non_positive_prices(bad):
    with pytest.raises(ValueError):
        spike_flags(bad, window=2)
