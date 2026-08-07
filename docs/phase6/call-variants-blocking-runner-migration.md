# Phase 6.7D — Call-variants blocking command-runner migration

## Scope

This phase migrated two blocking external commands in
`hisatgenotype_tools.hisatgenotype_call_variants.samtools_caller`:

- `samtools sort`;
- `samtools faidx`.

The downstream `bcftools mpileup` to `bcftools call` process pipeline was
deliberately left unchanged.

## Historical contract

The BAM sort command was executed only when the expected sorted BAM did not
already exist.

The FASTA indexing command was executed only when the expected `.fai` file
did not already exist.

Both commands used blocking `subprocess.call()` execution.

Their integer return codes were ignored.

## Migrated contract

The commands now use:

    run_command(
        command,
        check=False,
    )

This preserves:

- explicit argv execution;
- blocking behavior;
- the existing file-existence guards;
- unchecked non-zero return codes;
- default stdin, stdout and stderr handling;
- shell-free execution.

## Deferred pipeline

The following pipeline remains unchanged:

    bcftools mpileup
        |
        v
    bcftools call

It currently relies on `subprocess.Popen()`, `stdout=PIPE`, and the producer's
stdout being passed directly to the consumer's stdin.

That lifecycle contract is intentionally deferred to a separate migration.

## Validation

The migration was validated through:

- dedicated AST contract tests;
- command-runner tests;
- import-safety audit;
- external-command audit;
- complete unit-test suite;
- wheel construction and content inspection;
- deterministic HLA-A comparison;
- 1, 2 and 4-thread scientific matrix.
