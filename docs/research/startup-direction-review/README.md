# Preambl startup direction review

**Research reviewed:** November 29, 2026. **Published:** November 30, 2026.

**Status:** Evidence review and proposed work. No new benchmark, customer interview or instrument experiment was conducted.

[Review index](README.md) · [Source register](sources.md)

## Recommendation and the decision it supports

**Continue investigating adaptable inference inside scientific instruments. Start with a detector-signal classifier that can be updated on an FPGA.** This is the strongest first engineering experiment, not yet a proven market opportunity. The prospective customer is an instrument manufacturer or an instrumentation team with a documented problem interpreting detector signals locally.

The product hypothesis is a reusable firmware component and supporting software: it receives digitized signal windows, classifies events, and emits a compact result. Firmware means the processing design loaded into an FPGA. It would integrate into a customer's digital electronics, rather than require them to buy an entire new instrument. The software would export a small model, validate it, load compatible parameters and retain a known-good version.

Three reasons support this choice: real acquisition systems already benefit from local processing; small waveform models are a more realistic first hardware workload than a general image network on Basys 3; and a public waveform benchmark provides a concrete starting test. However, close commercial and academic precedents mean the technology alone is not a defensible business. The customer-specific problem still has to be found. [R04](https://www.photon-force.com/services/firmware-customisation/) [R09](https://www.nuclearinstruments.eu/projects/legimac/) [R11](https://caen.it/products/dpp-psd/) [R22](https://zenodo.org/records/16730902) [R24](https://ieeexplore.ieee.org/document/9459756/)

**What this review establishes:** technical plausibility, existing alternatives, an executable learning prototype, and questions that could validate a business. **What it does not establish:** paying demand, market size, patent novelty, low competition, or superiority over existing products.

## Reading guide

- [Audit and current progress](audit-and-progress.md): what the existing research supports and what the project has actually demonstrated.
- [Opportunities and companies](opportunities-and-companies.md): three candidate directions and 14 relevant company/product ecosystems.
- [Prototype and validation](prototype-and-validation.md): a concrete experiment, proposed business model, decision gates and permitted claims.
- [Shareable startup brief](startup-brief.md): plain-language overview for potential collaborators and supporters.
- [One-page PDF](preambl-one-page-brief.pdf): the formatted shareable brief.
- [Sources and limitations](sources.md): 31 selected references, also available as [JSON](sources.json).

## Relationship to the earlier plan

This review refines the [adaptable-instruments research](../adaptable-instruments/README.md). It recommends testing an updateable detector-signal classifier while seeking a partner-defined requirement. It does not establish a validated business or commit the team to a radiation-instrument market merely because pulse discrimination is a useful public benchmark.

## Research scope and evidence limits

This November 29, 2026 review combines an audit of the existing 40-entry repository source register with targeted investigation of official product manuals, vendor projects, author code, public dataset metadata and primary research. The [31-entry source register](sources.md) contains the selected anchors for this report; it is not 31 independently validated products or an exhaustive market census.

Vendor sources establish described capabilities, not independently reproduced performance. Some academic findings were accessible only as abstracts or institutional records; the register says so. No new training, hardware benchmark, data acquisition, customer interview, purchase or outreach was conducted. No patent search, market-size study or regulatory assessment establishes novelty, addressable revenue or approval.

Private correspondence was excluded from this review. The original GitHub research remains a proposed experimental plan. This publication adds documentation only; it does not change the hardware or model implementation.
