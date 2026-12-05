"""Development-only operating thresholds and paired prediction accounting."""

import numpy as np

from .charge import labels_array, threshold_candidates


def threshold_at_gamma_budget(scores, labels, budget):
    if not 0 <= budget <= 1:
        raise ValueError("False-positive budget must lie in [0,1]")
    y = labels_array(labels)
    thresholds, tp, fp, _ = threshold_candidates(scores, y)
    permitted = fp / np.sum(y == 1) <= budget
    positions = np.flatnonzero(permitted)
    best = positions[int(np.argmax(tp[positions]))]
    return float(thresholds[best])


def paired_errors(labels, baseline, candidate):
    y = labels_array(labels)
    b, c = np.asarray(baseline), np.asarray(candidate)
    if b.shape != y.shape or c.shape != y.shape:
        raise ValueError("Paired predictions must align")
    b_correct, c_correct = b == y, c == y
    return {"both_correct": int(np.sum(b_correct & c_correct)),
            "baseline_only_correct": int(np.sum(b_correct & ~c_correct)),
            "candidate_only_correct": int(np.sum(~b_correct & c_correct)),
            "both_wrong": int(np.sum(~b_correct & ~c_correct)),
            "net_additional_correct": int(np.sum(c_correct) - np.sum(b_correct))}
