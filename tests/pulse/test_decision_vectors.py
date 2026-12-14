import hashlib
import json

import pytest

from pulse.decision_vectors import build_cases, export, oracle, REFERENCE
from pulse.integer_input import InputFormat, statistic_bounds


def test_frozen_cases_and_repeatable_randomness():
    cases, identity = build_cases(random_count=20)
    again, _ = build_cases(random_count=20)
    assert cases == again
    assert len([c for c in cases if c['source'] == 'M3 frozen statistics']) == 44
    assert identity['random_count'] == 20
    assert all(abs(c['margin']) < (1 << 43) for c in cases)
    assert {c['label'] for c in cases} == {-1,0,1}


def test_scalar_policy_and_unsafe_bank():
    bounds = statistic_bounds(InputFormat(16,4))
    coefficients = [0]*7+[-2048,0]
    assert oracle([0]*7+[-2,1], coefficients,0,bounds)['margin'] == 4096
    assert oracle([0]*9,coefficients,0,bounds)['status'] == 16
    assert oracle([0]*9,coefficients,15,bounds)['status'] == 15
    assert oracle([0]*8+[1],coefficients,4,bounds)['status'] == 20
    with pytest.raises(ValueError,match='Unsafe'):
        oracle([0]*8+[1],[-2048]*9,0,bounds)


def test_one_coefficient_count_crosses_44_bit_guard():
    bounds = statistic_bounds(InputFormat(16,4))
    safe = [2047,2047,2037]+[0]*6
    assert oracle(bounds,safe,0,bounds)['margin'] == 8794910244480
    with pytest.raises(ValueError,match='Unsafe'):
        oracle(bounds,[2047,2047,2038]+[0]*6,0,bounds)


def test_hex_encoding_roundtrip_and_identity(tmp_path):
    metadata = export(tmp_path,random_count=2)
    raw = (tmp_path/'cases.mem').read_bytes()
    assert b'\r' not in raw
    assert hashlib.sha256(raw).hexdigest() == metadata['cases_sha256']
    words = raw.decode().splitlines()
    assert len(words) == metadata['case_count']*31
    for index, case in enumerate(metadata['cases']):
        restored = [int(x,16) for x in words[index*31:(index+1)*31]]
        restored = [x-(1 << 64) if x & (1 << 63) else x for x in restored]
        assert restored == [*case['coefficients'],*case['values'],case['input_status'],case['status'],
                            case['margin'],case['label'],*case['partials']]
    assert json.loads((tmp_path/'cases.json').read_text()) == metadata


def test_changed_frozen_packet_rejected(tmp_path):
    (tmp_path/'frozen.json').write_bytes((REFERENCE/'frozen.json').read_bytes())
    packet = bytearray((REFERENCE/'parameters.bin').read_bytes()); packet[-1] ^= 1
    (tmp_path/'parameters.bin').write_bytes(packet)
    with pytest.raises(ValueError,match='hash mismatch'):
        build_cases(tmp_path)


def test_bad_generator_input_rejected():
    with pytest.raises(ValueError,match='Nonnegative'):
        build_cases(random_count=-1)
