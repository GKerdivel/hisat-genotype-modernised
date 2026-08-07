# Phase 6.7C — Build-genome blocking command-runner migration

## Scope

This phase migrated two blocking external commands in
`hisatgenotype_tools.hisatgenotype_build_genome.build_genotype_genome`:

- `samtools faidx`;
- HISAT2/Bowtie2 index construction.

Other external commands in this module were deliberately left unchanged.
They include shell-based downloads/transforms and Popen-based extraction
processes and require separate lifecycle or shell-removal migrations.

## Historical contract

The FASTA index command was executed with blocking `subprocess.call()`.
Its integer return code was ignored.

The aligner index builder was also executed with blocking
`subprocess.call()`. Standard output and standard error were redirected to
`/dev/null`, and its integer return code was ignored.

Successful index construction was subsequently verified through the expected
index files.

## Migrated contract

The FASTA index now uses:

    run_command(
        index_cmd,
        check=False,
    )

The aligner index builder now uses:

    run_command(
        build_cmd,
        check=False,
        stdout=open("/dev/null", "w"),
        stderr=open("/dev/null", "w"),
    )

This preserves:

- explicit argv execution;
- blocking behavior;
- unchecked non-zero return codes;
- original stream handling;
- the existing post-build index-file validation;
- shell-free command execution.

## Deferred work

The remaining external commands in this module include:

- legacy `os.system()` download and transformation commands;
- extraction commands using `subprocess.Popen()`.

They are outside this batch because their shell, stream, and lifecycle
contracts differ from the two blocking calls migrated here.

## Validation

The migration was validated through:

- dedicated AST contract tests;
- command-runner tests;
- import-safety audit;
- external-command audit;
- complete unit-test suite;
- wheel construction and inspection;
- deterministic HLA-A comparison;
- 1, 2 and 4-thread scientific matrix.
