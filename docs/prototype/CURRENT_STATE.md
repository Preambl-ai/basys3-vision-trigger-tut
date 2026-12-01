# Current project state

**Updated:** December 1, 2026. Read this before starting a new coding task. Evidence below is historical unless explicitly stated as a new executed check.

## Active direction

Preambl is investigating updateable FPGA inference inside scientific instruments. First proposed experiment: classify recorded detector pulses, initially neutron/gamma events, and evaluate difficult/weak-signal quality against conventional processing. This public benchmark does not select a final radiation-industry business. Other application tracks and pile-up recovery are deferred.

There is no verified paying customer, partner requirement, target price or production design. Existing commercial and research approaches already overlap. Find a customer-specific quality/timing/integration gap while building the experiment. Do not claim that all conventional instrument processing is slow or inadequate.

## Verified historical project progress

- Basys 3 LED blink, UART echo and a 1,024-pixel 32-by-32 frame round trip were demonstrated.
- The eraser classifier used nine training images and nine images from a separate recording; the small laptop test returned 9/9. This is not broad generalization evidence.
- Existing CPU CIFAR-10 results: ResNet8 float32 87.19%, median 0.4826 ms; INT8 86.97%, median 0.1780 ms, under that run's conditions. See `docs/benchmarks/comparison.md`.
- A ResNet8 MAC/memory subsystem was routed at 100 MHz. The 64-lane option used 64 DSPs and 44.5 of 50 BRAMs; its dot-product schedule was estimated at about 4.95 ms/image. This is not a measured complete-network inference. See `docs/resnet8-fpga-fit.md`.
- No complete ResNet8 or detector-pulse classifier has been demonstrated on the board. No pulse model training, integer export, pulse RTL or parameter-update experiment has run. The first data audit is now executed below.

## Documentation and local tooling inspected for this setup

- Existing repo base for this plan: `fa39312` (shareable brief/research links).
- Existing Vivado executable found at `C:/AMDDesignTools/2025.2/Vivado/bin/vivado.bat`; not on the checked PATH. Presence does not prove every required device/tool component is installed.
- Icarus Verilog and VS Code command-line launchers are available on PATH.
- Earlier `.venv/pyvenv.cfg` identifies Python 3.14.0. A metadata lookup did not find NumPy in that environment during this setup; do not assume historical experiments' dependencies are presently usable. Resolve a separate pulse environment rather than replacing vision dependencies.
- M0 audit environment now uses a separate `.venv-pulse` on Python 3.14.0: NumPy 2.5.5, Matplotlib 3.11.2 and pytest 9.2.0. Complete installed versions are pinned in `pulse/requirements-audit.lock.txt`. `pip check` passed. PyTorch, HLS and demonstration dependencies have not been added to this environment.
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

Create the PuBe 2.0 MeV split manifest, verify supplied labels against their waveform identities, and implement the conventional charge-comparison baseline. Preserve supplied train/validation/test roles within that group, tune on training/validation only and keep test for final reporting. Do not pool energy groups without identity grouping. No board is needed. Neural training follows a trustworthy baseline.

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
