"""Bounded input quantization and exact integer baseline/charge statistics."""

from dataclasses import asdict, dataclass
import math

import numpy as np

NONFINITE = 1
INPUT_RANGE = 2
WINDOW = 4
NONPOSITIVE_CHARGE = 8
SAMPLES = 1001
BASELINE = 128
PRE = 10
END = 180
TAILS = (5, 10, 15, 20, 27, 40)
WINDOW_LENGTHS = tuple(END - t + 1 for t in TAILS) + (PRE + 1, 1, PRE + END + 1)


@dataclass(frozen=True)
class InputFormat:
    sample_bits: int
    fractional_bits: int

    def validate(self):
        if type(self.sample_bits) is not int or type(self.fractional_bits) is not int:
            raise ValueError("Integer format fields required")
        if not 2 <= self.sample_bits <= 24 or not 0 <= self.fractional_bits <= 30:
            raise ValueError("Unsupported input format")

    @property
    def limit(self):
        self.validate()
        return math.ldexp(1., self.sample_bits - 1 - self.fractional_bits)


def training_range_exponent(waveforms):
    values = np.asarray(waveforms, float)
    finite = values[np.isfinite(values)]
    if not finite.size or np.max(np.abs(finite)) == 0:
        raise ValueError("Nonzero finite training values required to derive range")
    required = 2 * float(np.max(np.abs(finite)))
    exponent = math.ceil(math.log2(required))
    while math.ldexp(1., exponent) < required:
        exponent += 1
    return int(exponent)


def statistic_bounds(fmt):
    fmt.validate()
    corrected_sample_bound = BASELINE * ((1 << fmt.sample_bits) - 1)
    return [corrected_sample_bound * length for length in WINDOW_LENGTHS]


def quantize_inputs(waveforms, fmt):
    fmt.validate()
    x = np.asarray(waveforms, float)
    if x.ndim != 2 or x.shape[1] != SAMPLES:
        raise ValueError("Expected 1001 samples per waveform")
    finite = np.isfinite(x)
    in_range = finite & (x >= -fmt.limit) & (x < fmt.limit)
    low, high = -(1 << (fmt.sample_bits - 1)), (1 << (fmt.sample_bits - 1)) - 1
    rounded = np.rint(np.where(in_range, x, 0.) * math.ldexp(1., fmt.fractional_bits))
    representable = (rounded >= low) & (rounded <= high)
    status = np.zeros(len(x), np.uint8)
    status[~finite.all(axis=1)] |= NONFINITE
    status[~in_range.all(axis=1) | ~representable.all(axis=1)] |= INPUT_RANGE
    # Clipping only keeps rejected rows safe internally. Their status cannot clear.
    codes = np.clip(rounded, low, high).astype(np.int64)
    return codes, status


def integer_statistics(codes, fmt, input_status=None):
    fmt.validate()
    q = np.asarray(codes)
    if q.ndim != 2 or q.shape[1] != SAMPLES or q.dtype.kind not in "iu":
        raise ValueError("Expected integer-code waveform rows")
    low, high = -(1 << (fmt.sample_bits - 1)), (1 << (fmt.sample_bits - 1)) - 1
    if np.any(q < low) or np.any(q > high):
        raise ValueError("Codes exceed the declared input width")
    q = q.astype(np.int64, copy=False)
    status = np.zeros(len(q), np.uint8)
    if input_status is not None:
        raw_status = np.asarray(input_status)
        if raw_status.shape != (len(q),) or raw_status.dtype.kind not in "iu" or np.any(raw_status < 0) or np.any(raw_status > 3):
            raise ValueError("Invalid quantizer status")
        status = raw_status.astype(np.uint8, copy=True)
    peaks = np.argmax(q, axis=1)
    rows = np.arange(len(q))
    baseline_sum = q[:, :BASELINE].sum(axis=1, dtype=np.int64)
    prefix = np.pad(np.cumsum(q, axis=1, dtype=np.int64), ((0, 0), (1, 0)))
    start, end = peaks - PRE, peaks + END + 1
    status[(start < BASELINE) | (end > SAMPLES)] |= WINDOW

    def charge(a, b):
        raw_sum = prefix[rows, np.clip(b, 0, SAMPLES)] - prefix[rows, np.clip(a, 0, SAMPLES)]
        return BASELINE * raw_sum - (b - a) * baseline_sum

    tails = [charge(peaks + tail, end) for tail in TAILS]
    early = charge(start, peaks + 1)
    height = BASELINE * q[rows, peaks] - baseline_sum
    total = charge(start, end)
    status[total <= 0] |= NONPOSITIVE_CHARGE
    values = np.column_stack([*tails, early, height, total])
    values[status != 0] = 0
    bounds = np.asarray(statistic_bounds(fmt), dtype=np.int64)
    if np.any(np.abs(values) > bounds):
        raise ArithmeticError("Preprocessing exceeded its supported-range proof")
    return {"values": values, "status": status, "peaks": peaks, "format": asdict(fmt)}


def preprocess(waveforms, fmt):
    codes, status = quantize_inputs(waveforms, fmt)
    return integer_statistics(codes, fmt, status)
