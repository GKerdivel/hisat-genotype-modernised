# Phase 6.4B — Runtime filesystem migration

## Scope

Two dynamic filesystem shell commands were migrated in
`hisatgenotype_modules/hisatgenotype_typing_common.py`.

- Move the cloned `hisatgenotype_db` directory to the configured
  destination.
- Remove the temporary `<out_fname>.unsorted` alignment file.

## New behavior

- Directory movement uses `shutil.move()`.
- Temporary-file removal uses `pathlib.Path.unlink()`.
- Compatibility helpers catch filesystem failures and return a boolean.
- Existing callers ignore the boolean, preserving historical control flow.

No clone command, HISAT2 command, samtools command or scientific algorithm
was modified.

## Validation

- Targeted tests: `0`
- Full unit suite: `0`
- Audit: `0`
- Total external calls removed since phase 6.1: `9`
- Package build: `0`
- HLA-A execution: `0`
- HLA-A reports: `5`
- Typing summary difference: `0`

## Thread matrix

Not required because no process creation, locking, threading parameter or
scientific command invocation was changed.
