# Phase 6.7I — Legacy genotyping command-runner migration

## Scope

This phase migrated the genotyping process launched by
`hisatgenotype_tools.hisatgenotype_legacy.perform_genotyping`.

## Historical contract

The genotyping command was launched with:

    genotype_proc = subprocess.Popen(genotype_cmd)
    genotype_proc.communicate()

The command used an explicit argv list.

No stdin, stdout, stderr, text-mode, or shell options were supplied, so all
streams and execution settings used their default subprocess behavior.

The process was followed immediately by `genotype_proc.communicate()`.

The process return code was not inspected.

## Migrated contract

The process now uses:

    genotype_proc = spawn_command(genotype_cmd)
    genotype_proc.communicate()

The migration preserves:

- explicit argv execution;
- shell-free execution;
- default stdin;
- default stdout;
- default stderr;
- default binary stream mode;
- the existing `communicate()` lifecycle;
- absence of explicit return-code validation.

## Deferred behavior changes

This migration intentionally does not introduce `check=True`, direct
return-code inspection, or any new error-propagation behavior.

Such changes would alter the historical execution contract and should be
handled separately as explicit hardening work.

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
