# Integer pulse-reference results

[Current state](../CURRENT_STATE.md) · [Declared contract](../integer-contract.md) · [Commit work log](WORK_LOG.md)

## Read this first

The selected learned classifier now has a complete integer software reference. **All 421 primary and all 421 stricter-threshold learned decisions matched the original floating model.** Its primary quality remains **408/421 (96.91%)**; integer conversion did not create an additional accuracy improvement.

Conventional charge comparison changed one neutron label at each operating point. Its integer primary result is **406/421**, compared with the original floating baseline's **407/421**. Keep that regression visible; the larger apparent gap to the learned integer classifier partly comes from precision loss in the conventional reference, not a newly improved learning algorithm.

All four banks passed the predeclared **validation** gates. Those gates are not test guarantees: the conventional bank still lost one test decision. The selected format was not changed after seeing that result.

This milestone establishes reproducible numerics, a parameter image and expected outputs for future RTL. It does not establish FPGA speed, power, live acquisition or business demand.

## Saved evidence

- [All 12 precision candidates](candidates.json), including nine ineligible formats and their measured development outcomes.
- [Frozen selected format, coefficients, bounds and source hashes](frozen.json).
- [Parameter image](parameters.bin), checked by the software decoder, with source-model identity and CRC32.
- [Complete test evaluation](evaluation.json) and [every bank's per-pulse outcome](predictions.csv).
- [Verification-vector index](vectors/expected.json), signed hexadecimal sample files, exact expected statistics/margins/labels, and an explicitly corrupted CRC fixture.

Only 16-bit sample formats with 12/16/20-bit coefficients passed all four validation-bank gates. The 12-bit-coefficient option had the lowest declared nominal storage cost among those eligible formats. Input range was derived solely from a maximum absolute training sample of 1006.65 stored units: twice that value rounded up to a power of two gives R=2048.

The nominal supported interval is **[-2048, 2048)** stored units. With four fractional bits, the largest code represents 2047.9375; a nominally in-range value that rounds to an unrepresentable code is still rejected. This numerical range is not a physical ADC voltage or energy calibration.

**Evaluated (UTC):** 2026-12-08T23:29:39.385969+00:00. **Scope:** software numerical reference only.

## Selected numerical format

- Signed input: **16 bits**, with **4 fractional bits** (step 0.0625 stored units). This is not a physical ADC specification.
- Coefficients: **12 bits** per bank; no model retraining or threshold refitting.
- Conservative shared accumulator requirement: **44 bits**. The software uses checked int64 operations; no RTL resource result is implied.
- Parameter image: **200 bytes**, including compatibility metadata and CRC32. CRC is not authentication.
- Input range came from training only: nominal **[-2048.0, 2048.0]**. Quantized representability is checked separately at the positive edge.

## Frozen test comparison

| Bank | Float correct | Integer correct | Integer balanced accuracy | Changed labels | Agreement | Rejected |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| learned_primary | 408/421 | 408/421 | 96.49% | 0 | 100.00% | 0 |
| learned_budget | 195/421 | 195/421 | 58.87% | 0 | 100.00% | 0 |
| charge_primary | 407/421 | 406/421 | 95.96% | 1 | 99.76% | 0 |
| charge_budget | 197/421 | 196/421 | 59.05% | 1 | 99.76% | 0 |

![Integer and floating quality comparison](comparison.png)

## What was verified

- The original feature normalization and shared divisions were folded into linear decisions. Positive total charge is required; boundary cases are reported separately from nonboundary arithmetic errors.
- Mean baseline subtraction is exact on quantized inputs: corrected values are scaled by 128 instead of rounding a mean divide.
- All selected training, validation and test integer margins and labels matched a separate scalar Python-big-integer oracle.
- Supported-range bounds cover possible input codes, not only observed samples. Unsafe coefficient/image formats are rejected before bounded multiplication.
- Input rejection, peak ties, zero/negative charge, truncated windows, corrupted parameter images and invalid numerical metadata have explicit checks.

The largest development folding-margin discrepancy was below 8e-15. One conventional training example changed its floating decision at an exact threshold boundary; it was explicitly reported under the 1e-10 boundary rule. No nonboundary folding decision changed. The original floating reference remained the comparison target, so this case was not silently removed.

## Bound and packet interpretation

For signed b-bit sample codes and a 128-sample baseline, corrected samples have absolute bound `C = 128*(2^b-1)`. Numerator bounds are their inclusive window lengths times C. Each selected coefficient's product bound is its absolute integer value times that numerator bound. The sum of all product bounds covers every partial accumulation as well as the final margin.

The selected learned banks require at most 44 signed accumulator bits under those bounds; the selected conventional banks require 43. This is a conservative requirement for **these coefficient banks**, not a guarantee for every possible future 12-bit parameter update. A future RTL loader must recheck updates against the actually implemented width or provision a wider accumulator.

The 200-byte PIQ1 image uses a 48-byte header, four 37-byte bank records and a 4-byte CRC. Records carry nine signed little-endian 32-bit words each; their values must fit the declared 12-bit coefficient format. The byte count includes alignment/metadata and differs from ideal packed coefficient storage. Version 1 fixes gate meanings and the 1,001-sample frame. CRC detects accidental corruption and does not provide authentication.

## Verification vectors

There are **11 software-verified cases**: six public training-derived examples, plus zero charge, a valid full-range step, a late peak, an early first-maximum tie and negative corrected charge. Expected statistics were checked against direct Python sums; margins were checked against Python big integers. Signed 16-bit `.mem` words were decoded back to the exact input codes.

Vectors are future RTL stimuli, not evidence that RTL has passed. Host-only nonfinite/range checks cannot be represented as ordinary valid input-code words and are tested separately. The deliberately invalid `corrupt-crc.bin` must be rejected; it is not a loadable parameter image.

The public-data-derived fixtures retain the [source attribution and declared MIT notice](../data-audit/SOURCE-LICENSE.txt). Large raw data and run directories remain outside Git.

## Reproduce

```powershell
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.integer_select --output runs/pulse-integer-repeat
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_integer --frozen runs/pulse-integer-repeat/frozen.json --parameters runs/pulse-integer-repeat/parameters.bin --output runs/pulse-integer-repeat-test
.\.venv-pulse\Scripts\python.exe -m pulse.integer_vectors --frozen runs/pulse-integer-repeat/frozen.json --parameters runs/pulse-integer-repeat/parameters.bin --output runs/pulse-integer-repeat-vectors
```

Reuse the earlier verified local data and split manifest; keep a fresh output directory per run. The existing training lock already contains every dependency used here. The final software suite has **80 passing checks**. No model was retrained, and no test-driven precision search was performed.

## Selection and limits

Twelve formats were considered on development data. All four validation banks had to meet the predeclared balanced-accuracy, false-positive, agreement and rejection limits. Selection minimized nominal frame-plus-bank storage; the image, bounds and implementation hashes were frozen before test access. All failures remain in the candidate record.
The test is the same previously published 421-event benchmark. Precision was not selected or adjusted from these test results. Preserving the small linear model does not establish a substantial advantage over conventional processing, low-energy robustness or customer demand.
No FPGA implementation, actual acquisition deadline, throughput, power or hot-update mechanism was measured. Next is a self-checking RTL implementation of the verified contract, followed by simulation and only then a routed/board experiment.

Frozen reference SHA-256: `4c8d54ec7d2036b8c302c729ab8b77ec1210b94e92b1d9911887b1d99bdfd641`.

[Declared contract](../integer-contract.md) · [Prior learned results](../learned-comparison/README.md) · [Reproduction commands](../../../pulse/README.md)

## Development format comparison

Validation only. Loss/increase columns are percentage points relative to the original floating reference; agreement is the worst across all four banks. No test values enter this table.

| Sample bits | Coefficient bits | Worst BA loss | Worst gamma-FPR increase | Minimum agreement | Eligible |
| ---: | ---: | ---: | ---: | ---: | --- |
| 12 | 8 | 0.593 pp | 1.341 pp | 95.17% | False |
| 12 | 12 | 0.627 pp | 1.219 pp | 95.52% | False |
| 12 | 16 | 0.645 pp | 1.253 pp | 95.52% | False |
| 12 | 20 | 0.645 pp | 1.253 pp | 95.51% | False |
| 14 | 8 | 0.129 pp | 0.575 pp | 98.23% | False |
| 14 | 12 | 0.046 pp | 0.174 pp | 99.01% | False |
| 14 | 16 | 0.055 pp | 0.192 pp | 99.01% | False |
| 14 | 20 | 0.055 pp | 0.192 pp | 99.01% | False |
| 16 | 8 | 0.031 pp | 0.261 pp | 98.51% | False |
| 16 | 12 | 0.104 pp | 0.017 pp | 99.70% | True |
| 16 | 16 | 0.036 pp | 0.017 pp | 99.70% | True |
| 16 | 20 | 0.036 pp | 0.017 pp | 99.70% | True |
