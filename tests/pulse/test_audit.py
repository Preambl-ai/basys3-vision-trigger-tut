import hashlib
import zipfile

import numpy as np
import pytest

from pulse.audit import compare_identities, inspect_archive, label_counterpart, pulse_hash, read_matrix
from pulse.download import verify


def test_numeric_identity_is_format_independent_and_normalizes_zero():
    assert pulse_hash(read_matrix(b"1 0 -2\n")[0]) == pulse_hash(read_matrix(b"1.0 -0.0 -2.0\n")[0])
    assert pulse_hash(np.array([1, 0, -2])) != pulse_hash(np.array([1, 0, -3]))


@pytest.mark.parametrize("payload", [b"1 2\n3\n", b"1 nan\n", b"inf 2\n"])
def test_invalid_samples_are_rejected(payload):
    with pytest.raises(ValueError):
        read_matrix(payload)


def test_checksum_rejects_changed_download(tmp_path):
    path = tmp_path / "data.txt"
    path.write_bytes(b"original")
    expected = {"name": "data.txt", "size_bytes": 8, "md5": hashlib.md5(b"original", usedforsecurity=False).hexdigest()}
    verify(path, expected)
    path.write_bytes(b"changed!")
    with pytest.raises(ValueError, match="checksum"):
        verify(path, expected)


def test_archive_finds_leakage_and_label_pairs(tmp_path):
    archive = tmp_path / "pulses.zip"
    with zipfile.ZipFile(archive, "w") as target:
        target.writestr("set/Train/gamma_train.txt", "1 2 3\n4 5 6\n")
        target.writestr("set/Test/neutron_test.txt", "1.0 2.0 3.0\n")
        target.writestr("set/Validation/events.txt", "1 2 3\n4 5 6\n")
        target.writestr("set/Validation/events_Label.txt", "1\n1\n")
        target.writestr("set/Dataset/events.txt.txt", "1 2 3\n")
        target.writestr("set/Dataset/events_Label.txt.txt", "1\n")
    entries, duplicates, pairs, _ = inspect_archive(archive)
    assert duplicates["unique_waveforms_shared_across_splits"] == {"test/train": 1, "test/validation": 1, "train/validation": 2}
    assert duplicates["unique_waveforms_with_conflicting_filename_labels"] == 1
    assert duplicates["within_dataset_group"]["set"]["test/train"] == 1
    assert len(pairs) == 2 and all(p["count_matches"] for p in pairs)
    assert sum(e.get("role") == "labels" for e in entries) == 2


def test_label_length_mismatch_is_visible(tmp_path):
    archive = tmp_path / "pulses.zip"
    with zipfile.ZipFile(archive, "w") as target:
        target.writestr("Validation/events.txt", "1 2\n3 4\n")
        target.writestr("Validation/events_Label.txt", "1\n")
    _, _, pairs, _ = inspect_archive(archive)
    assert not pairs[0]["count_matches"]


def test_archive_traversal_is_rejected_without_extraction(tmp_path):
    archive = tmp_path / "pulses.zip"
    with zipfile.ZipFile(archive, "w") as target:
        target.writestr("../Train/gamma.txt", "1 2\n")
    with pytest.raises(ValueError, match="Unsafe archive path"):
        inspect_archive(archive)
    assert not (tmp_path / "Train").exists()


def test_repeated_occurrences_do_not_inflate_cross_split_identity_count():
    identities = {"one": [{"split": "train", "label": "gamma", "path": "set/Train/gamma.txt"}] * 5 + [{"split": "test", "label": "gamma", "path": "set/Test/gamma.txt"}] * 3}
    assert compare_identities(identities)["unique_waveforms_shared_across_splits"] == {"test/train": 1}


def test_cross_group_overlap_is_not_reported_as_within_group_overlap():
    identities = {"one": [{"split": "train", "label": "gamma", "path": "energy2/Train/gamma.txt"},
                          {"split": "test", "label": "gamma", "path": "energy3/Test/gamma.txt"}]}
    result = compare_identities(identities)
    assert result["unique_waveforms_shared_across_splits"] == {"test/train": 1}
    assert result["within_dataset_group"] == {}


@pytest.mark.parametrize("name,expected", [("x_Label.txt", "x.txt"), ("x_Label.txt.txt", "x.txt.txt"), ("gamma.txt", "gamma.txt")])
def test_label_filename_variants(name, expected):
    assert label_counterpart(name) == expected
