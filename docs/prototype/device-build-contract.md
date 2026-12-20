# Full pulse pipeline device-build contract

Declared December 20, 2026, before executing synthesis/implementation.

## Scope and target

Build the exact `pulse_classifier` hierarchy for Basys 3's
`xc7a35tcpg236-1`: waveform buffer, baseline/peak/window extraction, decision
MAC, active/staging parameters and frame-wide update lock. Sample, status,
tag, ready/valid and configuration inputs remain variable ports; outputs remain
observable. No constant waveform, fixed coefficients or fixture-only top.

Use out-of-context synthesis/placement/routing. This measures a reusable core
and avoids pretending its wide internal bus is a final board pin assignment.
It excludes package I/O, clock-generation hardware, UART/ADC/controller and
external electrical timing. Preserve hierarchy and record mapped primitive
counts by block, writable parameter registers and waveform RAM presence.

## Constraints and clock search

One clock on `clk`; first target **100 MHz** (10 ns). Apply 0.200 ns clock
uncertainty. Inputs except clk and all outputs have explicit zero max/min delay
relative to that clock, representing an ideal synchronous module boundary,
not a measured external device. No false paths, multicycle exceptions or
disabled parameter checks to conceal a slow path. Report setup and hold,
unconstrained timing, route status, DRC and utilization, including critical-path
start/end points and logic. Separate input/output from internal path limits.

If 100 MHz fails, test 50 MHz, then bracket with 25/75 MHz as appropriate; use
further points only to resolve the nearest passing/failing bracket. If 100 MHz
passes, test a higher target, up to 200 MHz for this investigation. This is a
bounded implementation experiment, not an exhaustive maximum-frequency proof.
Keep failed runs. Report the **highest tested passing target**, with the next
tested failure where available. A slack-derived frequency is an estimate for
one placement/route, not a validated target or board measurement.

Fit requires complete routing, no device resource overflow, mapped extractor
and decision logic, retained variable inputs/outputs, waveform block RAM and
active/staging state. Timing pass requires nonnegative worst setup and hold
slack, no unexplained unconstrained timing endpoints and no unexplained error
DRCs under these constraints. Retain raw reports and tool version/source hashes.

## Correctness and publication

Run the existing full waveform/decision regression and software tests. Export
a mapped functional netlist and simulate all 11 frozen raw frames across all
four banks: check tags, peaks, statuses, exact margins/labels and expected cycle
counts. Vendor global-reset startup must finish before transactions start.
This is mapped functional simulation, not a timing simulation or board run.

Preserve the M3 model, precision and frozen evidence. If synthesis reveals a
real implementation problem, document it and make only justified, tested
hardware fixes. Preserve earlier failed evidence rather than rewriting success.
Do not program the board or publish a bitstream as an integrated instrument.

Publish simple explanations, raw resource/timing reports, constraints, commands,
source identities and test outcomes in meaningful commits. Keep checkpoints,
large mapped netlists, simulator binaries and generated work under ignored
`build/`. Translate cycles to a clock-based latency estimate only after a
target actually passes, clearly excluding acquisition/transport and physical
measurement. Next integration remains the replay/parameter transport controller.

## Registered-boundary refinement after the initial route

The first 100 MHz route retained the full core and fit, but had -8.650 ns setup
slack on an internal parameter-activation path. Its -0.689 ns external hold
result was from an unassigned OOC sample port into RAM; the router explicitly
warned that port routing/timing is not accurate. Its clock input also lacked
an explicit mapped clock buffer. Preserve this diagnostic run and the in-flight
50 MHz unbuffered trial; neither establishes a passing complete interface.

For defensible **registered core timing**, add `pulse_fit_top`: an explicit BUFG
and registers on every variable input/output. Report all physical register-to-
register paths, including boundary-register-to-core and core-to-boundary paths,
with no timing exceptions. The standalone ports outside these registers still
have no assigned board pins; retain their global timing diagnostics separately,
but do not interpret them as validated external timing. Internal setup and hold
must both pass; external hold failures must remain visible and explained.

This wrapper is an analysis harness, not a ready/valid transport controller:
its registered handshakes add latency and cannot replace a real interface.
Keep the classifier logic unchanged and simulate the entire mapped harness so
cross-boundary constant propagation remains intact. The analysis input/output
registers add two clocks to its externally observed result latency; they do not
change the classifier's 1,013-clock schedule.
Include harness registers and BUFG in the resource table, with the classifier
hierarchy reported separately. Start registered trials at 50 MHz and use the
measured slack to select the next bracketing point; do not claim the analytical
estimate is a validated maximum. Board integration must reclose all I/O timing.
