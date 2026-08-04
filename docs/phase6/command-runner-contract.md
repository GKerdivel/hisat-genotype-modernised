# Phase 6.5B — Common command runner contract

## Candidate analysis

The post-filesystem inventory identified 30 candidates for a common
external-command runner:

- 18 P0 scientific calls:
  - 11 alignment or index-building calls;
  - 7 alignment-processing calls.
- 12 P1 gzip calls.

The scientific calls are not migrated in this phase.

## Contract

The internal `_command_runner` module provides two primitives:

- `spawn_command()` for explicit pipelines and streaming processes;
- `run_command()` for commands executed to completion.

Both functions:

- require an argv sequence;
- reject complete command strings;
- reject bytes and null bytes;
- accept string and path-like arguments;
- normalize arguments before execution;
- always use `shell=False`;
- preserve caller-provided streams, environment and working directory.

`run_command()` checks return codes by default. Historical unchecked
behavior can only be requested explicitly with `check=False`.

## Scope of this phase

No existing subprocess call was migrated. No command, scientific algorithm,
pipeline, return-code behavior or output was changed.

The first migration candidate after this contract is stabilized will be the
repeated gzip family, before HISAT2 and samtools process pipelines.

## Validation

- Runner tests cover validation and subprocess delegation.
- Import-safety audit remains empty.
- Full unit suite passes.
- The runner module is included in the built wheel.
