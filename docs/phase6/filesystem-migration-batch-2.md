# Phase 6.3C — Filesystem migration batch 2

## Scope

Two literal shell commands were migrated in:

`etc/hisatgenotype_hla_cyp.py`

Commands:

- `rm hla_input_unsorted.bam`
- `mv hla_input_unsorted.bam hla_input.bam`

## Control flow

The commands belong to mutually exclusive branches of `align_reads()`.

- Graph indexes sort and index the final BAM, then remove the unsorted BAM.
- Other indexes reuse the unsorted BAM as the final BAM.

## Previous behavior

Both operations used `os.system()`. Their return codes were ignored and
the program continued when an operation failed.

## New behavior

- File removal uses `pathlib.Path.unlink()`.
- File movement uses `shutil.move()`.
- Compatibility wrappers catch filesystem failures and return a boolean.
- Existing callers ignore that boolean, preserving the historical control
  flow.

No alignment command, sorting operation, indexing operation or scientific
algorithm was modified.

## Validation

- Targeted tests: exit code `0`
- Full unit suite: exit code `0`
- External-command audit: exit code `0`
- External calls removed by this batch: `2`
- Total external calls removed since phase 6.1: `5`

## Scientific validation

No additional HLA-A or thread-matrix run was required because this auxiliary
script is outside the packaged HLA-A reference execution and no scientific
command invocation was modified.
