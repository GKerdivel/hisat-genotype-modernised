# Phase 6.7B — Toolkit CLI command-runner migration

## Scope

This phase migrated the command dispatch performed by
`hisatgenotype_modules.toolkit_cli.main`.

## Historical contract

The toolkit constructed an explicit argument list and executed it with
blocking `subprocess.call()`.

The integer return code was assigned to `code`. A non-zero result produced a
diagnostic message, and `main()` returned the same integer.

## Migrated contract

The toolkit now uses:

    code = run_command(
        command,
        check=False,
    ).returncode

This preserves:

- explicit argv execution;
- blocking completion;
- unchecked non-zero results;
- the integer return-code type;
- the existing diagnostic;
- the exit status returned by `main()`;
- shell-free execution.

## Validation

The migration was validated through:

- toolkit AST contract tests;
- command-runner tests;
- import-safety audit;
- external-command audit;
- complete unit-test suite;
- wheel construction.

Scientific HLA-A and thread-matrix validations were not rerun because this
change affects only toolkit command dispatch and does not modify a scientific
command, output, pipeline, or thread setting.
