"""Tune charge comparison on development data; evaluate only a frozen selection."""

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform

import numpy as np

from .charge import Gates, charge_scores, fit_threshold, integrate, metrics, predict, roc
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split

TAIL_STARTS = (5, 10, 15, 20, 27, 40)
ENDS = (60, 90, 120, 180)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def tune_development(train, validation):
    """No test argument or test-data access exists in this selection function."""
    train_x, train_y = train
    val_x, val_y = validation
    train_integrals, val_integrals = integrate(train_x, 128), integrate(val_x, 128)
    candidates = []
    for end in ENDS:
        for tail in TAIL_STARTS:
            gates = Gates(tail_start=tail, end_after_peak=end)
            train_score = charge_scores(train_integrals, gates)
            neutron_median = np.nanmedian(train_score[train_y == 0])
            gamma_median = np.nanmedian(train_score[train_y == 1])
            direction = 1 if neutron_median >= gamma_median else -1
            threshold = fit_threshold(direction * train_score, train_y)
            val_score = direction * charge_scores(val_integrals, gates)
            candidates.append({"gates": asdict(gates), "direction": direction, "threshold": threshold,
                               "train": metrics(train_y, predict(direction * train_score, threshold)),
                               "validation": metrics(val_y, predict(val_score, threshold))})
    # Deterministic ties retain grid order: shorter integration, then earlier tail.
    best = max(candidates, key=lambda x: x["validation"]["balanced_accuracy"])
    return best, candidates


def tune(data, manifest, output):
    output = Path(output)
    if (output / "selection.json").exists():
        raise ValueError("Selection already exists; use a new output directory for a new development run")
    train = load_checked_split(data, manifest, "train")
    validation = load_checked_split(data, manifest, "validation")
    chosen, candidates = tune_development(train, validation)
    summary_bytes = (Path(manifest) / "summary.json").read_bytes()
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(__file__).with_name("charge.py"), Path(__file__).with_name("splits.py"))}
    selection = {"schema": 1, "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
                 "method": "baseline-subtracted peak-aligned tail/total charge ratio",
                 "label_coding": {"0": "neutron", "1": "gamma"},
                 "threshold_fit": "training balanced accuracy; ties prefer lower gamma false positives",
                 "window_selection": "validation balanced accuracy; ties retain shortest end then earliest tail",
                 "manifest_summary_sha256": hashlib.sha256(summary_bytes).hexdigest(), "source_sha256": source_hashes,
                 "grid": {"tail_starts": list(TAIL_STARTS), "ends": list(ENDS), "baseline_samples": 128, "pre_peak": 10},
                 "selected": chosen, "environment": {"python": platform.python_version(), "numpy": np.__version__},
                 "test_used_for_selection": False}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "development.json", candidates)
    write_json(output / "selection.json", selection)
    print(json.dumps({"selection": str(output / "selection.json"), "gates": chosen["gates"],
                      "validation_balanced_accuracy": chosen["validation"]["balanced_accuracy"]}, indent=2))
    return selection


def evaluate(data, manifest, selection_path, output):
    output = Path(output)
    if (output / "evaluation.json").exists():
        raise ValueError("Evaluation already exists; choose another output directory to reproduce it")
    # Read and hash the already-frozen configuration before loading any test matrix.
    frozen = Path(selection_path).read_bytes()
    selection = json.loads(frozen)
    if hashlib.sha256((Path(manifest) / "summary.json").read_bytes()).hexdigest() != selection["manifest_summary_sha256"]:
        raise ValueError("Evaluation manifest differs from development manifest")
    chosen = selection["selected"]
    gates = Gates(**chosen["gates"])
    gates.validate()
    test_x, test_y = load_checked_split(data, manifest, "test")
    scores = chosen["direction"] * charge_scores(integrate(test_x, gates.baseline_samples), gates)
    predictions = predict(scores, chosen["threshold"])
    fpr, tpr = roc(scores, test_y)
    result = {"evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
              "selection_sha256": hashlib.sha256(frozen).hexdigest(), "test": metrics(test_y, predictions),
              "roc_auc_valid_scores": float(np.trapezoid(tpr, fpr)),
              "selection": selection, "limitations": "One supplied test split; no independent session or instrument validation. Wilson interval assumes independent events. No neural or FPGA inference."}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "evaluation.json", result)
    with (output / "test-predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["test_row", "source_label", "prediction", "oriented_charge_score"])
        writer.writerows((i, int(y), int(p), float(s) if np.isfinite(s) else "invalid") for i,(y,p,s) in enumerate(zip(test_y,predictions,scores)))
    plot_result(test_y, scores, chosen["threshold"], fpr, tpr, result["test"], output / "test-results.png")
    (output / "README.md").write_text(report(result), encoding="utf-8")
    print(json.dumps(result["test"], indent=2))
    return result


def plot_result(labels, scores, threshold, fpr, tpr, quality, target):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for label, name, color in ((0, "Neutron", "#c36525"), (1, "Gamma", "#276997")):
        selected = scores[(labels == label) & np.isfinite(scores)]
        axes[0].hist(selected, bins=30, alpha=.55, color=color, label=name)
    axes[0].axvline(threshold, color="black", linestyle="--", label="Frozen threshold")
    axes[0].set(xlabel="Oriented tail / total charge", ylabel="Test pulses", title="Held-out score distribution")
    axes[0].legend(fontsize=8)
    axes[1].plot(fpr, tpr, color="#276997")
    axes[1].plot([0,1],[0,1],"--",color="gray",linewidth=.8)
    axes[1].scatter([quality["gamma_false_positive_rate"]],[quality["neutron_recall"]],color="black",s=25)
    axes[1].set(xlabel="Gamma classified as neutron (rate)", ylabel="Neutron recall", title="ROC; dot = frozen operating point", xlim=(0,1), ylim=(0,1.02))
    matrix = np.asarray(quality["confusion_rows_neutron_gamma_cols_neutron_gamma_reject"])
    axes[2].imshow(matrix, cmap="Blues")
    for (i,j), value in np.ndenumerate(matrix):
        axes[2].text(j,i,str(value),ha="center",va="center",color="white" if value>matrix.max()/2 else "black")
    axes[2].set(xticks=[0,1,2], xticklabels=["Neutron","Gamma","Reject"], yticks=[0,1],yticklabels=["Neutron","Gamma"],xlabel="Predicted",ylabel="Reference",title="Test confusion counts")
    fig.suptitle("Conventional charge comparison — PuBe 2.0 MeV; software only",fontsize=12)
    fig.tight_layout()
    fig.savefig(target,dpi=150)
    plt.close(fig)


def report(result):
    m, chosen = result["test"], result["selection"]["selected"]
    g = chosen["gates"]
    return f'''# Conventional detector-pulse baseline

**Evaluated (UTC):** {result['evaluated_at_utc']}. **Scope:** software charge comparison, not a neural network or FPGA measurement.

## What ran

Used the PuBe 2.0 MeV group only. Source labels: 0 = neutron, 1 = gamma. Every selected split row was matched to the labelled parent pool using its six-decimal serialization precision; original numeric hashes are also retained. No identity overlaps are permitted between split roles.

The method subtracts the mean of the first {g['baseline_samples']} samples, locates the pulse peak, sums a total window from {g['pre_peak']} samples before the peak through {g['end_after_peak']} samples after it (inclusive), and divides tail charge beginning {g['tail_start']} samples after the peak by that total. Out-of-bounds windows and nonpositive total charge are rejected, not silently removed from accuracy.

Test classification uses direction {chosen['direction']} and threshold **{chosen['threshold']:.12g}**: an oriented score at or above threshold predicts neutron. All gates are sample counts, not physical time units.

## Selection before testing

- Fixed baseline region 128 samples and pre-peak gate 10 samples, using training waveform inspection only.
- Predetermined grid: tail starts 5, 10, 15, 20, 27, 40; ends 60, 90, 120, 180 samples after the peak (24 combinations).
- Each threshold/direction was fitted using training data. Window selection maximized validation balanced accuracy; no test scores were used.
- Frozen selection SHA-256: `{result['selection_sha256']}`. The evaluation command loads this file before accessing test waveforms.
- Selected validation balanced accuracy: **{chosen['validation']['balanced_accuracy']:.2%}**. Test ROC is diagnostic; it did not select the operating threshold.

## Held-out test results

| Measurement | Result |
| --- | ---: |
| Test pulses | {m['count']} |
| Correct classifications | {m['correct']} |
| Accuracy | {m['accuracy']:.2%} |
| Balanced accuracy | {m['balanced_accuracy']:.2%} |
| Neutron recall | {m['neutron_recall']:.2%} |
| Gamma recall | {m['gamma_recall']:.2%} |
| Gamma falsely classified as neutron | {m['gamma_false_positive_rate']:.2%} |
| Rejected inputs | {m['rejected']} |
| ROC AUC (valid inputs) | {result['roc_auc_valid_scores']:.4f} |

![Held-out score distribution, ROC and confusion counts](test-results.png)

## Limits and next experiment

- Only {m['gamma_count']} gamma and {m['neutron_count']} neutron test pulses. Each gamma error changes false-positive rate by {1/m['gamma_count']:.2%}. The 95% Wilson interval for gamma false-positive rate is {m['gamma_fpr_wilson95'][0]:.2%}–{m['gamma_fpr_wilson95'][1]:.2%}, conditional on independent events; acquisition/session independence is not established.
- This implementation uses baseline subtraction and validation-selected windows. It is not a reproduction of the author's published score or a benchmark of proprietary CAEN firmware.
- No physical sample rate/energy calibration, independent instrument transfer, rare-event guarantee, power saving or FPGA timing is established.
- Next: compare a small learned model under the same manifest, with choices based only on development data. Preserve this frozen baseline and test protocol. Any new claim needs a like-for-like operating-point comparison.

## Reproduce

```powershell
.\\.venv-pulse\\Scripts\\python.exe -m pulse.splits
.\\.venv-pulse\\Scripts\\python.exe -m pulse.baseline tune --output runs/pulse-baseline
.\\.venv-pulse\\Scripts\\python.exe -m pulse.baseline evaluate --selection runs/pulse-baseline/selection.json --output runs/pulse-baseline-test
```

Selection/evaluation refuse to overwrite existing completed runs. Choose new output directories for a repeat and preserve the first result. No raw data is committed.

[Dataset and declared license](https://zenodo.org/records/16730902) · [Author charge-comparison method](https://github.com/HaoranLiu507/PulseShapeDiscrimination/blob/194fcedfbf611f1ef6bc830293d06a161b8130e9/Method/Statistical_methods/Time_domain/cc.py)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("tune", "evaluate"):
        p = sub.add_parser(name)
        p.add_argument("--data", type=Path, default=DEFAULT_DATA)
        p.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
        p.add_argument("--output", type=Path, required=True)
        if name == "evaluate":
            p.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "tune":
        tune(args.data, args.manifest, args.output)
    else:
        evaluate(args.data, args.manifest, args.selection, args.output)


if __name__ == "__main__":
    main()
