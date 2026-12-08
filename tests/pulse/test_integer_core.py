import numpy as np
import pytest

from pulse.integer_core import infer_bounded, infer_unbounded
from pulse.integer_input import InputFormat, integer_statistics


def test_bounded_inference_matches_scalar_oracle_and_zero_tie_policy():
    q = np.zeros((2, 1001), dtype=np.int64)
    q[0, 200:204] = [20, 10, 5, 2]
    statistics = integer_statistics(q, InputFormat(12, 0))
    coefficients = [0]*9
    bounded = infer_bounded(statistics, coefficients, 8)
    assert bounded['predictions'].tolist() == [0, -1]
    assert bounded['margins'].tolist() == [0, 0]
    coefficients = [1, -2, 3, -4, 5, -6, 7, -8, -1]
    bounded = infer_bounded(statistics, coefficients, 8)
    oracle = infer_unbounded(statistics, coefficients)
    assert bounded['margins'].tolist() == oracle['margins']
    assert bounded['predictions'].tolist() == oracle['predictions']
    with pytest.raises(ValueError, match='Accumulator width'):
        infer_bounded(statistics, coefficients, 8, bounded['accumulator_bits'] - 1)


def test_malformed_statistics_cannot_bypass_proof_or_rejection():
    q = np.zeros((1, 1001), dtype=np.int64); q[0, 200] = 20
    statistics = integer_statistics(q, InputFormat(12, 0))
    statistics['values'][0, 0] = 1 << 60
    with pytest.raises(ValueError, match='proof'):
        infer_bounded(statistics, [1]*9, 8)
    statistics = integer_statistics(q, InputFormat(12, 0))
    statistics['status'][0] = 1
    with pytest.raises(ValueError, match='validity'):
        infer_bounded(statistics, [1]*9, 8)


def test_big_integer_oracle_does_not_wrap_unsupported_coefficients():
    q = np.zeros((1, 1001), dtype=np.int64); q[0, 200] = 20
    statistics = integer_statistics(q, InputFormat(12, 0))
    coefficients = [1 << 60]*9
    assert infer_unbounded(statistics, coefficients)['margins'][0] > (1 << 63)
    with pytest.raises(ValueError):
        infer_bounded(statistics, coefficients, 24)
