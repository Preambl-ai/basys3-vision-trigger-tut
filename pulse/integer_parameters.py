"""Quantized coefficient banks, supported-range proofs and PIQ1 packet codec."""

import hashlib
import math
import struct
import zlib

import numpy as np

from .folded import BANKS
from .integer_input import InputFormat, SAMPLES, statistic_bounds

HEADER = struct.Struct("<4sBBBBhHI32s")
RECORD = struct.Struct("<B9i")
CRC = struct.Struct("<I")


def coefficient_limit(bits):
    if type(bits) is not int or not 2 <= bits <= 24:
        raise ValueError("Unsupported coefficient width")
    return (1 << (bits - 1)) - 1


def prove_bounds(coefficients, fmt, coefficient_bits):
    coefficient_limit(coefficient_bits)
    if len(coefficients) != 9 or any(type(v) is not int for v in coefficients):
        raise ValueError("Nine integer coefficients required")
    low, high = -(1 << (coefficient_bits - 1)), (1 << (coefficient_bits - 1)) - 1
    if any(not low <= v <= high for v in coefficients):
        raise ValueError("Coefficient outside declared width")
    bounds = statistic_bounds(fmt)
    products = [abs(a) * bound for a, bound in zip(coefficients, bounds)]
    accumulator = sum(products)
    required = max(1, accumulator.bit_length() + 1)
    if required > 64:
        raise ValueError("Supported-range proof exceeds signed 64-bit")
    return {"numerator_abs_bounds": bounds, "product_abs_bounds": products,
            "accumulator_abs_bound": accumulator, "required_accumulator_bits": required,
            "scope": "Conservative bounds for all supported input codes, not observed-data maxima or RTL utilization."}


def quantize_bank(coefficients, coefficient_bits, fmt):
    values = np.asarray(coefficients, float)
    if values.shape != (9,) or not np.isfinite(values).all():
        raise ValueError("Nine finite folded coefficients required")
    limit = coefficient_limit(coefficient_bits)
    largest = float(np.max(np.abs(values)))
    scale = limit / largest if largest else 1.
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Unsupported coefficient scale")
    integers = [int(v) for v in np.rint(values * scale)]
    proof = prove_bounds(integers, fmt, coefficient_bits)
    return {"coefficients": integers, "coefficient_bits": coefficient_bits, "scale": scale,
            "max_absolute_coefficient_error": float(np.max(np.abs(np.asarray(integers) / scale - values))),
            "bounds": proof}


def encode_packet(banks, fmt, coefficient_bits, model_digest):
    fmt.validate()
    coefficient_limit(coefficient_bits)
    if set(banks) != set(BANKS):
        raise ValueError("Exactly four known banks required")
    digest = bytes.fromhex(model_digest)
    if len(digest) != 32:
        raise ValueError("Expected SHA-256 model identity")
    records = []
    for index, name in enumerate(BANKS):
        coefficients = banks[name]["coefficients"]
        prove_bounds(coefficients, fmt, coefficient_bits)
        records.append(RECORD.pack(index, *coefficients))
    body = b"".join(records)
    header = HEADER.pack(b"PIQ1", 1, fmt.sample_bits, coefficient_bits, 4, fmt.fractional_bits, SAMPLES, len(body), digest)
    payload = header + body
    return payload + CRC.pack(zlib.crc32(payload))


def decode_packet(packet, expected_model_digest=None):
    if len(packet) < HEADER.size + CRC.size:
        raise ValueError("Truncated parameter image")
    payload, trailer = packet[:-CRC.size], packet[-CRC.size:]
    if zlib.crc32(payload) != CRC.unpack(trailer)[0]:
        raise ValueError("Parameter CRC mismatch")
    magic, version, sample_bits, coefficient_bits, count, fractional_bits, samples, body_size, digest = HEADER.unpack(payload[:HEADER.size])
    if magic != b"PIQ1" or version != 1 or samples != SAMPLES or count != 4:
        raise ValueError("Unsupported parameter schema")
    if body_size != count * RECORD.size or len(payload) != HEADER.size + body_size:
        raise ValueError("Parameter payload length mismatch")
    if expected_model_digest is not None and digest.hex() != expected_model_digest:
        raise ValueError("Source-model compatibility mismatch")
    fmt = InputFormat(sample_bits, fractional_bits)
    fmt.validate()
    coefficient_limit(coefficient_bits)
    banks = {}
    for expected_id, name in enumerate(BANKS):
        offset = HEADER.size + expected_id * RECORD.size
        index, *coefficients = RECORD.unpack(payload[offset:offset + RECORD.size])
        if index != expected_id:
            raise ValueError("Missing, duplicate or reordered parameter bank")
        banks[name] = {"coefficients": coefficients, "bounds": prove_bounds(coefficients, fmt, coefficient_bits)}
    return {"format": {"sample_bits": sample_bits, "fractional_bits": fractional_bits}, "coefficient_bits": coefficient_bits,
            "model_digest": digest.hex(), "banks": banks, "packet_sha256": hashlib.sha256(packet).hexdigest(), "packet_bytes": len(packet)}
