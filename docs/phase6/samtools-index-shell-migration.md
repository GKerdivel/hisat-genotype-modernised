# Phase 6.7N — samtools index shell migration

## Scope

This phase migrates two equivalent `samtools index` invocations away from
`os.system()`.

The affected locations are:

- `etc/hisatgenotype_hla_cyp.py`, inside `HLA_typing()`;
- `hisatgenotype_modules/hisatgenotype_typing_core.py`, inside `typing()`.

Both commands are executed only when the expected BAM index file does not
already exist.

## Historical execution contract

Both locations historically executed:

    os.system("samtools index %s" % alignment_fname)

The return value from `os.system()` was ignored.

No explicit stdin, stdout, or stderr redirection was configured.

The shell therefore inherited the parent process streams.

The BAM index was subsequently consumed by the existing alignment-processing
logic.

## Migrated execution contract

The commands now execute as:

    run_command(
        ["samtools", "index", alignment_fname],
        check=False,
    )

This preserves the relevant historical behavior while eliminating shell
interpretation.

Preserved behavior includes:

- invocation of `samtools index`;
- the same `alignment_fname` argument;
- blocking execution;
- inherited stdin;
- inherited stdout;
- inherited stderr;
- ignored non-zero command status;
- existing `.bai` existence gating;
- existing downstream alignment processing.

## Shell removal

The migration replaces shell-string construction with an explicit argv list.

This avoids shell interpretation of `alignment_fname` and removes the need
for quoting or interpolation by the shell.

## Return-code behavior

`check=False` is intentional.

The historical `os.system()` return value was ignored. Enabling
`check=True` here would therefore introduce new failure semantics and is
outside the scope of the command-runner migration.

Return-code hardening remains a separate future concern.

## Validation

Direct validation includes:

- dedicated AST contract tests covering both source locations;
- verification that both historical `os.system("samtools index ...")`
  calls are absent;
- verification of one corresponding `run_command()` call per file;
- verification of `check=False`;
- verification that no explicit stream redirection was introduced;
- Python compilation;
- command-runner tests;
- import-safety audit;
- external-command audit;
- exact two-call reduction in the external-command audit;
- complete unit-test suite;
- `git diff --check`.

Because `hisatgenotype_modules/hisatgenotype_typing_core.py` is part of the
packaged runtime, a wheel is built and its contents are checked.

The standard 1, 2 and 4-thread scientific matrix is also executed as a global
non-regression validation.

## Inventory impact

The post-P1 inventory contained:

- 36 `P0_PIPE_LIFECYCLE`;
- 17 `P0_SHELL_OR_STRING`;
- 0 `P1_POPEN`;
- 0 `P1_BLOCKING_UNCHECKED`.

This phase removes two `P0_SHELL_OR_STRING` calls.

The expected remaining targeted inventory after this phase is therefore:

- 36 `P0_PIPE_LIFECYCLE`;
- 15 `P0_SHELL_OR_STRING`.
