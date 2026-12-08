# Integer-reference milestone work log

**Date:** December 8, 2026. This implements M3 of the existing prototype plan. It does not retrain models or implement RTL.

## Ten meaningful commits

| Step | Commit | Contribution |
| --- | --- | --- |
| 1 | `8d05206` — Define integer pulse inference contract | Declared numerical rules, quality gates, precision grid and test separation before experimentation. |
| 2 | `d7c75ef` — Fold floating pulse decisions without feature divisions | Folded normalization/thresholds and the common positive denominator, with numerical boundary checks. |
| 3 | `81ed1b2` — Add exact integer pulse preprocessing | Input quantization, exact 128-scaled baseline subtraction, peak/window statistics and explicit rejection. |
| 4 | `196bf59` — Export quantized coefficients with verified parameter images | Coefficient scaling, conservative supported-range proofs and PIQ1 codec/CRC/compatibility checks. |
| 5 | `4952c96` — Implement bounded integer classification and exact oracle | Checked fixed-width decision arithmetic plus an independent Python-big-integer dot product. |
| 6 | `bbf6700` — Verify numerical boundaries against independent arithmetic | Random full-range formats, adversarial extremes, floating preprocessing comparison and unsafe-image rejection. |
| 7 | `09c5b2b` — Select and freeze precision using development data only | All 12 candidates, four-bank gates, training-only range, source hashes and frozen selected image. |
| 8 | `9ceba60` — Evaluate frozen integer inference against floating results | One reused-test evaluation, all per-event changes, no test-based format reselection. |
| 9 | `3b68b3f` — Export exact hardware verification vectors | Eleven signed-word fixtures with direct-sum and big-integer expected outputs, plus a corrupt-image fixture. |
| 10 | This milestone publication — Document integer results and RTL handoff | Readable report, all candidate evidence, fixture publication, current state and next simulation task. Strict hexadecimal parsing was also checked before publication. |

## What ran

```powershell
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.integer_select --output runs/pulse-integer-v1
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_integer --frozen runs/pulse-integer-v1/frozen.json --parameters runs/pulse-integer-v1/parameters.bin --output runs/pulse-integer-v1-test
.\.venv-pulse\Scripts\python.exe -m pulse.integer_vectors --frozen runs/pulse-integer-v1/frozen.json --parameters runs/pulse-integer-v1/parameters.bin --output runs/pulse-integer-vectors-v1
```

Final software suite: **80 passed**. Existing dependencies were sufficient. Selected training/validation/test decision margins and labels matched the independent integer oracle. File/image hashes, every saved test count and all emitted hex-word fixtures were checked. The model and earlier evidence stayed unchanged.

## Outcome without overstating it

Selected 16-bit signed samples with four fractional bits, 12-bit coefficients and a conservative 44-bit shared accumulator requirement for these banks. A 200-byte parameter image and 11 future RTL cases are available.

The learned primary remains 408/421 and its stricter operating point preserves all float labels. Each conventional bank loses one neutron decision: primary 407 to 406 correct, stricter bank 197 to 196. These regressions were not hidden or repaired by testing alternative formats after the freeze.

There was one floating conventional training decision at an exact threshold boundary in the algebra check. It was reported, not dropped. No nonboundary algebra decisions changed. All 12 development formats and their failures remain in `candidates.json`; only three passed every validation gate.

## Next gate

Build self-checking RTL for the weighted decision subsystem and waveform statistics. Match the fixed numerical contract before routing or board programming. Full classification requires more than a MAC: buffering, baseline/peak/windows, status handling, compatible parameter activation and a framed input/output interface. Keep core timing separate from UART transfer. Business usefulness and live instrument integration remain unvalidated.

[Readable results](README.md) · [Contract](../integer-contract.md) · [Current project state](../CURRENT_STATE.md)
