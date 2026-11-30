# Audit of the existing research and project progress

**Research reviewed:** November 29, 2026. **Published:** November 30, 2026.

**Status:** Evidence review and proposed work. No new benchmark, customer interview or instrument experiment was conducted.

[Review index](README.md) · [Source register](sources.md)

## Audit of the GitHub research

Audited the existing adaptable-instruments research and related project evidence at commit `127d5b5b7ea98dddcf79a3f0f1e4007763d03073`. The research directory already makes an important distinction: its roadmap is proposed experiments, not completed execution. Its central conclusion remains sound. [R01](https://github.com/Preambl-ai/basys3-vision-trigger-tut/tree/main/docs/research/adaptable-instruments)

| Earlier idea | Assessment after this review |
| --- | --- |
| Processing near a sensor can reduce data movement and help feedback. | Supported for particular workflows. PhotonForce offers FPGA processing customisation; Swabian exposes a direct FPGA path. This does not establish an unmet need at either company. |
| A fixed feature extractor with an updateable head could be useful. | Plausible experiment with prior art. It must retain quality under the actual shift. Keep more or all weights writable when needed. |
| ROMA suggests a useful architecture. | Yes as design research. Do not describe projected power or synthesis as measured fabricated-chip results, or as results reproduced by Preambl. |
| Fast inference on FPGA is a distinctive startup proposition. | Too broad. Moku, detector firmware suppliers and published FPGA neural systems already cover important parts of it. |
| A Basys 3 fit result proves a complete accelerator. | No. The routed subsystem and a projected schedule do not demonstrate a full neural network running on the board. |
| Existing research is the committed business roadmap. | No. It is a staged discovery plan, with quality, integration and buyer evidence required before commitment. |

Two additions matter especially: LEGIMAC is close to the suggested neural pulse-classifier architecture; the PSD benchmark offers a potential public first dataset. Neither invalidates the direction. They change what Preambl can honestly claim is distinctive. [R09](https://www.nuclearinstruments.eu/projects/legimac/) [R22](https://zenodo.org/records/16730902) [R27](https://arxiv.org/abs/2503.12988v2) [R28](https://arxiv.org/abs/1902.11128) [R29](https://arxiv.org/abs/2206.00379)

A documentation caution: use current version-specific limits. Moku neural input sample rates are not inference latency, and custom HDL options are separate. Do not turn an older product limitation into a claimed current market gap. GPU acquisition can also use direct streaming, so CPU-copy overhead is not universal. [R06](https://apis.liquidinstruments.com/api/reference/nn/set_input_sample_rate.html) [R07](https://knowledge.liquidinstruments.com/what-is-the-difference-between-custom-instrument-and-custom-instrument) [R12](https://spectrum-instrumentation.com/products/drivers_examples/scapp_cuda_interface.php)

## What Preambl has actually demonstrated

- Basys 3 board bring-up: LED blink, UART communication and a 1,024-pixel round trip for a 32 × 32 frame.

- A small eraser classification exercise: nine training images and nine images from a separate recording, with 9/9 correct on that small test. This is a learning result, not broad robustness evidence.

- CPU evaluation of a pretrained MLPerf Tiny ResNet8: the recorded INT8 run achieved 86.97% CIFAR-10 accuracy and 0.1780 ms median model time, using batch one and one CPU thread on the tested computer.

- A ResNet8 memory/MAC subsystem placed and routed at 100 MHz. The 64-lane option uses 64 DSPs and 44.5 of 50 BRAMs. Its estimated dot-product schedule is approximately 4.95 ms per image, excluding a complete implementation and I/O.

The full CNN has not been demonstrated on the FPGA. The latest CPU result is faster than that projected Basys 3 schedule; their scope also differs. There is currently no basis for saying the project has beaten CPU/GPU inference. The useful lesson is to choose an appropriately small instrument workload and measure the actual processing path. No new benchmark was run for this review. [R02](https://github.com/Preambl-ai/basys3-vision-trigger-tut/blob/main/docs/benchmarks/comparison.md) [R03](https://github.com/Preambl-ai/basys3-vision-trigger-tut/blob/main/docs/resnet8-fpga-fit.md)
