# Phase 6.7R — Build-genome wget migration

## Scope

This phase migrates two simple `wget` shell commands in
`hisatgenotype_tools/hisatgenotype_build_genome.py`.

The affected downloads are:

- the historical ClinVar GRCh38 VCF archive;
- the UCSC `snp144Common.txt.gz` file.

The adjacent `gzip | awk > file` transformation is intentionally outside
this phase.

## Historical behavior

Both downloads used `os.system()`.

Their return values were ignored.

Execution was blocking and inherited stdin, stdout and stderr.

The downloaded file was subsequently checked by existing filesystem
assertions.

## Migrated behavior

Both downloads now use the shared command runner with explicit argv:

    run_command(
        ["wget", url],
        check=False,
    )

The migration preserves:

- the exact historical URLs;
- blocking execution;
- inherited standard streams;
- ignored command return status;
- the existing file-existence guards;
- the existing post-download assertions.

`check=False` is intentional because the historical `os.system()` return
value was ignored.

## Shell removal

Neither wget invocation requires shell syntax.

Replacing command strings with explicit argv removes unnecessary shell
interpretation without changing the intended wget invocation.

## Out-of-scope pipeline

The following common-variant transformation remains unchanged in this
phase:

    gzip -cd ... | awk ... > ...

That command requires explicit treatment of decompression, transformation,
output redirection and pipeline lifecycle and will be migrated separately.

## Validation

Validation includes:

- dedicated AST contract tests;
- verification that both targeted wget `os.system()` calls are absent;
- verification that both commands use explicit argv;
- verification of `check=False`;
- verification that standard streams remain inherited;
- verification that the complex gzip/awk pipeline remains untouched;
- Python compilation;
- command-runner tests;
- import-safety audit;
- complete unit-test suite;
- `git diff --check`;
- packaged wheel validation;
- standard 1, 2 and 4-thread scientific matrix.

## Controlled audit comparison

During validation, an initial post-migration audit was found to include
generated and untracked source trees, notably `build/` and the HISAT2
checkout. This produced a non-comparable command inventory.

The final BEFORE/AFTER comparison was therefore performed on controlled Git
snapshots with identical source scope:

- BEFORE: committed pre-6.7R source;
- AFTER: the same snapshot with only the 6.7R production-file change
  overlaid.

The comparable audit result is:

- BEFORE direct Python command calls: 46;
- AFTER direct Python command calls: 44;
- exact reduction: 2;
- syntax errors: 0 on both snapshots.

Future external-command inventory comparisons should use a similarly
controlled source snapshot or explicitly exclude generated/untracked source
trees.

## Inventory impact

This phase removes exactly two direct shell command invocations from the
controlled inventory.

The more complex remaining shell commands are intentionally handled in
separate migration phases.
