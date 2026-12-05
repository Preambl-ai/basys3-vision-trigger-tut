import json
from pathlib import Path

import numpy as np
import pytest

from pulse import learned
from pulse.features import FeatureSpec
from pulse.models import parameter_counts
from pulse.operating import paired_errors, threshold_at_gamma_budget


def test_budget_threshold_uses_whole_tie_groups_and_does_not_exceed_budget():
    scores=np.array([.9,.8,.8,.7,.1])
    labels=np.array([0,0,1,1,1])
    threshold=threshold_at_gamma_budget(scores,labels,0)
    assert threshold==.9
    assert not np.any((scores>=threshold)&(labels==1))
    assert threshold_at_gamma_budget(scores,labels,1/3)==.8


def test_group_selection_uses_convergence_complexity_and_predeclared_margin():
    groups=[{"group_id":"linear","family":"logistic","eligible":True,"classifier_parameters":9,"mean_validation_balanced_accuracy":.95},
            {"group_id":"small","family":"mlp","eligible":True,"classifier_parameters":81,"mean_validation_balanced_accuracy":.951},
            {"group_id":"failed","family":"mlp","eligible":False,"classifier_parameters":161,"mean_validation_balanced_accuracy":.999}]
    preferred,chosen=learned.select_groups(groups)
    assert preferred=="linear" and chosen==["linear","small"]
    groups[1]["mean_validation_balanced_accuracy"]=.96
    assert learned.select_groups(groups)[0]=="small"


def test_paired_mistakes_preserve_improvements_and_regressions():
    y=np.array([0,0,1,1])
    assert paired_errors(y,[0,1,1,0],[0,0,0,0])=={"both_correct":1,"baseline_only_correct":1,"candidate_only_correct":1,"both_wrong":1,"net_additional_correct":0}


def test_training_runner_only_loads_development_and_freezes_seed_42(tmp_path,monkeypatch):
    time=np.arange(400)
    x=np.array([np.where(time>=200,a*np.exp(-np.maximum(time-200,0)/tau),0) for tau in (40,8) for a in (1.,2.)])
    y=np.array([0,0,1,1])
    calls=[]
    def loader(data,manifest,split):
        calls.append(split)
        assert split in {"train","validation"}
        return x,y
    def fit(features,labels,family,config,seed,protocol):
        width=config.get("width",1)
        first=np.zeros((8,width)); first[0,0]=1
        layers=[{"weights":first.tolist(),"bias":np.zeros(width).tolist(),"activation":"linear" if family=="logistic" else "relu"}]
        if family=="mlp":
            last=np.zeros((width,1));last[0,0]=1
            layers.append({"weights":last.tolist(),"bias":[0.],"activation":"linear"})
        model={"schema":1,"feature_names":list(FeatureSpec().names),"mean":[0.]*8,"scale":[1.]*8,"layers":layers}
        return model,{"converged":True,**parameter_counts(model)}
    monkeypatch.setattr(learned,"load_checked_split",loader)
    monkeypatch.setattr(learned,"fit_model",fit)
    manifest=tmp_path/'manifest'
    manifest.mkdir()
    (manifest/'summary.json').write_bytes(Path('docs/prototype/charge-baseline/split-summary.json').read_bytes())
    result=learned.train(tmp_path,manifest,tmp_path/'run')
    assert calls==["train","validation"]
    assert len(json.loads((tmp_path/'run/trials.json').read_text()))==15
    assert all(x['id'].endswith('seed42') for x in result['models'])
    assert result['test_used_for_selection'] is False
    with pytest.raises(ValueError,match='already used'):
        learned.train(tmp_path,manifest,tmp_path/'run')
