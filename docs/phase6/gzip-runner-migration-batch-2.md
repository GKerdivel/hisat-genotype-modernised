# Phase 6.5F — Gzip runner migration batch 2

## Scope

The remaining six literal gzip process calls were migrated in:

- `hisatgenotype_modules/_legacy_cli.py`;
- `hisatgenotype_tools/hisatgenotype_legacy.py`.

Each file contained three mutually exclusive paired and unpaired call sites.

## Python 3 stream compatibility

The historical functions write Python strings to gzip standard input but did
not configure `subprocess.Popen()` for text mode.

The migrated calls explicitly use `text=True`. This aligns the process stream
with the existing string-writing behavior and removes an inherited Python 2
assumption.

No FASTA or FASTQ formatting rule was changed.

## Process runner

All twelve runtime gzip call sites now use:

`spawn_command(["gzip"], ..., text=True)`

The command runner continues to enforce `shell=False`.

## Preserved behavior

The callers still:

- stream records to gzip standard input;
- write compressed data to the same paths;
- redirect gzip diagnostics to `/dev/null`;
- close standard input after writing;
- do not explicitly wait for gzip;
- do not inspect gzip return codes.

Lifecycle hardening remains a separate future migration.

## Validation

- AST tests confirm all twelve gzip calls use the runner.
- AST tests confirm all twelve calls use text mode.
- AST tests confirm the historical write helpers emit strings.
- Runner tests validate real gzip materialization.
- The external-command audit reports six additional direct calls removed.
- The full unit suite passes.
- The package builds.
- The frozen HLA-A typing summary remains unchanged.

## Thread matrix

No thread matrix was required because process topology, scientific command
arguments and scientific parallelism were not changed.
