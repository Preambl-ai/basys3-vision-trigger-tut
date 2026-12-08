"""Bit-bounded classifier arithmetic with a separate Python-integer oracle."""

import numpy as np

from .integer_input import InputFormat, preprocess, statistic_bounds
from .integer_parameters import decode_packet, prove_bounds


def checked_statistics(statistics):
    fmt = InputFormat(**statistics['format'])
    fmt.validate()
    values, status = np.asarray(statistics['values']), np.asarray(statistics['status'])
    if values.ndim != 2 or values.shape[1] != 9 or values.dtype.kind not in 'iu':
        raise ValueError('Nine integer statistics per pulse required')
    if status.shape != (len(values),) or status.dtype.kind not in 'iu' or np.any(status < 0) or np.any(status > 15):
        raise ValueError('Invalid preprocessing status')
    bounds = np.asarray(statistic_bounds(fmt), dtype=np.int64)
    if np.any(values < -bounds) or np.any(values > bounds):
        raise ValueError('Statistics outside supported-range proof')
    if np.any(values[status != 0] != 0) or np.any(values[status == 0, 8] <= 0):
        raise ValueError('Preprocessing validity/charge disagreement')
    return values.astype(np.int64, copy=False), status, fmt


def infer_bounded(statistics, coefficients, coefficient_bits, accumulator_bits=None):
    values, status, fmt = checked_statistics(statistics)
    proof = prove_bounds(coefficients, fmt, coefficient_bits)
    required = proof['required_accumulator_bits']
    bits = required if accumulator_bits is None else accumulator_bits
    if type(bits) is not int or not required <= bits <= 64:
        raise ValueError('Accumulator width is smaller than proof or exceeds 64 bits')
    low, high = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    accumulator = np.zeros(len(values), dtype=np.int64)
    # The supported-range proof bounds each product and every partial sum before
    # NumPy executes them, so int64 wraparound cannot be the overflow detector.
    for index, coefficient in enumerate(coefficients):
        product = values[:, index] * coefficient
        accumulator = accumulator + product
        if np.any(accumulator < low) or np.any(accumulator > high):
            raise ArithmeticError('Accumulator violated its theoretical bound')
    predictions = np.where(accumulator >= 0, 0, 1).astype(np.int8)
    predictions[status != 0] = -1
    return {'predictions': predictions, 'margins': accumulator, 'accumulator_bits': bits, 'bounds': proof}


def infer_unbounded(statistics, coefficients):
    """Scalar Python-big-integer dot product; no fixed-width multiply or sum."""
    values, status, _ = checked_statistics(statistics)
    if len(coefficients) != 9 or any(type(v) is not int for v in coefficients):
        raise ValueError('Nine integer coefficients required')
    margins, predictions = [], []
    for row, flag in zip(values, status):
        margin = sum(int(value) * coefficient for value, coefficient in zip(row, coefficients))
        margins.append(margin)
        predictions.append(-1 if flag else (0 if margin >= 0 else 1))
    return {'margins': margins, 'predictions': predictions}


def infer_from_packet(waveforms, packet, expected_model_digest=None):
    image = decode_packet(packet, expected_model_digest)
    statistics = preprocess(waveforms, InputFormat(**image['format']))
    results = {name: infer_bounded(statistics, bank['coefficients'], image['coefficient_bits'])
               for name, bank in image['banks'].items()}
    return statistics, results, image
