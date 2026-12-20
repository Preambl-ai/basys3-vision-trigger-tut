# Continue this project in Codex

[Current state](CURRENT_STATE.md) · [Prototype plan](README.md) · [Decisions](decisions.md)

## What carries the context

The useful engineering context now lives in repository files. `AGENTS.md` gives project guidance; `CURRENT_STATE.md` distinguishes completed work from proposals; the prototype plan specifies the milestones; `decisions.md` records rationale. The original conversation remains background, rather than a dependency for every coding task.

Codex reads applicable `AGENTS.md` instructions when it starts work in the repository. Other Markdown files should be explicitly requested in the starter prompt or linked by those instructions. This is a curated handoff, not a promise that every word of the long chat is automatically copied into a new session. [Official instructions documentation](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

## VS Code setup

1. Open the actual `basys3-vision-trigger` repository folder, not only its parent attachment/output folder. Check that its README, rtl, ml, scripts and docs directories are visible.
2. Install or enable the official **Codex** extension (`openai.chatgpt`, publisher OpenAI). This repository recommends it in `.vscode/extensions.json`.
3. Open the Codex sidebar. If its icon is missing, use the Command Palette and **Codex: Open Codex Sidebar**.
4. Complete sign-in if requested. This setup does not sign into an account on your behalf.
5. Start a coding chat with the prompt below. Ask it to name the project guidance it loaded and summarize the current evidence before making changes.

The existing desktop coding surface can also work directly in this repo; the extension is an optional editor workflow, not an additional requirement to run the FPGA project. Opening the folder does not itself move or delete the original conversation. [Official IDE quickstart](https://learn.chatgpt.com/docs/codex/ide)

## First coding prompt

```text
Continue Preambl's detector-pulse prototype in this repository.

Read AGENTS.md, docs/prototype/CURRENT_STATE.md,
docs/prototype/README.md and docs/prototype/decisions.md first.
Summarize the current state and name the project guidance you loaded.

The integer-reference milestone is complete. Read
docs/prototype/integer-reference/README.md, frozen.json and vectors/expected.json.
The selected learned integer head preserved all test labels; the conventional
integer alternative changed one label per operating point. Preserve all results.

The waveform pipeline and device core build are verified. Read
docs/prototype/device-fit/README.md and summary.json. Highest tested passing
registered-core target is 47.5 MHz; 50 MHz failed. Proposed initial integration
clock is 45 MHz. Core fits with margin; no physical board or final I/O timing
claim. Keep all waveform/decision checks and the 115 Python tests passing.

Implement a real replay/parameter controller and board clocking, using
pulse_classifier. Do not deploy pulse_fit_top: its independently registered
handshakes are an analysis shell. Define/test lengths, sequence, CRC/schema/model
checks, timeouts/recovery, result metadata and host commands. Preserve safe
parameter activation from header acceptance through result delivery. Re-run
synthesis/routing with actual clocks, pins and interface constraints before a
board demonstration. Frozen models/precision and existing evidence stay intact.

Do not retune weights, precision or test outcomes. Do not program the board or
claim timing until complete simulation and subsequent routed checks justify it.
Deliver reproducible self-checking benches and simple evidence documentation.
Update CURRENT_STATE.md with commands, results and the next bounded task.
Preserve the old vision experiment. Explain changes simply.
Use small meaningful commits when I ask you to commit, rather than one giant change.
```

## Working through later milestones

Give one bounded task at a time: its goal, relevant files, constraints, and what counts as complete. Ask for an explanation of the data flow and important design trade-offs. Review the actual diffs and test output rather than relying only on a summary.

The audit, conventional/learned comparisons, integer reference and connected waveform-to-decision RTL simulations have run. Full-pipeline fit and registered-core routed timing are verified. Next is transport/clock/controller integration and real I/O timing before actual board measurements. Keep these phases separate enough that a regression can be located.

At the end of each milestone, ask Codex to update the current-state file, note any changed decision, and provide the exact next prompt. That makes subsequent chats less dependent on conversation length.

## Local versus another checkout or cloud

These files are maintained in the repository for use in another checkout after syncing the published commits. Raw datasets and environments stay local and must be reproduced using `pulse/README.md`. Do not assume a cloud job has this Windows installation, Vivado, serial connection or board access. Software research can run elsewhere; actual board programming and measurement must use the machine connected to the board.

Do not create or fork a new chat merely to preserve context; the user chooses when to start another chat. The portable handoff is the repo and its versioned evidence.

## Setup verification record

December 1, 2026: the official extension was absent from the initial list. `code --install-extension openai.chatgpt` completed successfully, installing `openai.chatgpt` version `26.1120.50957` and its `openai.codex-audio` companion. A subsequent extension-list check confirmed both versions. This establishes installation, not an authenticated or exercised editor session. No account sign-in was performed.

The repository was opened using `code --new-window .`. The Python extension (`ms-python.python` 2026.10.0) and its environment/debugging/language-server companions were installed. `.vscode/settings.json` selects the isolated pulse environment; `.vscode/tasks.json` provides audit and test commands. If VS Code retained a previously selected interpreter, use **Python: Select Interpreter** and choose `.venv-pulse/Scripts/python.exe`.
