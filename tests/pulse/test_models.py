import copy
import json

import numpy as np
import pytest

from pulse.models import fit_model, parameter_counts, portable_scores, validate_model


@pytest.fixture
def protocol():
    return {"logistic": {"max_iter": 2000, "tol": 1e-7}, "mlp": {"max_iter": 2000, "max_fun": 50000, "tol": 1e-6}}


@pytest.mark.parametrize("family,config,parameters", [("logistic", {"C": 1.}, 9), ("mlp", {"width": 8, "alpha": .1}, 81)])
def test_estimator_export_and_json_roundtrip(family, config, parameters, protocol):
    rng = np.random.default_rng(11)
    x = rng.normal(size=(80, 8))
    labels = np.where(x[:, 0] + .5 * x[:, 1] >= 0, 0, 1)
    model, fit = fit_model(x, labels, family, config, 42, protocol)
    restored = json.loads(json.dumps(model, allow_nan=False))
    np.testing.assert_allclose(portable_scores(x, model), portable_scores(x, restored), rtol=0, atol=0)
    assert fit["max_probability_export_error"] < 1e-10
    assert parameter_counts(model)["classifier_parameters"] == parameters
    invalid = x[:2].copy()
    invalid[0, 0] = np.nan
    assert np.isnan(portable_scores(invalid, model)[0])
    for mutation in ("scale", "weights", "schema"):
        broken = copy.deepcopy(model)
        if mutation == "scale":
            broken["scale"][0] = 0
        elif mutation == "weights":
            broken["layers"][0]["weights"] = [[1]]
        else:
            broken["schema"] = 999
        with pytest.raises(ValueError):
            validate_model(broken)


def test_scaling_and_fit_use_only_supplied_training_rows(protocol):
    rng = np.random.default_rng(15)
    x = rng.normal(size=(40, 8))
    y = np.where(x[:, 0] > 0, 0, 1)
    x[0] = np.nan
    model, fit = fit_model(x, y, "logistic", {"C": 1.}, 42, protocol)
    np.testing.assert_allclose(model["mean"], np.nanmean(x, axis=0))
    assert fit["training_invalid_rows"] == 1
    out_of_distribution = np.full((3, 8), 1e6)
    before = copy.deepcopy(model)
    portable_scores(out_of_distribution, model)
    assert model == before
