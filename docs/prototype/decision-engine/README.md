# Pulse decision engine: simulation results

**Executed December 14, 2026.** The first hardware subsystem now reproduces the
frozen integer decision arithmetic. This is functional RTL simulation, not a
complete waveform classifier or a physical FPGA benchmark.

## What we built, simply

A pulse must first be reduced to nine numbers describing its shape. This engine
takes those **already-computed numbers**, multiplies each by its corresponding
coefficient, adds the nine products and returns a classification.

The engine can load coefficients for any of the four existing banks: learned
primary, learned low-false-positive operating point, conventional primary and
conventional low-false-positive operating point. It uses the frozen arithmetic;
we did not train another model or change its thresholds.

| Part | Behaviour |
| --- | --- |
| Input | Nine signed 32-bit statistics, four upstream error bits and a caller tag. |
| Calculation | One product/addition per clock, using signed 12-bit coefficients and a signed 44-bit sum. |
| Decision | Margin >= 0 means neutron; negative means gamma; invalid means rejected. |
| Output | Exact integer margin, label, status and unchanged tag. |
| Flow control | Capture inputs only when accepted; hold results unchanged until accepted by the consumer. |
| Parameter update | Stage nine words, check completeness and numerical safety, then activate them together. |
| Reset | Cancel pending work/results and require coefficients to be loaded again. |

The coefficient stores are small register arrays in RTL. We have not measured
their mapped resources or claimed they occupy BRAM. The full
[interface contract](../decision-engine-contract.md) defines bus ordering,
commands, statuses and cycle semantics. [Source](../../../rtl/pulse/pulse_decision.sv).

## What passed

| Check | Executed result |
| --- | --- |
| Frozen M3 examples | All 11 statistic fixtures across all four banks: **44 exact decisions**. |
| Additional arithmetic cases | 2,000 seeded random supported-statistic cases and 142 further synthetic boundary/interface cases. |
| Arithmetic total | **2,186 decisions and 19,674 intermediate sums**, all matching the independent scalar Python oracle. |
| Continuous stream | 100 ordered requests; every request interval was ten clocks. |
| Stalled stream | Another 100 ordered requests with deterministic input/output stalls; no loss, duplication or reordering. |
| Parameter failures | Every missing-word position, invalid indices, unsafe activation, writes without begin, abort, repair and rollback. |
| Boundary proof | Coefficient -2048 and values near the accumulator limit; one coefficient count crossing the bound correctly rejects. |
| Isolation/reset | Changed input pins after capture, attempted configuration during work/result stalls, reset during work and stalled output, reset with partial staging. |
| Software regression suite | **92 passed**. |
| Deliberately faulty RTL copies | All three rejected by assertions and nonzero simulator exits. |

Random statistics are constrained by the supported bounds and positive total
charge. They are arithmetic stress tests, not 2,000 additional real detector
events or accuracy evidence. Frozen raw waveform files are **not fed through
this engine**; their already-verified statistics are the inputs at this stage.

The fault checks temporarily introduce unsigned multiplication, a wrong
zero-margin decision and a disabled coefficient-width guard. They show that
the tests detect these mistakes. Those files are generated only in ignored
`build/`; the production RTL retains the correct operations. Expected `FATAL`
messages in the final three mutation simulation logs are intentional.

## Timing: what the numbers mean

The result becomes valid nine rising edges after the input request is accepted.
With a continuously ready consumer, a new request is accepted every ten clocks.
The bench checks this schedule; a stalled consumer can delay delivery and the
next request.

These counts cover the **decision stage only**. They exclude waveform capture,
baseline calculation, peak finding, charge windows, transport and host work.
The bench uses a 10 ns clock as a simulation stimulus. We have not established
that this implementation meets 100 MHz on Basys 3, or measured its latency in
seconds, DSP/BRAM usage, power or sustained live-event rate. No synthesis,
routing or board programming was performed for this milestone.

## How updates are protected

Loading a few new coefficients does not immediately change the active decision.
The engine keeps the old bank until all nine staging words are written and an
activation command passes its safety check. Failed activation leaves the active
bank intact; staging can be repaired or discarded. The host can reload an old
bank for rollback.

The safety check computes the maximum absolute sum using all nine entire-range
statistic bounds. It rejects a bank whose conservative bound exceeds `2^43-1`.
For example, `[2047,2047,2037,0,0,0,0,0,0]` has bound **8,794,910,244,480** and
passes. Raising its third coefficient to 2038 produces **8,796,302,732,160**,
which exceeds the maximum **8,796,093,022,207** and rejects.

Configuration waits until the current request has finished and its result has
been delivered. A nine-word staging store is not a concurrent, uninterrupted
acquisition update system. PIQ1 byte parsing, CRC/schema/model checks and serial
transport are not implemented in this RTL; the existing Python decoder checks
the packet before these simulations generate coefficient words. There is no
authentication mechanism or complete instrument controller yet.

## Reproduce

Run from the repository root with the existing pulse environment and Icarus
Verilog (`iverilog` and `vvp`) on PATH. No board, download or raw dataset is needed.
Environment setup remains in [the pulse guide](../../../pulse/README.md).

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_decision --output build/pulse-decision-next
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
```

Choose a new/empty output directory. Earlier reports are not overwritten. The
runner generates cases, compiles and executes all three benches, performs fault
checks, applies timeouts and returns an error on unexpected failures. Raw
commands, tool versions, return codes, source hashes and corpus identities are
recorded in [report.json](report.json). The committed command logs are
`command-00.txt` through `command-13.txt`; their names map to the report's command
list. Successful bench runs are logs [03](command-03.txt), [05](command-05.txt)
and [07](command-07.txt). Expected mutation failures are logs
[09](command-09.txt), [11](command-11.txt) and [13](command-13.txt).

Tool versions in this run: Icarus Verilog and vvp **12.0 development build**,
with the exact build identification in the report/logs. Icarus emits a notice
that constant selects in `always_comb` broaden the sensitivity set; compilation
and all assertions still pass. This is not a synthesis or timing report.

For the underlying RTL commands without the runner, use the command arrays in
the report after generating cases with `python -m pulse.decision_vectors`.
All generated `.vvp` files, large corpus files and faulty copies stay ignored.

## What this proves and what comes next

This provides evidence that the described hardware performs the selected
decision arithmetic and obeys the tested interface/update rules. It does not
prove that learned processing beats existing instruments, that the model
generalizes to another detector, or that the FPGA offers a speed/power advantage.
The existing 408/421 learned primary software result and conventional integer
regressions remain unchanged in the [M3 report](../integer-reference/README.md).

Next implement the exact raw-waveform buffer and statistic extractor: compare
all peaks, statuses and nine statistics with the 11 frozen fixtures, then feed
that extractor into this engine. End-to-end waveform simulation precedes device
timing, physical board replay and instrument-interface claims.

[Work log](WORK_LOG.md) · [Current state](../CURRENT_STATE.md) · [Prototype plan](../README.md)
