# Prototype, business hypothesis and validation plan

**Research reviewed:** November 29, 2026. **Published:** November 30, 2026.

**Status:** Evidence review and proposed work. No new benchmark, customer interview or instrument experiment was conducted.

[Review index](README.md) · [Source register](sources.md)

## The first prototype: a precise input and output

**Input:** a fixed-length digitized detector waveform. **Output:** an event class, a quality/reject indicator if justified by validation, and a timestamped result. A displayed score should not be called a calibrated probability without calibration testing. For the first public-data experiment, investigate neutron/gamma pulse discrimination. This is a convenient engineering benchmark, not a decision to become a radiation-instrument company.

The Zenodo v2 benchmark has a manageable dataset archive and author baseline code. Its metadata describes time-of-flight-derived labels for the PuBe data. Check the actual files, licensing, label construction, acquisition grouping and energy ranges before selecting a split. Do not assume all subsets have independent ground truth or that recordings from the same session are independent tests. No dataset was downloaded or trained in this review. [R22](https://zenodo.org/records/16730902) [R23](https://github.com/HaoranLiu507/PulseShapeDiscrimination)

1. **Establish a software reference.** Compare a classical charge/ratio method, a small learned classifier and, only if justified, a short 1D CNN. Use original benchmark baselines when reproducible. Split by acquisition group where possible, and test across conditions. Report class-specific errors, rejection coverage and quality across signal strength.

2. **Test quantization and updateability.** Compare full retraining with a frozen feature extractor plus writable head. Use equal data budgets. If a fixed front end loses important quality, keep more weights writable. Record update size and the effect of numerical precision.

3. **Implement the smallest justified model.** Replay inputs from a computer into Basys 3; perform all operations claimed as FPGA inference on the board. Verify outputs against an integer software reference. A UART replay demonstrates correctness, but its transfer overhead must be separate from core timing.

4. **Demonstrate a real parameter change.** Load model A, verify outputs, load compatible model B without rebuilding the bitstream, and verify the expected change. Validate a candidate before activation; retain a known-good copy in the host if board memory prevents dual banks. Define reset and rollback behaviour.

5. **Measure and publish honestly.** Count hardware cycles; report clock, input length, precision, resources, latency, throughput and deadline misses. Separately report host transfer and complete replay time. Compare against classical and CPU alternatives at matched quality.

6. **Move to an evaluator’s interface.** Only after a real requirement exists, test a compatible ADC/detector stream and include preprocessing, framing and output in sensor-to-result timing. Basys 3 is a learning/proof board, not a ready-made high-speed acquisition interface.

**Success is not just a fast label on screen.** Success is reproducible quality, a verified hardware computation, safe updates and a clearly scoped timing result. Customer usefulness additionally requires a better complete workflow at acceptable cost and integration effort. Existing FPGA neural toolchains should be evaluated before writing an entire compiler. [R08](https://www.swabianinstruments.com/static/documentation/TimeTagger/InDepthGuides/FpgaLink.html) [R30](https://fastmachinelearning.org/hls4ml/) [R31](https://finn.readthedocs.io/)

## What could make this a company?

The potential buyer is an OEM engineering group responsible for an instrument’s acquisition or embedded processing path. A lab can be an evaluator, but may lack the budget, production volume or authority to become a repeatable buyer. Identify both the engineer and the budget owner.

The initial offer could be a paid feasibility/integration project with explicit deliverables, followed by a reusable firmware licence and maintenance/update support. This is a proposed commercial model, not established pricing or demand. Hardware modules become sensible only if multiple customers need a common interface that cannot be served by firmware in existing electronics.

Competition is acceptable. What would justify entry is a documented task that incumbents serve poorly: for example, a difficult signal condition, an inconvenient model-update workflow, or a specific timing/integration constraint. Each example is a hypothesis requiring data. The defensible asset could become validated domain data, reliable deployment procedures and a reusable integration, rather than the basic idea of putting weights on a chip.

The failure mode is a series of unrelated custom projects. Before calling it a scalable product, show that a second installation can reuse the model-export format, interface and substantial firmware. If every customer requires new electronics, new algorithms and bespoke verification, describe the business honestly as engineering services until reuse is demonstrated.

Neither public research nor a supplier capability page proves savings or demand. Quantify the evaluator’s current failure cost, transfer burden, response deadline or development effort. Compare against an incumbent product and a simple software/rule-based solution, including integration and ongoing maintenance. [R04](https://www.photon-force.com/services/firmware-customisation/) [R05](https://liquidinstruments.com/neural-network/) [R09](https://www.nuclearinstruments.eu/projects/legimac/) [R11](https://caen.it/products/dpp-psd/) [R12](https://spectrum-instrumentation.com/products/drivers_examples/scapp_cuda_interface.php)

## A staged starting plan and go/no-go evidence

These are suggested work periods, conditional on data access and team availability, not delivery promises.

| Period | Parallel work | Evidence required to proceed |
| --- | --- | --- |
| First 1–2 weeks | Audit public waveform data and run software baselines. Seek 6–10 focused engineer conversations across several organisations; this is a discovery target, not a statistically representative sample. | Reproducible dataset split plus one specific workflow, current alternative, quality requirement, timing path and technical evaluator. |
| Following 2–4 weeks | Quantize one justified model, simulate and implement it on Basys 3, demonstrate updates and measure the scoped pipeline. | Bitstream/build identifiers, board logs, integer-reference agreement, resource/timing report, explicit limitations. Revise scope if resources or interfaces prevent the design. |
| Next validation stage | Use partner data and a suitable interface, compare against their current method, and define a pilot. | Evaluator-reviewed improvement in a meaningful requirement and a credible paid-pilot discussion. No buyer commitment exists yet. |

Ask each engineer: What is acquired? What is discarded? When must a decision arrive? What fails with the current method? How are algorithms changed today? What data can be shared? What accuracy is acceptable in the worst operating condition? Who can approve integration and payment?

**Proceed** when a real requirement and accessible data coincide with reusable implementation. **Reframe** if the pain is calibration or software deployment rather than latency. **Stop or choose another application** if simple incumbent processing meets requirements, data cannot be obtained, updates are unnecessary, or no one will resource a pilot. A negative result is useful evidence, not a reason to exaggerate the demo.

## Claims suitable for the shareable brief

- **Safe:** “We are developing and evaluating an updateable FPGA processing component for scientific instruments.”

- **Safe:** “Our first proposed prototype classifies recorded detector waveforms and measures accuracy, hardware timing and update behaviour.”

- **Safe:** “Initial board communication and software-model benchmarks are complete; instrument integration and buyer validation are next.”

- **Unsupported:** “We have instant general-purpose AI,” “our full CNN already runs on the board,” “we beat GPUs,” “this is the first approach of its kind,” or “companies are ready to buy.”

- **Unsupported:** clinical/regulated-use claims, measured power savings, quantified customer ROI, patent exclusivity, guaranteed market share, or a fabricated funding requirement.

The best current ask is introductions to instrument-development engineers, access to representative data and technical pilot collaborators. Early-stage funding can support validation, but a credible funding amount needs a costed plan. The accompanying brief describes the proposal as early stage and does not present unrun work as traction.
