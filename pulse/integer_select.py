"""Choose integer precision using development data only, then freeze its image."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from .baseline import write_json
from .charge import metrics, predict
from .folded import BANKS, check_folding, fold_banks, load_sources
from .integer_core import infer_bounded, infer_unbounded
from .integer_input import InputFormat, preprocess, training_range_exponent
from .integer_parameters import decode_packet, encode_packet, quantize_bank
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split


def comparison(labels, predictions, floating_predictions):
    quality, reference = metrics(labels, predictions), metrics(labels, floating_predictions)
    return {"integer": quality, "floating": reference,
            "prediction_agreement": float(np.mean(predictions == floating_predictions)),
            "balanced_accuracy_loss": reference["balanced_accuracy"] - quality["balanced_accuracy"],
            "gamma_fpr_increase": quality["gamma_false_positive_rate"] - reference["gamma_false_positive_rate"],
            "additional_rejections": quality["rejected"] - reference["rejected"]}


def passes_gates(comparisons, gates):
    return all(x["balanced_accuracy_loss"] <= gates["maximum_balanced_accuracy_loss"]
               and x["gamma_fpr_increase"] <= gates["maximum_gamma_fpr_increase"]
               and x["prediction_agreement"] >= gates["minimum_prediction_agreement"]
               and x["additional_rejections"] <= gates["maximum_additional_rejections"] for x in comparisons.values())


def choose_candidate(candidates):
    eligible = [x for x in candidates if x["eligible"]]
    if not eligible:
        return None
    return min(eligible, key=lambda x: (x["nominal_storage_bits"], x["format"]["sample_bits"], x["coefficient_bits"]))


def select(data, manifest, output):
    output = Path(output)
    if (output / "started.json").exists() or (output / "frozen.json").exists():
        raise ValueError("Precision run already used; preserve it and choose a new output")
    sources = load_sources()
    protocol = sources["protocol"]
    manifest_bytes = (Path(manifest) / "summary.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != sources["learned_freeze"]["manifest_summary_sha256"]:
        raise ValueError("Manifest changed from the learned experiment")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "started.json", {"started_at_utc": datetime.now(timezone.utc).isoformat(), "source_hashes": sources["hashes"]})
    x_train, y_train = load_checked_split(data, manifest, "train")
    x_val, y_val = load_checked_split(data, manifest, "validation")
    exponent = training_range_exponent(x_train)
    float_banks = fold_banks(sources["preferred_model"], sources["learned_freeze"], sources["baseline_selection"])
    references, algebra = {}, {}
    for split, x in (("train", x_train), ("validation", x_val)):
        margins, checks = check_folding(x, sources, float_banks)
        references[split] = {name: predict(value, 0) for name, value in margins.items()}
        algebra[split] = checks
    candidates = []
    for sample_bits in protocol["sample_bit_candidates"]:
        fmt = InputFormat(sample_bits, sample_bits - 1 - exponent)
        try:
            fmt.validate()
            train_statistics, val_statistics = preprocess(x_train, fmt), preprocess(x_val, fmt)
        except (ValueError, ArithmeticError) as error:
            for coefficient_bits in protocol["coefficient_bit_candidates"]:
                candidates.append({"format": asdict(fmt), "coefficient_bits": coefficient_bits, "eligible": False, "error": str(error)})
            write_json(output / "candidates.json", candidates)
            continue
        for coefficient_bits in protocol["coefficient_bit_candidates"]:
            print(f"Checking input={sample_bits} bits, coefficients={coefficient_bits} bits", flush=True)
            candidate = {"format": asdict(fmt), "coefficient_bits": coefficient_bits,
                         "nominal_storage_bits": 1001 * sample_bits + 36 * coefficient_bits}
            try:
                banks = {name: quantize_bank(values, coefficient_bits, fmt) for name, values in float_banks.items()}
                development = {}
                for split, statistics, labels in (("train", train_statistics, y_train), ("validation", val_statistics, y_val)):
                    development[split] = {name: comparison(labels, infer_bounded(statistics, bank["coefficients"], coefficient_bits)["predictions"], references[split][name])
                                          for name, bank in banks.items()}
                candidate.update(banks=banks, development=development,
                                 required_shared_accumulator_bits=max(b["bounds"]["required_accumulator_bits"] for b in banks.values()),
                                 eligible=passes_gates(development["validation"], protocol["validation_gates_all_four_banks"]))
            except (ValueError, ArithmeticError) as error:
                candidate.update(eligible=False, error=str(error))
            candidates.append(candidate)
            write_json(output / "candidates.json", candidates)
    selected = choose_candidate(candidates)
    if selected is None:
        write_json(output / "failure.json", {"reason": "No predeclared format passed every development gate", "algebra_checks": algebra, "test_accessed": False})
        raise ValueError("No acceptable integer format; test has not been accessed")
    fmt = InputFormat(**selected["format"])
    oracle_checks = {}
    for split, x in (("train", x_train), ("validation", x_val)):
        statistics = preprocess(x, fmt)
        for name, bank in selected["banks"].items():
            bounded = infer_bounded(statistics, bank["coefficients"], selected["coefficient_bits"])
            oracle = infer_unbounded(statistics, bank["coefficients"])
            np.testing.assert_array_equal(bounded["margins"], oracle["margins"])
            np.testing.assert_array_equal(bounded["predictions"], oracle["predictions"])
        oracle_checks[split] = {"rows": len(x), "banks": 4, "exact_margin_and_label_match": True}
    packet = encode_packet(selected["banks"], fmt, selected["coefficient_bits"], sources["hashes"]["preferred_model"])
    decoded = decode_packet(packet, sources["hashes"]["preferred_model"])
    assert all(decoded["banks"][n]["coefficients"] == selected["banks"][n]["coefficients"] for n in BANKS)
    (output / "parameters.bin").write_bytes(packet)
    source_names = ("folded.py", "integer_input.py", "integer_parameters.py", "integer_core.py", "integer_select.py", "charge.py", "features.py", "models.py", "splits.py")
    frozen = {"schema": 1, "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "protocol": protocol,
              "source_hashes": sources["hashes"], "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
              "implementation_sha256": {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in source_names},
              "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "environment": {"python": platform.python_version(), "numpy": np.__version__},
              "training_range_exponent": exponent, "training_max_absolute_sample": float(np.max(np.abs(x_train))),
              "supported_nominal_range": [-float(2.**exponent), float(2.**exponent)],
              "float_folded_banks": {n: v.tolist() for n, v in float_banks.items()}, "algebra_checks": algebra,
              "selected": selected, "oracle_checks": oracle_checks, "parameter_packet_sha256": hashlib.sha256(packet).hexdigest(),
              "parameter_packet_bytes": len(packet), "candidate_count": len(candidates), "test_used_for_selection": False}
    write_json(output / "frozen.json", frozen)
    print(json.dumps({"selected_format": asdict(fmt), "coefficient_bits": selected["coefficient_bits"],
                      "accumulator_bits": selected["required_shared_accumulator_bits"], "eligible_candidates": sum(x["eligible"] for x in candidates),
                      "packet_bytes": len(packet), "frozen": str(output / "frozen.json")}, indent=2))
    return frozen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    select(args.data, args.manifest, args.output)


if __name__ == "__main__":
    main()
