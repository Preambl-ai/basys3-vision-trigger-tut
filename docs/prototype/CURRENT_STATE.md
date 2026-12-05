# Current project state

**Updated:** December 5, 2026. Read this before starting a new coding task. Evidence below is historical unless explicitly stated as a new executed check.

## Active direction

Preambl is investigating updateable FPGA inference inside scientific instruments. First proposed experiment: classify recorded detector pulses, initially neutron/gamma events, and evaluate difficult/weak-signal quality against conventional processing. This public benchmark does not select a final radiation-industry business. Other application tracks and pile-up recovery are deferred.

There is no verified paying customer, partner requirement, target price or production design. Existing commercial and research approaches already overlap. Find a customer-specific quality/timing/integration gap while building the experiment. Do not claim that all conventional instrument processing is slow or inadequate.

## Verified historical project progress

- Basys 3 LED blink, UART echo and a 1,024-pixel 32-by-32 frame round trip were demonstrated.
- The eraser classifier used nine training images and nine images from a separate recording; the small laptop test returned 9/9. This is not broad generalization evidence.
- Existing CPU CIFAR-10 results: ResNet8 float32 87.19%, median 0.4826 ms; INT8 86.97%, median 0.1780 ms, under that run's conditions. See `docs/benchmarks/comparison.md`.
- A ResNet8 MAC/memory subsystem was routed at 100 MHz. The 64-lane option used 64 DSPs and 44.5 of 50 BRAMs; its dot-product schedule was estimated at about 4.95 ms/image. This is not a measured complete-network inference. See `docs/resnet8-fpga-fit.md`.
- No complete ResNet8 or detector-pulse classifier has been demonstrated on the board. Neural pulse-model training and numerical float export are now executed below. Integer export, pulse RTL and parameter-update experiments remain unimplemented.

## Documentation and local tooling inspected for this setup

- Existing repo base for this plan: `fa39312` (shareable brief/research links).
- Existing Vivado executable found at `C:/AMDDesignTools/2025.2/Vivado/bin/vivado.bat`; not on the checked PATH. Presence does not prove every required device/tool component is installed.
- Icarus Verilog and VS Code command-line launchers are available on PATH.
- Earlier `.venv/pyvenv.cfg` identifies Python 3.14.0. A metadata lookup did not find NumPy in that environment during this setup; do not assume historical experiments' dependencies are presently usable. Resolve a separate pulse environment rather than replacing vision dependencies.
- M0 audit environment now uses a separate `.venv-pulse` on Python 3.14.0: NumPy 2.5.5, Matplotlib 3.11.2 and pytest 9.2.0. Complete installed versions are pinned in `pulse/requirements-audit.lock.txt`. `pip check` passed. PyTorch, HLS and demonstration dependencies have not been added to this environment.
- The small-model milestone extended this isolated environment with scikit-learn 1.9.1, SciPy 1.18.1 and threadpoolctl 3.8.0, preserving the audit dependencies. Complete versions are in `pulse/requirements-training.lock.txt`; `pip check` passed. Established small CPU estimators were sufficient; PyTorch was not needed for this experiment.
- Official Codex extension setup and exact outcome are recorded in `CODEX_HANDOFF.md`.
- Local preflight executed from the repository root: compiled the existing `uart_echo_tb` with the `iverilog` command in `AGENTS.md`, then ran `vvp build/uart_echo.vvp`. Output: `PASS: four bytes echoed and invalid stop bit ignored`. This verifies the existing simulated UART component, not board connection or detector inference.

## Durable context from the long planning chat

- Use the name Preambl. Prefer simple explanations and good documentation with small meaningful commits.
- Prioritize an honest, complete prototype over a flashy speed display. Report accuracy and complete timing trade-offs.
- Writable BRAM weights are a starting mechanism, not a novelty claim. Fixed features, adapters, hardcoded weights and new memory technologies are hypotheses, not required architecture choices.
- Existing competitors do not rule out entry; customer value and reuse must justify it.
- Private discovery conversations must not automatically redirect the strategy or appear in public research.
- The latest dad-facing PDF was revised outside this Git checkout and is not the same as the older committed brief. Do not claim GitHub contains that latest wording. The build handoff does not need private chats or a verbatim transcript.

## Next task

Build an explicit integer-reference experiment for the already development-selected `logistic_c0.1_seed42` and retain conventional charge comparison as the alternative. First prove any normalization folding/division-free algebra against the floating reference. Define input scaling, supported ranges, rounding, saturation and accumulator bounds; choose precision on development data under a predeclared quality tolerance. Freeze before the benchmark test. Preserve current weights, manifest, baseline and all reported results. No RTL, board speed or business advantage follows automatically from this experiment; no board is needed yet.

## Executed learned-model comparison (December 5)

- Committed the [experiment protocol](learned-experiment.md) before training (`aea3faf`). Eight fixed shape features; logistic C = 0.1/1/10; MLP widths 8/16, alpha 0.001/0.1 and seeds 42/43/44. Training-only normalization and balanced sample weights; primary thresholds fitted on training; group/complexity selection on validation.
- Ran `python -m pulse.learned --output runs/pulse-learned-v1`: 15 fits. One width-16/alpha-0.001 seed hit its iteration limit; its group was excluded per protocol, with the warning retained. No test matrix was accessed during training/selection.
- The predeclared rule preferred `logistic_c0.1`: eight coefficients and one bias, within 0.2 percentage points of the best mean validation balanced accuracy. The best linear C=10 and best neural width-8/alpha-0.1 seed-42 candidates were also frozen for reporting. No post-test model/seed reselection occurred.
- Frozen at `2026-12-05T07:36:41.868911+00:00`; test evaluation at `2026-12-05T07:40:12.955813+00:00`. Frozen SHA-256: `6c0217d008c37729d9a262d1eb06fce05aec06195d22f2f4726896b2dc6fc61b`.
- Ran `python -m pulse.evaluate_learned --frozen runs/pulse-learned-v1/frozen.json --output runs/pulse-learned-v1-test`: primary counts were charge 407/421, best linear C=10 406/421, neural candidate 405/421 and preferred linear C=0.1 408/421. Preferred balanced accuracy 96.49%, neutron recall 97.83%, gamma false-positive rate 4.86%. It corrected one baseline error and introduced none at that primary threshold; the change is too small to establish substantial generalizable benefit.
- Secondary thresholds were fixed on validation at an empirical <=1% gamma false-positive budget. On test, charge detected 55/277 neutrons with 2/144 gamma errors; preferred linear 53/277 with 2/144; neural 62/277 with 1/144. These are not exactly matched test FPRs or guarantees. Do not select a new winner from this observation.
- Ran `python -m pulse.export_learned --frozen runs/pulse-learned-v1/frozen.json --output runs/pulse-learned-export-v1`: plain JSON preferred float model and six training-only golden feature vectors. Checked estimator/export probability agreement and exact JSON/NumPy score round trip. This is not quantized export.
- Ran `python -m pytest tests/pulse -q`: **43 passed**. New checks cover feature arithmetic, training-only scaling, export shapes/parity, budget thresholds, group/convergence/complexity selection, test-free training, frozen evaluation guards and training-only golden export.
- [All results and interpretation](learned-comparison/README.md) · [Preferred model](learned-comparison/preferred-model.json) · [Training lock](../../pulse/requirements-training.lock.txt). Reused 421-event benchmark; no new instrument, calibrated weak-signal, CPU latency, power, FPGA or paid-customer result.

## Executed conventional baseline milestone

- Ran `python -m pulse.splits`: matched all 21,001 split rows to the labelled parent pool. Counts: training 3,778; validation 16,802; test 421. Every row's source label agreed; no identity overlaps within/across these split roles.
- New precision finding: split files use six decimals while parent files retain floating-point roundoff. Identity matching rounds to six decimals, verifies a maximum absolute tolerance of 0.51e-6 and rejects ambiguous parent matches. Original hashes are retained. The earlier audit used stricter raw numeric equality; this extends it rather than claiming rounding differences are different events.
- Ran `python -m pulse.baseline tune --output runs/pulse-baseline`: 24 predeclared gate pairs; thresholds/direction fitted on training data; windows selected by validation balanced accuracy. Selected baseline length 128, pre-peak 10, tail start 27 and end 180 samples after the peak, with threshold 0.24366051091812316 and direction +1.
- Selection was frozen at `2026-12-01T10:03:08.516926+00:00`, before test evaluation at `2026-12-01T10:03:19.568829+00:00`. Its SHA-256 before and after evaluation remained `5966cde6c01bb0f075e7b01929fbfca8acf4947903a1854e1b888210c4fb66e9`.
- Ran `python -m pulse.baseline evaluate --selection runs/pulse-baseline/selection.json --output runs/pulse-baseline-test`: **407/421 correct (96.67% accuracy, 96.14% balanced accuracy)**. Neutrons: 271 correct, six missed; gamma: 136 correct, eight called neutrons. Zero rejected inputs. Neutron recall 97.83%, gamma false-positive rate 5.56%; ROC AUC 0.9730.
- The test has only 144 gamma events; its gamma false-positive 95% Wilson interval is 2.84%-10.58% assuming independent events. Session independence and physical weak-signal calibration remain unestablished. No CPU latency or FPGA advantage was measured.
- Ran `python -m pytest tests/pulse -q`: **28 passed**, including label alignment, precision/ambiguity, leakage, charge arithmetic, rejection, threshold ties, frozen-selection behaviour and prevention of test access during tuning.
- [Readable result and plots](charge-baseline/README.md) · [Frozen selection](charge-baseline/selection.json) · [Manifest](charge-baseline/split-summary.json) · [Reproduction commands](../../pulse/README.md).

## Executed M0/M1 audit

- Opened this checkout in a VS Code window. Installed the official Codex and Python extensions; configured the isolated interpreter and named audit/test tasks. No account sign-in was performed.
- Ran `python -m pulse.download`: downloaded only `Datasets.zip` (77,768,018 bytes) and its README from pinned Zenodo record 16730902; both match expected size and MD5. SHA-256 values are in the [audit evidence](data-audit/audit.json). Raw data remains ignored and local.
- Ran `python -m pulse.audit`: inspected 47 file entries, including 39 waveform matrices and eight label vectors. There are 127,822 waveform rows including full-pool/reference/split copies, not 127,822 independent physical events. AmBe inputs have 280 samples; PuBe inputs have 1,001.
- All eight label-vector lengths matched their corresponding waveform matrices. No conflicting filename-class labels were found for exact identical waveforms; this does not independently verify experimental ground truth.
- Found 340 exact numeric waveform identities across train/test roles globally, 7,079 across train/validation and 918 across test/validation. **These overlaps cross source/energy groups; none were found within an individual group's supplied split roles.** This argues against naive pooling or claiming independent energy-transfer validation.
- Ran `python -m pytest tests/pulse -q`: **13 passed**. Checks cover numerical identity, invalid matrices, corrupted files, label-length errors, filename variants, archive paths and the distinction between within-group and cross-group overlap.
- Raw amplitude units, sample rate, acquisition/session grouping and physical energy calibration are not established by the matrices. Independent weak-signal benefit and model accuracy remain unmeasured.
- [Readable report and inventory](data-audit/README.md) · [Raw training-pulse preview](data-audit/pulse-preview.png) · [Reproduction commands](../../pulse/README.md).

## How to update this file

At a milestone, record source commit/run identifiers, commands actually executed, verified results, remaining limitations and the next bounded task. If implementation contradicts an earlier proposal, update this state and log the rationale in `decisions.md`. Do not overwrite historical results with new-task claims.
