"""Fixed, amplitude-normalized pulse-shape features for small classifiers."""

from dataclasses import dataclass

import numpy as np

from .charge import Gates, charge_scores, integrate


@dataclass(frozen=True)
class FeatureSpec:
    baseline_samples: int = 128
    pre_peak: int = 10
    end_after_peak: int = 180
    tail_starts: tuple = (5, 10, 15, 20, 27, 40)

    @property
    def names(self):
        return tuple(f"tail_{tail}_over_total" for tail in self.tail_starts) + ("early_charge_fraction", "peak_over_total")

    def validate(self):
        if len(set(self.tail_starts)) != len(self.tail_starts) or not self.tail_starts:
            raise ValueError("Unique, nonempty tail gates required")
        for tail in self.tail_starts:
            Gates(self.baseline_samples, self.pre_peak, tail, self.end_after_peak).validate()


def extract_features(waveforms, spec=FeatureSpec()):
    """Return one feature row per pulse; invalid pulses stay NaN for rejection."""
    spec.validate()
    x = np.asarray(waveforms, dtype=float)
    integrals = integrate(x, spec.baseline_samples)
    columns = [charge_scores(integrals, Gates(spec.baseline_samples, spec.pre_peak, tail, spec.end_after_peak))
               for tail in spec.tail_starts]
    prefix, peaks, length = integrals["prefix"], integrals["peaks"], integrals["samples"]
    rows = np.arange(len(x))
    start = np.clip(peaks - spec.pre_peak, 0, length)
    end = np.clip(peaks + spec.end_after_peak + 1, 0, length)
    total = prefix[rows, end] - prefix[rows, start]
    early = prefix[rows, peaks + 1] - prefix[rows, start]
    height = x[rows, peaks] - x[:, :spec.baseline_samples].mean(axis=1)
    valid = np.isfinite(np.column_stack(columns)).all(axis=1) & (total > 0)
    for numerator in (early, height):
        ratio = np.full(len(x), np.nan)
        np.divide(numerator, total, out=ratio, where=valid)
        columns.append(ratio)
    features = np.column_stack(columns)
    features[~np.isfinite(features).all(axis=1)] = np.nan
    return features


def fit_scaling(features):
    """Caller supplies training rows only; constant feature scales become one."""
    x = np.asarray(features, dtype=float)
    if x.ndim != 2:
        raise ValueError("Feature matrix required")
    valid = np.isfinite(x).all(axis=1)
    if not valid.any():
        raise ValueError("No valid training features")
    mean, scale = x[valid].mean(axis=0), x[valid].std(axis=0)
    scale[scale == 0] = 1.0
    return mean, scale
