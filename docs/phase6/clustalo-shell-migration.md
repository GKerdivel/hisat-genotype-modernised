# Phase 6.7Q — Clustal Omega shell migration

## Scope

This phase migrates the two Clustal Omega invocations in
`hisatgenotype_tools/hisatgenotype_extract_RBG.py`.

The affected functions are:

- `run_clustalo()`;
- `run_clustalo_pile()`.

Both historically constructed a command string and executed it with
`os.system()`.

## Historical commands

`run_clustalo()` executed Clustal Omega with:

- the supplied input FASTA;
- `--full`;
- `--outfmt=msf`;
- the derived `.msf` output filename;
- `--threads=1`;
- `--force`.

`run_clustalo_pile()` used the same options except that `--pileup` replaced
`--full`.

The return value of `os.system()` was ignored.

The commands inherited stdin, stdout and stderr.

## Migrated execution

Both functions now construct explicit argv lists and execute them through:

    run_command(cmd, check=False)

The individual options retain their historical `--option=value` form where
applicable.

No shell parsing is required by either command.

## Preserved behavior

The migration preserves:

- the `clustalo` executable;
- the input filename;
- the derived output filename;
- `--full` versus `--pileup`;
- `--outfmt=msf`;
- `--threads=1`;
- `--force`;
- blocking execution;
- inherited stdin;
- inherited stdout;
- inherited stderr;
- ignored command return status.

## Return-code behavior

`check=False` is intentional.

The historical `os.system()` return values were ignored. Raising on a
non-zero Clustal Omega exit status would therefore introduce new application
behavior and remains outside the command-runner migration scope.

## Shell removal

The historical string construction required shell tokenization and could
mis-handle filenames containing whitespace or shell metacharacters.

Explicit argv construction removes this shell interpretation while retaining
the intended Clustal Omega argument structure.

## Disabled historical alternative

The commented-out ClustalW2 command in `run_clustalo_pile()` was not active
runtime behavior and is not migrated as an executable command.

## Validation

Validation includes:

- dedicated AST contract tests for both Clustal Omega functions;
- verification that targeted `os.system()` calls are gone;
- verification of one `run_command()` call per function;
- verification of `check=False`;
- verification that no explicit stream or shell options were introduced;
- verification of explicit argv construction and mode-specific options;
- Python compilation;
- command-runner tests;
- import-safety audit;
- external-command audit;
- exact two-call reduction in the external-command audit;
- complete unit-test suite;
- `git diff --check`;
- packaged wheel validation;
- standard 1, 2 and 4-thread scientific non-regression matrix.

## Inventory impact

Before this phase, the projected remaining direct-command inventory was:

- 36 `P0_PIPE_LIFECYCLE`;
- 10 `P0_SHELL_OR_STRING`;
- 46 direct calls total.

This phase removes two `P0_SHELL_OR_STRING` calls.

The expected remaining inventory is therefore:

- 36 `P0_PIPE_LIFECYCLE`;
- 8 `P0_SHELL_OR_STRING`;
- 44 direct external-command calls total.

The remaining shell calls contain more complex behavior such as command
pipelines, output redirection, downloads/extraction sequences, or
dynamically assembled command strings.
