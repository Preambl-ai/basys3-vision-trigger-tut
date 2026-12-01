"""Verify the PuBe 2.0 MeV labels and publish a reproducible split manifest."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

from .audit import pulse_hash, read_matrix
from .download import SOURCE, verify

GROUP = "PuBe/NE213A_PbBe_2.0MeV_21001"
STEM = "NE213A_PbBe_2.0MeV_21001"
DEFAULT_DATA = Path("data/raw/pulse/zenodo-16730902")
DEFAULT_MANIFEST = Path("data/processed/pulse/pube-2mev")


def identity_hash(row):
    """Match the split files' six-decimal serialization, not raw binary roundoff."""
    return pulse_hash(np.round(np.asarray(row, dtype=np.float64), decimals=6))


def paths_for(split):
    if split not in {"train", "validation", "test"}:
        raise ValueError(f"Unsupported split: {split}")
    if split == "validation":
        return [f"{GROUP}/Validation/{STEM}_Validation.txt", f"{GROUP}/Validation/{STEM}_Validation_Label.txt"]
    return [f"{GROUP}/{split.title()}/{STEM}_{name}_{split}.txt" for name in ("gamma", "neutron")]


def read_split(archive, split):
    """Read only the requested split. Labels use source coding: neutron=0, gamma=1."""
    paths = paths_for(split)
    matrices = [read_matrix(archive.read(path)) for path in paths]
    if split == "validation":
        x, labels = matrices
        if labels.shape[0] != 1 and labels.shape[1] != 1:
            raise ValueError("Validation labels must be a vector")
        y = labels.reshape(-1)
        origins = [(paths[0], index) for index in range(len(x))]
    else:
        x = np.concatenate(matrices)
        y = np.concatenate([np.full(len(m), label) for m, label in zip(matrices, (1, 0))])
        origins = [(path, index) for path, matrix in zip(paths, matrices) for index in range(len(matrix))]
    if len(x) != len(y) or not np.isin(y, [0, 1]).all():
        raise ValueError(f"Invalid {split} labels")
    return x, y.astype(np.int8), origins


def verify_partition(parent, labels, splits):
    """Match every row to the labelled parent; reject conflicts, overlap and omissions."""
    labels = np.asarray(labels).reshape(-1)
    if len(labels) != len(parent) or not np.isin(labels, [0, 1]).all():
        raise ValueError("Invalid parent labels")
    parent_index = {}
    for index, row in enumerate(parent):
        digest = identity_hash(row)
        if digest in parent_index:
            raise ValueError("Parent contains duplicate waveform identities")
        parent_index[digest] = (index, int(labels[index]))
    seen = set()
    records = []
    counts = {}
    for split in ("train", "validation", "test"):
        x, y, origins = splits[split]
        if len(x) != len(y) or len(x) != len(origins) or not np.isin(y, [0, 1]).all():
            raise ValueError(f"Malformed {split}")
        if x.shape[1] != parent.shape[1]:
            raise ValueError("Inconsistent waveform length")
        for index, (row, label, origin) in enumerate(zip(x, y, origins)):
            digest = identity_hash(row)
            if digest not in parent_index:
                raise ValueError(f"{split} row {index} not found in parent")
            parent_row, reference_label = parent_index[digest]
            if not np.allclose(row, parent[parent_row], rtol=0, atol=0.51e-6):
                raise ValueError("Matched identity exceeds serialization precision tolerance")
            if int(label) != reference_label:
                raise ValueError(f"{split} row {index} disagrees with parent label")
            if digest in seen:
                raise ValueError("Duplicate waveform within/across split roles")
            seen.add(digest)
            records.append({"split": split, "split_row": index, "source_file": origin[0], "source_row": origin[1],
                            "parent_row": parent_row, "label": int(label), "waveform_sha256": pulse_hash(row), "identity_sha256": digest})
        counts[split] = {"rows": len(x), "neutron": int(np.sum(y == 0)), "gamma": int(np.sum(y == 1))}
    if len(seen) != len(parent):
        raise ValueError("Supplied splits do not partition the complete parent pool")
    return records, counts


def prepare(data=DEFAULT_DATA, output=DEFAULT_MANIFEST):
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    archive_spec = next(x for x in source["files"] if x["name"] == "Datasets.zip")
    archive_path = Path(data) / "Datasets.zip"
    digests = verify(archive_path, archive_spec)
    with zipfile.ZipFile(archive_path) as archive:
        parent_path = f"{GROUP}/Dataset/{STEM}_Dataset.txt.txt"
        parent_label_path = f"{GROUP}/Dataset/{STEM}_Dataset_Label.txt.txt"
        parent = read_matrix(archive.read(parent_path))
        raw_labels = read_matrix(archive.read(parent_label_path))
        if raw_labels.shape[0] != 1 and raw_labels.shape[1] != 1:
            raise ValueError("Parent labels must be a vector")
        splits = {name: read_split(archive, name) for name in ("train", "validation", "test")}
        records, counts = verify_partition(parent, raw_labels.reshape(-1), splits)
        files = [parent_path, parent_label_path] + [p for name in splits for p in paths_for(name)]
        file_hashes = {p: hashlib.sha256(archive.read(p)).hexdigest() for p in files}
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    packed = gzip.compress(buffer.getvalue().encode("utf-8"), mtime=0)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "events.csv.gz").write_bytes(packed)
    summary = {"source_record": source["record_url"], "group": GROUP, "labels": {"0": "neutron", "1": "gamma"},
               "archive_hashes": digests, "source_file_sha256": file_hashes, "samples_per_pulse": int(parent.shape[1]),
               "counts": counts, "total_unique_waveform_identities": len(records), "parent_label_matches": len(records),
               "exact_split_overlap": 0, "manifest_sha256": hashlib.sha256(packed).hexdigest(),
               "identity_rule": "float64 samples rounded to 6 decimal places; original waveform hash also retained; parent matches require absolute difference <= 0.51e-6 and unique identities",
               "row_order": "source order; gamma then neutron in class-separated files; validation file order",
               "limitations": "Waveform identity/label alignment is verified; physical event independence and original experimental labels are not independently established."}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def load_checked_split(data, manifest, split):
    """Verify manifest/inputs, then load one split without reading other split matrices."""
    manifest = Path(manifest)
    summary = json.loads((manifest / "summary.json").read_text(encoding="utf-8"))
    packed = (manifest / "events.csv.gz").read_bytes()
    if hashlib.sha256(packed).hexdigest() != summary["manifest_sha256"] or summary["group"] != GROUP:
        raise ValueError("Manifest integrity/group mismatch")
    rows = [r for r in csv.DictReader(io.StringIO(gzip.decompress(packed).decode("utf-8"))) if r["split"] == split]
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    spec = next(x for x in source["files"] if x["name"] == "Datasets.zip")
    archive_path = Path(data) / "Datasets.zip"
    verify(archive_path, spec)
    with zipfile.ZipFile(archive_path) as archive:
        for path in paths_for(split):
            if hashlib.sha256(archive.read(path)).hexdigest() != summary["source_file_sha256"][path]:
                raise ValueError("Input file hash mismatch")
        x, y, _ = read_split(archive, split)
    if len(rows) != len(x):
        raise ValueError("Manifest row count mismatch")
    for index, (row, label, record) in enumerate(zip(x, y, rows)):
        if int(record["split_row"]) != index or int(record["label"]) != label or record["waveform_sha256"] != pulse_hash(row):
            raise ValueError("Manifest waveform/label alignment mismatch")
    return x, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    summary = prepare(args.data, args.output)
    print(json.dumps({"counts": summary["counts"], "label_matches": summary["parent_label_matches"],
                      "exact_overlap": summary["exact_split_overlap"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
