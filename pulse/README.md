# Detector-pulse tools

Initial milestone: inspect public waveform data before implementing a classifier. The commands below have been exercised on Windows with Python 3.14.0. They do not train a model or connect to the FPGA.

## Setup and run

From the repository root in PowerShell:

```powershell
py -3.14 -m venv .venv-pulse
.\.venv-pulse\Scripts\python.exe -m pip install -r pulse/requirements-audit.lock.txt
.\.venv-pulse\Scripts\python.exe -m pytest tests/pulse -q
.\.venv-pulse\Scripts\python.exe -m pulse.download
.\.venv-pulse\Scripts\python.exe -m pulse.audit
```

The lock records the complete working audit environment. It does not establish compatibility with future PyTorch/HLS dependencies; resolve those separately when needed. Activation is unnecessary, so PowerShell activation-policy changes are not required.

The downloader obtains only the pinned 77.8 MB waveform archive and its README. It checks source MD5 and size, records SHA-256, and reuses an existing file only when it matches. A checksum establishes file integrity against the pinned reference, not trust in its scientific labels.

The audit reads text matrices directly from the ZIP without extracting or executing source artifacts. It validates finite, consistent rows; inventories waveform and label files; checks label lengths; identifies exact numeric duplicates; and creates a raw training-waveform preview.

- Original files: `data/raw/pulse/zenodo-16730902/` (ignored).
- Generated audit JSON, report and preview: `runs/pulse-audit/` (ignored).
- Reviewed, committed evidence: [data audit](../docs/prototype/data-audit/README.md).
- Project scope and milestones: [prototype plan](../docs/prototype/README.md).

In VS Code, use **Terminal > Run Task** and choose **Preambl: audit pulse data** or **Preambl: test pulse tools**. These Windows tasks use the local isolated interpreter. The editor's test configuration covers the new pulse tools; legacy ML checks remain documented separately.

## Boundaries

Exact duplicate checks do not detect every related acquisition, shifted waveform or transformed copy. Labels inferred from class filenames are distinguished from supplied label vectors. No independent-session generalization, physical energy calibration, acquisition throughput or inference advantage has been established.

## Attribution

Data: Haoran Liu et al., *Pulse Shape Discrimination Algorithms: Survey and Benchmark*, companion Zenodo record [10.5281/zenodo.16730902](https://doi.org/10.5281/zenodo.16730902), v2. The deposit and companion README declare MIT licensing. Retain the original source attribution/license when redistributing data. Raw datasets and pretrained models are not committed here.

Author code inspected for reference: [PulseShapeDiscrimination](https://github.com/HaoranLiu507/PulseShapeDiscrimination), revision `194fcedfbf611f1ef6bc830293d06a161b8130e9`. The audit code is Preambl's implementation; it does not reproduce or claim the authors' model scores.
