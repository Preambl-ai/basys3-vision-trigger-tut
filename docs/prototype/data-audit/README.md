# Public detector-pulse data audit

[Prototype plan](../README.md) · [Current state](../CURRENT_STATE.md) · [Audit tools and reproduction](../../../pulse/README.md)

**Read first:** this is a data-quality milestone, not model training. The proposed next baseline uses one source/energy group at a time. Identical waveforms were found across different energy groups, so pooling them naively can inflate test performance. No exact train/validation/test overlap was detected within an individual group.

![Six recorded training pulses, showing stored values against sample index](pulse-preview.png)

[Machine-readable inventory, checksums and duplicate examples](audit.json)

The preview is derived from the cited dataset. The deposit declares MIT licensing; the [source project's license notice](SOURCE-LICENSE.txt) is retained for attribution.

**Executed (UTC):** 2026-12-01T08:20:29.595934+00:00. No training or FPGA inference was performed.

Verified pinned Zenodo record 16730902 (v2). Inspected **39 waveform files containing 127,822 rows**. Counts include supplied reference/validation copies and are not a count of independent physical events.

## File inventory

| File | Split | Rows | Samples/pulse | Filename label | Repeated rows |
| --- | --- | ---: | ---: | --- | ---: |
| AmBe/Reference_signal/EJ299_33_AmBe_9414_gamma_ref.txt | reference_signal | 1 | 280 | gamma | 0 |
| AmBe/Reference_signal/EJ299_33_AmBe_9414_neutron_ref.txt | reference_signal | 1 | 280 | neutron | 0 |
| AmBe/Test/EJ299_33_AmBe_9414_gamma_test.txt | test | 5136 | 280 | gamma | 0 |
| AmBe/Test/EJ299_33_AmBe_9414_neutron_test.txt | test | 1454 | 280 | neutron | 0 |
| AmBe/Train/EJ299_33_AmBe_9414_gamma_train.txt | train | 2201 | 280 | gamma | 0 |
| AmBe/Train/EJ299_33_AmBe_9414_neutron_train.txt | train | 623 | 280 | neutron | 0 |
| AmBe/Validation/EJ299_33_AmBe_9414.txt | validation | 9414 | 280 | unspecified | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Dataset/NE213A_PbBe_2.0MeV_21001_Dataset.txt.txt | dataset | 21001 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Reference_signal/NE213A_PbBe_2.0MeV_21001_gamma_ref.txt | reference_signal | 1 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Reference_signal/NE213A_PbBe_2.0MeV_21001_neutron_ref.txt | reference_signal | 1 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Test/NE213A_PbBe_2.0MeV_21001_gamma_test.txt | test | 144 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Test/NE213A_PbBe_2.0MeV_21001_neutron_test.txt | test | 277 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Train/NE213A_PbBe_2.0MeV_21001_gamma_train.txt | train | 1291 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Train/NE213A_PbBe_2.0MeV_21001_neutron_train.txt | train | 2487 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_2.0MeV_21001/Validation/NE213A_PbBe_2.0MeV_21001_Validation.txt | validation | 16802 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Dataset/NE213A_PbBe_3.0MeV_16520_Dataset.txt.txt | dataset | 16520 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Reference_signal/NE213A_PbBe_3.0MeV_16520_gamma_ref.txt | reference_signal | 1 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Reference_signal/NE213A_PbBe_3.0MeV_16520_neutron_ref.txt | reference_signal | 1 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Test/NE213A_PbBe_3.0MeV_16520_gamma_test.txt | test | 99 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Test/NE213A_PbBe_3.0MeV_16520_neutron_test.txt | test | 233 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Train/NE213A_PbBe_3.0MeV_16520_gamma_train.txt | train | 884 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Train/NE213A_PbBe_3.0MeV_16520_neutron_train.txt | train | 2088 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_3.0MeV_16520/Validation/NE213A_PbBe_3.0MeV_16520_Validation.txt | validation | 13216 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Dataset/NE213A_PbBe_4.0MeV_11434_Dataset.txt.txt | dataset | 11434 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Reference_signal/NE213A_PbBe_4.0MeV_11434_gamma_ref.txt | reference_signal | 1 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Reference_signal/NE213A_PbBe_4.0MeV_11434_neutron_ref.txt | reference_signal | 1 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Test/NE213A_PbBe_4.0MeV_11434_gamma_test.txt | test | 66 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Test/NE213A_PbBe_4.0MeV_11434_neutron_test.txt | test | 163 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Train/NE213A_PbBe_4.0MeV_11434_gamma_train.txt | train | 592 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Train/NE213A_PbBe_4.0MeV_11434_neutron_train.txt | train | 1465 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_4.0MeV_11434/Validation/NE213A_PbBe_4.0MeV_11434_Validation.txt | validation | 9148 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Dataset/NE213A_PbBe_5.0MeV_5537_Dataset.txt.txt | dataset | 5537 | 1001 | unspecified | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Reference_signal/NE213A_PbBe_5.0MeV_5537_gamma_ref.txt | reference_signal | 1 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Reference_signal/NE213A_PbBe_5.0MeV_5537_neutron_ref.txt | reference_signal | 1 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Test/NE213A_PbBe_5.0MeV_5537_gamma_test.txt | test | 41 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Test/NE213A_PbBe_5.0MeV_5537_neutron_test.txt | test | 71 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Train/NE213A_PbBe_5.0MeV_5537_gamma_train.txt | train | 364 | 1001 | gamma | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Train/NE213A_PbBe_5.0MeV_5537_neutron_train.txt | train | 630 | 1001 | neutron | 0 |
| PuBe/NE213A_PbBe_5.0MeV_5537/Validation/NE213A_PbBe_5.0MeV_5537_Validation.txt | validation | 4431 | 1001 | unspecified | 0 |

## Split and label checks

Exact numeric waveform identities shared across supplied splits:

- **train/validation: 7,079 unique waveform identities.**
- **test/train: 340 unique waveform identities.**
- **test/validation: 918 unique waveform identities.**

**No exact train/validation/test overlap was detected within any individual source/energy group.** The global overlaps above cross group boundaries, so pooling energy subsets without identity grouping can leak waveforms across development and evaluation. They do not show that each supplied within-group split is invalid.

Conflicting known filename labels for identical waveforms: 0.

- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_2.0MeV_21001/Dataset/NE213A_PbBe_2.0MeV_21001_Dataset_Label.txt.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_2.0MeV_21001/Validation/NE213A_PbBe_2.0MeV_21001_Validation_Label.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_3.0MeV_16520/Dataset/NE213A_PbBe_3.0MeV_16520_Dataset_Label.txt.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_3.0MeV_16520/Validation/NE213A_PbBe_3.0MeV_16520_Validation_Label.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_4.0MeV_11434/Dataset/NE213A_PbBe_4.0MeV_11434_Dataset_Label.txt.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_4.0MeV_11434/Validation/NE213A_PbBe_4.0MeV_11434_Validation_Label.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_5.0MeV_5537/Dataset/NE213A_PbBe_5.0MeV_5537_Dataset_Label.txt.txt`.
- Label length matches waveform count: **True** — `PuBe/NE213A_PbBe_5.0MeV_5537/Validation/NE213A_PbBe_5.0MeV_5537_Validation_Label.txt`.

## Limits and proposed split policy

- The source README defines one pulse per line and PuBe validation labels as 1 = gamma, 0 = neutron. Train/test class labels here are inferred from filenames; label quality still depends on the source experiment.
- The record describes time-of-flight ground truth for PuBe. This audit verifies file structure and counts, not independent experimental truth or every row's label.
- Acquisition/session identities, sample rate, ADC scaling, physical energy calibration and independence of neighbouring events are not established by these matrices. No cross-session or hardware-bandwidth claim is justified.
- Proposed first baseline: use the PuBe 2.0 MeV group alone, retain its supplied split roles, verify label alignment and publish a split manifest. No exact overlap was found within that group. Do not add its full `Dataset` matrix as additional training data: it is the parent pool, not an independent acquisition.
- Before pooling groups or claiming energy-transfer generalization, assign each exact waveform identity to one development/evaluation role and audit related acquisitions. Preserve test for evaluation and exclude its identities from development. Obtain more data if the remaining information cannot support the desired claim.
- Remove or group exact duplicate identities before selecting development splits. Record all exclusions; inspect provenance before treating different energy subsets as independent domains.
- These checks detect exact numeric duplicates, not shifted, rescaled or physically related pulses. An absence of matches is not proof of independent events.
- Weak-signal analysis needs a documented strength proxy or original calibration; do not call an arbitrary amplitude bin an energy measurement.
- The next task is to decide a leakage-safe subset and split manifest, then implement a conventional pulse-shape baseline. No trained model or new classifier score is reported here.

## Reproduce

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.download
.\.venv-pulse\Scripts\python.exe -m pulse.audit
```

[Source record and license](https://zenodo.org/records/16730902) · [Author methods](https://github.com/HaoranLiu507/PulseShapeDiscrimination)

The full machine-readable audit records archive hashes, file hashes, counts, environment and duplicate examples. Original data stays in ignored local storage. Raw values in the preview have no physical units assigned by this audit.
