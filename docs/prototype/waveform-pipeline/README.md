# Raw waveform pipeline: simulation results

**Executed December 14, 2026.** We now have a connected hardware description
that accepts a digital pulse waveform, extracts its nine shape statistics and
returns a classification. All results here are **functional RTL simulation**.
The design has not been synthesized, routed or run on the physical Basys 3.

## What we built, simply

The earlier decision engine needed someone else to provide nine numbers. The
new front end produces those numbers directly from the waveform:

**1,001 signed sample words → frame buffer → baseline and first peak → nine
exact statistics → existing decision engine → margin, label and status.**

The input words are the frozen model's signed 16-bit codes, with four fractional
bits. They are digital values, not an analog detector connection. Floating-point
conversion, physical ADC calibration and signal acquisition are outside this
component.

| Component | Responsibility |
| --- | --- |
| [pulse_statistics.sv](../../../rtl/pulse/pulse_statistics.sv) | Buffer the frame, sum the first 128 samples, locate the first largest sample and compute the nine inclusive charge/height statistics. |
| [pulse_classifier.sv](../../../rtl/pulse/pulse_classifier.sv) | Connect the extractor to the existing decision engine; keep one frame in flight and block coefficient updates until its result is delivered. |
| [Existing decision engine](../decision-engine/README.md) | Multiply the nine statistics by the active coefficients, sum and classify. Its implementation is unchanged. |
| [Simulation runner](../../../pulse/simulate_waveform.py) | Generate checked raw-word cases, execute the benches, test deliberately faulty variants and rerun the previous decision suite. |

For each window, the extractor computes
`128 × raw window sum − nominal window length × baseline sum`.
This retains the exact fractional mean baseline without division or rounding.
Window endpoints, first-maximum ties, signs, invalid-row zeroing and composite
status bits reproduce the frozen M3 contract.

Invalid windows still calculate their total using clipped reads and the nominal
window length before deciding whether to add the nonpositive-charge status.
This matters: replacing that rule with a more convenient one would silently
change the reference. Host error bits are preserved. Invalid frames return
zero statistics/margin and a rejected label.

The full [interface and arithmetic contract](../waveform-contract.md) was
committed before implementation. It defines the ports, window lengths, reset,
fixed frame count and update rules.

## What passed

| Check | Executed result |
| --- | --- |
| Raw waveform corpus | **186 frames:** 11 frozen M3 fixtures, 47 further synthetic boundary/status cases and 128 seeded random waveforms. |
| Independent Python checks | Direct Python sums agreed with the NumPy prefix-sum implementation for every frame before simulation. Frozen raw-word hashes, expected statistics and all four bank decisions were verified. |
| Extractor simulation | **1,674 exact statistics**, plus every peak, status and tag; input gaps and output stalls passed. |
| Integrated simulation | **744 waveform classifications across all four banks**; 6,696 internal statistics and every peak, status, tag, margin and label matched. This includes all 44 frozen waveform/bank combinations. |
| Lifecycle simulation | Unconfigured input blocking, header/config arbitration, fixed word count, truncated-frame waiting, buffer reuse, seven reset boundaries, blocked/resumed updates and 20 continuous-ready frames passed. |
| Fault detection | Four deliberately faulty waveform variants were rejected by assertions and nonzero simulator exits. |
| Earlier decision suite | All three benches passed again: 2,186 arithmetic cases, 19,674 partial sums, streams/reset/update checks and three existing fault checks. |
| Pulse software suite | **100 passed**; no new dependencies were installed. |

The synthetic cases include legal peaks at 138 and 820, adjacent illegal peaks,
first/last sample peaks, tied maxima, positive and negative full-range baselines,
zero/negative total charge, contributions exactly inside/outside integration
boundaries, and host-error combinations. Random frames include full-range
signed codes and constructed pulse shapes with varying baselines.

These are implementation checks, not 186 new physical measurements or a new
accuracy benchmark. The earlier learned primary **408/421** software result and
the conventional integer regressions remain unchanged in the
[M3 report](../integer-reference/README.md). No model was retrained or tuned.

## Reset, stalls and parameter safety

The block accepts a frame header, then exactly 1,001 sample handshakes. A header
and sample offered together accept only the header. Sample gaps do not advance
the count, baseline or peak. Extra words and headers offered during processing
or a stalled result are not accepted.

Reset cancels the transaction and clears configured coefficients. The caller
must reload parameters and send a new complete frame. The RAM contents are not
reset; each new frame overwrites all locations before they are read. Tests
reset partial capture, scan, pipeline drain, statistic handoff, decision work
and pending output, then check that no cancelled result appears.

Configuration is locked from header acceptance through result delivery, not
merely during the final nine calculation cycles. A pending update resumes after
delivery; the same test waveform was then correctly classified using a newly
activated bank. Existing staging/completeness/width guards remain in force.

The interface has **no byte framing, last-word marker, CRC parser or automatic
timeout**. A truncated frame waits for its remaining samples or reset. A later
transport controller must handle malformed lengths, communication recovery and
PIQ1 packet validation. The fixed-size word interface must not be presented as
that completed controller.

## Cycle counts and limits

| Quantity | Asserted functional result |
| --- | --- |
| Last accepted sample → statistic output valid | **1,003 clocks**: synchronous buffer scan, drain and correction. |
| Last accepted sample → classification output valid | **1,013 clocks**, including the statistic handoff and decision stage. |

Acquiring the frame happens **before** these intervals. Sample gaps extend
acquisition; result stalls extend delivery. These counts do not establish a
clock frequency, latency in seconds, sustainable live-event rate or power use.
The testbench's 10 ns clock is a stimulus, not proof of 100 MHz timing closure.

This first implementation processes one frame at a time. It uses a 1,001-word
buffer and a synchronous read path; memory mapping and device resources remain
unmeasured. A replay producer can honor ready signals, while a real detector
cannot necessarily pause. Continuous acquisition will need an explicit
buffering/dead-time strategy and a measured workload requirement.

## Reproduce and inspect the evidence

From the repository root, use the existing pulse environment and Icarus Verilog
(`iverilog` and `vvp`) on PATH. No board, raw dataset download or training is needed.

```powershell
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_waveform --output build/pulse-waveform-next
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
```

Choose a new/empty output directory to preserve earlier evidence. The runner
records tool versions, source/corpus hashes, commands, return codes and outcome
in `report.json`, with command logs alongside it. Large generated frame corpora,
compiled simulations and deliberately faulty RTL copies remain in ignored
`build/`.

The [published report](report.json) maps all commands to their logs. Passing
waveform benches are [03](command-03.txt), [05](command-05.txt) and
[07](command-07.txt). Expected fault failures are [09](command-09.txt),
[11](command-11.txt), [13](command-13.txt) and [15](command-15.txt): last-peak
tie handling, an excluded window endpoint, a wrong nominal total length and an
unlocked in-flight update. `FATAL` in those four logs is intentional. The
[decision regression report](decision-regression/report.json) and its logs
record the unchanged engine's passing suite and three expected fault failures.

Icarus Verilog and vvp reported version **12.0 development build**; exact build
strings are retained in the reports. Its existing notice about constant selects
in the decision engine's `always_comb` broadens sensitivity; all compilations
and production assertions passed. This is not a device-tool timing report.

## What this means for Preambl

We have progressed from testing a decision on precomputed statistics to testing
the connected digital waveform-to-decision computation. The tested hardware
description reproduces the frozen software arithmetic from input codes onward.
It does not establish detector generalization, an advantage over commercial
instruments, live acquisition, physical FPGA speed or a customer requirement.

Next prepare a constrained Basys 3 build for this complete arithmetic pipeline
and inspect synthesis/resource and routed timing reports. Then implement the
replay/parameter transport controller before board demonstration. Functional
arithmetic simulation is complete for this scope; the overall instrument
prototype and M4 transport work remain unfinished.

[Commit work log](WORK_LOG.md) · [Current state](../CURRENT_STATE.md) · [Prototype plan](../README.md)
