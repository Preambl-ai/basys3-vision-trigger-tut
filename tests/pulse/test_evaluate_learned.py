import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from pulse import evaluate_learned as evaluator
from pulse.features import FeatureSpec
from pulse.models import parameter_counts


def fixture_files(tmp_path):
    baseline_path = Path('docs/prototype/charge-baseline/selection.json')
    baseline = json.loads(baseline_path.read_bytes())
    protocol = {'baseline_selection': str(baseline_path), 'comparison_validation_gamma_fpr_budget': .01}
    protocol_path = tmp_path/'protocol.json'
    protocol_path.write_text(json.dumps(protocol), encoding='utf-8')
    manifest = tmp_path/'manifest'
    manifest.mkdir()
    (manifest/'summary.json').write_text('{}', encoding='utf-8')
    weights = np.zeros((8,1)); weights[0,0] = 1
    model = {'schema':1,'feature_names':list(FeatureSpec().names),'mean':[0.]*8,'scale':[1.]*8,
             'layers':[{'weights':weights.tolist(),'bias':[0.],'activation':'linear'}]}
    frozen = {'protocol':protocol,'protocol_sha256':hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
              'manifest_summary_sha256':hashlib.sha256((manifest/'summary.json').read_bytes()).hexdigest(),
              'source_sha256':{},'baseline_selection_sha256':hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
              'baseline_budget_threshold':baseline['selected']['threshold'],'preferred_group':'fixture',
              'groups':[], 'models':[{'id':'fixture','preferred':True,'model':model,'fit':parameter_counts(model),'primary_threshold':.5,'budget_threshold':.6}]}
    path = tmp_path/'frozen.json'
    path.write_text(json.dumps(frozen),encoding='utf-8')
    return path, manifest, protocol_path


def test_evaluation_checks_freeze_before_only_test_access(tmp_path,monkeypatch):
    frozen,manifest,protocol = fixture_files(tmp_path)
    before = frozen.read_bytes()
    monkeypatch.setattr(evaluator,'PROTOCOL',protocol)
    t=np.arange(400)
    x=np.array([np.where(t>=200,np.exp(-np.maximum(t-200,0)/tau),0) for tau in (40,8)])
    calls=[]
    def loader(data,manifest,split):
        calls.append(split)
        assert frozen.read_bytes()==before
        return x,np.array([0,1])
    monkeypatch.setattr(evaluator,'load_checked_split',loader)
    monkeypatch.setattr(evaluator,'plot_comparison',lambda *a:None)
    result=evaluator.evaluate(tmp_path,manifest,frozen,tmp_path/'result')
    assert calls==['test']
    assert result['frozen_sha256']==hashlib.sha256(before).hexdigest()
    assert frozen.read_bytes()==before
    assert result['methods'][1]['preferred_before_test']
    with pytest.raises(ValueError,match='already used'):
        evaluator.evaluate(tmp_path,manifest,frozen,tmp_path/'result')


def test_changed_manifest_is_rejected_without_test_access(tmp_path,monkeypatch):
    frozen,manifest,protocol=fixture_files(tmp_path)
    monkeypatch.setattr(evaluator,'PROTOCOL',protocol)
    (manifest/'summary.json').write_text('changed',encoding='utf-8')
    monkeypatch.setattr(evaluator,'load_checked_split',lambda *a:pytest.fail('test accessed'))
    with pytest.raises(ValueError,match='Manifest changed'):
        evaluator.evaluate(tmp_path,manifest,frozen,tmp_path/'result')
