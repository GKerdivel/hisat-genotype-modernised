# Phase 6.7J — Legacy HLA/CYP BAM command-runner migration

## Scope

This phase migrated two standalone BAM-processing commands in
`etc/hisatgenotype_hla_cyp.align_reads`:

- `samtools sort`;
- `samtools index`.

The surrounding alignment-to-BAM pipeline was deliberately left unchanged.

## Historical contract

The BAM sorting process used:

    bamsort_proc = subprocess.Popen(
        bamsort_cmd,
        stderr=open("/dev/null", "w"),
    )
    bamsort_proc.communicate()

The BAM indexing process used the same lifecycle:

    bamindex_proc = subprocess.Popen(
        bamindex_cmd,
        stderr=open("/dev/null", "w"),
    )
    bamindex_proc.communicate()

For both commands:

- the command was supplied as an explicit argv list;
- stdin used its default behavior;
- stdout used its default behavior;
- stderr was redirected to `/dev/null`;
- binary/default stream mode was retained;
- `communicate()` was called immediately;
- the return code was not inspected.

## Migrated contract

Both commands now use `spawn_command()`.

The migration preserves:

- explicit argv execution;
- shell-free execution;
- default stdin;
- default stdout;
- stderr redirection to `/dev/null`;
- the existing `communicate()` lifecycle;
- absence of explicit return-code checking;
- execution order;
- the existing removal of the unsorted BAM after indexing.

## Deliberately deferred scope

The earlier alignment and SAM-to-BAM processes in the same `align_reads()`
function form a pipe and have different lifecycle semantics.

They remain direct `subprocess.Popen()` calls and must be migrated separately.

Other process launches elsewhere in `etc/hisatgenotype_hla_cyp.py` are also
outside this phase.

## Validation

Direct validation of the modified code consists of:

- dedicated AST contract tests;
- command-runner tests;
- Python compilation;
- import-safety audit;
- external-command audit;
- complete unit-test suite.

The standard 1, 2 and 4-thread scientific matrix was also run as a global
non-regression check.

Because `etc/hisatgenotype_hla_cyp.py` is historical code outside the packaged
runtime path exercised by the standard scientific harness, that matrix is not
claimed to directly execute or functionally validate the two migrated calls.
