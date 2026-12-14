# Waveform pipeline work log

December 14, 2026. Started from `cde52fe`. Preserved the frozen models, numerical
protocol/evidence and the existing decision implementation and benches.

| Commit | Meaningful change | Verification before commit |
| --- | --- | --- |
| `706a60e` | Declare exact waveform, frame-handshake and integration contract. | Fixed 1,001-word frame, first-max ties, clipped-read/nominal correction, update lock and expected schedule. |
| `bd0e9b0` | Generate independent raw-word expectations and frozen-source guards. | Four new Python checks passed; 186 frames exported; direct sums agreed with prefix-sum statistics and all frozen expectations. |
| `a5360fc` | Implement synchronous buffered statistic extraction. | Standalone bench passed 186 frames, all 1,674 statistics, metadata, gaps, stalls and 1,003-clock post-sample latency. |
| `98084dd` | Connect the extractor to the unchanged decision engine. | All four banks passed 744 waveform classifications and 6,696 internal statistics; exact 1,013-clock post-sample latency. |
| `88b01c8` | Add lifecycle checks and reproducible full/regression runner. | Seven reset boundaries, truncated-frame waiting, update isolation, 20 repeated frames, four detected waveform faults, prior decision suite and 100 Python tests passed. |
| Documentation publication (this commit) | Publish reports/logs and update the next bounded task. | Evidence/source integrity, unchanged M3/decision files, local document links and Git whitespace checks. |

No training, precision selection, synthesis, routing, analog acquisition or board
programming took place. Deliberately faulty source files stay under ignored
`build/`; their expected failing logs demonstrate test detection.
