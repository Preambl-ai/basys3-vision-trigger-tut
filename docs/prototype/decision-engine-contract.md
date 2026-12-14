# Statistics-to-decision hardware contract

Declared December 14, 2026, before implementing the RTL. This is the first M4
subsystem, not a waveform classifier or a board benchmark. The frozen M3 model,
precision, statistics and test outcomes remain unchanged.

## Data interface

`pulse_decision` accepts nine signed 32-bit statistics together on a 288-bit bus.
Statistic i occupies bits `32*i +: 32`, in the frozen order: six tail charges
(offsets 5, 10, 15, 20, 27, 40), early charge, peak height, total charge. These are
the exact 128-scaled integers from M3, not divided features or raw ADC samples.

A request transfers on a rising clock edge with `in_valid && in_ready`.
Statistics, four upstream status bits and a 32-bit caller tag are captured then;
subsequent changes to input pins cannot affect that request. A signed 44-bit
margin, signed two-bit label (0 neutron, 1 gamma, -1 rejected), eight-bit status
and unchanged tag transfer with `out_valid && out_ready`. Output pins remain
stable while stalled. The engine has one request slot and one result slot.

The margin is the sum of nine signed statistic/coefficient products. A zero
margin predicts neutron. Upstream invalid requests must have zero statistics;
they return zero margin and label -1, preserving status bits 0..3. Malformed
statistics set additional status bit 4, zero the margin and return -1: any value
outside its M3 supported bound, nonzero statistics with upstream error, or
nonpositive total charge without upstream error. This is a defensive interface
error, not an additional physical pulse label. Bits 5..7 are zero.

## Coefficient loading

One active bank holds nine signed 12-bit coefficients. The host can select any
of the four frozen banks. A second nine-word staging bank prevents partial
updates from altering the active bank; it does not provide concurrent loading.
Configuration transfers only while no request is running and no result awaits
delivery. Configuration has priority over a new request. Each accepted command
produces a one-cycle `cfg_done` pulse, with `cfg_error` high on rejection.

| Opcode | Operation |
| --- | --- |
| 0 | Begin: clear the staging bank and its written-word mask; keep active bank. |
| 1 | Write: replace staging word at index 0..8; duplicate writes are allowed. |
| 2 | Activate: require an open, complete staging bank and a safe bound, then copy all nine words atomically. |
| 3 | Abort: discard staging; keep active bank. |

Writes without begin, indices 9..15 and incomplete/unsafe activation reject.
Rejected commands leave the active bank unchanged. A failed activation leaves
staging open for correction. Successful activation closes staging. No pulse is
accepted before the first successful activation.

Activation proves `sum(abs(coefficient[i])*statistic_bound[i]) <= 2^43-1` using
64-bit unsigned arithmetic. Bounds are `128*65535` times lengths
176,171,166,161,154,141,11,1,191. Thus every product and every partial sum fits
signed 44 bits for every supported statistic combination. This guard applies
to future coefficients too; 12-bit storage alone is insufficient. The loader
must handle coefficient -2048 without signed absolute-value overflow.

PIQ1 CRC, schema, model identity and format validation remain in the existing
host decoder. The RTL interface receives decoded coefficients; it is **not** a
PIQ1 byte parser, UART protocol or authenticated deployment mechanism. Tags and
active model identity must be managed by the eventual system controller.

## Reset and schedule

Synchronous active-high reset cancels pending work/results, clears active and
staging state, and disables input until reconfigured. Ready signals are low
during reset. The caller resends any cancelled request.

Nine sequential MAC steps follow request acceptance. Result valid is asserted
after the ninth subsequent rising edge. Backpressure can delay delivery but
not computation. With a continuously ready consumer, the next request can be
accepted on the result-delivery edge: minimum initiation interval 10 clocks.
These are functional simulation targets, not a verified frequency or full
sensor-to-result latency. No synthesis, routing or board claim is included.

## Acceptance checks

- Match all four coefficient banks against all 11 frozen statistic fixtures,
  including every intermediate sum and final signed result.
- Exercise signed extremes, cancellation, zero/positive/negative margins,
  malformed statistics, all upstream status combinations and deterministic
  randomized supported statistics against Python big-integer arithmetic.
- Check reset during processing and output stalls, repeated requests,
  input mutation, valid/ready stalls and output stability.
- Reject incomplete and unsafe updates; cover duplicate writes, -2048,
  repair, abort and rollback to a previous bank. Confirm no in-flight update.
- Use explicit simulation timeouts and fail the command on any mismatch.
