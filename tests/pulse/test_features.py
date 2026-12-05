import numpy as np
import pytest

from pulse.features import FeatureSpec, extract_features, fit_scaling


def test_features_match_hand_computed_charge_and_peak_ratios():
    spec = FeatureSpec(baseline_samples=2, pre_peak=1, end_after_peak=3, tail_starts=(1, 2))
    pulse = np.array([[0, 0, 0, 4, 2, 1, 1, 0, 0, 0]], dtype=float)
    np.testing.assert_allclose(extract_features(pulse, spec), [[.5, .25, .5, .5]])
    np.testing.assert_allclose(extract_features(pulse * 7 + 11, spec), extract_features(pulse, spec))
    assert spec.names == ("tail_1_over_total", "tail_2_over_total", "early_charge_fraction", "peak_over_total")


def test_invalid_waveforms_are_not_removed_or_imputed():
    x = np.zeros((2, 300))
    x[1, -1] = 1
    f = extract_features(x)
    assert f.shape == (2, 8) and np.isnan(f).all()


def test_training_scaling_is_independent_of_other_data():
    training = np.array([[1., 2.], [3., 2.], [np.nan, np.nan]])
    mean, scale = fit_scaling(training)
    np.testing.assert_allclose(mean, [2., 2.])
    np.testing.assert_allclose(scale, [1., 1.])
    other = np.array([[1000., -1000.]])
    standardized = (other - mean) / scale
    np.testing.assert_allclose(standardized, [[998., -1002.]])
    np.testing.assert_allclose(fit_scaling(training)[0], mean)


def test_duplicate_gates_and_no_training_features_fail():
    with pytest.raises(ValueError):
        FeatureSpec(tail_starts=(5, 5)).validate()
    with pytest.raises(ValueError):
        fit_scaling(np.full((2, 8), np.nan))
