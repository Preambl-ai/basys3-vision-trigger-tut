# Detector-pulse prototype

**Prepared:** December 1, 2026. **Status:** Software, waveform RTL, full device fit and registered-core timing are verified below; physical board/instrument performance remains unmeasured.

**Executed starting point:** the isolated audit environment and first data audit are complete. Read the [actual findings](data-audit/README.md) and [reproduction commands](../../pulse/README.md). Transport integration and system-level model updates below remain proposed.

**Conventional software baseline complete:** [verified split manifest, frozen settings and test results](charge-baseline/README.md). Charge comparison achieved 407/421 correct on the supplied PuBe 2.0 MeV test split. The milestone table below remains the overall plan; physical FPGA inference has not been demonstrated.

**First learned comparison complete (December 5):** [all 15 development fits, frozen models and test outcomes](learned-comparison/README.md). The preferred nine-parameter linear classifier achieved 408/421; the reported neural candidate achieved 405/421. This is a small software comparison, not proof that learned processing is necessary or superior across operating points. The numerical milestone below extends it without retraining.

**M3 integer reference complete (December 8):** [numerical contract, results and future RTL vectors](integer-reference/README.md). The selected learned integer model preserved all floating test labels. The conventional integer alternative changed one label per operating point, which remains reported. The statistics-to-decision subsystem now passes simulation below; no classifier has run on the FPGA.

**M4 waveform arithmetic simulated (December 14):** [connected raw-code waveform extraction and classification](waveform-pipeline/README.md) passed 186 raw frames across four banks, reset/stall/update checks and exact arithmetic. That milestone preceded the device build below; transport integration and board execution remain pending.

**Device core build verified (December 20):** [fit/timing and mapped simulation](device-fit/README.md). Complete pipeline fits, with 47.5 MHz highest tested passing registered-core target and 50 MHz failing. Recommend 45 MHz for initial controller/clock integration. External OOC-port timing is not final board timing; no board run.

[Current state](CURRENT_STATE.md) · [Decisions](decisions.md) · [Codex handoff](CODEX_HANDOFF.md)

## What a good prototype should demonstrate

A complete, reproducible instrument-processing component: replay a recorded detector pulse, classify it on Basys 3, return the label and timing, and load a compatible parameter update without rebuilding the bitstream. Its quality must be compared with conventional processing and a computer reference. A small display makes the experiment understandable; saved inputs, results and build reports make it credible.

The first scientific question is whether a small model can improve recognition of difficult, especially weak, events at an acceptable false-positive rate. The first engineering question is whether that computation can fit, run correctly and support controlled updates on our board. They are separate questions; either can fail.

Neutron/gamma pulse discrimination is the proposed public-data benchmark, not a final industry choice. The market hypothesis remains a reusable processing component for instrument makers with a specific unmet requirement. There is no verified customer requirement or buying commitment yet. Existing related research and commercial alternatives are in the [startup direction review](../research/startup-direction-review/README.md).

## What the user should see

1. A recorded pulse waveform and its dataset reference label, if the label is reliable.
2. The conventional method, software model and FPGA prediction for the same input.
3. A raw model score where available, labelled as a score rather than an automatically calibrated probability.
4. FPGA core cycles, serial round-trip time, active model ID and hardware build ID.
5. Separate held-out benchmark plots: recognition versus false positives, confusion matrix, and performance by signal/energy range where metadata supports it.
6. A controlled A-to-B parameter update, golden-vector verification and a demonstrable return to the known-good version.

The display must identify replay versus live acquisition, and software-only versus board-connected operation. All real-data benchmark results come from saved runs; an animation is not a performance measurement. Keep original signals and per-event outcomes for analysis rather than discarding rejected events in the first prototype.

## Proposed architecture

```mermaid
flowchart LR
    A[Versioned recorded pulses] --> B[Host replay and request framing]
    B --> C[USB serial link]
    C --> D[FPGA input buffer]
    D --> E[FPGA preprocessing and classifier]
    E --> F[Label, score, cycles and model ID]
    F --> G[Host result log and display]
    A --> H[Conventional and software references]
    H --> G
    I[Offline training and integer export] --> J[Verified parameter loader]
    J --> E
```

Train offline on a computer. Run the claimed inference computation on the FPGA. If the first hardware iteration accepts host-computed features, label it feature-to-result inference and measure feature extraction separately; do not call that complete raw-waveform inference. The completed public-data prototype should include the chosen waveform preprocessing in hardware or explicitly account for its external execution.

## Stack recommendation

These are proposed choices, not a statement that all dependencies are installed or all compatibility combinations are tested.

| Layer | Initial choice | Reason / boundary |
| --- | --- | --- |
| Development | VS Code with the official Codex extension; existing Git repo | Keep research, code and review together. Local work is required for the physical board. |
| Python environment | Isolated `.venv-pulse`; Python 3.14.0 verified for the audit stack | Earlier vision environment preserved. The audit lock does not establish future training/HLS compatibility; evaluate those separately. |
| Data | NumPy; SciPy only for transformations/formats actually required | Explicit sample units, orientation and metadata; avoid unnecessary filtering. |
| Conventional baseline and metrics | NumPy/SciPy plus scikit-learn | Reproduce the source's applicable charge-comparison method and evaluate class trade-offs. A simple baseline is mandatory. |
| Learned model | scikit-learn verified for the first linear/tiny-MLP comparison; PyTorch remains an option if a waveform CNN is justified | Use established estimators and explicit numerical exports. The first comparison did not require a larger framework. |
| Fixed-point export | Explicit NumPy integer reference plus versioned JSON metadata and raw parameter bytes | Control rounding, accumulator widths and saturation. Framework quantization alone is not a hardware arithmetic specification. |
| FPGA implementation | Small SystemVerilog modules, Vivado Tcl builds | Reuse current UART and build conventions; maintain direct control of writable parameters. |
| Simulation | Existing Icarus Verilog for supported modules; Vivado xsim for device-specific behaviour | Verify integer equivalence and failure paths. Investigate tool disagreements rather than treating one simulator as proof. |
| Hardware transport | pyserial and USB UART, initially the existing 115200-baud setting | A correctness/replay interface, not proof of high acquisition bandwidth. |
| Verification | pytest for new pulse software; self-checking RTL benches | Test splits, numerics, framing, reset and model updates as implemented. Preserve existing unittest checks. |
| Results | JSON/CSV, plots with Matplotlib, compact Markdown evidence reports | Keep enough metadata to reproduce each result. A fixed run manifest is sufficient initially; no hosted tracking service is required. |
| Demonstration | Streamlit after the command-line path is stable | A convenient local view. The interface consumes saved metrics; it does not define the benchmark. |
| Continuous checks | GitHub Actions for small software and supported RTL tests after setup | Do not assume hosted runners have Vivado, licenses or the physical board. Preserve a separate local hardware report. |

### Why start with RTL rather than commit to a compiler?

The first preferred candidate is a small feature-based classifier whose arithmetic and writable memory interface are simple enough to implement explicitly. If data requires a substantially larger raw-waveform CNN, do a short hls4ml feasibility comparison before writing it by hand. hls4ml supports external weight-memory interfaces in selected backends, but its documentation flags the feature as subject to reimplementation and leaves update correctness to the integrator. Do not assume an automatic, compatible hot-update pipeline. FINN is another existing toolchain to consider if the selected quantized architecture warrants it.

This is a model-dependent decision, not a permanent requirement to write every neural operation manually. Do not install a second HLS toolchain until its benefit and compatibility with the device and writable parameters are established. [hls4ml introduction](https://fastmachinelearning.org/hls4ml/intro/introduction.html) · [External BRAM support and limitations](https://fastmachinelearning.org/hls4ml/advanced/bramfactor.html)

## Data and scientific validation

Use [Zenodo record 16730902, v2](https://zenodo.org/records/16730902) as the first dataset candidate. The 77.8 MB `Datasets.zip` is distinct from the full 23.4 GB bundle of models/results. Do not download the full bundle by default. The custodian describes AmBe and PuBe recordings; time-of-flight ground truth is specifically described for PuBe. Confirm the actual subset's labels rather than extending that statement to every file.

The [author toolbox](https://github.com/HaoranLiu507/PulseShapeDiscrimination) provides conventional and learned methods. Its README and file layout may change; record the exact upstream revision when adopting code. Review the data license, attribution, dependencies and preprocessing; do not execute downloaded pretrained pickle/model artifacts to inspect waveform data.

The data audit must establish:

- File inventory, checksum, dataset version, license and original citation.
- Pulse sample count, sample rate if supplied, baseline region, polarity, units, label meaning and class balance.
- Available run/acquisition/event IDs; exact duplicates and related recordings across supplied splits.
- Whether energy or signal-strength information is a measured physical quantity or a derived proxy. Do not invent physical calibration for a waveform amplitude.
- Saturated, truncated, nonfinite, malformed or otherwise unusable inputs.
- Which train/validation/test splits can be supported honestly. If acquisition grouping is missing, disclose the limitation and avoid claiming independent-session generalization.

Preserve a source-compatible benchmark first. Explore additional condition-held-out tests only with a documented rationale. Fit preprocessing and tune thresholds exclusively on training/validation data; freeze decisions before final test evaluation. Duplicates must not cross splits. Synthetic perturbations can test robustness, but are not independent real detector measurements.

### Baseline sequence

1. Conventional charge/shape comparison with validation-selected integration windows and threshold.
2. A simple learned classifier on a few explicit pulse features.
3. A small 1D CNN only if the added quality justifies the computation.
4. Quantized versions of the candidates that remain worthwhile.

The conventional implementation is a reference algorithm, not a claim to have benchmarked the proprietary CAEN product. Likewise, author-paper results are not our results. Report quality, preprocessing and timing scope consistently across methods.

Primary quality comparison: desired-event recall at the same false-positive operating point, including difficult/low-signal ranges where supported. Choose the operating point using validation data and the available event counts; report uncertainty, class counts, ROC curves and per-class errors. A small test set cannot substantiate extremely rare false positives. Dataset class proportions also do not directly establish false alarms per second in an instrument. [Metric reference](https://scikit-learn.org/stable/modules/model_evaluation.html)

## Hardware and protocol requirements

Basys 3 is the first proof board, not an assumed production product. The board has 90 DSP slices and 1,800 Kbits of BRAM, approximately 225 KiB before allocation overhead. The existing designs use its 100 MHz clock. Do not promise a model size or deadline before examining the workload and routed reports. [Board reference manual](https://digilent.com/reference/_media/reference/programmable-logic/basys-3/basys3_rm.pdf)

Before implementing, specify:

- Sample count and signedness, byte order, preprocessing and fixed-point scales.
- Request length, protocol version, sequence ID, command and payload integrity check.
- Output label, optional raw score, active model ID, measured cycle count and status.
- Timeouts, malformed input rejection, sequence handling and reset behaviour.
- Streaming valid/ready behaviour, buffer depth and observable overflow policy. Flow control on replay does not mean a physical detector can be paused.
- Build metadata and model compatibility checks. A checksum checks corruption, not authenticated deployment.

First update mode: stop accepting new pulses, finish outstanding work, load and verify compatible parameters, run golden vectors, activate the new version and resume. Retain a known-good parameter image on the host for rollback. Dual-bank continuous updates can follow if memory and the use case justify them. Keep the bitstream fixed for compatible updates; a changed architecture or incompatible preprocessing can still require a new build.

## Timing: exactly what we will measure

| Quantity | Definition |
| --- | --- |
| Core processing latency | Last input sample accepted by the processing block to valid result, measured in clock cycles. State whether buffering/preprocessing is included. |
| Input-to-result latency | First sample accepted to valid result, including the defined observation window. |
| Throughput | Sustainable event rate / initiation interval under the supported input pattern; different from reciprocal latency when pipelined. |
| Replay round-trip | Host request through serial transfer to returned result, measured on the host. |
| Update time | Transfer, verification, activation and total acquisition pause, separately where measurable. |
| Live sensor-to-result | A later measurement requiring the actual acquisition interface and its timing. Not available from UART replay. |

At 115200 baud with 8N1 framing, 512 payload bytes alone take about 44.4 ms to transmit. This is an illustration (256 samples at two bytes each), not the selected waveform format. A microsecond core could coexist with a millisecond serial round-trip. Batch/buffer repeated computation can measure core throughput independently, but must be labelled as a replay experiment. A USB display refresh is not an inference-rate measurement.

Set an explicit core-latency and resource target after the data/model audit, before hardware optimization. Choose a real acquisition deadline with an evaluator later. Publish achieved values and failures; do not retrofit a success target to a favourable run. Board-level power is optional until a suitable measurement method exists; synthesis estimates do not establish measured energy savings.

## Milestones and acceptance gates

| Milestone | Deliverable | Done when | Board needed? |
| --- | --- | --- | --- |
| M0: reproducible setup | Isolated environment, verified tools, dependency lock and smoke checks | A clean setup can run the agreed smoke test; missing tools are documented | No |
| M1: data audit | Manifest, sample plots, label/provenance notes, leakage checks and split plan | Data suitability and limitations are explicit; no training/test contamination | No |
| M2: software baselines | Conventional and small learned candidates plus held-out comparisons | Validation choices frozen; saved results establish whether ML is worthwhile | No |
| M3: integer model | Export format, reference arithmetic, golden vectors and width analysis | Numerical changes meet a predeclared quality tolerance; operations fit a plausible budget | No |
| M4: RTL and updates | Integrated preprocessing/classifier, framing and parameter loader | Reference agreement, malformed traffic/reset/update failure checks pass in simulation | No for simulation; board later |
| M5: measured board run | Routed implementation, actual result logs, timing and update demonstration | Full claimed computation runs on Basys 3; all golden cases match; scope is explicit | Yes |
| M6: demonstrable package | Replay display, reproducible report and short demo | Another teammate can reproduce results and identify limitations | Yes for board claims |
| M7: application pilot | Partner data, real interface and incumbent comparison | Evaluator confirms a useful requirement-level improvement and a credible next engagement | Appropriate hardware |

Work in milestone-sized commits, not one giant change or arbitrary commit inflation. Example messages: `Audit public pulse data`, `Add charge comparison baseline`, `Compare compact pulse models`, `Export integer pulse classifier`, `Verify pulse inference RTL`, `Add verified parameter updates`, `Measure board pulse inference`, `Add pulse replay demo`.

A rough planning allowance is several weeks for M0-M6, with the largest unknowns in data suitability and hardware implementation. This is not a delivery commitment. Customer discovery runs alongside M1-M5; arrange a small set of focused engineer conversations and seek one concrete workflow, data access and a technical evaluator. A fast public-data demo alone cannot validate demand.

## Current next coding task

Software/RTL correctness and full-pipeline device fit/registered-core timing are verified: [device report](device-fit/README.md). Next implement replay framing, packet/controller validation, recovery and actual board clocking, initially targeting 45 MHz. Instantiate the classifier with a proper controller; the registered timing shell is analysis only. Reclose timing with real pins, clocks and interface constraints before physical replay. Preserve frozen numerics, safe updates, mapped verification and the waveform regression. No new training or unsupported 100 MHz/physical speed claim.

Only after the complete simulation agrees should Vivado route the design and the board measure it. The current UART is a replay transport, and a 1,001-sample 16-bit frame alone takes about 174 ms at 115200 baud/8N1; separate that from FPGA core-cycle measurements. Live ADC integration and acquisition timing remain later partner-specific work.
