# Phase 6.7O — Simple shell commands to argv runner

## Scope

This phase migrates three simple `os.system()` commands to the shared
`run_command()` abstraction.

The targeted commands are:

- cloning the legacy IMGTHLA repository in
  `etc/hisatgenotype_hla_cyp.py`;
- running `samtools faidx genome.fa` in
  `etc/hisatgenotype_hla_cyp.py`;
- cloning the HISATgenotype database in
  `hisatgenotype_modules/hisatgenotype_typing_common.py`.

These commands were selected because they do not require shell pipelines,
redirections, glob expansion, or compound command execution.

## Historical contract

The three commands historically used `os.system()`.

Their return values were ignored.

They inherited the parent process:

- stdin;
- stdout;
- stderr.

Execution was blocking.

## Migrated contract

The commands now use explicit argv lists through `run_command()` with
`check=False`.

Examples include:

    run_command(
        ["samtools", "faidx", "genome.fa"],
        check=False,
    )

and:

    run_command(
        ["git", "clone", "<repository URL>"],
        check=False,
    )

The migration preserves:

- blocking execution;
- inherited standard streams;
- ignored command return status;
- existing filesystem guards;
- existing post-command filesystem handling.

It removes shell parsing from the three commands.

## Return-code semantics

`check=False` is intentional.

The historical `os.system()` return values were not consumed. Introducing
`check=True` would therefore change application behavior and is outside the
scope of command-runner migration.

## Existing test adaptation

`tests/unit/test_runtime_filesystem_migration.py` previously mocked
`module.os.system` while testing
`clone_hisatgenotype_database()`.

After migration, that mock no longer intercepted the external command and
the test attempted to execute a real `git clone`.

The test was updated to mock `module.run_command` instead and now verifies
the new explicit argv contract together with `check=False`.

This is a test-contract update corresponding directly to the runtime
migration; it does not alter production behavior.

## Validation

Validation includes:

- dedicated AST contract tests for all three migrated commands;
- verification that the historical targeted `os.system()` calls are absent;
- verification of explicit argv lists;
- verification of `check=False`;
- verification that standard streams remain inherited;
- command-runner unit tests;
- Python compilation;
- import-safety audit;
- external-command audit;
- exact three-call external-command reduction;
- updated runtime filesystem migration test;
- complete unit-test suite;
- `git diff --check`.

Because `hisatgenotype_typing_common.py` belongs to the packaged runtime, a
wheel is built and checked.

The standard 1, 2 and 4-thread scientific matrix is also executed as a global
non-regression check.

## Inventory impact

Before this phase, the projected remaining targeted inventory was:

- 36 `P0_PIPE_LIFECYCLE`;
- 15 `P0_SHELL_OR_STRING`.

This phase removes three `P0_SHELL_OR_STRING` calls.

The expected remaining inventory is therefore:

- 36 `P0_PIPE_LIFECYCLE`;
- 12 `P0_SHELL_OR_STRING`.

The remaining shell/string commands require separate treatment because some
contain wildcard expansion, output redirection, pipelines, compound shell
commands, or dynamically constructed command strings.
