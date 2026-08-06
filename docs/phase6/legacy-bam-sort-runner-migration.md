# Phase 6.6D — Legacy BAM sort command-runner migration

## Scope

This phase migrated the historical `samtools sort` call in:

- `hisatgenotype_tools.hisatgenotype_legacy.align_reads`.

The active alignment pipeline in
`hisatgenotype_modules.hisatgenotype_typing_common.align_reads`
was not modified.

## Historical contract

The legacy pipeline constructed a `samtools sort` argument list and executed
it with blocking `subprocess.call()`.

The integer result was assigned to `bamsort_proc` but was never read.

After the command returned, the unsorted BAM was removed and the sorted BAM
was passed to the indexing helper.

## Migrated contract

The command now uses:

    bamsort_proc = run_command(
        bamsort_cmd,
        check=False,
    ).returncode

This preserves:

- the original argument list;
- blocking execution;
- unchecked non-zero command results;
- the integer value assigned to `bamsort_proc`;
- cleanup and indexing order;
- shell-free execution.

## Deferred work

The active alignment pipeline still contains three process calls:

- `samtools view`;
- `samtools sort`;
- `samtools index`.

These calls use `subprocess.Popen()` and explicit `communicate()` lifecycle
management and will be migrated as a separate batch.

## Validation

The migration was validated through:

- command-runner tests;
- BAM-processing contract tests;
- import-safety audit;
- external-command audit;
- complete unit-test suite;
- wheel construction and inspection;
- deterministic HLA-A comparison;
- 1, 2 and 4-thread scientific matrix.
