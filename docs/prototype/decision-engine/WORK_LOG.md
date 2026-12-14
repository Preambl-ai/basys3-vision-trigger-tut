# Decision engine work log

December 14, 2026. Started from `c92fc4d`, preserving all M3 evidence and the
earlier vision experiment. Each implementation stage was tested before its
commit; final evidence in this directory records the complete final run.

| Commit | Change | Verification |
| --- | --- | --- |
| `b467e84` | Define the hardware contract before implementation. | Fixed ports, signed widths, valid/ready, safe activation, reset and acceptance criteria. |
| `4c1698d` | Implement the sequential decision core and guarded staging/activation. | Smoke bench passed signed arithmetic, captured inputs, nine MAC clocks and stalled output. |
| `65f6c90` | Generate frozen and seeded-random statistic-level stimuli. | Five initial Python checks passed; all 44 frozen case/bank expectations matched scalar arithmetic. |
| `c5c5426` | Verify every intermediate hardware sum and result. | Initial 2,184-case arithmetic bench passed 19,656 partial sums and interface stalls. |
| `33154ee` | Add protocol bench and reproducible runner, including deliberate fault detection. | Three benches passed; reset/update/stream checks and all three faulty variants behaved as expected. |
| `a408299` | Add close accumulator-limit cases and every missing-coefficient position. | Final 2,186-case corpus, 19,674 partial sums, protocol checks and 92 Python tests passed. |
| Documentation publication (this commit) | Publish logs, explain outcomes and update the project handoff. | Source/evidence integrity, local document links, regression checks and Git whitespace checks. |

No model retraining, precision/threshold selection, dataset changes, synthesis,
routing or board programming was performed. Failed mutation simulations are
intentional test-of-test checks; the unmodified RTL passed.
