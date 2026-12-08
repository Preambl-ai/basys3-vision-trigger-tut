import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from pulse import evaluate_integer
from pulse.folded import fold_banks, load_sources
from pulse.integer_input import InputFormat
from pulse.integer_parameters import encode_packet, quantize_bank


def frozen_fixture(tmp_path):
    sources = load_sources()
    folded = fold_banks(sources['preferred_model'], sources['learned_freeze'], sources['baseline_selection'])
    fmt = InputFormat(16, 4)
    banks = {n: quantize_bank(v, 12, fmt) for n, v in folded.items()}
    packet = encode_packet(banks, fmt, 12, sources['hashes']['preferred_model'])
    path = tmp_path/'parameters.bin'; path.write_bytes(packet)
    manifest = tmp_path/'manifest'; manifest.mkdir()
    (manifest/'summary.json').write_bytes(Path('docs/prototype/charge-baseline/split-summary.json').read_bytes())
    frozen = {'source_hashes':sources['hashes'], 'manifest_sha256':hashlib.sha256((manifest/'summary.json').read_bytes()).hexdigest(),
              'implementation_sha256':{},'parameter_packet_sha256':hashlib.sha256(packet).hexdigest(),'parameter_packet_bytes':len(packet),
              'selected':{'format':{'sample_bits':16,'fractional_bits':4},'coefficient_bits':12,'banks':banks,
                          'required_shared_accumulator_bits':max(b['bounds']['required_accumulator_bits'] for b in banks.values())},
              'supported_nominal_range':[-2048,2048], 'float_folded_banks':{n:v.tolist() for n,v in folded.items()}}
    frozen_path = tmp_path/'frozen.json'; frozen_path.write_text(json.dumps(frozen),encoding='utf-8')
    return frozen_path, path, manifest


def test_evaluation_checks_freeze_before_test_and_keeps_its_bytes(tmp_path,monkeypatch):
    frozen, packet, manifest = frozen_fixture(tmp_path)
    before = frozen.read_bytes()
    t = np.arange(1001)
    x = np.array([np.where(t>=210, 100*np.exp(-np.maximum(t-210,0)/tau),0) for tau in (40.,8.)])
    calls = []
    def loader(data,manifest,split):
        calls.append(split)
        assert frozen.read_bytes() == before
        return x,np.array([0,1])
    monkeypatch.setattr(evaluate_integer,'load_checked_split',loader)
    monkeypatch.setattr(evaluate_integer,'plot_result',lambda *args:None)
    result = evaluate_integer.evaluate(tmp_path,manifest,frozen,packet,tmp_path/'result')
    assert calls == ['test'] and all(v['exact_big_integer_match'] for v in result['banks'].values())
    assert frozen.read_bytes() == before
    with pytest.raises(ValueError,match='already used'):
        evaluate_integer.evaluate(tmp_path,manifest,frozen,packet,tmp_path/'result')


def test_changed_parameter_image_blocks_test_access(tmp_path,monkeypatch):
    frozen,packet,manifest = frozen_fixture(tmp_path)
    packet.write_bytes(b'changed')
    monkeypatch.setattr(evaluate_integer,'load_checked_split',lambda *args:pytest.fail('test accessed'))
    with pytest.raises(ValueError,match='image changed'):
        evaluate_integer.evaluate(tmp_path,manifest,frozen,packet,tmp_path/'result')
