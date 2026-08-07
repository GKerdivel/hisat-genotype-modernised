# Phase 6.7E — Call-variants pipeline command-runner migration

## Scope

This phase migrated the two processes forming the variant-calling pipeline in
`hisatgenotype_tools.hisatgenotype_call_variants.samtools_caller`:

- `bcftools mpileup`;
- `bcftools call`.

The blocking `samtools sort` and `samtools faidx` commands had already been
migrated in phase 6.7D.

## Historical contract

The producer process executed `bcftools mpileup` with
`stdout=subprocess.PIPE`.

The consumer process executed `bcftools call` with
`stdin=bcf_in.stdout`.

The producer was launched before the consumer.

The function did not explicitly:

- call `wait()`;
- call `communicate()`;
- close the producer pipe;
- inspect either process return code.

Although this lifecycle can potentially be hardened, changing it in this
migration would alter historical behavior.

## Migrated contract

Both processes now use `spawn_command()`.

The migration preserves:

- explicit argv execution;
- shell-free execution;
- producer-before-consumer launch order;
- `bcf_in.stdout` as the consumer input;
- `stdout=subprocess.PIPE` on the producer;
- default stdout on the consumer;
- default stderr handling;
- binary/default stream mode;
- caller-owned process objects;
- historical absence of explicit waits;
- historical absence of explicit return-code validation.

## Deferred lifecycle hardening

Potential future improvements include:

- explicitly closing the parent's copy of the producer stdout pipe;
- waiting for the consumer;
- waiting for the producer;
- propagating non-zero return codes;
- handling partial or failed BCF creation.

These changes are intentionally deferred because they modify process-lifecycle
and error-propagation semantics rather than merely routing execution through
the command runner.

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
