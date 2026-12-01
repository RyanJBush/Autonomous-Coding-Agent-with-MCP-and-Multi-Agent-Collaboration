# Multi-Agent Coding Workflow & Execution Tracing

[![tests](https://github.com/RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration/actions/workflows/ci.yml)

**A bounded coding-workflow demonstrator with durable, inspectable evidence.**

This repository implements the original *Autonomous Coding Agent with MCP and
Multi-Agent Collaboration* portfolio concept as a deliberately bounded, deterministic
workflow. The software and its Python package, CLI and database identifiers keep the
internal name **SwarmOS** (`swarmos`).

**Problem.** Agentic coding workflows are hard to trust when you cannot see which role
did what, whether the change was actually tested, or whether recorded evidence still
matches what happened. This project focuses on that control and evidence layer rather
than on code generation.

SwarmOS runs Planner → Implementer → Reviewer against a disposable Git repository.
A fixed SWARM-001 patch must produce a real diff and pass the trusted acceptance
test before the controller approves the run. SQLite records results, timed traces,
and project-scoped advisory memory; an offline HTML timeline makes each run inspectable.
Externally proposed operations run only after a human approves the exact proposal
file's SHA-256 digest.

This is a deterministic agent-workflow engineering MVP. It does **not** generate
arbitrary code, use an LLM, or provide an operating-system sandbox. The planner's
inspection action is currently a validated path acknowledgement, not semantic repo analysis.

| Implemented | Not implemented |
|---|---|
| Fixed Planner → Implementer → Reviewer sequence with role allowlists | General autonomous code generation or LLM-driven coding |
| One fixed patch in a disposable fixture, gated by a trusted acceptance test | Arbitrary repository modifications |
| Human approval bound to a proposal's SHA-256 digest | Autonomous pull-request creation |
| SQLite run history, timed traces, verifiable exports, offline timeline | Production-grade OS sandbox |
| Project-scoped advisory memory for one task | General-purpose multi-agent orchestration |
| Read-only MCP stdio server with one tool, `inspect_run` | MCP write access, controller execution, or full protocol conformance |

## Watch the demo

[Watch the captioned 2-minute-52-second demonstration](docs/media/swarmos-demo.webm).
It shows actual local run outputs, the timeline, paired memory evaluation, and
evidence verification. [Recorded metrics](docs/media/demo-evidence.json) are
included for traceability. The recording has captions rather than voice narration.

![Actual SwarmOS run timeline](docs/media/timeline.png)

Claude Code 2.1.319 successfully connected to the local MCP server in an isolated
configuration. See [client verification and its limits](docs/CLIENT-VERIFICATION.md).

## Quick start

Requirements: Git on PATH and Python 3.11+. Run commands from this source checkout;
the reviewer deliberately uses the trusted test file in `tests/`.
No API key, cloud account, Docker, or paid service is required.

```powershell
git clone https://github.com/RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration.git
cd Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m swarmos demo --project portfolio --memory on
```

On macOS/Linux use `.venv/bin/python` instead of `.venv\Scripts\python.exe`.
On Windows, clone under a short base directory; Git can fail to check out files when
the full path exceeds the 260-character Windows limit.
The CLI prints a run ID and a `timeline.html` path. Open that file in your browser.
Run the demo again to observe a memory hit with the same five review-gated steps.
The default is memory **off**; use a stable `--project` identifier to scope memory.

## Inspect and recover

Replace `RUN_ID` with the printed UUID. All commands accept `--database PATH` and
`--output DIRECTORY`; defaults are `.swarmos/runs.sqlite3` and `evidence/demo`.

```powershell
.\.venv\Scripts\python.exe -m swarmos list
.\.venv\Scripts\python.exe -m swarmos inspect --run-id RUN_ID
.\.venv\Scripts\python.exe -m swarmos verify --run-id RUN_ID
.\.venv\Scripts\python.exe -m swarmos export --run-id RUN_ID
.\.venv\Scripts\python.exe -m swarmos timeline --run-id RUN_ID
.\.venv\Scripts\python.exe -m swarmos memory-clear --project portfolio
```

Run metadata, steps, traces, termination, and the evidence payload finalize in one
transaction. Exported JSON/diff files are derived copies, with a manifest published
last. `verify` compares them against SQLite; `export` repairs missing or altered
copies. Successful execution does not imply successful export. A failed export
returns a nonzero exit status and identifies the durable run for retry.

A process killed before finalization leaves a `running` row. After confirming that
its process has stopped, explicitly mark it failed with `recover --run-id RUN_ID`.
Partial in-flight steps are not recoverable; this MVP records traces at finalization.
Do not recover a live run. Older checkpoint runs have no durable evidence payload;
they remain inspectable but cannot be exported retroactively.

## Evaluate

```powershell
.\.venv\Scripts\python.exe -m swarmos evaluate --trials 3 --output evidence/benchmark
```

The evaluator checks an unpatched fixture baseline, warms two independent arms,
alternates memory-on/off execution order, and saves raw run evidence plus metrics.
Memory-on and memory-off use the same fixed patch and acceptance gates. Memory can
show persistence and retrieval, but this design does not demonstrate better coding
quality or fewer tool calls. See [measured results](docs/VALIDATION.md).

### Paired rejection and restart exercise

Run from the source checkout in the environment above:

```powershell
python -m swarmos evaluate-recovery --output evidence/recovery
```

The command creates a separate database per memory arm under a fresh run directory.
Each arm runs the same fixed clean task, the same missing-diff rejection, and an
abrupt worker exit immediately after the patch. A new process runs the existing
operator recovery command and a fresh demo. The original interrupted row remains
failed; its partial actions were never committed to SQLite. The benchmark records
the completed prefix at the controlled worker checkpoint before it exits.

Read the [frozen protocol](docs/media/recovery-v1/protocol.md) and the
[paired observations](docs/media/recovery-v1/report.json). In the recorded pair,
each arm repeated inspection, planning and patching on restart. Each reviewer
rejected one attempted test without a verified diff. Memory supplied advisory
context on three of three measured finalized runs in the on arm and zero of three
in the off arm. The retry still had to pass both reviewer gates in each arm.

For the offline trace walkthrough, open the [companion visualizer](https://github.com/RyanJBush/3D-Multi-Agent-Swarm-Command-Centre)
with SwarmOS import support. Import `off-rejection.json` from the generated directory,
or use the [recorded native export](docs/media/recovery-v1/walkthrough-rejection.json).
Step from the implementer's successful patch to the reviewer's rejected
`run_tests` attempt. The run message explains the missing verified Git diff.
The transition between those roles identifies the handoff. Run IDs and timings
change on regeneration. The paired report hashes its eight native exports. The
walkthrough uses a separate verified rejection (SHA-256
`4dcaeba5d260f31df9fe20cc826b88a7519381386b175cf8987b94987ade8141`) from
the first off arm. The original paired run was interrupted by a host pause during
the on arm. The complete report comes from a fresh run of the frozen protocol.

## Bounded integrations

An external assistant can propose the five JSON operations in
[examples/proposal.json](examples/proposal.json). Review the exact file, then approve
its SHA-256 digest. The digest binds approval to those bytes; unknown fields, changed
roles, arbitrary commands, and arbitrary patches are rejected before execution.

```powershell
$proposalHash = (Get-FileHash examples/proposal.json -Algorithm SHA256).Hash.ToLower()
.\.venv\Scripts\python.exe -m swarmos demo --project portfolio --proposal examples/proposal.json --approve-proposal $proposalHash
```

Computing a hash is not a substitute for reviewing the file. This is an offline
handoff adapter, not a verified live Claude/OpenAI/Ollama integration.

A minimal read-only MCP stdio server exposes **only `inspect_run`** in the configured
project. It opens SQLite read-only, has bounded input/output sizes, and cannot run
the controller, read arbitrary files, alter memory, or install tools.

```powershell
.\.venv\Scripts\python.exe -m swarmos mcp --project portfolio --database .swarmos/runs.sqlite3
```

Configure an MCP client to launch that command from this checkout. It implements
the pinned **2025-11-25** initialization/tools subset; no claim of full protocol
conformance or compatibility with every client is made. See [integration details](docs/INTEGRATIONS.md).

## Engineering evidence

- Eight-step ceiling, one patch attempt, role allowlists, exact completion sequence.
- Trusted acceptance file integrity check, actual Git diff and pytest subprocess.
- Transaction rollback, restart, concurrent initialization, export repair tests.
- Project isolation, memory-off control, rejected-operation tracing, escaped HTML.
- CI matrix for Windows/Linux and Python 3.11/3.13; [view workflow results](https://github.com/RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration/actions/workflows/ci.yml).

Read the [architecture](docs/ARCHITECTURE.md), [security boundaries](SECURITY.md),
[validation record](docs/VALIDATION.md), and [three-minute demo](docs/DEMO.md).

## Publication status

Continues checkpoint `eff728e2c3d5d1355c0271036202e034e62a0ef6`.
Canonical repository: [RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration](https://github.com/RyanJBush/Autonomous-Coding-Agent-with-MCP-and-Multi-Agent-Collaboration).

Originally published with owner approval as the public repository `RyanJBush/swarmos`,
which was later renamed to the canonical name above; Git history was not rewritten. The seven prepared commits were transferred with identical Git hashes; the verified implementation checkpoint is `bd4dd2d`. Public visibility and MIT licensing were explicitly approved by the owner.
Generated evidence, local databases and journals, credentials, and environments
are excluded by `.gitignore`. Licensed under the [MIT License](LICENSE), copyright 2026 Ryan J. Bush.
