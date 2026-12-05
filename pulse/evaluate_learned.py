"""Evaluate only prefrozen pulse models, preserving successes and regressions."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np

from .baseline import write_json
from .charge import Gates, charge_scores, integrate, metrics, predict, roc
from .features import extract_features
from .learned import PROTOCOL
from .models import portable_scores
from .operating import paired_errors
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split


def compare_test(test_x, test_y, frozen, baseline):
    selected = baseline["selected"]
    raw_baseline = selected["direction"] * charge_scores(integrate(test_x, selected["gates"]["baseline_samples"]), Gates(**selected["gates"]))
    features = extract_features(test_x)
    methods = [("charge_baseline", None, raw_baseline, selected["threshold"], frozen["baseline_budget_threshold"], False)]
    methods += [(x["id"], x["fit"], portable_scores(features, x["model"]), x["primary_threshold"], x["budget_threshold"], x["preferred"]) for x in frozen["models"]]
    baseline_primary = predict(raw_baseline, selected["threshold"])
    baseline_budget = predict(raw_baseline, frozen["baseline_budget_threshold"])
    results, rows = [], []
    for name, complexity, scores, primary, budget, preferred in methods:
        a, b = predict(scores, primary), predict(scores, budget)
        fpr, tpr = roc(scores, test_y)
        results.append({"id": name, "preferred_before_test": preferred, "complexity": complexity,
                        "primary_threshold": primary, "budget_threshold": budget,
                        "primary": metrics(test_y, a), "validation_budget": metrics(test_y, b),
                        "paired_primary_vs_baseline": paired_errors(test_y, baseline_primary, a),
                        "paired_budget_vs_baseline": paired_errors(test_y, baseline_budget, b),
                        "roc_auc_valid_scores": float(np.trapezoid(tpr, fpr)), "roc_fpr": fpr.tolist(), "roc_tpr": tpr.tolist()})
        rows.extend({"method": name, "test_row": i, "source_label": int(y), "primary_prediction": int(p),
                     "budget_prediction": int(q), "raw_score": float(s) if np.isfinite(s) else "invalid"}
                    for i, (y, p, q, s) in enumerate(zip(test_y, a, b, scores)))
    return results, rows


def evaluate(data, manifest, frozen_path, output):
    output = Path(output)
    if (output / "started.json").exists() or (output / "comparison.json").exists():
        raise ValueError("Evaluation directory already used; preserve it and use a fresh output")
    frozen_bytes = Path(frozen_path).read_bytes()
    frozen = json.loads(frozen_bytes)
    protocol_bytes = PROTOCOL.read_bytes()
    if hashlib.sha256(protocol_bytes).hexdigest() != frozen["protocol_sha256"] or json.loads(protocol_bytes) != frozen["protocol"]:
        raise ValueError("Protocol differs from frozen development run")
    if hashlib.sha256((Path(manifest) / "summary.json").read_bytes()).hexdigest() != frozen["manifest_summary_sha256"]:
        raise ValueError("Manifest changed after development")
    for name, expected in frozen["source_sha256"].items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Inference/development source changed after freezing: {name}")
    baseline_bytes = Path(frozen["protocol"]["baseline_selection"]).read_bytes()
    if hashlib.sha256(baseline_bytes).hexdigest() != frozen["baseline_selection_sha256"]:
        raise ValueError("Conventional baseline selection changed")
    if sum(x["preferred"] for x in frozen["models"]) != 1:
        raise ValueError("Exactly one development-preferred model is required")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "started.json", {"started_at_utc": datetime.now(timezone.utc).isoformat(), "frozen_sha256": hashlib.sha256(frozen_bytes).hexdigest()})
    # Every selection and source check above occurs before test-matrix access.
    test_x, test_y = load_checked_split(data, manifest, "test")
    results, rows = compare_test(test_x, test_y, frozen, json.loads(baseline_bytes))
    result = {"evaluated_at_utc": datetime.now(timezone.utc).isoformat(), "frozen_sha256": hashlib.sha256(frozen_bytes).hexdigest(),
              "evaluator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "preferred_group_before_test": frozen["preferred_group"],
              "validation_gamma_fpr_target": frozen["protocol"]["comparison_validation_gamma_fpr_budget"],
              "methods": results, "test_used_for_selection": False,
              "limitations": "Reused, already-published 421-event test benchmark; no independent-instrument, calibrated low-energy, rare-event, quantization or FPGA result. Shared validation target does not guarantee matched test false-positive rates."}
    write_json(output / "comparison.json", result)
    with (output / "test-predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot_comparison(result, output / "comparison.png")
    (output / "README.md").write_text(report(result, frozen), encoding="utf-8")
    print(json.dumps({"preferred_before_test": frozen["preferred_group"], "results": [{"id": x["id"], "correct": x["primary"]["correct"],
                     "count": x["primary"]["count"], "balanced_accuracy": x["primary"]["balanced_accuracy"],
                     "budget_neutron_recall": x["validation_budget"]["neutron_recall"], "budget_test_gamma_fpr": x["validation_budget"]["gamma_false_positive_rate"]} for x in results]}, indent=2))
    return result


def plot_comparison(result, target):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    methods = result["methods"]
    labels = ["Charge" if x["id"] == "charge_baseline" else x["id"].replace("_seed42", "").replace("logistic_", "Linear ").replace("mlp_", "MLP ") + (" *" if x["preferred_before_test"] else "") for x in methods]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    positions = np.arange(len(methods))
    axes[0].bar(positions - .17, [x["primary"]["accuracy"] for x in methods], .34, label="Accuracy")
    axes[0].bar(positions + .17, [x["primary"]["balanced_accuracy"] for x in methods], .34, label="Balanced accuracy")
    axes[0].set(xticks=positions, xticklabels=labels, ylim=(0, 1.04), title="Frozen primary operating points", ylabel="Test fraction")
    axes[0].tick_params(axis="x", labelrotation=25)
    axes[0].legend(fontsize=8, loc="lower left")
    for label, method in zip(labels, methods):
        axes[1].plot(method["roc_fpr"], method["roc_tpr"], label=label)
        quality = method["validation_budget"]
        axes[2].scatter(quality["gamma_false_positive_rate"], quality["neutron_recall"], s=45, label=label)
    axes[1].plot([0, 1], [0, 1], "--", color="gray", linewidth=.8)
    axes[1].set(xlabel="Gamma false-positive rate", ylabel="Neutron recall", title="Test ROC (diagnostic)", xlim=(0, 1), ylim=(0, 1.02))
    axes[1].legend(fontsize=7, loc="lower right")
    axes[2].axvline(.01, linestyle="--", color="gray", linewidth=.8, label="1% validation target")
    axes[2].set(xlabel="Actual test gamma false-positive rate", ylabel="Actual test neutron recall", title="Same validation budget; test rates vary", ylim=(0, 1.02))
    axes[2].legend(fontsize=7, loc="upper left")
    fig.suptitle("Pulse classifier comparison — software only; * preferred before testing", fontsize=12)
    fig.tight_layout()
    fig.savefig(target, dpi=150)
    plt.close(fig)


def report(result, frozen):
    methods = result["methods"]
    preferred = next(x for x in methods if x["preferred_before_test"])
    lines = ["# Small learned pulse-classifier comparison", "", f"**Evaluated (UTC):** {result['evaluated_at_utc']}. **Scope:** floating-point software; no integer or FPGA inference.", "",
             f"The development-selected preferred group is **{frozen['preferred_group']}**. It was selected before test access and is not changed based on the table below.", "",
             "## Primary test results", "", "| Method | Classifier parameters | Correct / 421 | Accuracy | Balanced accuracy | Neutron recall | Gamma false-positive rate | Rejected |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for method in methods:
        q = method["primary"]
        parameters = method["complexity"]["classifier_parameters"] if method["complexity"] else "charge ratio"
        name = method["id"] + (" (preferred)" if method["preferred_before_test"] else "")
        lines.append(f"| {name} | {parameters} | {q['correct']} / {q['count']} | {q['accuracy']:.2%} | {q['balanced_accuracy']:.2%} | {q['neutron_recall']:.2%} | {q['gamma_false_positive_rate']:.2%} | {q['rejected']} |")
    lines += ["", "## Shared validation false-positive target", "", "All methods' secondary thresholds were calibrated on validation to an empirical gamma false-positive rate no greater than 1%. Test rates below are observed outcomes, not guaranteed or exactly matched false-positive rates.", "",
              "| Method | Neutrons correctly identified | Gamma incorrectly called neutron | Actual neutron recall | Actual gamma false-positive rate |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for method in methods:
        q = method["validation_budget"]
        matrix = q["confusion_rows_neutron_gamma_cols_neutron_gamma_reject"]
        lines.append(f"| {method['id']} | {matrix[0][0]} / {q['neutron_count']} | {matrix[1][0]} / {q['gamma_count']} | {q['neutron_recall']:.2%} | {q['gamma_false_positive_rate']:.2%} |")
    lines += ["", "![Software comparison at primary and validation-calibrated operating points](comparison.png)", "", "## Paired changes versus the frozen primary baseline", "",
              "| Method | Baseline right / candidate wrong | Candidate right / baseline wrong | Both wrong | Net additional correct |", "| --- | ---: | ---: | ---: | ---: |"]
    for method in methods[1:]:
        p = method["paired_primary_vs_baseline"]
        lines.append(f"| {method['id']} | {p['baseline_only_correct']} | {p['candidate_only_correct']} | {p['both_wrong']} | {p['net_additional_correct']} |")
    lines += ["", "## Development selection and stability", "", "| Configuration | Mean validation balanced accuracy | Seed standard deviation | Eligible (all seeds converged) |", "| --- | ---: | ---: | --- |"]
    for group in frozen["groups"]:
        lines.append(f"| {group['group_id']} | {group['mean_validation_balanced_accuracy']:.2%} | {group['seed_std']:.4%} | {group['eligible']} |")
    lines += ["", "Thresholds were fitted on training data. Configuration groups were compared by validation balanced accuracy across declared seeds. The smallest classifier within 0.2 percentage points of the best eligible mean was preferred. MLP deployment always uses seed 42; no seed was selected on test results. All 15 fit attempts, solver warnings and export-parity errors are retained.", "",
              "## Numerical export and implementation boundary", "",
              "Models are plain JSON arrays with training-only feature normalization and a NumPy forward pass. Exported probabilities were checked against the fitted estimator; deployment uses raw logits, not calibrated probabilities. Parameter/multiply counts exclude the eight-feature waveform processing, normalization, control and numerical implementation. Float32 byte counts are illustrations, not evidence of quantized accuracy or FPGA utilization.", "",
              "## Limitations and next gate", "",
              "- The same 421-event source test split was previously reported for charge comparison. This is a reused benchmark, not a fresh blind trial or independent instrument evaluation.",
              "- Only 144 gamma events: one gamma error changes the rate by about 0.69 percentage points. Per-method binomial intervals in the JSON assume independent events, which acquisition metadata does not establish.",
              "- No physical sample rate, calibrated weak-signal/energy result, timing advantage, power saving or customer benefit is demonstrated.",
              "- A primary-threshold accuracy improvement is not necessarily an improvement at the shared validation false-positive target. Preserve both views and paired regressions.",
              f"- Next: use the already-selected **{frozen['preferred_group']}** as a candidate for explicit integer-reference evaluation, with development-only precision selection. If its quality/complexity trade-off is inadequate, investigate on development data rather than optimize to these test mistakes.", "",
              f"Frozen model selection SHA-256: `{result['frozen_sha256']}`.", "",
              "[Experiment protocol](../learned-experiment.md) · [Original conventional baseline](../charge-baseline/README.md) · [Reproduction commands](../../../pulse/README.md)"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.data, args.manifest, args.frozen, args.output)


if __name__ == "__main__":
    main()
