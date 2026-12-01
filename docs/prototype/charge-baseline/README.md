# Conventional detector-pulse baseline

[Current state](../CURRENT_STATE.md) · [Run the tools](../../../pulse/README.md)

**Plain-language result:** the conventional method correctly classified 407 of 421 test pulses (96.67%). It missed six neutron events and incorrectly called eight gamma events neutrons. These are software results from one supplied split; no neural network or FPGA result is claimed.

## Saved evidence

- [Verified split summary](split-summary.json) and [compressed per-pulse manifest](events.csv.gz): 21,001 unique identities, parent-label alignment and separate split roles.
- [Frozen selection](selection.json): selected settings and development-only selection policy.
- [All development candidates](development.json): the predeclared 24-window comparison.
- [Test evaluation](evaluation.json), [per-pulse outcomes](test-predictions.csv) and plot below.

Precision note: source split text is serialized to six decimals; the parent pool retains more digits. Identity matching rounds to that precision, requires an absolute difference no greater than 0.51e-6 and rejects ambiguous parent identities. Original numeric waveform hashes are also stored. All 21,001 labels matched, and no identities overlapped between this group's splits under this check.

Run JSON is kept byte-for-byte in Git to preserve the frozen selection checksum. The source data and environments remain outside version control.

**Evaluated (UTC):** 2026-12-01T10:03:19.568829+00:00. **Scope:** software charge comparison, not a neural network or FPGA measurement.

## What ran

Used the PuBe 2.0 MeV group only. Source labels: 0 = neutron, 1 = gamma. Every selected split row was matched to the labelled parent pool using its six-decimal serialization precision; original numeric hashes are also retained. No identity overlaps are permitted between split roles.

The method subtracts the mean of the first 128 samples, locates the pulse peak, sums a total window from 10 samples before the peak through 180 samples after it (inclusive), and divides tail charge beginning 27 samples after the peak by that total. Out-of-bounds windows and nonpositive total charge are rejected, not silently removed from accuracy.

Test classification uses direction 1 and threshold **0.243660510918**: an oriented score at or above threshold predicts neutron. All gates are sample counts, not physical time units.

## Selection before testing

- Fixed baseline region 128 samples and pre-peak gate 10 samples, using training waveform inspection only.
- Predetermined grid: tail starts 5, 10, 15, 20, 27, 40; ends 60, 90, 120, 180 samples after the peak (24 combinations).
- Each threshold/direction was fitted using training data. Window selection maximized validation balanced accuracy; no test scores were used.
- Frozen selection SHA-256: `5966cde6c01bb0f075e7b01929fbfca8acf4947903a1854e1b888210c4fb66e9`. The evaluation command loads this file before accessing test waveforms.
- Selected validation balanced accuracy: **94.77%**. Test ROC is diagnostic; it did not select the operating threshold.

## Held-out test results

| Measurement | Result |
| --- | ---: |
| Test pulses | 421 |
| Correct classifications | 407 |
| Accuracy | 96.67% |
| Balanced accuracy | 96.14% |
| Neutron recall | 97.83% |
| Gamma recall | 94.44% |
| Gamma falsely classified as neutron | 5.56% |
| Rejected inputs | 0 |
| ROC AUC (valid inputs) | 0.9730 |

![Held-out score distribution, ROC and confusion counts](test-results.png)

## Limits and next experiment

- Only 144 gamma and 277 neutron test pulses. Each gamma error changes false-positive rate by 0.69%. The 95% Wilson interval for gamma false-positive rate is 2.84%–10.58%, conditional on independent events; acquisition/session independence is not established.
- This implementation uses baseline subtraction and validation-selected windows. It is not a reproduction of the author's published score or a benchmark of proprietary CAEN firmware.
- No physical sample rate/energy calibration, independent instrument transfer, rare-event guarantee, power saving or FPGA timing is established.
- Next: compare a small learned model under the same manifest, with choices based only on development data. Preserve this frozen baseline and test protocol. Any new claim needs a like-for-like operating-point comparison.

## Reproduce

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.splits
.\.venv-pulse\Scripts\python.exe -m pulse.baseline tune --output runs/pulse-baseline
.\.venv-pulse\Scripts\python.exe -m pulse.baseline evaluate --selection runs/pulse-baseline/selection.json --output runs/pulse-baseline-test
```

Selection/evaluation refuse to overwrite existing completed runs. Choose new output directories for a repeat and preserve the first result. No raw data is committed.

[Dataset and declared license](https://zenodo.org/records/16730902) · [Author charge-comparison method](https://github.com/HaoranLiu507/PulseShapeDiscrimination/blob/194fcedfbf611f1ef6bc830293d06a161b8130e9/Method/Statistical_methods/Time_domain/cc.py)
