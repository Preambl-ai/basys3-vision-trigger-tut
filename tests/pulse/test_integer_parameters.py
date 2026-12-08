import struct
import zlib

import numpy as np
import pytest

from pulse.folded import BANKS
from pulse.integer_input import InputFormat
from pulse.integer_parameters import CRC, HEADER, RECORD, decode_packet, encode_packet, prove_bounds, quantize_bank


def make_image():
    fmt = InputFormat(16, 4)
    banks = {name: quantize_bank(np.arange(-4., 5.), 16, fmt) for name in BANKS}
    return banks, fmt, encode_packet(banks, fmt, 16, '12'*32)


def fix_crc(payload):
    return bytes(payload) + CRC.pack(zlib.crc32(payload))


def test_parameter_roundtrip_preserves_order_format_and_signed_coefficients():
    banks, fmt, packet = make_image()
    restored = decode_packet(packet, '12'*32)
    assert len(packet) == 200 and restored['format']['fractional_bits'] == 4
    assert all(restored['banks'][n]['coefficients'] == banks[n]['coefficients'] for n in BANKS)
    assert all(restored['banks'][n]['bounds']['required_accumulator_bits'] <= 64 for n in BANKS)


def test_supported_range_proof_rejects_unsafe_accumulators_and_coefficients():
    with pytest.raises(ValueError, match='64-bit'):
        prove_bounds([(1<<23)-1]*9, InputFormat(24, 0), 24)
    with pytest.raises(ValueError, match='width'):
        prove_bounds([128]*9, InputFormat(12, 0), 8)
    bank = quantize_bank(np.zeros(9), 8, InputFormat(12, 0))
    assert bank['bounds']['accumulator_abs_bound'] == 0
    assert bank['bounds']['required_accumulator_bits'] == 1


def test_packet_rejects_corruption_truncation_and_wrong_compatibility():
    _, _, packet = make_image()
    broken = bytearray(packet); broken[-6] ^= 1
    for value in (bytes(broken), packet[:-1], b'PIQ'):
        with pytest.raises(ValueError):
            decode_packet(value)
    with pytest.raises(ValueError, match='compatibility'):
        decode_packet(packet, '34'*32)


def test_valid_crc_does_not_override_schema_or_duplicate_bank_checks():
    _, _, packet = make_image()
    payload = bytearray(packet[:-4]); payload[4] = 2
    with pytest.raises(ValueError, match='schema'):
        decode_packet(fix_crc(payload))
    payload = bytearray(packet[:-4]); payload[HEADER.size + RECORD.size] = 0
    with pytest.raises(ValueError, match='bank'):
        decode_packet(fix_crc(payload))
