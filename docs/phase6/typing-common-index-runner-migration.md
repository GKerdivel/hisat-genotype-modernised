# Phase 6.7G — Typing-common index-builder command-runner migration

## Scope

This phase migrated the three index-building processes in
`hisatgenotype_modules.hisatgenotype_typing_common.build_index_if_not_exists`:

- HISAT2 graph index construction;
- HISAT2 linear index construction;
- Bowtie2 linear index construction.

## Historical contract

Each index builder was launched with `subprocess.Popen()` and followed by
`proc.communicate()`.

The generated index files were then checked explicitly. Failure to produce the
expected files triggered the existing error path.

For the two HISAT2 builders:

- stdout was redirected to `/dev/null`;
- stderr was redirected to `/dev/null`.

For the Bowtie2 builder:

- stdout was redirected to `/dev/null`;
- stderr retained its default behavior.

No process return code was explicitly inspected.

## Migrated contract

Each builder now uses `spawn_command()` while preserving the existing
`proc.communicate()` lifecycle.

The migration preserves:

- explicit argv execution;
- shell-free execution;
- blocking behavior through the existing `communicate()` call;
- existing stdout redirection;
- the distinct HISAT2/Bowtie2 stderr behavior;
- absence of explicit return-code inspection;
- existing post-build file validation;
- existing failure messages and exits.

## Deferred behavior changes

This phase does not change error propagation.

A future hardening phase could inspect process return codes directly, but that
would constitute a behavior change and is therefore outside this migration.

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
