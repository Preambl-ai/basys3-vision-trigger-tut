import hashlib
import json

import numpy as np
import pytest

from pulse import baseline
from pulse.charge import Gates, charge_scores, fit_threshold, integrate, metrics, predict, roc
from pulse.splits import verify_partition


def partition_fixture():
    parent = np.array([[1., 2., 3.], [2., 3., 4.], [3., 4., 5.], [4., 5., 6.]])
    labels = np.array([0, 1, 0, 1])
    splits = {}
    for split, indices in (("train", [0,1]), ("validation", [2]), ("test", [3])):
        splits[split] = (parent[indices].copy(), labels[indices].copy(), [(split, i) for i in indices])
    return parent, labels, splits


def test_parent_labels_and_complete_disjoint_partition():
    parent, labels, splits = partition_fixture()
    records, counts = verify_partition(parent, labels, splits)
    assert [r["parent_row"] for r in records] == [0,1,2,3]
    assert len({r["identity_sha256"] for r in records}) == 4
    assert counts["train"] == {"rows": 2, "neutron": 1, "gamma": 1}


def test_source_serialization_precision_does_not_break_label_alignment():
    parent, labels, splits = partition_fixture()
    parent += 2e-14
    records, _ = verify_partition(parent, labels, splits)
    assert len(records) == 4


@pytest.mark.parametrize("problem", ["wrong_label", "overlap", "missing_parent", "ambiguous_parent"])
def test_partition_rejects_corruption_and_leakage(problem):
    parent, labels, splits = partition_fixture()
    if problem == "wrong_label":
        splits["train"][1][0] = 1
    elif problem == "overlap":
        splits["validation"] = splits["test"]
    elif problem == "missing_parent":
        splits["train"][0][0,0] += 1
    else:
        parent[1] = parent[0] + 1e-8
    with pytest.raises(ValueError):
        verify_partition(parent, labels, splits)


def test_charge_ratio_matches_hand_calculation_and_affine_changes():
    pulse = np.array([[0,0,0,4,2,1,1,0,0,0]], dtype=float)
    gates = Gates(baseline_samples=2, pre_peak=1, tail_start=1, end_after_peak=3)
    score = charge_scores(integrate(pulse, 2), gates)
    assert score[0] == .5  # total=8, tail=4; inclusive last integration sample.
    np.testing.assert_allclose(charge_scores(integrate(pulse*5+13,2),gates),score)


def test_zero_charge_and_truncated_window_are_rejected():
    pulses = np.zeros((2,10))
    pulses[1,-2] = 4
    gates = Gates(baseline_samples=2,pre_peak=1,tail_start=1,end_after_peak=3)
    score = charge_scores(integrate(pulses,2),gates)
    assert np.isnan(score).all()
    assert np.all(predict(score,.5) == -1)


@pytest.mark.parametrize("gates", [Gates(tail_start=50,end_after_peak=20), Gates(baseline_samples=0), Gates(pre_peak=-1)])
def test_invalid_gates_are_not_silently_clipped(gates):
    with pytest.raises(ValueError):
        gates.validate()


def test_threshold_selection_handles_ties_and_known_optimum():
    labels = np.array([0,0,1,1])
    scores = np.array([.8,.7,.3,.2])
    threshold = fit_threshold(scores,labels)
    assert threshold == .7
    assert metrics(labels,predict(scores,threshold))["balanced_accuracy"] == 1
    tied = np.full(4,.5)
    assert fit_threshold(tied,labels) > .5  # Same balanced accuracy; fewer false positives.
    fpr,tpr = roc(scores,labels)
    assert np.trapezoid(tpr,fpr) == 1


def test_rejection_is_penalized_in_accuracy_instead_of_dropped():
    labels = np.array([0,0,1,1])
    result = metrics(labels,predict(np.array([.8,np.nan,.2,np.nan]),.5))
    assert result["rejected"] == 2
    assert result["accuracy"] == result["balanced_accuracy"] == .5
    assert result["confusion_rows_neutron_gamma_cols_neutron_gamma_reject"] == [[1,0,1],[0,1,1]]


def synthetic_development():
    time = np.arange(400)
    pulses=[]
    labels=[]
    for label,tau in ((0,40),(1,8)):
        for amplitude in (1.,2.):
            pulses.append(np.where(time>=200,amplitude*np.exp(-np.maximum(time-200,0)/tau),0))
            labels.append(label)
    return np.asarray(pulses),np.asarray(labels)


def test_tuning_never_requests_test_and_evaluation_uses_frozen_config(tmp_path, monkeypatch):
    manifest=tmp_path/'manifest'
    manifest.mkdir()
    (manifest/'summary.json').write_text('{}',encoding='utf-8')
    development=synthetic_development()
    calls=[]
    selection_path=tmp_path/'dev'/'selection.json'
    def loader(data,manifest,split):
        calls.append(split)
        if split=='test':
            assert selection_path.exists()
        return development
    monkeypatch.setattr(baseline,'load_checked_split',loader)
    monkeypatch.setattr(baseline,'plot_result',lambda *a:None)
    baseline.tune(tmp_path,manifest,tmp_path/'dev')
    assert calls==['train','validation']
    frozen=selection_path.read_bytes()
    result=baseline.evaluate(tmp_path,manifest,selection_path,tmp_path/'test')
    assert calls==['train','validation','test']
    assert selection_path.read_bytes()==frozen
    assert result['selection_sha256']==hashlib.sha256(frozen).hexdigest()
    assert result['test']['accuracy']==1
    with pytest.raises(ValueError,match='already exists'):
        baseline.tune(tmp_path,manifest,tmp_path/'dev')
    with pytest.raises(ValueError,match='already exists'):
        baseline.evaluate(tmp_path,manifest,selection_path,tmp_path/'test')


def test_manifest_change_is_rejected_before_test_access(tmp_path,monkeypatch):
    manifest=tmp_path/'manifest'
    manifest.mkdir()
    (manifest/'summary.json').write_text('changed',encoding='utf-8')
    selection=tmp_path/'selection.json'
    selection.write_text(json.dumps({'manifest_summary_sha256':'wrong'}),encoding='utf-8')
    monkeypatch.setattr(baseline,'load_checked_split',lambda *a:pytest.fail('test was accessed'))
    with pytest.raises(ValueError,match='manifest differs'):
        baseline.evaluate(tmp_path,manifest,selection,tmp_path/'test')
