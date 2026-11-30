# Sources and evidence limits

**Research reviewed:** November 29, 2026. **Published:** November 30, 2026.

**Status:** Evidence review and proposed work. No new benchmark, customer interview or instrument experiment was conducted.

[Review index](README.md) · [Source register](sources.md)

These are selected anchors for the review, not an exhaustive company census or independently reproduced product benchmarks. R-prefixed IDs belong to this review; the earlier research uses S-prefixed IDs.

## R01: Preambl research and execution plan

[Original source](https://github.com/Preambl-ai/basys3-vision-trigger-tut/tree/main/docs/research/adaptable-instruments)

**Evidence:** Repository audit.

**Scope and limitation:** Proposals and source register; not customer validation.

## R02: Preambl measured model comparison

[Original source](https://github.com/Preambl-ai/basys3-vision-trigger-tut/blob/main/docs/benchmarks/comparison.md)

**Evidence:** Project measurements.

**Scope and limitation:** CPU benchmark; does not establish FPGA inference.

## R03: Preambl ResNet8 FPGA fit

[Original source](https://github.com/Preambl-ai/basys3-vision-trigger-tut/blob/main/docs/resnet8-fpga-fit.md)

**Evidence:** Implementation reports and estimates.

**Scope and limitation:** Subsystem placement/routing; full-network schedule is estimated.

## R04: PhotonForce firmware customisation

[Original source](https://www.photon-force.com/services/firmware-customisation/)

**Evidence:** Vendor capability.

**Scope and limitation:** Camera processing and bandwidth-related FPGA customisation; no Preambl buyer commitment.

## R05: Moku Neural Network

[Original source](https://liquidinstruments.com/neural-network/)

**Evidence:** Commercial capability.

**Scope and limitation:** Existing neural processing instrument; not an independent benchmark.

## R06: Moku neural input sampling API

[Original source](https://apis.liquidinstruments.com/api/reference/nn/set_input_sample_rate.html)

**Evidence:** Current official documentation.

**Scope and limitation:** Input sample rates are not end-to-end inference latency.

## R07: Moku custom instrument options

[Original source](https://knowledge.liquidinstruments.com/what-is-the-difference-between-custom-instrument-and-custom-instrument)

**Evidence:** Official documentation.

**Scope and limitation:** Custom HDL is a separate alternative; neural app limits do not bound all Moku capabilities.

## R08: Swabian FPGA link

[Original source](https://www.swabianinstruments.com/static/documentation/TimeTagger/InDepthGuides/FpgaLink.html)

**Evidence:** Official interface documentation.

**Scope and limitation:** Direct external FPGA path; interface, protocol and loss-handling constraints apply.

## R09: Nuclear Instruments LEGIMAC

[Original source](https://www.nuclearinstruments.eu/projects/legimac/)

**Evidence:** Vendor research project.

**Scope and limitation:** Close 1D neural pulse-classification and hls4ml precedent; vendor results not independently reproduced.

## R10: Sci-Compiler supported platforms

[Original source](https://docs.sci-compiler.com/docs/introduction/supported-platforms/)

**Evidence:** Commercial tool documentation.

**Scope and limitation:** Existing firmware-generation ecosystem; support depends on platform.

## R11: CAEN DPP-PSD

[Original source](https://caen.it/products/dpp-psd/)

**Evidence:** Commercial firmware.

**Scope and limitation:** Classical pulse-shape discrimination already runs in digitizers.

## R12: Spectrum SCAPP

[Original source](https://spectrum-instrumentation.com/products/drivers_examples/scapp_cuda_interface.php)

**Evidence:** Commercial interface.

**Scope and limitation:** Direct streaming to GPU is an alternative; host CPU copying is not inevitable.

## R13: Pi Imaging custom systems

[Original source](https://piimaging.com/customized-systems/)

**Evidence:** Commercial capability.

**Scope and limitation:** Integrated detector systems and customisation; potential overlap, not demonstrated customer interest.

## R14: Pi Imaging products

[Original source](https://piimaging.com/products/)

**Evidence:** Commercial product range.

**Scope and limitation:** Photon detection and imaging products; do not infer every processing operation occurs on FPGA.

## R15: Becker & Hickl Express FLIM

[Original source](https://www.becker-hickl.com/products/express-flim/)

**Evidence:** Commercial capability.

**Scope and limitation:** Existing online lifetime calculation in acquisition hardware.

## R16: FLIM LABS FLIM DAQ

[Original source](https://www.flimlabs.com/products/flim-daq/)

**Evidence:** Commercial capability.

**Scope and limitation:** FPGA-based photon acquisition with supporting ecosystem; not a measured Preambl advantage.

## R17: PicoQuant downloads and product documentation

[Original source](https://www.picoquant.com/downloads/)

**Evidence:** Official product documentation.

**Scope and limitation:** Established time-resolved measurement and analysis alternatives; individual versions vary.

## R18: Lightnovo MIRA-Spec

[Original source](https://lightnovo.com/miraspec/)

**Evidence:** Commercial software.

**Scope and limitation:** Spectral processing and modelling already available in software.

## R19: Lightnovo MIRA-Spec Flow

[Original source](https://lightnovo.com/miraspecflow/)

**Evidence:** Commercial workflow software.

**Scope and limitation:** Existing multi-device analysis workflow alternative.

## R20: Wasatch Photonics software

[Original source](https://wasatchphotonics.com/product-category/software/)

**Evidence:** Commercial ecosystem.

**Scope and limitation:** OEM software and integration alternatives.

## R21: ZEISS Smart Acquisition Toolkit

[Original source](https://www.zeiss.com/microscopy/en/products/software/zeiss-zen/smart-acquisition-toolkit.html)

**Evidence:** Commercial capability.

**Scope and limitation:** AI-guided acquisition is an established product category.

## R22: Pulse-shape discrimination benchmark, dataset v2

[Original source](https://zenodo.org/records/16730902)

**Evidence:** Public dataset metadata.

**Scope and limitation:** 77.8 MB dataset archive; PuBe labels described as time-of-flight-derived. Raw data not evaluated here.

## R23: PulseShapeDiscrimination author toolbox

[Original source](https://github.com/HaoranLiu507/PulseShapeDiscrimination)

**Evidence:** Author code and benchmark.

**Scope and limitation:** Classical and neural baselines; inspect splits, dependencies and data provenance before running.

## R24: FPGA CNN neutron/gamma discrimination, 2021

[Original source](https://ieeexplore.ieee.org/document/9459756/)

**Evidence:** Peer-reviewed abstract.

**Scope and limitation:** Prior implemented FPGA classification; abstract reviewed, not an independent replication.

## R25: Institutional record of FPGA discrimination study

[Original source](https://www.istp.cnr.it/research-product/real-time-implementation-of-the-neutron-gamma-discrimination-in-an-fpga-based-daq-mtca-platform-using-a-convolutional-neural-network-2/)

**Evidence:** Primary institutional record.

**Scope and limitation:** Confirms technical precedent for detector classifiers.

## R26: FPGA fluorescence-lifetime neural processing

[Original source](https://pmc.ncbi.nlm.nih.gov/articles/PMC10853568/)

**Evidence:** Published experimental system.

**Scope and limitation:** Working task-specific precedent; performance does not transfer to another sensor/FPGA.

## R27: ROMA v2

[Original source](https://arxiv.org/abs/2503.12988v2)

**Evidence:** Architecture/design evaluation.

**Scope and limitation:** Synthesis and projected power; not established fabricated-chip performance.

## R28: FixyNN

[Original source](https://arxiv.org/abs/1902.11128)

**Evidence:** Research evaluation.

**Scope and limitation:** Fixed features plus a programmable back end already explored; transfer is task-dependent.

## R29: YOLoC

[Original source](https://arxiv.org/abs/2206.00379)

**Evidence:** Architecture research.

**Scope and limitation:** Fixed computation plus updateable residual branch is prior art.

## R30: hls4ml

[Original source](https://fastmachinelearning.org/hls4ml/)

**Evidence:** Open-source tool documentation.

**Scope and limitation:** Useful implementation tools; not a complete safe model-update product.

## R31: FINN

[Original source](https://finn.readthedocs.io/)

**Evidence:** Open-source tool documentation.

**Scope and limitation:** Existing quantized FPGA inference tooling; board/operator support must be checked.
