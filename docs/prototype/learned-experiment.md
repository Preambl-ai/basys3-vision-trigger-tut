# Small learned pulse-classifier experiment

**Declared:** December 5, 2026, before training or testing new candidates. This refines the next software milestone in the [prototype plan](README.md).

The conventional baseline and its 407/421 test result remain frozen. Test outcomes are already public from that experiment; the test split is a reused benchmark, not a new blind or independent-instrument trial. All new model/threshold decisions must use development data only.

## Question and bounded scope

Can a small model combining several pulse-shape measurements provide a useful quality/complexity trade-off compared with one conventional charge ratio? Compare a linear logistic classifier and a tiny one-hidden-layer neural network. Do not add a CNN or search more architectures after seeing test results.

Eight shape features are fixed in advance: six tail/total ratios plus early-charge fraction and peak-height/total-charge, using the earlier development-selected 128-sample baseline, 10-sample pre-peak gate and 180-sample post-peak end. Ratios avoid depending directly on absolute pulse amplitude. They do not establish calibrated weak-signal performance.

## Data and fitting

- Reuse the verified PuBe 2.0 MeV manifest and original split roles; preserve identity and label checks.
- Fit feature means/scales on training data only. Invalid feature rows are rejected and count against reported classification quality.
- Use scikit-learn's established logistic/MLP estimators for this small CPU experiment. Export only explicit numerical arrays and validate a NumPy forward pass; no pickle model is required. A larger training framework is unnecessary for these small feature models.
- Logistic: C = 0.1, 1, 10. MLP: widths 8/16, regularization alpha 0.001/0.1, seeds 42/43/44. Balanced training sample weights and LBFGS are used for both. Solver settings and every attempted fit are recorded.
- Fit classification thresholds on training data using the baseline's balanced-accuracy policy. Rank configuration groups by mean validation balanced accuracy. Exclude a group from deployment selection if any declared seed fails convergence; retain and report failed fits.
- Choose the smallest eligible classifier within 0.2 percentage points of the best mean validation balanced accuracy, with fixed grid-order ties. The deployment MLP seed is always 42, not a retrospectively chosen seed.

## Fair comparison and export

Report the frozen baseline and the selected linear and neural candidates at their primary thresholds. Also calibrate all methods on validation to the same 1% empirical gamma false-positive budget before testing. That is a shared development target, not a guaranteed or exactly matched test false-positive rate.

Freeze selected models, normalization, thresholds, candidate results and data/source hashes before test access. Report accuracy, balanced accuracy, per-class counts, rejection, ROC, paired mistakes and the small-test limitations. Do not reselect a winner after test evaluation. Floating-point parameter and multiply counts exclude waveform features/preprocessing and are not FPGA resource or timing measurements.

If a candidate does not improve test results, publish that outcome. The next engineering decision is explicit integer-reference feasibility, or further development-data investigation; no hardware advantage follows automatically from a software score.

The machine-readable [protocol](../../pulse/learned-protocol.json) is the source of fixed grid values. Established implementation references: [MLPClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html), [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html), [leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage).
