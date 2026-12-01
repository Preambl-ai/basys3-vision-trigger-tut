"""Inventory and audit recorded pulse text files without training a model."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import io
import itertools
import json
from pathlib import Path, PurePosixPath
import platform
import re
import zipfile

import numpy as np

from .download import SOURCE, verify


def read_matrix(payload):
    """One pulse per line; reject inconsistent rows and nonfinite measurements."""
    values = np.loadtxt(io.BytesIO(payload), dtype=np.float64, ndmin=2)
    if not values.size:
        raise ValueError("Empty waveform file")
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite sample or label")
    return values


def pulse_hash(row):
    canonical = np.array(row, dtype="<f8", copy=True)
    canonical[canonical == 0] = 0.0  # Equal numeric zero should have equal identity.
    return hashlib.sha256(canonical.tobytes()).hexdigest()


def split_of(name):
    for part in PurePosixPath(name.replace("\\", "/")).parts:
        if part.lower() in {"train", "test", "validation", "reference_signal", "dataset"}:
            return part.lower()
    return "unspecified"


def label_of(name):
    stem = PurePosixPath(name).stem.lower()
    if "gamma" in stem:
        return "gamma"
    if "neutron" in stem:
        return "neutron"
    return "unspecified"


def label_counterpart(name):
    """The source includes both _Label.txt and _Label.txt.txt filenames."""
    return re.sub(r"_label(?=(?:\.txt)+$)", "", name, flags=re.IGNORECASE)


def compare_identities(identities):
    cross_split = Counter()
    within_group = defaultdict(Counter)
    conflicts = 0
    examples = []
    for digest, occurrences in identities.items():
        if len(occurrences) < 2:
            continue
        partitions = sorted({x["split"] for x in occurrences if x["split"] in {"train", "validation", "test"}})
        pairs = list(itertools.combinations(partitions, 2))
        for pair in pairs:
            cross_split["/".join(pair)] += 1
        groups = defaultdict(set)
        for x in occurrences:
            if x["split"] in {"train", "validation", "test"}:
                group = x["path"].split("/")[:-2]
                groups["/".join(group)].add(x["split"])
        for group, splits in groups.items():
            for pair in itertools.combinations(sorted(splits), 2):
                within_group[group]["/".join(pair)] += 1
        labels = {x["label"] for x in occurrences} - {"unspecified"}
        if len(labels) > 1:
            conflicts += 1
        if (pairs or len(labels) > 1) and len(examples) < 12:
            examples.append({"waveform_sha256": digest, "occurrences": occurrences[:8]})
    return {"unique_waveforms_shared_across_splits": dict(cross_split),
            "within_dataset_group": {k: dict(v) for k,v in sorted(within_group.items())},
            "unique_waveforms_with_conflicting_filename_labels": conflicts,
            "examples": examples}


def inspect_archive(path):
    entries = []
    identities = defaultdict(list)
    previews = []
    arrays = {}
    with zipfile.ZipFile(path) as archive:
        for info in sorted(archive.infolist(), key=lambda x: x.filename):
            if info.is_dir():
                continue
            name = info.filename.replace("\\", "/")
            parts = PurePosixPath(name).parts
            if ".." in parts or name.startswith("/") or (parts and ":" in parts[0]):
                raise ValueError(f"Unsafe archive path: {name}")
            entry = {"path": name, "size_bytes": info.file_size, "compressed_bytes": info.compress_size}
            entries.append(entry)
            if not name.lower().endswith(".txt") or "__MACOSX" in parts or PurePosixPath(name).name.startswith("._"):
                entry["role"] = "not_waveform_text"
                continue
            payload = archive.read(info)
            entry["file_sha256"] = hashlib.sha256(payload).hexdigest()
            values = read_matrix(payload)
            entry["shape"] = list(values.shape)
            entry["split"] = split_of(name)
            if label_counterpart(name) != name:
                labels = values.reshape(-1)
                if values.shape[0] != 1 and values.shape[1] != 1:
                    raise ValueError(f"Label file is not a vector: {name}")
                if not np.isin(labels, [0, 1]).all():
                    raise ValueError(f"Unsupported labels in {name}")
                entry.update(role="labels", label_count=int(labels.size),
                             value_counts={str(int(k)): int(v) for k, v in zip(*np.unique(labels, return_counts=True))})
                arrays[name] = labels
                continue
            entry.update(role="waveforms", pulse_count=int(values.shape[0]), samples_per_pulse=int(values.shape[1]),
                         filename_label=label_of(name), minimum=float(values.min()), maximum=float(values.max()),
                         zero_variance_pulses=int(np.sum(np.ptp(values, axis=1) == 0)))
            local_hashes = Counter()
            for index, row in enumerate(values):
                digest = pulse_hash(row)
                local_hashes[digest] += 1
                identities[digest].append({"path": name, "row": index, "split": entry["split"], "label": entry["filename_label"]})
            entry["duplicate_rows_within_file"] = int(sum(v - 1 for v in local_hashes.values()))
            arrays[name] = values.shape[0]
            if entry["split"] == "train" and entry["filename_label"] != "unspecified" and len(previews) < 6:
                previews.append((name, values[0].copy()))
    label_pairs = []
    for name, labels in arrays.items():
        if isinstance(labels, np.ndarray):
            expected = label_counterpart(name)
            counterpart = next((p for p in arrays if p.lower() == expected.lower()), None)
            count = arrays.get(counterpart)
            matched = isinstance(count, int) and count == labels.size
            label_pairs.append({"labels": name, "waveforms": counterpart, "count_matches": bool(matched)})
    return entries, compare_identities(identities), label_pairs, previews


def make_plot(previews, target):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(previews), 1, figsize=(10, max(3, 2.1 * len(previews))), squeeze=False)
    for ax, (name, row) in zip(axes[:, 0], previews):
        ax.plot(np.arange(row.size), row, linewidth=1)
        ax.set_title(name, fontsize=8, loc="left", wrap=True)
        ax.set_xlabel("Sample index (sample rate not established)")
        ax.set_ylabel("Stored value")
        ax.grid(alpha=.2)
    fig.suptitle("Recorded training pulses — raw values; no model or filtering", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, .97))
    fig.savefig(target, dpi=140)
    plt.close(fig)


def markdown_report(result):
    records = [x for x in result["entries"] if x.get("role") == "waveforms"]
    total = sum(x["pulse_count"] for x in records)
    lines = ["# Public detector-pulse data audit", "", f"**Executed (UTC):** {result['executed_at_utc']}. No training or FPGA inference was performed.", "",
             f"Verified pinned Zenodo record 16730902 (v2). Inspected **{len(records)} waveform files containing {total:,} rows**. Counts include supplied reference/validation copies and are not a count of independent physical events.", "",
             "## File inventory", "", "| File | Split | Rows | Samples/pulse | Filename label | Repeated rows |", "| --- | --- | ---: | ---: | --- | ---: |"]
    for x in records:
        lines.append(f"| {x['path']} | {x['split']} | {x['pulse_count']} | {x['samples_per_pulse']} | {x['filename_label']} | {x['duplicate_rows_within_file']} |")
    lines += ["", "## Split and label checks", "", "Exact numeric waveform identities shared across supplied splits:", ""]
    pairs = result["duplicate_check"]["unique_waveforms_shared_across_splits"]
    lines += [f"- **{k}: {v:,} unique waveform identities.**" for k,v in pairs.items()] or ["- No exact cross-split duplicates detected. This does not establish independent acquisitions."]
    if result["duplicate_check"]["within_dataset_group"]:
        lines += ["", "Overlap within the same source/energy group:", "", "| Group | Train/test | Train/validation | Test/validation |", "| --- | ---: | ---: | ---: |"]
        for group, counts in result["duplicate_check"]["within_dataset_group"].items():
            lines.append(f"| {group} | {counts.get('test/train',0)} | {counts.get('train/validation',0)} | {counts.get('test/validation',0)} |")
    else:
        lines += ["", "**No exact train/validation/test overlap was detected within any individual source/energy group.** The global overlaps above cross group boundaries, so pooling energy subsets without identity grouping can leak waveforms across development and evaluation. They do not show that each supplied within-group split is invalid."]
    lines += ["", f"Conflicting known filename labels for identical waveforms: {result['duplicate_check']['unique_waveforms_with_conflicting_filename_labels']}.", ""]
    for pair in result["label_pairs"]:
        lines.append(f"- Label length matches waveform count: **{pair['count_matches']}** — `{pair['labels']}`.")
    lines += ["", "## Limits and proposed split policy", "",
              "- The source README defines one pulse per line and PuBe validation labels as 1 = gamma, 0 = neutron. Train/test class labels here are inferred from filenames; label quality still depends on the source experiment.",
              "- The record describes time-of-flight ground truth for PuBe. This audit verifies file structure and counts, not independent experimental truth or every row's label.",
              "- Acquisition/session identities, sample rate, ADC scaling, physical energy calibration and independence of neighbouring events are not established by these matrices. No cross-session or hardware-bandwidth claim is justified.",
              "- Proposed first baseline: use the PuBe 2.0 MeV group alone, retain its supplied split roles, verify label alignment and publish a split manifest. No exact overlap was found within that group. Do not add its full `Dataset` matrix as additional training data: it is the parent pool, not an independent acquisition.",
              "- Before pooling groups or claiming energy-transfer generalization, assign each exact waveform identity to one development/evaluation role and audit related acquisitions. Preserve test for evaluation and exclude its identities from development. Obtain more data if the remaining information cannot support the desired claim.",
              "- Remove or group exact duplicate identities before selecting development splits. Record all exclusions; inspect provenance before treating different energy subsets as independent domains.",
              "- These checks detect exact numeric duplicates, not shifted, rescaled or physically related pulses. An absence of matches is not proof of independent events.",
              "- Weak-signal analysis needs a documented strength proxy or original calibration; do not call an arbitrary amplitude bin an energy measurement.",
              "- The next task is to decide a leakage-safe subset and split manifest, then implement a conventional pulse-shape baseline. No trained model or new classifier score is reported here.", "",
              "## Reproduce", "", "```powershell", ".\\.venv-pulse\\Scripts\\python.exe -m pulse.download", ".\\.venv-pulse\\Scripts\\python.exe -m pulse.audit", "```", "",
              "[Source record and license](https://zenodo.org/records/16730902) · [Author methods](https://github.com/HaoranLiu507/PulseShapeDiscrimination)", "",
              "The full machine-readable audit records archive hashes, file hashes, counts, environment and duplicate examples. Original data stays in ignored local storage. Raw values in the preview have no physical units assigned by this audit."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/pulse/zenodo-16730902"))
    parser.add_argument("--output", type=Path, default=Path("runs/pulse-audit"))
    args = parser.parse_args()
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    verified = {x["name"]: verify(args.input / x["name"], x) for x in source["files"]}
    entries, duplicates, labels, previews = inspect_archive(args.input / "Datasets.zip")
    code_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(__file__).with_name("download.py"), SOURCE)}
    result = {"executed_at_utc": datetime.now(timezone.utc).isoformat(), "audit_source_sha256": code_hashes, "source": source, "verified_files": verified, "environment": {"python": platform.python_version(), "numpy": np.__version__},
              "entries": entries, "duplicate_check": duplicates, "label_pairs": labels}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.output / "report.md").write_text(markdown_report(result), encoding="utf-8")
    if previews:
        make_plot(previews, args.output / "pulse-preview.png")
    print(f"Audited {len(entries)} archive entries. Report: {args.output / 'report.md'}")
    if any(not x["count_matches"] for x in labels):
        raise SystemExit("Label count mismatch: inspect the report before proceeding.")


if __name__ == "__main__":
    main()
