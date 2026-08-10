# Phase 6.9A — return-code policy inventory

## Purpose

Phase 6.9A inventories the failure-handling behavior of every runtime
`run_command()` and `spawn_command()` call after external-command execution
was centralized in `_command_runner.py`.

This phase is diagnostic only. It does not change runtime behavior.

## Inventory

The runtime inventory contains:

- 32 `run_command()` calls;
- 71 `spawn_command()` calls;
- 103 wrapper calls in total.

## run_command policies

All 32 calls use `check=False`.

Four calls immediately access `.returncode`.

Detailed control-flow inspection shows:

- `hisatgenotype_modules/toolkit_cli.py::main`
  inspects a non-zero status, reports it, and returns the status;
- `_legacy_cli.py::index_bam`
  stores the return code but does not subsequently use it;
- `hisatgenotype_tools/hisatgenotype_legacy.py::align_reads`
  stores the return code but does not subsequently use it;
- `hisatgenotype_tools/hisatgenotype_legacy.py::index_bam`
  stores the return code but does not subsequently use it.

Therefore the effective behavior is:

- 31 calls whose non-zero exit status is ignored;
- 1 call whose exit status is inspected and propagated.

The three unused `.returncode` assignments are still semantically equivalent
to ignored exit statuses.

## spawn_command policies

The initial structural classification identified:

- 21 `COMMUNICATE_UNCHECKED`;
- 22 `PIPELINE_UNCHECKED`;
- 16 `STDOUT_DRAIN_UNCHECKED`;
- 12 initially classified as `NO_COMPLETION_OBSERVED`.

The twelve last calls are all gzip writer processes.

A refined lifecycle inspection established that the active gzip process
receives EOF through `process.stdin.close()`.

They should therefore be classified as:

    STDIN_EOF_SIGNALLED_UNCHECKED

rather than:

    NO_COMPLETION_OBSERVED

The processes are given a completion signal, but no `wait()`,
`communicate()`, or return-code inspection follows.

## Refined spawn policy totals

- 21 `COMMUNICATE_UNCHECKED`;
- 22 `PIPELINE_UNCHECKED`;
- 16 `STDOUT_DRAIN_UNCHECKED`;
- 12 `STDIN_EOF_SIGNALLED_UNCHECKED`.

No spawn-based runtime command currently has its exit status explicitly
validated.

## Important distinction

Process lifecycle completion and command success are separate concerns.

Examples:

- consuming stdout to EOF normally waits for the stream to terminate but
  does not validate the exit status;
- `communicate()` waits for termination but does not raise on non-zero exit;
- closing gzip stdin signals EOF but does not wait for gzip or validate its
  exit status;
- a pipeline consumer may finish while an upstream producer has failed.

Phase 6.9B must therefore add failure handling selectively rather than
globally changing runner defaults.

## Phase 6.9B principle

Do not change `spawn_command()` into an automatically checked abstraction.

Instead, hardening should be grouped by lifecycle and command semantics:

1. blocking `run_command(check=False)` calls;
2. standalone processes followed by `communicate()`;
3. stdout-drained processes;
4. explicit process pipelines;
5. gzip stdin-stream writers.

Each group must be characterized and tested before changing failure
behavior.
