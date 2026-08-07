# Phase 6.7H — Build-genome extractor command-runner migration

## Scope

This phase migrated the two variant-extraction processes in
`hisatgenotype_tools.hisatgenotype_build_genome.build_genotype_genome`:

- ClinVar variant and haplotype extraction;
- UCSC common-variant and haplotype extraction.

## Historical contract

Both extractors were launched with `subprocess.Popen()`.

For each extractor:

- the command was passed as an explicit argv list;
- stdout was redirected to `/dev/null`;
- stderr was redirected to `/dev/null`;
- `proc.communicate()` was called immediately after launch;
- the process return code was not inspected directly;
- expected output files were checked afterward using
  `typing_common.check_files()`.

The same output-file collections are also checked before extraction to avoid
unnecessary regeneration.

## Migrated contract

Both extractor processes now use `spawn_command()`.

The migration preserves:

- explicit argv execution;
- shell-free execution;
- stdout and stderr redirection;
- the existing `proc.communicate()` lifecycle;
- absence of direct return-code validation;
- pre-extraction file checks;
- post-extraction file checks;
- existing error handling and generated-file semantics.

## Deferred behavior changes

This phase does not introduce direct process return-code checking.

Such validation could be added later as an explicit behavior-hardening change,
separate from command-runner migration.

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
