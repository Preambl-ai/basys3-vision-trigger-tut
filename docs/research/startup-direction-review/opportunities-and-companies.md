# Product opportunities and company landscape

**Research reviewed:** November 29, 2026. **Published:** November 30, 2026.

**Status:** Evidence review and proposed work. No new benchmark, customer interview or instrument experiment was conducted.

[Review index](README.md) · [Source register](sources.md)

## Three starting opportunities compared

The ranking below is an assessment of first-experiment suitability, not a quantified market ranking.

| Direction | Problem and possible value | Competition / uncertainty | Decision |
| --- | --- | --- | --- |
| **1. Updateable detector-event classification** | Interpret short digitized pulses or event windows locally. Potentially improve difficult-event recognition, reduce downstream traffic, or meet a defined response deadline. | CAEN has classical PSD; LEGIMAC and earlier research use neural FPGA processing. Need a particular signal regime where existing processing underperforms and updates matter. | Best first technical experiment. Business remains conditional on access to customer data and a real gap. |
| **2. Photon / fluorescence-lifetime processing** | Estimate lifetimes or produce useful summaries during acquisition rather than transferring everything for later analysis. | Published working FPGA systems and commercial online FLIM already exist. Photon timing interfaces, low-count bias and application-specific validation add difficulty. | Attractive if a partner provides a specific unresolved requirement. Do not enter as generic instant FLIM. |
| **3. Calibration transfer for spectroscopy** | Retain useful predictions when instruments, environments or samples change; reduce repeated calibration work. | Software and calibration workflows already exist. A slow measurement may gain little from FPGA inference; software may be sufficient. | Good discovery topic; weaker first justification for custom hardware. Consider a software product if evidence points there. |

These choices preserve the broad direction while separating two hypotheses: whether local hardware adds value, and whether limited model updates retain accuracy. Either can fail independently. A classifier need not use a neural network if a classical method meets requirements more simply. [R09](https://www.nuclearinstruments.eu/projects/legimac/) [R11](https://caen.it/products/dpp-psd/) [R15](https://www.becker-hickl.com/products/express-flim/) [R18](https://lightnovo.com/miraspec/) [R19](https://lightnovo.com/miraspecflow/) [R26](https://pmc.ncbi.nlm.nih.gov/articles/PMC10853568/)

## Companies and alternatives to understand

These are researched organisations or product ecosystems, not customers, endorsements, confirmed leads or evidence of willingness to pay. “Possible discussion” means a relevant engineering question could be asked; it does not imply interest. Larger incumbents may be partners or alternatives rather than the right first buyer.

| Organisation | Relevant capability | Relationship to hypothesis | Useful discovery question |
| --- | --- | --- | --- |
| PhotonForce | Custom FPGA processing in photon-counting cameras [R04](https://www.photon-force.com/services/firmware-customisation/) | Direct overlap / possible integration discussion | What processing remains off-camera, and why? |
| Liquid Instruments | Commercial neural-network instrument and custom HDL options [R05](https://liquidinstruments.com/neural-network/) | Direct alternative / benchmark | Which deployment or integration needs remain inconvenient? |
| Swabian Instruments | Time tagging and external FPGA link [R08](https://www.swabianinstruments.com/static/documentation/TimeTagger/InDepthGuides/FpgaLink.html) | Interface ecosystem / potential partner | Which custom computations need an external FPGA, and what is the full timing path? |
| Nuclear Instruments | LEGIMAC neural pulse processing [R09](https://www.nuclearinstruments.eu/projects/legimac/) | Very close technical precedent | Where does the existing project end, and what would a repeatable deployment product add? |
| Sci-Compiler | Graphical generation of FPGA processing for supported digitizers [R10](https://docs.sci-compiler.com/docs/introduction/supported-platforms/) | Toolchain / integration alternative | Could existing blocks solve the evaluator’s job already? |
| CAEN | Commercial digital pulse-discrimination firmware [R11](https://caen.it/products/dpp-psd/) | Incumbent baseline | Where do classical methods miss required quality under real operating conditions? |
| Spectrum Instrumentation | Digitizer-to-GPU acquisition interface [R12](https://spectrum-instrumentation.com/products/drivers_examples/scapp_cuda_interface.php) | Alternative architecture | Does direct GPU streaming meet the same deadline and integration needs? |
| Pi Imaging | SPAD products and customised systems [R13](https://piimaging.com/customized-systems/) | Adjacent supplier / possible integration discussion | Which outputs are needed before raw data leaves the instrument? |
| Becker & Hickl | Online lifetime calculation in acquisition hardware [R15](https://www.becker-hickl.com/products/express-flim/) | Direct FLIM alternative | Which acquisition or estimation requirement is not already covered? |
| FLIM LABS | FPGA-based photon acquisition [R16](https://www.flimlabs.com/products/flim-daq/) | Adjacent integrated product | Is there an external algorithm requirement with accessible data and electronics? |
| PicoQuant | Time-resolved acquisition and analysis products [R17](https://www.picoquant.com/downloads/) | Established instrument alternative | What task would a third-party processor improve over the existing stack? |
| Lightnovo | Spectral analysis and workflow software [R18](https://lightnovo.com/miraspec/) | Software alternative | Is transfer/calibration maintenance the expensive problem, rather than compute speed? |
| Wasatch Photonics | Spectroscopy software and OEM integration ecosystem [R20](https://wasatchphotonics.com/product-category/software/) | Adjacent OEM / software alternative | Who maintains calibration and inference across instrument variations? |
| ZEISS | AI-guided microscopy acquisition [R21](https://www.zeiss.com/microscopy/en/products/software/zeiss-zen/smart-acquisition-toolkit.html) | Broad commercial precedent | Would the problem require an OEM partnership rather than another analysis application? |
