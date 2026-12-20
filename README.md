# Basys 3 Vision Trigger

A Preambl prototype for running a small camera classifier on a Basys 3 FPGA. The first demo detects when an eraser crosses a marked lane.

## Next prototype: detector signals

The active track is a small, updateable detector-pulse classifier on the same board. The public-data audit, conventional baseline, learned-model comparison and integer software reference are complete. The connected raw-waveform extraction and decision hardware now pass simulation, including frame-wide update locking. Device fit and registered-core timing are now verified: the highest tested passing target is 47.5 MHz. Transport/clock integration and board execution remain next. No detector classifier has been demonstrated on the FPGA. The earlier vision results below remain a separate experiment.

[Prototype architecture, stack and milestones](docs/prototype/README.md) · [Current state](docs/prototype/CURRENT_STATE.md) · [Continue in Codex](docs/prototype/CODEX_HANDOFF.md)

**First data audit complete:** inspected 39 waveform files, checked source integrity and label lengths, and found cross-energy duplicate identities that must not leak between development and evaluation. No exact overlap was found within an individual source/energy group's supplied splits. [Findings and pulse preview](docs/prototype/data-audit/README.md) · [Run the audit tools](pulse/README.md).

**Conventional pulse baseline:** charge comparison correctly classified **407/421 held-out test pulses (96.67%; balanced accuracy 96.14%)** in the PuBe 2.0 MeV group. Gates were selected on validation data after fitting thresholds on training data; settings were frozen before testing. Six neutrons were missed and eight gamma events were called neutrons. [Results, split manifest and frozen settings](docs/prototype/charge-baseline/README.md). This is a software reference, not a neural-network or FPGA result.

**First learned comparison:** 15 development fits compared linear classifiers and tiny neural networks. The development-selected **nine-parameter linear model scored 408/421 (96.91%)** on the reused test benchmark; the frozen 8-unit neural candidate scored 405/421 (96.20%). One additional correct event over charge comparison is not a demonstrated substantial advantage. The stricter false-positive experiment shows further trade-offs. [Full results, all attempts, exported weights and golden vectors](docs/prototype/learned-comparison/README.md). That milestone had 43 passing checks; current numerical progress is below.

**Integer reference complete:** development-only precision selection chose 16-bit sample codes (four fractional bits), 12-bit coefficients and a conservative 44-bit shared accumulator requirement. Both learned banks preserved all floating test labels; the primary result remains **408/421**. Each conventional bank changed one test decision, reducing its primary result from 407 to **406/421**; precision was not retuned from that result. [Numerical contract, all candidate formats, parameter image and verification vectors](docs/prototype/integer-reference/README.md). That milestone had **80 passing software checks**. Physical board speed, power and live acquisition remain unmeasured.

**Decision engine simulated (December 14):** the hardware calculation matches **2,186 statistic-level cases and 19,674 intermediate sums**. Coefficient activation checks, reset, result stalls and two 100-request streams pass. Three intentionally faulty variants were caught. That milestone had **92 passing software checks**. The decision stage takes nine calculation clocks, with a ten-clock minimum request interval; no FPGA frequency, full waveform timing or power has been measured. [Simple explanation, reproducible commands and simulation evidence](docs/prototype/decision-engine/README.md).

**Raw waveform pipeline simulated (December 14):** the new buffer/extractor matches all nine statistics, peaks and statuses for **186 signed-code waveforms**. Connected to the unchanged engine, it passes **744 classifications across all four banks**. Frame-wide update locking, reset, sample gaps, output stalls and four injected-fault checks pass. That milestone had **100 passing software checks**. Classification becomes valid 1,013 clocks after the final sample in simulation; frequency/resource fit were unverified at that stage; transport and physical board performance remain pending. [Simple report, commands and evidence](docs/prototype/waveform-pipeline/README.md).

**Full pipeline fits the device (December 20):** Vivado routed the entire classifier for the Basys 3 FPGA. With registered analysis boundaries it uses **15.18% of LUTs, 3.70% of registers, 20% of DSPs and 1% of block RAM**. **47.5 MHz passes internal setup/hold; 50 MHz narrowly fails.** Mapped vendor simulation passed all 44 frozen waveform/bank cases; the full software suite now has **115 passing checks**. We propose 45 MHz for initial integration with more setup margin. This is core timing, with external board I/O still undefined; no board speed or power was measured. [Simple device report and all passing/failing evidence](docs/prototype/device-fit/README.md).

## CIFAR-10 benchmark

On 10,000 test images, ResNet-8 reached **87.19% at about 0.48 ms per image** in float32 and **86.97% at about 0.18 ms per image** with optimized INT8 CPU inference in the latest run. These are median laptop timings. [Results and reproduction steps](docs/cifar10-baseline.md)

The new compact CNN scored **75.74% in float32 and 75.48% in INT8** after 20 training epochs. It uses fewer weights and operations, but misses our **85% accuracy target** and was slower than optimized INT8 ResNet-8 in these CPU runs. [Experiment and saved models](docs/compact-cifar10.md) · [Measured comparison](docs/benchmarks/comparison.md)

## Camera test

The two-layer CNN trained on **9 grayscale images** and correctly classified **9 out of 9 images from a separate recording** on the laptop. Each input is 32 × 32 pixels. This first test used one eraser and one tabletop setup.

![Nine labeled test images showing the eraser inside the lane and crossing either line](docs/eraser-pilot/test-preview.png)

[Full test write-up](docs/eraser-pilot.md) · [Training video](docs/eraser-pilot/train-excerpts.mp4) · [Test video](docs/eraser-pilot/test-excerpts.mp4) · [Terminal output](docs/eraser-pilot/training-output.txt)

## Run the test

In PowerShell, run these from the project folder. Extract the [labeled images](docs/eraser-pilot/labeled-crops.zip) on your first run.

```powershell
python -m pip install -r ml/requirements.txt -r ml/requirements-model.txt
Expand-Archive docs/eraser-pilot/labeled-crops.zip -DestinationPath data/processed/eraser-pilot
python ml/train.py
```

## FPGA progress

- **On the board:** Verified the LED blink and USB serial echo, then sent a 32 × 32 test image and received all 1,024 pixels back.
- **Vivado:** ResNet-8's dot-product circuit and memories routed at 100 MHz. The 64-lane design used 89% of block RAM and would need about 4.95 ms per image for dot products alone. [Fit and timing results](docs/resnet8-fpga-fit.md)
- **Next:** Improve compact-model accuracy or test structural pruning, using validation data, before choosing a model for full FPGA implementation.

## Research: smaller models and faster hardware

We reviewed Qismet and research on pruning, quantization, and FPGA inference. **Compression is worth testing, but its benefit must be measured on the hardware.** Qismet's published results do not establish a quantum advantage.

The recommended experiment compares a directly trained smaller CNN with a structurally pruned model, using INT8 ResNet-8 as the reference. The first compact-model baseline is now measured; pruning and distillation have not been run. [Read the findings, sources, and proposed experiment](docs/research/model-compression.md).

We also reviewed **RRAM and compute-in-memory** as a possible future research track. An RRAM computing array could work alongside an FPGA, but the Basys 3 cannot implement physical RRAM through a bitstream. [Read the RRAM findings, hardware options, and proposed evaluation](docs/research/rram-compute-in-memory.md). No RRAM simulation or hardware experiment has been run in this project.

Our **ROMA review** examines fixed model weights with small, updateable adapters, related vision designs, and possible instrument applications. The proposed next experiment is a small fixed feature extractor with a writable classifier. ROMA's headline results are ASIC design projections, and this architecture has existing prior art. [Read the evidence, limitations, and proposed experiment](docs/research/roma-fixed-model-adapters.md). No adapter experiment has been run in this project.

Our [scientific-instrument research guide](docs/research/adaptable-instruments/README.md) covers applications, fixed/updateable hardware, adaptation, datasets, competing products, integration, and decision gates, with 40 evidence sources. Existing commercial overlap means this remains a hypothesis to validate; no new instrument experiment has been run.

The [November 29 startup direction review](docs/research/startup-direction-review/README.md) audits this research, compares three starting opportunities and 14 company/product ecosystems, and proposes an updateable detector-signal prototype. It includes a [one-page shareable brief](docs/research/startup-direction-review/preambl-one-page-brief.pdf), 31 selected references, and explicit validation gates. The product and customer demand remain unvalidated.

[Basys 3 setup and hardware tests](docs/basys3-setup.md) · [Camera capture guide](docs/capture-clips.md)
