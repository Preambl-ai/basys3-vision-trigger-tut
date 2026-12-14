# Preambl project guidance

## Read first

- `docs/prototype/CURRENT_STATE.md`: verified progress, active scope and next task.
- `docs/prototype/README.md`: proposed detector-pulse prototype and acceptance gates.
- `docs/prototype/decisions.md`: choices, rationale and decisions still open.
- `docs/prototype/CODEX_HANDOFF.md`: session handoff and development workflow.

Read the relevant source files before editing. The repository contains an earlier vision project and a proposed pulse-classification track; keep their evidence separate.

## Active objective

Investigate a small, updateable detector-pulse classifier on Basys 3. Data auditing, verified splits, conventional/learned comparisons and the integer software reference are complete; read current state before repeating them. The connected raw-code waveform-to-decision RTL now passes self-checking simulation. Next is a constrained full-pipeline Basys 3 build with synthesis/resource and routed timing reports, then transport integration before board claims. Do not assume a neural network or FPGA improves a customer's workflow until measured against an appropriate alternative. Weak-signal classification is the first application hypothesis; pile-up recovery, other instruments and new hardware are later decisions.

## Evidence and data

- Distinguish proposed, simulated, synthesized, routed and board-measured results.
- No complete detector classifier or full ResNet8 has been demonstrated on this FPGA. Old CPU image results are not pulse or FPGA results.
- Keep test data isolated from model, threshold and preprocessing selection. Audit duplicate waveforms and acquisition groups; disclose missing provenance.
- Preserve the learned experiment protocol and frozen preferred model. Its one-event primary test improvement is not robust proof of benefit; a test-only neural operating-point observation must not retrospectively change the chosen model.
- Preserve the integer protocol, selected image and all 12 precision outcomes. Both learned banks preserved test labels; the conventional integer banks each changed one. Do not tune precision against those observed test cases or replace the original float baseline with its degraded integer result to claim a learning gain.
- Record source version, license, hashes, label meanings, splits, seeds and tool versions. Keep large raw/processed data and runs out of Git; use the ignored data and runs directories.
- Keep private conversations and partner data out of public documentation and commits. An individual discovery conversation does not automatically change the active strategy.
- Do not invent command success, dataset contents, benchmarks, customer requirements or buying interest. Do not run downloaded model pickle/checkpoint files as part of a data audit.

## Implementation

- Reuse working UART/build components when appropriate; preserve earlier vision demos.
- Pulse acquisition/audit code lives under `pulse/`, with checks in `tests/pulse/`. The statistics-to-decision subsystem is implemented under `rtl/pulse/`, with passing benches under `sim/pulse/`. Exact waveform preprocessing and its decision integration now pass simulation; see `docs/prototype/waveform-pipeline/README.md`.
- Use an explicit integer reference for hardware numerics, including scaling, rounding, saturation and accumulator bounds.
- Measure FPGA core cycles separately from serial transfer and host processing. Recorded replay is not live sensor-to-result timing.
- Parameter changes must not affect an in-flight pulse. Prefer stop/load/verify/activate initially, with host-retained rollback, if dual banks do not fit.
- Integer schema and vectors: `docs/prototype/integer-reference/`. Signed 16-bit input words, 12-bit coefficients, selected-bank shared bound 44 bits. That width is proven for this image, not every future update; validate new parameters against the implemented width. Statistics-to-decision RTL simulation has passed; read `docs/prototype/decision-engine/README.md`. The complete fixed-code waveform arithmetic path is simulated; no board run or full transport controller exists.

## Existing verification commands

Run from the repository root in PowerShell. Verify required tools are available first.

```powershell
New-Item -ItemType Directory -Force build | Out-Null
iverilog -g2012 -s uart_echo_tb -o build/uart_echo.vvp rtl/led_blink.sv rtl/uart_byte.sv rtl/uart_echo.sv sim/uart_echo_tb.sv
vvp build/uart_echo.vvp
```

The existing frame test and Vivado commands are documented in `docs/basys3-setup.md`. Legacy ML checks use `python -m unittest discover -s ml -p test_compact.py` with that experiment's dependencies. Do not imply these commands test a pulse classifier.

Pulse software checks: `.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q`. Reproduce the data audit with `.\.venv-pulse\Scripts\python.exe -m pulse.download` followed by `.\.venv-pulse\Scripts\python.exe -m pulse.audit`. See `pulse/README.md` for manifest and frozen-baseline commands. These checks cover data tools and conventional software arithmetic, not FPGA inference.

## Working style

- Explain changes simply. Work in small functional milestones, with meaningful simple commit messages when committing.
- Check `git status` first and preserve unrelated work. Do not split commits merely to increase the count.
- Add meaningful tests for data leakage, numerical equivalence, protocol failures and updates as those components are implemented. Run checks appropriate to the actual change.
- At a milestone, update `CURRENT_STATE.md` with executed commands, results, unresolved limits and the next concrete task. Keep stable rationale in `decisions.md`.
- Version-pin dependencies after a working environment is resolved. Do not replace the earlier vision environment as a side effect of pulse setup.

Decision RTL checks (no board or raw dataset required): `.\.venv-pulse\Scripts\python.exe -m pulse.simulate_decision --output build/pulse-decision-next`. Choose a new/empty output directory; the runner preserves earlier evidence. This runs three benches and verifies three intentionally faulty variants fail. That subsystem milestone had 92 passing software checks. Full waveform checks: `.\.venv-pulse\Scripts\python.exe -m pulse.simulate_waveform --output build/pulse-waveform-next`. Current software suite: 100 passing checks. The runner also reruns the original decision suite. No board/data download needed. Next obtain full-pipeline synthesis/resource and routed timing reports; keep fixed model/numerics and preserve raw-waveform simulation. Serial framing/PIQ1 parsing remain pending.
