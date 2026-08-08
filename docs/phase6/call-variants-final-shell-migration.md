# Phase 6.7W — final call-variants shell migration

## Scope

This phase migrates the final tracked Python `os.system()` call.

The affected code is in:

    hisatgenotype_tools/hisatgenotype_call_variants.py

inside:

    record_variants()

## Historical pipeline

The aligner command was first assembled as a Python argv-like list.

Depending on the selected aligner, it represented:

- HISAT2;
- Bowtie2;
- BWA MEM.

The code then appended literal shell tokens:

    | samtools view -Sb - > BAM_FILE

and executed the complete structure through:

    os.system(" ".join(cmd))

The resulting shell therefore connected the aligner's stdout to
`samtools view`, whose stdout was redirected to the BAM file.

## Migrated execution

The shell pipeline is represented explicitly through two processes.

The aligner is started with:

    spawn_command(
        cmd,
        stdout=subprocess.PIPE,
    )

The existing dynamically constructed `cmd` remains an argv list and no
longer contains shell metacharacters.

The consumer is started as:

    samtools view -Sb -

with:

    stdin=aligner_proc.stdout

Its stdout is redirected to the BAM file through an explicitly opened
binary file handle.

## Pipeline lifecycle

The explicit lifecycle is:

1. start the aligner;
2. start samtools;
3. connect aligner stdout to samtools stdin;
4. close the parent's copy of the producer stdout;
5. wait for samtools through `communicate()`;
6. wait for the aligner through `wait()`.

Closing the parent pipe descriptor preserves normal EOF and SIGPIPE
behavior.

## Output behavior

The historical shell:

    > BAM_FILE

created or truncated the destination.

The migration represents that behavior with:

    open(bam_fname, "wb")

and passes the resulting handle as the samtools stdout target.

## Return-code behavior

The historical `os.system()` result was ignored.

The migrated implementation waits for both processes but does not inspect
or enforce their return codes.

Return-code hardening remains a separate concern.

## Shell removal milestone

After this migration, tracked Python production sources contain no
`os.system()` calls.

This is a structural shell-safety milestone; it does not imply that all
external command execution has been eliminated.

External commands continue to be executed through the shared
`run_command()` and `spawn_command()` abstractions.

## Controlled audit

Controlled detached Git worktrees were used for the phase-specific
BEFORE/AFTER inventories.

Results:

- BEFORE `python_call_count`: 39;
- AFTER `python_call_count`: 38;
- reduction: 1;
- syntax errors: 0 before and after.

The audit counts direct external-execution API call sites. It does not
count calls routed through the shared command runner in the same way.

## Validation

Validation includes:

- characterization of the complete `record_variants()` command builder;
- identification of shell pipe and output-redirection tokens;
- dedicated AST contract tests;
- preservation of the dynamic aligner argv;
- exact `samtools view -Sb -` argv verification;
- explicit pipe wiring verification;
- explicit binary BAM redirection verification;
- pipeline lifecycle verification;
- unchecked return-code verification;
- confirmation that shell tokens are no longer appended to `cmd`;
- confirmation of zero tracked Python `os.system()` calls;
- controlled BEFORE/AFTER external-command audits;
- Python compilation;
- shared command-runner tests;
- complete unit-test suite;
- `git diff --check`;
- wheel build and content verification;
- standard 1, 2 and 4-thread scientific matrix.
