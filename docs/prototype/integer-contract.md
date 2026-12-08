# Integer inference contract

**Declared:** December 8, 2026, before selecting numerical precision. [Machine-readable protocol](../../pulse/integer-protocol.json).

## Purpose and fixed inputs

Keep the selected nine-parameter linear model, both frozen operating thresholds, the conventional alternative and the verified PuBe 2.0 MeV manifest. No weights, threshold or model retraining occurs. This milestone establishes a software numerical contract, not FPGA execution.

The 1,001 stored waveform samples have no established physical ADC calibration. Input range is derived from training only: the smallest power of two R at least twice the largest absolute training value. Formats use signed 12/14/16-bit samples with a power-of-two fractional scale. Reject nonfinite, outside-range or unrepresentable-after-rounding inputs. Sanitized internal values must never turn a rejected row into a valid prediction. No silent saturation or wrap is allowed.

## Algebra before quantization

All eight features are numerator/positive-total-charge ratios. Fold training normalization and the frozen threshold into nine coefficients, including a coefficient on total charge. Prove the folded margin divided by positive total charge agrees numerically with the original logit-minus-threshold. Floating-point equality at a decision boundary is delicate: report boundary cases and require identical labels outside the declared 1e-10 margin tolerance. Do not silently remove those cases from accuracy.

For quantized samples q, compute corrected samples conceptually as `128*q_i - sum(first 128 q)`. This preserves exact mean-baseline subtraction without a rounded divide. Charge windows are inclusive, use the first maximum sample for ties, and retain the original 10-pre/180-post gates. Reject an invalid window or nonpositive total charge.

## Integer coefficients and bounds

There are four nine-coefficient banks: learned primary/budget and conventional primary/budget. Quantize each using signed 8/12/16/20-bit coefficients and its own positive scaling factor; do not refit thresholds. The integer margin sign determines the label, with zero predicting neutron. Compute conservative bounds for every numerator, product and accumulator over the **entire supported input-code range**, not merely observed data. Reject unsafe formats before inference rather than rely on wraparound. A signed 64-bit maximum is the initial software ceiling, not an RTL resource claim.

## Development selection and stop rules

For all four banks on validation, require balanced-accuracy loss <=0.2 percentage points, gamma-FPR increase <=0.1 percentage points, prediction agreement >=99.5%, and no additional rejected inputs compared with the original floating reference. These are internal engineering tolerances, not customer requirements. Training determines range; validation selects precision. Retain all 12 candidate outcomes, including failures.

Among eligible candidates minimize nominal raw-frame-plus-four-bank bit storage, `1001*sample_bits + 36*coefficient_bits`. Freeze formats, coefficient banks, bounds and source hashes before evaluating the reused test benchmark. If no format passes, publish that negative finding; do not use test results to rescue the selection.

## Export and verification

The PIQ1 packet carries version, widths, fractional bits, frame length, source-model digest, ordered coefficient banks and CRC32. Its gate interpretation is fixed by version 1. The loader rejects corrupted, truncated, incompatible, duplicate-bank or out-of-range packets. CRC checks corruption; it does not authenticate a sender.

Export training-derived integer stimuli and synthetic boundary/rejection cases with exact expected statistics, statuses, margins and predictions. Check bounded calculations against a separate Python-big-integer oracle and verify packet round trips. Future RTL must reproduce those values before hardware timing is measured.
