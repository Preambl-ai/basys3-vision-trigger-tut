# Small learned pulse-classifier comparison

[Current state](../CURRENT_STATE.md) · [Experiment declared before training](../learned-experiment.md) · [Run the tools](../../../pulse/README.md)

## Read this first

The development-selected linear model classified **408/421** test events correctly, compared with **407/421** for charge comparison: one additional correct event, not a demonstrated substantial or generalizable improvement. The frozen neural candidate classified **405/421** correctly at its primary operating threshold.

The stricter false-positive experiment does not support a uniformly better learned solution: at the shared validation target, the preferred linear model detected 53 neutrons versus 55 for the baseline, with both making two gamma errors on test. The neural candidate detected 62 with one gamma error, but the test is small and this result did not change the preselected model. All outcomes are retained below.

This milestone establishes a reproducible learning/export pipeline and a very small candidate to investigate numerically. It does not establish that neural processing is required, that the FPGA will be faster, or that an instrument manufacturer should buy it.

## Saved evidence

- [All 15 development fit attempts](trials.json), including seeds, warnings and numerical export errors.
- [Frozen models and decision record](frozen.json), with the protocol, source hashes, normalization, parameters and thresholds.
- [Complete test comparison](comparison.json) and [per-event predictions](test-predictions.csv).
- [Standalone preferred model](preferred-model.json) and [six training-only golden feature vectors](export-golden.json) for the next reference-implementation step.
- [Exact training environment](../../../pulse/requirements-training.lock.txt) and [unchanged split manifest](../charge-baseline/split-summary.json).
- [Publication record](publication.json): the plot legend layout was repaired using saved results only; no model choices or numeric test results were changed. The original evaluator is preserved at commit `893d4bd`.

One fit (`mlp_w16_a0.001_seed43`) reached its iteration limit. The entire corresponding three-seed configuration was ineligible under the predeclared rule. It remains in the evidence rather than being silently retried or discarded.

The six golden vectors contain derived features from cited public training data; they are not additional test examples. Dataset attribution and the declared MIT terms are recorded with the [source notice](../data-audit/SOURCE-LICENSE.txt).

**Evaluated (UTC):** 2026-12-05T07:40:12.955813+00:00. **Scope:** floating-point software; no integer or FPGA inference.

The development-selected preferred group is **logistic_c0.1**. It was selected before test access and is not changed based on the table below.

## Primary test results

| Method | Classifier parameters | Correct / 421 | Accuracy | Balanced accuracy | Neutron recall | Gamma false-positive rate | Rejected |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| charge_baseline | charge ratio | 407 / 421 | 96.67% | 96.14% | 97.83% | 5.56% | 0 |
| logistic_c10_seed42 | 9 | 406 / 421 | 96.44% | 95.63% | 98.19% | 6.94% | 0 |
| mlp_w8_a0.1_seed42 | 81 | 405 / 421 | 96.20% | 95.61% | 97.47% | 6.25% | 0 |
| logistic_c0.1_seed42 (preferred) | 9 | 408 / 421 | 96.91% | 96.49% | 97.83% | 4.86% | 0 |

## Shared validation false-positive target

All methods' secondary thresholds were calibrated on validation to an empirical gamma false-positive rate no greater than 1%. Test rates below are observed outcomes, not guaranteed or exactly matched false-positive rates.

| Method | Neutrons correctly identified | Gamma incorrectly called neutron | Actual neutron recall | Actual gamma false-positive rate |
| --- | ---: | ---: | ---: | ---: |
| charge_baseline | 55 / 277 | 2 / 144 | 19.86% | 1.39% |
| logistic_c10_seed42 | 54 / 277 | 2 / 144 | 19.49% | 1.39% |
| mlp_w8_a0.1_seed42 | 62 / 277 | 1 / 144 | 22.38% | 0.69% |
| logistic_c0.1_seed42 | 53 / 277 | 2 / 144 | 19.13% | 1.39% |

![Software comparison at primary and validation-calibrated operating points](comparison.png)

## Paired changes versus the frozen primary baseline

| Method | Baseline right / candidate wrong | Candidate right / baseline wrong | Both wrong | Net additional correct |
| --- | ---: | ---: | ---: | ---: |
| logistic_c10_seed42 | 2 | 1 | 13 | -1 |
| mlp_w8_a0.1_seed42 | 2 | 0 | 14 | -2 |
| logistic_c0.1_seed42 | 0 | 1 | 13 | 1 |

## Development selection and stability

| Configuration | Mean validation balanced accuracy | Seed standard deviation | Eligible (all seeds converged) |
| --- | ---: | ---: | --- |
| logistic_c0.1 | 94.93% | 0.0000% | True |
| logistic_c1 | 94.89% | 0.0000% | True |
| logistic_c10 | 95.00% | 0.0000% | True |
| mlp_w8_a0.001 | 94.83% | 0.2234% | True |
| mlp_w8_a0.1 | 94.90% | 0.0661% | True |
| mlp_w16_a0.001 | 94.40% | 0.1405% | False |
| mlp_w16_a0.1 | 94.63% | 0.1275% | True |

Thresholds were fitted on training data. Configuration groups were compared by validation balanced accuracy across declared seeds. The smallest classifier within 0.2 percentage points of the best eligible mean was preferred. MLP deployment always uses seed 42; no seed was selected on test results. All 15 fit attempts, solver warnings and export-parity errors are retained.

## Numerical export and implementation boundary

Models are plain JSON arrays with training-only feature normalization and a NumPy forward pass. Exported probabilities were checked against the fitted estimator; deployment uses raw logits, not calibrated probabilities. Parameter/multiply counts exclude the eight-feature waveform processing, normalization, control and numerical implementation. Float32 byte counts are illustrations, not evidence of quantized accuracy or FPGA utilization.

The preferred linear classifier has eight coefficients and one bias. Its feature extractor and normalization still require implementation. It may be possible to fold the normalization and eliminate feature divisions because all eight features share the same positive total-charge denominator; proving that algebra and then defining bounded integer arithmetic is future work.

## Reproduce this milestone

```powershell
.\.venv-pulse\Scripts\python.exe -m pip install -r pulse/requirements-training.lock.txt
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.learned --output runs/pulse-learned-repeat
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_learned --frozen runs/pulse-learned-repeat/frozen.json --output runs/pulse-learned-repeat-test
.\.venv-pulse\Scripts\python.exe -m pulse.export_learned --frozen runs/pulse-learned-repeat/frozen.json --output runs/pulse-learned-repeat-export
```

Use a new output path for each completed run. Training requires the verified local data and manifest from the earlier setup. It does not load test matrices. Evaluation checks the frozen protocol, inference sources, original baseline and manifest before loading test. CPU library/platform differences can affect optimization; the archived frozen JSON models preserve the exact measured weights.

## Limitations and next gate

- The same 421-event source test split was previously reported for charge comparison. This is a reused benchmark, not a fresh blind trial or independent instrument evaluation.
- Only 144 gamma events: one gamma error changes the rate by about 0.69 percentage points. Per-method binomial intervals in the JSON assume independent events, which acquisition metadata does not establish.
- No physical sample rate, calibrated weak-signal/energy result, timing advantage, power saving or customer benefit is demonstrated.
- A primary-threshold accuracy improvement is not necessarily an improvement at the shared validation false-positive target. Preserve both views and paired regressions.
- Next: use the already-selected **logistic_c0.1** as a candidate for explicit integer-reference evaluation, with development-only precision selection. If its quality/complexity trade-off is inadequate, investigate on development data rather than optimize to these test mistakes.

Frozen model selection SHA-256: `6c0217d008c37729d9a262d1eb06fce05aec06195d22f2f4726896b2dc6fc61b`.

[Experiment protocol](../learned-experiment.md) · [Original conventional baseline](../charge-baseline/README.md) · [Reproduction commands](../../../pulse/README.md)
