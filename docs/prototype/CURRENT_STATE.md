# Current project state

**Updated:** December 20, 2026. Read this before starting a new coding task. Evidence below is historical unless explicitly stated as a new executed check.

## Active direction

Preambl is investigating updateable FPGA inference inside scientific instruments. First proposed experiment: classify recorded detector pulses, initially neutron/gamma events, and evaluate difficult/weak-signal quality against conventional processing. This public benchmark does not select a final radiation-industry business. Other application tracks and pile-up recovery are deferred.

There is no verified paying customer, partner requirement, target price or production design. Existing commercial and research approaches already overlap. Find a customer-specific quality/timing/integration gap while building the experiment. Do not claim that all conventional instrument processing is slow or inadequate.

## Verified historical project progress

- Basys 3 LED blink, UART echo and a 1,024-pixel 32-by-32 frame round trip were demonstrated.
- The eraser classifier used nine training images and nine images from a separate recording; the small laptop test returned 9/9. This is not broad generalization evidence.
- Existing CPU CIFAR-10 results: ResNet8 float32 87.19%, median 0.4826 ms; INT8 86.97%, median 0.1780 ms, under that run's conditions. See `docs/benchmarks/comparison.md`.
- A ResNet8 MAC/memory subsystem was routed at 100 MHz. The 64-lane option used 64 DSPs and 44.5 of 50 BRAMs; its dot-product schedule was estimated at about 4.95 ms/image. This is not a measured complete-network inference. See `docs/resnet8-fpga-fit.md`.
- No complete ResNet8 or detector-pulse classifier has been demonstrated on the board. Neural training, float export and the integer software reference are executed below. Statistics-to-decision RTL and coefficient activation are now simulated below. The connected fixed-code waveform arithmetic path is now simulated below. Full-pipeline device fit and registered-core timing are now verified below. Board inference, actual clock generation, transport framing and full packet-update integration remain unimplemented.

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

Implement a **real replay/parameter transport controller and board clocking**, initially targeting 45 MHz for the classifier. Instantiate `pulse_classifier`, not the timing-analysis `pulse_fit_top` shell. Specify packet length/sequence/CRC, PIQ1/schema/model checks, recovery/timeouts, response metadata and host commands, then test frames/updates end to end. Preserve frozen numerics and the safe activation protocol. Re-run synthesis/routing with the actual clock generator, controller, pins and interface constraints before board replay. No new model/precision tuning. Device core fit is established; the prototype and M4 transport remain incomplete.

## Executed full-pipeline device build (December 20)

- Declared [device build contract](device-build-contract.md), then synthesized, placed and routed the exact `pulse_classifier` for xc7a35tcpg236-1 in Vivado 2025.2 build 6299465. No functional classifier RTL, model, precision or thresholds changed.
- Preserved initial unbuffered diagnostic trials: 100 MHz fit but had -8.650 ns setup, and 50 MHz had -0.785 ns. Their OOC external ports and clock boundary were unsuitable for a complete interface timing claim; these are not passing targets.
- Added `pulse_fit_top`: explicit BUFG plus 173 input/output boundary registers. It is an analysis harness, not a deployable ready/valid controller. This places all actual core interface paths between physical registers for complete register-to-register timing checks, with no false/multicycle paths.
- Registered-core trials: **45 MHz passes (+1.487 ns setup, +0.050 ns hold)**; **47.5 MHz passes (+0.265 ns setup, +0.050 ns hold)**; **50 MHz fails (-0.132 ns setup, +0.050 ns hold)**. Highest tested passing target 47.5 MHz, not an exhaustive fmax. Proposed first integration target 45 MHz for more setup margin. Clock uncertainty 0.200 ns; model periods rounded to picoseconds.
- Selected registered build: **3,157 LUTs / 20,800 (15.18%)**, **1,538 FFs / 41,600 (3.70%)**, **18 DSPs / 90 (20%)**, **one RAMB18E1 / 100 (1%)**, one BUFG / 32. Classifier FFs 1,365 plus 173 boundary FFs. Both 108-bit coefficient banks and the waveform RAM retained. All 5,446 routable nets routed, zero routing errors/error DRCs and zero missing timing-coverage checks.
- Global OOC external hold remains negative (-2.366 ns at 47.5 MHz) because outside pins/routes are undefined. The report explicitly records global timing not closed. The passing target is for the registered core; actual board clocking/I/O must be implemented and reclosed.
- The critical internal path is coefficient-bound checking into active-bank enable, not RAM capacity. Primitive inventory has 16 DSPs in safety checking and two in decision multiplication. Unpipelined-DSP advisory warnings are retained; no power claim.
- Executed vendor mapped-functional checks on both selected 47.5 MHz and failed-timing 50 MHz netlists: **44/44 frozen waveform/bank cases** passed exact margins, labels, peaks, statuses, tags and 1,015-clock harness latency (1,013-clock classifier plus two boundary registers). Entire mapped harness is simulated to preserve cross-boundary constant propagation. No SDF timing simulation or board measurement.
- `python -m pulse.simulate_waveform --output build/pulse-device-regression` passed the earlier full waveform/decision suites and injected-fault checks again. `python -m pytest tests/pulse -q`: **115 passed**; `pip check` passed. No dependencies added.
- At the passing clock, 1,013 cycles imply approximately 21.33 us after the last sample, excluding acquisition/transport; this is an estimate derived from routed timing, not measured board latency.
- [Simple report, all five routed attempts, constraints, source identities, tool logs, mapped/RTL/software tests](device-fit/README.md). Checkpoints/netlists stay under ignored build directories. No bitstream or board programming.

## Executed M4 waveform arithmetic pipeline (December 14)

- Declared [waveform contract](waveform-contract.md) in `706a60e` before implementation. Accept a header and exactly 1,001 signed 16-bit sample codes, already quantized with four fractional bits. No analog interface or floating conversion was added.
- Added synchronous frame buffering, first-maximum peak tracking, the first-128-sample baseline sum and nine inclusive windows. Correction retains exact `128*raw_sum - nominal_length*baseline_sum`, including clipped-read/nominal-length composite invalid statuses. No changes to M3 numerics or frozen evidence.
- Connected the extractor to the unchanged decision engine. Lock parameter loading from header acceptance until result delivery; preserve tags/peak metadata. Reset discards partial frames, processing and pending results and requires reconfiguration. No overlapping frames or byte parser.
- `.\.venv-pulse\Scripts\python.exe -m pulse.simulate_waveform --output build/pulse-waveform-v1`: all three new benches passed. **186 raw frames** comprise 11 frozen fixtures, 47 further boundary/status frames and 128 seeded random waveforms. Direct Python sums agreed with NumPy prefix sums before simulation.
- Standalone extraction matched **1,674 statistics** and every peak/status/tag; full integration matched **744 raw waveform classifications across all four banks**, including 6,696 internal statistics and every margin/label. The 44 frozen raw-frame/bank combinations all matched.
- Verified sample gaps, stable stalled outputs, incomplete-frame waiting, no acceptance outside capture, header/config priority, buffer reuse, seven reset boundaries, blocked/resumed updates and 20 repeated always-ready frames.
- Assertions confirm **1,003 clocks** from final sample to statistic valid and **1,013 clocks** to classification valid. Acquisition precedes those counts; output stalls extend delivery. No device frequency or complete live-event throughput was measured.
- Four deliberately faulty waveform variants each failed assertions as expected. The original decision suite also passed again, including 2,186 cases, 19,674 partial sums, streams/protocol tests and three earlier injected faults.
- `.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q`: **100 passed**. No dependencies added, training, synthesis, routing or board programming. Existing learned accuracy and conventional integer regressions are unchanged, not new accuracy results.
- [Simple report, source hashes, command logs and work log](waveform-pipeline/README.md). The word-count interface intentionally waits on a truncated frame until remaining samples or reset; transport-level lengths, CRC/schema/model validation and recovery still require a controller.

## Executed M4 decision subsystem (December 14)

- Declared [hardware contract](decision-engine-contract.md) in commit `b467e84` before implementation. The engine accepts already-extracted statistics, not waveform samples. M4 as a whole remains incomplete.
- Implemented signed 32-bit statistics, signed 12-bit coefficients, a signed 44-bit sequential multiply/add path, zero-margin ties, status/tag propagation and defensive malformed-statistic rejection. Nine calculation clocks from request acceptance to result valid; continuous-ready requests accepted every ten clocks in simulation. Neither is a routed frequency or full waveform timing result.
- Added active/staging coefficient registers, completeness checks and an entire-supported-statistic-range activation proof. Incomplete, out-of-range-index and unsafe updates reject without changing active coefficients. The host remains responsible for PIQ1 CRC/schema/model checks; the RTL is not a packet parser.
- Executed `.\.venv-pulse\Scripts\python.exe -m pulse.simulate_decision --output build/pulse-decision-v4`. All three benches passed: smoke; **2,186 arithmetic cases with 19,674 exact intermediate sums**; and configuration/reset/stream control. The arithmetic corpus contains all 44 frozen statistic/bank pairs, 2,000 seeded random supported-statistic cases and 142 further synthetic boundary/interface cases.
- Two streams of 100 ordered requests passed, with continuous readiness and deterministic input/output stalls. Also checked captured-input isolation, held output stability, blocked in-flight configuration, reset cancellation, every missing coefficient position, abort/repair/rollback, coefficient -2048 and a one-count change across the 44-bit bound.
- Three temporary deliberately faulty variants (unsigned multiply, wrong zero tie, disabled width guard) each caused a bench assertion and nonzero simulator exit. Their failure logs are intentional evidence, not failures of the production RTL.
- `.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q`: **92 passed**. Existing numerical/reference files, learned weights and test outcomes were preserved. No new dependencies, retraining, synthesis, routing or board programming.
- [Simple report and command logs](decision-engine/README.md) include exact simulator versions, source/corpus hashes and the executed command list. No raw-waveform inference, new accuracy result, FPGA speed/power or customer benefit was demonstrated.

## Executed M3 integer-reference milestone (December 8)

- Declared [integer contract](integer-contract.md) and protocol before precision selection (`8d05206`). The original preferred weights, operating thresholds, source manifest and all earlier outcomes were preserved; no retraining occurred.
- Folded normalization and the shared positive charge denominator into nine-coefficient decisions. Maximum development normalized-margin error was below 8e-15; one conventional training boundary changed its floating label, explicitly reported under the 1e-10 boundary policy. No nonboundary folding labels changed.
- Implemented host input quantization and exact baseline/charge statistics: `c_i = 128*q_i - sum(first 128 q)`, first-maximum peak ties, inclusive windows, explicit invalid/range/charge statuses. No valid prediction can result from silently wrapping or clipping a rejected input.
- `python -m pulse.integer_select --output runs/pulse-integer-v1` checked all 12 predeclared format pairs on development data only. Nine failed validation gates; signed 16-bit input with 12/16/20-bit coefficients passed. Minimum declared storage cost selected **16-bit samples, four fractional bits, 12-bit coefficients**. Range R=2048 came solely from training max absolute value 1006.65. This is not ADC calibration.
- Selected banks require 44 shared signed accumulator bits under a conservative entire-supported-code-range proof (43 for conventional banks individually). Checked NumPy int64 arithmetic matched scalar Python-big-integer margins/labels for all 21,001 events across four banks in development plus test; this checks decision arithmetic, not hardware execution.
- Frozen at `2026-12-08T23:27:12.289486+00:00`, before test evaluation at `2026-12-08T23:29:39.385969+00:00`. Frozen SHA-256: `4c8d54ec7d2036b8c302c729ab8b77ec1210b94e92b1d9911887b1d99bdfd641`.
- `python -m pulse.evaluate_integer --frozen runs/pulse-integer-v1/frozen.json --parameters runs/pulse-integer-v1/parameters.bin --output runs/pulse-integer-v1-test`: learned primary **408/421**, learned low-FPR bank 195/421, both with **zero changed floating labels**. Conventional primary **406/421 versus float 407/421**; conventional low-FPR bank 196/421 versus float 197/421. Each conventional change was one additional missed neutron; gamma-error counts were unchanged. Zero test rejections. No format was reselected from these observations.
- Produced a **200-byte PIQ1 parameter image** with version/format/frame/model identity, four ordered coefficient banks and CRC32. Loader tests reject corrupt, incompatible, malformed, out-of-width and unsafe-accumulator images. CRC is not authentication; updates still need proof against the eventual implemented width and a real activation protocol.
- `python -m pulse.integer_vectors --frozen runs/pulse-integer-v1/frozen.json --parameters runs/pulse-integer-v1/parameters.bin --output runs/pulse-integer-vectors-v1` produced **11 cases**: six training-derived and five synthetic boundary/rejection cases. Prefix-sum statistics matched direct Python sums, margins matched big integers, and signed hex files round-tripped exactly. These are future RTL stimuli, not passing RTL tests.
- `python -m pytest tests/pulse -q`: **80 passed**. No new dependencies were required; the existing training lock remains usable. No FPGA speed, power, live interface, physical low-energy robustness or customer advantage was measured.
- [Readable numerical results](integer-reference/README.md) · [All candidate outcomes](integer-reference/candidates.json) · [Parameter image](integer-reference/parameters.bin) · [Vectors](integer-reference/vectors/expected.json) · [Commit work log](integer-reference/WORK_LOG.md).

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
