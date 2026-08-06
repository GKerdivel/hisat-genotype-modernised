# Phase 6.6E — Active BAM pipeline command-runner migration

## Scope

This phase migrated three active BAM-processing commands in
`hisatgenotype_modules.hisatgenotype_typing_common.align_reads`:

- `samtools view`;
- `samtools sort`;
- `samtools index`.

The aligner process itself remains a direct `subprocess.Popen()` call.

## Historical contract

The aligner writes its standard output to a pipe.

`samtools view` consumes `align_proc.stdout` and writes an unsorted BAM.
After `communicate()` completes, the pipeline launches `samtools sort`.
After the sort completes, it launches `samtools index`.

The unsorted BAM is removed only after the indexing process completes.

No return code from these three processes was inspected.

## Migrated contract

The three commands now use `spawn_command()`.

The migration preserves:

- explicit argument lists;
- `shell=False`;
- the `align_proc.stdout` input pipe;
- text mode for `samtools view`;
- caller-owned process lifecycle;
- one `communicate()` call per process;
- execution order `view`, `sort`, `index`;
- removal of the unsorted BAM after indexing;
- historical absence of return-code validation.

## Deferred work

The aligner process remains outside this batch because it is the producer of
the `samtools view` input pipe and has a broader lifecycle contract.

Potential future lifecycle hardening, including explicit return-code checks
and file-handle management, must be treated as a separate behavioral change.

## Validation

The migration was validated through:

- command-runner tests;
- BAM-processing AST contract tests;
- import-safety audit;
- external-command audit;
- complete unit-test suite;
- wheel construction and content inspection;
- deterministic HLA-A comparison;
- 1, 2 and 4-thread scientific matrix.
