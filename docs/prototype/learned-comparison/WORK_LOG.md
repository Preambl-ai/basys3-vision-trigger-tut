# Learned-model milestone work log

**Date:** December 5, 2026. This is the next software phase of the existing Preambl prototype plan, not a change of application or a hardware deployment.

## Meaningful commit sequence

| Step | Commit | What it contributes |
| --- | --- | --- |
| 1 | `aea3faf` — Define learned pulse comparison protocol | Declared the features, model grids, seeds, selection rules and shared validation false-positive target before training. |
| 2 | `340d230` — Add compact pulse shape features | Eight explicit shape measurements with arithmetic, scaling and invalid-input checks. |
| 3 | `d9bea70` — Add portable small classifier models | Established CPU estimators, pinned training dependencies, checked JSON weights and independent NumPy inference. |
| 4 | `adfacf7` — Add development-only training and model selection | Fifteen fits, repeated neural seeds, recorded convergence, validation selection and frozen model/threshold metadata. |
| 5 | `893d4bd` — Compare frozen classifiers with conventional processing | Test-only evaluation after freeze, paired mistakes, primary and shared-validation-budget views. |
| 6 | `c524027` — Publish learned model exports and comparison evidence | All outcomes and plots, failed-fit warning, standalone preferred float model and six training-only golden feature vectors. Plot legends repaired using saved results only. |
| 7 | This documentation update — Update learned milestone and integer-reference plan | Updates project state, reproduction commands, context handoff and the next bounded numerical experiment. |

## Executed commands

```powershell
.\.venv-pulse\Scripts\python.exe -m pip install scikit-learn==1.9.1
.\.venv-pulse\Scripts\python.exe -m pip check
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.learned --output runs/pulse-learned-v1
.\.venv-pulse\Scripts\python.exe -m pulse.evaluate_learned --frozen runs/pulse-learned-v1/frozen.json --output runs/pulse-learned-v1-test
.\.venv-pulse\Scripts\python.exe -m pulse.export_learned --frozen runs/pulse-learned-v1/frozen.json --output runs/pulse-learned-export-v1
```

The final suite has **43 passing checks**. Integrity checks also matched frozen source hashes, every per-event test count and the standalone export's golden scores. Exact dependency versions are committed in the training lock; raw data, environment and full local runs remain ignored.

## What the evidence says

The preferred nine-parameter linear head scored 408/421 versus charge comparison's 407/421. The neural candidate scored 405/421 at its primary threshold. At the shared validation false-positive budget the trade-offs differ, and the preferred model is not uniformly better. One primary corrected event on a small reused benchmark does not establish a substantial measurement or business advantage.

One of 15 fits reached its iteration limit; that three-seed configuration was ineligible under the original protocol. Its warning and results are retained. Test results did not cause model or seed reselection, additional fits, new features or threshold adjustments.

## Next step and stop boundary

Build a floating/algebraic and then integer reference for the already-selected linear candidate, with the conventional method retained. Prove any normalization folding or common-denominator elimination before using it. Declare quality tolerances and numerical ranges before choosing precision on development data. RTL, compatible parameter updates, live acquisition, FPGA timing and customer-value validation remain later gates.

[Complete comparison](README.md) · [Current state](../CURRENT_STATE.md) · [Prototype plan](../README.md)
