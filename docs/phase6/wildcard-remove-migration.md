# Phase 6.7P — Wildcard shell removal migration

## Scope

This phase removes two shell-dependent wildcard cleanup commands.

The affected locations are:

- `etc/hisatgenotype_hla_cyp.py`, inside `genotyping()`;
- `hisatgenotype_modules/hisatgenotype_typing_core.py`, inside `typing()`.

The historical commands were equivalent to:

    rm <prefix>*

The prefixes are respectively:

- `base_fname`;
- `alignment_fname`.

## Historical behavior

Both cleanup operations used `os.system()` with shell wildcard expansion.

The return value from `os.system()` was ignored.

The shell expanded `<prefix>*` before invoking `rm`.

The commands did not use `rm -r` or `rm -f`.

Therefore:

- matching regular files were removed;
- failures did not propagate into Python;
- matching directories could not be recursively removed;
- when no files matched, the shell command could fail without affecting
  application control flow.

## Migrated behavior

The shell wildcard expansion is replaced by explicit Python path matching
using `glob.glob()`.

Each matching path is then removed using `os.remove()`.

The cleanup has the effective form:

    for cleanup_path in sorted(glob.glob("<prefix>*")):
        try:
            os.remove(cleanup_path)
        except OSError:
            pass

This preserves the important historical semantics:

- matching paths use the same prefix wildcard;
- cleanup remains conditional on the existing surrounding application
  guards;
- individual removal failures do not abort application execution;
- directories are not recursively deleted;
- no external shell is required.

## No-match behavior

There is one deliberate implementation-level difference.

With a shell, a wildcard with no matching files may be passed literally to
`rm`, which then reports an error. The historical return status was ignored.

With `glob.glob()`, a pattern with no matching files produces an empty list,
so no removal attempt is made.

The resulting filesystem state and application control flow are equivalent,
while avoiding a needless external command and shell diagnostic.

## Ordering

The matching paths are explicitly sorted before removal.

Removal order is not part of the scientific contract, but deterministic
ordering makes the replacement predictable and testable.

## Safety properties

This migration avoids:

- shell command construction;
- shell wildcard interpretation;
- command injection through dynamically constructed prefixes;
- dependence on an external `rm` executable.

It does not broaden deletion scope.

The prefix and existing surrounding conditions are preserved.

## Validation

Validation includes:

- dedicated AST contract tests;
- verification that both historical wildcard `os.system()` calls are gone;
- verification of exactly one targeted `glob.glob()` loop per location;
- verification that matching paths are passed to `os.remove()`;
- verification that `OSError` remains non-fatal;
- Python compilation;
- import-safety audit;
- external-command audit;
- exact two-call reduction in the external-command audit;
- complete unit-test suite;
- `git diff --check`.

Because `hisatgenotype_typing_core.py` belongs to the packaged runtime, a
wheel is built and its contents are checked.

The standard 1, 2 and 4-thread scientific matrix is also executed as a global
non-regression validation.

## Inventory impact

Before this phase, the projected remaining direct-command inventory was:

- 36 `P0_PIPE_LIFECYCLE`;
- 12 `P0_SHELL_OR_STRING`.

This phase removes two `P0_SHELL_OR_STRING` calls.

The expected remaining inventory is therefore:

- 36 `P0_PIPE_LIFECYCLE`;
- 10 `P0_SHELL_OR_STRING`;
- 46 direct external-command calls in total.

The remaining shell/string calls include compound download/extraction
commands, output redirection, pipelines, and dynamically constructed command
strings and should be handled in separate migration batches.
