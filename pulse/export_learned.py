"""Package the already-preferred float model and training-only golden vectors."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .baseline import write_json
from .charge import predict
from .features import extract_features
from .models import portable_scores, validate_model
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split


def export_package(frozen_path, data, manifest, output):
    output = Path(output)
    if (output / "preferred-model.json").exists():
        raise ValueError("Export already exists; preserve it and use a fresh output")
    raw = Path(frozen_path).read_bytes()
    frozen = json.loads(raw)
    if hashlib.sha256((Path(manifest) / "summary.json").read_bytes()).hexdigest() != frozen["manifest_summary_sha256"]:
        raise ValueError("Manifest differs from frozen training run")
    preferred = [x for x in frozen["models"] if x["preferred"]]
    if len(preferred) != 1:
        raise ValueError("Exactly one development-preferred model required")
    selected = preferred[0]
    validate_model(selected["model"])
    x, y = load_checked_split(data, manifest, "train")
    features = extract_features(x)
    valid = np.isfinite(features).all(axis=1)
    indices = np.concatenate([np.flatnonzero(valid & (y == label))[:3] for label in (0, 1)])
    if len(indices) != 6:
        raise ValueError("Need three valid training vectors per class")
    reference = portable_scores(features[indices], selected["model"])
    package = {"schema": 1, "id": selected["id"], "frozen_sha256": hashlib.sha256(raw).hexdigest(),
               "model": selected["model"], "primary_threshold": selected["primary_threshold"],
               "validation_budget_threshold": selected["budget_threshold"],
               "scope": "Float64 feature-to-logit reference; neither quantized nor an FPGA design. Raw-waveform features are required separately."}
    restored = json.loads(json.dumps(package, allow_nan=False))
    np.testing.assert_array_equal(reference, portable_scores(features[indices], restored["model"]))
    predictions = predict(reference, package["primary_threshold"])
    vectors = {"frozen_sha256": package["frozen_sha256"], "source_split": "train", "feature_names": package["model"]["feature_names"],
               "vectors": [{"training_row": int(index), "source_label": int(y[index]), "features": features[index].tolist(),
                            "expected_logit": float(score), "expected_primary_prediction": int(prediction)}
                           for index, score, prediction in zip(indices, reference, predictions)],
               "note": "Expected outputs are model outputs, not a promise that every prediction equals its reference label."}
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "preferred-model.json", restored)
    write_json(output / "export-golden.json", vectors)
    print(f"Exported {package['id']} with six training-only golden vectors to {output}")
    return package, vectors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export_package(args.frozen, args.data, args.manifest, args.output)


if __name__ == "__main__":
    main()
