import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from pulse import integer_vectors
from pulse.folded import fold_banks, load_sources
from pulse.integer_input import InputFormat
from pulse.integer_parameters import encode_packet, quantize_bank


def test_word_file_preserves_signed_limits_and_order(tmp_path):
    values = np.resize(np.array([-32768,-1,0,1,32767]),1001)
    path = tmp_path/'words.mem'
    integer_vectors.write_mem(path,values)
    np.testing.assert_array_equal(integer_vectors.read_mem(path),values)
    assert b'\r' not in path.read_bytes()
    path.write_text('ffff\n')
    with pytest.raises(ValueError):
        integer_vectors.read_mem(path)
    path.write_text(' ff \n' * 1001)
    with pytest.raises(ValueError):
        integer_vectors.read_mem(path)


def test_vector_export_is_training_only_and_checks_scalar_preprocessing(tmp_path,monkeypatch):
    sources = load_sources()
    fmt = InputFormat(16,4)
    folded = fold_banks(sources['preferred_model'],sources['learned_freeze'],sources['baseline_selection'])
    banks = {n:quantize_bank(v,12,fmt) for n,v in folded.items()}
    image = encode_packet(banks,fmt,12,sources['hashes']['preferred_model'])
    path = tmp_path/'parameters.bin'; path.write_bytes(image)
    manifest = tmp_path/'manifest'; manifest.mkdir()
    (manifest/'summary.json').write_bytes(Path('docs/prototype/charge-baseline/split-summary.json').read_bytes())
    frozen = {'source_hashes':sources['hashes'],'manifest_sha256':hashlib.sha256((manifest/'summary.json').read_bytes()).hexdigest(),
              'parameter_packet_sha256':hashlib.sha256(image).hexdigest()}
    frozen_path = tmp_path/'frozen.json'; frozen_path.write_text(json.dumps(frozen),encoding='utf-8')
    t = np.arange(1001)
    x = np.array([np.where(t>=210,a*np.exp(-np.maximum(t-210,0)/tau),0) for tau in (40.,8.) for a in (20.,30.,40.)])
    def loader(data,manifest,split):
        assert split == 'train'
        return x,np.array([0,0,0,1,1,1])
    monkeypatch.setattr(integer_vectors,'load_checked_split',loader)
    package = integer_vectors.export_vectors(tmp_path,manifest,frozen_path,path,tmp_path/'vectors')
    assert len(package['cases']) == 11
    zero = next(x for x in package['cases'] if x['name']=='zero_charge')
    assert zero['status'] and all(x['prediction']==-1 for x in zero['banks'].values())
    maximum = next(x for x in package['cases'] if x['name']=='full_range_step')
    assert maximum['status'] == 0
    with pytest.raises(ValueError,match='already exists'):
        integer_vectors.export_vectors(tmp_path,manifest,frozen_path,path,tmp_path/'vectors')
