# Phase 6.5E — Gzip runner migration batch 1

## Scope

Six literal gzip process calls were migrated in:

`hisatgenotype_modules/hisatgenotype_typing_process.py`

These call sites materialize extracted FASTQ files for database regions and
whole-genome blocks.

The six historical gzip calls in `_legacy_cli.py` and
`hisatgenotype_legacy.py` remain unchanged.

## Runner extension

`spawn_command()` now accepts the optional `text` argument.

When omitted, subprocess delegation remains unchanged. When supplied, the
value is explicitly forwarded to `subprocess.Popen()`.

## Migration

Each migrated call now uses:

- `spawn_command(["gzip"], ...)`;
- `text=True`;
- the same stdin pipe;
- the same stdout file expression;
- the same stderr redirection.

The historical `universal_newlines=True` setting is semantically represented
by `text=True`.

## Lifecycle preservation

The existing callers still:

- write strings to the gzip stdin stream;
- close stdin after all records have been written;
- do not call `wait()`, `communicate()` or `poll()`;
- do not inspect gzip return codes;
- ignore the process result.

This phase deliberately centralizes process creation without changing the
historical completion or error-handling policy.

## Validation

- Runner tests include text-mode delegation.
- A gzip fixture validates text streaming and decompressed content.
- AST tests confirm six migrated runner calls.
- AST tests confirm the six legacy direct calls remain separate.
- The external-command audit reports six direct calls removed.
- The full unit suite passes.
- The package builds and contains the modified modules.
- The frozen HLA-A typing summary remains unchanged.

## Thread matrix

No thread matrix was required because command arguments, process count,
process topology and scientific parallelism were not changed.
