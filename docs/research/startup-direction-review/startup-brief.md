# Preambl startup overview

Updateable processing for scientific instruments · November 29, 2026

**The idea.** Preambl is an early-stage team developing a reusable processing component for scientific instruments. Our first proposed product is an updateable detector-signal classifier: firmware and supporting software that turn digitized sensor signals into useful event labels inside the instrument.

**The problem.** Some instruments produce large amounts of raw data or need a decision before a computer can finish processing it. Existing suppliers already offer FPGA processing and neural inference. Our opportunity is to identify a specific task where today’s accuracy, response time or integration workflow is inadequate—not simply to make another fast classifier.

**What we would build.** A small model would run on an FPGA, a chip whose processing circuitry can be configured for the task. It would classify short detector waveforms and return compact results. Compatible model parameters could be updated without rebuilding the entire hardware design. We would initially integrate with existing instrument electronics rather than manufacture a new sensor or custom chip.

**Our starting prototype.** We propose using publicly available labelled detector recordings to compare classical processing with a small quantized model. We would then run the chosen computation entirely on our Basys 3 FPGA, verify its outputs and demonstrate a controlled parameter update. We would measure accuracy, core processing time, complete replay time and hardware resources separately. Live sensor integration and customer-specific validation would follow.

**Progress and commercial direction.** We have verified board communication, completed initial software classification experiments and placed and routed a compute/memory subsystem. A complete instrument classifier has not yet been demonstrated on the board. Our proposed initial customer is an instrument manufacturer with a documented processing requirement. The business could begin with paid integration pilots and develop into reusable firmware licensing and support; customer demand and pricing remain unvalidated.

**What we are seeking.** We are seeking introductions to instrument-development engineers, representative detector data and technical pilot collaborators. The next milestone is a reproducible prototype plus a partner-defined problem that existing alternatives do not adequately solve. This would provide a grounded basis for a costed development and funding plan.

[Formatted one-page PDF](preambl-one-page-brief.pdf) · [Supporting research](README.md) · [Evidence register](sources.md)
