# Device build work log

December 20, 2026. Started from `caa97bd`; all three functional classifier RTL
files, frozen models and previous numerical evidence were preserved.

| Commit | Change | Verified outcome |
| --- | --- | --- |
| `1e8c0ab` | Declare device/constraints/clock-search and correctness requirements. | Target xc7a35tcpg236-1; preserve failed results and exclude board measurements. |
| `c461d35` | Add full-core synthesis/place/route script and raw reports. | Initial 100 MHz diagnostic fit but failed setup; retained waveform RAM and both coefficient banks. |
| `ab838c4` | Add registered analysis boundaries, explicit BUFG and separate internal timing. | Correctly isolate routed register-to-register paths from undefined external OOC-port timing; retain both diagnostic runs. |
| `5b1b77f` | Add strict resource/route/timing evidence parser. | Missing coverage, negative setup/hold, absent clock buffers, unexpected exceptions and nonfinite values cannot produce a passing core result. |
| `fd105b7` | Add vendor mapped-netlist test and runner. | All 44 frozen waveform/bank cases passed on the 47.5 MHz and 50 MHz mapped harnesses, including exact status bits and latency. |
| Evidence publication (this commit) | Publish all five routed attempts, mapped/RTL/software logs and update the handoff. | 47.5 MHz highest tested passing core target; 50 MHz fails; 115 software checks and full earlier RTL regression passed. |

The initial unbuffered build script is retained per-run, so its source hash is
different from the later registered-boundary revision. Registered manifests
were recorded before launching those builds; diagnostic manifests explicitly
state their later recording time and unchanged source verification.

Mapped simulation uses the complete mapped harness, preserving synthesis's
cross-boundary constant propagation. Simulator bring-up files remain under
ignored `build/`; the committed reports contain the completed checks. No
algorithm, numeric precision, safety guard or model threshold was altered.
