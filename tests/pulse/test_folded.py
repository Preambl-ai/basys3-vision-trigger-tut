import json
from pathlib import Path

import numpy as np
import pytest

from pulse.folded import check_folding, float_statistics, fold_banks, fold_model, load_sources


def synthetic_waveforms():
    t = np.arange(1001)
    return np.array([baseline + amplitude * np.where(t >= 210, np.exp(-np.maximum(t - 210, 0) / tau), 0)
                     for tau in (8., 40.) for amplitude, baseline in ((1., 0.), (5., -3.))])


def test_folded_algebra_matches_original_model_and_charge():
    sources = load_sources()
    banks = fold_banks(sources['preferred_model'], sources['learned_freeze'], sources['baseline_selection'])
    reference, checks = check_folding(synthetic_waveforms(), sources, banks)
    assert set(reference) == set(banks)
    assert all(x['nonboundary_prediction_changes'] == 0 for x in checks.values())
    values, valid = float_statistics(synthetic_waveforms())
    assert valid.all() and np.all(values[:, 8] > 0)


def test_folded_margin_contains_the_frozen_threshold():
    model = json.loads(Path('docs/prototype/learned-comparison/preferred-model.json').read_bytes())['model']
    a, b = fold_model(model, 2.), fold_model(model, 5.)
    np.testing.assert_array_equal(a[:8], b[:8])
    assert b[8] == pytest.approx(a[8] - 3.)


def test_bad_threshold_and_nonpositive_charge_are_not_valid_decisions():
    sources = load_sources()
    with pytest.raises(ValueError):
        fold_model(sources['preferred_model']['model'], np.inf)
    values, valid = float_statistics(np.zeros((1, 1001)))
    assert not valid[0] and values[0, 8] == 0
