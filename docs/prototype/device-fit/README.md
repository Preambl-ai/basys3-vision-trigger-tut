# Full pulse pipeline: FPGA fit and clock results

**Executed December 20, 2026.** The complete classifier fits the Basys 3's
`xc7a35tcpg236-1`. Its **highest tested passing registered-core target is
47.5 MHz**. A 50 MHz target narrowly fails. We recommend **45 MHz for initial
integration**, with more setup margin, and another timing check after adding
the real controller and clock generator.

These are Vivado synthesis, placement/routing and mapped-functional simulation
results. No board was programmed and no physical speed or power was measured.

## What was included

The build retains the entire `pulse_classifier`: a 1,001-word waveform buffer,
baseline/first-peak/window arithmetic, nine-statistic decision, writable active
and staging coefficients, numerical safety checks and frame-wide update lock.
Samples, weights, statuses, tags and control inputs remain variable. It is not
a fixed waveform or fixed-weight demonstration.

The classifier's three RTL source files are unchanged from `caa97bd`.
[Build contract and refinement](../device-build-contract.md) ·
[Full waveform simulation](../waveform-pipeline/README.md).

## Does it fit?

The selected 47.5 MHz routed build uses:

| Resource | Used / available | Device use |
| --- | ---: | ---: |
| LUTs | 3,157 / 20,800 | **15.18%** |
| Flip-flops | 1,538 / 41,600 | **3.70%** |
| DSP arithmetic blocks | 18 / 90 | **20.00%** |
| 18-kilobit block RAMs | 1 / 100 | **1.00%** |
| Global clock buffers | 1 / 32 | **3.13%** |

This includes **173 analysis boundary registers**. The classifier itself uses
1,365 flip-flops; the buffer occupies one RAMB18E1. Both coefficient banks
retain all 108 bits each. All 5,446 routable nets were fully routed, with zero
routing errors and zero error-level DRCs. Check-timing coverage reported zero
missing clocks, missing input/output delays, unconstrained internal endpoints
or combinational loops.

[Routed utilization](runs/pulse-registered-47p5/utilization-routed.rpt) ·
[Hierarchy](runs/pulse-registered-47p5/hierarchy-routed.rpt) ·
[Route status](runs/pulse-registered-47p5/route-status.rpt) ·
[Timing coverage](runs/pulse-registered-47p5/check-timing.rpt).

## What clock passed?

The registered-boundary runs use an explicit BUFG and registers on every core
input/output. Every physical register-to-register path is included, including
paths from the input boundary registers and to the output boundary registers.
No false paths or multicycle exceptions were used. Clock uncertainty is 0.200 ns
in addition to the tool's device/jitter model.

| Nominal target | Worst internal setup slack | Worst internal hold slack | Registered-core result |
| ---: | ---: | ---: | --- |
| 45 MHz | +1.487 ns | +0.050 ns | **Pass** |
| 47.5 MHz | +0.265 ns | +0.050 ns | **Pass — highest tested** |
| 50 MHz | -0.132 ns | +0.050 ns | **Fail** |

Positive slack means the path meets its modeled requirement; negative means
it misses. Vivado rounds clock periods to picoseconds: the 47.5 MHz target uses
21.053 ns, approximately 47.499 MHz. This is a tested target, not an exhaustive
maximum-frequency result. A different placement, controller, clocking scheme
or device can change the result.

[47.5 MHz internal setup paths](runs/pulse-registered-47p5/internal-setup.rpt) ·
[Internal hold paths](runs/pulse-registered-47p5/internal-hold.rpt) ·
[Failed 50 MHz setup paths](runs/pulse-registered-50/internal-setup.rpt).

### Why the global timing report still says constraints are not met

This is an **out-of-context core build**, without assigned board pins or an
external transmitter/receiver. The ports outside the analysis registers use
explicit zero input/output-delay budgets, and their routes are not physically
defined. Vivado warns that OOC port timing is not accurate. The selected run's
global external hold slack is **-2.366 ns**, which is retained in the full report.
We do **not** claim full board/interface timing closure.

The passing result above is specifically the completely routed, clocked
register-to-register core. All real core interface paths are inside those
analysis registers. The separate global diagnostics remain visible in
[timing-routed.rpt](runs/pulse-registered-47p5/timing-routed.rpt) and the machine
summary explicitly records `global_ooc_timing_passed: false`.

The initial unbuffered diagnostic trials are also preserved: 100 MHz had
-8.650 ns setup slack; 50 MHz had -0.785 ns. They lacked the registered analysis
boundaries/explicit clock buffer and also had invalid external hold assumptions.
They are not counted as passing core targets. See [all five attempts](summary.json).

## What limits the clock?

The worst registered path runs from a **staged coefficient** to the enable that
activates the new bank. Its safety proof checks that possible sums fit the
44-bit accumulator. In the selected run it traverses 20 logic levels with
20.232 ns data-path delay. The bottleneck is this activation check, rather than
the waveform storage capacity.

The primitive inventory shows 16 DSPs in coefficient-bound checking and two in
the decision multiply. Vivado's DRC warnings recommend additional DSP pipeline
registers; its RAM mapping also notes an optional output-register opportunity.
These are recorded optimization suggestions, not measured power savings.
No classifier logic or update semantics were changed to improve this result.
A future sequential/pipelined safety check would need its own interface and
regression work because it changes configuration acknowledgement timing.

## Did the mapped hardware still calculate correctly?

**Yes: 44 frozen waveform/bank combinations passed vendor XSim simulation of
the selected mapped build**, checking exact margins, labels, peaks, statuses
and tags. The 50 MHz mapped build also passed functional simulation despite
failing timing: functional simulation alone cannot validate a clock target.

The bench tests the entire mapped analysis harness because synthesis can move
constant connections across hierarchy boundaries. The input/output analysis
registers add two clocks: its observed latency is 1,015 clocks, preserving the
classifier's 1,013-clock schedule. The analysis shell registers handshakes
independently; **it is not a deployable transport controller**. Actual board
integration should instantiate `pulse_classifier` with a real controller.

This is a functional netlist simulation with vendor primitives and global-reset
startup, without SDF timing delays. Static timing is the separate clock check.

The earlier full RTL suite also passed again: 186 raw waveforms, 744 four-bank
classifications, frame/reset/update tests and seven deliberate fault checks
across the waveform and decision suites. **115 Python tests passed**, including
new evidence-parser and simulator failure checks. The model, precision and
earlier accuracy results are unchanged.

[Selected mapped test report](mapped/pulse-mapped-47p5/report.json) ·
[Mapped simulation log](mapped/pulse-mapped-47p5/command-02.txt) ·
[RTL regression](rtl-regression/report.json) · [Software test output](software-tests.txt).

## What does that mean for latency?

Using the passing clock period, 1,013 core clocks correspond to about **21.33 µs
after the final sample**. This is a clock-based estimate, not a board measurement.
Waveform acquisition occurs before it; communication and result stalls add
time. It is not the reciprocal of sustainable complete-frame throughput.
At the proposed 45 MHz integration target, the corresponding estimate is about
22.51 µs. A physical UART replay will also include its much longer transfer time.

## Reproduce

From the repository root in PowerShell, with Vivado 2025.2 installed:

```powershell
& 'C:/AMDDesignTools/2025.2/Vivado/bin/vivado.bat' -mode batch -nojournal -log build/pulse-fit-repeat.log -source scripts/build_pulse_fit.tcl -tclargs 47.5 build/pulse-fit-repeat registered
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_mapped --netlist build/pulse-fit-repeat/mapped.v --output build/pulse-mapped-repeat
.\.venv-pulse\Scripts\python.exe -m pulse.simulate_waveform --output build/pulse-regression-repeat
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
```

Use fresh output names. `pulse.device_report --run <directory>` summarizes a
published run containing its `inputs.json` source manifest; registered timing
cannot pass with missing checks, negative internal slack or timing exceptions.
The raw `clock.xdc`, used build-script snapshot, source identities and compressed
Vivado log accompany every published attempt. Reports name Vivado 2025.2 build
6299465 and the -1 speed model. Checkpoints, mapped netlists and simulator files
remain under ignored `build/`, and are reproducible through the script. No
bitstream is produced.

## Next step

Implement the actual replay/parameter controller and clock-generation scheme,
initially targeting 45 MHz, then synthesize and route the integrated board top
with real pin/interface constraints. Verify packet lengths, CRC/model checks,
timeouts/recovery and coefficient-update behaviour before board replay. This
milestone establishes core feasibility; live acquisition, power and customer
advantage still need their own evidence.

[Work log](WORK_LOG.md) · [Current state](../CURRENT_STATE.md) · [Prototype plan](../README.md)
