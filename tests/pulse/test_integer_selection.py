import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from pulse import integer_select
from pulse.folded import BANKS


def test_every_bank_must_pass_the_declared_validation_gates():
    gates = {'maximum_balanced_accuracy_loss':.002,'maximum_gamma_fpr_increase':.001,
             'minimum_prediction_agreement':.995,'maximum_additional_rejections':0}
    checks = {n:{'balanced_accuracy_loss':0.,'gamma_fpr_increase':0.,'prediction_agreement':1.,'additional_rejections':0} for n in BANKS}
    assert integer_select.passes_gates(checks, gates)
    checks['charge_budget']['prediction_agreement'] = .99
    assert not integer_select.passes_gates(checks, gates)


def test_selection_uses_only_eligible_storage_cost_not_test_quality():
    rows = [{'format':{'sample_bits':12},'coefficient_bits':16,'nominal_storage_bits':12588,'eligible':True},
            {'format':{'sample_bits':14},'coefficient_bits':8,'nominal_storage_bits':14302,'eligible':True},
            {'format':{'sample_bits':12},'coefficient_bits':8,'nominal_storage_bits':12300,'eligible':False}]
    assert integer_select.choose_candidate(rows) is rows[0]
    assert integer_select.choose_candidate([rows[2]]) is None


def test_precision_runner_loads_only_development_and_freezes_before_test(tmp_path, monkeypatch):
    sources = integer_select.load_sources()
    sources['protocol'] = dict(sources['protocol'], sample_bit_candidates=[16], coefficient_bit_candidates=[20])
    t = np.arange(1001)
    x = np.array([np.where(t>=210, a*np.exp(-np.maximum(t-210,0)/tau),0) for tau in (8.,40.) for a in (20.,30.)])
    y = np.array([1,1,0,0])
    calls = []
    def loader(data, manifest, split):
        calls.append(split)
        assert split in {'train','validation'}
        return x,y
    monkeypatch.setattr(integer_select,'load_sources',lambda:sources)
    monkeypatch.setattr(integer_select,'load_checked_split',loader)
    manifest = tmp_path/'manifest'; manifest.mkdir()
    (manifest/'summary.json').write_bytes(Path('docs/prototype/charge-baseline/split-summary.json').read_bytes())
    frozen = integer_select.select(tmp_path, manifest, tmp_path/'run')
    assert calls == ['train','validation'] and frozen['test_used_for_selection'] is False
    assert (tmp_path/'run/parameters.bin').stat().st_size == 200
    assert all(x['exact_margin_and_label_match'] for x in frozen['oracle_checks'].values())
    with pytest.raises(ValueError, match='already used'):
        integer_select.select(tmp_path, manifest, tmp_path/'run')
