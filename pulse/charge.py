"""Conventional tail/total charge comparison with explicit rejection semantics."""

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class Gates:
    baseline_samples: int = 128
    pre_peak: int = 10
    tail_start: int = 27
    end_after_peak: int = 90

    def validate(self):
        values = (self.baseline_samples, self.pre_peak, self.tail_start, self.end_after_peak)
        if any(type(v) is not int for v in values):
            raise ValueError("Gate lengths must be integer sample counts")
        if self.baseline_samples < 1 or self.pre_peak < 0 or not 0 <= self.tail_start <= self.end_after_peak:
            raise ValueError("Invalid integration gates")


def integrate(waveforms, baseline_samples):
    x = np.asarray(waveforms, dtype=np.float64)
    if x.ndim != 2 or not 0 < baseline_samples < x.shape[1] or not np.isfinite(x).all():
        raise ValueError("Expected finite waveform rows and a valid baseline region")
    corrected = x - x[:, :baseline_samples].mean(axis=1, keepdims=True)
    peaks = np.argmax(corrected, axis=1)
    prefix = np.pad(np.cumsum(corrected, axis=1), ((0, 0), (1, 0)))
    return {"prefix": prefix, "peaks": peaks, "baseline_samples": baseline_samples, "samples": x.shape[1]}


def charge_scores(integrals, gates):
    """Inclusive end gate; invalid windows or nonpositive total charge yield NaN."""
    gates.validate()
    if integrals["baseline_samples"] != gates.baseline_samples:
        raise ValueError("Baseline preprocessing mismatch")
    peaks, prefix, length = integrals["peaks"], integrals["prefix"], integrals["samples"]
    start = peaks - gates.pre_peak
    tail = peaks + gates.tail_start
    end = peaks + gates.end_after_peak + 1
    valid = (start >= gates.baseline_samples) & (end <= length)
    rows = np.arange(len(peaks))
    total = prefix[rows, np.clip(end, 0, length)] - prefix[rows, np.clip(start, 0, length)]
    slow = prefix[rows, np.clip(end, 0, length)] - prefix[rows, np.clip(tail, 0, length)]
    valid &= np.isfinite(total) & np.isfinite(slow) & (total > 0)
    score = np.full(len(peaks), np.nan)
    np.divide(slow, total, out=score, where=valid)
    return score


def labels_array(labels):
    y = np.asarray(labels)
    if y.ndim != 1 or not np.isin(y, [0, 1]).all() or not np.any(y == 0) or not np.any(y == 1):
        raise ValueError("Both source classes (neutron=0, gamma=1) are required")
    return y


def threshold_candidates(scores, labels):
    y = labels_array(labels)
    score = np.asarray(scores, dtype=float)
    if score.shape != y.shape:
        raise ValueError("Scores and labels must align")
    valid = np.isfinite(score)
    if not np.any(valid & (y == 0)) or not np.any(valid & (y == 1)):
        raise ValueError("Both classes need valid scores")
    order = np.argsort(-score[valid], kind="stable")
    sorted_score, sorted_labels = score[valid][order], y[valid][order]
    last = np.r_[np.flatnonzero(np.diff(sorted_score) != 0), len(order) - 1]
    thresholds = np.r_[np.nextafter(sorted_score[0], np.inf), sorted_score[last]]
    tp = np.r_[0, np.cumsum(sorted_labels == 0)[last]]
    fp = np.r_[0, np.cumsum(sorted_labels == 1)[last]]
    return thresholds, tp, fp, valid


def fit_threshold(scores, labels):
    """Maximize training balanced accuracy; ties prefer fewer gamma false positives."""
    y = labels_array(labels)
    thresholds, tp, fp, valid = threshold_candidates(scores, y)
    tpr = tp / np.sum(y == 0)
    gamma_recall = (np.sum(valid & (y == 1)) - fp) / np.sum(y == 1)
    best = int(np.argmax((tpr + gamma_recall) / 2))
    return float(thresholds[best])


def predict(scores, threshold):
    score = np.asarray(scores)
    if not np.isfinite(threshold):
        raise ValueError("Threshold must be finite")
    result = np.full(score.shape, -1, dtype=np.int8)
    valid = np.isfinite(score)
    result[valid] = np.where(score[valid] >= threshold, 0, 1)
    return result


def wilson(successes, total):
    if total == 0:
        return None
    z, p = 1.959963984540054, successes / total
    divisor = 1 + z * z / total
    center = (p + z * z / (2 * total)) / divisor
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / divisor
    return [max(0.0, center - half), min(1.0, center + half)]


def metrics(labels, predictions):
    y, prediction = labels_array(labels), np.asarray(predictions)
    if prediction.shape != y.shape or not np.isin(prediction, [-1, 0, 1]).all():
        raise ValueError("Invalid predictions")
    matrix = [[int(np.sum((y == truth) & (prediction == answer))) for answer in (0, 1, -1)] for truth in (0, 1)]
    neutron_recall = matrix[0][0] / np.sum(y == 0)
    gamma_recall = matrix[1][1] / np.sum(y == 1)
    return {"count": len(y), "neutron_count": int(np.sum(y == 0)), "gamma_count": int(np.sum(y == 1)),
            "correct": int(np.sum(y == prediction)), "accuracy": float(np.mean(y == prediction)),
            "balanced_accuracy": float((neutron_recall + gamma_recall) / 2),
            "neutron_recall": float(neutron_recall), "gamma_recall": float(gamma_recall),
            "gamma_false_positive_rate": float(matrix[1][0] / np.sum(y == 1)),
            "gamma_fpr_wilson95": wilson(matrix[1][0], int(np.sum(y == 1))),
            "rejected": int(np.sum(prediction == -1)), "confusion_rows_neutron_gamma_cols_neutron_gamma_reject": matrix}


def roc(scores, labels):
    y = labels_array(labels)
    _, tp, fp, valid = threshold_candidates(scores, y)
    # ROC is conditional on valid scores; rejection is separately penalized in metrics.
    return fp / np.sum(valid & (y == 1)), tp / np.sum(valid & (y == 0))
