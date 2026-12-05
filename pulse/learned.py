"""Fit small pulse classifiers using development data only, then freeze decisions."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from .baseline import write_json
from .charge import Gates, charge_scores, fit_threshold, integrate, metrics, predict
from .features import FeatureSpec, extract_features
from .models import fit_model, portable_scores
from .operating import threshold_at_gamma_budget
from .splits import DEFAULT_DATA, DEFAULT_MANIFEST, load_checked_split

PROTOCOL = Path(__file__).with_name("learned-protocol.json")


def summarize_groups(trials):
    grouped = defaultdict(list)
    for trial in trials:
        grouped[trial["group_id"]].append(trial)
    groups = []
    for group_id, rows in grouped.items():
        quality = np.asarray([x["validation"]["balanced_accuracy"] for x in rows])
        groups.append({"group_id": group_id, "family": rows[0]["family"], "config": rows[0]["config"],
                       "mean_validation_balanced_accuracy": float(quality.mean()), "seed_std": float(quality.std()),
                       "seed_min": float(quality.min()), "seed_max": float(quality.max()), "seeds": [x["seed"] for x in rows],
                       "eligible": all(x["fit"]["converged"] for x in rows),
                       "classifier_parameters": rows[0]["fit"]["classifier_parameters"]})
    return groups


def select_groups(groups):
    eligible = [x for x in groups if x["eligible"]]
    if not eligible:
        raise ValueError("No fully converged configuration is eligible")
    best = max(x["mean_validation_balanced_accuracy"] for x in eligible)
    near = [x for x in eligible if x["mean_validation_balanced_accuracy"] >= best - .002]
    preferred = min(near, key=lambda x: x["classifier_parameters"])
    representatives = []
    for family in ("logistic", "mlp"):
        family_groups = [x for x in eligible if x["family"] == family]
        if family_groups:
            representatives.append(max(family_groups, key=lambda x: x["mean_validation_balanced_accuracy"])["group_id"])
    if preferred["group_id"] not in representatives:
        representatives.append(preferred["group_id"])
    return preferred["group_id"], representatives


def train(data, manifest, output, protocol_path=PROTOCOL):
    output = Path(output)
    if (output / "frozen.json").exists() or (output / "started.json").exists():
        raise ValueError("Run directory already used; preserve it and choose a fresh output")
    protocol_bytes = Path(protocol_path).read_bytes()
    protocol = json.loads(protocol_bytes)
    expected = FeatureSpec()
    if protocol["features"]["tail_starts"] != list(expected.tail_starts) or any(protocol["features"][k] != getattr(expected,k) for k in ("baseline_samples","pre_peak","end_after_peak")):
        raise ValueError("Protocol feature definition differs from implementation")
    summary_bytes = (Path(manifest) / "summary.json").read_bytes()
    baseline_path = Path(protocol["baseline_selection"])
    baseline_bytes = baseline_path.read_bytes()
    baseline = json.loads(baseline_bytes)
    if hashlib.sha256(summary_bytes).hexdigest() != baseline["manifest_summary_sha256"]:
        raise ValueError("Manifest differs from frozen conventional baseline")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "started.json", {"started_at_utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest()})
    train_x, train_y = load_checked_split(data, manifest, "train")
    val_x, val_y = load_checked_split(data, manifest, "validation")
    features_train, features_val = extract_features(train_x), extract_features(val_x)
    b = baseline["selected"]
    baseline_val_scores = b["direction"] * charge_scores(integrate(val_x, b["gates"]["baseline_samples"]), Gates(**b["gates"]))
    del train_x, val_x
    trials, exports = [], {}
    grid = [("logistic", f"logistic_c{c:g}", {"C":c}, [42]) for c in protocol["logistic"]["C"]]
    grid += [("mlp", f"mlp_w{width}_a{alpha:g}", {"width":width,"alpha":alpha}, protocol["mlp"]["seeds"])
             for width in protocol["mlp"]["hidden_widths"] for alpha in protocol["mlp"]["alpha"]]
    for family, group_id, config, seeds in grid:
        for seed in seeds:
            trial_id = f"{group_id}_seed{seed}"
            print(f"Fitting {trial_id}", flush=True)
            model, fit = fit_model(features_train, train_y, family, config, seed, protocol)
            train_scores, val_scores = portable_scores(features_train,model), portable_scores(features_val,model)
            threshold = fit_threshold(train_scores,train_y)
            trial = {"trial_id":trial_id,"group_id":group_id,"family":family,"config":config,"seed":seed,"fit":fit,"threshold":threshold,
                     "train":metrics(train_y,predict(train_scores,threshold)),"validation":metrics(val_y,predict(val_scores,threshold))}
            trials.append(trial)
            exports[trial_id] = model
            write_json(output / "trials.json",trials)
    groups = summarize_groups(trials)
    preferred, chosen_groups = select_groups(groups)
    frozen_models = []
    for group_id in chosen_groups:
        group = next(x for x in groups if x["group_id"]==group_id)
        seed = protocol["mlp"]["deployment_seed"] if group["family"]=="mlp" else 42
        trial_id = f"{group_id}_seed{seed}"
        trial = next(x for x in trials if x["trial_id"]==trial_id)
        model = exports[trial_id]
        val_scores = portable_scores(features_val,model)
        budget_threshold = threshold_at_gamma_budget(val_scores,val_y,protocol["comparison_validation_gamma_fpr_budget"])
        frozen_models.append({"id":trial_id,"group_id":group_id,"preferred":group_id==preferred,"model":model,
                              "primary_threshold":trial["threshold"],"budget_threshold":budget_threshold,"fit":trial["fit"],
                              "validation_primary":trial["validation"],"validation_budget":metrics(val_y,predict(val_scores,budget_threshold))})
    source_paths = [Path(__file__), Path(__file__).with_name("models.py"),Path(__file__).with_name("features.py"),Path(__file__).with_name("operating.py"),Path(__file__).with_name("charge.py"),Path(__file__).with_name("splits.py")]
    try:
        revision = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    except (OSError,subprocess.CalledProcessError):
        revision = "unavailable"
    frozen = {"schema":1,"frozen_at_utc":datetime.now(timezone.utc).isoformat(),"protocol":protocol,
              "protocol_sha256":hashlib.sha256(protocol_bytes).hexdigest(),"source_commit":revision,
              "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths},
              "manifest_summary_sha256":hashlib.sha256(summary_bytes).hexdigest(),"baseline_selection_sha256":hashlib.sha256(baseline_bytes).hexdigest(),
              "environment":{"python":platform.python_version(),**{p:version(p) for p in ("numpy","scipy","scikit-learn","threadpoolctl")}},
              "preferred_group":preferred,"groups":groups,"models":frozen_models,
              "baseline_budget_threshold":threshold_at_gamma_budget(baseline_val_scores,val_y,protocol["comparison_validation_gamma_fpr_budget"]),
              "test_used_for_selection":False}
    write_json(output / "frozen.json",frozen)
    print(json.dumps({"preferred":preferred,"evaluatable_models":[x["id"] for x in frozen_models],"trial_count":len(trials),"frozen":str(output/'frozen.json')},indent=2))
    return frozen


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=DEFAULT_DATA)
    parser.add_argument("--manifest",type=Path,default=DEFAULT_MANIFEST)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    train(args.data,args.manifest,args.output)


if __name__=="__main__":
    main()
