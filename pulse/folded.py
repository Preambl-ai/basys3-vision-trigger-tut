"""Division-free real-arithmetic decisions with checked floating-point folding."""

import hashlib
import json
from pathlib import Path

import numpy as np

from .charge import Gates, charge_scores, integrate, predict
from .features import FeatureSpec, extract_features
from .models import portable_scores, validate_model

BANKS = ("learned_primary", "learned_budget", "charge_primary", "charge_budget")
PROTOCOL = Path(__file__).with_name("integer-protocol.json")


def load_sources():
    protocol_bytes = PROTOCOL.read_bytes()
    protocol = json.loads(protocol_bytes)
    paths = {name: Path(protocol[name]) for name in ("preferred_model", "learned_freeze", "baseline_selection")}
    raw = {name: path.read_bytes() for name, path in paths.items()}
    sources = {name: json.loads(value) for name, value in raw.items()}
    p, f, b = (sources[name] for name in ("preferred_model", "learned_freeze", "baseline_selection"))
    if hashlib.sha256(raw["learned_freeze"]).hexdigest() != p["frozen_sha256"]:
        raise ValueError("Preferred model does not match learned freeze")
    if hashlib.sha256(raw["baseline_selection"]).hexdigest() != f["baseline_selection_sha256"]:
        raise ValueError("Conventional baseline changed")
    selected = [x for x in f["models"] if x["preferred"]]
    if len(selected) != 1 or selected[0]["id"] != p["id"] or selected[0]["model"] != p["model"]:
        raise ValueError("Different preferred model")
    if selected[0]["primary_threshold"] != p["primary_threshold"] or selected[0]["budget_threshold"] != p["validation_budget_threshold"]:
        raise ValueError("Frozen thresholds changed")
    spec = FeatureSpec()
    if any(protocol[key] != getattr(spec, key) for key in ("baseline_samples", "pre_peak", "end_after_peak")) or protocol["tail_starts"] != list(spec.tail_starts):
        raise ValueError("Integer feature contract mismatch")
    sources["protocol"] = protocol
    sources["hashes"] = {name: hashlib.sha256(value).hexdigest() for name, value in raw.items()}
    sources["hashes"]["protocol"] = hashlib.sha256(protocol_bytes).hexdigest()
    return sources


def fold_model(model, threshold):
    validate_model(model)
    if len(model["layers"]) != 1 or not np.isfinite(threshold):
        raise ValueError("A finite-threshold linear head is required")
    layer = model["layers"][0]
    coefficients = np.asarray(layer["weights"], float)[:, 0] / np.asarray(model["scale"], float)
    total_coefficient = layer["bias"][0] - coefficients @ np.asarray(model["mean"], float) - threshold
    return np.r_[coefficients, total_coefficient]


def fold_banks(preferred, learned_freeze, baseline):
    spec = FeatureSpec()
    b = baseline["selected"]
    if any(b["gates"][key] != getattr(spec, key) for key in ("baseline_samples", "pre_peak", "end_after_peak")):
        raise ValueError("Conventional and learned gates differ")
    tail_index = spec.tail_starts.index(b["gates"]["tail_start"])
    banks = {
        "learned_primary": fold_model(preferred["model"], preferred["primary_threshold"]),
        "learned_budget": fold_model(preferred["model"], preferred["validation_budget_threshold"]),
    }
    for name, threshold in (("charge_primary", b["threshold"]), ("charge_budget", learned_freeze["baseline_budget_threshold"])):
        coefficients = np.zeros(9)
        coefficients[tail_index] = b["direction"]
        coefficients[8] = -threshold
        banks[name] = coefficients
    return banks


def float_statistics(waveforms):
    x = np.asarray(waveforms, float)
    spec = FeatureSpec()
    base = integrate(x, spec.baseline_samples)
    prefix, peaks = base["prefix"], base["peaks"]
    n, length = x.shape
    rows = np.arange(n)
    start, end = peaks - spec.pre_peak, peaks + spec.end_after_peak + 1
    valid = (start >= spec.baseline_samples) & (end <= length)
    finish = prefix[rows, np.clip(end, 0, length)]
    total = finish - prefix[rows, np.clip(start, 0, length)]
    tails = [finish - prefix[rows, np.clip(peaks + tail, 0, length)] for tail in spec.tail_starts]
    early = prefix[rows, peaks + 1] - prefix[rows, np.clip(start, 0, length)]
    peak = x[rows, peaks] - x[:, :spec.baseline_samples].mean(axis=1)
    values = np.column_stack([*tails, early, peak, total])
    valid &= np.isfinite(values).all(axis=1) & (total > 0)
    return values, valid


def reference_margins(waveforms, preferred, learned_freeze, baseline):
    raw = portable_scores(extract_features(waveforms), preferred["model"])
    b = baseline["selected"]
    charge = b["direction"] * charge_scores(integrate(waveforms, b["gates"]["baseline_samples"]), Gates(**b["gates"]))
    return {"learned_primary": raw - preferred["primary_threshold"],
            "learned_budget": raw - preferred["validation_budget_threshold"],
            "charge_primary": charge - b["threshold"],
            "charge_budget": charge - learned_freeze["baseline_budget_threshold"]}


def check_folding(waveforms, sources, banks):
    values, valid = float_statistics(waveforms)
    reference = reference_margins(waveforms, sources["preferred_model"], sources["learned_freeze"], sources["baseline_selection"])
    checks = {}
    for name in BANKS:
        normalized = np.full(len(values), np.nan)
        normalized[valid] = (values[valid] @ banks[name]) / values[valid, 8]
        original = reference[name]
        if not np.array_equal(valid, np.isfinite(original)):
            raise ValueError("Folded validity disagrees with reference")
        np.testing.assert_allclose(normalized[valid], original[valid], rtol=1e-10, atol=1e-10)
        flips = predict(normalized, 0) != predict(original, 0)
        boundary = valid & ((np.abs(original) <= 1e-10) | (np.abs(normalized) <= 1e-10))
        if np.any(flips & ~boundary):
            raise ValueError("Folded decision differs outside boundary tolerance")
        checks[name] = {"max_absolute_normalized_margin_error": float(np.max(np.abs(normalized[valid] - original[valid]))) if valid.any() else 0.0,
                        "boundary_rows": int(boundary.sum()), "boundary_prediction_changes": int((flips & boundary).sum()),
                        "nonboundary_prediction_changes": int((flips & ~boundary).sum())}
    return reference, checks
