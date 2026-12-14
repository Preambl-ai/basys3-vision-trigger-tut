# Waveform-to-decision hardware contract

Declared December 14, 2026, before implementation. This extends the verified
[decision engine](decision-engine/README.md) without changing the frozen M3
model, precision, windows, labels or invalid-row arithmetic.

## Transaction and interfaces

`pulse_statistics` accepts a header with `frame_valid && frame_ready`: a 32-bit
tag and two host quantizer-status bits (nonfinite=1, input/range=2). It then
accepts exactly 1,001 signed 16-bit sample words, one per rising edge with
`sample_valid && sample_ready`. Samples are already quantized M3 codes with four
fractional bits; the hardware does not convert floating-point values or perform
ADC calibration. Header metadata is captured once. Samples may have gaps.

Output is one valid/ready transaction: nine signed 32-bit statistics in the same
packed order as `pulse_decision`, four status bits, first-maximum peak index and
the tag. All remain stable while the consumer stalls. One frame is buffered;
there is no overlapping acquisition or queue. Memory is written before use and
not cleared on reset. Synchronous active-high reset discards partial frames,
processing and pending results; the next header starts a fresh 1,001-word frame.

There is no last-word signal, byte parser, length field, CRC or autonomous
timeout. The count defines frame length; a producer that stops early leaves the
transaction waiting until it supplies the remaining samples or reset is applied.
Words offered outside capture are not accepted. Transport-level recovery is a
later controller responsibility, not an unimplemented feature claimed here.

## Exact statistics

- Sum samples 0..127 for the baseline, retaining the exact integer sum.
- Track the first largest sample using strict `>` comparisons, including sample
  zero and sample 1,000. Ties never replace the earlier index.
- Read the buffered frame synchronously. Accumulate raw sample sums in inclusive
  windows: peak+5/10/15/20/27/40 through peak+180; peak-10 through peak; the peak
  sample itself; and peak-10 through peak+180.
- Correct each raw sum as `128*raw_sum - nominal_window_length*baseline_sum`.
  Lengths are 176,171,166,161,154,141,11,1,191. No division, rounding or clipping
  of an otherwise valid statistic is introduced.
- Set window status bit 4 if peak < 138 or peak > 820. Even for invalid windows,
  use the available/clipped raw reads but the **nominal** window length in the
  subtraction. Then set bit 8 if the corrected total is <= 0. Preserve both
  bits when applicable and OR in the two host bits. This matches M3's composite
  invalid statuses, including unusual constant and edge-position waveforms.
- If any status bit is set, all nine output statistics are zero.

Baseline and raw-window sums fit signed 32 bits. Correction uses signed 64-bit
intermediates; the entire supported signed-16-bit input range bounds valid
statistics below 2^31 in magnitude. Output narrowing therefore preserves exact
values. Invalid rows are zeroed only after their total determines status.

## Integration and parameter stability

`pulse_classifier` connects the statistic output directly to the existing
decision input. It accepts a header only after a coefficient bank is configured.
It locks configuration from header acceptance until the classification result
is delivered, including sample gaps and output stalls. Configuration wins over
a new header when both are offered. No coefficient can change halfway through
a waveform. The previous engine's staging/completeness/width checks remain in
force. The wrapper retains peak metadata with the result.

## Schedule to verify, not a physical timing claim

After the final sample: 1,001 synchronous reads, one read-pipeline drain clock
and one correction/output clock. Statistics should become valid after 1,003
clocks. Direct handoff adds one acceptance clock and the engine's nine MAC
clocks: classification should become valid after 1,013 clocks from the final
sample, irrespective of earlier sample gaps. Consumer stalls delay delivery.
The design prioritizes exactness over streaming throughput. No frequency,
resource fit, power, physical ADC interface or board result is implied.

## Acceptance

Compare every peak, composite status, statistic, all four bank margins and
labels against all 11 frozen raw-word fixtures. Extend with deterministic raw
waveform tests: legal/illegal boundary peaks, negative/full-range baselines,
first-maximum ties, nominal versus clipped correction, nonpositive totals,
window-edge contributions and seeded random frames. Check sample gaps, held
headers, output stalls, repeated frames, partial-frame reset, processing reset,
pending-result reset, absent initial parameters and in-flight update blocking.
Preserve the earlier decision benches and numerical/software regression tests.
Use timeouts and fault-injection checks to verify important assertions fail.
