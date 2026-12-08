"""Adversarial verification across formats, independent of real test recordings."""

import itertools
import zlib

import numpy as np
import pytest

from pulse.folded import float_statistics
from pulse.integer_core import infer_bounded, infer_unbounded
from pulse.integer_input import BASELINE, InputFormat, integer_statistics
from pulse.integer_parameters import CRC, HEADER, RECORD, decode_packet, quantize_bank


@pytest.mark.parametrize('sample_bits,coefficient_bits', list(itertools.product((12,14,16),(8,12,16,20))))
def test_full_supported_codes_match_float_preprocessing_and_big_integer_oracle(sample_bits, coefficient_bits):
    rng = np.random.default_rng(sample_bits * 100 + coefficient_bits)
    fmt = InputFormat(sample_bits, sample_bits - 12)
    low, high = -(1 << (sample_bits - 1)), (1 << (sample_bits - 1)) - 1
    q = rng.integers(low, high, size=(32, 1001), dtype=np.int64)
    q[:, 200:240] = high
    q[0] = 0
    q[1] = 0; q[1, 990] = high
    statistics = integer_statistics(q, fmt)
    floating, valid = float_statistics(q.astype(float) / (1 << fmt.fractional_bits))
    np.testing.assert_array_equal(statistics['status'] == 0, valid)
    np.testing.assert_array_equal(statistics['values'][valid], floating[valid] * BASELINE * (1 << fmt.fractional_bits))
    assert valid.sum() >= 20
    limit = (1 << (coefficient_bits - 1)) - 1
    for coefficients in (rng.integers(-limit, limit + 1, size=9).tolist(), [limit if i % 2 else -limit for i in range(9)]):
        result = infer_bounded(statistics, coefficients, coefficient_bits)
        oracle = infer_unbounded(statistics, coefficients)
        assert result['margins'].tolist() == oracle['margins']
        assert result['predictions'].tolist() == oracle['predictions']
        assert np.max(np.abs(result['margins'])) <= result['bounds']['accumulator_abs_bound']


def test_coefficient_half_ties_follow_the_declared_even_rule():
    coefficients = np.array([127., .5, 1.5, 2.5, -.5, -1.5, -2.5, 0., 0.])
    bank = quantize_bank(coefficients, 8, InputFormat(12, 0))
    assert bank['coefficients'] == [127, 0, 2, 2, 0, -2, -2, 0, 0]


def test_valid_crc_cannot_bypass_accumulator_proof():
    body = b''.join(RECORD.pack(i, *([(1 << 23) - 1] * 9)) for i in range(4))
    payload = HEADER.pack(b'PIQ1', 1, 24, 24, 4, 0, 1001, len(body), bytes(32)) + body
    packet = payload + CRC.pack(zlib.crc32(payload))
    with pytest.raises(ValueError, match='64-bit'):
        decode_packet(packet)
