# Prototype decisions

**Prepared:** December 1, 2026. These are design choices and open questions, not experimental findings.

| Decision | Initial choice | Revisit when |
| --- | --- | --- |
| Repository | Continue in the existing Basys 3 project; keep the vision work intact | A distinct reusable product/package needs a separate release boundary |
| First task | Recorded detector-pulse classification; weak-signal evaluation where supported | Dataset/labels are unsuitable or a partner identifies a better concrete task |
| Initial hardware | Existing Basys 3 and USB-UART replay | A measured workload or real interface requirement exceeds its resources |
| Baseline | Conventional pulse-shape method before learned models | A different incumbent method is specified by the evaluator |
| Neural model | Compare a feature classifier with a small 1D CNN; choose after data results | Quality requires greater capacity or neural processing adds no value |
| Update scope | Keep selected parameters writable; test frozen-head versus fuller updates | Limited adaptation loses quality |
| Implementation | Small RTL datapath first if the selected workload stays simple | A CNN makes hls4ml or another established toolchain more practical |
| Update activation | Explicit stop/load/verify/activate with host rollback | A justified uninterrupted-acquisition requirement and memory budget exist |
| Demonstration | Command-line evidence first; local replay display after correctness | A partner requires an integrated instrument interface |
| Timing claims | Core, input-to-result and serial replay measured separately | Actual acquisition permits sensor-to-result measurements |
| Demand | Unvalidated; engineer conversations and a concrete evaluator are required | Evidence supports a pilot or argues for another application |
| Codex continuity | Concise AGENTS.md plus current state, plan and starter prompt | Instructions become stale or a new recurring workflow requires a dedicated guide |
| Audit runtime, now verified | Python 3.14.0 in a separate environment, with complete audit dependency lock | Model-training/HLS dependencies require a different compatible runtime |
| First baseline subset, now verified | PuBe 2.0 MeV only; 21,001 row labels aligned to parent; supplied split roles preserved | Cross-energy experiments need explicit identity grouping; physical acquisition independence remains unknown |
| Identity precision | Six-decimal matching with original hashes, <=0.51e-6 parent tolerance and ambiguity rejection | A new source has different serialization or ambiguous parent matches |
| Conventional selection | Thresholds/direction fitted on training; 24 gate pairs compared on validation balanced accuracy; selection frozen before test | A different task/operating point warrants a new explicitly documented development experiment |
| Small-model training runtime | scikit-learn 1.9.1 on existing isolated Python 3.14 audit environment; explicit JSON/NumPy forward pass | A larger waveform model justifies another framework; current experiment did not require PyTorch |
| Learned selection, executed | Prefer the smallest classifier within 0.2 percentage points of best eligible mean validation balanced accuracy; chosen linear C=0.1 | Independent development evidence warrants a new preregistered experiment, not a reaction to test mistakes |
| Neural stability | Three seeds per configuration; all must converge for eligibility; deployment seed fixed at 42 | A new documented development protocol is justified; keep failed attempts |
| Matched operating-point comparison | Calibrate all methods on validation to <=1% empirical gamma FPR, then report actual test rates | A customer sets a meaningful different operating target; test rates are not guaranteed by calibration |
| Numerical reference, verified | Folded floating and selected integer versions of the linear model alongside conventional processing | Precision or quality/complexity evidence argues against deployment |
| Integer format, selected December 8 | Signed 16-bit input, four fractional bits; 12-bit coefficients; nine coefficients per bank | A new independent development experiment is justified, not a reaction to test mistakes |
| Input range | Training-derived R=2048 stored units; nonfinite, out-of-range and rounding-overflow rows reject | A real acquisition interface establishes physical scaling and supported operating range |
| Arithmetic and bounds | Exact 128-scaled mean subtraction; shared selected-bank bound 44 bits, checked software int64 | Updates need a new proof against actual RTL width; current result is not a device-resource measurement |
| Parameter image | Fixed-schema PIQ1, four banks, model compatibility digest and CRC32; software codec verified | Real loader/activation protocol and authentication requirements are specified |
| Decision subsystem, simulated December 14 | Sequential nine-step signed MAC; guarded active/staging coefficient registers; functional interval ten clocks | Routing/resource evidence or an acquisition requirement justifies a different schedule |
| Waveform path, simulated December 14 | One 1,001-word buffer; synchronous scan; exact signed baseline/window arithmetic; full-transaction configuration lock | Measured acquisition needs justify streaming/overlap and explicit queue/dead-time handling |
| Device fit/timing, verified December 20 | Registered analysis shell retains complete core; 47.5 MHz highest tested pass, 50 MHz fails | Final controller/clock/pin integration requires another complete timing check |
| Initial integration clock | 45 MHz, with larger tested setup margin; actual clock generator still pending | Integrated routing and acquisition requirements justify another clock |
| Next implementation stage | Framing/controller, packet validation/recovery, board clocking and host replay | Complete simulation and real board I/O timing precede physical speed/latency claims |

## Decisions intentionally still open

- PuBe 2.0 MeV filename labels have been aligned to the supplied parent labels. Independent experimental ground truth, acquisition grouping and signal-strength calibration remain unverified.
- Fixed sample count and preprocessing; no invented waveform length or physical units.
- Software/integer candidate is a fixed eight-feature linear decision with nine folded coefficients. Numerical format and stored-unit range are now selected; physical ADC mapping and hardware throughput/latency targets remain open.
- Training dependency lock and optional HLS tools after a compatibility check; the audit environment is already locked.
- Model-update payload layout, protocol version and result score/rejection policy.
- Customer, acquisition interface, production hardware, pricing and funding requirement.

## Sources behind the starting choices

- [Earlier product/evidence review](../research/startup-direction-review/README.md).
- [Public waveform metadata](https://zenodo.org/records/16730902) and [author methods](https://github.com/HaoranLiu507/PulseShapeDiscrimination).
- [Basys 3 hardware manual](https://digilent.com/reference/_media/reference/programmable-logic/basys-3/basys3_rm.pdf).
- [hls4ml architecture](https://fastmachinelearning.org/hls4ml/intro/introduction.html) and [external weight-memory caveat](https://fastmachinelearning.org/hls4ml/advanced/bramfactor.html).
- [Codex project guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and [IDE setup](https://learn.chatgpt.com/docs/codex/ide).
