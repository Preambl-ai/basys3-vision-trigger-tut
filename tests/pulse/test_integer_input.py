import numpy as np
import pytest

from pulse.folded import float_statistics
from pulse.integer_input import (BASELINE, INPUT_RANGE, NONFINITE, NONPOSITIVE_CHARGE, WINDOW,
                                 InputFormat, integer_statistics, preprocess, quantize_inputs,
                                 statistic_bounds, training_range_exponent)


def test_exact_mean_subtraction_preserves_fraction_and_charge_ratios():
    q = np.ones((1, 1001), dtype=np.int64)
    q[0, :128] = np.arange(128) % 3
    q[0, 210:214] = [20, 10, 5, 2]
    fmt = InputFormat(12, 0)
    integer = integer_statistics(q, fmt)
    floating, valid = float_statistics(q.astype(float))
    assert valid[0] and integer['status'][0] == 0
    np.testing.assert_allclose(integer['values'], floating * BASELINE, rtol=0, atol=0)


def test_rounding_ties_even_negative_and_positive():
    x = np.zeros((1, 1001))
    x[0, :6] = [.5, 1.5, 2.5, -.5, -1.5, -2.5]
    codes, status = quantize_inputs(x, InputFormat(12, 0))
    np.testing.assert_array_equal(codes[0, :6], [0, 2, 2, 0, -2, -2])
    assert status[0] == 0


def test_invalid_inputs_never_become_valid_after_internal_sanitizing():
    x = np.zeros((3, 1001))
    x[:, 210] = 20
    x[0, 0] = np.nan
    x[1, 0] = 2048
    x[2, 0] = 2047.75  # Within nominal range, but rounds beyond signed 12-bit.
    result = preprocess(x, InputFormat(12, 0))
    assert result['status'][0] & NONFINITE
    assert np.all(result['status'][1:] & INPUT_RANGE)
    assert np.all(result['values'] == 0)


def test_zero_charge_first_peak_tie_and_truncated_window_reject():
    q = np.zeros((3, 1001), dtype=np.int64)
    q[1, 5] = q[1, 210] = 1
    q[2, 990] = 1
    result = integer_statistics(q, InputFormat(12, 0))
    assert result['status'][0] & NONPOSITIVE_CHARGE
    assert result['peaks'][1] == 5 and result['status'][1] & WINDOW
    assert result['status'][2] & WINDOW


def test_range_derivation_uses_training_only_and_code_width_is_enforced():
    assert training_range_exponent(np.array([[-5., 9.]])) == 5  # R=32 >= 2*9.
    with pytest.raises(ValueError):
        integer_statistics(np.full((1, 1001), 2048, dtype=np.int64), InputFormat(12, 0))
    with pytest.raises(ValueError):
        preprocess(np.zeros((1, 20)), InputFormat(12, 0))
    with pytest.raises(ValueError):
        training_range_exponent(np.zeros((1, 1001)))


def test_supported_extremes_stay_inside_proven_numerator_bounds():
    q = np.full((1, 1001), -32768, dtype=np.int64)
    q[:, 200:] = 32767
    result = integer_statistics(q, InputFormat(16, 0))
    assert result['status'][0] == 0
    assert np.all(np.abs(result['values']) <= statistic_bounds(InputFormat(16, 0)))
