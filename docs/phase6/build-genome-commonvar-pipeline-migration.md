# Phase 6.7V — build-genome commonvar pipeline migration

## Scope

This phase migrates the remaining shell pipeline in:

    hisatgenotype_tools/hisatgenotype_build_genome.py

The affected operation belongs to `build_genotype_genome()` and prepares
the UCSC `snp144Common` input before variant extraction.

## Historical command

The historical implementation used one `os.system()` call combining:

    gzip -cd INPUT.txt.gz
        | awk PROGRAM
        > OUTPUT.txt

The awk transformation:

- sets the output field separator to a tab;
- removes the `chr` prefix from column 2;
- converts chromosome `M` to `MT`;
- prints the resulting record.

## Migrated pipeline

The shell is replaced by two explicit subprocesses through the shared
`spawn_command()` runner:

1. `gzip -cd` produces the decompressed stream;
2. `awk` consumes that stream and performs the historical transformation.

The producer stdout is connected to the consumer stdin through
`subprocess.PIPE`.

The output file is opened explicitly in binary write mode and supplied as
the awk stdout target.

## Pipeline lifecycle

The migrated lifecycle is explicit:

1. start gzip;
2. start awk with `stdin=gzip_proc.stdout`;
3. close the parent's copy of `gzip_proc.stdout`;
4. wait for awk through `communicate()`;
5. wait for gzip through `wait()`.

Closing the parent's pipe reference is important so normal pipe EOF and
SIGPIPE behavior are preserved.

## Return-code behavior

The historical `os.system()` result was not inspected.

The migrated implementation therefore waits for both commands but does not
inspect or enforce their return codes.

Return-code hardening remains outside the scope of this migration.

## Shell removal

No `shell=True` execution is introduced.

The historical shell pipe and output-redirection operators are represented
through subprocess file descriptors instead.

## Historical contract maintenance

The earlier build-genome wget migration deliberately asserted that the
complex gzip/awk pipeline remained untouched.

That assertion became obsolete when this dedicated migration was performed.

The historical contract was therefore updated to verify that:

- the old shell pipeline is absent;
- one explicit gzip subprocess exists;
- one explicit awk subprocess exists.

The production behavior covered by the older wget migration remains
unchanged.

## Controlled audit

Controlled detached Git worktrees were used for the BEFORE and AFTER
external-command inventories.

Results:

- BEFORE `python_call_count`: 40;
- AFTER `python_call_count`: 39;
- reduction: 1;
- syntax errors: 0 before and after.

## Remaining os.system inventory

After phase 6.7V, exactly one tracked Python `os.system()` call remains:

    hisatgenotype_tools/hisatgenotype_call_variants.py

It executes a dynamically constructed command through:

    os.system(" ".join(cmd))

That final case is deferred to a dedicated migration because the command
contains pipeline construction semantics.

## Validation

Validation includes:

- exact characterization of the historical gzip/awk pipeline;
- dedicated AST contract tests;
- exact gzip argv verification;
- exact awk-program verification;
- explicit pipe wiring verification;
- explicit binary output-redirection verification;
- pipeline lifecycle verification;
- unchecked return-code verification;
- verification that build-genome contains no `os.system()`;
- maintenance and revalidation of the historical wget contract;
- Python compilation;
- command-runner tests;
- controlled BEFORE/AFTER external-command audits;
- exact one-call remaining `os.system()` inventory;
- complete unit-test suite;
- `git diff --check`;
- wheel build and content validation;
- standard 1, 2 and 4-thread scientific matrix.
