"""Small established estimators with checked, pickle-free numerical export."""

import warnings

import numpy as np

from .charge import labels_array
from .features import FeatureSpec, fit_scaling


def validate_model(model):
    if model.get("schema") != 1 or model.get("feature_names") != list(FeatureSpec().names):
        raise ValueError("Unsupported model/feature schema")
    mean, scale = np.asarray(model["mean"], float), np.asarray(model["scale"], float)
    if mean.shape != (8,) or scale.shape != (8,) or not np.isfinite(mean).all() or not np.isfinite(scale).all() or np.any(scale <= 0):
        raise ValueError("Invalid training normalization")
    width = 8
    layers = model.get("layers", [])
    if not layers or len(layers) > 2:
        raise ValueError("Unsupported layer count")
    for index, layer in enumerate(layers):
        w, b = np.asarray(layer["weights"], float), np.asarray(layer["bias"], float)
        expected = "linear" if index == len(layers) - 1 else "relu"
        if w.ndim != 2 or w.shape[0] != width or b.shape != (w.shape[1],) or layer["activation"] != expected:
            raise ValueError("Incompatible layer shape/activation")
        if not np.isfinite(w).all() or not np.isfinite(b).all():
            raise ValueError("Nonfinite parameters")
        width = w.shape[1]
    if width != 1:
        raise ValueError("Expected one neutron-oriented output logit")


def portable_scores(features, model):
    validate_model(model)
    x = np.asarray(features, float)
    if x.ndim != 2 or x.shape[1] != 8:
        raise ValueError("Eight ordered features required")
    valid = np.isfinite(x).all(axis=1)
    result = np.full(len(x), np.nan)
    hidden = (x[valid] - np.asarray(model["mean"])) / np.asarray(model["scale"])
    for layer in model["layers"]:
        hidden = hidden @ np.asarray(layer["weights"]) + np.asarray(layer["bias"])
        if layer["activation"] == "relu":
            hidden = np.maximum(hidden, 0)
    result[valid] = hidden[:, 0]
    return result


def parameter_counts(model):
    validate_model(model)
    weights = sum(np.asarray(x["weights"]).size for x in model["layers"])
    biases = sum(len(x["bias"]) for x in model["layers"])
    return {"classifier_parameters": int(weights + biases), "classifier_multiply_count": int(weights),
            "normalization_scalars": 16, "illustrative_float32_parameter_bytes": int((weights + biases + 16) * 4),
            "scope": "Excludes waveform preprocessing, feature extraction, memory/control and numerical implementation; not FPGA utilization or timing."}


def fit_model(features, source_labels, family, config, seed, protocol):
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.utils.class_weight import compute_sample_weight
    from threadpoolctl import threadpool_limits

    y = labels_array(source_labels)
    x = np.asarray(features, float)
    if x.shape != (len(y), 8):
        raise ValueError("Training feature/label dimensions disagree")
    valid = np.isfinite(x).all(axis=1)
    mean, scale = fit_scaling(x)
    target = (y[valid] == 0).astype(np.int8)
    if len(np.unique(target)) != 2:
        raise ValueError("Both classes need valid training features")
    standardized = (x[valid] - mean) / scale
    if family == "logistic":
        settings = protocol["logistic"]
        estimator = LogisticRegression(C=config["C"], solver="lbfgs", max_iter=settings["max_iter"], tol=settings["tol"])
    elif family == "mlp":
        settings = protocol["mlp"]
        estimator = MLPClassifier(hidden_layer_sizes=(config["width"],), activation="relu", solver="lbfgs", alpha=config["alpha"],
                                  random_state=seed, max_iter=settings["max_iter"], max_fun=settings["max_fun"], tol=settings["tol"])
    else:
        raise ValueError("Unsupported estimator family")
    with threadpool_limits(limits=1), warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        estimator.fit(standardized, target, sample_weight=compute_sample_weight("balanced", target))
        sklearn_probability = estimator.predict_proba(standardized)[:, 1]
    if not np.array_equal(estimator.classes_, [0, 1]):
        raise ValueError("Unexpected training class coding")
    if family == "logistic":
        coefs, biases = [estimator.coef_.T], [estimator.intercept_]
    else:
        coefs, biases = estimator.coefs_, estimator.intercepts_
    layers = [{"weights": w.tolist(), "bias": b.tolist(), "activation": "linear" if i == len(coefs) - 1 else "relu"}
              for i, (w, b) in enumerate(zip(coefs, biases))]
    model = {"schema": 1, "family": family, "config": config, "seed": seed, "feature_names": list(FeatureSpec().names),
             "mean": mean.tolist(), "scale": scale.tolist(), "layers": layers,
             "score": "raw neutron-oriented logit, not calibrated probability"}
    scores = portable_scores(x[valid], model)
    # Stable sigmoid only for checking export against the estimator, not for inference.
    z = np.exp(-np.abs(scores))
    probability = np.where(scores >= 0, 1 / (1 + z), z / (1 + z))
    error = float(np.max(np.abs(probability - sklearn_probability)))
    if not np.allclose(probability, sklearn_probability, rtol=1e-10, atol=1e-12):
        raise ValueError("Export disagrees with fitted estimator")
    fit = {"converged": not any(issubclass(w.category, ConvergenceWarning) for w in captured),
           "warnings": [str(w.message) for w in captured], "iterations": int(np.max(estimator.n_iter_)),
           "training_valid_rows": int(valid.sum()), "training_invalid_rows": int((~valid).sum()),
           "max_probability_export_error": error, **parameter_counts(model)}
    return model, fit
