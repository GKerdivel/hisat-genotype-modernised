# Phase 6.6C — BAM index command-runner migration

## Scope

Two standalone `samtools index` calls were migrated:

- `hisatgenotype_modules._legacy_cli.index_bam`;
- `hisatgenotype_tools.hisatgenotype_legacy.index_bam`.

The active alignment pipeline in
`hisatgenotype_typing_common.align_reads()` was not modified.

## Historical contract

Each helper constructed:

    samtools index <bam_fname>

and executed it with blocking `subprocess.call()`.

The integer return code was assigned to `bamindex_proc` but was never read.
A non-zero command result did not raise an exception.

## Migrated contract

Each helper now uses:

    bamindex_proc = run_command(
        bamindex_cmd,
        check=False,
    ).returncode

This preserves:

- explicit argv execution;
- blocking completion;
- `shell=False`;
- unchecked non-zero return codes;
- the integer result assigned to `bamindex_proc`;
- the original command arguments.

## Validation

The migration was validated through:

- command-runner and BAM-contract tests;
- import-safety and external-command audits;
- the complete unit-test suite;
- wheel construction;
- deterministic HLA-A comparison;
- the 1, 2 and 4-thread scientific matrix.
