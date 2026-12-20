# Detector-pulse tools

Tools for data auditing, verified splits, conventional/learned comparison and integer-reference verification. Commands were exercised on Windows with Python 3.14.0. Learned commands train CPU estimators; integer commands keep those weights fixed. None connects to the FPGA.

## Setup and run

From the repository root in PowerShell:

```powershell
py -3.14 -m venv .venv-pulse
.\.venv-pulse\Scripts\python.exe -m pip install -r pulse/requirements-audit.lock.txt
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.download
.\.venv-pulse\Scripts\python.exe -m pulse.audit
.\.venv-pulse\Scripts\python.exe -m pulse.splits
.\.venv-pulse\Scripts\python.exe -m pulse.baseline tune --output runs/pulse-baseline
.\.venv-pulse\Scripts\python.exe -m pulse.baseline evaluate --selection runs/pulse-baseline/selection.json --output runs/pulse-baseline-test
```

The lock records the complete working audit environment. It does not establish compatibility with future PyTorch/HLS dependencies; resolve those separately when needed. Activation is unnecessary, so PowerShell activation-policy changes are not required.

The downloader obtains only the pinned 77.8 MB waveform archive and its README. It checks source MD5 and size, records SHA-256, and reuses an existing file only when it matches. A checksum establishes file integrity against the pinned reference, not trust in its scientific labels.

The audit reads text matrices directly from the ZIP without extracting or executing source artifacts. It validates finite, consistent rows; inventories waveform and label files; checks label lengths; identifies exact numeric duplicates; and creates a raw training-waveform preview.

`pulse.splits` checks all PuBe 2.0 MeV split labels against their parent pool and rejects overlap, missing rows, mismatched labels and ambiguous identities. It accounts for the split files' six-decimal serialization and keeps original hashes. The resulting compressed row manifest and summary are saved under ignored `data/processed/pulse/pube-2mev/`.

`pulse.baseline tune` reads training and validation matrices only. It fits thresholds on training data, selects a gate configuration on validation data and writes a frozen selection. `evaluate` reads that selection before loading test waveforms and writes a separate evaluation, prediction table and plot. Completed runs are not overwritten; use new output directories to reproduce the experiment. The direction/threshold use source label 0 = neutron and 1 = gamma. Invalid windows/charges are rejected and count against accuracy.

The method uses baseline subtraction, peak alignment and a tail/total charge ratio. Its settings and scope are in the [baseline result](../docs/prototype/charge-baseline/README.md). This is our conventional reference implementation, not a reproduction of a vendor's product or a published score.

## Learned comparison and numerical export

The [declared protocol](learned-protocol.json) fixes features, candidate grids, seeds, convergence eligibility and selection before training. `pulse.features` extracts eight shape ratios. `pulse.models` fits established logistic/MLP classifiers and verifies a plain numerical export. No pretrained models or pickle files are loaded.

```powershell
.\.venv-pulse\Scripts\python.exe -m pip install -r pulse/requirements-training.lock.txt
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.learned --output runs/pulse-learned-repeat
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_learned --frozen runs/pulse-learned-repeat/frozen.json --output runs/pulse-learned-repeat-test
.\.venv-pulse\Scripts\python.exe -m pulse.export_learned --frozen runs/pulse-learned-repeat/frozen.json --output runs/pulse-learned-repeat-export
```

Use fresh output names for a repeat. Training loads training/validation only and refuses to overwrite a used run. Evaluation verifies the frozen protocol, source hashes, original baseline and manifest before test access. Export packages the already-preferred model and six training-only golden feature vectors; it does not change weights or thresholds.

The complete training lock extends the earlier audit environment without replacing its packages. This small experiment used scikit-learn 1.9.1 and one BLAS thread; it did not require PyTorch. Exported inference uses NumPy only. Raw logits are not calibrated probabilities, and float weights are not yet an integer hardware format. [Measured comparison and all fit attempts](../docs/prototype/learned-comparison/README.md).

## Integer reference and future RTL vectors

The [integer protocol](integer-protocol.json) declares ranges, candidate widths, quality tolerances and stop rules before precision selection. Original weights and thresholds remain frozen. `pulse.folded` removes shared feature divisions algebraically; `integer_input` quantizes host samples and computes exact scaled-baseline charges; `integer_parameters` proves bounds and packs PIQ1; `integer_core` checks bounded arithmetic against a separate big-integer oracle.

```powershell
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.integer_select --output runs/pulse-integer-repeat
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_integer --frozen runs/pulse-integer-repeat/frozen.json --parameters runs/pulse-integer-repeat/parameters.bin --output runs/pulse-integer-repeat-test
.\.venv-pulse\Scripts\python.exe -m pulse.integer_vectors --frozen runs/pulse-integer-repeat/frozen.json --parameters runs/pulse-integer-repeat/parameters.bin --output runs/pulse-integer-repeat-vectors
```

The selector loads training/validation matrices only. It derives stored-unit range from training, keeps every candidate, and freezes the selected image and source hashes before test. Evaluation rejects changed inputs, implementation or parameter bytes. Existing completed runs cannot be overwritten. Use a fresh output name to reproduce the experiment; the earlier verified local data/manifest and existing dependency lock are sufficient.

The [selected numerical result](../docs/prototype/integer-reference/README.md) uses 16-bit samples/four fractional bits, 12-bit coefficients and a conservative 44-bit shared bound for the selected banks. All learned test labels were preserved; the conventional reference lost one label per operating point. This is not a new learning gain or hardware speed result.

Vector export reads training data only and emits six training-derived plus five synthetic cases. `.mem` files are strict four-hex-digit signed 16-bit words with LF line endings. `vectors/expected.json` specifies statuses/statistics/margins/labels. `corrupt-crc.bin` is deliberately invalid. These files are software-checked fixtures for future RTL, not evidence of a hardware test.

- Original files: `data/raw/pulse/zenodo-16730902/` (ignored).
- Generated audit JSON, report and preview: `runs/pulse-audit/` (ignored).
- Reviewed, committed evidence: [data audit](../docs/prototype/data-audit/README.md).
- Verified manifest and conventional result: [charge baseline](../docs/prototype/charge-baseline/README.md).
- Learned comparison, exports and limitations: [small-model results](../docs/prototype/learned-comparison/README.md).
- Integer formats, bounds, image and future RTL stimuli: [integer reference](../docs/prototype/integer-reference/README.md).
- Project scope and milestones: [prototype plan](../docs/prototype/README.md).

In VS Code, use **Terminal > Run Task** and choose **Preambl: audit pulse data** or **Preambl: test pulse tools**. These Windows tasks use the local isolated interpreter. The editor's test configuration covers the new pulse tools; legacy ML checks remain documented separately.

## Boundaries

Exact duplicate checks do not detect every related acquisition, shifted waveform or transformed copy. Labels inferred from class filenames are distinguished from supplied label vectors. No independent-session generalization, physical energy calibration, acquisition throughput or inference advantage has been established.

## Attribution

Data: Haoran Liu et al., *Pulse Shape Discrimination Algorithms: Survey and Benchmark*, companion Zenodo record [10.5281/zenodo.16730902](https://doi.org/10.5281/zenodo.16730902), v2. The deposit and companion README declare MIT licensing. Retain the original source attribution/license when redistributing data. Raw datasets and pretrained models are not committed here.

Author code inspected for reference: [PulseShapeDiscrimination](https://github.com/HaoranLiu507/PulseShapeDiscrimination), revision `194fcedfbf611f1ef6bc830293d06a161b8130e9`. The audit code is Preambl's implementation; it does not reproduce or claim the authors' model scores.


## Decision-engine RTL simulation (no board or raw dataset needed)

From the repository root, with the existing pulse environment and Icarus Verilog
(`iverilog` and `vvp`) on PATH:

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_decision --output build/pulse-decision-next
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
```

Use a new/empty output directory. The runner generates deterministic cases from
committed M3 evidence, runs three SystemVerilog benches, and checks that three
intentionally faulty RTL copies fail assertions. Unexpected compile/simulation
errors or missing completion markers fail the command. `report.json` records
versions, commands, source/corpus hashes and outcome; `command-*.txt` retain logs.
Generated cases, compiled simulations and faulty copies remain under ignored
`build/`; do not use the faulty copies as production hardware.

The published run passed 2,186 arithmetic cases, 19,674 partial sums, protocol
checks and 92 Python tests. Inputs are **statistics**, not raw waveforms. The
nine-clock decision latency and ten-clock request interval are functional
simulation results, not physical FPGA timing. [Simple explanation and evidence](../docs/prototype/decision-engine/README.md).


## Complete raw-code waveform RTL simulation

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_waveform --output build/pulse-waveform-next
```

Run from the repository root with Icarus Verilog on PATH. Choose a new/empty
output directory. No board or raw data download is needed: the generator uses
committed frozen signed-word fixtures and deterministic synthetic/random frames.
The runner checks independent Python preprocessing, then executes extractor,
integrated four-bank and lifecycle benches, four waveform fault checks and the
entire earlier decision suite. Unexpected compile/simulation errors fail the
command; reports, hashes and raw logs remain under the chosen output folder.

The published run passed 186 raw frames, 744 four-bank classifications and
100 Python tests. Latency is 1,003 clocks from the final sample to statistics
and 1,013 to classification valid in simulation. Device fit and registered-core timing are now reported below; physical board
performance is unmeasured. The interface consumes fixed-count digital words; analog
acquisition and serial framing/packet recovery are not included.
[Simple report and evidence](../docs/prototype/waveform-pipeline/README.md).


## Vivado device fit and mapped verification

The full classifier fits xc7a35tcpg236-1. Registered-core timing passes at the
47.5 MHz target; 50 MHz fails. External out-of-context port timing remains
undefined by actual board pins. Use 45 MHz initially for controller integration,
then recheck the complete board top. The analysis shell is not a transport.

See [device fit results and reproduction](../docs/prototype/device-fit/README.md).
`python -m pulse.simulate_mapped --netlist <routed mapped.v> --output <fresh folder>`
uses the installed Vivado simulator and checks the complete mapped analysis
harness against all 44 frozen waveform/bank cases. `python -m pulse.device_report
--run <published run folder>` validates resource/route/coverage/timing evidence
and preserves negative external diagnostics separately from core timing.
The current software regression suite has 115 passing tests.
