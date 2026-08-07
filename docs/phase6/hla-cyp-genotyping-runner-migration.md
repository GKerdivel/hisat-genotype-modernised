# Phase 6.7K — Legacy HLA/CYP genotyping setup runner migration

## Scope

This phase migrated five standalone process launches in
`etc/hisatgenotype_hla_cyp.py`, inside `genotyping()`.

The migrated commands comprise:

- two HLA extraction commands using `extract_cmd`;
- two HISAT2 index-building commands using `build_cmd`;
- one Bowtie2 index-building command using `build_cmd`.

## Historical execution contract

All five commands were launched using:

    proc = subprocess.Popen(...)
    proc.communicate()

The `proc` variable was reused for each launch.

No process return code was inspected.

### Standard output

All five commands redirected stdout to `/dev/null`.

### Standard error

Four commands redirected stderr to `/dev/null`:

- the two HLA extraction commands;
- the HISAT2 graph-index build;
- the HISAT2 linear-index build.

The Bowtie2 index build retained the default stderr behavior.

### Other process settings

The historical calls did not explicitly configure:

- stdin;
- text mode;
- universal-newline handling;
- shell execution.

## Migrated execution contract

The five targeted calls now use `spawn_command()` instead of
`subprocess.Popen()`.

The following behavior is preserved:

- explicit argv command execution;
- shell-free execution;
- five process launches;
- two `extract_cmd` launches;
- three `build_cmd` launches;
- stdout redirected to `/dev/null` for all five;
- stderr redirected to `/dev/null` for four;
- default stderr for the Bowtie2 build;
- default stdin;
- default binary stream mode;
- one `proc.communicate()` after each launch;
- existing generated-file checks;
- existing execution order;
- absence of explicit return-code checking.

## Deliberately deferred process

A separate module-level `subprocess.Popen(extract_cmd)` remains outside
`genotyping()`.

Unlike the five calls migrated here, the historical inventory found no
explicit `communicate()`, `wait()`, or other process-lifecycle operation
associated with that launch.

It is therefore intentionally excluded from this migration and reserved for
a separate lifecycle analysis.

## Deferred hardening

This phase does not add:

- `check=True`;
- explicit `returncode` inspection;
- new exception propagation;
- new process waiting behavior.

Those changes could alter historical semantics and must be considered
separately from command-runner migration.

## Validation

Direct validation of the modified legacy code includes:

- dedicated AST contract tests;
- command-runner tests;
- Python compilation;
- import-safety audit;
- external-command audit;
- verification of an exact five-call audit reduction;
- verification that the deferred module-level process remains untouched;
- complete unit-test suite.

The standard 1, 2 and 4-thread scientific matrix was additionally executed
as a global non-regression check.

Because `etc/hisatgenotype_hla_cyp.py` is historical code outside the
packaged runtime path exercised by the standard scientific harness, the
scientific matrix is not claimed to directly execute or functionally
validate these five migrated process launches.
